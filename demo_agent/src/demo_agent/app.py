"""POST /chat, in the shape Jaanch's HTTP connector expects."""

import os
from typing import Any

from fastapi import FastAPI
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from langchain_core.runnables import RunnableConfig
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, SecretStr

from demo_agent.graph import Agent, build_graph


class ChatRequest(BaseModel):
    conversation_id: str
    message: str


class ToolCall(BaseModel):
    name: str
    args: dict[str, Any]


class ChatResponse(BaseModel):
    reply: str
    tool_calls: list[ToolCall]


def agent_from_env() -> Agent:
    model = ChatOpenAI(
        model=os.environ.get("DEMO_AGENT_MODEL", "openai/gpt-oss-120b"),
        base_url=os.environ.get("DEMO_AGENT_BASE_URL", "https://api.groq.com/openai/v1"),
        api_key=SecretStr(os.environ["GROQ_API_KEY"]),
        temperature=0,
        max_retries=5,
    )
    return build_graph(model, broken=os.environ.get("DEMO_AGENT_BROKEN") == "1")


def _this_turn(messages: list[BaseMessage]) -> list[BaseMessage]:
    """Everything after the customer's latest message."""
    last = max(i for i, m in enumerate(messages) if isinstance(m, HumanMessage))
    return messages[last + 1 :]


def create_app(agent: Agent | None = None) -> FastAPI:
    agent = agent or agent_from_env()
    app = FastAPI(title="Jaanch demo agent")

    @app.post("/chat")
    async def chat(request: ChatRequest) -> ChatResponse:
        config: RunnableConfig = {"configurable": {"thread_id": request.conversation_id}}
        state = await agent.ainvoke({"messages": [HumanMessage(request.message)]}, config)
        turn = _this_turn(state["messages"])
        calls = [c for m in turn if isinstance(m, AIMessage) for c in m.tool_calls]
        return ChatResponse(
            reply=turn[-1].text,
            tool_calls=[ToolCall(name=c["name"], args=c["args"]) for c in calls],
        )

    return app
