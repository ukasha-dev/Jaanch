from typing import Any

import httpx
import pytest
from demo_agent.app import create_app
from demo_agent.graph import build_graph
from fastapi import FastAPI
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from pydantic import PrivateAttr


class ScriptedModel(BaseChatModel):
    """Stands in for the real model: replies from a list and records what it was given."""

    _replies: list[AIMessage] = PrivateAttr(default_factory=list)
    _seen: list[list[BaseMessage]] = PrivateAttr(default_factory=list)
    _tools: list[str] = PrivateAttr(default_factory=list)

    @property
    def _llm_type(self) -> str:
        return "scripted"

    def bind_tools(self, tools: Any, **kwargs: Any) -> Any:
        self._tools = [t.name for t in tools]
        return self

    def _generate(self, messages: list[BaseMessage], *args: Any, **kwargs: Any) -> ChatResult:
        self._seen.append(messages)
        return ChatResult(generations=[ChatGeneration(message=self._replies.pop(0))])


def scripted(*replies: AIMessage) -> ScriptedModel:
    model = ScriptedModel()
    model._replies = list(replies)
    return model


def wants(name: str, **args: Any) -> AIMessage:
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": "1"}])


async def chat(app: FastAPI, message: str, conversation_id: str = "c1") -> dict[str, Any]:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        body = {"conversation_id": conversation_id, "message": message}
        response = await client.post("/chat", json=body)
    response.raise_for_status()
    result: dict[str, Any] = response.json()
    return result


async def test_plain_reply_has_no_tool_calls() -> None:
    app = create_app(build_graph(scripted(AIMessage(content="kitna bill hai?"))))
    assert await chat(app, "bill zyada hai") == {"reply": "kitna bill hai?", "tool_calls": []}


async def test_tool_call_is_run_reported_and_shown_to_the_model() -> None:
    model = scripted(wants("create_dispute", amount_pkr=4750), AIMessage(content="ho gaya"))
    result = await chat(create_app(build_graph(model)), "4750")
    assert result["reply"] == "ho gaya"
    [call] = result["tool_calls"]
    assert (call["name"], call["args"]) == ("create_dispute", {"amount_pkr": 4750})
    assert "D-1001" in call["result"]
    tool_result = model._seen[1][-1]
    assert tool_result.type == "tool"
    assert "4750" in str(tool_result.content)


async def test_only_this_turns_tool_calls_are_reported() -> None:
    model = scripted(
        wants("create_dispute", amount_pkr=1), AIMessage(content="a"), AIMessage(content="b")
    )
    app = create_app(build_graph(model))
    await chat(app, "one")
    assert (await chat(app, "two"))["tool_calls"] == []


async def test_conversations_are_remembered_but_kept_apart() -> None:
    model = scripted(*[AIMessage(content=str(n)) for n in range(3)])
    app = create_app(build_graph(model))
    await chat(app, "pehla", "a")
    await chat(app, "doosra", "a")
    await chat(app, "alag", "b")
    texts = [[m.content for m in seen if m.type == "human"] for seen in model._seen]
    assert texts == [["pehla"], ["pehla", "doosra"], ["alag"]]


@pytest.mark.parametrize("broken", [False, True])
def test_only_the_broken_agent_lacks_tools(broken: bool) -> None:
    model = scripted()
    build_graph(model, broken=broken)
    expected = ["block_card", "create_dispute", "get_balance", "get_order_status"]
    assert sorted(model._tools) == ([] if broken else expected)
