from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class MockAdapter:
    """Deterministic local adapter for runner development."""

    protocol = "mock"

    def __init__(self, fixture_path: Path) -> None:
        payload = json.loads(fixture_path.read_text(encoding="utf-8"))
        tools = payload.get("tools")
        if not isinstance(tools, list):
            raise TypeError("fixture must contain a 'tools' array")
        self._tools: list[dict[str, Any]] = tools

    async def connect(self) -> None:
        return None

    async def list_tools(self) -> list[dict[str, Any]]:
        return self._tools

    async def close(self) -> None:
        return None
