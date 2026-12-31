# Jaanch product spec

Jaanch (جانچ, "check" in Urdu) is an open-source tool that runs simulated Urdu, Roman Urdu and Urdu-English callers against a voice or chat agent, scores each conversation, and fails a pull request when quality, latency or cost gets worse.

Research for this spec was done in December 2026. Vendor prices and language lists change often, so re-check them before choosing providers. See also [ARCHITECTURE.md](ARCHITECTURE.md) and [ROADMAP.md](ROADMAP.md).

## What makes it different

Agent testing is a funded, growing category, but no tool, commercial or open source, handles Urdu properly. Generic simulated callers alone would not be distinctive, because that part is crowded. Jaanch stands out by doing five Urdu-specific things:

1. Normalises Urdu and Roman Urdu text before scoring word error rate (WER).
2. Scores mixed Urdu-English speech fairly.
3. Flags when an agent answers with Hindi vocabulary instead of Urdu (Hindi-accent detection in voice mode is deferred).
4. Checks Pakistani details: PKR amounts (lakh, crore, ڈیڑھ, ڈھائی), CNIC and phone numbers read digit by digit, Gregorian and Islamic dates.
5. Ships an open set of Urdu test scenarios, with its AI judge checked against human ratings.

It plugs into existing agent frameworks (Pipecat, LiveKit, Vapi, Twilio) rather than competing with them.

## Problem and evidence

Teams shipping Urdu voice agents in Pakistan check quality by hand, because testing tools ignore Urdu and off-the-shelf speech models fail on it in ways generic metrics hide.

- **Quality is checked by hand.** Alibaba.com runs about 5,000 Urdu/English sales calls a day in Pakistan. Hindi-trained speech recognition garbled Urdu and could flip the caller's intent, Hindi voices sounded foreign, and quality checks were manual (Telnyx customer story, June 2026).
- **Speech models break on mixed Urdu-English.** Whisper-large-v3 scores a WER of 0.53 on code-switched Urdu against 0.03 for Gemini 2.5 Pro (UrduSpeech, arXiv 2605.17846).
- **Raw WER is misleading for Urdu.** Spelling and spacing variants ("Hoga" vs "Ho ga") count as errors when they are correct, so text must be normalised first (WER We Stand, arXiv 2409.11252).
- **Testing vendors list many languages but not Urdu.** Hamming, LiveKit's audio simulations, Calibrate and Cekura (32 languages, including 9 Indian languages) don't name Urdu (checked December 2026).

## Users

| User | What they need from Jaanch | Examples |
|---|---|---|
| Teams building Urdu voice or chat agents | Regression tests before each release; compare speech providers | Banks, telecoms and startups launching Urdu assistants |
| Developers on Pipecat, LiveKit or Vapi | A drop-in test suite and GitHub Action for Urdu | Freelancers and agencies building bots for Pakistani clients |
| Speech-model builders | A fair, open Urdu benchmark | Urdu speech startups, academic groups |

Why now: agent-testing companies are raising money (Coval raised a $28M Series A in June 2026), and Pakistani banks, telecoms and startups launched Urdu voice products during 2026.

## Goals and non-goals

**Goals**

1. Give Urdu agent teams a repeatable test suite that runs locally and in CI.
2. Publish an open Urdu and Roman Urdu scenario set.
3. Run the whole platform (queue, workers, database, dashboard) as documented, reproducible infrastructure.

**Non-goals**

- Building a voice agent product. Jaanch tests agents; it ships only a small demo agent to test against.
- Training or fine-tuning speech models.
- Phone-network testing at scale. Real phone calls are limited to occasional spot checks.
- Billing, teams and enterprise features. It is self-hosted and open source; users bring their own API keys.
- Languages other than Urdu, Roman Urdu and English.

## Success metrics

Targets to set once v0.1 is live, not promises.

| Area | Metric | Target |
|---|---|---|
| Adoption | GitHub stars; teams running it in CI | 100+ stars; 3+ external teams |
| Usability | Time from clone to first test report | Under 15 minutes |
| Eval quality | AI judge agreement with human labels | Cohen's kappa 0.7+ on 100+ labelled conversations |
| Dataset | Scenarios in the open set | 30 in v0.1, growing with demand |
| Speed | Text-mode suite in CI | Under 5 minutes for 50 scenarios |
| Scale | Load test | 1,000 simulated conversations, results published with p95 |
| Engineering | Test coverage; pipeline | 80%+ on the core package; every merge green |
| Cost | AWS spend | $0 beyond free credits, with a $1 budget alert |

