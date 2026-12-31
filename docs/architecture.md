# Architecture and module contracts

The authoritative interfaces, versioning rules, acceptance criteria, and staged milestones are in [implementation-specification.md](implementation-specification.md). The initial test gates are in [testing-strategy.md](testing-strategy.md).

## v0.1 modules

- `models.py`: versioned scenario, step result, and report schemas.
- `adapters/base.py`: normalized `ProtocolAdapter` contract consumed by the runner.
- `adapters/mock.py`: deterministic local fixture adapter.
- `runner.py`: protocol-neutral `list_tools` dispatch and count assertions.
- `evidence.py`: SHA-256 of exact input bytes.
- `cli.py`: local `doctor` and `run` commands.
- `rust/ailab-sequence`: standalone deterministic sequence primitives; no Python binding yet.

## Adapter rules

1. Keep wire details inside protocol-specific adapters.
2. Preserve relevant metadata while normalizing fields used by assertions.
3. Make connection lifecycle and timeouts explicit when an adapter supports transport.
4. Never silently retry operations.
5. Surface failures with stable categories and declare protocol/version capabilities.
6. Keep local/read-only behavior as the default.

The v0.1 executable mock adapter intentionally implements only `list_tools`. MCP, stateful workflows, property testing, differential comparison, chaos testing, and sequence minimization are future milestones, not shipped functionality.
