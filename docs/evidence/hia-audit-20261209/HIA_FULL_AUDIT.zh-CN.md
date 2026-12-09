# Hepta / HIA 整仓审计、修复与剩余验收

日期：2026-12-09。本文固定源码身份，分别评价 main、活跃原生候选、此次修复和在线服务。状态会随本次工作实际产生的回执更新；未完成、失败和历史记录均不当作当前通过。

## 一、结论

**HIA 已经具备独立语言和直接机器码后端的实质实现。它适合被描述为面向 Agent 的、带类型和资源语义的抽象汇编语言。现有证据不足以把它称为“整套后端和 runtime 已完全由 HIA 自我闭环、全语言绝对安全、全面快于 Rust/C++、同一套 HIA 源码在所有局域网手机和电脑上完成原生交付”的完成产品。**

这两个判断可以同时成立。独立语言不以“是否完全自举”作为成立条件；一个工具链用 Python 写过参考实现，也不会因此令语言本身变成 Python 的别名。判断直接后端，应查看实际生成 opcode、寄存器编码、分支、重定位和对象文件的路径，以及能否在拒绝 LLVM 路径时运行。判断自我闭环，则要追踪整个构建和交付图、实际执行产物与所有剩余宿主依赖。

本轮已经通过两个 PR 连续发布多次可复核修复：