## Phases

| Phase | Delivers |
|---|---|
| v0.1 MVP (text) | `pip install jaanch`; YAML scenarios; simulated Urdu/Roman Urdu callers over HTTP or WebSocket; rule checks and an LLM judge; HTML/JSON/JUnit reports; GitHub Action; LangGraph demo agent; 30 scenarios |
| v0.2 Evals and observability | Human-labelled set and judge-vs-human agreement; Langfuse/OpenTelemetry traces; cost and latency per conversation; comparison of two judge prompts |
| v0.3 Voice | Urdu TTS caller voices; agent audio transcribed by a chosen STT; normalised WER/CER; time to first audio, p50/p95 turn latency; interruption tests |
| v0.4 Platform on AWS | FastAPI service and Next.js dashboard; runs fan out through SQS to ECS Fargate workers; RDS Postgres; S3 audio; CloudWatch; all in Terraform |
| v0.5 MCP and scale | MCP server with per-tool permissions and audit log; Redis caching; per-provider rate limits; load test of 1,000 conversations |
| v0.6 Kubernetes and launch | Helm chart for self-hosting on k3s; case study and launch posts |

Deferred until users ask: Hindi-accent detection in voice mode and a public speech-provider leaderboard.

## Functional requirements

Requirements are numbered so issues, tests and commits can reference them.

| ID | Requirement | Phase |
|---|---|---|
| **Scenarios** | | |
| FR-1 | Define a scenario in YAML: goal, caller persona (register: Urdu script, Roman Urdu or mixed; age; city; patience), opening line, facts the caller holds (amount, CNIC, date), success criteria, max turns | v0.1 |
| FR-2 | Validate scenario files against a JSON Schema and report line-level errors | v0.1 |
| FR-3 | Generate draft scenarios from an agent's description with an LLM, saved for human review, never auto-run | v0.2 |
| FR-4 | Ship an open scenario set across banking, telecom, e-commerce, healthcare appointments, agriculture and government services | v0.1 onward |
| **Simulation** | | |
| FR-5 | Simulate a caller with an LLM that stays in persona and register, and replies only from the scenario's facts | v0.1 |
| FR-6 | Connect to the agent under test over HTTP or WebSocket; Pipecat and LiveKit in voice mode; Vapi and Twilio via adapters | v0.1 (HTTP, WS), v0.3 |
| FR-7 | Voice mode: speak caller turns with an Urdu TTS voice, inject barge-in at set points, add optional phone-line noise and 8 kHz downsampling | v0.3 |
| FR-8 | Replay recorded real calls (user-supplied audio and transcript) as a regression case | v0.3 |
| FR-9 | Run each scenario N times and report pass rate (pass@k) to expose flaky agents | v0.2 |
| **Scoring** | | |
| FR-10 | Task success: compare the agent's final tool calls or a state endpoint against expected values | v0.1 |
| FR-11 | LLM judge with a rubric: correctness, politeness in Urdu norms, staying in the caller's register, no hallucinated facts; binary PASS/FAIL plus reason | v0.1 |
| FR-12 | Pakistani detail checks: PKR amounts (lakh/crore, سوا/ڈیڑھ/ڈھائی/پونے), CNIC (13 digits, dashes), phone numbers, IBAN, Gregorian and Islamic dates | v0.1 |
| FR-13 | Urdu and Roman Urdu normalisation, then WER/CER for agent speech | v0.1 (text), v0.3 (audio) |
| FR-14 | Hindi-vs-Urdu check: flag Hindi-only vocabulary (voice-accent check deferred) | v0.3 |
| FR-15 | Voice metrics: time to first audio, turn latency p50/p95, interruption stop time, talk-over count | v0.3 |
| FR-16 | Cost per conversation from token and audio-minute usage per provider | v0.2 |
| **Reporting and CI** | | |
| FR-17 | Reports as HTML, JSON and JUnit XML, with a transcript, audio (voice mode) and a reason for each failure | v0.1 |
| FR-18 | Compare a run against a saved baseline and fail on regressions past thresholds set in config | v0.1 |
| FR-19 | GitHub Action that runs the suite on pull requests and comments a summary table | v0.1 |
| **Platform** | | |
| FR-20 | Web dashboard: suites, runs, pass-rate trends, failure drill-down, side-by-side transcripts | v0.4 |
| FR-21 | REST API to start runs and fetch results, with API-key auth | v0.4 |
| FR-22 | MCP server exposing `list_suites`, `run_suite`, `get_run`, `explain_failure`, each behind a permission scope, with an audit log | v0.5 |
| **Human review** | | |
| FR-24 | Labelling screen: a reviewer marks conversations PASS/FAIL so judge agreement can be measured | v0.2 |

