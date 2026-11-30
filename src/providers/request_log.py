"""Provider requests in the same request log as Flow's, so the Logs page shows both."""

from __future__ import annotations

import json
import time
from typing import Any, Dict, Optional

from ..core.database import PROMPT_EXCERPT_CHARS
from ..core.models import RequestLog
from ..core.request_context import job_id_var

CONTENT_EXCERPT_CHARS = 2000


def _excerpt(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[:limit] + "...(truncated)"


class RequestRecorder:
    """One log row per request: written as running (102) when it starts, finished when it ends.

    Logging must never fail a request, so every database error is swallowed.
    """

    def __init__(self, db, provider: str):
        self.db = db
        self.provider = provider

    async def start(self, *, kind: str, model: str, prompt: str, client_key_id: int) -> "Recorded":
        recorded = Recorded(self, kind=kind, model=model, prompt=prompt, client_key_id=client_key_id)
        try:
            recorded.log_id = await self.db.add_request_log(RequestLog(
                token_id=None, operation=recorded.operation,
                request_body=json.dumps({"model": model, "prompt": _excerpt(prompt, CONTENT_EXCERPT_CHARS)}, ensure_ascii=False),
                response_body=json.dumps({"status": "processing", "provider": self.provider}),
                status_code=102, duration=0, status_text="started", progress=0,
                model=model, prompt_excerpt=" ".join(prompt.split())[:PROMPT_EXCERPT_CHARS],
                client_key_id=client_key_id or None, job_id=job_id_var.get(),
            ))
        except Exception:  # noqa: BLE001
            recorded.log_id = None
        return recorded


class Recorded:
    def __init__(self, recorder: RequestRecorder, *, kind: str, model: str, prompt: str, client_key_id: int):
        self.recorder = recorder
        self.operation = f"{recorder.provider}_{kind}"
        self.model = model
        self.prompt = prompt
        self.client_key_id = client_key_id
        self.log_id: Optional[int] = None
        self.started = time.monotonic()

    async def finish(self, *, status_code: int, content: str = "", error: Optional[Dict[str, Any]] = None) -> None:
        if self.log_id is None:
            return
        elapsed = time.monotonic() - self.started
        body: Dict[str, Any] = {
            "status": "success" if status_code == 200 else "failed",
            "provider": self.recorder.provider,
            "model": self.model,
            "performance": {"total_ms": int(elapsed * 1000), "provider_ms": int(elapsed * 1000)},
        }
        if content:
            body["content"] = _excerpt(content, CONTENT_EXCERPT_CHARS)
        if error:
            body["error"] = error
        try:
            await self.recorder.db.update_request_log(
                self.log_id,
                operation=self.operation, request_body=json.dumps({"model": self.model, "prompt": _excerpt(self.prompt, CONTENT_EXCERPT_CHARS)}, ensure_ascii=False),
                response_body=json.dumps(body, ensure_ascii=False),
                status_code=status_code, duration=round(elapsed, 3),
                status_text="completed" if status_code == 200 else "failed",
                progress=100 if status_code == 200 else 0,
                model=self.model, prompt_excerpt=" ".join(self.prompt.split())[:PROMPT_EXCERPT_CHARS],
                client_key_id=self.client_key_id or None, job_id=job_id_var.get(),
            )
        except Exception:  # noqa: BLE001
            return
