# HIA / Hepta / hepta-runtime：整仓审计与闭环工作记录

审计日期：2026-12-08。合并源码 S 已发布为 [2bb265f9f7833fe0b541e20337a75ad8a6c8a7c5](https://github.com/TrillionniumFoundation/Hepta/commit/2bb265f9f7833fe0b541e20337a75ad8a6c8a7c5)；完整 tree 为 `245c8d19029b2c7631643b84d19455e15cf80803`。S 的原生派生前置门禁随后发现来源适配遗漏，S2 修复正在完整复验；最终原生产物 F 尚未生成或验收。本文为持续更新的源码与实测记录。这里的“通过”只对应明确列出的提交、输入、平台和门禁，不把历史证据、单元测试或组件构建升级为整产品资格。

## 1. 对原目标的判断

**HIA 已经具有独立语言的实质，也有真正直接产生机器码的后端；Linux x86-64 的一个有界 Selfhost-Core 已经完成实际自举和原生发行重建。它尚不能据此宣称全语言、全运行时、全平台闭环，不能宣称绝对安全，也不能宣称机器码普遍超过 Rust/C++。**

| 问题 | 审计判断 | 已有证据和限制 |
| --- | --- | --- |
| 是不是独立语言 | 是，已有自身语法、Core 结构、类型与资源语义、校验器、执行语义及后端 | 实现中存在 Python 参考工具，不使语言自动成为 Python 的包装；但各具体执行路径仍应分别说明 |
| 是否直接产生机器码 | 是，x86-64 原生后端直接产生指令与 ELF，对象生成不依赖 C/LLVM 中转 | 某些参考共享库路径使用 GNU ld；D 的原生发行和原生 ELF linker 是另外可核验的路径 |
| 能否自行写自己的 Core 后端 | 已完成明确有界的 x86-64 Selfhost-Core 的实物 B1/B2/B3 固定点和源码变化传播 | 全 HIA 语言自举、一般模块链接、任意复合类型/结果形状等不能从这个有界结果推出 |
| 是否应通过 MCP/tools 接入 agent | 应该，且仓库已经有十一项 HIA 工具和内容寻址资源协议 | 新 agent 应从版本化目录、语法、能力边界和有效请求样例进入；机器码后端只是整个闭环中的一环 |
| 优化能否由 contextual agent 主导 | 可以主导候选生成、显式计划、测量和采用决策 | 确定性解析、验证、布局、编码、链接仍然需要实现；把它称为汇编器不会消除转换器正确性问题 |
| NDU 能否宏观改善代码 | 可以作为有限计划选择的研究方向；当前实现提供有界建议 | 当前没有独立认证的真实任务净收益证据，不能从预测成本或人工 fixture 推出收益 |
| 是否可以保证绝对安全并全面超越 Rust | 不能作此保证 | 可以在更窄的明确模型内证明 Rust 类型检查通常不承诺的功能等价性质；这与全系统安全不是同一个比较维度 |
| 是否会全局超过 C++/Rust | 没有这项证据，也不存在由“直接机器码”自动推出的结论 | 本轮同 ABI、真实 D B3 编译的有限函数测试中，HIA 中位耗时约为两个基线的 1.714 倍 |
| 是否一套代码兼容 LAN 中所有设备 | 尚未达到 | 可移植 Core、不同 ISA/ABI 后端、操作系统适配和网络调用是四层问题；一套源码也不等于一个机器码镜像 |

## 2. 审计对象与证据分层

本轮对冻结 Git 树做了完整文件清点，再沿语言入口、Core 校验、发码、自举、证明、装载、MCP、运行时交付和平台后端展开源码追踪、原有负控与实物重放。没有把所有历史分支或归档证据逐行阅读完毕，也没有将每个仓库测试都执行一遍。具体通过范围在下面列明。

| 对象 | 冻结提交 | Git 树 / 文件数 |
| --- | --- | --- |
| Hepta main | `56a6b17d4a01da4b11ebba547575e9b7981a9600` | `778e0199818c6f9421915c46213d00106afdad7f` / 2,884 |
| Hepta 原生 D | `d5e29598a4834e65e283099c20b3cfb6cb69c0e2` | `c676011df0d5e6edf312fffcc1f7d4927582d47e` / 9,007 |
| Hepta 合并源码 S | `2bb265f9f7833fe0b541e20337a75ad8a6c8a7c5` | `245c8d19029b2c7631643b84d19455e15cf80803` / 9,323 |
| Hepta AArch64 compact | `ccb0fe60854599a6d1a34f3fdc096fd7709d6198` | `d12368dd8c75bfb2995ee6f4a8614c343200cf1b` / 9,013 |
| hepta-runtime main | `69b34953bc4fd3bedc2170374a993df08c2fad69` | Python worker 消费 ABI 单独核对 |
| hepta-runtime 原生候选 | `d8275b3f254b7124118fec6c701e1814ff723456` | 原生注册表、候选 tuple、完整验收协议单独核对 |

完整清点见 [repository-inventory.json](repository-inventory.json)。运行时及 NDU 的逐项源码、Git blob、符号和提交永久链接见 [runtime-source-evidence-index.json](runtime-source-evidence-index.json)。

本文区分：源码中存在、局部控制通过、组件真实执行、完整当前调用方通过、完整产品资格。后一层必须重新执行对应门禁，不能由前一层推定。

## 3. 独立语言和“智能化汇编”的实质

HIA 的 `hia-asm.v1` 不是把一段提示词交给 Python 再执行。它有可以被严格解析的文本格式、版本化 Core、带类型的值和控制流图，校验资源所有权、借用和分支接口，再产生本机指令。实际自举编译器源码是 [selfhost.hepta](https://github.com/TrillionniumFoundation/Hepta/blob/d5e29598a4834e65e283099c20b3cfb6cb69c0e2/examples/hia_bootstrap/selfhost.hepta)。

它更准确地属于**面向 agent 的、具有类型与资源语义的抽象汇编**。它并非传统的一条源指令必然对应一条硬件指令的汇编。一项借用或有界调用语义可能产生检查、栈布局、跳转和多条机器指令。选择这个抽象层有价值：agent 可以操纵紧凑、明确、可校验的程序，同时后端承担机械转换。

“AI native”应落在流程和接口上：模型读当前语法与能力，提出源程序或显式机器计划；确定性工具拒绝不合法对象；独立验证器检查候选；目标机器实测；采用与回滚有明确凭据。模型的判断不能替代语义校验，也不能用模型自述证明性能或安全。

现有机器计划支持是实质能力，但必须说明使用哪个入口、哪个版本和哪个 owner。不能把 Python 参考 emitter 的显式计划实验直接称为同一提交的自举 B3 原生后端已经接受并执行了该计划。可见 [HIA_AGENT_MACHINE_PLANS.md](https://github.com/TrillionniumFoundation/Hepta/blob/d5e29598a4834e65e283099c20b3cfb6cb69c0e2/docs/HIA_AGENT_MACHINE_PLANS.md) 和 [hia_program_native.py](https://github.com/TrillionniumFoundation/Hepta/blob/d5e29598a4834e65e283099c20b3cfb6cb69c0e2/hepta/hia_program_native.py)。

## 4. 自举闭环已经做到哪里

本轮实际执行了 D 的原生 cold replay，保留原 180 秒运行预算、3 秒清理预算、两个 worker、60 个阶段以及独立参考控制。结果为 `NATIVE_COLD_SELFHOST_REPLAY_PASS`，外部观测约 97.64 秒；三代物理编译器 B1/B2/B3 字节相等，均为 645,560 B，SHA-256：

`0cd520f5960a879313d4f93c760b00db5ca73988d41b30b1cc4ee8c66014dad2`

这轮还执行了真实改源码、后继编译器传播、恢复、输出与拒绝控制，不只是把同一个文件复制三份。原报告 SHA-256 为 `036677d25fe6d5e14fde0b375a50dc266d20684641db17d63823e440b3ad5f29`。

随后以该物理 B3 和该 cold 报告执行完整原生发行：源自举、release、安装、已安装验证、安装后从源码重建、全包逐字比较、wheel 生成与独立 ZIP 全量读回。总耗时约 2,578.46 秒。原发行包与已安装重建包均为 316,167,743 B，SHA-256 `4b15351e033cfc9f519f60a7d6f7313d0a369907f0e6477e3147885aeb48ac23`；wheel 为 316,224,127 B，SHA-256 `9b79ba8c4ebb9d3621ef0b7ac13f24c0031679399002363bad8a65027259238f`。369 个原生成员、373 个 ZIP 条目、2 个包卷完整保留，交付成员中没有 Python 运行时文件。见 [native-distribution-public-summary.json](native-distribution-public-summary.json)。

**这不是默认公开安装入口和整个 worker 的替代验收。** 上述轮次提供了已经完成的 cold。默认 PEP 517 入口还需自行调用 cold，`omitted` 与 `hia.reference-wheel=false` 两种设置都要真实构建和安装。最终 main/D 合并又改变了 discovery、JSON 等原生输入，因此必须重新生成 source contract 并冻结新提交，再运行与新提交匹配的门禁。旧 D 的通过不能套用到新提交。

现有范围也有明确容量限制。D 编译器本身使用 127/128 个函数、1,514/1,536 个块、8,144/8,192 条操作，余量仅 1 个函数、22 个块、48 条操作。输入和工作区各 1 MiB、0–6 个内部结果、公开入口至多一个标量结果；一般递归受 256 帧及 6 MiB 私有帧预算约束。扩展后端不能简单继续堆功能而忽视结构余量。应先拆分能力和模块边界、建立可测的链接协议，再扩展语言覆盖，不能偷偷增大预算后把旧门禁称为通过。容量和明确未覆盖项见 [HIA_SELFHOST_LANGUAGE_COVERAGE.json](https://github.com/TrillionniumFoundation/Hepta/blob/d5e29598a4834e65e283099c20b3cfb6cb69c0e2/docs/HIA_SELFHOST_LANGUAGE_COVERAGE.json)。

自举证明“这个实现能够构建后继实现”，不是编译器正确性定理。当前链保留七个原始信任根，派生发布八个 bootstrap 可执行文件；不能把八个发布文件误叫八个独立信任根，也不能说原始信任已经消失。仓库保留 `whole_HIA_language_self_hosted=false` 和 `compiler_correctness_formally_proved=false` 是正确的范围说明。

## 5. Agent 接入与 hepta-runtime

运行时已经定义十一项 HIA 工具：`hia_describe`、`hia_artifact`、`hia_read`、`hia_context`、`hia_inspect`、`hia_candidate`、`hia_verify`、`hia_emit`、`hia_evaluate`、`hia_adopt`、`hia_rollback`。输入/输出 JSON schema 校验与 HIA 语义验证是不同层。见 [hia_contract.rs](https://github.com/TrillionniumFoundation/hepta-runtime/blob/69b34953bc4fd3bedc2170374a993df08c2fad69/src/mcp/hia_contract.rs)。

合理的新 agent 流程是：先取得目录与能力说明，再分页读取与请求绑定的内容寻址资源；建立带时间和资源预算的上下文；提交候选；分别取得源码/语义、目标机器和必要的最终机器码证明；测量候选与基线；最后以匹配的上下文、构建、验证和测量凭据采用。不能把“后端能发出 ELF”当作 agent 已经拥有部署权限。

本轮 discovery 修复保留 233,995 B 完整工具目录的原始字节，以资源引用和分页读取提供给 agent；提供三类可验证的请求样例：canonical lowering、Core equivalence、emitted-native。需要真实 baseline、native artifact 或 build receipt 的字段明确标识，样例占位符不构成凭据。原生 renderer 的工作区维持 73,728 B，通过相同解码格式的 seed 压缩将 table 与 seed 合计控制在 72,977 B，没有截断目录或提高预算。组件阶段 6 项控制通过；独立 review 又找到 bootstrap-only 组合缺口，补齐后该组合的已有 4 项 fixture 与新增 5 项控制全部通过、0 skip。其完整历史来源关系随后通过 20 项控制；独立复核补入了“后续回调篡改先前文件和保存清单”的真实负控。原 bootstrap 有限域又在单独冻结的 595 个物理输入下完成两轮 232 项、两轮 15,830 项原始对照、15,830 项原生对照和 current-dispatch，结果为 `PASS_FINITE_ONLY`。首轮在终态源码重读时发现一处仍指向旧 reader 的 consumer，失败如实保留，修正后重新生成 authority 再完整执行。该轮使用明确的 development component；最终合并又新增来源关系输入，其最终 cold、安装及全产品资格仍须另验。 完整分母、逐进程终态及源码身份见 [Bootstrap 有限域实测](bootstrap-finite-development-public-v2.md) 与[原始字段摘要](bootstrap-finite-development-public-v2.json)。

运行时 main 当前启动 `python -B -E -s -m hepta.hia_agent_worker`。D 默认 wheel 提供原生命令和数据，不提供旧 Python import API。把两者简单装到一起会破坏调用 ABI；需要选择匹配的原生 runtime 候选和精确 commit/tree/catalog tuple。见 [hia_provider.rs](https://github.com/TrillionniumFoundation/hepta-runtime/blob/69b34953bc4fd3bedc2170374a993df08c2fad69/src/mcp/hia_provider.rs)。

先进 runtime 源码记录 136 个原有工具声明，36 条 source-registered 路由、100 条尚未注册路由；注册数量不等于通过产品门禁的 handler 数量。原生 worker、整套通用 runtime 和生产激活必须分别验收。原完整 campaign 即便通过也明确保留 `whole_worker_qualified=false`、`general_runtime_136_handlers_replaced=false`、`historical_1146_protocol_qualified=false` 和 `production_activated=false`。见 [runtime_mcp_sources.json](https://github.com/TrillionniumFoundation/hepta-runtime/blob/d8275b3f254b7124118fec6c701e1814ff723456/native/runtime_mcp_sources.json) 与 [原 campaign](https://github.com/TrillionniumFoundation/hepta-runtime/blob/512bf0a9fde9e97ba3b1c1f97e42f3481b6dbab8/tests/hia_current_native_campaign.py)。

## 6. NDU：能控制什么，尚未证明什么

D 的 NDU 排序原生 bridge 已经由 HIA 实现，入口核验 HIA receipt 和独立叶子源码集合，明确拒绝旧 Rust build receipt，再执行封存的映像。不能把历史 Rust bridge 的测量当作当前实现。见 [hia_ndu_evaluator_native.py](https://github.com/TrillionniumFoundation/Hepta/blob/d5e29598a4834e65e283099c20b3cfb6cb69c0e2/hepta/hia_ndu_evaluator_native.py)。

但宏观策略源码保留的 `advise_macro` / `advise_ordinary` 属于已经退役的 hosted 研究 sidecar，不是当前 369 成员发行包的原生宏观控制器，也不是独立 MCP tool。它的研究范围仍是调用方提供的有限数量计划，建议下一动作；不会自行执行 agent、编译、采用或回滚。建议是 `DENY_ALL`，`execution_authorized=false`，并未证明学习到的动态模型或递归效用。评估器也明确保留 `HOLD` / `economic_benefit_established=false`，因为输入中一个 receipt 的哈希并不独立证明实际 provider 做过该任务或取得该结果。见 [hia_agent_macro_policy.py](https://github.com/TrillionniumFoundation/Hepta/blob/d5e29598a4834e65e283099c20b3cfb6cb69c0e2/hepta/hia_agent_macro_policy.py) 与 [HIA_AGENT_MACRO_POLICY.md](https://github.com/TrillionniumFoundation/Hepta/blob/d5e29598a4834e65e283099c20b3cfb6cb69c0e2/docs/HIA_AGENT_MACRO_POLICY.md)。

一个关键推论是：当前 ordinary baseline 已经遍历给定有限计划，按同一预测下的 robust remaining cost 在原预算约束内取最优，并以 incumbent 处理平局。若 NDU 看到的计划、预测和目标完全相同，它不可能凭换一个选择器就取得比该最优值更好的同目标值。可能的增益应来自更好的候选、更准的反馈、更好的后续行动模型或更低的决策成本，必须用真实任务测量。

因此宏观收益实验至少要记录所有失败、拒绝、超时和重试，计入模型 token、工具调用、编译、证明、测量、安装、初始化和策略本身的成本，并与固定、贪心及强 ordinary 基线在相同预算和初始状态上比较。程序单次快一点，若需要很长的搜索或证明时间，在实际调用次数不足时仍可能更贵。人工 cost/quality 表上的 selector 时间只能说明选择器成本，不能说明真实代码优化收益。

本轮确实执行了原 64 对研究协议，并发现两个迁移回归：D 的初始 admission 懒加载导致准备与运行时导入清单检查顺序不一致；修正后，实际 HIA 回复又被旧 Rust 回复 schema 的固定检查拒绝，且进程 owner 的惰性源码尚未预先冻结。这两轮均按首错冻结为 `INCOMPLETE`，完整保留 128 个计划位置、失败成本和未执行项。修复冻结实际惰性源码而不预热，用已 admission 的固定 HIA identity 绑定明确的新 schema/entry/reference，并保留原历史域；26 项控制在真实原生产物下全部通过。

随后以独立修复提交 `abba3a2ca095a6e1f0ebfd57597d624de5196c2b` 冻结新计划，完整 64 对、128 次 selector 调用和 64 次真实 HIA evaluator 调用全部完成，独立读回核验 332 个对象与全部 128 个位置，选择结果均符合预先声明的赢家。strong ordinary 总耗时 18.554592383 秒，中位 299.6942795 ms；HIA NDU 总耗时 16.129984672 秒，中位 251.1715885 ms。逐对 ordinary-minus-NDU 的平均差为 37.8844955 ms、中位差为 47.9689245 ms，56/64 对中 NDU 的完整调用耗时更低。

这是当前两套 API 在人工 scalar 表上的成本观察，不能推广成“比任意 argmin 更快”，更不能算作宏观 agent 或真实代码优化收益。实验没有 provider/model 调用、正式 MCP 调用或真实用户任务，`economic_benefit_established=false` 保持不变。两轮先前失败的外层成本分别为 1.806576906 和 0.789392977 秒，新实验外层成本为 34.985419365 秒，三轮合计 37.581389248 秒；源码获取、原生产物构建、实验编写等不在该计时总额内。详见 [完整范围与三轮记录](ndu-scalar64/ndu-scalar64-audit-summary.md)。

## 7. 形式化验证、安全与信任边界

当前有三种不同的证据：Core 静态校验；七份 Lean 抽象模型的定理与负控；SafeCore 对具体 Core、对象、链接后 ELF 和加载字节的独立验证。这三者都很有价值，但不能互相冒名顶替。

本轮已在冻结 D 上实际重放全部七份 Lean 模型，114 个 theorem 经 Lean 4.19.0 kernel 检查通过，axiom 依赖检查通过，改变 capability kind 的原语义负控被 kernel 拒绝。检查器来自完整官方 archive，经仓库锁定 SHA-256 校验，809 个安装文件按原工具提取；初次网络读取超时保留为失败，之后完整取回 archive 再交原 `--archive` 入口核验。原报告 [formal-inventory-D.json](formal-inventory-D.json) 为 45,924 B，SHA-256 `9445be594e795173ccf41ca1665839be2da640ff7f77ff7ab375688fbe85597d`。源码、检查器和 support manifest 前后不变。最终合并提交仍需单独执行其精确提交身份门禁。

SafeCore 的版本化 profile 覆盖单函数、有限无环 CFG（至多 16 块、64 操作）、有限标量语义以及最多一个 borrowed buffer；v1 是 unsigned 基础，后续 v2–v6 分别扩展 u16/cast、checked shift/negation、multiply、division/remainder 和 signed 语义，保留原结构和资源边界。对象/映像范围包括 64 KiB text、16 KiB caller stack、规定 SysV AMD64 ABI 和受审查 ELF loader 形状。超范围、未知求解结果、超时、缺失路径或不支持的机器指令必须拒绝，不允许降成随机测试后给出证明通过。见 [SafeCore 文档](https://github.com/TrillionniumFoundation/Hepta/blob/d5e29598a4834e65e283099c20b3cfb6cb69c0e2/docs/HIA_SAFE_CORE_MACHINE_VALIDATION.md)。

**验证器具备某种 profile，并不表示 agent 入口已经开放它。** 当前 agent 的 `hia.agent.safe-core.scalar-supplied-elf.x86_64.v1` 入口先拒绝非 shared 和非空 foreign 集合，以默认 v1 调用 `_profile` 与 artifact validator，没有选择 v6。因此公开 agent 证明通路是更窄的 unsigned scalar、无环、无 foreign/borrowed-buffer 入口；上段的 signed 和一个 borrowed buffer 属于 raw validator 的版本化能力。消费端也严格核验 v1、单入口、shared 与空 foreign。见 [hia_agent_service.py](https://github.com/TrillionniumFoundation/Hepta/blob/d5e29598a4834e65e283099c20b3cfb6cb69c0e2/hepta/hia_agent_service.py) 的 `_independent_native_refinement` 和 [hia_proof_contract.py](https://github.com/TrillionniumFoundation/Hepta/blob/d5e29598a4834e65e283099c20b3cfb6cb69c0e2/hepta/hia_proof_contract.py) 的 `_safe_core_method`。

对最终机器码的独立验证能减少对生产编码器和优化过程的信任：不要求重新执行 producer 得到同样字节，而是检查提交的确切字节是否满足模型中的内存、ABI、终止覆盖和语义关系，并检查非空前提。当前 D 已有 HIA 的 subject、ELF、instruction、obligation、scope 和原生 CNF solver owner；Python 参考验证器仍是另一条重要的控制路径。仍必须审查模型与硬件 ISA 的对应、求解器/检查器、装载、操作系统和实际内存身份。

本轮修复了 proof 来源清单缺口和非阻塞有界快照：证明元数据覆盖 Core admission 的实际来源；FIFO 等特殊对象不能让快照无限等待；短读、文件变化、错误释放和符号链接的原控制继续执行。D 的已有 loaded-source 和实际 native mapping 绑定被保留，没有用主线较旧机制覆盖它。SafeCore 原 83 项与 loaded-byte 原 5 项在真实原生 decoder/CNF 下 88/88 通过，完整 D 修复共 165 个不重复控制通过、0 skip。另按 formal workflow 的原生 selector 环境重跑 94 项，存在覆盖重叠，不能把两组直接加总。

“超越 Rust”应改成具体性质比较：某个候选在明确定义模型下对所有输入等价于规格，确实比“该 Rust 程序通过类型检查”多保证了一项功能性质；Rust 的内存安全承诺、unsafe/FFI 边界以及 HIA 的受限模型并不是同一个全序排名。Rust 的官方说明也明确区分安全抽象和 unsafe 责任。没有任何这类结果能排除恶意内核、硬件故障、侧信道、并发协议错误或错误规格。[Rust Reference](https://doc.rust-lang.org/reference/unsafety.html)。

自举固定点、源码哈希和代码透明分别回答可重建性、身份和可审查性，不能充当正确性证明。成熟的验证编译器也明确列出可信基与定理前提；逐次 translation validation 同样只覆盖其模型与求解范围。[CompCert 语义保持定理](https://compcert.org/doc/html/compcert.driver.Compiler.html)、[CompCert trusted computing base 研究](https://arxiv.org/abs/2201.10280)、[Alive2](https://github.com/AliveToolkit/alive2)。

## 8. 性能：本轮当前 D 的实测结果

本轮以真实 cold 得到的 D B3 编译两段 HIA 源码，分别用 add 和 multiply 表达 `affine(x) = (3*x + 1) mod 256`。C++ 使用 GCC 15.2.0 `-O3 -flto`，Rust 使用 1.93.1 `opt-level=3`、fat LTO；全部使用 x86-64 generic 目标和相同导出 C ABI。每个实际加载映像均穷举 256 个输入对照独立语义；测量使用同一个未解析函数指针调用循环、同一 CPU affinity、预热 200,000 次、31 轮，每轮各变体 2,000,000 次，轮内顺序固定种子打乱。

| 变体 | 每次调用中位耗时 | 相对 C++ 的逐轮配对中位比值 |
| --- | ---: | ---: |
| HIA add / D B3 | 2.4845065 ns | 1.714801 |
| HIA multiply / D B3 | 2.4840365 ns | 1.714211 |
| C++ GCC O3 + LTO | 1.448151 ns | 1.000000 |
| Rust O3 + fat LTO | 1.448661 ns | 0.999684 |

C++ 与 Rust 的数值差异在这轮实验中不足以作可靠的速度排序。HIA 两个变体则明显慢于这两个基线。反汇编显示当前 HIA canonical lowering 的公开 wrapper、内部 ABI 调用与栈/内存操作形成额外工作；C++/Rust 在这个函数上已生成很短的算术序列。HIA 将来可以通过改进明确计划和降低调用开销改善这类情况，但现有测量不允许宣称已经超过。

这一实验不是语言总体排名：主机未独占、频率未固定、仅一个标量函数、未计入搜索/模型/构建/证明/安装成本，也没有对这批确切 B3 输出执行独立最终机器码 refinement。它足以反驳“因为直接汇编到机器码，所以当前普遍快于 C++/Rust”的推断。原始结果、31 轮数据、驱动、脚本和反汇编保存在 [affine-native-D](affine-native-D/OBSERVED.json)；观察文件 SHA-256 `6e3ad22836b84e4c920a5d263e897d75a40a6c2de0b838444a6b34abe3f1cc4d`，原始测量 CSV SHA-256 `df3f614cf86ff5696757d5ec52707792751a018d8641c412844f1c818b7b1e8c`。

## 9. 跨平台与手机：已经进行实机验证，仍有产品缺口

本轮不是只检查 AArch64 源文件存在。在真实 Android ARM64 手机上执行了 compact 候选的自举、改码传播、ABI、指令选择和有限语义控制：

- 自举：33 次原生调用、12 项负控，B1/B2/B3 与修改/恢复传播通过。
- 实际 codegen 变化：16 次调用，栈分配从 64 改成 80 的机器码变化进入后继，D1 不同于 D2，D2 等于 D3，并完成恢复。
- 指令选择：20 批，525,936 个常量、9,216 个内存样本、144 个非法输入及 4 项独立 decoder 控制通过。
- ABI：2,048 次正例调用与两个破坏控制，实际退出码与预期一致。
- 有限语义：34 个场景、354 个正例、25 个预期 trap、2 项负控，68 次物理调用通过。

这些是重要的 ARM64 后端组件实证，范围仍是 compact profile。它没有取得完整 AArch64 cold、完整安装和 MCP 资格，也没有取得原始完整 1 MiB profile 的资格。初始 AArch64 seed 的 Python emitter/链接器信任边界仍如实保留；后继执行才是 HIA。详见 [component-replays-public-summary.json](component-replays-public-summary.json)。

| 平台层 | 当前判断 |
| --- | --- |
| Linux x86-64 | D 有实际完整 cold 和 supplied-cold 原生发行重建；最终合并后的默认入口/runtime 门禁待执行 |
| Android / Linux AArch64 | 已有本轮手机组件实测；完整发行、服务和安装协议未闭合 |
| macOS AArch64 | 仓库有相应 hosted/Mach-O 方向证据，不能视作同一套完整原生 cold 链已通过 |
| iOS | 原型与 unsigned AOT 不等于可分发、已签名、符合平台执行策略的产品 |
| Windows | 完整 PE/COFF、ABI、装载与运行时闭环不足 |
| RISC-V、GPU、NPU | 需要分别实现和验收 ISA、调用与设备运行时，不能由 LAN 可达性推出 |

Android 官方 ABI 指南本身就区分架构、调用约定和对应二进制。[Android NDK ABI](https://developer.android.com/ndk/guides/abis)。局域网只提供传输通道；远程调用某台 x86-64 主机上的 HIA 服务，不代表手机本地执行了 HIA。目标应落成“受支持平台矩阵内的一套 Core 源码 + 每个平台独立产物 + 统一能力发现与调用协议”，并逐设备验证。

## 10. 本轮已经修复与正在闭合的 blocker

### 已有代码与原控制证据

1. **原生对象 deadline**：保留源、重发码、发布前后各阶段的绝对截止时间。原主线 55 项 caller 控制完整通过，未缩短执行分母。
2. **JSON identity/cache**：缓存以重新读取的完整源字节为身份，容量有界；保留 D 既有 v04/v05 语义。最小修复 54 项通过；main/D 合并又保留原 main 的三键 2,049-key 碰撞和完整 handle fallback，单独迁入 v06，合并组件 57 项通过，0 skip。
3. **MCP transport**：保留严格 JSON、精确 id 类型与通知控制，补入绝对 write-to-read deadline、短写、已受理 key 的状态恢复和有界分页；25 项通过，0 skip。
4. **快照与 proof 来源**：D 修复 165 个不重复控制通过，原生 SafeCore 与 loaded-byte 88 项全部执行；主线单独 proof 来源修复已建立 [PR #1231](https://github.com/TrillionniumFoundation/Hepta/pull/1231)。
5. **runtime 历史 custody**：严格区分精确 current/historical 六文件 tuple，拒绝混合、不明与错误模式。123 项控制通过，原六阶段 GitHub workflow 成功：[run 48012251901](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/48012251901)。

6. **deadline fixture 与严格来源关系**：同一死循环只在原三秒上下文内构建一次，保留源码验证、发码、独立 encoding 检查及既有 wall-window/created_ns 控制。合并后的原 NativeLifecycle 9 项全部通过。新增两处固定编辑的整文件逆向/正向重放，保留原 57,234 B additive authority 和七个 deadline 方法；当前物理文件为 57,719 B，未冒称历史字节就是当前文件。Bootstrap 原 5 项 static、原 5 项 current-caller 和新增 8 项来源控制全部通过，112 个原 ordinary 方法与全部 9 个新增方法仍共同加载为 121 项，原 1,800 秒预算保留。后续已经补入完整 Bootstrap 生产器/读取器 pair 与完整十三文件 gate 关系：22 项相关控制通过；旧矩阵完整 13 项在保留报告接口后通过。所有原方法字节与固定 authority 保留，最终统一候选仍单独执行完整回归。

最小 D 集成的 299 个不重复控制全部通过、0 skip。其本地提交为 `72d2ab40c7e237fb5a93f192a4077b590cb8b572`；通过 GitHub API 发布的提交为 `9680a6e9951e815125dac24fbcd97a81613db380`，二者完整 tree 同为 `a7329bcd39715ab7e2dbccc83fdba18525339be4`。测试归属于本地提交与相同树，未声称不同提交身份上的新 CI 已执行。见 [minimal-safety-publication.json](minimal-safety-publication.json)。

### 当前执行队列

真实 main/D 合并有四个 merge base、21 个文本冲突，按实际 stage 1/2/3 解决；保留 main 新功能和 D 原有更强控制。此时尚未把最终合并称为完成资格。

构建准备期间还发现一次入口选择错误：基础 prepare 自身通过，但其较小 profile 在 stage 3 只生成 295 个节点，缺少当前目录中的四项产物。没有发布这个候选，也没有把其旧 entry 拒绝解释成 D 实现损坏。改用仓库已有 `hia_native_front_word_c2_service_prepare.py` 后，完整 7 stage 的节点数恢复为 `[1187, 1198, 1305, 939, 307, 307, 151]`，75 个 publication、完整 build plan 与 D 基线逐字一致；59 个构建 artifact root、60 个 phase 和 907 条 binding 保留。59 个构建 root 不等于七个原始信任根。错误入口的 checkpoint 与诊断当时单独保留且未发布；执行器重建后，未持久化的本地原件目前无法重新读取。正确 profile 的完整数据已先前发布，最终源码身份仍需冻结后重验。 目录核对见 [完整 profile 数据](native-service-prepare-domain-summary.json)。

| blocker | 关闭条件 | 当前状态 |
| --- | --- | --- |
| discovery 独立 selector 组合 | bootstrap-only、discovery-only、共同启用均无缺键且 owner/资源一致 | 组合 9 项和来源关系 20 项通过；595 输入下原完整有限域通过，最终源码新增输入仍单独核验 |
| 完整历史源码门禁 | 全部实际输入、原 393 方法、原 900 秒预算与终态重读 | 9,320 文件的工作候选已通过原 393 项；47 个原 selector 保留，尚非最终发布 HEAD 或产品资格 |
| 当前行为入口 | 原 imports / verification-source 协议、裸入口与完整来源控制 | 冻结 611 输入在 Python 3.14.4 的 3/3/6/51/22 各组均通过，重复方法不重复计数；最终 613 与完整候选单独验收 |
| 最终原生源码身份 | 原七根 preseed；当前完整 profile 的 native source-contract；完整产品目录；提交与 tree 冻结 | S 已发布；原派生的前置 295 方法集合发生 setup ERROR，构造器未启动。S2 正在修复并完整复验，之后重新发布源码身份、派生 F |
| main 的完整 author 控制 | 原 16 项方法、repair、原冻结 178 输入及 GCC、Clang 命令均实际执行 | S 同树工作候选全部通过；178 是语料输入数量，不与 unittest 方法数相加；保留早期 unknown 启动历史 |
| 最终公开发行入口 | omitted/false 两次真实 native build、cold、安装、重建、全包比对及 CLI | 原 campaign 准备中；未借用旧 D 结果 |
| 最终 runtime tuple 与原协议 | 精确 Hepta commit/tree/catalog 配对，原 reader 和完整原 campaign | 桌面 Runtime 18,754 个输入已就绪，原 identity/import 检查通过；等待最终 F 配对，43200/8100 秒原观察预算保留 |
| 七个 Lean 模型实际重放 | 固定检查器、真实 kernel、axiom 清单、原正负控和匹配源码身份 | 冻结 D 的 114 theorem 与语义负控已经通过；最终合并提交门禁待执行，PR CI 仍排队 |


### 完整源码与当前行为入口的后续实测

**原 393 项已在完整工作候选上真实通过。** 输入是 9,320 个文件、600,061,803 字节，实际索引 tree 为 `56fac26693e41d7bc1855997ee2dd74f0d8f5251`。原测试模块逐字一致，原 900 秒预算保留；报告的 unittest 耗时为 46.812 秒，子过程为 47.218655 秒，包括完整来源前后核验的外层为 60.394397 秒。原 stderr 83,436 字节，末尾明确 `Ran 393 tests` 和 `OK`，没有跳过摘要。完整输入的字节、模式与索引在执行前后相同。见 [原393完整源码公开读回](original393-full-source-public-v1.json)。

此结果关闭的是这份工作候选的历史来源控制门禁。真实 current 文件始终单独捕获，原控制在明确、完整、可逆的数据视图中执行。原报告的 `physical_current_source_qualified`、`current_product_execution_qualified` 与 `whole_native_stack_qualified` 仍为 false；没有把历史控制通过转换成当前产品的全部语义正确性或最终发行资格。

新来源适配还经历了独立破坏测试：验证前和回调中丢失 owner 不能退回旧分支；第三个 preparer 文件不能通过同时改写保存的字节、initial 和 rows 元数据来逃过终态核验；完整 pair 不能混用 current/D 文件；十三文件关系必须核对全部成员，私有数据目录的额外文件、软链接、改码和 owner 替换均遭拒绝。这些修复发生在合并适配阶段，未把尚未发布的中间代码描述为已经合格的产品。

**行为入口的 Python 3.14 复验也已完成。** 冻结 611 输入后，原 imports CLI 的 3 方法、verification-source CLI 的 3 方法、6 个裸入口、51 个来源控制与22 个保留行为控制全通过，零跳过。两个 CLI 与裸入口重放同一组原六个方法，不能把重复运行累加成新增唯一测试。VM 与未选择后端分别保留完整 185 案例及两次原基线；六份实际观察文件均为647,974字节、SHA-256 `4150e4da2d74e4caab07696c227fd43c1fa9d2bc922a6b74e33645144baab66b`，候选均零差异。32,572 次入口明确属于 VM，不算原生机器码证明。完整口径见 [Python3.14复验与计数更正](behavior-entry-python314-public-v3.md) 和 [对应证据](behavior-entry-python314-public-v3.json)；原 v2 两份文件保持原字节。实际已测快照是原 builder 的 598 个唯一字面输入加 13 个辅助文件，共 611；当前 builder 保持原 598 项顺序，仅追加 merge reader 与 fixture，成为 600 个字面输入，加同一组 13 项后才是另一个 613 文件范围。13 项的完整路径见 v3，不能简称为额外包入口，也不能把 613 当成 builder 字面 INPUTS 数量。

先前 Python 3.12 的真实失败不被覆盖：verification-source 为1通过、2错误，裸六方法为4通过、2失败；VM185中的106案例出现406项终结阶段删除事件差异。主机与解释器同时变化，本轮不能证明解释器版本是唯一原因，也不能宣称所有 Python 版本兼容。遗漏依赖的609输入副本同样保留为失败，不拿后来611的通过回填它；最终613输入及完整源码还要按自己的身份验收。

**Source9 原入口的最后一组来源适配已完成组件验证。** 在单独的728文件、20,399,066字节来源范围中，原5项与新增6项共同经原direct runner执行，11/11通过、零跳过，耗时61.408秒；全部输入字节与模式执行前后一致。原153文件 authority、49项转换及5个原方法的字节/AST均保持，current→D→固定历史关系逐层校验。新方法覆盖实际 current capture、未知/混合来源、晚回调与返回数据破坏。这里依然只是来源custody资格，最终产品与运行时字段保持false。两个本地SIGKILL137尝试未完整通过，也不被远端结果回填。见 [Source9公开证据](source9-audit-summary-v3.json)。

### 合并工作树最终来源门禁与源码 S 发布

最后一轮来源控制针对完整的 9,323 个文件、600,090,308 字节执行，五组分别为 28、51、27、32、11 个方法。独立复读五份原 stderr，确认全局共 149 个不同的完整测试 ID，全部 ok，零 skip、expected failure 和 unexpected success。tuples 的 32 项仍包含 additive 7、solver 12、matrix 13；早期严格 runner 因重叠 selector 在执行前拒绝的那次记录仍是 0 方法、退出码 1，没有删去原方法来取得通过。整轮外层耗时 188.889582 秒，全部源字节、模式与索引在执行前后相同。

同一树上的原作者 16 项 unittest 另行全部通过；repair 两臂各保留 full/paged/confirm 的 12/8/8 个案例；固定 f33d 语料的 178 个输入在原 GCC 15.2.0、Clang 21.1.8 命令中重放通过。178 是固定语料输入计数，不能与 unittest 方法数相加。最终作者任务退出码为 0，输出完整、持久化、终态已确认；第一次启动的历史结果仍是 unknown，随后正式 future-launch fence 与新独立任务分别留档，不能把 fence 解释成此前从未运行或已经证明进程静止。见 [工作树来源与作者门禁说明](working-tree-source-author-gates-public-v1.md) 与 [完整 ID、原终态和历史记录](working-tree-source-author-gates-public-v1.json)。

这些门禁发生在发布前的工作树 `245c8d19029b2c7631643b84d19455e15cf80803` 上，未冒称它们已经在后来 GitHub 创建的提交身份下重新运行。root 从原父树和全部 363 项变更独立重建索引，70 个新增 blob 全部逐 Git SHA 核验，得到完全相同的 9,323 文件 tree。随后发布源码 S `2bb265f9f7833fe0b541e20337a75ad8a6c8a7c5`，双父为最小修复 `9680a6e9951e815125dac24fbcd97a81613db380` 与 main `56a6b17d4a01da4b11ebba547575e9b7981a9600`；分支更新使用原 head 的 lease，并再次读回确切 remote ref。原 main 工作副本与索引保持 clean。见 [S 发布记录](source-S-publication.json) 和 [独立完整 tree 校验](source-S-independent-tree-verification.json)。

下一步原生派生严格以这个远端 S 的实际身份开始，再形成派生产物提交 F。原七个引导根已从工作流固定的 carrier 及唯一父提交逐 blob 和完整 SHA-256 核对；不能把八个 bootstrap 交付可执行文件当成八个独立信任根。已找到并实际核实 Python 3.12.14，将在独立环境中使用原固定依赖、原完整 profile 与原门槛。只有 F 发布并物化确切身份后，才执行最终 fresh cold、formal 和默认安装/runtime campaign。

性能／ABI 的补充审阅被平台自动安全审核以“可能涉及网络安全风险”中止，该子任务没有重试或改写以绕过限制。已完成并持久化的 D 性能实验及其原范围保持；源码、派生和最终门禁工作继续执行。

### S 的原生派生前置失败与 S2 修复

已发布 S 的原 native source-derivation 流程真实运行后整体失败。完整计划里的 15 个脚本块与 S 的原工作流逐字一致；原 1,200 秒总预算及各内层原预算保留，源文件前后未变。direct_edges 的原集合是 295 个方法：291 个实际方法得到 ok，但 CallerQualifierProjectionTests 的 setUpClass 出错，使另 4 个方法未启动。后续 endian、constructor、bootstrap export、frontend 双重构建和 delivery 均未执行，该组整体失败，原生派生尚未执行至构造阶段。

实际参数是 `project_qualifier_caller=True`。历史数据 stage 首先缺失 `tools/hia_additive_caller_gate_history.py`，完整依赖核对又发现相关固定 fixture 和 qualifier 文件也需一起提供。报告中 preparation_products 命令虽然退出 0，其正文明确是 not_started、完整快照为 false、文件清单为空；它保存的是诊断，不是 prepare 成功。原失败、291 个 ID、4 个未启动方法、全部阶段与原日志绑定见 [S 原派生失败说明](native-S-derivation-failure-public-v1.md) 和 [完整证据](native-S-derivation-failure-public-v1.json)。

S2 在独立工作副本修复这层来源适配，已发布 S 保持原样。修复同时区分“内部 stage 为解释历史数据所需的依赖”与“调用者显式声明的请求域”：不能自动补齐调用者漏掉的名字，也不能因此开启未请求的可选来源组。原方法正文和固定 authority 保留；旧比较 fixture 明确使用认证的历史数据视图，当前物理输入另行捕获和封口。各工作候选的局部通过只属于各自的字节范围，原生构造、最终 F、安装发行和实际 MCP 消费仍各自需要新门禁。

### 最终 formal 的准备状态

原 393 独立 workflow 的解释器字面固定为 Python 3.14.10。先前已经完成的原 393/900 秒重放使用实际 Python 3.14.4，只能按该实测环境报告；后续精确版本环境正在独立目录准备，不能冒称二者是同一 CI 环境。

最终 formal 尚未运行。已对 S 的原 workflow、五个 owner、工具链 lock、固定依赖和现有 Lean 安装做只读核对。formal workflow 指定 Python 3.14，verified-kernels workflow 则另指定 Python 3.12.14，不能将两个环境要求混用。原 formal 的 15 分钟总限额、匹配的 fresh cold、独立 decoder/CNF、scalar identity、新增 snapshot 控制和全部原 owner 都列入 F 的执行计划。

Lean installer 的 809 是原归档选择成员计数：777 个声明的 olean、1 个 kernel 和 31 个库成员；后者包含 19 个常规文件与 12 个链接。常规文件搜索额外包含 installation.json，不能把搜索得出的 798 个常规文件误称缺少 11 个安装成员，也不能说全部 809 都是常规文件。原 runner 要求的 kernel、777 项 olean 声明集合及三个主共享库已经按各自边界核对；这不构成新的 kernel 定理重放。见 [只读环境准备说明](formal-S-environment-preparation-v1.md) 和 [准备证据](formal-S-environment-preparation-v1.json)。最终 F 的正式 installer 和全部模型门禁仍须执行，工具链记录中原有的信任限制保持。

### 执行器重建后的恢复与证据可用性

本轮执行器掉线并重建后，先前本地 `/` 与 `/tmp` 的任务目录已不存在。已发布的31份审计文件从原完整 Git tree `e66f19bff01aaee7e9755a7f45f093102ec0b012` 恢复，仍为370,220字节；没有重新生成并冒充原证据。当前源码的376文件增量包在掉线前已完整传出并核对 SHA-256 `7292439874133b82bfb4191fc42de117262faa1f78fb7933fe4f0c4fea86153d`。据此和逐 Git blob 核验的原 D 树恢复全部9,320个文件，未删输入；最后的报告接口修改与独立CI脚本也另行保存并核对了确切字节。

原本地大 manifest 未传出。恢复后生成的是新的独立 manifest，2,811,635字节、SHA-256 `5ac3a76b726e4f9ca9f6c44a65abc7149e9bc4529b791509bba54c94cd13d990`，不声称复现原 `8e29…` 文件。最初恢复脚本因私有 checkout 的0600/0700权限与预期0644/0755不一致，在写入产品文件前失败；核对完整 D 内容和执行位、规范化独立副本权限后才成功。原 D 工作目录未改。

部分未持久化的本地 OOM、来源适配失败与Python3.12失败 raw 目前无法重新读取，只保留已观察结果、哈希和对话记录；不能声称仍可下载，也不会重造文件当作原件。当前远端393、Python3.14完整重放及其源码、完整 raw 与结果仍可核验。旧的 HIA 小时续研任务已核实处于暂停状态；本轮未创建或恢复续研调度。

### 尚不能伪装成已关闭的研究和产品目标

全语言自举、完整通用 runtime 替换、所有平台/所有设备执行、完整 ISA/实现对应证明以及 NDU 的真实任务净收益，仍各自需要实现与实测。没有把 false 改成 true、删去负控、减少控制数量、提高原始时限、将 unknown 当成功或以定时续研替代执行。

下一阶段先让一个冻结的 Linux x86-64 组合完成从原始信任根到真实 agent 调用的完整可复现闭环；随后以同样协议扩展 AArch64/Android。语言扩展先解决现有编译器容量与模块边界，再逐项增加语义。安全扩展应从受限模型与实现对应入手；性能与 NDU 使用预先固定任务集、强基线和完整成本记账。每项关闭都应附真实输入、产物和原门禁，而不是一个总体“完成百分比”。
