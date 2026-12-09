# NDU 宏观行为优化：成本、采用和回滚的只读审计

## 审计身份与结论

本次固定读取 `TrillionniumFoundation/Hepta` 的真实提交 `7479a34c3d33eb8dca133400d8fe962d68ebf4d5`，树 `bb393fd4fa83a61a3da7af123c30ab76043ff833`。本地工作树是稀疏检出；文档和 JSON 使用该提交的 Git 对象读取，不把稀疏物理目录称为完整检出。审计只读取已有源码、JSON、日志与文档，没有运行 NDU、模型、发码器、证明器或新的机器码。后续发布不能直接继承此提交的执行资格。

**现有 NDU 有实际的有限候选排序、成本边界、拒绝采用、条件切换和回滚机制，但目前没有可据此宣称的“完整 Agent 宏观控制已原生化并产生独立净收益”的证据。** 这里至少需要分开看三层：有限成本模型的选择正确性、实际组件执行及来源绑定、真实任务上的完整净收益。前两层通过不自动证明第三层。

现有代码没有把所有未知成本默认为免费。相反，最终采用入口在要求净收益时明确拒绝：`HIAAgentService._reference_adoption_net_benefit` 抛出 `E_HIA_COST_INCOMPLETE`；原生 Slot owner 的操作 19 保持这个拒绝。故下一步应补齐真实成本和判定的输入路径，不能通过删除这个拒绝或把未知字段填零来关闭目标。

## 1. 已实现的机制

| 范围 | 实际实现 | 边界与证据 |
| --- | --- | --- |
| 宏观成本账本 | 已完成、失败、拒绝、超时、取消及未知结果均进入账本；未知费用或未知完成状态阻止完整成本结论；重复事件和重复回执拒绝 | `hepta/hia_agent_macro_policy.py:110–157` 的 `ledger_totals`。它处理调用方提交的数据，哈希不认证计量来源 |
| 普通强对照 | 枚举全部公开有限计划，以预测剩余成本加不确定性排序；过滤剩余 wall/token 预算；相等时保留 incumbent | 同文件 `ordinary_plan_selection:201–239`。不会证明候选集合完整或预测准确 |
| NDU 建议 | 原生 evaluator 对显式成本行给建议；原生拒绝不回落为 Python 排序；最终再次检查剩余预算 | 同文件 `advise_macro:273–395`。返回 `DENY_ALL`，且明确 `learned_macro_dynamics=false`、`recursive_utility_evaluated=false` |
| 总成本算术 | 11 类一次性成本，加全部 trial 的 execution/controller/failed-attempt 成本；要求完整四组、同注册任务、同 candidate-bank 标识；未知成本阻止正结果 | `hepta/hia_full_cost_gate.py:137–261`。这是供应观测的算术审核，`input_observations_authenticated=false`，不授予采用权限 |
| 实际评估前缀 | 可保留已观察到的工具耗时、未归属发现耗时、评估和 native child 耗时以及失败尝试 | `hepta/hia_cost_ledger_native.py:270–349`。明示 `adoption_wall_ns=null`、`full_search_cost_complete=false`、`net_optimization_benefit_proved=false` |
| 条件采用 | 绑定 context、候选、安装、构建和评估回执，检查所需证明、ABI、generation/epoch；要求完整工作负载和确定终态 | `hepta/hia_agent_service.py:3237–3315`；`hepta/hia_slot_ledger_native.py:411–427` |
| 回滚 | 选择已保留且 ABI 兼容的代际，只影响未来调用；在途版本保留，不撤销过去的副作用 | `hepta/hia_agent_service.py:3317–3359`；`hepta/hia_multiversion.py:887–899` |
| 后台切换成本 | 排序时间、候选准备和条件发布均有真实耗时观察；再次证明、构建和 cancellation/CAS 不能被排序建议跳过 | `hepta/hia_background_optimizer.py:240–356`；`hepta/hia_multiversion.py:748–856` |

这些是有价值的实现，不应描述为“只有口号”或“完全没有成本记账”。同样，它们的存在不足以宣称完整生命周期经济性。

## 2. 可证实的剩余缺口

