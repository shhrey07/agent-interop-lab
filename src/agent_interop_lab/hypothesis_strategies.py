from __future__ import annotations

from typing import Any

from hypothesis import strategies as st
from hypothesis.strategies import SearchStrategy

# Bounded string strategy - limits length for test performance
bounded_text = st.text(alphabet=st.characters(blacklist_categories=("Cc", "Cs")), min_size=0, max_size=100)

# Valid JSON Schema type
json_type = st.sampled_from(["object", "array", "string", "number", "integer", "boolean", "null"])

# Simple property strategy for JSON Schema properties
simple_property = st.fixed_dictionaries({
    "type": json_type,
}, optional={
    "description": bounded_text,
    "enum": st.lists(bounded_text, max_size=5),
    "default": st.one_of(st.none(), bounded_text, st.integers(), st.floats(), st.booleans()),
})

# JSON Schema properties object (bounded)
json_schema_properties = st.dictionaries(bounded_text.filter(lambda s: len(s) > 0), simple_property, max_size=10)

# Required array
required_array = st.lists(bounded_text.filter(lambda s: len(s) > 0), max_size=10, unique=True)

# JSON Schema strategy - use recursive for additionalProperties to avoid circular ref
json_schema = st.recursive(
    st.fixed_dictionaries({
        "type": json_type,
    }, optional={
        "properties": json_schema_properties,
        "required": required_array,
        "description": bounded_text,
    }),
    lambda children: st.fixed_dictionaries({
        "type": json_type,
    }, optional={
        "properties": json_schema_properties,
        "required": required_array,
        "additionalProperties": st.one_of(st.booleans(), st.none(), children),
        "description": bounded_text,
    }),
    max_leaves=20,
)


def normalized_tool_strategy() -> SearchStrategy[dict[str, Any]]:
    """Generate a valid NormalizedTool as a dictionary.

    Produces tools with:
    - Valid name (non-empty, reasonable length)
    - Optional description
    - Valid inputSchema and outputSchema
    - Optional extension fields (x-*, vendor fields)
    """
    return st.fixed_dictionaries({
        "name": bounded_text.filter(lambda s: 1 <= len(s) <= 50),
    }, optional={
        "description": bounded_text,
        "inputSchema": json_schema,
        "outputSchema": json_schema,
        # Extension fields (x-* and custom)
        "x_custom_field": st.one_of(st.none(), bounded_text, st.integers(), st.booleans()),
        "x_annotations": st.one_of(st.none(), st.dictionaries(bounded_text, bounded_text, max_size=5)),
        "vendor_extension": st.one_of(st.none(), st.dictionaries(bounded_text, bounded_text, max_size=5)),
    })


def normalized_tool_list_strategy(min_size: int = 0, max_size: int = 10) -> SearchStrategy[list[dict[str, Any]]]:
    """Generate a list of normalized tools with unique names."""
    return st.lists(
        normalized_tool_strategy(),
        min_size=min_size,
        max_size=max_size,
        unique_by=lambda t: t["name"],
    )


# Malformed/boundary case strategies for testing error handling
malformed_tool_strategy = st.one_of(
    # Missing required name
    st.fixed_dictionaries({}, optional={"description": bounded_text}),
    # Empty name
    st.fixed_dictionaries({"name": st.just("")}, optional={"description": bounded_text}),
    # Invalid inputSchema (not an object)
    st.fixed_dictionaries({
        "name": bounded_text.filter(lambda s: len(s) > 0),
        "inputSchema": st.text(),  # Should be dict
    }),
    # Invalid properties (not a dict)
    st.fixed_dictionaries({
        "name": bounded_text.filter(lambda s: len(s) > 0),
        "inputSchema": st.fixed_dictionaries({"type": st.just("object")}, optional={"properties": st.text()}),
    }),
    # Required not an array
    st.fixed_dictionaries({
        "name": bounded_text.filter(lambda s: len(s) > 0),
        "inputSchema": st.fixed_dictionaries({"type": st.just("object")}, optional={"required": st.text()}),
    }),
)


def scenario_strategy() -> SearchStrategy[dict[str, Any]]:
    """Generate a valid test scenario."""
    return st.fixed_dictionaries({
        "schema_version": st.just("ailab.scenario.v1"),
        "name": bounded_text.filter(lambda s: 1 <= len(s) <= 50),
        "protocol": st.sampled_from(["mock", "mcp"]),
        "steps": st.lists(
            st.fixed_dictionaries({
                "op": st.just("list_tools"),
            }, optional={
                "expect": st.fixed_dictionaries({}, optional={
                    "min_count": st.integers(min_value=0, max_value=100),
                    "exact_count": st.integers(min_value=0, max_value=100),
                }),
            }),
            min_size=1,
            max_size=5,
        ),
    })


# Reproducible seeds for debugging
REPRODUCIBLE_SEEDS = [
    0xC0FFEE,
    0xBADF00D,
    0xDEADBEEF,
    0xFEEDFACE,
    0xBA5EBA11,
]