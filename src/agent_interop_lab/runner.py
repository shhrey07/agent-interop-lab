from __future__ import annotations

import asyncio

from .adapters.base import ProtocolAdapter
from .models import RunReport, Scenario, StepResult


async def run_scenario(
    scenario: Scenario,
    adapter: ProtocolAdapter,
    *,
    timeout_seconds: float = 10.0,
) -> RunReport:
    results: list[StepResult] = []
    connected = False
    try:
        async with asyncio.timeout(timeout_seconds):
            await adapter.connect()
        connected = True
    except TimeoutError:
        results.append(
            StepResult(
                index=0,
                operation="connect",
                status="failed",
                error_category="timeout",
                message="adapter connection timed out",
            )
        )
    except Exception as exc:  # Adapter boundary: normalize SDK errors.
        results.append(
            StepResult(
                index=0,
                operation="connect",
                status="failed",
                error_category="transport",
                message=f"adapter connection failed ({type(exc).__name__})",
            )
        )

    if connected:
        try:
            for index, step in enumerate(scenario.steps):
                try:
                    async with asyncio.timeout(timeout_seconds):
                        tools = await adapter.list_tools()
                except TimeoutError:
                    results.append(
                        StepResult(
                            index=index,
                            operation=step.op,
                            status="failed",
                            error_category="timeout",
                            message="adapter operation timed out",
                        )
                    )
                    break
                except Exception as exc:  # Adapter boundary: normalize SDK errors.
                    results.append(
                        StepResult(
                            index=index,
                            operation=step.op,
                            status="failed",
                            error_category="transport",
                            message=f"adapter operation failed ({type(exc).__name__})",
                        )
                    )
                    break

                count = len(tools)
                failures: list[str] = []
                if step.expect.min_count is not None and count < step.expect.min_count:
                    failures.append(
                        f"expected at least {step.expect.min_count} tools, observed {count}"
                    )
                if step.expect.exact_count is not None and count != step.expect.exact_count:
                    failures.append(
                        f"expected exactly {step.expect.exact_count} tools, observed {count}"
                    )
                results.append(
                    StepResult(
                        index=index,
                        operation=step.op,
                        status="failed" if failures else "passed",
                        observed={"tool_count": count, "tools": tools},
                        message="; ".join(failures),
                        error_category="assertion" if failures else None,
                    )
                )
        finally:
            try:
                async with asyncio.timeout(timeout_seconds):
                    await adapter.close()
            except TimeoutError:
                results.append(
                    StepResult(
                        index=len(scenario.steps) + 1,
                        operation="close",
                        status="failed",
                        error_category="timeout",
                        message="adapter shutdown timed out",
                    )
                )
            except Exception as exc:  # Adapter boundary: normalize SDK shutdown errors.
                results.append(
                    StepResult(
                        index=len(scenario.steps) + 1,
                        operation="close",
                        status="failed",
                        error_category="transport",
                        message=f"adapter shutdown failed ({type(exc).__name__})",
                    )
                )
            else:
                # Record successful close
                results.append(
                    StepResult(
                        index=len(scenario.steps),
                        operation="close",
                        status="passed",
                        error_category=None,
                        message="",
                    )
                )

    if not results:
        status = "failed"
    else:
        status = "passed" if all(result.status == "passed" for result in results) else "failed"
    return RunReport(
        scenario=scenario.name,
        protocol=scenario.protocol,
        status=status,
        steps=results,
        environment={"runner": "agent-interop-lab/0.1.0"},
    )
