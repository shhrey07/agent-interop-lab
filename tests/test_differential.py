from __future__ import annotations

from agent_interop_lab.differential import (
    DifferenceCategory,
    DifferenceSeverity,
    compare_reports,
)
from agent_interop_lab.models import RunReport, StepResult


def make_report(
    scenario: str,
    status: str,
    steps: list[StepResult],
    environment: dict[str, str] | None = None,
) -> RunReport:
    """Helper to create a RunReport."""
    return RunReport(
        scenario=scenario,
        protocol="mcp",
        status=status,
        steps=steps,
        environment=environment or {"runner": "agent-interop-lab/0.1.0"},
    )


def make_step(
    index: int,
    status: str,
    tools: list[dict] | None = None,
    error_category: str | None = None,
) -> StepResult:
    """Helper to create a StepResult."""
    observed = {"tool_count": len(tools), "tools": tools} if tools is not None else {}
    return StepResult(
        index=index,
        operation="list_tools",
        status=status,
        observed=observed,
        message="" if status == "passed" else "failed",
        error_category=error_category,
    )


def test_identical_reports_no_differences() -> None:
    """Test that identical reports produce no differences."""
    tools = [
        {"name": "search", "description": "Search docs", "inputSchema": {"type": "object"}},
    ]
    step = make_step(0, "passed", tools)
    report_a = make_report("test", "passed", [step])
    report_b = make_report("test", "passed", [step])

    diff_report = compare_reports(report_a, report_b, "adapter_a", "adapter_b")

    assert diff_report.is_compatible
    assert not diff_report.has_semantic_differences
    assert not diff_report.has_metadata_differences
    assert len(diff_report.differences) == 0


def test_report_status_difference_is_semantic() -> None:
    """Test that different report statuses are semantic differences."""
    step = make_step(0, "passed")
    report_a = make_report("test", "passed", [step])
    report_b = make_report("test", "failed", [step])

    diff_report = compare_reports(report_a, report_b, "a", "b")

    assert not diff_report.is_compatible
    assert diff_report.has_semantic_differences
    assert len(diff_report.differences) == 1
    assert diff_report.differences[0].category == DifferenceCategory.REPORT_STATUS
    assert diff_report.differences[0].severity == DifferenceSeverity.SEMANTIC


def test_tool_presence_difference_is_semantic() -> None:
    """Test that missing/extra tools are semantic differences."""
    step_a = make_step(0, "passed", [{"name": "tool_a", "inputSchema": {"type": "object"}}])
    step_b = make_step(0, "passed", [{"name": "tool_b", "inputSchema": {"type": "object"}}])
    report_a = make_report("test", "passed", [step_a])
    report_b = make_report("test", "passed", [step_b])

    diff_report = compare_reports(report_a, report_b, "a", "b")

    assert not diff_report.is_compatible
    assert diff_report.has_semantic_differences
    # Should have two semantic differences: tool_a missing in b, tool_b missing in a
    semantic_diffs = [d for d in diff_report.differences if d.severity == DifferenceSeverity.SEMANTIC]
    assert len(semantic_diffs) == 2


def test_input_schema_difference_is_semantic() -> None:
    """Test that inputSchema differences are semantic."""
    tools_a = [{"name": "tool", "inputSchema": {"type": "object", "properties": {"a": {"type": "string"}}, "required": ["a"]}}]
    tools_b = [{"name": "tool", "inputSchema": {"type": "object", "properties": {"b": {"type": "string"}}, "required": ["b"]}}]
    step_a = make_step(0, "passed", tools_a)
    step_b = make_step(0, "passed", tools_b)
    report_a = make_report("test", "passed", [step_a])
    report_b = make_report("test", "passed", [step_b])

    diff_report = compare_reports(report_a, report_b, "a", "b")

    assert not diff_report.is_compatible
    assert diff_report.has_semantic_differences
    schema_diffs = [d for d in diff_report.differences if d.category == DifferenceCategory.TOOL_INPUT_SCHEMA]
    assert len(schema_diffs) == 1
    assert schema_diffs[0].severity == DifferenceSeverity.SEMANTIC


