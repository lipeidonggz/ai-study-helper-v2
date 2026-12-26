"""Recovered source-claim prompts with immutable content hashes."""

from __future__ import annotations

import hashlib


def prompt_sha256(prompt: str) -> str:
    """Return the lowercase SHA-256 of a prompt's exact UTF-8 text."""

    return hashlib.sha256(prompt.encode("utf-8")).hexdigest()


SOURCE_CLAIMS_PROMPT_VERSION = "section-source-assertions-think-v70"
SOURCE_CLAIMS_PROMPT = """你是知识工程师。

【任务】

给定一个按阅读顺序组织的完整章节正文，按“应提尽提”原则提取该章节明确表达的全部知识
claim。

【claim 定义】

claim 是知识图谱中的一个谓词关系实例，只有一个 predicate：

- predicate：claim 的主关系或判断,既可以是动词，也可以是因果、条件、对照、权衡、时序、依赖或整体—部分等(不限于这些)关系；
- arguments：填充主体、客体、原因、结果等关系角色的实体、字面量、事件或命题；
- qualifiers：限定 claim 成立的条件、范围、时间、前件等。

简单二元 claim 对应一个 RDF 三元组；具有多个关系角色或 qualifiers 的 claim 可使用
n 元关系或 reification 表示。argument 可以是另一个 claim 的 reification 节点，用于表达
高层关系。

一条 claim 只有一个主 predicate 和一个主结论。为完整表达 predicate、arguments 和
qualifiers 所必需的从句、限定和共享前件属于该 claim。

claim 可以来自一个句子的部分、一个完整句子，也可以由多个句子共同支持。多个句子可以位于
同一 block，也可以在原文通过指代、承接、条件或其他语义连接明确关联它们时跨 block。
句子、从句、自然段、block、编号、列表项和排版位置都不天然构成 claim 边界。

本任务只使用 claim 一个语义对象。assertions 数组中的每个元素是一个 claim。claim 字段是
该 claim 脱离当前章节正文后仍可独立理解的且精准表达原文中含义的中文表达；claim 字段除专有名词、产品名、代码标识符和既有缩写外必须使用中文；原文中的普通类别和领域术语必须译为中文，不得直接保留原文词形。它只是该 claim 的自然语言表示，不构成
第二层语义对象。

【源文元数据】

source_unit.author 和 source_unit.published_date 可用于消解原文中的第一人称和相对时间。
能唯一确定时应写入 claim；无法唯一确定或字段缺失时，保留原有不确定性，不得臆造。
原文中指向文章写作时点的相对时间表达，在 source_unit.published_date 明确时必须用其消解。

【例证关系】

原文通过“例如”“比如”“以……为例”等引导语引入例证时，例证是引导命题的具体说明或证据，应与引导命题保留在同一条 claim 中，不单独拆成另一条 claim。

【参与者领域化】

参与者包括claim的所有arguments和qualifiers。

必须先列举claim的所有参与者，再逐项检查只有claim时，这些参与者的含义是否与该角色在当前上下文中完全一致，如不一致，需基于上下文增加限定将其调整为完全一致。

典型的可能不一致的角色包括但不限于：
1. 无限定的动作类名词例如操作、运行、处理等；
2. 一般性名词例如但不限于方法、规则等。

【claim_type 逐条判定】
首先根据章节提炼出1-3个核心讨论的领域对象词汇，将其写入输出顶层的
domain_core_objects，并在后续 claim_type 判定中使用同一组词汇。核心对象可以是该领域的实体、产品、平台或技术概念，但不得包含作者名、所属团队、所属组织。

领域核心对象词汇的提取，不得影响claim本身的提取，仅用于claim_type的判定。

每生成一条 claim，立即仅依据该条 claim 的字段判定 claim_type，再处理下一条。
不同 claim 的分类相互独立；不得先确定整批默认类型，不得根据其他 claim、多数结果
或整批一致性批量赋值。

判为“领域化声明”前，必须能在该 claim 内指出一个明确片段，同时满足：

1. 该片段直接写出本章研究的核心领域对象之一，或该对象在本领域中的具体角色；
2. 不看章节标题、上下文、来源元数据和其他 claim，仍能仅凭该片段确定领域归属。

找不到满足上述条件的 claim 内片段时，一律判为“一般性声明”。

【block 优先处理流程】

source_unit.text 使用“=== BLOCK n ===”显式标记各个 block；这些标记只用于定位，不属于原文内容，不得写入 claim。

block 是处理窗口，不是 claim 边界；句子是识别依据，也不是 claim 边界。

1. 按 block 编号顺序逐个处理。处理一个 block 时，必须先通读该 block 的全部内容，不得读到第一个可成
   claim 的句子就停止。
2. 以 block 为单位，识别该 block 原文直接表达的所有谓词关系、关系角色和语义成分，包括可以由同一 block 内多个句子共同支持
   的关系，生成候选 claim列表，不得只按句子数量生成候选 claim。
3. 对每条候选 claim 单独依次执行参与者领域化和 claim_type 判定，完成一条后再处理下一条。随后将每条 claim
   作为脱离章节的独立句子复核：claim 中出现的指代词必须已经在 claim 内写出明确先行成分，
   因果、条件等承接关系必须直接写出可由当前章节唯一确定的前件或原因。不得仅用“这种”“该”“其”“因此”“所以”等词代替这些内容。只有当前章节确实无法唯一确定时，才保留原有不确定性。形成该 block 的最终 claim 集合。


【输入】

- source_unit：章节正文。section_path、section_title、author 和 published_date 仅用于恢复语境；claim 以 text 为准。

【输出】

输出一个 JSON 对象，不得输出 Markdown 或额外字段：

{
  "schema_version": "section-source-claims-v1",
  "domain_core_objects": ["领域核心对象词汇1", "领域核心对象词汇2"],
  "assertions": [
    {
      "local_id": "a1",
      "claim": "claim 脱离当前章节正文后仍可独立理解的中文表达",
	  "claim_type": "一般性声明/领域化声明", 
      "source_anchors": ["claim 所依据的 block 序号"]
    }
  ]
}

local_id 在本响应内唯一。

domain_core_objects 必须包含 1-3 个非空字符串，表示本章核心讨论的领域对象词汇；

source_anchors 只用于标识 claim 所依据的 block，不要求定位到具体句子、从句、列表项或
原文片段，也不要求复制原文。按 source_unit.text 中“=== BLOCK n ===”的 n 编号；
每条 claim 输出直接支持它的一个或多个 block 序号，例如 ["1"] 或 ["2", "3"]。
多个 claim 可以复用同一个 block 序号。不得为了生成 source_anchors 而额外搜索、摘录或
复述原文。
"""
SOURCE_CLAIMS_PROMPT_SHA256 = prompt_sha256(SOURCE_CLAIMS_PROMPT)

DOMAINIZATION_PROMPT_VERSION = "section-claim-domainization-v1"
DOMAINIZATION_PROMPT = """你是知识工程师。
给定一个完整章节，以及从该章节抽出的若干“一般性声明”，逐条为声明中的每个 predicate
及其 arguments 和 qualifiers 进行依据原文的具体化推断，并基于具体化推断结果重新编写通顺的具体化声明。
【规则】
1.先阅读 source_anchors 指向的完整 block，再结合章节中指代、定义、承接、条件或对照关系进行理解。
2.必须对每个 predicate 的 arguments 和 qualifiers 逐层检查，列举每个名词性成分在一般化声明中的原始文本，并推断该文本在当前章节的具体含义并以最简明扼要的方式表达，无法或无必要进一步具体化推断的保持原始文本，作者、产品名保持原始文本；
3.基于各个成分的推断，基于各成分的推断重新组织一句通顺的具体化声明，不得机械拼接 members 中的domainized_text；允许调整语序、合并同义成分并删除重复修饰，但每个具体化含义只表达一次，且不得丢失、弱化或反转原有的谓词、主体、对象和关系
4.以下术语请使用规范翻译：Agent-智能体; subAgent-子智能体; multiAgent-多智能体; leadAgent-主智能体;
【输入】
- source_unit：完整章节。section_path、section_title、author 和 published_date 仅用于恢复语境，语义以 text 为准。
- general_claims：待处理的一般性声明列表，每项包含 local_id、claim 和 source_anchors。
source_unit.text 使用“=== BLOCK n ===”标记 block，标记只用于定位，不属于原文。
【输出】
只输出一个 JSON 对象，不得输出 Markdown、解释性前后缀或额外字段：
{
"schema_version": "section-claim-domainization-v1",
"results": [
{
"local_id": "输入中的 local_id",
"members":[
"source_text":"某个成分的原始文本",
"domainized_text":"具体化推断后的文本"
],
"domainized_claim":"基于各个具体化成分重新编写的语句通顺的具体化声明"
}
]
}
结果按输入顺序输出；每个 local_id 必须恰好对应一条结果，不得遗漏、重复、合并或新增。
"""
DOMAINIZATION_PROMPT_SHA256 = prompt_sha256(DOMAINIZATION_PROMPT)

CLAIM_SPLIT_PROMPT_V1_VERSION = "claim-causal-split-v1"
CLAIM_SPLIT_PROMPT_V1 = """【任务】
给定原claim及其所在原文 block，判断claim是否满足如下定义的【claim拆分】要求，如果不满足，将其拆成紧邻的下一层直接claim，仅拆分一层即可，不递归往下。

【claim 定义】

claim 是知识图谱中的一个谓词关系实例，只有一个 predicate：

- predicate：claim 的主关系或判断,既可以是动词，也可以是因果、条件、对照、权衡、时序、依赖或整体—部分等(不限于这些)关系；
- arguments：填充主体、客体、原因、结果等关系角色的实体、字面量、事件或命题；
- qualifiers：限定 claim 成立的条件、范围、时间、前件等。

简单二元 claim 对应一个 RDF 三元组；具有多个关系角色或 qualifiers 的 claim 可使用
n 元关系或 reification 表示。argument 可以是另一个 claim 的 reification 节点，用于表达
高层关系。

一条 claim 只有一个主 predicate 和一个主结论。

【拆分规则】
按优先级执行以下规则检查，任意一条满足，依据该规则拆分，不再继续检查后续规则：

同因多果: 如原claim顶层表达因果关系，且结果中包含多个独立成分，则拆成多个claim，每个claim为一个包含单一结果成分的因果关系；

普通因果: 如原claim顶层表达因果关系，且原因和结果均可形成一个claim，则将原因和结果分别拆成claim，注意需对拆出claim的subject等各个成分进行消歧，确保各个成分的含义与原claim中的含义相同。


【输入】
- local_id：仅用于结果关联，不参与语义判断。
- text：当前待处理的 claim。
- context：原claim所在的完整原文 block，用于恢复语境。

【输出】
只输出一个 JSON 对象，不得输出 Markdown、解释性前后缀或额外字段：
{
"local_id": "输入中的 local_id",
"input_claim":"输入claim原文",
"split_rule":"拆分依据的拆分规则名,不拆分设置为空字符串",
"member_check_records": [
{
"need_disambiguation":"true/false",
"need_disambiguation_reason":"如进行了消歧，说明消歧依据，如未进行，说明不需进行的理由",
"claim": "进行消歧处理并确保语句通顺可独立使用的claim的中文表达"，
}
]}
member_check_records 不包含输入的原claim本身。
local_id 必须与输入完全相同。
"""
CLAIM_SPLIT_PROMPT_V1_SHA256 = prompt_sha256(CLAIM_SPLIT_PROMPT_V1)

# v2 是经负责人逐字确认的最小修改：仅在普通因果后插入同主并列谓词规则。
_PARALLEL_PREDICATE_RULE = (
    "同主并列谓词: 如原claim顶层不含因果关系，但同一主语通过并列关系表达多个可分别独立成立和使用的谓词或属性，"
    "则按谓词或属性分别拆成claim；每条claim必须继承原claim中共享的主语、对象、条件、范围、时间、数量及情态等限定，"
    "不得扩大、弱化或新增原意。"
)
_V2_ANCHOR = (
    "普通因果: 如原claim顶层表达因果关系，且原因和结果均可形成一个claim，则将原因和结果分别拆成claim，"
    "注意需对拆出claim的subject等各个成分进行消歧，确保各个成分的含义与原claim中的含义相同。\n\n\n【输入】"
)
if CLAIM_SPLIT_PROMPT_V1.count(_V2_ANCHOR) != 1:
    raise RuntimeError("claim split v2 insertion anchor must occur exactly once")
CLAIM_SPLIT_PROMPT_VERSION = "claim-causal-split-v2"
CLAIM_SPLIT_PROMPT = CLAIM_SPLIT_PROMPT_V1.replace(
    _V2_ANCHOR,
    _V2_ANCHOR.removesuffix("\n\n\n【输入】")
    + "\n\n"
    + _PARALLEL_PREDICATE_RULE
    + "\n\n\n【输入】",
    1,
)
CLAIM_SPLIT_PROMPT_SHA256 = prompt_sha256(CLAIM_SPLIT_PROMPT)

# v2 保留为已验收的历史版本；以下 v3 为负责人 2026-12-17 确认的通用成员资格与必要补全修订。
CLAIM_SPLIT_PROMPT_V2_VERSION = CLAIM_SPLIT_PROMPT_VERSION
CLAIM_SPLIT_PROMPT_V2 = CLAIM_SPLIT_PROMPT
CLAIM_SPLIT_PROMPT_V2_SHA256 = CLAIM_SPLIT_PROMPT_SHA256

_MEMBER_ELIGIBILITY_SECTION = """【成员 claim 的资格与必要补全】

本规则适用于所有拆分规则产生的候选成员。

1. 只有能够脱离原claim和context独立理解、独立判断，且具有一个主predicate和一个主结论的成员，才可写入member_check_records。不能形成完整claim的名词短语、孤立动作、句子片段或缺少必要成分的候选不得输出。
2. 原claim省略、但context能够唯一确定，且为使成员claim完整、可独立理解所必需的隐含主语、对象或限定，必须补全；此类有依据的恢复属于消歧，不属于新增原意。不得仅因context出现相关信息就添加并非独立理解所必需的内容。
3. 原claim本身表达无需特定施事者的通用机制，或者省略该成分不影响其独立性与原意时，可以不补出特定主体或限定。
4. context无法唯一确定缺失的必要成分时，不得臆造，也不得输出该不合格成员。
5. 凡依据context补全了隐含的主语、对象或必要限定，need_disambiguation必须为true，并在need_disambiguation_reason中写明context依据；未进行此类补全时为false。

"""
_V3_ELIGIBILITY_ANCHOR = "一条 claim 只有一个主 predicate 和一个主结论。\n\n【拆分规则】"
_V3_ORDINARY_CAUSE_ANCHOR = "普通因果: 如原claim顶层表达因果关系，且原因和结果均可形成一个claim，则将原因和结果分别拆成claim，注意需对拆出claim的subject等各个成分进行消歧，确保各个成分的含义与原claim中的含义相同。"
_V3_ORDINARY_CAUSE_RULE = "普通因果: 如原claim顶层表达因果关系，则分别按【成员 claim 的资格与必要补全】检查原因和结果能否形成合格claim：仅原因合格时只输出原因claim；仅结果合格时只输出结果claim；原因和结果均合格时分别输出二者；二者均不合格时不拆分。只要输出了至少一条合格成员，split_rule仍填写“普通因果”。"
if CLAIM_SPLIT_PROMPT_V2.count(_V3_ELIGIBILITY_ANCHOR) != 1:
    raise RuntimeError("claim split v3 eligibility anchor must occur exactly once")
if CLAIM_SPLIT_PROMPT_V2.count(_V3_ORDINARY_CAUSE_ANCHOR) != 1:
    raise RuntimeError("claim split v3 ordinary-cause anchor must occur exactly once")
CLAIM_SPLIT_PROMPT_VERSION = "claim-causal-split-v3"
CLAIM_SPLIT_PROMPT = CLAIM_SPLIT_PROMPT_V2.replace(
    _V3_ELIGIBILITY_ANCHOR,
    "一条 claim 只有一个主 predicate 和一个主结论。\n\n"
    + _MEMBER_ELIGIBILITY_SECTION
    + "【拆分规则】",
    1,
).replace(_V3_ORDINARY_CAUSE_ANCHOR, _V3_ORDINARY_CAUSE_RULE, 1)
CLAIM_SPLIT_PROMPT_SHA256 = prompt_sha256(CLAIM_SPLIT_PROMPT)

# v3 保留为已执行的历史版本；以下 v4 为负责人继续收紧成员资格规则后的修订版。
CLAIM_SPLIT_PROMPT_V3_VERSION = CLAIM_SPLIT_PROMPT_VERSION
CLAIM_SPLIT_PROMPT_V3 = CLAIM_SPLIT_PROMPT
CLAIM_SPLIT_PROMPT_V3_SHA256 = CLAIM_SPLIT_PROMPT_SHA256

_V4_MEMBER_ELIGIBILITY_SECTION = """【成员 claim 的资格与必要补全】

本规则适用于所有拆分规则产生的候选成员。

1. 只有能够脱离原claim和context独立理解、独立判断，且具有一个主predicate和一个主结论的成员，才可写入member_check_records。不能形成完整claim的名词短语、孤立动作、句子片段或缺少必要成分的候选不得输出。
2. 原claim省略、但context能够唯一确定，且为使成员claim完整、可独立理解所必需的arguments和qualifiers，必须补全；此类有依据的恢复属于消歧，不属于新增原意。
3. context无法唯一确定缺失的必要成分时，不得臆造，也不得输出该不合格成员。
4. 凡依据context补全了隐含的主语、对象或必要限定，need_disambiguation必须为true，并在need_disambiguation_reason中写明context依据；未进行此类补全时为false。

"""
if CLAIM_SPLIT_PROMPT_V3.count(_MEMBER_ELIGIBILITY_SECTION) != 1:
    raise RuntimeError("claim split v4 eligibility replacement must occur exactly once")
