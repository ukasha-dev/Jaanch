# Jaanch (جانچ)

**An Urdu-first test and CI tool for voice and chat agents.**

> Status: early development (v0.0.1). `jaanch run` plays simulated callers against an HTTP agent and scores them with rule checks and an LLM judge. The judge has not been measured against human ratings yet. Urdu normalisation and baseline comparison are being built. See the [roadmap](docs/ROADMAP.md).

Teams building agents for Pakistani users mostly check quality by hand, because agent-testing tools don't handle Urdu. Jaanch plays simulated callers who speak Urdu script, Roman Urdu or mixed Urdu-English, scores each conversation, and fails your pull request when quality, latency or cost gets worse.

What it checks that generic tools don't:

- **Urdu and Roman Urdu normalisation** before comparing text, so spelling variants like "hoga" and "ho ga" aren't counted as errors.
- **Pakistani details:** rupee amounts (lakh, crore, ڈیڑھ, ڈھائی), CNIC and phone numbers, dates.
- **Register:** does the agent reply in the way the caller speaks?
- **An open scenario set**, with the AI judge's agreement with human ratings published.

## Quick start

```bash
pip install -e ".[dev]"        # PyPI release comes with v0.1
jaanch init my-agent-tests
jaanch validate my-agent-tests/scenarios
```

Then set your agent's endpoint and a model name in `my-agent-tests/jaanch.yaml`, put the provider's key in `GROQ_API_KEY` or `GEMINI_API_KEY` (Ollama needs none), and run:

```bash
jaanch run --config my-agent-tests/jaanch.yaml
```

Your agent needs one endpoint that accepts `{"conversation_id": "...", "message": "..."}` and returns `{"reply": "...", "tool_calls": [{"name": "...", "args": {}, "result": "..."}]}`. `result` is optional: it is what the tool returned, and without it the judge can't check details such as dates or reference numbers.

## A scenario

```yaml
slug: bill-dispute-roman-urdu
domain: telecom
persona:
  register: roman_urdu   # urdu_script | roman_urdu | mixed
  city: Rawalpindi
  patience: low
goal: Get the overcharged bill disputed; the bill shows the amount in the facts
opening: "Assalam o alaikum, mera bill zyada aa gaya hai"
facts:
  amount_pkr: 4750
  phone: "0300-1234567"
success:
  tool_called: create_dispute
  args: {amount_pkr: 4750}
max_turns: 12
```

Editors can autocomplete scenario files using [`schemas/scenario.schema.json`](schemas/scenario.schema.json).

## How it works

1. An LLM plays the caller, staying in persona and using only the scenario's facts.
2. Jaanch talks to your agent over HTTP or WebSocket (voice connectors come later).
3. **Rule checks** run first: the right tool, the right amount, the right CNIC.
4. An **LLM judge** scores the rest as PASS/FAIL per rubric item, with a reason.
5. The run is compared with a baseline, and CI fails on regressions.

Step 5 is not built yet. Details: [product spec](docs/SPEC.md), [architecture](docs/ARCHITECTURE.md) and [roadmap](docs/ROADMAP.md).

## Development

```bash
pip install -e ".[dev]"
ruff check . && ruff format --check . && mypy && pytest
python scripts/export_schema.py   # after changing the scenario model
```

## Licence

Code: Apache-2.0. Scenario files: CC-BY-4.0.
