# HIA / Hepta / hepta-runtime：整仓审计与闭环工作记录

审计日期：2026-12-08（America/New_York）；第13次证据快照，实际工作继续。当前Hepta来源S5为`2586e821a936bb980fb884f3b0cab641f037eb0c`，派生候选F5为`18fe607db5f0c0b0b1ff950c7115e5d15e282095`。F5 Source12、formal、原393与merged180完整通过；current203在ROG末端来源复读失败，在AI395原600秒预算内完整通过，两次记录均保留。原native18两次失败仍在，完整Store trace已独立读核；原默认发行已完整通过5789.232440/21600，两次实际构建、安装后重建与相同完整wheel均保留。typed原生JSON159与record执行的全部原件已补齐；后继嵌套record新增50项与原159项实际通过，三模块程序实际机器调用及两个完整归档均已独立复核，确切源码已发布0dd6168。Runtime767来源已在两台主机完整复核，匹配产品门禁尚待前置条件。没有新建或恢复按小时续研任务；`all_blockers_closed=false`。最新状态、证据范围与当前完整回答见第16节和CURRENT-ANSWER.zh-CN.md。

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
| Hepta 来源修复 S2 | `ad8605ddc82c1737cb5e50345b03552411056ad0` | `0afa7e5ceb4664af3bd3ca2c6dd4c4155de99d0b` / 9,323 |
| Hepta 原生派生 F | `e7b6c509119027c7d52e5535572a7960104dd9ae` | `df55170832314540cc111454fdc7a3efc2bee802` / 9,323 |
| Hepta 来源修复 S3 | `e8be82adc12824b0193fb544a5d74f2df086263f` | `9066107abda9c24d7692c366d7be6c3a5fbab9c6` / 9,324 |
| Hepta 原生派生 F2 | `4ef0a2d360187b0ff05ed23257e071ff2ee25305` | `094e7bd9a8a12a75df110fc4195bd55a16bc3371` / 9,324 |
| Hepta 历史来源 S4 | `17cd3de53a8da933cbe3425a3e5e11c2469c747e` | `af2d4aac2771c2867d3b4ab1657e191ef795f538` / 9,324；唯一父 F2 |
| Hepta 历史派生 F4 | `017242f1b0464149237165772a1d83fb01fbe3ca` | `d363c81b38d4b4ad4eb09f8cc648956382b67df1` / 9,324；唯一父 S4 |
| Hepta 当前来源 S5 | `2586e821a936bb980fb884f3b0cab641f037eb0c` | `377a8eafa7b1f06af73fdeb8144cd9ce09b09179` / 9,324；唯一父F4 |
| Hepta 当前派生 F5 | `18fe607db5f0c0b0b1ff950c7115e5d15e282095` | `d7a247203c0a9237d73e170483f6de5a1235ad39` / 9,324；唯一父S5 |
| HIA typed workspace开发版本 | `ecf7e1d33d5a21380b96ac0b35c618ecef38c272` | `abe0c61a8a4c08a2b39af9735d9e780f81647449` / 9,342；唯一父806b9a6a |
| Hepta AArch64 compact | `ccb0fe60854599a6d1a34f3fdc096fd7709d6198` | `d12368dd8c75bfb2995ee6f4a8614c343200cf1b` / 9,013 |
| hepta-runtime main | `69b34953bc4fd3bedc2170374a993df08c2fad69` | Python worker 消费 ABI 单独核对 |
| hepta-runtime 原生候选 | `d8275b3f254b7124118fec6c701e1814ff723456` | 原生注册表、候选 tuple、完整验收协议单独核对 |
| hepta-runtime 前一公开候选 C | `45b28f2bdd87757f03ad1c78db82964402064398` | `8f39d4fba6594f6b6a818e1aef865242d73eaf28` / 30,976；双亲保留 |
| hepta-runtime 当前 S4/F4 候选 | `73d66a1dfc2d38d0a865e1f40544bdaa9ab9f5c1` | `80735d70ccf6729b449a769de3fad19449752779` / 30,976；唯一父 C |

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

**上述旧 D 冷构建不是默认公开安装入口和整个 worker 的替代验收。** 默认 PEP 517 入口要求 `omitted` 与 `hia.reference-wheel=false` 两种设置真实构建和安装。后来冻结的 F2 已按原 workflow 完成同次 fresh cold、两个完整构建、安装后重建和全 wheel 比较，详见本版终态节。最新 S4 又改变了 workflow 与测试/来源前置，其新的原生派生和最终 Runtime 组合仍须使用实际新身份验收，不能直接继承旧 D 或 F2 的通过。

