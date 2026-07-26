"""Safe JSON I/O and immutable artifact writing."""

from __future__ import annotations

from hashlib import sha256
from pathlib import Path
from typing import Any
import json
import os
import tempfile

from .errors import ContractError


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ContractError(f"cannot read JSON from {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ContractError(f"JSON root must be an object: {path}")
    return value


def atomic_write_json(path: Path, value: Any) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    encoded = (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")
    digest = sha256(encoded).hexdigest()
    fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(encoded)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, path)
    finally:
        if os.path.exists(temp_name):
            os.unlink(temp_name)
    return digest


def nonempty_string(value: Any, field: str, *, max_length: int = 10000) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ContractError(f"{field} must be a non-empty string")
    result = value.strip()
    if len(result) > max_length:
        raise ContractError(f"{field} exceeds maximum length {max_length}")
    return result


def string_list(value: Any, field: str, *, max_items: int = 100) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, list) or len(value) > max_items:
        raise ContractError(f"{field} must be a list with at most {max_items} items")
    output: list[str] = []
    for index, item in enumerate(value):
        output.append(nonempty_string(item, f"{field}[{index}]", max_length=500))
    return output
