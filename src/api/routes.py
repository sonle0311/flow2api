"""API routes for OpenAI-compatible and Gemini generateContent endpoints."""

from dataclasses import dataclass
from contextlib import asynccontextmanager
import asyncio
import ipaddress
from typing import Any, Callable, Dict, List, Optional
import base64
import json
import mimetypes
import re
from urllib.parse import unquote, urlparse, urlsplit

import anyio
from curl_cffi.requests import AsyncSession
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    Request,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.responses import JSONResponse, StreamingResponse

from ..core.auth import AuthManager, get_client_key_service, verify_api_key_flexible
from ..core.config import config
from ..core.logger import debug_logger
from ..core.model_resolver import (
    ModelParameterError,
    get_base_model_aliases,
    get_model_families,
    is_model_retired,
    resolve_model_name,
)
from ..core.models import (
    ChatCompletionRequest,
    ChatMessage,
    GeminiContent,
    GeminiGenerateContentRequest,
)
from ..services.generation_handler import MODEL_CONFIG, GenerationHandler
from ..services.browser_captcha_extension import ExtensionCaptchaService
from ..services.client_keys import NO_LEASE, ClientLimitExceeded, Lease, ModelNotAllowed
from . import provider_chat

router = APIRouter()

MARKDOWN_IMAGE_RE = re.compile(r"!\[.*?\]\((.*?)\)")
HTML_VIDEO_RE = re.compile(r"<video[^>]+src=['\"](.*?)['\"]", re.IGNORECASE)
DATA_URL_RE = re.compile(r"^data:(?P<mime>[^;]+);base64,(?P<data>.+)$", re.DOTALL)
CACHE_IMAGE_FILENAME_RE = re.compile(
    r"[0-9a-f]{32}(?:_[a-z0-9-]+)?\.(?:png|jpe?g|webp|gif|avif|bmp)",
    re.IGNORECASE,
)
MEDIA_PROMPT_TOOL_BLOCK_RE = re.compile(
    r"<tools>.*?</tools>", re.IGNORECASE | re.DOTALL
)
MEDIA_SYSTEM_INSTRUCTION_MARKERS = (
    "<tools>",
    "</tools>",
    "function calling ai model",
    "function signatures",
    '"$schema"',
    '"additionalproperties"',
)
MEDIA_PROMPT_PREAMBLE_PATTERNS = (
    re.compile(r"^you are a function calling ai model\.?$", re.IGNORECASE),
    re.compile(
        r"^you are provided with function signatures within .* xml tags\.?$",
        re.IGNORECASE,
    ),
    re.compile(
        r"^you may call one or more functions to assist with the user query\.?$",
        re.IGNORECASE,
    ),
    re.compile(
        r"^don't make assumptions about what values to plug into functions\.?$",
        re.IGNORECASE,
    ),
    re.compile(r"^here are the available tools:.*$", re.IGNORECASE),
)
GEMINI_STATUS_MAP = {
    400: "INVALID_ARGUMENT",
    401: "UNAUTHENTICATED",
    403: "PERMISSION_DENIED",
    404: "NOT_FOUND",
    409: "ABORTED",
    429: "RESOURCE_EXHAUSTED",
    500: "INTERNAL",
    502: "UNAVAILABLE",
    503: "UNAVAILABLE",
    504: "DEADLINE_EXCEEDED",
}

# Dependency injection will be set up in main.py
generation_handler: GenerationHandler = None


async def _close_owned_stream(iterator) -> None:
    """Close stream ownership before returning, even through repeated cancels."""
    close = getattr(iterator, "aclose", None)
    if close is None:
        return

    async def finish():
        await close()

    cancellation = None
    # Starlette's legacy disconnect path uses level cancellation. The shield
    # also keeps an enclosing middleware cancel scope from interrupting close.
    with anyio.CancelScope(shield=True):
        cleanup = asyncio.create_task(finish())
        while not cleanup.done():
            try:
                await asyncio.shield(cleanup)
            except asyncio.CancelledError as error:
                cancellation = error
        cleanup.result()
    if cancellation is not None:
        raise cancellation


class GenerationStreamingResponse(StreamingResponse):
    """Own the suspended iterator across ASGI send errors and disconnects."""

    def __init__(self, *args, on_close=None, **kwargs):
        super().__init__(*args, **kwargs)
        self._on_close = on_close

    async def __call__(self, scope, receive, send):
        try:
            await super().__call__(scope, receive, send)
        finally:
            try:
                await _close_owned_stream(self.body_iterator)
            finally:
                if self._on_close is not None:
                    self._on_close()


def _admit_client(api_key: str) -> Lease:
    """Count the request against its client key; raises ClientLimitExceeded.

    The master key and unknown keys already authenticated carry no limits.
    """
    service = get_client_key_service()
    record = service.authenticate(api_key) if service is not None else None
    return service.admit(record) if record is not None else NO_LEASE


def _client_limit_response(exc: ClientLimitExceeded, *, gemini: bool = False) -> JSONResponse:
    if gemini:
        body = _build_gemini_error_payload(429, exc.message)
    else:
        body = {
            "error": {
                "message": exc.message,
                "type": "rate_limit_error",
                "code": exc.code,
                "status_code": 429,
                "retry_after": exc.retry_after,
            }
        }
    return JSONResponse(
        status_code=429, content=body, headers={"Retry-After": str(exc.retry_after)}
    )


