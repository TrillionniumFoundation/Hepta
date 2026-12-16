# Hepta / HIA 架构审计：独立语言、直接机器码、自举与实际交付

## 一、当前结论与审计范围

**HIA 已具备独立语言的关键结构和真实直接机器码后端；原生模块化入口、完整自身输入编译和新的编译器字节固定点已有实现或实际结果。全 Core 正常自举、完整冷启动、安装后自重建和默认 Agent/Worker 闭环仍未完成。** 最新同源 352d4edc 完整冷启动仍在原内部 180 秒期限处失败，不能把准备、导出或局部后端成功转授给整链。形式化、跨平台与性能结论分别受实际支持域约束。

| 用户的问题 | 证据支持的回答 |
| --- | --- |
| 是不是独立智能化汇编语言 | 是面向 Agent 的有类型抽象汇编／Core 语言，具有独立语义、合法性规则及直接机器码生成路径 |
| 能否用 HIA 写自身后端与整套 Core | 已有 HIA 原生编译器、完整 127／128 函数输入编译和一次实际优化后的自编译固定点；整套 Core 普通生产、全部承诺语义与安装闭环仍待完成 |
| 是否应提供 MCP/tools | 有助于新 Agent 发现能力、构造正确输入、解释失败和采用实际产品；MCP 自身不保证代码正确或性能收益 |
| 优化能否由 contextual AI 主导 | 候选生成与盈利性选择可以由 Agent 主导；确定性工具仍须正确实现语义降级、编码、ABI、重定位和拒绝规则 |
| NDU 能否宏观优化代码 | 可以优化探索、实验预算、信息获取、复用和停止时机；当前无超过强普通基线的端到端收益证据 |
| 能否绝对安全并超过 Rust | 不能作无条件保证；可以证明明确域与模型内的具体性质，当前不足以宣称整体超过 Rust |
| 能否全局优化并超过 Rust/C++ | 尚无通用全局盈利性搜索或普遍领先的证据；已有局部收益、相近结果和退化 |
| 一份代码覆盖 LAN 和所有手机 | 共同子集可针对不同 ISA/OS/ABI 生成各自产物；完整产品与所有手机能力仍未覆盖 |


本稿核对完整受跟踪目录和真实来源关系，对关键实现作完整文件审查及定向实际验证。本次冻结的实际产品候选 **Hepta 352d4edc** 为 **11,465 文件／727,659,582 字节**，**Runtime 格式修复后继 0ab452df** 为 **9,753 文件／407,280,031 字节**，完整 Git Merkle 均已独立重算。同期观察的 Hepta main 已进到 **0ca4420d**，为 **3,441 文件／93,714,057 字节**；Runtime main 仍为 **f9dfe4f4**。另有分别验收的原生入口注册 **5cb6a818**：**11,481 文件／728,074,578 字节**；字写入优化 **24fecafe**：**11,468 文件／727,674,002 字节**；冷启动索引 **e9739591**：**11,473 文件／727,718,276 字节**。它们尚未获得共同整链资格。库存包括测试、文档和原件，不代表语言覆盖率。完整目录审计与关键路径审查不等于每行均经形式化证明。[191] [200] [202] [203] [205]

## 最新实施与原始结果（修订 26）

**本轮已推进实际源码修复、原生自编译和源语义证明。完整冷启动仍为失败；各源码后继正在接入共同的正常生产链。** 下列结果分别绑定自己的完整输入、实际调用和输出，组件通过没有转授为整套产品资格。[200]

### 正常入口与自举

既有 **352d4edc** 的正常 package 三阶段／八项检查、fresh61／normal11，以及七阶段 construct/export 均已真实成功。后者产生53项工具链资产，导出1,919项、352,285,107字节源码。新的 HIA projector 已实际消费两套完整 Core；两份packet各经过七阶段、五次原生调用，生成724,992与208,896字节ELF。实际模块数为两个；64模块帧容量不等于任意64模块均已可编译，最终ELF本身未在该观察中执行。[184] [185] [188] [192] [194]

