"""Run the recovered V70 source-claim and single-claim domainization stages."""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.knowledge_compilation.models import SourceSection
from app.knowledge_compilation.service import (
    DEFAULT_DOMAINIZATION_CONCURRENCY,
    STAGE_MAX_OUTPUT_TOKENS,
    KnowledgeCompilationService,
    StageOneAttempt,
    StageTwoAttempt,
    select_general_claims,
)
from app.providers.chat import (
    DEEPSEEK_BASE_URL,
    DEEPSEEK_MODEL_ID,
    ChatProviderProfile,
    DeepSeekChatProvider,
)
from app.storage.credentials import CHAT_API_KEY_USERNAME, WindowsCredentialStore

EXPERIMENT_TIMEOUT_SECONDS = 900.0


def _utc_now() -> str:
    return datetime.now(UTC).isoformat()


def _sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _write_text(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value, encoding="utf-8", newline="\n")


def _stage_one_evidence(attempt: StageOneAttempt) -> dict[str, Any]:
    return {
        "status": "succeeded" if attempt.succeeded else "failed",
        "error_code": attempt.error_code,
        "error_message": attempt.error_message,
        "request_sha256": _sha256_text(attempt.request_text),
        "response_sha256": (
            _sha256_text(attempt.raw_content) if attempt.raw_content is not None else None
        ),
        "call": asdict(attempt.call) if attempt.call is not None else None,
        "covered_block_labels": list(attempt.covered_block_labels),
        "uncovered_block_labels": list(attempt.uncovered_block_labels),
        "assertions": len(attempt.output.assertions) if attempt.output is not None else 0,
        "general_claims": (
            len(select_general_claims(attempt.output)) if attempt.output is not None else 0
        ),
    }


def _stage_two_evidence(index: int, attempt: StageTwoAttempt) -> dict[str, Any]:
    return {
        "input_index": index,
        "local_id": attempt.input_claim.local_id,
        "status": "succeeded" if attempt.succeeded else "failed",
        "error_code": attempt.error_code,
        "error_message": attempt.error_message,
        "request_sha256": _sha256_text(attempt.request_text),
        "response_sha256": (
            _sha256_text(attempt.raw_content) if attempt.raw_content is not None else None
        ),
        "call": asdict(attempt.call) if attempt.call is not None else None,
    }


def _write_stage_one(run_dir: Path, attempt: StageOneAttempt) -> None:
    stage_dir = run_dir / "stage1"
    _write_json(stage_dir / "request.json", attempt.request.model_dump(exclude_none=True))
    _write_text(stage_dir / "request.txt", attempt.request_text)
    if attempt.raw_content is not None:
        _write_text(stage_dir / "response.raw.txt", attempt.raw_content)
    if attempt.output is not None:
        _write_json(stage_dir / "result.json", attempt.output.model_dump(mode="json"))
    _write_json(stage_dir / "evidence.json", _stage_one_evidence(attempt))


def _write_stage_two(run_dir: Path, attempts: list[StageTwoAttempt]) -> None:
    stage_dir = run_dir / "stage2"
    evidence: list[dict[str, Any]] = []
    for index, attempt in enumerate(attempts, 1):
        item_dir = stage_dir / f"claim-{index:04d}"
        _write_json(item_dir / "request.json", attempt.request.model_dump(exclude_none=True))
        _write_text(item_dir / "request.txt", attempt.request_text)
        if attempt.raw_content is not None:
            _write_text(item_dir / "response.raw.txt", attempt.raw_content)
        if attempt.output is not None:
            _write_json(item_dir / "result.json", attempt.output.model_dump(mode="json"))
        item_evidence = _stage_two_evidence(index, attempt)
        _write_json(item_dir / "evidence.json", item_evidence)
        evidence.append(item_evidence)
    _write_json(stage_dir / "evidence.json", {"attempts": evidence})


def _aggregate_tokens(
    attempts: list[StageOneAttempt | StageTwoAttempt],
) -> dict[str, int]:
    calls = [attempt.call for attempt in attempts if attempt.call is not None]
    return {
        "model_calls": len(calls),
        "input_tokens": sum(call.input_tokens for call in calls),
        "output_tokens": sum(call.output_tokens for call in calls),
        "cache_hit_tokens": sum(call.cache_hit_tokens for call in calls),
        "cache_miss_tokens": sum(call.cache_miss_tokens for call in calls),
    }


