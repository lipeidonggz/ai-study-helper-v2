# 设计文档

本目录收录 ai-study-helper v2 的当前设计基线。旧仓库资料不自动进入本项目的设计和实现上下文。

设计文档以 Markdown 为唯一源文件；GitHub 直接渲染。若后续需要独立文档站，应由这批 Markdown 生成，不另行维护一套 HTML 源文件。

## 当前状态

- 阶段：实现阶段，027 claim-aware 引用标注已完成，028 评测失败分类拆分已实现。
- 实现状态：桌面运行链、入库、collection 快照、文档工作台、后台交付、检索与 Agent 运行链、流式问答、本地 trace 诊断和逐 criterion 评测判定已实现。
- LLM Wiki 初版：069–074 已完成 snapshot topic map、身份账本、topic build/search、topic 叙述页、增量更新和 Agent 三工具接入；真实 c13 的主题 rediscovery 成立，主 Agent 的开放找全效果继续由 BL-0012 跟踪。
- 知识组织 v1.0：16 号已由沛东确认并成为当前设计基线，固定 15 篇全量叶节点证据挂接和 c13-003 候选原文接入链路已跑通；093 已完成真实问答、trace、成本边界和反向解释验收。原 16 号探索稿作为 v0 历史归档保留；回答证据选择和默认上下文成本仍需后续优化。
- Profile 抽取第一阶段已实现 Profile 管理、Preview Run、文档清单和 Profile 比较，并补充
  总量优先的成本反馈、运行中动效、带持久缓存的英文证据翻译和按原文顺序的候选覆盖视图；
  076–080 已完成批次验收，反向解释和 B 级决策均已确认。
  旧 11 号实现不再作为新方向基线。
- Profile-Driven LLM Wiki 的总体设计入口已收敛到 13 号文档；11 号保留为历史设计与失败
  依据，12 号保留为过去的 Profile 抽取设计记录；13 号已自包含吸收其中仍有效的内容。
  083 保留单篇到 15 篇的闭环验收，084
  记录规模化就绪 P0 的持久化 Topic／Group 向量、active map 和自适应证据选择。13 号
  §3.8、§6.7、§7.6、§7.7、§8.7 已记录下一版“检索契约反推编译产物”原则、Topic／Group
  全局收敛、Profile Aspect Schema、Catalog-first Aspect 编译以及 Aspect-aware 检索。
  086 已验证 merge-only 消除 Group 膨胀，但三次重复编译仍有 Group 边界漂移并导致一次地图
  c13 回退；当前阻断待设计审核。13 号第 7 节已改写为“Candidate→Topic→Group 增量 Ledger”
  目标设计，旧一次性 v4 流程移入历史附录 C。087–089 已实现 Topic／Group Ledger 计划与
  executor 主路径、候选同级 `summaries[]`、7.6 WorkSet Topic 身份解析、判断审计和 typed
  Topic operation；真实新 Extraction Run 与 c13 复核仍待应用所有者重启后执行。
- 当前工作：全部 active Judge criteria 已迁移到 v4；c14 为 9/10，c15 达到 9/10；cf-001 收敛为“目标范围可见”并以 10/10 通过；cf-002 新数据 10/10 通过，稳定同时说明能力边界和文档指代不明。c13 原题恢复与千篇规模检索链路登记为 [BL-0012](development/backlog.md)；全量用例回归待统一执行。

## 设计基线

