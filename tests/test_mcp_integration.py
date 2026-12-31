import asyncio
import sys
from pathlib import Path

from agent_interop_lab.adapters.mcp_stdio import McpStdioAdapter
from agent_interop_lab.models import Scenario
from agent_interop_lab.runner import run_scenario

ROOT = Path(__file__).parents[1]


def test_local_mcp_stdio_tool_discovery() -> None:
    scenario = Scenario(
        schema_version="ailab.scenario.v1",
        name="mcp-tool-discovery-integration",
        protocol="mcp",
        steps=[{"op": "list_tools", "expect": {"exact_count": 2}}],
    )
    server = ROOT / "examples/servers/basic_mcp_server.py"
    adapter = McpStdioAdapter(sys.executable, [str(server)])

    report = asyncio.run(run_scenario(scenario, adapter))

    assert report.status == "passed", report.model_dump_json(indent=2)
    names = {tool["name"] for tool in report.steps[0].observed["tools"]}
    assert names == {"search_docs", "get_status"}
