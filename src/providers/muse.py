"""muse.ai through a muse2api gateway that runs next to this one.

Chat requests are forwarded as they are to the gateway's /v1/chat/completions. ``muse-image`` and
``muse-video`` requests arrive here as chat completions too (like Flow's media models) and are turned
into the gateway's image and video calls; the answer is a chat completion that holds the media link.
The gateway's media files are served by this server under /media/muse/ so a client never needs the
gateway's own address.
"""

from __future__ import annotations

import asyncio
import os
import json
import re
import time
from pathlib import Path
from typing import Any, AsyncIterator, Dict, List, Optional, Set
from urllib.parse import urlsplit

import httpx

from .base import ProgressCallback, Provider, ProviderError
from .settings import ProviderSettingsStore, validate_base_url

NAME = "muse"
DEFAULT_BASE_URL = "http://127.0.0.1:18610"
OWNED_PREFIXES = ("muse-", "meta.muse-")
# What the gateway serves out of the box; the live list from the gateway is added to it.
STATIC_MODELS = {
    "muse-chat": "Default muse.ai assistant",
    "muse-spark": "Muse Spark",
    "muse-spark-1.2": "Muse Spark 1.2 (stable)",
    "muse-spark-1.3": "Muse Spark 1.3 (fast reasoning)",
    "muse-spark-1.3-contributor": "Muse Spark 1.3 Contributor",
    "meta.muse-spark-1.3": "Meta Muse Spark 1.3",
    "muse-image": "Text to image and reference images",
    "muse-video": "Text to video and first-frame image to video",
}
DEFAULT_TIMEOUTS = {"chat_timeout": 300, "image_timeout": 300, "video_timeout": 900}
MAX_REFERENCE_IMAGES = 4
MODEL_LIST_TTL_SECONDS = 60
POLL_SECONDS = 3.0
KEEPALIVE_SECONDS = 15.0
# A file name from the gateway: no path separators, and not "." or "..".
MEDIA_NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")
ACCOUNT_ID_RE = re.compile(r"acc_[A-Za-z0-9]{1,40}")
# Studio choices. muse.ai takes the ratio and the length as hints written into the prompt, so these are requests, not guarantees.
STUDIO_IMAGE_RATIOS = ["1:1", "16:9", "9:16", "4:3", "3:4"]
STUDIO_VIDEO_RATIOS = ["16:9", "9:16", "1:1"]
STUDIO_VIDEO_SECONDS = [5, 8, 10]


def _studio_value(body: Dict[str, Any], section: str, name: str) -> Any:
    """``generationConfig.<section>.<name>`` from a request body, the form the console Studio sends."""
    config = body.get("generationConfig")
    config = config.get(section) if isinstance(config, dict) else None
    return config.get(name) if isinstance(config, dict) else None


def _text_of(content: Any) -> str:
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        return "\n".join(
            str(part.get("text", "")).strip()
            for part in content
            if isinstance(part, dict) and part.get("type") == "text" and part.get("text")
        ).strip()
    return ""


def _image_urls_of(content: Any) -> List[str]:
    urls: List[str] = []
    if isinstance(content, list):
        for part in content:
            if isinstance(part, dict) and part.get("type") == "image_url":
                value = part.get("image_url")
                url = value.get("url") if isinstance(value, dict) else value
                if isinstance(url, str) and url.strip():
                    urls.append(url.strip())
    return urls


def media_request_parts(body: Dict[str, Any]) -> tuple[str, List[str]]:
    """The prompt and the reference images of a chat body: the last user turn, or all user turns if it has none."""
    messages = [m for m in body.get("messages") or [] if isinstance(m, dict) and m.get("role") == "user"]
    for message in reversed(messages):
        prompt, images = _text_of(message.get("content")), _image_urls_of(message.get("content"))
        if prompt or images:
            return prompt, images
    return "", []


def model_kind(model: str) -> str:
    lowered = model.lower()
    if "image" in lowered:
        return "image"
    if "video" in lowered:
        return "video"
    return "chat"


