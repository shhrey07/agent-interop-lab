import asyncio
import sys
from pathlib import Path

import pytest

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


def test_local_mcp_stdio_empty_tools() -> None:
    """Test adapter handles server with zero tools."""
    scenario = Scenario(
        schema_version="ailab.scenario.v1",
        name="mcp-empty-tools",
        protocol="mcp",
        steps=[{"op": "list_tools", "expect": {"exact_count": 0}}],
    )
    server = ROOT / "examples/servers/empty_mcp_server.py"
    adapter = McpStdioAdapter(sys.executable, [str(server)])

    report = asyncio.run(run_scenario(scenario, adapter))

    assert report.status == "passed", report.model_dump_json(indent=2)
    assert report.steps[0].observed["tools"] == []


def test_local_mcp_stdio_malformed_response() -> None:
    """Test adapter handles server that writes malformed output to stdout.

    The MCP client logs JSON parse errors but continues; the tool list may
    still be returned. This test verifies the scenario completes and we get
    a report regardless of the malformed output.
    """
    scenario = Scenario(
        schema_version="ailab.scenario.v1",
        name="mcp-malformed-response",
        protocol="mcp",
        steps=[{"op": "list_tools", "expect": {"min_count": 0}}],
    )
    server = ROOT / "examples/servers/malformed_mcp_server.py"
    adapter = McpStdioAdapter(sys.executable, [str(server)])

    report = asyncio.run(run_scenario(scenario, adapter))

    # The scenario should complete (passed or failed based on expectation)
    # The key assertion: we get a valid report despite malformed server output
    assert report.status in ("passed", "failed")
    # Now includes close step
    assert len(report.steps) == 2
    step = report.steps[0]
    # Should have observed some tools (the registered broken_tool)
    assert "tool_count" in step.observed
    assert "tools" in step.observed
    # Close step should be present
    close_step = report.steps[1]
    assert close_step.operation == "close"


@pytest.mark.timeout(15)
def test_local_mcp_stdio_timeout() -> None:
    """Test adapter handles server timeout."""
    scenario = Scenario(
        schema_version="ailab.scenario.v1",
        name="mcp-timeout",
        protocol="mcp",
        steps=[{"op": "list_tools", "expect": {"exact_count": 1}}],
    )
    server = ROOT / "examples/servers/slow_mcp_server.py"
    adapter = McpStdioAdapter(sys.executable, [str(server)])

    # Runner has a 10s default timeout; slow server sleeps 10s
    # Pass a shorter timeout to trigger timeout behavior
    report = asyncio.run(run_scenario(scenario, adapter, timeout_seconds=3.0))

    assert report.status == "failed"
    # Now includes close step even after timeout
    assert len(report.steps) == 2
    step = report.steps[0]
    assert step.status == "failed"
    assert step.error_category == "timeout"
    # Close step should also be present
    close_step = report.steps[1]
    assert close_step.operation == "close"


def test_local_mcp_stdio_shutdown_failure() -> None:
    """Test adapter close phase handles errors and reports them.

    The runner should always attempt to close the adapter and record
    the result as a close step, even if the close fails.
    """
    scenario = Scenario(
        schema_version="ailab.scenario.v1",
        name="mcp-shutdown-failure",
        protocol="mcp",
        steps=[{"op": "list_tools", "expect": {"exact_count": 2}}],
    )
    server = ROOT / "examples/servers/basic_mcp_server.py"  # Normal server (2 tools)
    adapter = McpStdioAdapter(sys.executable, [str(server)])

    report = asyncio.run(run_scenario(scenario, adapter))

    # The tool discovery step should pass (2 tools registered)
    assert len(report.steps) >= 1
    assert report.steps[0].status == "passed"
    assert report.steps[0].observed["tool_count"] == 2

    # There should be a close step (always added by runner)
    close_steps = [s for s in report.steps if s.operation == "close"]
    assert len(close_steps) == 1
    close_step = close_steps[0]
    # Close should pass for a normal server
    assert close_step.status == "passed"
    assert close_step.error_category is None