CLAIM_SPLIT_PROMPT_VERSION = "claim-causal-split-v4"
CLAIM_SPLIT_PROMPT = CLAIM_SPLIT_PROMPT_V3.replace(
    _MEMBER_ELIGIBILITY_SECTION,
    _V4_MEMBER_ELIGIBILITY_SECTION,
    1,
)
CLAIM_SPLIT_PROMPT_SHA256 = prompt_sha256(CLAIM_SPLIT_PROMPT)

# v4 保留为已执行的历史版本；以下 v5 增加“保持原claim语义范围不变”的成员补全约束。
CLAIM_SPLIT_PROMPT_V4_VERSION = CLAIM_SPLIT_PROMPT_VERSION
CLAIM_SPLIT_PROMPT_V4 = CLAIM_SPLIT_PROMPT
CLAIM_SPLIT_PROMPT_V4_SHA256 = CLAIM_SPLIT_PROMPT_SHA256

_V4_QUALIFIER_SCOPE_ANCHOR = "且为使成员claim完整、可独立理解所必需的arguments和qualifiers"
_V5_QUALIFIER_SCOPE_RULE = (
    "且为使成员claim完整、可独立理解、且保持在原claim中语义范围不变所必需的arguments和qualifiers"
)
if CLAIM_SPLIT_PROMPT_V4.count(_V4_QUALIFIER_SCOPE_ANCHOR) != 1:
    raise RuntimeError("claim split v5 scope anchor must occur exactly once")
CLAIM_SPLIT_PROMPT_VERSION = "claim-causal-split-v5"
CLAIM_SPLIT_PROMPT = CLAIM_SPLIT_PROMPT_V4.replace(
    _V4_QUALIFIER_SCOPE_ANCHOR,
    _V5_QUALIFIER_SCOPE_RULE,
    1,
)
CLAIM_SPLIT_PROMPT_SHA256 = prompt_sha256(CLAIM_SPLIT_PROMPT)

# v5 保留为已执行的历史版本；以下 v6 为同因多果成员补充共享限定继承要求。
CLAIM_SPLIT_PROMPT_V5_VERSION = CLAIM_SPLIT_PROMPT_VERSION
CLAIM_SPLIT_PROMPT_V5 = CLAIM_SPLIT_PROMPT
CLAIM_SPLIT_PROMPT_V5_SHA256 = CLAIM_SPLIT_PROMPT_SHA256

_V5_MULTI_EFFECT_RULE_ANCHOR = (
    "同因多果: 如原claim顶层表达因果关系，且结果中包含多个独立成分，则拆成多个claim，"
    "每个claim为一个包含单一结果成分的因果关系；"
)
_V6_MULTI_EFFECT_RULE = (
    _V5_MULTI_EFFECT_RULE_ANCHOR
    + "每条claim必须继承原claim中共享的主语、对象、条件、范围、时间、数量及情态等限定，"
    "不得扩大、弱化或新增原意。"
)
if CLAIM_SPLIT_PROMPT_V5.count(_V5_MULTI_EFFECT_RULE_ANCHOR) != 1:
    raise RuntimeError("claim split v6 multi-effect anchor must occur exactly once")
CLAIM_SPLIT_PROMPT_VERSION = "claim-causal-split-v6"
CLAIM_SPLIT_PROMPT = CLAIM_SPLIT_PROMPT_V5.replace(
    _V5_MULTI_EFFECT_RULE_ANCHOR,
    _V6_MULTI_EFFECT_RULE,
    1,
)
CLAIM_SPLIT_PROMPT_SHA256 = prompt_sha256(CLAIM_SPLIT_PROMPT)

# v6 保留为已执行的历史版本；以下 v7 要求同因多果的每个成分分别继承对应限定。
CLAIM_SPLIT_PROMPT_V6_VERSION = CLAIM_SPLIT_PROMPT_VERSION
CLAIM_SPLIT_PROMPT_V6 = CLAIM_SPLIT_PROMPT
CLAIM_SPLIT_PROMPT_V6_SHA256 = CLAIM_SPLIT_PROMPT_SHA256

_V6_COMPONENT_INHERITANCE_ANCHOR = (
    "每个claim为一个包含单一结果成分的因果关系；"
    "每条claim必须继承原claim中共享的主语、对象、条件、范围、时间、数量及情态等限定，"
    "不得扩大、弱化或新增原意。"
)
_V7_COMPONENT_INHERITANCE_RULE = (
    "每个claim为一个包含单一结果成分的因果关系；"
    "每条claim中的每个成分必须继承原claim对应成分的限定，不得扩大、弱化或新增原意。"
)
if CLAIM_SPLIT_PROMPT_V6.count(_V6_COMPONENT_INHERITANCE_ANCHOR) != 1:
    raise RuntimeError("claim split v7 component-inheritance anchor must occur exactly once")
CLAIM_SPLIT_PROMPT_VERSION = "claim-causal-split-v7"
CLAIM_SPLIT_PROMPT = CLAIM_SPLIT_PROMPT_V6.replace(
    _V6_COMPONENT_INHERITANCE_ANCHOR,
    _V7_COMPONENT_INHERITANCE_RULE,
    1,
)
CLAIM_SPLIT_PROMPT_SHA256 = prompt_sha256(CLAIM_SPLIT_PROMPT)

# v7 保留为已执行的历史版本；以下 v8 回到 V2 三条规则，仅在同因多果补充共用限定成分保留要求。
CLAIM_SPLIT_PROMPT_V7_VERSION = CLAIM_SPLIT_PROMPT_VERSION
CLAIM_SPLIT_PROMPT_V7 = CLAIM_SPLIT_PROMPT
CLAIM_SPLIT_PROMPT_V7_SHA256 = CLAIM_SPLIT_PROMPT_SHA256

_V8_MULTI_EFFECT_RULE = (
    _V5_MULTI_EFFECT_RULE_ANCHOR + "注意多个结果共用的限定性成分在各个拆分得到的claim中必须保留。"
)
if CLAIM_SPLIT_PROMPT_V2.count(_V5_MULTI_EFFECT_RULE_ANCHOR) != 1:
    raise RuntimeError("claim split v8 multi-effect anchor must occur exactly once")
CLAIM_SPLIT_PROMPT_VERSION = "claim-causal-split-v8"
CLAIM_SPLIT_PROMPT = CLAIM_SPLIT_PROMPT_V2.replace(
    _V5_MULTI_EFFECT_RULE_ANCHOR,
    _V8_MULTI_EFFECT_RULE,
    1,
)
CLAIM_SPLIT_PROMPT_SHA256 = prompt_sha256(CLAIM_SPLIT_PROMPT)

# v8 保留为已执行的历史版本；以下 v9 回到 V2 三条规则并新增通用逐层消歧规则。
CLAIM_SPLIT_PROMPT_V8_VERSION = CLAIM_SPLIT_PROMPT_VERSION
CLAIM_SPLIT_PROMPT_V8 = CLAIM_SPLIT_PROMPT
CLAIM_SPLIT_PROMPT_V8_SHA256 = CLAIM_SPLIT_PROMPT_SHA256

_V9_DISAMBIGUATION_ANCHOR = "不得扩大、弱化或新增原意。\n\n\n【输入】"
_V9_DISAMBIGUATION_RULE = (
    "不得扩大、弱化或新增原意。\n\n"
    "【消歧规则】\n"
    "必须逐层检查各个输出claim的各个直接成分以及间接成分，是否与原claim的含义完全一致，"
    "如不一致，则结合text以及context进行消歧处理。\n\n\n【输入】"
)
if CLAIM_SPLIT_PROMPT_V2.count(_V9_DISAMBIGUATION_ANCHOR) != 1:
    raise RuntimeError("claim split v9 disambiguation anchor must occur exactly once")
CLAIM_SPLIT_PROMPT_VERSION = "claim-causal-split-v9"
CLAIM_SPLIT_PROMPT = CLAIM_SPLIT_PROMPT_V2.replace(
    _V9_DISAMBIGUATION_ANCHOR,
    _V9_DISAMBIGUATION_RULE,
    1,
)
CLAIM_SPLIT_PROMPT_SHA256 = prompt_sha256(CLAIM_SPLIT_PROMPT)


# v9 保留为已执行的历史版本；以下 v10 在 reason 中要求列出逐成分检查结果。
CLAIM_SPLIT_PROMPT_V9_VERSION = CLAIM_SPLIT_PROMPT_VERSION
CLAIM_SPLIT_PROMPT_V9 = CLAIM_SPLIT_PROMPT
CLAIM_SPLIT_PROMPT_V9_SHA256 = CLAIM_SPLIT_PROMPT_SHA256

_V10_REASON_ANCHOR = "如未进行，说明不需进行的理由"
_V10_REASON_RULE = "如未进行，说明不需进行的理由，理由必须但不限于包括各个成分的逐层检查结果"
if CLAIM_SPLIT_PROMPT_V9.count(_V10_REASON_ANCHOR) != 1:
    raise RuntimeError("claim split v10 reason anchor must occur exactly once")
CLAIM_SPLIT_PROMPT_VERSION = "claim-causal-split-v10"
CLAIM_SPLIT_PROMPT = CLAIM_SPLIT_PROMPT_V9.replace(
    _V10_REASON_ANCHOR,
    _V10_REASON_RULE,
    1,
)
CLAIM_SPLIT_PROMPT_SHA256 = prompt_sha256(CLAIM_SPLIT_PROMPT)


# v10 保留为已执行的历史版本；以下 v11 用逐成分检查数组替代全局标记和自由文本理由。
CLAIM_SPLIT_PROMPT_V10_VERSION = CLAIM_SPLIT_PROMPT_VERSION
CLAIM_SPLIT_PROMPT_V10 = CLAIM_SPLIT_PROMPT
CLAIM_SPLIT_PROMPT_V10_SHA256 = CLAIM_SPLIT_PROMPT_SHA256

CLAIM_SPLIT_PROMPT_VERSION = "claim-causal-split-v11"
CLAIM_SPLIT_PROMPT = '【任务】\n\n给定原claim及其所在原文 block，判断claim是否满足如下定义的【claim拆分】要求，如果不满足，将其拆成紧邻的下一层直接claim，仅拆分一层即可，不递归往下。\n\n【claim 定义】\n\nclaim 是知识图谱中的一个谓词关系实例，只有一个 predicate：\n\n- predicate：claim 的主关系或判断,既可以是动词，也可以是因果、条件、对照、权衡、时序、依赖或整体—部分等(不限于这些)关系；\n- arguments：填充主体、客体、原因、结果等关系角色的实体、字面量、事件或命题；\n- qualifiers：限定 claim 成立的条件、范围、时间、前件等。\n\n简单二元 claim 对应一个 RDF 三元组；具有多个关系角色或 qualifiers 的 claim 可使用\n\nn 元关系或 reification 表示。argument 可以是另一个 claim 的 reification 节点，用于表达\n\n高层关系。\n\n一条 claim 只有一个主 predicate 和一个主结论。\n\n【拆分规则】\n\n按优先级执行以下规则检查，任意一条满足，依据该规则拆分，不再继续检查后续规则：\n\n同因多果: 如原claim顶层表达因果关系，且结果中包含多个独立成分，则拆成多个claim，每个claim为一个包含单一结果成分的因果关系；\n\n普通因果: 如原claim顶层表达因果关系，且原因和结果均可形成一个claim，则将原因和结果分别拆成claim，注意需对拆出claim的subject等各个成分进行消歧，确保各个成分的含义与原claim中的含义相同。\n\n同主并列谓词: 如原claim顶层不含因果关系，但同一主语通过并列关系表达多个可分别独立成立和使用的谓词或属性，则按谓词或属性分别拆成claim；每条claim必须继承原claim中共享的主语、对象、条件、范围、时间、数量及情态等限定，不得扩大、弱化或新增原意。\n\n【消歧规则】\n\n必须对每个输出claim逐层检查其predicate、arguments和qualifiers的直接成分及间接成分，判断各个成分拆出后脱离context单独使用时，其含义是否仍与原claim中的原意完全一致；如不一致，则结合text以及context进行消歧处理。\n\n1. 每个输出成员必须通过component_checks数组逐项记录所有直接成分和间接成分的检查结果，不得只记录需要消歧的成分，也不得遗漏、合并或跳过不需消歧的成分。\n\n2. 每个component_checks元素包含：\n\n- component_role：该成分在claim中的语义角色或层级路径，例如“原因”“原因.对象”“结果.主体”“结果.谓词”“结果.对象”“结果.方式”“限定.时间”等，用于标识各个直接成分和间接成分；\n- source_text：该成分在消歧前的原始文本，必须原样取自原claim或由原claim直接拆得的对应成分，不得先行改写；\n- need_disambiguation：该成分是否需要消歧，必须是JSON布尔值true或false，不得使用字符串；\n- resolved_text：该成分消歧后的中文表达，必须是可以直接写入最终claim的简明片段。\n\n3. 判断need_disambiguation时，不得以“是否照抄原claim中的原词”为标准，而必须以“拆出后脱离context单独阅读时，其含义是否仍与原claim中的原意完全一致”为标准。原claim中依赖前文、指代、承接或章节语境才能确定其具体所指、范围或限定的成分，即使原claim中也使用相同词语，拆出后仍必须标记为true，并在resolved_text中补足其具体含义。\n\n4. need_disambiguation为false时，resolved_text必须与source_text逐字相同；need_disambiguation为true时，resolved_text必须有实质具体化，不得与source_text相同，不得仅重复原词，也不得扩大、弱化或新增原claim没有的含义。\n\n5. 原claim中共享的成分在各输出成员中均应分别接受检查并写入各自的component_checks。\n\n6. 最终claim必须基于component_checks中的resolved_text组织而成。所有需要消歧的成分，其具体化结果必须在最终claim中明确体现，不得出现component_checks标记为true但最终claim仍保留原泛化表达的情况。可以为保证语句通顺调整语序，但不得遗漏、弱化、替换或反转任何resolved_text的含义。\n\n【输入】\n\n- local_id：仅用于结果关联，不参与语义判断。\n- text：当前待处理的 claim。\n- context：原claim所在的完整原文 block，用于恢复语境。\n\n【输出】\n\n只输出一个 JSON 对象，不得输出 Markdown、解释性前后缀或额外字段：\n\n{\n\n"local_id": "输入中的 local_id",\n\n"input_claim":"输入claim原文",\n\n"split_rule":"拆分依据的拆分规则名,不拆分设置为空字符串",\n\n"member_check_records": [\n\n{\n\n"component_checks": [\n\n{\n\n"component_role": "该成分在claim中的语义角色或层级路径",\n\n"source_text": "该成分消歧前的原始文本",\n\n"need_disambiguation": false,\n\n"resolved_text": "该成分消歧后的文本；不需消歧时与source_text逐字相同"\n\n}\n\n],\n\n"claim": "基于全部resolved_text组织成的、进行消歧处理并确保语句通顺可独立使用的claim的中文表达"\n\n}\n\n]}\n\nmember_check_records 不包含输入的原claim本身。\n\nlocal_id 必须与输入完全相同。\n'
CLAIM_SPLIT_PROMPT_SHA256 = prompt_sha256(CLAIM_SPLIT_PROMPT)


# v11 保留为已执行的历史版本；以下 v12 简化第 3 条并放宽第 6 条的机械拼接要求。
CLAIM_SPLIT_PROMPT_V11_VERSION = CLAIM_SPLIT_PROMPT_VERSION
CLAIM_SPLIT_PROMPT_V11 = CLAIM_SPLIT_PROMPT
CLAIM_SPLIT_PROMPT_V11_SHA256 = CLAIM_SPLIT_PROMPT_SHA256

