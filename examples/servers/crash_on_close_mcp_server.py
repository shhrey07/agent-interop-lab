import asyncio
import os

from mcp.server import MCPServer

server = MCPServer("Agent Interop Lab Crash-on-Close Server")


@server.tool()
def normal_tool() -> str:
    """A normal tool that works fine."""
    return "normal response"


if __name__ == "__main__":
    # Start a background task that kills the process after a short delay
    # This simulates the server crashing during/after the run
    async def kill_after_delay():
        await asyncio.sleep(0.5)
        os._exit(1)

    loop = asyncio.get_event_loop()
    loop.create_task(kill_after_delay())
    server.run(transport="stdio")