def _chat_completion(model: str, content: str) -> Dict[str, Any]:
    now = int(time.time())
    return {
        "id": f"chatcmpl-muse-{now}",
        "object": "chat.completion",
        "created": now,
        "model": model,
        "choices": [{"index": 0, "message": {"role": "assistant", "content": content}, "finish_reason": "stop"}],
    }


def _chunk(model: str, delta: Dict[str, Any], finish_reason: Optional[str] = None) -> str:
    now = int(time.time())
    payload = {
        "id": f"chatcmpl-muse-{now}",
        "object": "chat.completion.chunk",
        "created": now,
        "model": model,
        "choices": [{"index": 0, "delta": delta, "finish_reason": finish_reason}],
    }
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


def _error_from_response(status: int, payload: Any, headers: Any) -> ProviderError:
    error = payload.get("error") if isinstance(payload, dict) else None
    error = error if isinstance(error, dict) else {}
    message = str(error.get("message") or (payload.get("detail") if isinstance(payload, dict) else "") or f"muse gateway answered HTTP {status}")
    retry_after = None
    try:
        retry_after = int(headers.get("retry-after")) if headers.get("retry-after") else None
    except (TypeError, ValueError):
        retry_after = None
    if status in (401, 403):
        # The gateway's key is a setting of this server, not something the client sent.
        return ProviderError(
            "The muse gateway refused this server's API key; check the key in the Muse settings.",
            status_code=502, error_type="upstream_error", code="provider_auth_failed",
        )
    return ProviderError(
        message,
        status_code=status if 400 <= status < 600 else 502,
        error_type=str(error.get("type") or "upstream_error"),
        code=str(error.get("code") or "provider_error"),
        retry_after=retry_after,
    )


