# Hepta / HIA 架构审计：独立语言、直接机器码、自举与实际交付

## 一、当前结论与审计范围

**HIA 已具备独立语言的关键结构和真实直接机器码后端，也已实测用当前编译器处理完整自身 HIA 输入；全 Core 正常自举、冷启动、安装后自重建和默认 Agent/Worker 闭环仍未完成。** 当前最大的实测阻断仍是完整冷链的内部 180 秒期限。形式化、跨平台与性能结论分别受实际支持域约束。

| 用户的问题 | 证据支持的回答 |
| --- | --- |
| 是不是独立智能化汇编语言 | 是面向 Agent 的有类型抽象汇编／Core 语言，具有独立语义、合法性规则及直接机器码生成路径 |
| 能否用 HIA 写自身后端与整套 Core | 已有 HIA 原生编译器与完整 127 函数输入编译结果；普通生产、全部承诺语义、各代固定点和安装闭环仍待完成 |
| 是否应提供 MCP/tools | 有助于新 Agent 发现能力、构造正确输入、解释失败和采用实际产品；MCP 自身不保证代码正确或性能收益 |
| 优化能否由 contextual AI 主导 | 候选生成与盈利性选择可以由 Agent 主导；确定性工具仍须正确实现语义降级、编码、ABI、重定位和拒绝规则 |
| NDU 能否宏观优化代码 | 可以优化探索、实验预算、信息获取、复用和停止时机；当前无超过强普通基线的端到端收益证据 |
| 能否绝对安全并超过 Rust | 不能作无条件保证；可以证明明确域与模型内的具体性质，当前不足以宣称整体超过 Rust |
| 能否全局优化并超过 Rust/C++ | 尚无通用全局盈利性搜索或普遍领先的证据；已有局部收益、相近结果和退化 |
| 一份代码覆盖 LAN 和所有手机 | 共同子集可针对不同 ISA/OS/ABI 生成各自产物；完整产品与所有手机能力仍未覆盖 |

本稿核对完整受跟踪目录、真实来源关系，对关键实现作完整文件审查和定向实际验证。当前组合正常输入 d241027c 的独立 Git Merkle 库存为 11,431 文件、713,067,399 字节；hepta-runtime 主分支 f9dfe4f4 为 9,751 文件、406,492,854 字节。目录包括测试、文档和原件，不代表语言覆盖率；全目录审计不等于逐行形式化证明。[112]

## 最新实施与原始结果（修订 19）

**Core package 与 Worker ledger 绑定已合成 d241027c，其完整输入的正常生成、校验和8项控制均已通过。真实 op5 已完成 6 次入口／192 次正常编译和约 4.16 亿逻辑字节检查；三组耗时两快一慢，窄分块候选也保持性能 HOLD。Runtime 原生安装联调的输入准入已实现并通过 8 项纯数据控制，实际 Session 接线仍在推进。完整冷链仍是原 180 秒超时，九项整体出口仍开放。**

| 工作项 | 已取得的实际结果 | 当前边界或阻断 |
| --- | --- | --- |
| 同源 source72、fresh61、normal11 | 72 项零跳过、61 次调用及 11 项原流程均通过；原完整归档已公开固定并重组核对 | 仅属于 1900c038 |
| 同源 construct/export | 原 run49747913781 成功；构建103.290秒、导出29.696秒、外层140.044秒，50安装资产、1,914导出来源；38个公共归档分片全部字节读回一致 | 不等于 cold/install 通过 |
| 原六阶段 cold/post 链 | run49752910836 实际 FAIL；内部180.001738846秒、返回124；清理ECHILD且0 owned | 首阶段失败，后五阶段未执行 |
| Runtime 正常作者与34项控制 | 两个正式作者及34项、零跳过通过；73成员完整原件公有读回通过 | 两个真实输出已保留到a8c6883f，未执行新Worker |
| 普通 Core 双对象入口 | d03881fc 接入七阶段／五调用 builder，8项实际数据控制通过 | 使用明确builder/process doubles；不是新普通链原生执行 |
| Core 正式来源与计划 | 正常目录作者及8项数据控制通过；来源1917／冷来源1916；计划4955→5049节点、74→77发布项 | 新增9次原生调用只是完整计划中的待执行操作；58根／60阶段／907绑定不变 |
| journal 分块候选 | 原8次正常构建成功；随后6次有限正常入口成功，全部逻辑journal相同 | 两种文本变慢，泛型默认保持16,384；继续验证更窄规则 |
| SHA八轮候选 | 原8次正常构建成功；820次有效流入口、410对完整状态／输出全部一致 | 9对CPU测量仅5对更快，中位old/new=1.007127，性能HOLD |
| Core package/caller 新域 | e9ea1997 上正常作者45.136秒、check31.400秒、8项控制53.356秒，全部通过 | 三输出绑定完整输入；后续源码合并须正常重生 |
| Runtime ledger 绑定 | 6285ee91 显式生成subject、ledger config、Runtime config；原13项加新8项数据控制全通过 | 未初始化或运行真实ledger／Worker |
| Runtime安装场景目录 | 0668fe23 修复硬编码11工具，接纳保留实际SHA绑定的精确有序11／12工具集合；5项定向数据控制通过 | 原生安装Worker链未通过；不能把hosted Worker联调当作新原生Worker |
| LAN平台身份 | 7配置别名的有界uname成功；另实际读取XT2551_3手机为Android16／API36／arm64-v8a | 不是7台独立设备，也未因此取得手机本地HIA交付资格 |

### 共同源码与实际生成物

Root 将 c265c1f8 的五份新文件、两处注册与两份真实目录输出合入 b03220e1，形成 **a8c6883f7411e1854890e3dea0d6655c03b67a22**，独立重算树 **927a4d18a001a7ce1210e77857c7b57ed974c3c3**。完整旧目录在删除三条精确新行后逐字节还原；注册文件在删除五条精确登记后逐字节还原。Runtime的两个真实二进制输出保持 ac0afe66 与 e37f3a15，四个原计数字节修改未被覆盖。源码合并不转授任何旧来源的cold或installed资格。[121]

Core正常目录生成0.551秒、check0.368秒，8项数据控制零跳过，完整观察37.273190825秒。33原件包含四份完整物理来源图及14份完整旧新计划，18,910,321展开字节；公有归档4,023,691字节已经完整读回。三份HIA分别为frontend、object、linker，保留v1/v1/div后端。原七阶段的每个节点、所有原binding、发布项及后续索引关系完整核对；新计划新增94节点、三份非执行raw-flat发布与9次待执行原生调用。正常来源准备入口、旧NDU观察和物理读取均保留。新来源仍须取得自己的完整冷报告。[122]

普通package/caller支持路径的新来源域已在35a4c65b实现，保留旧1913／1912默认与全部检查。Root重算完整树adba3b0e172a6b12c9c5f42dbaa80ca6821a4c40，11,433文件、725,845,911字节，六个变化路径已完整审读。真实调用关系确认它是显式current package/caller支持路径；默认wheel/native distribution仍有各自的release-contract与cold准入。[129]

