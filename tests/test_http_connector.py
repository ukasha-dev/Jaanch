import json

import httpx
import pytest

from jaanch.connectors import ConnectorError
from jaanch.connectors.http import HttpConnector


async def send(response: httpx.Response | Exception) -> tuple[object, list[httpx.Request]]:
    seen: list[httpx.Request] = []

    def handle(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        if isinstance(response, Exception):
            raise response
        return response

    transport = httpx.MockTransport(handle)
    async with HttpConnector("http://agent.test/chat", transport=transport) as connector:
        await connector.start("c1")
        return await connector.send("mera bill"), seen


async def test_posts_the_turn_and_parses_the_reply() -> None:
    body = {"reply": "ji", "tool_calls": [{"name": "t", "args": {"a": 1}, "result": "done"}]}
    reply, seen = await send(httpx.Response(200, json=body))
    assert json.loads(seen[0].content) == {"conversation_id": "c1", "message": "mera bill"}
    assert reply.text == "ji"  # type: ignore[attr-defined]
    assert reply.tool_calls[0].args == {"a": 1}  # type: ignore[attr-defined]
    assert reply.tool_calls[0].result == "done"  # type: ignore[attr-defined]
    assert reply.latency_ms >= 0  # type: ignore[attr-defined]


@pytest.mark.parametrize(
    ("response", "message"),
    [
        (httpx.Response(500, text="boom"), "500"),
        (httpx.Response(200, text="not json"), "reply"),
        (httpx.Response(200, json={"answer": "x"}), "reply"),
        (httpx.ConnectError("refused"), "refused"),
        (httpx.ReadTimeout(""), "ReadTimeout"),
    ],
)
async def test_broken_agent_is_a_connector_error(
    response: httpx.Response | Exception, message: str
) -> None:
    with pytest.raises(ConnectorError, match=message):
        await send(response)


async def test_send_before_start_is_an_error() -> None:
    with pytest.raises(ConnectorError, match="start"):
        await HttpConnector("http://agent.test").send("hi")
