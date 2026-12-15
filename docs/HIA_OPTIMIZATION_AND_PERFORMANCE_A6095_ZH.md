# 当前 direct x64 优化职责与性能证据

## R57 当前已核结果

已完成的真实 MCP 验收绑定 [Hepta 4e49ae94](https://github.com/TrillionniumFoundation/Hepta/commit/4e49ae94601dfc000218a929ac12c354da412134) 与 [Runtime 85be54b0](https://github.com/TrillionniumFoundation/hepta-runtime/commit/85be54b00fbe151c7bae272e3cd63dda5ca372c2)。CI157 的 151 个选中单元测试全部通过、零跳过；三个场景各自的 18／41／15 项断言全真，实际调用 11 项 HIA 工具。冷启动 11 项及语言覆盖 1,242 项分别通过；两个有限自举执行方案各覆盖全部 256 个 u8 输入。Worker 的 JSON／日志层仍使用 Python，compiler-owned 完整 f0 与 complete-pipeline source 场景仍是编译对象边界。三份大报告的完整正文和所选原件已核，不把归档全部 8,272 个成员声称为已独立完成语义审计。[真实 MCP 原件复核](audit/evidence/v38/r57-ci157-real-mcp-root-review.json)

Runtime 的四项 HIA 合同矩阵全部通过：两个 default 模式各 193 项、两个 c703 模式各 179 项，共 744 次观察、193 个不同测试 ID，零选中失败／跳过。该提交普通 Rust CI159 也已成功结束：all-features／no-default-features 分别 2,885／2,840 次通过，去重为 2,887 个 binary/test ID；分别报告 46／34 次跳过。34 组 Python 共 952 次观察，951 通过、1 跳过，其中 742 个可逐名核对。23 段实际 shell 命令与冻结工作流逐字相等。三个原始 artifact、43 个完整成员核对了取消与同 owner 恢复、stderr 背压回复及有限 ZIP 结构检查。[矩阵](audit/evidence/v38/r57-runtime85be-contract-matrix.json)、[CI159](audit/evidence/v38/r57-ci159-runtime-root-review.json)、[artifact 复核](audit/evidence/v38/r57-ci159-artifact-root-review.json)

[Hepta 70bcd773](https://github.com/TrillionniumFoundation/Hepta/commit/70bcd773ce063419eee533abfd3532efb2356e19) 自身完整 Source 已在 CI158 通过：17 组、1,059 个不同测试 ID、零跳过。CI154 的 selected 证明链也已通过：Source29、证据检查7，以及九次 Lean 检查中预期的五接受／四拒绝。独立复核重建了实际 Lean 输入、真实 Core／SSA 绑定及全部九次检查。它证明限定程序在明确模型中的性质，不扩展为整个 Python 实现或物理 ISA 的正确性。该提交自己的 Native CI156 在原 180 秒 keyword 总限额内超时，失败保留。原归档已定位相邻重复源码扫描；四路径修复候选 7f5566b1 已双审，保持全部 38 阶段、两 worker、固定点、前后来源验证和原限额。正式生成载体 b50c4b10 的十条官方命令全部成功，两轮及最终的五份派生正文逐字相同；随后 Source8 因测试夹具漏接原 PROFILES 常量报 10 项 NameError，原失败及缺少 after-tests 映射的证据 HOLD 保留。夹具修复 [f5b629c1](https://github.com/TrillionniumFoundation/hepta-runtime/commit/f5b629c1077c1ebcb0f78c92f352ee8d3205151f) 已双审并发布，仅恢复受原源码 AST 约束的常量绑定和相关身份；产品源码、八方法、两轮生成及限额均不变，等待新提交自己的结果。[首次失败](audit/evidence/v38/r57-ci162-generation-failure-root-review.json)、[夹具后继](audit/evidence/v38/r57-native-scan-r2-publication.json)[Source](audit/evidence/v38/r57-ci158-source-root-review.json)、[证明 Root](audit/evidence/v38/r57-ci154-selected-proof-root-review.json)、[证明独审](audit/evidence/v38/r57-ci154-selected-proof-peer.json)

与 main 的接口冲突已实现为 [bd5874cc](https://github.com/TrillionniumFoundation/Hepta/commit/bd5874ccb94fd4419ce6555224d269672c9d0ac2)：以 de567cf3 为唯一父，13 个路径改变，3,415 个原叶及全部 1,142 项 SUPPORT authority 保持；来源闭包和新的五字段输出均已接合。新提交自己的 Formal CI160 已通过 152 个不同测试、零跳过，八段命令与该提交的工作流逐字相等；selected CI161 的 Source29、证据7及九次 Lean 中五接受／四预期拒绝也已通过，96 份完整原件与 3,428 叶完整 Git 树已核。Source／Native 仍须各自终态，旧提交结果不转授。[自身 Formal](audit/evidence/v38/r57-ci160-main-formal-root-review.json)、[自身 selected](audit/evidence/v38/r57-ci161-main-selected-root-review.json)[移植复核](audit/evidence/v38/r57-selected-main-port-root-review.json)、[发布](audit/evidence/v38/r57-selected-main-port-publication.json)

Android R4 的浮点 timeout 被 API 拒绝，历史链接和目标执行次数仍为零。R5 对请求剩余 timeout 取整数下界，12 项 Source 控制和独审后，唯一一次实际运行的五阶段均成功。两个准备阶段先于原 120 秒验收时钟；链接／部署／执行在不重置时钟的 57.535 秒内验收，8 个实际 C ABI 返回值匹配。结束后的原件回读错误及 EVIDENCE_HOLD_AFTER_FINITE_OBSERVATION 保留；独立保存恢复已完成，3,327,172 B 完整状态从保存端逐字回读相同。Root 的 1,672 项数据核对及独审核到全部 89 份阶段原件、13 次内部捕获和 7,192 B 最终文件与手机前后完整回读相同；恢复没有重跑链接、ADB 或目标。[R4](audit/evidence/v38/r57-android-r4-hold-root-review.json)、[R5 修复](audit/evidence/v38/r57-android-r5-source-root-review.json)、[R5 原件与恢复 Root](audit/evidence/v38/r57-android-r5-actual-root-review.json)、[独审](audit/evidence/v38/r57-android-r5-actual-peer.json)

ARM64 固定对象的实际五项证明已通过并经 Root 独立复核：一项 SAT 非空性、四项 UNSAT，完整 172 B／43 指令与原 864 B ET_REL 对象绑定，owner／worker／outer 均为 0，13 份 owner 原件齐全。实际捕获 2.3021994028240442 秒。它只覆盖原 Python／Z3 模型中的固定对象；R5 的最终 PIE 中完整函数仍为相同 172 B，八处实际 C 调用和动态重定位不覆盖函数均由独立 ELF 解析核实；这项文件绑定尚不等于 PIE／ET_DYN 装载内存、C 调用方或整个进程的语义证明。[实际对象证明](audit/evidence/v38/r57-arm64-actual-root-review.json)

整套 Core／Worker 自托管和逐设备交付仍有具体缺口。高性能以明确工作负载、设备和全部成本下的净收益验收；无条件绝对安全、对所有程序普遍超过 Rust／C++ 不作为可保证关闭的工程结论。

下文的 b602、R53 至 R56 段落是各自封存时点的源码与证据记录；其中“当前”“待”不能覆盖本节的新终态。历史失败和原预算保留。

以下18正文性能深读的历史基线为 Hepta `b6020051d146601d8ba2a270f9d0f76c0331ec47` / tree `2ae3add5a324e44976ffabbcd09109ee20fa765f`。已独立读取完整3446行 map `6cacd167236acbcca284090d40c7ae321aeb9d73`，与其唯一父4d3的全图逐项比较：仅官方 SUPPORT 改变，本文18个完整源码正文逐字不变。该18正文基线的初审没有运行编译、测试、SMT、Native或benchmark。在该历史时点，b602自身Source1027与Formal154已实际通过，Native另行跟踪；下文R53记录实际cold失败和新增Source修复，均保留各自来源。

**默认 direct x64 是确定性 lowering 加封闭计划检查；不是自动执行全程序盈利优化的管线。** 仓库另有真实的受限优化与 LLVM 研究路线，故“完全没有优化”也不准确。以下核对了实际入口、生产者、验证器、另行选择的优化接口和历史协议，不从单个 emitter 或关键词缺失推断全仓能力。

| 方向 | 当前源码中的实际能力 | 不能据此承诺的性能 |
|---|---|---|
| 默认生产入口 | `build_core(backend="native")` → `build_program_machine` → emit → 独立再准入/再生成 → link/inspect。默认object，shared默认ld；无隐式LLVM fallback，也未在此链插入fold/guarded/expansion。 | receipt 明确 `implicit_profitability_optimizer_used=false`；可复现生成不是盈利搜索。 |
| 默认栈槽 | reference `_Function` 给每个block参数/SSA结果留slot，标量按8 B word；未显式寄存器化的load/store经rbp。另有edge staging、调用参数/结果数组和临时空间；保留类型归一化、必要trap与边界检查。 | 这是实际搬运/栈空间成本；不能直接等同DRAM访问或固定周期。边参数先暂存再写目标，不能为省搬运破坏并行赋值/回边语义。 |
| 显式register plan | v3固定callee-saved集合；v4另准入受限leaf r8/r9。独立核closed-block inclusive lifetimes、干涉、全边staging和leaf opcode inventory；另有有限布局、对齐、短立即数、scratch register/scalar-select选项。 | 验证调用者给出的assignment，源码明确不是register allocator/profitability search。已选值使用寄存器，但canonical slot仍保留，callee-saved还需保存；不保证缩栈或更快。高层build wrapper不接收machine_plan，低层emit/compile才显式接收。 |
| SSA / 模块优化 | Core为被验证的SSA。`fold_constants`扫描模块、但每block重建常量环境，只提出已知且不trapping的标量替换。`verify_optimization`对v1–v7保留CFG、接口、有序resource/call skeleton，独立核值、首trap、barrier operands。 | SSA表示不等于全局GVN、全程序调度或自动全局寄存器分配。这里的模块范围验证和块内提案不能改称任意全程序优化；超界/unknown仍拒绝。 |
| call / loop | 有显式闭合single-block leaf call expansion与独立trace checker；也有特定counted byte-sum guarded reduction，保留入口guard和原慢路并核归纳条件。 | 不是任意递归/跨模块inline或通用loop transformation。展开、guard和双路径可能增大代码；VM fuel/call-depth不在对应优化等价范围。这些build API走LLVM，未自动接入默认direct。 |
| LLVM / vector | 独立LLVM路线检查实际Clang20+，使用 `-x ir -O3 -fPIC`；有闭合zero-init elision、guarded outline及特定SSE2 byte-sum：16 B psad.bw、8 B tail、scalar remainder，保留逻辑/物理范围检查。 | routes标为research/reference、非Agent默认入口。SSE2形状严格，checked-add、写入、call、其他stride等不在白名单；存在实现不等于当前全输入Native/性能资格。未逐pass观测，不能因-O3推断每个循环都向量化。 |
| profile / PGO / LTO | 当前默认direct link与普通LLVM build命令没有PGO/LTO flags。仓库保留历史IRPGO/LTO强对照协议；后台optimizer消费有限候选/测量，作排名、重验及有条件发布。 | 历史协议不是当前默认构建链的自动PGO。后台代码明确不证明global optimality/performance improvement；profile数据或一个winner不转签为普遍速度优势。 |

入口/direct依据：[Core API](https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/hepta/hia_core_api.py)、[routes](https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/hepta/hia_routes.py)、[native CLI](https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/hepta/hia_cli_native.py)、[native emitter/build](https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/hepta/hia_program_native.py)、[x64 encoder](https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/hepta/hia_machine_x64.py)、[machine plan](https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/hepta/hia_machine_plan.py)。

其他优化依据：[optimization](https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/hepta/hia_optimization.py)、[guarded optimization](https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/hepta/hia_guarded_optimization.py)、[call expansion](https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/hepta/hia_call_expansion.py)、[optimization contract](https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/hepta/hia_optimization_contract.py)、[LLVM producer](https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/hepta/hia_program_llvm.py)、[byte-sum](https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/hepta/hia_byte_sum.py)、[entry layout](https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/hepta/hia_entry_layout.py)、[background optimizer](https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/hepta/hia_background_optimizer.py)。历史边界见[IRPGO review](https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/docs/HIA_LEGACY_IRPGO_REVIEW_20261029.md)与[IRPGO protocol](https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/experiments/hia_legacy_queue/IRPGO_PROTOCOL_20261029.json)。

## 成本能具体说到哪里

默认reference lowering的优化空间可定位为栈往返、edge/call搬运、检查/慢路和保存寄存器的代价。它也允许显式native helper owner替换部分lowering/encoding；本文没有重新资格所有owner的性能。表中slot观察指无替代owner/plan的reference path。

CI108固定四操作selected fixture的实际receipt记录frame128 B、object .text293 B、57 decoded instructions/55 symbolic steps。它们是布局/模型数量，不是CPU retired instructions、耗时或与其他语言的比较。约0.0557 s的wrapper记录是验证成本，不能当目标函数运行速度。原件是4d3的 `compilation.json`、`positive/validation.json`；58件capsule `1c156c6fb1d80d4591ffdf1cf54a28e87e6ed95c`，独立审阅 `70d94284779243390a053438c874eb1865fbd771`。这是旧实际观测，不改称b602自身新执行。

## Agent / NDU 主导时仍需确定性lowering

Agent可以决定尝试哪个Core变换、合法register/layout plan或workload profile，再用实际测量排序。其提案和测量声明不能替代独立准入及来源检查。现有接口把proposal、verification、artifact publication分开；保留确定性lowering，才能把明确选中的程序与计划可复现地实现为ABI、指令、relocation和最终字节，并对同一输出作验证。

“Agent主导优化”负责搜索和选择；确定性代码生成负责实施明确选择。新增certificate→final-image query连接的是固定选定程序与机器模型，不证明Agent总能找最优方案，也不把证明变成执行授权。Python/Z3、caller/loader及完整ISA尚未精化等假设仍然保留。

当前第六义务只覆盖固定 selected v6 四操作实例及既有 Safe Core 子集。表中的 LLVM 向量化、其他 loop/call 变换和所有 machine plans 并未因这次结果自动获得证明；候选若超出现有解码/语义边界仍须拒绝。

## 最小有用的下一步与缺失benchmark

先固定一个现有checker真正能接收的负载，比较同一Core的默认direct产物与一个既有合法plan/受限提案；不扩大profile来放行候选。若解码或义务不支持候选，保持拒绝/unknown。分别量化代码/栈变化、编译/验证/搜索总成本，以及真实目标的steady-state/tail latency。这是后续建议，本次没有生成或运行新候选。

当前仍缺：同算法、数据布局、ABI、整数/错误语义与检查策略的强C++/Rust对照；固定工具版本/CPU；同条件重复测量、失败及无收益样本、代码尺寸/栈峰值；PGO training与held-out分离。旧[machine-plan contract](https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/docs/HIA_AGENT_MACHINE_PLANS.md)与[finite workload report](https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/docs/HIA_AGENT_MACHINE_WORKLOAD_RESULTS_20261107.md)不能替代当前数据。

**“所有程序都比C++/Rust更快”不是当前证据支持的结论，应明确拒绝这种普遍速度承诺。** 能审查的目标是在声明的语义/安全范围内，对具体负载找到并实测更好的候选，同时保留慢于基线的结果。

## 精确核读范围

18个完整正文按4d3与b602全SHA图逐项核验。1f8→4d3完整50叶delta中，这18项仅Core API、routes、CLI native三项改变；其余direct/plan/优化实现保持1f8字节。4d3→b602全部3446行仅SUPPORT改变，18正文全同。这不是声称穷尽每个研究目录或未读后继。

| 路径 | 字节 | Git blob |
|---|---:|---|
| hepta/hia_core_api.py | 11514 | `3e218ba3b9b982daad38ae2bf0ed913ac2e50711` |
| hepta/hia_routes.py | 9016 | `45feabc7c7b87a951da63f1eb1e70c9219cf4929` |
| hepta/hia_cli_native.py | 28848 | `9bfb418119301130e54b8a3ec765edb14f4fd40b` |
| hepta/hia_program_native.py | 52502 | `b5ffa3f9266cf5c8e6bfb8cf90050bf58a1dd973` |
| hepta/hia_machine_x64.py | 15167 | `18c19c5424406c246ce7ca979a83d91581b839e1` |
| hepta/hia_machine_plan.py | 14956 | `813ef7502aa58fbd157397f0dda1e90869ef3c61` |
| hepta/hia_optimization.py | 25804 | `7702e176559377f53e430f0af4aa5ec29e650d72` |
| hepta/hia_guarded_optimization.py | 25800 | `a9e1c04ebcfa459a2f9a0154604aaf8d71f0510c` |
| hepta/hia_call_expansion.py | 22259 | `16e35e4c103cea16df90a0670d77515bc5830a32` |
| hepta/hia_optimization_contract.py | 12329 | `603a112c0366e9c3478104d998d08d27929b5fec` |
| hepta/hia_program_llvm.py | 59581 | `3a86ba4757ca4af584671e90f686a20e00524370` |
| hepta/hia_byte_sum.py | 11201 | `12501ee831388b28e97e5766897cc6fd64569b12` |
| hepta/hia_entry_layout.py | 6899 | `f01c13610246254aa924408ba6d532e5720275fa` |
| hepta/hia_background_optimizer.py | 29432 | `808135dc72c5a3d7b24954fde3383d3ba2337c42` |
| docs/HIA_AGENT_MACHINE_PLANS.md | 13756 | `d5f79658ecd5331d3d5e23937701d3f21cfc6c4f` |
| docs/HIA_AGENT_MACHINE_WORKLOAD_RESULTS_20261107.md | 6731 | `f8a46ffd2d3779e88349e646f1b1ae2d7fec6dc2` |
| docs/HIA_LEGACY_IRPGO_REVIEW_20261029.md | 4455 | `c4b4631fafcbbf5bf269ae948afa3c3506bc3335` |
| experiments/hia_legacy_queue/IRPGO_PROTOCOL_20261029.json | 4152 | `9ba171c26aefd794039be5f916ef302e8b210e11` |

b602完整map：`6cacd167236acbcca284090d40c7ae321aeb9d73`（952563 B；SHA-256 `84d8179b1ce900be94174c6a1325d420f93b9a1cfd553bbba28fdf6ed938f338`）。实际publication原件：`bdb07acd732562398ba7ef70dcc7579c8a57a117`（1152 B；SHA-256 `abd0c3a290a4cca24d89395ae21e2cb57e1d19d599df7d705e14efc3b01d2273`）。二者已全文GET/hash；本文未请求新ref/原Actions端点。源码存在、有限测试、数学/模型等价与实际性能测量分别陈述，不互相转授。

## R53：真实 cold 失败与复制开销

CI114的b602/a4b8完整cold在原180秒预算内超时，清理实际完成。38个验证阶段中36份返回报告全部检查为真，但阶段索引仅33份完整封存，不能把局部通过改成完整资格。完整原件已保留；这不是调大时限或减少原检查的理由。[CI114 Root](audit/evidence/v38/ci114-a4b8-root-review.json)

已选改动只消除三类冗余复制：observer消费完整workspace尾部改为memoryview；精确bytes拼帧采用一次join，bytes子类保留原运算和错误行为；归档复用同一份完整canonical manifest bytes及其digest。完整wire、所有17项字段、独立ZIP回放、原件新鲜读取和容器hash均保留。workspace-view原Source8已实际通过；之后组合源码自己的完整observer9项加archive15项也实际通过，24/24、0skip，两项原文范围独立。组合补丁已发布376dcc；这些单元结果不证明cold提速。[Source8](audit/evidence/v38/observer-view-source8-root-review.json)、[组合Source24原件](audit/evidence/v38/combined-copy-source24-capsule.json)、[组合独审连接](audit/evidence/v38/combined-copy-source24-root-peer-join.json)

原记录中的3,234,856,960字节是累计workspace载荷；它不是可归因的耗时。墙钟减native时间还混合了调度、进程、IPC与重叠，不能用来预测复制补丁的提速，更不能当生成机器码优于C++/Rust的比较。新的完整cold结果及相同语义的目标性能实测仍须独立取得。

## R54：新增实现与性能结论的边界

公开pipeline的Source14通过，CI119正式生成通过，86b Formal154通过。37fa保留CI122实际生成结果并修正组合Source隔离；Agent Source8的120秒超时仍在定位。反复的来源读取是源码可见的成本，尚未测得其占比或证明为超时首因。NDU成本表须计入这类校验、失败和诊断成本。[Source8原结果](audit/evidence/v38/ci122-source8-root-review.json)、[最新状态](CURRENT.md)

LAN R2已实际生成Linux x64 1,024 B、macOS ARM64 524 B、Android ARM64 864 B三种对象，源码和完整二进制已独立接合。方法的2.53秒是对象生成阶段观察，不是目标程序运行时间；尚无同语义C++/Rust强基线或重复计时。对象字节数、栈帧和不同ISA的文本长度均不能推出速度优势。[完整对象复核](audit/evidence/v38/lan-desktop-r2-root-review.json)

下一项性能验收仍须固定同算法、整数语义、检查、ABI与硬件，分别记录代码大小、栈/寄存器、稳态与尾延迟、构建和证明成本，并把模型推理、候选搜索、失败尝试和测量成本纳入NDU净收益。编译器后端保持确定性，Agent可显式选择算法/数据布局/融合/专门化和受检机器计划；目前不存在覆盖所有程序的全局最优或普遍胜过Rust/C++结论。

## R54桌面ABI观察的成本边界

固定799来源生成的Linux x64对象已由独立C caller完成8项有限输入调用，247 B HIA代码及两处链接重定位已接合到最终PIE。记录的15.849秒是包含链接、控制与中间读回的case时长，不是函数延迟或吞吐量；没有因此声称快于Rust/C++。同一大报告的分页成本正在由CI123实际原记录定位，也不能把读取优化冒充机器代码优化。[桌面ABI原件复核](audit/evidence/v38/lan-desktop-c-root-review.json)

## R55 新增成本证据（历史时点）

CI129原Source8耗时84.487秒，CI138相同八方法在120秒超时，前五完成、第六未完；保持原预算，正在由逐项observer核实重复来源校验成本。Mac ABI8的61.843秒含约59秒编排，桌面15.849秒也含链接与读回，都不是函数benchmark。旧CI123的407次read共1,088.327秒是传输成本，16→64KiB页不能推出实测4倍收益。没有新增普遍胜过Rust/C++或全局最优结论。[CI138](audit/evidence/v38/ci138-generation-source8-root-review.json)、[Mac](audit/evidence/v38/lan-mac-c-r2-root-review.json)

## R56：删除一次冗余检查，保留真实成本边界

af5cb在complete-pipeline bridge中删除一次冗余producer.check_selection，紧随其后的installation_manifest仍即时完整重验来源，producer入口也保留自己的即时完整检查。没有新增缓存、跨请求复用或“上轮已通过”的布尔凭据；原16个调用点、Core准入、输入和输出身份、原期限与拒绝门保留。多个故障同时存在时的首个错误顺序及瞬态并发观察窗口不保证逐事件相同，受信进程／宿主文件假设也未升级。[修复独审](audit/evidence/v38/r56-source8-fresh-check-fix-peer-review.json)

| 观察 | 实际数值或结果 | 只能说明什么 |
|---|---|---|
| CI138旧Source8 | 原120秒上限触发，前5方法ok，第6未完、后2未进入 | 原失败成立；源码中的重复扫描不是已测得的唯一耗时根因 |
| CI141修复后专项Source8 | unittest 103.943秒；命令104.807741527秒，8/8、零skip；原120秒保持 | 该固定来源的一次专项门通过，不是与旧runner配对的性能实验 |
| CI143同源完整Source | 1,059唯一ID全过；其中Agent8为88.486秒，原120秒保持 | 独立的完整产品Source结果；不能将不同作业耗时差写成优化百分比 |
| CI140分页Source2 | 两个mock-edge控制通过，完整工具／来源身份接合 | 分页正确性与边界通过，不是16→64KiB的四倍传输加速实测 |
| 7e741 CI142 Native1／设备ABI8 | 公开编译链对象构建及旧固定设备输入实际通过 | 说明代码路径真实运行；没有强Rust/C++基线，也没有目标延迟／吞吐benchmark |

CI129的84.487秒、CI138的超时、CI141的104.807741527秒与CI143的88.486秒来自不同实际作业，机器调度、文件系统及其他成本未受控，不能选最快值或把差值归因于一行修改。CI141的两轮生成、完整来源图和产物相等说明正式身份闭合；不证明稳定时延或全体请求都在此时长内完成。[CI141原件](audit/evidence/v38/r56-ci141-generation-source8-root-review.json)、[CI143普通门](audit/evidence/v38/r56-ci143-4e49-full-source-root-review.json)

“高性能＋强安全”的下一步应落到一个具体负载：Agent提出算法、布局、融合或现有可验的寄存器／机器计划，确定性后端实现它，独立checker先确认所声明的语义和资源前提，再比较真实目标与强基线。默认栈槽的搬运、edge/call staging、显式plan的保存成本与检查慢路都有具体源码责任；不能由Agent提议直接删掉这些语义。若新候选超出checker域，保持拒绝或unknown，另补真实模型连接，不能用“AI认为等价”替代。

净收益应把模型推理、token／费用、失败搜索、编译、证明、捕获、传输和运行都计入。重复热点可以用合法、范围明确的验证复用降低成本，但复用必须有输入／源码／工具／配置身份、有效期和失败撤销条件；本次修复没有实现这种缓存。当前没有普遍胜过C++/Rust、完整全程序最优、所有循环自动向量化或所有平台共同加速的证据。受限功能正确性、更强的局部机器性质与较低总成本可以逐项取得，彼此不自动推导。

## R57 实际成本与性能结论

CI157 的 leaf 与 shared 执行方案均用 artifact_bytes 指标；基线和候选均为 13,168 B，improvement_ratio=0，outcome=unchanged。全部 256 输入结果正确支持功能接线，未支持速度改进；报告明确 net_optimization_benefit_proved=false，外部成本不全。[原件](audit/evidence/v38/r57-ci157-real-mcp-root-review.json)

现有 64 对同候选池 NDU 记录为 64 对选择相同、64 对 NDU 较慢。普通选择合计 4.460608 ms，NDU 938.923222 ms，模型调用为零。该结果评价有限选择器成本；不能解释为真实 Agent 宏观策略已有效，也不能否定更昂贵搜索中的潜在作用。[NDU 源码与原件](audit/evidence/v38/r57-protocol-ndu-review.json)

70bc 的 Native CI156 在原 keyword 180 秒总预算内超时。原归档完整保留：38 阶段中 32 阶段完成，6 阶段未完成；完成阶段的 4,158 个不同检查 ID 不转授未完成部分。多例阶段接近总限额，后四阶段尚未执行。四路径修复候选 7f5566b1 复用同一次新鲜 validate_contract 的来源结果，删除紧邻的重复全源码扫描；前后完整来源验证、输入身份、固定点、隔离进程、归档回读、全部负例和原 180 秒限额保留。Root232 项静态接合与独审完成，b50c4b10 已完成十条原生成命令，但 Source8 夹具缺少 PROFILES 绑定而失败；双审后的夹具后继 f5b629c1 已发布。原8方法与限额保留，后继完整原资格仍须另验。静态统计的 68 次已进入路径／72 次完整矩阵重复读取不能直接换算为节省时间。[候选复核](audit/evidence/v38/r57-native-scan-root-review.json)

比较分为两层。隔离后端／机器计划成本时，固定算法、布局、整数与内存语义、ABI、输入和设备；评价 Agent／NDU 整体时，固定问题、可观察语义、输入分布、设备与搜索预算，允许算法选择。两层均对照强优化 GCC／Clang／Rust 构建，报告最终程序、构建、证明、失败搜索、模型推理及部署摊销；保留无收益样本。默认 direct 的栈槽、受检机器计划和有限 LLVM 路线各自测量，结果不互相转授。
