from __future__ import annotations

import asyncio
import hashlib
import json
from pathlib import Path

import pytest

from app.knowledge_compilation.models import (
    DomainizationPayload,
    GeneralClaimInput,
    SourceClaim,
    SourceClaimsPayload,
    SourceSection,
)
from app.knowledge_compilation.prompts import (
    DOMAINIZATION_PROMPT_SHA256,
    SOURCE_CLAIMS_PROMPT_SHA256,
)
from app.knowledge_compilation.service import (
    STAGE_MAX_OUTPUT_TOKENS,
    KnowledgeCompilationService,
    build_stage_one_request,
    build_stage_two_request,
    select_general_claims,
)
from app.providers.chat import (
    ChatCompletionResult,
    ChatMessage,
    ChatProviderError,
    ChatProviderProfile,
    DeepSeekChatProvider,
    FakeChatProvider,
)

FIXTURE_PATH = Path(__file__).parent / "fixtures" / "source_claims" / "K13" / "section.json"


def _fixture() -> dict[str, object]:
    return json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))


def _section() -> SourceSection:
    return SourceSection.model_validate(_fixture()["section"])


def _stage_one_json(**overrides: object) -> str:
    payload: dict[str, object] = {
        "schema_version": "section-source-claims-v1",
        "domain_core_objects": ["智能体"],
        "assertions": [
            {
                "local_id": "a1",
                "claim": "一般性知识声明。",
                "claim_type": "一般性声明",
                "source_anchors": ["1"],
            }
        ],
    }
    payload.update(overrides)
    return json.dumps(payload, ensure_ascii=False)


def _stage_two_json(local_id: str = "a1") -> str:
    return json.dumps(
        {
            "schema_version": "section-claim-domainization-v1",
            "results": [
                {
                    "local_id": local_id,
                    "members": [
                        {
                            "source_text": "异步执行",
                            "domainized_text": "智能体的异步执行",
                        }
                    ],
                    "domainized_claim": "智能体的异步执行会提高并行性。",
                }
            ],
        },
        ensure_ascii=False,
    )


def _completion(content: str, *, finish_reason: str | None = "stop") -> ChatCompletionResult:
    return ChatCompletionResult(
        content=content,
        request_id="test-request",
        actual_model_id="test-model",
        finish_reason=finish_reason,
        input_tokens=11,
        output_tokens=7,
    )


class _KeyedProvider:
    def __init__(self, outcomes: dict[str, str | Exception]) -> None:
        self._outcomes = outcomes
        self.requests: list[tuple[ChatMessage, ...]] = []
        self.max_output_requests: list[int | None] = []
        self._profile = ChatProviderProfile(
            provider="fake",
            model_id="fake-model",
            base_url="fake://chat",
            temperature=0,
            max_output_tokens=STAGE_MAX_OUTPUT_TOKENS,
            thinking_enabled=True,
            reasoning_effort="high",
        )

    @property
    def profile(self) -> ChatProviderProfile:
        return self._profile

    async def complete(
        self,
        messages: tuple[ChatMessage, ...],
        *,
        max_output_tokens: int | None = None,
    ) -> ChatCompletionResult:
        self.requests.append(tuple(messages))
        self.max_output_requests.append(max_output_tokens)
        payload = json.loads(messages[-1].content)
        local_id = payload["general_claims"][0]["local_id"]
        outcome = self._outcomes[local_id]
        if isinstance(outcome, Exception):
            raise outcome
        return _completion(outcome)


