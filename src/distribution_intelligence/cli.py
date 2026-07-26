"""CLI for the distribution-intelligence MVE suite."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from .conversation import compile_interaction
from .discovery import qualify_batch
from .errors import ContractError, StageExecutionError
from .gate import evaluate_candidates
from .interpretation import interpret_signal
from .io import atomic_write_json, load_json
from .keyword_matrix import compile_keyword_matrix
from .llm import run_llm_command
from .pipeline import run_pipeline
from .validation import validate_run


def _command(name: str, help_text: str, sub) -> argparse.ArgumentParser:
    command = sub.add_parser(name, help=help_text)
    command.add_argument("--input", type=Path, required=True)
    command.add_argument("--output", type=Path, required=True)
    return command


def build_parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(prog="distintel", description="Run evidence-bounded distribution intelligence stages.")
    sub = root.add_subparsers(dest="command", required=True)
    _command("keyword-matrix", "Compile ontology and ICP input into a bounded query batch.", sub)
    _command("qualify", "Validate and qualify a JSON array under the signal_records key.", sub)
    _command("interpret", "Produce an evidence-bounded person-in-situation model.", sub)
    _command("compose", "Compile one human-review-only channel-native interaction.", sub)
    _command("gate", "Apply the mandatory MVE gate and weighted score.", sub)
    run = sub.add_parser("run", help="Run deterministic stages in dependency order.")
    run.add_argument("--input", type=Path, required=True)
    run.add_argument("--output-dir", type=Path, required=True)
    validate = sub.add_parser("validate-run", help="Validate a completed run directory.")
    validate.add_argument("root", type=Path)
    llm = sub.add_parser("llm-stage", help="Run one prompt through an externally configured JSON-in/JSON-out LLM command.")
    llm.add_argument("--command-line", required=True)
    llm.add_argument("--stage", required=True)
    llm.add_argument("--prompt", type=Path, required=True)
    llm.add_argument("--input", type=Path, required=True)
    llm.add_argument("--output", type=Path, required=True)
    llm.add_argument("--model-label", default="externally-configured")
    llm.add_argument("--timeout", type=int, default=180)
    return root


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "keyword-matrix":
            result = compile_keyword_matrix(load_json(args.input))
            atomic_write_json(args.output, result)
        elif args.command == "qualify":
            raw = load_json(args.input)
            records = raw.get("signal_records")
            if not isinstance(records, list):
                raise ContractError("signal_records must be a list")
            atomic_write_json(args.output, qualify_batch(records))
        elif args.command == "interpret":
            atomic_write_json(args.output, interpret_signal(load_json(args.input)))
        elif args.command == "compose":
            atomic_write_json(args.output, compile_interaction(load_json(args.input)))
        elif args.command == "gate":
            atomic_write_json(args.output, evaluate_candidates(load_json(args.input)))
        elif args.command == "run":
            print(json.dumps(run_pipeline(args.input, args.output_dir), indent=2))
            return 0
        elif args.command == "validate-run":
            valid, issues = validate_run(args.root)
            print(json.dumps({"valid": valid, "issues": [issue.__dict__ for issue in issues]}, indent=2))
            return 0 if valid else 1
        elif args.command == "llm-stage":
            output = run_llm_command(command=args.command_line, stage=args.stage, prompt_path=args.prompt, input_payload=load_json(args.input), output_path=args.output, timeout_seconds=args.timeout, model_label=args.model_label)
            print(json.dumps({"written": str(args.output), "keys": sorted(output)}, indent=2))
            return 0
        else:
            return 2
        print(json.dumps({"written": str(args.output)}, indent=2))
        return 0
    except (ContractError, StageExecutionError, OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
