# Hepta / HIA 架构审计：独立语言、直接机器码、自举与实际交付

## 一、当前结论与审计范围

**HIA 已具备独立语言的关键结构和真实直接机器码后端；共同源码域已获得实际原生开发构造、三代编译器固定点和两次完整产品构造。全 Core 普通发行、完整冷启动、安装后自重建和默认 Agent/Worker 闭环仍未完成。** 已执行的最近一次完整冷启动来自352d4edc，仍在原内部180秒期限处失败；当前共同源package已通过、三个源码冻结0e39dbab并提交新的同HEAD零差运行，整链结果继续按实际来源验收。形式化、跨平台与性能结论分别受实际支持域约束。

| 用户的问题 | 证据支持的回答 |
| --- | --- |
| 是不是独立智能化汇编语言 | 是面向 Agent 的有类型抽象汇编／Core 语言，具有独立语义、合法性规则及直接机器码生成路径 |
| 能否用 HIA 写自身后端与整套 Core | 已有 HIA 原生编译器、完整 127／128 函数输入编译，当前共同源码域已实际产生 B1=B2=B3；整套 Core 普通发行、全部承诺语义与安装闭环仍待完成 |
| 是否应提供 MCP/tools | 有助于新 Agent 发现能力、构造正确输入、解释失败和采用实际产品；MCP 自身不保证代码正确或性能收益 |
| 优化能否由 contextual AI 主导 | 候选生成与盈利性选择可以由 Agent 主导；确定性工具仍须正确实现语义降级、编码、ABI、重定位和拒绝规则 |
| NDU 能否宏观优化代码 | 可以优化探索、实验预算、信息获取、复用和停止时机；当前无超过强普通基线的端到端收益证据 |
| 能否绝对安全并超过 Rust | 不能作无条件保证；可以证明明确域与模型内的具体性质，当前不足以宣称整体超过 Rust |
| 能否全局优化并超过 Rust/C++ | 尚无通用全局盈利性搜索或普遍领先的证据；已有局部收益、相近结果和退化 |
| 一份代码覆盖 LAN 和所有手机 | 共同子集可针对不同 ISA/OS/ABI 生成各自产物；完整产品与所有手机能力仍未覆盖 |


本稿核对完整受跟踪目录和真实来源关系，对关键实现作完整文件审查及定向实际验证。当前共同package来源 **Hepta 0e39dbab** 为 **11,495文件／728,308,734字节**；独立观察身份候选 **Hepta fe99e272** 为 **11,492文件／728,228,704字节**，**Runtime 376da098** 为 **9,755文件／407,901,714字节**，完整Git Merkle均已独立重算。原完整cold来源352d4edc及Runtime前驱0ab452df的原件继续保留。同期观察的 Hepta main 已进到 **0ca4420d**，为 **3,441 文件／93,714,057 字节**；Runtime main 仍为 **f9dfe4f4**。另有分别验收的原生入口注册 **5cb6a818**：**11,481 文件／728,074,578 字节**；字写入优化 **24fecafe**：**11,468 文件／727,674,002 字节**；冷启动索引 **e9739591**：**11,473 文件／727,718,276 字节**。其共同开发构造后继0cf与实际观察绑定后继def3已经产生，def3为11,495文件／728,307,826字节；普通发行与整链资格仍独立验收。库存包括测试、文档和原件，不代表语言覆盖率。完整目录审计与关键路径审查不等于每行均经形式化证明。[191] [200] [202] [203] [205]

## 最新实施与原始结果（修订 28）

**当前共同源码的 package 生成、核对及 8 项控制已实际通过；MCP 观察身份的双仓源码与 75 份派生源码也已完成并逐份复核。三个原样package输出已冻结为0e39dbab，同HEAD零差入口已提交唯一实际运行；随后接构造导出及完整cold。** 已完成组件与尚未完成的整链分别记录，不能把源码对象发布当成运行验收。[229] [230] [232] [233]

### 当前共同源码 package：实际成功，三个输出保持原字节

唯一 run **49922099555／attempt 1**、job **153863154031**、runner **4d24274d** 已成功。输入固定为 **8c1110bf**，它继承已通过 fresh61／normal11 的实际源码，解除 package 自身的旧观察绑定后正常生成。Root 完整读取 **18,783,875 字节**原 artifact、全部 **30 个成员／36,701,620 展开字节**，复核全部输入、历史端点和输出。[230] [229]

| 原阶段 | 实际时间 | 实际结果 | 保留的原预算 |
| --- | ---: | --- | --- |
| generate | 13.798049574 秒 | 退出 0 | 180+3+3 秒 |
| check | 11.240451323 秒 | 退出 0 | 180+3+3 秒 |
| controls | 49.179031812 秒 | 8 项通过，0 失败／错误／跳过 | 180+3+3 秒 |

原观察总时长 **81.314111859 秒**。核对与控制后完整源码保持不变；379 个历史端点的 **43,024,824 字节**正文均已读取。三个实际生成输出为：历史 gzip **13,539,774 字节**、profile JSON **104,647 字节**、reader **20,671 字节**。最终生成树 **7cd49d61** 包含 **11,495 个文件／728,308,734 字节／542 个 tree 节点**。Root 的第二次独立数据读取为3.869971836秒，没有重新生成、导入或执行产品。[229]

这些源码与前一轮 c3ff7 的独立 package 来源不同。当前大源码采用只处理固定原 artifact 的发布器，公开源码 commit **d64fcd56** 的三个文件／32,826 字节和完整四个 tree 节点已读回；唯一 run **49926658959／attempt 1** 已实际成功，发布耗时 **5.417239766秒**。Root从公开接口完整取得 **4,044字节收据**和 **12,350字节日志**，确认大源码blob **6339ef9f**与收据blob **f0595de2**均获服务器确认，所有步骤成功且只有一条原run。发布器只创建原样源码blob和小型派生收据，不公开原artifact ZIP，也不更新产品分支。大正文没有再次全文远端读取；实际原包全文、公开创建收据及后继树绑定分别核对。三个输出已冻结为 **0e39dbabec4b511d4a8a13148b266f203929b949**，sole parent为8c1110bf，独立源分支的完整542树与125,318字节两份小正文再次读回；11,492个原文件不变。大原件正文、公开创建收据和当前全树引用一致，源head观察到0个运行。[231] [238] [229]

### 两仓 MCP 修复：身份、旧记录及生成源码已经对齐

Runtime 候选 **376da098** 已发布到独立源码分支，sole parent为 **0ab452df**。Root重新取得全部10个变更正文 **1,658,093 字节**，重算 **1,196 个 tree 节点**；全树为 **9,755 文件／407,901,714 字节**，其余9,745个原文件保持不变。两份此前的12工具目录逐字保留，只能用于观察原有记录，不用于新的准入。[232]

`hia_describe` 的新规则是：省略 `observation_id` 保留既有只读身份；同一个显式ID和相同参数返回原记录及其保留配置；当前操作者选择了新的配置，也不会重建旧记录。需要按当前配置发现能力时使用新ID；同ID但显式参数变化则冲突。新字段不能替代 mutation 的 `request_key`，也不改变 `hia_slot_status` 的原身份。真实持久化测试覆盖了配置文件／解释器路径改变、执行和写权限撤回后的旧记录观察、参数冲突、命名空间变化及新ID。此次没有改变生产环境中的 owner 观察函数。[232] [229]