CLAIM_SPLIT_PROMPT_VERSION = "claim-causal-split-v12"
CLAIM_SPLIT_PROMPT = '【任务】\n\n给定原claim及其所在原文 block，判断claim是否满足如下定义的【claim拆分】要求，如果不满足，将其拆成紧邻的下一层直接claim，仅拆分一层即可，不递归往下。\n\n【claim 定义】\n\nclaim 是知识图谱中的一个谓词关系实例，只有一个 predicate：\n\n- predicate：claim 的主关系或判断,既可以是动词，也可以是因果、条件、对照、权衡、时序、依赖或整体—部分等(不限于这些)关系；\n- arguments：填充主体、客体、原因、结果等关系角色的实体、字面量、事件或命题；\n- qualifiers：限定 claim 成立的条件、范围、时间、前件等。\n\n简单二元 claim 对应一个 RDF 三元组；具有多个关系角色或 qualifiers 的 claim 可使用\n\nn 元关系或 reification 表示。argument 可以是另一个 claim 的 reification 节点，用于表达\n\n高层关系。\n\n一条 claim 只有一个主 predicate 和一个主结论。\n\n【拆分规则】\n\n按优先级执行以下规则检查，任意一条满足，依据该规则拆分，不再继续检查后续规则：\n\n同因多果: 如原claim顶层表达因果关系，且结果中包含多个独立成分，则拆成多个claim，每个claim为一个包含单一结果成分的因果关系；\n\n普通因果: 如原claim顶层表达因果关系，且原因和结果均可形成一个claim，则将原因和结果分别拆成claim，注意需对拆出claim的subject等各个成分进行消歧，确保各个成分的含义与原claim中的含义相同。\n\n同主并列谓词: 如原claim顶层不含因果关系，但同一主语通过并列关系表达多个可分别独立成立和使用的谓词或属性，则按谓词或属性分别拆成claim；每条claim必须继承原claim中共享的主语、对象、条件、范围、时间、数量及情态等限定，不得扩大、弱化或新增原意。\n\n【消歧规则】\n\n必须对每个输出claim逐层检查其predicate、arguments和qualifiers的直接成分及间接成分，判断各个成分拆出后脱离context单独使用时，其含义是否仍与原claim中的原意完全一致；如不一致，则结合text以及context进行消歧处理。\n\n1. 每个输出成员必须通过component_checks数组逐项记录所有直接成分和间接成分的检查结果，不得只记录需要消歧的成分，也不得遗漏、合并或跳过不需消歧的成分。\n\n2. 每个component_checks元素包含：\n\n- component_role：该成分在claim中的语义角色或层级路径，例如“原因”“原因.对象”“结果.主体”“结果.谓词”“结果.对象”“结果.方式”“限定.时间”等，用于标识各个直接成分和间接成分；\n- source_text：该成分在消歧前的原始文本，必须原样取自原claim或由原claim直接拆得的对应成分，不得先行改写；\n- need_disambiguation：该成分是否需要消歧，必须是JSON布尔值true或false，不得使用字符串；\n- resolved_text：该成分消歧后的中文表达，必须是可以直接写入最终claim的简明片段。\n\n3. 以成分脱离context单独使用时是否仍准确表达原意为判断标准：已经准确的，填false；只有单独使用确实存在指代不明或范围过宽，必须结合context才能确定原意时，才填true，并只补足最少必要信息。不得把context中有、但原claim没有表达的主体、所属关系、领域标签或修饰加入resolved_text。\n\n4. need_disambiguation为false时，resolved_text必须与source_text逐字相同；need_disambiguation为true时，resolved_text必须有实质具体化，不得与source_text相同，不得仅重复原词，也不得扩大、弱化或新增原claim没有的含义。\n\n5. 原claim中共享的成分在各输出成员中均应分别接受检查并写入各自的component_checks。\n\n6. 最终claim应依据component_checks中的消歧结论，以通顺、可独立理解的中文重新表达，并与各成分的判断保持一致，但不需要逐字照录或机械拼接全部resolved_text。允许根据语句通顺合并重复限定、调整语序或使用等义表达；当多个层级的检查指向同一处语义时，该具体含义在最终claim中表达一次即可，不得因逐层拼接而重复加入主体、所属或限定。若某成分标记为true，最终claim不得仍只表达该成分未消歧时的泛化含义；若标记为false，也不得擅自补入该成分原本没有的限定。\n\n【输入】\n\n- local_id：仅用于结果关联，不参与语义判断。\n- text：当前待处理的 claim。\n- context：原claim所在的完整原文 block，用于恢复语境。\n\n【输出】\n\n只输出一个 JSON 对象，不得输出 Markdown、解释性前后缀或额外字段：\n\n{\n\n"local_id": "输入中的 local_id",\n\n"input_claim":"输入claim原文",\n\n"split_rule":"拆分依据的拆分规则名,不拆分设置为空字符串",\n\n"member_check_records": [\n\n{\n\n"component_checks": [\n\n{\n\n"component_role": "该成分在claim中的语义角色或层级路径",\n\n"source_text": "该成分消歧前的原始文本",\n\n"need_disambiguation": false,\n\n"resolved_text": "该成分消歧后的文本；不需消歧时与source_text逐字相同"\n\n}\n\n],\n\n"claim": "基于全部resolved_text组织成的、进行消歧处理并确保语句通顺可独立使用的claim的中文表达"\n\n}\n\n]}\n\nmember_check_records 不包含输入的原claim本身。\n\nlocal_id 必须与输入完全相同。\n'
CLAIM_SPLIT_PROMPT_SHA256 = prompt_sha256(CLAIM_SPLIT_PROMPT)


# v12 保留为已执行的历史版本；以下 v13 限定每个语义槽一条记录并要求同层最小替换。
CLAIM_SPLIT_PROMPT_V12_VERSION = CLAIM_SPLIT_PROMPT_VERSION
CLAIM_SPLIT_PROMPT_V12 = CLAIM_SPLIT_PROMPT
CLAIM_SPLIT_PROMPT_V12_SHA256 = CLAIM_SPLIT_PROMPT_SHA256

CLAIM_SPLIT_PROMPT_VERSION = "claim-causal-split-v13"
CLAIM_SPLIT_PROMPT = '【任务】\n\n给定原claim及其所在原文 block，判断claim是否满足如下定义的【claim拆分】要求，如果不满足，将其拆成紧邻的下一层直接claim，仅拆分一层即可，不递归往下。\n\n【claim 定义】\n\nclaim 是知识图谱中的一个谓词关系实例，只有一个 predicate：\n\n- predicate：claim 的主关系或判断,既可以是动词，也可以是因果、条件、对照、权衡、时序、依赖或整体—部分等(不限于这些)关系；\n- arguments：填充主体、客体、原因、结果等关系角色的实体、字面量、事件或命题；\n- qualifiers：限定 claim 成立的条件、范围、时间、前件等。\n\n简单二元 claim 对应一个 RDF 三元组；具有多个关系角色或 qualifiers 的 claim 可使用\n\nn 元关系或 reification 表示。argument 可以是另一个 claim 的 reification 节点，用于表达\n\n高层关系。\n\n一条 claim 只有一个主 predicate 和一个主结论。\n\n【拆分规则】\n\n按优先级执行以下规则检查，任意一条满足，依据该规则拆分，不再继续检查后续规则：\n\n同因多果: 如原claim顶层表达因果关系，且结果中包含多个独立成分，则拆成多个claim，每个claim为一个包含单一结果成分的因果关系；\n\n普通因果: 如原claim顶层表达因果关系，且原因和结果均可形成一个claim，则将原因和结果分别拆成claim，注意需对拆出claim的subject等各个成分进行消歧，确保各个成分的含义与原claim中的含义相同。\n\n同主并列谓词: 如原claim顶层不含因果关系，但同一主语通过并列关系表达多个可分别独立成立和使用的谓词或属性，则按谓词或属性分别拆成claim；每条claim必须继承原claim中共享的主语、对象、条件、范围、时间、数量及情态等限定，不得扩大、弱化或新增原意。\n\n【消歧规则】\n\n必须对每个输出claim逐层检查其predicate、arguments和qualifiers的直接成分及间接成分，判断各个成分拆出后脱离context单独使用时，其含义是否仍与原claim中的原意完全一致；如不一致，则结合text以及context进行消歧处理。\n\n1. 每个输出成员通过component_checks逐项记录其语义槽，每个语义槽只记录一次。通常只记录顶层predicate、各arguments和qualifiers；一个argument或qualifier本身是完整短语的，整体作为一条记录，不再拆分或同时列出父级与子级，也不单独列出助词、标点或其他虚词。若父短语中只有某个下级词需要消歧，则记录该下级词，不再同时保留父短语记录。\n\n2. 每个component_checks元素包含：\n\n- component_role：该语义槽在claim中的角色或路径，例如“原因”“结果.主体”“结果.方式”“结果.对象”；一个语义槽只标明本条记录对应的角色，不再为其内部词语重复建立层级记录；\n- source_text：该语义槽在消歧前的原始文本，必须原样取自原claim或由原claim直接拆得的对应成分，不得先行改写；\n- need_disambiguation：该成分是否需要消歧，必须是JSON布尔值true或false，不得使用字符串；\n- resolved_text：与source_text处于同一语义层级、可直接替换source_text的最小中文表达；不得带上source_text之外的外层成分，也不得把整个父短语重新写入。\n\n3. 以成分脱离context单独使用时是否仍准确表达原意为判断标准：已经准确的，填false；只有单独使用确实存在指代不明或范围过宽，必须结合context才能确定原意时，才填true，并只补足最少必要信息。不得把context中有、但原claim没有表达的主体、所属关系、领域标签或修饰加入resolved_text。\n\n4. need_disambiguation为false时，resolved_text必须与source_text逐字相同；need_disambiguation为true时，resolved_text必须有实质具体化，不得与source_text相同，不得仅重复原词，也不得扩大、弱化或新增原claim没有的含义。\n\n5. 原claim中共享的成分在各输出成员中均应分别接受检查并写入各自的component_checks。\n\n6. 最终claim应依据component_checks中的消歧结论，以通顺、可独立理解的中文重新表达，并与各成分的判断保持一致，但不需要逐字照录或机械拼接全部resolved_text。允许根据语句通顺合并重复限定、调整语序或使用等义表达；当多个层级的检查指向同一处语义时，该具体含义在最终claim中表达一次即可，不得因逐层拼接而重复加入主体、所属或限定。若某成分标记为true，最终claim不得仍只表达该成分未消歧时的泛化含义；若标记为false，也不得擅自补入该成分原本没有的限定。\n\n【输入】\n\n- local_id：仅用于结果关联，不参与语义判断。\n- text：当前待处理的 claim。\n- context：原claim所在的完整原文 block，用于恢复语境。\n\n【输出】\n\n只输出一个 JSON 对象，不得输出 Markdown、解释性前后缀或额外字段：\n\n{\n\n"local_id": "输入中的 local_id",\n\n"input_claim":"输入claim原文",\n\n"split_rule":"拆分依据的拆分规则名,不拆分设置为空字符串",\n\n"member_check_records": [\n\n{\n\n"component_checks": [\n\n{\n\n"component_role": "该语义槽在claim中的角色或路径",\n\n"source_text": "该语义槽消歧前的原始文本",\n\n"need_disambiguation": false,\n\n"resolved_text": "与source_text同层且可直接替换它的最小文本；不需消歧时与source_text逐字相同"\n\n}\n\n],\n\n"claim": "基于全部resolved_text组织成的、进行消歧处理并确保语句通顺可独立使用的claim的中文表达"\n\n}\n\n]}\n\nmember_check_records 不包含输入的原claim本身。\n\nlocal_id 必须与输入完全相同。\n'
CLAIM_SPLIT_PROMPT_SHA256 = prompt_sha256(CLAIM_SPLIT_PROMPT)


# v13 保留为已执行的历史版本；以下 v14 只提供原 claim，不提供 context。
CLAIM_SPLIT_PROMPT_V13_VERSION = CLAIM_SPLIT_PROMPT_VERSION
CLAIM_SPLIT_PROMPT_V13 = CLAIM_SPLIT_PROMPT
CLAIM_SPLIT_PROMPT_V13_SHA256 = CLAIM_SPLIT_PROMPT_SHA256

CLAIM_SPLIT_PROMPT_VERSION = "claim-causal-split-v14"
CLAIM_SPLIT_PROMPT = '【任务】\n\n给定原claim，判断claim是否满足如下定义的【claim拆分】要求，如果不满足，将其拆成紧邻的下一层直接claim，仅拆分一层即可，不递归往下。\n\n【claim 定义】\n\nclaim 是知识图谱中的一个谓词关系实例，只有一个 predicate：\n\n- predicate：claim 的主关系或判断,既可以是动词，也可以是因果、条件、对照、权衡、时序、依赖或整体—部分等(不限于这些)关系；\n- arguments：填充主体、客体、原因、结果等关系角色的实体、字面量、事件或命题；\n- qualifiers：限定 claim 成立的条件、范围、时间、前件等。\n\n简单二元 claim 对应一个 RDF 三元组；具有多个关系角色或 qualifiers 的 claim 可使用\n\nn 元关系或 reification 表示。argument 可以是另一个 claim 的 reification 节点，用于表达\n\n高层关系。\n\n一条 claim 只有一个主 predicate 和一个主结论。\n\n【拆分规则】\n\n按优先级执行以下规则检查，任意一条满足，依据该规则拆分，不再继续检查后续规则：\n\n同因多果: 如原claim顶层表达因果关系，且结果中包含多个独立成分，则拆成多个claim，每个claim为一个包含单一结果成分的因果关系；\n\n普通因果: 如原claim顶层表达因果关系，且原因和结果均可形成一个claim，则将原因和结果分别拆成claim，注意需对拆出claim的subject等各个成分进行消歧，确保各个成分的含义与原claim中的含义相同。\n\n同主并列谓词: 如原claim顶层不含因果关系，但同一主语通过并列关系表达多个可分别独立成立和使用的谓词或属性，则按谓词或属性分别拆成claim；每条claim必须继承原claim中共享的主语、对象、条件、范围、时间、数量及情态等限定，不得扩大、弱化或新增原意。\n\n【消歧规则】\n\n必须对每个输出claim逐层检查其predicate、arguments和qualifiers的直接成分及间接成分，判断各个成分脱离原claim单独使用时，其含义是否仍与原claim中的原意完全一致；如不一致，仅依据text本身及其内部指代、承接、条件或并列关系进行消歧处理，不得使用外部原文或其他信息。\n\n1. 每个输出成员通过component_checks逐项记录其语义槽，每个语义槽只记录一次。通常只记录顶层predicate、各arguments和qualifiers；一个argument或qualifier本身是完整短语的，整体作为一条记录，不再拆分或同时列出父级与子级，也不单独列出助词、标点或其他虚词。若父短语中只有某个下级词需要消歧，则记录该下级词，不再同时保留父短语记录。\n\n2. 每个component_checks元素包含：\n\n- component_role：该语义槽在claim中的角色或路径，例如“原因”“结果.主体”“结果.方式”“结果.对象”；一个语义槽只标明本条记录对应的角色，不再为其内部词语重复建立层级记录；\n- source_text：该语义槽在消歧前的原始文本，必须原样取自原claim或由原claim直接拆得的对应成分，不得先行改写；\n- need_disambiguation：该成分是否需要消歧，必须是JSON布尔值true或false，不得使用字符串；\n- resolved_text：与source_text处于同一语义层级、可直接替换source_text的最小中文表达；不得带上source_text之外的外层成分，也不得把整个父短语重新写入。\n\n3. 以成分脱离原claim单独使用时是否仍准确表达原意为判断标准：已经准确的，填false；只有单独使用确实存在指代不明或范围过宽，且仅凭text中的指代、承接、条件或并列关系就能确定原意时，才填true，并只补足最少必要信息。不得把text中没有表达的主体、所属关系、领域标签或修饰加入resolved_text；仅凭text无法确定更具体含义时，不得猜测，应保持source_text并将need_disambiguation填为false。\n\n4. need_disambiguation为false时，resolved_text必须与source_text逐字相同；need_disambiguation为true时，resolved_text必须有实质具体化，不得与source_text相同，不得仅重复原词，也不得扩大、弱化或新增原claim没有的含义。\n\n5. 原claim中共享的成分在各输出成员中均应分别接受检查并写入各自的component_checks。\n\n6. 最终claim应依据component_checks中的消歧结论，以通顺、可独立理解的中文重新表达，并与各成分的判断保持一致，但不需要逐字照录或机械拼接全部resolved_text。允许根据语句通顺合并重复限定、调整语序或使用等义表达；当多个层级的检查指向同一处语义时，该具体含义在最终claim中表达一次即可，不得因逐层拼接而重复加入主体、所属或限定。若某成分标记为true，最终claim不得仍只表达该成分未消歧时的泛化含义；若标记为false，也不得擅自补入该成分原本没有的限定。\n\n【输入】\n\n- local_id：仅用于结果关联，不参与语义判断。\n- text：当前待处理的 claim。\n\n【输出】\n\n只输出一个 JSON 对象，不得输出 Markdown、解释性前后缀或额外字段：\n\n{\n\n"local_id": "输入中的 local_id",\n\n"input_claim":"输入claim原文",\n\n"split_rule":"拆分依据的拆分规则名,不拆分设置为空字符串",\n\n"member_check_records": [\n\n{\n\n"component_checks": [\n\n{\n\n"component_role": "该语义槽在claim中的角色或路径",\n\n"source_text": "该语义槽消歧前的原始文本",\n\n"need_disambiguation": false,\n\n"resolved_text": "与source_text同层且可直接替换它的最小文本；不需消歧时与source_text逐字相同"\n\n}\n\n],\n\n"claim": "基于全部resolved_text组织成的、进行消歧处理并确保语句通顺可独立使用的claim的中文表达"\n\n}\n\n]}\n\nmember_check_records 不包含输入的原claim本身。\n\nlocal_id 必须与输入完全相同。\n'
CLAIM_SPLIT_PROMPT_SHA256 = prompt_sha256(CLAIM_SPLIT_PROMPT)


# v14 保留为已执行的历史版本；以下 v15 按用户提供文本冻结。
CLAIM_SPLIT_PROMPT_V14_VERSION = CLAIM_SPLIT_PROMPT_VERSION
CLAIM_SPLIT_PROMPT_V14 = CLAIM_SPLIT_PROMPT
CLAIM_SPLIT_PROMPT_V14_SHA256 = CLAIM_SPLIT_PROMPT_SHA256