class MuseProvider(Provider):
    name = NAME
    poll_seconds = POLL_SECONDS

    def __init__(self, store: ProviderSettingsStore, *, transport: Optional[httpx.AsyncBaseTransport] = None):
        self.store = store
        self._transport = transport
        self._http: Optional[httpx.AsyncClient] = None
        self._models_cache: tuple[float, List[Dict[str, str]]] = (0.0, [])

    # ----- settings -----

    def settings(self) -> Dict[str, Any]:
        saved = self.store.get(NAME)
        config = saved["config"]
        merged = {"base_url": DEFAULT_BASE_URL, "api_key": "", "admin_key": "", **DEFAULT_TIMEOUTS}
        merged.update({key: value for key, value in config.items() if key in merged})
        return {"enabled": saved["enabled"], **merged}

    def enabled(self) -> bool:
        return self.store.get(NAME)["enabled"]

    def owns(self, model: str) -> bool:
        return self.enabled() and isinstance(model, str) and model.startswith(OWNED_PREFIXES)

    def media_type(self, model: str) -> str:
        return model_kind(model)

    def known_models(self) -> Set[str]:
        return set(STATIC_MODELS) | {entry["id"] for entry in self._models_cache[1]}

    def studio_contracts(self) -> List[Dict[str, Any]]:
        if not self.enabled():
            return []
        image = [{"id": "muse-image", "aspectRatio": ratio, "supports_images": True, "min_images": 0,
                  "max_images": MAX_REFERENCE_IMAGES, "locally_validated_min_images": 0} for ratio in STUDIO_IMAGE_RATIOS]
        video = [{"id": "muse-video", "durationSeconds": seconds, "aspectRatio": ratio, "supports_images": True, "min_images": 0,
                  "max_images": 1, "locally_validated_min_images": 0}
                 for seconds in STUDIO_VIDEO_SECONDS for ratio in STUDIO_VIDEO_RATIOS]
        return [
            {"id": "muse-image", "type": "image", "listed": True, "provider": NAME, "config_path": "generationConfig.imageConfig",
             "defaults": {"aspectRatio": "1:1"},
             "parameters": {"aspectRatio": {"type": "string", "values": STUDIO_IMAGE_RATIOS}}, "variants": image,
             # Keys the console turns into short hints under the controls (note.<key> in its locales).
             "notes": ["museHints", "museRefsCopied"]},
            {"id": "muse-video", "type": "video", "listed": True, "provider": NAME, "config_path": "generationConfig.videoConfig",
             "defaults": {"durationSeconds": 5, "aspectRatio": "16:9"},
             "parameters": {"durationSeconds": {"type": "integer", "values": STUDIO_VIDEO_SECONDS},
                            "aspectRatio": {"type": "string", "values": STUDIO_VIDEO_RATIOS}}, "variants": video,
             "notes": ["museFirstFrame", "museHints"]},
        ]

    # ----- transport -----

    def _client(self) -> httpx.AsyncClient:
        if self._http is None:
            self._http = httpx.AsyncClient(transport=self._transport, limits=httpx.Limits(max_connections=50))
        return self._http

    async def close(self) -> None:
        if self._http is not None:
            await self._http.aclose()
            self._http = None

    def _headers(self, *, admin: bool = False) -> Dict[str, str]:
        settings = self.settings()
        key = (settings["admin_key"] or settings["api_key"]) if admin else settings["api_key"]
        return {"Authorization": f"Bearer {key}"} if key else {}

    def _url(self, path: str) -> str:
        return self.settings()["base_url"].rstrip("/") + path

    async def _json(self, method: str, path: str, *, timeout: float, body: Any = None, admin: bool = False) -> Any:
        try:
            response = await self._client().request(
                method, self._url(path), json=body, headers=self._headers(admin=admin),
                timeout=httpx.Timeout(timeout, connect=10.0),
            )
        except httpx.TimeoutException as exc:
            raise ProviderError("The muse gateway did not answer in time.", status_code=504, code="provider_timeout") from exc
        except httpx.HTTPError as exc:
            raise ProviderError(
                f"The muse gateway is not reachable at {self.settings()['base_url']}.",
                status_code=502, code="provider_unreachable",
            ) from exc
        try:
            payload = response.json()
        except ValueError:
            payload = None
        if response.status_code >= 400:
            raise _error_from_response(response.status_code, payload, response.headers)
        return payload

    # ----- models -----

    async def list_models(self) -> List[Dict[str, str]]:
        fetched_at, cached = self._models_cache
        if cached and time.monotonic() - fetched_at < MODEL_LIST_TTL_SECONDS:
            return cached
        listed: Dict[str, str] = {}
        try:
            payload = await self._json("GET", "/v1/models", timeout=10)
            for item in payload.get("data", []) if isinstance(payload, dict) else []:
                model_id = item.get("id") if isinstance(item, dict) else None
                if isinstance(model_id, str) and model_id.startswith(OWNED_PREFIXES):
                    listed[model_id] = str(item.get("description") or STATIC_MODELS.get(model_id) or "muse.ai")
        except ProviderError:
            listed = {}
        models = [{"id": key, "description": value} for key, value in (listed or STATIC_MODELS).items()]
        if listed:
            self._models_cache = (time.monotonic(), models)
        return models

    # ----- chat completions -----

    async def complete(
        self,
        body: Dict[str, Any],
        *,
        public_base: Optional[str],
        on_progress: Optional[ProgressCallback] = None,
    ) -> Dict[str, Any]:
        model = str(body.get("model") or "")
        kind = model_kind(model)
        settings = self.settings()
        if kind == "image":
            content = await self._image(model, body, public_base, settings["image_timeout"])
            return _chat_completion(model, content)
        if kind == "video":
            content = await self._video(model, body, public_base, settings["video_timeout"], on_progress)
            return _chat_completion(model, content)
        forwarded = {key: value for key, value in body.items() if key != "stream"}
        payload = await self._json("POST", "/v1/chat/completions", timeout=settings["chat_timeout"], body=forwarded)
        return payload if isinstance(payload, dict) else _chat_completion(model, str(payload))

    async def stream(self, body: Dict[str, Any], *, public_base: Optional[str]) -> AsyncIterator[str]:
        model = str(body.get("model") or "")
        if model_kind(model) == "chat":
            async for line in self._stream_chat(body):
                yield line
            return
        async for line in self._stream_media(model, body, public_base):
            yield line

    async def _stream_chat(self, body: Dict[str, Any]) -> AsyncIterator[str]:
        settings = self.settings()
        request = self._client().build_request(
            "POST", self._url("/v1/chat/completions"), json={**body, "stream": True},
            headers=self._headers(), timeout=httpx.Timeout(settings["chat_timeout"], connect=10.0),
        )
        try:
            response = await self._client().send(request, stream=True)
        except httpx.TimeoutException as exc:
            raise ProviderError("The muse gateway did not answer in time.", status_code=504, code="provider_timeout") from exc
        except httpx.HTTPError as exc:
            raise ProviderError(
                f"The muse gateway is not reachable at {settings['base_url']}.", status_code=502, code="provider_unreachable",
            ) from exc
        try:
            if response.status_code >= 400:
                raw = await response.aread()
                try:
                    payload = json.loads(raw)
                except ValueError:
                    payload = None
                raise _error_from_response(response.status_code, payload, response.headers)
            done = False
            async for line in response.aiter_lines():
                if not line:
                    continue
                if line.strip() == "data: [DONE]":
                    done = True
                yield line + "\n\n"
            if not done:
                yield "data: [DONE]\n\n"
        except httpx.HTTPError as exc:
            raise ProviderError("The muse gateway closed the stream early.", status_code=502, code="provider_stream_broken") from exc
        finally:
            await response.aclose()

    async def _stream_media(self, model: str, body: Dict[str, Any], public_base: Optional[str]) -> AsyncIterator[str]:
        """Image and video answers take a while: say so as they progress and keep the connection warm.

        A request that cannot work at all (no prompt) fails before the first byte, so the client gets the
        HTTP status; a failure after that arrives as an error event, as it does for Flow.
        """
        prompt, _ = media_request_parts(body)
        if not prompt:
            raise ProviderError("The prompt is empty.", status_code=400, error_type="invalid_request_error", code="empty_prompt")
        progress: "asyncio.Queue[int]" = asyncio.Queue()
        task = asyncio.ensure_future(self.complete(body, public_base=public_base, on_progress=progress.put_nowait))
        waiting: Optional["asyncio.Future[int]"] = None
        yield _chunk(model, {"role": "assistant", "content": ""})
        last = -1
        try:
            while not task.done():
                waiting = waiting or asyncio.ensure_future(progress.get())
                await asyncio.wait({task, waiting}, timeout=KEEPALIVE_SECONDS, return_when=asyncio.FIRST_COMPLETED)
                if waiting.done():
                    value, waiting = waiting.result(), None
                    if value != last:
                        last = value
                        yield _chunk(model, {"reasoning_content": f"{value}%\n"})
                elif not task.done():
                    yield ": keepalive\n\n"
            result = task.result()
        except ProviderError as exc:
            yield f"data: {json.dumps(exc.body(), ensure_ascii=False)}\n\n"
            yield "data: [DONE]\n\n"
            return
        finally:
            if waiting is not None:
                waiting.cancel()
            if not task.done():
                task.cancel()
        content = result["choices"][0]["message"]["content"]
        yield _chunk(model, {"content": content}, finish_reason="stop")
        yield "data: [DONE]\n\n"

    # ----- image and video -----

    @staticmethod
    def _public_url(url: Any, public_base: Optional[str]) -> str:
        """The link of a gateway media file, served by this server."""
        text = str(url or "")
        name = text.rstrip("/").rsplit("/", 1)[-1].split("?", 1)[0]
        if not public_base or not MEDIA_NAME_RE.fullmatch(name):
            return text
        return f"{public_base.rstrip('/')}/media/muse/{name}"

    async def _image(self, model: str, body: Dict[str, Any], public_base: Optional[str], timeout: float) -> str:
        prompt, images = media_request_parts(body)
        if not prompt:
            raise ProviderError("The prompt is empty.", status_code=400, error_type="invalid_request_error", code="empty_prompt")
        request: Dict[str, Any] = {"model": model, "prompt": prompt, "response_format": "url"}
        if images:
            request["image"] = images[:MAX_REFERENCE_IMAGES]
        size = body.get("size") or body.get("aspect_ratio") or body.get("aspectRatio") or _studio_value(body, "imageConfig", "aspectRatio")
        if size:
            request["size"] = str(size)
        count = body.get("n")
        if isinstance(count, int) and not isinstance(count, bool) and 1 <= count <= 4:
            request["n"] = count
        if isinstance(body.get("user"), str):
            request["user"] = body["user"]
        payload = await self._json("POST", "/v1/images/generations", timeout=timeout + 30, body=request)
        urls = [self._public_url(item.get("url"), public_base) for item in (payload or {}).get("data", []) if isinstance(item, dict) and item.get("url")]
        if not urls:
            raise ProviderError("muse.ai returned no image.", status_code=502, code="provider_no_media")
        return "\n".join(f"![Generated Image]({url})" for url in urls)

    async def _video(
        self, model: str, body: Dict[str, Any], public_base: Optional[str], timeout: float, on_progress: Optional[ProgressCallback],
    ) -> str:
        prompt, images = media_request_parts(body)
        if not prompt:
            raise ProviderError("The prompt is empty.", status_code=400, error_type="invalid_request_error", code="empty_prompt")
        request: Dict[str, Any] = {"model": model, "prompt": prompt}
        if images:
            request["image"] = images[0]
        size = body.get("size") or body.get("aspect_ratio") or body.get("aspectRatio") or _studio_value(body, "videoConfig", "aspectRatio")
        if size:
            request["size"] = str(size)
        duration = body.get("duration") or body.get("seconds") or _studio_value(body, "videoConfig", "durationSeconds")
        if isinstance(duration, int) and not isinstance(duration, bool) and 1 <= duration <= 60:
            request["duration"] = duration
        task = await self._json("POST", "/v1/videos", timeout=30, body=request)
        task_id = task.get("id") if isinstance(task, dict) else None
        if not task_id:
            raise ProviderError("The muse gateway did not start a video task.", status_code=502, code="provider_no_task")
        deadline = time.monotonic() + timeout
        while True:
            task = await self._json("GET", f"/v1/videos/{task_id}", timeout=30)
            status = str(task.get("status") or "")
            if on_progress is not None and isinstance(task.get("progress"), int):
                on_progress(task["progress"])
            if status == "succeeded":
                url = (task.get("result") or {}).get("url")
                if not url:
                    raise ProviderError("muse.ai returned no video.", status_code=502, code="provider_no_media")
                link = self._public_url(url, public_base)
                return f"```html\n<video src='{link}' controls></video>\n```"
            if status in {"failed", "cancelled"}:
                error = task.get("error")
                message = error.get("message") if isinstance(error, dict) else error
                raise ProviderError(str(message or "muse.ai could not make the video."), status_code=502, code="provider_generation_failed")
            if time.monotonic() >= deadline:
                raise ProviderError("The video took longer than the configured limit.", status_code=504, code="provider_timeout")
            await asyncio.sleep(self.poll_seconds)

    # ----- media -----

    async def open_media(self, name: str) -> httpx.Response:
        """The gateway's media file ``name`` as an open streamed response; the caller closes it."""
        if not MEDIA_NAME_RE.fullmatch(name):
            raise ProviderError("Not found.", status_code=404, error_type="invalid_request_error", code="not_found")
        request = self._client().build_request("GET", self._url(f"/v1/media/{name}"), timeout=httpx.Timeout(60.0, connect=10.0))
        try:
            response = await self._client().send(request, stream=True)
        except httpx.HTTPError as exc:
            raise ProviderError("The muse gateway is not reachable.", status_code=502, code="provider_unreachable") from exc
        if response.status_code != 200:
            await response.aclose()
            raise ProviderError("Not found.", status_code=404, error_type="invalid_request_error", code="not_found")
        return response

    # ----- administration of the gateway -----

    async def probe(self) -> Dict[str, Any]:
        """What the settings page shows: is the gateway reachable, is each key accepted, which driver runs."""
        result: Dict[str, Any] = {"reachable": False, "api_key_ok": False, "admin_key_ok": False}
        try:
            ready = await self._json("GET", "/readyz", timeout=10)
            result["reachable"] = True
            if isinstance(ready, dict):
                driver = ready.get("driver")
                result["driver"] = driver.get("driver") if isinstance(driver, dict) else driver
                result["accounts"] = ready.get("accounts")
        except ProviderError as exc:
            result["error"] = exc.message
            return result
        try:
            payload = await self._json("GET", "/v1/models", timeout=10)
            result["api_key_ok"] = True
            result["models"] = [
                item["id"] for item in payload.get("data", [])
                if isinstance(item, dict) and str(item.get("id", "")).startswith(OWNED_PREFIXES)
            ]
        except ProviderError as exc:
            result["error"] = exc.message
        try:
            await self._json("GET", "/admin/status", timeout=10, admin=True)
            result["admin_key_ok"] = True
        except ProviderError as exc:
            result.setdefault("error", exc.message)
        return result

    @staticmethod
    def _quota_of(raw: Any) -> Optional[Dict[str, Any]]:
        """The gateway's quota snapshot as the console shows it, or None when there is no reading."""
        if not isinstance(raw, dict) or raw.get("found") is False:
            return None
        used = raw.get("weekly_used_pct")
        used = float(used) if isinstance(used, (int, float)) and not isinstance(used, bool) else None
        quota = {
            "plan": str(raw["plan"]) if raw.get("plan") else None, "used_percent": used,
            "resets": str(raw["resets_at"]) if raw.get("resets_at") else None,
            "extra_left": str(raw["extra_left"]) if raw.get("extra_left") else None, "checked_at": raw.get("checked_at"),
        }
        return quota if any(value is not None for key, value in quota.items() if key != "checked_at") else None

    @classmethod
    def _account_summary(cls, item: Dict[str, Any]) -> Dict[str, Any]:
        """An account as the console shows it: no cookie values, no proxy address (it may hold a password)."""
        expires = [value for value in (item.get("cookie_expires") or {}).values() if isinstance(value, (int, float))]
        meta = item.get("meta") or {}
        now = time.time()
        blocked = {kind: until for kind, until in (meta.get("kind_blocked_until") or {}).items()
                   if isinstance(until, (int, float)) and until > now}
        return {
            "id": item.get("id"), "label": item.get("label"), "status": item.get("status"),
            "enabled": item.get("enabled"), "cooldown_until": item.get("cooldown_until"),
            "last_error": item.get("last_error"), "last_used_at": item.get("last_used_at"),
            "success_count": item.get("success_count"), "fail_count": item.get("fail_count"),
            "proxy": bool(item.get("proxy")), "session_expires": min(expires) if expires else None,
            "quota": cls._quota_of(meta.get("quota")), "blocked": blocked,
        }

    @staticmethod
    def _account_path(account_id: str) -> str:
        if not ACCOUNT_ID_RE.fullmatch(str(account_id or "")):
            raise ProviderError("Not found.", status_code=404, error_type="invalid_request_error", code="not_found")
        return f"/admin/accounts/{account_id}"

    async def accounts(self) -> List[Dict[str, Any]]:
        payload = await self._json("GET", "/admin/accounts", timeout=15, admin=True)
        return [self._account_summary(item) for item in (payload or {}).get("data", []) if isinstance(item, dict)]

    async def account_import(self, label: str, cookies: Any, proxy: str = "") -> Dict[str, Any]:
        """Add an account from pasted cookies, or refresh the one those cookies belong to."""
        body: Dict[str, Any] = {"label": label, "cookies": cookies}
        if proxy:
            body["proxy"] = proxy
        payload = await self._json("POST", "/admin/accounts/import", timeout=30, body=body, admin=True)
        payload = payload if isinstance(payload, dict) else {}
        return {
            "created": bool(payload.get("created")),
            "missing_cookies": payload.get("missing_cookies") or [],
            "account": self._account_summary(payload.get("account") or {}),
        }

    async def account_update(self, account_id: str, changes: Dict[str, Any]) -> Dict[str, Any]:
        payload = await self._json("PATCH", self._account_path(account_id), timeout=20, body=changes, admin=True)
        return self._account_summary((payload or {}).get("account") or {})

    async def account_delete(self, account_id: str) -> None:
        await self._json("DELETE", self._account_path(account_id), timeout=20, admin=True)

    async def account_reset(self, account_id: str) -> Dict[str, Any]:
        """Give an account that failed another chance (clears its error and cooldown)."""
        payload = await self._json("POST", self._account_path(account_id) + "/reset", timeout=20, admin=True)
        return self._account_summary((payload or {}).get("account") or {})

    async def account_renew(self, account_id: str) -> Dict[str, Any]:
        """Ask the gateway to renew the account's session and wake its machine."""
        payload = await self._json("POST", self._account_path(account_id) + "/renew", timeout=60, admin=True)
        payload = payload if isinstance(payload, dict) else {}
        return {"ok": bool(payload.get("ok")), "error": payload.get("error")}

    async def account_quota(self, account_id: str, refresh: bool = False) -> Dict[str, Any]:
        """Read the account's usage from muse.ai (the gateway caches it for a while; ``refresh`` reads the page again)."""
        path = self._account_path(account_id) + "/quota" + ("?refresh=1" if refresh else "")
        payload = await self._json("GET", path, timeout=90, admin=True)
        return {"quota": self._quota_of((payload or {}).get("quota") if isinstance(payload, dict) else None)}

    async def login_start(self, label: str, timeout: float) -> Dict[str, Any]:
        return await self._json("POST", "/admin/login", timeout=40, body={"label": label, "timeout": timeout}, admin=True)

    async def login_status(self) -> Dict[str, Any]:
        return await self._json("GET", "/admin/login", timeout=15, admin=True)

    async def login_cancel(self) -> Dict[str, Any]:
        return await self._json("DELETE", "/admin/login", timeout=15, admin=True)