| 编号 | 主题 | 状态 |
| --- | --- | --- |
| [01](design/01-product-requirements.md) | 产品需求、问题空间、范围和质量属性 | 已审核 · 实现基线 |
| [02](design/02-how-to-build-an-agent.md) | Agent 开发方法与知识面 | 已审核 · 实现基线 |
| [03](design/03-cases-and-gold-standard.md) | 用例与金标准 | v0.10 · 实现基线 |
| [04](design/04-architecture-design-method.md) | 架构设计方法 | 已审核 · 实现基线 |
| [05](design/05-storage-and-retrieval-strategy.md) | 存储结构与检索策略 | 已审核 · 实现基线 |
| [06](design/06-retrieval-pure-agent.md) | 检索工具、Agent 循环、提示词、trace 与部署 | 已审核 · 实现基线 |
| [07](design/07-html-ingestion-design.md) | HTML 入库与 collection 快照 | 已审核 · 实现基线 |
| [08](design/08-evaluation-console-design.md) | 评测台、诊断与回归 | 已审核 · 实现基线 |
| [09](design/09-technology-selection.md) | 技术选型与总体架构 | v0.4 · 实现基线 |
| [10](design/10-document-detail-design.md) | 文档详情页信息架构与数据边界 | 已审核 · 首版实现基线 |
| [11](design/11-llm-wiki-compilation.md) | LLM Wiki 全库编译、主题台账、页面与回源 | 历史设计与实现记录；新方向以 12 号为准 |
| [12](design/12-profile-driven-wiki-extraction.md) | Profile 驱动的候选抽取、条目页与受控导航链接 | 历史设计记录；有效内容已吸收到自包含的 13 号设计 |
| [13](design/13-profile-driven-wiki-evidence-retrieval.md) | Profile-Driven LLM Wiki 开放主题证据检索总体设计 | 增量 Ledger 第 7 节目标设计 · v6 WorkSet 实现；历史 v4 见附录 B |
| [14](design/14-dual-entry-concept-function-knowledge-index.md) | 双入口概念—功能知识索引与开放视角证据检索 | 候选设计 · 待审核，不替换 13 号基线 |
| [15](design/15-双分面关系知识组织模型.md) | 以知识对象域分面与关系分面组织知识库并支持找全检索 | 讨论中的候选设计 · 当前先验证关系分面 |
| [15.1](design/15.1-关系观察轴与二级关系设计.md) | 关系观察轴、部分轴下二级关系及其验证设计 | 候选设计 · 轴线待盲审，尚未冻结 |
| [16](design/16-使用角色驱动的领域知识组织.md) | 使用角色驱动的领域知识组织：角色任务框架、全量叶节点证据挂接、24 分支选叶和候选原文接入 | v1.0 设计基线（已确认）· 固定 15 篇证据闭环和 c13-003 端到端链路已跑通 · 默认上下文成本和回答证据选择仍待优化 |
| [17](design/17-叶节点编译知识与混合证据检索.md) | 叶节点编译知识、知识需求、证据绑定与混合证据检索 | v0.2 设计草案 · 从会话恢复 · 16 号框架下与 18 并列的 evidence-first 独立探索路线，不受 18 约束 |
| [18](design/18-文档知识编译与可溯源知识树图.md) | 文档知识编译的 claim-first 树图结合路线：多粒度语义单元、父项保留与递归派生、独立去重归并、树路由、跨叶关系与可溯源知识树图 | v0.17设计草案 · 现行阶段1抽取→2校对→3派生→4校验→5归并→6翻译→7路由→8叶内编译→9关系→10查询；2B暂缓 |
| [18.2](design/18.2-知识编译claim合理性评价方法论v1.0初稿.md) | 知识编译 claim 合理性评价方法论：原文有据、保真、灰区、多结果与金标准治理 | v1.0 方法来源 · 不再直接充当阶段2A或阶段4操作协议 |
| [18.3](design/18.3-阶段一源claim抽取设计初稿.md) | 阶段1：以原句为默认单位整理源断言，去掉非断言并合并必要依赖；含输入输出、忠实性、v1.6实验、覆盖验收与V70历史登记 | 设计草案 v0.2 · 待负责人确认 |
| [18.4](design/18.4-阶段二源claim校对与规范化设计初稿.md) | 阶段2：两条产出要求、第一人称全局政策与2B隔离验收设计；当前仅运行2A，2A输出作为暂定父项进入主线原型 | v0.31设计修订稿 · 下游阶段编号已同步；2B-O/C暂缓，设计保留，当前主线不调用 |
| [18.5](design/18.5-阶段三至四派生与校验闭环设计初稿.md) | 阶段三至四派生与校验闭环：阶段3提示词由公共底座加一条独立关系模块组成；先顶层拆分，或对单条claim按中心谓词选择一条已启用关系规则；含CAU/CON/PUR/MEC/TMP/CMP/EX/STR/ALT/EVD/OTH类目位置；阶段4只校验不查重，accepted交阶段5归并 | v2.4设计草案 · 底座与CAU统一因果规则已有未冻结草案；其余关系规则待逐族定稿，路由未设计，真实调用待实现 |
| [18.6](design/18.6-语义单元去重与归并设计初稿.md) | 阶段5独立去重与归并：合法accepted记录按命题等价归为canonical语义单元或追加occurrence；同一知识多章节来源全部保留，不判失败、不丢弃；定义代表文本、失效撤销和下游边界 | v0.1设计初稿 · 位于阶段4与阶段6翻译之间，不进入阶段3、4提示词；算法、误合并边界、金标准与实现待定 |

01–09 已于 2026-10-20 审核，并作为当前实现基线；03 已于 2026-10-29 完成 c6、c8、c11、c13、c14 和 c15 判据修订并更新为 v0.10，09 已依据 ADR 0004 更新为 v0.4。后续修改必须保留变更原因，同时更新本索引。

