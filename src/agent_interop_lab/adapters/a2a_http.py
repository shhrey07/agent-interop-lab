from __future__ import annotations

from typing import Any
from urllib.parse import urlparse

import httpx
from a2a.client import A2ACardResolver, ClientFactory
from a2a.types import AgentCard, AgentSkill


class A2AHttpAdapter:
    """A2A (Agent-to-Agent) HTTP adapter for remote agent skill discovery."""

    protocol = "a2a"

    def __init__(self, base_url: str) -> None:
        """
        Initialize A2A adapter.

        Args:
            base_url: Base URL of the A2A server (e.g., "http://localhost:8000")
        """
        parsed = urlparse(base_url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError(
                f"Invalid base_url: {base_url!r}. Must include an HTTP or HTTPS scheme and host."
            )
        self._base_url = base_url.rstrip("/")
        self._agent_card: AgentCard | None = None
        self._client = None
        self._httpx_client: httpx.AsyncClient | None = None

    async def connect(self) -> None:
        """Fetch the agent card and create the A2A client."""
        if self._client is not None:
            raise RuntimeError("A2A adapter is already connected")

        self._httpx_client = httpx.AsyncClient()
        try:
            resolver = A2ACardResolver(
                httpx_client=self._httpx_client,
                base_url=self._base_url,
            )
            self._agent_card = await resolver.get_agent_card()

            factory = ClientFactory()
            self._client = factory.create(self._agent_card)
        except BaseException:
            await self._httpx_client.aclose()
            self._httpx_client = None
            self._agent_card = None
            raise

    async def list_tools(self) -> list[dict[str, Any]]:
        """List available skills as normalized tool metadata."""
        if self._agent_card is None:
            raise RuntimeError("A2A adapter is not connected. Call connect() first.")

        return [self._skill_to_tool(skill) for skill in self._agent_card.skills]

    def _skill_to_tool(self, skill: AgentSkill) -> dict[str, Any]:
        """Convert an A2A AgentSkill to normalized tool metadata."""
        return {
            "name": skill.name,
            "description": skill.description or "",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "message": {"type": "string", "description": "Input message for the skill"}
                },
                "required": ["message"],
            },
            "outputSchema": {
                "type": "object",
                "properties": {
                    "result": {"type": "string", "description": "Skill execution result"}
                },
            },
            # A2A-specific extensions
            "x_a2a_skill_id": skill.id,
            "x_a2a_tags": list(skill.tags),
            "x_a2a_examples": list(skill.examples),
            "x_a2a_input_modes": list(skill.input_modes),
            "x_a2a_output_modes": list(skill.output_modes),
        }

    async def close(self) -> None:
        """Close the A2A client and underlying HTTP connection."""
        try:
            if self._client is not None:
                await self._client.close()
        finally:
            self._client = None
            if self._httpx_client is not None:
                await self._httpx_client.aclose()
                self._httpx_client = None
            self._agent_card = None