async def run(args: argparse.Namespace) -> int:
    """Execute one recovered first/second-stage experiment and persist all evidence."""

    fixture_path = args.section_json.resolve()
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    section = SourceSection.model_validate(fixture["section"])
    api_key = WindowsCredentialStore().get(CHAT_API_KEY_USERNAME)
    if not api_key:
        raise SystemExit("chat API key is not configured in Windows Credential Manager")

    profile = ChatProviderProfile(
        provider="deepseek",
        model_id=args.model_id,
        base_url=DEEPSEEK_BASE_URL,
        temperature=0.0,
        max_output_tokens=STAGE_MAX_OUTPUT_TOKENS,
        thinking_enabled=True,
        reasoning_effort="high",
    )
    provider = DeepSeekChatProvider(
        api_key,
        profile=profile,
        request_timeout_seconds=EXPERIMENT_TIMEOUT_SECONDS,
    )
    service = KnowledgeCompilationService(provider)

    run_id = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    run_dir = args.output_root.resolve() / run_id
    run_dir.mkdir(parents=True, exist_ok=False)
    manifest_path = run_dir / "manifest.json"
    started_at = _utc_now()
    manifest: dict[str, Any] = {
        "schema_version": "source-claim-experiment-run-v1",
        "run_id": run_id,
        "status": "running",
        "started_at": started_at,
        "finished_at": None,
        "case_id": fixture.get("case_id"),
        "fixture": str(fixture_path),
        "fixture_sha256": hashlib.sha256(fixture_path.read_bytes()).hexdigest(),
        "prompt_identity": service.prompt_identity,
        "model_profile": asdict(profile),
        "max_output_tokens": STAGE_MAX_OUTPUT_TOKENS,
        "stage2_max_concurrency": args.stage2_max_concurrency,
        "third_stage": {"status": "out_of_scope_by_owner_decision"},
    }
    _write_json(manifest_path, manifest)

    stage_one = await service.run_stage_one(section)
    _write_stage_one(run_dir, stage_one)
    stage_two: list[StageTwoAttempt] = []
    if stage_one.output is not None:
        general_claims = select_general_claims(stage_one.output)
        if general_claims:
            stage_two = await service.run_stage_two_batch(
                section,
                general_claims,
                max_concurrency=args.stage2_max_concurrency,
            )
            _write_stage_two(run_dir, stage_two)

    stage_two_failed = sum(1 for attempt in stage_two if not attempt.succeeded)
    all_succeeded = stage_one.succeeded and stage_two_failed == 0
    finished_at = _utc_now()
    manifest.update(
        {
            "status": "succeeded" if all_succeeded else "failed",
            "finished_at": finished_at,
            "duration_seconds": (
                datetime.fromisoformat(finished_at) - datetime.fromisoformat(started_at)
            ).total_seconds(),
            "stage1": _stage_one_evidence(stage_one),
            "stage2": {
                "attempted": len(stage_two),
                "succeeded": len(stage_two) - stage_two_failed,
                "failed": stage_two_failed,
            },
            "tokens": _aggregate_tokens([stage_one, *stage_two]),
        }
    )
    _write_json(manifest_path, manifest)
    print(
        json.dumps(
            {
                "run_dir": str(run_dir),
                "status": manifest["status"],
                "stage1": manifest["stage1"],
                "stage2": manifest["stage2"],
                "tokens": manifest["tokens"],
            },
            ensure_ascii=False,
        )
    )
    return 0 if all_succeeded else 1


def main() -> None:
    """Parse command-line arguments and execute the experiment."""

    parser = argparse.ArgumentParser()
    parser.add_argument("--section-json", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument("--model-id", default=DEEPSEEK_MODEL_ID)
    parser.add_argument(
        "--stage2-max-concurrency",
        type=int,
        default=DEFAULT_DOMAINIZATION_CONCURRENCY,
    )
    args = parser.parse_args()
    if args.stage2_max_concurrency < 1:
        parser.error("--stage2-max-concurrency must be at least one")
    raise SystemExit(asyncio.run(run(args)))


if __name__ == "__main__":
    main()