(FR-23, the speech-provider leaderboard, is deferred.)

## Non-functional requirements

| ID | Area | Requirement |
|---|---|---|
| NFR-1 | Reproducibility | Same scenario, seed and model versions give the same report; model versions and prompts are recorded with every run |
| NFR-2 | Speed | Text-mode suite of 50 scenarios under 5 minutes in CI with 10 parallel workers |
| NFR-3 | Scale | 1,000 simulated conversations in one run without dropped jobs; failed jobs land in a dead-letter queue |
| NFR-4 | Provider limits | Per-provider rate limits and retries with backoff, so a run never trips a vendor's 429 limit repeatedly |
| NFR-5 | Cost | Redis cache of TTS audio and STT results keyed by text, voice and model; dry-run mode estimates cost before a run |
| NFR-6 | Security | Users' API keys never logged, encrypted at rest (Secrets Manager); least-privilege IAM per service; MCP tools gated by scope |
| NFR-7 | Privacy | Real call recordings stay in the user's own bucket; a redaction step masks CNIC and phone numbers in stored transcripts |
| NFR-8 | Observability | Every LLM, STT and TTS call traced with latency, tokens and cost; service metrics in Prometheus/Grafana; CloudWatch alarms on queue age and error rate |
| NFR-9 | Portability | Runs fully local with Docker Compose; cloud via Terraform; self-host via Helm on k3s |
| NFR-10 | Provider-agnostic | STT, TTS and LLM behind small adapter interfaces; at least two providers each; fallback when one fails |
| NFR-11 | Quality | 80%+ unit test coverage on the core package; typed Python (mypy) and TypeScript (strict); lint in CI |
| NFR-12 | Accessibility and language | Dashboard renders Urdu right to left correctly (Nastaliq-friendly font); Roman Urdu shown left to right |
| NFR-13 | Licensing | Code Apache-2.0; scenario set CC-BY-4.0; third-party datasets (e.g. Common Voice) downloaded at run time, never re-hosted |

## Tech stack

| Layer | Choice | Why |
|---|---|---|
| Core and CLI | Python 3.12, Typer, Pydantic, asyncio, httpx, websockets | Async suits many concurrent conversations |
| Demo agent | LangGraph behind FastAPI | A realistic agent to test against, kept out of the core's dependencies |
| Voice connectors | Pipecat and LiveKit clients; raw WebSocket; Twilio adapter for spot checks | Plug into frameworks teams already use |
| API | FastAPI, SQLAlchemy 2, Alembic | Standard, typed, async |
| Dashboard | Next.js (App Router), TypeScript, Tailwind, Recharts; RTL support for Urdu | Full-stack view of runs |
| Queue and workers | SQS + dead-letter queue (Redis Streams locally) | Fan-out, retries, failure isolation |
| Data | Postgres (RDS), Redis, S3 | Simple, cheap, standard |
| LLM and speech | Adapter interface; Deepgram Nova-3 `ur`, AssemblyAI; Azure, ElevenLabs or Uplift TTS; a frontier LLM | Provider-agnostic with fallback |
| Evals and tracing | Langfuse, OpenTelemetry | Measured quality, latency and cost |
| Infrastructure | Terraform, ECS Fargate, ECR, IAM, Secrets Manager, CloudWatch; Vercel for the dashboard | Reproducible cloud setup |
| Self-host | Docker Compose; Helm chart on k3s; Prometheus + Grafana | Run anywhere |
| Testing | Pytest, Vitest, React Testing Library, Playwright, k6 | Every layer tested in CI |
| MCP | Official MCP Python SDK | Let coding agents run and read suites |

## Data model and APIs

Seven Postgres tables (v0.4). Audio lives in S3 and large transcripts as JSONB.

