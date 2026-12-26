"""Run the owner-supplied third-stage causal split against saved K13 claims."""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.knowledge_compilation.models import (
    DomainizationPayload,
    SourceClaimsPayload,
    SourceSection,
)
from app.knowledge_compilation.service import STAGE_MAX_OUTPUT_TOKENS
from app.knowledge_compilation.split_service import (
    DEFAULT_SPLIT_CONCURRENCY,
    ClaimSplitAttempt,
    ClaimSplitService,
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
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def _write_text(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value, encoding="utf-8", newline="\n")


def _load_successful_domainizations(source_run: Path) -> dict[str, str]:
    stage_dir = source_run / "stage2"
    results: dict[str, str] = {}
    if not stage_dir.is_dir():
        return results
    for claim_dir in sorted(stage_dir.glob("claim-*")):
        evidence_path = claim_dir / "evidence.json"
        result_path = claim_dir / "result.json"
        if not evidence_path.is_file() or not result_path.is_file():
            continue
        evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
        if evidence.get("status") != "succeeded":
            continue
        payload = DomainizationPayload.model_validate_json(
            result_path.read_text(encoding="utf-8")
        )
        result = payload.results[0]
        results[result.local_id] = result.domainized_claim
    return results


def _final_claims(
    stage_one: SourceClaimsPayload,
    domainizations: dict[str, str],
) -> list[dict[str, object]]:
    final: list[dict[str, object]] = []
    for claim in stage_one.assertions:
        text = claim.claim
        origin = "stage1_domainized_claim"
        if claim.claim_type == "一般性声明":
            if claim.local_id in domainizations:
                text = domainizations[claim.local_id]
                origin = "stage2_domainized_claim"
            else:
                origin = "stage1_general_claim_after_stage2_failure"
        final.append(
            {
                "local_id": claim.local_id,
                "text": text,
                "origin": origin,
                "claim_type": claim.claim_type,
                "source_anchors": list(claim.source_anchors),
            }
        )
    return final


def _prepare_inputs(
    section: SourceSection,
    claims: list[dict[str, object]],
) -> tuple[list[tuple[str, str, str]], list[dict[str, object]]]:
    blocks = {block.label: block for block in section.blocks}
    runnable: list[tuple[str, str, str]] = []
    skipped: list[dict[str, object]] = []
    for claim in claims:
        local_id = str(claim["local_id"])
        anchors = [str(anchor) for anchor in claim["source_anchors"]]
        if len(anchors) != 1:
            skipped.append(
                {
                    "local_id": local_id,
                    "reason": "multiple_source_anchors_require_explicit_context_policy",
                    "source_anchors": anchors,
                }
            )
            continue
        runnable.append((local_id, str(claim["text"]), blocks[anchors[0]].text))
    return runnable, skipped


def _attempt_evidence(
    attempt: ClaimSplitAttempt,
    prepared: dict[str, object],
    source_block_id: str | None,
) -> dict[str, Any]:
    return {
        "local_id": attempt.request.local_id,
        "status": "succeeded" if attempt.succeeded else "failed",
        "error_code": attempt.error_code,
        "error_message": attempt.error_message,
        "input_claim": attempt.request.text,
        "input_claim_origin": prepared["origin"],
        "source_block_id": source_block_id,
        "request_sha256": _sha256_text(attempt.request_text),
        "response_sha256": (
            _sha256_text(attempt.raw_content)
            if attempt.raw_content is not None
            else None
        ),
        "call": asdict(attempt.call) if attempt.call is not None else None,
        "result": attempt.output.model_dump(mode="json")
        if attempt.output is not None
        else None,
    }


async def run(args: argparse.Namespace) -> int:
    """Execute third-stage calls over a saved first/second-stage run."""

    source_run = args.source_run.resolve()
    source_manifest = json.loads(
        (source_run / "manifest.json").read_text(encoding="utf-8")
    )
    fixture_path = Path(str(source_manifest["fixture"]))
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    section = SourceSection.model_validate(fixture["section"])
    stage_one = SourceClaimsPayload.model_validate_json(
        (source_run / "stage1" / "result.json").read_text(encoding="utf-8")
    )
    domainizations = _load_successful_domainizations(source_run)
    claims = _final_claims(stage_one, domainizations)
    if args.local_ids:
        known_ids = {str(claim["local_id"]) for claim in claims}
        unknown_ids = sorted(set(args.local_ids) - known_ids)
        if unknown_ids:
            raise SystemExit(f"unknown upstream local_id values: {unknown_ids}")
        selected_ids = set(args.local_ids)
        claims = [claim for claim in claims if str(claim["local_id"]) in selected_ids]
    runnable, skipped = _prepare_inputs(section, claims)
    prepared_by_id = {str(claim["local_id"]): claim for claim in claims}
    blocks_by_label = {block.label: block for block in section.blocks}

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
    service = ClaimSplitService(provider)

    run_id = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    run_dir = args.output_root.resolve() / run_id
    run_dir.mkdir(parents=True, exist_ok=False)
    started_at = _utc_now()
    started_clock = datetime.fromisoformat(started_at)
    manifest: dict[str, Any] = {
        "schema_version": "claim-split-experiment-run-v1",
        "run_id": run_id,
        "status": "running",
        "started_at": started_at,
        "finished_at": None,
        "case_id": fixture.get("case_id"),
        "selected_local_ids": args.local_ids or "all",
        "source_run": str(source_run),
        "source_run_manifest_sha256": hashlib.sha256(
            (source_run / "manifest.json").read_bytes()
        ).hexdigest(),
        "final_upstream_claims": len(claims),
        "runnable_inputs": len(runnable),
        "skipped_inputs": skipped,
        "prompt_identity": service.prompt_identity,
        "model_profile": asdict(profile),
        "max_output_tokens": STAGE_MAX_OUTPUT_TOKENS,
        "request_timeout_seconds": EXPERIMENT_TIMEOUT_SECONDS,
        "max_concurrency": args.max_concurrency,
    }
    _write_json(run_dir / "manifest.json", manifest)

    attempts = await service.run_batch(runnable, max_concurrency=args.max_concurrency)
    rule_counts: dict[str, int] = {
        "": 0,
        "同因多果": 0,
        "普通因果": 0,
        "同主并列谓词": 0,
        "措施目的": 0,
    }
    evidence_rows: list[dict[str, Any]] = []
    for index, attempt in enumerate(attempts, 1):
        item_dir = run_dir / "claims" / f"claim-{index:04d}"
        _write_json(item_dir / "request.json", attempt.request.model_dump(mode="json"))
        _write_text(item_dir / "request.txt", attempt.request_text)
        if attempt.raw_content is not None:
            _write_text(item_dir / "response.raw.txt", attempt.raw_content)
        if attempt.output is not None:
            _write_json(
                item_dir / "result.json", attempt.output.model_dump(mode="json")
            )
            rule_counts[attempt.output.split_rule] += 1
        prepared = prepared_by_id[attempt.request.local_id]
        anchor = str(prepared["source_anchors"][0])
        evidence = _attempt_evidence(
            attempt, prepared, blocks_by_label[anchor].source_block_id
        )
        _write_json(item_dir / "evidence.json", evidence)
        evidence_rows.append(evidence)
    _write_json(run_dir / "evidence.json", {"claims": evidence_rows})

    calls = [attempt.call for attempt in attempts if attempt.call is not None]
    failed = sum(1 for attempt in attempts if not attempt.succeeded)
    finished_at = _utc_now()
    all_succeeded = failed == 0 and not skipped
    manifest.update(
        {
            "status": "succeeded" if all_succeeded else "failed",
            "finished_at": finished_at,
            "duration_seconds": (
                datetime.fromisoformat(finished_at) - started_clock
            ).total_seconds(),
            "attempted": len(attempts),
            "succeeded": len(attempts) - failed,
            "failed": failed,
            "rule_counts": rule_counts,
            "tokens": {
                "model_calls": len(calls),
                "input_tokens": sum(call.input_tokens for call in calls),
                "output_tokens": sum(call.output_tokens for call in calls),
                "cache_hit_tokens": sum(call.cache_hit_tokens for call in calls),
                "cache_miss_tokens": sum(call.cache_miss_tokens for call in calls),
            },
        }
    )
    _write_json(run_dir / "manifest.json", manifest)
    print(
        json.dumps(
            {
                "run_dir": str(run_dir),
                "status": manifest["status"],
                "attempted": len(attempts),
                "succeeded": len(attempts) - failed,
                "failed": failed,
                "rule_counts": rule_counts,
                "tokens": manifest["tokens"],
            },
            ensure_ascii=False,
        )
    )
    return 0 if all_succeeded else 1


def main() -> None:
    """Parse arguments and run the third-stage experiment."""

    parser = argparse.ArgumentParser()
    parser.add_argument("--source-run", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument("--local-id", action="append", default=[], dest="local_ids")
    parser.add_argument("--model-id", default=DEEPSEEK_MODEL_ID)
    parser.add_argument(
        "--max-concurrency", type=int, default=DEFAULT_SPLIT_CONCURRENCY
    )
    args = parser.parse_args()
    if args.max_concurrency < 1:
        parser.error("--max-concurrency must be at least one")
    raise SystemExit(asyncio.run(run(args)))


if __name__ == "__main__":
    main()
