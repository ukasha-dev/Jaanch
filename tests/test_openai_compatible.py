import json

import httpx
import pytest

from jaanch.config import LLMConfig, Provider
from jaanch.llm import LLMError, Message
from jaanch.llm.openai_compatible import OpenAICompatibleLLM, build_llm

MESSAGES = [Message(role="user", content="سلام")]
OK = {
    "model": "m-2026",
    "choices": [{"message": {"content": "جی"}}],
    "usage": {"prompt_tokens": 7, "completion_tokens": 2},
}


class Server:
    """Replays canned responses and records requests and waits."""

    def __init__(self, *responses: httpx.Response) -> None:
        self.responses = list(responses)
        self.requests: list[httpx.Request] = []
        self.waits: list[float] = []

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        return self.responses.pop(0)

    async def sleep(self, seconds: float) -> None:
        self.waits.append(seconds)

    def client(self) -> OpenAICompatibleLLM:
        return OpenAICompatibleLLM(
            model="m",
            base_url="http://llm.test/v1",
            api_key="secret-key",
            transport=httpx.MockTransport(self.handle),
            sleep=self.sleep,
        )


async def test_returns_text_model_and_token_usage() -> None:
    server = Server(httpx.Response(200, json=OK))
    result = await server.client().complete(MESSAGES, seed=5)
    assert (result.text, result.model) == ("جی", "m-2026")
    assert (result.input_tokens, result.output_tokens) == (7, 2)
    request = server.requests[0]
    assert str(request.url) == "http://llm.test/v1/chat/completions"
    assert request.headers["authorization"] == "Bearer secret-key"
    body = json.loads(request.content)
    assert body["seed"] == 5
    assert body["messages"] == [{"role": "user", "content": "سلام"}]


async def test_seed_is_omitted_when_unset() -> None:
    server = Server(httpx.Response(200, json=OK))
    await server.client().complete(MESSAGES)
    assert "seed" not in json.loads(server.requests[0].content)


async def test_rate_limit_waits_as_told_then_retries() -> None:
    server = Server(httpx.Response(429, headers={"retry-after": "7"}), httpx.Response(200, json=OK))
    assert (await server.client().complete(MESSAGES)).text == "جی"
    assert server.waits == [7]


async def test_gives_up_after_repeated_rate_limits() -> None:
    server = Server(*[httpx.Response(429) for _ in range(4)])
    with pytest.raises(LLMError, match="429"):
        await server.client().complete(MESSAGES)
    assert len(server.requests) == 4


async def test_api_key_never_appears_in_errors() -> None:
    server = Server(httpx.Response(401, text="bad key secret-key"))
    with pytest.raises(LLMError) as exc:
        await server.client().complete(MESSAGES)
    assert "401" in str(exc.value)
    assert "secret-key" not in str(exc.value)
    assert len(server.requests) == 1


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(200, text="<html>"),
        httpx.Response(200, json={"choices": []}),
        httpx.Response(200, json={"choices": [{"message": {"content": None}}]}),
        httpx.Response(200, json={"choices": [{"message": {"content": "  "}}]}),
    ],
)
async def test_unusable_reply_is_an_error(response: httpx.Response) -> None:
    with pytest.raises(LLMError):
        await Server(response).client().complete(MESSAGES)


def test_missing_api_key_names_the_variable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    with pytest.raises(LLMError, match="GROQ_API_KEY"):
        build_llm(LLMConfig(provider=Provider.GROQ, model="m"))


def test_ollama_needs_no_key() -> None:
    assert build_llm(LLMConfig(provider=Provider.OLLAMA, model="m")).model == "m"