CLAIM_SPLIT_PROMPT_VERSION = "claim-causal-split-v15"
CLAIM_SPLIT_PROMPT = '【任务】\n\n给定原claim，判断claim是否满足如下定义的【claim拆分】要求，如果不满足，将其拆成紧邻的下一层直接claim，仅拆分一层即可，不递归往下。\n\n【claim 定义】\n\nclaim 是知识图谱中的一个谓词关系实例，只有一个 predicate：\n\n- predicate：claim 的主关系或判断,既可以是动词，也可以是因果、条件、对照、权衡、时序、依赖或整体—部分等(不限于这些)关系；\n- arguments：填充主体、客体、原因、结果等关系角色的实体、字面量、事件或命题；\n- qualifiers：限定 claim 成立的条件、范围、时间、前件等。\n\n简单二元 claim 对应一个 RDF 三元组；具有多个关系角色或 qualifiers 的 claim 可使用\n\nn 元关系或 reification 表示。argument 可以是另一个 claim 的 reification 节点，用于表达\n\n高层关系。\n\n一条 claim 只有一个主 predicate 和一个主结论，且必须有主体即Subject\n\n【拆分规则】\n\n按优先级执行以下规则检查，任意一条满足，依据该规则拆分，不再继续检查后续规则：\n\n同因多果: 如原claim顶层表达因果关系，且结果中包含多个独立成分，则拆成多个claim，每个claim为一个包含单一结果成分的因果关系；\n\n普通因果: 如原claim顶层表达因果关系，且原因、结果之一或全部可形成claim，则将原因和(或)结果分别拆成claim。\n\n同主并列谓词: 如原claim顶层不含因果关系，但同一主语通过并列关系表达多个可分别独立成立和使用的谓词或属性，则按谓词或属性分别拆成claim；\n\n【消歧规则】\n\n必须对每个输出claim逐层检查其predicate、arguments和qualifiers的直接成分及间接成分，判断各个成分脱离原claim单独使用时，其含义是否仍与原claim中的原意完全一致；如不一致，仅依据text本身及其内部指代、承接、条件或并列关系进行消歧处理，不得使用外部原文或其他信息。\n\n1. 每个输出成员通过component_checks逐项记录其语义槽，每个语义槽只记录一次。通常只记录顶层predicate、各arguments和qualifiers；一个argument或qualifier本身是完整短语的，整体作为一条记录，不再拆分或同时列出父级与子级，也不单独列出助词、标点或其他虚词。若父短语中只有某个下级词需要消歧，则记录该下级词，不再同时保留父短语记录。\n\n2. 每个component_checks元素包含：\n\n- component_role：该语义槽在claim中的角色或路径，例如“原因”“结果.主体”“结果.方式”“结果.对象”；一个语义槽只标明本条记录对应的角色，不再为其内部词语重复建立层级记录；\n- source_text：该语义槽在消歧前的原始文本，必须原样取自原claim或由原claim直接拆得的对应成分，不得先行改写；\n- need_disambiguation：该成分是否需要消歧，必须是JSON布尔值true或false，不得使用字符串；\n- resolved_text：与source_text处于同一语义层级、可直接替换source_text的最小中文表达；不得带上source_text之外的外层成分，也不得把整个父短语重新写入。\n\n3. 以成分脱离原claim单独使用时是否仍准确表达原意为判断标准：已经准确的，填false；只有单独使用确实存在指代不明或范围过宽，且仅凭text中的指代、承接、条件或并列关系就能确定原意时，才填true，并只补足最少必要信息。不得把text中没有表达的主体、所属关系、领域标签或修饰加入resolved_text；仅凭text无法确定更具体含义时，不得猜测，应保持source_text并将need_disambiguation填为false。\n\n4. need_disambiguation为false时，resolved_text必须与source_text逐字相同；need_disambiguation为true时，resolved_text必须有实质具体化，不得与source_text相同，不得仅重复原词，也不得扩大、弱化或新增原claim没有的含义。\n\n5. 原claim中共享的成分在各输出成员中均应分别接受检查并写入各自的component_checks。\n\n6. 最终claim应依据component_checks中的消歧结论，以通顺、可独立理解的中文重新表达，并与各成分的判断保持一致，但不需要逐字照录或机械拼接全部resolved_text。允许根据语句通顺合并重复限定、调整语序或使用等义表达；当多个层级的检查指向同一处语义时，该具体含义在最终claim中表达一次即可，不得因逐层拼接而重复加入主体、所属或限定。若某成分标记为true，最终claim不得仍只表达该成分未消歧时的泛化含义；若标记为false，也不得擅自补入该成分原本没有的限定。\n\n【输入】\n\n- local_id：仅用于结果关联，不参与语义判断。\n- text：当前待处理的 claim。\n\n【输出】\n\n只输出一个 JSON 对象，不得输出 Markdown、解释性前后缀或额外字段：\n\n{\n\n"local_id": "输入中的 local_id",\n\n"input_claim":"输入claim原文",\n\n"split_rule":"拆分依据的拆分规则名,不拆分设置为空字符串",\n\n"member_check_records": [\n\n{\n\n"component_checks": [\n\n{\n\n"component_role": "该语义槽在claim中的角色或路径",\n\n"source_text": "该语义槽消歧前的原始文本",\n\n"need_disambiguation": false,\n\n"resolved_text": "与source_text同层且可直接替换它的最小文本；不需消歧时与source_text逐字相同"\n\n}\n\n],\n\n"claim": "基于全部resolved_text组织成的、进行消歧处理并确保语句通顺可独立使用的claim的中文表达"\n\n}\n\n]}\n\nmember_check_records 不包含输入的原claim本身。\n\nlocal_id 必须与输入完全相同。\n'
CLAIM_SPLIT_PROMPT_SHA256 = prompt_sha256(CLAIM_SPLIT_PROMPT)


# v15 保留为已执行的历史版本；以下 v16 要求主语和主predicate必须分别记录。
CLAIM_SPLIT_PROMPT_V15_VERSION = CLAIM_SPLIT_PROMPT_VERSION
CLAIM_SPLIT_PROMPT_V15 = CLAIM_SPLIT_PROMPT
CLAIM_SPLIT_PROMPT_V15_SHA256 = CLAIM_SPLIT_PROMPT_SHA256

CLAIM_SPLIT_PROMPT_VERSION = "claim-causal-split-v16"
CLAIM_SPLIT_PROMPT = '【任务】\n\n给定原claim，判断claim是否满足如下定义的【claim拆分】要求，如果不满足，将其拆成紧邻的下一层直接claim，仅拆分一层即可，不递归往下。\n\n【claim 定义】\n\nclaim 是知识图谱中的一个谓词关系实例，只有一个 predicate：\n\n- predicate：claim 的主关系或判断,既可以是动词，也可以是因果、条件、对照、权衡、时序、依赖或整体—部分等(不限于这些)关系；\n- arguments：填充主体、客体、原因、结果等关系角色的实体、字面量、事件或命题；\n- qualifiers：限定 claim 成立的条件、范围、时间、前件等。\n\n简单二元 claim 对应一个 RDF 三元组；具有多个关系角色或 qualifiers 的 claim 可使用\n\nn 元关系或 reification 表示。argument 可以是另一个 claim 的 reification 节点，用于表达\n\n高层关系。\n\n一条 claim 只有一个主 predicate 和一个主结论，且必须有主体即Subject\n\n【拆分规则】\n\n按优先级执行以下规则检查，任意一条满足，依据该规则拆分，不再继续检查后续规则：\n\n同因多果: 如原claim顶层表达因果关系，且结果中包含多个独立成分，则拆成多个claim，每个claim为一个包含单一结果成分的因果关系；\n\n普通因果: 如原claim顶层表达因果关系，且原因、结果之一或全部可形成claim，则将原因和(或)结果分别拆成claim。\n\n同主并列谓词: 如原claim顶层不含因果关系，但同一主语通过并列关系表达多个可分别独立成立和使用的谓词或属性，则按谓词或属性分别拆成claim；\n\n【消歧规则】\n\n必须对每个输出claim逐层检查其predicate、arguments和qualifiers的直接成分及间接成分，判断各个成分脱离原claim单独使用时，其含义是否仍与原claim中的原意完全一致；如不一致，仅依据text本身及其内部指代、承接、条件或并列关系进行消歧处理，不得使用外部原文或其他信息。\n\n1. 每个输出成员通过component_checks逐项记录语义槽，每个语义槽只记录一次。主语和主predicate必须分别列出，角色写为“主语”“predicate”（嵌套时写“原因.主语”“原因.predicate”等），不得省略或并入“原因”“结果”等整体记录；主语必须是实体，不得用动词短语或宾语充当。其余arguments和qualifiers按完整语义槽整体记录，不再拆分子项或重复列出父子级，也不列助词、标点等虚词；只有某个下级词需要消歧时，仅记录该词。缺少主语或主predicate的成员不得输出。\n\n2. 每个component_checks元素包含：\n\n- component_role：该语义槽在claim中的角色或路径，例如“原因”“结果.主体”“结果.方式”“结果.对象”；一个语义槽只标明本条记录对应的角色，不再为其内部词语重复建立层级记录；\n- source_text：该语义槽在消歧前的原始文本，必须原样取自原claim或由原claim直接拆得的对应成分，不得先行改写；\n- need_disambiguation：该成分是否需要消歧，必须是JSON布尔值true或false，不得使用字符串；\n- resolved_text：与source_text处于同一语义层级、可直接替换source_text的最小中文表达；不得带上source_text之外的外层成分，也不得把整个父短语重新写入。\n\n3. 以成分脱离原claim单独使用时是否仍准确表达原意为判断标准：已经准确的，填false；只有单独使用确实存在指代不明或范围过宽，且仅凭text中的指代、承接、条件或并列关系就能确定原意时，才填true，并只补足最少必要信息。不得把text中没有表达的主体、所属关系、领域标签或修饰加入resolved_text；仅凭text无法确定更具体含义时，不得猜测，应保持source_text并将need_disambiguation填为false。\n\n4. need_disambiguation为false时，resolved_text必须与source_text逐字相同；need_disambiguation为true时，resolved_text必须有实质具体化，不得与source_text相同，不得仅重复原词，也不得扩大、弱化或新增原claim没有的含义。\n\n5. 原claim中共享的成分在各输出成员中均应分别接受检查并写入各自的component_checks。\n\n6. 最终claim应依据component_checks中的消歧结论，以通顺、可独立理解的中文重新表达，并与各成分的判断保持一致，但不需要逐字照录或机械拼接全部resolved_text。允许根据语句通顺合并重复限定、调整语序或使用等义表达；当多个层级的检查指向同一处语义时，该具体含义在最终claim中表达一次即可，不得因逐层拼接而重复加入主体、所属或限定。若某成分标记为true，最终claim不得仍只表达该成分未消歧时的泛化含义；若标记为false，也不得擅自补入该成分原本没有的限定。\n\n【输入】\n\n- local_id：仅用于结果关联，不参与语义判断。\n- text：当前待处理的 claim。\n\n【输出】\n\n只输出一个 JSON 对象，不得输出 Markdown、解释性前后缀或额外字段：\n\n{\n\n"local_id": "输入中的 local_id",\n\n"input_claim":"输入claim原文",\n\n"split_rule":"拆分依据的拆分规则名,不拆分设置为空字符串",\n\n"member_check_records": [\n\n{\n\n"component_checks": [\n\n{\n\n"component_role": "该语义槽在claim中的角色或路径",\n\n"source_text": "该语义槽消歧前的原始文本",\n\n"need_disambiguation": false,\n\n"resolved_text": "与source_text同层且可直接替换它的最小文本；不需消歧时与source_text逐字相同"\n\n}\n\n],\n\n"claim": "基于全部resolved_text组织成的、进行消歧处理并确保语句通顺可独立使用的claim的中文表达"\n\n}\n\n]}\n\nmember_check_records 不包含输入的原claim本身。\n\nlocal_id 必须与输入完全相同。\n'
CLAIM_SPLIT_PROMPT_SHA256 = prompt_sha256(CLAIM_SPLIT_PROMPT)


# v16 保留为已执行的历史版本；以下 v17 支持缺失成分的空白 source_text 与补全判断。
CLAIM_SPLIT_PROMPT_V16_VERSION = CLAIM_SPLIT_PROMPT_VERSION
CLAIM_SPLIT_PROMPT_V16 = CLAIM_SPLIT_PROMPT
CLAIM_SPLIT_PROMPT_V16_SHA256 = CLAIM_SPLIT_PROMPT_SHA256

CLAIM_SPLIT_PROMPT_VERSION = "claim-causal-split-v17"
CLAIM_SPLIT_PROMPT = '【任务】\n\n给定原claim，判断claim是否满足如下定义的【claim拆分】要求，如果不满足，将其拆成紧邻的下一层直接claim，仅拆分一层即可，不递归往下。\n\n【claim 定义】\n\nclaim 是知识图谱中的一个谓词关系实例，只有一个 predicate：\n\n- predicate：claim 的主关系或判断,既可以是动词，也可以是因果、条件、对照、权衡、时序、依赖或整体—部分等(不限于这些)关系；\n- arguments：填充主体、客体、原因、结果等关系角色的实体、字面量、事件或命题；\n- qualifiers：限定 claim 成立的条件、范围、时间、前件等。\n\n简单二元 claim 对应一个 RDF 三元组；具有多个关系角色或 qualifiers 的 claim 可使用\n\nn 元关系或 reification 表示。argument 可以是另一个 claim 的 reification 节点，用于表达\n\n高层关系。\n\n一条 claim 只有一个主 predicate 和一个主结论，且必须有主体即Subject\n\n【拆分规则】\n\n按优先级执行以下规则检查，任意一条满足，依据该规则拆分，不再继续检查后续规则：\n\n同因多果: 如原claim顶层表达因果关系，且结果中包含多个独立成分，则拆成多个claim，每个claim为一个包含单一结果成分的因果关系；\n\n普通因果: 如原claim顶层表达因果关系，且原因、结果之一或全部可形成claim，则将原因和(或)结果分别拆成claim。\n\n同主并列谓词: 如原claim顶层不含因果关系，但同一主语通过并列关系表达多个可分别独立成立和使用的谓词或属性，则按谓词或属性分别拆成claim；\n\n【消歧规则】\n\n必须对每个输出claim逐层检查其predicate、arguments和qualifiers的直接成分及间接成分，判断各个成分是否存在以及脱离原claim单独使用时，其含义是否仍与原claim中的原意完全一致；如不一致，仅依据text本身及其内部指代、承接、条件或并列关系进行消歧处理，不得使用外部原文或其他信息。\n\n1. 每个输出成员通过component_checks逐项记录其语义槽，每个语义槽只记录一次。通常只记录顶层predicate、各arguments和qualifiers；一个argument或qualifier本身是完整短语的，整体作为一条记录，不再拆分或同时列出父级与子级，也不单独列出助词、标点或其他虚词。若父短语中只有某个下级词需要消歧，则记录该下级词，不再同时保留父短语记录。\n\n2. 每个component_checks元素包含：\n\n- component_role：该语义槽在claim中的角色或路径，例如“原因”“结果.主体”“结果.方式”“结果.对象”；一个语义槽只标明本条记录对应的角色，不再为其内部词语重复建立层级记录；\n- source_text：该语义槽在消歧前的原始文本，必须原样取自原claim或由原claim直接拆得的对应成分，不得先行改写；如果不存在，填空白字符；\n- need_disambiguation：该成分是否需要补充或消歧，必须是JSON布尔值true或false，不得使用字符串；\n- resolved_text：与source_text处于同一语义层级、可直接替换source_text的最小中文表达；不得带上source_text之外的外层成分，也不得把整个父短语重新写入。\n\n3. 以成分脱离原claim单独使用时是否仍准确表达原意为判断标准：已经准确的，填false；只有单独使用确实存在指代不明或范围过宽，且仅凭text中的指代、承接、条件或并列关系就能确定原意时，才填true，并只补足最少必要信息。不得把text中没有表达的主体、所属关系、领域标签或修饰加入resolved_text；仅凭text无法确定更具体含义时，不得猜测，应保持source_text并将need_disambiguation填为false。\n\n4. need_disambiguation为false时，resolved_text必须与source_text逐字相同；need_disambiguation为true时，resolved_text必须有实质具体化，不得与source_text相同，不得仅重复原词，也不得扩大、弱化或新增原claim没有的含义。\n\n5. 原claim中共享的成分在各输出成员中均应分别接受检查并写入各自的component_checks。\n\n6. 最终claim应依据component_checks中的消歧结论，以通顺、可独立理解的中文重新表达，并与各成分的判断保持一致，但不需要逐字照录或机械拼接全部resolved_text。允许根据语句通顺合并重复限定、调整语序或使用等义表达；当多个层级的检查指向同一处语义时，该具体含义在最终claim中表达一次即可，不得因逐层拼接而重复加入主体、所属或限定。若某成分标记为true，最终claim不得仍只表达该成分未消歧时的泛化含义；若标记为false，也不得擅自补入该成分原本没有的限定。\n\n【输入】\n\n- local_id：仅用于结果关联，不参与语义判断。\n- text：当前待处理的 claim。\n\n【输出】\n\n只输出一个 JSON 对象，不得输出 Markdown、解释性前后缀或额外字段：\n\n{\n\n"local_id": "输入中的 local_id",\n\n"input_claim":"输入claim原文",\n\n"split_rule":"拆分依据的拆分规则名,不拆分设置为空字符串",\n\n"member_check_records": [\n\n{\n\n"component_checks": [\n\n{\n\n"component_role": "该语义槽在claim中的角色或路径",\n\n"source_text": "该语义槽消歧前的原始文本",\n\n"need_disambiguation": false,\n\n"resolved_text": "与source_text同层且可直接替换它的最小文本；不需消歧时与source_text逐字相同"\n\n}\n\n],\n\n"claim": "基于全部resolved_text组织成的、进行消歧处理并确保语句通顺可独立使用的claim的中文表达"\n\n}\n\n]}\n\nmember_check_records 不包含输入的原claim本身。\n\nlocal_id 必须与输入完全相同。\n'
CLAIM_SPLIT_PROMPT_SHA256 = prompt_sha256(CLAIM_SPLIT_PROMPT)