源码 **4baafe0c → 5cb6a818** 已把完整HIA文本、原生分区、对象和链接接入一个正式入口，注册新projector、prepare、Worker、package domain、MANIFEST及构建来源清单。入口保留宿主的完整Core、SSA、资源和ABI检查，复用正常组件作者与既有cold选择门。7项入口数据控制及8项来源注册控制已通过；这些控制没有执行新整链。新增projector使原生authority由1,919项变成1,920项，cold支持清单由1,918项变成1,919项，明确移除新增项可恢复原清单字节。[201] [202]

来源 **5cb6a818** 的唯一正常生成run **49892022618** 已官方成功，并完成Root对22,895,965字节原artifact全部107成员／28,640,782展开字节的完整复核。11项正常生成和检查均成功，外层完整观察91.842496905秒，其中实际owner调用84.67236929秒。14份真实生成源码将整树从83b10841推进至2548f88b，已冻结为 **6adc04be**；1,920项来源清单和1,919项非自身合同输入已逐项重建匹配。原source-before/after记录包含11,481项、84次正常物理重写和361个捕获输入；所有11个内部owner均完成原期限及清理，最终观察到ECHILD。[206] [200] [215]

Root使用逐段审阅的数据reader重新核对全部生成内容、双Merkle、HIASXM与HIASCG线格式及完整合同关系；18份、51,624,045字节当前输入前后相同，没有再次执行产品。原600秒总owner、120秒模块、30秒contract及3+3秒清理保持不变。此任务使用明确保留的旧preseed输入，当前新源的fresh同HEAD资格仍须实际构造。接下来的package三阶段／八项控制绑定这次真实生成源码。[200]

### 编译器八字节写入优化

源码 **24fecafe** 只在实际 `emit_bytes` 原mode 2／完整容量守卫内，为 `remaining == 8` 增加 `word_store`。原4字节快路径、短容量递归、错误前缀与游标行为保留。完整127函数中仅f45改变，其余126函数完整Core相同；3项测试覆盖722次参数化调用。[203]

实际18次原生组件调用得到四个完整字节关系：旧B3重现旧650,214字节机器码；旧B3生成新650,904字节机器码；新编译器编译自身精确重现新机器码；新编译器编译旧源精确重现旧机器码。随后七组交替配对编译完整旧127函数输入，中位耗时 **619,313,534 → 590,715,716 ns**，候选／原版比值 **0.9538233602**，本地中位下降约 **4.62%**。Root独立读取18份完整1MiB输出，包括未用尾部，共18,874,368字节；113份、29,349,738字节输入前后相同。该实验使用既有child和固定限制，CPU竞争未受控，不是完整cold或相对Rust/C++的性能结果。[203] [200]

### 冷启动索引优化

源码 **e9739591** 修改归档去重的候选选择：64–512字节块仍在原调用位置直接做完整指纹；大于512字节的块读取32个有界八字节样本并折叠键。实际复用仍经过原索引边界、物理读取、摘要／解码和完整字节比较；同样本、不同正文会被拒绝复用，空索引和uniform bypass保持原行为。12项源控制全部通过，正常作者生成74函数、1,292块、6,544操作的完整driver，当前 **501,031字节机器码**已由HIA编译器实际生成。[204] [205]

原失败冷任务的28份journal提供 **933,434个完整块／6,264,499,834逻辑字节**。完整数据模型比较中，候选指纹读取由1,870,580,449降至62,276,806字节；encoder请求由843,378变为843,187，候选编码数据读取增加39,914,455字节。模型输出wire逐字等于原记录。比较保留原canonical encoder字节，没有重新执行encoder，不是整链wall-time测量。[204]

两轮成功原生组件测量保留140次helper调用；加上三次完整driver编译和三次helper编译，共146次原生调用。当前短块直接分派版本的七组配对中位数如下；每次测量计算1,024次指纹并核对实际输出，全部样本保留。[205]

| 块长（字节） | 原版中位耗时（ns） | 候选中位耗时（ns） | 候选／原版 |
| ---: | ---: | ---: | ---: |
| 64 | 53,250 | 60,275 | 1.131925 |
| 512 | 209,315 | 182,174 | 0.870334 |
| 513 | 216,905 | 105,666 | 0.487153 |
| 4,096 | 1,440,764 | 107,216 | 0.074416 |
| 16,384 | 5,451,581 | 141,747 | 0.026001 |