def validated_settings(changes: Dict[str, Any], current: Dict[str, Any]) -> Dict[str, Any]:
    """The stored config after applying ``changes`` (unknown keys are refused, empty keys clear a secret)."""
    config = {key: current[key] for key in ("base_url", "api_key", "admin_key", *DEFAULT_TIMEOUTS)}
    for key, value in changes.items():
        if key == "base_url":
            config[key] = validate_base_url(value)
        elif key in {"api_key", "admin_key"}:
            text = str(value or "").strip()
            if len(text) > 500 or any(ch.isspace() for ch in text):
                raise ValueError(f"{key} must be at most 500 characters without spaces")
            config[key] = text
        elif key in DEFAULT_TIMEOUTS:
            if isinstance(value, bool) or not isinstance(value, int) or not 10 <= value <= 3600:
                raise ValueError(f"{key} must be a whole number of seconds from 10 to 3600")
            config[key] = value
        else:
            raise ValueError(f"unknown setting: {key}")
    return config


LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}
LOCAL_FOLDER_ENV = "FLOW2API_MUSE2API_DIR"


def local_gateway_folders() -> List[Path]:
    """Where a muse2api installed on this machine usually lives; the environment variable comes first."""
    folders: List[Path] = []
    if os.environ.get(LOCAL_FOLDER_ENV):
        folders.append(Path(os.environ[LOCAL_FOLDER_ENV]).expanduser())
    home = Path.home()
    folders += [Path(__file__).resolve().parents[2].parent / "muse2api", home / "muse2api", home / "Projects" / "muse2api"]
    return folders


def read_local_key(base_url: str) -> tuple[Path, str]:
    """The API key file (``data/api_key``) of a muse2api that runs on this machine, and its content.

    Only for a gateway address on this machine, so the file of some other program can never be sent anywhere.
    """
    if urlsplit(base_url).hostname not in LOOPBACK_HOSTS:
        raise ProviderError(
            "The gateway is not on this machine, so its key file cannot be read here. Paste the key by hand.",
            status_code=400, error_type="invalid_request_error", code="gateway_not_local",
        )
    folders = local_gateway_folders()
    for folder in folders:
        path = folder / "data" / "api_key"
        try:
            text = path.read_text(encoding="utf-8").strip()
        except (OSError, UnicodeDecodeError):
            continue
        if 8 <= len(text) <= 500 and not any(ch.isspace() or ord(ch) < 32 for ch in text):
            return path, text
    raise ProviderError(
        "No muse2api key file was found (data/api_key in: " + ", ".join(str(folder) for folder in folders)
        + f"). Set {LOCAL_FOLDER_ENV} to the muse2api folder, or paste the key by hand.",
        status_code=404, error_type="invalid_request_error", code="key_file_not_found",
    )
