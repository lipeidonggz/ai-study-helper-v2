"""Third-stage single-layer causal split using the owner-supplied prompt."""

from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass

from pydantic import ValidationError

from app.knowledge_compilation.models import (
    ClaimSplitRequest,
    ClaimSplitResult,
    ClaimSplitTextOnlyRequest,
    ComponentClaimSplitResult,
)
from app.knowledge_compilation.prompts import (
    CLAIM_SPLIT_PROMPT,
    CLAIM_SPLIT_PROMPT_SHA256,
    CLAIM_SPLIT_PROMPT_VERSION,
)
from app.knowledge_compilation.service import (
    STAGE_MAX_OUTPUT_TOKENS,
    CompilationContractError,
    validation_error_message,
)
from app.providers.chat import (
    ChatCompletionResult,
    ChatMessage,
    ChatProvider,
    ChatProviderError,
)

DEFAULT_SPLIT_CONCURRENCY = 10
_COMPONENT_CHECK_PROMPT_VERSIONS = frozenset(
    {
        "claim-causal-split-v11",
        "claim-causal-split-v12",
        "claim-causal-split-v13",
        "claim-causal-split-v14",
        "claim-causal-split-v15",
        "claim-causal-split-v16",
        "claim-causal-split-v17",
        "claim-causal-split-v18",
        "claim-causal-split-v19",
        "claim-causal-split-v20",
        "claim-causal-split-v21",
        "claim-causal-split-v22",
        "claim-causal-split-v23",
        "claim-causal-split-v24",
        "claim-causal-split-v25",
        "claim-causal-split-v26",
        "claim-causal-split-v27",
    }
)
_TEXT_ONLY_PROMPT_VERSIONS = frozenset(
    {
        "claim-causal-split-v14",
        "claim-causal-split-v15",
        "claim-causal-split-v16",
        "claim-causal-split-v17",
        "claim-causal-split-v18",
        "claim-causal-split-v19",
        "claim-causal-split-v20",
        "claim-causal-split-v21",
        "claim-causal-split-v22",
        "claim-causal-split-v23",
        "claim-causal-split-v24",
    }
)
_BLANK_SOURCE_ALLOWED_PROMPT_VERSIONS = frozenset(
    {
        "claim-causal-split-v17",
        "claim-causal-split-v18",
        "claim-causal-split-v19",
        "claim-causal-split-v20",
        "claim-causal-split-v21",
        "claim-causal-split-v22",
        "claim-causal-split-v23",
        "claim-causal-split-v24",
        "claim-causal-split-v25",
        "claim-causal-split-v26",
        "claim-causal-split-v27",
    }
)
_PARTIAL_ORDINARY_CAUSE_PROMPT_VERSIONS = frozenset(
    {
        "claim-causal-split-v3",
        "claim-causal-split-v4",
        "claim-causal-split-v5",
        "claim-causal-split-v6",
        "claim-causal-split-v7",
        "claim-causal-split-v15",
        "claim-causal-split-v16",
        "claim-causal-split-v17",
        "claim-causal-split-v18",
        "claim-causal-split-v19",
        "claim-causal-split-v20",
        "claim-causal-split-v21",
        "claim-causal-split-v22",
        "claim-causal-split-v23",
        "claim-causal-split-v24",
        "claim-causal-split-v25",
        "claim-causal-split-v26",
        "claim-causal-split-v27",
    }
)


@dataclass(frozen=True, slots=True)
class ClaimSplitAttempt:
    """Complete evidence for one causal-split call, including explicit failures."""

    request: ClaimSplitRequest | ClaimSplitTextOnlyRequest
    request_text: str
    raw_content: str | None
    call: ChatCompletionResult | None
    output: ClaimSplitResult | ComponentClaimSplitResult | None
    error_code: str | None
    error_message: str | None

    @property
    def succeeded(self) -> bool:
        """Return whether a contract-valid split result was produced."""

        return self.output is not None and self.error_code is None


