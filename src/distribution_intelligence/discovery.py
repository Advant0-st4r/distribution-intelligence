"""Signal-record validation and deterministic qualification."""

from __future__ import annotations

from typing import Any
from urllib.parse import urlparse

from .errors import ContractError
from .io import nonempty_string, string_list

QUALIFYING_FIELDS = (
    "first_person_professional_pain",
    "concrete_technical_environment",
    "recurrence",
    "time_or_operational_cost",
    "manual_workaround",
    "existing_solution_failure",
    "explicit_solution_seeking",
)


def normalize_signal_record(raw: dict[str, Any]) -> dict[str, Any]:
    platform = nonempty_string(raw.get("source_platform"), "source_platform", max_length=100)
    source_url = nonempty_string(raw.get("source_url"), "source_url", max_length=2000)
    parsed = urlparse(source_url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ContractError("source_url must be an absolute HTTP(S) URL")
    quote = nonempty_string(raw.get("exact_pain_quote"), "exact_pain_quote", max_length=5000)
    if len(quote.split()) < 3:
        raise ContractError("exact_pain_quote is too short to establish an operational signal")
    recurring = raw.get("recurring_problem", "unclear")
    tool_seeking = raw.get("tool_seeking", "unclear")
    if recurring not in {"yes", "no", "unclear"}:
        raise ContractError("recurring_problem must be yes, no, or unclear")
    if tool_seeking not in {"yes", "no", "unclear"}:
        raise ContractError("tool_seeking must be yes, no, or unclear")
    explicit = string_list(raw.get("explicit_evidence"), "explicit_evidence", max_items=30)
    inferences = string_list(raw.get("inferences"), "inferences", max_items=30)
    record = {
        "source_platform": platform,
        "source_url": source_url,
        "published_at": raw.get("published_at"),
        "exact_pain_quote": quote,
        "speaker_role_explicit": _optional_string(raw.get("speaker_role_explicit")),
        "technical_environment": string_list(raw.get("technical_environment"), "technical_environment", max_items=30),
        "problem_cluster": nonempty_string(raw.get("problem_cluster"), "problem_cluster", max_length=200),
        "recurring_problem": recurring,
        "time_or_risk_cost": _optional_string(raw.get("time_or_risk_cost")),
        "current_workaround": _optional_string(raw.get("current_workaround")),
        "existing_solution_failure": _optional_string(raw.get("existing_solution_failure")),
        "tool_seeking": tool_seeking,
        "outreach_surface": _optional_string(raw.get("outreach_surface")),
        "explicit_evidence": explicit,
        "inferences": inferences,
    }
    score, reasons = qualification_score(record)
    supplied_score = raw.get("signal_score")
    if supplied_score is not None and (not isinstance(supplied_score, int) or not 1 <= supplied_score <= 10):
        raise ContractError("signal_score must be an integer from 1 to 10")
    record["signal_score"] = supplied_score if supplied_score is not None else min(10, 2 + score)
    record["qualification"] = {"criteria_met": score, "accepted": score >= 3, "reasons": reasons}
    return record


def qualification_score(record: dict[str, Any]) -> tuple[int, list[str]]:
    quote_lower = record["exact_pain_quote"].lower()
    checks = {
        "first_person_professional_pain": any(token in quote_lower.split() for token in ("i", "we", "my", "our")),
        "concrete_technical_environment": bool(record.get("technical_environment")),
        "recurrence": record.get("recurring_problem") == "yes" or any(term in quote_lower for term in ("again", "every time", "keeps", "repeated")),
        "time_or_operational_cost": bool(record.get("time_or_risk_cost")),
        "manual_workaround": bool(record.get("current_workaround")),
        "existing_solution_failure": bool(record.get("existing_solution_failure")),
        "explicit_solution_seeking": record.get("tool_seeking") == "yes" or any(term in quote_lower for term in ("looking for", "need a tool", "is there a tool", "alternative")),
    }
    reasons = [key for key, value in checks.items() if value]
    return len(reasons), reasons


def qualify_batch(records: list[dict[str, Any]]) -> dict[str, Any]:
    normalized = [normalize_signal_record(record) for record in records]
    accepted = [record for record in normalized if record["qualification"]["accepted"]]
    rejected = [record for record in normalized if not record["qualification"]["accepted"]]
    if len(accepted) >= 8:
        decision = "proceed_to_interpretation"
    elif len(accepted) >= 4:
        decision = "refine_queries"
    else:
        decision = "stop_and_reframe"
    return {"accepted": accepted, "rejected": rejected, "counts": {"input": len(records), "accepted": len(accepted), "rejected": len(rejected)}, "stop_go_decision": decision}


def _optional_string(value: Any) -> str | None:
    if value is None:
        return None
    return nonempty_string(value, "optional string", max_length=2000)
