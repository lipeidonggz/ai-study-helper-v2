"""Data contracts for pure-source claims and per-claim domainization."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

BlockLabel = Annotated[str, StringConstraints(pattern=r"^[1-9][0-9]*$")]
ClaimType = Literal["一般性声明", "领域化声明"]
SplitRule = Literal["", "同因多果", "普通因果", "同主并列谓词", "措施目的"]


class SourceBlock(BaseModel):
    """One authoritative block supplied to the source-claim stage."""

    model_config = ConfigDict(extra="forbid")

    label: BlockLabel
    text: str = Field(min_length=1)
    source_block_id: str | None = None
    source_block_index: int | None = Field(default=None, ge=0)


class SourceSection(BaseModel):
    """A frozen source section and its ordered, authoritative blocks."""

    model_config = ConfigDict(extra="forbid")

    section_path: list[str] = Field(min_length=1)
    section_title: str = Field(min_length=1)
    author: str | None = None
    published_date: str | None = None
    blocks: list[SourceBlock] = Field(min_length=1)

    @field_validator("section_path")
    @classmethod
    def validate_section_path(cls, value: list[str]) -> list[str]:
        """Reject empty or whitespace-only section path fragments."""

        if any(not fragment.strip() for fragment in value):
            raise ValueError("section_path fragments must be non-empty")
        return value

    @model_validator(mode="after")
    def validate_blocks_and_title(self) -> SourceSection:
        """Require sequential block labels and a title represented by the path."""

        expected = [str(index) for index in range(1, len(self.blocks) + 1)]
        actual = [block.label for block in self.blocks]
        if actual != expected:
            raise ValueError("block labels must be sequential from 1 in reading order")
        if self.section_path[-1] != self.section_title:
            raise ValueError("the final section_path fragment must equal section_title")
        return self

    def render_text(self) -> str:
        """Render the exact block-labelled form used by the V70 request."""

        return "\n\n".join(f"=== BLOCK {block.label} ===\n{block.text}" for block in self.blocks)

    def source_unit_payload(self) -> dict[str, object]:
        """Return model-visible source metadata without internal block IDs."""

        payload: dict[str, object] = {
            "section_path": list(self.section_path),
            "section_title": self.section_title,
            "text": self.render_text(),
        }
        if self.author is not None:
            payload["author"] = self.author
        if self.published_date is not None:
            payload["published_date"] = self.published_date
        return payload


class SourceUnitRequest(BaseModel):
    """Source-unit object in the documented model-visible request contract."""

    model_config = ConfigDict(extra="forbid")

    section_path: list[str] = Field(min_length=1)
    section_title: str = Field(min_length=1)
    author: str | None = None
    published_date: str | None = None
    text: str = Field(min_length=1)


class SourceClaimsRequest(BaseModel):
    """Exact outer contract for the V70 source-claim request."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["section-source-assertions-request-v1"] = (
        "section-source-assertions-request-v1"
    )
    source_unit: SourceUnitRequest


class SourceClaim(BaseModel):
    """One model-produced claim with type and block-level source anchors."""

    model_config = ConfigDict(extra="forbid")

    local_id: str = Field(min_length=1)
    claim: str = Field(min_length=1)
    claim_type: ClaimType
    source_anchors: list[BlockLabel] = Field(min_length=1)

    @field_validator("local_id", "claim")
    @classmethod
    def reject_blank_text(cls, value: str) -> str:
        """Reject identifiers and claims that contain only whitespace."""

        if not value.strip():
            raise ValueError("value must contain non-whitespace text")
        return value

    @field_validator("source_anchors")
    @classmethod
    def reject_duplicate_anchors(cls, value: list[str]) -> list[str]:
        """Reject duplicate block labels without silently rewriting output."""

        if len(value) != len(set(value)):
            raise ValueError("source_anchors must not contain duplicates")
        return value


