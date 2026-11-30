"""The contract between the gateway and a provider."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, AsyncIterator, Callable, Dict, List, Optional, Set

ProgressCallback = Callable[[int], None]


class ProviderError(Exception):
    """A provider could not answer. Carries what the client should see."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int = 502,
        error_type: str = "upstream_error",
        code: str = "provider_error",
        retry_after: Optional[int] = None,
    ):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_type = error_type
        self.code = code
        self.retry_after = retry_after

    def body(self) -> Dict[str, Any]:
        error: Dict[str, Any] = {
            "message": self.message,
            "type": self.error_type,
            "code": self.code,
            "status_code": self.status_code,
        }
        if self.retry_after is not None:
            error["retry_after"] = self.retry_after
        return {"error": error}


class Provider(ABC):
    name: str = "provider"

    @abstractmethod
    def enabled(self) -> bool:
        """True when requests for this provider's models should be answered."""

    @abstractmethod
    def owns(self, model: str) -> bool:
        """True when ``model`` is one of this provider's models and the provider is enabled."""

    @abstractmethod
    def media_type(self, model: str) -> str:
        """``chat``, ``image`` or ``video``: what the model produces (used by per-key model access)."""

    @abstractmethod
    def known_models(self) -> Set[str]:
        """Model ids that may appear in a client key's allow-list."""

    def studio_contracts(self) -> List[Dict[str, Any]]:
        """Parameter contracts (same shape as the Flow ones) for the console Studio; empty when disabled."""
        return []

    @abstractmethod
    async def list_models(self) -> List[Dict[str, str]]:
        """Models to list on /v1/models: ``{"id", "description"}``. Never raises."""

    @abstractmethod
    async def complete(
        self,
        body: Dict[str, Any],
        *,
        public_base: Optional[str],
        on_progress: Optional[ProgressCallback] = None,
    ) -> Dict[str, Any]:
        """Answer a chat completion request body with an OpenAI ``chat.completion`` object."""

    @abstractmethod
    def stream(self, body: Dict[str, Any], *, public_base: Optional[str]) -> AsyncIterator[str]:
        """Answer with Server-Sent-Event lines (``data: ...\\n\\n``), ending with ``data: [DONE]``."""

    async def close(self) -> None:
        """Release connections."""
