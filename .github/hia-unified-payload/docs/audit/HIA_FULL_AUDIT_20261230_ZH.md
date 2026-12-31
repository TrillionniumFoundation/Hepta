# Hepta / HIA 全仓审计与执行记录

日期：2026-12-30（America/New_York）。初始源码基准：Hepta `809f3523b585a33f2229db941de052cce9b35be8`；hepta-runtime `41091c355af0eb91dc3d9eff1bc72ef3944e4ac2`。

审计期间 Runtime 主干推进至 `2bfd1fcc39d8a58b34117bfff0be40978bba4353`；该段增加 15 个研究文件，未改本轮修复的 Rust、配置和构建输入，发布时保留这些变更。

源码清单覆盖 Hepta 6,283 个 tracked files 和 Runtime 11,678 个 tracked files。实质复核集中在语言、后端、自举、Agent/Worker、形式化与最终字节验证、平台、现行 CI 及对等性能实验；这不是对每个实验数据行完成逐行证明的声明。

## 1. 总体判断

HIA 是具有独立语义、类型、控制流、效果和资源规则的抽象汇编语言，已有真正直接机器码后端，并且能在明确范围内用 HIA 编写和自举后端。当前整语言、整套工具和 Runtime 还没有完全自闭环。Agent 驱动上下文优化的架构已经有实际接口和验证链；绝对安全、所有程序全面快于 Rust/C++、完整覆盖所有设备均未成立。

## 2. 独立语言与直接后端

HIA Core 描述闭合的带类型 SSA、块参数、控制流、调用签名、效果、所有权与借用。汇编文本经解析和完整 Core 检查后进入机器码后端。Python 宿主不意味着把用户 HIA 程序翻译成 Python 执行。独立性由语言语义和执行路径确定，不由编译器自身是否已经全部用 HIA 编写确定。

已有 canonical `hia-asm.v1`、确定性便利语法 `hia-asm.v2`，以及 primitive Core v9 的 64 位 word memory、明确大小端操作。主要实现见 `hepta/hia_agent_assembly.py`、`hepta/hia_program.py`、`hepta/hia_program_native.py` 和 `docs/HIA_LANGUAGE_REGISTRY.md`。

主要直接对象输出不经 LLVM/C/Rust 再编译，也不用外部 assembler 重新编码指令。shared library 仍使用明确的 linker、加载器与 ABI。本轮真实 MCP `emit` 报告 `codegen_backend=hia-direct`、`external_assembler_used=false`、`llvm_codegen_used=false`、`linker_used=true`。直接编码不等于消除全部工具链与系统信任。

基准 Core-only 扫描通过全部 497 个 `.hepta` 源，另扫描 2,613 个 Python 源和 330 个 `hepta` 包模块。计数刻画依赖面，不能换算成语言完成度百分比。

## 3. 自举实测与闭环边界

本轮在完整、非 promisor 的干净基准检出中执行既有冷启动，保持原 180 秒外层预算：

- 工作区首次运行在 181.401 秒 TIMEOUT。主要三代产物已形成，但完整外层资格未完成，该次保留为失败。
- 实际 Linux x86_64 主机、Python 3.14.4 和已观察 GNU ld 上，同一基准得到 `COLD_SELFHOST_REPLAY_PASS`：外层 11/11、嵌套 5,157/5,157 检查通过，外层耗时 64.097253330 秒。
- `B1 == B2 == B3`，共同摘要前缀 `b795b6c7`。
- 修改 HIA 编译器源码后，`M1 != M2`、`M2 == M3`、`M3 != B3`；M1 前缀 `9dd1c61d`，M2/M3 前缀 `3a4d38c1`。
- 没有增加超时、删除检查或把部分阶段改称完成。完整身份见 [HIA_BACKEND_AUDIT_20261230.json](HIA_BACKEND_AUDIT_20261230.json)。

这证明已有后端实际编译自身，并能对源码修改形成新固定点；不等于编译器形式化正确性。`whole_HIA_language_self_hosted=false` 和 `compiler_correctness_formally_proved=false` 仍是真实状态。