Hepta 对应的完整源码对象为 **fe99e272**，sole parent **62e2f964**，tree **6e905d14**。Root完整读回23个变更正文 **3,861,440 字节**，重算全部 **541 个 tree 节点**；全树 **11,492 文件／728,228,704 字节**，其余11,469个原文件不变。当前这是可审查的公开 Git 源码对象；为避免启动其所有未单独验收的 push 工作流，本步尚未创建此对象的产品分支。Runtime 与 Hepta 的C703目录完整正文相同。[233] [229]

此次目录变化沿正常源作者传播到75个输出，分为原有模块职责对应的22组。**22组均在各自原60+3秒owner内结束，退出0、leader回收和ECHILD全部满足；实际总时长292.470805852秒。** 原1,124个来源文件／18,784,248字节及所有绑定输入前后保持不变；75个输出合计 **14,790,074字节**。其中65个与62e基线逐Git字节相同，10个发生变化，另有13个手写或目录文件变化。Root独立读取1,478个当前输入、82,571,056字节后复核全部输出与终态。[229]

这22组是源码开发生成，不是原“75项整批60秒”入口通过；原缺少输入的失败及60.315167599秒超时仍保留。源码作者没有执行HIA解释器或新机器码，新增HIA journal／schema测试仍需其对应实际执行结果。也没有把fe99来源转授为当前另一条原生构造来源的资格。

### Rust 四配置验证：先修复实际工作流入口错误

新测试固定使用 **376da098**，覆盖 default／C703 与 all-features／no-default-features 四种组合，保留原选定过滤器，每格要求7个新增测试各有一次PASS。它使用独立的1,800+3秒Rust开发进程管理，不修改HIA原生预算；完整源码和6个测试入口文件均在前后读取，构建目录位于源目录外。[229]

首个工作流 **e871c0d6** 的 run **49927704209／attempt 1** 实际立即失败。Root重新读取原API，确认 **0个job、0个check run**，因而没有Rust进程、测试或回收结果。已确认的配置缺陷是把 `runner.temp` 放在job层的`env`：GitHub官方规则只在step层的对应位置允许该上下文。修复精确地把同一`CARGO_TARGET_DIR`表达式移到两个Cargo步骤，其余5个入口文件、4格矩阵、源码、筛选器、预算和0重试策略不变。[234] [235]

原失败和工作流正文保留；后继 **e33d266e** 只改这一个工作流，9,760个原文件不变，Root重新完整读取该4,286字节正文并重算1,198个tree节点。新 run **49928892245／attempt 1** 已被接纳，4个job在最后观察时均为queued，原run未重试。API没有提供UI注释，因此没有声称读到了特定UI报错。四配置是否通过以实际后继产物为准，本检查点尚不登记其测试成功。[236] [237]

### 后续整链的具体准备与一个新修复

最终同HEAD零差入口保留19个完整函数、两个1,347字节的原600+3+3秒进程管理段，以及完整终态读取代码。它要求61个fresh preseed、11个normal调用通过，内外两层完整源码变化清单均为空，最终Git状态及tree与输入相同。4个实际来源字段已只按0e39dbab及实际tree／count／bytes绑定，工作流只替换一处source ref；runner **166fe2f8** 的两份完整正文79,644字节和3个tree节点已重新读取。唯一 run **49930161119／attempt 1** 在最后观察时为queued。源码和入口核对通过没有替代执行通过。[239] [240] [229]

构造导出入口已修正一个旧源身份：正常生成允许的同字节写入作者仍指向此前private-header生成器，现改为当前 **3,503字节的optimized生成器**，另外两份作者正文保持不变。三个作者均从固定输入提交重新读取；完整2,353字节执行段只改变两个1919→1920计数，完整2,544字节异常／终态段不变，原construct 480秒、export 180秒及内部180+3秒限制保留。[229]

固定原artifact的数据传输助手出现了一个实际合成控制失败：原55项控制中54项通过，未绑定启动控制拒绝了`argparse`初始化经`gettext`访问`LANGUAGE`环境的尝试。拒绝哨兵阻止了真实环境值、token、网络或输出读取。修复只把原3条参数解析语句移到绑定检查之后；针对原失败项的后继控制通过，另外54项没有重跑。21个其他函数逐字相同，全部AST变化与该移动一致。原先“所有环境读取均在绑定后”的静态说明已经更正，原54／55结果没有改写成55／55。[229]

完整cold后继入口也已完成源码比较：21个原函数逐字相同，4,438字节执行段仅source count由1919变为1920，3,431字节异常／终态段不变；保持 **180+3秒、60阶段、14项最终检查、2个phase worker、1个archive worker** 及原队列上界。实际construct/export的16组未来来源信息尚未绑定，没有启动cold；旧352d超时、rc65安装重建失败及额外安装诊断的自动审核拒绝均继续保留。[229]

### 距离原目标仍有的实际工作

已有共同源B1=B2=B3、两次8产品原样构造、当前package及三个源码冻结和观察修复。接下来的核心链是：当前同HEAD零差 → construct/export → 原完整cold → 普通发行及owned输入 → 安装、Worker／MCP消费者；每一步消费它实际验收的同一来源。新发现目录、owned输入和当前优化来源还要在统一候选中整合并重新验收，不能把不同分支上的分别通过直接拼成整链通过。

全Core模块化仍有具体容量问题：当前完整selfhost为127函数／1,528块／8,187操作，现上限仅余1／8／5。完整调用图从f0可达全部127函数，不存在直接删除不可达函数的解法；22个函数展开后超过6个ABI字，最高11个。需要真正的跨模块参数、借用／effect接口和机器重定位方案，而不是只放大8192常量。现有borrowed CFG v3已支持1–16个逻辑槽、每槽16字节；其限制是唯一首位mutbuf、后续u64、1–3个前向块与旧两指针ABI，不能把六个机器参数字误当成该模块槽上限。独立调用图核对给出具体分割：f6的传递闭包为90函数／956块／4,806操作；入口层37函数／572块／3,381操作，通过46个导入连接，总83个入口定义加导入记录，没有库到入口的反向边，f45自递归留在库内。这个分割保留原上限，真正的多资源参数、共享预算和机器重定位仍待实现与实际验证。Root调用图读取器首次漏列了一个bool标量参数，断言失败后只补全该已存在类型；原读取失败保留，源程序没有改变，修正后的完整字节与调用图核对通过。[229]

形式化51条条件结果、具体机器码检查器、局部性能收益和历史Android试验仍保持各自范围。当前没有绝对安全、通用超越Rust／C++或一份二进制兼容所有LAN手机的证据；本报告后文保留对应实现边界与验收计划。九项整链出口仍开放，新增定时续研任务为0；工作推进依据实际源码、原件和可复核结果。[225] [226] [229]

Root对最终源码读回的首次数据检查把所有新叶都按含type字段的行处理，遇到新增行的KeyError后，改为要求缺省／显式类型均为blob并逐项比较mode、SHA和size。原失败保留，产品与runner字节未改；后继全树、原件、4个绑定字面量及全部终态代码检查通过。

## 二、独立语言与直接机器码究竟意味着什么

