from __future__ import annotations

import json

import pytest
from pydantic import ValidationError

from app.knowledge_compilation.source_assertion_normalization import (
    SOURCE_ASSERTION_NORMALIZATION_SCHEMA_VERSION,
    parse_source_assertion_normalization,
)


def _raw(**fields: object) -> str:
    payload: dict[str, object] = {
        "schema_version": SOURCE_ASSERTION_NORMALIZATION_SCHEMA_VERSION,
        "normalized_text": "Anthropic uses the model's intelligence.",
    }
    payload.update(fields)
    return json.dumps(payload, ensure_ascii=False)


def test_parse_canonical_proposal() -> None:
    result = parse_source_assertion_normalization(_raw())

    assert result.kind == "proposed"
    assert result.canonical_payload() == {
        "schema_version": SOURCE_ASSERTION_NORMALIZATION_SCHEMA_VERSION,
        "normalized_text": "Anthropic uses the model's intelligence.",
    }


def test_host_accepts_problem_null_with_non_empty_normalized_text() -> None:
    result = parse_source_assertion_normalization(_raw(problem=None))

    assert result.kind == "proposed"
    assert result.normalized_text == "Anthropic uses the model's intelligence."
    assert "problem" not in result.canonical_payload()


def test_parse_canonical_cannot_form() -> None:
    result = parse_source_assertion_normalization(
        _raw(normalized_text=None, problem="The source does not support this claim.")
    )

    assert result.kind == "cannot_form"
    assert result.canonical_payload() == {
        "schema_version": SOURCE_ASSERTION_NORMALIZATION_SCHEMA_VERSION,
        "normalized_text": None,
        "problem": "The source does not support this claim.",
    }


@pytest.mark.parametrize(
    "raw",
    [
        _raw(problem="This contradicts the proposal."),
        _raw(problem=""),
        _raw(normalized_text=None),
        _raw(normalized_text=None, problem=None),
        _raw(normalized_text=None, problem="   "),
        _raw(normalized_text="   "),
        _raw(unexpected=True),
        _raw(schema_version="source-assertion-normalization-v1"),
        json.dumps({"schema_version": SOURCE_ASSERTION_NORMALIZATION_SCHEMA_VERSION}),
        "not-json",
    ],
)
def test_rejects_ambiguous_or_malformed_responses(raw: str) -> None:
    with pytest.raises(ValidationError):
        parse_source_assertion_normalization(raw)