classic 单映像受 128 函数、1,536 块、8,192 操作等边界约束；模块化路径已能把更大编译器拆成多个真实组件。这里是单映像/模块限制，不是全语言总上限。应继续模块化闭环。

本轮修复的 Native Core Emitter 将 7 个控制方法迁到实际 HIA continuation，仍使用 18 类宿主对象原语、Code 对象和 ELF 包装。它与 468,872-byte 自宿主 HIA 编译器是不同路径：后者在明确 v8/v9 范围内由 HIA 解析、检查和发码，后续独立 CLI 可无 Python 执行。不能把前者描述成整个 Core 完全无 Python。

整套工具链还需覆盖前端、verifier、模块/链接、协议、Agent 控制、存储、安装、Worker 生命周期及 Runtime 默认路由。当前 Runtime 138 个声明 handler 中，39 个已登记原生路由（38 direct owners、1 packed owner），99 个尚未登记，公开合格默认路由计数为 0。部分未登记项已有候选源码与测试，不能说完全没写，也不能仅改登记数字宣布完成。

标准 provider 仍运行选定 `python_executable -m hepta.hia_agent_worker`。若干 M3/原生对象 profile 仍为 compile-only，明确拒绝 evaluate/adopt/rollback/slot。组件存在与默认生产调用链完全原生需要分别验证。

## 4. Agent 接入与上下文优化

源 catalog 已声明 describe、artifact、read、context、inspect、candidate、verify、emit、evaluate、adopt、rollback、slot_status 共 12 个工具。Agent 应先发现精确语言、目标、profile 和证明域；不必依靠训练记忆猜测 HIA。

建议继续现有接口，保持以下关系：

```mermaid
flowchart TD
    A["Agent：目标、工作负载、候选方案"] --> B["可移植 Core 与显式机器计划"]
    B --> C["确定性检查、降低与直接编码"]
    C --> D["独立行为与最终机器字节验证"]
    D --> E["测量结果与完整成本"]
    E --> F{"达到接纳条件？"}
    F -->|是| G["绑定版本采用；保留回滚与在途调用"]
    F -->|否| A
```

改变算法的候选应重新检查完整 Core，并验证所需的返回、trap、效果与资源关系。保持 Core 的优化则通过显式 machine plan 选择布局、寄存器、立即数或帧；后端验证计划并确定性编码，再独立验证实际产物。上下文目标不能改变原本算术、权限或 ABI 语义。

已有 machine plan v1–v5 覆盖部分布局、块顺序、对齐、选择指令、受限寄存器分配和栈槽压缩；它还不是通用自动内联、向量化或全程序优化器。Agent 可替代启发式优化搜索，但语义检查与最终字节验证仍必须保留。

动态优化还需满足摊销条件：预计执行次数乘以每次成本降低，必须覆盖模型调用、构建、验证、测量和部署成本。缓存键应绑定源码、CPU、OS/ABI、profile、工作负载和证明身份。失败或更慢候选同样计入成本；未知模型外部成本记录为 unknown，不能填零。无需每次函数调用都重新请求模型。

### 本轮实际 MCP 调用

安装中的 operator-pinned 服务实际完成 `describe → artifact/context → candidate → verify(Core) → emit → verify(final ELF) → evaluate`。canonical v1 的 u8 identity 函数对 23、0、255 三个输入的原生返回全部正确，进程完整结束并确认终止。

生成 shared ELF 为 13,712 bytes，SHA-256 为 `9e71f66e16e4f1648d33a992a86fb4f881681d709022ec23fc1659bdcaee79f3`。Core admission、encoding check、独立 Safe Core 最终字节 lowering refinement 分别在其明确范围内 proved；假设与未证明义务见 [HIA_LIVE_MCP_OBSERVATION_20261230.json](HIA_LIVE_MCP_OBSERVATION_20261230.json)。

基线和候选有意使用同一产物，结果 unchanged，未 adopt；该实验验证管线和行为，不证明速度优势，也未切换生产槽位。