正常输入e9ea1997明确将reader pin置None并移走旧两生成数据。正常generate、check、显式八方法控制各保留180+3+3门槛，实际45.135571703、31.400478873、53.356035666秒，外层166.460819780秒，均无超时、异常或残组；八方法零失败／错误／跳过。仅预定三输出变化，后两阶段完整来源图不变。真实reader为cb0138e8、profile为fe2999d9／104,647字节，history为d2eadc1e／13,538,265字节；完整保留379个旧端点／43,024,824字节及整个输入commit/tree/index。[130]

这三输出绑定e9ea完整输入。即使后续修改只有三个不重叠文件，合并后也必须正常重生：reader绑定完整profile，profile绑定head/tree，history保留所有输入项；消费者重算Git身份并逐项真实读取。先完整保留本次PASS，再为固定的共同来源重生，不能仅更新来源标签或继承旧冷资格。[130]

Runtime既有两正常作者耗时17.113920128与1.267278567秒；34项控制owner23.071220681秒，外层53.425898509秒。原10,771,498字节ZIP的73成员、30,872,229展开字节、五份11,419项来源地图及18输出已完整保管。只有两份hiastd内容变化，另16文件为同内容重写；测试期间全部源码字节与物理记录不变。历史session65815两份本地物理地图已丢失，保留其原stdout/stderr，不能用新地图替代。[115][120]

### 保留失败，验证真实成本改进

构建／导出原归档为116,654,727字节、2,042成员；完整CRC、内容、Git身份和模式已核对。11,353源码的字节／模式／Git根前后一致，另1,952显式捕获输入的物理记录前后一致。38个公有分片现已全部按固定commit逐字节读回，覆盖完整原ZIP一次，无产品重跑。[113][123]

原冷链内部180秒期限、两worker、60阶段和后五个门均未调整。完整失败归档2,028成员、718,561,340展开字节保留。两份signed journal虽已有各22,544条完整记录，但正常driver后面仍有fsync、流式SHA终结、整份物理journal重新读取／SHA比较、成功回执及正常退出；记录完整不能证明阶段完成，也不能单凭该现象把全部耗时归因于SHA。[114][123]

journal候选将私有原始块上限改为65,504字节，保留65,536字节编码范围、独立解码、逐字节原文比较、指纹检查、完整SHA及最终全文件复读。u16字典位置上界和全部工作区边界已复核；112分区边界、65,441个采样域长度和5个不同来源拒绝控制通过。旧新各4次实际正常编译／投影／后端／打包共8调用全0，5.530083276秒，原30秒每调用与180+3 owner保持。旧Core、projection、flat、packet和335,609字节driver精确复现；新机器码只改4字节。83个正常构建原件已公开读回。随后实际完成6次有限正常入口，每份journal含258条完整逻辑记录，header、输入与结果正文逐字节相等；原180+3 owner正常退出并取得ECHILD。这一步只使用import/slice/drop，没有执行op5目标程序，不能替代原60阶段冷链。[123][127]

| 完整样本 | 原入口耗时 | 大分块入口耗时 | 原物理journal字节 | 大分块物理字节 |
| --- | ---: | ---: | ---: | ---: |
| 策略文本67,761字节 | 0.064331秒 | 0.115907秒 | 86,494 | 68,231 |
| HIA文本376,461字节 | 0.315143秒 | 0.600172秒 | 384,134 | 279,255 |
| 原实际结果2,146,481字节 | 1.601212秒 | 0.766983秒 | 894,587 | 289,885 |

这些单次顺序配对包含driver最终同步与独立物理SHA复读。两项文本退化完整保留，故泛型65K候选HOLD。后继只考虑真实op5 stdout内完整重复字的区域，每个65,504字节候选逐一检查全部8,188个u64，其余情况恢复16K编码／消费。预读开销及失败时已消费前缀可能改变，须单独核对；后继尚不继承泛型候选的性能结论。[127]

SHA候选保留原任意alias fallback、全部stream／padding逻辑和完整u64状态语义，只把末48轮的四轮分组改为八轮分组，并合并一次纯地址计算。普通源码作者实际产生4函数、66基本块、1,604操作，最大556局部槽、16条边参数；不提高容量。5项控制通过／零跳过。51份实际导入源码均属于5,112份完整Python输入捕获，前后字节和物理记录一致；源码观察3.890645885秒。全部148状态字、64次schedule写入及170读／72写的顺序和表达式一致。完整源、HIA、canonical Core、表达式DAG和前后地图保存在15成员归档。[124]

其后真正使用原assembly、projector、后端、packer完成旧新各4次调用，8次全0，外层3.010930357秒、phase2.318643742秒。旧完整产物精确复现，新完整投影与独立host wire逐字节相等，完整任意alias fallback保持。flat由32,746增至37,518字节、packed由97,423增至102,195字节；最大局部槽由291增至556，边参数仍16，容量未放宽。[128]

唯一有效流观察在原180+3 owner下完成25个case、410对transition／820次实际入口，外层1.482328583秒。逐次检查完整32字节输出、1,184字节状态、返回值、两侧guard与输入不变，25个最终digest均与标准SHA-256一致。原件保留完整输出／状态帧和计时；独立纯数据reader重新比较410对原始帧、50份最终输出、全部case计时合计与标准摘要，没有再次运行产品。[128]

9对实际2,146,481字节样本的CPU比值old/new中位数1.007127，范围0.670395至1.059071，仅5对新候选更快。计时包含init/update/final实际调用及少量Python/ctypes开销，排除host分配、oracle与证据保存成本。没有挑选或重跑刷配对。**语义组件通过；性能HOLD，原四轮默认保持。** 完整构建与流观察ZIP分别804,150／695,974字节、71／58成员，全部成员CRC／SHA／Git与全部公开字节均已读回一致；不新增任意alias域、完整cold或安装资格。[128]

### Runtime与现场交付

Runtime候选0668fe23408fe7aa1d9260e00337893fa2511906只改变安装场景及其数据控制两文件。实际目录SHA检查保留，并增加完整有序11／12工具闭集，拒绝重复、未知、缺失、额外、乱序或不完整行。Root完整核读scene及新helper，逆变换两个文件均逐字节恢复618f73。原9项方法、16候选／60秒预算、四个原拒绝和产物读取顺序保持。首次5项中4通过／1个负向fixture自身不一致失败，其原件保留；仅修fixture冻结时点后5项通过／零跳过，0.573796344秒，无新installed/native执行。[125]

现有hosted联调使用Python Worker及原生identity helper，冷报告接收v1；当前Hepta原生冷链输出v2和14项检查，不能仅增加schema字符串。真正原生接线应走已有bind_release_subject、sealed entry/profile/capsule、HIASET01完整collection验证以及Runtime的pinned release subject选择。三份raw-flat与普通B3／HIANAM组件记录是不同来源链，前者不能冒领后者资格。正在按实际入口衔接这些输出。[125]