class SourceClaimsPayload(BaseModel):
    """Strict response contract for source-stage claim extraction."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["section-source-claims-v1"]
    domain_core_objects: list[str] = Field(min_length=1, max_length=3)
    assertions: list[SourceClaim]

    @field_validator("domain_core_objects")
    @classmethod
    def validate_domain_core_objects(cls, value: list[str]) -> list[str]:
        """Require one to three unique, non-blank core-object labels."""

        if any(not item.strip() for item in value):
            raise ValueError("domain_core_objects must not contain blank values")
        if len(value) != len(set(value)):
            raise ValueError("domain_core_objects must be unique")
        return value

    @model_validator(mode="after")
    def validate_unique_local_ids(self) -> SourceClaimsPayload:
        """Require every claim identifier to be unique within one response."""

        identifiers = [assertion.local_id for assertion in self.assertions]
        if len(identifiers) != len(set(identifiers)):
            raise ValueError("local_id values must be unique")
        return self


class GeneralClaimInput(BaseModel):
    """One general claim sent to a second-stage single-claim call."""

    model_config = ConfigDict(extra="forbid")

    local_id: str = Field(min_length=1)
    claim: str = Field(min_length=1)
    source_anchors: list[BlockLabel] = Field(min_length=1)

    @classmethod
    def from_source_claim(cls, claim: SourceClaim) -> GeneralClaimInput:
        """Project an upstream general claim without changing its text."""

        if claim.claim_type != "一般性声明":
            raise ValueError("only general claims may enter second-stage domainization")
        return cls(
            local_id=claim.local_id,
            claim=claim.claim,
            source_anchors=list(claim.source_anchors),
        )


class DomainizationRequest(BaseModel):
    """Minimal request envelope required by the recovered second-stage prompt."""

    model_config = ConfigDict(extra="forbid")

    source_unit: SourceUnitRequest
    general_claims: list[GeneralClaimInput] = Field(min_length=1, max_length=1)


class DomainizationMember(BaseModel):
    """Original and context-specialized text for one inspected component."""

    model_config = ConfigDict(extra="forbid")

    source_text: str = Field(min_length=1)
    domainized_text: str = Field(min_length=1)

    @field_validator("source_text", "domainized_text")
    @classmethod
    def reject_blank_member_text(cls, value: str) -> str:
        """Reject blank component text instead of silently repairing it."""

        if not value.strip():
            raise ValueError("member text must contain non-whitespace characters")
        return value


class DomainizationResult(BaseModel):
    """One specialized claim and the component-level evidence for its wording."""

    model_config = ConfigDict(extra="forbid")

    local_id: str = Field(min_length=1)
    members: list[DomainizationMember] = Field(min_length=1)
    domainized_claim: str = Field(min_length=1)

    @field_validator("local_id", "domainized_claim")
    @classmethod
    def reject_blank_result_text(cls, value: str) -> str:
        """Reject blank result identifiers or specialized claims."""

        if not value.strip():
            raise ValueError("result text must contain non-whitespace characters")
        return value


class DomainizationPayload(BaseModel):
    """Strict response contract for per-claim domainization."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["section-claim-domainization-v1"]
    results: list[DomainizationResult] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_unique_results(self) -> DomainizationPayload:
        """Require exactly one uniquely identified result in a single-claim call."""

        identifiers = [result.local_id for result in self.results]
        if len(identifiers) != 1:
            raise ValueError("a single-claim call must return exactly one result")
        return self


class MemberCheckRecord(BaseModel):
    """One produced member from the owner-supplied causal split prompt."""

    model_config = ConfigDict(extra="forbid")

    need_disambiguation: bool
    need_disambiguation_reason: str = Field(min_length=1)
    claim: str = Field(min_length=1)

    @field_validator("need_disambiguation", mode="before")
    @classmethod
    def normalize_disambiguation_flag(cls, value: object) -> bool:
        """Accept JSON booleans or the prompt's string literals and normalize to bool."""

        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized == "true":
                return True
            if normalized == "false":
                return False
        raise ValueError("need_disambiguation must be true/false or 'true'/'false'")

    @field_validator("need_disambiguation_reason", "claim")
    @classmethod
    def reject_blank_member_fields(cls, value: str) -> str:
        """Reject blank reasons or claims without rewriting model output."""

        if not value.strip():
            raise ValueError("member fields must contain non-whitespace text")
        return value


class ClaimSplitRequest(BaseModel):
    """Exact model-visible input for one third-stage causal-split call."""

    model_config = ConfigDict(extra="forbid")

    local_id: str = Field(min_length=1)
    text: str = Field(min_length=1)
    context: str = Field(min_length=1)

    @field_validator("local_id", "text", "context")
    @classmethod
    def reject_blank_request_fields(cls, value: str) -> str:
        """Reject blank identifiers, claim text and original-block context."""

        if not value.strip():
            raise ValueError("stage-three request fields must be non-blank")
        return value


