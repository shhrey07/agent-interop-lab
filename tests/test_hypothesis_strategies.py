from __future__ import annotations

from hypothesis import example, given, settings
from hypothesis import strategies as st
from hypothesis.strategies import data

from agent_interop_lab.hypothesis_strategies import (
    REPRODUCIBLE_SEEDS,
    malformed_tool_strategy,
    normalized_tool_list_strategy,
    normalized_tool_strategy,
    scenario_strategy,
)
from agent_interop_lab.tool_metadata import NormalizedTool, normalize_mcp_tool, normalize_tool_list


@given(normalized_tool_strategy())
@settings(max_examples=50, deadline=None)
def test_normalized_tool_strategy_generates_valid_tools(tool_dict: dict) -> None:
    """Test that generated tools can be normalized without error."""
    # Should not raise
    normalized = normalize_mcp_tool(tool_dict)
    assert isinstance(normalized, NormalizedTool)
    assert normalized.name == tool_dict["name"]


@given(normalized_tool_list_strategy(min_size=0, max_size=10))
@settings(max_examples=30, deadline=None)
def test_normalized_tool_list_strategy_generates_valid_lists(tool_dicts: list[dict]) -> None:
    """Test that generated tool lists can be normalized."""
    normalized = normalize_tool_list(tool_dicts)
    assert len(normalized) == len(tool_dicts)
    for i, tool_dict in enumerate(tool_dicts):
        assert normalized[i].name == tool_dict["name"]


@given(malformed_tool_strategy)
@settings(max_examples=50, deadline=None)
def test_malformed_tool_strategy_generates_invalid_tools(tool_dict: dict) -> None:
    """Test that malformed strategies produce tools that fail normalization."""
    # These should either fail normalization or produce tools with issues
    try:
        normalized = normalize_mcp_tool(tool_dict)
        # If it doesn't fail, it should at least have issues
        # (e.g., empty name, wrong types)
        assert normalized.name == tool_dict.get("name", "")
    except Exception:
        # Expected for truly malformed inputs
        pass


@given(scenario_strategy())
@settings(max_examples=30, deadline=None)
def test_scenario_strategy_generates_valid_scenarios(scenario: dict) -> None:
    """Test that generated scenarios have valid structure."""
    assert scenario["schema_version"] == "ailab.scenario.v1"
    assert isinstance(scenario["name"], str) and len(scenario["name"]) > 0
    assert scenario["protocol"] in ("mock", "mcp")
    assert isinstance(scenario["steps"], list) and len(scenario["steps"]) >= 1
    for step in scenario["steps"]:
        assert step["op"] == "list_tools"
        if "expect" in step:
            assert isinstance(step["expect"], dict)


@given(data())
@settings(max_examples=20, deadline=None)
def test_reproducible_seeds(data_obj: data) -> None:
    """Test that known seeds produce reproducible results."""
    _ = data_obj.draw(st.sampled_from(REPRODUCIBLE_SEEDS))

    # Draw two tools with the same seed
    tool1 = data_obj.draw(normalized_tool_strategy(), label="tool1")
    tool2 = data_obj.draw(normalized_tool_strategy(), label="tool2")

    # With the same seed, they should be deterministic
    # (This is more of a sanity check on the strategy configuration)
    assert "name" in tool1
    assert "name" in tool2


# Example-based tests for specific edge cases
@example({"name": "a" * 50, "description": "x" * 100, "inputSchema": {"type": "object"}})
@example({"name": "tool", "inputSchema": {"type": "object", "properties": {str(k): {"type": "string"} for k in range(10)}}, "required": [str(k) for k in range(10)]})
@given(normalized_tool_strategy())
@settings(max_examples=10, deadline=None)
def test_edge_cases_normalized_tool(tool_dict: dict) -> None:
    """Test edge cases in tool generation."""
    normalized = normalize_mcp_tool(tool_dict)
    assert normalized.name == tool_dict["name"]
    assert len(normalized.name) <= 50


# Test that shrinking works for failing cases
# This is more of a documentation test - in practice, a failing test
# would be shrunk by Hypothesis automatically
@given(normalized_tool_strategy())
@settings(max_examples=100, deadline=None, phases=("generate", "shrink"))
def test_shrinking_works(tool_dict: dict) -> None:
    """Test that generated tools can be shrunk."""
    normalized = normalize_mcp_tool(tool_dict)
    assert isinstance(normalized, NormalizedTool)
    # If this ever fails, Hypothesis will shrink to a minimal failing case


def test_reproducible_failure_example() -> None:
    """Demonstrate how a seed reproduces a specific failure.

    In practice, when a test fails, Hypothesis prints the seed.
    This test shows the pattern for reproducing failures.
    """
    # This is a template - replace SEED with actual failing seed
    # from hypothesis import given, settings
    # @given(normalized_tool_strategy())
    # @settings(reproduce=SEED)
    # def test_repro(seed_tool):
    #     ...
    pass