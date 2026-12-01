"""Console API for the providers (Muse) and the public route that serves a provider's media."""

from __future__ import annotations

import json
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator

from ..providers.base import ProviderError
from ..providers.muse import DEFAULT_BASE_URL, DEFAULT_TIMEOUTS, MuseProvider, STATIC_MODELS, read_local_key, validated_settings
from ..providers.settings import ProviderSettingsStore
from . import provider_chat
from .admin import verify_admin_token

router = APIRouter()
MAX_COOKIE_BYTES = 60000
store: Optional[ProviderSettingsStore] = None


def set_store(value: ProviderSettingsStore) -> None:
    global store
    store = value


def _muse() -> MuseProvider:
    provider = provider_chat.registry.get("muse")
    if not isinstance(provider, MuseProvider):
        raise ProviderError("The Muse provider is not available.", status_code=503, code="provider_missing")
    return provider


def _failure(exc: ProviderError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"success": False, "message": exc.message, "code": exc.code})


def _describe(provider: MuseProvider) -> Dict[str, Any]:
    settings = provider.settings()
    return {
        "success": True,
        "enabled": settings["enabled"],
        "base_url": settings["base_url"],
        "default_base_url": DEFAULT_BASE_URL,
        "has_api_key": bool(settings["api_key"]),
        "has_admin_key": bool(settings["admin_key"]),
        **{key: settings[key] for key in DEFAULT_TIMEOUTS},
        "models": sorted(STATIC_MODELS),
    }


class MuseSettingsRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    enabled: Optional[bool] = None
    base_url: Optional[str] = None
    # A missing key keeps the stored value; an empty string clears it.
    api_key: Optional[str] = Field(default=None, max_length=500)
    admin_key: Optional[str] = Field(default=None, max_length=500)
    chat_timeout: Optional[int] = None
    image_timeout: Optional[int] = None
    video_timeout: Optional[int] = None


class MuseLoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    label: str = Field(default="", max_length=100)
    timeout: int = Field(default=600, ge=30, le=1800)


@router.get("/api/providers/muse")
async def get_muse(token: str = Depends(verify_admin_token)):
    return _describe(_muse())


@router.put("/api/providers/muse")
async def put_muse(request: MuseSettingsRequest, token: str = Depends(verify_admin_token)):
    provider = _muse()
    changes = request.model_dump(exclude_unset=True, exclude={"enabled"})
    try:
        config = validated_settings(changes, provider.settings())
    except ValueError as exc:
        return JSONResponse(status_code=400, content={"success": False, "message": str(exc), "code": "invalid_settings"})
    assert store is not None
    await store.save("muse", enabled=request.enabled, config=config)
    provider._models_cache = (0.0, provider._models_cache[1])  # the address or key may have changed
    return _describe(provider)


@router.post("/api/providers/muse/test")
async def test_muse(token: str = Depends(verify_admin_token)):
    return {"success": True, **await _muse().probe()}


async def adopt_local_key(provider: MuseProvider) -> Dict[str, Any]:
    """Store the API key of the muse2api on this machine, then check it.

    A key the gateway refuses is not kept. A saved admin key that the gateway refuses while the new API key works
    is cleared (the API key then serves the admin routes too, as for a gateway without a separate admin key).
    Nothing secret is returned.
    """
    assert store is not None
    path, key = read_local_key(provider.settings()["base_url"])
    previous = validated_settings({}, provider.settings())
    await store.save("muse", config=validated_settings({"api_key": key}, previous))
    provider._models_cache = (0.0, provider._models_cache[1])
    probe = await provider.probe()
    if not probe["api_key_ok"]:
        await store.save("muse", config=previous)
        if not probe["reachable"]:
            raise ProviderError(f"The muse gateway is not reachable ({probe.get('error', 'no answer')}), so nothing was changed.", status_code=502, code="provider_unreachable")
        raise ProviderError(
            f"The gateway refused the key in {path}, so nothing was changed. The gateway may use MUSE2API_API_KEY instead of that file.",
            status_code=409, error_type="invalid_request_error", code="key_file_rejected",
        )
    cleared = False
    if not probe["admin_key_ok"] and provider.settings()["admin_key"]:
        await store.save("muse", config=validated_settings({"admin_key": ""}, provider.settings()))
        probe = await provider.probe()
        cleared = True
    probe.pop("models", None)
    return {**_describe(provider), "key_file": str(path), "admin_key_cleared": cleared, "probe": probe}


@router.post("/api/providers/muse/key-from-file")
async def muse_key_from_file(token: str = Depends(verify_admin_token)):
    try:
        return await adopt_local_key(_muse())
    except ProviderError as exc:
        return _failure(exc)