HIA 更精确的定位是**面向 Agent 的有类型抽象汇编与 Core 语言**：它保留 SSA、显式控制流、类型、effect、借用与资源语义，再降到具体 ISA。“智能化”来自 Agent 对上下文的使用、显式机器方案及验证反馈；机器码本身没有自动学习含义。

独立语言可以用 Python、Rust 或其他宿主实现编译器。判断关键是：程序是否有自己的语法或 Core 数据形式、类型与操作语义、合法性规则，以及从这些规则到执行结果的明确映射。编译器用什么语言实现，属于另一个维度。

Hepta 的直接生成路线确实可以把已接纳的 Core 写成目标指令与目标文件，不经 LLVM codegen 或外部汇编器。但“直接机器码”不自动代表编译器本体也是原生程序，更不代表所有输出都是可直接启动的应用。当前公开 API 明确区分五个 provider：[2]

| Provider | 生成器与目标 | 已声明的范围 |
| --- | --- | --- |
| x86 `native` | 宿主 Python 直接生成 x86-64 ELF | object/shared；shared 在指定 Linux 环境仍使用外部链接器 |
| `selfhost` | HIA 原生编译器，Linux x86-64 LP64 | 显式清单与摘要绑定的受限 v6–v9 自举域，object-only |
| `aarch64-direct` | 宿主直接生成 Linux AArch64 对象 | 受限 v1–v8 Core 域，object-only |
| macOS scalar | 宿主生成对应平台对象 | 非默认；v8 单函数、单基本块、最多 6 参数和 64 操作 |
| Android scalar | 宿主生成 Android 目标对象 | 同类受限 scalar 域；不因此取得手机应用或本机执行资格 |

Mac/Android 的小域还限制类型与操作集合，不能把“64 操作”理解为任意 64 条 Core 操作。API 中的目标、backend、profile 和清单必须匹配；不匹配时拒绝，不能偷偷换解释器或另一种 backend。仓库中用于研究或参考的其他路线，也不能扩大这五个公开 provider 的合同。

还要区分 payload 生成器与发行载体：`generate_hia_cold_master_common.template()` 的宿主作者实际调用 GNU `as --64`、`objcopy`、`nm` 和 `objdump` 处理 syscall carrier。这与 Core payload 直接编码可以同时成立，但说明“整个工具链都已由 HIA 原生完成”尚不成立；这些作者、固定汇编载体和链接步骤仍在完整闭环的实现与信任边界内。[39]

目前更准确的定位是：**有独立语义锚点、若干直接后端和显式能力域的语言系统**。宿主作者、外部链接步骤、受限原生编译域仍须如实登记；“不经过 LLVM”本身既不证明正确性，也不证明性能优势。当前 whole-language selfhost 和 backend-refinement 声明仍为 false。[2]

可以把候选搜索和盈利性选择交给 Agent，保留确定性的汇编／生成器。该生成器仍须正确完成语义降级、指令编码、寄存器约束、重定位和对象格式。把工具称作汇编器并不会消除这些实现义务，也不会消除需要信任或证明的代码。当前显式 machine plan 已支持受限布局、指令形式与寄存器位置选择，后端验证方案；它没有执行通用的自动盈利性搜索。[23]

机器方案也不止交换两个临时寄存器：v2 包含 r10/r11 交换、布局、立即数与对齐选择；v3 允许在活跃区间见证约束下把 SSA 值放入 rbx、r12–r15，并显式选择部分条件移动；v4 对受限无调用叶函数允许 r8/r9 标量位置。各域仍保留栈、ABI、冲突及指令限制，没有承诺自动获得收益。Agent 可以利用这些显式选择做更广搜索，最终选择仍须通过对应合同。[23]

这条路线的优势是机器选择显式、产物可以精确复核，适合小而稳定的能力域；代价是目标编码、寄存器约束、重定位、ABI 和错误路径都要逐项维护。后端短小只会减少需要审查的实现量，不会自动减少语义义务。语言独立性、编译器原生化、生产可用性应分别验收。

## 三、“全 Core 自举”还差哪种闭环

自举不能只看仓库里有没有编译器的 Hepta 文件，也不能只看编译器是否复制出相同字节。需要明确哪份源代码、由哪个真实编译器处理、经过哪些阶段，最终哪份机器码在执行。

有意义的闭环至少包含：正常作者生成真实源；已有原生编译器编译后继；后继继续编译自己；各代产物与语义观测按合同收敛；再做一个真实语义变化，确认变化进入新机器码且能形成新的稳定结果。原 B1/B2/B3 与变异代 M1/M2/M3 的关系，就是为排除“始终返回旧产物”这类假闭环。源摘要、编译输入、实际 image、完整输出、子进程终态与清理都要来自同一链。[3]

模块能力需要分成现有的几条路径来看。最早的 HIA 模块图处理器负责名称、可见性、调用与依赖策略，宿主负责 JSON/Core 处理；后续的原生 JSON 路径已将 framing、事实编码、避免名称捕获和 Core materialization 移入 HIA。显式 `hia-workspace-compile` 则进一步串起原生 workspace 处理、完整 primitive Core admission、Core 前端和强制原生语义编译器，运行时不需要宿主解析或语义检查。这些实现已经存在，但作者、构建、文件保管、默认选择和安装仍有宿主边界，输出仍是需要链接的 ELF 对象。[26] [29]

仓库还实现了 `hia-workspace-scalar-link`：五个 HIA owner 分别处理 workspace JSON、完整 Core 检查、按类型拆分模块、标量对象生成和静态链接。其合同是 primitive v8、单基本块、纯 effect、一个无符号／Boolean 标量返回和无环直接调用；每对象仍限制 128 个定义加导入记录、8,192 操作和 1 MiB 源／输出／工作区，组合上限为 64 个 image 与 1,024 个 workspace 定义。其文档记载 `2 + 127 = 129` 定义的跨模块控制案例，不能因此说“模块化尚未实现”，也不能将这一有限域扩展为能分拆带一般控制流、资源和借用的整套编译器。本次这里核读的是实现与合同，没有新增该案例的实际运行资格。[29] [30]

还存在三条有限借用对象路径：v1 处理单个首位 mutbuf 的读取，v2 增加原字节顺序的写入，v3 支持最多三个前向基本块，保留原 read/write/trap 声明。它们使用固定历史编译器函数作切片，不等同于当前完整编译器。原 477,114 字节 selfhost 的独立词法库存为 **127 函数、1,526 基本块、8,183 操作**；与原 128／1,536／8,192 上限分别只差 1／10／9，不能继续靠抬高上限扩展。当前还含多个资源参数、循环和 f45 自递归；旧模块的两参数 slot ABI 与当前携带深度／栈预算的 ABI 不可直接混用。这些计数是源码分析，不是新增原生执行资格。[40] [41]

本轮已把完整分区和模块请求生成推进到HIA原生程序，并完成两套完整Core、文本入口、对象与链接的实际调用。统一正式入口及1,920项来源注册已实现；唯一正常生成任务已官方成功，全部107成员、14份生成差量和11项内部调用完成复核。编译器另有实际八字节写入优化后的自编译固定点；共同源的正常组件、cold gate和安装重建仍须分别验收。[187] [188] [194] [201] [202] [203] [206]

字节固定点是很强的可复现性证据，但不是独立的正确性证明：一个始终产生同一错误程序的编译器也可能稳定。需要把固定点与真实变异、独立语义判断、失败输入及运行结果结合。对历史源码作完整可逆投影，也只是解释来源关系；不能把投影出的历史缓冲区说成当前磁盘源码，或当作当前安装者已经消费过它。

