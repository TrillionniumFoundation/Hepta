# HIA 全仓架构审计与闭环计划（2026-12-05）

## 审计基线与结论边界

- 仓库：`TrillionniumFoundation/Hepta`
- 本次读取的 main HEAD：`687d389ead4be9bfe2636bb7018b86955c3061e9`（2026-12-04 21:55 UTC）
- main Git tree：`bcc56f4143ef7bb2682b232d814c1e9ba6ce6a21`
- 递归 tree：2,827 项，未截断。
- 本文是基于完整树清单、核心实现、规范、验收索引、实验报告和 hepta-runtime 接口的架构审计；不是声称逐字阅读了全部 2,827 个文件，也不是新运行的构建/测试报告。

**总判断：HIA 已具备独立语言语义、直接机器码生成和有限 HIA 自举的真实实现；Agent MCP 工具也已进入 hepta-runtime Rust router。但全产品原生闭环、全语言自举、全域机器码证明、真实 NDU Agent 收益、跨平台直编译和 Rust/C++ 性能优势均未闭合。不得把有限 profile 的 PASS 扩大解释为产品级完成。**

## 1. 语言与后端

### 已有实现
- 独立 `hia-asm.v1`、`hepta.hia.program.v8` Core、类型/效果/CFG/所有权/借用和资源语义。
- HIA 编写的 x86-64 指令编码、ELF64 对象生成、部分静态 ELF linker。
- 直接 backend 的目标是 `x86_64-unknown-linux-gnu`；direct path 不需要 LLVM 生成指令，shared-library linkage 仍调用外部工具。
- HIA-native stdio 有 capabilities/verify/compile/render-assembly/assemble/check-assembly 等入口。
- machine plan 支持显式寄存器位置、部分 CMOV、scratch mapping、立即数与布局选择；选择由 Agent 明确提交，后端负责确定性实现和合法性检查。

### 未闭合
- `hia_program_native.py` 仍是 Python-hosted direct backend；默认 CLI/build/emitter/reference VM 仍保留 Python owners。
- 独立 HIA selfhost compiler 是另一条有限 profile，不应与 Python-hosted general direct backend 混为一谈。
- 共享库链接、完整模块/包构建、一般 Core/composite 支持和普通 Agent/service 路由仍有 hosted owners。
- 现有静态 linker 仅支持有限 ET_REL/relocation 组合，不是完整通用 linker。

## 2. 自举

`docs/HIA_SELF_HOSTING_CORE.md` 记录 B0→B1→B2→B3：B0 用 Python seed 和 GNU ld 建立初始映像；B1/B2/B3 执行 HIA 编译器完整源码；要求 B1=B2=B3 字节一致，且另有修改源码 fixed-point 测试。后继编译过程的解析、Core 子集检查、编码和相对重定位由执行中的 HIA 完成。

当前 profile：`selfhost-core-linux-x86_64-v92p-native-closed-output-before-exec`。边界仍包括 Linux x86-64、固定语法/资源/调用/结果范围、B0 外部 seed 与 linker、同机冷重放；不构成全语言 refinement theorem 或跨工具链 bootstrap。

## 3. Verifier / 安全

`docs/HIA_SAFE_CORE_MACHINE_VALIDATION.md` 已实现有限 Safe Core profile：独立 Core 模型、最终 ELF 解码、受限指令符号执行、ABI/栈/内存检查、relocation/loader 检查和 SMT obligations。五项义务要求 caller non-vacuity SAT，其余内存、ABI、终止性和 Core→最终映像一致性 UNSAT。

这证明的是精确 profile/subject/assumptions 下的性质，不是全局安全。尚未证明完整硬件 ISA refinement、所有指令与 ABI、decoder/model/solver soundness、任意资源耗尽、侧信道、全部 loader/caller 环境。proof result 明确要求 `global_safety_proved=false`、`execution_authority_granted=false`。

## 4. Agent / MCP / Runtime

`hepta-runtime` 当前源码包含 `src/mcp/hia_provider.rs`、`hia_contract.rs`、`hia_tool_catalog.json`，并由 `src/mcp/server.rs` 注册可选 HIA provider。11 个工具为 describe/artifact/read/context/inspect/candidate/verify/emit/evaluate/adopt/rollback。它们使用现有 durable process owner、request identity、pinned worker/backend/catalog、typed report 和 unknown recovery。

**这不是零实现：MCP router 与工具合同已有源码。** 但 `hia_worker` 默认关闭；需要管理员配置、部署、完整 tools/list/catalog pin 和 live worker round-trip。Worker 协议、SQLite/WAL、服务适配和进程管理仍由宿主负责。旧设计文档中 PR #84 的历史引用不能替代当前 runtime main 的部署证明。

## 5. NDU 宏观优化

`hia_agent_macro_policy.advise_macro` 已作为显式 caller-side sidecar 调用原生 NDU 标量 value ABI，接受 Agent 提交的有限宏观计划和成本账本，建议下一步行动；不会自行改源码、运行编译器优化或授权 adopt。该 sidecar 不是已注册的 MCP 工具。

当前 NDU bridge 不是完整多目标、风险敏感、随机动态效用模型。四臂实验 fixed/greedy/ordinary/NDU 的主要任务集是八个确定性 wrapping-u8 fixture；provider/token/完整成本/真实任务认证不足。现有记录仍为 P1 HOLD，且两个完整观察中 NDU 对最强对照的节省符号发生变化。不能宣称 NDU 已提升真实 Agent 编程收益。

