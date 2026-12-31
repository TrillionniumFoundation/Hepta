# HIA 验证器、形式化证明与 Agent 优化边界审计

日期：2026-12-30（America/New_York）。基准：Hepta `809f3523b585a33f2229db941de052cce9b35be8`。

## 结论

HIA 已有真正执行检查的 Core 验证器、经 Lean 内核检查的若干语义模型、独立解释最终机器字节的 SMT 验证器，以及部分 Linux 实际载入字节绑定。它们提供了有实质内容的分层保证。目前没有整语言、整套验证器实现、完整 ISA 和所有运行环境的统一正确性证明。

Agent 可以提出上下文优化并使用这些验证接口。必须分别建立“程序被接纳”“优化前后符合选定行为关系”“最终机器字节实现该程序”“执行的是被验证字节”四项关系。只通过其中一项，不能替代其余关系。`whole_language_soundness_proved` 在现有 Core 与 Safe Core 报告中明确为 `false`。

## 1. 实际代码与证明层次

| 层次 | 当前实现 | 已建立的性质 | 尚需的对应关系 |
| --- | --- | --- | --- |
| Core 接纳 | `hepta/hia_program.py` | 严格、受限 JSON；闭合、带类型的 SSA；声明、CFG 与效果；线性资源、借用来源及调用约束 | 实现检查通过蕴含完整数学安全性质的通用证明 |
| 抽象模型 | `formal/Hia*.lean` | 选定寄存器模型；能力重命名、生命周期、借用兼容、调用/CFG 组合；初始化前缀；有限成本预算消去 | 生产解析器、验证器、分配器及机器后端到模型的通用细化 |
| 选定源/模型桥接 | `formal/selected/` | 命名 SSA 到位置寄存器的翻译关系，以及被接纳映射的正确性 | 该接口目前只接纳单块、两个 `u32` 参数、一个 `u32` 返回、1–128 个常量/环绕加减操作的 v6 Core；不是完整 HIA |
| Core 优化等价 | `hepta/hia_translation_validation.py`、`hia_scalar_call_validation.py` | 在明确标量域中，比较所有类型正确输入的返回值与第一个指定 trap code；有界循环和 totality 使用各自接口 | 资源、任意循环/递归、并发、浮点等须采用对应的新模型和义务 |
| 显式机器计划 | `hepta/hia_machine_plan.py` | v1–v5 的布局、受限寄存器、闭区间活跃期、边参数并行拷贝、立即数/选择指令和 v5 栈槽压缩规则 | 该保持关系依赖 canonical lowering/encoder 正确；本身不是独立完整 ISA 细化 |
| 最终 x86 字节 | `hepta/hia_safe_core.py`、`hia_safe_core_x64.py`、`hia_safe_core_elf.py` | 独立解释给定 Core、对象及最终 ELF；检查调用前提非空、访问边界、SysV 保持、终态覆盖和返回/abort/调用者字节一致 | Python 模型与 Z3 在信任基础中；范围有界；不证明整个语言和硬件 |
| 实际载入绑定 | `hepta/hia_safe_core_loaded.py` | Linux 下绑定文件描述符、映射、入口及完整可执行段实际字节；部分标量调用接口重新验证原输入 | 宿主授权、并发修改、硬件、其它目标加载器和生命周期仍有自己的前提 |

可定位的关键实现：

- `hia_program.py` 的 `_BlockCheck`、`_verify_function`、`verify_program` 不把调用方构造的 `VerifiedProgram` 当成免检权限；源字节仍被重新解析和检查。
- `hia_program.py` 的 `VerifiedProgram.report` 区分已检查的类型/资源流与未证明的整语言/后端正确性。
- `HiaCapabilityCallCfg.lean` 的 `walk_safe` 在 `GraphValid` 和初始 `Safe` 前提下保持能力不变量；`repeat_cycle` 是记录资源图中的任意有限重复，不是标量分支可达性或程序终止性证明。
- `hia_safe_core.py` 的 `ARTIFACT_OBLIGATIONS` 列出五项独立义务，`ASSUMPTIONS` 与 `UNPROVED_OBLIGATIONS` 保留适用边界；未知或失败的查询不能批准候选。

## 2. 机器验证覆盖的具体边界

