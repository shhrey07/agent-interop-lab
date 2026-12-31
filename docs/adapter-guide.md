# Adapter Authoring Guide

This guide explains how to implement a protocol adapter for the Agent Interop Lab runner. Adapters bridge the runner's normalized interface to a specific protocol's SDK (MCP, A2A, OpenAPI, etc.).

## Overview

The runner expects adapters to implement the `ProtocolAdapter` protocol (in `src/agent_interop_lab/adapters/base.py`):

```python
from typing import Any
from typing_extensions import Protocol

class ProtocolAdapter(Protocol):
    protocol: str

    async def connect(self) -> None: ...
    async def list_tools(self) -> list[dict[str, Any]]: ...
    async def close(self) -> None: ...
```

## Required Methods

### `protocol: str`
A constant string identifying the protocol (e.g., `"mcp"`, `"a2a"`, `"openapi"`).

### `async def connect(self) -> None`
Establish connection to the target system.
- Should be idempotent or raise if already connected
- Must complete within the runner's timeout (default 10s)
- Raise exceptions for transport/configuration errors

### `async def list_tools(self) -> list[dict[str, Any]]`
Return the list of available tools.
- Must return a list of tool dictionaries
- Each tool should follow the normalized schema (see below)
- Must complete within the runner's timeout

### `async def close(self) -> None`
Clean up resources.
- Should be safe to call multiple times
- Must complete within the runner's timeout
- Errors are recorded but don't fail the scenario if main operations succeeded

## Tool Metadata Format

Tools returned by `list_tools()` should follow the normalized format (see `tool_metadata.py`):

```json
{
  "name": "search_docs",
  "description": "Search the documentation catalog",
  "inputSchema": {
    "type": "object",
    "properties": {
      "query": {"type": "string"}
    },
    "required": ["query"]
  },
  "outputSchema": {
    "type": "object",
    "properties": {
      "result": {"type": "string"}
    }
  },
  "x_custom_extension": "preserved"
}
```

The `normalize_mcp_tool()` function in `tool_metadata.py` handles conversion from MCP SDK format.

## Minimal Example

```python
# my_adapter.py
from __future__ import annotations
from typing import Any
from pathlib import Path

class MyAdapter:
    protocol = "myproto"

    def __init__(self, config_path: Path) -> None:
        self._config_path = config_path
        self._connected = False

    async def connect(self) -> None:
        if self._connected:
            raise RuntimeError("Already connected")
        # Initialize connection
        self._connected = True

    async def list_tools(self) -> list[dict[str, Any]]:
        if not self._connected:
            raise RuntimeError("Not connected")
        # Return tools in normalized format
        return [
            {
                "name": "example_tool",
                "description": "An example tool",
                "inputSchema": {"type": "object", "properties": {}},
                "outputSchema": {"type": "object", "properties": {}},
            }
        ]

    async def close(self) -> None:
        if self._connected:
            # Clean up
            self._connected = False
```

## Testing Your Adapter

1. **Unit tests**: Test each method in isolation
2. **Integration tests**: Run against a real server/process
3. **Scenario tests**: Use the runner with checked-in scenarios

```python
# test_my_adapter.py
import asyncio
from agent_interop_lab.runner import run_scenario
from agent_interop_lab.models import Scenario

async def test_my_adapter():
    scenario = Scenario(
        schema_version="ailab.scenario.v1",
        name="myproto-test",
        protocol="myproto",
        steps=[{"op": "list_tools", "expect": {"min_count": 1}}],
    )
    adapter = MyAdapter(Path("config.json"))
    report = await run_scenario(scenario, adapter)
    assert report.status == "passed"
```

## Safety Checklist

Before publishing an adapter, verify:

- [ ] **No credentials in code**: Use environment variables or config files
- [ ] **Timeout handling**: All async operations respect caller's timeout
- [ ] **Resource cleanup**: `close()` releases all connections, processes, files
- [ ] **Error categorization**: Exceptions map to `error_category` (timeout, transport, protocol, configuration)
- [ ] **No network in tests**: Local CI should use mock servers or stdio processes
- [ ] **Input validation**: Validate config before connecting
- [ ] **Documentation**: Document required config, env vars, and limitations

## Threat Model

### Trust Boundaries

```
┌─────────────────────────────────────────────────────────────┐
│                    Agent Interop Lab                        │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐  │
│  │   Runner     │──│   Adapter    │──│  Target System   │  │
│  │  (trusted)   │  │  (trusted)   │  │  (UNTRUSTED)     │  │
│  └──────────────┘  └──────────────┘  └──────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

- **Runner**: Fully trusted, runs your test logic
- **Adapter**: Trusted code you write; mediates between runner and target
- **Target System**: **Untrusted** - may be malicious, buggy, or compromised

### Threats from Target System

| Threat | Mitigation |
|--------|------------|
| **Resource exhaustion** | Runner enforces timeouts; adapter should limit data sizes |
| **Malformed responses** | Adapter validates/normalizes before returning to runner |
| **Credential leakage** | Never log full responses; sanitize secrets in errors |
| **Process escape** | Use stdio subprocess isolation; no shell=True |
| **Denial of service** | Timeout budget; max evaluation limits in minimizer |

### Safe Defaults

1. **Timeouts**: Default 10s per operation, configurable
2. **Max payload**: Limit response sizes (e.g., 1MB for tool lists)
3. **No retries**: Runner never retries automatically
4. **Fail closed**: Connection failures = scenario failure
5. **Isolation**: Each scenario run gets fresh adapter instance

### What Claims Are Valid

| Claim | Validity |
|-------|----------|
| "Adapter correctly implements protocol X" | ✅ Testable via scenarios |
| "Target system is secure" | ❌ Cannot be proven by interop tests |
| "Target system has no bugs" | ❌ Only finds tested behaviors |
| "Protocol versions are compatible" | ✅ Differential testing |
| "Performance meets SLA" | ❌ Not a goal of this framework |

## Contributing Adapters

1. Place adapter in `src/agent_interop_lab/adapters/<protocol>.py`
2. Add protocol to `Literal` in `models.py:Scenario.protocol`
3. Add integration test in `tests/test_<protocol>_integration.py`
4. Add example server in `examples/servers/` if applicable
5. Document required config in adapter's docstring

## References

- `src/agent_interop_lab/adapters/base.py` - ProtocolAdapter definition
- `src/agent_interop_lab/adapters/mcp_stdio.py` - MCP stdio reference implementation
- `src/agent_interop_lab/adapters/mock.py` - Mock adapter for testing
- `src/agent_interop_lab/tool_metadata.py` - Normalization utilities
- `docs/testing-strategy.md` - Testing approach and invariants