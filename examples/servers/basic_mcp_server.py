import asyncio

from mcp.server import MCPServer

server = MCPServer("Agent Interop Lab Example")


@server.tool()
def search_docs(query: str) -> str:
    """Search the example documentation catalog."""
    return f"No documents matched: {query}"


@server.tool()
def get_status() -> dict[str, str]:
    """Return a deterministic example service status."""
    return {"status": "ok"}


async def main() -> None:
    await server.run(transport="stdio")


if __name__ == "__main__":
    asyncio.run(main())
