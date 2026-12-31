from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from .models import RunReport, StepResult
from .tool_metadata import NormalizedTool, compare_tools


class DifferenceSeverity(str, Enum):
    """Severity of a difference between two adapter runs."""

    SEMANTIC = "semantic"      # Functional difference (tool missing, schema mismatch)
    METADATA = "metadata"      # Non-functional difference (description, annotations)
    ALLOWED = "allowed"        # Explicitly allowed difference (versioned ignore)


class DifferenceCategory(str, Enum):
    """Category of difference."""

    TOOL_PRESENCE = "tool_presence"
    TOOL_DESCRIPTION = "tool_description"
    TOOL_INPUT_SCHEMA = "tool_input_schema"
    TOOL_OUTPUT_SCHEMA = "tool_output_schema"
    TOOL_EXTENSION = "tool_extension"
    STEP_STATUS = "step_status"
    STEP_ERROR_CATEGORY = "step_error_category"
    REPORT_STATUS = "report_status"
    ENVIRONMENT = "environment"


@dataclass(frozen=True)
class Difference:
    """A single difference between two runs."""

    category: DifferenceCategory
    severity: DifferenceSeverity
    path: str                    # Human-readable path (e.g., "tools.search_docs.inputSchema.properties.query")
    expected: Any                # Value from adapter A (baseline)
    observed: Any                # Value from adapter B (candidate)
    message: str                 # Human-readable description
    allowed: bool = False        # Whether this difference is explicitly allowed


@dataclass(frozen=True)
class DifferentialReport:
    """Report comparing two adapter runs of the same scenario."""

    scenario: str
    protocol: str
    adapter_a_name: str
    adapter_b_name: str
    adapter_a_report: RunReport
    adapter_b_report: RunReport
    differences: list[Difference] = field(default_factory=list)

    @property
    def has_semantic_differences(self) -> bool:
        """Whether any unallowed semantic differences were found."""
        return any(d.severity == DifferenceSeverity.SEMANTIC and not d.allowed for d in self.differences)

    @property
    def has_metadata_differences(self) -> bool:
        """Whether any metadata differences were found (including allowed)."""
        return any(d.severity == DifferenceSeverity.METADATA for d in self.differences)

    @property
    def has_allowed_differences(self) -> bool:
        """Whether any allowed differences were found."""
        return any(d.allowed for d in self.differences)

    @property
    def is_compatible(self) -> bool:
        """Whether the two runs are considered compatible (no unallowed semantic differences)."""
        return not self.has_semantic_differences

    def summary(self) -> dict[str, int]:
        """Return counts by severity."""
        counts = {"semantic": 0, "metadata": 0, "allowed": 0}
        for d in self.differences:
            if d.allowed:
                counts["allowed"] += 1
            elif d.severity == DifferenceSeverity.SEMANTIC:
                counts["semantic"] += 1
            elif d.severity == DifferenceSeverity.METADATA:
                counts["metadata"] += 1
        return counts


# Versioned ignore rules - fields that are allowed to differ
# Format: (category, field_path_pattern) -> allowed
DEFAULT_IGNORE_RULES: dict[tuple[DifferenceCategory, str], bool] = {
    # Allow description differences (metadata)
    (DifferenceCategory.TOOL_DESCRIPTION, "*"): True,
    # Allow extension field differences (metadata)
    (DifferenceCategory.TOOL_EXTENSION, "*"): True,
    # Allow environment differences (runner version, timestamps, etc.)
    (DifferenceCategory.ENVIRONMENT, "*"): True,
    # Allow step error category differences when both failed (different adapters may classify differently)
    (DifferenceCategory.STEP_ERROR_CATEGORY, "*"): True,
}


def apply_ignore_rules(
    differences: list[Difference],
    ignore_rules: dict[tuple[DifferenceCategory, str], bool] | None = None,
) -> list[Difference]:
    """Apply ignore rules to mark allowed differences.

    Rules:
    - True: difference is allowed (doesn't block compatibility)
    - False: difference is NOT allowed (blocks compatibility, upgrades METADATA to SEMANTIC)
    """
    rules = ignore_rules or DEFAULT_IGNORE_RULES
    result = []
    for diff in differences:
        rule_matched = False
        for (category, pattern), is_allowed in rules.items():
            if diff.category == category and (pattern == "*" or pattern in diff.path):
                rule_matched = True
                if is_allowed:
                    # Allowed: preserve severity, mark as allowed
                    result.append(Difference(
                        category=diff.category,
                        severity=diff.severity,
                        path=diff.path,
                        expected=diff.expected,
                        observed=diff.observed,
                        message=diff.message,
                        allowed=True,
                    ))
                else:
                    # Not allowed: upgrade METADATA to SEMANTIC, mark as not allowed
                    new_severity = (
                        DifferenceSeverity.SEMANTIC
                        if diff.severity == DifferenceSeverity.METADATA
                        else diff.severity
                    )
                    result.append(Difference(
                        category=diff.category,
                        severity=new_severity,
                        path=diff.path,
                        expected=diff.expected,
                        observed=diff.observed,
                        message=diff.message,
                        allowed=False,
                    ))
                break
        if not rule_matched:
            result.append(diff)
    return result