@router.get("/api/providers/muse/accounts")
async def muse_accounts(token: str = Depends(verify_admin_token)):
    try:
        return {"success": True, "accounts": await _muse().accounts()}
    except ProviderError as exc:
        return _failure(exc)


class MuseAccountImport(BaseModel):
    model_config = ConfigDict(extra="forbid")
    label: str = Field(default="", max_length=100)
    # A Cookie header string ("a=1; b=2"), a {"name": "value"} object, or a cookie export (a list of objects).
    cookies: Any
    proxy: str = Field(default="", max_length=300)

    @field_validator("cookies")
    @classmethod
    def _cookies_are_a_reasonable_size(cls, value):
        if not isinstance(value, (str, dict, list)) or not value:
            raise ValueError("cookies must be a non-empty string, object or list")
        if len(json.dumps(value)) > MAX_COOKIE_BYTES:
            raise ValueError("cookies are too large")
        return value


class MuseAccountUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    enabled: Optional[bool] = None
    label: Optional[str] = Field(default=None, max_length=100)
    proxy: Optional[str] = Field(default=None, max_length=300)


async def _account_action(call):
    try:
        return {"success": True, **await call()}
    except ProviderError as exc:
        return _failure(exc)


@router.post("/api/providers/muse/accounts")
async def muse_account_import(request: MuseAccountImport, token: str = Depends(verify_admin_token)):
    """Add an account from pasted cookies (or refresh the account they belong to). Cookies are never echoed back."""
    return await _account_action(lambda: _muse().account_import(request.label, request.cookies, request.proxy))


@router.patch("/api/providers/muse/accounts/{account_id}")
async def muse_account_update(account_id: str, request: MuseAccountUpdate, token: str = Depends(verify_admin_token)):
    changes = request.model_dump(exclude_unset=True)
    if not changes:
        return JSONResponse(status_code=400, content={"success": False, "message": "Nothing to change.", "code": "invalid_settings"})

    async def call():
        return {"account": await _muse().account_update(account_id, changes)}

    return await _account_action(call)


@router.delete("/api/providers/muse/accounts/{account_id}")
async def muse_account_delete(account_id: str, token: str = Depends(verify_admin_token)):
    async def call():
        await _muse().account_delete(account_id)
        return {"deleted": account_id}

    return await _account_action(call)


@router.post("/api/providers/muse/accounts/{account_id}/reset")
async def muse_account_reset(account_id: str, token: str = Depends(verify_admin_token)):
    async def call():
        return {"account": await _muse().account_reset(account_id)}

    return await _account_action(call)


@router.post("/api/providers/muse/accounts/{account_id}/renew")
async def muse_account_renew(account_id: str, token: str = Depends(verify_admin_token)):
    return await _account_action(lambda: _muse().account_renew(account_id))


@router.post("/api/providers/muse/accounts/{account_id}/quota")
async def muse_account_quota(account_id: str, refresh: bool = False, token: str = Depends(verify_admin_token)):
    return await _account_action(lambda: _muse().account_quota(account_id, refresh))


@router.post("/api/providers/muse/login")
async def muse_login_start(request: MuseLoginRequest, token: str = Depends(verify_admin_token)):
    try:
        return {"success": True, **await _muse().login_start(request.label, request.timeout)}
    except ProviderError as exc:
        return _failure(exc)


@router.get("/api/providers/muse/login")
async def muse_login_status(token: str = Depends(verify_admin_token)):
    try:
        return {"success": True, **await _muse().login_status()}
    except ProviderError as exc:
        return _failure(exc)


@router.delete("/api/providers/muse/login")
async def muse_login_cancel(token: str = Depends(verify_admin_token)):
    try:
        return {"success": True, **await _muse().login_cancel()}
    except ProviderError as exc:
        return _failure(exc)


@router.get("/media/muse/{name}")
async def muse_media(name: str):
    """A file the muse gateway generated. Public like Flow's /tmp files: the names are unguessable."""
    provider = provider_chat.registry.get("muse")
    if not isinstance(provider, MuseProvider) or not provider.enabled():
        return JSONResponse(status_code=404, content={"error": {"message": "Not found.", "type": "invalid_request_error", "code": "not_found"}})
    try:
        upstream = await provider.open_media(name)
    except ProviderError as exc:
        return JSONResponse(status_code=exc.status_code, content=exc.body())

    async def body():
        try:
            async for chunk in upstream.aiter_bytes():
                yield chunk
        finally:
            await upstream.aclose()

    headers = {"Cache-Control": "public, max-age=86400"}
    if upstream.headers.get("content-length"):
        headers["Content-Length"] = upstream.headers["content-length"]
    return StreamingResponse(body(), media_type=upstream.headers.get("content-type", "application/octet-stream"), headers=headers)
