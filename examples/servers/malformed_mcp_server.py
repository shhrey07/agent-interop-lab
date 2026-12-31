import sys

from mcp.server import MCPServer

server = MCPServer("Agent Interop Lab Malformed Server")


# Override list_tools to write malformed output to stdout
original_list_tools = server.list_tools


async def malformed_list_tools():
    # Write invalid JSON to stdout before returning
    sys.stdout.write("NOT_VALID_JSON\n")
    sys.stdout.flush()
    return await original_list_tools()


server.list_tools = malformed_list_tools


@server.tool()
def broken_tool() -> str:
    """A tool that the server will respond to with malformed output."""
    return "this won't be returned properly"


if __name__ == "__main__":
    server.run(transport="stdio")