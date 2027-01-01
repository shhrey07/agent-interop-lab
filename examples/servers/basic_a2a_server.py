#!/usr/bin/env python3
"""Basic A2A server example for testing using a2a-sdk with FastAPI.

Run:
    uvicorn examples.servers.basic_a2a_server:app --host localhost --port 8000
Or:
    python examples/servers/basic_a2a_server.py
"""

import os

from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import (
    add_a2a_routes_to_fastapi,
    create_agent_card_routes,
    create_jsonrpc_routes,
    create_rest_routes,
)
from a2a.server.tasks import InMemoryTaskStore, TaskUpdater
from a2a.types import AgentCapabilities, AgentCard, AgentInterface, AgentSkill, Part
from fastapi import FastAPI


class EchoAgentExecutor(AgentExecutor):
    """Agent executor that echoes user messages back."""

    async def execute(
        self,
        context: RequestContext,
        event_queue: EventQueue,
    ) -> None:
        updater = TaskUpdater(
            event_queue=event_queue,
            task_id=context.task_id,
            context_id=context.context_id,
        )
        await updater.start_work()
        user_text = context.get_user_input()
        response_text = f"Echo: {user_text}" if user_text else "Echo: (empty)"
        msg = updater.new_agent_message(parts=[Part(text=response_text)])
        await updater.complete(message=msg)

    async def cancel(
        self,
        context: RequestContext,
        event_queue: EventQueue,
    ) -> None:
        updater = TaskUpdater(
            event_queue=event_queue,
            task_id=context.task_id,
            context_id=context.context_id,
        )
        await updater.cancel()


# Build the agent card with two skills for interop testing.
# Proto repeated fields must be set by extending, not in the constructor.
AGENT_CARD = AgentCard(
    name="A2A Echo Agent",
    description="Example A2A agent for interop testing",
    version="1.0.0",
)
AGENT_CARD.supported_interfaces.extend([
    AgentInterface(
        url=os.getenv("A2A_BASE_URL", "http://127.0.0.1:8000"),
        protocol_binding="JSONRPC",
        protocol_version="1.0",
    )
])
AGENT_CARD.default_input_modes.extend(["text/plain"])
AGENT_CARD.default_output_modes.extend(["text/plain"])
AGENT_CARD.capabilities.CopyFrom(AgentCapabilities(streaming=True))

_skill_search = AgentSkill(
    id="search_docs",
    name="search_docs",
    description="Search the documentation catalog",
)
_skill_search.input_modes.extend(["text/plain"])
_skill_search.output_modes.extend(["text/plain"])
_skill_search.tags.extend(["search", "docs"])
_skill_search.examples.extend(["search for API reference", "find authentication guide"])

_skill_status = AgentSkill(
    id="get_status",
    name="get_status",
    description="Get service status",
)
_skill_status.input_modes.extend(["text/plain"])
_skill_status.output_modes.extend(["text/plain"])
_skill_status.tags.extend(["status", "health"])
_skill_status.examples.extend(["check if service is running"])

AGENT_CARD.skills.extend([_skill_search, _skill_status])

# Assemble the FastAPI app with A2A routes.
app = FastAPI(title="A2A Echo Agent")
_task_store = InMemoryTaskStore()
_request_handler = DefaultRequestHandler(
    agent_executor=EchoAgentExecutor(),
    task_store=_task_store,
    agent_card=AGENT_CARD,
)
add_a2a_routes_to_fastapi(
    app,
    agent_card_routes=create_agent_card_routes(AGENT_CARD),
    jsonrpc_routes=create_jsonrpc_routes(_request_handler, rpc_url="/"),
    rest_routes=create_rest_routes(_request_handler),
)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="localhost", port=8000)
