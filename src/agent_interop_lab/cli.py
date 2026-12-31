from __future__ import annotations

import asyncio
import json
import platform
from pathlib import Path

import typer

from .adapters.mock import MockAdapter
from .evidence import sha256_bytes, sha256_file
from .models import Scenario
from .runner import run_scenario

app = typer.Typer(no_args_is_help=True, help="Agent Interop Lab CLI")


@app.command()
def doctor() -> None:
    """Print local runtime diagnostics."""
    typer.echo(
        f"Agent Interop Lab 0.1.0 | Python {platform.python_version()} | {platform.system()}"
    )


@app.command()
def run(
    scenario: Path = typer.Argument(..., exists=True, readable=True),
    target: Path | None = typer.Option(None, "--target", exists=True, readable=True),
    server_command: str | None = typer.Option(None, "--server-command"),
    server_arg: list[str] | None = typer.Option(None, "--server-arg"),
    timeout: float = typer.Option(10.0, "--timeout", min=0.1, max=300.0),
    output: Path = typer.Option(Path("ailab-report.json"), "--output"),
) -> None:
    """Run a scenario against a local mock fixture or MCP stdio server."""
    try:
        scenario_bytes = scenario.read_bytes()
        parsed = Scenario.model_validate_json(scenario_bytes)
        input_hashes = {"scenario": sha256_bytes(scenario_bytes)}

        if parsed.protocol == "mock":
            if target is None or server_command is not None:
                raise ValueError("mock scenarios require --target and do not accept --server-command")
            adapter = MockAdapter(target)
            input_hashes["target_fixture"] = sha256_file(target)
        else:
            if not server_command or not server_command.strip() or target is not None:
                raise ValueError("MCP scenarios require --server-command and do not accept --target")
            from .adapters.mcp_stdio import McpStdioAdapter

            args = server_arg or []
            adapter = McpStdioAdapter(server_command, args)
            command_bytes = json.dumps(
                [server_command, args], ensure_ascii=False, separators=(",", ":")
            ).encode("utf-8")
            input_hashes["server_command"] = sha256_bytes(command_bytes)

        report = asyncio.run(
            run_scenario(parsed, adapter, timeout_seconds=timeout)
        ).model_copy(update={"input_sha256": input_hashes})
        output.write_text(report.model_dump_json(indent=2), encoding="utf-8")
        typer.echo(f"{report.status.upper()}: {parsed.name}\nEvidence: {output}")
        if report.status != "passed":
            raise typer.Exit(code=1)
    except (ValueError, OSError, ImportError) as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(code=2) from exc
