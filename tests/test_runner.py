import asyncio
from pathlib import Path

from agent_interop_lab.adapters.mock import MockAdapter
from agent_interop_lab.models import Scenario
from agent_interop_lab.runner import run_scenario

ROOT = Path(__file__).parents[1]

def test_basic_tool_discovery_passes() -> None:
    scenario = Scenario.model_validate_json((ROOT / "examples/scenarios/basic_tool_discovery.json").read_text())
    report = asyncio.run(run_scenario(scenario, MockAdapter(ROOT / "examples/fixtures/mock_server.json")))
    assert report.status == "passed"
    assert report.steps[0].observed["tool_count"] == 2

def test_exact_count_failure_is_reported() -> None:
    scenario = Scenario(schema_version="ailab.scenario.v1", name="wrong-count", protocol="mock",
                        steps=[{"op": "list_tools", "expect": {"exact_count": 3}}])
    report = asyncio.run(run_scenario(scenario, MockAdapter(ROOT / "examples/fixtures/mock_server.json")))
    assert report.status == "failed"
    assert "expected exactly 3" in report.steps[0].message
