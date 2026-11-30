"""Which provider answers a model."""

from __future__ import annotations

from typing import Dict, List, Optional, Set

from .base import Provider


class ProviderRegistry:
    def __init__(self) -> None:
        self._providers: Dict[str, Provider] = {}

    def register(self, provider: Provider) -> None:
        self._providers[provider.name] = provider

    def get(self, name: str) -> Optional[Provider]:
        return self._providers.get(name)

    def all(self) -> List[Provider]:
        return list(self._providers.values())

    def match(self, model: str) -> Optional[Provider]:
        """The enabled provider that owns ``model``, or None (the request is for Flow)."""
        for provider in self._providers.values():
            if provider.owns(model):
                return provider
        return None

    def known_models(self) -> Set[str]:
        names: Set[str] = set()
        for provider in self._providers.values():
            names |= provider.known_models()
        return names

    async def close(self) -> None:
        for provider in self._providers.values():
            await provider.close()