现有有限闭环是重要积累，不能据此删除 stage0、宿主、内核、ABI 和加载器等信任边界。扩展到全 Core 时，还需逐项覆盖模块、内存、借用、控制流、外部调用和目标后端；不能靠提高函数数、基本块数或操作数上限，把没有实现的语义变成“支持”。

新的同源正常准备、构建与导出已实际通过。最新352d完整冷启动仍在内部180秒期限处失败，后续消费阶段未运行；原安装重建另停在rc65，确切来源是run49507872047／job152414640760、产品81635e24和runner97298963；先前关联的run49752910836止于cold，未产生这次安装结果。原安装、verify、source-export的返回码均为0，重建返回65且stdout／stderr均空。既有PID1兼容修复及单独PID事实观察已经保留，尚未构成原rc65的确定归因或安装资格。额外安装入口诊断曾在执行前被自动安全审查以“possible cybersecurity risk”拒绝，没有换机器、ref或workflow重做。正常编译器开发、源码审查和独立数学证明继续推进，安装门保持开放。[185] [114] [17]

## 四、MCP 与 contextual AI 优化应该如何协作

建议将完整工作流明确为下图。Agent 与 NDU 负责提出和选择方案，确定性生成器执行方案，验证与测量共同约束实际采用；这描述目标分工，并不表示图中每条路径已在所有平台验收。

```mermaid
flowchart TD
    A[Agent 与 NDU] --> C[Core 与显式机器方案]
    C --> E[确定性机器码生成]
    E --> B[实际目标二进制]
    C --> V[独立验证]
    B --> V
    B --> M[同机负载测量]
    V --> D[Runtime 条件采用]
    M --> D
    D --> A
```

在线仍观察到11工具资料，候选源码的12工具及新观察身份语义需要对应Worker和catalog部署验收。已有有限fresh-agent任务说明Agent可以通过真实接口发现、提交、检查或消费部分能力；它们不是“AI 已经优化整个语言”的证明。MCP 标准提供工具发现、描述、输入输出和调用协议，本身不证明工具正确、目标程序等价或优化有收益。[5]

更适合这套架构的分工是：Agent 根据工作负载、目标平台与真实反馈提出候选、选择实验和分配预算；确定性工具独立检查候选、执行明确的装配选择；运行时负责实际采用、代际身份、租约和回滚。上下文应包括已冻结的 Core、目标 ISA/OS/ABI、输入分布、机器能力、原预算和依赖身份，不能只指聊天记录。

直接机器码后端适合作为工具链的生成终点。给 Agent 的入口应包含能力发现、完整输入合同、生成、最终产物验证、同机测量与条件采用，让 Agent 能根据明确错误修正程序。MCP 解决发现和调用，不要求模型预训练时已经认识 HIA；它也不会替代语法文档、可运行示例或工具内的确定性检查。后端输入保持 Core／机器方案这一结构化层，才便于把方案、验证与最终字节对应起来。

第十二项只读 `hia_slot_status` 已实现两端候选：Hepta **a0bc057e**、Runtime **3e412289**。新 schema 仅接受 catalog 身份、observation_id 和 target_slot，真实路由为 `inspect_slot→NativeSlotLedgerStore.snapshot→HIA opcode 2`。observation_id 同时绑定 Runtime 持久 owner 与 HIA journal：同 ID 恢复原观察，新 ID 才请求新观察；不能靠换 ID 重放终态未知的请求。新交付必须具备真实 job/host/key/digest 和 worker 未复用标记，缺失时保留 UNKNOWN；journal 重取只调整交付副本的 replay 标记。snapshot 不授予采用权限，原 adopt/rollback 与 CAS 保持原字节。[57]

两仓12工具候选及既有目录检查已经存在，Runtime Session的10项控制和原owner绑定的2项控制也已通过；这些仍属源码/数据资格，未替代实际安装后的全链观察。本轮完整u64上界修复及格式后继已在固定HIA/native-job筛选的四配置门全部通过，合计676次执行、174个不同测试名；原格式失败与排除数量仍保留。未筛选全库和实际安装接口尚未由此验收。[193] [196] [199] [209]真实部署必须匹配目标profile和同一套组件身份。[139] [140]

候选必须说明改了什么、语义为何应保持、预计收益来自哪里。验证失败、预算耗尽或收益不足时，保留旧产物是有效结果。已知失败与 UNKNOWN 都进入账本，缺失成本不能补零。若开发作者内部仍有明确的局部压缩或共享变换，也应登记为工具实现，不能宣传成所有优化都由 Agent 独立完成。

实际部署仍有差异：此前实际读取的 live `h` catalog 为 **61325aad…**，绑定旧 Worker **7f767953…** 与 backend profile **8014880e…**，后端资料明确 self_hosted=false。它不构成当前新目录或 1,919 项来源组合的部署资格。历史三项原请求曾保持原 owner/job 恢复 completed，完整响应与原 stdout 一致；这是此前三个特定请求的恢复。后继 manifest 原请求另有 rc127／认证输出 UNKNOWN，仍未闭合，详见原现场状态。七个配置别名在固定 SSH challenge 中健康，不直接计作七台不同物理设备或手机本地资格。[58]

## 五、NDU 宏观优化：哪里有潜力，哪里不能作数学跳跃

当前 macro guidance 是有限计划的全成本与不确定性评估。它明确没有完成递归效用评估，也没有学得宏观动态模型；建议不授予执行或采用权限，缺少要求的 native evaluator 时仍然阻塞。[7] [19]

还必须区分 canonical native 与 agent-extended/reference：文档明确把旧 advise_macro、advise_ordinary sidecar 和 provider campaign 归为研究控制器，宿主实现不是已安装原生入口；discovery 中保留的 Python advise 命令属于调用方指导，并未注册成新的 MCP 工具。原生账本支持不能被解释为整个宏控制器已原生化，发现资料要按真实安装 profile 解读。

这里有一个必须守住的比较原则。若两个决策器面对同一候选集合 \(P\)、同一目标函数 \(C\)，普通基线已经正确穷举并选择
\[
p^*=\operatorname*{arg\,min}_{p\in P} C(p),
\]
那么另一个正确排序器不可能选出该集合中严格更低的目标值。给排序器换一个名字，不产生数学上的额外收益。控制器自身的运行开销当然可以改进，但必须实际测量并进入总成本，不能混同于选到了更优的既有候选。

真正值得研究的是改变信息与搜索过程：提出原池中没有的更好候选；更准确预测后续成本；用较少实验识别无望分支；安排多阶段预算；把可复用经验摊销到足够多任务。每一种都需要同 Agent、同任务、同原预算、强普通基线和完整失败账本。

实施时可以把任务、目标设备、已完成候选、未知状态和剩余预算写成控制器状态；动作是选择下一项变换、验证或测量。收益同时计入结果质量、部署后节省和探索成本，正确性、能力域与资源限制作为硬约束。NDU 若能改善这些长期决策，就可能间接产生更好的全局代码选择；这属于需要新实验验证的设计方向，不能由现有有限候选排序结果直接推出。

