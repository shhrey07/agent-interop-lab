from __future__ import annotations

from typing import Any, Protocol


class ProtocolAdapter(Protocol):
    """Normalized lifecycle and tool-discovery contract for the runner."""

    protocol: str

    async def connect(self) -> None: ...
    async def list_tools(self) -> list[dict[str, Any]]: ...
    async def close(self) -> None: ...
