# Architecture

Jaanch tests a chat or voice agent the way a real Pakistani caller would use it: in Urdu script, Roman Urdu or mixed Urdu-English. It plays the caller, scores the conversation, and fails CI when quality, latency or cost gets worse.

Requirements (FR-n, NFR-n) are defined in [SPEC.md](SPEC.md). This document covers the v0.1 design (text mode, CLI, GitHub Action) and how later phases plug in without changing the core.

## Design principles

1. **One core package.** Scenarios, simulation and scoring live in `jaanch` (Python). The CLI, the GitHub Action, the API workers (v0.4) and the MCP server (v0.5) all call the same code, so every entry point gives the same result.
2. **Rule checks first, LLM judge last.** Exact checks (right tool called, right amount, right CNIC) are cheap and can't be wrong. The judge only scores what rules can't, and it is trusted only after its agreement with human labels is measured.
3. **Interfaces at every vendor boundary.** The agent connector, the LLM and (later) speech-to-text and text-to-speech each sit behind a small protocol. Swapping a provider means writing one class.
4. **Reproducible runs.** Every run records the model name, caller prompts and seeds (NFR-1). Real models can still vary with a fixed seed, so exact repeats need saved replies (on the roadmap).
5. **Agent output is data, not instructions.** Transcripts are wrapped in delimiters before they reach the judge, and the judge's output is validated against a schema.

## v0.1 components

```mermaid
flowchart LR
    subgraph Inputs
        Y[scenario YAML files]
        C[jaanch.yaml]
    end

    subgraph Core["jaanch core package"]
        L[scenarios.loader<br/>Pydantic + JSON Schema]
        S[simulation.caller<br/>LLM plays the caller]
        R[simulation.runner<br/>one conversation loop]
        RC[scoring.rules<br/>task success, PKR, CNIC, phone]
        U[scoring.urdu<br/>normalisation]
        J[scoring.judge<br/>PASS/FAIL rubric]
        B[baseline.compare<br/>regression gate]
        REP[reporting<br/>JSON, JUnit, HTML]
    end

    subgraph Edges["Interfaces"]
        CON[connectors<br/>HTTP, WebSocket]
        LLM[llm<br/>provider adapters, FakeLLM]
    end

    A[(Agent under test<br/>demo agent in LangGraph)]

    Y --> L --> R
    C --> R
    S --> R
    R <--> CON <--> A
    S --> LLM
    J --> LLM
    R --> RC --> U
    R --> J
    RC --> B
    J --> B
    B --> REP
```

| Module | Job | Status |
|---|---|---|
| `scenarios/` | Load and validate scenario YAML (FR-1, FR-2) | Built |
| `config.py` | Read `jaanch.yaml` | Built |
| `connectors/` | Talk to the agent over HTTP or WebSocket (FR-6) | HTTP built, WebSocket TODO |
| `llm/` | Provider-agnostic LLM access, plus `FakeLLM` for tests | Built: one OpenAI-compatible adapter for Groq, Gemini and Ollama |
| `simulation/caller.py` | LLM that stays in persona and register, uses only scenario facts (FR-5) | Built |
| `simulation/runner.py` | Run conversations concurrently, then score them | Built |
| `scoring/rules.py` | Task success and turn limits (FR-10) | Tool calls, wrong actions and Hindi script built, state endpoint TODO |
| `scoring/urdu/` | Urdu and Roman Urdu normalisation (FR-13), PKR, CNIC and phone checks (FR-12) | CNIC and phone built, rest TODO |
| `scoring/judge.py` | PASS/FAIL rubric judge (FR-11) | Built, not yet measured against human labels |
| `baseline.py` | Fail CI on regressions (FR-18) | TODO |
| `reporting/` | JSON, JUnit XML, HTML (FR-17) | JSON built, rest TODO |
| `cli.py` | `jaanch init`, `validate`, `run` | Built; `run` has no baseline yet |

## One run, step by step

```mermaid
sequenceDiagram
    participant CLI as jaanch run
    participant Run as runner
    participant Caller as caller (LLM)
    participant Agent as agent under test
    participant Rules as rule checks
    participant Judge as LLM judge

    CLI->>Run: scenarios x attempts (asyncio, bounded concurrency)
    loop until hang-up or max_turns
        Run->>Caller: next_turn(history)
        Caller-->>Run: "mera bill zyada aa gaya hai"
        Run->>Agent: send(text)
        Agent-->>Run: reply + tool_calls + latency
    end
    Run->>Rules: tool called? amount right? CNIC right?
    Rules-->>Run: checks
    alt rules passed
        Run->>Judge: transcript (wrapped as data) + rubric
        Judge-->>Run: PASS/FAIL per item + reason
    end
    Run-->>CLI: Conversation with verdict
    CLI->>CLI: compare with baseline, write JSON + JUnit, exit 0 or 1
```

