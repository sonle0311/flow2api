"""Settings of the providers, in their own table so nothing else in the database is touched."""

from __future__ import annotations

import json
from typing import Any, Dict, Optional
from urllib.parse import urlsplit


class ProviderSettingsStore:
    """``enabled`` plus a JSON object of settings per provider, cached in memory."""

    def __init__(self, db):
        self.db = db
        self._rows: Dict[str, Dict[str, Any]] = {}
        self._ready = False

    async def load(self) -> None:
        async with self.db._connect(write=True) as conn:
            await conn.execute(
                "CREATE TABLE IF NOT EXISTS provider_settings ("
                "provider TEXT PRIMARY KEY, enabled INTEGER NOT NULL DEFAULT 0, config TEXT NOT NULL DEFAULT '{}')"
            )
            await conn.commit()
            rows = await (await conn.execute("SELECT provider, enabled, config FROM provider_settings")).fetchall()
        self._rows = {}
        for provider, enabled, config in rows:
            try:
                parsed = json.loads(config or "{}")
            except ValueError:
                parsed = {}
            self._rows[provider] = {"enabled": bool(enabled), "config": parsed if isinstance(parsed, dict) else {}}
        self._ready = True

    def get(self, provider: str) -> Dict[str, Any]:
        """``{"enabled": bool, "config": {...}}``; a provider never saved is disabled with no settings."""
        row = self._rows.get(provider) or {"enabled": False, "config": {}}
        return {"enabled": row["enabled"], "config": dict(row["config"])}

    async def save(self, provider: str, *, enabled: Optional[bool] = None, config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Replace the settings that are given; the rest stay as they were."""
        current = self.get(provider)
        if enabled is not None:
            current["enabled"] = bool(enabled)
        if config is not None:
            current["config"] = config
        async with self.db._connect(write=True) as conn:
            await conn.execute(
                "INSERT INTO provider_settings (provider, enabled, config) VALUES (?, ?, ?) "
                "ON CONFLICT(provider) DO UPDATE SET enabled = excluded.enabled, config = excluded.config",
                (provider, int(current["enabled"]), json.dumps(current["config"], ensure_ascii=False)),
            )
            await conn.commit()
        self._rows[provider] = current
        return self.get(provider)


def validate_base_url(value: Any) -> str:
    """An http(s) server root without credentials, query or fragment, and without a trailing slash."""
    url = str(value or "").strip()
    parsed = urlsplit(url)
    if (
        len(url) > 500
        or parsed.scheme not in {"http", "https"}
        or not parsed.hostname
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("base_url must be an http(s) address without credentials, query or fragment")
    return url.rstrip("/")