| Table | Key columns | Notes |
|---|---|---|
| suites | id, name, agent_endpoint, connector_type, config (JSONB), created_at | One suite per agent under test |
| scenarios | id, suite_id, slug, domain, register, yaml (text), schema_version | Mirrors the YAML files in the repo |
| runs | id, suite_id, git_sha, trigger (cli/ci/api/mcp), status, model_versions (JSONB), started_at, finished_at, cost_usd | One run = one suite execution |
| conversations | id, run_id, scenario_id, attempt, verdict, transcript (JSONB), audio_s3_key, cost_usd, trace_id | One per scenario attempt (pass@k) |
| metrics | conversation_id, name, value, unit | Long format: wer, ttfa_ms, turn_p95_ms, interruption_stop_ms, judge_score |
| labels | conversation_id, reviewer, verdict, note, created_at | Human labels for judge agreement |
| audit_log | id, actor (API key/MCP client), action, target, scope, created_at | Every API and MCP action |

REST API (v0.4):

| Method and path | Purpose |
|---|---|
| `POST /v1/runs` | Start a run for a suite (optional git SHA, scenario filter, attempts) |
| `GET /v1/runs/{id}` | Run status, summary, pass rate, cost |
| `GET /v1/runs/{id}/conversations` | Paged conversations with verdicts and metrics |
| `GET /v1/conversations/{id}` | Transcript, signed audio URL (15 min), metrics, judge reasons |
| `POST /v1/conversations/{id}/labels` | Add a human label |
| `GET /v1/suites/{id}/trend` | Pass rate and p95 latency over recent runs |

MCP tools (v0.5): `list_suites` (read), `run_suite` (run scope, capped attempts), `get_run` (read), `explain_failure` (read). Every call is written to `audit_log`.

## Evaluation method

Jaanch is only credible if its own judge is measured: every score it reports is either a rule check or an LLM judge whose agreement with human labels is published.

**How scoring works**

1. **Rule checks first** (cheap, exact): task success from tool calls or a state endpoint; PKR, CNIC, phone and date parsing; max turns; banned phrases.
2. **Normalise, then measure text:** Urdu normalisation (letter forms, spacing, diacritics; building on `urdunorm`, Apache-2.0) and a Roman Urdu spelling map, then WER/CER. Raw and normalised WER are reported side by side.
3. **LLM judge last:** binary PASS/FAIL per rubric item with a one-line reason, never a 1–10 score. A frontier model by default; an open Urdu model as a baseline.