def test_description_difference_is_metadata() -> None:
    """Test that description differences are metadata (allowed by default)."""
    tools_a = [{"name": "tool", "description": "Description A", "inputSchema": {"type": "object"}}]
    tools_b = [{"name": "tool", "description": "Description B", "inputSchema": {"type": "object"}}]
    step_a = make_step(0, "passed", tools_a)
    step_b = make_step(0, "passed", tools_b)
    report_a = make_report("test", "passed", [step_a])
    report_b = make_report("test", "passed", [step_b])

    diff_report = compare_reports(report_a, report_b, "a", "b")

    assert diff_report.is_compatible  # Should be compatible because description is allowed
    assert diff_report.has_metadata_differences
    desc_diffs = [d for d in diff_report.differences if d.category == DifferenceCategory.TOOL_DESCRIPTION]
    assert len(desc_diffs) == 1
    assert desc_diffs[0].severity == DifferenceSeverity.METADATA
    assert desc_diffs[0].allowed  # Should be marked as allowed by default


def test_extension_difference_is_metadata() -> None:
    """Test that extension field differences are metadata (allowed by default)."""
    tools_a = [{"name": "tool", "inputSchema": {"type": "object"}, "x_custom": "value_a"}]
    tools_b = [{"name": "tool", "inputSchema": {"type": "object"}, "x_custom": "value_b"}]
    step_a = make_step(0, "passed", tools_a)
    step_b = make_step(0, "passed", tools_b)
    report_a = make_report("test", "passed", [step_a])
    report_b = make_report("test", "passed", [step_b])

    diff_report = compare_reports(report_a, report_b, "a", "b")

    assert diff_report.is_compatible
    ext_diffs = [d for d in diff_report.differences if d.category == DifferenceCategory.TOOL_EXTENSION]
    assert len(ext_diffs) == 1
    assert ext_diffs[0].severity == DifferenceSeverity.METADATA
    assert ext_diffs[0].allowed


def test_environment_difference_is_metadata() -> None:
    """Test that environment differences are metadata (allowed by default)."""
    step = make_step(0, "passed")
    report_a = make_report("test", "passed", [step], {"runner": "a", "version": "1.0"})
    report_b = make_report("test", "passed", [step], {"runner": "b", "version": "2.0"})

    diff_report = compare_reports(report_a, report_b, "a", "b")

    assert diff_report.is_compatible
    env_diffs = [d for d in diff_report.differences if d.category == DifferenceCategory.ENVIRONMENT]
    assert len(env_diffs) == 2
    for d in env_diffs:
        assert d.severity == DifferenceSeverity.METADATA
        assert d.allowed


def test_step_error_category_difference_is_metadata() -> None:
    """Test that different error categories for failed steps are metadata."""
    step_a = make_step(0, "failed", error_category="timeout")
    step_b = make_step(0, "failed", error_category="transport")
    report_a = make_report("test", "failed", [step_a])
    report_b = make_report("test", "failed", [step_b])

    diff_report = compare_reports(report_a, report_b, "a", "b")

    assert diff_report.is_compatible  # Both failed, different category is metadata
    cat_diffs = [d for d in diff_report.differences if d.category == DifferenceCategory.STEP_ERROR_CATEGORY]
    assert len(cat_diffs) == 1
    assert cat_diffs[0].severity == DifferenceSeverity.METADATA
    assert cat_diffs[0].allowed


def test_step_status_difference_is_semantic() -> None:
    """Test that different step statuses are semantic."""
    step_a = make_step(0, "passed")
    step_b = make_step(0, "failed", error_category="assertion")
    report_a = make_report("test", "passed", [step_a])
    report_b = make_report("test", "failed", [step_b])

    diff_report = compare_reports(report_a, report_b, "a", "b")

    assert not diff_report.is_compatible
    status_diffs = [d for d in diff_report.differences if d.category == DifferenceCategory.STEP_STATUS]
    assert len(status_diffs) == 1
    assert status_diffs[0].severity == DifferenceSeverity.SEMANTIC


