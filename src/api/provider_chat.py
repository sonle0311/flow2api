"""Answering chat completions with a provider instead of Flow.

routes.py and jobs.py call in here for a model that a provider owns; for any other model nothing here
runs. Both entry points keep the checks of the Flow path (client key limits and model access) and add the
request to the request log.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional, Tuple

from fastapi.responses import JSONResponse, Response

from ..core.auth import get_client_key_service
from ..core.request_context import client_key_id_var
from ..providers.base import Provider, ProviderError
from ..providers.muse import media_request_parts
from ..providers.registry import ProviderRegistry
from ..providers.request_log import RequestRecorder
from ..services.client_keys import ModelNotAllowed

registry = ProviderRegistry()
recorder: Optional[RequestRecorder] = None


def set_recorder(value: RequestRecorder) -> None:
    global recorder
    recorder = value


def match(model: str) -> Optional[Provider]:
    return registry.match(model)


def authorize(api_key: str, model: str, provider: Provider) -> None:
    """Raise ModelNotAllowed when a client key's allow-list excludes the model (same rules as Flow's)."""
    service = get_client_key_service()
    record = service.authenticate(api_key) if service is not None else None
    if record is not None and not service.model_allowed(record, (model,), provider.media_type(model)):
        raise ModelNotAllowed(model)


async def visible_models(api_key: str) -> List[Dict[str, str]]:
    """Provider models for /v1/models, limited to what the key may use."""
    service = get_client_key_service()
    record = service.authenticate(api_key) if service is not None else None
    models: List[Dict[str, str]] = []
    for provider in registry.all():
        if not provider.enabled():
            continue
        for entry in await provider.list_models():
            if record is None or service.model_allowed(record, (entry["id"],), provider.media_type(entry["id"])):
                models.append({"id": entry["id"], "description": entry["description"], "owned_by": provider.name})
    return models


def _error_response(exc: ProviderError) -> JSONResponse:
    headers = {"Retry-After": str(exc.retry_after)} if exc.retry_after is not None else None
    return JSONResponse(status_code=exc.status_code, content=exc.body(), headers=headers)


def _content_of(payload: Dict[str, Any]) -> str:
    try:
        return str(payload["choices"][0]["message"].get("content") or "")
    except (KeyError, IndexError, TypeError, AttributeError):
        return ""


def _begin(provider: Provider, body: Dict[str, Any], client_key_id: int):
    model = str(body.get("model") or "")
    prompt, _ = media_request_parts(body)
    client_key_id_var.set(client_key_id)
    return recorder.start(kind=provider.media_type(model), model=model, prompt=prompt, client_key_id=client_key_id)


async def answer(provider: Provider, body: Dict[str, Any], *, client_key_id: int, public_base: Optional[str]) -> Tuple[Dict[str, Any], int]:
    """A complete answer: ``(body, status code)``. Errors come back as an error body, never as an exception."""
    recorded = await _begin(provider, body, client_key_id)
    try:
        payload = await provider.complete(body, public_base=public_base)
    except ProviderError as exc:
        await recorded.finish(status_code=exc.status_code, error=exc.body()["error"])
        return exc.body(), exc.status_code
    await recorded.finish(status_code=200, content=_content_of(payload))
    return payload, 200


async def answer_response(provider: Provider, body: Dict[str, Any], *, client_key_id: int, public_base: Optional[str]) -> Response:
    payload, status = await answer(provider, body, client_key_id=client_key_id, public_base=public_base)
    headers = None
    if status != 200 and payload.get("error", {}).get("retry_after") is not None:
        headers = {"Retry-After": str(payload["error"]["retry_after"])}
    return JSONResponse(status_code=status, content=payload, headers=headers)


async def job_result(provider: Provider, body: Dict[str, Any], *, client_key_id: int, public_base: Optional[str]) -> str:
    """The text a job stores: the chat completion, or the error object."""
    payload, _ = await answer(provider, body, client_key_id=client_key_id, public_base=public_base)
    return json.dumps(payload, ensure_ascii=False)


async def answer_stream(provider: Provider, body: Dict[str, Any], *, client_key_id: int, public_base: Optional[str], lease) -> Tuple[Response, bool]:
    """A streamed answer. Returns ``(response, handed_off)``: when handed off, the response releases the lease."""
    from .routes import GenerationStreamingResponse  # routes imports this module

    recorded = await _begin(provider, body, client_key_id)
    events = provider.stream(body, public_base=public_base)
    try:
        first = await events.__anext__()
    except StopAsyncIteration:
        first = None
    except ProviderError as exc:
        await recorded.finish(status_code=exc.status_code, error=exc.body()["error"])
        return _error_response(exc), False

    async def iterate():
        content: List[str] = []
        failure: Optional[Dict[str, Any]] = None
        finished = False
        try:
            lines = [first] if first is not None else []
            async for line in _chain(lines, events):
                if line.startswith("data: ") and "[DONE]" not in line:
                    try:
                        chunk = json.loads(line[6:])
                    except ValueError:
                        chunk = None
                    if isinstance(chunk, dict):
                        if isinstance(chunk.get("error"), dict):
                            failure = chunk["error"]
                        elif sum(map(len, content)) < 2000:
                            for choice in chunk.get("choices") or []:
                                text = (choice.get("delta") or {}).get("content")
                                if isinstance(text, str):
                                    content.append(text)
                yield line
            finished = True
        except ProviderError as exc:
            failure = exc.body()["error"]
            yield f"data: {json.dumps(exc.body(), ensure_ascii=False)}\n\n"
            yield "data: [DONE]\n\n"
            finished = True
        finally:
            await events.aclose()
            if failure is not None:
                await recorded.finish(status_code=int(failure.get("status_code") or 502), error=failure)
            elif finished:
                await recorded.finish(status_code=200, content="".join(content))
            else:
                await recorded.finish(status_code=499, error={"message": "The client closed the connection.", "code": "client_closed"})

    response = GenerationStreamingResponse(
        iterate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive", "X-Accel-Buffering": "no"},
        on_close=lease.release,
    )
    return response, True


async def _chain(first: List[str], rest):
    for line in first:
        yield line
    async for line in rest:
        yield line
