# 当前 HIA 审计与持续实现

**整体仍为 OPEN。** HIA 已有独立语法与语义、直接机器码后端、限定自举及实际 MCP 入口。完整 Core 自托管、全语言绝对安全、对 Rust/C++ 的总体性能优势，以及全部局域网设备交付，尚未成立。

当前已发布修复为审计分支 [Hepta b6020051](https://github.com/TrillionniumFoundation/Hepta/commit/b6020051d146601d8ba2a270f9d0f76c0331ec47) 与 [Runtime a4b8afc5](https://github.com/TrillionniumFoundation/hepta-runtime/commit/a4b8afc537fa7eaa1789d4469a9053d887819711)。它们不是 main；最近读到的 main 分别是 Hepta 9821f0f6 与 Runtime 7616e33b。b602 自身 Formal 已通过，Source／Native 以及 a4b8 自身 Rust／共同 MCP 当前排队，旧版本结果不转授。

阅读入口：[完整审计](audit/HIA_ARCHITECTURE_DECISIONS_V38_ZH.md)、[职责矩阵](HIA_RESPONSIBILITY_MATRIX_A6095_ZH.md)、[Agent 启动指南](HIA_AGENT_STARTUP_A6095_ZH.md)、[自托管缺口](HIA_SELFHOST_FRONTIER_A6095_ZH.md)、[优化与性能](HIA_OPTIMIZATION_AND_PERFORMANCE_A6095_ZH.md)、[平台与手机](HIA_PLATFORM_MATRIX_A6095_ZH.md)、[证据索引](audit/evidence/v38/index.json)。

## 当前来源与实际结果

| 对象 | 已确认 | 尚待完成 |
|---|---|---|
| Hepta b602 | 3,446 叶、93,996,115 B；唯一父 4d3。官方两轮生成后仅 SUPPORT 变化，1,206 项来源接合，另四份生成物逐字不变；自身 Formal 154 个唯一测试通过、零 skip。 | Source／Native 当前排队。 |
| Runtime a4b8 | 9,758 叶、408,560,955 B；唯一父 adfc。三文件／六补丁块修复 workspace 捕获并配对 b602；原有五项＋新增四项 Source 全通过，原 workspace 完整字节数据回归通过。 | 自身 Rust 与新的共同 MCP 当前排队；无生产激活。 |
| 父 Hepta 4d3 | Formal 154 个唯一测试通过；同次 58 件 Lean／machine 原件已完整连接。 | 原 Source 129、Native 64 个前置测试后因旧 SUPPORT 拒绝，失败保留。 |
| 生成 c315 | 两轮各五条正式命令均 exit0；五产物在两轮及 final 字节一致；64 件命名原件完整读回。 | 派生生成不授予 Source／Lean／SMT／Native／MCP 资格。 |
| 父 Runtime adfc | 自身 Rust 的 30 个实际步骤全成功；两模式 Rust 共 5,713 次 PASS 观察／2,881 个不同 binary＋ID。Python 952 次观察，951 PASS／1 skip；742 个打印 ID 规范化后 713 个具名 ID。HIA catalog 15 项、REA ledger 29 项控制及正式 check-mapping 通过，229 工具仍 OPEN、0 qualified。 | 共同 MCP 旧场景通过；compiler-source 在派发前因大 workspace 误走小文本接口而拒绝。三个 Rust artifact 仅核日志元数据，未读 ZIP 正文。 |
| 历史 Hepta 1f8 | Source 977、Formal 152 唯一测试；Native 1,638 次 PASS／1,515 个不同打印 ID、cold 11/11、language 1,242/1,242。 | 仅限原来源；大 Native ZIP 正文补读仍开放。 |
| 宏观 Source 控制 | 固定 28 文件／27 实际载入模块，53 方法通过；原两项派发前预算与五项时钟控制保留。 | Source/mock 范围，尚无真实 Agent 完整成本和净收益。 |

发布：[b602](audit/evidence/v38/hepta-b602-publication.json)、[a4b8](audit/evidence/v38/runtime-a4b8-publication.json)。实际新作业：[Hepta Source／Native](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49493382523)、[Hepta Formal](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49493382424)、[Runtime common](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49497863004)、[Runtime Rust](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49497863122)。

b602 自身 Formal 的[CI113 原日志](audit/evidence/v38/ci113-b602-original.log.txt)与[Root复核](audit/evidence/v38/ci113-b602-root-review.json)已保留。新 Formal artifact 目前只核日志上传元数据，旧4d3的58件原文仍按原来源记录。

## compiler-source 首因已修复，新 MCP 结果待定

同次 22,294,750 B report 已完整读取。原 workspace 为 1,161,321 字节／字符，旧调用使用最大 65,536 字符的 utf8 接口，客户端在请求落盘与派发前拒绝；之前 43 次 compiler 调用已完成，candidate／verify／emit 尚未发生。

a4b8 将同一完整 workspace 独占写入既有管理员输入根，以原 path 接口绑定实际 SHA 与精确长度。原 FD、根与文件权限、所有者、链接数、前后身份及返回完整摘要都检查。原 inputs 根、权限、8 MiB schema 上限、四 owner、十二份 producer 原件与各时限保持。既有 198 个测试函数正文未改；新四项覆盖大输入、既有文件／symlink、文件身份、变更与伪造回执。

Source9 实际九项全部通过、零 skip；原 workspace 全字节回归独立经过真实 catalog 校验和 recording client，旧 utf8 分支拒绝、新 path 接受。它是纯数据验证，没有执行 MCP、原生编译或采纳。新配对需自己取得 fresh cold、worker/backend、四 owner 及完整场景结果。

[原错误投影](audit/evidence/v38/ci107-actual-error-projection.json)、[完整 report 核对](audit/evidence/v38/ci107-actual-report-root-review.json)、[修复审阅](audit/evidence/v38/runtime-path-root-review.json)、[Source9 Root](audit/evidence/v38/runtime-path-source9-root-review.json)、[Source9 独立复核](audit/evidence/v38/runtime-path-source9-peer-review.json)

## 固定程序的证明与最终字节已接合

CI108 的 58 件选定原件共 386,159 B。完整 ZIP SHA 与 1,363 件 CRC 已核；Root 完成 316 项内容关系核对，独立审阅者另读这 58 件并逐字核同。三次 Lean 调用为正例 exit0、两 Core 负例 exit1，每次调用均保留六项定理的依赖报告（原两项＋新增四桥）。

正例 SMT 为 sat 后五个 unsat。object 与最终 ELF 的负例各只改一个 opcode 字节，原第五查询 SAT 后拒绝，第六项未到达。实际反例输入 0 与 1073741824，原模 2^32 加法返回 1073741824，变更的减法返回 3221225472。

实际回执仍将 Lean kernel result consumption、完整 ISA refinement、Python checker soundness、loaded image、native execution、execution authority 六项标为 false。固定程序的模型等价没有扩大为全语言或真实系统的无条件安全。

[完整原件束](audit/evidence/v38/ci108-selected-originals-capsule.json)、[Root](audit/evidence/v38/ci108-selected-root-review.json)、[独立复核](audit/evidence/v38/ci108-selected-peer-review.md)

## 主线新增的一次 Agent 首次 CLI 试用

Hepta 9821 相对 a860 仅有 40 条 docs 变化，与 b602 的 1,206 项 source authority 无交集。其新增记录固定在历史 b32：一名新对话参与者进行 15 次 CLI 命令，含 8 次发现、3 次 verify、4 次 build；两次格式错误及修正保留，同一小型 u32 Core 生成 Linux x64、Linux ARM、Mac ARM、Android ARM 四种对象。

独立审阅者完整核 153 件原始归档成员、全部 15 套命令/owner/流及四个对象。控制者随后另用 C caller 验证 Linux x64 对象的 4,108 个有限输入；这两条控制者命令不算入 Agent 的 15 次。三个 ARM 对象未执行，知识隔离仍属程序性设置，也缺完整模型交互、token 和成本。该观察支持一次公开发现与修正成功，不授予 b602/a4b8 的 MCP 或一般化学习资格。[原件复核](audit/evidence/v38/main9821-fresh-agent-peer.md)

Runtime main 7616 只更新另一条历史 audited 配对及文档；其 330,970 B catalog 与本审计分支的 522,325 B catalog 不同。没有覆盖当前新配对或借用其结果。[两路径审阅](audit/evidence/v38/runtime-main7616-root-review.json)

## 按依赖推进的关闭条件

| 目标 | 下一项可核验条件 |
|---|---|
| 最新 Hepta／Runtime | 新源码自身三门、Rust 和共同 MCP 终态及原件通过；若失败按实际首因修复。 |
| 全 Core 自托管 | 先交付当前 compiler 的显式 primitive-v8 raw-workspace→x64 ET_REL 入口，复用已有 HIA pipeline；补齐同 FD、有界流、绝对期限与发布回读，再扩 composite／nominal lowering 和完整覆盖。 |
| Agent 与 NDU | 保留完整模型交互、用量与所有失败成本，比较宏观搜索／验证／测量／停止决策的净收益；未知费用保持未知。 |
| 安全 | 逐步扩大证书与机器语义范围，明确可信基础和运行假设；以具体性质比较 Rust 及其证明工具。 |
| 性能 | 同语义、同安全条件、同目标和充分优化的 Rust/C++ 基线，测试真实运行、尾延迟、代码/栈及完整优化成本，保留无收益结果。 |
| LAN 与手机 | 逐 ISA／ABI／OS／driver 取得加载、权限、运行与 Runtime 远程控制证据；CPU 对象生成与 GPU/NPU 接入分别验收。 |

历史失败、未读原件与未知终态保留。不声明全部 blocker 已关闭，或已完成 40 小时连续执行。