本会话客户端 callable schema 与 live discovery 有差距：这里只有 11 个可调用 HIA 工具，缺 hia_slot_status；candidate enum 只暴露 v1，而 live catalog 描述 v2。需核对部署 tools/list 及客户端/Facade 投影后定位，不能单凭此观察断言故障在哪一层，也不能将仓库提交视为当前服务已升级。

## 5. 形式化安全及与 Rust 的比较

详细实现、精确 CI 和本轮 102 项严格 gate 见 [HIA_VERIFIER_AUDIT_20261230.md](HIA_VERIFIER_AUDIT_20261230.md)。需要分别建立 Core 接纳、优化行为关系、最终机器字节实现、实际加载执行四项保证，不能用其中一个代替其余。

已有 Lean 模型证明、有限域 SMT 行为验证、独立 x86/ELF 语义及部分 Linux 实际加载字节绑定。最终字节 verifier 另行建模给定机器输入，并用篡改、错误优化、伪造 receipt 和 loader 条件作负向控制；它比仅重跑同一 emitter 比较哈希提供更独立的证据。

但 `whole_language_soundness_proved=false` 仍是真实状态。Safe Core 有块数、操作数、ABI 参数、借用区间、机器文本等界限；当前 Agent 最终 ELF 域更窄。Python 模型、Z3、ISA 模型、调用方、加载器及硬件前提仍属于信任基础。

Core 优化验证保持第一个具体 trap code；现有 native ABI 的机器证明观察返回/非返回 abort 及调用者内存效果，不保持全部细分 trap code。要求跨后端完整诊断一致时，需要版本化 trap ABI 并同步实际调用者、后端与证明。

对明确规格，HIA 可证明普通 Rust 借用检查并不直接证明的具体性质，例如所有已接纳输入的函数返回规格、精确内存效果或受限域终止。这不等于 HIA 整体已比 Rust 安全。比较需要对齐 unsafe/FFI、并发、目标及系统环境。RustBelt、CompCert、seL4 都明确各自证明范围与外部假设，配套 verifier 报告列有一手来源。

证明正确性也不自动保证最优速度；只有证明相应检查在给定语义和调用前提下冗余，才能安全删除它们。

## 6. 性能：对等实验并未支持全面领先

直接 emitter 与显式 machine plan 提供可观察、可修改的优化接口，不推出所有程序都严格快于 Rust/C++。简单程序可以由不同系统生成同样的最优指令。

[保留的 matched reader 实验](../../experiments/hia_records_matched/README.md) 使用相同新算法、语义和工作流；Rust/C++ 保留 O3、native CPU tuning、LTO 与静态链接。

| 对比 | 首轮 | 复测 |
| --- | ---: | ---: |
| 新 reader 相对旧 HIA 工作流提速 | 34.30% | 36.05% |
| 新 HIA 工作流相对 Rust 耗时增加 | 16.27% | 11.78% |
| 新 HIA 工作流相对 C++ 耗时增加 | 21.57% | 18.20% |

以上为每轮 24 passes 的 paired wall ratio 中位数，不能与 marginal median 混算。原记录保留 132,480 次子调用与 17,856 次 workspace conversion；主差距集中在 reader CPU，部分 packer/writer 优势没有消除完整流程差距。这是具体 Linux x86_64 历史实验，本轮未伪称重新运行全部测量，也不能外推所有程序和设备。

优化应优先处理实际 reader 热段、访存、寄存器和调用开销，用独立验证保护支持域内的改写；在相同算法、安全语义和强基线下报告延迟、吞吐、大小、内存、能耗与摊销，保留失败及更慢样本。

## 7. 跨平台和手机

| 路线 | 已有能力 | 当前边界 |
| --- | --- | --- |
| Linux x86_64 hosted direct | primitive Core v1–v9、直接对象/shared 输出 | Python 宿主、目标 ABI 和验证域限制 |
| Linux x86_64 selfhost | HIA 编译器、v8/v9 有界路径及模块组件 | 工具链整体仍含 hosted orchestration |
| Linux AArch64 direct | 直接对象路线及声明的 v1–v9 支持 | 不等于 Mac/Android ABI 或完整产品 |
| macOS ARM64 hosted scalar | Mach-O scalar producer、实际平台 observer | 公开范围为受限 v8 scalar |
| Android ARM64 hosted scalar | ELF scalar producer、设备 observer 和映射检查 | 受限 scalar；不等于 JNI/APK、App 操作或 NPU |
| Windows | 尚无同等级合格默认路线 | PE/COFF、Win64 ABI、loader 和测试闭环需完成 |

