# ADR 0001 — Deterministic control plane with an external LLM adapter

## Decision

Keep stage ordering, validation, scoring, provenance, and human approval deterministic. Invoke LLMs only through a JSON-in/JSON-out command boundary.

## Why

The cognitive stages benefit from LLMs, but provider coupling and unvalidated natural-language output would make runs difficult to reproduce or audit.

## Tradeoff

Operators must configure an external command, and provider-specific streaming features are not exposed. In return, the repository remains portable and evidence boundaries remain testable.