64字节块仍有退化。这是驻留内存helper微测，包含输入复制，未覆盖journal I/O、候选比较或完整冷启动。新完整driver只完成机器码生成，尚未整体执行。第一次组件脚本缺少测试用复制函数而失败，发生在两次完整driver编译成功之后；该失败、修正和调用数均保留。最终采用依据是共同来源的整链耗时和语义结果。[205]

### VM计步路径的独立候选

源码 **87218f9b** 保留实际冷任务已经使用的guarded-word VM，只在86函数中的 `f37/tick` 增加固定头部word读取／写入守卫，其余85函数完整Core相同。计步仍按u64回绕，先写计步器、再读取限制；短buffer走完整原fallback，3项测试覆盖35组counter/limit及180组长度组合。这项源码目前单独登记，尚未选入联合正常cold链。[212]

实际72次原生调用包括48次完整构造和24次VM执行。两个原721,640字节ELF均精确重建，新两个ELF各723,558字节。24次执行对两个唯一原始输入产生完全相同的160字节结果，分别保留130,013与70,019计费步数。owned profile各五组交替配对，墙时中位比为 **0.953646／0.964646**，子CPU时间比为 **0.955817／0.964239**；export-30m另各一组，但使用的仍是原1,000万步预算输入，没有测到3,000万步工作量。[212]

Root完整读取216份原stdin/stdout/stderr，重算48条构造依赖、24份完整输出及全部时间样本；528份、54,434,989字节当前输入前后相同。此组件只有起始289项来源hash，缺少原执行结束时的完整来源快照，也没有全后代ECHILD证明；事后读回不能补成历史观察。独立组件限制为180／20／3秒，不能称作原cold owner。该结果支持继续整合此候选，不关闭整链或安装门。[200] [212]

### JSON canonical汇编热点的混合结果

源码 **5717ef99** 针对实际资格汇编器使用的guarded-word JSON canonical前端，仅改变22函数中的 `append_byte/f1`。workspace至少64字节时，直接读取固定游标，写出目标字节后再更新游标；短workspace保留整个原fallback。3项hosted控制覆盖2,728个长度、边界、重叠视图与完整状态比较。[214]

一次实际组件执行包含44次原生构造、20次原输入比较。原1,172,649字节assembly ELF精确重现，候选1,173,093字节；全部20份完整stdout逐字节等于原结果，合计38,806,010字节。新执行使用原155,730字节native subprocess owner和原180／3秒外owner，实际314份source/input初末内容及物理记录一致，最终ECHILD。Root进一步全读448份原capture、64份128字节receipt与44条构造依赖；802份、121,421,235字节当前输入前后一致。[200] [214]

性能未达到稳定采用标准。两个原容量输入各五组交替配对：capacity-148的中位耗时比0.869016、总耗时比0.930529、配对比中位0.963629，3／5组更快；capacity-199的中位耗时比0.953229，但总耗时比 **1.055059**、配对比中位 **1.020983**，仅2／5组更快。CPU记录也保留第二组的总耗时退化。该候选保留为功能对照研究，未选入默认优化；两个输入属于同一相关工作负载族，不支持普遍提速判断。两次native执行前的hosted常量导入失败亦保留。[214]

### 形式化证明与Runtime

既有227字节f127的44条指令、41步成功执行和字节内存关系继续保留。固定发射器对应审查把64个定义中的60个起点连到实际符号／对象数据；f126相对起点262,898与长度257给出下一**定义**f127的263,155，而非下一导出符号。最终ELF精确区间为[723,347,723,574)，正文227字节。f32／f33／f34／f116私有起点仍未从既有公共符号数据解决；这一步是有明确发射器前提的完整数据核对。[195] [207]

新增6个Lean模块、38条成功定理依赖记录，证明实际提取的八／四字节读写、put/get roundtrip、八次写入循环、有效模式的游标推进，以及三字symbol的value／size关系。游标实际通过四字节字段读写，因此需要 `cursor + 8 < 2^32`，连续三个word需要 `cursor + 24 < 2^32`。11次新Lean调用中6次成功、5次草稿失败均保留，旧35次不重跑；固定60+3秒owner及清理条件未变。Root完整核对129公共路径、8份base64片段、141个归档成员及477条原路径，展开逻辑字节271,474,534，没有重新执行Lean。[208] [200]

