"""Console API for the providers (Muse) and the public route that serves a provider's media."""

from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, ConfigDict, Field

from ..providers.base import ProviderError
from ..providers.muse import DEFAULT_BASE_URL, DEFAULT_TIMEOUTS, MuseProvider, STATIC_MODELS, validated_settings
from ..providers.settings import ProviderSettingsStore
from . import provider_chat
from .admin import verify_admin_token

router = APIRouter()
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


@router.get("/api/providers/muse/accounts")
async def muse_accounts(token: str = Depends(verify_admin_token)):
    try:
        return {"success": True, "accounts": await _muse().accounts()}
    except ProviderError as exc:
        return _failure(exc)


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
