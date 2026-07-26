# Architecture

## Authority boundaries

- Public-source collection happens outside this package and must preserve exact URLs and quotes.
- Deterministic code owns validation, qualification, stage ordering, scoring, artifact hashes, and approval state.
- An external LLM may propose structured outputs through the JSON command adapter.
- A human owns contact approval, interpretation acceptance, and every external action.

## Failure modes

- Weak ontology produces noisy queries: bounded first batch and stop/go gate prevent scaling noise.
- Missing evidence produces invented personas: interpretation preserves unknowns and neutral scores.
- Generic messages create spam: compiler requires one exact observation and forbids funnel language.
- LLM output is malformed: adapter rejects non-JSON and records no artifact as successful.
- Human approval is bypassed: run validation fails when `send_actions_executed` is not false.