本轮保管的旧四臂、8 任务观察，按固定、贪心、强普通、NDU 的顺序，正确完成数为 **2/7/6/7**，结论仍是 HOLD。它没有建立 NDU 的经济优势；“某次 evaluator 成功”“建议被采用”与“总任务收益为正”也不是同一件事。当前源码合同对全成本、未知值和强普通比较的要求，应继续保留，不能为了产出胜率而缩减对照或忽略失败。[7]

## 六、形式化与 Rust：两者能保证什么

形式化最有价值的地方，是把结论写成有量词、有前提、有明确模型边界的命题。当前 PR1313 的原 4 个 workflow、6 个 job、268 个步骤成功，是实在的流水线证据；**268 个步骤不等于 268 个覆盖全语言的定理**。[8]

实际已审模型限定于单函数、两个 u32 参数、单基本块，以及 1–128 个常量、加法回绕、减法回绕操作。两份真实导出输入连接到证明产物和模型，错误 return 的负例在指定等式与依赖结论上拒绝，避免只证明一个与真实产物无关的恒真命题。但 parser、Python checker/exporter 实现、全 ISA、完整内存、操作系统和加载链没有因此全部证明。原 f15 证明来源的资格，也不能自动变成当前联合来源的全树资格。[8]

此前主分支 **bd5874cc** 又接入完整实际导出与映射验证。其九次原 Lean 调用为五次正例和四次预期拒绝：具名转换两输入各 28 项依赖输出，模型桥接两输入各 96 项；错误 return 的派生负例只影响指定的 2／5 项依赖，另外 26／91 项与正例相同。原固定 x+y 规格的两种真实 Core 变异继续拒绝。所有正例均没有 sorryAx 或额外公理；完整源与 781 项支撑文件前后相同，日志／ZIP 全字节对应已核读。新增通用定理覆盖接受的模型映射并连接实际导出，Python 解析／导出、机器指令和全内存域仍在证明边界外。[59]

上面是 Lean 内核检查的具名 SSA 桥接域，不能把它当成仓库全部 verifier 的范围。现有工程还包括更广的、显式选择的符号验证路线：

| 路线 | 实际声明与实现的检查边界 | 不能据此推导的结论 |
| --- | --- | --- |
| Core 等价与终止检查 | 标量位向量、首个陷阱、有限直接调用闭包；有独立的有界循环验证，循环界须另外检查而非直接接受调用者声明 | 不自动覆盖最终机器码、资源生命周期、任意递归或整个语言 |
| Safe Core 最终机器码检查 | 独立 Core／x86／ELF 模型，精确读取原对象与最终 ELF；单函数、最多 16 块／64 操作、无环 CFG、最多一个借用缓冲区；版本 v1–v6 分别界定整数与指令能力 | 独立模型和 native CNF 求解器仍需信任；完整硬件 ISA、实际指针存活、加载器、栈可用性和并发不因此证明 |
| 闭合 SIMD 循环的最终机器码检查 | 独立读取最终 ELF 的 SSE2／AVX2／AVX-512 字节，识别 sum_u8、all_zero_u8、copy_u8 三种完整前向循环；检查初始化、向量与尾部归纳步骤、范围及递减变元 | 仅覆盖这些明确形状；Python 循环模型、指令语义与固定求解器仍是可信基，实际指针存活、硬件 ISA、任意循环／调用不在保证内 [110] |
| Agent 对上述机器检查的接入 | 当前单函数无符号标量、空 foreign-export 清单；对象与最终 ELF 必须来自同一份真实 build receipt，逐项核对五个模型义务 | raw checker 的单借用能力不会自动成为这个 Agent profile 的能力；`proved` 不授予执行或采用权限 |

Safe Core 的五项义务包括调用前提存在性、模型内存边界、SysV 状态保存、终态覆盖与 Core→最终 ELF 的返回／终止／调用者字节关系。超时、求解器 unknown、未覆盖路径或不支持字节均不能变成通过。对于循环和多函数，Core 层已有部分验证并不表示最终机器码层已经覆盖；后续必须逐层连接，不能把几个不同 profile 的通过相加成全语言证明。这一段是源码与合同审查，未新增当前组合的相应原生验证结果。[42] [43] [44]

因此，不能概括为“最终机器码完全没有循环验证”：仓库已有上述独立闭合 SIMD 路线，它在声明模型内处理全部 u64 count，并要求执行前另行核实 CPU／OS 向量状态。该能力也不能转授给一般 Safe Core 或完整编译器；本检查点核读了实际验证入口、归纳义务与明确假设，没有重跑相关原生证明门。[110]

模型内的证明在前提满足时可以覆盖该域允许的全部输入；两份实际导出检查的是模型与真实产物的连接，不能把它误说成只测两个数值，也不能反过来把模型外程序纳入已证范围。后续关键是逐步连接实际解析、检查、导出、代码生成、加载和执行，每增加一层都明确其假设及反例控制。

CompCert 提供的参照是明确支持域内的编译语义保持；seL4 提供的参照是明确配置、假设和实现层之间的精化。它们的价值来自精确合同、可信基和完整证明链，不能只借项目名称就推导 Hepta 已有相同保证。[9] [14]

Rust 能显著改善工程中的内存与并发安全边界，但编译通过、Clippy、单元测试和 release 成功，都不能自动证明业务状态机或编译语义正确。`unsafe`、FFI 与系统接口仍有必须满足的条件。[10] Verus 可以针对受支持 Rust 程序与显式规格验证功能性质；Kani 可以用 harness 和模型检查寻找反例或证明指定域内性质。二者也有语言、模型、资源和可信基边界，不会自动验证整个 Rust 编译器与操作系统。[15] [16]

**目前不能用 verifier 承诺代码的无条件绝对安全，也没有证据证明 HIA 总体安全性超过 Rust。** 可以追求的增强保证应逐项列出，例如特定域内的功能正确性、无越界、无未声明副作用、有限终止性和最终机器码精化，再与明确的 Rust 基线比较。硬件、模型、加载器和外部调用的假设仍须满足。

对于可以静态证明的义务，证明检查可放在构建阶段，不必每次执行都运行求解器；但输入范围、并发、资源和边界检查中无法静态消除的成本仍然存在。后续应按全 HIA 目标把实际职责交给 HIA 原生作者与运行时，同时让独立检查器和证明产物逐层缩小可信范围。Rust 及其验证工具可作工程参照和独立对照，不能用语言名称代替每项性质的比较。

减少编译器黑盒风险的实际办法，是让独立检查器读取最终将执行的字节，并把其语义连接到明确规格。仅证明输入 Core、仅校验哈希或仅得到自举固定点，都不能覆盖错误的最终编码。即使完成这条连接，检查器、证明内核、机器模型及加载条件仍构成必须说明的可信基础；直接输出机器码不会自动去掉它们。

## 七、性能需要分层判断

已有结果足以支持继续优化，但不足以支持“普遍快于 Rust/C++”。

