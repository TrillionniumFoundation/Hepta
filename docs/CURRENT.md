# HIA 全仓审计：当前结论与实际推进

**HIA 已是一门具有独立语法和语义的语言，也已有直接生成机器码的后端；整套 Core 自托管、全语言绝对安全、普遍快于 Rust/C++、全部设备统一交付，仍未成立。** 当前整体状态为 **OPEN**。本页汇总当前判断；每项结果绑定自己的源码、工具、输入和设备。

当前已发布代码为 [Hepta 376dccd8](https://github.com/TrillionniumFoundation/Hepta/commit/376dccd80b29cf83bf625dd8197efcf58a85b7c5) 的 pipeline 保管及三处复制修复与 [Runtime a4b8afc5](https://github.com/TrillionniumFoundation/hepta-runtime/commit/a4b8afc537fa7eaa1789d4469a9053d887819711) 的大 workspace 路径修复。CI116 已实际生成 R2 对应 SUPPORT，两轮结果一致，经独立复核发布为父提交8862；随后复制补丁已发布，四份新源码的派生身份将随整合候选正式生成。它们在审计分支，并未宣称已进入 main 或已部署到安装服务。

本次对 Hepta 3,446 文件、Runtime 9,758 文件的完整来源图进行了身份审计，并深入核读语言、后端、Core 准入、自举、Agent/MCP、NDU、验证器、平台路线与实际 CI。完整文件清单覆盖不表示每个历史文件都已同等深度逐行证明；不编造全仓完成百分比。

阅读入口：[详细审计及历史证据](audit/HIA_ARCHITECTURE_DECISIONS_V38_ZH.md)、[职责矩阵](HIA_RESPONSIBILITY_MATRIX_A6095_ZH.md)、[Agent 启动指南](HIA_AGENT_STARTUP_A6095_ZH.md)、[自托管缺口](HIA_SELFHOST_FRONTIER_A6095_ZH.md)、[优化与性能](HIA_OPTIMIZATION_AND_PERFORMANCE_A6095_ZH.md)、[平台与手机](HIA_PLATFORM_MATRIX_A6095_ZH.md)、[证据索引](audit/evidence/v38/index.json)。

## 一、用户问题的明确判断

| 问题 | 当前判断 | 决定性边界 |
|---|---|---|
| HIA 是否独立语言？ | 是。显式 `hia-asm.v1`、结构化 Core、类型、effects、ownership、CFG 等构成自己的语法与规则。 | 实现程序当前含 Python，不使输入语言变成 Python；JSON 只是表示。语言独立与编译器自托管分别验收。 |
| 是否直接翻译为机器码？ | 有。direct x86-64 路线自行选择和编码指令并写 ELF 对象，不经过 LLVM 或外部 assembler。 | 链接、装载、运行库、内核及硬件仍有职责。类型/ABI/寄存器/重定位的正确性义务仍存在。 |
| 能否用 HIA 写自身整套 Core？ | 已有多个 HIA 原生组件及有限编译器固定点；完整公开编译链尚未闭合。 | Python 输入桥、部分 composite/nominal 路线、默认 API、worker/service/SQLite 等不能从有限 B1=B2=B3 推成已退役。 |
| 是否需要 MCP/tools 让 Agent 学会？ | 需要稳定的可发现合同；仓库已实现 11 项 HIA MCP 工具。 | 先发现 schema、语法、示例、目标、限制，再形成候选及实际收据。新 pipeline API 与现有服务部署仍需接线和同源验收。 |
| 优化能否完全由上下文 AI 主导？ | 搜索与选择可以由 Agent 主导；后端仍须确定性实现所选程序和计划。 | ABI、编码、分配和独立检查不是可删除的“优化黑盒”。Agent 也不能用自己的声明替代验证。 |
| NDU 能否优化宏观行为？ | 可以把候选次序、验证深度、复用、测量与停止策略作为优化对象。 | 既有宏观控制测试支持控制逻辑，尚未证明真实 Agent 的完整成本或净收益。 |
| verifier 能否给绝对安全并全面超过 Rust？ | 不应作绝对承诺。可以证明明确前提下的具体功能、资源或机器性质。 | 现有模型、checker、宿主、FFI、loader、硬件与权限仍在可信基础内；比较须包括 Rust 的证明工具与同等假设。 |
| 现在是否全局优化并普遍快于 Rust/C++？ | 没有此证据。默认 direct 仍有栈槽路线；另有显式计划及有限变换和研究路线。 | 需要同算法、语义、检查、ABI、硬件和强优化基线的实测；直接机器码本身不保证更快。 |
| 一套代码是否覆盖 LAN 和手机？ | 五个公开 profile 提供不同范围的对象生成；源码交集内可以分别面向多目标构建。 | 同源码不等于同 binary，也不等于目标加载、执行、App API 或 GPU/NPU 可用。Mac/Android 当前公共 scalar 路线有限。 |

源码与合同逐项定位见[职责矩阵](HIA_RESPONSIBILITY_MATRIX_A6095_ZH.md)及[优化源码核读](HIA_OPTIMIZATION_AND_PERFORMANCE_A6095_ZH.md)。

## 二、这轮实际结果与修复

### b602 Source 已通过，共同 cold 失败保留

Hepta b602 自身 Source 的 **1,027 个唯一测试通过，零 skip**；Formal 的 **154 个唯一测试通过，零 skip**。Native 是另一作业，后续终态独立记录。Source 中 87 项宏观控制包含原 53 项，不能再把 53 加入总数。[Source 原日志](audit/evidence/v38/ci115-b602-source-original.log.txt)、[Root](audit/evidence/v38/ci115-b602-source-root-review.json)、[独立复核](audit/evidence/v38/ci115-b602-source-peer-review.json)

Runtime a4b8 配对 b602 的 CI114 中，Source128、Runtime 构建及 language 1,242/1,242 已通过，但原 cold owner 在 **180.186452785 秒超时**，完整清理已观察。cold 总资格停在 6/11；默认 MCP 因缺少完整 cold 资格返回 HOLD，后续 Typed、Resource、四个 v2 owner 和 compiler-source 场景跳过。因此 path 修复在这个新场景中尚未执行，不能标成修复成功，也不能归罪为它执行失败。[原日志](audit/evidence/v38/ci114-a4b8-original.log.txt)、[完整原件束](audit/evidence/v38/ci114-actual-originals-capsule.json)、[Root](audit/evidence/v38/ci114-a4b8-root-review.json)、[独立复核](audit/evidence/v38/ci114-actual-peer-review.json)

同次实际六个 generation 输出都返回；B1=B2=B3 完整字节相同。38 个验证阶段中，36 份已返回报告的 4,962 项布尔检查全真，阶段索引则只有 33 份完成封存，不能混成 38 阶段全过。最终资格文件没有产生，不能把“缺少文件而未成立的四个条件”写成四个已证实实现错误。**180 秒、两个 worker、原完整 oracle 和 fresh execution 条件保留。**

### Runtime a4b8 自身 Rust 已取得新结果

CI117 的30个实际步骤全部成功，含fmt/check/clippy、两种feature模式的nextest及release控制。Rust为2,879＋2,834＝5,713次PASS观察，按binary/ID去重为2,881个；两组另有46/34个skip。Python为952次观察，951 PASS/1 skip；742个打印ID中29个是同方法别名，规范化具名ID为713，另210个dot观察不能推断总unique。HIA catalog15和REA ledger29项控制已通过，REA对照仍229 OPEN、0 qualified。三个artifact目前只读日志元数据；本作业成功不替代CI114共同cold失败。[新Rust原日志](audit/evidence/v38/ci117-a4b8-rust-original.log.txt)、[Root与计数](audit/evidence/v38/ci117-a4b8-rust-root-review.json)、[原ID逐项独审连接](audit/evidence/v38/ci117-a4b8-root-peer-join.json)

### pipeline 的公开入口基础已经修复

[5be8 源码](https://github.com/TrillionniumFoundation/Hepta/commit/5be8e3072c78153abc8f4177ad27455a3e435e57)修复 `compile_pipeline` 的操作系统边界：有界同 FD 读取 manifest/镜像/输入、密封镜像、完整有界 stdout/stderr、原 leader 清理、从入口到发布回读的同一绝对期限、独占 staging 与失败时撤回本次产物。原 HIA 四阶段算法和旧 Native 方法保持。

专项 Source9 实际通过，使用 60 文件的冻结闭包；它是 Source/mock 验证，并非 Native 或全 Core 自托管。20 秒既有期限保持，最终关闭出错也不能遗留成功产物。[修复 Root](audit/evidence/v38/pipeline-r2-root-review.json)、[独立审阅](audit/evidence/v38/pipeline-r2-static-peer.json)、[Source9 原件](audit/evidence/v38/pipeline-r2-source9-capsule.json)、[发布](audit/evidence/v38/pipeline-r2-source-publication.json)

CI116 使用同一正式方法实际执行两轮、每轮五条原生成命令，十条全部 exit0，Python 3.14.10／jsonschema 4.26.0。64 个命名记录完整保留；两轮完整来源图与五产物相同。只改变 SUPPORT 中两份 R2 源文件的 SHA，另四产物逐字不变。生成资格不替代 Source、Native、MCP 或实机运行。[生成原日志](audit/evidence/v38/ci116-r2-generation-original.log.txt)、[Root](audit/evidence/v38/ci116-r2-generation-root-review.json)

公开 `build_core_pipeline_object` 已完成实现及独立静态审阅，并与上游子进程I/O改动精确合流为九路径候选。Git对象 `a246515e7557c0f7610ddcd3c790cef57e717e80`、tree `43a870c4f6eb62d0c451fbea264f786530357fe4` 已逐项回读，3,449文件/94,108,123 B；本次快照尚未移动代码分支。它保留全部函数与既有exports，要求独立manifest SHA、实际源码根及从公开入口开始的同一至多20秒期限；输出未执行的x86-64对象，发布前检查原进程capture和精确ELF符号。九项公开入口Source加五项I/O Source已定义并分选，实际Source14与同源Native1仍待执行。它不是第六个build profile，也没有扩展安装版或MCP权限。[候选完整源码](audit/evidence/v38/complete-source-candidate-bundle.json)、[Root复核](audit/evidence/v38/complete-source-candidate-root-review.json)、[独立合流复核](audit/evidence/v38/complete-source-candidate-peer-review.json)

### 三处复制优化保留完整检查

三处改动分别消除 observer 对完整 workspace 的额外 Python owning slice、普通 bytes 拼帧中的中间复制、归档 manifest 的重复 canonical 编码。完整 wire、17 个 uint64 字段、独立 ZIP 回放、原文件新鲜读取和最终容器验证都保留。

workspace-view 单独 Source8 已实际通过；frame/archive 完成独立静态审阅；四路径组合的完整 observer Source9 加归档 Source15 已一次实际通过，共24项、零skip，物化六个源文件并核实实际导入。原件表明处理了约 3.23 GB 的累计 workspace 字节，这只是数据量，**没有换算成提速百分比，也没有宣布 cold 已修好**。[Source8](audit/evidence/v38/observer-view-source8-root-review.json)、[frame/archive peer](audit/evidence/v38/frame-archive-static-peer.json)、[组合Source24原件](audit/evidence/v38/combined-copy-source24-capsule.json)、[组合Root](audit/evidence/v38/combined-copy-source24-root-review.json)、[已发布376dcc](audit/evidence/v38/combined-copy-publication.json)

Runtime主线另更新为 `7a32775a…`，相对7616仅两路径变化：历史共同流程把Hepta固定来源改为58062，文档补充该来源的cold记录。四处子进程I/O调用改动确实不在376中，已纳入上述候选；但另一份来源的142.935秒cold不能签当前候选，也不能用较旧的窄流程覆盖当前完整场景。[主线两路径原文核对](audit/evidence/v38/runtime-main7a-source-pin-review.json)

## 三、Agent 接入与真实设备观察

现有安装服务的 `h_hia_describe` 与服务器签发引用的 `h_hia_read` 已实际成功读回 manifest、backend、compiler、target。它声明 Linux x86-64／SysV AMD64、primitive v1–v8 direct 对象、非自托管、不使用 LLVM/外部 assembler/隐式 profitability optimizer。安装版 catalog/worker/backend 三份身份已记录，**尚未与审计源码对齐**；这次只读发现没有新增 candidate、verify、emit、evaluate 或 adopt 结果。[只读公共投影](audit/evidence/v38/installed-mcp-and-lan-readonly-observation.json)

| 设备 | 本轮实际读取 | 尚缺的关键证据 |
|---|---|---|
| AI MAX／ai395 | Linux x86_64，Ryzen AI MAX+395 | 当前 HIA 版本的对象、链接、loaded bytes、权限和运行收据 |
| 台式机／desktop | Linux x86_64，Xeon E5-2673 v3 | 同上；不能用另一台 x64 机器的运行代替 |
| pocket4 | Linux x86_64，Ryzen AI 9 HX370 | 同上；Android 容器/App 任务另属其系统环境 |
| Mac | Darwin arm64，Apple M5，32 GiB | 当前有限 Mach-O 路线的 linker/SDK、装载及 ABI 运行验证 |
| ROG | 固定硬件读取失败 | 可达性、实际 OS/ISA、安装与执行全部仍待确认 |
| AI MAX 所连 Motorola | XT2551-3，Android 16/API 36，arm64-v8a，QTI SM8750 | 当前 Android 对象、Bionic/JNI/宿主、加载和执行；NPU 另验 |

手机数据来自原 USB 设备列表与按实际 serial 选定的八项 `getprop`，两次任务均 exit0、完整输出、空 stderr；公开证据省略 serial 与私有地址。本次没有启动 App、安装 HIA、改权限或运行新 HIA 目标。[手机只读补充](audit/evidence/v38/attached-android-readonly-observation.json)

ai395/pocket4 的 `/dev/accel/accel0` 可见不等于 HIA 已能用 NPU。五个 CPU build profiles 也没有提供 Windows PE/COFF＋Win64 或通用手机加速器后端。详见[平台矩阵](HIA_PLATFORM_MATRIX_A6095_ZH.md)。

## 四、下一步按依赖关闭

| 顺序 | 交付与关闭条件 |
|---|---|
| 1. 同源资格 | 完成 R2、复制组合和公开 producer 的实际生成、源码门及新的完整 Native/cold；失败保留首因。再配对 Runtime 跑所有 MCP 场景，不能跳过失败门或借旧 PASS。 |
| 2. 公开 pipeline | 固定 current compiler 和独立 manifest 身份；真实 Core → workspace → 完整 HIA pipeline → 对象，检查 exports/imports、完整输入/产物/收据、总期限、拒绝与失败清理。Source 和真实 Native 分别验收。 |
| 3. 产品接入 | 为该精确入口补 discovery、source-export/安装合同与 Rust provider 选择；保持权限、owner、请求身份及 compile-only 边界，不能由 Agent 自选路径扩大权限。 |
| 4. 全 Core 自托管 | 列出所有语法/Core/复合与 nominal 形式的覆盖矩阵；关闭宿主 payload 依赖，取得当前编译器自己的完整冷固定点、不同种子/独立验证及实际产品调用链证据。 |
| 5. 安全证明 | 扩大具体性质和机器语义范围，证明检查器/证书边界并列明 TCB；对 Rust＋其证明工具使用同等假设，保留 unknown/unsupported。 |
| 6. NDU 与性能 | 固定同语义强 C++/Rust 基线，记录完整模型交互、费用和失败搜索成本；测 steady-state、tail latency、构建/验证成本、代码/栈及无收益案例。 |
| 7. LAN 与手机 | 对同一允许的源码交集分别构建各 ISA/ABI 对象，再逐设备验链接、装载、权限、调用与 Runtime 集成；CPU、系统 App API、GPU/NPU 各自验收。 |

总成本包含模型推理、候选生成、证明、构建、测量、失败重试和实际执行。未知成本保持未知；一次更快的函数或一次通过的模型查询不能代替整体净收益或系统安全。

历史失败、未读原件和未完成资格继续保留。本页不声称全部 blocker 已关闭，也不声称已经完成 40 小时连续运行。