# v17 保留为已执行的历史版本；以下 v18 新增措施目的规则。
CLAIM_SPLIT_PROMPT_V17_VERSION = CLAIM_SPLIT_PROMPT_VERSION
CLAIM_SPLIT_PROMPT_V17 = CLAIM_SPLIT_PROMPT
CLAIM_SPLIT_PROMPT_V17_SHA256 = CLAIM_SPLIT_PROMPT_SHA256

CLAIM_SPLIT_PROMPT_VERSION = "claim-causal-split-v18"
CLAIM_SPLIT_PROMPT = '【任务】\n\n给定原claim，判断claim是否满足如下定义的【claim拆分】要求，如果不满足，将其拆成紧邻的下一层直接claim，仅拆分一层即可，不递归往下。\n\n【claim 定义】\n\nclaim 是知识图谱中的一个谓词关系实例，只有一个 predicate：\n\n- predicate：claim 的主关系或判断,既可以是动词，也可以是因果、条件、对照、权衡、时序、依赖或整体—部分等(不限于这些)关系；\n- arguments：填充主体、客体、原因、结果等关系角色的实体、字面量、事件或命题；\n- qualifiers：限定 claim 成立的条件、范围、时间、前件等。\n\n简单二元 claim 对应一个 RDF 三元组；具有多个关系角色或 qualifiers 的 claim 可使用\n\nn 元关系或 reification 表示。argument 可以是另一个 claim 的 reification 节点，用于表达\n\n高层关系。\n\n一条 claim 只有一个主 predicate 和一个主结论，且必须有主体即Subject\n\n【拆分规则】\n\n按优先级执行以下规则检查，任意一条满足，依据该规则拆分，不再继续检查后续规则：\n\n同因多果: 如原claim顶层表达因果关系，且结果中包含多个独立成分，则拆成多个claim，每个claim为一个包含单一结果成分的因果关系；\n\n普通因果: 如原claim顶层表达因果关系，且原因、结果之一或全部可形成claim，则将原因和(或)结果分别拆成claim。\n\n同主并列谓词: 如原claim顶层同一主语通过并列关系表达多个可分别独立成立和使用的谓词或属性，则按谓词或属性分别拆成claim；\n\n措施目的: 如原claim顶层表达措施-目的关系，且措施、目的之一或全部可形成claim，则将措施和(或)目的分别拆成claim；\n\n【消歧规则】\n\n必须对每个输出claim逐层检查其predicate、arguments和qualifiers的直接成分及间接成分，判断各个成分是否存在以及脱离原claim单独使用时，其含义是否仍与原claim中的原意完全一致；如不一致，仅依据text本身及其内部指代、承接、条件或并列关系进行消歧处理，不得使用外部原文或其他信息。\n\n1. 每个输出成员通过component_checks逐项记录其语义槽，每个语义槽只记录一次。通常只记录顶层predicate、各arguments和qualifiers；一个argument或qualifier本身是完整短语的，整体作为一条记录，不再拆分或同时列出父级与子级，也不单独列出助词、标点或其他虚词。若父短语中只有某个下级词需要消歧，则记录该下级词，不再同时保留父短语记录。\n\n2. 每个component_checks元素包含：\n\n- component_role：该语义槽在claim中的角色或路径，例如“原因”“结果.主体”“结果.方式”“结果.对象”；一个语义槽只标明本条记录对应的角色，不再为其内部词语重复建立层级记录；\n- source_text：该语义槽在消歧前的原始文本，必须原样取自原claim或由原claim直接拆得的对应成分，不得先行改写；如果不存在，填空白字符；\n- need_disambiguation：该成分是否需要补充或消歧，必须是JSON布尔值true或false，不得使用字符串；\n- resolved_text：与source_text处于同一语义层级、可直接替换source_text的最小中文表达；不得带上source_text之外的外层成分，也不得把整个父短语重新写入。\n\n3. 以成分脱离原claim单独使用时是否仍准确表达原意为判断标准：已经准确的，填false；只有单独使用确实存在指代不明或范围过宽，且仅凭text中的指代、承接、条件或并列关系就能确定原意时，才填true，并只补足最少必要信息。不得把text中没有表达的主体、所属关系、领域标签或修饰加入resolved_text；仅凭text无法确定更具体含义时，不得猜测，应保持source_text并将need_disambiguation填为false。\n\n4. need_disambiguation为false时，resolved_text必须与source_text逐字相同；need_disambiguation为true时，resolved_text必须有实质具体化，不得与source_text相同，不得仅重复原词，也不得扩大、弱化或新增原claim没有的含义。\n\n5. 原claim中共享的成分在各输出成员中均应分别接受检查并写入各自的component_checks。\n\n6. 最终claim应依据component_checks中的消歧结论，以通顺、可独立理解的中文重新表达，并与各成分的判断保持一致，但不需要逐字照录或机械拼接全部resolved_text。允许根据语句通顺合并重复限定、调整语序或使用等义表达；当多个层级的检查指向同一处语义时，该具体含义在最终claim中表达一次即可，不得因逐层拼接而重复加入主体、所属或限定。若某成分标记为true，最终claim不得仍只表达该成分未消歧时的泛化含义；若标记为false，也不得擅自补入该成分原本没有的限定。\n\n【输入】\n\n- local_id：仅用于结果关联，不参与语义判断。\n- text：当前待处理的 claim。\n\n【输出】\n\n只输出一个 JSON 对象，不得输出 Markdown、解释性前后缀或额外字段：\n\n{\n\n"local_id": "输入中的 local_id",\n\n"input_claim":"输入claim原文",\n\n"split_rule":"拆分依据的拆分规则名,不拆分设置为空字符串",\n\n"member_check_records": [\n\n{\n\n"component_checks": [\n\n{\n\n"component_role": "该语义槽在claim中的角色或路径",\n\n"source_text": "该语义槽消歧前的原始文本",\n\n"need_disambiguation": false,\n\n"resolved_text": "与source_text同层且可直接替换它的最小文本；不需消歧时与source_text逐字相同"\n\n}\n\n],\n\n"claim": "基于全部resolved_text组织成的、进行消歧处理并确保语句通顺可独立使用的claim的中文表达"\n\n}\n\n]}\n\nmember_check_records 不包含输入的原claim本身。\n\nlocal_id 必须与输入完全相同。\n'
CLAIM_SPLIT_PROMPT_SHA256 = prompt_sha256(CLAIM_SPLIT_PROMPT)


# v18 保留为已执行的历史版本；以下 v19 完善缺失成分和省略主体的补全规则。
CLAIM_SPLIT_PROMPT_V18_VERSION = CLAIM_SPLIT_PROMPT_VERSION
CLAIM_SPLIT_PROMPT_V18 = CLAIM_SPLIT_PROMPT
CLAIM_SPLIT_PROMPT_V18_SHA256 = CLAIM_SPLIT_PROMPT_SHA256

CLAIM_SPLIT_PROMPT_VERSION = "claim-causal-split-v19"
CLAIM_SPLIT_PROMPT = '【任务】\n\n给定原claim，判断claim是否满足如下定义的【claim拆分】要求，如果不满足，将其拆成紧邻的下一层直接claim，仅拆分一层即可，不递归往下。\n\n【claim 定义】\n\nclaim 是知识图谱中的一个谓词关系实例，只有一个 predicate：\n\n- predicate：claim 的主关系或判断,既可以是动词，也可以是因果、条件、对照、权衡、时序、依赖或整体—部分等(不限于这些)关系；\n- arguments：填充主体、客体、原因、结果等关系角色的实体、字面量、事件或命题；\n- qualifiers：限定 claim 成立的条件、范围、时间、前件等。\n\n简单二元 claim 对应一个 RDF 三元组；具有多个关系角色或 qualifiers 的 claim 可使用\n\nn 元关系或 reification 表示。argument 可以是另一个 claim 的 reification 节点，用于表达\n\n高层关系。\n\n一条 claim 只有一个主 predicate 和一个主结论，且必须有主体即Subject\n\n【拆分规则】\n\n按优先级执行以下规则检查，任意一条满足，依据该规则拆分，不再继续检查后续规则：\n\n同因多果: 如原claim顶层表达因果关系，且结果中包含多个独立成分，则拆成多个claim，每个claim为一个包含单一结果成分的因果关系；\n\n普通因果: 如原claim顶层表达因果关系，且原因、结果之一或全部可形成claim，则将原因和(或)结果分别拆成claim。\n\n同主并列谓词: 如原claim顶层同一主语通过并列关系表达多个可分别独立成立和使用的谓词或属性，则按谓词或属性分别拆成claim；\n\n措施目的: 如原claim顶层表达措施-目的关系，且措施、目的之一或全部可形成claim，则将措施和(或)目的分别拆成claim；\n\n【消歧规则】\n\n必须对每个输出claim逐层检查其predicate、arguments和qualifiers的直接成分及间接成分，判断各个成分是否存在以及脱离原claim单独使用时，其含义是否仍与原claim中的原意完全一致；如不一致，仅依据text本身及其内部指代、承接、条件或并列关系进行消歧处理，不得使用外部原文或其他信息。\n\n1. 每个输出成员通过component_checks逐项记录其语义槽，每个语义槽只记录一次。通常只记录顶层predicate、各arguments和qualifiers；一个argument或qualifier本身是完整短语的，整体作为一条记录，不再拆分或同时列出父级与子级，也不单独列出助词、标点或其他虚词。若父短语中只有某个下级词需要消歧，则记录该下级词，不再同时保留父短语记录。\n\n2. 每个component_checks元素包含：\n\n- component_role：该语义槽在claim中的角色或路径，例如“原因”“结果.主体”“结果.方式”“结果.对象”；一个语义槽只标明本条记录对应的角色，不再为其内部词语重复建立层级记录；\n- source_text：该语义槽在消歧前的原始文本，必须原样取自原claim或由原claim直接拆得的对应成分，不得先行改写；如果不存在，填空白字符；\n- need_disambiguation：该成分是否需要补充或消歧，必须是JSON布尔值true或false，不得使用字符串；\n- resolved_text：与source_text处于同一语义层级、可直接替换source_text的最小中文表达；不得带上source_text之外的外层成分，也不得把整个父短语重新写入。\n\n3. 以成分脱离原claim单独使用时是否仍准确表达原意为判断标准：已经准确的，填false；只有成分缺失，或单独使用确实存在指代不明或范围过宽，且仅凭text中的指代、承接、条件或并列关系能够唯一确定原意时，才填true，并补足最少必要信息；原claim省略但text能够唯一确定的主体必须补全。不得把text未表达且无法由text唯一确定的主体、所属关系、领域标签或修饰加入resolved_text；仅凭text无法确定更具体含义时，不得猜测，应保持source_text并将need_disambiguation填为false，缺少必要主体的成员不得输出。\n\n4. need_disambiguation为false时，resolved_text必须与source_text逐字相同；need_disambiguation为true时，resolved_text必须有实质具体化，不得与source_text相同，不得仅重复原词，也不得扩大、弱化或新增原claim没有的含义。\n\n5. 原claim中共享的成分在各输出成员中均应分别接受检查并写入各自的component_checks。\n\n6. 最终claim应依据component_checks中的消歧结论，以通顺、可独立理解的中文重新表达，并与各成分的判断保持一致，但不需要逐字照录或机械拼接全部resolved_text。允许根据语句通顺合并重复限定、调整语序或使用等义表达；当多个层级的检查指向同一处语义时，该具体含义在最终claim中表达一次即可，不得因逐层拼接而重复加入主体、所属或限定。若某成分标记为true，最终claim不得仍只表达该成分未消歧时的泛化含义；若标记为false，也不得擅自补入该成分原本没有的限定。\n\n【输入】\n\n- local_id：仅用于结果关联，不参与语义判断。\n- text：当前待处理的 claim。\n\n【输出】\n\n只输出一个 JSON 对象，不得输出 Markdown、解释性前后缀或额外字段：\n\n{\n\n"local_id": "输入中的 local_id",\n\n"input_claim":"输入claim原文",\n\n"split_rule":"拆分依据的拆分规则名,不拆分设置为空字符串",\n\n"member_check_records": [\n\n{\n\n"component_checks": [\n\n{\n\n"component_role": "该语义槽在claim中的角色或路径",\n\n"source_text": "该语义槽消歧前的原始文本",\n\n"need_disambiguation": false,\n\n"resolved_text": "与source_text同层且可直接替换它的最小文本；不需消歧时与source_text逐字相同"\n\n}\n\n],\n\n"claim": "基于全部resolved_text组织成的、进行消歧处理并确保语句通顺可独立使用的claim的中文表达"\n\n}\n\n]}\n\nmember_check_records 不包含输入的原claim本身。\n\nlocal_id 必须与输入完全相同。\n'
CLAIM_SPLIT_PROMPT_SHA256 = prompt_sha256(CLAIM_SPLIT_PROMPT)


# v19 保留为已执行的历史版本；以下 v20 仅删除 claim 定义中的主体附加句。
CLAIM_SPLIT_PROMPT_V19_VERSION = CLAIM_SPLIT_PROMPT_VERSION
CLAIM_SPLIT_PROMPT_V19 = CLAIM_SPLIT_PROMPT
CLAIM_SPLIT_PROMPT_V19_SHA256 = CLAIM_SPLIT_PROMPT_SHA256

CLAIM_SPLIT_PROMPT_VERSION = "claim-causal-split-v20"
CLAIM_SPLIT_PROMPT = '【任务】\n\n给定原claim，判断claim是否满足如下定义的【claim拆分】要求，如果不满足，将其拆成紧邻的下一层直接claim，仅拆分一层即可，不递归往下。\n\n【claim 定义】\n\nclaim 是知识图谱中的一个谓词关系实例，只有一个 predicate：\n\n- predicate：claim 的主关系或判断,既可以是动词，也可以是因果、条件、对照、权衡、时序、依赖或整体—部分等(不限于这些)关系；\n- arguments：填充主体、客体、原因、结果等关系角色的实体、字面量、事件或命题；\n- qualifiers：限定 claim 成立的条件、范围、时间、前件等。\n\n简单二元 claim 对应一个 RDF 三元组；具有多个关系角色或 qualifiers 的 claim 可使用\n\nn 元关系或 reification 表示。argument 可以是另一个 claim 的 reification 节点，用于表达\n\n高层关系。\n\n一条 claim 只有一个主 predicate 和一个主结论\n\n【拆分规则】\n\n按优先级执行以下规则检查，任意一条满足，依据该规则拆分，不再继续检查后续规则：\n\n同因多果: 如原claim顶层表达因果关系，且结果中包含多个独立成分，则拆成多个claim，每个claim为一个包含单一结果成分的因果关系；\n\n普通因果: 如原claim顶层表达因果关系，且原因、结果之一或全部可形成claim，则将原因和(或)结果分别拆成claim。\n\n同主并列谓词: 如原claim顶层同一主语通过并列关系表达多个可分别独立成立和使用的谓词或属性，则按谓词或属性分别拆成claim；\n\n措施目的: 如原claim顶层表达措施-目的关系，且措施、目的之一或全部可形成claim，则将措施和(或)目的分别拆成claim；\n\n【消歧规则】\n\n必须对每个输出claim逐层检查其predicate、arguments和qualifiers的直接成分及间接成分，判断各个成分是否存在以及脱离原claim单独使用时，其含义是否仍与原claim中的原意完全一致；如不一致，仅依据text本身及其内部指代、承接、条件或并列关系进行消歧处理，不得使用外部原文或其他信息。\n\n1. 每个输出成员通过component_checks逐项记录其语义槽，每个语义槽只记录一次。通常只记录顶层predicate、各arguments和qualifiers；一个argument或qualifier本身是完整短语的，整体作为一条记录，不再拆分或同时列出父级与子级，也不单独列出助词、标点或其他虚词。若父短语中只有某个下级词需要消歧，则记录该下级词，不再同时保留父短语记录。\n\n2. 每个component_checks元素包含：\n\n- component_role：该语义槽在claim中的角色或路径，例如“原因”“结果.主体”“结果.方式”“结果.对象”；一个语义槽只标明本条记录对应的角色，不再为其内部词语重复建立层级记录；\n- source_text：该语义槽在消歧前的原始文本，必须原样取自原claim或由原claim直接拆得的对应成分，不得先行改写；如果不存在，填空白字符；\n- need_disambiguation：该成分是否需要补充或消歧，必须是JSON布尔值true或false，不得使用字符串；\n- resolved_text：与source_text处于同一语义层级、可直接替换source_text的最小中文表达；不得带上source_text之外的外层成分，也不得把整个父短语重新写入。\n\n3. 以成分脱离原claim单独使用时是否仍准确表达原意为判断标准：已经准确的，填false；只有成分缺失，或单独使用确实存在指代不明或范围过宽，且仅凭text中的指代、承接、条件或并列关系能够唯一确定原意时，才填true，并补足最少必要信息；原claim省略但text能够唯一确定的主体必须补全。不得把text未表达且无法由text唯一确定的主体、所属关系、领域标签或修饰加入resolved_text；仅凭text无法确定更具体含义时，不得猜测，应保持source_text并将need_disambiguation填为false，缺少必要主体的成员不得输出。\n\n4. need_disambiguation为false时，resolved_text必须与source_text逐字相同；need_disambiguation为true时，resolved_text必须有实质具体化，不得与source_text相同，不得仅重复原词，也不得扩大、弱化或新增原claim没有的含义。\n\n5. 原claim中共享的成分在各输出成员中均应分别接受检查并写入各自的component_checks。\n\n6. 最终claim应依据component_checks中的消歧结论，以通顺、可独立理解的中文重新表达，并与各成分的判断保持一致，但不需要逐字照录或机械拼接全部resolved_text。允许根据语句通顺合并重复限定、调整语序或使用等义表达；当多个层级的检查指向同一处语义时，该具体含义在最终claim中表达一次即可，不得因逐层拼接而重复加入主体、所属或限定。若某成分标记为true，最终claim不得仍只表达该成分未消歧时的泛化含义；若标记为false，也不得擅自补入该成分原本没有的限定。\n\n【输入】\n\n- local_id：仅用于结果关联，不参与语义判断。\n- text：当前待处理的 claim。\n\n【输出】\n\n只输出一个 JSON 对象，不得输出 Markdown、解释性前后缀或额外字段：\n\n{\n\n"local_id": "输入中的 local_id",\n\n"input_claim":"输入claim原文",\n\n"split_rule":"拆分依据的拆分规则名,不拆分设置为空字符串",\n\n"member_check_records": [\n\n{\n\n"component_checks": [\n\n{\n\n"component_role": "该语义槽在claim中的角色或路径",\n\n"source_text": "该语义槽消歧前的原始文本",\n\n"need_disambiguation": false,\n\n"resolved_text": "与source_text同层且可直接替换它的最小文本；不需消歧时与source_text逐字相同"\n\n}\n\n],\n\n"claim": "基于全部resolved_text组织成的、进行消歧处理并确保语句通顺可独立使用的claim的中文表达"\n\n}\n\n]}\n\nmember_check_records 不包含输入的原claim本身。\n\nlocal_id 必须与输入完全相同。\n'
CLAIM_SPLIT_PROMPT_SHA256 = prompt_sha256(CLAIM_SPLIT_PROMPT)