| 证据层 | 实际观察 | 可作出的结论 |
| --- | --- | --- |
| matched affine 微基准 | canonical 约慢 1.9–2.0 倍 | 包装、归一化和调用路径仍有成本 [11] |
| 显式 leaf 微基准 | HIA 约 1.52 ns；Rust/C++ 也约 1.52 ns，配对区间包含 1 | 该小函数在该有限运行中统计相近，没有稳定领先证据 [11] |
| 本轮 LZ 原生组件 | 47 次编译调用、10 项控制通过；两组 archive 单次约改善 4.39%、5.52% | 狭窄变换在同机配对中有收益，尚非全冷链结论 [18] |
| 本轮 get 内联真实归档 | 三组 old→new 为 2.128→2.178、2.153→2.046、2.390→2.236 秒；全部输出相等 | 单次配对有退化、有改善，尚不采用，无统计或全链提速资格 [68] |
| SHA 八轮候选 | 820 次流入口、410 对全状态输出、25 个完整案例一致；9 对计时中5对更快，中位 old/new 为1.007127 | 正确性观察通过，收益仍为 HOLD；9对计时不是9台CPU [128] |
| 工作区辅助函数候选 | 原 result-data driver 0.671638311 秒，候选1.126757844秒，约慢67.8% | 局部操作减少仍可能使真实任务退化；保持默认关闭，单次配对不作统计结论 [152] |
| 同源完整冷链 | 27cf、1900c038及最新352d原任务均在首阶段内部180秒期限失败；352d外层未到360秒 | 局部VM或组件改善尚未解决整链期限，须由原阶段数据定位 [65] [114] [197] |

leaf 比较保留了完整输入正确性和 ABI 约束，但计时没有包括 AI、搜索、证明、编译、传输和部署成本。[11] LZ 配对中还有一次相同 driver 变慢，提示单次运行存在环境变动，不能只摘 archive 的正值，也不能跨机器拼接 old/new 比率。[18]

端到端收益应看：一次性搜索、验证、构建、传输、安装与维护成本，加上未来执行次数乘以每次运行成本。可用 \(T_{total}=T_{search}+T_{prove}+T_{build}+T_{deploy}+N T_{run}\) 表示同一工作负载的总成本。若每次执行实际节省 \(\Delta T_{run}>0\)，额外前期成本为 \(\Delta T_{upfront}\)，至少需要 \(N>\Delta T_{upfront}/\Delta T_{run}\) 才可能回本；这只是成本恒等关系，不是已取得的实验收益。

内核快一点，在调用很少时可能回不了本；稍慢但省掉大量构建或传输，也可能更适合某个任务。应分别报告冷启动、稳态、总任务成本和尾部延迟，保留重复测量、失败及原预算。已有 source-only 压缩或组件成绩不能清除旧全链超时。

## 八、LAN 与手机：连得到、能生成、能运行是三件事

**共同支持子集中的一份 HIA 源程序，可以分别生成不同平台的产物；目前完整 HIA 产品还不能覆盖局域网内包括手机的所有设备。** 跨平台至少要同时匹配 ISA、操作系统、调用 ABI、对象格式、加载方式和实际能力。Android 官方 ABI 定义包含指令集、寄存器与栈约定、数据布局及二进制接口；“都是 ARM64”不足以互换 Linux、Android 和 Apple 平台产物。[12]

此前只读核查中，7个配置别名均通过有界认证健康检查；完整uname输出显示：ai395、desktop、pocket4、rog、x230为Linux x86-64，mac/main为Darwin arm64。7个原请求最终均取得rc0和完整stdout/stderr；x230首次启动观察超时后使用完全相同key和参数取得实际job，服务返回reused=false，该历史如实保留。连接时长包括SSH启动，不能当纯网络RTT。别名可能指向同一物理机器，Mac/main不能直接算作两台设备。pocket4此观察是Linux，不是Android；没有由此证明手机本地HIA执行或最新发行已经安装。手机远程调用服务器工具，与手机本地加载和执行生成代码应分别验收。[126]

历史 Android 观察覆盖 **11 个程序、868 个有限调用场景**，包括特定加载字节、寄存器/ABI 和清理观察。这是有用的真机证据，但不是全语言、完整应用/JNI、长期后台运行、商店分发或所有 Android 设备的资格。当前 hosted scalar object 路由也不能直接冒称手机原生执行通过。[13]

给新 Agent 的机器可读描述应当列出精确 Hepta 配对、profile、目标 ISA/OS/ABI、object-only 或 executable、宿主能力和缺失能力时的错误。缺少目标 helper、profile 不符或设备能力不足时，保留明确拒绝；避免自动选一台别的机器，再把远端成功写成目标设备成功。

## 九、下一阶段验收应当怎样推进

建议按既有九项出口顺序闭合，先让最终来源真正走完原链，再扩大语言或设备域。以下是待验收工作，不是本稿已经执行的结果。[3]

| 出口 | 必须取得的真实证据 |
| --- | --- |
| CORE01 正常准备 | 共同源NDU、fresh61／normal11和当前package及8项控制已通过；3个package源码冻结0e39dbab，最终同HEAD零差已提交唯一run。继续construct/export、完整ordinary五供应输入／13项资产／原1830+3秒入口 |
| CORE02 冷链与后续消费 | 352d的construct/export已通过；其完整cold首阶段原run49869637611已在内部180秒失败。依据完整原阶段数据修复瓶颈，保持原180+3、2 workers、60阶段，再完成同源固定点、变异关系与后续消费者 |
| CORE03 安装后自重建 | owned输入源码接线750959ec及30／157纯数据控制已发布；原rc65仍未获得同源重建成功。需普通链成功、真实owned准备／验证和原授权安装入口，不重试被拒的额外诊断 |
| CORE04 已安装接口 | observation_id双仓实现和75份派生源码已完成，Runtime376da四配置验证已提交；继续HIA执行与统一来源、CLI／Worker／MCP同目录同image消费。在线旧11工具资料不继承候选12工具资格 |
| CORE05 跨重启选择 | 持久选择驱动真实 Worker；旧 lease 仍绑定旧代，新请求采用新代；丢收据保留原 key/owner/sequence 和 UNKNOWN |
| CORE06 退役与回收 | 最后 lease 前不能回收；pending/UNKNOWN 占用容量；只凭持有身份回收，旧清理失败不逆转成功发布 |
| CORE07 实质自举 | 共同域实际B1=B2=B3与两次完整产品生成已通过；继续把compiler、packer、recipe、authority、完整变异代和后继消费接到同一普通链 |
| CORE08 Core 覆盖 | 每个承诺的类型、操作、内存、模块与后端域都有正例和拒绝例，不以提高限额代替实现 |
| CORE09 目标平台 | 每个承诺平台完成来源到真实加载、ABI、任务输出、持久行为与清理的完整链，网络健康和对象生成分开记账 |

恢复语义尤其不能靠重试“刷绿”：原请求终态未知时保留 UNKNOWN，不换 key 自动重放；已 BOUND 也不等于完成；原 owner 的终态应在外层清理前实际观察。此前加入的只读 owner/lease 观察改善了诊断能力，但并不单独完成整个已安装 Worker 链。

安全结论同样需要单独验证。当前 security_sandboxed 仍为 false；进程隔离、资源上限、摘要和完整清理是具体机制，不能相加后直接称为对恶意程序的完整安全沙箱。系统应保持当前拒绝路径；本阶段优先完成同源实际链，再按明确威胁模型扩展覆盖，而不是先扩大能力宣告。

当前从已冻结0e39dbab推进实际同HEAD零差、construct/export和原180+3完整cold，再接普通发行、owned输入及后继安装消费者。并行验收376da的Rust四配置和fe99的HIA行为，开发保持原上限的完整编译器模块切分与共享预算接口。统一候选仍需把这些独立来源整合并重新整链验证。原rc65、真机应用域及额外诊断审批拒绝保留，无法用组件通过替代。[229] [232] [233] [238] [240]