def test_recovered_prompts_and_k13_request_match_recorded_hashes() -> None:
    assert SOURCE_CLAIMS_PROMPT_SHA256 == (
        "9ec36473eccde269888cc4c5b5dec1b467f211ed4d886673e45645078b65f635"
    )
    assert DOMAINIZATION_PROMPT_SHA256 == (
        "075c46d81c4fc750c4177699ee9736d8d46771d8f5b588de47f36d0422fdc134"
    )
    request, request_text = build_stage_one_request(_section())
    assert hashlib.sha256(request_text.encode("utf-8")).hexdigest() == (
        "5d7e169a6d9d897f0b0f9798b9fbc5f9ddb997dc5f1d56d622f6ea467473e6c5"
    )
    assert len(request_text) == 3579
    assert [len(block.text) for block in _section().blocks] == [1076, 1312, 812]
    assert list(request.model_dump(exclude_none=True)) == ["schema_version", "source_unit"]
    assert set(request.source_unit.model_dump(exclude_none=True)) == {
        "section_path",
        "section_title",
        "author",
        "published_date",
        "text",
    }
    assert "leaf_ids" not in request_text
    assert "knowledge_tree" not in request_text
    assert "exclusions" not in request_text


def test_stage_one_reports_uncovered_authoritative_blocks() -> None:
    provider = FakeChatProvider([_stage_one_json()])
    service = KnowledgeCompilationService(provider)

    attempt = asyncio.run(service.run_stage_one(_section()))

    assert attempt.succeeded is True
    assert attempt.covered_block_labels == ("1",)
    assert attempt.uncovered_block_labels == ("2", "3")
    assert provider.max_output_requests == [STAGE_MAX_OUTPUT_TOKENS]
    assert provider.requests[0][0].role == "system"
    assert provider.requests[0][1].role == "user"


@pytest.mark.parametrize(
    ("raw_response", "expected_code"),
    [
        ("not-json", "stage1_response_invalid_json"),
        (
            json.dumps(
                {
                    "schema_version": "section-source-claims-v1",
                    "domain_core_objects": ["智能体"],
                    "assertions": [],
                    "unexpected": True,
                },
                ensure_ascii=False,
            ),
            "stage1_response_contract_invalid",
        ),
        (
            _stage_one_json(
                assertions=[
                    {
                        "local_id": "a1",
                        "claim": "第一条。",
                        "claim_type": "一般性声明",
                        "source_anchors": ["1"],
                    },
                    {
                        "local_id": "a1",
                        "claim": "第二条。",
                        "claim_type": "领域化声明",
                        "source_anchors": ["2"],
                    },
                ]
            ),
            "stage1_response_contract_invalid",
        ),
        (
            _stage_one_json(
                assertions=[
                    {
                        "local_id": "a1",
                        "claim": "未知类型。",
                        "claim_type": "具体化声明",
                        "source_anchors": ["1"],
                    }
                ]
            ),
            "stage1_response_contract_invalid",
        ),
        (
            _stage_one_json(
                assertions=[
                    {
                        "local_id": "a1",
                        "claim": "未知 anchor。",
                        "claim_type": "一般性声明",
                        "source_anchors": ["4"],
                    }
                ]
            ),
            "stage1_anchor_unknown",
        ),
    ],
)
def test_stage_one_rejects_contract_violations_without_repair(
    raw_response: str,
    expected_code: str,
) -> None:
    provider = FakeChatProvider([raw_response])
    service = KnowledgeCompilationService(provider)

    attempt = asyncio.run(service.run_stage_one(_section()))

    assert attempt.succeeded is False
    assert attempt.error_code == expected_code
    assert attempt.raw_content == raw_response
    assert attempt.call is not None
    assert attempt.output is None


def test_stage_one_rejects_non_stop_finish_reason() -> None:
    class _LengthProvider(_KeyedProvider):
        async def complete(
            self,
            messages: tuple[ChatMessage, ...],
            *,
            max_output_tokens: int | None = None,
        ) -> ChatCompletionResult:
            return _completion(_stage_one_json(), finish_reason="length")

    attempt = asyncio.run(
        KnowledgeCompilationService(_LengthProvider({})).run_stage_one(_section())
    )

    assert attempt.error_code == "stage1_model_incomplete"
    assert attempt.raw_content == _stage_one_json()


