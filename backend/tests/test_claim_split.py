from __future__ import annotations

import asyncio
import json

import pytest

from app.knowledge_compilation.models import ComponentDisambiguationCheck, MemberCheckRecord
from app.knowledge_compilation.prompts import (
    CLAIM_SPLIT_PROMPT,
    CLAIM_SPLIT_PROMPT_SHA256,
    CLAIM_SPLIT_PROMPT_V1_SHA256,
    CLAIM_SPLIT_PROMPT_V2_SHA256,
    CLAIM_SPLIT_PROMPT_V3_SHA256,
    CLAIM_SPLIT_PROMPT_V4_SHA256,
    CLAIM_SPLIT_PROMPT_V5_SHA256,
    CLAIM_SPLIT_PROMPT_V6_SHA256,
    CLAIM_SPLIT_PROMPT_V7_SHA256,
    CLAIM_SPLIT_PROMPT_V8_SHA256,
    CLAIM_SPLIT_PROMPT_V9_SHA256,
    CLAIM_SPLIT_PROMPT_V10_SHA256,
    CLAIM_SPLIT_PROMPT_V11_SHA256,
    CLAIM_SPLIT_PROMPT_V12_SHA256,
    CLAIM_SPLIT_PROMPT_V13_SHA256,
    CLAIM_SPLIT_PROMPT_V14_SHA256,
    CLAIM_SPLIT_PROMPT_V15_SHA256,
    CLAIM_SPLIT_PROMPT_V16_SHA256,
    CLAIM_SPLIT_PROMPT_V17_SHA256,
    CLAIM_SPLIT_PROMPT_V18_SHA256,
    CLAIM_SPLIT_PROMPT_V19_SHA256,
    CLAIM_SPLIT_PROMPT_V20_SHA256,
    CLAIM_SPLIT_PROMPT_V21_SHA256,
    CLAIM_SPLIT_PROMPT_V22_SHA256,
    CLAIM_SPLIT_PROMPT_V23_SHA256,
    CLAIM_SPLIT_PROMPT_V24_SHA256,
    CLAIM_SPLIT_PROMPT_V25_SHA256,
    CLAIM_SPLIT_PROMPT_V26_SHA256,
    CLAIM_SPLIT_PROMPT_VERSION,
)
from app.knowledge_compilation.service import STAGE_MAX_OUTPUT_TOKENS
from app.knowledge_compilation.split_service import (
    ClaimSplitService,
    build_claim_split_request,
)
from app.providers.chat import (
    ChatCompletionResult,
    ChatMessage,
    ChatProviderError,
    ChatProviderProfile,
    FakeChatProvider,
)

SOURCE_CLAIM = "主智能体对子智能体的同步执行简化了协调，但造成信息流瓶颈。"
SOURCE_CONTEXT = "Synchronous execution creates bottlenecks. It simplifies coordination."


def _result_json(
    *,
    local_id: str = "a27",
    input_claim: str = SOURCE_CLAIM,
    split_rule: str = "",
    records: list[dict[str, object]] | None = None,
    **extra: object,
) -> str:
    payload: dict[str, object] = {
        "local_id": local_id,
        "input_claim": input_claim,
        "split_rule": split_rule,
        "member_check_records": records if records is not None else [],
    }
    payload.update(extra)
    return json.dumps(payload, ensure_ascii=False)


def _component(
    role: str,
    source_text: str,
    resolved_text: str,
    *,
    disambiguated: bool | str = False,
) -> dict[str, object]:
    return {
        "component_role": role,
        "source_text": source_text,
        "need_disambiguation": disambiguated,
        "resolved_text": resolved_text,
    }


def _member(claim: str, *, disambiguated: bool | str = False) -> dict[str, object]:
    changed = disambiguated is True or str(disambiguated).lower() == "true"
    return {
        "component_checks": [
            _component(
                "测试成分",
                "原成分",
                "具体化成分" if changed else "原成分",
                disambiguated=disambiguated,
            )
        ],
        "claim": claim,
    }