## 记录分类

实现阶段不在设计基线中追加流水账。不同类型的记录使用不同入口：

| 位置 | 用途 | 命名 |
| --- | --- | --- |
| [`design/`](design/) | 已审核的产品与架构设计基线 | `NN-短描述.md` |
| [`decisions/`](decisions/) | 技术取舍与 ADR | `NNNN-短描述.md` |
| `development/slices/` | 垂直切片的实现记录 | `NNN-短描述.md` |
| `development/experiments/` | 性能、质量和兼容性实验 | `YYYY-MM-DD-短描述.md` |
| `development/references/` | 外部论文、规范和资料的本地中文译稿与研究笔记 | `短描述.md` |
| `development/design-thinking.md` | 尚未定稿但值得跨切片保留的设计思考与假设 | 固定文件，条目使用 `T-NNN` |
| `publishing/` | 面向外部读者的文章草稿 | `NN-短描述.md` |
| `operations/` | 安装、排障、备份与升级说明 | 按使用场景命名 |

临时任务、进行中状态和开放式讨论优先放在 GitHub Issue、Project 或 PR；只有形成长期结论后才整理进 `docs/`。

当前已记录：

- [实现待办](development/backlog.md)
- [设计思考记录](development/design-thinking.md)
- [Function-Relation-First LLM Wiki 讨论稿](development/function-relation-first-llm-wiki.md)
- [功能关系分类评审稿](development/function-relation-taxonomy-review.md)
- [语料自发现功能关系模式简明思路](development/corpus-discovered-function-relations.md)
- [开放关系类型发现论文中文译稿](development/references/open-relation-type-discovery-papers.md)
- [Claimify 事实性 claim 抽取与评测论文中文译稿](development/references/claimify-factual-claim-extraction-evaluation-zh.md)
- [对外文章草稿](publishing/README.md)
- [对外文章写作规范](publishing/writing-guide.md)
- [异步 GitHub 交付与依赖门禁](operations/async-github-delivery.md)
- [0001 · 文档与实现记录结构](decisions/0001-documentation-and-record-structure.md)
- [0002 · 使用 PyInstaller one-folder 分发后端](decisions/0002-package-backend-as-pyinstaller-directory.md)
- [0003 · Windows 按用户安装与本地数据根](decisions/0003-windows-installer-and-data-root.md)
- [0004 · 使用轻量确定性语言检测](decisions/0004-lightweight-language-detection.md)
- [0005 · 代码注释与可读性门禁](decisions/0005-code-quality-gates.md)
- [0006 · 使用当前 HTML 入库快照作为检索基线](decisions/0006-use-current-html-corpus-for-retrieval-baseline.md)
- [0007 · 人-AI 协同控制模型（试行中）](decisions/0007-human-ai-collaboration-control-model.md)
- [0008 · Harness 统一计算 Tool Observation token](decisions/0008-harness-owned-result-token-accounting.md)
- [0009 · 单开发壳承载产品和评测](decisions/0009-development-shell-with-compiled-evaluation.md)
- [0010 · 评测用例与用例集采用草稿、不可变修订版和显式启用](decisions/0010-evaluation-case-and-suite-revision-workflow.md)
- [0011 · 使用单 JSON 结构化 ReAct 响应协议](decisions/0011-structured-react-response-protocol.md)
- [0012 · 由 Harness 组织 claim 级引用标注](decisions/0012-harness-owned-claim-citation-annotation.md)
- [0013 · 引用语义支持采用候选与人工复核门禁](decisions/0013-semantic-citation-support-review-gate.md)
- [0014 · 同一证据块优先使用全文而不是命中片段](decisions/0014-prefer-full-evidence-over-snippets.md)
- [0015 · 有界恢复合法 finish 后的序列化尾随内容](decisions/0015-bounded-finish-serialization-recovery.md)
- [0016 · 证据覆盖范围不得小于结论影响范围](decisions/0016-evidence-scope-cannot-exceed-tool-results.md)
- [0017 · 精确 block 读取与显式章节范围](decisions/0017-exact-block-read-and-explicit-section-scope.md)
- [0018 · 引用语义支持阶段性改为软质量门禁](decisions/0018-citation-support-as-soft-quality-gate.md)
- [0019 · 使用角色驱动的领域知识组织确立为 v1.0 设计基线](decisions/0019-role-driven-knowledge-organization-v1.md)
- [0020 · 文档知识编译采用 claim-first 的树图结合路线（已接受）](decisions/0020-claim-first-document-knowledge-compilation.md)
- [0008 · Harness 统一计算 Tool Observation token](decisions/0008-harness-owned-result-token-accounting.md)
- [切片控制契约与证据包模板](development/slices/TEMPLATE.md)
- [001 · 桌面 sidecar 最小启动链（已完成）](development/slices/001-desktop-sidecar-bootstrap.md)
- [002 · PyInstaller one-folder sidecar 与 release 冒烟（已完成）](development/slices/002-packaged-sidecar.md)
- [003 · Windows 安装、首次启动与数据保留（已完成）](development/slices/003-windows-installer.md)
- [004 · HTML 导入与结构预览（已完成）](development/slices/004-html-ingestion-preview.md)
- [004 · HTML 导入人工验收清单（已完成）](development/manual-tests/004-html-ingestion.md)
- [005 · SQLite 文档身份与版本登记（已完成）](development/slices/005-sqlite-document-registry.md)
- [005 · 文档保存人工验收清单（已完成）](development/manual-tests/005-document-persistence.md)
- [006 · Qwen embedding 与 dense／关键词双索引（已完成）](development/slices/006-embedding-dual-index.md)
- [007 · collection 快照、manifest 与原子发布（已完成）](development/slices/007-collection-snapshot-publish.md)
- [008 · 后台入库任务编排（已完成）](development/slices/008-background-ingestion-orchestration.md)
- [009 · 用户模型设置与 embedding Key 连通性（已完成）](development/slices/009-model-settings-onboarding.md)
- [010 · 入库工作台（已完成）](development/slices/010-ingestion-workbench.md)
- [010 · 入库工作台人工验收清单（待补充）](development/manual-tests/010-ingestion-workbench.md)
- [011 · 文档详情页（已完成）](development/slices/011-document-detail.md)
- [011 · 文档详情页人工验收清单（待验收）](development/manual-tests/011-document-detail.md)
- [012 · 入库任务串行执行与中断恢复（已完成）](development/slices/012-ingestion-task-runtime.md)
- [012 · 入库任务运行与恢复人工验收清单（已完成）](development/manual-tests/012-ingestion-task-runtime.md)
- [013 · 入库工作台交互优化（已完成）](development/slices/013-ingestion-workbench-ux.md)
- [013 · 入库工作台交互优化人工验收清单（已完成）](development/manual-tests/013-ingestion-workbench-ux.md)
- [014 · 本地时间显示与 UTC 时间戳契约（已完成）](development/slices/014-local-time-timestamp-contract.md)
- [014 · 本地时间显示人工验收清单（已完成）](development/manual-tests/014-local-time-timestamp-contract.md)
- [015 · GitHub 后台交付与失败可见性（已完成）](development/slices/015-background-delivery.md)
- [016 · 检索确定性读取层（已完成）](development/slices/016-retrieval-read-layer.md)
- [017 · 混合检索 search_blocks（已完成）](development/slices/017-hybrid-search.md)
- [018 · Agent Runtime 主循环（已完成）](development/slices/018-agent-runtime-core.md)
- [019 · Agent 与检索统一设置页（已完成）](development/slices/019-agent-settings.md)
- [019 · Agent 与检索统一设置页人工验收清单（已完成）](development/manual-tests/019-agent-settings.md)
- [020 · 流式问答工作台（已完成）](development/slices/020-streaming-chat.md)
- [020 · 流式问答工作台人工验收清单（已完成）](development/manual-tests/020-streaming-chat.md)
- [021 · Trace 持久化与本地诊断（已完成）](development/slices/021-trace-persistence.md)
- [021 · Trace 本地诊断人工验收清单（已完成）](development/manual-tests/021-trace-local-diagnostics.md)
- [022A · 评测执行内核与只读用例目录（已完成）](development/slices/022-evaluation-execution-core.md)
- [022B · 评测用例、用例集编写与快速试跑（已完成）](development/slices/022B-evaluation-authoring.md)
- [022A · 评测执行内核人工验收清单（已完成）](development/manual-tests/022-evaluation-execution-core.md)
- [022B · 评测用例与用例集编写人工验收清单（已完成）](development/manual-tests/022B-evaluation-authoring.md)
- [023A · 程序 Checker 与 LLM Judge（已完成）](development/slices/023A-evaluation-judgment.md)
- [023A · 程序 Checker 与 LLM Judge 人工验收清单（已完成）](development/manual-tests/023A-evaluation-judgment.md)
- [023B · 生效判定绑定与 N/K 聚合（已完成）](development/slices/023B-evaluation-aggregation.md)
- [023B · 生效判定绑定与 N/K 聚合人工验收清单（已完成）](development/manual-tests/023B-evaluation-aggregation.md)
- [024A · 评测结果矩阵（已完成）](development/slices/024A-evaluation-result-matrix.md)
- [024A · 评测结果矩阵人工验收清单（已完成）](development/manual-tests/024A-evaluation-result-matrix.md)
- [024B · 基线管理与跨 run 比较（已完成）](development/slices/024B-evaluation-baseline-comparison.md)
- [024B · 基线与比较人工验收清单（已完成）](development/manual-tests/024B-evaluation-baseline-comparison.md)
- [025 · 长答案引用支持分批检查（已完成）](development/slices/025-evaluation-citation-support-batching.md)
- [025 · 引用支持分批检查人工验收清单（已完成）](development/manual-tests/025-citation-support-batching.md)
- [026 · 结构化 ReAct 输出协议（已完成）](development/slices/026-structured-react-protocol.md)
- [026 · 结构化 ReAct 人工验收清单（已完成）](development/manual-tests/026-structured-react-protocol.md)
- [027 · Claim-aware 引用标注（已完成）](development/slices/027-claim-aware-citation-annotation.md)
- [027 · Claim-aware 引用标注人工验收清单（已完成）](development/manual-tests/027-claim-aware-citation-annotation.md)
- [028 · 拆开边界违规、跨项检查与引用切分版本（已完成，待合并后复跑）](development/slices/028-evaluation-check-separation.md)
- [029 · 引用标注分批与联合支持判定（已完成，待真实重判）](development/slices/029-citation-evaluation-reliability.md)
- [029 · 引用评测可靠性人工验收（待验收）](development/manual-tests/029-citation-evaluation-reliability.md)
- [030 · Agent 证据强度与转折保真（已否决，前提被人工复核推翻）](development/slices/030-agent-claim-strength-fidelity.md)
- [031 · 引用语义同一性与判官稳定性校准（已完成）](development/slices/031-citation-semantic-calibration.md)
- [031 · 引用语义与 annotation 校准人工验收（已完成）](development/manual-tests/031-citation-semantic-calibration.md)
- [2026-10-26 · citation-rubric-v7 语义与稳定性校准](development/experiments/2026-10-26-citation-rubric-v7-calibration.md)
- [2026-10-26 · 引用语义支持候选与人工复核门禁](development/experiments/2026-10-26-citation-support-review-gate.md)
- [2026-10-28 · 提示词语义对齐：来源元门禁迭代记录](development/experiments/2026-10-28-prompt-semantic-alignment.md)
- [2026-10-28 · c8 chat-v14 跨来源综合校准](development/experiments/2026-10-28-c8-chat-v14-synthesis.md)
- [2026-10-28 · c9 新数据基线](development/experiments/2026-10-28-c9-fresh-baseline.md)
- [2026-10-28 · c10 新数据基线](development/experiments/2026-10-28-c10-fresh-baseline.md)
- [2026-10-28 · c11 新数据基线](development/experiments/2026-10-28-c11-fresh-baseline.md)
- [2026-10-28 · c12 新数据基线](development/experiments/2026-10-28-c12-fresh-baseline.md)
- [2026-10-29 · c13 新数据基线](development/experiments/2026-10-29-c13-fresh-baseline.md)
- [2026-10-31 · LLM Wiki 证据地图 c13-003 探索](development/experiments/2026-10-31-llm-wiki-evidence-map-c13.md)
- [2026-11-01 · LLM Wiki 全库编译与 c13 固定快照验证](development/experiments/2026-11-01-llm-wiki-compilation.md)
- [2026-11-12 · 5.1 概念索引紧凑协议性能实验](development/experiments/2026-11-12-stage51-compact-protocol-performance.md)
- [2026-11-12 · 5.1 v5 最新单篇运行产出复核](development/experiments/2026-11-12-stage51-v5-output-gap-review.md)
- [2026-11-12 · 5.1 术语与义项判断拆分及最终摘要实验](development/experiments/2026-11-12-stage51-stage-split-summary.md)
- [2026-11-13 · 5.1 v12 阶段系统提示词与 O2 稳定性实验](development/experiments/2026-11-13-stage51-v12-stage-prompts-o2.md)
- [2026-11-13 · 5.1 v14 分量信封与纯摘要协议实验](development/experiments/2026-11-13-stage51-v14-component-envelopes.md)
- [2026-11-13 · 5.1 v16 术语信息增量资格实验](development/experiments/2026-11-13-stage51-v16-information-increment.md)
- [2026-11-13 · 5.1 v17 术语独立指称资格实验](development/experiments/2026-11-13-stage51-v17-independent-reference.md)
- [2026-11-13 · 关系抽取三波实验与当前基线](development/experiments/2026-11-13-stage51-direct-relations.md)
- [2026-11-16 · D04 整篇文档单次约束抽取实验](development/experiments/2026-11-16-whole-document-constrain-probe.md)
- [2026-11-13 · 当前 15 篇知识库的找全类问题集](development/experiments/2026-11-13-agent-exhaustive-question-set.md)
- [2026-11-17 · FrameNet 框架词元对 C15 的来源流转覆盖实验](development/experiments/2026-11-17-framenet-c15-lexical-coverage.md)
- [2026-11-18 · 角色卡候选 thinking 生成与第二阶段归并实验](development/experiments/2026-11-18-audience-generation-and-merge.md)
- [2026-11-19 · 角色候选生成提示词三次回放](development/experiments/2026-11-19-role-candidate-generation.md)
- [2026-11-20 · 任务树直接生成知识主题 A 实验](development/experiments/2026-11-20-task-tree-direct-topic-generation.md)
- [2026-11-21 · 知识主题生成的两层语义审查闭环实验](development/experiments/2026-11-21-topic-semantic-review-loop.md)
- [2026-11-21 · 任务树到知识需求再到候选知识主题的两阶段实验](development/experiments/2026-11-21-task-to-knowledge-need-pipeline.md)
- [2026-11-22 · 任务树直接生成知识主题森林实验](development/experiments/2026-11-22-direct-task-tree-to-knowledge-topics.md)
- [2026-11-22 · 三棵任务树的知识主题充分性审查](development/experiments/2026-11-22-task-tree-knowledge-topic-sufficiency.md)
- [2026-11-22 · 树 2 知识主题对树 1 任务的跨树充分性审查](development/experiments/2026-11-22-tree2-topics-for-tree1-task-sufficiency.md)
- [2026-11-22 · 三套冻结知识森林对三棵任务树的 3×3 覆盖审查](development/experiments/2026-11-22-three-task-trees-knowledge-forest-coverage.md)
- [2026-11-23 · 角色知识框架展开与架构师覆盖候选实验](development/experiments/2026-11-23-role-knowledge-framework-expanded-candidate.md)
- [2026-11-23 · 角色知识框架提示词减法实验](development/experiments/2026-11-23-role-knowledge-framework-prompt-reduction.md)
- [2026-11-23 · 角色知识框架两阶段分层生成思路](development/experiments/2026-11-23-角色知识框架两阶段分层生成.md)
- [2026-11-24 · 知识库证据挂接实验](development/experiments/2026-11-24-知识库证据挂接.md)
- [2026-11-25 · 证据挂接跨块泛化实验](development/experiments/2026-11-25-证据挂接跨块泛化.md)
- [2026-11-25 · 叶节点颗粒度审计与拆分实验](development/experiments/2026-11-25-叶节点颗粒度审计与拆分.md)
- [2026-11-27 · 固定 15 篇文档的全量叶节点证据挂接实验](development/experiments/2026-11-27-15-doc-leaf-attachment.md)
- [2026-11-27 · 使用角色驱动的领域知识组织 v0 设计草稿（历史归档）](development/experiments/2026-11-27-role-knowledge-design-v0-draft.md)
- [2026-10-29 · Judge reason-first 输出顺序校准](development/experiments/2026-10-29-judge-reason-first.md)
- [2026-10-29 · c13 开放范围补充检索问题分析](development/experiments/2026-10-29-c13-open-scope-retrieval-analysis.md)
- [2026-10-29 · c14 新数据基线](development/experiments/2026-10-29-c14-fresh-baseline.md)
- [2026-10-29 · c15 新数据基线](development/experiments/2026-10-29-c15-fresh-baseline.md)
- [2026-10-29 · active Judge v3 全量迁移](development/experiments/2026-10-29-judge-v3-active-migration.md)
- [2026-10-29 · cf-001 新数据基线](development/experiments/2026-10-29-cf001-fresh-baseline.md)
- [2026-10-29 · cf-002 新数据基线](development/experiments/2026-10-29-cf002-fresh-baseline.md)
- [032 · 判定总 Token 用量展示（待人工验收）](development/slices/032-judge-token-usage-visibility.md)
- [033 · 异步 GitHub 交付与依赖门禁（已完成）](development/slices/033-async-github-delivery-gate.md)
- [034 · c2-001 指标归属金标准修订（待确认）](development/slices/034-c2-metric-attribution.md)
- [035 · Agent 因果关系与权衡保真（暂停，等待 036 判官冻结）](development/slices/035-agent-causal-relation-fidelity.md)
- [036 · 引用上下文包与判官职责拆分（已完成）](development/slices/036-citation-context-and-judge-separation.md)
- [037 · 引用语义支持候选与人工复核门禁（待确认）](development/slices/037-citation-support-review-gate.md)
- [038 · 引用证据全文覆盖截断片段（已完成）](development/slices/038-citation-evidence-full-text-merge.md)
- [039 · 结构化 finish 尾随序列恢复（已完成）](development/slices/039-structured-finish-recovery.md)
- [040 · Agent 通用证据作用域约束（已完成）](development/slices/040-agent-evidence-scope.md)
- [041 · Agent 工具输出契约与精确读取范围（已完成）](development/slices/041-agent-tool-output-and-exact-scope.md)
- [042 · 评测结果矩阵与判定导航优化（已完成）](development/slices/042-evaluation-result-ux.md)
- [043 · 引用标注的结构过滤与来源元门禁（已完成）](development/slices/043-citation-annotation-scope-rules.md)
- [044 · 引用标注的表格行联合证据覆盖（已完成）](development/slices/044-citation-table-evidence-coverage.md)
- [045 · 引用语义支持改为软质量门禁（已完成）](development/slices/045-citation-support-soft-quality-gate.md)
- [046 · c6 通用 containment 金标准修订（已完成）](development/slices/046-c6-generic-containment-criteria.md)
- [047 · c8 综合框架与名称归属边界（已完成）](development/slices/047-c8-synthesis-attribution-boundary.md)
- [048 · 引用标注输出截断后的 span 二分（已完成）](development/slices/048-citation-annotation-span-split.md)
- [049 · c8 R2 整体图景范围校准（已完成）](development/slices/049-c8-r2-semantic-calibration.md)
- [050 · c11 R2 适用前提校准（已完成）](development/slices/050-c11-r2-applicability.md)
- [051 · 通用知识与文档事实边界（已完成）](development/slices/051-knowledge-scope-fallback.md)
- [052 · c13 补充隔离手段范围校准（已完成）](development/slices/052-c13-additional-controls-scope.md)
- [053 · Judge reason-first 输出契约（已完成）](development/slices/053-judge-reason-first-output.md)
- [054 · c14 来源归属范围收敛（已完成）](development/slices/054-c14-provenance-scope.md)
- [055 · 来源归属总判断与分层表达（已完成）](development/slices/055-source-attribution-language.md)
- [056 · 评测样本答案复用问答 Markdown 渲染（已完成）](development/slices/056-evaluation-answer-markdown.md)
- [057 · 全量 active Judge v3 迁移（已完成）](development/slices/057-judge-v3-active-migration.md)
- [058 · Judge v4 位置无关语义判定（已完成）](development/slices/058-judge-v4-location-neutrality.md)
- [059 · c15 用户监督能力语义校准（已完成）](development/slices/059-c15-supervision-semantics.md)
- [060 · 语义覆盖与输出结构分离（已完成）](development/slices/060-answer-coverage-and-structure.md)
- [061 · cf-001 透明目标选择（已完成）](development/slices/061-cf001-transparent-target-selection.md)
- [062 · retired case revision 的历史判定读取（已完成）](development/slices/062-retired-case-revision-history.md)
- [068 · LLM Wiki 证据地图（暂停，转 11 号设计）](development/slices/068-llm-wiki-evidence-map.md)
- [069 · Snapshot Topic Map（已完成）](development/slices/069-snapshot-topic-map.md)
- [070 · Wiki Identity Ledger（已完成）](development/slices/070-wiki-identity-ledger.md)
- [071 · Wiki Topic Build + Search（已完成）](development/slices/071-wiki-topic-search.md)
- [072 · Wiki Narrative Pages（已完成）](development/slices/072-wiki-narrative-pages.md)
- [073 · Wiki Incremental Build（已完成）](development/slices/073-wiki-incremental-build.md)
- [074 · Wiki Agent Tools（已完成；覆盖效果继续 BL-0012）](development/slices/074-wiki-agent-tools.md)
- [076 · Profile 管理与选择（已完成）](development/slices/076-profile-management.md)
- [077 · Profile Preview Run（已完成）](development/slices/077-profile-preview-runs.md)
- [078 · 文档清单与 Profile 比较（已完成）](development/slices/078-profile-comparison.md)
- [079 · 试抽取反馈与证据翻译（已完成）](development/slices/079-preview-feedback-and-evidence-translation.md)
- [080 · 按原文顺序检查候选覆盖（已完成）](development/slices/080-source-order-coverage-view.md)
- [081 · 文档级候选标题消歧（已完成）](development/slices/081-document-level-candidate-anchor.md)
- [082 · 逐通道候选累积与增量补充（已完成）](development/slices/082-sequential-channel-candidate-accumulation.md)
- [083 · search_wiki_topic_v2 单文档到 15 篇的证据检索验收（实现完成，待确认）](development/slices/083-c13-minimal-wiki-closed-loop.md)
- [084 · Profile Wiki 地图规模化就绪改造（P0 实现完成，待确认与 50 篇验证）](development/slices/084-scale-ready-profile-wiki-map.md)
- [085 · Aspect-aware 全局 Wiki 地图与证据选择（契约实现完成，c13 噪声稳定性未通过）](development/slices/085-aspect-aware-global-wiki-map.md)
- [086 · Group 生成与收敛稳定性（A4／A6 阻断，待设计审核）](development/slices/086-group-convergence-stability.md)
- [087 · 增量 Knowledge Map Ledger 内核与 Delta 计划（planner 实现完成，执行器待实现）](development/slices/087-incremental-map-ledger-core.md)
- [088 · 增量 Knowledge Map Executor（MVP 可检索路径完成，v5 固定地图 routing 稳定性未通过）](development/slices/088-incremental-map-executor.md)
- [089 · 候选同级摘要契约与 Topic Ledger WorkSet（代码完成，真实新 Run 待执行）](development/slices/089-flat-candidate-summaries.md)
- [090 · 双入口概念索引 5.1 独立编译（实现完成，真实单篇运行已完成，质量待复核）](development/slices/090-dual-entry-stage51-concept-index.md)
- [091 · 5.1 全量增量统一与单篇质量闭环（实现中）](development/slices/091-stage51-unified-reconciliation.md)
- [092 · 固定 15 篇文档的全量叶节点证据挂接（已完成）](development/slices/092-15-doc-leaf-attachment.md)
- [093 · 主 Agent 叶节点覆盖证据接入与提示词语义分层（已完成）](development/slices/093-agent-coverage-evidence-integration.md)
- [096 · 纯源文 Claim 三阶段路线恢复（第一轮，实现中）](development/slices/096-source-claim-three-stage-recovery.md)
- [2026-12-13 · 纯源文 claim 抽取路线演进（历史依据，从会话恢复）](development/experiments/2026-12-13-纯源文claim抽取路线演进.md)
- [2026-12-13 · 纯源文 claim 第三阶段原子化实验（历史依据，从会话恢复）](development/experiments/2026-12-13-纯源文claim第三阶段原子化实验.md)
- [2026-12-14 · 纯源文 claim 第三阶段独立事实提取实验（历史依据，从会话恢复）](development/experiments/2026-12-14-纯源文claim第三阶段独立事实提取实验.md)
- [18.5 · 阶段三至四派生与校验闭环设计 v2.4（阶段4即时验收，不查重；accepted交独立归并）](design/18.5-阶段三至四派生与校验闭环设计初稿.md)
- [18.6 · 语义单元去重与归并设计 v0.1（多来源同义合并为单元与occurrence，不丢来源）](design/18.6-语义单元去重与归并设计初稿.md)
- [2026-12-18 · 阶段三步骤一工作副本消歧实验记录（已终止：前置消歧路线失败）](development/experiments/2026-12-18-阶段三步骤一工作副本消歧实验初稿.md)
- [2026-12-18 · 先结构候选再逐候选限定实验初稿（提示词待审核，未调用）](development/experiments/2026-12-18-先结构候选再逐候选限定实验初稿.md)
- [2026-12-18 · 拆分消歧最小合并提示词 v0.5（已冻结）](development/experiments/2026-12-18-拆分消歧最小合并提示词初稿.md)
- [2026-12-18 · 逐候选消歧实验记录（v0.17 已验收基线，含全量 token 与稳定性探针）](development/experiments/2026-12-18-逐候选消歧提示词初稿.md)
- [2026-12-18 · 整章先行消歧再抽取实验记录（已否决的失败探索）](development/experiments/2026-12-18-整章先行消歧再抽取实验记录.md)
- [009 · 用户模型设置人工验收清单（已完成）](development/manual-tests/009-model-settings.md)
- [076–080 · Profile 抽取功能批次验收（已完成）](development/manual-tests/076-078-profile-extraction-workflow.md)

## 旧仓库

旧学习项目保留在 [lipeidonggz/ai-study-helper](https://github.com/lipeidonggz/ai-study-helper)。其中的代码、测试、数据与历史结论仅作参考，不构成本仓库的实现输入。