进一步针对真实 **352d → 24fecafe** 的两行优化新增3个Lean模块、18条定理：在原完整容量守卫内，八次逐字节写入与word store具有相同最终输出、返回零及32位游标；输出窗口和workspace游标窗口之外的字节保持不变。源binder完整核对四个父／候选文件，仅f45改变，16块变18块、15个对应块满足typed alpha等价；f38／f39完整机械提取后在Lean中接到既有游标语义。[211]

短容量仍进入原递归分支。新定理保留任意未改分支的实际结果，结果可以包含写入前缀、trap或预算结局；初始短八字节请求的递归计数降到八以下，不能选择新增word分支。这是明确范围内的局部contextual替换，不是整个递归编译器的形式化小步语义。四次新Lean调用中三次成功、一次失败完整保留，原38条不重跑。Root独立核对全部83个新公共路径、16个归档片段、111个TAR成员、255条原件路径和18条依赖记录；原件逻辑字节121,948,760，实际工作副本具有原调用前后的完整内容与物理记录。[211] [200]

这些定理保留地址范围、已初始化读取、输出与workspace分离、游标32位不回绕等前提。优化等价限定为独占可变buffer、无并发或中间观察的最终存储语义；中间写轨迹、硬件原子性、指令预算与耗时没有证明相等。源提取器、parser、全编译器、native word-store后端、实际ISA及操作系统尚未整体形式化，成功存储模型也不承诺部分失败的事务回滚。[208] [211]

Runtime u64边界修复 **dc0e3bce** 及纯格式后继 **0ab452df** 的唯一后继run **49872238896** 已完成四配置：default/no-default 174项、c703/no-default 164项、default/all 174项、c703/all 164项，全部实际通过，合计676次执行、174个不同测试名。配置各排除了2,676或2,733项非选定测试；c703少的10项为保留的兼容测试。关闭的是固定HIA/native-job筛选的四配置门，并非未筛选Runtime全库测试或在线Worker/MCP安装资格。新精确整数和binary64上边界两项均在四配置通过。Root全读四份原ZIP的52成员／6,483,046字节，并将全部9,753条源码图记录与1,196个Git子树重算匹配。[209] [200]

### 原完整冷任务与共同来源缺口

同源352d原run **49869637611** 仍为FAIL：原生owner工作180.010151312秒后rc124，清理0.023784557秒并观察到ECHILD；full-cold外层200.826424589秒，没有触及360秒外层期限。60阶段中26份journal完整、2份部分、32阶段没有journal；记录267,373个完整节点，计划479,890。13,763次op5 child与原trace匹配，局部超时为0；返回码0／2／-4分别12,997／294／472，需按原计划区分接受与预期拒绝。两个worker的op5耗时相互重叠，203.359152581秒之和不能当作wall time。[197] [210]

共同来源不能只把三份修改放在同一个提交。现有NDU RANK的89项来源包含 `selfhost.hepta`；新编译器改变了它，旧观测应当拒绝新输入。旧private-header生产者也有自身固定来源。联合后继必须正常构造新的NDU输入／报告和相应组件，保留历史profile，不把可逆旧字节投影当作新源已经运行。此后才能在原180+3秒、两个worker、60阶段不变的完整任务中验收。局部提速、索引读取减少和证明数量都不能代替该实际结果。[200] [202] [203] [205]

新的NDU七根输入准备已发布为 **556a7927**。从已公开的原9,719,587字节archive完整核对333成员／47,911,927展开字节，只选择原七根的3,678,177字节。Root重新读完两条数据入口的全部成员、七根正文及新locator；39份、27,754,804字节当前输入前后一致。未来CI的1,933字节locator有确定内容，但其物理根文件尚需在实际CI中逐一读取；这一步没有执行根文件，也没有获得新NDU构造资格。新构造器仍保留原五阶段、180／120／20／30秒限制及单一owned文件边界。[200] [213]

