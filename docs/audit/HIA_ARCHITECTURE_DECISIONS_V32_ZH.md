# HIA 整仓架构审计与实际闭环进展（V32）

**当前结论：HIA 已有独立的类型化汇编语言、有限范围的直接机器码后端和真实自举证据；整套 Core、后端、工具与服务全部由 HIA 自身实现的闭环仍然开放。**本轮已将实际合格的 Hepta 与 hepta-runtime 配对非强制快进到各自 main，随后继续推进原编译器的可写资源和控制流依赖。

证据冻结时间：2026-12-14 00:21:44 UTC。

本报告冻结当前证据，不把尚在运行的任务写为通过。完整源身份、原始日志、主审读取范围和限制见 [主审证据索引](evidence/v32/root-verification.json)。历史报告保持原结论与原时间，后续结果另行更新入口。

## 一、对原问题的直接回答

| 问题 | 当前判断 | 支持判断的实际边界 |
|---|---|---|
| HIA 是不是独立语言？ | 是，属于类型化、带效果与资源语义的抽象汇编。 | 拥有自己的语法、Core、操作与检查规则；现存 Python 实现依赖需要单独核算。 |
| 能否由汇编器直接生成机器码？ | 已有实际成立的有限路径。 | Linux x86_64 原生对象与链接链，以及 ARM64/Mach-O、ARM64/ELF 有实测；各 profile 的支持范围不同。 |
| 能否自行写自己的整套后端 Core？ | 部分编译器功能和构建阶段已成立，整套闭环未完成。 | 当前仍有宿主解析、准入、物化、构建、资源与服务职责；原始 f121 闭包仍待接入。 |
| 是否需要结合 Runtime/MCP？ | 需要稳定的可发现工具契约；现有 Runtime 已实现该方向。 | 11 个实际工具，当前正式 MCP 40 项检查通过；Typed 工作区仍是编译资格。 |
| 优化是否可完全由 contextual AI 承担？ | 可以由 Agent 提出并选择高层改写，确定性 lowering 与后端规则仍须存在。 | 模型候选必须接受语义、权限、字节身份与实测约束，模型本身不充当证明。 |
| NDU 能否从宏观行为改善代码？ | 架构上可行，目前没有真实模型收益证明。 | 实际 CLI 的隔离能力不兼容，模型调用数为 0；已有选择器对照不代表 AI 发现优化。 |
| Verifier 能否保证绝对安全、全面超过 Rust？ | 无条件命题不成立；可对明确定义的性质提供条件证明。 | 114 个抽象模型、152 项 Formal 测试和部分加载控制，不等于全实现到机器码的精化证明。 |
| 汇编器是否能全局优化并保证超过 Rust/C++？ | 当前没有这个能力或保证的证据。 | 有限规划与三个内核的混合性能结果，不能推出全程序全局最优。 |
| 一套代码能否覆盖局域网所有设备和手机？ | 同一抽象 Core 跨目标已有有限实证；完整应用覆盖尚未完成。 | Mac 与 Android 使用相同 22 份输入，分别实际运行 11 个程序、868 个用例；系统服务、App、GPU/NPU 仍需各自接入。 |

这张表区分语言定义、实现语言、后端支持、当前资格和最终目标。指标与源码位置见后文各节及 [源树统计与证据索引](evidence/v32/root-verification.json)。

## 二、独立语言与直接机器码后端

判断独立语言，应看它是否有自己的语法、类型、指令语义、效果与资源规则，以及这些规则是否由实际工具执行。HIA 符合这个方向。其函数、块参数、SSA 值、操作、终结器和资源类型构成独立的抽象汇编；它不是要求程序员直接写某一台 CPU 的每条物理指令。

