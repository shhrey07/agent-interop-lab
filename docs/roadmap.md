# Roadmap

## v0.1 — deterministic local runner
- [x] Versioned scenario model and published JSON Schema
- [x] Mock adapter
- [x] Basic assertions and JSON report
- [x] SHA-256 hashes for exact scenario and fixture bytes
- [x] Python and Rust CI scaffolding
- [x] MCP stdio client using the official Python SDK
- [x] MCP connection lifecycle, bounded operation timeout, and typed report categories
- [ ] Local MCP fixture server and end-to-end regression coverage

## v0.2 — stateful and property-based tests
- Session lifecycle, Hypothesis strategies, timeout/cancellation tests, reproducible fixtures.

## v0.3 — differential testing
- Multiple targets, normalized response comparison, failure minimization, GitHub Action.

## v1.0 — stable toolkit
- MCP adapter, justified A2A adapter, versioned benchmark corpus, external maintainer review.
