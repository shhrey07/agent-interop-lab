from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ToolInputSchema(BaseModel):
    """Normalized JSON Schema for tool input."""

    model_config = ConfigDict(extra="allow")

    type: str = "object"
    properties: dict[str, Any] = Field(default_factory=dict)
    required: list[str] = Field(default_factory=list)
    additionalProperties: bool | dict[str, Any] | None = None


class ToolOutputSchema(BaseModel):
    """Normalized JSON Schema for tool output."""

    model_config = ConfigDict(extra="allow")

    type: str = "object"
    properties: dict[str, Any] = Field(default_factory=dict)
    required: list[str] = Field(default_factory=list)
    additionalProperties: bool | dict[str, Any] | None = None


class NormalizedTool(BaseModel):
    """Canonical tool representation preserving all metadata.

    Normalization rules:
    - Required fields (name, description) are preserved as-is
    - inputSchema/outputSchema normalized to ToolInputSchema/ToolOutputSchema
    - Unknown extension fields (x-*, custom fields) preserved in extensions
    - No source metadata discarded - round-trip fidelity is the goal
    """

    model_config = ConfigDict(extra="allow")

    name: str = Field(min_length=1, max_length=120)
    description: str = ""
    inputSchema: ToolInputSchema = Field(default_factory=ToolInputSchema)
    outputSchema: ToolOutputSchema = Field(default_factory=ToolOutputSchema)

    # Preserve all unknown/extension fields from source
    # This includes x-* annotations, custom vendor fields, etc.
    # Pydantic extra="allow" captures these automatically


def normalize_mcp_tool(tool: dict[str, Any]) -> NormalizedTool:
    """Convert an MCP tool dict to NormalizedTool.

    MCP tool structure (from mcp.types.Tool):
    - name: str
    - description: str | None
    - inputSchema: JSON Schema object
    - outputSchema: JSON Schema object | None
    - annotations: ToolAnnotations | None (MCP-specific extensions)
    - Any other fields preserved as extensions
    """
    input_schema = tool.get("inputSchema", {})
    output_schema = tool.get("outputSchema", {})

    # Normalize input schema
    normalized_input = ToolInputSchema(
        type=input_schema.get("type", "object"),
        properties=input_schema.get("properties", {}),
        required=input_schema.get("required", []),
        additionalProperties=input_schema.get("additionalProperties"),
    )

    # Normalize output schema
    normalized_output = ToolOutputSchema(
        type=output_schema.get("type", "object"),
        properties=output_schema.get("properties", {}),
        required=output_schema.get("required", []),
        additionalProperties=output_schema.get("additionalProperties"),
    )

    # Create base tool with known fields
    normalized = NormalizedTool(
        name=tool.get("name", ""),
        description=tool.get("description", ""),
        inputSchema=normalized_input,
        outputSchema=normalized_output,
    )

    # Preserve all other fields as extensions (Pydantic extra="allow" handles this)
    known_fields = {"name", "description", "inputSchema", "outputSchema"}
    for key, value in tool.items():
        if key not in known_fields:
            setattr(normalized, key, value)

    return normalized


def normalize_tool_list(tools: list[dict[str, Any]]) -> list[NormalizedTool]:
    """Normalize a list of tool dicts."""
    return [normalize_mcp_tool(tool) for tool in tools]


def compare_tools(
    expected: list[NormalizedTool], observed: list[NormalizedTool]
) -> list[dict[str, Any]]:
    """Compare two tool lists, returning field-level mismatches.

    Returns a list of mismatch dictionaries with:
    - tool_name: name of the tool
    - field: field path where mismatch occurred
    - expected: expected value
    - observed: observed value
    - severity: "semantic" | "metadata" (semantic = functional difference)
    """
    mismatches = []

    # Index by name for comparison
    expected_by_name = {t.name: t for t in expected}
    observed_by_name = {t.name: t for t in observed}

    all_names = set(expected_by_name.keys()) | set(observed_by_name.keys())

    for name in sorted(all_names):
        exp_tool = expected_by_name.get(name)
        obs_tool = observed_by_name.get(name)

        if exp_tool is None:
            mismatches.append(
                {
                    "tool_name": name,
                    "field": "presence",
                    "expected": None,
                    "observed": "present",
                    "severity": "semantic",
                }
            )
            continue

        if obs_tool is None:
            mismatches.append(
                {
                    "tool_name": name,
                    "field": "presence",
                    "expected": "present",
                    "observed": None,
                    "severity": "semantic",
                }
            )
            continue

        # Compare fields
        for field in ["description", "inputSchema", "outputSchema"]:
            exp_val = getattr(exp_tool, field, None)
            obs_val = getattr(obs_tool, field, None)
            if exp_val != obs_val:
                # Determine if this is semantic or metadata
                is_semantic = field in ("inputSchema", "outputSchema")
                mismatches.append(
                    {
                        "tool_name": name,
                        "field": field,
                        "expected": exp_val.model_dump() if hasattr(exp_val, "model_dump") else exp_val,
                        "observed": obs_val.model_dump() if hasattr(obs_val, "model_dump") else obs_val,
                        "severity": "semantic" if is_semantic else "metadata",
                    }
                )

        # Compare extension fields
        exp_extensions = {
            k: v for k, v in exp_tool.model_dump().items()
            if k not in {"name", "description", "inputSchema", "outputSchema"}
        }
        obs_extensions = {
            k: v for k, v in obs_tool.model_dump().items()
            if k not in {"name", "description", "inputSchema", "outputSchema"}
        }

        all_ext_keys = set(exp_extensions.keys()) | set(obs_extensions.keys())
        for ext_key in sorted(all_ext_keys):
            if exp_extensions.get(ext_key) != obs_extensions.get(ext_key):
                mismatches.append(
                    {
                        "tool_name": name,
                        "field": f"extension.{ext_key}",
                        "expected": exp_extensions.get(ext_key),
                        "observed": obs_extensions.get(ext_key),
                        "severity": "metadata",
                    }
                )

    return mismatches