def _authorize_model(api_key: str, requested: str, resolved: str) -> None:
    """Raise ModelNotAllowed when a client key's allow-list excludes the model.

    Both names are checked: a key may allow the concrete variant that a family
    request resolves to. The master key and unknown keys carry no allow-list.
    """
    service = get_client_key_service()
    record = service.authenticate(api_key) if service is not None else None
    if record is None:
        return
    media_type = (MODEL_CONFIG.get(resolved) or {}).get("type")
    if not service.model_allowed(record, (requested, resolved), media_type):
        raise ModelNotAllowed(requested)



def _client_key_id(api_key: str) -> int:
    """Id of the client key behind ``api_key`` (0 for the master key), for credit accounting."""
    service = get_client_key_service()
    record = service.authenticate(api_key) if service is not None else None
    return record.id if record is not None else 0

def _model_denied_response(exc: ModelNotAllowed, *, gemini: bool = False) -> JSONResponse:
    if gemini:
        return JSONResponse(status_code=403, content=_build_gemini_error_payload(403, exc.message))
    return JSONResponse(
        status_code=403,
        content={
            "error": {
                "message": exc.message,
                "type": "permission_error",
                "code": exc.code,
                "status_code": 403,
            }
        },
    )


def _model_filter(api_key: str) -> Callable[[str], bool]:
    """Return a predicate telling whether a listed model name is usable by this key.

    A family or alias is visible when the name or any model it can resolve to is allowed.
    """
    service = get_client_key_service()
    record = service.authenticate(api_key) if service is not None else None
    if record is None or not record.allowed_models:
        return lambda name: True
    families = get_model_families(MODEL_CONFIG)

    def visible(name: str) -> bool:
        family = families.get(name)
        media_type = (MODEL_CONFIG.get(name) or family or {}).get("type")
        names = (name, *(family["members"] if family else ()))
        return service.model_allowed(record, names, media_type)

    return visible


@dataclass
class NormalizedGenerationRequest:
    """Internal request shape shared by OpenAI and Gemini entrypoints."""

    model: str
    prompt: str
    images: List[bytes]
    messages: Optional[List[ChatMessage]] = None
    video_media_id: Optional[str] = None
    client_key_id: int = 0  # 0 = master key; otherwise the client key that pays for the request


def set_generation_handler(handler: GenerationHandler):
    """Set generation handler instance."""
    global generation_handler
    generation_handler = handler


def _ensure_generation_handler() -> GenerationHandler:
    if generation_handler is None:
        raise HTTPException(
            status_code=500, detail="Generation handler not initialized"
        )
    return generation_handler


def _build_model_description(model_config: Dict[str, Any]) -> str:
    """Build a human-readable description for model listing endpoints."""
    retires_on = model_config.get("retires_on")
    suffix = f" (retires {retires_on})" if retires_on else ""
    display_name = str(model_config.get("display_name") or "").strip()
    if display_name:
        return display_name + suffix
    description = f"{model_config['type'].capitalize()} generation"
    if model_config["type"] == "image":
        description += f" - {model_config['model_name']}"
    else:
        description += f" - {model_config['model_key']}"
    return description + suffix


def _get_openai_model_catalog() -> List[Dict[str, str]]:
    """Collect OpenAI-compatible model list entries."""
    return [
        {
            "id": model_id,
            "description": _build_model_description(model_config),
        }
        for model_id, model_config in MODEL_CONFIG.items()
        if model_config.get("listed", True) and not is_model_retired(model_config)
    ]


def _get_gemini_model_catalog() -> Dict[str, str]:
    """Collect Gemini-compatible model metadata for /models endpoints."""
    catalog: Dict[str, str] = {}

    for model_id, model_config in MODEL_CONFIG.items():
        if not model_config.get("listed", True) or is_model_retired(model_config):
            continue
        catalog.setdefault(model_id, _build_model_description(model_config))

    return catalog


def _build_gemini_model_resource(model_id: str, description: str) -> Dict[str, Any]:
    """Build a Gemini-compatible model resource payload."""
    return {
        "name": f"models/{model_id}",
        "displayName": model_id,
        "description": description,
        "version": "flow2api",
        "inputTokenLimit": 0,
        "outputTokenLimit": 0,
        "supportedGenerationMethods": [
            "generateContent",
            "streamGenerateContent",
        ],
    }


def _decode_data_url(data_url: str) -> tuple[str, bytes]:
    match = DATA_URL_RE.match(data_url)
    if not match:
        raise HTTPException(status_code=400, detail="Invalid data URL")
    return match.group("mime"), base64.b64decode(match.group("data"))


def _detect_image_mime_type(image_bytes: bytes, fallback: str = "image/png") -> str:
    if image_bytes.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if image_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if image_bytes.startswith(b"GIF87a") or image_bytes.startswith(b"GIF89a"):
        return "image/gif"
    if image_bytes.startswith(b"RIFF") and image_bytes[8:12] == b"WEBP":
        return "image/webp"
    return fallback


def _guess_mime_type(uri: str, fallback: str) -> str:
    guessed, _ = mimetypes.guess_type(urlparse(uri).path)
    return guessed or fallback