Mac/Android 公开 scalar profile 限单函数、单块、0–6 个 u8/u32/u64 参数、一个返回、至多 64 个支持操作和无通用 effects。更广 ARM64 原生组件研究已存在，但不能当成公开路线全部合格。

一套源码应指共同 Core/模块语义加明确 target profile 和平台能力适配；不是同一机器二进制跨 x86、ARM、ELF、Mach-O、PE。手机 CPU 能执行 HIA 不代表已经实现 Hexagon NPU/GPU、Android 生命周期、权限、App 操作或 foundation model。

本轮已在连接实际 Android 16 ARM64 设备的开发主机复现源身份 blocker：检查器错误要求所有 tracked 文件为 mode 100644，而仓库有合法 100755 脚本。修复按 Git owner execute 位生成模式，保留完整清单、字节、符号链接和最终 tree 检查。新增七项独立 Git oracle 回归，严格 Android 源 gate 共 20 项通过。最终物理设备结果见配套执行记录；源 gate 本身不代表手机资格已通过。

## 8. 语法升级方向

保持语义稳定，优先完成组合、发现与诊断：

- v1 保持 canonical interchange，v2 便利语法确定性展开并保留 source map。
- 模块 import/export、命名空间、签名、effects、返回借用、ABI 的 schema、检查器、原生前端和示例同步升级。
- owner/borrow/move/drop 展开与错误应可检查，避免模糊自动推断隐藏未完成的生命周期。
- Core 与 machine plan 分离；目标对齐、寄存器、布局、ABI 由目标 profile 管理。
- loop invariant、函数规格、结构化 trap 等新语法必须同时有真实验证语义和消费者 gate。
- 发布精确版本、可运行示例、拒绝示例、支持矩阵和安装身份，供 Agent 先发现再调用。

## 9. 本轮工程修复与后续验收

本轮执行三类修复：Emitter 保留新增 emit_function hook 和完整七方法 AST，增加 continuation 片并更新真实原生产物摘要/打包清单；Android 全树身份按 Git 模式计算并增加独立 oracle 回归；Runtime 在请求预检与成功回报绑定两处一致识别两类 workspace import，并修正说明中已过时的硬编码 source-pair。Runtime 新回归先在原实现复现两项错误，现行 catalog、retained contract、compile-only 和执行权限限制保留。

| 顺序 | 工作 | 闭合标准 |
| --- | --- | --- |
| P0 | 新精确提交的源、原生和平台 gate | 输入/产物/工具身份、失败控制和清理结果齐备；取消、未运行不算通过 |
| P0 | Runtime/Hepta/客户端投影配对 | 同一 catalog 的承诺接口实际可调用，旧版本拒绝明确，恢复路径可用 |
| P0 | 原生默认 Worker 生命周期 | 编译、验证、评价、采用、在途调用、回收、回滚、重启恢复均通过真实默认路线 |
| P0 | verifier 扩域与模型连接 | 完整 Core 接纳到模型的对应，循环/资源/调用义务，最终字节与实际加载绑定 |
| P1 | 公共跨目标语义和 ABI | 同一 fixtures 在 Linux/Mac/Android 实际 CPU 执行；Windows 独立完成 |
| P1 | 工作负载性能 | 同算法、同安全语义、强 Rust/C++ 基线、多设备重复和完整优化成本 |
| P1 | 整套 HIA 迁移 | 每项宿主依赖均有可替代原生实现、真实调用资格和恢复，再移除旧依赖 |

绝对环境安全和所有程序严格更快不能用有限 gate 证明完成。应完成具体且足够强的语义、安全、性能和平台目标，并逐项提供可复核证据。整个原目标尚未标为闭合，也没有用定时续研替代实际执行。