def build_claim_split_request(
    local_id: str, text: str, context: str
) -> tuple[ClaimSplitRequest | ClaimSplitTextOnlyRequest, str]:
    """Build the active prompt's declared request, omitting context when disabled."""

    if CLAIM_SPLIT_PROMPT_VERSION in _TEXT_ONLY_PROMPT_VERSIONS:
        request: ClaimSplitRequest | ClaimSplitTextOnlyRequest = ClaimSplitTextOnlyRequest(
            local_id=local_id, text=text
        )
    else:
        request = ClaimSplitRequest(local_id=local_id, text=text, context=context)
    request_text = json.dumps(
        request.model_dump(mode="json"),
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return request, request_text


def _validate_split_identity_and_members(
    request: ClaimSplitRequest | ClaimSplitTextOnlyRequest,
    output: ClaimSplitResult | ComponentClaimSplitResult,
) -> None:
    if output.local_id != request.local_id:
        raise CompilationContractError(
            "stage3_local_id_mismatch",
            "split result local_id does not exactly match the input",
        )
    if output.input_claim != request.text:
        raise CompilationContractError(
            "stage3_input_claim_mismatch",
            "split result input_claim does not exactly match the input text",
        )
    if (
        isinstance(output, ComponentClaimSplitResult)
        and CLAIM_SPLIT_PROMPT_VERSION not in _BLANK_SOURCE_ALLOWED_PROMPT_VERSIONS
        and any(
            not check.source_text.strip() or not check.resolved_text.strip()
            for record in output.member_check_records
            for check in record.component_checks
        )
    ):
        raise CompilationContractError(
            "stage3_source_text_missing",
            "source_text may be blank only for prompts that permit absent components",
        )
    if output.split_rule == "普通因果":
        allowed_counts = (
            {1, 2} if CLAIM_SPLIT_PROMPT_VERSION in _PARTIAL_ORDINARY_CAUSE_PROMPT_VERSIONS else {2}
        )
        if len(output.member_check_records) not in allowed_counts:
            raise CompilationContractError(
                "stage3_ordinary_cause_member_count",
                "ordinary causality member count does not match the active prompt contract",
            )
    source_key = request.text.strip()
    member_keys = [record.claim.strip() for record in output.member_check_records]
    if any(member == source_key for member in member_keys):
        raise CompilationContractError(
            "stage3_original_claim_repeated",
            "member_check_records must not repeat the original input claim",
        )
    if len(member_keys) != len(set(member_keys)):
        raise CompilationContractError(
            "stage3_member_duplicate",
            "member_check_records must not contain duplicate claim text",
        )


class ClaimSplitService:
    """Run the frozen third-stage prompt through an injected chat provider."""

    def __init__(self, provider: ChatProvider) -> None:
        self._provider = provider

    @property
    def prompt_identity(self) -> dict[str, str]:
        """Return the immutable third-stage prompt identity."""

        return {
            "version": CLAIM_SPLIT_PROMPT_VERSION,
            "sha256": CLAIM_SPLIT_PROMPT_SHA256,
        }

    async def run_one(
        self,
        local_id: str,
        text: str,
        context: str,
    ) -> ClaimSplitAttempt:
        """Judge or split one final upstream claim without semantic repair."""

        request, request_text = build_claim_split_request(local_id, text, context)
        messages = [
            ChatMessage(role="system", content=CLAIM_SPLIT_PROMPT),
            ChatMessage(role="user", content=request_text),
        ]
        try:
            call = await self._provider.complete(
                messages,
                max_output_tokens=STAGE_MAX_OUTPUT_TOKENS,
            )
        except ChatProviderError as error:
            return ClaimSplitAttempt(
                request=request,
                request_text=request_text,
                raw_content=None,
                call=None,
                output=None,
                error_code=error.code,
                error_message=error.message,
            )

        raw_content = call.content
        try:
            if call.finish_reason not in {None, "stop"}:
                raise CompilationContractError(
                    "stage3_model_incomplete",
                    f"split call returned finish_reason={call.finish_reason!r}",
                )
            decoded = json.loads(raw_content)
            result_model = (
                ComponentClaimSplitResult
                if CLAIM_SPLIT_PROMPT_VERSION in _COMPONENT_CHECK_PROMPT_VERSIONS
                else ClaimSplitResult
            )
            output = result_model.model_validate(decoded)
            _validate_split_identity_and_members(request, output)
        except json.JSONDecodeError as error:
            return ClaimSplitAttempt(
                request=request,
                request_text=request_text,
                raw_content=raw_content,
                call=call,
                output=None,
                error_code="stage3_response_invalid_json",
                error_message=str(error),
            )
        except ValidationError as error:
            return ClaimSplitAttempt(
                request=request,
                request_text=request_text,
                raw_content=raw_content,
                call=call,
                output=None,
                error_code="stage3_response_contract_invalid",
                error_message=validation_error_message(error),
            )
        except CompilationContractError as error:
            return ClaimSplitAttempt(
                request=request,
                request_text=request_text,
                raw_content=raw_content,
                call=call,
                output=None,
                error_code=error.code,
                error_message=error.message,
            )

        return ClaimSplitAttempt(
            request=request,
            request_text=request_text,
            raw_content=raw_content,
            call=call,
            output=output,
            error_code=None,
            error_message=None,
        )

    async def run_batch(
        self,
        inputs: list[tuple[str, str, str]],
        *,
        max_concurrency: int = DEFAULT_SPLIT_CONCURRENCY,
    ) -> list[ClaimSplitAttempt]:
        """Process independent claims concurrently and preserve input order."""

        if max_concurrency < 1:
            raise ValueError("max_concurrency must be at least one")
        semaphore = asyncio.Semaphore(max_concurrency)

        async def run_one(local_id: str, text: str, context: str) -> ClaimSplitAttempt:
            async with semaphore:
                return await self.run_one(local_id, text, context)

        return list(
            await asyncio.gather(
                *(run_one(local_id, text, context) for local_id, text, context in inputs)
            )
        )