### N1：完整净收益在采用路径上仍不可满足

`hia_agent_service.py:3253–3257` 取得评估成本账本后检查净收益要求；`3288–3290` 对 `require_net_benefit=true` 明确拒绝，因为 model/discovery/adoption/future-use 成本不由该前缀建立。原生路径 `hia_slot_ledger_native.py:425–427` 调操作 19，`tools/generate_hia_slot_ledger.py:118–126` 对 truthy 要求返回状态 15，其错误含义在 `hia_slot_ledger_native.py:292` 固定为同一拒绝。

这不是净收益为零，也不是代码安全拒绝失败，而是完整收益证明的接口仍缺输入闭环。即使调用方把 `external_costs_complete` 填真，成本账本仍标注独立未测、完整搜索成本 false。修复应增加完整外部观测和对应授权契约；不能放宽现有拒绝。

### N2：当前原生排序不等于宏观控制器已经移植

`docs/HIA_AGENT_MACRO_POLICY.md:8–15` 明确将 `advise_macro`、`advise_ordinary` 及 provider campaigns 列为已退休的研究 sidecar，不属于已安装原生产品入口。`hepta/hia_ndu_rank_native.py:1–5,358–373` 的完整原生 ranking/proof policy 属于另一个明确组件。

当前宏观源码的 `advise_macro` 只接受已给出的最多 16 个计划及剩余成本，建议下一动作，不学习搜索动力学。其返回字段直接否认递归效用学习和已建立净收益。把 rank owner、cost-ledger native owner 的组件证据扩大为完整 Agent 调度器已原生化是不成立的。

### N3：同任务、同预算仍未隔离“排序 NDU 的独立增益”

多轮实验的 `run_cell` 在每个 arm 内新建 `rounds, pool, builds`（`tools/qualify_hia_macro_multistep.py:240–244`），分别调用模型（`308–339`）并加入各自实际候选（`367–372`）。驱动逐 arm 执行，且使用各自 calibration（`500–512`）。因此，各组有相同任务和生成机会，但不保证得到相同候选字节、同样的可行候选池或同样的历史预测。

`checked_pool_selection:132–197` 确实能对**给定的同一 pool**公平比较：Ordinary 对所有 feasible rows 计算与 native 相同的 Q32 robust cost；NDU 使用真实 native response。这支持一个额外的冻结候选池实验，却不能让现有独立生成的 arm 成为控制器增益的隔离实验。

完整 Agent 端到端实验仍可有意义，但必须把候选生成差异也作为算法整体的一部分，并用重复随机运行估计。若目标是“NDU 排序贡献多少”，应另设同一候选/信息/预算的配对回放，并计入 NDU 自己的推理、传输和验证成本。

### N4：存在明确未计入的成本，不能把 cell 合计叫全成本

v2 manifest 的 `measurement` 在 `tools/qualify_hia_macro_multistep.py:525–535` 明示：最终 manifest/verifier 导出不计入，`run` 时钟前模块导入不计入，bridge 构建采用历史回执且与本次支出分开。`monetary_cost`、provider HTTP request 数仍为 null。v1 的对应声明在 `tools/qualify_hia_macro_campaign.py:545–563`。

这不是隐藏账目，而是已声明的计量范围。能报告的是完整 cell 的观察成本及另列 setup/export 等范围，不能声称已包括冷构建、部署、模型账单、能耗和所有工程时间。`hia_full_cost_gate` 具有相关成本栏位，并不自动采集或认证这些费用。

### N5：预期调用数和运行时间预测未成为已实现收益

后台决策在 `hia_background_optimizer.py:285–294` 计算：

`margin = (max(0, incumbent_runtime − incumbent_uncertainty) − candidate_runtime − candidate_uncertainty) × expected_calls − supplied_search − actual_rank_time`。

后续还扣协调与准备成本，这是保守的局部采用规则。但 `runtime_ns`、`uncertainty_ns`、`expected_calls` 均来自提交观测/目标。来源绑定可以证明它们属于哪些程序，不能证明未来真的发生这些调用、未来分布稳定、预测误差有统计覆盖。原 `publish_if_current` 可接受实际机器样本作为额外否决门，但它也不能把未来调用预测变成实际收益。

