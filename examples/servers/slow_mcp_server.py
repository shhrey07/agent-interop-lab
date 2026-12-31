import asyncio

from mcp.server import MCPServer

server = MCPServer("Agent Interop Lab Slow Server")


@server.tool()
async def slow_tool() -> str:
    """A tool that takes a long time to respond."""
    await asyncio.sleep(10)  # Longer than our test timeout
    return "slow response"


# Override list_tools to be slow
original_list_tools = server.list_tools


async def slow_list_tools():
    await asyncio.sleep(10)  # Slow to list tools
    return await original_list_tools()


server.list_tools = slow_list_tools

if __name__ == "__main__":
    server.run(transport="stdio")