这种抽象汇编仍需解决寄存器或栈槽、调用约定、指令选择、跳转与重定位、对象格式、装载和陷阱行为。即使产品把执行这些职责的组件命名为“汇编器”，这些职责也不会消失。Agent 可以在输入侧选择算法、函数布局、数据结构和具体操作，后端仍应按照确定性规则生成可核验的机器码。可对照 [LLVM 官方代码生成职责说明](https://llvm.org/docs/CodeGenerator.html)。

当前 x86_64 的有限原生 graph/object/linker 链确实承担了生成与链接工作。Mac 和 Android 的 HIA 代码对象由当前宿主实现直接发出 ARM64 指令；目标观察程序使用外部工具链构建。这意味着两件事同时成立：HIA 负载存在直接发码路径；整个测试、装载和系统适配过程仍有宿主与外部依赖。详见 [Hepta main 正式 Native 原日志](evidence/v32/hepta-e639-native-original.log)、[Mac 主审](evidence/v31/mac-e639-root-native-review.json) 与 [Android 主审](evidence/v32/android-e639-root-native-review.json)。

推荐保持以下职责分工：

~~~mermaid
flowchart TD
    A["Agent：理解目标与提出候选"] --> B["Runtime：契约、上下文与权限"]
    B --> C["HIA：类型化程序与效果"]
    C --> D["Verifier：规格与准入"]
    D --> E["确定性后端：ABI、指令与对象"]
    E --> F["受控执行：原字节与实际目标"]
    F --> G["评测与采用、回滚"]
    G --> A
~~~

图中的 Verifier 当前并未完成对全部后端实现的证明。执行反馈可以影响下一次候选选择，不能反向改变已冻结的资格记录。

## 三、自我闭环要按实际职责验收

| 闭环层 | 必须成立的条件 | 当前状态 |
|---|---|---|
| 语言表达 | 能表达自身解析、类型、效果、资源、CFG 与发码逻辑 | 已有真实 HIA 编译器源码，模块化闭包仍受 profile 限制 |
| 执行 | HIA 生成的代码承担相应职责，输入输出有实际身份 | 已有有限原生职责；宿主职责仍在 |
| 构建 | 明确种子、完整来源、阶段一致性、变异拒绝 | 已有 B1=B2=B3 与 M1≠M2=M3 的实际冷启动 |
| 安装与服务 | 安装后不隐式依赖工作树或旧 worker，接口与资源齐全 | 既有安装／MCP 门禁有效，整套 HIA 原生服务替代未完成 |
| 信任 | 规格、检查器、后端、装载和运行字节之间关系明确 | 有局部证据，完整实现精化和可信基础压缩仍开放 |

B1=B2=B3 说明这些阶段在指定来源和环境中产生相同字节；M1≠M2=M3 增加了有实际输入变化的对照。相同缺陷仍可能在多个阶段重复，因此阶段相等不能单独证明语义正确，也不能自动消除种子、运行时、操作系统和硬件假设。当前实际冷启动见 [可写 v2 原始公开结果](evidence/v32/borrowed-write-v2-native-public-result.json) 和 [主审检查](evidence/v32/borrowed-write-v2-native-root-review.json)。

新工作版本 b384d12 的完整受跟踪源树为 3319 个文件、88,361,328 B。其中 198 个 .hepta 文件共 23,734,049 B，1330 个 .py 文件共 18,298,873 B，包目录内 Python 文件为 239 个。Core-only 检查器限定五个目录，计入 1311 个 Python 文件；另有 19 个受跟踪 Python 文件不在它的目录范围。完整树统计覆盖这些文件，目录级计数不能替代全树计数。

这些数量不构成“重写完成百分比”。部分 HIA 文件由生成器产生，大文件、测试、证据和业务职责的权重也不同。审计覆盖整仓清单、关键执行链、接口、源身份和实际门禁；没有宣称逐行人工阅读所有 3319 个文件。精确统计及排除清单见 [主审索引](evidence/v32/root-verification.json)。


## 四、已合入 main 的版本与新工作版本

2026-12-13 23:57:25 UTC，主审在读取实际 ref、分支策略和提交关系后，使用 expected_sha 与 force=false 将两仓 main 快进；随后再次读取实际 ref。Hepta 前进 7 个提交、behind=0；Runtime 前进 10 个提交、behind=0。没有改变分支保护规则，没有把分支更新写成服务部署。原件见 [main 快进记录](evidence/v32/main-fast-forward.json)。

| 范围 | 固定身份 | 实际资格 |
|---|---|---|
| Hepta main | [e63949fb5030ad5f916a6626dc0ed84a0c02c94c](https://github.com/TrillionniumFoundation/Hepta/commit/e63949fb5030ad5f916a6626dc0ed84a0c02c94c)，tree e11a01fbe6948b48c511daf82e1ead369976da70 | 正式 Source、Formal、Native 均 success |
| hepta-runtime main | [71cd458a91e8e963c616c0cbe1512ca48743e53d](https://github.com/TrillionniumFoundation/hepta-runtime/commit/71cd458a91e8e963c616c0cbe1512ca48743e53d)，tree 7d211640a0e35f3215b959799bce05591b1c3554 | 正式 MCP 40 项检查全部 true，原 artifact 已核验 |
| Hepta 新工作版本 | [b384d12ab74f4304d6a44ae7e1c4b704de4707f1](https://github.com/TrillionniumFoundation/Hepta/commit/b384d12ab74f4304d6a44ae7e1c4b704de4707f1)，tree c3dad732bf1df159a4483d0f7fc57811a587ba8f | Source 834、Formal 152；本地 fresh cold 11 与可写 Native 4 通过；正式 Native 尚未终态 |

e639 正式 Source 是 14 组、826 个不同测试 ID；Formal 是 4 组、152 个不同 ID。正式 Native 的 90 个步骤全部 success，原日志含 62 组 unittest、1613 次测试观察、1490 个不同 ID，123 次为重复执行。部分包装器另报的案例数字未加入这组分母。原日志中三个分两行输出的测试记录已正确计入，最初少计三条的解析被纠正，未改变任何产品或原始日志。见 [e639 Source](evidence/v31/hepta-e639-source-root-review.json)、[Formal](evidence/v31/hepta-e639-formal-root-review.json) 和 [Native](evidence/v32/hepta-e639-native-root-review.json)。

b384 正式 Source 保留全部原 826 个 ID，增加 7 项可写来源测试及 1 项工作流检查，共 834 个不同 ID；Formal 仍为实际 152 项。最后 Source 组含 651 项，正式环境为 Python 3.14.10。正式 Native 为 run 49175535894／job 151276066890，冻结时仍运行，旧 e639 的成功不移作 b384 的结果。见 [b384 Source 原日志](evidence/v32/hepta-b384-source-original.log)、[Source 主审](evidence/v32/hepta-b384-source-root-review.json)、[Formal 原日志](evidence/v32/hepta-b384-formal-original.log) 与 [Formal 主审](evidence/v32/hepta-b384-formal-root-review.json)。

Runtime 的历史 Rust 资格固定在 4bc0f4e：53 个 provider、16 个 contract、2 个 router，共 71 项。实际比较 4bc 至 71cd 仅有四个工作流／Python 集成测试路径变化，Rust 源码与测试未变。本报告保留这份历史资格的原身份，没有声明在 71cd 新跑了 71 项 Rust 测试。

## 五、可写资源后端：已执行的增量

b384 增加独立 v2 profile，保持旧 v1 的字节、拒绝规则和原预算。其有限路径允许首个 mutbuf、其余 u64 参数、单块函数，经过原生 graph/object/linker 和 16 字节逻辑槽 ABI，实际执行原编译器 f36 的逐字节写入及 f37 的逐字节读取。新 roundtrip 是明确的新包装体，原函数正文保留。

实际第一轮生成因 30 字节 schema 超过原 24 字节 packed 容量而失败。这次拒绝被保留。修复仅将新 schema 缩为 hepta.hia.borrow-json.v2，没有扩容量或改旧 profile。修复后，五个生成输出两轮一致，19 条实际命令完成生成、检查与 inspection，Source13 实际通过。完整来源与环境差异见 [生成与 Source13 原件](evidence/v32/borrowed-write-v2-generated-source13.json)。

完整 b384 冻结源码随后实际执行：

- fresh cold：11 项通过，143.918378536 秒；B1=B2=B3 的每份镜像为 673,413 B，SHA256 为 9f5b9d548974b60156912bc56a9660a62a87b8021f8be3db305ad99d0c0e9c3e；变异满足 M1≠M2=M3。
- 可写 Native：4 项通过，12.018 秒；44 个实际子进程 owner 包括 19 个 rc=0、19 个预期 SIGILL 和 6 个进入目标前的拒绝。
- 38 份父进程缓冲区观察用于检查实际写入、陷阱前缀和相邻字节；另有 2 个只编译的调用环拒绝。
- 1119 份来源权威、三次完整 3319 文件树、HEAD/index 身份均检查稳定。三个先前传输未知状态保留，最终同一个原任务实际成功，重启次数为 0。

这些秒数是资格运行耗时，不是相对 Rust/C++ 的性能数据。完整公开结果为 607,646 B；主审读取原冷启动、Native stderr、索引、清单及关键 owner/request 原件。嵌套 33,551,048 B 原流由固定 host reader 完整哈希，主审没有下载整流；651 份 fixture 有完整身份清单，主审没有逐份读取全部正文。详见 [原件索引](evidence/v32/borrowed-write-v2-native-index.json)、[公开结果](evidence/v32/borrowed-write-v2-native-public-result.json) 和 [主审读取范围](evidence/v32/borrowed-write-v2-native-root-review.json)。

每次字节访问都保留界限检查和顺序；后续写入发生陷阱时，先前字节可以已经写入，因此不声称多字节原子性。指针、长度和 authority 字符串本身不赋予内存权利。测试适配器实际创建并拥有独占存储，拒绝外部任意指针、fd 与可变别名；清理完成后，父进程才观察同一份存储及 canary。这一方法也不声称隔离了恶意同 UID 或特权进程。


## 六、下一闭包的真实规模与当前状态

正在实现的 v3 保留原 selfhost.hepta 内 f35、f38、f39 三个函数，共 5 个块、68 条操作。f35 先读取偏移 40 的四字节值：非零时返回；为零时先写入偏移 40，再读取偏移 24、写入偏移 104。执行只应发生在被选中的分支，陷阱前已写前缀必须保持。v3 是最多三个块、前向 DAG、单 mutbuf 来源的独立 profile，不能被命名为一般 CFG。

独立审查发现并修复了一个生产检查缺口：入口块声明参数数目必须精确等于函数签名，而原草稿仅检查声明出来的前缀。修复在入口处增加精确计数检查，后继块仍允许合法的不同 arity。新测试明确涵盖入口少／多参数、分支两侧、16 字节资源描述符的指针和长度、并行边复制、陷阱前缀与旧 v2 对原 f35 的真实拒绝。完整21路径作者候选已冻结为3332文件／88,549,706 B，tree f2cb071f888278bbf16abda7aa009737b6ade167。主审完整读取21份after、补丁和完整map，正向重放27个hunk并逆向恢复8个现存路径；本地Python3.12.16实际AST解析18个Python文件成功。7项Source和5项Native是已核对的方法定义，尚未转记为实际通过。完整生成、Source、冷启动与Native资格另行记录。见 [v3 独立静态审查](evidence/v32/borrowed-cfg-v3-static-peer.json)、[完整接线审查](evidence/v32/borrowed-cfg-v3-wiring-peer.json) 和 [主审作者与AST检查](evidence/v32/borrowed-cfg-v3-root-author-review.json)。

后续原 f121 闭包已按完整固定原文重算：

| 范围 | 实际结构 |
|---|---|
| 原函数闭包 | f35、f36、f37、f38、f39、f96、f98、f112、f113、f121 |
| 整体 | 10 个函数、47 个块、360 条操作、32 个调用点 |
| 终结器 | 18 个 branch、10 个 jump、19 个 ret |
| CFG 回边 | f112 的 b7→b3；f113 的 b10→b3；f121 的 b19→b5 与 b23→b17 |
| 双资源 | f112／f113／f121 保留 readbuf 在前、mutbuf 在后 |
| 额外标量操作 | compare.ne／lt／le／gt／ge、bool.and／or、select，共 8 种、18 处 |
| 效果 | 全部原声明均为 read,write,trap，即 mask14；纯标量 f96／f98 也保留该声明 |

不能通过调换参数、给纯标量函数伪造资源、抹去 mask14 或把三块限制简单加大来完成这份闭包。通用路径必须保留完整边类型、局部 SSA、循环和汇合的来源检查，以及所有资源描述符的两字复制。函数调用图无递归，与 CFG 内有循环是不同条件。

下一步优先把模块 framing／import／export 接到现有通用 parse_block、edge、check_graph、loan_incoming、loan_transfer、loan_call 语义核，使 profile 成为明确的准入政策和 ABI 身份，减少重复 parser/emitter。当前十函数分析仅执行文本与图集合运算，没有执行 HIA AST、编译或目标代码。原文、逐块边与来源清单见 [f121 闭包与扩展清单](evidence/v32/f121-general-resource-cfg-inventory.json)。

## 七、Runtime/MCP：当前真实通过及剩余边界

Runtime 的 16c5425 原失败已保留：Typed verify 和 emit 成功，四项不允许的执行请求本应得到 profile 拒绝，但先发生的十三次完整读取占用了原 context 的 60 秒预算，随后得到 E_HIA_BUDGET。失败原因影响的是集成顺序与错误判定，不能通过放大预算或开启 Typed 执行权限取得通过。

71cd 的两文件、三处补丁将四个确定拒绝移到十三次读取之前，并报告实际错误种类。原 60,000 ms context、生产 guard、全部读取和 replay 保持。正式 run 49173505100／job 151269568351 成功：

- Source60、语言10、Typed Installed Native3、Typed Agent Native3 实际通过。
- 最终 MCP 原有 35 项加新增 5 项，40 项全部 true。
- 原执行顺序为 emit index43，四项拒绝44–47，十三项读取48–60，replay61。
- 原 owner 清单在新 initialize／replay 前后精确保持61项，未新增 owner。
- Typed ELF 仍为 compile-only；四项拒绝证明边界保持，不能算作该 ELF 已执行。

证据见 [正式原日志](evidence/v32/runtime71cd-original.log)、[原 artifact 验收](evidence/v32/runtime71cd-artifact-acceptance.json)、[公开原件](evidence/v32/runtime71cd-public-originals.json) 和 [主审复核](evidence/v32/runtime71cd-root-artifact-review.json)。

原 ZIP 为 123,481,048 B，完整 SHA256 已核验；5284 个 central/local 条目范围已核对，实际解开并 CRC 检查 9 个 payload，另 5275 个未解开。原 49,545,865 B 报告由固定 reader 完整读取、CRC 检查和 JSON 解析；独立审查读取实际 Typed RPC 片段。主审另外完整读取22份公开原件及相应 worker、日志和来源链，未把未读的5份私有正文或整个49 MB报告记作自己已读。

当前实际工具为 hia_describe、hia_artifact、hia_read、hia_context、hia_inspect、hia_candidate、hia_verify、hia_emit、hia_evaluate、hia_adopt、hia_rollback。它们给 Agent 提供语言发现、完整上下文、候选制作、核验、发射、评估、采用与回滚接口。模型无需预先把新语言“记在参数里”，但需要可检索的语法、能力、示例、诊断和不可省略的限制。工具描述与实际权限必须一致；协议角色可对照 [MCP 官方架构](https://modelcontextprotocol.io/docs/learn/architecture)。

直接机器码后端位于这些工具的实现内部。Agent 应提交有身份的 HIA／Core 候选，由工具连接确定性检查与受控执行。当前可写借用和新的控制流后端不能自动继承旧 MCP 的执行许可；每种新增能力都需要实际安装、来源绑定、拒绝和重放验收。


## 八、跨平台：Mac 与 Android 的同源实测

| 目标 | 本轮实际证据 | 当前覆盖边界 |
|---|---|---|
| Linux x86_64 | 正式原生链与新可写 v2 实际执行 | 各原生 profile 的具体能力；整套服务仍有宿主职责 |
| Mac ARM64 | e639：11 个程序、868 个实际用例通过 | 直接 Mach-O 代码对象、指定标量语义、加载和部分 ABI 观察 |
| Android ARM64 | e639：11 个程序、868 个实际用例通过 | Android 16/API36 目标，直接 ELF 代码对象、实际执行和部分 ABI 观察 |
| Windows、其他 ISA/OS 组合 | 本轮未建立对应实际目标资格 | 需要各自对象格式、ABI、装载、系统接口与实机验收 |
| 手机 App、UI、GPU/NPU | 本轮后端资格不覆盖这些能力 | 还需系统权限、驱动／运行时和实际应用接入 |

Mac 与 Android 使用同一 e639 完整来源，且22份 HIA／Core 输入逐字节相同，分别加载11个目标对象、运行868例。主审对 Android 的完整880,581 B产品报告、268,315 B观察流和34份公开正文进行了核对，使用独立有限 Core 求值与闭式公式复算868个返回值，检查实际 x0、SP 对齐／恢复、x18、x19–x29和22段加载代码。Mac 还具有实际RX映射观察；Android 本轮是静态ELF段权限检查，不据此声明读取了运行时RX映射。见 [Mac证据](evidence/v31/mac-e639-root-native-review.json)、[Android验收](evidence/v32/android-e639-acceptance.json)、[Android公开输入与对象](evidence/v32/android-e639-fixtures-and-objects.json) 及 [Android主审](evidence/v32/android-e639-root-native-review.json)。

两端负载均来自宿主 Python 实现的直接 ARM64 发码；观察程序使用外部 Clang／链接工具。这些证据没有覆盖完整 ARM64 后端自举、FP/SIMD、完整 ABI、JNI、图形和应用。Android 的原任务在两次状态传输错误后读取到同一原任务成功及持久结果，实际重启为0；清理确认目标文件和目录，不声称由此证明所有脱离进程树的后代都被包含。

一套源码的合理目标是：同一抽象 Core 和标准库契约，经各目标后端生成匹配 ISA、ABI、OS 的产物。局域网只是发现、派发、传输与权限边界；联网不会使机器码天然兼容。应保留共享的语义与能力层，再为文件、网络、图形、设备和加速器提供显式目标实现。[Android 官方 ABI 说明](https://developer.android.com/ndk/guides/abis) 展示了目标调用约定与二进制接口要求。

## 九、NDU：可行的优化位置与实际调用阻塞

NDU 可以优化 Agent 的搜索策略、上下文选择、候选分配、停止条件、实验选择和跨设备任务安排。若这些改变使 Agent 更常找到更好的算法、数据布局或原生操作，就可能改善最终代码。证明这点需要固定模型、任务、预算和评测，比较启用／关闭策略的实际结果，并把正确性、资源消耗、延迟和失败率一起报告。

当前已有64组配对控制、128次选择器检查及64次有限原生对照；它们的模型调用数为0，不能证明模型发现了优化。实际安装的 CLI 已检查版本、完整92项 feature registry、帮助和登录状态：codex-cli 0.144.1。登录状态只说明当前认证状态，不证明特定模型可用或已经调用。

原隔离方法要求49个注册能力名；当前版本缺少19个，其中包括关键 skip_host_skill_discovery。按精确官方源码 tag rust-v0.144.1／commit44918ea10c0f99151c6710411b4322c2f5c96bea 核对：

- ignore-user-config 不会自动取消所有技能目录发现。
- skills.include_instructions=false 改变提示呈现，未证明取消发现或显式技能使用。
- skills.config 是精确选择器配置，没有建立通配的全部禁用等价性。
- 关闭 bundled skills 的路径有共享系统技能目录清理行为，不能视作原只读隔离开关的无副作用替代。

因此实际准入为 HOLD，没有 prepare/run，没有模型会话，模型调用数仍为0。下一次尝试需要真实可验证的等价隔离方法或具备要求能力的提供方。当前候选只加入更早、更清楚的缺失能力诊断，原接受集合、模型、运行预算和 guard 均未放宽。见 [实际CLI准入](evidence/v32/ndu-actual-cli-admission.json)、[完整注册表](evidence/v32/ndu-cli-feature-registry.txt) 和 [精确官方源码兼容性审查](evidence/v32/ndu-cli-01441-compatibility.json)。

架构上应将 NDU 保持在提出和选择策略的一侧，将语义检查、权限、执行预算、产物身份和采用决定放在可重复核验的工具链中。模型优化能力与后端信任问题需要分别验收。

## 十、形式化验证能保证什么

当前正式 Formal 记录为152个不同测试ID，Lean4.19.0实际检查114个抽象模型，另有3个 loaded-safe-Core 运行控制。其他报告中的定理或案例计数存在交叠，本报告不相加。它们是实质性证据，也有明确范围：**抽象模型被证明，不等于当前全部解析器、寄存器／栈布局、机器码编码、链接、装载和运行时都已被证明实现该模型。**详见 [正式Formal原日志](evidence/v32/hepta-b384-formal-original.log)。

可交付的安全论证应包含：

1. 明确性质和前提，例如无越界读写、独占可写别名、效果约束、某个算法结果或最大资源消耗。
2. HIA操作、Core图和资源规则的可检查语义；对不支持的程序明确拒绝。
3. 从实现到规格、从Core到目标指令的精化关系，覆盖调用、分支、陷阱、内存与并发等实际使用部分。
4. 把通过检查的输入、生成对象、链接结果和真正加载的字节绑定起来。
5. 明确可信基础，包括证明内核、公理、种子、装载器、FFI、OS、硬件及外部输入假设。

“绝对安全”没有一个脱离规格、环境和故障模型的普遍实现。一个证明内存安全的程序仍可能在需求错误时做错事，或经合法接口泄露不该输出的信息；这些需要不同规格。专门证明可以覆盖 Rust 类型系统本身不提供的算法正确性、信息流或资源上界，但这种扩展必须按实际性质与相同边界比较，不能单凭语言标签排名。

Rust 的安全保证同样有语义和 unsafe／FFI等边界；可参照 [Rust未定义行为说明](https://doc.rust-lang.org/reference/behavior-considered-undefined.html)。[CompCert正确性说明](https://compcert.org/man/manual001.html) 展示了编译正确性如何表述为有前提的语义保持；[Lean内核与公理说明](https://lean-lang.org/theorem_proving_in_lean4/axioms_and_computation.html) 可用于区分证明内核检查与额外假设。

减小后端、公开确定性编码、可复现构建和逐次验证能减少难以观察的变换。最终仍应把每个实际组件纳入可信基础或建立精化证明；把组件称作汇编器不会自动消除其缺陷。

## 十一、性能：没有全局超越保证

当前 MachinePlan v1–v4 属于有限规划、编码或检查路径。历史三个内核、31轮测量有快有慢，不能据此说HIA全面快于C++或Rust，也不能把资格运行耗时当作性能结果。历史性能判断与固定证据入口见 [V31性能节](HIA_ARCHITECTURE_DECISIONS_V31_ZH.md#五性能判断)。

最终机器码性能取决于算法复杂度、内存访问、向量化、寄存器压力、布局、分支、并发和硬件。直接发机器码允许精确控制，也可能因为缺少成熟的优化而变慢。Agent可以搜索更好的高层结构；确定性后端可以继续执行可核验的局部选择。是否采用这些选择应由语义等价和实际测量决定。

后续基准应固定语义、输入分布、硬件、编译版本及配置，控制预热、线程和频率变化，报告多轮分布与异常。至少分开标量、分支、循环、内存、向量、并发和应用工作负载，记录代码体积、吞吐、延迟和必要的功耗指标。任何收益只适用于实测版本与条件。少做工作、改变浮点语义或漏记预处理成本都不能算同语义加速。

## 十二、继续执行的闭合顺序

| 优先项 | 实际工作 | 完成判据 |
|---|---|---|
| 当前官方门禁 | 跟进b384原Native作业并核对原日志 | 实际终态、完整ID／来源链；失败则保留并修复 |
| 原三函数CFG | 合成21路径作者改动、生成3个HIA产物及两项清单，执行Source、fresh cold、Native | 精确原f35／f38／f39、入口参数与分支／复制／前缀控制实际通过 |
| 原f121十函数 | 接入通用双资源、循环、bool边参数与完整mask14调用链 | 原十函数正文不改，运行与独立参考一致，真实负例拒绝 |
| 整套职责替换 | 按解析、准入、图／对象／链接、文件、安装与服务逐项替换宿主职责 | 删除旧实现后，冷启动、安装与服务仍从声明种子独立通过 |
| Agent工具扩展 | 将新能力接入独立能力与安装契约，补原件读取、拒绝、重放、采用／回滚 | 实际权限与描述一致，无隐式放开执行 |
| NDU实际收益 | 解决提供方隔离等价性，固定真实模型与对照预算 | 实际模型调用与候选产物可核对，配对评测显示可重复收益 |
| 形式化精化 | 对实际使用的Core、编码、链接和装载建立可检查关系 | 定理范围绑定实现、对象与实际加载字节 |
| 跨平台扩展 | 同一原程序逐目标建立ISA／ABI／系统接口资格 | 实机结果、边界与失败路径完整，不用宿主结果代替目标结果 |
| 最终整理 | 合格增量进入main，核对分支历史与替代关系，清理冗余 | 旧职责确有替代且可重建，必要证据保留，分支收敛可核验 |

整个目标仍为 OPEN。已合入main的资格、新工作版本的结果和待执行候选分别保留实际身份；分支合并与清理尚未完成。本报告不声称已经工作40小时，也不以定时任务代替当前连续实现、原件审查和验收。
