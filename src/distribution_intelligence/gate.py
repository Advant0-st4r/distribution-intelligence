"""Mandatory executable gate and weighted MVE scoring."""

from __future__ import annotations

from typing import Any

from .errors import ContractError
from .io import nonempty_string

MANDATORY = (
    "directly_advances_current_objective",
    "concrete_output_exists",
    "independently_completable",
    "current_inputs_are_sufficient_or_obtainable",
    "definition_of_done_is_testable",
    "evidence_will_be_created",
    "not_duplicate_of_existing_asset",
    "not_premature_architecture",
    "smaller_valid_unit_does_not_exist",
)
POSITIVE_WEIGHTS = {
    "leverage": 0.22,
    "bottleneck_removal": 0.20,
    "downstream_unlock": 0.18,
    "compounding_value": 0.15,
    "evidence_value": 0.12,
    "time_to_value": 0.08,
    "dependency_reduction": 0.05,
}
PENALTIES = ("scope_risk", "uncertainty_penalty", "maintenance_burden")


def evaluate_candidates(raw: dict[str, Any]) -> dict[str, Any]:
    objective = nonempty_string(raw.get("current_objective"), "current_objective", max_length=1000)
    bottleneck = nonempty_string(raw.get("dominant_bottleneck"), "dominant_bottleneck", max_length=1000)
    candidates = raw.get("candidate_executables")
    if not isinstance(candidates, list) or not candidates:
        raise ContractError("candidate_executables must be a non-empty list")
    admitted: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    for candidate in candidates:
        if not isinstance(candidate, dict):
            raise ContractError("each candidate must be an object")
        candidate_id = nonempty_string(candidate.get("candidate_id"), "candidate_id", max_length=100)
        name = nonempty_string(candidate.get("name"), "name", max_length=200)
        gate = candidate.get("mandatory_gate")
        if not isinstance(gate, dict):
            raise ContractError(f"{candidate_id}.mandatory_gate must be an object")
        failed = [field for field in MANDATORY if gate.get(field) is not True]
        if failed:
            rejected.append({
                "candidate_id": candidate_id,
                "name": name,
                "rejection_reason": f"mandatory gate failed: {', '.join(failed)}",
                "what_would_make_it_executable": candidate.get("what_would_make_it_executable", "Satisfy every mandatory gate with evidence"),
                "reconsider_when": candidate.get("reconsider_when", "The failed conditions become demonstrably true"),
            })
            continue
        inputs = candidate.get("score_inputs")
        if not isinstance(inputs, dict):
            raise ContractError(f"{candidate_id}.score_inputs must be an object")
        normalized: dict[str, float] = {}
        for key in (*POSITIVE_WEIGHTS, *PENALTIES):
            value = inputs.get(key, 0.0)
            if not isinstance(value, (int, float)) or not 0 <= float(value) <= 10:
                raise ContractError(f"{candidate_id}.score_inputs.{key} must be between 0 and 10")
            normalized[key] = float(value)
        positive = sum(normalized[key] * weight for key, weight in POSITIVE_WEIGHTS.items())
        penalty = sum(normalized[key] for key in PENALTIES)
        score = round(positive - penalty, 3)
        admitted.append({
            "mve_id": candidate.get("mve_id") or f"mve-{candidate_id}",
            "candidate_id": candidate_id,
            "name": name,
            "mandatory_gate": {field: True for field in MANDATORY},
            "score_inputs": normalized,
            "mve_score": score,
            "score_reason": candidate.get("score_reason") or f"Advances {objective}; evaluated against bottleneck: {bottleneck}",
        })
    admitted.sort(key=lambda item: (-item["mve_score"], item["candidate_id"]))
    return {"admitted_mves": admitted, "rejected_candidates": rejected}
