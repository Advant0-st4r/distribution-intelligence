"""Run-directory release validation."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any
import json


@dataclass(frozen=True)
class Issue:
    code: str
    path: str
    message: str


def validate_run(root: Path) -> tuple[bool, list[Issue]]:
    issues: list[Issue] = []
    required = ("01_keyword_matrix.json", "02_qualification.json", "run_manifest.json")
    for name in required:
        if not (root / name).is_file():
            issues.append(Issue("missing_artifact", name, "required pipeline artifact is absent"))
    for path in root.glob("*.json"):
        try:
            value: Any = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            issues.append(Issue("invalid_json", path.name, str(exc)))
            continue
        if not isinstance(value, dict):
            issues.append(Issue("invalid_root", path.name, "artifact root must be an object"))
    manifest_path = root / "run_manifest.json"
    if manifest_path.is_file():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        gate = manifest.get("human_approval_gate")
        if not isinstance(gate, dict) or gate.get("send_actions_executed") is not False:
            issues.append(Issue("approval_boundary", "run_manifest.json", "run must stop before sending and record send_actions_executed=false"))
    return not issues, issues
