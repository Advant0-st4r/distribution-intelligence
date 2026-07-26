from __future__ import annotations

import json
from pathlib import Path
import sys

import pytest

from distribution_intelligence.cli import main
from distribution_intelligence.conversation import compile_interaction
from distribution_intelligence.discovery import normalize_signal_record, qualify_batch
from distribution_intelligence.errors import ContractError, StageExecutionError
from distribution_intelligence.gate import evaluate_candidates
from distribution_intelligence.interpretation import interpret_signal
from distribution_intelligence.keyword_matrix import compile_keyword_matrix
from distribution_intelligence.llm import run_llm_command
from distribution_intelligence.pipeline import run_pipeline
from distribution_intelligence.validation import validate_run


def signal() -> dict:
    return {
        "source_platform": "Reddit",
        "source_url": "https://example.invalid/thread",
        "exact_pain_quote": "I keep doing this deployment investigation again and shell history does not tell me which attempt worked.",
        "speaker_role_explicit": "SRE",
        "technical_environment": ["Kubernetes", "terminal"],
        "problem_cluster": "debugging entropy",
        "recurring_problem": "yes",
        "time_or_risk_cost": "one hour repeated investigation",
        "current_workaround": "shell history",
        "existing_solution_failure": "no causal context",
        "tool_seeking": "unclear",
        "outreach_surface": "public thread",
        "signal_score": 8,
        "explicit_evidence": [],
        "inferences": [],
    }


def test_keyword_matrix_is_bounded() -> None:
    result = compile_keyword_matrix({"problem": "Context loss", "target": {"roles": ["SRE"], "environments": ["Kubernetes"]}, "max_queries": 5})
    assert len(result["query_batch"]) == 5
    assert all("SRE" in item["query"] for item in result["query_batch"])


def test_keyword_matrix_requires_role_and_environment() -> None:
    with pytest.raises(ContractError):
        compile_keyword_matrix({"problem": "x", "target": {"roles": [], "environments": []}})


def test_signal_normalization_accepts_evidence_rich_record() -> None:
    record = normalize_signal_record(signal())
    assert record["qualification"]["accepted"] is True
    assert record["qualification"]["criteria_met"] >= 3


def test_signal_rejects_relative_url() -> None:
    bad = signal() | {"source_url": "/thread"}
    with pytest.raises(ContractError):
        normalize_signal_record(bad)


def test_batch_stop_go_gate() -> None:
    result = qualify_batch([signal()] * 8)
    assert result["stop_go_decision"] == "proceed_to_interpretation"


def test_interpretation_keeps_unknowns() -> None:
    result = interpret_signal(signal())
    assert "authority to act" in result["unknowns"]
    assert result["temporary_behavioral_archetype"] in {"tool_stitcher", "organizational_carrier"}


def test_conversation_has_no_pitch_or_send() -> None:
    human = interpret_signal(signal())
    result = compile_interaction({"signal_record": signal(), "human_signal_record": human, "channel": "reddit", "interaction_type": "diagnostic_reply", "useful_contribution": "separate command recovery from causal recovery"})
    assert result["send_executed"] is False
    assert "book a call" not in result["message"].lower()
    assert signal()["exact_pain_quote"][:20] in result["message"]


def test_no_contact_returns_empty_message() -> None:
    human = interpret_signal(signal())
    result = compile_interaction({"signal_record": signal(), "human_signal_record": human, "channel": "github", "interaction_type": "no_contact"})
    assert result["message"] == ""


def gate_candidate(all_true: bool = True) -> dict:
    mandatory = {key: all_true for key in (
        "directly_advances_current_objective", "concrete_output_exists", "independently_completable",
        "current_inputs_are_sufficient_or_obtainable", "definition_of_done_is_testable",
        "evidence_will_be_created", "not_duplicate_of_existing_asset", "not_premature_architecture",
        "smaller_valid_unit_does_not_exist")}
    return {"candidate_id": "one", "name": "One", "mandatory_gate": mandatory, "score_inputs": {"leverage": 10, "bottleneck_removal": 10, "downstream_unlock": 10, "compounding_value": 10, "evidence_value": 10, "time_to_value": 10, "dependency_reduction": 10, "scope_risk": 1, "uncertainty_penalty": 1, "maintenance_burden": 1}}


def test_gate_rejects_any_failed_condition() -> None:
    result = evaluate_candidates({"current_objective": "x", "dominant_bottleneck": "y", "candidate_executables": [gate_candidate(False)]})
    assert not result["admitted_mves"]
    assert result["rejected_candidates"]


def test_gate_scores_admitted_candidate() -> None:
    result = evaluate_candidates({"current_objective": "x", "dominant_bottleneck": "y", "candidate_executables": [gate_candidate()]})
    assert result["admitted_mves"][0]["mve_score"] == 7.0


def test_pipeline_writes_approval_gated_run(tmp_path: Path) -> None:
    input_path = tmp_path / "input.json"
    input_path.write_text(json.dumps({"keyword_input": {"problem": "Context loss", "target": {"roles": ["SRE"], "environments": ["Kubernetes"]}}, "signal_records": [signal()], "channel": "reddit", "interaction_type": "diagnostic_reply"}), encoding="utf-8")
    output = tmp_path / "run"
    manifest = run_pipeline(input_path, output)
    assert manifest["human_approval_gate"]["send_actions_executed"] is False
    valid, issues = validate_run(output)
    assert valid, issues


def test_validator_detects_approval_boundary(tmp_path: Path) -> None:
    root = tmp_path / "run"
    root.mkdir()
    for name in ("01_keyword_matrix.json", "02_qualification.json"):
        (root / name).write_text("{}", encoding="utf-8")
    (root / "run_manifest.json").write_text(json.dumps({"human_approval_gate": {"send_actions_executed": True}}), encoding="utf-8")
    valid, issues = validate_run(root)
    assert not valid
    assert any(issue.code == "approval_boundary" for issue in issues)


def test_llm_adapter_records_trace(tmp_path: Path) -> None:
    prompt = tmp_path / "prompt.txt"
    prompt.write_text("Return JSON", encoding="utf-8")
    input_path = tmp_path / "echo_llm.py"
    input_path.write_text("import json,sys; data=json.load(sys.stdin); json.dump({'stage': data['stage']},sys.stdout)", encoding="utf-8")
    output = tmp_path / "out.json"
    result = run_llm_command(command=f"{sys.executable} {input_path}", stage="test", prompt_path=prompt, input_payload={"x": 1}, output_path=output)
    assert result == {"stage": "test"}
    assert output.with_suffix(".json.trace.json").is_file()


def test_llm_adapter_rejects_non_json(tmp_path: Path) -> None:
    prompt = tmp_path / "prompt.txt"
    prompt.write_text("Return JSON", encoding="utf-8")
    script = tmp_path / "bad.py"
    script.write_text("print('not json')", encoding="utf-8")
    with pytest.raises(StageExecutionError):
        run_llm_command(command=f"{sys.executable} {script}", stage="test", prompt_path=prompt, input_payload={}, output_path=tmp_path / "out.json")


def test_cli_run_and_validate(tmp_path: Path) -> None:
    input_path = tmp_path / "input.json"
    input_path.write_text(json.dumps({"keyword_input": {"problem": "Context loss", "target": {"roles": ["SRE"], "environments": ["Kubernetes"]}}, "signal_records": []}), encoding="utf-8")
    output = tmp_path / "run"
    assert main(["run", "--input", str(input_path), "--output-dir", str(output)]) == 0
    assert main(["validate-run", str(output)]) == 0