def _legacy_member(claim: str, *, disambiguated: str = "false") -> dict[str, str]:
    return {
        "need_disambiguation": disambiguated,
        "need_disambiguation_reason": "主语和范围已与原文一致。"
        if disambiguated == "false"
        else "将共享主语补入结果 claim。",
        "claim": claim,
    }


class _StageThreeProvider:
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
        request = json.loads(messages[-1].content)
        outcome = self._outcomes[request["local_id"]]
        if isinstance(outcome, Exception):
            raise outcome
        return ChatCompletionResult(
            content=outcome,
            request_id="split-test-request",
            actual_model_id="fake-model",
            finish_reason="stop",
            input_tokens=10,
            output_tokens=8,
        )


def test_owner_supplied_prompt_is_frozen() -> None:
    assert CLAIM_SPLIT_PROMPT_V1_SHA256 == (
        "d56e1d37992f9c979fbf6af2af004c4d64cdd90ccfea34ed2e97b83aec338270"
    )
    assert CLAIM_SPLIT_PROMPT_V2_SHA256 == (
        "1650b1f0ee08a386c61557cbd886585640b2a6f4741f6cc882775465ff624ff8"
    )
    assert CLAIM_SPLIT_PROMPT_V3_SHA256 == (
        "2a1a5f642559c9ec8f6b122e2ae489c8af4dfe0e0a89b125f4636719ae950235"
    )
    assert CLAIM_SPLIT_PROMPT_V4_SHA256 == (
        "2f432acbdc2e78850a425db6f6ba26635233ffb60f0f8ea04feac7d126963dcb"
    )
    assert CLAIM_SPLIT_PROMPT_V5_SHA256 == (
        "dc698f5fda248f0cb70b03b74d06a16da9835eeed8a9c530eea814c1bef4d123"
    )
    assert CLAIM_SPLIT_PROMPT_V6_SHA256 == (
        "329293662a442acff756624bb210a6862b476df8beb31c3a73bd033c491ceb4a"
    )
    assert CLAIM_SPLIT_PROMPT_V7_SHA256 == (
        "631dd7a045298fda4bd39cff0447b696ad200bd67dcffd6f2c52d0fa49b82e7b"
    )
    assert CLAIM_SPLIT_PROMPT_V8_SHA256 == (
        "acc75a3d6336474d8439afb8162f3c618ddb9807c0089aa37c044eadbf488487"
    )
    assert CLAIM_SPLIT_PROMPT_V9_SHA256 == (
        "88b4d2fe60b6bfc492c36785db1a6554566fbe92325cd78bf2ff534feb4673ba"
    )
    assert CLAIM_SPLIT_PROMPT_V10_SHA256 == (
        "668a132a85e9077e052f407a7f9429bbdd980909b028a64ba4a3f036a74ef7fc"
    )
    assert CLAIM_SPLIT_PROMPT_V11_SHA256 == (
        "0c2e1ed88944ba0e1e9c663b4048d1a1f5ae8e18ae69ff4bb595fe16fcb9fae0"
    )
    assert CLAIM_SPLIT_PROMPT_V12_SHA256 == (
        "211342acdebb7b9fdd488759c024ef27a22ea12bcb8b12cf83b76ffb046d2dae"
    )
    assert CLAIM_SPLIT_PROMPT_V13_SHA256 == (
        "308f9172c99ea070ba78ef4103c7d134dc30e20cc8d82b159f393cb2f761f0b9"
    )
    assert CLAIM_SPLIT_PROMPT_V14_SHA256 == (
        "7867fdbc829b346d234baa643aaff18bf0623c949386ec82d8515e564b6e0f60"
    )
    assert CLAIM_SPLIT_PROMPT_V15_SHA256 == (
        "6cdc460e5cd41b55605679efd542fe67c502a21770d27510c56dfb9965717446"
    )
    assert CLAIM_SPLIT_PROMPT_V16_SHA256 == (
        "f5afd324314b4653410c2bc5ed3405c9da181e0ad97c853103106922b1e88ab3"
    )
    assert CLAIM_SPLIT_PROMPT_V17_SHA256 == (
        "3a286404062a3f095135c751179983b3f9e115d3b94fe0c97c9aa9501eb3195a"
    )
    assert CLAIM_SPLIT_PROMPT_V18_SHA256 == (
        "d2bec6da39cb5673a4ba23310c9a49f20b1bc17414a8a0953738527fdb24c55d"
    )
    assert CLAIM_SPLIT_PROMPT_V19_SHA256 == (
        "1dbca7e95e2f300bef7173ad02617c1bedce95f72703f2587240f40cfbc3e2c2"
    )
    assert CLAIM_SPLIT_PROMPT_V20_SHA256 == (
        "70bcfa8c30175efcaed5a3fbf8ec3a022098fe97ffad44171dbc89d8567a2566"
    )
    assert CLAIM_SPLIT_PROMPT_V21_SHA256 == (
        "7612a80aae86873732eeb169d4bf91b9adc98756dbbbd2e9a159360373dc80c5"
    )
    assert CLAIM_SPLIT_PROMPT_V22_SHA256 == (
        "a575f0ef0f74bd3d99411efb4bbea2b7673c548061be343a40b2f45aa56dd0bf"
    )
    assert CLAIM_SPLIT_PROMPT_V23_SHA256 == (
        "44859ad1d22ce5d9f0db0e8b027520e39258e51afd33087fe0734287b1449859"
    )
    assert CLAIM_SPLIT_PROMPT_V24_SHA256 == (
        "fced071387f4424bec063eafefac1e0621cacd25b28415ef0fe09b0799792ed1"
    )
    assert CLAIM_SPLIT_PROMPT_V25_SHA256 == (
        "052ae7d6130aeb85d88c5c476449b6b64f9a8a29a14a52159a5e8bb7539dc474"
    )
    assert CLAIM_SPLIT_PROMPT_V26_SHA256 == (
        "a1ba42c1730182dcfb0b4fcf7556e2ce661bf3eefb973f89d6f38279ef8209e0"
    )
    assert CLAIM_SPLIT_PROMPT_VERSION == "claim-causal-split-v27"
    assert CLAIM_SPLIT_PROMPT.startswith("【任务】\n\n给定原claim及其所在原文 block，判断claim")
    assert CLAIM_SPLIT_PROMPT.endswith("local_id 必须与输入完全相同。\n")
    assert CLAIM_SPLIT_PROMPT_SHA256 == (
        "cc8b8c47e4db32d205ad19fc7042b961b45f517d50cc8628425d92181730c4fe"
    )
    assert "同因多果" in CLAIM_SPLIT_PROMPT
    assert "普通因果" in CLAIM_SPLIT_PROMPT
    assert CLAIM_SPLIT_PROMPT.count("同主并列谓词") == 1
    assert "【成员 claim 的资格与必要补全】" not in CLAIM_SPLIT_PROMPT
    assert "只要输出了至少一条合格成员，split_rule仍填写“普通因果”。" not in CLAIM_SPLIT_PROMPT
    assert "每条claim中的每个成分必须继承原claim对应成分的限定" not in CLAIM_SPLIT_PROMPT
    assert "注意多个结果共用的限定性成分在各个拆分得到的claim中必须保留。" not in CLAIM_SPLIT_PROMPT
    assert "【消歧规则】" in CLAIM_SPLIT_PROMPT
    assert '"component_checks": [' in CLAIM_SPLIT_PROMPT
    assert '"component_role":' in CLAIM_SPLIT_PROMPT
    assert '"resolved_text":' in CLAIM_SPLIT_PROMPT
    assert "已经准确的，填false" in CLAIM_SPLIT_PROMPT
    assert "并补足最少必要信息" in CLAIM_SPLIT_PROMPT
    assert "原claim省略但text或context能够唯一确定的主体必须补全" in CLAIM_SPLIT_PROMPT
    assert "缺少必要主体的成员不得输出" not in CLAIM_SPLIT_PROMPT
    assert "输出成员的主语可以为空，仅当该成员本身表达通用的建议或要求" in CLAIM_SPLIT_PROMPT
    assert "不得把事实性动作短语擅自改写成建议" in CLAIM_SPLIT_PROMPT
    assert "不需要逐字照录或机械拼接全部resolved_text" in CLAIM_SPLIT_PROMPT
    assert "context" in CLAIM_SPLIT_PROMPT
    assert "结合text以及context进行消歧处理" in CLAIM_SPLIT_PROMPT
    assert "- context：原claim所在的完整原文 block，用于恢复语境。" in CLAIM_SPLIT_PROMPT
    assert "仅凭text和context无法确定更具体含义时" in CLAIM_SPLIT_PROMPT
    assert "缺少主语且仅凭text和context无法唯一确定主体的成员不得输出" in CLAIM_SPLIT_PROMPT
    assert "每个成分只记录一次" in CLAIM_SPLIT_PROMPT
    assert "逐层展开，记录其作为独立claim的所有直接成分和间接成分" in CLAIM_SPLIT_PROMPT
    assert "不再拆分或同时列出父级与子级" not in CLAIM_SPLIT_PROMPT
    assert "与source_text处于同一语义层级" in CLAIM_SPLIT_PROMPT
    assert "所有直接成分和间接成分的检查结果" not in CLAIM_SPLIT_PROMPT
    assert "不得以“是否照抄原claim中的原词”为标准" not in CLAIM_SPLIT_PROMPT
    assert "need_disambiguation_reason" not in CLAIM_SPLIT_PROMPT
    assert "一个argument或qualifier本身是短语或小句时" in CLAIM_SPLIT_PROMPT
    assert "该成分在当前输出成员claim中的角色或层级路径" in CLAIM_SPLIT_PROMPT
    assert "不再为其内部词语重复建立层级记录" not in CLAIM_SPLIT_PROMPT
    assert "而不是它在原claim中的角色" in CLAIM_SPLIT_PROMPT
    assert "每个输出成员必须分别列出主语和主predicate两条记录" in CLAIM_SPLIT_PROMPT
    assert "即使主语缺失也必须保留主语记录并按第3条处理" in CLAIM_SPLIT_PROMPT
    assert "且必须有主体即Subject" not in CLAIM_SPLIT_PROMPT
    assert "且原因、结果之一或全部可形成claim" in CLAIM_SPLIT_PROMPT
    assert "则将原因和(或)结果分别拆成claim。" in CLAIM_SPLIT_PROMPT
    assert "判断各个成分是否存在以及" in CLAIM_SPLIT_PROMPT
    assert "如果不存在，填空白字符" in CLAIM_SPLIT_PROMPT
    assert "该成分是否需要补充或消歧" in CLAIM_SPLIT_PROMPT
    assert "主语和主predicate必须分别列出" not in CLAIM_SPLIT_PROMPT
    assert "措施目的" in CLAIM_SPLIT_PROMPT
    assert (
        "如原claim顶层不含因果关系，且明确表达“采取措施以达到某目的”的目的关系"
        in CLAIM_SPLIT_PROMPT
    )
    assert "仅由“使”“导致”“让”“令”等引出结果状态的，不属于本规则" in CLAIM_SPLIT_PROMPT
    assert "如原claim顶层同一主语通过并列关系" in CLAIM_SPLIT_PROMPT
    assert "如原claim顶层不含因果关系，但同一主语" not in CLAIM_SPLIT_PROMPT


