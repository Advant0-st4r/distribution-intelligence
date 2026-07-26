"""Channel-native, evidence-constrained interaction compilation."""

from __future__ import annotations

from typing import Any

from .errors import ContractError
from .io import nonempty_string

ALLOWED_CHANNELS = {"reddit", "discord", "github", "hackernews", "linkedin"}
ALLOWED_TYPES = {"public_contribution", "diagnostic_reply", "permissioned_dm", "artifact_offer", "no_contact"}
FORBIDDEN_PHRASES = (
    "revolutionize",
    "streamline",
    "leverage ai",
    "i came across your profile",
    "book a call",
    "schedule a call",
)


def compile_interaction(raw: dict[str, Any]) -> dict[str, Any]:
    signal = raw.get("signal_record")
    human = raw.get("human_signal_record")
    if not isinstance(signal, dict) or not isinstance(human, dict):
        raise ContractError("signal_record and human_signal_record are required objects")
    channel = nonempty_string(raw.get("channel"), "channel", max_length=50).lower()
    interaction_type = nonempty_string(raw.get("interaction_type"), "interaction_type", max_length=50)
    if channel not in ALLOWED_CHANNELS:
        raise ContractError(f"unsupported channel: {channel}")
    if interaction_type not in ALLOWED_TYPES:
        raise ContractError(f"unsupported interaction_type: {interaction_type}")
    if interaction_type == "no_contact":
        return {
            "action": "no_contact",
            "why_appropriate_now": "Evidence, permission, or a useful contribution is insufficient",
            "message": "",
            "evidence_used": [],
            "unsupported_claim_check": "pass",
            "expected_learning": "none until evidence or permission changes",
            "stop_condition": "Do not contact",
            "human_approval_required": True,
        }
    quote = nonempty_string(signal.get("exact_pain_quote"), "signal_record.exact_pain_quote", max_length=1000)
    question = nonempty_string(human.get("falsification_question"), "human_signal_record.falsification_question", max_length=500)
    contribution = raw.get("useful_contribution")
    if contribution is not None:
        contribution = nonempty_string(contribution, "useful_contribution", max_length=1200)
    observed = _compact_quote(quote)
    if contribution:
        message = f'You described: “{observed}”\n\nOne practical distinction that may help: {contribution}\n\n{question}'
    else:
        message = f'You described: “{observed}”\n\nI do not want to infer more than the post establishes. {question}'
    lowered = message.lower()
    violations = [phrase for phrase in FORBIDDEN_PHRASES if phrase in lowered]
    if violations:
        raise ContractError(f"compiled message contains forbidden phrases: {violations}")
    return {
        "action": interaction_type,
        "why_appropriate_now": f"Uses one explicit observation and one falsifiable question in a {channel}-appropriate low-friction format",
        "message": message,
        "evidence_used": [quote, signal.get("source_url")],
        "unsupported_claim_check": "pass",
        "expected_learning": "Clarify the actual failure, recurrence, or workaround without pushing the recipient into a funnel",
        "stop_condition": "Stop after one contribution or question; do not follow up without response or permission",
        "human_approval_required": True,
        "send_executed": False,
    }


def _compact_quote(value: str, limit: int = 260) -> str:
    compact = " ".join(value.split())
    return compact if len(compact) <= limit else compact[: limit - 1].rstrip() + "…"