自动审批曾拒绝把含原239,584,296字节冷任务ZIP、原始日志及物理图的231文件批次公开到GitHub，理由是原始内部产物外传超出此次审计的发布授权。该批次没有改用其他ref、API或主机重传。新汇总只发布可审阅的源码、证明及小型派生统计；受阻批次不在本次新增文件中。原安装入口额外诊断的单独审批拒绝继续保留。[200]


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

MCP 已有的 11 个工具和有限 fresh-agent 任务，说明 Agent 可以通过真实接口发现、提交、检查或消费部分能力；它们不是“AI 已经优化整个语言”的证明。MCP 标准提供工具发现、描述、输入输出和调用协议，本身不证明工具正确、目标程序等价或优化有收益。[5]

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
| CORE01 正常准备 | 352d的package、fresh61／normal11、construct/export已通过；新统一入口及1,920项注册完成正常11生成和原件复核。随后验收package与共同新源、完整ordinary五供应输入／13项资产／原1830+3秒入口 |
| CORE02 冷链与后续消费 | 352d的construct/export已通过；其完整cold首阶段原run49869637611已在内部180秒失败。依据完整原阶段数据修复瓶颈，保持原180+3、2 workers、60阶段，再完成同源固定点、变异关系与后续消费者 |
| CORE03 安装后自重建 | 正常安装、验证、导出、自重建和完整发布读取；解决 rc65 的实际来源，不使用宿主回退冒充 |
| CORE04 已安装接口 | 当前 CLI、Worker、Runtime、MCP 实际调用一致，目录、schema、image 与源码配对完整 |
| CORE05 跨重启选择 | 持久选择驱动真实 Worker；旧 lease 仍绑定旧代，新请求采用新代；丢收据保留原 key/owner/sequence 和 UNKNOWN |
| CORE06 退役与回收 | 最后 lease 前不能回收；pending/UNKNOWN 占用容量；只凭持有身份回收，旧清理失败不逆转成功发布 |
| CORE07 实质自举 | 字写入优化已产生新机器码、自编译固定点和编回旧源的关系；须把编译器、packer、recipe、authority的共同新源正常生产与完整变异代一起验收 |
| CORE08 Core 覆盖 | 每个承诺的类型、操作、内存、模块与后端域都有正例和拒绝例，不以提高限额代替实现 |
| CORE09 目标平台 | 每个承诺平台完成来源到真实加载、ABI、任务输出、持久行为与清理的完整链，网络健康和对象生成分开记账 |

恢复语义尤其不能靠重试“刷绿”：原请求终态未知时保留 UNKNOWN，不换 key 自动重放；已 BOUND 也不等于完成；原 owner 的终态应在外层清理前实际观察。此前加入的只读 owner/lease 观察改善了诊断能力，但并不单独完成整个已安装 Worker 链。

安全结论同样需要单独验证。当前 security_sandboxed 仍为 false；进程隔离、资源上限、摘要和完整清理是具体机制，不能相加后直接称为对恶意程序的完整安全沙箱。系统应保持当前拒绝路径；本阶段优先完成同源实际链，再按明确威胁模型扩展覆盖，而不是先扩大能力宣告。

当前顺序是：完成1,920项正常来源生成和package；把字写入、冷索引及原生入口接入新的共同source domain，正常构造NDU与来源相关产物，再验收原预算完整cold、后继固定点与消费链。并行按实际源码推进内存、调用和循环证明，根据原任务的真实CPU成本继续修复瓶颈。Runtime选定四配置门已通过，下一步为先决条件满足后的安装、Worker与MCP整链。原安装rc65、设备实测缺口及额外诊断审批拒绝继续保留。[200] [202] [203] [205] [206] [208] [209] [210]

---



## 依据与审计边界

按实际来源与观察区分结论；库存覆盖不等于逐行证明。修订25及以前的详细过程和原失败保留在Git历史，本稿整理当前结论及直接依据。工作环境重连后，旧临时目录已清空；本次从固定公有提交恢复所需数据，重新核对字节而不继承旧物理身份。恢复数据本身没有触发旧产品或旧数学调用重跑；本轮为新候选开展的组件调用和新Lean证明分别登记。独立数据读取中的格式假设错误及修正也如实保留。九项整体出口仍开放；不把排队或后台计算冒充持续研究，不创建每小时两项续研任务。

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