def test_stage_three_v27_request_includes_context() -> None:
    request, request_text = build_claim_split_request("a27", SOURCE_CLAIM, SOURCE_CONTEXT)

    assert list(request.model_dump(mode="json")) == ["local_id", "text", "context"]
    assert request_text == (
        '{"local_id":"a27","text":"' + SOURCE_CLAIM + '","context":"' + SOURCE_CONTEXT + '"}'
    )
    assert list(json.loads(request_text)) == ["local_id", "text", "context"]


def test_historical_v24_request_still_omits_context(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "app.knowledge_compilation.split_service.CLAIM_SPLIT_PROMPT_VERSION",
        "claim-causal-split-v24",
    )
    request, request_text = build_claim_split_request("a27", SOURCE_CLAIM, SOURCE_CONTEXT)

    assert list(request.model_dump(mode="json")) == ["local_id", "text"]
    assert request_text == '{"local_id":"a27","text":"' + SOURCE_CLAIM + '"}'


def test_historical_v13_request_still_includes_context(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "app.knowledge_compilation.split_service.CLAIM_SPLIT_PROMPT_VERSION",
        "claim-causal-split-v13",
    )
    request, request_text = build_claim_split_request("a27", SOURCE_CLAIM, SOURCE_CONTEXT)

    assert list(request.model_dump(mode="json")) == ["local_id", "text", "context"]
    assert request_text == (
        '{"local_id":"a27","text":"' + SOURCE_CLAIM + '","context":"' + SOURCE_CONTEXT + '"}'
    )


