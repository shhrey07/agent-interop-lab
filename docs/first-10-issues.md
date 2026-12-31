# First 10 community issues

These are implementation-ready issue drafts. Each change should include focused tests and update the relevant docs. Labels are suggestions.

1. **[P0] Export the v1 scenario schema** (`schema`, `good first issue`)
   - Publish `ailab.scenario.v1` JSON Schema and validate parity with the Pydantic model.
   - Add valid/invalid examples covering unknown keys, unsupported versions, empty steps, and negative counts.
   - Acceptance: schema and Python validator accept and reject the same corpus.

2. **[P0] Add canonical evidence hashing** (`evidence`)
   - Record SHA-256 of exact scenario and fixture bytes, runner version, and schema version.
   - Keep digests stable across platforms and JSON formatting changes only when the bytes themselves are unchanged.
   - Acceptance: deterministic unit tests and a documented report example.

3. **[P0] Add MCP stdio adapter regression coverage** (`mcp`)
   - The read-only client adapter now uses the pinned official Python SDK and explicit lifecycle.
   - Add a local in-process fixture server integration test for discovery, empty results, malformed responses, and shutdown.
   - Acceptance: the test suite exercises a real SDK client/server exchange without network access.

4. **[P0] Define normalized tool metadata** (`mcp`, `architecture`)
   - Preserve name, description, input schema, annotations, and unknown extension fields.
   - Define deterministic normalization and collision rules without discarding source metadata.
   - Acceptance: fixtures prove round-trip preservation and stable comparison output.

5. **[P0] Add timeouts and typed adapter errors** (`runner`)
   - Distinguish timeout, transport, protocol, configuration, and assertion failures.
   - Attempt adapter cleanup after a connected run fails; never retry automatically.
   - Acceptance: timeout and injected-error tests verify report category and CLI exit code.

6. **[P1] Add Hypothesis strategies for tool metadata** (`property-testing`)
   - Generate bounded valid metadata plus malformed boundary cases with reproducible seeds.
   - Keep generated payload sizes and operation counts capped.
   - Acceptance: a seed can reproduce a failing case, and shrunk cases become regression fixtures.

7. **[P1] Define differential comparison policy** (`differential`)
   - Compare the same scenario against two adapters and version the ignored/non-semantic fields.
   - Produce field-level mismatches with source paths.
   - Acceptance: tests show semantic differences fail and allowed metadata differences do not.

8. **[P1] Implement deterministic sequence minimization** (`minimizer`, `rust`)
   - Implement a deterministic delta-debugging primitive with explicit failure predicate and evaluation budget.
   - Keep original and minimized sequence plus seed in the evidence.
   - Acceptance: fixed cases shrink to a known minimal reproducer; no Python binding until benchmarks justify one.

9. **[P1] Add a GitHub Action for checked-in scenarios** (`ci`)
   - Run local scenarios and upload JSON reports even when assertions fail.
   - Do not permit arbitrary remote targets or secrets by default.
   - Acceptance: workflow fixture covers a passing and failing scenario and preserves reports.

10. **[P1] Publish adapter guide and threat model** (`docs`, `security`)
    - Explain trust boundaries, safe defaults, authentication handling, resource bounds, and limits of claims.
    - Include an adapter checklist and a minimal local example.
    - Acceptance: a contributor can implement a mock adapter without reading core internals.
