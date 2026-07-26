"""Provider-agnostic external LLM command adapter with provenance capture."""

from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from typing import Any
import json
import shlex
import subprocess

from .errors import ContractError, StageExecutionError
from .io import atomic_write_json


def run_llm_command(*, command: str, stage: str, prompt_path: Path, input_payload: dict[str, Any], output_path: Path, timeout_seconds: int = 180, model_label: str = "externally-configured") -> dict[str, Any]:
    if not command.strip():
        raise ContractError("LLM command is empty")
    if not prompt_path.is_file():
        raise ContractError(f"prompt does not exist: {prompt_path}")
    if not 1 <= timeout_seconds <= 3600:
        raise ContractError("timeout_seconds must be between 1 and 3600")
    prompt = prompt_path.read_text(encoding="utf-8")
    envelope = {
        "stage": stage,
        "system_prompt": prompt,
        "input": input_payload,
        "output_requirement": "Return one JSON object only. Separate explicit evidence, inference, and unknowns.",
    }
    encoded = json.dumps(envelope, ensure_ascii=False).encode("utf-8")
    try:
        completed = subprocess.run(shlex.split(command), input=encoded, capture_output=True, timeout=timeout_seconds, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise StageExecutionError(f"LLM command failed to execute: {exc}") from exc
    if completed.returncode != 0:
        stderr = completed.stderr.decode("utf-8", errors="replace")[:2000]
        raise StageExecutionError(f"LLM command returned {completed.returncode}: {stderr}")
    stdout = completed.stdout.decode("utf-8", errors="strict")
    try:
        output = json.loads(stdout)
    except json.JSONDecodeError as exc:
        raise StageExecutionError(f"LLM output is not valid JSON: {exc}") from exc
    if not isinstance(output, dict):
        raise StageExecutionError("LLM output root must be an object")
    digest = atomic_write_json(output_path, output)
    trace = {
        "stage": stage,
        "model_label": model_label,
        "executed_at": datetime.now(timezone.utc).isoformat(),
        "prompt_path": str(prompt_path),
        "prompt_sha256": sha256(prompt.encode("utf-8")).hexdigest(),
        "input_sha256": sha256(json.dumps(input_payload, sort_keys=True).encode("utf-8")).hexdigest(),
        "output_path": str(output_path),
        "output_sha256": digest,
        "human_approval_required": True,
        "external_action_executed": False,
    }
    atomic_write_json(output_path.with_suffix(output_path.suffix + ".trace.json"), trace)
    return output