Hepta候选6285ee91b93b9a3db8541ba2e6caa5d8c1fc0c19已在原binder上增加三个配套ledger参数，复用原canonical、Capture与七模块闭集，保留输入完整字节与物理身份至发布前。authority来自Runtime候选0668／618的六个真实字段，与Rust Authority::capture及无LF canonical JSON一致；当前main f9dfe4与在线controller没有因此更新。[131]

发布顺序为0400 subject、0400 ledger config、0600 Runtime config，均不覆盖已有文件，Runtime配置最后发布，绑定subject与ledger两对路径／SHA。原bind、read_runtime、artifact_roots及原13项测试方法全文保留；实际21项数据控制全通过、零跳过，owner0.366726703秒，四份实际Python输入前后不变。控制禁止subprocess，正例明确使用subject.prepare double；没有取得真实安装、native policy、journal初始化或Worker运行资格。[131]

普通MCP集成脚本仍是hosted Worker、旧v1 cold admission及默认目录路线。后续沿原MCPStdio／ToolClient／Session建立显式installed-native输入模式，消费同源完整冷报告、正常安装原件、完整subject／ledger与匹配12工具Rust build profile。新raw-flat进入toolchain不等于Worker已有编译消费者，该接口也须先实现再验收。[131]

现场manifest原请求仍对应历史启动失败／UNKNOWN；后来读到原程序路径存在，并不改变历史失败。完全相同请求尚未得到其要求的完整认证输出。Runtime只读身份已绑定profile和catalog，没有把它误判为漏绑定版本的源码bug。新目录、Worker及首次发现须作为匹配的一套实际验收。[119]

