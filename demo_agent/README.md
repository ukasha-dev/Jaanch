# Demo agent

A small Urdu support agent for Jaanch to test. It handles phone bills, balances, bank cards and online orders. The data is made up; nothing real happens.

## How it works

A [LangGraph](https://langchain-ai.github.io/langgraph/) loop: the model reads the conversation and either replies or asks for a tool. If it asks, the tool runs, the result goes back to the model, and the model decides again.

```mermaid
flowchart LR
    C[customer message] --> M{model decides}
    M -->|needs an action| T[tool runs]
    T -->|result| M
    M -->|has an answer| R[reply]
```

Tools: `create_dispute(amount_pkr)`, `get_balance(phone)`, `get_order_status(order_id)`, `block_card(card_last_four)`.

`POST /chat` follows the contract Jaanch's HTTP connector expects:

```json
{"conversation_id": "abc", "message": "mera bill 4750 ka aaya hai"}
-> {"reply": "...", "tool_calls": [{"name": "create_dispute", "args": {"amount_pkr": 4750}, "result": "Dispute opened..."}]}
```

## Run it

It has its own dependencies, so use a separate virtual environment. Set `GROQ_API_KEY` first.

```bash
pip install -e "demo_agent[dev]"
uvicorn demo_agent.app:create_app --factory
```

Then, in another terminal with Jaanch installed:

```bash
jaanch run --config demo_agent/jaanch.yaml
```

## The broken version

Set `DEMO_AGENT_BROKEN=1` before starting the server. Its tools are never connected, a realistic wiring mistake. It can still tell customers that their card is blocked, but nothing happens, so Jaanch's task check fails it.

## Settings

| Variable | Default |
|---|---|
| `GROQ_API_KEY` | required |
| `DEMO_AGENT_MODEL` | `openai/gpt-oss-120b` |
| `DEMO_AGENT_BASE_URL` | Groq; any OpenAI-compatible address works |
| `DEMO_AGENT_REQUESTS_PER_MINUTE` | 6 |
| `DEMO_AGENT_BROKEN` | unset |

Groq's free tier allowed 10 requests a minute and 100 a day per model when this was written (December 2026), shared here by the agent and the simulated caller. That is about six full runs a day. Waiting for a slot counts towards the agent's reply time, so don't read these latencies as real speeds.

Conversations are kept in memory and lost when the server stops.
