# Contributing

1. Open an issue describing the behavior or bug.
2. Keep protocol wire details inside protocol adapters.
3. Add deterministic tests and fixtures.
4. Do not commit credentials, production data, or unredacted traces.
5. Label tests as conformance, interoperability, robustness, or security tests.

Run `pip install -e '.[dev]'`, `pytest`, `ruff check .`, and `cargo test --manifest-path rust/ailab-sequence/Cargo.toml`.

Only test systems you own or are authorized to test.