async def retrieve_image_data(
    url: str,
    *,
    generated_output: bool = False,
    request_base_url: Optional[str] = None,
) -> Optional[bytes]:
    """Read local cache references or download remote input images.

    Absolute input URLs are local under the configured public cache root, or
    the validated request origin when no public cache root is configured.
    The output converter can also identify URLs produced by our own handler.
    """
    file_cache = getattr(generation_handler, "file_cache", None)
    try:
        parsed = urlparse(url)
        if parsed.scheme not in {"", "http", "https"}:
            return None
        path = unquote(parsed.path)
        if "/tmp/" in path:
            if "\\" in path or "\x00" in path or ".." in path.split("/"):
                return None
            filename = path.rsplit("/tmp/", 1)[-1]
            public_cache = urlparse(config.cache_base_url or request_base_url or "")
            configured_reference = bool(
                public_cache.scheme in {"http", "https"}
                and parsed.scheme == public_cache.scheme
                and parsed.netloc.casefold() == public_cache.netloc.casefold()
                and path == unquote(public_cache.path.rstrip("/")) + "/tmp/" + filename
            )
            local_reference = not parsed.scheme and not parsed.netloc
            if (
                file_cache
                and (local_reference or configured_reference or generated_output)
                and CACHE_IMAGE_FILENAME_RE.fullmatch(filename)
            ):
                root = file_cache.cache_dir.resolve()
                local_file_path = (root / filename).resolve()
                if not local_file_path.is_relative_to(root):
                    return None
                if local_file_path.is_file():
                    data = await asyncio.to_thread(local_file_path.read_bytes)
                    if data:
                        return data
        if not parsed.scheme:
            return None
    except Exception as exc:
        debug_logger.log_warning(f"[CONTEXT] 本地缓存读取失败: {str(exc)}")
        return None

    proxy_url = None
    try:
        if file_cache and hasattr(file_cache, "_resolve_download_proxy"):
            proxy_url = await file_cache._resolve_download_proxy("image")
    except Exception as exc:
        debug_logger.log_warning(f"[CONTEXT] 图片下载代理解析失败: {str(exc)}")

    try:
        async with AsyncSession() as session:
            response = await session.get(
                url,
                timeout=60,
                proxies={"http": proxy_url, "https": proxy_url} if proxy_url else None,
                headers={
                    "Accept": "image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8",
                    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
                    "Accept-Encoding": "gzip, deflate, br",
                    "Connection": "keep-alive",
                    "Referer": "https://flow.google.com/",
                },
                impersonate="chrome120",
                verify=False,
            )
            if response.status_code == 200 and response.content:
                return response.content
            debug_logger.log_warning(
                f"[CONTEXT] 图片下载失败，状态码: {response.status_code}"
            )
    except Exception as exc:
        debug_logger.log_error(f"[CONTEXT] 图片下载异常: {str(exc)}")

    return None


async def _load_image_bytes_from_uri(
    uri: str, *, request_base_url: Optional[str] = None
) -> bytes:
    if not uri:
        raise HTTPException(status_code=400, detail="Image URI cannot be empty")

    if uri.startswith("data:image"):
        _, image_bytes = _decode_data_url(uri)
        return image_bytes

    if uri.startswith("http://") or uri.startswith("https://") or "/tmp/" in uri:
        image_bytes = await retrieve_image_data(uri, request_base_url=request_base_url)
        if image_bytes:
            return image_bytes
        raise HTTPException(status_code=400, detail=f"Failed to load image from {uri}")

    raise HTTPException(status_code=400, detail=f"Unsupported image URI: {uri}")


def _coerce_gemini_contents(raw_contents: Optional[List[Any]]) -> List[GeminiContent]:
    contents: List[GeminiContent] = []
    for item in raw_contents or []:
        if isinstance(item, GeminiContent):
            contents.append(item)
        else:
            contents.append(GeminiContent.model_validate(item))
    return contents


def _extract_text_from_gemini_content(content: Optional[GeminiContent]) -> str:
    if content is None:
        return ""
    text_parts = [part.text.strip() for part in content.parts if part.text]
    return "\n".join(part for part in text_parts if part).strip()


def _should_ignore_media_system_instruction(system_instruction: str) -> bool:
    """Drop agent/tool scaffolding before sending media prompts upstream."""
    if not system_instruction:
        return False

    normalized = system_instruction.lower()
    if len(system_instruction) > 1200:
        return True

    return any(marker in normalized for marker in MEDIA_SYSTEM_INSTRUCTION_MARKERS)


def _sanitize_media_prompt(prompt: str) -> str:
    """Strip agent/tool scaffolding that image/video models cannot use."""
    if not prompt:
        return ""

    sanitized = MEDIA_PROMPT_TOOL_BLOCK_RE.sub(" ", prompt.strip())
    cleaned_lines: List[str] = []
    for raw_line in sanitized.splitlines():
        line = raw_line.strip()
        if not line:
            if cleaned_lines and cleaned_lines[-1] != "":
                cleaned_lines.append("")
            continue
        if any(pattern.fullmatch(line) for pattern in MEDIA_PROMPT_PREAMBLE_PATTERNS):
            continue
        cleaned_lines.append(line)

    sanitized = "\n".join(cleaned_lines).strip()
    sanitized = re.sub(r"\n{3,}", "\n\n", sanitized)
    return sanitized.strip()


