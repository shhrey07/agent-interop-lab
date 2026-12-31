from __future__ import annotations

from typing import Any

from mcp import Client, StdioServerParameters


class McpStdioAdapter:
    """Read-only MCP adapter for a locally launched stdio server."""

    protocol = "mcp"

    def __init__(self, command: str, args: list[str] | None = None) -> None:
        self._server = StdioServerParameters(command=command, args=args or [])
        self._client: Client | None = None

    async def connect(self) -> None:
        if self._client is not None:
            raise RuntimeError("MCP adapter is already connected")
        client = Client(self._server)
        await client.__aenter__()
        self._client = client

    async def list_tools(self) -> list[dict[str, Any]]:
        if self._client is None:
            raise RuntimeError("MCP adapter is not connected")
        result = await self._client.list_tools()
        return [tool.model_dump(mode="json", by_alias=True, exclude_none=True) for tool in result.tools]

    async def close(self) -> None:
        client, self._client = self._client, None
        if client is not None:
            await client.__aexit__(None, None, None)