- [Hepta PR #1234](https://github.com/TrillionniumFoundation/Hepta/pull/1234)：发布竞态、通用 word-memory 作者误拒绝、AST 表示兼容、历史来源关系和形式证明文档；随后重新构造当前前端收据并再生完整 v96 语言覆盖清单。随后修复准入读取竞态并分开当前图与历史原测试域。最新提交为 `7479a34c3d33eb8dca133400d8fe962d68ebf4d5`。
- [hepta-runtime PR #437](https://github.com/TrillionniumFoundation/hepta-runtime/pull/437)：先修复四个 source reader 的 FIFO 替换阻塞、source producer 静默丢失 28 个原输入并恢复原验收缺失的145个输入；随后再复现并修复第五个公共源码 producer 的同类竞态。最新提交 `a7b23862c0ba25b399dc89c9a03e70f127215eba` 与本地已测试、独立复核的 tree 完全一致。

没有创建每小时续研任务。报告也不声称已经工作满 40 小时或所有 blocker 已关闭。

## 二、审计覆盖、版本与证据标准

| 对象 | 固定 commit | 本轮作用 |
|---|---|---|
| Hepta main | `56a6b17d4a01da4b11ebba547575e9b7981a9600` | 2884 个 tracked files；原源码门、直接后端、参考证明、两次冷启动 |
| hepta-runtime main | `69b34953bc4fd3bedc2170374a993df08c2fad69` | 5349 个 tracked files；实际 Rust MCP 入口及配置边界 |
| Hepta 活跃候选 | `7dffa867f8fa6cea68ecc1eafb373196850c0468` | 9501 个 tracked files；当前 native、A64、形式模型、构建/交付图 |
| runtime 活跃候选 | `6723b0868ae3c8d0a684786b97cc38301e4274c0` | 8021 个 tracked files；当前 native source、注册与公共构建 |
| 已发布 Hepta 第一组修复 | `47515971edf65799448d74604673f65190e43803` | tree `27e5617a651f3353cb30e3ad677ad7a74cbe4e69`；9516个文件 |
| 已发布 Hepta 元数据修复 | `5f3b526cc095e6ca6b31d81b1afeced6d9f06360` | tree `56d2fbf2df051ebed6a675c0009d7ed5f4ba1fcd`；9522个文件；真实Git全树/权限/单链接核验通过 |
| 已发布 Hepta 输入及来源门修复 | `7479a34c3d33eb8dca133400d8fe962d68ebf4d5` | tree `bb393fd4fa83a61a3da7af123c30ab76043ff833`；9536文件；直接parent5f3；17-file delta与实际发布后原预检通过 |
| 已发布 runtime 第一组修复 | `29a186c1758d30e110c8a0c5693eade7b770e207` | tree `a59c93ae87e5de67ec80b1e365b016ebab96fe0f`；8033 个文件 |
| runtime 恢复原控制输入的 source tree | `017523f003465f1bc11d2b35bc7c69d7fe89a39b` | 8033 原文件内容/权限全部不变，新增145个 |
| runtime 第二组修复已发布 | `a8ebc6347bd58747e3c46fe83c5da9da58ce3ec8` | 加24份取证文件后的tree `39bc3cc69da998646aac9ad29126aace5ba5cddc`；共8202文件 |
| runtime 第五读入器修复已发布 | `a7b23862c0ba25b399dc89c9a03e70f127215eba` | tree `834a606fc915f087e9bd265275bfc8da626f3fde`；7个原source文件变化、14份域外证据，共8216文件 |

覆盖方式是整仓文件/Git/声明域清点，加关键实现、调用路径、来源链、原测试和真实执行的重点审计；不是宣称逐行证明所有历史分支。另清点了 984 个 Hepta 分支和 1336 个 runtime 分支，用于发现正在开发的实现并查找原输入，未把这些分支全部合并或逐行审计。

必须分清六类证据：

1. 存在源文件，说明有实现材料。
2. source registry 登记，说明某个构建域包含它。
3. 源码控制通过，说明这些具体控制未发现错误。
4. 固定源码实际构建和执行通过，才资格化对应目标的具体产物。
5. 留存历史回执，只证明其绑定的历史输入和执行范围。
6. 形式证明，证明明确模型、假设和属性内的命题，不自动扩大到运行中的系统。

最新一次 GitHub Actions 查询未返回 Hepta `7479a34c` 的pull_request workflow run；runtime `a7b23862` 的顶层 Runtime CI 已终态cancelled。此前5f3的queued和a7的in_progress保留为较早观察，不能写成 CI 全绿。下文300秒 `archive_controls` 来自 `hia/.github/workflows/hia-runtime-native.yml` 的继承工作流，位置不是本仓顶层 `.github/workflows`，不能把其独立重放冒充已激活的 GitHub job。完整测试、失败和 blocker 明细见同目录 `HIA_AUDIT_BLOCKERS.json`。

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

当前修复提交 `5f3b526cc095e6ca6b31d81b1afeced6d9f06360` 又取得了更强的实际证据：原v96完整native cold回执为`NATIVE_COLD_SELFHOST_REPLAY_PASS`，60/60阶段封存、exit0且完成清理，14/14检查通过，19类程序的original与modified两套均通过。原qualification180秒和cleanup3秒保持；该cold回执记录nested96.667100795秒、cleanup0.019344095秒、wall116.679607897秒。外层native coordinator连同另有预算的bootstrap共190.305323208秒，不能把它省略成“全部构建只花116秒”。

实际B1=B2=B3均为646696字节，SHA256 `cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03`；M1为`89625c9a2f2157c24a6b9ce22321242b35cb21ecad0717dd8e539dd467e3f736`，M2=M3为`d502d1e0f5f913f53c202e74ce936c2139349bd3310ff912a07a836a57bfcc55`。原独立`compiler_from_cold_report`及`read_cold_build_inputs`接纳了实际产物和1911项来源，前后真实Git HEAD/tree/clean一致。observer的实际exec trace也通过，完整trace为11554958字节。[同目录精确冷启动回执摘要](CURRENT_NATIVE_COLD_5F3.json)

这一结果关闭了该固定源码、该Linux x86-64 profile的完整冷启动门，479890个已观测节点全部保留。匹配同一5f3及B3的原107项严格门随后也零skip通过，范围见7.1。全安装和fresh Agent仍是独立门槛，后续7479必须取得自己的完整新回执。

### 4.2 “没有 Python 产品输入”与“HIA 写完全部核心”不同

较新 v96 native 产品域的 1910 个输入中，1448 个是 `.hepta`，181 个是 `.S`，产品域内没有 `.py`。这是实质性的 native 进展。

但这 181 个汇编源共 1871833 字节；其中有实质性控制/数据流，例如超过六万字节的 `hia_core_edit_build_object.S`。不能把它们全部称为几行 syscall stubs。仓库中的参考 Python、构建作者、测试和历史留存也须按用途区分，不能单纯数后缀就宣告完全自举或完全依赖 Python。

当前 compiler profile 仍有明确容量限制，例如 128 functions、8192 instructions、1536 blocks、每函数256 blocks、source/output 1 MiB、16 parameters、6 results 等。有限自举不证明任意 HIA 程序、所有模块和 runtime 的自举闭环。

源码合同继续明确保留 whole-language self-hosted、compiler correctness、native execution sandbox 等强声明为 false。这些限制应作为工程计划的输入，不能通过改 true 或重写历史 receipt 关闭。

### 4.3 完成闭环的实际验收

一个可执行的闭环目标应要求：固定 source commit → 最小明确 seed → 构造 B1/B2/B3 → 相同实际机器码与语义变更负控 → 全部产品成员从同一 source 构建 → 干净环境安装 → CLI/Worker/MCP 实际运行 → 最终加载字节核对 → 独立重建一致。

本轮 `47515971` 的完整真实源码已经取得；fresh cold 在前端来源预检中拒绝旧 selfhost pin，尚未进入原生执行阶段。按原流程重构元数据后已发布 `5f3b526c`，其真实源码、原预检和独立主机的完整cold均已通过。进一步安装前置门发现旧source-compiler测试绑定与当前u64 successor输入域不一致，已用原严格正逆变换保留两个完整scope并整合发布7479。仍须取得同一新源码的install/Agent回执；原main的结果、别的机器上的旧成功、单个组件结果均不能替代。[原生冷启动入口与来源边界](https://github.com/TrillionniumFoundation/Hepta/blob/47515971edf65799448d74604673f65190e43803/docs/HIA_COLD_SOURCE_BOOTSTRAP_ENTRY.md)

## 五、Agent 应如何使用新语言，MCP 是否必要

### 5.1 应当提供可发现契约；仓库已经有真实的 11 个工具

runtime main 的实际 MCP tools 是：

`hia_describe`、`hia_artifact`、`hia_read`、`hia_context`、`hia_inspect`、`hia_candidate`、`hia_verify`、`hia_emit`、`hia_evaluate`、`hia_adopt`、`hia_rollback`。

它们覆盖语法/目录发现、保留输入、冻结上下文、构造候选、验证、发码、测量、采用和回滚。新语言不需要先训练进模型参数才能使用；Agent 可以在首次任务中读取固定版本语法、opcode catalog、类型/资源规则、目标约束、少量可执行例子和结构化诊断。MCP 是方便的标准入口，不是唯一可能的通信协议。

main 的 provider 实际启动管理员固定配置中的 Python Worker，并绑定 worker/backend/catalog 摘要；模型参数不能任意选择 executable/host。较新 runtime 的 native source registry 已登记 38/136 routes，全部11个 HIA tools 都在其中，但98条尚未登记，逐route公开资格和整产品替换标记仍为false。[MCP provider](https://github.com/TrillionniumFoundation/hepta-runtime/blob/29a186c1758d30e110c8a0c5693eade7b770e207/src/mcp/hia_provider.rs)；[native source registry](https://github.com/TrillionniumFoundation/hepta-runtime/blob/29a186c1758d30e110c8a0c5693eade7b770e207/hia/native/runtime_mcp_sources.json)

### 5.2 建议继续沿用现有安全边界

Agent 提交 Core 和显式机器计划；确定性 backend 接纳并生成代码；独立 verifier 对实际最终字节检查；真实 workload 衡量全部成本；只有满足采用规则和 generation/epoch CAS 才切换。模型可以提出更激进优化，不能靠自然语言自称“证明通过”获得执行权限。

上下文应包含目标 ISA/ABI/CPU features、数据形状、允许误差、输入分布、资源上界、设备/网络/能耗条件和原成本预算。未知模型或未来复用成本应保持未知，不能填零令候选显得合算。

“直接机器码后端是 agent 接入位置”可以落实为经检查的候选/plan/emit 接口；不应意味着 Agent 跳过 verifier，直接任意写进程执行页。该接口不要求解释执行，也使优化选择可追溯；具体性能仍受可证明profile、ABI和保留检查约束。

### 5.3 在线服务与代码库不能混为一谈

本轮在线 discovery 返回的仍是旧 v8 目录与旧 worker/backend 身份，不能据此宣称最新 native 候选已经部署。一条相同 `hia_read` 返回旧失败任务：当时 Python 启动 ENOENT、exit127；今天同一路径已有实际可执行文件。当前观察器又无法从那条旧记录取得完整 durable stream witness，因此保持 unknown/refusal。

这说明“缓存发现可读”“现行源码有实现”“当前任务能重新执行”是三件事。此次没有清理旧 journal、重新发起未知副作用或激活未资格化 native bundle。需要独立的部署身份和 fresh consumer 验收。

## 六、NDU 能否从宏观优化 Agent 行为

可以，且宏观决策比重复一个已知的单标量最小值选择更有可能产生实际收益。适合的动作包括：更换算法/数据布局、批处理、选择执行设备、缓存与常驻、何时编译/证明、何时继续搜索、何时停止或保留 canonical fallback。

main 的 ranking 还经过固定 Rust bridge；较新候选已经把 ranking/响应策略的实质部分迁入 HIA native owner。这个所有权变化是真实的，但不自动证明 NDU 优于强普通策略。当前文档明确将旧advise_macro/advise_ordinary sidecars与provider campaigns视为退休的研究路线；native ranking owner和成本ledger不表示完整宏观controller已成为原生安装入口。

历史相同 scalar selector 实验中，64/64 pairs 选择相同候选，NDU 64/64 都更慢；ordinary complete-call median 约 0.0507015ms，NDU 约 11.865674ms。它限定于记录中的 `55fe9e39` 历史 source/单机/profile，不是当前 HIA port 的测速，也不证明宏观规划没有价值。它排除了“换上 NDU 名字就必然产生信息或收益”的说法。[固定 main 中留存的 scalar 强对照结果](https://github.com/TrillionniumFoundation/Hepta/blob/56a6b17d4a01da4b11ebba547575e9b7981a9600/docs/HIA_NDU_SCALAR_CONTROL_RESULTS_20261108.md)

下一项有意义的实验应固定同一候选池、forecast、任务目标、预算和 tie rule，在真实 prepare/keep/evict/abstain 多步任务中比较强 ordinary controller 与 NDU。计入 model/token、校准、搜索失败、证明、构建、部署、回滚、维护和实际未来使用次数。预注册何时判定获益、无差异或劣化，保留完整负结果。[宏观成本契约](https://github.com/TrillionniumFoundation/Hepta/blob/47515971edf65799448d74604673f65190e43803/docs/HIA_AGENT_MACRO_POLICY.md)

## 七、形式证明、安全性与性能之间的真实关系

### 7.1 项目有真实 verifier，作用范围必须按属性陈述

Safe Core 独立消费 supplied Core、object 和 final ELF，重新解码机器指令，不只是比较 producer 自己生成的哈希。主要义务是调用契约非空，以及不存在内存逃逸、ABI破坏、无终结结果、Core与最终机器码在返回/abort/调用者内存上的差异。

当前 v1–v6 共同边界包括一个 primitive function、一个 scalar result、至多16无环blocks/64operations、至多一个borrowed buffer、至多六个ABI words、Linux x86-64 SysV/ELF。新版本扩展了 unsigned/signed arithmetic 与 casts；一般 call、loop、allocator、concurrency 和所有平台不在这套完整证明内。[机器码验证范围](https://github.com/TrillionniumFoundation/Hepta/blob/47515971edf65799448d74604673f65190e43803/docs/HIA_SAFE_CORE_MACHINE_VALIDATION.md)

固定5f3已用接纳的当前cold/B3实际构造匹配native decoder和CNF helper。官方Z3 4.15.4.0 wheel完成38块逐fd捕获、整包SHA一致和隔离安装/import后，原七模块107项strict runner全部PASS、零skip，测试用时55.230秒，外层57.537871727秒；源码HEAD/tree/clean和cold/helper/manifest pins前后一致。此前7d的92PASS/15skip严格FAIL保留；缺失helper的15项此次实际执行。107项包含hosted reference和身份控制，不能统称为107个原生形式证明，更不授予verifier/solver实现、全语言或整安装正确性。[固定5f3摘要](MATCHING_SAFECORE_5F3.json)；[完整107项日志](MATCHING_SAFECORE_5F3.strict107.log)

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

仓库保留的历史 affine(u8) 实验在 GCC14.2 `-O3 -flto`、31paired rounds 下，四种 HIA 版本耗时约为 C++ 的1.95–2.06倍；C++是短LEA+RET，HIA包含公共ABI适配和内部调用。它是实际反例，限定旧source，不是当前版本排名；没有同项 Rust 数字。[固定main中留存的affine ABI基准与原source](https://github.com/TrillionniumFoundation/Hepta/blob/56a6b17d4a01da4b11ebba547575e9b7981a9600/docs/evidence/hia-audit-20261206/affine-abi-benchmark/README.zh-CN.md)

下一步需要对当前同一提交的 direct scalar ABI、frame/stack消除、显式融合与实际向量路径，分别验证语义，再做同硬件、同输入、随机交错的 Rust/C++/HIA 端到端基准。给编译器足够优化参数，并完整计入构建、验证、首次部署与steady-state，才能判断什么任务值得采用。

## 八、跨平台与局域网全部设备

| 目标 | 代码或执行证据 | 尚未完成的当前资格 |
|---|---|---|
| Linux x86-64 | 直接发码、有限自举；固定5f3完整cold与匹配107严格门PASS | 新7479同源cold/install/freshAgent及最终加载证明 |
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

最终同一source tree原95current tests、70prepare tests、6capture tests的断言全部通过并退出0。继承的archive_controls工作流规定整job300秒，包含checkout及70项之外的多组控制；本机这70项单独耗时422.637秒，已经超过整job预算。该recipe使用Ubuntu24.04系统Python，位于hia/.github/workflows下，并不是当前顶层激活的GitHub job。缺失输入已修复，整个原recipe及原时限仍待验收，另一个Python3.14profile不能混算。prepare/registry/migration/README按原producer对修复后source tuple再生，原逆变换、false资格标记和原生产门槛保留。它关闭缺失控制输入的阻塞，不替代原公共imagegraph整图构建、完整cold和安装执行。

恢复的逐文件来源、终态日志和独立审查见[已发布 metadata restoration](https://github.com/TrillionniumFoundation/hepta-runtime/blob/a8ebc6347bd58747e3c46fe83c5da9da58ce3ec8/docs/evidence/hia-audit-20261209/metadata-restoration/README.md)。

### 9.7 第五个公共源码 producer 的 FIFO 竞态

进一步沿原调用图找到 `hia/scripts/hia_native_public_source.py:checked()` 的独立读入边界。两个独立负控都复现了 stat→按路径read_bytes 时被替换成FIFO而阻塞。已发布的 `a7b23862` 改为O_NOFOLLOW/O_NONBLOCK/O_CLOEXEC的descriptor读取，绑定原dev/ino/mode/uid/nlink/size/mtime/ctime，按原size+1读取并始终关闭fd。此owner原先允许稳定hardlink，修复保留这一语义；不能把其他四条reader的单链接策略硬套进来。

完整2612项source binding、旧28项补链、原四条修复与全部历史逆变换保留。7个既有source文件随原producer再生，新增14份域外证据。最终13capture、95current、70prepare共178项断言通过；70项仍耗时389.945秒，未满足继承整job300秒预算。[第五读入边界修复](https://github.com/TrillionniumFoundation/hepta-runtime/commit/a7b23862c0ba25b399dc89c9a03e70f127215eba)

### 9.8 语言覆盖清单与活跃契约不一致

原覆盖清单仍写v95，而当前源码支持契约为v96-borrowed-u64-flat。原始完整性测试在475上失败；使用原producer完整再生后，仅profile、三个来源摘要与两个契约字段共6处变化，原case集合和所有false资格声明不变。32项原严格源码/descriptor/release-contract控制通过、零skip。该清单不属于1911项native authority或1910项native release contract，没有缩小其中任一域。

### 9.9 当前前端收据引用旧selfhost源码

475上的fresh cold实际以exit1结束于原预检，错误为frontend清单仍绑定旧selfhost；原180秒native阶段尚未开始。这份失败、stderr和witness完整保留。

修复先运行原author的80项真实输入和5项HIA输出，再用原七个固定seed执行原constructor两轮，每轮55次原生调用，原30秒单调用限制不变。两轮都实际编译当前selfhost，583856字节产物摘要均为`a6856bf889f225a8a106eda90dfa5b4dd6be2996a8572d532b7cafec82a65ab5`。最终两个frontend ELF与已发布的两个ELF逐字节相同，bootstrap和全部可执行文件未变。重新生成的manifest及sources.hiasxm绑定当前源码；原producer删除了只描述旧manifest的publication projection，未伪造新构造来源。

独立复核检查原报告、80inputs/5outputs、七原roots、八bootstrap产品、14source pins及110次调用的实际root/前序产物来源。新提交5f3的原`_frontend_inputs`和`_capture_native_sources`准入通过，1911个authority成员、1924个物理捕获文件。5f3随后已单独通过完整冷启动，具体见4.1。该组件manifest中的两项whole-pipeline资格声明仍保持false，不用组件收据代替新cold回执或全安装资格。[重构、原负控与独立复核](https://github.com/TrillionniumFoundation/Hepta/blob/5f3b526cc095e6ca6b31d81b1afeced6d9f06360/docs/evidence/hia-audit-20261209/metadata-repair/README.md)

### 9.10 已发布的 Python 准入输入边界修复

继续沿原真实调用链复现了三个入口的FIFO阻塞：receipt完成fingerprint后重新按路径read_bytes、wheel完成fingerprint后由ZipFile重新打开路径、以及prepared metadata直接读取FIFO。新增14项控制在真实未改5f3上为6PASS、5FAIL、3外部期限错误，三处阻塞各由一秒安全计时器终止；没有把它们当作当前native syscall实现的缺陷。

隔离候选使用先核regular类型与完整stamp的非阻塞descriptor；fingerprint只读原stat extent加一，receipt声明先过caller maximum，首次和终态hash均受声明extent限制。ZipFile使用已经接纳的fd；prepared metadata保留原有稳定symlink行为，同时限定固定长度并核fd/path前后身份。稳定hardlink和owner语义不变。最终同一候选63项严格控制通过、零skip，另4项独立晚写/换inode/read异常/坏ZIP清理控制通过。修复已与安装来源门整合发布7479；组合85 strict controls通过、零skip，实际发布后的原1911authority/1924capture预检也通过。5f3 cold资格不转移到7479。相邻source snapshot、source-contract和private trace-log不在此组修复范围。[已发布范围和独立复核](https://github.com/TrillionniumFoundation/Hepta/blob/7479a34c3d33eb8dca133400d8fe962d68ebf4d5/docs/evidence/hia-audit-20261209/native-admission-capture/README.md)

### 9.11 已发布的当前图与原历史测试域分离

原23项安装前置门的6FAIL/5ERROR保留；其原因是将当前u64 successor传给固定旧输入域的11项测试。修复以五个正常author及原严格successor验证当前五张完整生产图，再通过六个明确inverse/forward关系在物理私有fixture重建旧输入，原封不动执行完整12159字节的原11-method文件，最后重验全部164个物理输入并再次正向生成当前图。旧profile、旧pin、production graph、测试body和时限均未改。十项新拒绝控制、原12项fixture及R13相关控制组成85PASS；独立实际重放也PASS。7479的原完整安装门仍须独立完成。[完整双域回执与独立复核](https://github.com/TrillionniumFoundation/Hepta/blob/7479a34c3d33eb8dca133400d8fe962d68ebf4d5/docs/evidence/hia-audit-20261209/current-source-binding/README.md)

### 9.12 来源链上的后续实际读取缺口

runtime在9a候选的main relation入口又复现regular stat之后换FIFO的阻塞，外部观察3.00748秒后终止。实际加载链还包括prepare.regular、compose启动加载及其生成的regular，正在成组修复。1139个tracked Python路径上的266个静态语法匹配仅用于找调用链，不是266个已证漏洞；原五条FD修复的范围仍然有效。

Hepta源码暂存也在7479原文件上复现frontend源、已有target、MANIFEST和snapshot copy四个FIFO阻塞。相同11个新控制为2PASS/5FAIL/4外部计时错误。小修复把四处重新开路径的读取接到已接纳的regular fd，仅消费原extent+1，读后核fd/path完整身份，并保留原hash复验、mode和稳定hardlink政策。候选80项strict controls零skip通过，另三个独立晚读变造/异常控制通过；尚未发布，不构成原生交付资格。

前置contract/authority链另三处真实阻塞已独立复现并开始修复。authority原1MiB限制是读完超限输入后才执行；contract原本没有统一byte cap。修复需前置原有大小限制，同时保留两个JSON reader的稳定symlink/hardlink政策，以及native成员拒绝symlink、允许hardlink的政策。没有把Python开发入口缺陷误标为HIA syscall缺陷，也未声称能对恶意同uid或OS提供原子sandbox。

## 十、测试结果与仍然开放的门槛

| 检查 | 实际结果 | 不能由此推出 |
|---|---|---|
| main原sourcegate | 538PASS/1FAIL/0skip，共539；失败仅固定CLI的Python版本不符 | main完整门通过 |
| main直接后端 | 57/57PASS | 全语言正确性 |
| 合并Hepta修复严格门 | 42/42PASS，无skip | 当前完整冷启动/安装通过 |
| 原discovery/history | 65/65PASS | 全仓作者均已形式证明 |
| 原A64controls | 21/21PASS | 本轮真实手机验收 |
| main SafeCore | 67/67PASS | 任意HIA/任意ISA绝对安全 |
| 旧7d SafeCore严格门 | 92PASS、15skip；严格exit1，历史失败保留 | 旧运行已通过 |
| 固定5f3匹配SafeCore严格门 | 原107/107PASS、零skip；55.230s；原cold及实际decoder/CNF同源 | verifier/solver实现或全语言安全已形式证明 |
| v3–v5 unsigned补充 | 44/44PASS | 缺失nativehelper可豁免 |
| Lean模型 | 7models/114theorems真实内核通过，changed-kind负控拒绝 | 实现/ISA/全语言对应关系已证明 |
| runtime四条sourcecapture修复 | 6/6PASS及12项独立负控 | 恶意OS/文件系统sandbox |
| runtime第五owner修复 | 13capture＋95current＋70prepare断言PASS，共178；prepare389.945s | 继承整job300s通过 |
| runtime原external authors | 8/8PASS | 原公共imagegraph/currentinstall通过 |
| runtime145项补链后current/prepare | 95/95与70/70断言PASS；prepare422.637s超过继承整job300s预算 | 完整预算通过或整runtime已替换 |
| runtime继承整组recipe | a8因缺suite于4.489s FAIL；恢复239输入的4b候选又于原300.01023s总预算FAIL，后3命令未执行 | 早退或续跑拼接成整jobPASS |
| runtime性能修复候选 | 原70项175.842s PASS；15capture＋95current＋70prepare共180项断言PASS；9a整组仍300.0527371s FAIL | 单组通过即整300s通过 |
| runtime transport fixture候选 | 完整16项原方法PASS，原production reader/pins未改 | 该项可代替未跑完的整组尾部 |
| runtime旧4b尾部独立诊断 | prepare另一次800s诊断超时；prepare_transport16项中6setup ERROR；SSH build6/stage7 PASS | 239静态闭包等于全部动态testbody闭合 |
| 当前语言清单修复 | 32/32原严格控制PASS，无skip | 全语言自举资格 |
| 当前前端元数据修复 | 原流程两轮110次原生调用通过；真实5f3全域预检通过 | 组件收据自动授予全安装资格 |
| 真实5f3完整native cold | 原180+3预算保持，60/60阶段、14/14检查、19类original/modified均PASS；独立原API接纳 | 全语言HIA-only、全安装、完整机器证明或所有设备通过 |
| 已发布7479输入/来源门修复 | 85 strict PASS、零skip；当前5图/完整原11方法单独PASS；原1911/1924预检PASS | 5f3原生资格转移或全部Python IO闭合 |
| 后续sdist staging候选 | 原11控制2PASS/5FAIL/4blocked；修复80 strict PASS＋3独立控制 | 已发布或完整安装资格 |
| 475完整cold尝试 | FAIL于前端来源预检，原native阶段未开始 | 原生180秒超时或原生执行失败 |
| Darwin留存核验 | 4/4PASS | 当前Mac上整产品执行 |
| main本地/desktop完整cold | 两次FAIL/QUALIFICATION_TIMEOUT | 六次编译成功即可代表整个门通过 |
| GitHub Actions最新观察 | Hepta7479无返回的pull_request run；runtimea7顶层CI cancelled | CI已通过 |

这些测试的作用域不同，不能简单加总成“全仓N项全部通过”。初始失败、依赖问题、skip和最后修复重跑各自保留。

## 十一、后续工作顺序与关闭条件

### P0：同一源码的实际交付闭环

目前已通过真实Git补齐全部原源码，在新的独立目录全量核验475的9516个文件；旧目录一次条件写入超时的未知结果保持隔离，没有重试或把它算成成功。完成前端收据修复后，再按真实Git增量核验5f3的全部9522文件、mode、单链接及clean，新的原native cold已经完整通过，匹配原107严格门也零skip通过。已发布7479输入和来源门修复；独立检出正在执行原完整安装链。已知仅fetch的首轮被正式取消，完整567.326秒保留并计费；依赖437.977705663秒、初始base clone4.705853922秒、新独立base5.646456170秒各计一次，总预扣1015.656015755秒，原21600秒总账不重置。修正后的真实增量fetch8.335568秒、完整9536文件核验和原前置门/完整capture通过。新7479原cold阶段169.565922205秒后由原replay及两个admission API接纳，已进入全部24项原CLI（含两次真实默认安装）；还没有整安装终态。之后仍须Worker/MCP和freshAgent同源执行。保持原180+3、60phase、2phase workers/1archive worker，不复制旧seed，不降低负控或域计数。

runtime继承archive_controls的完整10命令重放在真实a8上4.489秒失败：checkout约4.436秒后，首个archive suite源文件缺失。已从真实donor恢复239个原依赖共6470022字节，原a7的8216文件312044914字节逐Gitblob/mode前后相同；九suite实际import及52件batch读取通过。随后完整原recipe在4b候选上于300.01023秒超时：前五suite共57项PASS，prepare从总62.497秒开始、237.510秒后被原总预算终止，后三命令未启动。独立追加诊断仍不能补成整jobPASS；其中prepare_transport的6个fixture/source tuple setup ERROR已在9a候选修复：仅把fixture三份Rust输入改从已有hardpinned历史fixture producer取得，完整16项原方法通过；原production reader和历史pins不改。

最小性能修复仅提前拒绝原本必失败的mode、size、missing元数据，所有成功路径的原descriptor读取顺序、重复读取和pins保持，并通过等价性及迟到变造控制。新source-only候选fcbcd3d1的70项本地耗时175.842秒，15capture＋95current＋70prepare共180项断言通过；原2046变造控制未删未缓存。同一9a候选完整重跑仍于300.0527371秒FAIL：checkout4.512秒，前五组57PASS，prepare在总71.705秒开始、228.311秒后终止，后三命令未启动。原2046方法开始前已耗269.078秒，完整successor physical projection单项95.676秒，3GiB归档控制51.832秒；不能只归因最后一个方法。独立profile不增加原门预算，也不能把本地速度、旧57项或尾部续跑拼接授予资格。

原current公共构建也必须单独跑当前完整图：当前配方含166个direct HIA输入、220个physical members和388个runtime images，不能拿schema文字325、旧124份public资格或顶层45分钟integration来替代。legacy source/B3及各tuple必须按原配方匹配；继承archive_controls300秒、公共构建15分钟、单阶段180+3和其他原adapter/hosted预算分别保留。

Hepta安装前置23项原门也已保留真实FAIL：12项fixture控制通过，旧source-compiler绑定测试被直接用于新u64 successor域。修复候选同时验证五正常author经原严格successor正向生成当前五张生产图，并只对六个有精确逆变换的输入完整恢复历史字节，在物理fixture内原封不动执行11项原方法，再正向回放和终态复核。两种scope必须各自完整通过，旧图、旧pin和原测试body不改。新10项变造控制及原12项fixture控制已通过，独立实际重放也通过，已整合发布7479。原完整安装门在新固定源码上重新执行，没有用5f3旧cold代替。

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
