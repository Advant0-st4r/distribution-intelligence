# Deployment

This is a filesystem-oriented CLI, not a hosted messaging service.

```bash
docker build -f infra/Dockerfile -t distribution-intelligence-mve:1.0.0 .
docker run --rm distribution-intelligence-mve:1.0.0 --help
```

Mount input and output directories for runs. Do not bake tokens, private data, or recipient material into images. External LLM credentials belong to the invoked provider CLI or secret manager, never run artifacts.
