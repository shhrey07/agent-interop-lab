# Agent Interop Lab — implementation specification

**Version:** 0.1 draft
**Project decisions:** Python core, Rust performance component, Apache-2.0, balanced research and developer usability
**Initial protocol:** MCP, introduced after the deterministic local runner

## Mission and boundaries

Agent Interop Lab (AIL) finds, reproduces, and explains behavioral incompatibilities between independently maintained agent integrations. It complements official protocol conformance suites by testing interactions across implementations, state, and controlled failures. It does not define a protocol or replace a protocol's normative specification.

A report is evidence about one declared scenario, target, and environment. It is not proof of general correctness, protocol completeness, or security.

## v0.1 acceptance criteria

- Run locally without a cloud account or network access.
- Parse a versioned JSON scenario with unknown fields rejected.
- Execute deterministic `list_tools` checks against a local fixture.
- Record a stable SHA-256 digest of the scenario and fixture bytes.
- Emit a JSON report and return exit status 0 for pass, 1 for assertion failure, and 2 for invalid input or execution setup failure.
- Keep protocol wire types out of the scenario runner.
- Keep remote targets and disruptive fault injection out of the initial milestone.

## Architecture

```text
CLI -> Scenario loader -> ScenarioRunner -> ProtocolAdapter
                                      |              |
                                      v              v
                                RunReport      MCP / mock / later adapters
                                      |
                                      v
                              Evidence JSON writer

Rust crate: deterministic sequence primitives; no Python binding until profiling justifies it.
```

### Package layout

```text
src/agent_interop_lab/
  adapters/       Adapter protocol and local mock implementation
  core/           Future scheduler and state-machine orchestration
  evidence/       Canonical report encoding and input digests
  protocols/mcp/  Official-SDK-backed MCP transport adapter
  testing/        Property, differential, and chaos engines as they land
  cli.py          Typer command line
  models.py       Versioned scenario and report data models
  runner.py       Protocol-neutral operation dispatch and assertions
rust/ailab-sequence/  Rust-only sequence primitives; no FFI initially
schemas/              Published JSON Schema documents
examples/             Deterministic fixtures and scenarios
```

Folders for future capabilities should be created with their first implementation, rather than empty scaffolding.

## Scenario v1

The JSON Schema is published at `schemas/ailab.scenario.v1.schema.json`. The Python model is the executable validator. Unknown fields fail validation. v1 starts with `list_tools`, `min_count`, and `exact_count`; later operations require a schema-versioned extension.

```json
{
  "schema_version": "ailab.scenario.v1",
  "name": "basic-tool-discovery",
  "protocol": "mock",
  "steps": [{"op": "list_tools", "expect": {"min_count": 1}}]
}
```

The `protocol` field selects an adapter family, not a claim that that protocol is fully conformant. v0.1 executes only `mock`. An MCP scenario must fail clearly until an MCP adapter is installed and selected.

## Public Python interfaces

```python
from collections.abc import Mapping
from pathlib import Path
from typing import Protocol

JsonObject = dict[str, object]

class ProtocolAdapter(Protocol):
    protocol: str
    async def connect(self) -> None: ...
    async def list_tools(self) -> list[JsonObject]: ...
    async def call_tool(self, name: str, arguments: JsonObject) -> JsonObject: ...
    async def close(self) -> None: ...

class ScenarioRunner:
    async def run(self, scenario: Scenario, adapter: ProtocolAdapter) -> RunReport: ...

class EvidenceWriter:
    def write(self, report: RunReport, destination: Path) -> None: ...
```

Lifecycle contract: the runner owns one `connect`/`close` pair per run; it closes after setup or step failures; close errors are recorded without replacing the original failure. No automatic retry is permitted for v0.1. Each operation gets an explicit timeout in the runner milestone that introduces remote transport. Adapter exceptions are translated to typed `StepResult` errors with category and safe message; raw credentials and arbitrary response bodies must not be copied into reports.

The current v0.1 adapter intentionally implements only `list_tools`. The broader interface above is the target for the MCP milestone, not a claim about shipped functionality.

## Report and evidence

`ailab.report.v1` includes the scenario name, protocol, overall status, ordered step results, runner/Python versions, and SHA-256 hashes of the exact scenario and fixture bytes. Hashing raw inputs preserves a reproducible reference even when JSON whitespace differs. Reports omit wall-clock timestamps from deterministic comparisons; a future execution envelope may add timestamps separately.

A failing step contains a stable category (`assertion`, `timeout`, `transport`, `protocol`, or `configuration`) and a concise message. Evidence must not include secret-bearing headers, environment variables, or unredacted server payloads by default.

## Protocol adapter policy

- Prefer official protocol specifications and official SDKs for wire behavior.
- Keep transport, authentication, and wire version negotiation within each adapter.
- Normalize the fields needed for assertions while retaining unknown metadata in an explicitly namespaced extension map.
- Declare protocol versions and capabilities; never imply unsupported coverage.
- Default to local, read-only testing. Remote tests require an explicit target and authorization. Disruptive operations require a separate opt-in and documented blast-radius limits.

## Milestones

1. **v0.1 — local runner:** scenario validation, deterministic mock fixture, `list_tools` assertions, stable input hashes, JSON evidence, CLI. This remains the baseline working milestone.
2. **MCP read-only adapter:** official Python SDK v2 stdio client, explicit connect/list/close lifecycle, bounded operation timeouts, typed report categories, and a deterministic local server example. A local integration regression test remains to be added.
3. **Stateful/property tests:** sessions and operation sequences, Hypothesis strategies, reproducible seeds, cancellation and typed error assertions.
4. **Differential/minimization:** compare two adapters under explicit normalization rules; deterministic delta debugging for failing sequences.
5. **CI and benchmark:** GitHub Action, seeded fault corpus, false-positive and reproduction measurements, public artifacts.

A2A and OpenAPI are candidate later adapters. They are not v0.x commitments.

## Research claims

Before claiming that AIL finds failures missed by conformance suites, publish a controlled corpus and measure detection rate, false positives, reproduction rate, minimization ratio, and execution overhead across independently maintained implementations. Report protocol versions, SDK versions, environment, and scenario hashes. Do not infer market validation or research novelty from a successful demo.