def test_domainization_accepts_only_general_claims_and_preserves_upstream() -> None:
    general = SourceClaim.model_validate(
        {
            "local_id": "a1",
            "claim": "异步执行会提高并行性。",
            "claim_type": "一般性声明",
            "source_anchors": ["3"],
        }
    )
    domainized = SourceClaim.model_validate(
        {
            "local_id": "a2",
            "claim": "智能体会在长任务中维护状态。",
            "claim_type": "领域化声明",
            "source_anchors": ["1"],
        }
    )
    before = general.model_dump()
    payload = SourceClaimsPayload.model_validate_json(
        _stage_one_json(assertions=[general.model_dump(), domainized.model_dump()])
    )

    selected = select_general_claims(payload)
    request, request_text = build_stage_two_request(_section(), selected[0])

    assert selected == [general]
    assert len(request.general_claims) == 1
    assert request_text.count('"local_id"') == 1
    assert general.model_dump() == before
    with pytest.raises(ValueError, match="only general claims"):
        GeneralClaimInput.from_source_claim(domainized)


def test_stage_two_batch_runs_single_claim_calls_and_isolates_failures() -> None:
    general_one = SourceClaim.model_validate(
        {
            "local_id": "a1",
            "claim": "异步执行会提高并行性。",
            "claim_type": "一般性声明",
            "source_anchors": ["3"],
        }
    )
    general_two = SourceClaim.model_validate(
        {
            "local_id": "a2",
            "claim": "部署需要谨慎协调。",
            "claim_type": "一般性声明",
            "source_anchors": ["2"],
        }
    )
    domainized = SourceClaim.model_validate(
        {
            "local_id": "a3",
            "claim": "智能体具有状态。",
            "claim_type": "领域化声明",
            "source_anchors": ["1"],
        }
    )
    provider = _KeyedProvider(
        {
            "a1": "not-json",
            "a2": ChatProviderError(
                code="chat_rate_limited",
                message="rate limited",
                retryable=True,
            ),
        }
    )
    service = KnowledgeCompilationService(provider)

    attempts = asyncio.run(
        service.run_stage_two_batch(
            _section(),
            [general_one, general_two, domainized],
        )
    )

    assert [attempt.input_claim.local_id for attempt in attempts] == ["a1", "a2"]
    assert attempts[0].error_code == "stage2_response_invalid_json"
    assert attempts[0].raw_content == "not-json"
    assert attempts[1].error_code == "chat_rate_limited"
    assert attempts[1].call is None
    assert len(provider.requests) == 2
    assert provider.max_output_requests == [STAGE_MAX_OUTPUT_TOKENS] * 2
    for messages in provider.requests:
        request_payload = json.loads(messages[-1].content)
        assert len(request_payload["general_claims"]) == 1


def test_stage_two_requires_matching_local_id_and_stop_reason() -> None:
    general = SourceClaim.model_validate(
        {
            "local_id": "a1",
            "claim": "异步执行会提高并行性。",
            "claim_type": "一般性声明",
            "source_anchors": ["3"],
        }
    )
    provider = FakeChatProvider([_stage_two_json(local_id="a2")])

    attempt = asyncio.run(KnowledgeCompilationService(provider).run_stage_two(_section(), general))

    assert attempt.error_code == "stage2_local_id_mismatch"
    assert attempt.raw_content == _stage_two_json(local_id="a2")


def test_domainization_payload_rejects_multiple_results() -> None:
    result = json.loads(_stage_two_json())["results"][0]
    with pytest.raises(ValueError, match="exactly one result"):
        DomainizationPayload.model_validate(
            {
                "schema_version": "section-claim-domainization-v1",
                "results": [result, result],
            }
        )


def test_deepseek_chat_provider_accepts_experiment_timeout(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, object] = {}

    class _Client:
        def __init__(self, **kwargs: object) -> None:
            captured.update(kwargs)

    monkeypatch.setattr("app.providers.chat.AsyncOpenAI", _Client)
    DeepSeekChatProvider("test-key", request_timeout_seconds=900.0)

    assert captured["timeout"] == 900.0
    with pytest.raises(ValueError, match="must be positive"):
        DeepSeekChatProvider("test-key", request_timeout_seconds=0)
