import asyncio
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest

from agent_interop_lab.adapters.a2a_http import A2AHttpAdapter
from agent_interop_lab.models import Scenario
from agent_interop_lab.runner import run_scenario

ROOT = Path(__file__).parents[1]


def _reserve_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _wait_for_card(url: str, process: subprocess.Popen[bytes], timeout: float = 10.0) -> None:
    deadline = time.monotonic() + timeout
    with httpx.Client(timeout=1.0) as client:
        while time.monotonic() < deadline:
            if process.poll() is not None:
                raise RuntimeError(f"A2A server exited with code {process.returncode}")
            try:
                response = client.get(f"{url}/.well-known/agent-card.json")
                if response.status_code == 200:
                    return
            except httpx.HTTPError:
                pass
            time.sleep(0.05)
    raise TimeoutError("A2A server did not become ready")


def test_rejects_non_http_base_url() -> None:
    with pytest.raises(ValueError, match="HTTP"):
        A2AHttpAdapter("ftp://example.com")


def test_local_a2a_http_tool_discovery() -> None:
    port = _reserve_port()
    url = f"http://127.0.0.1:{port}"
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "examples.servers.basic_a2a_server:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
        ],
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env={**os.environ, "A2A_BASE_URL": url},
    )

    try:
        _wait_for_card(url, process)
        scenario = Scenario(
            schema_version="ailab.scenario.v1",
            name="a2a-tool-discovery-integration",
            protocol="a2a",
            steps=[{"op": "list_tools", "expect": {"exact_count": 2}}],
        )

        report = asyncio.run(run_scenario(scenario, A2AHttpAdapter(url)))

        assert report.status == "passed", report.model_dump_json(indent=2)
        names = {tool["name"] for tool in report.steps[0].observed["tools"]}
        assert names == {"search_docs", "get_status"}
    finally:
        process.terminate()
        process.wait(timeout=5)
