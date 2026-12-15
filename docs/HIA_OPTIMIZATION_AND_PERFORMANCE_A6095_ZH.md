# 当前 direct x64 优化职责与性能证据

## R56 当前进展

本轮生成与初始MCP配对的产品基线为[Hepta 4e49ae94](https://github.com/TrillionniumFoundation/Hepta/commit/4e49ae94601dfc000218a929ac12c354da412134)与[Runtime 58f0](https://github.com/TrillionniumFoundation/hepta-runtime/commit/58f0e7ea4d31ad597673e1b90171cbc63fb2eb5b)。CI141的十条正式生成命令及原Agent Source8全部通过，零skip；Source8命令耗时104.807741527秒，原120秒上限不变。CI140分页Source2 R3也已2/2通过、零skip。CI138超时、CI139准备HOLD及更早失败均保留为历史，不改记成功。[CI141](audit/evidence/v38/r56-ci141-generation-source8-root-review.json)、[CI140](audit/evidence/v38/r56-ci140-source2-r3-root-review.json)

7e741自己的CI142 Native已成功，67组1,646次通过观察／1,523个唯一ID，cold11/11及公开Native1通过；这是该历史来源的结果。4e49完整Source已由CI143实际通过：17组1,059个唯一ID、零skip；其配对MCP已在CI148的45分钟总额度下取消；前两份MCP摘要18／41项通过，第三compiler-owned场景未完成，artifact正文未读。[CI148](audit/evidence/v38/r56-ci148-mcp-cancelled-root-review.json)MCP载体22394只改58f0的一份工作流，不能把旧Native、专项Source或当前main的结果移给它。[CI142](audit/evidence/v38/r56-ci142-7e741-native-root-review.json)、[CI143完整Source](audit/evidence/v38/r56-ci143-4e49-full-source-root-review.json)、[当前配对准入](audit/evidence/v38/r56-current-pair-admission.json)、[完整当前状态](CURRENT.md)

Runtime22394的独立HIA contract矩阵四项均失败：CI144／145的两个c703模式各179个选中ID、178 PASS／1 FAIL；CI146／147的两个default模式各193个选中ID、191 PASS／2 FAIL，均无选中skip。默认catalog SHA预期与retained-schema旧外层断言分别过期。新后继85be54b0已发布：保留全部旧断言，明确检查complete外层，并仅把MCP作业总额度45→60分钟；原操作预算不变。新的Rust、四项矩阵与MCP结果尚未取得。[四项原件复核](audit/evidence/v38/r56-ci144-147-contract-matrix-addendum.json)、[三路径独审](audit/evidence/v38/r56-runtime-three-loop-closure-peer-review.json)、[实际发布](audit/evidence/v38/r56-runtime-three-loop-closure-publication.json)

旧Runtime22394的普通Rust作业随后在CI149失败：首个all-features组于20个binary选中2,885项，2,883 PASS／2 FAIL，316.261秒；仍是同一默认SHA与retained外层断言，没有新增失败类型。另有46项runner报告的skip位于该2,885项之外，后续依赖步骤未执行，不能记为普通CI通过。新85be的普通Rust、四项合同矩阵与MCP共六个job已观测为QUEUED，尚无任何新终态。[CI149 Root原件复核](audit/evidence/v38/r56-ci149-old-runtime-rust-root-review.json)、[85be初始排队状态](audit/evidence/v38/r56-runtime85be-initial-queued-status.json)

固定工作分支与另行观察的main分开：后续main读取已见Hepta de567cf3（PR1313）和Runtime ba5360fc。新named-binding与4e49现有certificate扩展输出存在跨文件格式／来源闭包冲突，尚未合并；静态审阅没有授予新执行资格。[main增量独审](audit/evidence/v38/r56-main-freshness-static-review.json)

以下b602与R53至R55段落保留各自固定源码及封存时点；其中“当前”“待验收”均属当时记录。R56当前状态以上文和本页R56小节为准，历史结果不改写。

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