应另立按真实代际使用回执累计的 realized ledger，并在观察窗口结束后给出实际累计净收益、未摊销支出、RSS/p99 和回滚损失。不能仅由正 margin 宣称整体代码加速成立。

### N6：失败成本已有保护，长期与异常中断证据仍需外层持久化

普通异常在 `qualify_hia_macro_campaign.Journal.run:186–220` 中先生成失败 event 和 cost entry 再抛出；v2 对缺 usage/未确定 provider 终态会冻结后续调用（`tools/hia_macro_multistep_provider.py:172–209`）。宏观 assessor 还把失败或未交付的廉价 arm 与完整对照分开，只有所有 arm 全部合格时 `completed_comparison.ndu_saving_ns` 才非 null（`hia_agent_macro_policy.py:508–546`）。因此不能笼统说失败尝试都被丢弃。

但这些不等于抗崩溃持久账本：`Journal.run` 先执行 operation，再写 event，捕获的是 `Exception`；没有在该层先落盘 `started` 事件，`BaseException` 或进程突然消失不保证留下本次完整 phase 回执。外层 finally 可能记录关闭间隔，却不自动恢复本次 phase/token/结果身份。此结论是静态控制流观察，本次没有注入中断或主张发生了实际账目丢失。

后台对象还有明确的有限保留边界：`hia_background_optimizer.py:166` 仅保留最近 64 条 job 原始回执；累计耗时和结果计数继续增加（`359–419,514–525`）。这足以做有限内存状态，不足以单独复核无限长运行的每次失败。需要由外层在收据淘汰前持久归档，且补 setup/close、回执编码、Future callbacks 和 caller 工作；源码 `362–365` 明示这些仍在外层。

### N7：模型 token 阈值不是经过认证的账单或硬实时上限

`tools/hia_macro_codex_provider.py:66–73` 使用 input + output + reasoning output 作为保守计费门槛，并明确 reasoning 是否已包含在 output 未被传输协议认证。v2 以先前实际 bill 估计下次预算，结算后才检查真实 usage；未知 usage 不会记作零。`docs/HIA_AGENT_MACRO_MULTISTEP.md:64–83` 明确这不是 guaranteed mid-turn token cap。

这适合保护已知预算和保留超限事实，但 monetary cost 仍未知；不能把这些 token 数直接当真实供应商收费、推导美元收益或声称物理 deadline 绝不超限。

### N8：研究模型和执行域不能混合成一个更强结论

`hia_ndu_cost.py:1–13,120–159` 的 full-cost v2 仅最多两个可选 artifact、四个剩余 batch，最优性只相对于供应的整数模型。macro v1 是至少八个注册任务；multistep v2 是六个 synthetic task，其中两个 calibration、四个 heldout（`tools/hia_macro_multistep_assessment.py:21–59`）。feedback/compute-debit 又采用其他资源转移和原 Rust/native backend；`docs/HIA_NDU_COMPUTE_DEBIT.md:96–108` 要求新 profile-aware 独立 oracle，旧 workload-only oracle 明确拒绝新模型。

不能把 state coverage 数量当独立性能样本，把同一组数据的多种 ablation 相加为更多 cohort，也不能用零次 native 调用的 stopping 策略胜利来证明 NDU 算法独占收益。现有文档已经明确限制，应在总报告继续保持。

## 3. 既有证据到底证明什么

本次读取的固定 Git 树含以下原始 JSON 文档；这里只核它们的真实字节和声明范围，没有执行其中的组件，也没有追读声明的旧主机绝对路径。

