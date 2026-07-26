# Distribution Intelligence MVE Suite

Turn one problem/ICP hypothesis into a bounded query lattice, qualify exact public pain evidence, interpret people-in-situation without invented personas, prepare one evidence-constrained interaction, and stop at human approval.

## Why this exists

The source artifacts were prompt-only MVEs. This release adds an executable control plane around them:

```text
Ontology and keyword matrix
→ bounded query batch
→ exact-source signal records
→ deterministic qualification
→ evidence-bounded interpretation
→ channel-native interaction draft
→ human approval gate
```

The system does **not** scrape private sources, send messages, infer private traits, or claim demand from replies.

## Quick start

```bash
python -m pip install -e '.[test]'
distintel run --input examples/run-input.json --output-dir var/example-run
distintel validate-run var/example-run
pytest -q
```

## LLM-driven operation

The original prompts remain in `prompts/`. Any JSON-in/JSON-out LLM CLI can be used without coupling the repository to a provider:

```bash
distintel llm-stage \
  --command-line 'your-llm-cli --json' \
  --stage interpretation \
  --prompt prompts/02_sociotechnical_interpreter.yaml \
  --input signal.json \
  --output interpretation.json \
  --model-label 'declared-model-and-version'
```

The adapter hashes the prompt, input, and output and writes a provenance trace. LLM output remains unapproved until validated and reviewed by a human.

## Production boundary

Verified offline: contracts, query bounds, qualification, interpretation boundaries, conversation constraints, MVE scoring, atomic artifacts, external-command failure handling, and approval-gated run validation.

Not verified without live execution: source accessibility, platform terms, recipient identity, permission, reply quality, demand, or conversion.
