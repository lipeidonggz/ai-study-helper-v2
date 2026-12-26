"""Host-side parsing contract for stage 2A source-assertion normalization."""

from __future__ import annotations

from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, model_validator

SOURCE_ASSERTION_NORMALIZATION_SCHEMA_VERSION = "source-assertion-normalization-v2"
NormalizationKind = Literal["proposed", "cannot_form"]


class SourceAssertionNormalization(BaseModel):
    """One accepted stage 2A response after host-side contract normalization.

    The prompt continues to request exactly two keys for a proposal. For host
    compatibility, a non-empty ``normalized_text`` may also be accompanied by
    ``problem: null``: the redundant null creates no semantic ambiguity and is
    removed by :meth:`canonical_payload`. A non-null problem alongside proposal
    text remains ambiguous and is rejected, as are all unrelated extra fields.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["source-assertion-normalization-v2"]
    normalized_text: str | None
    problem: str | None = None

    @model_validator(mode="after")
    def validate_outcome(self) -> Self:
        """Require either non-empty proposal text or a non-empty failure reason."""

        if self.normalized_text is not None:
            if not self.normalized_text.strip():
                raise ValueError("normalized_text must contain non-whitespace characters")
            if self.problem is not None:
                raise ValueError(
                    "problem must be omitted or null when normalized_text is non-empty"
                )
            return self
        if self.problem is None or not self.problem.strip():
            raise ValueError(
                "problem must contain non-whitespace characters when normalized_text is null"
            )
        return self

    @property
    def kind(self) -> NormalizationKind:
        """Return whether this response proposes text or reports an inability to form it."""

        return "proposed" if self.normalized_text is not None else "cannot_form"

    def canonical_payload(self) -> dict[str, str | None]:
        """Return the strict two- or three-field form consumed by downstream stages."""

        if self.normalized_text is not None:
            return {
                "schema_version": self.schema_version,
                "normalized_text": self.normalized_text,
            }
        return {
            "schema_version": self.schema_version,
            "normalized_text": None,
            "problem": self.problem,
        }


def parse_source_assertion_normalization(raw_content: str) -> SourceAssertionNormalization:
    """Parse one stage 2A JSON response using the host compatibility contract.

    Raises ``pydantic.ValidationError`` for invalid JSON, wrong or missing fields,
    contradictory outcomes, or unsupported extra fields.
    """

    return SourceAssertionNormalization.model_validate_json(raw_content)