| 已保存记录 | 已声明结果 | 不能外推的结论 |
| --- | --- | --- |
| `docs/HIA_NATIVE_NDU_EVALUATOR_QUALIFICATION.json` | `NDU_EVALUATOR_COMPONENT_PASS`；完整固定 evaluator leaf | rank、后台整合、全仓闭环及经济收益 |
| `docs/HIA_NATIVE_NDU_OWNER.json` | `COMPONENT_QUALIFIED`；六字执行/身份/custody owner | 明示 `whole_rank_qualified=false`、`production_activated=false` |
| `docs/HIA_NDU_RANK_ENGINE_NATIVE.json` | `passed=true`、`native_engine_closed=true` | 明示 `whole_native_rank_closed=false`；还缺 context/lifecycle/后台整合的该记录资格 |
| `docs/HIA_NATIVE_NDU_RANK_BUILD.json` | compiler-successor 的身份构造契约 v4 | 明示不授历史、ordinary-release、installed-rebuild 或 matching-cold 资格 |
| `docs/HIA_BACKGROUND_NATIVE_ACCOUNT_QUALIFICATION.json` | account component qualified | 明示 whole background false |
| `docs/HIA_BACKGROUND_FINAL_NATIVE_RELEASE_CONSTRUCTION.json` | 组件构造元数据 | whole native release、full HIASTD owner execution 仍 false |
| `benchmarks/hia_ndu_cost/deadline_guard_20261104/after.json` | 54 项确定性 unit controls 无错误/失败/skip | 明示不是 native timing evidence |

`docs/HIA_NDU_STRONG_CONTROL_20261107.md:81–91` 记述两次历史 synthetic campaign 的 NDU 净 wall 差分别为 `−111,832,528 ns` 和 `+91,885,430 ns`，符号翻转；16 个 retained pre-decision state 的 Ordinary 选择均与 native 相同，每个 state 只有一个候选。它同时明示原 campaign 原件不随当前树分发。**本次只能将这两组数字标为文档记录，不能称已独立复算原日志。** 固定树对 `economic_benefit_established`、`p1_acceptance`、`raw_ndu_wall_difference_ns` 的 JSON/JSONL/log/CSV 搜索只找到 multistep protocol，未找到该格式的完整当前宏观运行包。

同一文档及现行 assessor 都保持 HOLD。`hia_agent_macro_policy.py:543–547` 和 multistep assessor `168–172` 明确将 `observed_scope_positive`、`economic_benefit_established` 置 false，即使供应数据的算术差为正。

## 4. 建议下一步的具体闭合条件

1. **先定义独立目标。** 一个门验证当前安装的 rank/controller 调用路径；一个门验证真实任务净收益；一个门专门隔离 NDU 排序对同一候选池的贡献。三者分别保留固定源、输入域和回执，不能互相授资格。
2. **冻结配对输入。** 将实际候选、证明/构建/测试回执、资源约束和预测向量固定一次，Ordinary 和 NDU 读取相同字节；Ordinary 保持现有全候选 argmin，NDU 加上自身实际成本。
3. **补完整生命周期的外层账。** 从原始 setup/依赖/构建到最后归档、实际采用和观察窗口结束，按互不重叠区间计量。已有历史成本单列，不假定免费，不为摊销虚构调用次数。美元、能量、人时与 ns 保持不同单位；未知费用阻止相应经济声明。
4. **补可恢复 attempt 身份。** 在工作可能开始前持久化 started 记录，终态写明原请求、结果、usage、退出/清理和输出完整性；突然中断保留 unknown，并由原身份恢复观察，不能发新身份把旧尝试抹掉。
5. **保留原采用门。** 直到完整净收益输入契约和验证通过，保持 `require_net_benefit` 的 fail-closed 行为。真实 rollback 只影响未来调用；需单独记录已经发生的副作用与成本。
6. **以完整反事实结果决定是否采用。** 同硬件配对/交错、完整任务交付、相同原预算、重复运行和明确不确定性；把 ties、losses、zero-native-calls、未交付和超限全部保留。若 Ordinary 在同池同信息下等价且更便宜，正确结论是该 profile 无独立 NDU 收益。

## 5. 本次操作约束

父任务通知上一轮原生计划路径遇平台内容风险拦截后，本代理停止该路径，没有重试、改写绕过或执行后续证明/新性能测量。该通知按来源保留；不伪造本代理未收到的具体工具拒绝原文。先前唯一发码请求的终态为失败，原请求、启动、状态、已读日志仍保存。它不构成性能计划完成，更不能为上述 NDU 宏观收益提供执行证据。本文件是随后的独立只读成本审计。
