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

def test_connection_failure_results_in_failed_report() -> None:
    """Empty results (connection failed) should yield failed status, not passed."""
    scenario = Scenario(schema_version="ailab.scenario.v1", name="conn-fail", protocol="mock",
                        steps=[{"op": "list_tools", "expect": {"exact_count": 1}}])
    # MockAdapter with a fixture that raises on connect would need custom impl;
    # we simulate by using a scenario with 0 steps after connect fails:
    # Here we just verify the runner logic directly: if results list is empty -> failed.
    from agent_interop_lab.runner import run_scenario
    from agent_interop_lab.adapters.base import ProtocolAdapter

    class FailingAdapter:
        protocol = "mock"
        async def connect(self) -> None:
            raise TimeoutError("boom")
        async def list_tools(self):
            return []
        async def close(self) -> None:
            return None

    report = asyncio.run(run_scenario(scenario, FailingAdapter(), timeout_seconds=0.01))
    assert report.status == "failed"
    assert len(report.steps) == 1
    assert report.steps[0].error_category == "timeout"

def test_close_failure_has_distinct_index() -> None:
    """Close step index should be len(steps)+1 so it's distinct from scenario steps."""
    scenario = Scenario(schema_version="ailab.scenario.v1", name="close-fail", protocol="mock",
                        steps=[{"op": "list_tools", "expect": {"exact_count": 1}}])

    class FailingCloseAdapter:
        protocol = "mock"
        async def connect(self) -> None:
            return None
        async def list_tools(self):
            return [{"name": "tool1"}]
        async def close(self) -> None:
            raise TimeoutError("close boom")

    report = asyncio.run(run_scenario(scenario, FailingCloseAdapter(), timeout_seconds=0.01))
    assert report.status == "failed"
    close_step = report.steps[-1]
    assert close_step.operation == "close"
    assert close_step.index == len(scenario.steps) + 1

def test_mock_adapter_validates_fixture_tools() -> None:
    import tempfile, json
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        json.dump({"tools": [{"name": "valid"}]}, f)
        f.flush()
        adapter = MockAdapter(Path(f.name))
        assert len(adapter._tools) == 1
    # invalid: not a list
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        json.dump({"tools": "not a list"}, f)
        f.flush()
        try:
            MockAdapter(Path(f.name))
            assert False, "should have raised"
        except TypeError as e:
            assert "tools array" in str(e) or "tools" in str(e)
    # invalid: item missing name
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        json.dump({"tools": [{"not_name": "oops"}]}, f)
        f.flush()
        try:
            MockAdapter(Path(f.name))
            assert False, "should have raised"
        except TypeError as e:
            assert "name" in str(e)