普通单函数 Safe Core 范围最多 16 个块、64 个操作、6 个 ABI 参数字、一个借用区间、64 KiB 机器文本、16 KiB 模型栈。v3 额外接纳 primitive v9 的借用 64 位大小端加载/存储。独立的标量调用 profile 最多四个函数，并要求无递归的直线调用图。这些范围是实际拒绝规则，不是对所有 Core 程序的保证。

最终 x86 验证实际观察**返回、非返回 abort、调用者内存字节、栈和保存寄存器**。Core 标量优化验证则保留**第一个具体 trap code**。现有原生 ABI 将不同 trap 汇总为 abort；因此两个接口的观测模型不同。若今后要求所有后端保留结构化失败原因，必须版本化 trap ABI，并同步后端、跨平台调用者与证明，不能只更新说明文字。

`validate_safe_core_image` 的 canonical convenience 路径拒绝带 Agent machine plan 的 image，要求单独的验证范围。`validate_safe_core_artifact` 是给定对象/最终映像的独立入口，在其已接纳范围内不调用生产者，也不以确定性重生成替代语义查询。两者不应混为一项保证。

`hia_agent_service.py` 的 `lowering_refinement` 对不同 subject 分别处理：

- 对 `agent_machine_plan`，它检查显式选择相对于 canonical lowering 的保持关系，并记录该前提。
- 对 `native_artifact`，它走独立最终字节的验证入口。
- 对没有相应范围的 canonical lowering，它返回 unsupported。

已有选定的 scalar-call Agent profile 会在 evaluation/adoption 路径消费独立证明，并将变更 Core 的接受与实际基线行为等价关系绑定；不能把这项现存集成误报为只有设计文档。

## 3. 精确主干 CI 证据

本节读取了 GitHub 运行记录及原始作业日志，而非只采用历史审计文档。