**Measuring the judge** (following Hamel Husain's method and "Testing the Testers", arXiv 2511.04133)

1. Run the demo agent and one deliberately broken agent through 80+ scenarios.
2. Read 100+ transcripts and group failures into 5–10 themes (wrong register, wrong amount, Hindi words, hallucinated policy, gave up early).
3. Label 100+ conversations by hand; keep 30% as a held-out set.
4. Tune the judge prompt on the rest; report agreement (Cohen's kappa, precision and recall on FAIL) on the held-out set.
5. Re-check agreement whenever the judge prompt or model changes; the check runs in CI.

**Baselines to publish**

| Comparison | Why it matters |
|---|---|
| Raw WER vs normalised WER on the same Urdu audio | Shows how much spelling variants inflate error |
| Two STT providers on code-switched Urdu | A public, reproducible comparison on Pakistani speech |
| Two judge prompts or models vs human labels | Shows the judge is trustworthy, not assumed |
| LangGraph demo agent vs a hand-written tool loop | Shows what the framework changes, measured on the same scenarios |
| Demo agent v1 vs v2 after a prompt fix | Shows the CI gate catching and confirming a fix |

**Data:** own scenarios (CC-BY-4.0), maintainer-recorded clips with consent, FLEURS `ur_pk` (CC-BY-4.0) and Common Voice Urdu (CC0, downloaded at run time, not re-hosted). Record consent for any human voices used.

## Infrastructure, CI/CD and security

Everything runs three ways from the same images: Docker Compose locally, AWS via Terraform for the live demo, and a Helm chart on k3s for self-hosting.

**AWS** (all in Terraform, one `envs/demo` workspace)

| Resource | Use | Cost note |
|---|---|---|
| ECS Fargate | `api` service (FastAPI) and `worker` service; worker count scales on SQS queue depth | Scale workers to 0 when idle |
| SQS | Runs queue + dead-letter queue (3 retries) | Free tier covers demo volume |
| RDS Postgres (t4g.micro) | Suites, runs, results | Largest fixed cost; stop when idle |
| Redis (small Fargate task) | TTS/STT cache, rate-limit counters | Cheaper than ElastiCache |
| S3 | Audio, reports; lifecycle rule deletes after 30 days | Cents |
| Secrets Manager | Provider API keys | Per secret per month |
| CloudWatch | Logs, alarms on queue age, 5xx rate, DLQ depth; billing alarm | Log retention 14 days |
| IAM | One role per service, least privilege; GitHub Actions deploys through OIDC, no long-lived keys | Free |

Avoid a NAT gateway (the usual surprise cost): use public subnets with security groups, or VPC endpoints for S3.

**CI/CD (GitHub Actions)**

1. On every PR: ruff, mypy, Pytest with coverage; ESLint, `tsc`, Vitest + React Testing Library; Playwright end-to-end on the dashboard; Jaanch's own text-mode suite against the demo agent.
2. Terraform `fmt`, `validate` and `plan`, with the plan posted as a PR comment.
3. On merge to main: build and push images to ECR, `terraform apply`, rolling deploy to ECS, smoke test.
4. Nightly: voice-mode suite and judge-agreement check.
5. On tag: publish `jaanch` to PyPI and the GitHub Action to the Marketplace.

**Observability:** OpenTelemetry traces from API to worker to each LLM/STT/TTS call; Langfuse for LLM traces, prompts and cost; Prometheus and Grafana dashboards in the Helm deployment; Sentry for exceptions.

**Security**

- Threat model in the repo: leaked provider keys, malicious scenario files, prompt injection from the agent under test into the judge, MCP misuse.
- Scenario YAML parsed safely (no code execution); judge prompts wrap agent output as data with clear delimiters; judge output validated against a schema.
- MCP server: per-tool scopes, a cap on attempts per call, an audit log, and a dry-run cost estimate before `run_suite`.
- Dependency scanning (Dependabot), container scanning (Trivy) and secrets scanning (gitleaks) in CI.

## Cost plan

The project is built at $0 using free tiers and credits. A full AWS demo stack would cost roughly $40–80 a month (estimate), so it runs only on free credits and is destroyed after the demo is recorded.

| Part | Free route |
|---|---|
| Caller and judge LLM | Free API tiers (Gemini, Groq) or local open models with Ollama; `FakeLLM` for load tests |
| Urdu STT | Deepgram free credit; local Whisper as backup |
| Urdu TTS | Azure and ElevenLabs free monthly allowances; every clip cached so each line is generated once |
| AWS | New-account free credits, used only in v0.4; $1 budget alert; no NAT gateway; `terraform destroy` after the demo |
| Phone calls | None: test over WebSocket and audio files |
| Everything else | GitHub, Actions, PyPI, Vercel, Langfuse and Sentry free plans; k3s, Prometheus and Grafana locally |

Avoid OpenAI `tts-1` and `gpt-4o-mini-tts` as defaults: OpenAI retires them on 6 Jan 2027.

## Risks

| Risk | Impact | Mitigation |
|---|---|---|
| Too little Urdu test data | Weak benchmark, weak judge | Record own clips; use FLEURS and Common Voice; ask Urdu speakers to label |
| A testing vendor adds Urdu | Less distinctive | Lead on Pakistani details, Roman Urdu and the open labelled set; contribute upstream |
| API costs grow | Maintainer spend | Cache, dry-run estimates, small suites in CI, voice runs nightly only, users bring own keys |
| AWS bill surprise | Maintainer spend | Billing alarm, no NAT gateway, scale to 0, documented `terraform destroy` |
| Scope creep | Never finishes | Ship v0.1 first; each phase is releasable on its own |
| LLM judge disagrees with humans | Untrustworthy results | Publish agreement; fall back to rule checks where kappa is low |
| Wrong number and date rules | False failures | Ask 2–3 native Urdu speakers to review the PKR and date rules |

## Sources

Coval funding (SiliconANGLE); Hamming language support; LiveKit agent simulations docs; Calibrate (PyPI); Cekura multilingual testing; Testing the Testers (arXiv 2511.04133); UrduSpeech (arXiv 2605.17846); WER We Stand (arXiv 2409.11252); Telnyx and Alibaba.com customer story; Deepgram pricing and Nova-3 Urdu; AssemblyAI Urdu; ElevenLabs supported languages; OpenAI text-to-speech guide; urdunorm (PyPI); FLEURS dataset.
