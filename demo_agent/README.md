# Demo agent

A small Urdu telecom-support agent that Jaanch tests against. It is deliberately simple, and a second "broken" version will be used to show Jaanch catching regressions.

Plan (v0.1):

- **LangGraph** graph: classify the request, then call one of three tools: `create_dispute(amount_pkr)`, `get_balance(phone)`, `get_order_status(order_id)`.
- **FastAPI** endpoint `POST /chat` with the contract Jaanch's HTTP connector expects:

  ```json
  {"conversation_id": "abc", "message": "mera bill zyada aa gaya hai"}
  -> {"reply": "...", "tool_calls": [{"name": "create_dispute", "args": {"amount_pkr": 4750}}]}
  ```

- Its own `pyproject.toml`, so the Jaanch package doesn't depend on LangGraph.
- Runs locally with `uvicorn demo_agent.app:app` and in CI as a service for dogfooding.