def test_missing_step_is_semantic() -> None:
    """Test that missing steps are semantic differences."""
    step_a = make_step(0, "passed")
    step_b = make_step(0, "passed")
    step_c = make_step(1, "passed")
    report_a = make_report("test", "passed", [step_a])
    report_b = make_report("test", "passed", [step_b, step_c])

    diff_report = compare_reports(report_a, report_b, "a", "b")

    assert not diff_report.is_compatible
    missing_diffs = [d for d in diff_report.differences if "presence" in d.path]
    assert len(missing_diffs) == 1
    assert missing_diffs[0].severity == DifferenceSeverity.SEMANTIC


def test_output_schema_difference_is_semantic() -> None:
    """Test that outputSchema differences are semantic."""
    tools_a = [{"name": "tool", "inputSchema": {"type": "object"}, "outputSchema": {"type": "object", "properties": {"a": {"type": "string"}}}}]
    tools_b = [{"name": "tool", "inputSchema": {"type": "object"}, "outputSchema": {"type": "object", "properties": {"b": {"type": "string"}}}}]
    step_a = make_step(0, "passed", tools_a)
    step_b = make_step(0, "passed", tools_b)
    report_a = make_report("test", "passed", [step_a])
    report_b = make_report("test", "passed", [step_b])

    diff_report = compare_reports(report_a, report_b, "a", "b")

    assert not diff_report.is_compatible
    schema_diffs = [d for d in diff_report.differences if d.category == DifferenceCategory.TOOL_OUTPUT_SCHEMA]
    assert len(schema_diffs) == 1
    assert schema_diffs[0].severity == DifferenceSeverity.SEMANTIC


def test_custom_ignore_rules() -> None:
    """Test that custom ignore rules can override defaults."""
    # Make description difference NOT allowed
    custom_rules = {
        (DifferenceCategory.TOOL_DESCRIPTION, "*"): False,
    }
    tools_a = [{"name": "tool", "description": "A", "inputSchema": {"type": "object"}}]
    tools_b = [{"name": "tool", "description": "B", "inputSchema": {"type": "object"}}]
    step_a = make_step(0, "passed", tools_a)
    step_b = make_step(0, "passed", tools_b)
    report_a = make_report("test", "passed", [step_a])
    report_b = make_report("test", "passed", [step_b])

    diff_report = compare_reports(report_a, report_b, "a", "b", ignore_rules=custom_rules)

    assert not diff_report.is_compatible  # Now description difference is semantic
    desc_diffs = [d for d in diff_report.differences if d.category == DifferenceCategory.TOOL_DESCRIPTION]
    assert len(desc_diffs) == 1
    assert desc_diffs[0].severity == DifferenceSeverity.SEMANTIC
    assert not desc_diffs[0].allowed


def test_summary_counts() -> None:
    """Test the summary property."""
    tools_a = [
        {"name": "tool1", "description": "A", "inputSchema": {"type": "object"}},
        {"name": "tool2", "inputSchema": {"type": "object"}},  # missing in b
    ]
    tools_b = [
        {"name": "tool1", "description": "B", "inputSchema": {"type": "object"}},  # diff description
        {"name": "tool3", "inputSchema": {"type": "object"}},  # extra in b
    ]
    step_a = make_step(0, "passed", tools_a)
    step_b = make_step(0, "passed", tools_b)
    report_a = make_report("test", "passed", [step_a])
    report_b = make_report("test", "passed", [step_b])

    diff_report = compare_reports(report_a, report_b, "a", "b")

    summary = diff_report.summary()
    # Should have: 2 semantic (tool2 missing, tool3 extra), 1 metadata (description), 1 allowed (description)
    assert summary["semantic"] == 2
    assert summary["metadata"] == 0  # description is allowed by default
    assert summary["allowed"] == 1


def test_differential_report_fields() -> None:
    """Test that DifferentialReport has all expected fields."""
    step = make_step(0, "passed")
    report_a = make_report("test_scenario", "passed", [step])
    report_b = make_report("test_scenario", "passed", [step])

    diff_report = compare_reports(report_a, report_b, "adapter_a", "adapter_b")

    assert diff_report.scenario == "test_scenario"
    assert diff_report.protocol == "mcp"
    assert diff_report.adapter_a_name == "adapter_a"
    assert diff_report.adapter_b_name == "adapter_b"
    assert diff_report.adapter_a_report == report_a
    assert diff_report.adapter_b_report == report_b