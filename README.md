# Agent Interop Lab

Evidence-producing interoperability tests for AI agent integrations.

**Status:** early research prototype. v0.1 includes a deterministic local mock adapter; it is not a complete MCP conformance suite.

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
ailab doctor
ailab run examples/scenarios/basic_tool_discovery.json --target examples/fixtures/mock_server.json
ailab run examples/scenarios/mcp_tool_discovery.json \\
  --server-command python \\
  --server-arg examples/servers/basic_mcp_server.py
pytest
```

## Mission

Test whether independently maintained agent integrations behave consistently under normal, stateful, malformed, and fault-injected interactions. AIL complements official protocol conformance suites; it does not replace them.

## v0.1 scope

- Versioned scenario schema (`schemas/ailab.scenario.v1.schema.json`)
- Small normalized adapter interface
- Deterministic local mock adapter and async scenario runner
- JSON evidence with SHA-256 hashes of exact scenario and fixture bytes
- Python CLI and Rust sequence-primitives crate

The complete contract and staged roadmap are in [the implementation specification](docs/implementation-specification.md). The [testing strategy](docs/testing-strategy.md) describes release gates and research measurements. The first ten scoped contribution drafts are in [docs/first-10-issues.md](docs/first-10-issues.md).

## Security

Only test systems you own or are authorized to test. Remote execution and disruptive fault injection must be explicitly enabled in future releases. A passing report is evidence for the declared scenario and environment, not a security certification or proof of general correctness.

## License

Apache License 2.0. See `LICENSE`.
