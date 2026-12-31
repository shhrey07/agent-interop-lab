from mcp.server import MCPServer

server = MCPServer("Agent Interop Lab Empty Server")

# No tools registered - empty result

if __name__ == "__main__":
    server.run(transport="stdio")