| 运行 | 基准提交的结果 | 已观察内容 |
| --- | --- | --- |
| [Formal and final machine bytes](https://github.com/TrillionniumFoundation/Hepta/actions/runs/52692701718) | success | 原始 formal job `163073010931` 报告 `kernel_checked_abstract_models`、126 个定理依赖输出；其余原始 call/loop/heap 等作业也成功 |
| [Selected proof](https://github.com/TrillionniumFoundation/Hepta/actions/runs/52692701711) | success | job `163073010945`：Source29；固定规格的两个负向控制；两个实际输入各自的 named translation 28 输出、model bridge 96 输出；Evidence7 |
| [Core-only](https://github.com/TrillionniumFoundation/Hepta/actions/runs/52692701717) | failure | source job `163073011038` 的 894 个测试中一个失败；native job `163073011469` 的 emitter 阶段 11 个测试中同一项失败 |
| [Native platform execution](https://github.com/TrillionniumFoundation/Hepta/actions/runs/52692701700) | failure | Linux x64 与两个 Linux ARM64 作业成功，Mac ARM64 作业 cancelled；不能把整组视为通过 |

Core-only 的共同失败项是 `CoreEmitterSourceTests.test_complete_original_Emitter_AST_and_constructor_transport`。当前 `_Emitter` 新增 `emit_function` 后，作者/生成源运输中的完整 class AST 未同步；原始一致性断言拒绝该漂移。该问题已交由后端工作流修复，保留原断言与测试范围。本审计不把后续尚未执行的原生步骤记为通过。

126、28、96 是相应证明输出的数量，包含依赖重叠，不能相加得出独立安全属性数，也不能换算为语言覆盖百分比。上述 CI 只证明列明提交与范围；新的提交需要自己的工作流结果。

## 4. 本轮本地复核

环境为 Linux x86_64、Python 3.12.16。首轮默认 Python 缺少 Z3；严格 gate 在 21.616 秒执行 94 项，记录 16 个失败、4 个错误、33 个跳过，并退出失败。该轮是**验证环境未就绪**，不作为代码通过证据。

随后在 scratch 的隔离 venv 中安装仓库要求的 `z3-solver==4.15.4.0`，实际模块报告 Z3 4.15.4；测试源码、证明域、反例、超时规则均未放宽。使用既有 `tools/run_hia_unittest_gate.py` 重跑九个模块，**102 tests / 65.020 s / exit 0，无跳过、无 expected failure**。该 gate 对跳过、缺项和异常都返回失败。

```sh
python -B tools/run_hia_unittest_gate.py \
  tests.test_hia_formal_inventory \
  tests.test_hia_translation_validation \
  tests.test_hia_scalar_proof_contract \
  tests.test_hia_safe_core_artifact \
  tests.test_hia_safe_core_loader_contract \
  tests.test_hia_safe_core_cmovne \
  tests.test_hia_safe_core_word_memory \
  tests.test_hia_machine_registers \
  tests.test_hia_machine_compaction
```

覆盖包括错误优化的具体反例回放、trap 顺序、伪造/过期证明范围、不可变输入、对象与最终 ELF 联合篡改、算术与 IMUL 标志、加载器权限、CMOV、大小端 word64 与完整边界、寄存器冲突、调用和循环并行拷贝、callee-save 及压缩帧。形式化 inventory 的本地测试是源码/控制检查；它不冒充一次新的本地 Lean 内核运行。Lean 的本节依据是上表精确提交的原始 CI。

完整本地成功日志：[HIA_VERIFIER_GATE_20261230.log](HIA_VERIFIER_GATE_20261230.log)。结构化证据：[HIA_VERIFIER_AUDIT_20261230.json](HIA_VERIFIER_AUDIT_20261230.json)。这些检查覆盖的生产源码及九个测试模块在记录时仍与基准一致；这不是整个并行工作树无改动或后续新提交 CI 已通过的声明。

## 5. Agent 优化、安全性与语法的下一步

正确的上下文优化接口应保留：可移植 Core、明确目标/ABI、Agent 给出的机器计划、独立行为关系验证、最终产物验证、执行字节绑定、实际收益测量与回滚。Agent 负责提出和筛选改进；确定性降低、编码、资源接纳和独立检查仍是必需的语言基础设施。

形式化检查可以为指定程序提供比普通类型检查更强的性质，例如函数规格、正常返回、精确内存效果和明示资源界限。当前材料不足以声称 HIA 整体比 Rust 更安全；比较还必须对齐语言域、unsafe/FFI、并发及运行环境前提。证明正确性的优化也不自动证明速度、能耗或收益；同一 ISA 上两个系统能产生相同机器码，故“所有程序严格全面超越 Rust/C++”不宜作为可实现的闭合标准。应以固定设备和语义、强优化基线及完整搜索/证明/构建成本衡量具体任务收益。

下一阶段可直接沿已有实现扩大范围：

1. **恢复真实 CI 门槛。** 修复完整作者运输漂移，重跑既有 emitter 和后续 native 控制；取消/未运行的目标保留未完成状态。
2. **连接生产接纳与数学模型。** 对完整 Core 声明、指令、能力/CFG 与调用建立系统对应关系；把“观察到的实例”和“所有已接纳输入”的性质区分清楚。
3. **扩大独立最终字节验证。** 优先循环、带资源调用、拥有内存、分配失败/回收，再扩展整数、SIMD/浮点和更广 ABI。每次扩展同步拒绝规则、负向控制及加载边界。
4. **使证明范围可发现。** 安装态 manifest 精确公布 profile、目标、输入限制、观测量、信任基础和 execution/adoption 的消费者要求；以安装身份为准，避免用仓库能力替代当前服务能力。
5. **版本化语义与诊断接口。** 保持既有 Core/plan 分离；模块 import/export、效果、返回借用、目标布局及源映射优先于新增相互竞争的表面语法。新的 loop invariant 或结构化 trap 语法应同时有真实接纳与验证语义。

以上步骤不能通过增加模型文件数、通过有限样例、复用早期绿色 CI 或删去失败断言替代。

## 外部一手对照

- [CompCert 手册](https://compcert.org/man/manual001.html)：其核心编译正确性定理具有明确起止语言；汇编、链接及外围阶段有自己的保证边界。
- [seL4 的证明前提](https://www.sel4.systems/Verification/assumptions.html)：二进制验证可以缩小对编译器/链接器的信任，但物理硬件、启动等前提需要明确。
- [RustBelt，POPL 2018](https://plv.mpi-sws.org/rustbelt/popl18/)：给出代表现实 Rust 子集的机器检查安全证明，并为使用 unsafe 的库设定验证义务；它不是任意 Rust 程序、实现及环境的无条件证明。