@pytest.mark.parametrize(
    ("raw_response", "expected_rule", "expected_members"),
    [
        (_result_json(), "", 0),
        (
            _result_json(
                split_rule="同因多果",
                records=[
                    _member("同步执行简化协调。"),
                    _member("同步执行在智能体之间造成信息流瓶颈。", disambiguated="true"),
                ],
            ),
            "同因多果",
            2,
        ),
        (
            _result_json(
                split_rule="普通因果",
                records=[
                    _member("主智能体对子智能体的同步执行。", disambiguated="true"),
                    _member("智能体之间出现信息流瓶颈。", disambiguated="true"),
                ],
            ),
            "普通因果",
            2,
        ),
        (
            _result_json(
                split_rule="同主并列谓词",
                records=[
                    _member("智能体可以长时间运行。"),
                    _member("智能体可以在长时间运行过程中于多次工具调用之间维持状态。"),
                ],
            ),
            "同主并列谓词",
            2,
        ),
    ],
)
def test_stage_three_accepts_strict_valid_results(
    raw_response: str,
    expected_rule: str,
    expected_members: int,
) -> None:
    provider = FakeChatProvider([raw_response])
    attempt = asyncio.run(ClaimSplitService(provider).run_one("a27", SOURCE_CLAIM, SOURCE_CONTEXT))

    assert attempt.succeeded is True
    assert attempt.output is not None
    assert attempt.output.split_rule == expected_rule
    assert len(attempt.output.member_check_records) == expected_members
    assert provider.requests[0][0].role == "system"
    assert provider.requests[0][0].content == CLAIM_SPLIT_PROMPT
    assert provider.requests[0][1].role == "user"
    assert provider.max_output_requests == [STAGE_MAX_OUTPUT_TOKENS]


