import pytest

from jaanch.llm import FakeLLM, Message


async def test_fake_llm_replays_in_order() -> None:
    llm = FakeLLM(["pehla", "doosra"])
    msg = [Message(role="user", content="hi")]
    assert await llm.complete(msg) == "pehla"
    assert await llm.complete(msg) == "doosra"
    with pytest.raises(RuntimeError):
        await llm.complete(msg)