async def _extract_prompt_and_images_from_openai_messages(
    messages: List[ChatMessage],
    *,
    request_base_url: Optional[str] = None,
) -> tuple[str, List[bytes], Optional[str]]:
    """Extract prompt, images, and optional video_media_id from messages.

    Returns:
        (prompt, images, video_media_id)
        video_media_id is set when an image_url starts with "extend://"
    """
    last_message = messages[-1]
    content = last_message.content
    prompt_parts: List[str] = []
    images: List[bytes] = []
    video_media_id: Optional[str] = None

    if isinstance(content, str):
        prompt_parts.append(content)
    elif isinstance(content, list):
        for item in content:
            item_type = item.get("type")
            if item_type == "text":
                text = item.get("text", "").strip()
                if text:
                    prompt_parts.append(text)
            elif item_type == "image_url":
                image_url = item.get("image_url", {}).get("url", "")
                # extend://MEDIA_ID 用于视频续写
                if image_url.startswith("extend://"):
                    video_media_id = image_url[len("extend://"):]
                else:
                    images.append(await _load_image_bytes_from_uri(
                        image_url, request_base_url=request_base_url
                    ))

    prompt = "\n".join(part for part in prompt_parts if part).strip()
    return prompt, images, video_media_id


async def _append_openai_reference_images(
    model: str,
    messages: List[ChatMessage],
    images: List[bytes],
    *,
    request_base_url: Optional[str] = None,
) -> List[bytes]:
    model_config = MODEL_CONFIG.get(model)
    if not model_config or model_config["type"] != "image" or len(messages) <= 1:
        return images

    debug_logger.log_info(f"[CONTEXT] 开始查找历史参考图，消息数量: {len(messages)}")

    for msg in reversed(messages[:-1]):
        if msg.role == "assistant" and isinstance(msg.content, str):
            matches = MARKDOWN_IMAGE_RE.findall(msg.content)
            if not matches:
                continue

            for image_url in reversed(matches):
                if not image_url.startswith("http") and "/tmp/" not in image_url:
                    continue
                try:
                    downloaded_bytes = await retrieve_image_data(
                        image_url, request_base_url=request_base_url
                    )
                    if downloaded_bytes:
                        images.insert(0, downloaded_bytes)
                        debug_logger.log_info(
                            f"[CONTEXT] ✅ 添加历史参考图: {image_url}"
                        )
                        return images
                    debug_logger.log_warning(
                        f"[CONTEXT] 图片下载失败或为空，尝试下一个: {image_url}"
                    )
                except Exception as exc:
                    debug_logger.log_error(f"[CONTEXT] 处理参考图时出错: {str(exc)}")
    return images


async def _extract_prompt_and_images_from_gemini_contents(
    contents: List[GeminiContent],
    *,
    request_base_url: Optional[str] = None,
) -> tuple[str, List[bytes]]:
    if not contents:
        raise HTTPException(status_code=400, detail="contents cannot be empty")

    target_content = next(
        (
            content
            for content in reversed(contents)
            if (content.role or "user") == "user"
        ),
        contents[-1],
    )

    prompt_parts: List[str] = []
    images: List[bytes] = []

    for part in target_content.parts:
        if part.text:
            text = part.text.strip()
            if text:
                prompt_parts.append(text)
        elif part.inlineData is not None:
            mime_type = part.inlineData.mimeType.lower()
            if not mime_type.startswith("image/"):
                raise HTTPException(
                    status_code=400,
                    detail=f"Unsupported inlineData mime type: {part.inlineData.mimeType}",
                )
            images.append(base64.b64decode(part.inlineData.data))
        elif part.fileData is not None:
            mime_type = (part.fileData.mimeType or "").lower()
            if mime_type and not mime_type.startswith("image/"):
                raise HTTPException(
                    status_code=400,
                    detail=f"Unsupported fileData mime type: {part.fileData.mimeType}",
                )
            images.append(await _load_image_bytes_from_uri(
                part.fileData.fileUri, request_base_url=request_base_url
            ))

    prompt = "\n".join(part for part in prompt_parts if part).strip()
    return prompt, images


def _resolve_request_model(
    model: str, request: Any, images: Optional[List[bytes]] = None
) -> str:
    try:
        resolved_model = resolve_model_name(
            model=model, request=request, model_config=MODEL_CONFIG, images=images
        )
    except ModelParameterError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    retired = MODEL_CONFIG.get(resolved_model)
    if retired and is_model_retired(retired):
        raise HTTPException(
            status_code=400,
            detail=f"模型 {resolved_model} 已于 {retired['retires_on']} 被 Flow 下线",
        )
    if resolved_model != model:
        debug_logger.log_info(f"[ROUTE] 模型名已转换: {model} → {resolved_model}")
    return resolved_model


def _get_request_base_url(request: Request) -> Optional[str]:
    """Use a validated Host and the ASGI server's trusted scheme resolution.

    Reverse proxies must preserve Host. Uvicorn handles X-Forwarded-Proto
    only for configured trusted proxies; raw forwarded headers are not a URL.
    """
    host = request.headers.get("host") or ""
    if not host:
        return None
    proto = request.scope.get("scheme", "http")
    try:
        if proto not in {"http", "https"} or re.search(r"[\s\\/%?#@]", host):
            raise ValueError("Invalid authority")
        authority = urlsplit("//" + host)
        hostname = authority.hostname
        if not hostname or authority.path or authority.query or authority.fragment:
            raise ValueError("Invalid authority")
        if ":" in hostname:
            ipaddress.IPv6Address(hostname)
        elif not re.fullmatch(r"[A-Za-z0-9_.-]+", hostname):
            raise ValueError("Invalid hostname")
        # Accessing port validates its numeric form and allowed range.
        if authority.port is not None and authority.port < 1:
            raise ValueError("Invalid port")
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid request host") from None
    return f"{proto}://{host}"