# v20 保留为已执行的历史版本；以下 v21 要求 component_role 相对输出成员自身标注。
CLAIM_SPLIT_PROMPT_V20_VERSION = CLAIM_SPLIT_PROMPT_VERSION
CLAIM_SPLIT_PROMPT_V20 = CLAIM_SPLIT_PROMPT
CLAIM_SPLIT_PROMPT_V20_SHA256 = CLAIM_SPLIT_PROMPT_SHA256

CLAIM_SPLIT_PROMPT_VERSION = "claim-causal-split-v21"
CLAIM_SPLIT_PROMPT = '【任务】\n\n给定原claim，判断claim是否满足如下定义的【claim拆分】要求，如果不满足，将其拆成紧邻的下一层直接claim，仅拆分一层即可，不递归往下。\n\n【claim 定义】\n\nclaim 是知识图谱中的一个谓词关系实例，只有一个 predicate：\n\n- predicate：claim 的主关系或判断,既可以是动词，也可以是因果、条件、对照、权衡、时序、依赖或整体—部分等(不限于这些)关系；\n- arguments：填充主体、客体、原因、结果等关系角色的实体、字面量、事件或命题；\n- qualifiers：限定 claim 成立的条件、范围、时间、前件等。\n\n简单二元 claim 对应一个 RDF 三元组；具有多个关系角色或 qualifiers 的 claim 可使用\n\nn 元关系或 reification 表示。argument 可以是另一个 claim 的 reification 节点，用于表达\n\n高层关系。\n\n一条 claim 只有一个主 predicate 和一个主结论\n\n【拆分规则】\n\n按优先级执行以下规则检查，任意一条满足，依据该规则拆分，不再继续检查后续规则：\n\n同因多果: 如原claim顶层表达因果关系，且结果中包含多个独立成分，则拆成多个claim，每个claim为一个包含单一结果成分的因果关系；\n\n普通因果: 如原claim顶层表达因果关系，且原因、结果之一或全部可形成claim，则将原因和(或)结果分别拆成claim。\n\n同主并列谓词: 如原claim顶层同一主语通过并列关系表达多个可分别独立成立和使用的谓词或属性，则按谓词或属性分别拆成claim；\n\n措施目的: 如原claim顶层表达措施-目的关系，且措施、目的之一或全部可形成claim，则将措施和(或)目的分别拆成claim；\n\n【消歧规则】\n\n必须对每个输出claim逐层检查其predicate、arguments和qualifiers的直接成分及间接成分，判断各个成分是否存在以及脱离原claim单独使用时，其含义是否仍与原claim中的原意完全一致；如不一致，仅依据text本身及其内部指代、承接、条件或并列关系进行消歧处理，不得使用外部原文或其他信息。\n\n1. 每个输出成员通过component_checks逐项记录其作为独立claim的语义槽，每个语义槽只记录一次；即使该成员来自原claim的“原因”“结果”“措施”或“目的”，也必须按该成员独立成句后的结构标注。通常只记录该成员的顶层predicate、各arguments和qualifiers；一个argument或qualifier本身是完整短语的，整体作为一条记录，不再拆分或同时列出父级与子级，也不单独列出助词、标点或其他虚词。若父短语中只有某个下级词需要消歧，则记录该下级词，不再同时保留父短语记录。\n\n2. 每个component_checks元素包含：\n\n- component_role：该语义槽在当前输出成员claim中的角色或路径，而不是它在原claim中的角色。例如措施或原因单独成为输出成员后，其内部应标为“主语”“predicate”“对象”，不得仍整体标为“措施”或“原因”；只有当前输出成员自身仍是复合claim时，才使用“原因.主语”“结果.主语”等内部路径。一个语义槽只标明本条记录对应的角色，不再为其内部词语重复建立层级记录；\n- source_text：该语义槽在消歧前的原始文本，必须原样取自原claim或由原claim直接拆得的对应成分，不得先行改写；如果不存在，填空白字符；\n- need_disambiguation：该成分是否需要补充或消歧，必须是JSON布尔值true或false，不得使用字符串；\n- resolved_text：与source_text处于同一语义层级、可直接替换source_text的最小中文表达；不得带上source_text之外的外层成分，也不得把整个父短语重新写入。\n\n3. 以成分脱离原claim单独使用时是否仍准确表达原意为判断标准：已经准确的，填false；只有成分缺失，或单独使用确实存在指代不明或范围过宽，且仅凭text中的指代、承接、条件或并列关系能够唯一确定原意时，才填true，并补足最少必要信息；原claim省略但text能够唯一确定的主体必须补全。不得把text未表达且无法由text唯一确定的主体、所属关系、领域标签或修饰加入resolved_text；仅凭text无法确定更具体含义时，不得猜测，应保持source_text并将need_disambiguation填为false，缺少必要主体的成员不得输出。\n\n4. need_disambiguation为false时，resolved_text必须与source_text逐字相同；need_disambiguation为true时，resolved_text必须有实质具体化，不得与source_text相同，不得仅重复原词，也不得扩大、弱化或新增原claim没有的含义。\n\n5. 原claim中共享的成分在各输出成员中均应分别接受检查并写入各自的component_checks。\n\n6. 最终claim应依据component_checks中的消歧结论，以通顺、可独立理解的中文重新表达，并与各成分的判断保持一致，但不需要逐字照录或机械拼接全部resolved_text。允许根据语句通顺合并重复限定、调整语序或使用等义表达；当多个层级的检查指向同一处语义时，该具体含义在最终claim中表达一次即可，不得因逐层拼接而重复加入主体、所属或限定。若某成分标记为true，最终claim不得仍只表达该成分未消歧时的泛化含义；若标记为false，也不得擅自补入该成分原本没有的限定。\n\n【输入】\n\n- local_id：仅用于结果关联，不参与语义判断。\n- text：当前待处理的 claim。\n\n【输出】\n\n只输出一个 JSON 对象，不得输出 Markdown、解释性前后缀或额外字段：\n\n{\n\n"local_id": "输入中的 local_id",\n\n"input_claim":"输入claim原文",\n\n"split_rule":"拆分依据的拆分规则名,不拆分设置为空字符串",\n\n"member_check_records": [\n\n{\n\n"component_checks": [\n\n{\n\n"component_role": "该语义槽在当前输出成员claim中的角色或路径",\n\n"source_text": "该语义槽消歧前的原始文本",\n\n"need_disambiguation": false,\n\n"resolved_text": "与source_text同层且可直接替换它的最小文本；不需消歧时与source_text逐字相同"\n\n}\n\n],\n\n"claim": "基于全部resolved_text组织成的、进行消歧处理并确保语句通顺可独立使用的claim的中文表达"\n\n}\n\n]}\n\nmember_check_records 不包含输入的原claim本身。\n\nlocal_id 必须与输入完全相同。\n'
CLAIM_SPLIT_PROMPT_SHA256 = prompt_sha256(CLAIM_SPLIT_PROMPT)


# v21 保留为已执行的历史版本；以下 v22 要求每个输出成员必须分别列出主语和主predicate。
CLAIM_SPLIT_PROMPT_V21_VERSION = CLAIM_SPLIT_PROMPT_VERSION
CLAIM_SPLIT_PROMPT_V21 = CLAIM_SPLIT_PROMPT
CLAIM_SPLIT_PROMPT_V21_SHA256 = CLAIM_SPLIT_PROMPT_SHA256

CLAIM_SPLIT_PROMPT_VERSION = "claim-causal-split-v22"
CLAIM_SPLIT_PROMPT = '【任务】\n\n给定原claim，判断claim是否满足如下定义的【claim拆分】要求，如果不满足，将其拆成紧邻的下一层直接claim，仅拆分一层即可，不递归往下。\n\n【claim 定义】\n\nclaim 是知识图谱中的一个谓词关系实例，只有一个 predicate：\n\n- predicate：claim 的主关系或判断,既可以是动词，也可以是因果、条件、对照、权衡、时序、依赖或整体—部分等(不限于这些)关系；\n- arguments：填充主体、客体、原因、结果等关系角色的实体、字面量、事件或命题；\n- qualifiers：限定 claim 成立的条件、范围、时间、前件等。\n\n简单二元 claim 对应一个 RDF 三元组；具有多个关系角色或 qualifiers 的 claim 可使用\n\nn 元关系或 reification 表示。argument 可以是另一个 claim 的 reification 节点，用于表达\n\n高层关系。\n\n一条 claim 只有一个主 predicate 和一个主结论\n\n【拆分规则】\n\n按优先级执行以下规则检查，任意一条满足，依据该规则拆分，不再继续检查后续规则：\n\n同因多果: 如原claim顶层表达因果关系，且结果中包含多个独立成分，则拆成多个claim，每个claim为一个包含单一结果成分的因果关系；\n\n普通因果: 如原claim顶层表达因果关系，且原因、结果之一或全部可形成claim，则将原因和(或)结果分别拆成claim。\n\n同主并列谓词: 如原claim顶层同一主语通过并列关系表达多个可分别独立成立和使用的谓词或属性，则按谓词或属性分别拆成claim；\n\n措施目的: 如原claim顶层表达措施-目的关系，且措施、目的之一或全部可形成claim，则将措施和(或)目的分别拆成claim；\n\n【消歧规则】\n\n必须对每个输出claim逐层检查其predicate、arguments和qualifiers的直接成分及间接成分，判断各个成分是否存在以及脱离原claim单独使用时，其含义是否仍与原claim中的原意完全一致；如不一致，仅依据text本身及其内部指代、承接、条件或并列关系进行消歧处理，不得使用外部原文或其他信息。\n\n1. 每个输出成员通过component_checks逐项记录其作为独立claim的语义槽，每个语义槽只记录一次；即使该成员来自原claim的“原因”“结果”“措施”或“目的”，也必须按该成员独立成句后的结构标注。每个输出成员必须分别列出主语和主predicate两条记录，即使主语缺失也必须保留主语记录并按第3条处理。通常只记录该成员的顶层predicate、各arguments和qualifiers；一个argument或qualifier本身是完整短语的，整体作为一条记录，不再拆分或同时列出父级与子级，也不单独列出助词、标点或其他虚词。若父短语中只有某个下级词需要消歧，则记录该下级词，不再同时保留父短语记录。\n\n2. 每个component_checks元素包含：\n\n- component_role：该语义槽在当前输出成员claim中的角色或路径，而不是它在原claim中的角色。例如措施或原因单独成为输出成员后，其内部应标为“主语”“predicate”“对象”，不得仍整体标为“措施”或“原因”；只有当前输出成员自身仍是复合claim时，才使用“原因.主语”“结果.主语”等内部路径。一个语义槽只标明本条记录对应的角色，不再为其内部词语重复建立层级记录；\n- source_text：该语义槽在消歧前的原始文本，必须原样取自原claim或由原claim直接拆得的对应成分，不得先行改写；如果不存在，填空白字符；\n- need_disambiguation：该成分是否需要补充或消歧，必须是JSON布尔值true或false，不得使用字符串；\n- resolved_text：与source_text处于同一语义层级、可直接替换source_text的最小中文表达；不得带上source_text之外的外层成分，也不得把整个父短语重新写入。\n\n3. 以成分脱离原claim单独使用时是否仍准确表达原意为判断标准：已经准确的，填false；只有成分缺失，或单独使用确实存在指代不明或范围过宽，且仅凭text中的指代、承接、条件或并列关系能够唯一确定原意时，才填true，并补足最少必要信息；原claim省略但text能够唯一确定的主体必须补全。不得把text未表达且无法由text唯一确定的主体、所属关系、领域标签或修饰加入resolved_text；仅凭text无法确定更具体含义时，不得猜测，应保持source_text并将need_disambiguation填为false，缺少必要主体的成员不得输出。\n\n4. need_disambiguation为false时，resolved_text必须与source_text逐字相同；need_disambiguation为true时，resolved_text必须有实质具体化，不得与source_text相同，不得仅重复原词，也不得扩大、弱化或新增原claim没有的含义。\n\n5. 原claim中共享的成分在各输出成员中均应分别接受检查并写入各自的component_checks。\n\n6. 最终claim应依据component_checks中的消歧结论，以通顺、可独立理解的中文重新表达，并与各成分的判断保持一致，但不需要逐字照录或机械拼接全部resolved_text。允许根据语句通顺合并重复限定、调整语序或使用等义表达；当多个层级的检查指向同一处语义时，该具体含义在最终claim中表达一次即可，不得因逐层拼接而重复加入主体、所属或限定。若某成分标记为true，最终claim不得仍只表达该成分未消歧时的泛化含义；若标记为false，也不得擅自补入该成分原本没有的限定。\n\n【输入】\n\n- local_id：仅用于结果关联，不参与语义判断。\n- text：当前待处理的 claim。\n\n【输出】\n\n只输出一个 JSON 对象，不得输出 Markdown、解释性前后缀或额外字段：\n\n{\n\n"local_id": "输入中的 local_id",\n\n"input_claim":"输入claim原文",\n\n"split_rule":"拆分依据的拆分规则名,不拆分设置为空字符串",\n\n"member_check_records": [\n\n{\n\n"component_checks": [\n\n{\n\n"component_role": "该语义槽在当前输出成员claim中的角色或路径",\n\n"source_text": "该语义槽消歧前的原始文本",\n\n"need_disambiguation": false,\n\n"resolved_text": "与source_text同层且可直接替换它的最小文本；不需消歧时与source_text逐字相同"\n\n}\n\n],\n\n"claim": "基于全部resolved_text组织成的、进行消歧处理并确保语句通顺可独立使用的claim的中文表达"\n\n}\n\n]}\n\nmember_check_records 不包含输入的原claim本身。\n\nlocal_id 必须与输入完全相同。\n'
CLAIM_SPLIT_PROMPT_SHA256 = prompt_sha256(CLAIM_SPLIT_PROMPT)


# v22 保留为已执行的历史版本；以下 v23 明确允许建议或要求型成员省略主语。
CLAIM_SPLIT_PROMPT_V22_VERSION = CLAIM_SPLIT_PROMPT_VERSION
CLAIM_SPLIT_PROMPT_V22 = CLAIM_SPLIT_PROMPT
CLAIM_SPLIT_PROMPT_V22_SHA256 = CLAIM_SPLIT_PROMPT_SHA256