### Verdicts and exit codes

`fail` means the agent did the wrong thing. `error` means the test could not be completed: the agent or the LLM was unreachable or sent something unusable. Errors are left out of the pass rate, so an outage never looks like a drop in quality, but they still fail the run.

| Exit code | Meaning |
|---|---|
| 0 | Every conversation completed and the pass rate is high enough |
| 1 | The pass rate is below `thresholds.min_pass_rate` |
| 2 | A conversation ended in `error`, or the setup is wrong |

### What the caller is told

The caller model sees the goal, persona and facts, but never the success criteria. A caller who knew the expected tool or arguments could steer the agent to the right answer and hide a real failure.

### What the judge can and can't check

The judge sees the facts, the transcript and every tool call. If the agent also reports what each tool returned (`result`), the judge checks amounts, dates and statuses against it. If any result is missing, that part of the rubric is left out in code: a real detail and an invented one look the same, and asking the model to assume the best was not reliable in practice.

Use a different model for the judge than for the agent, so a model isn't grading its own work.

## Data model

`results.py` holds the objects that flow through a run:

- `Turn`: speaker, text, tool calls, latency.
- `Check`: name, passed, reason. Rule checks and judge rubric items both produce these.
- `Conversation`: one scenario attempt with its turns, checks, verdict (`pass`, `fail` or `error`), token usage and cost.
- `RunResult`: all conversations in a run, plus model versions and timing.

From v0.4 the same objects are stored in Postgres (`suites`, `scenarios`, `runs`, `conversations`, `metrics`, `labels`, `audit_log`).

## Later phases plug in at the edges

```mermaid
flowchart TB
    subgraph Entry["Entry points (all call the core package)"]
        CLI[CLI and GitHub Action<br/>v0.1]
        API[FastAPI service<br/>v0.4]
        MCP[MCP server, scoped tools + audit log<br/>v0.5]
    end

    CORE[jaanch core]

    subgraph AWS["AWS, provisioned with Terraform (v0.4)"]
        Q[SQS runs queue + dead-letter queue]
        W[ECS Fargate workers]
        DB[(RDS Postgres)]
        S3[(S3 audio and reports)]
        CW[CloudWatch alarms]
    end

    DASH[Next.js dashboard on Vercel, RTL Urdu]
    OBS[Langfuse + OpenTelemetry<br/>v0.2]

    CLI --> CORE
    API --> Q --> W --> CORE
    MCP --> API
    W --> DB
    W --> S3
    DASH --> API
    CORE -.traces.-> OBS
    W -.metrics.-> CW
```

| Phase | What plugs in | Skill it teaches |
|---|---|---|
| v0.2 | Human labels, judge agreement (Cohen's kappa), Langfuse traces, cost per conversation | Evals and observability |
| v0.3 | Voice connectors (Pipecat, LiveKit), Urdu TTS caller, STT, WER and latency metrics | Voice AI |
| v0.4 | FastAPI, SQS, ECS Fargate, RDS, S3, Terraform, Next.js dashboard | AWS, Terraform, full stack |
| v0.5 | MCP server with per-tool scopes, Redis cache, rate limits, k6 load test | MCP, system design |
| v0.6 | Helm chart on k3s, Prometheus and Grafana | Kubernetes basics |

## Security notes (threat model starts here)

- **Scenario files:** parsed with `yaml.safe_load` and validated by Pydantic with `extra="forbid"`. No code runs from a scenario.
- **Prompt injection from the agent under test:** the judge sees the transcript only inside `<transcript>` delimiters, with an instruction to treat it as data. `<` and `>` are escaped so the agent can't close the delimiters early. The judge's output must parse as JSON with exactly one verdict per rubric item; after one retry the conversation ends in `error`.
- **API keys:** read from environment variables only, never logged, never written to reports. From v0.4 they live in AWS Secrets Manager.
- **Privacy:** recorded calls stay in the user's own storage. From v0.3, CNIC and phone numbers are masked in stored transcripts.
