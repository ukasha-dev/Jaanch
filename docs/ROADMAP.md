# Roadmap

Each release is usable on its own and adds one or two skills. Estimates assume 10–12 hours a week. IDs refer to [SPEC.md](SPEC.md).

## v0.1 — Text-mode MVP (weeks 1–3)

- [x] Repo, Apache-2.0 licence, package layout, CI (ruff, mypy, pytest)
- [x] Scenario schema (Pydantic + published JSON Schema), loader, `jaanch validate`, `jaanch init`
- [x] CNIC and Pakistani phone checks
- [x] Demo agent: a small Urdu support bot built with **LangGraph** behind FastAPI (`demo_agent/`), with a broken variant
- [x] HTTP connector
- [ ] WebSocket connector
- [x] LLM adapter for Groq, Gemini and Ollama (one OpenAI-compatible client), plus `FakeLLM`
- [x] Try the adapter and caller prompt against a real provider (Groq)
- [ ] Stop low-patience callers hanging up after one unhelpful reply
- [x] Caller simulator: goal, persona prompt, register rules, hang-up token
- [x] Conversation runner with bounded concurrency
- [x] `jaanch run` with rule checks, a JSON report and a minimum pass rate
- [x] Task success from tool calls
- [ ] Task success from a state endpoint (FR-10)
- [ ] PKR amounts (lakh, crore, سوا, ڈیڑھ, ڈھائی, پونے), IBAN, Gregorian and Islamic dates (FR-12)
- [ ] Banned-phrase check
- [ ] Line numbers in scenario validation errors (FR-2)
- [ ] Save and replay LLM replies, so reruns are repeatable and free (NFR-1)
- [ ] Urdu and Roman Urdu normalisation (build on `urdunorm`)
- [ ] PASS/FAIL rubric judge with JSON output validated by Pydantic
- [ ] JUnit XML and simple HTML reports
- [ ] Baseline comparison and regression thresholds; `jaanch run` exits 1 on regression
- [ ] GitHub Action that runs the suite on pull requests and comments a summary
- [ ] 30 scenarios across 3 domains
- [ ] README quick start, demo video, publish to PyPI

## v0.2 — Evals and observability

- [ ] Label 100+ conversations by hand (keep 30% held out)
- [ ] Measure judge agreement (Cohen's kappa, precision and recall on FAIL); check it in CI
- [ ] Compare two judge prompts or models, and the LangGraph agent against a hand-written tool loop
- [ ] Langfuse and OpenTelemetry traces; cost and latency per conversation
- [ ] pass@k: run each scenario N times to expose flaky agents
- [ ] Draft scenarios from an agent description, for human review (FR-3)
- [ ] Labelling screen (FR-24)
- [ ] Fall back to a second LLM provider when one fails (NFR-10)
- [ ] Dry-run cost estimate (NFR-5)
- [ ] Dependabot and gitleaks in CI

## v0.3 — Voice

- [ ] Urdu TTS caller voices, STT on agent audio, raw vs normalised WER
- [ ] Time to first audio, p50/p95 turn latency, interruption tests
- [ ] Pipecat and LiveKit connectors
- [ ] Hindi-vs-Urdu vocabulary check (FR-14)
- [ ] Replay recorded calls (FR-8)
- [ ] Mask CNIC and phone numbers in stored transcripts (NFR-7)

## v0.4 — Platform on AWS

- [ ] FastAPI service and Next.js dashboard (Urdu right to left)
- [ ] SQS + dead-letter queue, ECS Fargate workers, RDS Postgres, S3, CloudWatch
- [ ] Docker Compose for the full stack locally (NFR-9); Trivy image scans; Sentry
- [ ] Everything in Terraform; GitHub Actions deploys through OIDC
- [ ] $1 billing alarm on day one; no NAT gateway; `terraform destroy` after the demo

## v0.5 — MCP and scale

- [ ] MCP server: `list_suites`, `run_suite`, `get_run`, `explain_failure`, per-tool scopes, audit log
- [ ] Redis cache, per-provider rate limits
- [ ] Load test of 1,000 simulated conversations; publish p95

## v0.6 — Kubernetes and launch

- [ ] Helm chart on k3s; Prometheus and Grafana
- [ ] Open scenario set and case study

## Not planned for now

Hindi-accent detection and a public speech-provider leaderboard (FR-23). Add them if users ask.
