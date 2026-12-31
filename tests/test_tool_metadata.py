from __future__ import annotations

from agent_interop_lab.tool_metadata import (
    NormalizedTool,
    compare_tools,
    normalize_mcp_tool,
    normalize_tool_list,
)


def test_normalize_mcp_tool_basic() -> None:
    """Test normalizing a basic MCP tool."""
    mcp_tool = {
        "name": "search_docs",
        "description": "Search the documentation",
        "inputSchema": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
        },
        "outputSchema": {
            "type": "object",
            "properties": {"result": {"type": "string"}},
            "required": ["result"],
        },
    }

    normalized = normalize_mcp_tool(mcp_tool)

    assert normalized.name == "search_docs"
    assert normalized.description == "Search the documentation"
    assert normalized.inputSchema.type == "object"
    assert normalized.inputSchema.properties == {"query": {"type": "string"}}
    assert normalized.inputSchema.required == ["query"]
    assert normalized.outputSchema.properties == {"result": {"type": "string"}}


def test_normalize_mcp_tool_preserves_extensions() -> None:
    """Test that extension fields (x-*, custom) are preserved."""
    mcp_tool = {
        "name": "custom_tool",
        "description": "A tool with extensions",
        "inputSchema": {"type": "object", "properties": {}},
        "x_custom_field": "custom_value",
        "x_annotations": {"readOnly": True},
        "vendor_specific": {"key": "value"},
    }

    normalized = normalize_mcp_tool(mcp_tool)

    assert normalized.name == "custom_tool"
    # Extensions should be accessible as attributes
    assert getattr(normalized, "x_custom_field") == "custom_value"
    assert getattr(normalized, "x_annotations") == {"readOnly": True}
    assert getattr(normalized, "vendor_specific") == {"key": "value"}


def test_normalize_mcp_tool_missing_optional_fields() -> None:
    """Test normalizing tool with missing optional fields."""
    mcp_tool = {
        "name": "minimal_tool",
        # description, inputSchema, outputSchema omitted
    }

    normalized = normalize_mcp_tool(mcp_tool)

    assert normalized.name == "minimal_tool"
    assert normalized.description == ""
    assert normalized.inputSchema.type == "object"
    assert normalized.inputSchema.properties == {}
    assert normalized.outputSchema.type == "object"


def test_normalize_tool_list() -> None:
    """Test normalizing a list of tools."""
    mcp_tools = [
        {"name": "tool_a", "description": "Tool A", "inputSchema": {"type": "object"}},
        {"name": "tool_b", "description": "Tool B", "inputSchema": {"type": "object"}},
    ]

    normalized = normalize_tool_list(mcp_tools)

    assert len(normalized) == 2
    assert normalized[0].name == "tool_a"
    assert normalized[1].name == "tool_b"


def test_compare_tools_identical() -> None:
    """Test comparing identical tool lists."""
    tools = [
        NormalizedTool(
            name="search",
            description="Search docs",
            inputSchema={"type": "object", "properties": {"q": {"type": "string"}}},
        )
    ]

    mismatches = compare_tools(tools, tools)
    assert mismatches == []


def test_compare_tools_missing_in_observed() -> None:
    """Test comparing when a tool is missing in observed."""
    expected = [
        NormalizedTool(name="tool_a", description="Tool A"),
        NormalizedTool(name="tool_b", description="Tool B"),
    ]
    observed = [
        NormalizedTool(name="tool_a", description="Tool A"),
    ]

    mismatches = compare_tools(expected, observed)

    assert len(mismatches) == 1
    assert mismatches[0]["tool_name"] == "tool_b"
    assert mismatches[0]["field"] == "presence"
    assert mismatches[0]["severity"] == "semantic"


def test_compare_tools_extra_in_observed() -> None:
    """Test comparing when observed has extra tool."""
    expected = [NormalizedTool(name="tool_a", description="Tool A")]
    observed = [
        NormalizedTool(name="tool_a", description="Tool A"),
        NormalizedTool(name="tool_b", description="Tool B"),
    ]

    mismatches = compare_tools(expected, observed)

    assert len(mismatches) == 1
    assert mismatches[0]["tool_name"] == "tool_b"
    assert mismatches[0]["severity"] == "semantic"


def test_compare_tools_description_mismatch() -> None:
    """Test comparing when description differs (metadata)."""
    expected = [NormalizedTool(name="tool", description="Expected desc")]
    observed = [NormalizedTool(name="tool", description="Observed desc")]

    mismatches = compare_tools(expected, observed)

    assert len(mismatches) == 1
    assert mismatches[0]["field"] == "description"
    assert mismatches[0]["severity"] == "metadata"


def test_compare_tools_input_schema_mismatch() -> None:
    """Test comparing when inputSchema differs (semantic)."""
    expected = [NormalizedTool(name="tool", inputSchema={"type": "object", "properties": {"a": {"type": "string"}}, "required": ["a"]})]
    observed = [NormalizedTool(name="tool", inputSchema={"type": "object", "properties": {"b": {"type": "string"}}, "required": ["b"]})]

    mismatches = compare_tools(expected, observed)

    assert len(mismatches) == 1
    assert mismatches[0]["field"] == "inputSchema"
    assert mismatches[0]["severity"] == "semantic"


def test_compare_tools_extension_mismatch() -> None:
    """Test comparing when extension fields differ (metadata)."""
    expected = [NormalizedTool(name="tool", x_custom="expected")]
    observed = [NormalizedTool(name="tool", x_custom="observed")]

    mismatches = compare_tools(expected, observed)

    assert len(mismatches) == 1
    assert mismatches[0]["field"] == "extension.x_custom"
    assert mismatches[0]["severity"] == "metadata"


def test_round_trip_fidelity() -> None:
    """Test that normalizing preserves all fields for round-trip."""
    original = {
        "name": "test_tool",
        "description": "Test tool",
        "inputSchema": {"type": "object", "properties": {"x": {"type": "int"}}, "required": ["x"]},
        "outputSchema": {"type": "object", "properties": {"y": {"type": "string"}}},
        "x_mcp_annotation": {"title": "Test"},
        "custom_vendor_field": {"data": 123},
    }

    normalized = normalize_mcp_tool(original)
    dumped = normalized.model_dump()

    # All original fields should be present in dumped
    for key, value in original.items():
        assert key in dumped, f"Missing key {key} in round-trip"
        # For schemas, compare semantically (normalized may add defaults like additionalProperties: None)
        if key in ("inputSchema", "outputSchema"):
            # Check that original key-value pairs are preserved
            for sub_key, sub_value in value.items():
                assert dumped[key].get(sub_key) == sub_value, f"Schema sub-key mismatch for {key}.{sub_key}"
        else:
            assert dumped[key] == value, f"Value mismatch for {key}"