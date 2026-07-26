"""Ontology-to-query compiler for the first bounded discovery batch."""

from __future__ import annotations

from itertools import product
from typing import Any

from .errors import ContractError
from .io import nonempty_string, string_list

DEFAULT_PAIN_CLUSTERS = {
    "memory_failure": ["forgot how I fixed", "can't remember what changed", "lost the command", "I know I solved this before"],
    "repeated_work": ["doing this again", "from scratch again", "reinventing the wheel", "same issue again"],
    "debugging_entropy": ["magic command", "random fix", "no idea why it worked", "cannot reproduce"],
    "environment_decay": ["works locally", "fresh install", "dependency hell", "environment drift"],
    "knowledge_bottleneck": ["only person who knows", "tribal knowledge", "ask the senior engineer"],
    "documentation_failure": ["README outdated", "docs don't match", "documentation rot", "nobody updates docs"],
    "tool_seeking": ["is there a tool", "looking for", "alternative to", "need a solution"],
}

SEARCH_PREFIXES = ("how do I", "is there a tool", "anyone else", "why does", "alternative to")


def compile_keyword_matrix(raw: dict[str, Any]) -> dict[str, Any]:
    problem = nonempty_string(raw.get("problem"), "problem", max_length=500)
    target = raw.get("target")
    if not isinstance(target, dict):
        raise ContractError("target must be an object")
    roles = string_list(target.get("roles"), "target.roles", max_items=20)
    environments = string_list(target.get("environments"), "target.environments", max_items=20)
    if not roles or not environments:
        raise ContractError("at least one role and environment are required")
    custom = raw.get("pain_clusters") or {}
    if not isinstance(custom, dict):
        raise ContractError("pain_clusters must be an object")
    clusters: dict[str, list[str]] = {key: list(values) for key, values in DEFAULT_PAIN_CLUSTERS.items()}
    for key, values in custom.items():
        clusters[nonempty_string(key, "pain cluster key", max_length=100)] = string_list(values, f"pain_clusters.{key}", max_items=50)
    recurrence = string_list(raw.get("recurrence_markers"), "recurrence_markers", max_items=20) or ["again", "every time", "keeps happening"]
    exclusions = string_list(raw.get("negative_constraints"), "negative_constraints", max_items=50) or ["tutorial", "course", "SEO", "deleted file recovery"]
    max_queries = raw.get("max_queries", 5)
    if not isinstance(max_queries, int) or not 1 <= max_queries <= 20:
        raise ContractError("max_queries must be an integer from 1 to 20")

    phrases = [phrase for values in clusters.values() for phrase in values]
    candidates: list[dict[str, str]] = []
    seen: set[str] = set()
    for role, environment, phrase, recurrence_marker in product(roles, environments, phrases, recurrence):
        query = f'"{phrase}" "{recurrence_marker}" "{environment}" ({role})'
        if query in seen:
            continue
        seen.add(query)
        candidates.append({
            "query": query,
            "platform": "cross_platform_exact_phrase",
            "purpose": f"Find first-person {problem.lower()} evidence in {environment}",
            "expected_signal": f"{role} describes {phrase} with recurrence",
            "rejection_risk": "Category discussion, tutorials, vendor copy, or role inferred without evidence",
        })
        if len(candidates) >= max_queries:
            break
    return {
        "problem": problem,
        "target": {"roles": roles, "environments": environments},
        "signal_lattice": {
            "identity_signals": {"roles": roles, "environments": environments},
            "symptom_and_failure_clusters": clusters,
            "recurrence_markers": recurrence,
            "search_language": list(SEARCH_PREFIXES),
            "negative_constraints": exclusions,
        },
        "query_batch": candidates,
        "stop_go_gate": {"proceed_to_extraction_min": 8, "refine_queries_range": [4, 7], "stop_and_reframe_max": 3},
    }
