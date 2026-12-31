# Threat Model for Agent Interop Lab

## System Overview

Agent Interop Lab (AIL) is a testing framework that executes interoperability scenarios against protocol adapters (MCP, A2A, OpenAPI). It runs locally in CI/CD pipelines and produces evidence reports.

```
┌──────────────────────────────────────────────────────────────────┐
│                      AIL Test Runner                             │
│  ┌──────────┐   ┌──────────┐   ┌──────────┐   ┌──────────────┐  │
│  │ Scenario │──▶│  Runner  │──▶│ Adapter  │──▶│ Target System│  │
│  │  (JSON)  │   │ (Python) │   │ (Python) │   │  (External)  │  │
│  └──────────┘   └──────────┘   └──────────┘   └──────────────┘  │
│       │            │              │                │             │
│       │            │              │                ▼             │
│       │            │              │         ┌──────────────┐    │
│       │            │              │         │ Evidence     │    │
│       │            │              │         │ Report (JSON)│    │
│       │            │              │         └──────────────┘    │
│       ▼            ▼              ▼                             │
└──────────────────────────────────────────────────────────────────┘
```

## Assets

| Asset | Sensitivity | Description |
|-------|-------------|-------------|
| Scenario definitions | Low | Test case structure, public |
| Adapter code | Low | Open source, reviewed |
| Runner code | Low | Open source, reviewed |
| Evidence reports | Medium | May contain tool schemas, error details |
| Target system credentials | **High** | API keys, tokens, certificates |
| Target system responses | Medium | Tool metadata, may leak internal structure |

## Trust Boundaries

### Boundary 1: Runner ↔ Adapter (Internal, Trusted)
- Both run in same process
- Same trust level (your code)
- No security boundary needed

### Boundary 2: Adapter ↔ Target System (External, **Untrusted**)
- **Primary security boundary**
- Target may be: malicious, compromised, buggy, or misconfigured
- Communication via: stdio subprocess, HTTP, WebSocket, etc.

## Threat Analysis (STRIDE)

### Spoofing
| Threat | Likelihood | Impact | Mitigation |
|--------|------------|--------|------------|
| Target impersonates different system | Medium | Medium | Verify server identity where possible (TLS, known paths) |
| Adapter spoofs runner | Low | Low | Internal boundary |

### Tampering
| Threat | Likelihood | Impact | Mitigation |
|--------|------------|--------|------------|
| Target modifies tool responses | High | Medium | Schema validation; normalization; evidence hashing |
| Target injects malicious JSON | Medium | High | Size limits; strict parsing; no eval/exec |
| Target corrupts adapter state | Medium | Medium | Fresh adapter per scenario; no shared state |

### Repudiation
| Threat | Likelihood | Impact | Mitigation |
|--------|------------|--------|------------|
| Target denies behavior | Low | Low | Evidence reports with SHA-256 of inputs |
| Adapter misreports results | Low | Low | Deterministic runner; reproducible seeds |

### Information Disclosure
| Threat | Likelihood | Impact | Mitigation |
|--------|------------|--------|------------|
| Tool schemas leak internal API | Medium | Medium | Document that schemas are public in reports |
| Error messages leak stack traces | Medium | High | Sanitize errors; map to error_category |
| Credentials in logs | Low | **Critical** | Never log credentials; use env vars only |
| Target system PII in responses | Low | Medium | Redact known PII patterns in evidence |

### Denial of Service
| Threat | Likelihood | Impact | Mitigation |
|--------|------------|--------|------------|
| Target hangs indefinitely | High | Medium | **Asyncio timeout on ALL operations** |
| Target sends massive responses | Medium | High | **Max payload size limits** |
| Target spawns processes | Low | High | Subprocess isolation; no shell=True |
| Minimizer evaluation explosion | Low | Medium | **Max evaluation budget** |

### Elevation of Privilege
| Threat | Likelihood | Impact | Mitigation |
|--------|------------|--------|------------|
| Target executes arbitrary code | Low | **Critical** | No eval/exec; subprocess with restricted perms |
| Adapter bug allows escape | Low | **Critical** | Code review; minimal dependencies; sandboxing |

## Security Controls

### Mandatory Controls (Enforced by Framework)

1. **Timeouts on All Operations**
   - `asyncio.timeout()` wraps connect, list_tools, close
   - Default: 10 seconds, configurable per scenario
   - Cannot be disabled

2. **Evaluation Budget for Minimization**
   - `MinimizationConfig.max_evaluations` (default 1000)
   - Prevents exponential blowup in delta-debugging

3. **Input Validation at Boundaries**
   - Pydantic models validate scenarios, reports
   - Tool metadata normalized via `tool_metadata.py`

4. **Structured Error Handling**
   - All exceptions mapped to `error_category`
   - No raw exceptions in reports

5. **Evidence Integrity**
   - SHA-256 of scenario bytes in report
   - SHA-256 of fixture bytes in report
   - Runner version recorded

### Adapter Responsibilities

| Responsibility | Implementation |
|----------------|----------------|
| Credential handling | Read from env vars/config; never hardcode; never log |
| Response size limits | Truncate/validate before returning to runner |
| Process isolation | Use stdio subprocess; avoid shell=True |
| Error sanitization | Map target errors to categories; strip stack traces |
| Resource cleanup | `close()` must release all resources |

### CI/CD Pipeline Controls

1. **No secrets in repo**: Use GitHub Actions secrets
2. **No network access by default**: Tests use local stdio servers
3. **Artifact retention**: Evidence reports uploaded as artifacts
4. **Permission scope**: Workflows use `contents: read` only

## Risk Acceptance

| Risk | Decision | Rationale |
|------|----------|-----------|
| Target system DoS via test | **Accepted** | Local CI only; timeouts limit impact |
| Tool schema disclosure | **Accepted** | Schemas are public interface by design |
| Adapter supply chain | **Mitigated** | Pin dependencies; review changes |
| Evidence report tampering | **Accepted** | Reports are test artifacts, not security logs |

## Incident Response

If a security issue is found in an adapter or target interaction:

1. **Stop** running tests against affected target
2. **Rotate** any credentials that may have been exposed
3. **Review** evidence reports for data leakage
4. **Patch** adapter with fix
5. **Re-run** scenarios to verify fix
6. **Document** in security advisory

## Compliance Notes

- **No regulatory compliance** claimed (SOC2, PCI, HIPAA, etc.)
- Framework is for **testing only**, not production use
- Evidence reports are **test artifacts**, not audit logs
- **No warranty** of target system security or correctness

## References

- `docs/adapter-guide.md` - Adapter authoring with safety checklist
- `docs/testing-strategy.md` - Testing invariants and release gates
- `src/agent_interop_lab/runner.py` - Timeout enforcement
- `src/agent_interop_lab/evidence.py` - SHA-256 hashing
- `rust/ailab-sequence/src/lib.rs` - Minimization budget