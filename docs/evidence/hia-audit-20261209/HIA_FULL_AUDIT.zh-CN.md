# Hepta / HIA 整仓审计、修复与剩余验收

日期：2026-12-09。本文固定源码身份，分别评价 main、活跃原生候选、此次修复和在线服务。状态会随本次工作实际产生的回执更新；未完成、失败和历史记录均不当作当前通过。

## 一、结论

**HIA 已经具备独立语言和直接机器码后端的实质实现。它适合被描述为面向 Agent 的、带类型和资源语义的抽象汇编语言。现有证据不足以把它称为“整套后端和 runtime 已完全由 HIA 自我闭环、全语言绝对安全、全面快于 Rust/C++、同一套 HIA 源码在所有局域网手机和电脑上完成原生交付”的完成产品。**

这两个判断可以同时成立。独立语言不以“是否完全自举”作为成立条件；一个工具链用 Python 写过参考实现，也不会因此令语言本身变成 Python 的别名。判断直接后端，应查看实际生成 opcode、寄存器编码、分支、重定位和对象文件的路径，以及能否在拒绝 LLVM 路径时运行。判断自我闭环，则要追踪整个构建和交付图、实际执行产物与所有剩余宿主依赖。

本轮已经修复并发布两组可复核代码：

- [Hepta PR #1234](https://github.com/TrillionniumFoundation/Hepta/pull/1234)：发布竞态、通用 word-memory 作者误拒绝、AST 表示兼容、历史来源关系和形式证明文档。
- [hepta-runtime PR #437](https://github.com/TrillionniumFoundation/hepta-runtime/pull/437)：四个 source reader 的 FIFO 替换阻塞、source producer 静默丢失 28 个原输入，以及原验收缺失145个输入的恢复。第二个修复提交 `a8ebc6347bd58747e3c46fe83c5da9da58ce3ec8` 已发布，内容与本地已测试、独立复核的 tree 完全一致。

没有创建每小时续研任务。报告也不声称已经工作满 40 小时或所有 blocker 已关闭。

## 二、审计覆盖、版本与证据标准

| 对象 | 固定 commit | 本轮作用 |
|---|---|---|
| Hepta main | `56a6b17d4a01da4b11ebba547575e9b7981a9600` | 2884 个 tracked files；原源码门、直接后端、参考证明、两次冷启动 |
| hepta-runtime main | `69b34953bc4fd3bedc2170374a993df08c2fad69` | 5349 个 tracked files；实际 Rust MCP 入口及配置边界 |
| Hepta 活跃候选 | `7dffa867f8fa6cea68ecc1eafb373196850c0468` | 9501 个 tracked files；当前 native、A64、形式模型、构建/交付图 |
| runtime 活跃候选 | `6723b0868ae3c8d0a684786b97cc38301e4274c0` | 8021 个 tracked files；当前 native source、注册与公共构建 |
| 已发布 Hepta 修复 | `47515971edf65799448d74604673f65190e43803` | tree `27e5617a651f3353cb30e3ad677ad7a74cbe4e69`；与本地实际测试 tree 完全一致 |
| 已发布 runtime 第一组修复 | `29a186c1758d30e110c8a0c5693eade7b770e207` | tree `a59c93ae87e5de67ec80b1e365b016ebab96fe0f`；8033 个文件 |
| runtime 恢复原控制输入的 source tree | `017523f003465f1bc11d2b35bc7c69d7fe89a39b` | 8033 原文件内容/权限全部不变，新增145个 |
| runtime 第二组修复已发布 | `a8ebc6347bd58747e3c46fe83c5da9da58ce3ec8` | 加24份取证文件后的tree `39bc3cc69da998646aac9ad29126aace5ba5cddc`；共8202文件 |

覆盖方式是整仓文件/Git/声明域清点，加关键实现、调用路径、来源链、原测试和真实执行的重点审计；不是宣称逐行证明所有历史分支。另清点了 984 个 Hepta 分支和 1336 个 runtime 分支，用于发现正在开发的实现并查找原输入，未把这些分支全部合并或逐行审计。

必须分清六类证据：

1. 存在源文件，说明有实现材料。
2. source registry 登记，说明某个构建域包含它。
3. 源码控制通过，说明这些具体控制未发现错误。
4. 固定源码实际构建和执行通过，才资格化对应目标的具体产物。
5. 留存历史回执，只证明其绑定的历史输入和执行范围。
6. 形式证明，证明明确模型、假设和属性内的命题，不自动扩大到运行中的系统。

当前 GitHub Actions 对已发布修复的最近一次观测仍为 queued，不能写成 CI 全绿。完整测试、失败和 blocker 明细见同目录 `HIA_AUDIT_BLOCKERS.json`。

## 三、HIA 是否独立，是否直接产生机器码

### 3.1 独立语言成立

HIA 有版本化 `hia-asm.v1` 语法、独立 typed Core、函数/基本块/显式控制转移、整数和借用 buffer、资源所有权与 effect 规则。汇编文本要先成为完整 Core，并通过 Core admission；不能只靠语法正确就接纳。它不像传统 x86 汇编逐条贴近某一台 CPU：一条带检查的 HIA 操作可能展开成多条机器指令。[汇编语法和作者边界](https://github.com/TrillionniumFoundation/Hepta/blob/47515971edf65799448d74604673f65190e43803/docs/HIA_AGENT_ASSEMBLY.md)

“智能化”对应 Agent 的发现、设计候选、选择显式机器计划、测量和反馈能力，不是 CPU 执行机器码时仍依赖模型。语言语义和确定性发码路径必须能脱离一次模型对话独立复现，否则机器码身份、证明和回滚均无法稳定绑定。

### 3.2 直接后端真实存在

main 直接 x86-64 路径实际生成 opcode、REX、ModRM/SIB、跳转和 ELF 内容。本轮直接后端 57/57 测试通过，包含实际 GCC/ld 调用边界、直接机器指令验证，以及 fresh subprocess 禁止 LLVM 的控制。这里调用外部链接器时，作用是链接目标文件；不能因此误写成 HIA 必须先翻译成 C/Rust/LLVM IR 才发码。

较新候选还有直接 AArch64 指令编码、ELF64 ET_REL、AAPCS64 和 CALL26 重定位，以及 HIA 编写的 A64 编译器/packer。旧结论“只有 x64，没有 ARM 后端/自举”已经过时。[直接 AArch64 参考路径](https://github.com/TrillionniumFoundation/Hepta/blob/7dffa867f8fa6cea68ecc1eafb373196850c0468/docs/HIA_DIRECT_AARCH64_REFERENCE.md)

### 3.3 “不用编译器优化”不等于没有翻译器

可以让 Agent 独占算法、布局、寄存器和指令形式的优化选择；汇编器只检查并执行显式计划。现有 machine-plan v2/v3/v4 已按这个方向实现：

- v2：函数/基本块排列、对齐、明确的立即数形式、固定 scratch register 交换。
- v3：真实 SSA scalar 到五个 callee-saved register 的赋值，独立重新计算活跃区间和干涉；可选 scalar CMOV。
- v4：满足全函数 leaf/opcode 限制后使用 r8/r9，并保持原 v3 行为。

这些选择会改变实际机器码，但 backend 不做盈利性搜索。当前仍预留旧 scalar stack slots，并不等同于已实现 frame compaction。该系统依然要执行 parsing、验证、ABI lowering、编码、重定位和链接；它们是确定性翻译工作，名称叫 assembler 还是 compiler 都不能免除正确性责任。[显式机器计划](https://github.com/TrillionniumFoundation/Hepta/blob/47515971edf65799448d74604673f65190e43803/docs/HIA_AGENT_MACHINE_PLANS.md)

## 四、是否已经能够用 HIA 写完自身整套后端/core

### 4.1 有实际的有界自举，不能把它否定为“只是解释执行”

本轮 main 冷启动在本地与独立 desktop 均实际完成 B1/B2/B3 和 M1/M2/M3 的六次编译调用。B1=B2=B3 的镜像为 673413 字节，SHA256：

`bfd603dd2b40974d2083b567b4295fb3975938da8435dd636514fc197c485de0`

M1 与 M2 不同，M2=M3；两台机器得到相同对应镜像。这是固定输入、有限 profile 下的真实固定点与源码变化见证。不能把六次编译完成冒充整个冷验收完成：两次完整 owner 最终均超时失败。

独立 desktop 的六次原生编译合计约 6.45 秒，主要时间消耗在前置参考计算、验证和归档。完整 owner 在 182.7595 秒结束，仅形成 6/38 个完整 phase receipt；本地另一次为 180.3046 秒失败。失败日志与清理回执均保留，没有增加原 180+3 秒预算。

### 4.2 “没有 Python 产品输入”与“HIA 写完全部核心”不同

较新 v96 native 产品域的 1910 个输入中，1448 个是 `.hepta`，181 个是 `.S`，产品域内没有 `.py`。这是实质性的 native 进展。

但这 181 个汇编源共 1871833 字节；其中有实质性控制/数据流，例如超过六万字节的 `hia_core_edit_build_object.S`。不能把它们全部称为几行 syscall stubs。仓库中的参考 Python、构建作者、测试和历史留存也须按用途区分，不能单纯数后缀就宣告完全自举或完全依赖 Python。

当前 compiler profile 仍有明确容量限制，例如 128 functions、8192 instructions、1536 blocks、每函数256 blocks、source/output 1 MiB、16 parameters、6 results 等。有限自举不证明任意 HIA 程序、所有模块和 runtime 的自举闭环。

源码合同继续明确保留 whole-language self-hosted、compiler correctness、native execution sandbox 等强声明为 false。这些限制应作为工程计划的输入，不能通过改 true 或重写历史 receipt 关闭。

### 4.3 完成闭环的实际验收

一个可执行的闭环目标应要求：固定 source commit → 最小明确 seed → 构造 B1/B2/B3 → 相同实际机器码与语义变更负控 → 全部产品成员从同一 source 构建 → 干净环境安装 → CLI/Worker/MCP 实际运行 → 最终加载字节核对 → 独立重建一致。

现在仍需要对本轮 `47515971` 产生 fresh current cold/install/Agent 回执。原 main 的结果、别的机器上的旧成功、单个组件结果都不能替代它。[原生冷启动入口与来源边界](https://github.com/TrillionniumFoundation/Hepta/blob/47515971edf65799448d74604673f65190e43803/docs/HIA_COLD_SOURCE_BOOTSTRAP_ENTRY.md)

## 五、Agent 应如何使用新语言，MCP 是否必要

### 5.1 应当提供可发现契约；仓库已经有真实的 11 个工具

runtime main 的实际 MCP tools 是：

`hia_describe`、`hia_artifact`、`hia_read`、`hia_context`、`hia_inspect`、`hia_candidate`、`hia_verify`、`hia_emit`、`hia_evaluate`、`hia_adopt`、`hia_rollback`。

它们覆盖语法/目录发现、保留输入、冻结上下文、构造候选、验证、发码、测量、采用和回滚。新语言不需要先训练进模型参数才能使用；Agent 可以在首次任务中读取固定版本语法、opcode catalog、类型/资源规则、目标约束、少量可执行例子和结构化诊断。MCP 是方便的标准入口，不是唯一可能的通信协议。

main 的 provider 实际启动管理员固定配置中的 Python Worker，并绑定 worker/backend/catalog 摘要；模型参数不能任意选择 executable/host。较新 runtime 的 native source registry 已登记 38/136 routes，全部11个 HIA tools 都在其中，但98条尚未登记，逐route公开资格和整产品替换标记仍为false。[MCP provider](https://github.com/TrillionniumFoundation/hepta-runtime/blob/29a186c1758d30e110c8a0c5693eade7b770e207/src/mcp/hia_provider.rs)；[native source registry](https://github.com/TrillionniumFoundation/hepta-runtime/blob/29a186c1758d30e110c8a0c5693eade7b770e207/hia/native/runtime_mcp_sources.json)

### 5.2 建议继续沿用现有安全边界

Agent 提交 Core 和显式机器计划；确定性 backend 接纳并生成代码；独立 verifier 对实际最终字节检查；真实 workload 衡量全部成本；只有满足采用规则和 generation/epoch CAS 才切换。模型可以提出更激进优化，不能靠自然语言自称“证明通过”获得执行权限。

上下文应包含目标 ISA/ABI/CPU features、数据形状、允许误差、输入分布、资源上界、设备/网络/能耗条件和原成本预算。未知模型或未来复用成本应保持未知，不能填零令候选显得合算。

“直接机器码后端是 agent 接入位置”可以落实为经检查的候选/plan/emit 接口；不应意味着 Agent 跳过 verifier，直接任意写进程执行页。这不会降低汇编性能上限，反而使优化选择可解释、可追溯。

### 5.3 在线服务与代码库不能混为一谈

本轮在线 discovery 返回的仍是旧 v8 目录与旧 worker/backend 身份，不能据此宣称最新 native 候选已经部署。一条相同 `hia_read` 返回旧失败任务：当时 Python 启动 ENOENT、exit127；今天同一路径已有实际可执行文件。当前观察器又无法从那条旧记录取得完整 durable stream witness，因此保持 unknown/refusal。

这说明“缓存发现可读”“现行源码有实现”“当前任务能重新执行”是三件事。此次没有清理旧 journal、重新发起未知副作用或激活未资格化 native bundle。需要独立的部署身份和 fresh consumer 验收。

## 六、NDU 能否从宏观优化 Agent 行为

可以，且宏观决策比重复一个已知的单标量最小值选择更有可能产生实际收益。适合的动作包括：更换算法/数据布局、批处理、选择执行设备、缓存与常驻、何时编译/证明、何时继续搜索、何时停止或保留 canonical fallback。

main 的 ranking 还经过固定 Rust bridge；较新候选已经把 ranking/响应策略的实质部分迁入 HIA native owner。这个所有权变化是真实的，但不自动证明 NDU 优于强普通策略。

历史相同 scalar selector 实验中，64/64 pairs 选择相同候选，NDU 64/64 都更慢；ordinary complete-call median 约 0.0507015ms，NDU 约 11.865674ms。它限定于记录中的 `55fe9e39` 历史 source/单机/profile，不是当前 HIA port 的测速，也不证明宏观规划没有价值。它排除了“换上 NDU 名字就必然产生信息或收益”的说法。[固定 main 中留存的 scalar 强对照结果](https://github.com/TrillionniumFoundation/Hepta/blob/56a6b17d4a01da4b11ebba547575e9b7981a9600/docs/HIA_NDU_SCALAR_CONTROL_RESULTS_20261108.md)

下一项有意义的实验应固定同一候选池、forecast、任务目标、预算和 tie rule，在真实 prepare/keep/evict/abstain 多步任务中比较强 ordinary controller 与 NDU。计入 model/token、校准、搜索失败、证明、构建、部署、回滚、维护和实际未来使用次数。预注册何时判定获益、无差异或劣化，保留完整负结果。[宏观成本契约](https://github.com/TrillionniumFoundation/Hepta/blob/47515971edf65799448d74604673f65190e43803/docs/HIA_AGENT_MACRO_POLICY.md)

## 七、形式证明、安全性与性能之间的真实关系

### 7.1 项目有真实 verifier，作用范围必须按属性陈述

Safe Core 独立消费 supplied Core、object 和 final ELF，重新解码机器指令，不只是比较 producer 自己生成的哈希。主要义务是调用契约非空，以及不存在内存逃逸、ABI破坏、无终结结果、Core与最终机器码在返回/abort/调用者内存上的差异。

当前 v1–v6 共同边界包括一个 primitive function、一个 scalar result、至多16无环blocks/64operations、至多一个borrowed buffer、至多六个ABI words、Linux x86-64 SysV/ELF。新版本扩展了 unsigned/signed arithmetic 与 casts；一般 call、loop、allocator、concurrency 和所有平台不在这套完整证明内。[机器码验证范围](https://github.com/TrillionniumFoundation/Hepta/blob/47515971edf65799448d74604673f65190e43803/docs/HIA_SAFE_CORE_MACHINE_VALIDATION.md)

### 7.2 本轮真的执行了 Lean 内核检查

固定 Lean 4.19.0 对七个模型、114个定理完成实际 kernel replay；修改 capability kind 的负控被内核拒绝，原公理允许列表保留。这闭合了“只是列了 theorem 名字、没有实际内核重放”的证据缺口。

但这些是抽象模型。执行中的 HIA verifier、native CNF solver、Core-to-formula、ISA/ELF/ABI model、loader 与被证明模型之间的实现对应关系还没有完整证明。当前 native UNSAT verdict 仍在可信基础中；SAT witness 的回放并不能替代 UNSAT 证书。

可行下一步是让搜索器输出 CNF 不可满足证书，由小而独立的 checker 核验；再证明 Core→公式→CNF 与实际ISA/最终加载字节的对应关系。Lean 已有 LRAT checker 的 soundness 定理可供设计参考，但简单使用某个编译执行的检查器并不消除其自身实现信任。[Lean 证明验证](https://lean-lang.org/doc/reference/latest/ValidatingProofs/)；[Lean LRAT checker](https://lean-lang.org/doc/api/Std/Tactic/BVDecide/LRAT/Checker.html)

### 7.3 能够在特定属性上超过 Rust，不能承诺无条件绝对安全

Rust safe code 不保证功能正确、无死锁、无资源泄漏或永远终止。若 HIA 对某个明确函数证明了功能正确性、资源界、整数行为和最终机器码对应关系，它能提供超出普通 Rust 类型系统的具体保证。比较应写出性质与适用域，不能只贴“更安全”标签。[Rust 对安全代码允许行为的说明](https://doc.rust-lang.org/reference/behavior-not-considered-unsafe.html)

HIA 仍依赖准确规格、可信硬件/OS边界、调用者满足前置条件、外部指针有效性、正确 loader 等假设。形式证明可以证明一份错误规格被正确实现；模型外的系统错误也不会凭空消失。成熟的形式验证系统同样明确列出硬件和环境假设。[seL4 验证假设](https://www.sel4.systems/Verification/assumptions.html)

“规避编译器黑盒”的可实现方向是减少对复杂优化器的信任，并对它的最终输出独立验证。把复杂决策移给 Agent 后，Agent 本身也属于不受信任的 producer；正因为不信它，才需要可独立检查的证明和测量。改名为汇编器不会取消发码器可能有 bug 的事实。

### 7.4 离线证明可以与高速执行兼容，但汇编不保证最快

证明成本可以发生在构建/采用阶段，成功后机器码执行无需解释器。因此对可证明消除的检查，可以实现低运行开销。若属性还无法静态证明，就必须保留检查、限制程序或拒绝；不能同时删除检查和声称同样安全。

现有机器计划没有实现通用全局优化器。Agent 可以根据真实 workload 生成并选择更佳算法和计划，但所有程序、设备、输入都全面超过优化后的 C++/Rust，是不成立的普遍承诺。两个系统生成相同机器码时不会出现语言名称造成的速度差。

仓库保留的历史 affine(u8) 实验在 GCC14.2 `-O3 -flto`、31paired rounds 下，四种 HIA 版本耗时约为 C++ 的1.95–2.06倍；C++是短LEA+RET，HIA包含公共ABI适配和内部调用。它是实际反例，限定旧source，不是当前版本排名；没有同项 Rust 数字。

下一步需要对当前同一提交的 direct scalar ABI、frame/stack消除、显式融合与实际向量路径，分别验证语义，再做同硬件、同输入、随机交错的 Rust/C++/HIA 端到端基准。给编译器足够优化参数，并完整计入构建、验证、首次部署与steady-state，才能判断什么任务值得采用。

## 八、跨平台与局域网全部设备

| 目标 | 代码或执行证据 | 尚未完成的当前资格 |
|---|---|---|
| Linux x86-64 | 直接发码、有限自举、native构建/observer、实际MCP契约 | 本轮修复commit整套cold/install/freshAgent |
| Linux AArch64 | 直接A64/ELF/AAPCS64、34场景、仿真与原调用控制 | 全产品目标observer、安装、验证、MCP |
| Android ARM64 | 历史真实手机compactcompiler/packer自举与Core执行 | 当前同源全cold180+3、compactCoreJSON、installedMCP |
| macOS ARM64 | native Mach-O admission 留存实机证据，本轮独立核验archive | fullcold、安装和整套nativedelivery |
| Windows / iOS | 本轮未见对应完整现行交付和实机验收链 | ABI、对象格式、宿主接口、加载权限、签名和部署验收 |
| GPU / NPU | 另需设备API、驱动、内存/异步模型 | 不能从CPU后端存在推导为支持所有加速器 |

Android 历史 compact profile 的 compiler 是974184bytes，wrapped executable975696bytes，记录33次物理bootstrap、12负控、另16次encoder mutation/restoration，以及34个场景的354positivecalls/25traps/2negatives。该证据必须保留历史source身份；本轮没有重新执行那组手机campaign。[A64 compact profile](https://github.com/TrillionniumFoundation/Hepta/blob/7dffa867f8fa6cea68ecc1eafb373196850c0468/docs/HIA_AARCH64_COMPACT_PROFILE.md)

Darwin 留存核验本轮4/4通过，核对6198buffercases与7CLI结果，保留首次SDK失败。执行核验的宿主是Linux；不能称为本轮Mac实机通过。最新对三个配置host的只读hardware_snapshot调用均超时，也不能据此推断它们的架构、认定手机缺失或给予平台资格。

**一份 HIA 源码跨平台是合理目标；一份 x86 机器码无条件运行在所有 ARM 手机上不是。** 要定义共同可移植Core和每目标lowering/ABI/capability profile，在目标上构建不同机器码。局域网负责发现和通信，不能替代目标的执行权限、系统服务和生命周期。

iOS 对可执行代码的签名和动态可执行内存有平台限制；Android 官方也要求慎用动态代码加载，并说明某些远程加载形式与GooglePlay政策冲突。这些是部署架构约束，不能靠直接输出机器码跳过。[Apple代码签名](https://support.apple.com/guide/security/app-code-signing-process-sec7c917bf14/web)；[Apple运行时安全](https://support.apple.com/en-sg/guide/security/sec15bfe098e/web)；[Android动态代码加载](https://developer.android.com/privacy-and-security/risks/dynamic-code-loading)

现实交付应允许部分设备仅作为授权RPC客户端，或运行预签名/AOT内核；真正本地动态生成执行则仅在目标平台明确允许的环境进行。必须让用户知道在哪个设备实际计算，不能把远端代执行称为该手机原生支持。

## 九、本轮已经修复的具体阻塞

### 9.1 Hepta wheel 发布竞态

原发布逻辑可覆盖既有结果，且存在symlink/部分写入暴露风险。新增真实文件系统负控中，前五项在旧代码3失败、2通过。修复使用同文件系统私有staging、fsync、非覆盖hard-link发布，以及绑定descriptor的O_NOFOLLOW/O_NONBLOCK内容/inode复核。九项原新增控制全部通过，另四项独立复核通过。

失败清理会核inode后unlink；这不是原子“仅删除同inode”的系统调用，也不是抵挡任意同uid攻击者的sandbox。报告不作这种超额承诺。

### 9.2 word-memory 作者及 AST 兼容

通用word-memory作者原来误要求discovery专用六helper全存在，导致合法A64准备报错。现在只有六个专用helper的完整AST全部匹配时，才整组选择其专用inline实现；其他情况将该专用helper选择表置空，使用普通generic调用。generic源码可以只有部分helper或使用不同AST，并不因此被拒绝；严格默认路线不变。另固定Python3.12/3.13+的AST空列表表示差异，保持原AST/table pins和已发布HIA字节。65项原discovery/history及21项原A64控制通过；后者含1964returningcalls和317expectedtraps。

### 9.3 来源关系与证明文档

四条current→historical关系原来陈旧。修复保留原16项完整域、其余12行及原Git源字节，并修正依赖的迁移/wheel历史读取。独立复核通过，未靠重新标记旧资格迁移到新源码。形式README同时补上native HIA solver/projection与Python/Z3 reference两条实际可信边界。

### 9.4 runtime 四个读入器 FIFO 竞态

原代码lstat后重新按路径read_bytes，真实替换成无writer FIFO后会阻塞，读后检查永远到不了。四条路径均复现超过3秒外部期限。修复改用不跟随symlink、非阻塞descriptor capture，读前后比较dev/ino/mode/nlink/size/mtime/ctime，按原size+1限制读取并始终关闭fd。新6controls通过；独立12项迟到替换/同inode改写负控全部拒绝且无fd泄漏。

### 9.5 runtime source producer 静默丢失28项

原manifest登记2609个sources，正常producer却只再生2581个。核对28个遗漏项与原Git/manifest后补全live relation，保留全部原2609并加入3个修复输入，共2612；未改producer逻辑，只更新真实map身份。原verify_current和外部作者8项均通过。

### 9.6 原验收缺失145个输入

进一步恢复了原prepare、migration固定输入、workflow投影、catalog/control、native graph、SSH与fixtures。总新增16196886bytes；原8033文件的Gitblob和mode逐项不变。125个native/control实物另作独立完整复核。

其中106项绑定可取得的原b93来源；固定migration/SSH/fixture按原硬pins恢复；3wrapper由原producer完整再派生；两项缺少独立2004原来源的reader/control明确标为新的45donor authority。没有把取不到的2004整树身份写成已证明。

最终同一source tree原95current tests、70prepare tests、6capture tests的断言全部通过并退出0。原archive_controls CI job有300秒门槛，覆盖70项之外的多组控制；本机这70项单独耗时422.637秒，已超过整job门槛，不能称为完整CI时限通过。该job使用Ubuntu24.04系统Python；缺失输入已修复，整个原job及原时限仍待验收，另一个Python3.14profile不能混算。prepare/registry/migration/README按原producer对修复后source tuple再生，原逆变换、false资格标记和原生产门槛保留。它关闭缺失控制输入的阻塞，不替代原公共imagegraph整图构建、完整cold和安装执行。

恢复的逐文件来源、终态日志和独立审查见[已发布 metadata restoration](https://github.com/TrillionniumFoundation/hepta-runtime/blob/a8ebc6347bd58747e3c46fe83c5da9da58ce3ec8/docs/evidence/hia-audit-20261209/metadata-restoration/README.md)。

## 十、测试结果与仍然开放的门槛

| 检查 | 实际结果 | 不能由此推出 |
|---|---|---|
| main原sourcegate | 538PASS/1FAIL/0skip，共539；失败仅固定CLI的Python版本不符 | main完整门通过 |
| main直接后端 | 57/57PASS | 全语言正确性 |
| 合并Hepta修复严格门 | 42/42PASS，无skip | 当前完整冷启动/安装通过 |
| 原discovery/history | 65/65PASS | 全仓作者均已形式证明 |
| 原A64controls | 21/21PASS | 本轮真实手机验收 |
| main SafeCore | 67/67PASS | 任意HIA/任意ISA绝对安全 |
| candidate SafeCore严格门 | 92PASS、15skip；严格exit1 | nativeproof门通过 |
| v3–v5 unsigned补充 | 44/44PASS | 缺失nativehelper可豁免 |
| Lean模型 | 7models/114theorems真实内核通过，changed-kind负控拒绝 | 实现/ISA/全语言对应关系已证明 |
| runtime sourcecapture | 6/6PASS | 恶意OS/文件系统sandbox |
| runtime原external authors | 8/8PASS | 原公共imagegraph/currentinstall通过 |
| runtime补链后current/prepare | 95/95与70/70断言PASS；prepare422.637s超过原300s CI预算 | 原CI时限通过或整runtime已替换 |
| Darwin留存核验 | 4/4PASS | 当前Mac上整产品执行 |
| main本地/desktop完整cold | 两次FAIL/QUALIFICATION_TIMEOUT | 六次编译成功即可代表整个门通过 |
| GitHub Actions | 最近观测queued | CI已通过 |

这些测试的作用域不同，不能简单加总成“全仓N项全部通过”。初始失败、依赖问题、skip和最后修复重跑各自保留。

## 十一、后续工作顺序与关闭条件

### P0：同一源码的实际交付闭环

先完成当前475真实Git源码获取与全树核验，再跑原nativecold、原安装、CLI/Worker/MCP和freshAgent；runtime的145输入修复发布后运行原current公共构建图与安装生命周期。保持180+3、原archive_controls整job300秒、原adapter和hosted时间界，不复制旧seed，不降低负控或域计数。当前远端源码第一遍/第二遍结束后已有9329/9333个唯一blob通过hash核验；原捕获job明确失败，正在独立恢复4个精确缺项。完整真实Git tree/HEAD/clean验证完成后才能启动当前nativecold，不能拿部分源码当完整身份。

关闭条件是所有必需阶段同源、无skip、实际加载字节绑定、完整失败/清理记录和独立freshconsumer通过；docs true、组件receipt或source tests不是关闭条件。

### P1：把“整套HIA core”拆成明确构建域

对剩余181个.S成员逐项说明最小ABI/OS原语与可迁入HIA逻辑，迁移实质控制流，并验证编译器、packer/linker、verifier、artifact/persistence、job owner和工具frontends的整个可达图。每次迁移都比较真实产物/语义和原负控。

关闭条件是声明的产品域确实由对应HIA源码闭环构建，所有保留宿主原语明确列入可信基础；不能用“零.py”替代该检查。

### P2：缩小验证可信基础并扩大可证明程序

优先补UNSAT独立证书checker和Core→公式→CNF→ISA/ELF/loader对应关系；再分别扩一般call/loop/资源/并发与A64。各profile有独立能力声明、拒绝边界和反例，不把unknown转换为verified。

关闭条件是具体实现和具体性质的可检查证明；“绝对安全”必须改成可评估规格、前置条件、目标和环境假设，才有工程上诚实的验收标准。

### P3：性能与NDU真实净收益

先做当前机器码的ABI、寄存器、frame和显式融合优化；保留canonical fallback。对Rust/C++建立等语义、同优化强度、同硬件基线；NDU宏观实验固定相同信息和预算，计入全成本。

关闭条件是预先定义工作负载上的可复现收益及置信区间、无语义回退、所有失败尝试成本入账；不存在全程序普遍最快的合理门槛。

### P4：逐目标交付与局域网能力协商

每目标完成observer、loader/签名/安装、ABI/系统接口、verifier和真实设备矩阵。先Linuxx64与Linux/AndroidA64，再Darwin、Windows及允许的iOS交付形式。能力协商必须明确目标支持何种Core/profile、哪些操作只能远端执行。

关闭条件是每个公开支持的目标都有当前源码和真实设备回执；一个手机型号或macOS admission组件不能代表所有设备。

---

完整raw cold取证包另存为 `main-local-cold-complete.tar.gz`，SHA256 `4bc8890f3566b64b8e0d861a2fdfc3d31a6a8f1aead2cdda4a1dae58b28bc5ca`，4693项归档成员均逐内容/权限/链接核验。它保留的是本轮本地main完整失败取证，不冒充当前native候选成功。