@pytest.mark.parametrize(
    ("raw_response", "expected_code"),
    [
        ("not-json", "stage3_response_invalid_json"),
        (_result_json(unexpected=True), "stage3_response_contract_invalid"),
        (
            _result_json(
                split_rule="普通因果",
                records=[
                    {
                        "component_checks": [
                            _component(
                                "原因",
                                "原成分",
                                "原成分",
                                disambiguated="maybe",
                            )
                        ],
                        "claim": "原因 claim。",
                    },
                    _member("结果 claim。"),
                ],
            ),
            "stage3_response_contract_invalid",
        ),
        (
            _result_json(
                split_rule="同因多果",
                records=[
                    {
                        "component_checks": [
                            _component("结果.对象", "问题", "智能体失败问题", disambiguated=False)
                        ],
                        "claim": "第一个成员。",
                    },
                    _member("第二个成员。"),
                ],
            ),
            "stage3_response_contract_invalid",
        ),
        (
            _result_json(
                split_rule="同因多果",
                records=[
                    {
                        "component_checks": [
                            _component("结果.对象", "问题", "问题", disambiguated=True)
                        ],
                        "claim": "第一个成员。",
                    },
                    _member("第二个成员。"),
                ],
            ),
            "stage3_response_contract_invalid",
        ),
        (
            _result_json(
                split_rule="同因多果",
                records=[
                    {"component_checks": [], "claim": "第一个成员。"},
                    _member("第二个成员。"),
                ],
            ),
            "stage3_response_contract_invalid",
        ),
        (
            _result_json(
                split_rule="同因多果",
                records=[
                    _legacy_member("旧结构的第一个成员。"),
                    _legacy_member("旧结构的第二个成员。"),
                ],
            ),
            "stage3_response_contract_invalid",
        ),
        (_result_json(split_rule="其他规则"), "stage3_response_contract_invalid"),
        (
            _result_json(split_rule="同因多果", records=[_member("唯一成员。")]),
            "stage3_response_contract_invalid",
        ),
        (
            _result_json(split_rule="", records=[_member("不应出现的成员。")]),
            "stage3_response_contract_invalid",
        ),
        (_result_json(local_id="a28"), "stage3_local_id_mismatch"),
        (_result_json(input_claim=SOURCE_CLAIM + " "), "stage3_input_claim_mismatch"),
        (
            _result_json(
                split_rule="普通因果",
                records=[_member("原因。"), _member("结果一。"), _member("结果二。")],
            ),
            "stage3_response_contract_invalid",
        ),
        (
            _result_json(
                split_rule="同因多果",
                records=[_member("相同成员。"), _member("相同成员。")],
            ),
            "stage3_member_duplicate",
        ),
        (
            _result_json(
                split_rule="同因多果",
                records=[_member(SOURCE_CLAIM), _member("结果。")],
            ),
            "stage3_original_claim_repeated",
        ),
    ],
)
def test_stage_three_rejects_contract_violations_without_repair(
    raw_response: str,
    expected_code: str,
) -> None:
    provider = FakeChatProvider([raw_response])
    attempt = asyncio.run(ClaimSplitService(provider).run_one("a27", SOURCE_CLAIM, SOURCE_CONTEXT))

    assert attempt.succeeded is False
    assert attempt.error_code == expected_code
    assert attempt.raw_content == raw_response
    assert attempt.call is not None
    assert attempt.output is None


