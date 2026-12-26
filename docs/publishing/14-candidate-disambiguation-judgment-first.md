# 逐候选消歧：先判断是否该改，再决定怎么改

> **摘要**：本地文档问答需要把长文转成可独立理解、可追溯的知识声明。本文记录一次逐候选消歧实验：即使逐条输入、开启 thinking、给足原文上下文，第一版仍同时出现漏改与过改，以及判断标准如何逐步修正。
> **30 秒判断**：模型够强、任务只有一句话、逐条输入避免干扰、上下文给全、推理也打开了——我们最初确实觉得这件事不该难。但结果反复在漏改、过改和错改之间摇摆。真正难的是先定义：这一条到底算不算已经合格。
> **适合谁读**：正在做知识抽取、claim 拆分、上下文消歧、提示词工程或 LLM 评测的工程师。
> **系列位置**：本文接续 [12 · 提示词不是“看起来清楚”就够了](./12-prompt-semantic-alignment.md) 和 [13 · 澄清不是追问](./13-clarification-is-not-a-follow-up-question.md)。这是一次单阶段小实验，完整的知识编译流程另文讨论。
> **代码库**：[lipeidonggz/ai-study-helper-v2](https://github.com/lipeidonggz/ai-study-helper-v2)
> **证据标记**：✅ 项目实测；🤔 当前判断。
> **草稿状态**：仓库内草稿。主要证据来自一个模型、一个章节、57 条候选，不应外推为跨模型或跨语料结论。

---

## 1. 背景：这个项目要做什么，以及我们为什么觉得消歧不该难

`ai-study-helper-v2` 是一个面向普通 Windows 用户的本地文档学习问答 Agent。用户导入自己的文档后，系统需要帮助其检索、比较、归纳和追问，并让回答能够回到原文证据。为了让机器不只是临时读一段文字来回答，而是形成可检索、可复用、可追溯的知识，我们正在探索一层知识编译流程：从技术文章中抽取 claim，也就是可以独立判断真假的陈述，再组织成保留来源与关系的知识结构。

当前语料是一组公开技术文章。完整流程还没有在本文展开；对本文来说，只需要知道其中一个局部任务：

```text
原文 → 抽取基础 claim → 把复杂父 claim 拆成候选 claim → 逐候选消歧
```

例如，一条父 claim 可能同时表达原因和两个结果，结构拆分后得到内容更小的候选。进入最后一步时，每条候选必须脱离父句和原文也能被准确理解，否则用户或下游系统只看到其中一条时，就不知道它在说谁、对谁、在什么范围内成立。

我们最初确实认为这一步应该不难：

- **模型足够强**：使用 `deepseek-flash`，并且开启了 thinking 推理模式；
- **任务足够小**：只处理一条候选，不让它判断拆分、关系或原子性；
- **逐条输入**：57 条候选来自 30 条父 claim，即使同一父下有多条，也每条独立调用，避免兄弟候选互相污染；
- **上下文给得足够全**：父 claim、拆分依据的证据片段、候选所在完整原文 block 都一起提供给模型；
- **第一版提示词并不粗糙**：已经明确禁止拆分／合并、要求补出主语和核心论元、保持原意、不猜测，并限制只能使用输入中有依据的信息。

第一版提示词如下：

```text
你是知识工程师。给定父 claim、已经拆出的一个候选 claim 及其所在原文 block，只对这个候选做消歧，输出可独立理解的最终 claim。

【输入】

- candidate_id：候选标识，原样返回。
- parent_claim_text：候选所属的父 claim 原文。
- candidate_text：已经拆出的单条候选 claim。
- evidence_span：支持该候选的父 claim 或原文片段。
- context：父 claim 所在的完整原文 block。

【要求】

1. 只改写 candidate_text，不拆分、不合并、不删除候选，也不改变它与父 claim 的关系。

2. 找出 candidate_text 中每个谓词命题，使每个主语、必要情态／助动词和核心宾语／补足语都充分明确。被多个谓词共享的主语、情态、助动词、条件或主干动作要显式写出，使每条命题脱离父句后可以独立理解。

3. 代词、缺失成分或上位泛称若可由 parent_claim_text、evidence_span 或 context 唯一确定，就改成具体表达；名词性论元要保留决定对象、所属或范围的关键限定。已有明确名称和具体论元保持原样，不得把明确主体改成代词或上位泛称。

4. 只使用输入中有直接依据的信息。保留原意以及谓词关系、时间、条件、范围、数量、否定、情态、因果、措施目的和作者归因；不得增加无依据的事实、施事、评价或新关系。所需信息无法唯一确定时保持候选原表达，不猜测。

5. 只输出一个 JSON 对象，不得输出 Markdown、解释性前后缀或额外字段：

{
  "candidate_id": "输入中的 candidate_id",
  "disambiguated_claim": "消歧后的最终 claim"
}
```

这版提示词已经约束了不拆分、保留原意、不猜测和只使用输入依据。配合逐条输入、thinking 和完整上下文，我们当时预期它至少能稳定地处理这 57 条候选。

下面是一条真实输入。`candidate_id` 只是任务内用于对应结果的编号，不参与语义判断。为便于阅读，这里把压缩后的请求 JSON 展开了；实际运行时它将作为单条 user 消息发送，上面的提示词作为 system 消息。

```json
{
  "candidate_id": "a29.1",
  "parent_claim_text": "异步执行会带来结果协调、状态一致性以及子智能体之间错误传播方面的挑战。",
  "candidate_text": "异步执行会带来结果协调方面的挑战。",
  "evidence_span": "异步执行会带来结果协调、状态一致性以及子智能体之间错误传播方面的挑战。",
  "context": "Synchronous execution creates bottlenecks. Currently, our lead agents execute subagents synchronously, waiting for each set of subagents to complete before proceeding. This simplifies coordination, but creates bottlenecks in the information flow between agents. For instance, the lead agent can’t steer subagents, subagents can’t coordinate, and the entire system can be blocked while waiting for a single subagent to finish searching. Asynchronous execution would enable additional parallelism: agents working concurrently and creating new subagents when needed. But this asynchronicity adds challenges in result coordination, state consistency, and error propagation across the subagents. As models can handle longer and more complex research tasks, we expect the performance gains will justify the complexity."
}
```

第一版模型对它的输出是：

```json
{
  "candidate_id": "a29.1",
  "disambiguated_claim": "异步执行会带来结果协调方面的挑战。"
}
```

如果你只看这一条输出，它似乎没毛病：句子通顺，主语“异步执行”和核心判断“会带来结果协调方面的挑战”都很清楚；上下文里也确实出现了 `asynchronicity adds challenges in result coordination`。但对照完整句子，原文说的是多智能体系统里子智能体异步执行所带来的挑战，候选把它扩大成了泛泛的“异步执行”。

这只是一条即可读、但过宽的典型输出。

## 2. 57 条结果说明了什么

第一版 57 条全部返回合法 JSON，其中 28 条发生了改写、29 条保持原样。数字看起来不差，但人工查看输出后，问题很快分成三类。

**第一类：改得对。**

```text
输入：系统需要以持久化的方式执行代码。
输出：智能体系统需要以持久化的方式执行代码。
```

原句的“系统”太泛，补出原文讨论的智能体系统后，句子的主语才明确。

**第二类：该改但没改。**

输入候选：

> 异步执行会带来结果协调方面的挑战。

第一版模型把它原样返回了。句子通顺，也确实抓住了“异步执行带来协调挑战”这层意思；但原文限定的是多智能体系统中子智能体异步执行的情形，候选把范围放大到了泛泛的异步执行。因为它读得通、又没有明显语法缺口，模型觉得不需要动。

**第三类：动了笔，却没改对重点。**

输入候选：

> 系统被构建为能够恢复执行。

第一版输出：

> 系统被构建为能够从错误发生时智能体所在的位置恢复执行。

模型从原文补出了“从什么位置恢复”，这句话因此更具体了；但它没有解决更直接的歧义：“系统”到底是哪一个系统？独立读者仍然只能理解成某个泛泛的系统，而不知道这是原文作者所在团队构建的系统。模型改了可选细节，却漏掉了关键主语。

三类情况放在一起，说明第一版输出并不是简单的“改对／改错”二分：有时正确具体化，有时对明显歧义无动于衷，有时又花力气补了次要信息、却漏掉真正影响理解的部分。

所以第一版暴露的问题不是“模型不会写”，而是：**它知道要把候选写得清楚，却没有一个稳定的标准判断“现在是否已经足够清楚、这种具体化到底有没有必要”。** 当时我们并没有立刻想到定义 `valid`，而是先继续修正“应该怎么改”的指令。

## 3. 前半程：一直在教模型“应该怎么改”

接下来的几版，我们仍然在修改“怎么改”的规则，而且方向是规定得越来越细。

例如先加入了更强的候选边界限制：只解释候选中已有的模糊成分，不得把父 claim 里没出现的其他断言、原因、并列结果或细节补回来。又试过把任务缩到最小：先不处理整条 claim 的条件，只检查主语和核心宾语。也试过把规则几乎全部删掉，只告诉它目标——让候选脱离上下文也能准确理解。

有实际全量运行的几版如下。版本号来自实验记录，便于回查；它们不是分数单调上升的曲线。

| 当时的直接指导 | 57 条运行结果 | 结果 |
| --- | --- | --- |
| 第一版：补出主语和核心论元，保留原意 | 28 条改写 | 正确具体化、过度扩写和漏改混在一起 |
| 加入更强的候选边界：不要把父 claim 的其他内容搬回来 | 24 条改写、33 条保持 | 扩写减少，但开始漏掉明确需要补的指代和范围 |
| 暂时只查主语和核心宾语 | 16 条改写、41 条保持 | 更保守，范围问题被忽略 |
| 改成纯目标表述：让候选脱离上下文也能准确理解 | 29 条改写 | 模型为达到“可理解”，把更多父语境搬回候选 |

这些尝试有一个共同点：我们一直在回答 **“模型应该怎么改？”**。

规则写细了，模型开始机械执行，或者因为一条禁令把真正该补的东西也放掉；规则写松了、只给目标，模型又倾向于“多补一点肯定更完整”。在“很保守”和“很积极”之间来回摆了几轮之后，我们才逐渐意识到：模型缺少的不是更多操作指令，而是一个稳定的判断标准——**这一条现在到底算不算已经合格？如果已经合格，根本不应该改。**

对于会先进行 thinking 推理的模型，这个区别尤其重要。它会把提示词里的条件逐项拿来权衡。从实际输出看，当提示词只描述“应该怎么改”时，模型很少主动选择不改，而倾向寻找可改之处。相反，先要求判断是否达标时，它会考虑“不做修改”是否才是正确答案。

## 4. 转折：从“教步骤”改为“定义什么叫 valid”

前半程反复改“怎么改”的规则没有稳住结果，于是我们第一次改变了协议：不再只让模型输出改写后的 claim，而是先输出一个判断，再决定是否行动。

最初的三类定义很朴素：

- `valid`：候选自身已经明确、可独立理解，并且有原文依据；
- `needs_adjustment`：有原文依据，但主语、核心宾语等不明确，可以最小调整；
- `unsupported`：包含原文不支持的内容，或必要成分无法在不猜测的情况下恢复。

当判断为 `valid` 时，要求 `issues` 为空，最终 claim 与输入逐字相同；只有 `needs_adjustment` 才允许改动，而且是围绕列出的 issues 做最小修改。换句话说，思考的顺序从“怎么改”变成了“先决定该不该改”。

这个转变马上带来了一次明显改善：在一轮 57 条运行中，模型判断 47 条 valid、10 条 needs_adjustment，最后实际改写的正好也是 10 条，没有再出现“前面一个判断、后面另一套写法”的大面积脱节。

但新的问题也很快暴露：模型虽然更少乱改，却把 `valid` 判得太宽。与此同时，输入方式本身也在制造偏差。

### 4.1 先调整输入：从“给上游答案”到给原文语境

引入 `assessment` 时，输入里仍然保留着父 claim 和拆分时的证据片段。本意是让模型有更多依据；但这些内容本身也是上游模型的输出，可能已经有错误的泛称、遗漏或归属。把它们继续当标准答案，模型会沿用，甚至把已经拆掉的兄弟内容又拼回来。

于是我们暂时移除了父 claim 和 `evidence_span`，只留下候选及完整原文 block。57 条结果变成 42 valid、9 needs_adjustment、6 unsupported。回填确实少了，但新的误判出现了：原文只写 `we`，没有作者信息；只写 `Currently`，没有发布日期；离开章节上下文，模型也无法确认“系统”具体指哪类系统。6 条原本可判断的候选因此被拒收，问题不在候选，而在输入缺少原文已经隐含的归属、时间和章节语境。

再下一步，是把原文 block 升级为语境包：保留完整原文，同时增加作者、发布日期、章节标题与路径。结果变成 38 valid、19 needs_adjustment、0 unsupported。元数据误判消失了，但模型又开始主动给许多泛称补机构名。

最终固定下来的输入，每次只传候选和语境包，不传父 claim、`evidence_span`、同父的其他兄弟候选，也不传金标准：

```text
candidate_id
candidate_text
context = {
  text: 完整原文 block,
  author: 作者／机构,
  published_date: 发布日期,
  section_title: 章节标题,
  section_path: 章节路径
}
```

输入补齐之后，术语、时间和归属的处理也同步收紧：`Agent→智能体`、`subAgent→子智能体`、`multiAgent→多智能体`、`leadAgent→主智能体`；有明确发表日期时，“当前／目前”等依赖写作时点的表达要写成明确时间；第一人称按语义角色处理，只有作者确实是谓词的真实动作主体时才写作者名，表达系统需求或能力时不能机械改成机构名。

输入更齐全之后，判定仍然不稳定：我们还是没有找到一条足够稳定的 `valid` 规则。

### 4.2 一次推理记录让问题暴露出来

真正推动下一次修改的，是我们第一次认真查看了一条开启 thinking 后返回的推理记录。当时有一条候选：

> 异步执行会带来结果协调方面的挑战。

模型最终把它判成了 `valid`。单看结果，只能猜它是不是漏看了子智能体范围；但推理记录显示，它其实看到了原文中的 `across the subagents`，也反复问过“这个范围是不是必要的”。它先确认主语和宾语都清楚、句子能独立理解，又认为更概括但仍然成立的表达在 claim 中很常见，最后倾向于不改。

这段记录说明，问题不是“模型没看到歧义”，而是我们给出的 `valid` 定义优先级错了：模型把“句子读得通、更概括也说得通”排在了“保持原文适用范围”前面。于是我们第一次不再写新的改写步骤，而是直接改验收条件：

> `valid` 必须同时满足独立可理解和命题范围与原文一致；遗漏原文限定、使判断泛化的候选，即使句子通顺，也属于 needs_adjustment。

仅加入这一条后，57 条中有 28 条被判 valid、29 条 needs_adjustment。范围过宽的漏判减少了，但模型又滑向另一头：有些已经清楚、只是可以更具体的候选也被判成必须修改。

### 4.3 再校准：从“必须完整”收回到“可接受即可”

后续的修正都围绕同一条边界展开：

| 继续校准的问题 | 做法 | 结果或作用 |
| --- | --- | --- |
| 模型只看候选最像的那一句 | 要求通读完整 block，定位候选与前后文关系；例证要继承上位论断的成立条件 | “整个系统可能被阻塞”补回“在同步执行下” |
| 模型把可选细化也当必改 | 明确 `valid` 允许合理概括和非关键细节的省略，但不得删掉决定主体、对象或适用范围的关键词 | “异步执行会增加复杂性”限制回多智能体范围；“主智能体同步执行简化协调”可保持原样 |
| 相对时间没有落点 | 有发布日期时，把“当前／目前”等按日期消解；术语、第一人称按语义角色规范 | 消除依赖写作时点的表达和术语混用 |

最终基线在 57 条上得到 34 valid、23 needs_adjustment、0 unsupported，质量经项目人工复核为可接受。

这些实验最终收敛到一套判断标准。下面先完整列出冻结后的最终提示词，再拆解其中的关键判断。

## 5. 最终提示词与关键判断

### 5.1 冻结的最终提示词

最终冻结的版本是 `v0.17`。下面是完整提示词，正文与冻结版本逐字一致。

```text
你是知识工程师。给定一个已经拆出的候选 claim 及其所在原文 block，先判断候选是否已经是一条脱离原句和上下文也能准确理解的独立 claim；只有不满足时才做最小调整。

【输入】

- candidate_id：候选标识，原样返回。
- candidate_text：已经拆出的单条候选 claim。
- context：候选所依据的原文语境包，包含 `text`（完整原文 block）、`author`（作者／机构）、`published_date`（发布日期）、`section_title`（章节标题）、`section_path`（章节路径）；元数据用于消解作者第一人称、所属和时间范围，缺失字段不得猜测。

【判断标准】

判断前必须通读整个 context.text，定位候选在原文中的位置及它与前后文的语义关系，不能只依据候选对应的单句。若候选是上位论断、总述或机制下的例证、结果或具体展开，必须继承该上位内容中限定候选成立的条件、范围或时间；遗漏这些必要限定的候选不能判为 valid。只补回决定当前候选成立的必要条件，不得把并列的其他原因、结果或细节一并搬入。

检查候选的主语和核心宾语／补足语是否足以让读者不看父句和上下文也能准确理解：

- `valid`：候选作为独立 claim 已经可接受，不需要为正确性修改。候选应能脱离上下文理解，核心判断、谓词关系、情态和归属与 context 对应原文一致。允许合理概括：可以省略非关键的细节、并列方面或具体表现；但不得删除决定主语所指或适用范围的关键限定。可选细化不是合格的必要条件，判 valid 时保持原文。
- `needs_adjustment`：候选有 context 依据，但存在主语或核心宾语／补足语缺失、指代不明、上位泛称、必要范围或条件缺失等，使读者脱离上下文单独理解时产生误解或无法确定所指；或者删除了原文限定特定主体、对象或适用范围的关键词，将特定范围内的判断泛化为该类乃至所有对象的一般断言。即使概括后读得通或部分成立，也属于 needs_adjustment。
- `unsupported`：候选包含 context 不支持的内容，或必要的主语／论元在 context 中没有直接依据、无法在不猜测的情况下补足。

【调整规则】

1. 只处理这一条候选，不拆分、不合并、不删除候选。`valid` 时 issues 为空数组，disambiguated_claim 与 candidate_text 逐字相同。

2. `needs_adjustment` 时只修改 issues 指出的一个或多个问题，采用最小必要调整：

- 补出缺失的主语；每个谓词的主语分别判断，不把主句主语机械套给所有谓词；
- 将代词还原为 context 中明确的对象；
- 将上位泛称、过宽的宾语／补足语限定为输入中有依据的具体对象、所属或范围；
- 补回候选成立且忠实于原文所必需的范围或条件；多个谓词共享的主语、情态等必要时显式写出。

未列入 issues 的部分保持原文，不因可以更具体就主动扩写，不重写成更长的另一句话。

3. `unsupported` 时 issues 说明原因，disambiguated_claim 为空字符串；不得猜测，也不得把不支持的内容改写成看似合理的新事实。

4. 无论是否调整，都只使用候选自身和 context 中有直接依据的信息；保持候选的核心判断以及谓词关系、否定、情态、时间、数量、因果关系和措施目的方向。

5. 术语和指称规范：以下术语使用规范翻译：Agent—智能体；subAgent—子智能体；multiAgent—多智能体；leadAgent—主智能体。除专有名词、产品名、代码标识符和既有缩写外，领域术语必须使用规范中文，不得混用其他译词。若 context.author 已明确，第一人称只在该人称本身是谓词的真实动作主体时才写成具体作者或机构名称，最终 claim 不得保留无明确所指的“我们”；若第一人称所在句表达作者所要求的系统能力、系统需求、产品或客观状态，应根据语义把主语限定到相应的具体系统或对象，不得机械改成作者名。表示所属关系的 our 可写成具体作者或机构名称。若 context.published_date 明确，候选中的“当前”“目前”“现在”“如今”“迄今为止”等依赖写作时点的相对时间必须消解为明确时间，例如“截至 YYYY 年 M 月”或“在文章发表时（YYYY-MM-DD）”；最终 claim 不得保留没有明确时间锚点的上述指代词。

【输出】

只输出一个 JSON 对象，不得输出 Markdown、解释性前后缀或额外字段，字段顺序如下：

{
  "candidate_id": "输入中的 candidate_id",
  "assessment": "valid 或 needs_adjustment 或 unsupported",
  "issues": [
    {
      "component": "主语／核心宾语或补足语／必要性或范围限定等",
      "problem": "缺失／指代不明／泛称过宽／必要范围或条件缺失／输入不支持",
      "resolution": "实际采用的最小调整；unsupported 时说明原因"
    }
  ],
  "disambiguated_claim": "valid 时等于 candidate_text；needs_adjustment 时为最小调整后的完整 claim；unsupported 时为空字符串"
}
```

这条提示词先要求模型通读原文，再在三类判断中选一类，最后才决定是否调整。最值得展开的是 `valid` 的边界，以及“通读全文”怎样改变判断。

### 5.2 `valid` 表示已经可用，不要求继续改写

v0.17 的标准可以压缩成一句：**`valid` 表示候选已经可以作为最终 claim 使用，不要求继续改写。**

它包含三层。

#### 独立可理解

主语和核心宾语／补足语要足以让没看过上下文的读者理解。代词不明、上位泛称失去具体指代，通常需要调整。

#### 合理概括可以，删掉关键范围不行

候选 `异步执行会增加复杂性` 是一个边界样本。

原文说的是多智能体系统里智能体或子智能体的异步执行会带来结果协调、状态一致性、错误传播方面的挑战。“增加复杂性”可以看作对这些具体挑战的概括；但如果主语从“智能体／子智能体的异步执行”扩大到无范围的“异步执行”，判断就被泛化了。

最终基线把它限定为：

> 在多智能体系统中，异步执行会增加复杂性。

因此允许省略非关键细节或具体表现，不能删除决定主语所指或适用范围的关键词。

#### 可选细化不是合格的必要条件

- `从头重新启动智能体会让用户感到沮丧。` 已经清楚，不必强行补“当错误发生时”；
- `智能体的动态决策使调试更加困难。` 已经清楚，不必把父 claim 里另一个并列原因补回来；
- `主智能体对子智能体的同步执行简化了协调。` 已经清楚，补出机构或发表时间属于可选细化。

原文本身存在多种合理解读时，多种输出都可以接受。例如候选“系统需要在执行代码的过程中处理错误。”在 10 次独立调用中出现三种表述：

1. 智能体系统需要在执行代码的过程中处理错误。
2. 智能体系统需要在持久执行代码的过程中处理错误。
3. 智能体系统需要持久地执行代码，并在执行代码的过程中处理错误。

英文原句既可以理解为“既持久执行代码，也处理过程中的错误”，也可以理解为“边持久执行代码边处理错误”。三种都没有新增事实，只是粒度不同，因此全部接受。`valid` 不应要求唯一措辞或唯一拆法。

### 5.3 一个候选不能只看它所在的那一句

上面提到的“通读全文”具体改变了什么，一个例子最清楚。

语言中的限定经常跨句子存在。一个看似独立的句子，在原文中可能只是上位论断的一个例子。

例如：

> 整个系统可能因等待单个子智能体完成搜索而被阻塞。

它前面有 `For instance`，是“同步执行造成瓶颈”的例证。早期模型只看到“整个系统”这个主语太泛，把它改成了“多智能体研究系统整体”，却漏掉真正成立的上下文条件：“在同步执行下”。

加入“通读整个原文 block、定位候选与前后文关系”的规则后，输出变为：

> 在 Anthropic 的多智能体研究系统中，当主智能体同步执行子智能体时，整个系统可能因等待单个子智能体完成搜索而被阻塞。

判断顺序因此变成：先在完整原文中确定候选的论述位置，再判断它是否已完整表达该位置上的命题。

## 6. 质量稳定后，成本比预想更难压

v0.17 全量 57 条中：34 条 valid、23 条 needs_adjustment，全部 JSON 合法。输入 84,913 tokens，输出 65,878 tokens（含模型的 thinking 消耗），总耗时 49.83 秒。

这里的 49.83 秒是整批并发调用的总耗时。单条耗时来自并发调用过程中的请求时间，受排队影响，不能直接相加等于批次总耗时。

输入侧约 69% 命中缓存；输出 tokens 没有缓存，且高度长尾：

- 最小 110，中位数 551，平均 1,156，最大 7,774；
- `needs_adjustment` 只占 23/57，却消耗约 70.6% 的输出 tokens，平均成本约为 valid 的 3.55 倍；
- 输出最高的 10 条贡献约 61% 的总输出 tokens。

同一提示词、温度 0、开启 thinking 时，重复调用也不稳定。候选“主智能体对子智能体的同步执行简化了协调。”连续调用 10 次，3 次判 valid 原样返回，7 次判 needs_adjustment，补出机构或发表年份；单次输出在 440～2,850 tokens 间波动。候选“系统需要在执行代码的过程中处理错误。”的 10 次输出则在 1,199～5,474 tokens 间波动，但三种表述均可接受。

因此成本优化不能先删最终 JSON 字段：最终答案只占很小一部分，大头在推理过程。合理的下一步是用同一批 57 条冻结结果做回归，比较更短的提示词和更低 reasoning effort，而不是先牺牲质量。

## 7. 可复用检查清单

- [ ] 是否逐条处理候选，评估过兄弟候选互相污染的风险？
- [ ] 是否把上游父 claim 或旧证据误当成标准答案？
- [ ] 原文语境包是否提供作者、日期、章节等必要元数据？
- [ ] `valid` 是否同时要求独立可理解和范围忠实？
- [ ] 是否允许合理概括，同时禁止删除决定对象或成立前提的关键词？
- [ ] 模型是否通读原文并判断候选与前后文的关系？
- [ ] 可选细化是否被误当成必改要求？
- [ ] 是否允许原文多种合理解读对应多种可接受输出？
- [ ] token 统计是否包含推理消耗，是否观察了均值之外的长尾？
- [ ] 成本优化前是否冻结了质量基线和可接受变体？

## 8. 边界

- ✅ 项目实测：v0.17 在 57 条候选上 57/57 合法，质量经项目人工验收为可接受基线；
- ✅ 项目实测：去掉父 claim／证据片段会减少回填，但缺少作者、日期等元数据会增加误判；
- ✅ 项目实测：前述“主智能体同步执行子智能体简化协调”和“系统在执行代码过程中处理错误”两个候选，在相同配置、温度 0 下仍有多种表述；
- 🤔 当前判断：先判断再最小调整、语境包和范围忠实规则可能迁移到类似任务；
- 尚未验证：其他模型、其他语料、跨领域标签体系；
- 尚未完成：提示词规范化压缩、同父批量调用和较低推理档位的成本对照。

这项实验最重要的结论不是“最终提示词写了多少条规则”，而是：**先定义什么输出已经可以接受，再讨论模型怎么改。** 否则规则越加越多，模型仍会在漏改、过改和错改之间漂移。

## 9. 一页速查

```text
单条候选 + 原文语境包
→ 通读全文，定位候选与前后文关系
→ 先判 unsupported / valid / needs_adjustment
→ valid：原样输出，不追求更完整
→ needs_adjustment：只修影响理解或范围忠实的关键成分
→ 允许有依据的具体化与多种合理解读
→ 不把可选细化变成必改条件
→ 输出 tokens 包含 thinking，成本优化前先冻结质量基线
```

---

## 附录 A：原始文章章节

- **文章**：How we built our multi-agent research system
- **章节**：Production reliability and engineering challenges
- **作者**：Anthropic
- **发布日期**：2025-06-13
- **原文链接**：[Anthropic — How we built our multi-agent research system](https://www.anthropic.com/research/multi-agent-research-system)
- **实验中的语境**：实验使用该章节的三个原文 block。每条候选只接收其所属的那一个完整 block，并附带上述章节元数据。57 条候选中，21 条来自 block 1、22 条来自 block 2、14 条来自 block 3。

以下是三个 block 的英文原文，保留原文的段落和标点。block 编号是实验语料的分段标识，不是原文小标题。

**Block 1**

> In traditional software, a bug might break a feature, degrade performance, or cause outages. In agentic systems, minor changes cascade into large behavioral changes, which makes it remarkably difficult to write code for complex agents that must maintain state in a long-running process.
>
> Agents are stateful and errors compound. Agents can run for long periods of time, maintaining state across many tool calls. This means we need to durably execute code and handle errors along the way. Without effective mitigations, minor system failures can be catastrophic for agents. When errors occur, we can't just restart from the beginning: restarts are expensive and frustrating for users. Instead, we built systems that can resume from where the agent was when the errors occurred. We also use the model’s intelligence to handle issues gracefully: for instance, letting the agent know when a tool is failing and letting it adapt works surprisingly well. We combine the adaptability of AI agents built on Claude with deterministic safeguards like retry logic and regular checkpoints.

**Block 2**

> Debugging benefits from new approaches. Agents make dynamic decisions and are non-deterministic between runs, even with identical prompts. This makes debugging harder. For instance, users would report agents “not finding obvious information,” but we couldn't see why. Were the agents using bad search queries? Choosing poor sources? Hitting tool failures? Adding full production tracing let us diagnose why agents failed and fix issues systematically. Beyond standard observability, we monitor agent decision patterns and interaction structures—all without monitoring the contents of individual conversations, to maintain user privacy. This high-level observability helped us diagnose root causes, discover unexpected behaviors, and fix common failures.
>
> Deployment needs careful coordination. Agent systems are highly stateful webs of prompts, tools, and execution logic that run almost continuously. This means that whenever we deploy updates, agents might be anywhere in their process. We therefore need to prevent our well-meaning code changes from breaking existing agents. We can’t update every agent to the new version at the same time. Instead, we use rainbow deployments to avoid disrupting running agents, by gradually shifting traffic from old to new versions while keeping both running simultaneously.

**Block 3**

> Synchronous execution creates bottlenecks. Currently, our lead agents execute subagents synchronously, waiting for each set of subagents to complete before proceeding. This simplifies coordination, but creates bottlenecks in the information flow between agents. For instance, the lead agent can’t steer subagents, subagents can’t coordinate, and the entire system can be blocked while waiting for a single subagent to finish searching. Asynchronous execution would enable additional parallelism: agents working concurrently and creating new subagents when needed. But this asynchronicity adds challenges in result coordination, state consistency, and error propagation across the subagents. As models can handle longer and more complex research tasks, we expect the performance gains will justify the complexity.

## 附录 B：57 条输入候选 claim

下表列出 v0.17 全量基线实际送入模型的 57 条候选 `candidate_text`，按实验编号排列。编号只用于对应结果，不参与语义判断。每条候选的完整输入还包括其所属的上面三个原文 block 之一，以及作者、发布日期、章节标题和章节路径。

| 编号 | 输入候选 claim |
| --- | --- |
| a1.1 | 传统软件中的一个缺陷可能破坏某个功能。 |
| a1.2 | 传统软件中的一个缺陷可能降低性能。 |
| a1.3 | 传统软件中的一个缺陷可能导致服务中断。 |
| a3.1 | 智能体系统中的微小变更会级联为大型行为变化。 |
| a3.2 | 编写必须在长时间运行进程中维护状态的复杂智能体的代码会变得非常困难。 |
| a3.3 | 复杂智能体必须在长时间运行进程中维护状态。 |
| a6.1 | 智能体可以长时间运行。 |
| a6.2 | 智能体可以在多次工具调用之间维持状态。 |
| a7.1 | 智能体可以长时间运行。 |
| a7.2 | 智能体可以在多次工具调用之间维持状态。 |
| a7.3 | 系统需要以持久化的方式执行代码。 |
| a7.4 | 系统需要在执行代码的过程中处理错误。 |
| a10.1 | 从头重新启动智能体成本高昂。 |
| a10.2 | 从头重新启动智能体会让用户感到沮丧。 |
| a11.1 | 系统被构建为能够恢复执行。 |
| a11.2 | 系统被构建为能够以错误发生时智能体所在的位置为起始位置恢复执行。 |
| a12.1 | 在某个工具失败时告知智能体并让它作出适应，是利用模型智能来妥善处理问题的一个例子。 |
| a13.1 | 系统结合的对象包括基于Claude构建的AI智能体的适应性与重试逻辑。 |
| a13.2 | 系统结合的对象包括定期检查点等确定性保障措施。 |
| a13.3 | AI智能体是基于Claude构建的。 |
| a13.4 | 定期检查点属于系统的确定性保障措施。 |
| a15.1 | 智能体会作出决策。 |
| a15.2 | 智能体作出的决策是动态的。 |
| a17.1 | 智能体的动态决策使调试更加困难。 |
| a17.2 | 智能体的跨运行非确定性使调试更加困难。 |
| a17.3 | 用户报告智能体找不到明显信息。 |
| a17.4 | Anthropic团队无法看清智能体找不到明显信息的原因。 |
| a18.1 | 增加完整的生产环境追踪使Anthropic团队能够诊断智能体失败的原因。 |
| a18.2 | 增加完整的生产环境追踪使Anthropic团队能够系统性地修复问题。 |
| a19.1 | 除标准可观测性之外，Anthropic团队还监控智能体的决策模式和交互结构。 |
| a19.2 | Anthropic团队不监控单个对话的内容，以维护用户隐私。 |
| a20.1 | 对智能体决策模式和交互结构的高层次可观测性有助于诊断根本原因。 |
| a20.2 | 对智能体决策模式和交互结构的高层次可观测性有助于发现意外行为。 |
| a20.3 | 对智能体决策模式和交互结构的高层次可观测性有助于修复常见故障。 |
| a21.1 | 智能体系统是由提示、工具和执行逻辑组成的高度有状态网络。 |
| a21.2 | 智能体系统几乎连续运行。 |
| a22.1 | 智能体系统几乎连续运行。 |
| a22.2 | 部署更新时，智能体可能处于其流程中的任意位置。 |
| a23.1 | 更新智能体系统时需要仔细协调。 |
| a23.2 | 更新智能体系统时，仔细协调是为了防止有益的代码变更破坏现有智能体。 |
| a25.1 | 系统采用彩虹部署来避免干扰运行中的智能体。 |
| a25.2 | 系统采用彩虹部署时，同时保持旧版本和新版本运行。 |
| a25.3 | 系统采用彩虹部署时，逐渐将流量从旧版本转移到新版本。 |
| a26.1 | 截至2025年6月，主智能体同步执行子智能体。 |
| a26.2 | 截至2025年6月，主智能体等待每组子智能体完成后再继续。 |
| a27.1 | 主智能体对子智能体的同步执行简化了协调。 |
| a27.2 | 主智能体对子智能体的同步执行会在智能体之间的信息流中造成瓶颈。 |
| a27.3 | 主智能体无法引导子智能体。 |
| a27.4 | 子智能体之间无法协调。 |
| a27.5 | 整个系统可能因等待单个子智能体完成搜索而被阻塞。 |
| a28.1 | 智能体可以同时工作。 |
| a28.2 | 智能体可以在需要时创建新的子智能体。 |
| a29.1 | 异步执行会带来结果协调方面的挑战。 |
| a29.2 | 异步执行会带来状态一致性方面的挑战。 |
| a29.3 | 异步执行会带来子智能体之间错误传播方面的挑战。 |
| a30.1 | 随着模型能够处理更长、更复杂的研究任务，预计异步执行子智能体将带来性能收益。 |
| a30.2 | 异步执行会增加复杂性。 |