---



## 依据与审计边界

按实际来源与观察区分结论；库存覆盖不等于逐行证明。修订27及以前的详细过程和原失败保留在Git历史，本稿整理当前结论及直接依据。工作环境重连后，旧临时目录已清空；本次从固定公有提交恢复所需数据，重新核对字节而不继承旧物理身份。恢复数据本身没有触发旧产品或旧数学调用重跑；本轮为新候选开展的组件调用和新Lean证明分别登记。独立数据读取中的格式假设错误及修正也如实保留。九项整体出口仍开放；不把排队或后台计算冒充持续研究，不创建每小时两项续研任务。

[2]: https://github.com/TrillionniumFoundation/Hepta/blob/cf0d361cd56e951b539e84e526e4256bb25cac78/hepta/hia_routes.py
[3]: https://github.com/TrillionniumFoundation/Hepta/blob/94967acbec8e928eed4c39b09c8f0a4ae4b8dc06/docs/audit/plans/CORE_CLOSURE_PLAN_C703_38B4.json
[5]: https://modelcontextprotocol.io/specification/2026-07-28/server/tools
[7]: https://github.com/TrillionniumFoundation/Hepta/blob/cf0d361cd56e951b539e84e526e4256bb25cac78/docs/HIA_AGENT_MACRO_POLICY.md
[8]: https://github.com/TrillionniumFoundation/Hepta/pull/1313
[9]: https://compcert.org/man/manual001.html
[10]: https://doc.rust-lang.org/reference/behavior-considered-undefined.html
[11]: https://github.com/TrillionniumFoundation/Hepta/blob/cf0d361cd56e951b539e84e526e4256bb25cac78/docs/evidence/hia-audit-20261211/leaf-affine/README.md
[12]: https://developer.android.com/ndk/guides/abis
[13]: https://github.com/TrillionniumFoundation/Hepta/commit/593c4d6aebbe1e6785fea8f398f2e1546c3aa705
[14]: https://sel4.systems/Verification/
[15]: https://verus-lang.github.io/verus/guide/
[16]: https://model-checking.github.io/kani/
[17]: https://github.com/TrillionniumFoundation/Hepta/blob/d945d7cea48a1d4a44e7eeb9566372a0a5fac922/docs/audit/evidence/root-composition-review-38b4-v20/PROGRESS.json
[18]: https://github.com/TrillionniumFoundation/Hepta/blob/f2dc5ec7effe7ecbe2582095663c71f15a61e083/docs/audit/evidence/native-archive-lz-branches-38b4/native-pair-v1/originals/readback/selected/originals/COMPONENT-RESULT.json
[19]: https://github.com/TrillionniumFoundation/Hepta/blob/cf0d361cd56e951b539e84e526e4256bb25cac78/hepta/hia_agent_macro_discovery.py
[23]: https://github.com/TrillionniumFoundation/Hepta/blob/3d59c4e3be5f732bd2eb6700586b636998c426bf/docs/HIA_AGENT_MACHINE_PLANS.md
[26]: https://github.com/TrillionniumFoundation/Hepta/blob/c5ba1b963bc6c0b993c4b0ed79591526fa154d94/docs/HIA_SELFHOST_CORE_SUPPORT.json
[29]: https://github.com/TrillionniumFoundation/Hepta/blob/c5ba1b963bc6c0b993c4b0ed79591526fa154d94/docs/HIA_CORE_WORKSPACE_PIPELINE.md
[30]: https://github.com/TrillionniumFoundation/Hepta/blob/c5ba1b963bc6c0b993c4b0ed79591526fa154d94/docs/HIA_TYPED_SCALAR_MODULES_V1.md
[39]: https://github.com/TrillionniumFoundation/Hepta/blob/1c4823c96d1223ced35020124fc4467e92bdf9c5/tools/generate_hia_cold_master_common.py
[40]: https://github.com/TrillionniumFoundation/Hepta/blob/17e6240e010477e10588d5282b31332a7c03b0a0/docs/audit/evidence/selected-core-named-ssa-38b4/current-package-source-v1/scalar-multiobject-compiler-gap-001/REVIEW.md
[41]: https://github.com/TrillionniumFoundation/Hepta/blob/1c4823c96d1223ced35020124fc4467e92bdf9c5/docs/HIA_BORROWED_CFG_MODULES_V3.md
[42]: https://github.com/TrillionniumFoundation/Hepta/blob/1c4823c96d1223ced35020124fc4467e92bdf9c5/docs/HIA_SAFE_CORE_MACHINE_VALIDATION.md
[43]: https://github.com/TrillionniumFoundation/Hepta/blob/1c4823c96d1223ced35020124fc4467e92bdf9c5/docs/HIA_AGENT_PROOF_RESULTS.md
[44]: https://github.com/TrillionniumFoundation/Hepta/blob/1c4823c96d1223ced35020124fc4467e92bdf9c5/hepta/hia_scalar_call_validation.py
[57]: https://github.com/TrillionniumFoundation/Hepta/tree/6dea33ca316ead54d798c7f5e439bb59724ee1df/docs/audit/evidence/slot-status-catalog-successor-38b4/v1
[58]: https://github.com/TrillionniumFoundation/Hepta/blob/768fa462622ff255c081c6b78eaade478b3fe3e6/docs/audit/evidence/live-runtime-readback-38b4/v1/README.md
[59]: evidence/latest-main-selected-proof-38b4/v1/README.md
[65]: https://github.com/TrillionniumFoundation/Hepta/blob/f650e066e3dbb775e01d3b81c0577cf0b0b505eb/docs/audit/evidence/native-archive-lz-branches-38b4/coherent-source-full-cold-original-v1/root-peer/ROOT_REVIEW.json
[68]: evidence/archive-get-component-38b4/v1/README.md
[110]: https://github.com/TrillionniumFoundation/Hepta/blob/7e9b27d170fb0c8e653e0c9fa73d4b0b5994bdc5/hepta/hia_verified_simd_check.py
[114]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/49507872047
[126]: evidence/current-progress-38b4/v17/LAN_PLATFORM_ORIGINAL_OBSERVATIONS.json
[139]: https://github.com/TrillionniumFoundation/hepta-runtime/tree/62e0c890d2e80241f02285951c056d15a8281e9b/docs/audit/evidence/installed-native-session-38b4/v1
[140]: https://github.com/TrillionniumFoundation/hepta-runtime/tree/c84e774c6cfdbc5eed96a805def3901f24fba2c4/docs/audit/evidence/installed-native-session-38b4/owner-evidence-v1
[184]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/49846639333
[185]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/49852873575
[186]: https://github.com/TrillionniumFoundation/Hepta/tree/ba078f9d16e02cfc1555447796252da313b424a0/docs/audit/evidence/native-archive-lz-branches-38b4
[187]: https://github.com/TrillionniumFoundation/Hepta/commit/3d59c4e3be5f732bd2eb6700586b636998c426bf
[188]: evidence/current-progress-38b4/v24/projector-ordinary/README.md
[189]: https://github.com/TrillionniumFoundation/Hepta/commit/00497314c77a1858587cfc55431694d509295824
[190]: https://github.com/TrillionniumFoundation/Hepta/tree/db56ef2cbcf943b0d0276e91d97b32fbc485936e/docs/audit/evidence/f127-byte-semantics-38b4/v1/decoder-checkpoint
[191]: evidence/current-progress-38b4/v24/REPOSITORY_INVENTORY.json