async def _normalize_openai_request(
    request: ChatCompletionRequest,
    *,
    request_base_url: Optional[str] = None,
) -> NormalizedGenerationRequest:
    if request.messages:
        (
            prompt,
            images,
            video_media_id,
        ) = await _extract_prompt_and_images_from_openai_messages(
            request.messages, request_base_url=request_base_url
        )
        if request.image and not images:
            images.append(await _load_image_bytes_from_uri(
                request.image, request_base_url=request_base_url
            ))
        model = _resolve_request_model(request.model, request, images=images)
        initial_image_count = len(images)
        images = await _append_openai_reference_images(
            model, request.messages, images, request_base_url=request_base_url
        )
        if len(images) != initial_image_count:
            model = _resolve_request_model(request.model, request, images=images)
        return NormalizedGenerationRequest(
            model=model,
            prompt=prompt,
            images=images,
            messages=request.messages,
            video_media_id=video_media_id,
        )

    if request.contents:
        gemini_request = GeminiGenerateContentRequest(
            **request.model_dump(
                exclude={"model", "messages", "stream", "contents"},
                exclude_none=True,
            ),
            contents=_coerce_gemini_contents(request.contents),
        )
        normalized = await _normalize_gemini_request(
            request.model, gemini_request, request_base_url=request_base_url
        )
        normalized.messages = request.messages
        return normalized

    raise HTTPException(status_code=400, detail="Messages or contents cannot be empty")


async def _normalize_gemini_request(
    model: str,
    request: GeminiGenerateContentRequest,
    *,
    request_base_url: Optional[str] = None,
) -> NormalizedGenerationRequest:
    prompt, images = await _extract_prompt_and_images_from_gemini_contents(
        request.contents, request_base_url=request_base_url
    )
    resolved_model = _resolve_request_model(model, request, images=images)
    system_instruction = _extract_text_from_gemini_content(request.systemInstruction)
    model_config = MODEL_CONFIG.get(resolved_model)
    media_model = bool(model_config and model_config.get("type") in {"image", "video"})

    if media_model:
        prompt = _sanitize_media_prompt(prompt)

    if system_instruction:
        if media_model and _should_ignore_media_system_instruction(system_instruction):
            debug_logger.log_warning(
                f"[GEMINI] 忽略媒体模型的 systemInstruction: model={resolved_model}, len={len(system_instruction)}"
            )
        else:
            if media_model:
                system_instruction = _sanitize_media_prompt(system_instruction)
            prompt = f"{system_instruction}\n\n{prompt}".strip()

    return NormalizedGenerationRequest(
        model=resolved_model,
        prompt=prompt,
        images=images,
    )


async def _collect_non_stream_result(
    model: str,
    prompt: str,
    images: List[bytes],
    base_url_override: Optional[str] = None,
    video_media_id: Optional[str] = None,
    client_key_id: int = 0,
) -> str:
    handler = _ensure_generation_handler()
    result = None
    extra = {"client_key_id": client_key_id} if client_key_id else {}
    async for chunk in handler.handle_generation(
        model=model,
        prompt=prompt,
        images=images if images else None,
        stream=False,
        base_url_override=base_url_override,
        video_media_id=video_media_id,
        **extra,
    ):
        result = chunk

    if result is None:
        raise HTTPException(status_code=500, detail="Generation failed: No response")

    return result


def _parse_handler_result(result: str) -> Dict[str, Any]:
    try:
        return json.loads(result)
    except json.JSONDecodeError:
        return {"result": result}


def _get_error_status_code(payload: Dict[str, Any]) -> int:
    error = payload.get("error")
    if isinstance(error, dict):
        status_code = error.get("status_code")
        if isinstance(status_code, int):
            return status_code
        if isinstance(status_code, str) and status_code.isdigit():
            return int(status_code)
        return 400
    return 200


def _retry_after_headers(payload: Dict[str, Any]) -> Optional[Dict[str, str]]:
    error = payload.get("error")
    if isinstance(error, dict) and error.get("retry_after") is not None:
        return {"Retry-After": str(int(error["retry_after"]))}
    return None


def _build_openai_json_response(payload: Dict[str, Any]) -> JSONResponse:
    return JSONResponse(
        content=payload,
        status_code=_get_error_status_code(payload),
        headers=_retry_after_headers(payload),
    )


def _rejection_response(rejected, *, gemini: bool = False) -> JSONResponse:
    """429 with Retry-After for a request the wait line cannot take."""
    handler = _ensure_generation_handler()
    payload = _parse_handler_result(
        handler._create_error_response(
            handler._admission_rejection_message(rejected),
            status_code=429,
            retry_after=rejected.retry_after,
        )
    )
    if gemini:
        return _build_gemini_error_response_from_handler(payload)
    return _build_openai_json_response(payload)