现有范围也有明确容量限制。D 编译器本身使用 127/128 个函数、1,514/1,536 个块、8,144/8,192 条操作，余量仅 1 个函数、22 个块、48 条操作。输入和工作区各 1 MiB、0–6 个内部结果、公开入口至多一个标量结果；一般递归受 256 帧及 6 MiB 私有帧预算约束。扩展后端不能简单继续堆功能而忽视结构余量。应先拆分能力和模块边界、建立可测的链接协议，再扩展语言覆盖，不能偷偷增大预算后把旧门禁称为通过。容量和明确未覆盖项见 [HIA_SELFHOST_LANGUAGE_COVERAGE.json](https://github.com/TrillionniumFoundation/Hepta/blob/d5e29598a4834e65e283099c20b3cfb6cb69c0e2/docs/HIA_SELFHOST_LANGUAGE_COVERAGE.json)。

自举证明“这个实现能够构建后继实现”，不是编译器正确性定理。当前链保留七个原始信任根，派生发布八个 bootstrap 可执行文件；不能把八个发布文件误叫八个独立信任根，也不能说原始信任已经消失。仓库保留 `whole_HIA_language_self_hosted=false` 和 `compiler_correctness_formally_proved=false` 是正确的范围说明。

本轮又对 F 中五份完整语言覆盖和 agent 能力声明逐 Git blob 复核，形成 [语言与 agent 缺口清单](declared-language-and-agent-gap-inventory-v1.json)。v95 的各 profile 合集包含 54 个 opcode 名称，但这不等于任意类型、签名、资源组合或目标平台都已实现。声明仍将 **general_core_checker** 和 **general_object_linking** 明列为未实现：一般模块图、任意复合资源与结果形状，以及任意外部符号、重定位、公开资源签名和一般 ELF 链接均未由当前有界 Selfhost-Core 覆盖。公开原生调用仍限 0–16 个标量参数、0 或 1 个标量/unit 结果，目标为 little-endian Linux x86-64 SysV。该清单是逐文件审计的能力声明，不冒称新增执行或证明。S3 本轮 15 个变更修复的是来源关系、物理观察和测试/交付输入，不是把这些通用语言缺口实现完毕。

## 5. Agent 接入与 hepta-runtime

运行时已经定义十一项 HIA 工具：`hia_describe`、`hia_artifact`、`hia_read`、`hia_context`、`hia_inspect`、`hia_candidate`、`hia_verify`、`hia_emit`、`hia_evaluate`、`hia_adopt`、`hia_rollback`。输入/输出 JSON schema 校验与 HIA 语义验证是不同层。见 [hia_contract.rs](https://github.com/TrillionniumFoundation/hepta-runtime/blob/69b34953bc4fd3bedc2170374a993df08c2fad69/src/mcp/hia_contract.rs)。

合理的新 agent 流程是：先取得目录与能力说明，再分页读取与请求绑定的内容寻址资源；建立带时间和资源预算的上下文；提交候选；分别取得源码/语义、目标机器和必要的最终机器码证明；测量候选与基线；最后以匹配的上下文、构建、验证和测量凭据采用。不能把“后端能发出 ELF”当作 agent 已经拥有部署权限。

本轮 discovery 修复保留 233,995 B 完整工具目录的原始字节，以资源引用和分页读取提供给 agent；提供三类可验证的请求样例：canonical lowering、Core equivalence、emitted-native。需要真实 baseline、native artifact 或 build receipt 的字段明确标识，样例占位符不构成凭据。原生 renderer 的工作区维持 73,728 B，通过相同解码格式的 seed 压缩将 table 与 seed 合计控制在 72,977 B，没有截断目录或提高预算。组件阶段 6 项控制通过；独立 review 又找到 bootstrap-only 组合缺口，补齐后该组合的已有 4 项 fixture 与新增 5 项控制全部通过、0 skip。其完整历史来源关系随后通过 20 项控制；独立复核补入了“后续回调篡改先前文件和保存清单”的真实负控。原 bootstrap 有限域又在单独冻结的 595 个物理输入下完成两轮 232 项、两轮 15,830 项原始对照、15,830 项原生对照和 current-dispatch，结果为 `PASS_FINITE_ONLY`。首轮在终态源码重读时发现一处仍指向旧 reader 的 consumer，失败如实保留，修正后重新生成 authority 再完整执行。该轮使用明确的 development component；最终合并又新增来源关系输入，其最终 cold、安装及全产品资格仍须另验。 完整分母、逐进程终态及源码身份见 [Bootstrap 有限域实测](bootstrap-finite-development-public-v2.md) 与[原始字段摘要](bootstrap-finite-development-public-v2.json)。

运行时 main 当前启动 `python -B -E -s -m hepta.hia_agent_worker`。D 默认 wheel 提供原生命令和数据，不提供旧 Python import API。把两者简单装到一起会破坏调用 ABI；需要选择匹配的原生 runtime 候选和精确 commit/tree/catalog tuple。见 [hia_provider.rs](https://github.com/TrillionniumFoundation/hepta-runtime/blob/69b34953bc4fd3bedc2170374a993df08c2fad69/src/mcp/hia_provider.rs)。

先进 runtime 源码记录 136 个原有工具声明，36 条 source-registered 路由、100 条尚未注册路由；注册数量不等于通过产品门禁的 handler 数量。原生 worker、整套通用 runtime 和生产激活必须分别验收。原完整 campaign 即便通过也明确保留 `whole_worker_qualified=false`、`general_runtime_136_handlers_replaced=false`、`historical_1146_protocol_qualified=false` 和 `production_activated=false`。见 [runtime_mcp_sources.json](https://github.com/TrillionniumFoundation/hepta-runtime/blob/d8275b3f254b7124118fec6c701e1814ff723456/native/runtime_mcp_sources.json) 与 [原 campaign](https://github.com/TrillionniumFoundation/hepta-runtime/blob/512bf0a9fde9e97ba3b1c1f97e42f3481b6dbab8/tests/hia_current_native_campaign.py)。

语言独立性、有界后端自举、HIA agent 工作流交付与整套通用 runtime 重写是不同目标。HIA 的直接机器码后端和自举闭环不以把 136 个通用 handler 全部改写成 HIA 为必要条件；用户若还要求这一更大范围，它应作为独立交付目标，不能借语言入口通过而宣称完成。本文保留该目标，同时优先验收 HIA 自身从源码到 agent 调用的完整链路。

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

本轮已在冻结 D 上实际重放全部七份 Lean 模型，114 个 theorem 经 Lean 4.19.0 kernel 检查通过，axiom 依赖检查通过，改变 capability kind 的原语义负控被 kernel 拒绝。检查器来自完整官方 archive，经仓库锁定 SHA-256 校验，809 个归档选择成员按原工具提取；初次网络读取超时保留为失败，之后完整取回 archive 再交原 `--archive` 入口核验。原报告 [formal-inventory-D.json](formal-inventory-D.json) 为 45,924 B，SHA-256 `9445be594e795173ccf41ca1665839be2da640ff7f77ff7ab375688fbe85597d`。源码、检查器和 support manifest 前后不变。派生候选 F 现已另行完成精确提交的原 formal 域；其结果见第 10 节，D 的历史报告保持原样。

SafeCore 的版本化 profile 覆盖单函数、有限无环 CFG（至多 16 块、64 操作）、有限标量语义以及最多一个 borrowed buffer；v1 是 unsigned 基础，后续 v2–v6 分别扩展 u16/cast、checked shift/negation、multiply、division/remainder 和 signed 语义，保留原结构和资源边界。对象/映像范围包括 64 KiB text、16 KiB caller stack、规定 SysV AMD64 ABI 和受审查 ELF loader 形状。超范围、未知求解结果、超时、缺失路径或不支持的机器指令必须拒绝，不允许降成随机测试后给出证明通过。见 [SafeCore 文档](https://github.com/TrillionniumFoundation/Hepta/blob/d5e29598a4834e65e283099c20b3cfb6cb69c0e2/docs/HIA_SAFE_CORE_MACHINE_VALIDATION.md)。

**验证器具备某种 profile，并不表示 agent 入口已经开放它。** 当前 agent 的 `hia.agent.safe-core.scalar-supplied-elf.x86_64.v1` 入口先拒绝非 shared 和非空 foreign 集合，以默认 v1 调用 `_profile` 与 artifact validator，没有选择 v6。因此公开 agent 证明通路是更窄的 unsigned scalar、无环、无 foreign/borrowed-buffer 入口；上段的 signed 和一个 borrowed buffer 属于 raw validator 的版本化能力。消费端也严格核验 v1、单入口、shared 与空 foreign。见 [hia_agent_service.py](https://github.com/TrillionniumFoundation/Hepta/blob/d5e29598a4834e65e283099c20b3cfb6cb69c0e2/hepta/hia_agent_service.py) 的 `_independent_native_refinement` 和 [hia_proof_contract.py](https://github.com/TrillionniumFoundation/Hepta/blob/d5e29598a4834e65e283099c20b3cfb6cb69c0e2/hepta/hia_proof_contract.py) 的 `_safe_core_method`。

对最终机器码的独立验证能减少对生产编码器和优化过程的信任：不要求重新执行 producer 得到同样字节，而是检查提交的确切字节是否满足模型中的内存、ABI、终止覆盖和语义关系，并检查非空前提。当前 D 已有 HIA 的 subject、ELF、instruction、obligation、scope 和原生 CNF solver owner；Python 参考验证器仍是另一条重要的控制路径。仍必须审查模型与硬件 ISA 的对应、求解器/检查器、装载、操作系统和实际内存身份。

本轮修复了 proof 来源清单缺口和非阻塞有界快照：证明元数据覆盖 Core admission 的实际来源；FIFO 等特殊对象不能让快照无限等待；短读、文件变化、错误释放和符号链接的原控制继续执行。D 的已有 loaded-source 和实际 native mapping 绑定被保留，没有用主线较旧机制覆盖它。SafeCore 原 83 项与 loaded-byte 原 5 项在真实原生 decoder/CNF 下 88/88 通过，完整 D 修复共 165 个不重复控制通过、0 skip。另按 formal workflow 的原生 selector 环境重跑 94 项，存在覆盖重叠，不能把两组直接加总。

“超越 Rust”应改成具体性质比较：某个候选在明确定义模型下对所有输入等价于规格，确实比“该 Rust 程序通过类型检查”多保证了一项功能性质；Rust 的内存安全承诺、unsafe/FFI 边界以及 HIA 的受限模型并不是同一个全序排名。Rust 的官方说明也明确区分安全抽象和 unsafe 责任。没有任何这类结果能排除恶意内核、硬件故障、侧信道、并发协议错误或错误规格。[Rust Reference](https://doc.rust-lang.org/reference/unsafety.html)。

自举固定点、源码哈希和代码透明分别回答可重建性、身份和可审查性，不能充当正确性证明。成熟的验证编译器也明确列出可信基与定理前提；逐次 translation validation 同样只覆盖其模型与求解范围。[CompCert 语义保持定理](https://compcert.org/doc/html/compcert.driver.Compiler.html)、[CompCert trusted computing base 研究](https://arxiv.org/abs/2201.10280)、[Alive2](https://github.com/AliveToolkit/alive2)。

七个模型、五个实际 owner、raw SafeCore 与公开 agent 入口各自保证什么，以及全 Core、checker/ISA、FFI、并发、host/hardware 和跨平台的具体未闭合条件，另见 [当前形式化范围与关闭标准](formal-safety-current-scope-v7.md)。该补充只整理已完成的 F 实证与当前 S3 契约，未将来源门禁通过当作新形式化执行。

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
| Linux x86-64 | 有界 D 自举发行已验证；S3/F2 的 203、393、180、formal 及 F2 完整默认发行已通过。F2 Source8 超时与 native05 原失败保留；最新 S4 55 项通过，F4 派生和最终 Runtime 组合仍待原完整门禁 |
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

### 第9次证据快照保留的执行队列

本表保留第9次更新时的状态；S4派生、F4公开及Runtime后续执行以文末第10次更新为准。

真实 main/D 合并有四个 merge base、21 个文本冲突，按实际 stage 1/2/3 解决；保留 main 新功能和 D 原有更强控制。此时尚未把最终合并称为完成资格。

构建准备期间还发现一次入口选择错误：基础 prepare 自身通过，但其较小 profile 在 stage 3 只生成 295 个节点，缺少当前目录中的四项产物。没有发布这个候选，也没有把其旧 entry 拒绝解释成 D 实现损坏。改用仓库已有 `hia_native_front_word_c2_service_prepare.py` 后，完整 7 stage 的节点数恢复为 `[1187, 1198, 1305, 939, 307, 307, 151]`，75 个 publication、完整 build plan 与 D 基线逐字一致；59 个构建 artifact root、60 个 phase 和 907 条 binding 保留。59 个构建 root 不等于七个原始信任根。错误入口的 checkpoint 与诊断当时单独保留且未发布；执行器重建后，未持久化的本地原件目前无法重新读取。正确 profile 的完整数据已先前发布，最终源码身份仍需冻结后重验。 目录核对见 [完整 profile 数据](native-service-prepare-domain-summary.json)。

| blocker | 关闭条件 | 当前状态 |
| --- | --- | --- |
| discovery 独立 selector 组合 | bootstrap-only、discovery-only、共同启用均无缺键且 owner/资源一致 | 组合 9 项和来源关系 20 项通过；595 输入下原完整有限域通过，最终源码新增输入仍单独核验 |
| 完整历史源码门禁 | 全部实际输入、原 393 方法、原 900 秒内层预算与终态重读 | 实际 F2 完成原四块、47 selector/393 原方法；131.962183 秒小于原 1,200 秒外层。完整 13,026,681 B 内层报告、18 文件原包和全部方法已独立读核 |
| 当前行为入口 | 原 imports / verification-source、裸入口、完整 bootstrap 来源与 native 调用 | 实际 F2 的 Source/CLI 12 块中 10 通过、2 失败；完整 VM 有限域通过，最后 unselected 方法原 1,800 秒超时，独立 reader 缺报告失败。原裸 6 项另行全通过，属于已有方法重复；native 18 块另在 verified-shared 正例失败 |
| 最终原生源码身份 | 原七根 preseed；完整 profile、完整交付目录、提交与 tree 冻结 | 实际 S3 原 15 块和 13 交付成员通过后发布 F2；最新 S4 已公开并完成 55 项控制，但 S4 的原 15 块、13 交付成员及唯一子提交 F4 尚待完成 |
| main 的完整 author 控制 | 原 16 项方法、repair、原冻结 178 输入及 GCC、Clang 命令均实际执行 | S 同树工作候选全部通过；178 是语料输入数量，不与 unittest 方法数相加；保留早期 unknown 启动历史 |
| 最终公开发行入口 | 原默认 PEP517 build/install/rebuild/wheel 全包比对及 CLI | 实际 F2 的完整原 workflow 已通过：5,063.933212 < 21,600 秒；同次 fresh cold、两个完整构建、14 对比较/28 次 CLI 和全 wheel 相等。该结果不自动授予 S4/F4 或最终 Runtime 资格 |
| 最终 runtime tuple 与原协议 | 精确 Hepta commit/tree/catalog 配对，原 reader、Rust/release/native/workspace 全协议 | 已公开 C 的实际 S3/F2 tuple 与原 600 秒 133 方法通过；原 release 的 2,813 执行项和三个产品阶段通过，外围 Cargo 读取检查失败并保留 FAILED。对应读取修补六控制通过。最终 native/Rust/workspace/whole worker 仍待新的完整组合验收 |
| 七个 Lean 模型实际重放 | 固定检查器、真实 kernel、axiom 清单、原正负控和匹配源码身份 | 实际 F2 用 209.16 秒完成原 900 秒有限域；7 模型/114 theorem、100 唯一方法、5 owner 和本次 fresh cold/decoder/CNF 全部通过；前两次 wrapper failed 原件保留 |
| 当前 caller 完整门禁 | 原 185 方法保留，全部新增方法、原 600 秒预算及物理来源封口 | 实际 F2/Python 3.14.10 的 203 个唯一方法全部通过、零跳过，139.914552 秒；ID 和顺序与私有 v5 完全一致。原 F185 与私有 v4 失败保留 |


### 第 9 版：F2 默认发行通过，S4 已发布，最终组合仍待闭合

#### Runtime：同一公开提交完成全部原历史控制协议

最终 Runtime C 的 tree 为 `8f39d4fba6594f6b6a818e1aef865242d73eaf28`，真实直接父依次为 `512bf0a9fde9e97ba3b1c1f97e42f3481b6dbab8` 与 `69b34953bc4fd3bedc2170374a993df08c2fad69`。相对 C4 只更新两份当前 S3/F2 tuple JSON，完整源码仍为 30,976 文件、1,222,398,886 字节。两份 tuple 不属于固定历史 2,072 项恢复域或其 1,539 项子域，但整份 `.github` 的当前物理来源仍被完整捕获；不能用“历史域排除”跳过当前字节校验。公开分支 `codex/hia-runtime-safety-convergence-20261208-96e358` 使用已有正常 Git 认证和空 expected lease 发布这个已验过的原始对象，没有用 API 重建另一个时间戳/SHA。root 独立回读 ref、tree、双亲和实际原始 commit；提交为 unsigned，未称签名认证。见 [公开提交](runtime-C-original600/PUBLIC_COMMIT.json)、[公开 ref](runtime-C-original600/PUBLIC_REF.json)、[push 原日志](runtime-C-original600/PUBLICATION_PUSH.log)及[完整来源审查](runtime-C-original600/ROOT-TERMINAL-REVIEW-v2.json)。

实际原 600 秒 job 在 AI395 上以 succeeded/exit0 完成，正式 phase 为 **320.895761976 秒**。前段 10+16+9+70 共 105 方法全部完成，原 writer、writer7、reader、current9、reference、custody12 六个尾部阶段也全部完成；正式方法分母为 **133 个唯一 ID、零跳过**，其中 107 原方法、26 新来源/进程控制。prefix 外层 64.181372 秒，原 writer 172.360747 秒；完整 phase 包含 prefix 的完整来源捕获和全部尾部阶段。41 个 workspace 方法、11 个 source selection 方法、29 个 REA 方法和 fmt 位于正式 phase 外，单列结果，不混入 133 的分母。见 [完整结果](runtime-C-original600/RESULT.json)、[范围摘要](runtime-C-original600/PUBLIC_SUMMARY.json)、[全部固定 ID](runtime-C-original600/METHOD_ID_VERIFICATION_v2.json)和[保全的原结果、日志和下一流程原协议完整包](runtime-C-original600/recovered-original600-and-protocol.tar.xz)。

root 完整核对 92,045 B 原结果，并从固定 driver 的字面量重新提取 133 个 ID，与七份完整原日志逐项比较。原 411,992 B writer 日志完整保全；16 个命令、两次外层终态及 prefix 两次所属进程检查共 20 份 owner 均 ECHILD，没有杀死活动后代后冒充成功。整仓来源和声明的解释器、关键库、十个 wheel 封印前后相同；这不是完整 stdlib/site-packages 清单。早期两份本地派生审查文件未保全，本版明确列出其原 SHA，使用保全的 37 份原产品与输入文件重新独立派生 v2 审查，没有重跑产品或捏造旧文件字节。新合并包共 70 个普通成员，另外包含下一 native/Rust 流程的原协议文件；70 不是测试数，也不是原 40 成员包的字节重建。见 [恢复范围](runtime-C-original600/RECOVERY.json)、[root 独立终态审查](runtime-C-original600/ROOT-TERMINAL-REVIEW-v2.json)和[环境原结果](runtime-C-original600/ENVIRONMENT_PREPARATION.json)。本次原 600 秒通过不改变旧 C4 的三次失败，也不授予 Rust/native/whole worker 资格。

#### F2 Source/CLI：完整 VM 已通过，最后一个原方法超时

实际 F2 的原 Source/CLI 12 块流程耗时 2,473.646587 秒，整组 **10 块通过、2 块失败**。bootstrap Source8 在原 1,800 秒到期时有 8 个方法启动、7 个完成，第 03 个 qualification 方法 `test_03_complete_unselected_public_domain_and_lazy_empty_refusal` 未完成；没有先出现显式断言失败。四个活动后代被终止并最终回收到 ECHILD，这属于失败清理，不能记作通过。随后的原 always reader 因 producer 报告没有产生而失败。见 [完整失败结果](source-F2-source12/RESULT.json)、[完整独立读核](source-F2-source12/ROOT-COMPLETE-SOURCE-REVIEW-v2.json)及[原件归档](source-F2-source12/complete-original-evidence.tar.xz)。

此前完整 VM 15830 域实际已通过：原 basis232 两次、原 derived15830 两次和候选 1,358,722 次 fresh-machine 入口均有原记录，有限域的 raw/late/terminal 比较为零差异。1,358,722 是实际入口调用次数，不是唯一程序或测试方法数。VM candidate 用时 1,542.578084 秒，qualification 中 unselected 开始时已用 1,721.644809 秒，剩余约 78.36 秒，最终报告未产生。VM 的具体来源标签仍是 `HISTORICAL_FIVE_BODY_COMPATIBILITY`，当前 dispatch 另为 `PASS_CURRENT_INIT_AND_PROGRAM_PROCESS_ONLY`；613 个完整物理来源组件与 F2 源清单对应，不是 613 个测试，也不代表全 Python runtime 已被 HIA 替代。

完整 Source 组有 36 次方法启动、35 次成功，其中五个 Static 方法重复；按 ID 去重为 31 个尝试、30 个完成、一个未完成。另行裸入口的原 6 方法全部通过、零跳过，用时 411.482844 秒，但这六个已在两个 public 协议里出现，不能新增到唯一分母，也不能替代 Source8 的失败。裸入口新增了更严格的 1,800 秒 operator 上限，原裸入口本身没有 aggregate/child 超时。见 [裸 6 原结果](source-F2-bare6/RESULT.json)、[完整日志](source-F2-bare6/step-00.stderr)和[root 核验](source-F2-bare6/ROOT-TERMINAL-REVIEW-v2.json)。

Source 失败归档含 120 个原始普通文件共 15,384,135 B，另有一份 24,102 B manifest，总共 121 个归档条目。root 已完整读核全部条目、两份全仓来源清单相等；约数 GB 的原始观察通道仍保留在执行机，没有声称已全部读回本地。见 [归档独立审查](source-F2-source12/ROOT-FULL-ARCHIVE-REVIEW-v2.json)。尝试提出的 expected/actual 字节相等快速路径没有应用：省略原 parse/canonical 调用时，有限函数身份 guard 无法保证 seal 期间和 GC 回调后的动态依赖语义，因此不能把这份草案称为安全修复。后续仍保留原方法、全部观察和原预算。

#### F2 native：原隔离 companion 正例失败

独立 ROG 新副本执行原 native 18 个选定块，854.500614 秒后 failed/exit1，监督器没有超时。0–4 块通过，包含本次 fresh cold、匹配 decoder/CNF 与 SQLite；cold 整块 232.965703 秒包括外围工作，不能与构造器内层 180 秒字段混用。第 05 块在 574.180701 秒失败于 `check_verified_shared_build` 的原 `good.returncode == 0 and not good.stderr`。原 test 未将捕获的三个通道写入日志，临时目录随后清理，故该次 good 的实际通道没有被恢复。后续独立同例重演找到两个明确问题，见下面的修复节；没有把新诊断倒写成原失败时已观察的数据。见 [完整原失败](source-F2-native18/RESULT.json)、[原 05 脚本](source-F2-native18/step-05.original.sh)、[原 stderr](source-F2-native18/step-05.stderr)、[38 原件加 manifest 的完整归档](source-F2-native18/complete-original-evidence.tar.xz)与[root 终态核验](source-F2-native18/ROOT-TERMINAL-REVIEW-v2.json)。

6/8/10/12/14/16/17 块按原成功条件没有执行；7/9/11/13/15 的原 always reader 仍执行并因缺少 producer 报告失败。此前 31、1、4、5 测试组和 56 core-edit、19 object、10 refusal、8 query 比较输出不能拼成完整 gate 的通过。完整 9,324 文件、600,281,253 字节、HEAD/staged tree/raw commit 前后保持，13 个所属进程终态检查均 ECHILD 且无活动后代被杀。原 APT 系统安装块没有执行，使用已核既有环境，未称完整 GitHub Actions host/job 重放。Source8 的失败也没有被本次流程替代。

#### 本轮 native05 修补与随后暴露的来源门禁

同一个原函数、原 20 秒限制、空 PATH 和两个隔离 companion 的独立重演显示：第一处是新隔离目录使用默认 `mkdir()`，在 umask 022 下成为 0755。既有原生入口要求私有目录 0500/0700，因此在子程序启动前按原规则退出 4。补丁仅给这个 fixture 明确 `mode=0o700`。第二处是 CI 的 `core-edit/hia*` 通配符没有包含嵌套的 `core-edit/supplied-proof/hia-safe-core-prove`；原 Core builder 已验证并附加这份 prover，完整发行构建器也已有独立导出逻辑。补丁将同次构建的这一个文件加入原安装列表，没有扩大 Core builder 的产品列表。

两项修复在独立 fixture 上执行原完整函数后，三个构建正例全部 exit0，原损坏 prover 负例仍 exit4，未发布未证明产物；函数返回的数字 4 是检查计数，不能与子进程 exit4 混淆。独立新增的 0755 对照仍在执行 companion 前被拒绝，没有 fork/clone/第二个 exec，也没有目标产物。原模块 110 条 Assert AST 全部保留。见 [两项最小业务补丁](native05-fix/business-fix.patch)、[原函数完整重演](native05-fix/COMPONENT-RESULT.json)、[原函数内部结果](native05-fix/COMPONENT-CASE.json)、[0755 原对照](native05-fix/PRIVATE-DIRECTORY-RESULT.json)、[完整调用轨迹](native05-fix/PRIVATE-DIRECTORY.strace)与[独立审查](native05-fix/INDEPENDENT-REVIEW.json)。这些组件结果没有替代完整 native18。

首个四文件私有检查点 `22e4774671cbf66cf92a9e1abe615e99b08c5a0e` 另由原生成器将来源历史关系从 71 条更新为 72 条，并只更新 reader 的完整 fixture pin。root 依据原完整 9,324 文件清单独立重建 F2 与新 tree、核 raw commit 和唯一 parent、逆向恢复四份原文件；70 条未涉及的历史记录逐项相同，workflow 的 D 前身完整不变，新 publication 条目的前身就是原 F2。它没有发布到候选分支：随后原四个完整模块的 54 个唯一方法有 53 个通过、1 个 ERROR、零跳过。

唯一错误来自 `test_hia_core_source_domains` 直接入口向固定校验器交付当前 journal preparation 文件时，漏用了原生产验收 CLI 已有的 `bootstrap_matrix_source_predecessors` 数据前置。该文件、固定校验器和矩阵读取依据在 F2 与四文件检查点中没有变化；这个归因是逐字节和调用链核对，没有声称另行重跑了 F2 的相同门禁。后继 S4 接上原前置，保留当前物理来源捕获、全部旧断言和终态检查，并新增 late drift 拒绝对照；固定校验器及其旧 pin 没有改变。原四文件检查点 53 成功/1 ERROR 的完整结果和原日志仍保留，未被后继通过覆盖。见 [原 54 方法失败结果](source-S4/OLD54-RESULT.json)、[完整失败日志](source-S4/OLD54.stderr)、[四文件精确差分](native05-fix/candidate22e.diff)、[root 整树审查](native05-fix/ROOT-CANDIDATE22e-REVIEW.json)、[独立来源关系审查](native05-fix/INDEPENDENT-CANDIDATE22e-REVIEW.json)和[缺失前置的静态定位](native05-fix/CORE-DOMAIN-STATIC-ADAPTATION-v1.json)。

#### 最新 S4：五文件修复已发布，原四模块 55 项通过

最新来源 S4 的原始 commit 为 `17cd3de53a8da933cbe3425a3e5e11c2469c747e`，tree 为 `af2d4aac2771c2867d3b4ab1657e191ef795f538`，唯一直接父为 F2。完整来源 9,324 文件、600,290,683 B，仅五个路径发生变化：native workflow、publication runtime 测试、Core 来源域测试、历史来源关系 fixture 和该 fixture 的 reader。前述两项业务修复保持逐字一致；历史关系从 71 条增至 73 条，旧 70 条未涉及关系与 workflow 的 D 前身保持相同，两个新增前身都是对应的完整 F2 文件。root 独立重建前后完整 Git tree、全部 2,755,863 B 输入清单和 raw commit，再逐一逆向核对五份完整 F2 文件；新增 Core 对照不改变原五个方法 ID 和 21 条断言，publication 模块原 110 条 Assert AST 全部保留。见 [五文件精确差分](source-S4/candidate.diff)、[root 整树与来源审查](source-S4/ROOT-REVIEW.json)及[另一独立审查](source-S4/INDEPENDENT-SOURCE-REVIEW.json)。

同一原始 S4 身份执行原四个完整模块：55 个唯一方法全部成功、零跳过，包含全部原 54 个 ID 和一个新增的 late callback drift 拒绝对照。unittest 报告 104.020 秒，包含完整来源与终态检查的组件观察为 178.649767 秒，小于本次明确声明的组件 300 秒上限；这不是整个 merged workflow 的原 900 秒验收。三份进程所属检查均 ECHILD，没有通过终止活动后代来制造成功，完整输入前后相同。见 [完整原结果](source-S4/CONTROLS55-RESULT.json)、[完整 55 项日志](source-S4/CONTROLS55.stderr)、[全部方法域](source-S4/METHOD-DOMAIN.json)、[root 逐 ID 核验](source-S4/ROOT-55-REVIEW.json)和[独立读核](source-S4/INDEPENDENT-55-REVIEW.json)。

该同一原始 commit 已经普通 Git 发布到候选分支 `codex/hia-native-safety-convergence-20261208-96e358`，以原 F2 作为 expected lease；root 通过 GitHub API 独立回读当前 ref、完整 tree 身份和真实唯一父。见 [公开 ref](source-S4/PUBLIC-REF.json)、[公开 commit](source-S4/PUBLIC-COMMIT.json)、[原 commit 字节](source-S4/COMMIT.raw)和[原 push 日志](source-S4/push.stdout)。S4 是源码提交，尚不是新的派生发行；仍需原 15 块、原 1,200 秒总预算、七根 preseed、完整 13 交付成员以及实际生成的唯一子提交 F4。最新候选的 native18、Source12、默认发行和 Runtime 组合也不能用 F2 结果代替。 原 15 块现已以实际 S4 身份启动，job 为 `1a25763eca3-e37d-1e1c2`，当前只记运行中，不记通过。原 24,110 B owner 与 15 个脚本均与上一成功 S3 原协议逐字相同，完整 S4 私有副本和两份来源图已在准备阶段核对；启动使用真实回执绑定，未填写虚构 Actions run。见 [实际来源准备结果](source-S4/NATIVE-MATERIALIZATION-RESULT.json)、[原预算及输入检查](source-S4/NATIVE-PREFLIGHT.json)、[root 独立检查](source-S4/NATIVE-ROOT-PREFLIGHT.json)、[真实启动回执](source-S4/NATIVE-LAUNCH-RECEIPT.json)和[运行状态快照](source-S4/NATIVE-RUNNING-STATUS.json)。

#### F2 默认发行终态与后续完整交付

F2 默认 workflow 已在独立 AI395 副本取得完整 **PASS**：实际 5,063.933212 秒，小于原 21,600 秒。省略选项先自行完成同次 fresh cold；显式 false 按原 `--reuse-cold-for-false` 协议重新准入这一份 cold，并另行完成第二个原生构建。两份最终 distribution 均完整完成安装后重建与比较；每份包括 369 个原生 payload 成员、373 个 wheel 归档成员和 376 个安装后成员，这三个分母不同。两个模式各 7 对 CLI 比较、14 次实际调用，共 14 对/28 次；bad-command 都按预期返回 2，其余成功。两份完整 wheel 各 316,129,396 B，SHA-256 均为 `2bc4075f9803c7f3fe9d207ebb4acb5c54fa7348285a324a1503a1b0c14e38fd`。见 [原完整终态](source-F2-default/FINAL-OUTER-RESULT.json)、[权威任务终态](source-F2-default/PROCESS_STATUS.json)、[公开结果摘要](source-F2-default/F2-default-native-public-v1.json)及[完整说明](source-F2-default/F2-default-native-public-v1.zh-CN.md)。

两名审查者完整读核 135 份原件共 17,949,395 B，归档另含一份 manifest，共 136 个普通成员；包括原四脚本、两份完整来源图、raw commit/index/staged、两份 distribution、安装结果、wheel producer、28 次完整 stdout/stderr/exec trace 以及所有 owner。完整 9,324 路径、逻辑 Git tree、原 commit 和唯一父均重新核算；来源前后逐字一致，六个 owner 均 ECHILD、无活动后代被杀。原 index stat cache 的字节变化按原协议如实记录，没有归一化后冒充相同；原 trace 中有 28 次 execve 和 16 次 execveat，后者由原协议允许的 FD 执行产生，未伪记为零。完整 wheel 本体留在执行机，独立读核没有另行下载这两个 316 MB 文件；全字节比较来自原执行协议及完整 producer 结果。见 [135 份原件完整包](source-F2-default/complete-original-evidence.tar.xz)、[root 完整审查](source-F2-default/ROOT-COMPLETE-REVIEW.json)、[独立审查](source-F2-default/INDEPENDENT-REVIEW-v2.json)和[本地审查字段更正记录](source-F2-default/LOCAL-REVIEW-SCHEMA-CORRECTION.json)。早期运行中快照仍作为历史文件保存，不再代表当前状态。该结果使用原 PEP517 backend hook 与实际 pip 安装，不扩大成额外 pip-wheel 前端隔离或 S4/F4/整个 worker 的资格。

Runtime 原完整 release 已在已发布同一 C、新 target 和短私有 TMP 上取得终态：**FAILED，2,988.181290 秒，小于原 5,400 秒**。原三个产品脚本逐字执行并全部成功；nextest 完整日志有 2,813 个唯一执行 ID、全部 PASS、另 50 skipped。root 取得旧 512 的完整原日志后独立比较全部 ID：原 2,732 个执行 ID 全部包含于本次 2,813 个 PASS 中，缺失 0、新增 81；这不改写旧 512 的四个失败，也不将旧 48 个或当前 50 个跳过项算成已执行。锁定 release 构建和原打包均 exit0。失败发生在额外 `verify_archive` 读取 Cargo 的生成二进制时：普通输入 reader 的 nlink=1 规则误用于 Cargo 的 nlink=2 输出。原 52 份文件（含两个完整 30,976 文件来源图和所有日志）加 manifest 共 53 个归档成员全部独立读核；前后来源图逐字相同，完整 tree 与双亲 raw commit 重新核算，24 份 owner 全部 ECHILD，无活动后代被杀后冒充成功。见 [原终态结果](runtime-C-release/RESULT.json)、[真实任务终态](runtime-C-release/STATUS.json)、[原件完整归档](runtime-C-release/complete-original-evidence.tar.xz)、[root 终态审查](runtime-C-release/ROOT-TERMINAL-REVIEW.json)、[完整新旧 ID 比较](runtime-C-release/ROOT-FULL-TEST-ID-COMPARISON.json)、[旧 512 完整日志原包](runtime-C-release/old512-complete-original-log.tar.xz)、[原脚本和预算](runtime-C-release/PROTOCOL_PLAN.json)与[同一输入 baseline](runtime-C-release/BASELINE.json)。整流程失败保留，不能仅根据三个产品块通过标成 release PASS。

只读检查确认两个 Cargo 生成文件各有两个硬链接，全部位于本次 target/release 与 target/release/deps，包内复制件各为单链接且全字节与 manifest 相同。修补为两个生成路径单独核验完整、稳定的链接组；源码、配置、包内成员和归档仍使用原单链接 reader。六个针对性文件控制全部通过、零跳过，涵盖合法两链接/单链接、外部链接、FIFO、符号链接、目录重定向、大小/期限及读中新增链接；原 reader 全文与其余原主流程 AST 不变。见 [只读原产物观察](runtime-C-release/CARGO-OBSERVATION.json)、[具体补丁](runtime-C-release/CARGO_OUTPUT_READER.diff)、[六项原结果](runtime-C-release/CARGO-READER-CONTROLS.json)和[root 补丁审查](runtime-C-release/CARGO-READER-ROOT-REVIEW.json)。这些控制不补写旧 release 资格，也没有重跑旧 C 产品。

完整 native/Rust/workspace 的下一阶段还要求匹配这次 HIA 来源与发行、原六文件 workspace manifest、真实 SSH 端点和全部原控制。源码中的 native child 上限 43,200+8,100=51,300 秒及后续 Rust child 3,600 秒，与 GitHub Actions 原 19,800 秒执行步/21,600 秒 job 是不同边界；没有发现已写明的 durable operator 全局总预算时，不能把两个 child 上限的算术和冒称“原总预算”。这些流程尚未授予当前最终组合资格。长流程的新观察器已单独完成四项进程回收/错误保留控制：正常成功、超时后 exit0 仍失败、忽略 TERM 的脱离进程组后代被回收且仍失败、FIFO 拒绝时保留原错误。它们是观察器控制，不是 HIA/Rust/SSH 产品控制。最终输入基线仍等待新 HIA 候选和与之对应的 Runtime、发行产物。见 [四项控制原结果](runtime-long-observer/OWNER-CONTROLS.json)及[独立审查](runtime-long-observer/INDEPENDENT-CONTROLS-REVIEW.json)。

GitHub push 返回的官方 banner 还报告默认分支 153 个依赖告警：5 critical、36 high、47 moderate、65 low。该汇总不是当前 C 生产依赖的逐项归因，也不是已完成漏洞核实；需要按实际运行依赖、可达路径与历史 fixture 分流核查。原 133 项历史协议通过不等于整仓无漏洞。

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

在这次 S 发布后的当时计划中，原生派生将以远端 S 的实际身份开始；实际失败及后续 S2/F 的不同身份见下文。原七个引导根已从工作流固定的 carrier 及唯一父提交逐 blob 和完整 SHA-256 核对；不能把八个 bootstrap 交付可执行文件当成八个独立信任根。已找到并实际核实 Python 3.12.14，将在独立环境中使用原固定依赖、原完整 profile 与原门槛。只有 F 发布并物化确切身份后，才执行最终 fresh cold、formal 和默认安装/runtime campaign。

性能／ABI 的补充审阅被平台自动安全审核以“可能涉及网络安全风险”中止，该子任务没有重试或改写以绕过限制。已完成并持久化的 D 性能实验及其原范围保持；源码、派生和最终门禁工作继续执行。

### S 的原生派生前置失败与 S2 修复

已发布 S 的原 native source-derivation 流程真实运行后整体失败。完整计划里的 15 个脚本块与 S 的原工作流逐字一致；原 1,200 秒总预算及各内层原预算保留，源文件前后未变。direct_edges 的原集合是 295 个方法：291 个实际方法得到 ok，但 CallerQualifierProjectionTests 的 setUpClass 出错，使另 4 个方法未启动。后续 endian、constructor、bootstrap export、frontend 双重构建和 delivery 均未执行，该组整体失败，原生派生尚未执行至构造阶段。

实际参数是 `project_qualifier_caller=True`。历史数据 stage 首先缺失 `tools/hia_additive_caller_gate_history.py`，完整依赖核对又发现相关固定 fixture 和 qualifier 文件也需一起提供。报告中 preparation_products 命令虽然退出 0，其正文明确是 not_started、完整快照为 false、文件清单为空；它保存的是诊断，不是 prepare 成功。原失败、291 个 ID、4 个未启动方法、全部阶段与原日志绑定见 [S 原派生失败说明](native-S-derivation-failure-public-v1.md) 和 [完整证据](native-S-derivation-failure-public-v1.json)。

S2 在独立工作副本修复这层来源适配，已发布 S 保持原样。修复同时区分“内部 stage 为解释历史数据所需的依赖”与“调用者显式声明的请求域”：不能自动补齐调用者漏掉的名字，也不能因此开启未请求的可选来源组。原方法正文和固定 authority 保留；旧比较 fixture 明确使用认证的历史数据视图，当前物理输入另行捕获和封口。各工作候选的局部通过只属于各自的字节范围，原生构造、最终 F、安装发行和实际 MCP 消费仍各自需要新门禁。

### S2 完整来源修复、原生派生与 F 发布

S2 修复了原八种 projection flag 的完整内部依赖，同时保持调用者显式请求的名称集合：缺少必需请求不能被悄悄补成另一个域。旧 Store、proof、Source9 的方法和固定 authority 保持，历史比较使用认证数据，当前物理来源另行捕获。独立审查还实际发现 Bootstrap matrix 与 Artifact 组合被静默忽略；现对 matrix+Artifact 及 matrix+Source9 在任何捕获和物化前拒绝，增加一项覆盖两个组合的控制。Source9 原不完整输入本来会在稍后失败，未把它误报成原先成功。完整源码扫描与独立审查见 [来源依赖核对](source-projection-closure-S-v1.md)、[最终组合审查](S2-projection-combination-final-review-v1.json)。

发布前同一完整 tree `0afa7e5c…`、9,323 文件/600,118,422 B 上，完整新增来源 CI 为 173/173，六组 33/51/27/32/11/19，外层 249.462 秒；原 native 来源集合 295/295，unittest 189.348 秒、外层 191.708 秒。两组重叠 18 个原方法，合并是 **450 个唯一方法**，不能相加成 468。实际执行 HEAD 仍为旧 S，测试属于这个冻结工作树；随后创建的 S2 提交并非这些测试当时的执行 HEAD。前后的完整字节、模式与索引均相同。见 [S2 来源实测](S2-source-controls-public-v1.json)。

root 从原父树及七个完整变更文件独立重建 tree，核对全部 9,323 项后发布 S2 `ad8605dd…`，唯一父为原 S。派生任务再从真正的远端 S2 clean checkout 开始，实际使用 Python 3.12.14。原工作流前 14 个 run 块逐字执行；第 15 块保留原 13 个交付文件、6 份报告与全部断言，只把 GitHub run 元数据改成实际 operator 任务凭据，采用单独 schema。未执行原 GitHub delivery block，没有伪造 GitHub run id/attempt。

这次全部阶段成功，总计 **564.453599 秒，小于原 1,200 秒**。原 295 方法、endian 门禁、完整 prepare、作者工具、原 180+3 构造门禁、bootstrap export 和两次独立 frontend 构建均实际执行。完整 native authority 为 1,911 来源、60 phases、479,890 qualification nodes；仍是七个原始信任根、八个 bootstrap 可执行文件，无新增信任根。原生派生 observer v2 在超时边界上有两个已知缺点：`max(1, remaining)` 理论上可能多给不足一秒，且等待 shell leader 本身不能证明逃逸子进程结束。活动任务未中途改写；本轮额外独立核实实际总时间低于 1,200、没有阶段超时、完整源封口，以及原 systemd unit/原 cgroup 已实际静止消失，才接受这次已经完成的派生。不据此认证该旧 wrapper 的假设超时清理能力。见 [派生完整事实与边界](native-S2-derivation-public-v1.json)、[原 observer](native-S2-derivation-observer-result.json) 和 [独立终态判定](native-S2-derivation-terminal-admission.json)。

13 项交付全部重新构建，11 项与父提交字节相同，只有 bootstrap/frontend 两个 manifest 改变，总体增加 122 B。原物理交付模式为 0400/0500，Git 中对应 100644/100755，标准 checkout 为 0644/0755；没有把权限差异当内容损坏，也没有因字节相同跳过重建。root 再次核对所有 13 个 Git blob 的完整 SHA-256、字节数与模式，独立重建全树，发布 F `e7b6c509…`，唯一父必须为 S2，tree `df551708…`，9,323 文件/600,118,544 B。目录仍为 233,995 B，SHA-256 `faa057a2318d88a0b4cd296f3eaf315c3a1dbbfd98909dc63c8bfa78a8398e74`。见 [S2 发布](source-S2-publication.json)、[F 发布](source-F-publication.json) 和 [F 完整交付清单](source-F-bundle-manifest.json)。

### F 上的真实 393、formal 和 current-caller 结果

原 393 workflow 指定的 **Python 3.14.10** 已从固定官方源包在独立目录真实构建，完整 source archive 为 24,240,392 B，SHA-256 `de414a57119abef52784d8993e341d53aed635fc2b05c2607d9f98a2c5b72032`。固定依赖分别为 setuptools 78.1.1、wheel 0.46.3、z3-solver 4.15.4.0、jsonschema 4.26.0；实际 Z3 unsat、schema validation 与 pip check 通过。源包下载重置、GCC 的 `/tmp` quota、后来 Z3 wheel 传输中断造成的独立环境 900 秒超时，以及 root 手工漏抄一个字节对造成的 62 字符 SHA 拒绝，均单独保留失败。完整解释器构建成功后使用官方 metadata 核验的现有只读 wheel 缓存，在新私有 venv 安装；没有放宽任何 HIA 测试预算。原 desktop 环境摘要中的 64 字符 Z3 SHA 是正确的，错误来自 root 的手工复制。见 [实际环境与原失败引用](python31410-environment-preparation-result.json)。

在 ROG 的 exact F 上，原四个 run 块完整执行，包含固定依赖命令、current-test custody、组合来源检查和 **47 selector/393 原方法、原 900 秒内层预算**。原 1,200 秒外层实测 107.795917 秒；全部源码、模式、HEAD 和索引前后相同，9,323 个文件 manifest 为 2,755,565 B，SHA-256 `dc842ccc5dda6797b504c3289f531d28e1390f6d52f57a7d342a5040333baf7d`。各步骤及终态都由 Linux subreaper 观测到 kernel ECHILD，未靠只等 leader 判断。完整内层 result.json 的13,020,344 B与全部83,436 B stderr已独立全读，确认393唯一方法/393 ok/零skip，46模块的物理与历史两套完整pins逐项一致。另两个前置来源块分别8项与41项；三份日志共442个唯一方法，393仍是原固定内层域。6个物理模块使用明确历史数据投影，未将历史字节当作当前实现资格。这是原历史来源控制域通过，`current_product_execution_qualified=false` 仍保持。见 [F 原393完整独立读核](original393-exact-F-public-v2.md)、[所有ID与两套来源pins](original393-exact-F-public-v2.json)、[工作流结果](F-original393-workflow-result.json) 和 [进程 owner 的真实负控](source-workflow-process-owner-review-v2.json)。 独立读核报告 v1 曾把工作流要求误写为 3.14；[原 workflow](original393-exact-F-workflow.yml) 的字面要求是 3.14.10，实际执行一直为 3.14.10。v2 仅纠正这两处说明，不重写运行数据、不声称发生重跑；[修正记录](original393-exact-F-python-version-correction-v1.json)与 v1 原件一并保留。

AI395 的另一个 exact F checkout 用实际 Python 3.14.4 执行原 formal 的完整有限验证域，满足该 workflow 的 Python 3.14 要求。原最后六个验证脚本块逐字不变；环境块保留固定 pip 命令，并通过原 installer 的 `--archive` 接口安装已验证的 Lean 4.19.0。现有 as/objcopy/strace/zstd/git 已预检，sudo apt 命令没有执行，不能称作原 GitHub 安装块已运行。总耗时 **218.889917 秒，小于原 900 秒**，完整来源 manifest 与 ROG 的 F393 完全相同且前后不变；权威终态 succeeded/exit0、输出完整且持久、无 timeout。

具体是七个 Lean 模型、114 个 inventory theorem 与原 axiom 检查；三个原 mutation owner；scalar identity 6 项及原八个 Python 模块 94 项，共 **100 个唯一 unittest 方法，零跳过**；另含实际 loaded owner。本次重新运行完整 fresh cold，再由本次产物构建独立 decoder 和 CNF，不借用 D 的旧 native helper。cold 的 60 phases 和原 180+3 秒门槛保留，原始完整报告 263,543 B/SHA-256 `5a897dbd89b5714b553d1d3a97f2a2da6bf6eff6b7172f378b90d180cde8994d`。五个 owner 的定理域互相重叠，不能将它们的 theorem 数简单相加。三项 loaded 案例实际调用共 391 次，证明中仍列明硬件、外来指针、并发/信号/故障/侧信道等未证明或假设边界，也不授予执行权限。Lean 的 809 计数是归档选择成员：777 olean、1 kernel、31 库成员；后者含19常规文件和12链接，不是809个常规文件。见 [完整 formal 独立读核](formal-exact-F-public-v1.md)、[全部100 ID与来源绑定](formal-exact-F-public-v1.json)、[F formal 实际结果](F-formal-workflow-result.json)、[6项原日志](F-formal-scalar-identity.stderr) 与 [94项原日志](F-formal-exact-machine-controls.stderr)。

**随后另一个完整 current-caller 门禁真实失败。** 同一个 F 和 Python 3.14.10 下，原 18 个 selector 对应 185 个唯一方法全部启动：150 ok，24 个方法直接 ERROR，2 个方法 FAIL，9 个方法含子测试错误。合计 35 个未成功方法；日志中的 63 ERROR 是含子测试的记录数，不是 63 个方法。原 unittest 耗时 126.590 秒，完整外层 130.199934 秒，低于原 600 秒；源码仍完全未变且终态 ECHILD。这不能被前两组通过替代。见 [F caller 失败说明](F-current-callers-failure-public-v1.json)、[完整原日志](F-current-callers-workflow-failure.stdout)、[逐组失败矩阵](F-current-callers-failure-matrix-v1.json)。

失败分成当前来源漏项、stage 固定依赖遗漏和旧 fixture 初始化域三类。独立后继候选已经修补其中当前观测部分：4517 条旧观测清单遗漏当前 admission 的 14 个文件，其中生成的 contract 必须被物理观测，却不能被纳入构建自己的 source identity。新实现显式区分 construction sources 与完整物理观察；独立 reader 只合并其自己认证的完整 caller 来源，不把外层已读的任意报告当作输入。6 个新增控制在旧实现为 1 方法通过、5 方法不通过（含子测试共 6 条 FAIL），修后 6/6；原 installed-resource 的 27 个 test_ 方法逐字保留，只补支持文件常量。这一阶段当时只是实际 Python 3.12.16 上的组件控制，未回填 F185；后继完整修复与v5门禁结果见下文。见 [组件证据](current-physical-inventory-component-repair-v1.json)。

后继私有 v4 `709035f21bea4d335053eecc7a8e82532542cf7a` / tree `b3b78ad863dd6ef856acc168cba13bc7b2178576` 已在另一台机器完整物化9,324文件/600,260,794 B。保留原185方法并新增13项后，实际 Python 3.14.10 的完整198项门禁得到 **194 ok、4 ERROR、0 skip**，不是通过。原600秒预算下外层161.120292秒，全部源码、模式、HEAD、索引前后相同，步骤及终态均ECHILD。四项共同失败于新增完整 installed-resource 来源直接进入旧 installed-proof inverse；当时进入精确层次关系修复并保留旧断言；后续v5已完成该修复。6个新物理清单控制在这次全门禁中通过，不能据此替代另外四项失败。见 [私有v4完整失败说明](private-S3-v4-current198-failure-public-v1.json)、[完整198日志](private-S3-v4-current198-failure.stdout)和[实际结果](private-S3-v4-current198-failure-result.json)。

### S3 的完整来源修复、四条实际门禁与公开提交

私有 v5 `badafcbf5ded627093270d3db6a674e76df8c973` 的 tree 为 `9066107abda9c24d7692c366d7be6c3a5fbab9c6`，唯一父 F，完整 9,324 文件/600,281,197 B。相比 F 共 15 个路径变更。installed-proof 现在逐层核验 current→D 中间视图→原固定历史关系，完整保留 caller、fixture 和 engine 三个成员的来源；当前物理来源始终由外层独立捕获，不能用历史字节替代。终态先完成最后回调，再封口所有源字节、inode/mode 和封存 owner，阻止晚回调重写先前文件或重绑已保存清单。五个原方法保持全文；五个新增方法覆盖实际 current 域、混合来源、晚回调、inode/mode 和 owner 变化。见 [独立静态审查](private-S3-v5-installed-proof-static-review.json)。

| 实际门禁 | 解释器与原边界 | 完整结果 |
| --- | --- | --- |
| current-caller | Python 3.14.10，原 600 秒；原 185 ⊂ v4 198 ⊂ v5 203 | 203 个唯一方法全部 ok，0 skip；外层 163.909803 秒 |
| 原 393 workflow | Python 3.14.10，原 4 个 run 块、47 selector、900 秒内层、1,200 秒外层 | 393/393；外层 131.187775 秒，内层 69.749538 秒；另两个原前置块 8+41，通过但不改写 393 分母 |
| 原 merged-source workflow | Python 3.14.4，满足原 3.14，8 个 run 块、原 900 秒 | 六组 35/51/27/37/11/19，共 180 个唯一方法；271.694696 秒，全部 ok、0 skip |
| 原 native source-control block | Python 3.12.14、原 jsonschema 4.26.0；单独组件 observer 1,200 秒 | 原 295 个方法及顺序完全保留；215.068 秒 unittest、221.017705 秒外层；不是完整 15 块原生派生通过 |

上述每轮完整源前后均为同一 2,755,863 B manifest，SHA-256 `03151095ad3a5c59a5ee098a9164f1113b33f3bedc7c752ffb36bc2efaff8faa`；HEAD、索引、全部字节与模式保持。每阶段和终态均确认 ECHILD，没有活动后代被杀后仍记为成功。完整原 393 内层 13,026,671 B JSON 与 83,436 B stderr 已严格解析，47 selectors、46 current 和 46 historical 模块 pins 保持原 F 的固定域；其完整压缩原件见 [393 全量原始证据](private-S3-v5-original393-full-evidence.tar.xz)。当前 203、原 393 和另行 12/36 组件的独立读核见 [来源门禁汇总](private-S3-v5-source-controls-public-v1.json)，原 295 见 [完整结果](private-S3-v5-original295-component-result.json) 和 [完整日志](private-S3-v5-original295-complete.log)。各域可能重复，未把它们直接相加当作独立产品覆盖。

merged-source 的原 173 个实际方法全部包含在 180 中，新增 merge-history 2 项和 retained-solver-data 5 项，原七个 generator/test 脚本的 SHA 逐项保持。180 与 295 重叠 18 个 ID，475 次方法执行合计 **457 个不同方法**。完整六组日志、权威作业终态及来源读核见 [180 完整说明](private-v5-original-merged-source-public-v1.md) 与 [字段证据](private-v5-original-merged-source-public-v1.json)，去重见 [457 方法域](V5-CONTROL-DOMAIN-UNION.json)。这项包含性核对针对实际 ID 和指定原脚本，未扩大成所有旧测试源码均逐字不变。

AI395 准备 D 历史数据缓存的第一次尝试在原 `before == after` 断言失败。独立私有索引探测后来复现 `git diff` 刷新 stat-cache，但不能补回首次未保留的 before-index 字节，因而不声称已唯一证明首次失败原因。禁用 autoRefresh 的另一个探测改变了路径枚举结果，没有采用。使用原 helper、原断言的独立重放完整成功，原失败及一次 SSH 255 状态观察失败均保留。这些准备和读取不是机器码执行资格。

root 独立核对 15 个完整文件的字节、模式、SHA-256 与 Git blob，从 F 全树重建得到完全相同的 tree `9066107…`。GitHub API 创建该 tree 后再次一致，创建 S3 `e8be82adc…` 并回读唯一父 F、tree 和 remote ref；分支更新使用 expected F 的 lease，没有修改 main。见 [S3 完整发布与 15 路径清单](source-S3-publication.json) 和 [独立 tree 身份](private-S3-v5-independent-tree.json)。私有 bada 与 published e8be 是同树的不同提交，以上测试没有改标为后来发布提交上的实际运行。

实际发布 S3 已在新的独立副本完整物化，真实 Git HEAD=e8be、tree9066、唯一父F、全部9,324文件/600,281,197B逐Git blob/SHA/模式核验，索引与工作树clean。独立重读实际889B commit原文得到相同Git SHA；物化manifest为2,755,863B、SHA256 `8f9f74249392d0f0ec739fdf923a2f8883f696f11eba92171b30bb64ce57a82b`，其head不同于私有bada，因此不会要求两个不同身份manifest的文件哈希相同。初始两次fetch因局部历史/浅边界连接检查失败；随后两个自制准备尝试又暴露旧边界对象存在假设及共享clone缓存传递假设错误。四次均为辅助准备失败，未运行native门禁。成功物化使用先前失败fetch实际已收到并核过的真实S3对象、五个只读对象库和完整物理源；没有新fetch，不宣称先前fetch成功，原冻结bada未改。见 [实际S3物化结果](source-S3-actual-materialization-result.json) 与 [实际commit原文](source-S3-actual-commit.raw)。

实际 S3 原生派生使用新 observer v4b。它保留原前 14 个脚本，第 15 块只改实际 operator 元数据，原 13 个交付文件、6 份报告和断言保持；构造器仍为 180+3 秒及原 360 秒外层。相比历史 v2/v3，新增 subreaper/完整后代回收确认、FD 来源捕获，并把首次和最终来源封口纳入同一个 1,200 秒绝对预算。任何仍活跃的后代被清理、阶段或最终封口超时都不能取得通过。以下为该协议随后取得的实际运行与 F2 结果。

### 实际 S3 全部原生派生与 F2 发布

S3 的第一次原生启动返回 `launch_unknown`，随后找不到作业目录。精确 retirement fence 只阻止同一未知作业今后启动，不能重写历史为“从未运行”，也没有授予当前静默的证明；原请求未盲目重放。第二次实际作业以 failed/exit1 结束，15.715753 秒，在第 00 块 fetch 旧 main 的固定 blob 时失败，后 14 块未执行。新私有 Git 元数据缺少其借用 partial-clone 对象库已有的 promisor 声明；诊断核对 S3 当前可达 9,563 个对象均存在，然后仅为该新私有副本恢复相应 promisor/filter 配置，完整源码、HEAD、staged 都保持。第三次原流程的 fetch 实际成功，不能用预检代替它。见 [未知启动](source-S3-native-v1-launch-unknown.json)、[精确 fence 的原工具记录](source-S3-native-v1-retirement-result.json)、[第二次原失败](source-S3-native-v2-failed-result.json)及[原 stderr](source-S3-native-v2-failed.stderr)。

第三次实际 job `1a256722078-e37d-1d0d6` 全部 15 块成功，**650.131336869 秒 < 原 1,200 秒**。第 04 块同时包含原 295 方法和后续 endian 命令，整个块 365.48 秒不能误当作 295 的 unittest 时间或 pipe 泄漏证据。构造仍是原 180+3 秒、外层 360 秒；七个 trust roots、八个 bootstrap 成员、两次独立 frontend rebuild 及全字节比较都保留。六份完整报告合计 1,660,838 B 已逐份回读并严格解析，实际 construction authority 为 **1,911 项输入**，7 个 stage、61 个 preseed 调用；这不等于整仓 9,324 个文件都属于 construction 域。每阶段及最终 owner 均 ECHILD、没有活动后代被杀后记为成功，完整源码前后相同。见 [完整实际结果](source-S3-native-v3-result.json)、[交付清单](source-S3-native-v3-delivery-manifest.json)、[六份原报告包](source-S3-native-six-reports.tar.xz)和[独立核验](source-S3-native-six-reports-independent-review.json)。

F2 的 13 个交付成员全字节、Git blob、SHA-256 与执行位均逐项核过；其中 11 个与 S3 完全相同，只有 bootstrap/frontend 两份来源 manifest 改变，整仓总字节增加 56。root 从完整 S3 tree 和这两个实际 blob 独立重建出 `094e7bd9…`，API tree 一致；发布 F2 后回读 raw commit、唯一父 S3 及分支 ref。一次提交树辅助准备启动不明已精确 fenced，历史未知仍保留，随后新隔离准备成功；没有重跑已成功的原生派生来掩盖辅助作业状态。分支通过 expected-S3 lease 更新，main 没有改变。见 [F2 发布](source-F2-publication.json)、[原 commit](source-F2-commit.raw)和[实际完整物化](source-F2-materialization-result.json)。

### 实际 F2 的当前调用方、原 393 和 formal

F2 在 AI395 和 ROG 分别完整物化，两个机器上的来源 manifest 均为 2,755,863 B / SHA-256 `0a335f1035f71f034ce0950e5892dd66678f3c5da75919a05c45245eb1e87d24`。root 独立从其全部 path/mode/blob 重建完整 Git tree，并由 814 B raw commit 复算 F2 与唯一 parent；同树私有候选和旧 F 的运行记录没有被改名成 F2。

| 实际 F2 门禁 | 原域与预算 | 完整结果 |
| --- | --- | --- |
| 当前 caller | Python 3.14.10，原 600 秒、原 2 块 | 203 个唯一方法全部 ok，0 skip；ID/顺序与私有 v5 相同，139.914552 秒 |
| 原 393 workflow | Python 3.14.10，原 4 块、47 selector、900 秒内层、1,200 秒外层 | 393/393；内层 67.937353 秒，外层 131.962183 秒；46 current 和 46 historical 模块映射保持 |
| 原 merged-source | Python 3.14.10，满足原 3.14，原 8 块、900 秒 | 180 个唯一方法全部 ok，原 173 全含；344.496884 秒 |
| 原 formal | Python 3.14.4，满足原 3.14，原 900 秒 | 209.155582 秒；7 模型、114 定理、100 唯一方法、5 owner、本次 fresh cold 和两项 native helper 全部通过 |

原 393 的 8+41 前置方法也通过，三份日志共 442 个唯一方法；原 393 分母保持不变。完整 13,026,681 B 内层报告和 83,436 B stderr 已独立全读，18 个原件完整归档。三条门禁的全部源字节/模式/HEAD/staged 前后相同，每阶段及两次最终 owner 均 ECHILD、没有活动清理冒充成功。各门禁之间有重复，不能将 203+393+100 宣称为全部独立产品覆盖。见 [203 实际结果](source-F2-current203-result.json)、[203 完整日志](source-F2-current203-complete.log)、[393 全量原包](source-F2-original393-full-evidence.tar.xz)和[393 根独立审查](source-F2-original393-root-review.json)。原 merged-source 流程随后也在实际 F2 完整通过：原八块、900 秒总预算、35/51/27/37/11/19 六组共 180 个唯一方法，344.496884 秒，零跳过。原 173 ID 全部包含，原 generator 与六个测试脚本 SHA 保持。与旧私有 v5 的 295 域比较仍有 18 个重合 ID，457 是这两个不同运行的 ID 并集，不能把旧 295 的执行资格转移给 F2。见 [180 实际结果](source-F2-merged180-result.json)、[完整 ID 与原域比较](source-F2-merged180-complete-readback.json)、[根独立读核](source-F2-merged180-root-review.json)。

formal 的前两次包装器尝试均为真实失败。第一次在任何原脚本开始前，把 shallow checkout 上 `git show ... %P` 的空 traversal 结果误当作 raw commit 没有父；修复改为完整 `cat-file commit`、复算 Git SHA、检查 tree 和精确唯一 parent，没有放弃父校验。第二次的七块原脚本均成功，但 wrapper 末端将外层 distribution 的原 360 秒与内层 cold 的原 180 秒混淆而拒绝。原 builder、原 F 报告和实际 F2 报告共同确认两层契约，修复只把一个 observer 断言 literal 从 180 改回 360。第三次完整运行才通过；原内层 180+3、总 900、脚本与断言范围未放宽。见 [第一次失败](source-F2-formal-first-failed-result.json)、[浅边界诊断](source-F2-formal-shallow-diagnostic.json)、[第二次失败](source-F2-formal-second-failed-result.json)、[预算字段原件](source-F2-formal-second-budget-readback.json)、[唯一断言修正](source-F2-formal-budget-fix.diff)和[最终完整结果](source-F2-formal-clean-result.json)。

最终 formal 的 fresh cold 覆盖 1,911 个实际源输入、60 个阶段、19 个 family 的 original/modified 两臂、14 个检查，完整源 pins 与 F2 相符。由本次 B3 构造的 decoder/CNF 绑定本次 cold。loaded 三案例共有 391 次有限原生调用；其返回/abort/字节义务与实际 ELF/加载映射绑定，仍保留调用者内存、栈、外部 abort、checker/decoder/solver/硬件等假设。原报告对顶层 solver 和底层 obligation 的身份分别记录，不能笼统推断全部端到端实现归属或健全性。root 完整核验 58 文件归档、22 个严格 JSON、全部 100 ID、114 个原定理名称及 5 owner；两个 helper 的归档 JSON 和全文件 pins 已交叉检查，未声称 root 本地读过未包含在此归档的全部 helper 二进制。见 [58 个完整原件](source-F2-formal-full-evidence.tar.xz)、[完整数据读核](source-F2-formal-complete-readback.json)、[根独立审查](source-F2-formal-root-review.json)。这次 `cold_only` 不授予默认 native distribution、whole worker 或绝对安全资格。 更详细的条件见 [F2 formal 完整中文说明](F2-formal-public-v2.md) 和 [全部原字段及测试 ID](F2-formal-public-v2.json)。说明 v1 对 Lean 的 809 计数用语过强，v2 已按实际 installer 的 `len(members)` 更正为选中成员条目，包含库链接；原 v1、精确 diff 与 [更正记录](LEAN-COUNT-CORRECTION.json)保留，没有重跑或改写原安装报告。

### Runtime 的 workspace 接线与真实主线合并

原 Rust 外层 campaign 未转交 `--workspace-inputs`，导致已经存在的 installed workspace 验收链不能从该入口执行。本轮补全 outer→native campaign→acceptance→compile_installed 的参数及完整 6 文件身份传递，起点和终态都核验原 workspace source manifest。原 outer18 与 workspace15 的整个文件字节保持，新增8项控制；旧实现原33项通过但新8项只有1项通过、1项失败、6项报错，修后41个唯一方法全部通过，实际远端 Python 3.12.14。保留4个实际编译场景、0/0/2/2退出码、原20秒/CPU/内存预算、11 tools/request key/rollback 要求。见 [workspace 修复实测](runtime-workspace-forwarding-controls-public-v1.json) 和 [独立审查](runtime-workspace-forwarding-independent-review-v1.md)。

完整 Runtime 512 候选为30,928文件/1,221,476,559 B；此前18,754是选定的 native 输入子域，并非整仓。Git 源码传输的两次中断也如实保留，后续独立缓存分片与完整 blob 校验完成物化，没有排除大文件。9.4 MB 以上的单个 blob 已通过常规 HTTP/1.1 下载，不能把曾在约8 MB断流误判成服务固定上限。原512 release前段现已真实失败：实际cargo/rustc1.95.0、nextest0.9.137及offline locked fetch完成后，原locked/all-targets/all-features/单线程/零重试/no-fail-fast命令执行2732项，**2728 PASS、4 FAIL，另48项按原选择规则skipped**。命令返回100，外层exit1；命令实测2987.195440秒，nextest报告2377.472秒，原release总预算5400秒。后续release build与packaging均未执行。两项SSH测试明确触发私有Unix socket路径长度限制，另两项涉及lost-ack观察与native入口；当时转入原四项与短私有临时目录的诊断，后续结果见下文，不能先假定都是环境问题。失败driver没有做终态来源复读，这一限制保留，不能称本次完整来源前后稳定。完整428475B原日志有固定SHA；四项完整trace及全部边界见 [512原门禁失败记录](runtime512-original-nextest-failure-public-v2.json)。这些结果不授予新合并提交构建资格。

与冻结main `69b34953…` 对比，512 分支领先1008个提交、落后27个，主线77个路径分为4个已移植相同、30个不同、43个缺失新增。adopt/rollback的epoch/generation和远端@path修复已在候选中，不能错误列为缺失。真实双父合并保留主线SSH request drain、有界inventory、异步diagnostics/PTY audit、ridge QR及512的原生入口与更强来源控制。九个实际冲突中的八个Rust冲突已形成冻结补丁并独立静态审查；第九个ledger保留373路径集合与非runtime字段，只用原generator重生current source pins。

新历史131域严格恢复到512数据视图：53个runtime文件与84个workdir authority重叠6个，合计131；其中只有5个完整Rust源文件有变化，12项完整tuple通过22个固定变换绑定。旧3 reader在current tuple下按原规则拒绝，新固定关系3/3接受；所有旧test_方法文字保留，仅2处历史fixture初始化调整。私有双父草案C0 `25e296ec…` 已完整物化30,974文件/1,222,328,496 B，尚未发布或产品验收。其首轮控制现已真实退出1且完整来源前后未变：workspace41、compatibility9、source-selection11及实际select/verify、REA29及check-mapping、cargo fmt各自通过；新131层6项与原preparer70存在失败，正在按完整原日志修复。这些分组存在各自范围，未相加冒称原123整门禁通过。当时最终 Hepta 身份因 F185 失败待修；后续实际 S3 原生派生和 F2 发布已完成，实际 F2 的来源与 formal 结果见前节，最终 Runtime tuple 及长 Rust/native/workspace campaign 仍待验。没有替换主线或激活生产，也不宣称136个通用handler已经替代。

### Runtime C1–C4：原失败、终态来源修复与 600 秒门禁

C1 `16be6ce…` 的新 11 和原 compatibility 9 通过，但完整 600 秒流程在原 preparer70 内失败和超时：65 个方法完成，另一个混合 profile 方法提前拒绝的错误协议与原断言不同，剩余未完成。没有 terminal `Ran 70/OK`，也不是坏 profile 被接受的证据。C1 同时在实际 cargo/rustc 1.95.0 上完成原 locked/all-targets 的 check 与 clippy，各自 all-features/no-default-features 四种模式全部通过，clippy 保留 `-D warnings`；这是该 C1 的静态构建检查，不能替代后来最终 C 的完整 Rust/native campaign。见 [C1 独立结果](runtime-C1-independent-control-review-v1.json) 及 [原不完整 70 日志](runtime-C1-original-preparer70-incomplete.log)。

C2 `40363890…` 修正原错误协议后，独立审查发现最后一次 `_public_control_predecessor` 回调发生在物理封口之后，可以更改此前读过的 bytes、inode、descriptor reader 或保存的 review。四个真实负控均失败为 `ValueError not raised`。这是临时数据 fixture 中实际复现的来源终态缺陷，未被描述成已完成机器码利用或全系统攻破。见 [C2 四项失败](runtime-C2-terminal-public-control-failure-public-v1.json) 和 [完整原日志](runtime-C2-terminal-public-control-failure.log)。

C3 `cd2167cc…` / tree `96c5056c…` 保留原 12 方法正文，加入同一组四项原失败控制。修复在入口封存 owner、reader 和常量，保存独立原始字节及深拷贝 review，先完成最后 callback，再用原 reader 对全部实际来源和私有视图重读封口。实际 Python 3.12.14 上，新 16/16、原 compatibility 9/9 和原 preparer 70/70 全部通过，四项旧失败均被拒绝。补丁和完整方法日志见 [C3 修复与完整门禁](runtime-C3-terminal-source-fix-and-gate-public-v1.json)、[源码补丁](runtime-C3-terminal-source-fix.patch)、[新16](runtime-C3-new16-complete.log)、[原70](runtime-C3-original70-complete.log)。

**C3 的完整 workflow 仍然失败。** 新16耗时 187.441966 秒，原9为2.892144秒，原70为261.518583秒；剩余148.131082秒不足完成随后 retained-writer 命令。总计600.352092秒（包含约0.333秒清理），2个活动后代被清理并确认ECHILD，后续writer controls/read/read controls/profile/custody12没有启动。不能把前三组通过相加后说原完整门禁通过，也不能把 writer 命令误称另一组 unittest。完整 source 前后保持不变，另行 workspace41/source11/REA29/fmt/旧S2-F只读选择检查的通过各有自己的范围。

600秒是 `.github/workflows/hia-runtime-compatibility-reference.yml` 的原 `complete-reference-controls` job预算，不是后来把不相关流程拼在一起发明的限制。原512已有compatibility9、preparer70和后六步，C3增加new16但没有删除原八步。另一个历史source-custody workflow虽有独立600秒，也不能用来宣称合并后的这个完整600秒流程通过。

为定位已有门禁耗时，一次固定原正例的 cProfile 诊断真实通过1/1（其余15项未运行），约47.50秒在 historical-native-graph，其中旧完整reader约41.32秒，完整bind_sources约32.08秒，新FD读取约3.28秒。这只用于定位原门禁，不能算机器码性能比较。首个诊断因 unittest 入口传递错误产生 `_FailedTest`，cProfile退出0也不算测试通过；失败保留。修复没有用mtime/size缓存跳过完整源字节读取，也没有绕过旧reader。

私有 C4 `4371867822580d8e845ae98cf628c92586314727` / tree `8d3d5b4f3149615ff67fcc777d1da33bb27f487b` 在C3基础上只改完整工作流并增加两份执行/控制脚本，完整30,976文件/1,222,398,886 B，双父仍为512和main。其新调度先运行10个owner/source控制，再与原9→70串行链并发执行新16，全部完成后才允许原后六步。原八步相对顺序、方法和600秒保持；并发两臂失败、超时、SIGINT、活动孤儿，以及FIFO/链接/inode/等长同mtime字节变化都有实际负控。真实3.12.14上10/10通过、零skip，4.813秒unittest，完整前后源码和ECHILD保留。见 [C4 固定准备与计时范围](runtime-C4-parallel-prefix-preparation-public-v1.json)、[原10日志](runtime-C4-prefix-new10-complete.log) 与 [执行结果](runtime-C4-prefix-new10-result.json)。

C4 的完整门禁已实际结束为 failed/exit1，输出完整持久，h监督器没有自身超时。105个前段方法均与固定原日志ID逐项匹配，前段外层283.314106秒，helper自身282.987630秒；原writer随后用尽剩余316.681377秒，连同清理用时317.016174秒，原formal phase合计600.336454秒。writer与其一个独立session reader被清理并确认ECHILD，后五个原步骤未启动。全30,976文件最终复读仍保持，之后两次外层cleanup均ECHILD且未杀活动后代；这不改变整段失败。见 [C4完整独立读核](runtime-C4-original600-failure-public-v1.json) 和 [原完整结果](runtime-C4-original600-failed-result.json)。新的修复工作定位现有writer→历史reader物化路径，没有通过增加预算或跳过完整源读取来宣布关闭。

原600秒从正式compatibility job的prefix开始，覆盖helper自身的首次/最终全来源捕获及后六步；helper内部600不能延长外层绝对deadline。外层额外审计的全仓初读、workspace41、最终全仓复读和其他独立检查不在该600秒phase内，不能把它们写成同一个600秒全包。C4当前仍使用历史S2/F tuple作只读关系检查，最终C必须另行更新实际S3/F2身份，再运行完整Rust/native/workspace门禁；不授予生产激活或全136 handler替换资格。

原512的四个失败另在短TMP目录完整重跑，4/4通过，但其余2776个测试没有执行。原路径77字符加固定后缀40为117，短路径23+40为63，原108字节socket界限保持。两条原trace直接证明路径界限触发，另外两条只在同一路径条件下通过，不能据此单独证明因果。新轮同时改成四项选择和更严格observer，所以不能写成“只改变TMP”。旧2732实际运行/4失败/48skip及未执行release build仍保留，四项诊断不继承为最终C完整通过。见 [诊断条件与计数更正](runtime512-short-tmp-conditions-public-v1.json) 和 [四项完整日志](runtime512-four-original-tests-diagnostic.log)。

### Runtime C4 原 writer、同版本解释器与独立存储尝试

现有 retained-writer 路径经过多层固定历史 reader。逐份完整源码检查确认其正常路径约有 32 次完整 selected-domain snapshot 和 4 次完整复制读取；每次 reader 仍重新读取真实 bytes、mode、inode 与身份，不可用上次相同参数的结果替代。selected 历史域约 2.63 万文件/1.06 GB，与当前整仓 30,976 文件/1.22 GB 是不同集合。后续原 CLI 还有自己的完整读取；删掉这些调用会改变原资格条件。

一次独立原 `upload.verify` cProfile 调用在其 180 秒诊断预算内成功，117.322335 秒包含 profiler 开销；四次 snapshot 的累计时间为 111.501 秒。不同调用层的 cumulative 时间不能相加，113,782 次相关 regular-file 处理也不等于唯一文件数。所选源码 26,344 文件与输出 26,339 文件共 52,683 个实际物理项前后保持。该诊断用于定位原 writer，不属于新增机器码性能研究，也不能外推完整门禁所需时间。见 [原诊断结果](runtime-C4-upload-verify-profile-result.json)、[完整 profile](runtime-C4-upload-verify-profile.txt)与[执行脚本](runtime-C4-upload-verify-profile-driver.py)。

为检验原有验证流程能否在同版本解释器上完成，独立构建了官方 Python 3.12.14 的标准 PGO/LTO 环境，源码归档、十个固定 wheel 和依赖均保持。原标准 `PROFILE_TASK=-m test --pgo --timeout=1200` 未改；`make -j6 profile-opt` 实际完成，ELF 为 31,334,400 B / SHA-256 `bb87d5b5dfd1dd0d1451435d5a0f81b8210c0a7c4ba3ed6e4b3af73b7a4684a7`。构建自己的 CPU/内存预算与随后 gate 的 200% CPU、4 GiB 分开。旧解释器没有修改。见 [完整准备记录](runtime-C4-optimized-environment-preparation.json)、[构建脚本](runtime-C4-optimized-environment-builder.py)和[实际解释器](runtime-C4-optimized-environment-actual.log)。

**PGO/LTO 环境下的完整原 600 秒门禁仍失败。** 全部 105 前段方法通过，用时 507.250392 秒；writer 只剩 92.188174 秒，超时后原进程组被杀并回收至 ECHILD，后五步未启动，28 个后续测试方法没有执行。正式 phase 为 600.211155 秒。完整源码前后保持，准备记录、实际解释器 ELF 及版本/prefix/sysconfig 前后也相同；没有宣称对所有 stdlib/site-packages 做了全文件快照。外层另行 workspace41/source11/REA29/fmt/旧 S2-F tuple 检查的成功不改变这一失败。见 [完整原结果](runtime-C4-PGO-original600-result.json)、[范围摘要](runtime-C4-PGO-original600-public.json)和[根独立读核](runtime-C4-PGO-original600-root-review.json)。

该轮结束前的有界只读资源观察发生在 formal 已失败、最终源码复读进行中。相同 PID/start_ticks/nonce 的两点间隔 3.0344 秒，CPU 使用增加 0.807335 秒且没有新增 quota throttle；该 unit 的 I/O `some avg10` 为 46.02→50.61%。这说明被观察窗口存在 I/O 等待，没有同条件的原 prefix 实时基线，不能归因 PGO，也不能把末段样本冒充整个 prefix 的观测。见 [原资源记录](runtime-C4-PGO-final-read-resource-observation.json)和[有界只读 observer](runtime-C4-PGO-final-read-resource-observer.py)。

现有 `/data` 位于不同设备，可由当前用户写入且有足够空间；已在新私有输出目录中完整再执行原 600 秒流程。源码仍在原位置，固定 reader、命令、原顺序、解释器、200% CPU、4 GiB 及全部字节读取保持，没有修改全局缓存或调度设置。第一份存储观察因无关 namespace 元数据权限而不完整，后续缩小到既有目录元数据；原不完整状态保留，公开记录只保留与本任务相关的存储事实。没有预先宣称另一块 SSD 更快。见 [存储条件](runtime-C4-independent-storage-public.json)和[最小输出路径改动](runtime-C4-independent-storage-driver.diff)。

这次独立 SSD 的完整作业实际以 failed/exit1 结束，监督器本身没有超时。105 个前段方法全部通过，helper 261.467002 秒、外层 prefix 261.771773 秒；writer 在剩余 338.060347 秒下仍超时，连同回收用时 338.383907 秒，正式 phase 合计 **600.326354 秒**。两个所属进程组被回收至 ECHILD，后五步与其 28 方法没有执行；两次外层终态检查没有杀活动后代，完整源码与限定解释器封印前后一致。实际 writer 运行窗口内另有两点只读资源样本：间隔 3.097902 秒、CPU 用量增加 4.003866 秒、没有新增 quota throttle，I/O some avg10 为 0.41→0.34%。该窗口与此前 formal 结束后的窗口不同，不能用它们宣称 SSD/PGO 的因果效果。见 [完整实际结果](runtime-C4-SSD/RESULT.json)、[全部范围摘要](runtime-C4-SSD/PUBLIC_SUMMARY.json)、[根独立核验](runtime-C4-SSD/ROOT-INDEPENDENT-REVIEW.json)及[原资源观察](runtime-C4-SSD/RESOURCE_OBSERVATION.json)。停止在同一条件下无依据重跑，下一步核查另一台现有机器的完整源、相同解释器依赖与原 600 秒执行条件；第 8 版当时没有宣称已启动或取得该次资格；后续最终 C 的实际结果见本版新增节。

第 8 版时，最终 Runtime 的两份 tuple 已准备为实际 S3/F2、tree、唯一 parent 与同一完整工具目录；第 9 版已按完整物理源重新建立最终 C，并以同一 SHA 发布和通过原 600 秒协议。浅克隆父对象风险的原具体调用链审查仍有效：common candidate、original roots 与 distribution admission 使用完整 raw commit parent 列表，原 11 个额外/错误 parent/tree 控制保持，CI 为所需对象 fetch depth 2。它们没有复用 formal wrapper 的 `%P` 错误。见 [当时的 tuple 补丁](runtime-final-F2-tuples.patch)和[具体调用链审查](runtime-final-parent-source-review.json)。完整原 Rust/release/native/workspace campaign 仍按最终组合单独验收。

### 执行器重建后的恢复与证据可用性

本轮执行器掉线并重建后，先前本地 `/` 与 `/tmp` 的任务目录已不存在。已发布的31份审计文件从原完整 Git tree `e66f19bff01aaee7e9755a7f45f093102ec0b012` 恢复，仍为370,220字节；没有重新生成并冒充原证据。当前源码的376文件增量包在掉线前已完整传出并核对 SHA-256 `7292439874133b82bfb4191fc42de117262faa1f78fb7933fe4f0c4fea86153d`。据此和逐 Git blob 核验的原 D 树恢复全部9,320个文件，未删输入；最后的报告接口修改与独立CI脚本也另行保存并核对了确切字节。

原本地大 manifest 未传出。恢复后生成的是新的独立 manifest，2,811,635字节、SHA-256 `5ac3a76b726e4f9ca9f6c44a65abc7149e9bc4529b791509bba54c94cd13d990`，不声称复现原 `8e29…` 文件。最初恢复脚本因私有 checkout 的0600/0700权限与预期0644/0755不一致，在写入产品文件前失败；核对完整 D 内容和执行位、规范化独立副本权限后才成功。原 D 工作目录未改。

部分未持久化的本地 OOM、来源适配失败与Python3.12失败 raw 目前无法重新读取，只保留已观察结果、哈希和对话记录；不能声称仍可下载，也不会重造文件当作原件。当前远端393、Python3.14完整重放及其源码、完整 raw 与结果仍可核验。旧的 HIA 小时续研任务已核实处于暂停状态；本轮未创建或恢复续研调度。

第二次本地执行器恢复后，第6版已发布的98份文件按固定Git tree `c0ee358f…` 全部取回，1,555,318字节，98个Git blob及97个索引SHA逐项一致。未把新生成的记录当原件。本版新增完整来源门禁、Runtime失败与修复、S3发布及原始日志，仍采用明确公开文件清单；临时私有调试文件没有被通配发布。

### 尚不能伪装成已关闭的研究和产品目标

全语言自举、完整通用 runtime 替换、所有平台/所有设备执行、完整 ISA/实现对应证明以及 NDU 的真实任务净收益，仍各自需要实现与实测。没有把 false 改成 true、删去负控、减少控制数量、提高原始时限、将 unknown 当成功或以定时续研替代执行。

下一阶段先让一个冻结的 Linux x86-64 组合完成从原始信任根到真实 agent 调用的完整可复现闭环；随后以同样协议扩展 AArch64/Android。语言扩展先解决现有编译器容量与模块边界，再逐项增加语义。安全扩展应从受限模型与实现对应入手；性能与 NDU 使用预先固定任务集、强基线和完整成本记账。每项关闭都应附真实输入、产物和原门禁，而不是一个总体“完成百分比”。

## 第10次更新（历史快照）：实际 S4/F4 与新 Runtime 的验证状态

本节记录新的实际执行，旧 F2/C 通过和失败继续保留在各自原条目中。完整候选资格尚未授予。

| 工作 | 当前状态 | 证据边界 |
| --- | --- | --- |
| S4 原始15阶段原生派生 | 完整通过，597.915608 / 1200秒 | 74份完整原件和6份完整嵌套报告已独立回读；17个owner均ECHILD且未杀活进程；399次执行、390个不同方法，重复9次单列 |
| F4 生成和公开 | 同一原始commit已公开 | 唯一父S4；13个实际交付成员中11个字节身份不变，只有两份来源manifest改变；不由此推定fresh cold或完整Worker通过 |
| Runtime S4/F4 successor | 同一原始commit已公开 | 唯一父旧C；只改变两份当前tuple声明，历史参照原字节保留；完整30,976个文件核验 |
| 新 Runtime 原600协议 | 原作业完整成功，限时阶段369.309640秒 | 来源、有限环境和16+2个外层owner封口通过；45件完整证据、20份原日志已根复核；原600秒域133项，域外控制81项，共214个不同方法，0skip；release/native/workspace另行执行 |
| F4 原native18 | **原作业失败，正在修复实际首错** | 18步中5通过、6失败、7按原条件未执行；首错为两个Store worker测试，后5错为缺失未执行生产者的报告；44份原步骤文件完整回读，13个owner封口通过 |
| F4 原source12 | 原作业运行中 | 12个原步骤、原21600秒总预算及6个1800秒分段上限保持；旧ROG超时不改判 |
| F4 formal | 原输入已部署，新启动等待native18修复范围 | 原7个脚本、900秒及同次fresh cold保持；没有把旧通过结果移植到F4 |
| F4 default | 独立原输入已准备，新启动等待native18修复范围 | 0400/0500文件、0700目录；原4脚本和21600秒保持；尚未执行产品流程 |
| 新 Runtime desktop release | 新纯源码参考已准备，原完整release已启动 | 新source v2于92.67秒完成；原3步骤/5400秒及修正后的专用Cargo产物读取器保持，旧失败和额外成员保留 |

S4完整派生可查看[公开说明](source-S4-complete/public-summary.zh-CN.md)、[完整原件档](source-S4-complete/complete-original-evidence.tar.xz)及[根复核](source-S4-complete/ROOT-COMPLETE-ORIGINALS-REVIEW.json)。新 Runtime 的公开身份、真实父提交和两文件差分见[根复核](runtime-S4-F4/ROOT-PUBLIC-CANDIDATE-REVIEW.json)。当前600秒协议的[完整结果](runtime-S4-F4-original600/RESULT.json)、[完整证据档](runtime-S4-F4-original600/complete-evidence.tar.xz)及[根复核](runtime-S4-F4-original600/ROOT-COMPLETE-REVIEW.json)保留实际来源、原600秒域133项与域外81项的全部214个不同方法及各自计时。

### F4 原生门禁的实际失败与修复边界

原作业 `1a2578a8183-e37d-1e409` 已以退出码1结束，完整输出和终态均已持久化；没有超时。总耗时1,245.616092秒。首个失败的第05步耗时1,029.867380秒；这个步骤没有单独的1,800秒上限，使用原21,600秒job的剩余时间，开始时余量为21,386.019698秒。后续十个明确1,800秒步骤仍保留原上限。

第03步按原workflow把decoder和CNF两个 `HEPTA_HIA_*_MANIFEST` 变量传给后续步骤。第05步的两个Store测试直接调用公开worker时没有隔离这两个变量；生产worker按“原生helper只能来自显式固定bundle”的规则拒绝启动。一个调用在进程内，另一个新启动Python子进程；`-E`不会清除这类应用环境变量。因此修复落在测试调用边界，保留生产guard及原坏pin、状态不变、无SQLite连接、精确重放断言，不放宽资格条件。

这也明确了上一轮修复的效果：原Core publication已报告377项CLI、发布和诊断比较通过，新增0755权限拒绝控制也通过；377不是不同测试方法数。stderr中的31项unittest属于worker_prepare。随后Store组9项实际尝试中7通过、2失败。第07/09/11/13/15步是原 `always()` 读回步骤，其对应生产者因前错未执行，故缺少report.json；它们不被计成五个已证明的独立功能缺陷。

完整范围见[原失败结果](source-F4-native18-failure/RESULT.json)、[独立复核](source-F4-native18-failure/ROOT-FAILURE-REVIEW.json)、[第05步原错误输出](source-F4-native18-failure/step-05.stderr)和[全部实际执行步骤的原件档](source-F4-native18-failure/original-selected-step-records.tar.xz)。原F4失败保持不变。新来源修复后，需要重新生成并绑定候选身份，再执行受影响的完整协议；当前不授予整个Worker或最终发行资格。

### 下一步仍按目标和可验证关闭条件推进

1. 完成冻结 S4/F4/Runtime73d66 的现有 Linux 原始门禁；首次失败保留，按实际失败修复，再由新候选重新执行需要的完整协议。完整产品验收前，不合并main或启动生产采用。
2. 另行实现 general Core checker 和一般对象链接所缺失的语义、模块、符号及重定位能力，保持当前有界自举的声明。编译器容量已接近现有上限，模块拆分和明确接口是前置工作，不能只扩大测试预算。
3. 把 agent 学习入口落实在版本化语法、能力、请求schema、有效样例、拒绝原因及候选验收流程。现有11项HIA工具是基础，工具存在与整套调用链资格分开核验。
4. 把 verifier 的目标写成明确的源语义、机器模型、实际加载字节和信任边界；扩大profile与公开agent入口必须各自实现和验证。绝对安全、消除所有可信基不是可诚实关闭的无条件承诺。
5. AArch64完整发行、Android完整Runtime、iOS签名分发及其他ABI/OS适配各自验收。LAN发现和传输不能替代CPU/ABI/OS支持。
6. NDU真实任务收益和性能目标继续保持未证明。当前人工selector观察不替代真实agent任务；当前有限标量测量也不支持普遍超过Rust/C++。此前被自动审批拒绝的补充性能/ABI实验未重新执行。

[完整阻塞项账本](BLOCKERS.json)继续保留未实现范围与不可作无条件承诺的目标；没有创建或恢复每小时续研任务。本快照记录已经取得的结果及仍在执行或等待修复的门禁，不代表所有阻塞项关闭。


## 第11次更新：Source12 与 Runtime release 通过，native05 继续修复

### 原始门禁的两个完整终态

**F4 Source12 已通过实际原 12 步流程，Runtime73 已通过实际原 3 步发行流程。** 两项均观察原启动作业至终态，没有以新的组件、延长的预算或重新启动替换原作业。这些是限定来源与协议的通过，不改变全语言自举、所有平台或绝对安全的未完成判断。

| 实际来源与协议 | 原预算内结果 | 独立核对范围 |
| --- | --- | --- |
| F4 Source12，`1a2578ec4bd-e37d-1e44b` | 12/12 步通过；2385.385995 / 21600 秒 | 152 份完整原件加 manifest，153 个成员；完整 9324 文件前后图、raw commit、12 个原脚本、36 次方法执行/31 个唯一方法/5 次重复、0 skip、14 份 owner |
| Runtime73 原 release，`1a2579545b2-e37d-1e4a2` | 三个原产品步骤通过；2911.343331 / 5400 秒 | 53 份完整原件加 manifest，54 个成员；30976 文件前后图、raw commit 与整棵 Git tree、全部 44 条命令输出流、2813 个唯一 PASS 标识、24 份 owner |

Source8 在原 1800 秒内耗时 1789.971272 秒，仅余约 10.028728 秒。旧 F2/ROG 的原超时仍是失败，本轮不同来源与环境下的通过不提供 Python、CPU 或代码加速的因果结论。15,830 个案例在原报告中仍标注 `HISTORICAL_FIVE_BODY_COMPATIBILITY`；每条 lane 另执行当前物理入口的 8 个 init 和 12 个 program 案例，明确 `complete_current_semantics_qualified=false`。Verification 的 `current_graph_qualified=false` 也保留。两个 lane 的 760,288,413 字节业务观察由原 producer 与实际独立 reader 全量比较；本地复核取得完整报告、输入表与 pins，没有额外下载所有大流再声称重新证明。

Source12 证据：[完整说明](F4-Source12-complete/Source12-F4-public-v1.zh-CN.md)、[原 RESULT](F4-Source12-complete/RESULT.json)、[主审完整复核](F4-Source12-complete/ROOT-COMPLETE-READBACK.json)、[153 成员完整包](F4-Source12-complete/originals-complete-v2.tar.xz)。完整包 807,068 字节，SHA-256 `bbbe42a349ddedc60fedae35c66cca1738268d789bf61c73ff4c6a3b5fcccd9b`。首次纯数据 collector 漏收一份原 suite/report.json；v2 只补收这一原件，其余 151 份字节不变，没有产品重跑。

Runtime 的 2,813 个唯一执行标识全部通过，旧实际执行过的 2,732 个标识全部保留，原四个失败项在本次运行通过，新增 81 个标识。原规则跳过的 50 项保持不具通过资格；原日志未打印它们的独立标识。同一原脚本另报告 file_capabilities 的 9 tests/OK，不能混进 2,813，也不能虚构未打印的方法 ID。

Runtime 两份完整来源图逐字相同；实际原 reader 已读完整发行 tar 和所有 117 个普通文件成员/127 个总条目，并核验两个 Cargo 产物各自封闭、稳定的 nlink=2 组。普通源码、配置和归档 reader 的限制保留。主审完整读取所有声明的证据文件并核对 manifest 与 Cargo 记录，没有额外下载产品二进制或发行 tar 重新计算一次全部字节。发行归档为 11,156,342 字节，SHA-256 `7a0118f81945b6423318b295135603c68176362ef7db09789c02a1f18265760c`。

Runtime 证据：[完整中文说明](Runtime73-release-complete/V11_RUNTIME_RELEASE.zh-CN.md)、[原 RESULT](Runtime73-release-complete/RESULT.json)、[公开摘要](Runtime73-release-complete/PUBLIC_SUMMARY.json)、[主审完整复核](Runtime73-release-complete/ROOT-COMPLETE-RELEASE-REVIEW.json)、[54 成员完整证据包](Runtime73-release-complete/original-release-evidence.tar.xz)。证据包 3,735,468 字节，SHA-256 `956c6f60a604490dbbd9ddf4568bcd044f446ae21eb1d0f2e474ce0e3ab74407`。当前 Linux x86-64 的 Rust release 通过，不等于 HIA 原生 campaign、整个 Worker 或所有平台已合格。

### Store 环境隔离修复：实际 10 方法通过，原超时保留

原 F4 native18 第05步的两个 Store worker 测试继承了前序导出的 CNF/decoder manifest。生产 worker 正确要求 native helper 只能由显式固定 bundle 选择，因而拒绝了受污染调用。修复只改测试调用边界，隔离这类环境选择变量；原生产 guard 保留。原 9 个方法、77 个断言全部保留，7 个方法全文不变，并增加一个真实执行的污染拒绝、隔离成功与环境恢复方法。

第一个组件作业 `1a257bd96b5-e37d-1e6ba` 的结果为 9 PASS/1 ERROR：污染拒绝与恢复控制通过，但原首次有效 `hia_describe` 子进程调用超过原 15 秒。该失败完整保留。单次定点 strace 后同正例在 5.654805 秒完成，其完整 40,593 行/6,441,259 字节 trace 记录 62 次 exec；没有 clang、gcc 或 cargo 执行。一次成功不能解释此前超时，也不能单凭恢复 CLANG 环境变量建立因果结论。

在恢复原工具消费环境、固定同一完整 fixture 与同一原产品后，第二个组件作业 `1a257c9ab13-e37d-1e73f` 实际 10/10 方法通过，0 skip；unittest 77.455 秒，全部组件 83.025251 / 新诊断上限 300 秒。原内部 3/15/90 秒限制未改。全部 9,324 文件 fixture 仅一个测试文件差分，137 个复用原产品/92,061,459 字节前后相同，三份 owner 均 ECHILD 且无 live kill。此处是逐次完整读取及执行前后封口，不声称整个运行期间每一时刻 inode 都不变。

证据：[精确测试补丁](Store-worker-fixture/STORE-WORKER-ISOLATION-v1.patch)、[原失败](Store-worker-fixture/component-v1-RESULT.json)、[后继组件成功](Store-worker-fixture/component-v2-RESULT.json)、[主审完整读核](Store-worker-fixture/ROOT-COMPLETE-REVIEW.json)、[独立静态审阅](Store-worker-fixture/PEER-REVIEW-v1.zh-CN.md)、[完整 37 成员包](Store-worker-fixture/ORIGINALS.tar.xz)。包内含 36 份声明的原始输入、观察器、日志、来源/产品图及完整 trace，1,121,300 字节，SHA-256 `fe09fb9f76f490fe177b4925cd3af16b9de257732ecea20ebc75b333583337ad`。旧超时原因仍未确立，不作普遍时延稳定性承诺。

### 原第05步尾部暴露独立参考图像缺失

在完整 Store 组件通过后，只运行原第05步尚未执行的五组完整尾部命令，仍用同次原生产品和固定 fixture。实际作业 `1a257cde4fd-e37d-1e769` 在 9.825042 秒终态失败：SQLite pager/迁移、nominal packet、verified linker、direct linker 四组成功；nominal constructor 在首个参考前置处因 `owner.image.bin` 缺失停止，尚未进入构造器案例。

新 900 秒是这次独立诊断组件的观察上限；原完整 native18 第05步没有单独预算，仍共享 21600 秒总预算。没有把诊断上限倒写成原门禁，也没有扩大原内部调用限制。原参考目录前后都只有 constructor ELF，缺少测试需要的 owner/render/types 三个 raw image。已静态审阅的修复路线是在既有 `retain_compiled_image` 回调处保留同次已准入、已记入 compile receipts 的完整原图像，在 build 成功并核对三份 receipt 后以 write-new 写入原参考位置；不从被测 ELF 提取数据充当参考。v3 保留原入口的 Path.resolve 和 builder ROOT 锚点，将实际 build 调用置于 assert 之外，写出后完整重读三份 0400 图像。见[待验 CI 补丁](Stage05-tail-failure/NOMINAL-ORACLE-CI-v3.patch)与[主审静态审阅](Stage05-tail-failure/ROOT-NOMINAL-ORACLE-CI-v3-STATIC.json)。原 raw 参考与被测构造器共享 HIA semantic owners；独立的是参考调用和传输路径，不宣称第二套独立语义实现。

此时只确认具体缺口和待验修复路线，尚未授予新来源或完整 native18 资格。[原尾部 RESULT](Stage05-tail-failure/tail/RESULT.json)与[原失败 stderr](Stage05-tail-failure/tail/step-04.stderr)完整保留。最初本地文本展示副本统一多加了一个 LF；随后从原工具返回的完整字符串逐字恢复，并按远端 size/SHA 核验，没有用 strip 猜测修补，也没有重跑产品。发布的是精确原件及其独立读取 manifest，展示副本不冒称原始字节。

### 补入的 constructor 原失败与语义拒绝取证

随后以同次原 compiler/cold/source 重新编译三份诊断参考图像，完整字节均与原 core-edit/build.json 的对应编译凭据一致：owner 227,626 字节，render 27,953 字节，types 562,724 字节。恢复阶段在 1.182569 秒成功，但完整原 constructor 命令在 75.341500 秒后失败；作业 `1a257da885a-e37d-1e7ef` 总计 78.893379 / 新诊断上限 900 秒，原每调用 20 秒未变，权威终态仍为 FAILED。

失败位于原测试第1051行：把 enum_owner_program 第一函数的 effects 改为 trap 后，`hia normalize` 应拒绝，旧断言还要求两条输出流为空。原运行没有打印实际 tuple，因此只对这一原调用做了独立取证，完整保留参数、输入和三流。实际结果是 **exit 2、185 字节结构化 stdout、空 stderr**，诊断为 `E_DRIVER` / `E_HIA_EFFECT: missing effects ['alloc']`；目标及父目录均未创建，输入保持不变。不能把该协议断言失败说成非法语义接受或发布绕过。

当前[公开 reference CLI](https://github.com/TrillionniumFoundation/Hepta/blob/017242f1b0464149237165772a1d83fb01fbe3ca/hepta/cli.py#L240-L242)明确对这类 ValueError 输出结构化诊断并返回2；同一原 nominal 测试的[ingress 控制](https://github.com/TrillionniumFoundation/Hepta/blob/017242f1b0464149237165772a1d83fb01fbe3ca/tests/test_hia_nominal_constructor_runtime.py#L804-L828)也已经逐字比较 reference 的完整三流。因此正在对齐遗漏的两个公开语义拒绝断言，保持原 raw constructor 无 payload 拒绝、原机械 publication I/O 拒绝和无发布不变量。修正必须比较精确 reference 字节并固定语义拒绝原因，不能只检查非零退出或容许任意错误。已完成[候选严格对齐补丁](Nominal-publication-protocol/NOMINAL-PUBLIC-REFUSAL-v2.patch)和[主审静态审阅](Nominal-publication-protocol/ROOT-NOMINAL-PUBLIC-REFUSAL-v2-STATIC.json)：明确替换两条过时语义断言，Assert 总数从133变为144，其他函数全文和所有原超时表达式保留；新增检查覆盖 reference/native 各自调用前后的输入不变、无父目录及完整指定诊断。该补丁的静态通过不等于完整组件或新来源资格。

证据：[原组件 RESULT](Nominal-publication-protocol/constructor/RESULT.json)、[原 stderr](Nominal-publication-protocol/constructor/step-01.stderr)、[单次取证 RESULT](Nominal-publication-protocol/single-refusal/RESULT.json)、[精确请求结果](Nominal-publication-protocol/single-refusal/case/RESULT.json)、[独立读核](Nominal-publication-protocol/INDEPENDENT-READBACK.json)。单次取证 `1a257ddb4ec-e37d-1e81f` 的成功只表示记录完整，不改写前一完整测试失败。尚未冻结新的发行来源，也没有继承旧 F4 的任何成功。

### 通用 checker 缺口的进一步源码审计

本轮又逐完整 F4 source map 核对29份相关原文，细化了 `general_core_checker` 的含义：原生 primitive Core admission、模块函数/导入/调用 policy，以及 workspace JSON → native admission → frontend → selfhost ELF 的原生流水线已经存在。真正尚未实现的一项语义是跨模块 nominal 类型的导入、可见性和身份；当前 workspace v1 的 native grammar 正确拒绝 types，原负控必须保留。

建议的第一项扩展是**新版本 typed workspace 中非泛型标量 record 的跨模块身份保持**。同一公开声明的多个别名应相容，两个模块各自声明的同名同布局 record 必须不同；在降低为相同标量布局之前必须完成这个检查。新路线还要保留 entry-only public exports，避免单模块 nominal lowering 将库内私有 scalar 函数意外公开。不同层的容量约束也要分别保留：模块 facts 与最终 selfhost compiler 的约束不是同一个分母，不能用单个数字替代整个系统的边界。

[完整能力审计与实现/验收方案](F4-Core-capability/F4_CORE_CAPABILITY_REVIEW.zh-CN.md)、[29份来源与静态库存](F4-Core-capability/F4_CORE_CAPABILITY_REVIEW.json)、[33成员只读原件包](F4-Core-capability/F4-core-capability-readonly-v1.tar.xz)已保留。四个原测试模块中的86个 test_ 定义只是AST库存，不是新执行或新通过。该扩展尚未实现；通用 checker、全语言自举和完整实现证明仍然开放，114条旧抽象 theorem 不自动证明新增类型规则。

### 继续执行的次序与不变边界

当前继续完成 nominal 参考产物接线与公开语义错误协议的严格调用方对齐，并审阅实际 source-domain 影响，随后冻结真正的 S5、执行其原生派生并得到真实 F5。最终候选需要使用自己的完整来源与原预算执行 native18、Source12、formal、default 和当前调用方等门禁；已经通过的 F4/Runtime73 结果只属于原提交。下一 Runtime 也只在取得真实 source/distribution/catalog tuple 后更新两个当前声明，独立验收其原600、原5400及长期 native/Rust/workspace 协议。

没有创建或恢复每小时续研任务，没有把未执行阶段标成成功，没有把部分测试绿色等同于原目标全部闭合。完整自举仍要解决明确的类型、模块和链接语义缺口；全部移动设备交付要逐目标验证；真实 NDU 净收益仍需真实任务证据。绝对安全与对全部程序、全部机器普遍超过 Rust/C++ 不能作为无条件工程承诺。

## 15. 第 12 次更新：S5/F5、原生 typed workspace 和实际新门禁

本节是 2026-12-08（America/New_York）审计工作的后续检查点。前文各轮数据属于各自冻结的来源；下面的结果不覆盖或改写旧失败。未新建或恢复按小时运行的续研任务，实际实现、验证和失败诊断在不同代理和机器上继续进行。

### 15.1 新来源与实际交付身份

S5 已公开为 `2586e821a936bb980fb884f3b0cab641f037eb0c`，树 `377a8eafa7b1f06af73fdeb8144cd9ce09b09179`，唯一父为 F4。它修改五个原有文件：来源关系和 workflow、Store 测试的环境边界、nominal 构造器测试及其历史关系。新增的来源关系条目没有替换其他 72 项历史入口，也没有删去原来的拒绝路径。完整文件数仍为 9,324，总字节数 600,353,343。

S5 的原生派生实际执行完原有 15 个步骤，耗时 614.216083 秒，原上限 1,200 秒。原有及新增的验证共 399 次方法执行，390 个不重复方法、9 次重复、0 跳过；17 个外层及终态进程所有权记录均完成 ECHILD，没有靠杀死遗留子进程取得通过。该结果限定于这份 S5 的派生协议。

F5 已公开为 `18fe607db5f0c0b0b1ff950c7115e5d15e282095`，树 `d7a247203c0a9237d73e170483f6de5a1235ad39`，唯一父为 S5。13 个派生交付路径中，11 个二进制与前一交付保持相同字节，两个 manifest 更新实际来源身份。完整原始提交、两份全仓清单、私有 Git index、13 个实际交付文件及原 15 步证据分别核对，公开提交和分支也已独立读回。main 没有因此合并或激活。

这次修正了两个具体缺口。首先，Store 测试为 worker 构造原契约要求的环境，而生产入口继续拒绝环境中未经选择的原生产物。其次，原 native05 尾部需要的三个 nominal 参考图像由同次构建保留；两项语义负控按公开 API 的实际诊断结构检查，继续要求原错误码、无错误产物和输入不变，没有把语义错误改成接受。

### 15.2 当前 F5 的验证状态

| 独立门禁 | 实际状态 | 范围与限制 |
| --- | --- | --- |
| 原 Source12 | 12/12 原步骤通过，1,977.349039 秒 | 原整体 21,600 秒，原六项选中步骤各 1,800 秒；原始运行时组实际 1,357.520846 秒；14 个 owner 完成，9,324 文件前后清单相同；不是整个 hia-core job |
| 原 formal | 7 个原步骤通过，207.509595 秒 | 原 900 秒；7 个 Lean 模型、114 个定理，原 6+94 个方法、100 个唯一方法、0 跳过；同次 fresh cold，不借旧 F2 的资格 |
| 原 native18 第一次 | **失败，保留**；1,873.758480 秒 | 5 步通过、6 步失败、7 步因原条件未执行；第05步内部 Store 的 3/90/3 秒超时，不是第05步的 1,800 秒上限——该步原本没有独立的 1,800 秒上限 |
| 同产物完整 Store10 诊断 | 10/10、0 跳过；完整观察 81.459900 秒 | 同一 F5、101 个原安装产物、原 3/15/90 秒调用限制；本次未复现三个超时，不能替代 native18 或证明历史原因 |
| 原 native18 第二次 | **再次失败，保留**；2,604.170777 秒 | 同一原18协议、全源码前后相同；第05步实际2,290.797801秒，其中Store10为6成功/4 ERROR，原3/90秒超时；不能用此前独立Store10通过替代 |
| 原默认安装入口 | 私有权限修复通过；第二次完整原协议运行中 | 首次在产品前失败、0构建步骤，原样保留；9,324文件完整字节/Git树不变，仅修正为0400/0500。第二次同次fresh cold已实际通过，后续默认构建/安装/重建仍须完整终态 |
| F5 当前 203／原 393／合并 180 | 尚未在 F5 重新执行 | 旧 F2 的通过保持旧身份，不能移用到 F5 |

formal 使用同次 fresh cold 构建的 B1/B2/B3，三个 645,560 字节编译器相等，SHA-256 仍为 `0cd520f5960a879313d4f93c760b00db5ca73988d41b30b1cc4ee8c66014dad2`。实际 cold 保留原 180+3 秒预算、1,911 个源码输入、19 个原始/修改后资格族、60 个阶段和14项检查。相同输出不意味着本轮跳过了重建或源码变化传播。七份抽象模型仍是有界形式化依据；全语言健全性、绝对安全、完整产品执行权限的标志均为 false。

完整 formal 原件已归档并由Root完整独立读核：112 个原件、18,382,374 字节，加 manifest 共 113 个成员；30份关键证明源码、24份完整辅助文件及B1/B2/B3实际二进制全部逐字核对；原workflow七段重新提取核对。包括原七组脚本与流、30 个关键证明输入、全部24个新构建 helper 原件和三个实际 generation 映像。归档 SHA-256 为 `9267ad0ee27133044961de70671c8d52ef5ec8132ae46c8488242d250898b25e`。采集操作本身不执行产品，也不作为额外的形式化证明。

### 15.3 Store 超时：已知事实与仍未确认的原因

第一次 native18 的第05步在完整原生包构建、Core 发布对照和前置组件后，Store10 得到 7 成功、3 错误。三个具体边界是损坏偏移负控中的 `hia-agent-store` 3 秒调用、包括21个请求的完整 Python 工具脚本90秒调用，以及原生 initializer 的3秒调用。所有原源码和交付产物的身份仍一致；完整失败原件与13个进程终态记录保留。

对90秒调用遗留现场进行纯数据检查，保留了210个原文件、1,919,679字节。WAL有436个完整 frame，每个尾部 SHA-256 均核对；41条 requests 记录显示前20个请求有完成记录，第21个 `hia_rollback` 只有 running 和空 response。第20个请求是原测试预期的 stale-adoption 拒绝。这个证据说明执行已到最后一次 rollback 的请求保留边界；它不证明保留请求的外层方法已经返回，也不定位 rollback 内的某个系统调用，更不能凭已有 artifact 文件断言某次业务调用成功。

一轮保持原3秒限制的 initializer trace 实际成功，调用约0.0199秒；后来完整 Store10 在原限制下10/10通过。两者都不能改写原失败。只读压力数据只属于实际采样时点；不以事后较低的 I/O 压力推断原超时由环境造成。Store 的锁等待路径和每次工具请求的来源重读成本值得继续定位，但当前没有因果证据支持删除来源检查、盲目缓存、增加超时或宣布长期稳定。

完整原 native18 第二次重放已经再次失败，原 Store10 的四个调用超时保留。157个原件、7,570,342字节的完整包已由Root逐件核对；13个owner、全来源清单和原预算均核实。两次101个安装文件中100个完整pin相同，唯一变化的compiler manifest也只有cold_report_sha256指向各自同次报告；不能把pack标识不同当作Store代码改变。同一v2产物的单次有界系统调用观察现已结束：176.910885/300秒，10项中5成功、4 ERROR、1 FAIL，3个owner完整终态，源码/101产物/额外输入均未变；完整18,979,864字节trace已固定。原测试和全部嵌套调用限制均保持，跟踪开销计入原限制；本次可见超时为3、3、10、15秒，public-tools断言中的子错误在原unittest输出里截断，待完整调用链解释。它是诊断失败，不替代两次原native18失败或授予产品资格。

### 15.4 实际新增语言能力：原生 typed workspace

已公开的独立开发提交是 `806b9a6a2fb49dc81103ede55727607ebf971d3a`，树 `8d3daa64feb912356a24103e258cb1cf1d53d882`，唯一父为 F4。它增加8个文件，包含 HIA 类型策略 owner、开发桥接和构建入口、独立向量、原生控制与能力文档。77个方法实际全部通过；此前53成功/24错误的开发失败原样保留。

这一片段支持非泛型、非递归、标量字段的记录类型，包含互相独立的空记录身份。它在声明来源层决定身份，不凭相同布局认为类型相等；同时检查 type imports、type exports、导出签名的类型可见性、所有语法位置的类型引用、全部函数目标和类型/函数联合依赖图。未使用函数、死块和未从入口可达的声明不能绕过检查。只有入口模块声明的合格标量 exports 成为最终公开入口。

这个8文件版本仍由主机执行 JSON 解码、事实封装和机械物化。后续新增10个文件，现已以独立后继 `ecf7e1d33d5a21380b96ac0b35c618ecef38c272` 公开，树 `abe0c61a8a4c08a2b39af9735d9e780f81647449`，唯一父为806b9a6a。原8文件字节保持，分支fast-forward及原始提交Git对象哈希均独立读回核对。它进一步把原始 JSON 的解码、两套完整事实编码、复合程序的机械改写和入口 exports 投影交给 HIA。新的公开开发 API 接收不可变原始字节，依次执行：

1. HIA JSON/framing owner 解析完整输入，产生 type 与 function 两个发生位置保留的事实包。
2. 原有 HIA 类型 owner 决定类型身份、可见性和全部类型引用。
3. 原有 HIA function graph owner 决定全部函数目标、依赖和入口公开集合。
4. HIA materializer 从同一原始字节重新捕获事实，核验两个完整 native 回复并生成带名义类型的 composite。
5. 现有完整 nominal owner 在擦除类型前检查所有函数，包括未使用函数。
6. HIA projector 限制为入口模块的公开函数集合，再由完整 primitive owner 验证最终 Core。

主机仍负责私有缓冲区、不可变字节传递、原生产物与源码身份以及进程管理。新链路没有主机 JSON 对象图、主机类型/函数 resolver、主机 nominal/primitive fallback；这不等于整个管线已经是一个独立复制即可运行的 ELF，也不等于全部主机代码正确性已被证明。

新实现已真实执行**159个方法：原77个保持不变，加新82个；全部成功，0跳过，总17.308965秒，原组件上限900秒**。两套方法复用68个独立程序 fixture，因此不把159说成159种不同程序。新链路的66个语法有效输入产生的132个事实包与既有黄金字节一致，28个成功类型回复与完整黄金回复一致；实际执行66次类型策略、28次函数图策略，22个程序完成所有原生阶段，38个在类型阶段拒绝、3个在函数图阶段拒绝、3个保留精确 nominal 诊断，另外2个在 framing 阶段拒绝。原77方法中的完整1MiB canary 观察也再次执行。

新增14项控制覆盖 JSON 格式与合法转义、解码后重复键、非法 UTF-8/JSON、精确语法位置改写、生成名称冲突、强制的六个 owner、错误或中途变化的源码绑定、阻断主机 resolver/fallback、非法私有回复或 selector、保留未知字段直至完整 nominal 拒绝、短缓冲区 canary 和不可变字节入口。原始无效输入不能通过被悄悄丢弃的字段变成有效程序。

六个实际原生编译保持原每次20秒、1MiB源码/输出/工作区和其他原限额。新三个映像实际大小分别为：framing 242,606字节、materializer 361,505字节、projector 207,648字节。完整开发源为9,342文件、601,610,133字节，执行前后源码、环境、复用产物和新产物清单均相同；五个进程 owner 完成。独立复核读取了完整两份测试报告与日志，逐一核对159个方法ID、132个事实包哈希、28个回复哈希和六份实际编译凭据。

同一跨模块 record 正例的独立机器码执行现已通过：4个组件步骤、11.050367秒／300秒，5个严格进程owner完成。原1522字节workspace经原生链得到850字节primitive Core，原生前端产生377字节汇编，B3实际发出968字节ELF对象，既有HIA原生链接器生成13072字节共享ELF；仅main动态导出，unwrap和visible_to_importers不泄露。隔离子进程从封存memfd装载并实际调用main(42)，返回42。三个编译调用保持原20秒，nominal保持30秒，实际调用保持20秒；没有使用系统C编译器/链接器或主机IR emitter。这是一个已用fixture的真实功能程序，不新增独立测试方法数，也不是性能或新ABI研究；共享ELF函数执行不等于独立内核入口可执行文件。这个开发源尚没有同来源 fresh cold、默认发行安装或单 ELF 管线资格，也没有合并到 F5。它缩小了“主机必须替 HIA 做 workspace 解析和名义绑定”的缺口，没有一次性完成 general Core checker 或 general object linker。

### 15.5 Runtime 后继准备与当前接入状态

Runtime 的公开提交仍是 `73d66a1dfc2d38d0a865e1f40544bdaa9ab9f5c1`。它先前通过的214个原600秒方法和2813个 release 方法、50项skip，均限定于自己的 S4/F4 tuple。

面向 S5/F5 的私有后继已实际生成：`767f97a6d224611545b3e0f41c379ad326c5916a`，树 `4e4ba027318c86545daaaacf4bb9aad1c8da5b0c`，唯一父为73；完整30,976文件、1,222,398,886字节。只有两个当前 tuple 发生逻辑修改，233,995字节工具目录和历史引用后缀保持原字节。

第一次来源准备因 Git alternates 嵌套过深而失败；后续仅在新私有 checkout 中按实际七个已知对象库展开顺序，保留旧对象库及全部旧 metadata。第二次实际准备通过，完整旧/新清单、原始提交、两个逻辑变更和25个进程终态均已复核。准备通过不等于600秒、release或长期 native/workspace 通过。同一既有raw提交又在AI物化为新的独立物理源码：46.006108秒／1200秒、原14条Git命令和2个最终owner完成，30,976文件及树与Desktop一致，旧73源码和对象库未修改。当前F5 native18已经再次失败，Runtime发布和这些新产品门禁继续等待故障闭合；没有变更生产安装。

另一次只读 MCP discovery 观察表明实际安装服务仍返回较早的目录哈希，不能将它当作新 candidate 已激活。十一项 HIA tools 的设计及可用调用边界已存在；新 agent 应先读取实际版本和 target/profile。开发分支出现新语法，不会自动使已安装的后端接受它。

### 15.6 后续关闭顺序和验收条件

当前工作优先关闭可执行、可验证的工程缺口：完成原 F5 native18 和默认安装门禁；在精确 F5 上执行后续当前调用方控制；依据真实通过身份准备匹配 Runtime，然后完成原600秒、完整 release 和长期 native/workspace 门禁。每一次来源改变都保留明确的新身份，旧资格不跨提交继承。

语言能力继续沿 typed workspace → 实际发码执行 → 原生管线封装 → 更一般的 Core 类型/资源/调用和链接协议扩展。对于单 ELF 或更宽的运行时域，必须单独说明和验证其 ABI、来源、实际容量和所有权；不能把旧4映像/4MiB/256MiB组件的资格借给更大的组合，也不能把既有编译器预算提高后称为旧门禁通过。

全平台仍需完整 AArch64 自举与发行、Android可安装/调用链，以及 iOS 的签名、分发和系统执行约束。LAN只解决设备发现、认证和传输，不抹平 ISA、ABI 与操作系统差异。一套可移植 Core 可以为不同 target 产生各自机器码；这与一份机器码在所有手机和电脑运行不同。

NDU 的真实宏观 agent 净收益、全 ISA 的最终机器码语义证明、FFI/并发/内核/硬件边界均未因上述门禁得到新资格。原有数据不支持“普遍超过 Rust/C++”；“绝对安全”也不是可以用清空待办列表实现的无前提结论。工程上可关闭的是明确功能域、明确故障模型和明确测量条件下的事项。`all_blockers_closed` 与完整产品激活保持 false，实际工作继续。

本检查点另保留第二次native18的76个只读系统压力采样：I/O full avg10在4.44–79.39之间，末段约25–52。它说明系统存在同时发生的I/O等待，不足以证明某个Store syscall的原因。有界系统调用观察已完成，保留原3/10/15/90秒嵌套限制。完整trace的原因分析仍在继续，没有启动第三次无诊断的完整重放。

下一片语言实现已在新的开发目录推进：先支持非泛型、无环的跨模块嵌套record，保留完整origin、可见性和递归槽宽；不扩公开scalar ABI，不混入enum/generic/borrow，也不改已冻结18文件的实证身份。此项当前属于实现中，尚无新的产品通过结论。

F5原current203、original393、merged180的固定执行者也已完成双重静态核对：相对公开F4版本仅替换6个身份字面量，9个完整函数/类全文一致；三个workflow完整字节及2/4/8段原run blocks与既有F2实证完全一致，保持600、1200（内393仍900）、900秒原限制。这些检查按顺序接续执行；静态通过不计为新的产品方法通过。

### 15.7 本次完整原件与独立复核索引

- [S5/F5来源及派生原件](F5-revision/S5-F5-originals.tar.xz)；[S5原15步报告](F5-revision/S5-native15-RESULT.json)。
- [F5 formal完整原件](F5-formal/originals.tar.xz)；[独立复核](F5-formal/ROOT-INDEPENDENT-REVIEW.json)。
- [native18第一次失败完整原件](F5-native18-failure-v1/originals.tar.xz)；[第二次完整原件](F5-native18-failure-v2/originals.tar.xz)；[独立复核](F5-native18-failure-v2/ROOT-COMPLETE-ORIGINAL-REVIEW-v1.json)；[第二次原终态](F5-native18-failure-v2/RESULT.json)；[第二次完整05错误流](F5-native18-failure-v2/step-05.stderr)；[76个系统压力原始采样](F5-native18-failure-v2/PSI-samples.jsonl)。
- [同产物Store10完整诊断原件](F5-store10/originals.tar.xz)；[独立复核](F5-store10/ROOT-COMPLETE-ORIGINAL-REVIEW-v1.json)；[旧残余WAL解析](F5-store-static/residual-wal-review-v2.tar.xz)。
- [新增10文件公开提交读回](typed-native-json/PUBLICATION-COMPLETE-READBACK.json)；[完整开发补丁](typed-native-json/typed-native-json-from-806.patch)；[159项原生方法报告](typed-native-json/actual159/RESULT.json)；[独立方法与事实核对](typed-native-json/actual159/ROOT-INDEPENDENT-RESULT-REVIEW.json)。
- [record实际发码执行报告](typed-native-json/record-e2e/RESULT.json)；[实际机器调用](typed-native-json/record-e2e/EXECUTION-RESULT.json)；[独立结果核对](typed-native-json/record-e2e/ROOT-INDEPENDENT-RESULT-REVIEW.json)。
- [Runtime767 Desktop完整来源原件](runtime767/desktop-originals.tar.xz)；[独立来源复核](runtime767/ROOT-RUNTIME767-COMPLETE-REVIEW.json)；[AI物化实际报告](runtime767/ai-source-RESULT.json)。

## 16. 第13次证据快照：完整原件、源码门禁和嵌套 record

本节补充第12次快照之后实际取得的证据。前述历史失败、旧提交的通过和当时未知的结果继续保留。最新状态须按确切提交、主机、工具版本和协议判断，不能按某个测试名称在旧版本上通过过就转移资格。

### 16.1 三个源码流程的实际终态

| 原流程 | 实际主机与预算 | 原始结果 | 可以得出的结论 |
| --- | --- | --- | --- |
| current203 首次 | ROG，600秒，监督720秒 | 203个方法都通过，完整流程600.040184秒失败 | 末端Git状态调用只剩1.123587秒并超时；没有完整after-map，不能记为通过 |
| 原393流程 | ROG，外层1200秒，内部393原900秒 | 完整流程515.692780秒通过；8+41+393=442个不同方法，零skip | 四个原始步骤、完整末端来源封口和六个进程所有者均通过 |
| merged180 | ROG，900秒，监督1020秒 | 完整流程549.525081秒通过；180个不同方法，零skip | 八个原始步骤、完整来源封口和十个进程所有者均通过 |
| current203 后继主机执行 | AI395，仍为600秒，监督720秒 | 完整流程285.822890秒通过；203个不同方法，零skip | 两个原脚本逐字节相同，方法ID及顺序与ROG相同；四个所有者完成ECHILD封口 |

ROG三流程完整归档包含69份原件、27,096,252字节，另含manifest。独立读取了全部70个归档成员及69份本地原件，核对原请求、唯一launch、终态、每个脚本和输出。五份完整9,324文件来源表重新计算出同一Git树`d7a247203c0a9237d73e170483f6de5a1235ad39`。原393流程的59个被收养后代全部回收，未发生活子进程强杀。完整来源表证明所有路径的大小、摘要、模式和Git blob关系；这不等于在该读核中又读取了全部600,353,343字节源码正文。

AI395 完整归档的 27 份原件、9,637,949 字节也已独立读核，包含两份完整来源表、四份私人环境准备期目录表、原始脚本、输出和六个严格所有者。每份环境表含 2,388 项，其中 2,088 个普通文件；复制前后正文身份一致，新旧普通文件 inode 不重叠。完整环境封口属于准备流程，门禁本身记录 Python 和依赖版本，不能扩大为门禁后的完整标准库封口。[AI203 全部原件](F5-three-source-gates/AI203/complete-originals.tar.xz)；[独立完整复核](F5-three-source-gates/AI203/ROOT-COMPLETE-READBACK.json)

AI395与ROG的主机、文件系统/负载和实际Python补丁版本不同（3.14.4与3.14.10）。后继通过不能证明某一个差异是前次失败的原因，也不删除ROG的失败。两次都保留原600秒预算。后继私人环境是从既有、已封口环境复制而来，没有用pip改变依赖。

这些是**当前F5的源码流程资格**；它们没有代替native18、默认发行、匹配Runtime release或者长链协议。[完整ROG原件](F5-three-source-gates/complete-originals.tar.xz)；[独立完整复核](F5-three-source-gates/ROOT-COMPLETE-READBACK.json)；[AI203完整原结果](F5-three-source-gates/AI203/RESULT.json)

### 16.2 补齐了哪些完整原件

| 原始执行/来源 | 本次完整归档范围 | 独立复核的关键边界 |
| --- | --- | --- |
| S5/F5来源和派生 | 126原件，21,770,248字节；另含manifest | 重读原S5完整15步、来源和F5派生关系；17所有者、399次执行/390个不同方法保留 |
| F5 Source12 | 154原件，25,484,508字节；另含manifest | 原12步、14所有者、36次执行/31个不同方法；原Source8的613来源、232基项/15,830派生项及VM统计 |
| typed原生JSON159 | 921原件及两份元数据 | 完整9342路径表、74份正文、18开发文件、六映像、完整构建输出和159个不同方法；原68fixture及132个事实/28条回复 |
| 标量record机器码执行 | 170原件及两份元数据 | 56个既有产物、28份正文、三次编译和真实ELF节/符号解析；sealed memfd内实际main(42)=42 |
| Runtime767 AI来源 | 28原件，42,940,833字节；另含manifest | 完整30976路径/1222398886字节表、只改两处来源元组、既有原commit、14命令/16所有者 |
| Store syscall诊断 | 15原件，24,574,256字节；另含manifest | 全部18,979,864字节trace、五份F5源码正文、14处锁关系原始引用和全部失败矩阵引用 |

第12次快照中`F5-revision/S5-F5-originals.tar.xz`是Runtime侧九份原件的子集，压缩后650,316字节。本次另加完整126份原件包，压缩后1,844,068字节，明确两者范围，保留旧包。Source12约760MB实际原始通道仍位于执行主机，本地复核的是生产者/读取者收据和上述154份完整原件，没有声称全部原始通道已下载。

所有本次完整归档均逐成员检查名称、类型、正文长度和摘要，并与本地读回及原manifest对照。原始结果中的失败和限制没有被摘要覆盖。[完整原件索引](EVIDENCE_INDEX.json)

### 16.3 Store诊断实际定位到的内容

本次带syscall跟踪的原Store10仍为失败：5个方法通过、4个ERROR、1个FAIL，三个严格进程所有者完成回收。独立解析141,825行trace，得到139,468条合并记录；所有失败矩阵引用都重新指向完整原始行。没有未匹配返回或遗留待配对记录。此诊断改变了观察条件，不能据此追认两次未跟踪native18失败的具体原因。

| 本次失败 | trace中能确认的事实 | 不能作出的推断 |
| --- | --- | --- |
| 直接损坏偏移、3秒 | 该子进程没有观察到fsync；末次选定stdout write后到SIGKILL约1.724秒没有选定syscall | 不能说这个3秒失败是单次慢fsync造成 |
| reopen、3秒 | 子进程一次fsync返回耗时2.166550秒；父进程3000毫秒poll实际耗时4.645196秒 | 未覆盖区间仍未分类，不能把全部时间归给fsync |
| public tools | 外层90秒保护进程约17.6秒返回1；失败发生在内部3秒初始化：一次fsync1.237084秒，随后anchor fsync被中断 | 这次不是外层90秒超时 |
| 四线程fresh init、生产10秒 | 初始化子进程两次fsync分别2.288211和4.833415秒，后续fsync在10秒边界被终止 | 不能把等待初始化的Python锁误认成原生9秒重试 |
| profile worker、15秒 | 父poll15.074609秒；Store子进程在worker结束后完成并收到EOF正常退出，所有者回收 | 不能记成已成功返回给原调用方 |

约12.99秒的三个`LOCK_EX`等待发生在同一Python进程的三个线程中，调用点是`_claim_state_directory`，三个等待相互重叠。原生初始化器的`LOCK_EX|LOCK_NB`约6微秒即成功。不能把重叠时间相加，也不能以此认定原生锁重试耗尽。

完整trace中仅两次已经返回的fsync超过3秒；其中3.500600秒的一次属于已通过的方法，4.833415秒的一次属于生产10秒初始化。失败的两个3秒子进程中没有“已返回且超过3秒的fsync”。这些区别决定修复方向：当前证据不足以支持删除持久化同步、提前释放初始化锁、缓存掉来源复核或放宽原时限。后续先在另一台具备**原工具条件**的主机执行原native18；缺失工具会被记为环境缺口，不作静默替换。[失败矩阵与完整分析](F5-store10-syscall/TRACE-ANALYSIS-v2.tar.xz)；[完整trace独立复核](F5-store10-syscall/ROOT-COMPLETE-TRACE-READBACK.json)

### 16.4 新增嵌套record语义的实际进展

在公开typed开发版本`ecf7e1d33d5a21380b96ac0b35c618ecef38c272`上，新实现只修改七个既有文件并新增四个文件。完整源码共9,346文件、602,010,266字节，已实际发布为提交`0dd6168f0ac897f25cc1d6edb7e63a1e25e4966f`，树为`e8272498015ac076ce1c105b455fd9e427ecad1e`，唯一父提交就是上述 ecf7。已完整读回11份变更正文、原始 commit 并复算 Git 身份，开发分支的 CAS 更新与读回一致，没有合并 main 或激活生产。这个源码版本基于原 typed 开发线，不自动获得 S5/F5 产品资格。[实际源码提交](https://github.com/TrillionniumFoundation/Hepta/commit/0dd6168f0ac897f25cc1d6edb7e63a1e25e4966f)；[发布完整复核](typed-nested-record/source/PUBLICATION-COMPLETE-READBACK.json)

原始JSON协议新增`hepta.hia.core-workspace.v3`，保持旧v2拒绝边界。允许非泛型、无环的record字段图，检查全部声明（包括未使用声明），维持导入与别名后的原始名义身份，校验公开字段是否来自公开类型。DAG传播直到完整解析或拒绝循环；展开宽度上限512、深度上限32。内部参数/返回和原编译器容量、输出缓冲区、原20秒编译与30秒nominal校验门槛均保留。没有开放资源/借用字段、枚举、泛型或递归值布局。

实际单次209方法执行耗时68.577544秒，原900秒总预算不变。旧77+旧82+新50全部通过、零skip；六个严格所有者完成ECHILD封口。原159个方法ID和顺序保持不变。新50项包含44份原始文档和六个控制方法；后者产生25个独立观察，其中20个拒绝不得改写输出、三个检查私有memo边界的128字节保护区，两个检查错误回复版本。五个布局相同但身份不同的名义类型负例仍返回原精确诊断。

44份文档中有12份仅覆盖类型策略（含四个framing拒绝），32份进入相应完整链。测试数、文档数、实际类型调用数、函数调用数和控制观察数不能互换。六个组件映像仍由既有有界B3编译器构建；这不是包含新v3实现的fresh cold固定点，也不是整套Core已链接为一个原生产品。

三模块嵌套record正例另行使用已冻结的既有标量ABI：app构造Leaf和Box，经两个模块逐层取字段，实际`main(42)`返回42。单次完整流程耗时7.723457秒，四个阶段通过、五个严格所有者完成回收；全部9346源码、环境和57个既有产物前后封口一致。三次编译各20秒、nominal30秒、调用20秒、整体300秒均保持；真实ELF只公开main，内部函数未成为公共符号。该步骤只验证真实功能，不加入被拒的性能研究或新增ABI研究。[实际209报告](typed-nested-record/actual209/RESULT.json)；[209完整日志与结果独立核对](typed-nested-record/actual209/ROOT-SMALL-RESULT-REVIEW.json)；[嵌套record实际执行报告](typed-nested-record/record-e2e/RESULT.json)

209 方法完整归档的 1,161 份原件和两份元数据已经逐成员读核：完整来源表、78 份选定源码正文、六映像及完整编译输入/输出、全部方法 ID 与旧 golden、44 份新文档和原进程所有者均核对通过。另两个未列入78份选定源码的编译输入也以完整正文保留并匹配完整来源表。此前数据读取器的两个格式假设错误保留在 adaptation 记录中，没有修改产品或复跑门禁。旧 canary 与新保护区并非全部保留原始缓冲区，不能扩大证据范围。嵌套 E2E 的 180 份原件和两份元数据也完整读回，独立解析真实 ELF、三个编译产物和完整输出、32 份源码正文、57 个既有产物和所有执行身份。[209 完整复核](typed-nested-record/actual209/ROOT-COMPLETE-READBACK.json)；[E2E 完整复核](typed-nested-record/record-e2e/ROOT-COMPLETE-READBACK.json)

### 16.5 F5 原始默认发行完整通过

唯一原始默认发行 job `1a258a9eb4a-e37d-1f737` 已完整通过，耗时 5,789.232440 秒，保持原 21,600 秒预算和 21,630 秒监督上限。四个原始步骤全部执行，未使用较短替代流程。实际完成一次本次源码 cold、两次公开 PEP517 原生构建（选项省略与显式 false）、两次真实安装、安装后重建及逐项产物比较。第二种模式只重新验收本次第一种模式产生的 cold，没有借用此前 formal 或其他活动的 cold。

两次完整 wheel 均为 316,129,396 字节，SHA256 同为 `bb3f1d1a84712de32fdd58c4a08063bca2dbf267b0400848ccf3ea2bc0c88c2d`。每个模式包含 376 个安装成员、369 个命令成员，七组普通/安装后 CLI 对照；合计14组对照、28次真实调用。六个外层进程所有者完成 ECHILD，三个收养后代均正常退出。全9,324文件、600,353,343字节来源表前后相同，原始 commit 和 staged entries 相同；Git index 的 stat cache 字节变化另行保留，不把它隐藏成原始 index 完全相同。

新只读收集器实际用时8.273467秒，原180秒数据预算不变，完整保留73份原件、17,904,309字节以及两份元数据。四个实际 wheel 路径分别完整流式读取两次，共2,529,035,168字节，摘要与物理身份保持一致；wheel 正文本身没有下载到归档，明确保留这一边界。首次输入权限错误及私人修复原件仍然存在。这个结果闭合的是确切 F5 的默认发行流程，不能覆盖仍未通过的 native18 或 Runtime 长链。[默认发行完整原件](F5-default/complete-originals.tar.xz)；[默认发行完整复核](F5-default/ROOT-COMPLETE-READBACK.json)

### 16.6 仍然需要完成的产品和能力

F5 Source12、formal、三组源码门禁和默认发行已取得各自实际通过结果；原native18两次失败保留。AI395的私人Python复制已通过，但其首次只读native18环境核验实际失败：不存在原要求的`/usr/bin/clang-20`，dpkg没有原Clang20及运行库包，实际有效PATH未找到cargo/rustc。十二项计划观察中实际执行八项命令，四项因工具缺失未执行；八个命令所有者及终态所有者均完成回收。这次失败观察没有安装软件或运行正式native18，也未替换Clang22冒充20。后继只读工具调查已完成：已有 Rust stable 1.99.1 的真实工具链文件可经任务专用 PATH 使用，未执行 rustup 代理。现有 Ubuntu 源的模拟解算给出12个新增 LLVM/Clang20 包，均固定为1:20.1.8-2ubuntu8，共139,622,378字节下载量，零升级、零移除；每个包的元数据、摘要与原仓库来源均已记录。固定安装器 v1 随后因审计标签的大写字母被自身记录器拒绝，在任何 Git、sudo、下载或 APT 前失败；原始726,684字节结果保留，不能回填它没有取得的源码封口。仅修正固定标签字符集及新输出身份的 v2 已取得成功终态（job `1a2592eea6c-e37d-207e8`），原900秒外层/720秒root/960秒监督限制不变。此快照尚未完成 v2 两份完整安装报告与包差异的独立读核，也尚未运行后继 readiness；这些必须完成后才可冻结正式 native18。[只读完整调查](F5-native18-AI-adapter/dependencies/readonly-tool-plan-evidence-v1.tar.xz)；[固定修复提案](F5-native18-AI-adapter/dependencies/DEPENDENCY-REPAIR-PROPOSAL-v1.json)只有完整终态、全部来源和产物封口齐备，才能记为产品通过。[实际环境结果](F5-native18-AI-adapter/READINESS-RESULT.json)

匹配Runtime767已经在两台主机物化并完成完整来源复核，尚未自动继承公开73版本的600秒或release资格。其产品执行、发布和长链仍遵循原前置条件。新typed v3正在修改完整 ServiceDiscoveryFrame 与 ServiceInspectionFrame 的实际入口，避免直接 Core JSON 校验绕过原生 typed 导入器。资源记录 v4 则采用独立版本和三个新组件，保留原209项对未来版本的拒绝；41份文档与9个控制已完成静态编写，259方法协议已独立审阅，准备和原生执行尚未取得资格。Agent 的首版替身测试还暴露出真实 Worker 无法绑定多映像 nominal 组的问题，正通过独立 typed profile 修复可构造性；39项 host 控制不能冒充原生接入通过。能力接线、资源/借用复合语义、原生模块组合、匹配新源码cold以及更完整平台产品仍有实际工程缺口。

本次没有把“绝对安全”“任意程序都比Rust/C++快”“所有局域网设备本地运行”当作有限测试可关闭的条目。它们需要分别改写为明确性质、比较条件和支持矩阵。`all_blockers_closed=false`持续有效；没有创建或恢复按小时续研任务，也没有把请求的40小时时长当成已完成时长。[对最初各问题的当前完整回答](CURRENT-ANSWER.zh-CN.md)
