"""Sequential orchestration with explicit approval and evidence boundaries."""

from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from typing import Any
import json

from .conversation import compile_interaction
from .discovery import qualify_batch
from .interpretation import interpret_signal
from .io import atomic_write_json, load_json
from .keyword_matrix import compile_keyword_matrix


def run_pipeline(input_path: Path, output_dir: Path) -> dict[str, Any]:
    raw = load_json(input_path)
    output_dir.mkdir(parents=True, exist_ok=True)
    matrix = compile_keyword_matrix(raw["keyword_input"])
    atomic_write_json(output_dir / "01_keyword_matrix.json", matrix)
    records = raw.get("signal_records") or []
    if not isinstance(records, list):
        raise ValueError("signal_records must be a list")
    qualification = qualify_batch(records) if records else {"accepted": [], "rejected": [], "counts": {"input": 0, "accepted": 0, "rejected": 0}, "stop_go_decision": "await_signal_collection"}
    atomic_write_json(output_dir / "02_qualification.json", qualification)
    interpretations: list[dict[str, Any]] = []
    interactions: list[dict[str, Any]] = []
    channel = raw.get("channel", "reddit")
    interaction_type = raw.get("interaction_type", "diagnostic_reply")
    contribution = raw.get("useful_contribution")
    for index, record in enumerate(qualification["accepted"], start=1):
        interpreted = interpret_signal(record)
        interpretations.append(interpreted)
        atomic_write_json(output_dir / f"03_interpretation_{index:02d}.json", interpreted)
        compiled = compile_interaction({
            "signal_record": record,
            "human_signal_record": interpreted,
            "channel": channel,
            "interaction_type": interaction_type,
            "useful_contribution": contribution,
        })
        interactions.append(compiled)
        atomic_write_json(output_dir / f"04_interaction_{index:02d}.json", compiled)
    manifest = {
        "run_id": raw.get("run_id") or sha256(input_path.read_bytes()).hexdigest()[:16],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "source_input": str(input_path),
        "stage_order": ["keyword_matrix", "qualification", "interpretation", "conversation_compilation", "human_approval"],
        "counts": {"queries": len(matrix["query_batch"]), "signals": len(records), "qualified": len(qualification["accepted"]), "interactions_prepared": len(interactions)},
        "stop_go_decision": qualification["stop_go_decision"],
        "human_approval_gate": {"status": "awaiting_human_review", "send_actions_executed": False},
        "evidence_boundary": {
            "known": "Only fields present in the provided signal records and deterministic transformations are treated as known",
            "inferred": "Interpretation fields are explicitly bounded and neutral defaults are labelled",
            "unknown": "Live source validity, recipient identity, permissions, response, and demand remain unverified",
        },
    }
    atomic_write_json(output_dir / "run_manifest.json", manifest)
    return manifest