def _build_gemini_error_payload(status_code: int, message: str) -> Dict[str, Any]:
    return {
        "error": {
            "code": status_code,
            "message": message,
            "status": GEMINI_STATUS_MAP.get(status_code, "UNKNOWN"),
        }
    }


def _build_gemini_error_response_from_handler(payload: Dict[str, Any]) -> JSONResponse:
    error = payload.get("error", {})
    status_code = _get_error_status_code(payload)
    message = error.get("message", "Generation failed")
    return JSONResponse(
        status_code=status_code,
        content=_build_gemini_error_payload(status_code, message),
        headers=_retry_after_headers(payload),
    )


def _extract_openai_message_content(payload: Dict[str, Any]) -> str:
    choices = payload.get("choices", [])
    if not choices:
        return payload.get("result", "")

    message = choices[0].get("message", {})
    content = message.get("content", "")
    return content if isinstance(content, str) else ""


def _extract_url_from_openai_payload(payload: Dict[str, Any]) -> Optional[str]:
    direct_url = payload.get("url")
    if isinstance(direct_url, str) and direct_url.strip():
        return direct_url.strip()

    content = _extract_openai_message_content(payload).strip()
    if not content:
        return None

    image_match = MARKDOWN_IMAGE_RE.search(content)
    if image_match:
        return image_match.group(1).strip()

    video_match = HTML_VIDEO_RE.search(content)
    if video_match:
        return video_match.group(1).strip()

    return None


def _enrich_payload_with_direct_url(payload: Dict[str, Any]) -> Dict[str, Any]:
    extracted_url = _extract_url_from_openai_payload(payload)
    if extracted_url and not payload.get("url"):
        payload["url"] = extracted_url
    return payload


async def _build_image_parts_from_uri(uri: str) -> List[Dict[str, Any]]:
    if uri.startswith("data:image"):
        mime_type, _ = _decode_data_url(uri)
        match = DATA_URL_RE.match(uri)
        if match:
            return [
                {"inlineData": {"mimeType": mime_type, "data": match.group("data")}}
            ]

    image_bytes = await retrieve_image_data(uri, generated_output=True)
    if image_bytes:
        mime_type = _detect_image_mime_type(
            image_bytes,
            fallback=_guess_mime_type(uri, "image/png"),
        )
        return [
            {
                "inlineData": {
                    "mimeType": mime_type,
                    "data": base64.b64encode(image_bytes).decode("ascii"),
                }
            }
        ]

    return [
        {
            "fileData": {
                "mimeType": _guess_mime_type(uri, "image/png"),
                "fileUri": uri,
            }
        },
        {"text": uri},
    ]


def _build_video_parts_from_uri(uri: str) -> List[Dict[str, Any]]:
    return [
        {
            "fileData": {
                "mimeType": _guess_mime_type(uri, "video/mp4"),
                "fileUri": uri,
            }
        }
    ]


async def _build_gemini_parts_from_output(output: str) -> List[Dict[str, Any]]:
    if not output:
        return []

    image_matches = MARKDOWN_IMAGE_RE.findall(output)
    if image_matches:
        parts: List[Dict[str, Any]] = []
        for uri in image_matches:
            parts.extend(await _build_image_parts_from_uri(uri))
        return parts

    video_matches = HTML_VIDEO_RE.findall(output)
    if video_matches:
        parts: List[Dict[str, Any]] = []
        for uri in video_matches:
            parts.extend(_build_video_parts_from_uri(uri))
        return parts

    return [{"text": output}]


async def _build_gemini_success_payload(
    payload: Dict[str, Any],
    response_model: str,
) -> Dict[str, Any]:
    output = _extract_openai_message_content(payload)
    return {
        "candidates": [
            {
                "content": {
                    "role": "model",
                    "parts": await _build_gemini_parts_from_output(output),
                },
                "finishReason": "STOP",
                "index": 0,
            }
        ],
        "modelVersion": response_model,
    }


def _normalize_finish_reason(reason: Optional[str]) -> Optional[str]:
    if reason is None:
        return None
    mapping = {
        "stop": "STOP",
        "length": "MAX_TOKENS",
        "content_filter": "SAFETY",
    }
    return mapping.get(reason, "STOP")


async def _convert_openai_stream_chunk_to_gemini_event(
    payload: Dict[str, Any],
    response_model: str,
) -> Optional[str]:
    choices = payload.get("choices", [])
    if not choices:
        return None

    choice = choices[0]
    delta = choice.get("delta", {})
    text = delta.get("reasoning_content") or delta.get("content") or ""
    finish_reason = _normalize_finish_reason(choice.get("finish_reason"))

    candidate: Dict[str, Any] = {"index": choice.get("index", 0)}
    if text:
        candidate["content"] = {
            "role": "model",
            "parts": await _build_gemini_parts_from_output(text),
        }
    if finish_reason:
        candidate["finishReason"] = finish_reason

    if len(candidate) == 1:
        return None

    chunk = {
        "candidates": [candidate],
        "modelVersion": response_model,
    }
    return f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n"


@asynccontextmanager
async def _owned_generation_stream(
    normalized: NormalizedGenerationRequest,
    base_url_override: Optional[str] = None,
):
    handler = _ensure_generation_handler()
    stream = handler.handle_generation(
        model=normalized.model,
        prompt=normalized.prompt,
        images=normalized.images if normalized.images else None,
        stream=True,
        base_url_override=base_url_override,
        video_media_id=normalized.video_media_id,
        **({"client_key_id": normalized.client_key_id} if normalized.client_key_id else {}),
    )
    try:
        yield stream
    finally:
        await _close_owned_stream(stream)