## 6. 性能事实

`experiments/hia_optimizer_eval/results.md` 的固定强基线实验明确失败 noninferiority gate。两类 buffer workload 的 HIA/Rust 时间比约 1.7469 和 1.3670；对 C/C++ 也慢于基线。实验比较的 HIA arm 是当时的 direct LLVM -O3 path，不是当前完整 HIA-native selfhost machine backend，因此不能将该结果当作新 backend 的最终性能结论；但它也绝不能被忽略或写成性能胜利。

实验诊断指出 checked u64 reduction 每轮 carry-to-abort 分支和缺少八路展开是具体瓶颈；wrap 变体只是探索性消融，不能未经语义证明全局替换 checked arithmetic。当前没有可信证据证明 HIA 全局优化超过 Rust/C++。

## 7. 跨平台 / 局域网设备

- General direct program backend 明确拒绝非 x86-64 Linux target。
- AArch64 文档中的 native-host qualification 使用已有 LLVM backend 构建有限 Core 程序；不是 HIA direct AArch64 compiler qualification。物理板测试也未完成。
- Runtime 的 host/provider 模型允许配置不同远端 Linux worker，但这不是“一份机器码适配所有 ISA/OS”。
- 手机尤其 Android/ARM64、iOS/Apple Silicon 需要独立 ABI、syscall/runtime、loader、权限和设备能力 profile。

正确目标是“一份可移植 HIA 源码 + 每个目标生成独立原生映像 + runtime capability discovery”，而不是一份二进制跨所有设备执行。

## 8. P0/P1/P2 blocker 与验收

| 优先级 | Blocker | 闭合标准 |
|---|---|---|
| P0 | main/status/source-of-truth 分叉；CURRENT 状态索引与当前 main/候选分支需要重新对齐 | 冻结单一候选；自动生成 source inventory、support contract、workflow 和状态页；每项结果绑定 commit/tree/source hashes |
| P0 | 直接 backend 与 selfhost compiler 两条路径尚未统一 | 明确唯一规范化 Core→plan→HIA lowering→encoding→object/ELF 路径；默认 Agent entry 选择该路径；禁止无声明 fallback |
| P0 | Runtime HIA tools 未证明生产部署 | 管理员配置 pinned worker；真实 tools/list 全目录核对；11 工具完成 emit/verify/evaluate/adopt/rollback/cold recovery live round-trip |
| P0 | verifier 只覆盖有限 Safe Core profile | 独立 decoder/ISA 模型、Core-to-machine refinement 和 proof obligations 扩展到实际默认构建 profile；proof 在 adopt 前强制执行 |
| P1 | selfhost 范围窄、B0 仍依赖 Python/GNU ld | 扩大一般 Core/模块/复合类型/调用与 ELF 能力；HIA 自写 linker/loader/bootstrap；干净环境 cold bootstrap；最终机器码自验证 |
| P1 | NDU 宏观策略不是 MCP 产品能力，收益未证明 | versioned NDU tool/controller；真实 provider 多步任务；same-Agent/same-budget 强 ordinary 对照；全成本和独立 evaluator；重复任务上稳定净收益 |
| P1 | 无全局性能优势证据 | 当前 direct-HIA backend 与 Rust/C/C++/PGO/LTO 在多类真实工作负载、独立主机上预注册对比；包括 build+verify+run+energy/RSS；所有正确性前提成立 |
| P1 | x86-64 Linux 单目标 | HIA-native AArch64 backend；Linux/Android/Apple target ABI 与 runtime profile；真实 ARM64 设备执行 |
| P2 | 异构 LAN 统一执行 | 设备 capability registry、编译目标矩阵、artifact dispatch、跨设备一致性和冷恢复；手机 GPU/NPU 是独立后端，不等于 CPU ISA 支持 |
| P2 | 全语言安全与供应链信任 | checker/decoder/solver/loader 的可信计算基缩减、独立验证器多样性、proof replay、签名构建和可复现供应链 |

## 9. 执行顺序

1. 冻结 main 对应候选和真实 source-of-truth，修复状态文档/CI 断言。
2. 以一个最小真实 HIA 程序完成：source→Core→Agent plan→native object→independent verify→runtime execution→measure→adopt/rollback→cold recovery。
3. 将 Safe Core verifier 接入默认构建和 adopt gate；超出证明 profile 一律 unsupported/deny。
4. 扩展 selfhost compiler 与 HIA 静态 linker，逐步减少 B0/host owners。
5. 先做 AArch64 Linux 原生 HIA 后端，再做 Android/手机 runtime。
6. 把 NDU 从有限 scalar advice 扩成有校准的宏观策略控制器，并通过真实 Agent 实验验收。
7. 对当前 HIA-native backend 重新开展独立、预注册的 Rust/C/C++/PGO/LTO 基准；未通过前不宣称超越。

## 10. 明确不应做的事

- 不把 LLVM、Rust 或外部 assembler 偷换成 HIA 主后端。
- 不让隐藏的传统 profitability optimizer 代替 Agent 决策。
- 不把有限 profile PASS 写成全语言安全或全平台支持。
- 不把 synthetic fixture、模型进程退出、工具注册或预测成本写成真实 NDU 收益。
- 不删除尚未被原生 owner 完整替代并通过冷恢复验收的 hosted owners。
- 不以定时续研任务替代实际 blocker 推进。
