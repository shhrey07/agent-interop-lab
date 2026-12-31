# Testing strategy

AIL's own tests should be deterministic and should validate the evidence-producing path, not only helper functions.

## Layers and release gates

| Layer | Coverage | Release gate |
|---|---|---|
| Unit | Scenario validation, assertions, canonical hashing, typed error mapping | Every change |
| Schema | JSON Schema and Pydantic acceptance/rejection parity, including unknown fields | Every schema change |
| Adapter contract | Connect/close lifecycle, tool normalization, timeout and error behavior | Every adapter |
| Protocol integration | MCP SDK client against a local fixture server; version-pinned behavior | MCP release |
| Property | Generated tool lists, schemas, malformed-but-bounded inputs, repeatability by seed | Stateful milestone |
| Differential | Same scenario across adapters with explicit semantic normalization | Differential milestone |
| Fault/chaos | Controlled timeout, disconnect, malformed response; local targets by default | Fault feature release |
| Regression | Every minimized, redistributable interoperability counterexample | Every change |
| Performance | Runtime, memory, and per-operation overhead on fixed corpus | Before performance claims |

## Required invariants

- Same scenario bytes, fixture bytes, and runner version yield the same report fields other than explicitly nondeterministic execution metadata.
- Step order is preserved in reports.
- Invalid scenario versions and unknown fields fail before adapter activity.
- A failed assertion produces exit code 1; bad input or setup produces exit code 2.
- Exceptions do not silently turn into passing steps, and no implicit retry occurs.
- Secret values and environment contents never appear in evidence.
- For lifecycle-aware adapters, `close` is attempted after every successful `connect`, including when a step fails.
- Differential comparisons ignore only fields named in a versioned normalization policy.

## Research evaluation

Build a seeded fault corpus with an expected outcome for each scenario. Run the same scenarios against independently maintained implementations and record tool/protocol/SDK versions. Report:

- Detection rate over seeded incompatibilities.
- False-positive rate over known-good behavior and reviewed counterexamples.
- Reproduction rate on a clean second run and a second environment.
- Minimization ratio: original interactions divided by minimized interactions.
- Median and p95 runtime overhead, with hardware and fixture details.

Do not publish a superiority claim until the corpus, exclusions, and raw reproducibility artifacts are available.

## Safe execution defaults

The first release runs local fixtures only. MCP integration starts with stdio and a local fixture server. Network targets, credential use, fault injection, and concurrency limits must be explicit options; tests must not run against arbitrary public hosts. The lab should bound input sizes, operation counts, and timeouts before adding generated or malformed inputs.