async def _iterate_openai_stream(
    normalized: NormalizedGenerationRequest,
    base_url_override: Optional[str] = None,
):
    async with _owned_generation_stream(normalized, base_url_override) as stream:
        async for chunk in stream:
            if chunk.startswith("data: "):
                yield chunk
                continue

            payload = _parse_handler_result(chunk)
            yield f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"
    yield "data: [DONE]\n\n"


async def _iterate_gemini_stream(
    normalized: NormalizedGenerationRequest,
    response_model: str,
    base_url_override: Optional[str] = None,
):
    async with _owned_generation_stream(normalized, base_url_override) as stream:
        async for chunk in stream:
            if chunk.startswith("data: "):
                payload_text = chunk[6:].strip()
                if payload_text == "[DONE]":
                    continue
                payload = _parse_handler_result(payload_text)
                if "error" in payload:
                    yield (
                        f"data: {json.dumps(_build_gemini_error_payload(_get_error_status_code(payload), payload['error'].get('message', 'Generation failed')), ensure_ascii=False)}\n\n"
                    )
                    return

                event = await _convert_openai_stream_chunk_to_gemini_event(
                    payload,
                    response_model,
                )
                if event:
                    yield event
                continue

            payload = _parse_handler_result(chunk)
            if "error" in payload:
                yield (
                    f"data: {json.dumps(_build_gemini_error_payload(_get_error_status_code(payload), payload['error'].get('message', 'Generation failed')), ensure_ascii=False)}\n\n"
                )
                return

            event = await _convert_openai_stream_chunk_to_gemini_event(
                payload,
                response_model,
            )
            if event:
                yield event


@router.get("/v1/models")
async def list_models(api_key: str = Depends(verify_api_key_flexible)):
    """List available models."""
    visible = _model_filter(api_key)
    models = [
        {
            "id": model["id"],
            "object": "model",
            "owned_by": "flow2api",
            "description": model["description"],
        }
        for model in _get_openai_model_catalog()
        if visible(model["id"])
    ]
    for entry in await provider_chat.visible_models(api_key):
        models.append({"id": entry["id"], "object": "model", "owned_by": entry["owned_by"], "description": entry["description"]})

    return {"object": "list", "data": models}


@router.get("/v1/models/aliases")
async def list_model_aliases(api_key: str = Depends(verify_api_key_flexible)):
    """List simplified model aliases for generationConfig-based resolution."""
    visible = _model_filter(api_key)
    alias_models = [
        {
            "id": alias_id,
            "object": "model",
            "owned_by": "flow2api",
            "description": description,
            "is_alias": True,
        }
        for alias_id, description in get_base_model_aliases().items()
        if visible(alias_id)
    ]
    return {"object": "list", "data": alias_models}


@router.get("/v1beta/models")
@router.get("/models")
async def list_gemini_models(api_key: str = Depends(verify_api_key_flexible)):
    """List available models using Gemini-compatible response shape."""
    catalog = _get_gemini_model_catalog()
    visible = _model_filter(api_key)
    return {
        "models": [
            _build_gemini_model_resource(model_id, description)
            for model_id, description in catalog.items()
            if visible(model_id)
        ]
    }


@router.get("/v1beta/models/{model}")
@router.get("/models/{model}")
async def get_gemini_model(model: str, api_key: str = Depends(verify_api_key_flexible)):
    """Return a single model using Gemini-compatible response shape."""
    catalog = _get_gemini_model_catalog()
    description = catalog.get(model)
    if not description or not _model_filter(api_key)(model):
        return JSONResponse(
            status_code=404,
            content=_build_gemini_error_payload(404, f"Model not found: {model}"),
        )

    return _build_gemini_model_resource(model, description)


@router.post("/v1/chat/completions")
async def create_chat_completion(
    request: ChatCompletionRequest,
    raw_request: Request,
    api_key: str = Depends(verify_api_key_flexible),
):
    """OpenAI-compatible unified generation endpoint."""
    try:
        lease = _admit_client(api_key)
    except ClientLimitExceeded as exc:
        return _client_limit_response(exc)
    handed_off = False
    try:
        request_base_url = _get_request_base_url(raw_request)
        provider = provider_chat.match(request.model)
        if provider is not None:
            # A provider's model: it is answered by the provider and never reaches the Flow handler.
            provider_chat.authorize(api_key, request.model, provider)
            provider_body = await raw_request.json()
            provider_key_id = _client_key_id(api_key)
            if request.stream:
                response, handed_off = await provider_chat.answer_stream(
                    provider, provider_body, client_key_id=provider_key_id,
                    public_base=request_base_url, lease=lease,
                )
                return response
            return await provider_chat.answer_response(
                provider, provider_body, client_key_id=provider_key_id, public_base=request_base_url,
            )
        normalized = await _normalize_openai_request(
            request, request_base_url=request_base_url
        )
        _authorize_model(api_key, request.model, normalized.model)
        normalized.client_key_id = _client_key_id(api_key)
        if not normalized.prompt:
            raise HTTPException(status_code=400, detail="Prompt cannot be empty")

        if request.stream:
            rejected = await _ensure_generation_handler().admission_preflight(
                normalized.model
            )
            if rejected is not None:
                return _rejection_response(rejected)
            response = GenerationStreamingResponse(
                _iterate_openai_stream(normalized, request_base_url),
                media_type="text/event-stream",
                headers={
                    "Cache-Control": "no-cache",
                    "Connection": "keep-alive",
                    "X-Accel-Buffering": "no",
                },
                on_close=lease.release,
            )
            handed_off = True
            return response

        payload = _parse_handler_result(
            await _collect_non_stream_result(
                normalized.model,
                normalized.prompt,
                normalized.images,
                base_url_override=request_base_url,
                video_media_id=normalized.video_media_id,
                client_key_id=normalized.client_key_id,
            )
        )
        return _build_openai_json_response(payload)

    except ModelNotAllowed as exc:
        return _model_denied_response(exc)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
    finally:
        if not handed_off:
            lease.release()


