from __future__ import annotations

import json
from pathlib import Path

import pytest

from agent_interop_lab.adapters.mock import MockAdapter
from agent_interop_lab.models import Scenario
from agent_interop_lab.runner import run_scenario

SCENARIOS_DIR = Path(__file__).parent.parent / "examples" / "scenarios"
MOCK_FIXTURE = Path(__file__).parent / "fixtures" / "mock_tools.json"


def get_scenario_files() -> list[Path]:
    """Get all JSON scenario files."""
    return list(SCENARIOS_DIR.glob("*.json"))


@pytest.mark.parametrize("scenario_file", get_scenario_files(), ids=lambda p: p.stem)
def test_scenario_valid_json_schema(scenario_file: Path) -> None:
    """Test that each scenario file validates against the Pydantic model."""
    with open(scenario_file) as f:
        data = json.load(f)
    # This will raise if validation fails
    Scenario(**data)


@pytest.mark.parametrize("scenario_file", get_scenario_files(), ids=lambda p: p.stem)
def test_scenario_runs(scenario_file: Path) -> None:
    """Test that each scenario can be executed (mock adapter for local CI)."""
    with open(scenario_file) as f:
        data = json.load(f)

    scenario = Scenario(**data)

    # Use mock adapter for local CI (no external dependencies)
    adapter = MockAdapter(MOCK_FIXTURE)

    import asyncio
    report = asyncio.run(run_scenario(scenario, adapter))

    # Report should be valid
    assert report.scenario == scenario.name
    assert report.protocol == scenario.protocol
    assert report.status in ("passed", "failed")


def test_scenario_failing_expectation() -> None:
    """Test that a scenario with impossible expectation fails correctly."""
    scenario_file = SCENARIOS_DIR / "failing_expectation.json"
    with open(scenario_file) as f:
        data = json.load(f)

    scenario = Scenario(**data)
    adapter = MockAdapter(MOCK_FIXTURE)

    import asyncio
    report = asyncio.run(run_scenario(scenario, adapter))

    # Should fail because mock adapter has 2 tools, not 999
    assert report.status == "failed"
    assert len(report.steps) >= 1
    assert report.steps[0].status == "failed"
    assert report.steps[0].error_category == "assertion"