@pytest.mark.parametrize(
    "records",
    [
        [_legacy_member("Anthropic团队增加完整的生产环境追踪。")],
        [_legacy_member("Anthropic团队能够诊断智能体失败的原因。")],
    ],
)
def test_historical_v3_ordinary_cause_accepts_one_valid_member(
    records: list[dict[str, str]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "app.knowledge_compilation.split_service.CLAIM_SPLIT_PROMPT_VERSION",
        "claim-causal-split-v3",
    )
    raw_response = _result_json(split_rule="普通因果", records=records)
    attempt = asyncio.run(
        ClaimSplitService(FakeChatProvider([raw_response])).run_one(
            "a27", SOURCE_CLAIM, SOURCE_CONTEXT
        )
    )

    assert attempt.succeeded is True
    assert attempt.output is not None
    assert attempt.output.split_rule == "普通因果"
    assert len(attempt.output.member_check_records) == 1


def test_v17_component_check_allows_blank_source_for_supplement() -> None:
    record = ComponentDisambiguationCheck.model_validate(
        {
            "component_role": "原因.主语",
            "source_text": " ",
            "need_disambiguation": True,
            "resolved_text": "Anthropic团队",
        }
    )
    assert record.source_text == " "
    absent = ComponentDisambiguationCheck.model_validate(
        {
            "component_role": "原因.主语",
            "source_text": "",
            "need_disambiguation": False,
            "resolved_text": "",
        }
    )
    assert absent.source_text == ""
    assert absent.resolved_text == ""
    with pytest.raises(ValueError):
        ComponentDisambiguationCheck.model_validate(
            {
                "component_role": "原因.主语",
                "source_text": "",
                "need_disambiguation": False,
                "resolved_text": "Anthropic团队",
            }
        )


def test_v27_ordinary_cause_accepts_single_member() -> None:
    raw_response = _result_json(
        split_rule="普通因果",
        records=[_member("Anthropic团队能够诊断智能体失败的原因。")],
    )
    attempt = asyncio.run(
        ClaimSplitService(FakeChatProvider([raw_response])).run_one(
            "a27", SOURCE_CLAIM, SOURCE_CONTEXT
        )
    )

    assert attempt.succeeded is True
    assert attempt.output is not None
    assert attempt.output.split_rule == "普通因果"
    assert len(attempt.output.member_check_records) == 1


def test_v27_measure_purpose_accepts_single_member() -> None:
    raw_response = _result_json(
        split_rule="措施目的",
        records=[_member("Anthropic团队能够诊断智能体失败的原因。")],
    )
    attempt = asyncio.run(
        ClaimSplitService(FakeChatProvider([raw_response])).run_one(
            "a27", SOURCE_CLAIM, SOURCE_CONTEXT
        )
    )

    assert attempt.succeeded is True
    assert attempt.output is not None
    assert attempt.output.split_rule == "措施目的"
    assert len(attempt.output.member_check_records) == 1


def test_v8_ordinary_cause_rejects_single_member(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "app.knowledge_compilation.split_service.CLAIM_SPLIT_PROMPT_VERSION",
        "claim-causal-split-v8",
    )
    raw_response = _result_json(
        split_rule="普通因果",
        records=[_legacy_member("Anthropic团队能够诊断智能体失败的原因。")],
    )
    attempt = asyncio.run(
        ClaimSplitService(FakeChatProvider([raw_response])).run_one(
            "a27", SOURCE_CLAIM, SOURCE_CONTEXT
        )
    )

    assert attempt.succeeded is False
    assert attempt.error_code == "stage3_ordinary_cause_member_count"


def test_v10_legacy_schema_still_parses(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "app.knowledge_compilation.split_service.CLAIM_SPLIT_PROMPT_VERSION",
        "claim-causal-split-v10",
    )
    raw_response = _result_json(
        split_rule="同因多果",
        records=[
            _legacy_member("同步执行简化协调。"),
            _legacy_member("同步执行造成信息流瓶颈。"),
        ],
    )
    attempt = asyncio.run(
        ClaimSplitService(FakeChatProvider([raw_response])).run_one(
            "a27", SOURCE_CLAIM, SOURCE_CONTEXT
        )
    )

    assert attempt.succeeded is True
    assert attempt.output is not None
    assert len(attempt.output.member_check_records) == 2


def test_stage_three_batch_isolates_provider_and_protocol_failures() -> None:
    provider = _StageThreeProvider(
        {
            "a1": "not-json",
            "a2": ChatProviderError(
                code="chat_upstream_unavailable",
                message="upstream unavailable",
                retryable=True,
            ),
            "a3": _result_json(local_id="a3", input_claim="第三条。"),
        }
    )
    attempts = asyncio.run(
        ClaimSplitService(provider).run_batch(
            [
                ("a1", "第一条。", "原文一"),
                ("a2", "第二条。", "原文二"),
                ("a3", "第三条。", "原文三"),
            ],
            max_concurrency=2,
        )
    )

    assert [attempt.request.local_id for attempt in attempts] == ["a1", "a2", "a3"]
    assert [attempt.error_code for attempt in attempts] == [
        "stage3_response_invalid_json",
        "chat_upstream_unavailable",
        None,
    ]
    assert attempts[0].raw_content == "not-json"
    assert attempts[1].call is None
    assert attempts[2].succeeded is True
    assert provider.max_output_requests == [STAGE_MAX_OUTPUT_TOKENS] * 3


def test_legacy_need_disambiguation_accepts_booleans_and_string_literals() -> None:
    for raw, expected in [(True, True), (False, False), ("true", True), ("false", False)]:
        record = MemberCheckRecord.model_validate(
            {
                "need_disambiguation": raw,
                "need_disambiguation_reason": "宿主兼容性测试。",
                "claim": "测试 claim。",
            }
        )
        assert record.need_disambiguation is expected


def test_component_check_normalizes_flags_and_validates_resolution() -> None:
    for raw, expected in [(True, True), (False, False), ("true", True), ("false", False)]:
        record = ComponentDisambiguationCheck.model_validate(
            {
                "component_role": "结果.对象",
                "source_text": "问题",
                "need_disambiguation": raw,
                "resolved_text": "智能体失败问题" if expected else "问题",
            }
        )
        assert record.need_disambiguation is expected

    with pytest.raises(ValueError):
        ComponentDisambiguationCheck.model_validate(
            {
                "component_role": "结果.对象",
                "source_text": "问题",
                "need_disambiguation": False,
                "resolved_text": "智能体失败问题",
            }
        )
    with pytest.raises(ValueError):
        ComponentDisambiguationCheck.model_validate(
            {
                "component_role": "结果.对象",
                "source_text": "问题",
                "need_disambiguation": True,
                "resolved_text": "问题",
            }
        )