class ClaimSplitResult(BaseModel):
    """Strict response contract for one third-stage single-claim call."""

    model_config = ConfigDict(extra="forbid")

    local_id: str = Field(min_length=1)
    input_claim: str = Field(min_length=1)
    split_rule: SplitRule
    member_check_records: list[MemberCheckRecord]

    @field_validator("local_id", "input_claim")
    @classmethod
    def reject_blank_identity_text(cls, value: str) -> str:
        """Reject blank identifiers and input claims."""

        if not value.strip():
            raise ValueError("identity fields must contain non-whitespace text")
        return value

    @model_validator(mode="after")
    def validate_rule_member_shape(self) -> ClaimSplitResult:
        """Enforce rule-specific member counts, including single-member ordinary causes."""

        if not self.split_rule and self.member_check_records:
            raise ValueError("empty split_rule requires empty member_check_records")
        member_count = len(self.member_check_records)
        if self.split_rule in {"普通因果", "措施目的"} and member_count not in {1, 2}:
            raise ValueError(
                "ordinary causality or measure-purpose requires one or two valid members"
            )
        if self.split_rule in {"同因多果", "同主并列谓词"} and member_count < 2:
            raise ValueError("this split rule requires at least two valid members")
        return self


class ComponentDisambiguationCheck(BaseModel):
    """One audited semantic component in a V11 split member."""

    model_config = ConfigDict(extra="forbid")

    component_role: str = Field(min_length=1)
    source_text: str
    need_disambiguation: bool
    resolved_text: str

    @field_validator("need_disambiguation", mode="before")
    @classmethod
    def normalize_disambiguation_flag(cls, value: object) -> bool:
        """Accept JSON booleans or the host-compatible string literals."""

        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized == "true":
                return True
            if normalized == "false":
                return False
        raise ValueError("need_disambiguation must be true/false or 'true'/'false'")

    @field_validator("component_role")
    @classmethod
    def reject_blank_component_text(cls, value: str) -> str:
        """Reject blank roles."""

        if not value.strip():
            raise ValueError("component fields must contain non-whitespace text")
        return value

    @model_validator(mode="after")
    def validate_resolution_consistency(self) -> ComponentDisambiguationCheck:
        """Require an identity mapping for false and a substantive change for true."""

        if self.need_disambiguation:
            if not self.resolved_text.strip():
                raise ValueError("resolved_text must be non-blank when need_disambiguation is true")
            if self.resolved_text == self.source_text:
                raise ValueError(
                    "resolved_text must differ from source_text when need_disambiguation is true"
                )
        elif self.resolved_text != self.source_text:
            raise ValueError(
                "resolved_text must exactly equal source_text when need_disambiguation is false"
            )
        return self


class ComponentMemberCheckRecord(BaseModel):
    """One V11 split member with per-component disambiguation evidence."""

    model_config = ConfigDict(extra="forbid")

    component_checks: list[ComponentDisambiguationCheck] = Field(min_length=1)
    claim: str = Field(min_length=1)

    @field_validator("claim")
    @classmethod
    def reject_blank_claim(cls, value: str) -> str:
        """Reject blank member claims."""

        if not value.strip():
            raise ValueError("member claim must contain non-whitespace text")
        return value


class ComponentClaimSplitResult(BaseModel):
    """Strict V11 response contract for one single-claim split call."""

    model_config = ConfigDict(extra="forbid")

    local_id: str = Field(min_length=1)
    input_claim: str = Field(min_length=1)
    split_rule: SplitRule
    member_check_records: list[ComponentMemberCheckRecord]

    @field_validator("local_id", "input_claim")
    @classmethod
    def reject_blank_identity_text(cls, value: str) -> str:
        """Reject blank identifiers and input claims."""

        if not value.strip():
            raise ValueError("identity fields must contain non-whitespace text")
        return value

    @model_validator(mode="after")
    def validate_rule_member_shape(self) -> ComponentClaimSplitResult:
        """Enforce the same causal/member shape as the historical contracts."""

        if not self.split_rule and self.member_check_records:
            raise ValueError("empty split_rule requires empty member_check_records")
        member_count = len(self.member_check_records)
        if self.split_rule in {"普通因果", "措施目的"} and member_count not in {1, 2}:
            raise ValueError(
                "ordinary causality or measure-purpose requires one or two valid members"
            )
        if self.split_rule in {"同因多果", "同主并列谓词"} and member_count < 2:
            raise ValueError("this split rule requires at least two valid members")
        return self


class ClaimSplitTextOnlyRequest(BaseModel):
    """Exact model-visible input when the active prompt receives text only."""

    model_config = ConfigDict(extra="forbid")

    local_id: str = Field(min_length=1)
    text: str = Field(min_length=1)

    @field_validator("local_id", "text")
    @classmethod
    def reject_blank_request_fields(cls, value: str) -> str:
        """Reject blank identifiers and claim text."""

        if not value.strip():
            raise ValueError("stage-three request fields must be non-blank")
        return value
