# ADR 0001: One core package, interfaces at vendor boundaries

Date: 2026-12-28. Status: accepted.

## Context

Jaanch will be used from a CLI, a GitHub Action, API workers, and an MCP server. It must work with many agent frameworks and with several LLM, speech-to-text and text-to-speech providers, and it must be cheap to test.

## Decision

- All scenario, simulation and scoring logic lives in one Python package, `jaanch`. Every entry point calls it.
- Connectors and LLM clients are `typing.Protocol` interfaces. The core never imports a vendor SDK.
- A `FakeLLM` with scripted replies is part of the package, so tests and load tests need no network or API keys.
- Scenarios are YAML validated by Pydantic (`extra="forbid"`). The JSON Schema is generated from the model and checked in CI.

## Consequences

- Adding a provider or a framework is one new class with its own tests.
- Results are identical across entry points.
- The Protocols must stay small, or every adapter becomes expensive to write.
