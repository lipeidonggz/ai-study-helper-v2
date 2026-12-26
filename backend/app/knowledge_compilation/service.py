"""Execution of the recovered source-claim and per-claim domainization stages."""

from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass

from pydantic import ValidationError

from app.knowledge_compilation.models import (
    DomainizationPayload,
    DomainizationRequest,
    GeneralClaimInput,
    SourceClaim,
    SourceClaimsPayload,
    SourceClaimsRequest,
    SourceSection,
    SourceUnitRequest,
)
from app.knowledge_compilation.prompts import (
    DOMAINIZATION_PROMPT,
    DOMAINIZATION_PROMPT_SHA256,
    DOMAINIZATION_PROMPT_VERSION,
    SOURCE_CLAIMS_PROMPT,
    SOURCE_CLAIMS_PROMPT_SHA256,
    SOURCE_CLAIMS_PROMPT_VERSION,
)
from app.providers.chat import (
    ChatCompletionResult,
    ChatMessage,
    ChatProvider,
    ChatProviderError,
)

STAGE_MAX_OUTPUT_TOKENS = 65_536
DEFAULT_DOMAINIZATION_CONCURRENCY = 10


class CompilationContractError(ValueError):
    """A model response parsed as JSON but violates the frozen domain contract."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass(frozen=True, slots=True)
class StageOneAttempt:
    """Complete evidence for one V70 call, including explicit failure outcomes."""

    request: SourceClaimsRequest
    request_text: str
    raw_content: str | None
    call: ChatCompletionResult | None
    output: SourceClaimsPayload | None
    covered_block_labels: tuple[str, ...]
    uncovered_block_labels: tuple[str, ...]
    error_code: str | None
    error_message: str | None

    @property
    def succeeded(self) -> bool:
        """Return whether a contract-valid source-claim payload was produced."""

        return self.output is not None and self.error_code is None


@dataclass(frozen=True, slots=True)
class StageTwoAttempt:
    """Complete evidence for one single-general-claim domainization call."""

    input_claim: GeneralClaimInput
    request: DomainizationRequest
    request_text: str
    raw_content: str | None
    call: ChatCompletionResult | None
    output: DomainizationPayload | None
    error_code: str | None
    error_message: str | None

    @property
    def succeeded(self) -> bool:
        """Return whether a contract-valid domainization result was produced."""

        return self.output is not None and self.error_code is None


def canonical_json_text(value: object) -> str:
    """Serialize a model-visible request exactly as the recovered experiments did."""

    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _source_unit_request(section: SourceSection) -> SourceUnitRequest:
    payload = section.source_unit_payload()
    return SourceUnitRequest.model_validate(payload)


def build_stage_one_request(section: SourceSection) -> tuple[SourceClaimsRequest, str]:
    """Build the exact V70 request and its canonical model-visible JSON text."""

    request = SourceClaimsRequest(source_unit=_source_unit_request(section))
    request_text = canonical_json_text(request.model_dump(exclude_none=True))
    return request, request_text


def build_stage_two_request(
    section: SourceSection,
    claim: SourceClaim,
) -> tuple[DomainizationRequest, str]:
    """Build a one-claim domainization request without changing upstream claim text."""

    request = DomainizationRequest(
        source_unit=_source_unit_request(section),
        general_claims=[GeneralClaimInput.from_source_claim(claim)],
    )
    request_text = canonical_json_text(request.model_dump(exclude_none=True))
    return request, request_text


def select_general_claims(payload: SourceClaimsPayload) -> list[SourceClaim]:
    """Return only upstream claims that explicitly require second-stage domainization."""

    return [claim for claim in payload.assertions if claim.claim_type == "一般性声明"]


def validation_error_message(error: ValidationError) -> str:
    """Serialize Pydantic errors with rejected inputs for experiment evidence."""

    return json.dumps(
        error.errors(include_url=False, include_input=True), ensure_ascii=False, default=str
    )


def _validate_stage_one_anchors(
    payload: SourceClaimsPayload,
    expected_block_labels: list[str],
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    allowed = set(expected_block_labels)
    referenced = {anchor for claim in payload.assertions for anchor in claim.source_anchors}
    unknown = sorted(referenced - allowed, key=int)
    if unknown:
        raise CompilationContractError(
            "stage1_anchor_unknown",
            f"source_anchors reference unknown blocks: {unknown}",
        )
    covered = tuple(label for label in expected_block_labels if label in referenced)
    uncovered = tuple(label for label in expected_block_labels if label not in referenced)
    return covered, uncovered


class KnowledgeCompilationService:
    """Run frozen knowledge-compilation prompts through an injected chat provider."""

    def __init__(self, provider: ChatProvider) -> None:
        self._provider = provider

    @property
    def prompt_identity(self) -> dict[str, dict[str, str]]:
        """Return the immutable prompt names, versions and content hashes."""

        return {
            "source_claims": {
                "version": SOURCE_CLAIMS_PROMPT_VERSION,
                "sha256": SOURCE_CLAIMS_PROMPT_SHA256,
            },
            "domainization": {
                "version": DOMAINIZATION_PROMPT_VERSION,
                "sha256": DOMAINIZATION_PROMPT_SHA256,
            },
        }

    async def run_stage_one(self, section: SourceSection) -> StageOneAttempt:
        """Run V70 once and return strict validation evidence without semantic repair."""

        request, request_text = build_stage_one_request(section)
        messages = [
            ChatMessage(role="system", content=SOURCE_CLAIMS_PROMPT),
            ChatMessage(role="user", content=request_text),
        ]
        try:
            call = await self._provider.complete(
                messages,
                max_output_tokens=STAGE_MAX_OUTPUT_TOKENS,
            )
        except ChatProviderError as error:
            return StageOneAttempt(
                request=request,
                request_text=request_text,
                raw_content=None,
                call=None,
                output=None,
                covered_block_labels=(),
                uncovered_block_labels=tuple(block.label for block in section.blocks),
                error_code=error.code,
                error_message=error.message,
            )

        raw_content = call.content
        try:
            if call.finish_reason not in {None, "stop"}:
                raise CompilationContractError(
                    "stage1_model_incomplete",
                    f"V70 returned finish_reason={call.finish_reason!r}",
                )
            decoded = json.loads(raw_content)
            output = SourceClaimsPayload.model_validate(decoded)
            covered, uncovered = _validate_stage_one_anchors(
                output,
                [block.label for block in section.blocks],
            )
        except json.JSONDecodeError as error:
            return StageOneAttempt(
                request=request,
                request_text=request_text,
                raw_content=raw_content,
                call=call,
                output=None,
                covered_block_labels=(),
                uncovered_block_labels=tuple(block.label for block in section.blocks),
                error_code="stage1_response_invalid_json",
                error_message=str(error),
            )
        except ValidationError as error:
            return StageOneAttempt(
                request=request,
                request_text=request_text,
                raw_content=raw_content,
                call=call,
                output=None,
                covered_block_labels=(),
                uncovered_block_labels=tuple(block.label for block in section.blocks),
                error_code="stage1_response_contract_invalid",
                error_message=validation_error_message(error),
            )
        except CompilationContractError as error:
            return StageOneAttempt(
                request=request,
                request_text=request_text,
                raw_content=raw_content,
                call=call,
                output=None,
                covered_block_labels=(),
                uncovered_block_labels=tuple(block.label for block in section.blocks),
                error_code=error.code,
                error_message=error.message,
            )

        return StageOneAttempt(
            request=request,
            request_text=request_text,
            raw_content=raw_content,
            call=call,
            output=output,
            covered_block_labels=covered,
            uncovered_block_labels=uncovered,
            error_code=None,
            error_message=None,
        )

    async def run_stage_two(
        self,
        section: SourceSection,
        claim: SourceClaim,
    ) -> StageTwoAttempt:
        """Run one domainization call for one general claim and preserve its evidence."""

        request, request_text = build_stage_two_request(section, claim)
        input_claim = request.general_claims[0]
        messages = [
            ChatMessage(role="system", content=DOMAINIZATION_PROMPT),
            ChatMessage(role="user", content=request_text),
        ]
        try:
            call = await self._provider.complete(
                messages,
                max_output_tokens=STAGE_MAX_OUTPUT_TOKENS,
            )
        except ChatProviderError as error:
            return StageTwoAttempt(
                input_claim=input_claim,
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
                    "stage2_model_incomplete",
                    f"domainization returned finish_reason={call.finish_reason!r}",
                )
            decoded = json.loads(raw_content)
            output = DomainizationPayload.model_validate(decoded)
            if output.results[0].local_id != input_claim.local_id:
                raise CompilationContractError(
                    "stage2_local_id_mismatch",
                    "domainization result local_id does not match the input claim",
                )
        except json.JSONDecodeError as error:
            return StageTwoAttempt(
                input_claim=input_claim,
                request=request,
                request_text=request_text,
                raw_content=raw_content,
                call=call,
                output=None,
                error_code="stage2_response_invalid_json",
                error_message=str(error),
            )
        except ValidationError as error:
            return StageTwoAttempt(
                input_claim=input_claim,
                request=request,
                request_text=request_text,
                raw_content=raw_content,
                call=call,
                output=None,
                error_code="stage2_response_contract_invalid",
                error_message=validation_error_message(error),
            )
        except CompilationContractError as error:
            return StageTwoAttempt(
                input_claim=input_claim,
                request=request,
                request_text=request_text,
                raw_content=raw_content,
                call=call,
                output=None,
                error_code=error.code,
                error_message=error.message,
            )

        return StageTwoAttempt(
            input_claim=input_claim,
            request=request,
            request_text=request_text,
            raw_content=raw_content,
            call=call,
            output=output,
            error_code=None,
            error_message=None,
        )

    async def run_stage_two_batch(
        self,
        section: SourceSection,
        claims: list[SourceClaim],
        *,
        max_concurrency: int = DEFAULT_DOMAINIZATION_CONCURRENCY,
    ) -> list[StageTwoAttempt]:
        """Run general claims concurrently while keeping failures isolated by local ID."""

        if max_concurrency < 1:
            raise ValueError("max_concurrency must be at least one")
        general_claims = [claim for claim in claims if claim.claim_type == "一般性声明"]
        semaphore = asyncio.Semaphore(max_concurrency)

        async def run_one(claim: SourceClaim) -> StageTwoAttempt:
            async with semaphore:
                return await self.run_stage_two(section, claim)

        return list(await asyncio.gather(*(run_one(claim) for claim in general_claims)))