九项完整出口仍开放。源码、组件、数据控制及最终交付按真实来源分别记账；未将候选提升到main。此前详细实施与失败见不可变的[修订17](https://github.com/TrillionniumFoundation/Hepta/blob/677672d7783c6fa7a4090f00b3196b152f5f8d11/docs/audit/HEPTA_ARCHITECTURE_AUDIT_38B4_ZH.md)。

### 本次新增：合并源、实际 op5 与安装输入归属

当前组合输入为 **d241027c698f06225dbbc3f788a2546f2bdd2073**，完整树 **c2f78bac9cb02d62d2d21af184a29df1968a8c4e**。它保留15cb的Core包域修复，合入6285的三个ledger绑定文件，再按正常作者输入协议撤下旧两份生成数据并将reader绑定复位；相对15cb恰有六路径变化。性能候选全部保留在隔离证据中，默认实现未更换。合并源的正常三阶段已经单独完成：generate19.998967168秒、check19.150731409秒、8项控制54.415963662秒，外层107.097619634秒；全部rc0，无超时、异常或残组，8项零失败／错误／跳过。只有预定三输出改变，check和controls的完整来源图不变，旧e9资格没有转授。实际新reader为4d713eb7、profile为88423c34／104,647字节、history为13eb3818／13,538,321字节；完整原件和输出源码正在公有封存。[132][137]

窄分块真实观测使用原冷链节点28、78、299的完整正常编译请求与原输出；6次driver各执行32次普通编译，共192次。原180秒共享owner、3秒清理和20秒单目标上限保持；外层23.388172794秒，phase22.880816409秒，清理0.002637363秒并取得ECHILD。全部416,362,182逻辑字节按固定关系核对：所有静态字节完整相同，PID、fd、deadline和elapsed按各自实际调用及协议检查。三个候选journal共2,496个宽块，每块严格为65,504字节／8,188个相同u64，完整位于op5 stdout。[133]

| 原始输入节点 | 原入口秒数 | 窄分块秒数 | 原物理journal字节 | 窄分块物理字节 |
| --- | ---: | ---: | ---: | ---: |
| 28 | 2.532810054 | 2.371225846 | 948,270 | 830,102 |
| 78 | 2.532933012 | 2.270815299 | 948,507 | 830,379 |
| 299 | 2.479886187 | 3.077535604 | 948,233 | 830,456 |

这些是固定顺序的组件配对，不是统计提速结论。第三组编译器与子进程elapsed也上升，但这不足以确定归因。**正确性组件通过；性能HOLD，默认不采纳，不追加采样刷结果。** 后续纯数据读回完整重放既有比较器，并核对110个原件／19,198,132展开字节；它不是另一个独立算法证明。整个3,223,658字节ZIP及关键原始JSON已由Root从公开commit完整读回并重算Git身份。读取器自己的中断与JSON整数键／字符串键差异均保留，只修正精确0..3键表示，没有重跑产品。[133]

Runtime **8899afe14031749ccfcfae9b99b9e028cf5276b2** 新增显式已安装原生Worker联调准入：绑定实际native-v2完整冷报告、正常安装回执、完整安装库存、subject／ledger／authority、HIASET01包、policy编译来源及精确12工具目录。8项纯数据控制通过／零跳过；实际文件捕获与安装执行没有借此宣告通过。Root已核两份完整源码、完整9,753项树，并通过完整逆补丁恢复上一版两文件；此提交仍保持原main和69个既有函数全文，Session和命令入口在后继接线。[134]

原安装自重建rc65仍保留。旧源码拒绝合法可见父PID1的确定缺陷已修正，并存在于当前完整作者和HIA中；原失败没有记录唯一分支，不能把共享退出码解释成唯一已观测原因。更直接的未完成接点是：当前正常installed-source-rebuild虽运行安装内入口，compiler、cold report和native source仍来自原工作目录。它不能证明原工作目录不可用后仍可重建。旧独立owned-input模块不在当前产品树；下一步须将真实同源输入归属接入正常交付，再取得实际产品资格。[135]

现场手机通过三个有界只读任务确认：XT2551_3、Android16、API36、arm64-v8a、SM8750、AArch64内核。没有安装APK或执行新HIA目标；这说明当前手机的实际OS／ABI，不等于Linux x86-64自举链可在手机直接运行。公共记录省略设备序列号和SSH身份，原任务保留其真实输出。[136]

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

这条路线的优势是机器选择显式、产物可以精确复核，适合小而稳定的能力域；代价是目标编码、寄存器约束、重定位、ABI 和错误路径都要逐项维护。后端短小只会减少需要审查的实现量，不会自动减少语义义务。语言独立性、编译器原生化、生产可用性应分别验收。

## 三、“全 Core 自举”还差哪种闭环

自举不能只看仓库里有没有编译器的 Hepta 文件，也不能只看编译器是否复制出相同字节。需要明确哪份源代码、由哪个真实编译器处理、经过哪些阶段，最终哪份机器码在执行。

有意义的闭环至少包含：正常作者生成真实源；已有原生编译器编译后继；后继继续编译自己；各代产物与语义观测按合同收敛；再做一个真实语义变化，确认变化进入新机器码且能形成新的稳定结果。原 B1/B2/B3 与变异代 M1/M2/M3 的关系，就是为排除“始终返回旧产物”这类假闭环。源摘要、编译输入、实际 image、完整输出、子进程终态与清理都要来自同一链。[3]

模块能力需要分成现有的几条路径来看。最早的 HIA 模块图处理器负责名称、可见性、调用与依赖策略，宿主负责 JSON/Core 处理；后续的原生 JSON 路径已将 framing、事实编码、避免名称捕获和 Core materialization 移入 HIA。显式 `hia-workspace-compile` 则进一步串起原生 workspace 处理、完整 primitive Core admission、Core 前端和强制原生语义编译器，运行时不需要宿主解析或语义检查。这些实现已经存在，但作者、构建、文件保管、默认选择和安装仍有宿主边界，输出仍是需要链接的 ELF 对象。[26] [29]

仓库还实现了 `hia-workspace-scalar-link`：五个 HIA owner 分别处理 workspace JSON、完整 Core 检查、按类型拆分模块、标量对象生成和静态链接。其合同是 primitive v8、单基本块、纯 effect、一个无符号／Boolean 标量返回和无环直接调用；每对象仍限制 128 个定义加导入记录、8,192 操作和 1 MiB 源／输出／工作区，组合上限为 64 个 image 与 1,024 个 workspace 定义。其文档记载 `2 + 127 = 129` 定义的跨模块控制案例，不能因此说“模块化尚未实现”，也不能将这一有限域扩展为能分拆带一般控制流、资源和借用的整套编译器。本次这里核读的是实现与合同，没有新增该案例的实际运行资格。[29] [30]

还存在三条有限借用对象路径：v1 处理单个首位 mutbuf 的读取，v2 增加原字节顺序的写入，v3 支持最多三个前向基本块，保留原 read/write/trap 声明。它们使用固定历史编译器函数作切片，不等同于当前完整编译器。当前 477,114 字节 selfhost 的独立词法库存为 **127 函数、1,526 基本块、8,183 操作**；与原 128／1,536／8,192 上限分别只差 1／10／9，不能继续靠抬高上限扩展。当前还含多个资源参数、循环和 f45 自递归；旧模块的两参数 slot ABI 与当前携带深度／栈预算的 ABI 不可直接混用。这些计数是源码分析，不是新增原生执行资格。[40] [41]

早期 `f15→f37` 的 v9 word 读取闭包已经落成最小数据接线候选 **4b209a33**：四个新增文件复用完整 Core/resource admission，实际接纳全部 127 函数，再精确投影 2 函数／2 块／18 操作，保留实际定义、导入、调用位置和其余 125 函数的显式未选记录。唯一一轮 10 项源码控制实际全部通过、零跳过，约 10.754 秒；完整原件、57 个源文件和原物理映射已核读。公开消费者从完整原字节重建关系，拒绝把公开 `VerifiedProgram` 或 `admitted: true` 当作权限。旧 v8 两条 profile 对当前 v9 输入仍实际拒绝。[47] 后续独立审查发现通用 import signature 缺少 returned-loan 所引用的形式参数名；完整 body/pin 与重生检查仍在，实际 f15/f37 不含该情形。后继 fd716859 仅增加 70 字节参数名序列，并加入真实双 readbuf、返回第二个参数的控制，实际 1 项通过／零跳过，57 文件物理前后相同；不扩大成原生对象 ABI 或 whole-Core 自举资格。[52]

上述投影本身属于宿主数据接线。其后新增独立 current-budgeted-word profile，使用当前 RDI 参数槽、RSI 返回槽及 RDX 深度／栈余额 ABI：只有公共入口初始化原预算，内部调用传递剩余额度，不能重新补满。正常作者已生成 frontend、object、linker，采用独立 magic/flags 和 18 字节公共 wrapper。第一次作者因 schema 描述超过原 24 字节 packed 限制而拒绝，实际仅缩短该文本，没有提高容量。后继三作者通过；十项源码控制中九项成功、一项旧命名期望失败，只修正该期望后受影响的一项通过，另外九项没有重复运行。[55]

三个新模块已通过真实 HIA→Core→wire→机器码，原三次观察的全部 42 个流已完整核读。新的普通组件链又实际完成两次 frontend、两次 object 与一次 linker 调用，未重复已成功的模块编译。唯一跨对象 relocation 在 text 偏移 343，解析后位移为 181、目标为 784；18 字节公共 wrapper 位于 764，调用内部入口 256，原预算只在公开入口初始化。首次观察器在零组件调用前拒绝固定宿主 Python 的 ownership；只为这一个真实路径、完整摘要与实际 uid/gid/mode 建立明确的宿主工具记录后，第二次实际成功，普通项目输入的检查未变。先前错误 backend、错误 v8 断言及零调用失败均保留。其后已完成 f25、循环及完整 127 函数编译器的实际构建与一次完整输入编译；早期实测结果见历史修订 14、15；正常 builder 接线及其验证范围见本稿最新进展，原容量不变。[56] [66]

不能直接将新机器码放入旧借用 manifest：旧接口固定 v8、旧 magic/flags、13 字节 wrapper 与共同编译器身份；新模块分别由 bulk-word 和 div profile 构建。独立正常入口必须如实保留这些身份和 18 字节预算 wrapper，而不是冒用旧域资格。[40] [47] [55]

因此，下一步应在现有原生管线、标量及有限借用多对象 ABI 上扩展明确的控制流、effect、owner／loan／returned-loan 和多结果接口，保留各模块容量限制，再通过普通发行、实际安装、默认 Agent/Worker 和同源自重建验收。内部资源语义不能直接塞入当前标量公开 ABI；需要独立定义和校验跨对象约束。此外，已逐项核对完整 primitive pipeline：前端与编译器确实接受 v6–v9，旧指南、宿主合同作者和原生 metadata 三处仍写 v6–v8。三处声明已经 85011b6a 合入当前共同来源，只改三个 `8→9` 字节，完整逆回原件。生成的 support 合同没有人工修改；metadata 是原生合同输入，必须由正常 producer 从新来源重生合同。[116]当前源码存在 v9 SHA 正例及旧版本 word-op 拒绝控制，但这次只核读代码，未新增原生 v9 pipeline 执行资格。[37][29] [31]

字节固定点是很强的可复现性证据，但不是独立的正确性证明：一个始终产生同一错误程序的编译器也可能稳定。需要把固定点与真实变异、独立语义判断、失败输入及运行结果结合。对历史源码作完整可逆投影，也只是解释来源关系；不能把投影出的历史缓冲区说成当前磁盘源码，或当作当前安装者已经消费过它。

现有有限闭环是重要积累，不能据此删除 stage0、宿主、内核、ABI 和加载器等信任边界。扩展到全 Core 时，还需逐项覆盖模块、内存、借用、控制流、外部调用和目标后端；不能靠提高函数数、基本块数或操作数上限，把没有实现的语义变成“支持”。

历史基线 27cf7220 已通过正常包、source53、fresh61、normal11 和同源 construct/export；该来源的完整 cold/post/install 原门在首个冷阶段的 180 秒内部期限处失败，后续五阶段未执行。最新 1900c038 已有自身构建／导出通过及完整冷链失败，见本稿最新进展，未继承旧基线资格。[65] 旧 da664 的 `full-cold` 子阶段观测耗时约 **196.766 秒**、入口返回 1；更内层的原生 owner 触发 **180 秒内部期限**、返回 124。这里是不同层级的返回值，后续五个阶段均未执行。[4] 另一个独立安装重建链停在 **rc65**。当前组合已纳入 `getppid` 接受合法 namespace PID 1 的最窄修正，仍保留父进程死亡设置和第二次父身份检查；原始安装失败的 stdout/stderr 均为空，不能据此断言已经证明该修正就是根因并解决 rc65。这些实际失败不能被新源码单测或局部优化覆盖。额外安装入口夹具曾在新执行前被平台自动安全审查拒绝，给出的原因为“possible cybersecurity risk”。没有换机器、ref 或 workflow 重试该夹具；原正常构建链和只读审计继续进行，安装门仍开放。[17]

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

第十二项只读 `hia_slot_status` 已实现两端候选：Hepta **a0bc057e**、Runtime **3e412289**。新 schema 仅接受 catalog 身份、observation_id 和 target_slot，真实路由为 `inspect_slot→NativeSlotLedgerStore.snapshot→HIA opcode 2`。observation_id 同时绑定 Runtime 持久 owner 与 HIA journal：同 ID 恢复原观察，新 ID 才请求新观察；不能靠换 ID 重放终态未知的请求。新交付必须具备真实 job/host/key/digest 和 worker 未复用标记，缺失时保留 UNKNOWN；journal 重取只调整交付副本的 replay 标记。snapshot 不授予采用权限，原 adopt/rollback 与 CAS 保持原字节。[57]

Extended 278 项目录检查、C703 138 项检查和 Runtime 原 15 项目录测试已通过。两个新目录删除末尾工具后均逐字节恢复旧 11 工具目录；旧域按旧规则解析。Rust 标准格式化与原检查实际通过。原四模式 CI **49681523487** 的两项旧计数期望确实失败；仅将这两个期望从 11 改成 12 后，来源 **618f73e0** 的原四模式 run **49698183093** 全部成功。C703 all/no-default 各 162 通过，Default all/no-default 各 172 通过；all 原选择器跳过 2,733 项，no-default 跳过 2,676 项，不能称为零跳过全仓测试。Root 已独立读完整四份日志与步骤状态；这仍不是新目录已经在线部署。[57] [63] [67]

正常 HIA 作者先在完整 u64 上界处拒绝；最窄修复增加 `[0, 2^64−1]` 分支并保留旧数值路径。真实 Core 检查随后发现静态审查漏过的 Boolean 与整数比较，后继 **292c295e** 改为合法 Boolean 条件，正常作者与 journal 通过。两套原八项控制各七项通过、一项容量拒绝：C703 input/response 为 1,539／1,771 块，Extended response 为 1,647 块。新的作者将同一 property 分派后的拒绝分支共享，并只对精确的新 C703 response 复用有序公共 envelope。第一次共享仍剩 1,538 块的真实失败被保留；后继普通生成与 Core admission 的十份产物全部进入原界：C703 input/response/verify 为 1,365／1,331／1,100 块，Extended 为 1,306／1,448／1,326 块，函数／操作等上限未改变。作者已冻结为 **573ee13e**；其双 profile 原 normal run **49703930422** 已得到两 job 成功。后续已完成 34 个正常作者、94 个输出与最后 23 次实际调用，31 项差量进入当前来源；完整原件见修订 13。已安装 Worker 与新 Runtime 配对仍须实际验收。[62] [64] [69]

候选必须说明改了什么、语义为何应保持、预计收益来自哪里。验证失败、预算耗尽或收益不足时，保留旧产物是有效结果。已知失败与 UNKNOWN 都进入账本，缺失成本不能补零。若开发作者内部仍有明确的局部压缩或共享变换，也应登记为工具实现，不能宣传成所有优化都由 Agent 独立完成。

实际部署仍有差异：live `h` catalog 为 **61325aad…**，绑定旧 Worker **7f767953…** 与 backend profile **8014880e…**，后端资料明确 self_hosted=false。它不构成当前新目录或 1,914 项来源组合的部署资格。现场三项原请求曾返回 UNKNOWN／accepted；现已沿原 owner/job 查询实际终态，再用完全相同的原参数取回 completed。最终响应与各原 Worker stdout 全字节一致，没有另起 job 或更换请求身份。本次闭合的是这三项原请求恢复。七个配置别名在固定 SSH challenge 中健康，不直接计作七台不同物理设备或手机本地资格。[58]

## 五、NDU 宏观优化：哪里有潜力，哪里不能作数学跳跃

当前 macro guidance 是有限计划的全成本与不确定性评估。它明确没有完成递归效用评估，也没有学得宏观动态模型；建议不授予执行或采用权限，缺少要求的 native evaluator 时仍然阻塞。[7] [19]

还必须区分 canonical native 与 agent-extended/reference：文档明确把旧 advise_macro、advise_ordinary sidecar 和 provider campaign 归为研究控制器，宿主实现不是已安装原生入口；discovery 中保留的 Python advise 命令属于调用方指导，并未注册成新的 MCP 工具。原生账本支持不能被解释为整个宏控制器已原生化，发现资料要按真实安装 profile 解读。

这里有一个必须守住的比较原则。若两个决策器面对同一候选集合 \(P\)、同一目标函数 \(C\)，普通基线已经正确穷举并选择
\[
p^*=\operatorname*{arg\,min}_{p\in P} C(p),
\]
那么另一个正确排序器不可能选出该集合中严格更低的目标值。给排序器换一个名字，不产生数学上的额外收益。控制器自身的运行开销当然可以改进，但必须实际测量并进入总成本，不能混同于选到了更优的既有候选。

真正值得研究的是改变信息与搜索过程：提出原池中没有的更好候选；更准确预测后续成本；用较少实验识别无望分支；安排多阶段预算；把可复用经验摊销到足够多任务。每一种都需要同 Agent、同任务、同原预算、强普通基线和完整失败账本。

本轮保管的旧四臂、8 任务观察，按固定、贪心、强普通、NDU 的顺序，正确完成数为 **2/7/6/7**，结论仍是 HOLD。它没有建立 NDU 的经济优势；“某次 evaluator 成功”“建议被采用”与“总任务收益为正”也不是同一件事。当前源码合同对全成本、未知值和强普通比较的要求，应继续保留，不能为了产出胜率而缩减对照或忽略失败。[7]

## 六、形式化与 Rust：两者能保证什么

形式化最有价值的地方，是把结论写成有量词、有前提、有明确模型边界的命题。当前 PR1313 的原 4 个 workflow、6 个 job、268 个步骤成功，是实在的流水线证据；**268 个步骤不等于 268 个覆盖全语言的定理**。[8]

实际已审模型限定于单函数、两个 u32 参数、单基本块，以及 1–128 个常量、加法回绕、减法回绕操作。两份真实导出输入连接到证明产物和模型，错误 return 的负例在指定等式与依赖结论上拒绝，避免只证明一个与真实产物无关的恒真命题。但 parser、Python checker/exporter 实现、全 ISA、完整内存、操作系统和加载链没有因此全部证明。原 f15 证明来源的资格，也不能自动变成当前联合来源的全树资格。[8]

最新主分支 **bd5874cc** 又接入完整实际导出与映射验证。其九次原 Lean 调用为五次正例和四次预期拒绝：具名转换两输入各 28 项依赖输出，模型桥接两输入各 96 项；错误 return 的派生负例只影响指定的 2／5 项依赖，另外 26／91 项与正例相同。原固定 x+y 规格的两种真实 Core 变异继续拒绝。所有正例均没有 sorryAx 或额外公理；完整源与 781 项支撑文件前后相同，日志／ZIP 全字节对应已核读。新增通用定理覆盖接受的模型映射并连接实际导出，Python 解析／导出、机器指令和全内存域仍在证明边界外。[59]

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

## 七、性能需要分层判断

已有结果足以支持继续优化，但不足以支持“普遍快于 Rust/C++”。

并行准备的归档 `get` 内联候选将固定源码中 303 个只返回 `word_load` 的包装调用替换为直接原语调用，保留原参数顺序、数据检查与其余作者字节，完整逆变换与 AST 对应均通过。正常作者接线和旧 codec 阶段边界候选也已准备，原三项 codec 方法的 AST 不变；六项抽取源码控制通过。独立同行审查确认参数求值顺序和 word-load 语义保持，但消除调用也会改变调用预算检查和 VM tick 消耗，不能声称在任意耗尽预算下完全等价。当前 45 函数源码调用图的最长路径为 6；标准入口下的源码栈估算只是前置分析，仍须实际 HIA 准入和原生执行验证。其后已通过实际共享 renderer 与完整 portable Core 准入：旧 217,398 字节 HIA 精确复现；新 HIA 为 229,271 字节，仍为 45 函数、846 块，操作数从 3,489 增至 3,779，SSA 槽位需求从 1,419 增至 1,458；调用从 762 降至 459，word load 从 26 增至 329。两边含终结语句的总量分别为 4,335 和 4,625，保留原容量上限；67 份实际依赖前后不变，整段约 3.118 秒。该首次观察是源码生成和准入。[49] 后续使用实际原件中的 HIA seed assembly、projector 与 cold bulk-word backend，旧／新各 3 次调用全部成功；两份完整 native Core 字节分别与已有 canonical Core 精确相同。旧 flat 机器码为 138,523 字节，新为 141,840 字节，增加 2.39%；6 次构建外层共 3.348 秒。没有执行产出的归档代码，也没有运行安装入口，不能将构建时间当成运行性能。[53] 候选仍独立于当前交付来源，是否解决冷链期限须由真实工作负载决定。[38]

| 证据层 | 实际观察 | 可作出的结论 |
| --- | --- | --- |
| matched affine 微基准 | canonical 约慢 1.9–2.0 倍 | 包装、归一化和调用路径仍有成本 [11] |
| 显式 leaf 微基准 | HIA 约 1.52 ns；Rust/C++ 也约 1.52 ns，配对区间包含 1 | 该小函数在该有限运行中统计相近，没有稳定领先证据 [11] |
| 本轮 LZ 原生组件 | 47 次编译调用、10 项控制通过；两组 archive 单次约改善 4.39%、5.52% | 狭窄变换在同机配对中有收益，尚非全冷链结论 [18] |
| 本轮 get 内联真实归档 | 三组 old→new 为 2.128→2.178、2.153→2.046、2.390→2.236 秒；全部输出相等 | 单次配对有退化、有改善，尚不采用，无统计或全链提速资格 [68] |
| 同源完整冷链 | 27cf 和当前 1900c038 均在首阶段内部 180 秒超时，后五阶段未执行 | 局部 VM 改善没有解决整链期限 [65][114] |

leaf 比较保留了完整输入正确性和 ABI 约束，但计时没有包括 AI、搜索、证明、编译、传输和部署成本。[11] LZ 配对中还有一次相同 driver 变慢，提示单次运行存在环境变动，不能只摘 archive 的正值，也不能跨机器拼接 old/new 比率。[18]

端到端收益应看：一次性搜索、验证、构建、传输、安装与维护成本，加上未来执行次数乘以每次运行成本。可用 \(T_{total}=T_{search}+T_{prove}+T_{build}+T_{deploy}+N T_{run}\) 表示同一工作负载的总成本。若每次执行实际节省 \(\Delta T_{run}>0\)，额外前期成本为 \(\Delta T_{upfront}\)，至少需要 \(N>\Delta T_{upfront}/\Delta T_{run}\) 才可能回本；这只是成本恒等关系，不是已取得的实验收益。

内核快一点，在调用很少时可能回不了本；稍慢但省掉大量构建或传输，也可能更适合某个任务。应分别报告冷启动、稳态、总任务成本和尾部延迟，保留重复测量、失败及原预算。已有 source-only 压缩或组件成绩不能清除旧全链超时。

## 八、LAN 与手机：连得到、能生成、能运行是三件事

**共同支持子集中的一份 HIA 源程序，可以分别生成不同平台的产物；目前完整 HIA 产品还不能覆盖局域网内包括手机的所有设备。** 跨平台至少要同时匹配 ISA、操作系统、调用 ABI、对象格式、加载方式和实际能力。Android 官方 ABI 定义包含指令集、寄存器与栈约定、数据布局及二进制接口；“都是 ARM64”不足以互换 Linux、Android 和 Apple 平台产物。[12]

最新只读核查中，7个配置别名均通过有界认证健康检查；完整uname输出显示：ai395、desktop、pocket4、rog、x230为Linux x86-64，mac/main为Darwin arm64。7个原请求最终均取得rc0和完整stdout/stderr；x230首次启动观察超时后使用完全相同key和参数取得实际job，服务返回reused=false，该历史如实保留。连接时长包括SSH启动，不能当纯网络RTT。别名可能指向同一物理机器，Mac/main不能直接算作两台设备。pocket4此观察是Linux，不是Android；没有由此证明手机本地HIA执行或最新发行已经安装。手机远程调用服务器工具，与手机本地加载和执行生成代码应分别验收。[126]

历史 Android 观察覆盖 **11 个程序、868 个有限调用场景**，包括特定加载字节、寄存器/ABI 和清理观察。这是有用的真机证据，但不是全语言、完整应用/JNI、长期后台运行、商店分发或所有 Android 设备的资格。当前 hosted scalar object 路由也不能直接冒称手机原生执行通过。[13]

给新 Agent 的机器可读描述应当列出精确 Hepta 配对、profile、目标 ISA/OS/ABI、object-only 或 executable、宿主能力和缺失能力时的错误。缺少目标 helper、profile 不符或设备能力不足时，保留明确拒绝；避免自动选一台别的机器，再把远端成功写成目标设备成功。

## 九、下一阶段验收应当怎样推进

建议按既有九项出口顺序闭合，先让最终来源真正走完原链，再扩大语言或设备域。以下是待验收工作，不是本稿已经执行的结果。[3]

| 出口 | 必须取得的真实证据 |
| --- | --- |
| CORE01 正常准备 | 1900c038 已通过 source72，同源 fresh61／normal11 和完整原件独立读回通过；完整 ordinary 的五供应输入、匹配资产与原 1830+3 秒入口仍须验收，前置通过不等于整门关闭 |
| CORE02 冷链与后续消费 | 当前 construct/export 已通过，full-cold 仍超时；保持原 180+3、2 workers、60 阶段，完成固定点、变异关系及后续消费者。新共同来源还须自己的资格 |
| CORE03 安装后自重建 | 正常安装、验证、导出、自重建和完整发布读取；解决 rc65 的实际来源，不使用宿主回退冒充 |
| CORE04 已安装接口 | 当前 CLI、Worker、Runtime、MCP 实际调用一致，目录、schema、image 与源码配对完整 |
| CORE05 跨重启选择 | 持久选择驱动真实 Worker；旧 lease 仍绑定旧代，新请求采用新代；丢收据保留原 key/owner/sequence 和 UNKNOWN |
| CORE06 退役与回收 | 最后 lease 前不能回收；pending/UNKNOWN 占用容量；只凭持有身份回收，旧清理失败不逆转成功发布 |
| CORE07 实质自举 | 编译器、packer、recipe、authority 的正常作者和真实语义变化进入机器码，形成可观察的后继固定点 |
| CORE08 Core 覆盖 | 每个承诺的类型、操作、内存、模块与后端域都有正例和拒绝例，不以提高限额代替实现 |
| CORE09 目标平台 | 每个承诺平台完成来源到真实加载、ABI、任务输出、持久行为与清理的完整链，网络健康和对象生成分开记账 |

恢复语义尤其不能靠重试“刷绿”：原请求终态未知时保留 UNKNOWN，不换 key 自动重放；已 BOUND 也不等于完成；原 owner 的终态应在外层清理前实际观察。此前加入的只读 owner/lease 观察改善了诊断能力，但并不单独完成整个已安装 Worker 链。

安全结论同样需要单独验证。当前 security_sandboxed 仍为 false；进程隔离、资源上限、摘要和完整清理是具体机制，不能相加后直接称为对恶意程序的完整安全沙箱。系统应保持当前拒绝路径；本阶段优先完成同源实际链，再按明确威胁模型扩展覆盖，而不是先扩大能力宣告。

当前从 1900c038 原冷链失败原件定位实际热点，再修真正影响该链的实现。并行将普通 Core builder、三份新 HIA 的精确 authority、NDU/plan 关系和两个 Runtime 实际生成输出合成共同来源；该来源需要自己的正常生成、源码／形式化门及完整原生链。安装自重建 rc65、默认 Worker/MCP 与平台出口仍开放。

---


## 依据与审计边界

实际结果只对应固定来源、原工具、机器、模型和预算。摘要匹配不等于程序正确，阶段数不等于证明范围，源码测试不等于实际安装。本稿未宣称全部阻断已关闭、全语言绝对安全、普遍超过 Rust/C++ 或当前回合连续运行了40小时。

[2]: https://github.com/TrillionniumFoundation/Hepta/blob/cf0d361cd56e951b539e84e526e4256bb25cac78/hepta/hia_routes.py
[3]: https://github.com/TrillionniumFoundation/Hepta/blob/94967acbec8e928eed4c39b09c8f0a4ae4b8dc06/docs/audit/plans/CORE_CLOSURE_PLAN_C703_38B4.json
[4]: https://github.com/TrillionniumFoundation/Hepta/blob/f2dc5ec7effe7ecbe2582095663c71f15a61e083/docs/audit/evidence/native-da664-full-cold-post-actions-38b4/journal-progress-v1/original/qualification.json
[5]: https://modelcontextprotocol.io/specification/2025-11-25/server/tools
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
[23]: https://github.com/TrillionniumFoundation/Hepta/blob/cf0d361cd56e951b539e84e526e4256bb25cac78/docs/HIA_AGENT_MACHINE_PLANS.md
[26]: https://github.com/TrillionniumFoundation/Hepta/blob/c5ba1b963bc6c0b993c4b0ed79591526fa154d94/docs/HIA_SELFHOST_CORE_SUPPORT.json
[29]: https://github.com/TrillionniumFoundation/Hepta/blob/c5ba1b963bc6c0b993c4b0ed79591526fa154d94/docs/HIA_CORE_WORKSPACE_PIPELINE.md
[30]: https://github.com/TrillionniumFoundation/Hepta/blob/c5ba1b963bc6c0b993c4b0ed79591526fa154d94/docs/HIA_TYPED_SCALAR_MODULES_V1.md
[31]: https://github.com/TrillionniumFoundation/Hepta/blob/c5ba1b963bc6c0b993c4b0ed79591526fa154d94/tools/build_hia_core_workspace_pipeline.py
[37]: https://github.com/TrillionniumFoundation/Hepta/blob/5ef51630f3f98dd47a089aa577f8b64ac66a8b2b/docs/audit/evidence/selected-core-named-ssa-38b4/current-package-source-v1/core-workspace-version-contract-001/REVIEW.md
[38]: evidence/archive-get-candidate-38b4/v1/README.md
[39]: https://github.com/TrillionniumFoundation/Hepta/blob/1c4823c96d1223ced35020124fc4467e92bdf9c5/tools/generate_hia_cold_master_common.py
[40]: https://github.com/TrillionniumFoundation/Hepta/blob/17e6240e010477e10588d5282b31332a7c03b0a0/docs/audit/evidence/selected-core-named-ssa-38b4/current-package-source-v1/scalar-multiobject-compiler-gap-001/REVIEW.md
[41]: https://github.com/TrillionniumFoundation/Hepta/blob/1c4823c96d1223ced35020124fc4467e92bdf9c5/docs/HIA_BORROWED_CFG_MODULES_V3.md
[42]: https://github.com/TrillionniumFoundation/Hepta/blob/1c4823c96d1223ced35020124fc4467e92bdf9c5/docs/HIA_SAFE_CORE_MACHINE_VALIDATION.md
[43]: https://github.com/TrillionniumFoundation/Hepta/blob/1c4823c96d1223ced35020124fc4467e92bdf9c5/docs/HIA_AGENT_PROOF_RESULTS.md
[44]: https://github.com/TrillionniumFoundation/Hepta/blob/1c4823c96d1223ced35020124fc4467e92bdf9c5/hepta/hia_scalar_call_validation.py
[47]: https://github.com/TrillionniumFoundation/Hepta/blob/026c7965789575bd51d2daa52a24917ead583c40/docs/audit/evidence/selected-core-named-ssa-38b4/current-package-source-v1/current-admitted-projection-001/SUMMARY.json
[49]: evidence/archive-get-candidate-38b4/v1/render-admission/RESULT.json
[52]: https://github.com/TrillionniumFoundation/Hepta/blob/63397b02577b133b8264a1e2361f8c64e6df1f7e/docs/audit/evidence/selected-core-named-ssa-38b4/current-package-source-v1/current-admitted-projection-002/ORIGINAL_READBACK.json
[53]: evidence/archive-get-candidate-38b4/v1/native-emission/README.md
[55]: https://github.com/TrillionniumFoundation/Hepta/blob/78b0b6035bfccd2d3eaf356631a55eb233c86a3a/docs/audit/evidence/selected-core-named-ssa-38b4/current-package-source-v1/current-budgeted-object-003/SUMMARY.json
[56]: https://github.com/TrillionniumFoundation/Hepta/blob/9f7513a491766b1eff8784d01afc097e1f4a07e2/docs/audit/evidence/current-budgeted-native-emission-38b4/readback/README.md
[57]: https://github.com/TrillionniumFoundation/Hepta/tree/6dea33ca316ead54d798c7f5e439bb59724ee1df/docs/audit/evidence/slot-status-catalog-successor-38b4/v1
[58]: https://github.com/TrillionniumFoundation/Hepta/blob/768fa462622ff255c081c6b78eaade478b3fe3e6/docs/audit/evidence/live-runtime-readback-38b4/v1/README.md
[59]: evidence/latest-main-selected-proof-38b4/v1/README.md
[62]: evidence/slot-status-u64-38b4/v1/ROOT_SOURCE_PEER.json
[63]: https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49681523487
[64]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/49673185326
[65]: https://github.com/TrillionniumFoundation/Hepta/blob/f650e066e3dbb775e01d3b81c0577cf0b0b505eb/docs/audit/evidence/native-archive-lz-branches-38b4/coherent-source-full-cold-original-v1/root-peer/ROOT_REVIEW.json
[66]: https://github.com/TrillionniumFoundation/Hepta/blob/03e536c0a516e2202bfa357792c91f7df02d638f/docs/audit/evidence/selected-core-named-ssa-38b4/current-package-source-v1/current-budgeted-build-002/ORIGINALS_SUMMARY.md
[67]: https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49698183093
[68]: evidence/archive-get-component-38b4/v1/README.md
[69]: https://github.com/TrillionniumFoundation/Hepta/commit/573ee13e6b0a2034bbca493950f392168d099e7a
[110]: https://github.com/TrillionniumFoundation/Hepta/blob/7e9b27d170fb0c8e653e0c9fa73d4b0b5994bdc5/hepta/hia_verified_simd_check.py
[112]: evidence/current-progress-38b4/v19/COMPLETE_REPOSITORY_INVENTORY.json
[113]: https://github.com/TrillionniumFoundation/Hepta/tree/36b5569a6e2cd7245ed06a5b3cdc7793dbbb8c20/docs/audit/evidence/native-archive-lz-branches-38b4/final-current-construct-original-v1
[114]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/49752910836
[115]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/49751622283
[116]: evidence/current-progress-38b4/v16/WORKSPACE_VERSION_DECLARATION_REVIEW.json
[117]: https://github.com/TrillionniumFoundation/Hepta/commit/d03881fc5279169b9c0a4ceb53241d75d258f1fc
[118]: https://github.com/TrillionniumFoundation/Hepta/tree/acef1dcd4537a3cbd9f1dd115170b3d0a64ffe2a/docs/audit/evidence/selected-core-named-ssa-38b4/current-package-source-v1/current-core-normal-consumer-002/data-attempt001-originals
[119]: evidence/current-progress-38b4/v16/LIVE_MCP_DISCOVERY_OBSERVATION.json
[120]: evidence/current-progress-38b4/v16/ACTUAL_RUNTIME_OUTPUT_INTEGRATION.json

[121]: evidence/current-progress-38b4/v17/COMMON_CORE_RUNTIME_SOURCE.json
[122]: https://github.com/TrillionniumFoundation/Hepta/tree/3610b46a4151eb9861bbeaca20342ca66c806360/docs/audit/evidence/selected-core-named-ssa-38b4/current-package-source-v1/current-core-native-profile-001/catalog-author-001
[123]: https://github.com/TrillionniumFoundation/Hepta/tree/c4261782c7bd3331aedc2af3bb17bde91c280591/docs/audit/evidence/native-archive-lz-branches-38b4
[124]: evidence/current-progress-38b4/v17/sha-eight-source/SHA_EIGHT_SOURCE_ORIGINALS.zip
[125]: https://github.com/TrillionniumFoundation/Hepta/tree/d0bceead31d6e11cb984e7e4c76c6a68d83ee326/docs/audit/evidence/runtime-typed-catalog-12-source-38b4/v1
[126]: evidence/current-progress-38b4/v17/LAN_PLATFORM_ORIGINAL_OBSERVATIONS.json

[127]: https://github.com/TrillionniumFoundation/Hepta/tree/da8d43559830ba0ae9f383c0957c2d1dc7b046b4/docs/audit/evidence/native-archive-lz-branches-38b4/wide-journal-positive-pair-v1/originals
[128]: https://github.com/TrillionniumFoundation/Hepta/tree/7eb5865b9f82ac1c1df9ab73843f5a2b37899839/docs/audit/evidence/current-progress-38b4/v18/sha-eight
[129]: https://github.com/TrillionniumFoundation/Hepta/commit/35a4c65b8c289c7aa2c401bc9ea324f8aabc035e
[130]: evidence/current-progress-38b4/v18/CURRENT_PACKAGE_NORMAL_RESULT.json
[131]: https://github.com/TrillionniumFoundation/Hepta/tree/4deabfe9d827404c5f5c6a65513d139fa1ab9cbe/docs/audit/evidence/native-worker-release-ledger-binding-38b4/v1

[132]: https://github.com/TrillionniumFoundation/Hepta/blob/0878c95a88b0390a905b24ab8a112265fe9ed143/docs/audit/evidence/current-progress-38b4/v19/COMBINED_NORMAL_INPUT.json
[133]: https://github.com/TrillionniumFoundation/Hepta/tree/d21f28de6d7e3be0d4d5d1efd1419619748c90e1/docs/audit/evidence/native-archive-lz-branches-38b4/uniform-stdout-ordinary-op5-v1/originals
[134]: https://github.com/TrillionniumFoundation/hepta-runtime/tree/d5cd9a5fe2fb1251fee4c6e49152887312d1fdcb/docs/audit/evidence/installed-native-scene-admission-38b4/v1
[135]: https://github.com/TrillionniumFoundation/Hepta/blob/bedd8006fccf1c39649c04b0e2c2399a6f7c7417/docs/audit/evidence/gate03-current-source-readonly-38b4/v1/README.md
[136]: evidence/current-progress-38b4/v19/PHONE_PLATFORM_READONLY.json

[137]: evidence/current-progress-38b4/v19/COMBINED_PACKAGE_NORMAL_RESULT.json