def compare_step_results(
    step_a: StepResult,
    step_b: StepResult,
    adapter_a_name: str,
    adapter_b_name: str,
) -> list[Difference]:
    """Compare two step results."""
    differences = []

    # Compare status
    if step_a.status != step_b.status:
        differences.append(Difference(
            category=DifferenceCategory.STEP_STATUS,
            severity=DifferenceSeverity.SEMANTIC,
            path=f"steps[{step_a.index}].status",
            expected=step_a.status,
            observed=step_b.status,
            message=f"Step {step_a.index} status differs: {adapter_a_name}={step_a.status}, {adapter_b_name}={step_b.status}",
        ))

    # Compare error category (if both failed)
    if step_a.status == "failed" and step_b.status == "failed":
        if step_a.error_category != step_b.error_category:
            differences.append(Difference(
                category=DifferenceCategory.STEP_ERROR_CATEGORY,
                severity=DifferenceSeverity.METADATA,
                path=f"steps[{step_a.index}].error_category",
                expected=step_a.error_category,
                observed=step_b.error_category,
                message=f"Step {step_a.index} error category differs: {adapter_a_name}={step_a.error_category}, {adapter_b_name}={step_b.error_category}",
            ))

    # Compare observed tools if both have tool observations
    tools_a = step_a.observed.get("tools", [])
    tools_b = step_b.observed.get("tools", [])
    if tools_a or tools_b:
        # Convert to NormalizedTool for comparison
        normalized_a = [NormalizedTool(**t) if isinstance(t, dict) else t for t in tools_a]
        normalized_b = [NormalizedTool(**t) if isinstance(t, dict) else t for t in tools_b]

        tool_diffs = compare_tools(normalized_a, normalized_b)
        for td in tool_diffs:
            cat = DifferenceCategory.TOOL_PRESENCE
            if td["field"] == "description":
                cat = DifferenceCategory.TOOL_DESCRIPTION
            elif td["field"] == "inputSchema":
                cat = DifferenceCategory.TOOL_INPUT_SCHEMA
            elif td["field"] == "outputSchema":
                cat = DifferenceCategory.TOOL_OUTPUT_SCHEMA
            elif td["field"].startswith("extension."):
                cat = DifferenceCategory.TOOL_EXTENSION

            sev = DifferenceSeverity.SEMANTIC if td["severity"] == "semantic" else DifferenceSeverity.METADATA

            differences.append(Difference(
                category=cat,
                severity=sev,
                path=f"steps[{step_a.index}].tools.{td['tool_name']}.{td['field']}",
                expected=td["expected"],
                observed=td["observed"],
                message=f"Tool '{td['tool_name']}' {td['field']} differs ({td['severity']})",
            ))

    return differences


def compare_reports(
    report_a: RunReport,
    report_b: RunReport,
    adapter_a_name: str = "adapter_a",
    adapter_b_name: str = "adapter_b",
    ignore_rules: dict[tuple[DifferenceCategory, str], bool] | None = None,
) -> DifferentialReport:
    """Compare two RunReports from the same scenario run on different adapters."""
    differences = []

    # Compare report status
    if report_a.status != report_b.status:
        differences.append(Difference(
            category=DifferenceCategory.REPORT_STATUS,
            severity=DifferenceSeverity.SEMANTIC,
            path="report.status",
            expected=report_a.status,
            observed=report_b.status,
            message=f"Report status differs: {adapter_a_name}={report_a.status}, {adapter_b_name}={report_b.status}",
        ))

    # Compare environment (metadata)
    env_a = report_a.environment
    env_b = report_b.environment
    all_env_keys = set(env_a.keys()) | set(env_b.keys())
    for key in sorted(all_env_keys):
        if env_a.get(key) != env_b.get(key):
            differences.append(Difference(
                category=DifferenceCategory.ENVIRONMENT,
                severity=DifferenceSeverity.METADATA,
                path=f"environment.{key}",
                expected=env_a.get(key),
                observed=env_b.get(key),
                message=f"Environment '{key}' differs",
            ))

    # Compare steps
    max_steps = max(len(report_a.steps), len(report_b.steps))
    for i in range(max_steps):
        step_a = report_a.steps[i] if i < len(report_a.steps) else None
        step_b = report_b.steps[i] if i < len(report_b.steps) else None

        if step_a is None:
            differences.append(Difference(
                category=DifferenceCategory.STEP_STATUS,
                severity=DifferenceSeverity.SEMANTIC,
                path=f"steps[{i}].presence",
                expected="present",
                observed="missing",
                message=f"Step {i} present in {adapter_b_name} but missing in {adapter_a_name}",
            ))
            continue

        if step_b is None:
            differences.append(Difference(
                category=DifferenceCategory.STEP_STATUS,
                severity=DifferenceSeverity.SEMANTIC,
                path=f"steps[{i}].presence",
                expected="missing",
                observed="present",
                message=f"Step {i} present in {adapter_a_name} but missing in {adapter_b_name}",
            ))
            continue

        differences.extend(compare_step_results(step_a, step_b, adapter_a_name, adapter_b_name))

    # Apply ignore rules
    differences = apply_ignore_rules(differences, ignore_rules)

    return DifferentialReport(
        scenario=report_a.scenario,
        protocol=report_a.protocol,
        adapter_a_name=adapter_a_name,
        adapter_b_name=adapter_b_name,
        adapter_a_report=report_a,
        adapter_b_report=report_b,
        differences=differences,
    )