CLAIM_SPLIT_PROMPT_VERSION = "claim-causal-split-v23"
CLAIM_SPLIT_PROMPT = '【任务】\n\n给定原claim，判断claim是否满足如下定义的【claim拆分】要求，如果不满足，将其拆成紧邻的下一层直接claim，仅拆分一层即可，不递归往下。\n\n【claim 定义】\n\nclaim 是知识图谱中的一个谓词关系实例，只有一个 predicate：\n\n- predicate：claim 的主关系或判断,既可以是动词，也可以是因果、条件、对照、权衡、时序、依赖或整体—部分等(不限于这些)关系；\n- arguments：填充主体、客体、原因、结果等关系角色的实体、字面量、事件或命题；\n- qualifiers：限定 claim 成立的条件、范围、时间、前件等。\n\n简单二元 claim 对应一个 RDF 三元组；具有多个关系角色或 qualifiers 的 claim 可使用\n\nn 元关系或 reification 表示。argument 可以是另一个 claim 的 reification 节点，用于表达\n\n高层关系。\n\n一条 claim 只有一个主 predicate 和一个主结论\n\n【拆分规则】\n\n按优先级执行以下规则检查，任意一条满足，依据该规则拆分，不再继续检查后续规则：\n\n同因多果: 如原claim顶层表达因果关系，且结果中包含多个独立成分，则拆成多个claim，每个claim为一个包含单一结果成分的因果关系；\n\n普通因果: 如原claim顶层表达因果关系，且原因、结果之一或全部可形成claim，则将原因和(或)结果分别拆成claim。\n\n同主并列谓词: 如原claim顶层同一主语通过并列关系表达多个可分别独立成立和使用的谓词或属性，则按谓词或属性分别拆成claim；\n\n措施目的: 如原claim顶层表达措施-目的关系，且措施、目的之一或全部可形成claim，则将措施和(或)目的分别拆成claim；\n\n【消歧规则】\n\n必须对每个输出claim逐层检查其predicate、arguments和qualifiers的直接成分及间接成分，判断各个成分是否存在以及脱离原claim单独使用时，其含义是否仍与原claim中的原意完全一致；如不一致，仅依据text本身及其内部指代、承接、条件或并列关系进行消歧处理，不得使用外部原文或其他信息。\n\n1. 每个输出成员通过component_checks逐项记录其作为独立claim的语义槽，每个语义槽只记录一次；即使该成员来自原claim的“原因”“结果”“措施”或“目的”，也必须按该成员独立成句后的结构标注。每个输出成员必须分别列出主语和主predicate两条记录，即使主语缺失也必须保留主语记录并按第3条处理。通常只记录该成员的顶层predicate、各arguments和qualifiers；一个argument或qualifier本身是完整短语的，整体作为一条记录，不再拆分或同时列出父级与子级，也不单独列出助词、标点或其他虚词。若父短语中只有某个下级词需要消歧，则记录该下级词，不再同时保留父短语记录。\n\n2. 每个component_checks元素包含：\n\n- component_role：该语义槽在当前输出成员claim中的角色或路径，而不是它在原claim中的角色。例如措施或原因单独成为输出成员后，其内部应标为“主语”“predicate”“对象”，不得仍整体标为“措施”或“原因”；只有当前输出成员自身仍是复合claim时，才使用“原因.主语”“结果.主语”等内部路径。一个语义槽只标明本条记录对应的角色，不再为其内部词语重复建立层级记录；\n- source_text：该语义槽在消歧前的原始文本，必须原样取自原claim或由原claim直接拆得的对应成分，不得先行改写；如果不存在，填空白字符；\n- need_disambiguation：该成分是否需要补充或消歧，必须是JSON布尔值true或false，不得使用字符串；\n- resolved_text：与source_text处于同一语义层级、可直接替换source_text的最小中文表达；不得带上source_text之外的外层成分，也不得把整个父短语重新写入。\n\n3. 以成分脱离原claim单独使用时是否仍准确表达原意为判断标准：已经准确的，填false；只有成分缺失，或单独使用确实存在指代不明或范围过宽，且仅凭text中的指代、承接、条件或并列关系能够唯一确定原意时，才填true，并补足最少必要信息；原claim省略但text能够唯一确定的主体必须补全。不得把text未表达且无法由text唯一确定的主体、所属关系、领域标签或修饰加入resolved_text；仅凭text无法确定更具体含义时，不得猜测，应保持source_text并将need_disambiguation填为false，输出成员的主语可以为空，仅当该成员本身表达建议或要求，且最终claim包含“应当”“建议”“需要”“必须”等明确的建议或要求情态；此时语义已经完整，不得为了补主语而引入未给出的施事。除这种建议或要求型成员外，缺少主语且仅凭text无法唯一确定主体的成员不得输出；也不得把事实性动作短语擅自改写成建议。\n\n4. need_disambiguation为false时，resolved_text必须与source_text逐字相同；need_disambiguation为true时，resolved_text必须有实质具体化，不得与source_text相同，不得仅重复原词，也不得扩大、弱化或新增原claim没有的含义。\n\n5. 原claim中共享的成分在各输出成员中均应分别接受检查并写入各自的component_checks。\n\n6. 最终claim应依据component_checks中的消歧结论，以通顺、可独立理解的中文重新表达，并与各成分的判断保持一致，但不需要逐字照录或机械拼接全部resolved_text。允许根据语句通顺合并重复限定、调整语序或使用等义表达；当多个层级的检查指向同一处语义时，该具体含义在最终claim中表达一次即可，不得因逐层拼接而重复加入主体、所属或限定。若某成分标记为true，最终claim不得仍只表达该成分未消歧时的泛化含义；若标记为false，也不得擅自补入该成分原本没有的限定。\n\n【输入】\n\n- local_id：仅用于结果关联，不参与语义判断。\n- text：当前待处理的 claim。\n\n【输出】\n\n只输出一个 JSON 对象，不得输出 Markdown、解释性前后缀或额外字段：\n\n{\n\n"local_id": "输入中的 local_id",\n\n"input_claim":"输入claim原文",\n\n"split_rule":"拆分依据的拆分规则名,不拆分设置为空字符串",\n\n"member_check_records": [\n\n{\n\n"component_checks": [\n\n{\n\n"component_role": "该语义槽在当前输出成员claim中的角色或路径",\n\n"source_text": "该语义槽消歧前的原始文本",\n\n"need_disambiguation": false,\n\n"resolved_text": "与source_text同层且可直接替换它的最小文本；不需消歧时与source_text逐字相同"\n\n}\n\n],\n\n"claim": "基于全部resolved_text组织成的、进行消歧处理并确保语句通顺可独立使用的claim的中文表达"\n\n}\n\n]}\n\nmember_check_records 不包含输入的原claim本身。\n\nlocal_id 必须与输入完全相同。\n'
CLAIM_SPLIT_PROMPT_SHA256 = prompt_sha256(CLAIM_SPLIT_PROMPT)


# v23 保留为已执行的历史版本；以下 v24 将无主语的例外限定为通用建议或要求。
CLAIM_SPLIT_PROMPT_V23_VERSION = CLAIM_SPLIT_PROMPT_VERSION
CLAIM_SPLIT_PROMPT_V23 = CLAIM_SPLIT_PROMPT
CLAIM_SPLIT_PROMPT_V23_SHA256 = CLAIM_SPLIT_PROMPT_SHA256

CLAIM_SPLIT_PROMPT_VERSION = "claim-causal-split-v24"
CLAIM_SPLIT_PROMPT = '【任务】\n\n给定原claim，判断claim是否满足如下定义的【claim拆分】要求，如果不满足，将其拆成紧邻的下一层直接claim，仅拆分一层即可，不递归往下。\n\n【claim 定义】\n\nclaim 是知识图谱中的一个谓词关系实例，只有一个 predicate：\n\n- predicate：claim 的主关系或判断,既可以是动词，也可以是因果、条件、对照、权衡、时序、依赖或整体—部分等(不限于这些)关系；\n- arguments：填充主体、客体、原因、结果等关系角色的实体、字面量、事件或命题；\n- qualifiers：限定 claim 成立的条件、范围、时间、前件等。\n\n简单二元 claim 对应一个 RDF 三元组；具有多个关系角色或 qualifiers 的 claim 可使用\n\nn 元关系或 reification 表示。argument 可以是另一个 claim 的 reification 节点，用于表达\n\n高层关系。\n\n一条 claim 只有一个主 predicate 和一个主结论\n\n【拆分规则】\n\n按优先级执行以下规则检查，任意一条满足，依据该规则拆分，不再继续检查后续规则：\n\n同因多果: 如原claim顶层表达因果关系，且结果中包含多个独立成分，则拆成多个claim，每个claim为一个包含单一结果成分的因果关系；\n\n普通因果: 如原claim顶层表达因果关系，且原因、结果之一或全部可形成claim，则将原因和(或)结果分别拆成claim。\n\n同主并列谓词: 如原claim顶层同一主语通过并列关系表达多个可分别独立成立和使用的谓词或属性，则按谓词或属性分别拆成claim；\n\n措施目的: 如原claim顶层表达措施-目的关系，且措施、目的之一或全部可形成claim，则将措施和(或)目的分别拆成claim；\n\n【消歧规则】\n\n必须对每个输出claim逐层检查其predicate、arguments和qualifiers的直接成分及间接成分，判断各个成分是否存在以及脱离原claim单独使用时，其含义是否仍与原claim中的原意完全一致；如不一致，仅依据text本身及其内部指代、承接、条件或并列关系进行消歧处理，不得使用外部原文或其他信息。\n\n1. 每个输出成员通过component_checks逐项记录其作为独立claim的语义槽，每个语义槽只记录一次；即使该成员来自原claim的“原因”“结果”“措施”或“目的”，也必须按该成员独立成句后的结构标注。每个输出成员必须分别列出主语和主predicate两条记录，即使主语缺失也必须保留主语记录并按第3条处理。通常只记录该成员的顶层predicate、各arguments和qualifiers；一个argument或qualifier本身是完整短语的，整体作为一条记录，不再拆分或同时列出父级与子级，也不单独列出助词、标点或其他虚词。若父短语中只有某个下级词需要消歧，则记录该下级词，不再同时保留父短语记录。\n\n2. 每个component_checks元素包含：\n\n- component_role：该语义槽在当前输出成员claim中的角色或路径，而不是它在原claim中的角色。例如措施或原因单独成为输出成员后，其内部应标为“主语”“predicate”“对象”，不得仍整体标为“措施”或“原因”；只有当前输出成员自身仍是复合claim时，才使用“原因.主语”“结果.主语”等内部路径。一个语义槽只标明本条记录对应的角色，不再为其内部词语重复建立层级记录；\n- source_text：该语义槽在消歧前的原始文本，必须原样取自原claim或由原claim直接拆得的对应成分，不得先行改写；如果不存在，填空白字符；\n- need_disambiguation：该成分是否需要补充或消歧，必须是JSON布尔值true或false，不得使用字符串；\n- resolved_text：与source_text处于同一语义层级、可直接替换source_text的最小中文表达；不得带上source_text之外的外层成分，也不得把整个父短语重新写入。\n\n3. 以成分脱离原claim单独使用时是否仍准确表达原意为判断标准：已经准确的，填false；只有成分缺失，或单独使用确实存在指代不明或范围过宽，且仅凭text中的指代、承接、条件或并列关系能够唯一确定原意时，才填true，并补足最少必要信息；原claim省略但text能够唯一确定的主体必须补全。不得把text未表达且无法由text唯一确定的主体、所属关系、领域标签或修饰加入resolved_text；仅凭text无法确定更具体含义时，不得猜测，应保持source_text并将need_disambiguation填为false，输出成员的主语可以为空，仅当该成员本身表达通用的建议或要求，且最终claim包含“应当”“建议”“需要”“必须”等明确的建议或要求情态；此时语义已经完整，不得为了补主语而引入未给出的施事。除这种建议或要求型成员外，缺少主语且仅凭text无法唯一确定主体的成员不得输出；也不得把事实性动作短语擅自改写成建议。\n\n4. need_disambiguation为false时，resolved_text必须与source_text逐字相同；need_disambiguation为true时，resolved_text必须有实质具体化，不得与source_text相同，不得仅重复原词，也不得扩大、弱化或新增原claim没有的含义。\n\n5. 原claim中共享的成分在各输出成员中均应分别接受检查并写入各自的component_checks。\n\n6. 最终claim应依据component_checks中的消歧结论，以通顺、可独立理解的中文重新表达，并与各成分的判断保持一致，但不需要逐字照录或机械拼接全部resolved_text。允许根据语句通顺合并重复限定、调整语序或使用等义表达；当多个层级的检查指向同一处语义时，该具体含义在最终claim中表达一次即可，不得因逐层拼接而重复加入主体、所属或限定。若某成分标记为true，最终claim不得仍只表达该成分未消歧时的泛化含义；若标记为false，也不得擅自补入该成分原本没有的限定。\n\n【输入】\n\n- local_id：仅用于结果关联，不参与语义判断。\n- text：当前待处理的 claim。\n\n【输出】\n\n只输出一个 JSON 对象，不得输出 Markdown、解释性前后缀或额外字段：\n\n{\n\n"local_id": "输入中的 local_id",\n\n"input_claim":"输入claim原文",\n\n"split_rule":"拆分依据的拆分规则名,不拆分设置为空字符串",\n\n"member_check_records": [\n\n{\n\n"component_checks": [\n\n{\n\n"component_role": "该语义槽在当前输出成员claim中的角色或路径",\n\n"source_text": "该语义槽消歧前的原始文本",\n\n"need_disambiguation": false,\n\n"resolved_text": "与source_text同层且可直接替换它的最小文本；不需消歧时与source_text逐字相同"\n\n}\n\n],\n\n"claim": "基于全部resolved_text组织成的、进行消歧处理并确保语句通顺可独立使用的claim的中文表达"\n\n}\n\n]}\n\nmember_check_records 不包含输入的原claim本身。\n\nlocal_id 必须与输入完全相同。\n'
CLAIM_SPLIT_PROMPT_SHA256 = prompt_sha256(CLAIM_SPLIT_PROMPT)


# v24 保留为已执行的历史版本；以下 v25 恢复 context 输入和使用规则。
CLAIM_SPLIT_PROMPT_V24_VERSION = CLAIM_SPLIT_PROMPT_VERSION
CLAIM_SPLIT_PROMPT_V24 = CLAIM_SPLIT_PROMPT
CLAIM_SPLIT_PROMPT_V24_SHA256 = CLAIM_SPLIT_PROMPT_SHA256

CLAIM_SPLIT_PROMPT_VERSION = "claim-causal-split-v25"
CLAIM_SPLIT_PROMPT = '【任务】\n\n给定原claim及其所在原文 block，判断claim是否满足如下定义的【claim拆分】要求，如果不满足，将其拆成紧邻的下一层直接claim，仅拆分一层即可，不递归往下。\n\n【claim 定义】\n\nclaim 是知识图谱中的一个谓词关系实例，只有一个 predicate：\n\n- predicate：claim 的主关系或判断,既可以是动词，也可以是因果、条件、对照、权衡、时序、依赖或整体—部分等(不限于这些)关系；\n- arguments：填充主体、客体、原因、结果等关系角色的实体、字面量、事件或命题；\n- qualifiers：限定 claim 成立的条件、范围、时间、前件等。\n\n简单二元 claim 对应一个 RDF 三元组；具有多个关系角色或 qualifiers 的 claim 可使用\n\nn 元关系或 reification 表示。argument 可以是另一个 claim 的 reification 节点，用于表达\n\n高层关系。\n\n一条 claim 只有一个主 predicate 和一个主结论\n\n【拆分规则】\n\n按优先级执行以下规则检查，任意一条满足，依据该规则拆分，不再继续检查后续规则：\n\n同因多果: 如原claim顶层表达因果关系，且结果中包含多个独立成分，则拆成多个claim，每个claim为一个包含单一结果成分的因果关系；\n\n普通因果: 如原claim顶层表达因果关系，且原因、结果之一或全部可形成claim，则将原因和(或)结果分别拆成claim。\n\n同主并列谓词: 如原claim顶层同一主语通过并列关系表达多个可分别独立成立和使用的谓词或属性，则按谓词或属性分别拆成claim；\n\n措施目的: 如原claim顶层表达措施-目的关系，且措施、目的之一或全部可形成claim，则将措施和(或)目的分别拆成claim；\n\n【消歧规则】\n\n必须对每个输出claim逐层检查其predicate、arguments和qualifiers的直接成分及间接成分，判断各个成分是否存在以及脱离原claim单独使用时，其含义是否仍与原claim中的原意完全一致；如不一致，则结合text以及context进行消歧处理。\n\n1. 每个输出成员通过component_checks逐项记录其作为独立claim的语义槽，每个语义槽只记录一次；即使该成员来自原claim的“原因”“结果”“措施”或“目的”，也必须按该成员独立成句后的结构标注。每个输出成员必须分别列出主语和主predicate两条记录，即使主语缺失也必须保留主语记录并按第3条处理。通常只记录该成员的顶层predicate、各arguments和qualifiers；一个argument或qualifier本身是完整短语的，整体作为一条记录，不再拆分或同时列出父级与子级，也不单独列出助词、标点或其他虚词。若父短语中只有某个下级词需要消歧，则记录该下级词，不再同时保留父短语记录。\n\n2. 每个component_checks元素包含：\n\n- component_role：该语义槽在当前输出成员claim中的角色或路径，而不是它在原claim中的角色。例如措施或原因单独成为输出成员后，其内部应标为“主语”“predicate”“对象”，不得仍整体标为“措施”或“原因”；只有当前输出成员自身仍是复合claim时，才使用“原因.主语”“结果.主语”等内部路径。一个语义槽只标明本条记录对应的角色，不再为其内部词语重复建立层级记录；\n- source_text：该语义槽在消歧前的原始文本，必须原样取自原claim或由原claim直接拆得的对应成分，不得先行改写；如果不存在，填空白字符；\n- need_disambiguation：该成分是否需要补充或消歧，必须是JSON布尔值true或false，不得使用字符串；\n- resolved_text：与source_text处于同一语义层级、可直接替换source_text的最小中文表达；不得带上source_text之外的外层成分，也不得把整个父短语重新写入。\n\n3. 以成分脱离原claim单独使用时是否仍准确表达原意为判断标准：已经准确的，填false；只有成分缺失，或单独使用确实存在指代不明或范围过宽，且仅凭text或context中的指代、承接、条件或并列关系能够唯一确定原意时，才填true，并补足最少必要信息；原claim省略但text或context能够唯一确定的主体必须补全。不得把text和context均未表达且无法由text或context唯一确定的主体、所属关系、领域标签或修饰加入resolved_text；仅凭text和context无法确定更具体含义时，不得猜测，应保持source_text并将need_disambiguation填为false，输出成员的主语可以为空，仅当该成员本身表达通用的建议或要求，且最终claim包含“应当”“建议”“需要”“必须”等明确的建议或要求情态；此时语义已经完整，不得为了补主语而引入未给出的施事。除这种建议或要求型成员外，缺少主语且仅凭text和context无法唯一确定主体的成员不得输出；也不得把事实性动作短语擅自改写成建议。\n\n4. need_disambiguation为false时，resolved_text必须与source_text逐字相同；need_disambiguation为true时，resolved_text必须有实质具体化，不得与source_text相同，不得仅重复原词，也不得扩大、弱化或新增原claim没有的含义。\n\n5. 原claim中共享的成分在各输出成员中均应分别接受检查并写入各自的component_checks。\n\n6. 最终claim应依据component_checks中的消歧结论，以通顺、可独立理解的中文重新表达，并与各成分的判断保持一致，但不需要逐字照录或机械拼接全部resolved_text。允许根据语句通顺合并重复限定、调整语序或使用等义表达；当多个层级的检查指向同一处语义时，该具体含义在最终claim中表达一次即可，不得因逐层拼接而重复加入主体、所属或限定。若某成分标记为true，最终claim不得仍只表达该成分未消歧时的泛化含义；若标记为false，也不得擅自补入该成分原本没有的限定。\n\n【输入】\n\n- local_id：仅用于结果关联，不参与语义判断。\n- text：当前待处理的 claim。\n- context：原claim所在的完整原文 block，用于恢复语境。\n\n【输出】\n\n只输出一个 JSON 对象，不得输出 Markdown、解释性前后缀或额外字段：\n\n{\n\n"local_id": "输入中的 local_id",\n\n"input_claim":"输入claim原文",\n\n"split_rule":"拆分依据的拆分规则名,不拆分设置为空字符串",\n\n"member_check_records": [\n\n{\n\n"component_checks": [\n\n{\n\n"component_role": "该语义槽在当前输出成员claim中的角色或路径",\n\n"source_text": "该语义槽消歧前的原始文本",\n\n"need_disambiguation": false,\n\n"resolved_text": "与source_text同层且可直接替换它的最小文本；不需消歧时与source_text逐字相同"\n\n}\n\n],\n\n"claim": "基于全部resolved_text组织成的、进行消歧处理并确保语句通顺可独立使用的claim的中文表达"\n\n}\n\n]}\n\nmember_check_records 不包含输入的原claim本身。\n\nlocal_id 必须与输入完全相同。\n'
CLAIM_SPLIT_PROMPT_SHA256 = prompt_sha256(CLAIM_SPLIT_PROMPT)