[128]: https://github.com/TrillionniumFoundation/Hepta/tree/7eb5865b9f82ac1c1df9ab73843f5a2b37899839/docs/audit/evidence/current-progress-38b4/v18/sha-eight

[152]: evidence/current-progress-38b4/v21/FRAME_FINITE_ROOT_PEER.json

[192]: https://github.com/TrillionniumFoundation/Hepta/tree/a248ff36db1630fdf9f0b182b956ae9715d9b310/docs/audit/evidence/current-core-native-pipeline-38b4/private-header1919-v1/construct-export-originals-v1

[193]: https://github.com/TrillionniumFoundation/hepta-runtime/commit/dc0e3bce92f418fc200d835afae9ddc140505b67

[194]: https://github.com/TrillionniumFoundation/Hepta/tree/095b5ecf45fa5b5d34f668a77fd58b4e29e82565/docs/audit/evidence/native-archive-lz-branches-38b4/native-budgeted-projection-v1/actual-native-packet-builds-v1
[195]: https://github.com/TrillionniumFoundation/Hepta/tree/30ec66be1f3ca85610f0fc240b923ba59a0e514f/docs/audit/evidence/f127-byte-semantics-38b4/v1/result-byte-supplement
[196]: https://github.com/TrillionniumFoundation/hepta-runtime/commit/0ab452df9000a52a7c212a85ff6add51b3a28c05
[197]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/49869637611
[198]: evidence/root-checkpoint25/README.md
[199]: https://github.com/TrillionniumFoundation/hepta-runtime/tree/c98ab81d1c107474648a789cddfed8bc61c6034f/docs/audit/evidence/runtime-hia-u64-bound-38b4/v1/original-run49864968794

[200]: evidence/root-checkpoint26/README.md
[201]: https://github.com/TrillionniumFoundation/Hepta/commit/4baafe0ca4af8f35816bc4b7953c3f4b3a46d023
[202]: https://github.com/TrillionniumFoundation/Hepta/commit/5cb6a81861295e3a7072ead12993a7e5093e3cf5
[203]: https://github.com/TrillionniumFoundation/Hepta/tree/24fecafeee44f6ab6af1826b016d9765e94792fc/docs/audit/evidence/selfhost-emit-word64-38b4-v1
[204]: https://github.com/TrillionniumFoundation/Hepta/blob/348cd48063ce2b4e7821aec167b6555a6275ebbb/docs/audit/evidence/cold-raw-index-samples-38b4/v2/JOURNAL_COMPARISON.json
[205]: https://github.com/TrillionniumFoundation/Hepta/blob/e9739591100ec5b109ce67e5d818b5ac152b289e/docs/HIA_COLD_RAW_INDEX_SAMPLES.md
[206]: https://github.com/TrillionniumFoundation/Hepta/tree/ecc36dda5f099c452ad5da672bc18744e61dfae1/docs/audit/evidence/native-archive-lz-branches-38b4/native-budgeted-normal1920-v1
[207]: https://github.com/TrillionniumFoundation/Hepta/commit/5bd4118cde88a289b2bd5ccc43b1f337677c0b51
[208]: https://github.com/TrillionniumFoundation/Hepta/tree/574999215deed3d82f443867ae2c92f00e2c7346/docs/audit/evidence/f127-byte-semantics-38b4/v1/emitter-source-semantics
[209]: evidence/root-checkpoint26/RUST_SELECTED_MATRIX_SUMMARY.json
[210]: evidence/root-checkpoint26/COLD_COST_SUMMARY.json
[211]: https://github.com/TrillionniumFoundation/Hepta/tree/8efbeac0143f671b554b0776f3f59fa0cf9e7b84/docs/audit/evidence/selfhost-emit-word64-formal-38b4/v1
[212]: https://github.com/TrillionniumFoundation/Hepta/tree/87218f9b3833de3ace1f6dbd36f798fb3fcdfa8d/docs/audit/evidence/reference-tick-word-38b4-v1
[213]: https://github.com/TrillionniumFoundation/Hepta/tree/556a7927c6f7b395c4f6e6751ec08ae24e3e3277/docs/audit/evidence/current-emit64-ndu-root-inputs-38b4/v1
[214]: https://github.com/TrillionniumFoundation/Hepta/tree/5717ef995139a736e8857d5bcc4db72cdecb2584/docs/audit/evidence/json-cursor-assembly-38b4-v1
[215]: https://github.com/TrillionniumFoundation/Hepta/commit/6adc04bef99ee4ce9188b6f28bb7b94e0143e7b5

[216]: evidence/root-checkpoint27/README.md
[217]: https://github.com/TrillionniumFoundation/Hepta/commit/62e2f964eee0d70fad1e8008377222e1eb5da619
[218]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/49908620277
[219]: https://github.com/TrillionniumFoundation/Hepta/commit/def3e7db4b552addb68a70e62a5739d7f3e7df83
[220]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/49917390161
[221]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/49904860342
[222]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/49918019515
[223]: https://github.com/TrillionniumFoundation/Hepta/commit/750959ecce907fc172e8f85d5118aa787495fe09
[224]: https://github.com/TrillionniumFoundation/Hepta/blob/d035a6622cca5a3747721b37d93e9ebfe5a66256/docs/audit/evidence/core03-installed-native-inputs-actions-38b4-v3/original/raw/native-rebuild.result.json
[225]: https://github.com/TrillionniumFoundation/Hepta/tree/cb15fd41171907f30d99f1dbad4eb500022a17c3/docs/audit/evidence/reference-vm-tick-formal-38b4/v1
[226]: https://github.com/TrillionniumFoundation/Hepta/tree/45360eb33101f490faaed0554eb6a28b2fa6b3da/docs/audit/evidence/private-call-offsets-38b4/v1
[227]: https://github.com/TrillionniumFoundation/Hepta/commit/6fa374216beda62ea9e1f967f12a8d7cc288cebc
[228]: https://github.com/TrillionniumFoundation/Hepta/commit/c3ff7ede5ec55af8203b6e2bdc9cd8ca016be79e

[229]: evidence/root-checkpoint28/README.md
[230]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/49922099555
[231]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/49926658959
[232]: https://github.com/TrillionniumFoundation/hepta-runtime/commit/376da0989882b88f11fb308044c474d181ab2d13
[233]: https://github.com/TrillionniumFoundation/Hepta/commit/fe99e272cbe239d8a6f8e9599ea001f5d2de8c4b
[234]: https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49927704209
[235]: https://docs.github.com/en/actions/reference/workflows-and-actions/contexts#context-availability
[236]: https://github.com/TrillionniumFoundation/hepta-runtime/commit/e33d266e5d7ba8f20963732dcc5ec5b1e9c7497a
[237]: https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49928892245
[238]: https://github.com/TrillionniumFoundation/Hepta/commit/0e39dbabec4b511d4a8a13148b266f203929b949
[239]: https://github.com/TrillionniumFoundation/Hepta/commit/166fe2f81907482bfd0a729f4dcdc47cc366503b
[240]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/49930161119
