"""Evidence-bounded person-in-situation interpretation."""

from __future__ import annotations

from typing import Any

from .discovery import normalize_signal_record


def interpret_signal(raw: dict[str, Any]) -> dict[str, Any]:
    record = normalize_signal_record(raw)
    quote = record["exact_pain_quote"]
    environment = record["technical_environment"]
    explicit = [
        f"Source quote: {quote}",
        f"Source platform: {record['source_platform']}",
        f"Technical environment: {', '.join(environment)}" if environment else "Technical environment was not explicit",
    ]
    if record.get("current_workaround"):
        explicit.append(f"Current workaround: {record['current_workaround']}")
    if record.get("time_or_risk_cost"):
        explicit.append(f"Explicit cost: {record['time_or_risk_cost']}")
    unknowns = [
        name for name, value in {
            "decision owner": None,
            "authority to act": None,
            "team norms": None,
            "security constraints": None,
            "switching cost": None,
        }.items() if value is None
    ]
    recurrence = 8 if record["recurring_problem"] == "yes" else 2 if record["recurring_problem"] == "no" else 5
    pain = min(10, max(1, record["signal_score"]))
    workaround = record.get("current_workaround")
    archetype = "tool_stitcher" if workaround else "insufficient_evidence"
    if record.get("time_or_risk_cost") and record["recurring_problem"] == "yes":
        archetype = "organizational_carrier"
    return {
        "signal_source": {"url": record["source_url"], "platform": record["source_platform"]},
        "event": {
            "task": "Resolve or recover the operational problem described in the source quote",
            "environment": environment,
            "trigger": quote,
            "immediate_goal": "Restore a working state without losing the reasoning needed next time",
            "failure": record["problem_cluster"],
            "time_pressure": record.get("time_or_risk_cost") or "unknown",
            "consequence": record.get("time_or_risk_cost") or "unknown",
            "current_workaround": workaround or "unknown",
        },
        "interpretation": {
            "perceived_cause": "unknown",
            "perceived_control": "unknown",
            "desired_relief": "Recover the exact prior action and why it worked" if "recover" in quote.lower() or "remember" in quote.lower() else "Resolve the observed failure with less repeated work",
        },
        "behavioral_trace": {
            "trigger": quote,
            "first_action": workaround or "unknown",
            "escalation": "unknown",
            "failure_point": record["problem_cluster"],
            "post_resolution_behavior": "unknown",
        },
        "social_context": {
            "decision_owner": "unknown",
            "blockers": [],
            "security_constraints": "unknown",
            "status_risk": "unknown",
        },
        "decision_state": {
            "pain_salience": pain,
            "recurrence": recurrence,
            "perceived_fit": 5,
            "trust_requirement": 7,
            "urgency": 6 if record.get("time_or_risk_cost") else 4,
            "switching_cost": 5,
            "security_risk": 5,
            "social_risk": 5,
            "effort_required": 5,
            "authority_to_act": 5,
            "score_basis": "Unknown dimensions use neutral midpoint values and must not be treated as observed evidence",
        },
        "temporary_behavioral_archetype": archetype,
        "explicit_evidence": explicit + record.get("explicit_evidence", []),
        "cautious_inferences": record.get("inferences", []),
        "unknowns": unknowns,
        "falsification_question": "When this happens again, is the main problem finding the prior command, knowing which attempt worked, or understanding why it worked?",
        "suitable_next_action": "public_contribution" if record.get("outreach_surface") else "no_contact_until_channel_is_explicit",
    }