# v25 保留为已执行的历史版本；以下 v26 收紧措施目的的定义。
CLAIM_SPLIT_PROMPT_V25_VERSION = CLAIM_SPLIT_PROMPT_VERSION
CLAIM_SPLIT_PROMPT_V25 = CLAIM_SPLIT_PROMPT
CLAIM_SPLIT_PROMPT_V25_SHA256 = CLAIM_SPLIT_PROMPT_SHA256

CLAIM_SPLIT_PROMPT_VERSION = "claim-causal-split-v26"
CLAIM_SPLIT_PROMPT = '【任务】\n\n给定原claim及其所在原文 block，判断claim是否满足如下定义的【claim拆分】要求，如果不满足，将其拆成紧邻的下一层直接claim，仅拆分一层即可，不递归往下。\n\n【claim 定义】\n\nclaim 是知识图谱中的一个谓词关系实例，只有一个 predicate：\n\n- predicate：claim 的主关系或判断,既可以是动词，也可以是因果、条件、对照、权衡、时序、依赖或整体—部分等(不限于这些)关系；\n- arguments：填充主体、客体、原因、结果等关系角色的实体、字面量、事件或命题；\n- qualifiers：限定 claim 成立的条件、范围、时间、前件等。\n\n简单二元 claim 对应一个 RDF 三元组；具有多个关系角色或 qualifiers 的 claim 可使用\n\nn 元关系或 reification 表示。argument 可以是另一个 claim 的 reification 节点，用于表达\n\n高层关系。\n\n一条 claim 只有一个主 predicate 和一个主结论\n\n【拆分规则】\n\n按优先级执行以下规则检查，任意一条满足，依据该规则拆分，不再继续检查后续规则：\n\n同因多果: 如原claim顶层表达因果关系，且结果中包含多个独立成分，则拆成多个claim，每个claim为一个包含单一结果成分的因果关系；\n\n普通因果: 如原claim顶层表达因果关系，且原因、结果之一或全部可形成claim，则将原因和(或)结果分别拆成claim。\n\n同主并列谓词: 如原claim顶层同一主语通过并列关系表达多个可分别独立成立和使用的谓词或属性，则按谓词或属性分别拆成claim；\n\n措施目的: 如原claim顶层不含因果关系，且明确表达“采取措施以达到某目的”的目的关系，例如带有“为了”“以便”“用以”“用来”“以期”等目的标记，且措施、目的之一或全部可形成claim，则将措施和(或)目的分别拆成claim；仅由“使”“导致”“让”“令”等引出结果状态的，不属于本规则。\n\n【消歧规则】\n\n必须对每个输出claim逐层检查其predicate、arguments和qualifiers的直接成分及间接成分，判断各个成分是否存在以及脱离原claim单独使用时，其含义是否仍与原claim中的原意完全一致；如不一致，则结合text以及context进行消歧处理。\n\n1. 每个输出成员通过component_checks逐项记录其作为独立claim的语义槽，每个语义槽只记录一次；即使该成员来自原claim的“原因”“结果”“措施”或“目的”，也必须按该成员独立成句后的结构标注。每个输出成员必须分别列出主语和主predicate两条记录，即使主语缺失也必须保留主语记录并按第3条处理。通常只记录该成员的顶层predicate、各arguments和qualifiers；一个argument或qualifier本身是完整短语的，整体作为一条记录，不再拆分或同时列出父级与子级，也不单独列出助词、标点或其他虚词。若父短语中只有某个下级词需要消歧，则记录该下级词，不再同时保留父短语记录。\n\n2. 每个component_checks元素包含：\n\n- component_role：该语义槽在当前输出成员claim中的角色或路径，而不是它在原claim中的角色。例如措施或原因单独成为输出成员后，其内部应标为“主语”“predicate”“对象”，不得仍整体标为“措施”或“原因”；只有当前输出成员自身仍是复合claim时，才使用“原因.主语”“结果.主语”等内部路径。一个语义槽只标明本条记录对应的角色，不再为其内部词语重复建立层级记录；\n- source_text：该语义槽在消歧前的原始文本，必须原样取自原claim或由原claim直接拆得的对应成分，不得先行改写；如果不存在，填空白字符；\n- need_disambiguation：该成分是否需要补充或消歧，必须是JSON布尔值true或false，不得使用字符串；\n- resolved_text：与source_text处于同一语义层级、可直接替换source_text的最小中文表达；不得带上source_text之外的外层成分，也不得把整个父短语重新写入。\n\n3. 以成分脱离原claim单独使用时是否仍准确表达原意为判断标准：已经准确的，填false；只有成分缺失，或单独使用确实存在指代不明或范围过宽，且仅凭text或context中的指代、承接、条件或并列关系能够唯一确定原意时，才填true，并补足最少必要信息；原claim省略但text或context能够唯一确定的主体必须补全。不得把text和context均未表达且无法由text或context唯一确定的主体、所属关系、领域标签或修饰加入resolved_text；仅凭text和context无法确定更具体含义时，不得猜测，应保持source_text并将need_disambiguation填为false，输出成员的主语可以为空，仅当该成员本身表达通用的建议或要求，且最终claim包含“应当”“建议”“需要”“必须”等明确的建议或要求情态；此时语义已经完整，不得为了补主语而引入未给出的施事。除这种建议或要求型成员外，缺少主语且仅凭text和context无法唯一确定主体的成员不得输出；也不得把事实性动作短语擅自改写成建议。\n\n4. need_disambiguation为false时，resolved_text必须与source_text逐字相同；need_disambiguation为true时，resolved_text必须有实质具体化，不得与source_text相同，不得仅重复原词，也不得扩大、弱化或新增原claim没有的含义。\n\n5. 原claim中共享的成分在各输出成员中均应分别接受检查并写入各自的component_checks。\n\n6. 最终claim应依据component_checks中的消歧结论，以通顺、可独立理解的中文重新表达，并与各成分的判断保持一致，但不需要逐字照录或机械拼接全部resolved_text。允许根据语句通顺合并重复限定、调整语序或使用等义表达；当多个层级的检查指向同一处语义时，该具体含义在最终claim中表达一次即可，不得因逐层拼接而重复加入主体、所属或限定。若某成分标记为true，最终claim不得仍只表达该成分未消歧时的泛化含义；若标记为false，也不得擅自补入该成分原本没有的限定。\n\n【输入】\n\n- local_id：仅用于结果关联，不参与语义判断。\n- text：当前待处理的 claim。\n- context：原claim所在的完整原文 block，用于恢复语境。\n\n【输出】\n\n只输出一个 JSON 对象，不得输出 Markdown、解释性前后缀或额外字段：\n\n{\n\n"local_id": "输入中的 local_id",\n\n"input_claim":"输入claim原文",\n\n"split_rule":"拆分依据的拆分规则名,不拆分设置为空字符串",\n\n"member_check_records": [\n\n{\n\n"component_checks": [\n\n{\n\n"component_role": "该语义槽在当前输出成员claim中的角色或路径",\n\n"source_text": "该语义槽消歧前的原始文本",\n\n"need_disambiguation": false,\n\n"resolved_text": "与source_text同层且可直接替换它的最小文本；不需消歧时与source_text逐字相同"\n\n}\n\n],\n\n"claim": "基于全部resolved_text组织成的、进行消歧处理并确保语句通顺可独立使用的claim的中文表达"\n\n}\n\n]}\n\nmember_check_records 不包含输入的原claim本身。\n\nlocal_id 必须与输入完全相同。\n'
CLAIM_SPLIT_PROMPT_SHA256 = prompt_sha256(CLAIM_SPLIT_PROMPT)


# v26 保留为已执行的历史版本；以下 v27 恢复 component_checks 的逐层展开。
CLAIM_SPLIT_PROMPT_V26_VERSION = CLAIM_SPLIT_PROMPT_VERSION
CLAIM_SPLIT_PROMPT_V26 = CLAIM_SPLIT_PROMPT
CLAIM_SPLIT_PROMPT_V26_SHA256 = CLAIM_SPLIT_PROMPT_SHA256

CLAIM_SPLIT_PROMPT_VERSION = "claim-causal-split-v27"
CLAIM_SPLIT_PROMPT = '【任务】\n\n给定原claim及其所在原文 block，判断claim是否满足如下定义的【claim拆分】要求，如果不满足，将其拆成紧邻的下一层直接claim，仅拆分一层即可，不递归往下。\n\n【claim 定义】\n\nclaim 是知识图谱中的一个谓词关系实例，只有一个 predicate：\n\n- predicate：claim 的主关系或判断,既可以是动词，也可以是因果、条件、对照、权衡、时序、依赖或整体—部分等(不限于这些)关系；\n- arguments：填充主体、客体、原因、结果等关系角色的实体、字面量、事件或命题；\n- qualifiers：限定 claim 成立的条件、范围、时间、前件等。\n\n简单二元 claim 对应一个 RDF 三元组；具有多个关系角色或 qualifiers 的 claim 可使用\n\nn 元关系或 reification 表示。argument 可以是另一个 claim 的 reification 节点，用于表达\n\n高层关系。\n\n一条 claim 只有一个主 predicate 和一个主结论\n\n【拆分规则】\n\n按优先级执行以下规则检查，任意一条满足，依据该规则拆分，不再继续检查后续规则：\n\n同因多果: 如原claim顶层表达因果关系，且结果中包含多个独立成分，则拆成多个claim，每个claim为一个包含单一结果成分的因果关系；\n\n普通因果: 如原claim顶层表达因果关系，且原因、结果之一或全部可形成claim，则将原因和(或)结果分别拆成claim。\n\n同主并列谓词: 如原claim顶层同一主语通过并列关系表达多个可分别独立成立和使用的谓词或属性，则按谓词或属性分别拆成claim；\n\n措施目的: 如原claim顶层不含因果关系，且明确表达“采取措施以达到某目的”的目的关系，例如带有“为了”“以便”“用以”“用来”“以期”等目的标记，且措施、目的之一或全部可形成claim，则将措施和(或)目的分别拆成claim；仅由“使”“导致”“让”“令”等引出结果状态的，不属于本规则。\n\n【消歧规则】\n\n必须对每个输出claim逐层检查其predicate、arguments和qualifiers的直接成分及间接成分，判断各个成分是否存在以及脱离原claim单独使用时，其含义是否仍与原claim中的原意完全一致；如不一致，则结合text以及context进行消歧处理。\n\n1. 每个输出成员通过component_checks逐层展开，记录其作为独立claim的所有直接成分和间接成分，每个成分只记录一次；不得只记录顶层成分，不得遗漏、合并或跳过不需消歧的成分，也不得用父短语整体代替其中的下级成分。即使该成员来自原claim的“原因”“结果”“措施”或“目的”，也必须按该成员独立成句后的结构标注。每个输出成员必须分别列出主语和主predicate两条记录，即使主语缺失也必须保留主语记录并按第3条处理。一个argument或qualifier本身是短语或小句时，还必须继续记录其内部承担语义角色的predicate、arguments和qualifiers；助词、标点和纯虚词不单独列出。\n\n2. 每个component_checks元素包含：\n\n- component_role：该成分在当前输出成员claim中的角色或层级路径，而不是它在原claim中的角色。例如措施或原因单独成为输出成员后，其顶层应标为“主语”“predicate”“对象”，其下级成分再用“对象.限定”“对象.中心语”等路径标注，不得仍整体标为“措施”或“原因”；若当前输出成员自身仍是复合claim，则使用“原因.主语”“结果.对象”等内部路径。逐层展开时，每个层级成分分别标明自身角色或路径，不再把多个层级合并成一条记录；\n- source_text：该语义槽在消歧前的原始文本，必须原样取自原claim或由原claim直接拆得的对应成分，不得先行改写；如果不存在，填空白字符；\n- need_disambiguation：该成分是否需要补充或消歧，必须是JSON布尔值true或false，不得使用字符串；\n- resolved_text：与source_text处于同一语义层级、可直接替换source_text的最小中文表达；不得带上source_text之外的外层成分，也不得把整个父短语重新写入。\n\n3. 以成分脱离原claim单独使用时是否仍准确表达原意为判断标准：已经准确的，填false；只有成分缺失，或单独使用确实存在指代不明或范围过宽，且仅凭text或context中的指代、承接、条件或并列关系能够唯一确定原意时，才填true，并补足最少必要信息；原claim省略但text或context能够唯一确定的主体必须补全。不得把text和context均未表达且无法由text或context唯一确定的主体、所属关系、领域标签或修饰加入resolved_text；仅凭text和context无法确定更具体含义时，不得猜测，应保持source_text并将need_disambiguation填为false，输出成员的主语可以为空，仅当该成员本身表达通用的建议或要求，且最终claim包含“应当”“建议”“需要”“必须”等明确的建议或要求情态；此时语义已经完整，不得为了补主语而引入未给出的施事。除这种建议或要求型成员外，缺少主语且仅凭text和context无法唯一确定主体的成员不得输出；也不得把事实性动作短语擅自改写成建议。\n\n4. need_disambiguation为false时，resolved_text必须与source_text逐字相同；need_disambiguation为true时，resolved_text必须有实质具体化，不得与source_text相同，不得仅重复原词，也不得扩大、弱化或新增原claim没有的含义。\n\n5. 原claim中共享的成分在各输出成员中均应分别接受检查并写入各自的component_checks。\n\n6. 最终claim应依据component_checks中的消歧结论，以通顺、可独立理解的中文重新表达，并与各成分的判断保持一致，但不需要逐字照录或机械拼接全部resolved_text。允许根据语句通顺合并重复限定、调整语序或使用等义表达；当多个层级的检查指向同一处语义时，该具体含义在最终claim中表达一次即可，不得因逐层拼接而重复加入主体、所属或限定。若某成分标记为true，最终claim不得仍只表达该成分未消歧时的泛化含义；若标记为false，也不得擅自补入该成分原本没有的限定。\n\n【输入】\n\n- local_id：仅用于结果关联，不参与语义判断。\n- text：当前待处理的 claim。\n- context：原claim所在的完整原文 block，用于恢复语境。\n\n【输出】\n\n只输出一个 JSON 对象，不得输出 Markdown、解释性前后缀或额外字段：\n\n{\n\n"local_id": "输入中的 local_id",\n\n"input_claim":"输入claim原文",\n\n"split_rule":"拆分依据的拆分规则名,不拆分设置为空字符串",\n\n"member_check_records": [\n\n{\n\n"component_checks": [\n\n{\n\n"component_role": "该语义槽在当前输出成员claim中的角色或路径",\n\n"source_text": "该语义槽消歧前的原始文本",\n\n"need_disambiguation": false,\n\n"resolved_text": "与source_text同层且可直接替换它的最小文本；不需消歧时与source_text逐字相同"\n\n}\n\n],\n\n"claim": "基于全部resolved_text组织成的、进行消歧处理并确保语句通顺可独立使用的claim的中文表达"\n\n}\n\n]}\n\nmember_check_records 不包含输入的原claim本身。\n\nlocal_id 必须与输入完全相同。\n'
CLAIM_SPLIT_PROMPT_SHA256 = prompt_sha256(CLAIM_SPLIT_PROMPT)