@router.post("/v1beta/models/{model}:generateContent")
@router.post("/models/{model}:generateContent")
async def generate_content(
    model: str,
    request: GeminiGenerateContentRequest,
    raw_request: Request,
    api_key: str = Depends(verify_api_key_flexible),
):
    """Gemini official generateContent endpoint."""
    try:
        lease = _admit_client(api_key)
    except ClientLimitExceeded as exc:
        return _client_limit_response(exc, gemini=True)
    try:
        request_base_url = _get_request_base_url(raw_request)
        normalized = await _normalize_gemini_request(
            model, request, request_base_url=request_base_url
        )
        _authorize_model(api_key, model, normalized.model)
        normalized.client_key_id = _client_key_id(api_key)
        if not normalized.prompt:
            raise HTTPException(status_code=400, detail="Prompt cannot be empty")

        payload = _enrich_payload_with_direct_url(
            _parse_handler_result(
                await _collect_non_stream_result(
                    normalized.model,
                    normalized.prompt,
                    normalized.images,
                    base_url_override=request_base_url,
                    video_media_id=normalized.video_media_id,
                    client_key_id=normalized.client_key_id,
                )
            )
        )
        if "error" in payload:
            return _build_gemini_error_response_from_handler(payload)

        return JSONResponse(
            content=await _build_gemini_success_payload(payload, normalized.model)
        )

    except ModelNotAllowed as exc:
        return _model_denied_response(exc, gemini=True)
    except HTTPException as exc:
        return JSONResponse(
            status_code=exc.status_code,
            content=_build_gemini_error_payload(exc.status_code, str(exc.detail)),
        )
    except Exception as exc:
        return JSONResponse(
            status_code=500,
            content=_build_gemini_error_payload(500, str(exc)),
        )
    finally:
        lease.release()


@router.post("/v1beta/models/{model}:streamGenerateContent")
@router.post("/models/{model}:streamGenerateContent")
async def stream_generate_content(
    model: str,
    request: GeminiGenerateContentRequest,
    raw_request: Request,
    alt: Optional[str] = Query(None),
    api_key: str = Depends(verify_api_key_flexible),
):
    """Gemini official streamGenerateContent endpoint."""
    try:
        lease = _admit_client(api_key)
    except ClientLimitExceeded as exc:
        return _client_limit_response(exc, gemini=True)
    handed_off = False
    try:
        request_base_url = _get_request_base_url(raw_request)
        normalized = await _normalize_gemini_request(
            model, request, request_base_url=request_base_url
        )
        _authorize_model(api_key, model, normalized.model)
        normalized.client_key_id = _client_key_id(api_key)
        if not normalized.prompt:
            raise HTTPException(status_code=400, detail="Prompt cannot be empty")
        rejected = await _ensure_generation_handler().admission_preflight(
            normalized.model
        )
        if rejected is not None:
            return _rejection_response(rejected, gemini=True)

        response = GenerationStreamingResponse(
            _iterate_gemini_stream(normalized, normalized.model, request_base_url),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
            on_close=lease.release,
        )
        handed_off = True
        return response
    except ModelNotAllowed as exc:
        return _model_denied_response(exc, gemini=True)
    except HTTPException as exc:
        return JSONResponse(
            status_code=exc.status_code,
            content=_build_gemini_error_payload(exc.status_code, str(exc.detail)),
        )
    except Exception as exc:
        return JSONResponse(
            status_code=500,
            content=_build_gemini_error_payload(500, str(exc)),
        )
    finally:
        if not handed_off:
            lease.release()


@router.websocket("/captcha_ws")
async def captcha_websocket_endpoint(websocket: WebSocket):
    from ..core.logger import debug_logger

    api_key = (
        websocket.query_params.get("key")
        or websocket.query_params.get("api_key")
        or websocket.headers.get("x-goog-api-key")
        or ""
    ).strip()
    authorization = (websocket.headers.get("authorization") or "").strip()
    if authorization.lower().startswith("bearer "):
        api_key = authorization[7:].strip()

    if not api_key or not AuthManager.verify_api_key(api_key):
        await websocket.close(code=1008)
        return

    service = await ExtensionCaptchaService.get_instance()
    await service.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            await service.handle_message(websocket, data)
    except WebSocketDisconnect:
        service.disconnect(websocket)
    except Exception as e:
        debug_logger.log_error(f"WebSocket error: {e}")
        service.disconnect(websocket)
