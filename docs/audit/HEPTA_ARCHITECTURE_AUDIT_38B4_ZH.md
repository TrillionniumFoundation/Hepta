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


本稿核对完整受跟踪目录和真实来源关系，对关键实现作完整文件审查及定向实际验证。本次冻结的实际产品候选 **Hepta 4a53fcfe** 为 **11,433 文件／726,710,458 字节**，**Runtime fe1e1d50** 为 **9,753 文件／407,277,585 字节**，完整 Git Merkle 均已独立重算。同期观察的 Hepta main 已进到 **0ca4420d**，为 **3,441 文件／93,714,057 字节**；Runtime main 仍为 **f9dfe4f4**。库存包括测试、文档和原件，不代表语言覆盖率。全目录审计也不等于每行均经形式化证明。[112] [146]

## 最新实施与原始结果（修订 22）

**4a53 的正常准备已实际通过 11 个调用，完整原件已独立回读；原生 CLI 的加载依赖捕获缺口已修复，1,918 项源码后继的正常目录生成及八项数据控制通过。固定字段候选的四次真实编译均成功，并逐字恢复原／新各自机器码；独立 128 函数模块的七阶段／五次原生调用也已通过，完整重定位后的机器码关系已独立核对。1,918 来源的正常发行包三步和八项全源测试已成功并完成独立原件复核；新 128 函数原生编译器也已实际编译原／新两套完整自身源码。十四条局部数学与部分内存读取命题通过 Lean。正常模块生产链、最终共同来源的冷资格、安装及平台仍须实际完成，九项整体出口均保持开放。**

| 工作项 | 已取得的实际结果 | 尚缺的真实验收 |
| --- | --- | --- |
| 共同 Core package 与 ledger 绑定 | d241027c 的 generate 19.998967168 秒、check 19.150731409 秒、8 项控制 54.415963662 秒；三输出合成 4a53fcfe | 新来源自己的准备、完整冷链与安装 |
| 原 source/fresh/normal | 1900c038 的 72 项、61 次调用及 11 项原流程通过，完整原件已公开 | 这些结果不转授新来源 |
| 原 construct/export | 构建 103.290 秒、导出 29.696 秒；50 安装资产、1,914 来源，完整原件已读回 | cold/install |
| 原六阶段 cold/post | 首阶段内部 180.001738846 秒，rc124；清理 ECHILD、0 owned | 原完整链失败，后五阶段未运行 |
| Runtime 安装原生场景 | 21c1573 的 Session 10 项纯数据控制通过；fe1e1d5 原 owner 绑定新增 2 项通过 | 实际 installed CLI/Worker/Runtime/MCP |
| 安装后输入归属 | d9621e84 已接显式包内输入正常阶段，新增五项数据控制通过 | 保留原链回执后，用包内输入完成实际安装／重建 |
| 原冷链工作量 | 60 阶段共 25,091 次目标调用；已开始 9,947 次，未开始 15,144 次 | 全链期限内完成 |
| 三函数工作区候选 | 8 次正常原生构建、6 次有限 driver 调用均 rc0；三个完整 journal 与回执逐字节相同 | 三组对照一组变慢，性能 HOLD；预算和全链尚未验收 |
| 四项已有性能候选 | 泛型大分块、窄 stdout 分块、SHA 八轮和三函数工作区均有完整原件 | 结果混合，全部性能 HOLD |
| 当前 Core 原生 CLI | HIA packer 八项控制、01f87 加载依赖两项控制、bbe46 的 1,918 目录生成／校验／八项数据控制通过 | 最终共同来源正常准备、同源冷资格与真实五次组件调用 |
| 编译器固定字段 | 四次原生对照、128 模块七阶段／五调用、链接产物两次完整源码编译均成功；十四条局部 Lean 命题通过 | 显式 1,919 来源正常生产接线及完整冷资格 |
| LAN 与手机 | 7 个配置别名 uname 和 Android16／API36／arm64 身份已核实 | 每个目标的实际加载、执行和持久应用 |

### 实际产品源码与完整三输出

组合输入 **d241027c698f06225dbbc3f788a2546f2bdd2073** 合并 Core package 域与 Worker release ledger 绑定。正常作者、check 和 8 项控制全部 rc0、无超时或残组，8 项零失败／错误／跳过，外层 107.097619634 秒。只有原定三输出改变；后两阶段完整来源图不变。实际输出形成 **4a53fcfef34719ba55cb6491a5e1b84117e1d40f**，树 **3e75f39c640164cfe4ae28f704fa4421aca18662**；Root 逆回这三个输出，精确恢复 d241 的树。[137] [138]

reader 为 19,959 字节／4d713eb7，profile 为 104,647 字节／88423c34，history 为 13,538,321 字节／13eb3818。history 直接二进制读取两次 Transport closed，失败保留；Root 随后完整读回既有 18 个公开 canonical-base64 分片，逐片核对、解码并重新算得 13eb3818。此处验证了全部字节，非仅核 manifest。20 份原件及发布回执固定于 **12eaeb7c**，实际源码分支为 `audit/hia-current-core-package-binder-source-38b4-v1`。证据分支不冒充产品分支；未通过完整链的候选尚未提升到 main。[138] [146]

正常准备次序已核清：真实 native authority 捕获输入并生成 support，随后生成 after-source-pins，再固定 package 输入并由正常作者生成三输出。先前 preseed 的 16 份 HIA 与 driver/owner 等共 21 个输入、2,328,752 字节，和 4a53 逐份相同；新机器的物理捕获及正式 prepare 仍须真实进行，不能重写旧回执。

当前正常 prepare 的观察器已完成独立源码核对：44,707 字节 observer、2,963 字节 workflow 和实际 16,769 字节入口全文已读。15 个共享函数、原 1,347 字节的 600+3+3 owner、5,276 字节 finally 全文不变；模块仍为 120 秒、native producer 30 秒。原 61 次的完整 343 件产物重新恢复后，须核对全部内容、CRC、模式和摘要并取得新物理记录；原回执不改，旧 source72 资格不转授当前版本。runner a49805f0 的唯一 run49794570173 / attempt1 已实际成功。11 个调用全部 rc0，内层 107.270275952 秒、外层 114.398530654 秒；369 个输入的完整字节与物理记录前后一致。Root 全读 29,634,351 字节原 ZIP 的 108 个成员、35,405,457 展开字节，逐件核对 request／owner／stdout／stderr、原预算及 ECHILD。实际 support、JSON 来源图与 HIASXM01 都对应 1,917 个来源，351,715,243 字节；support 本身按原规则从自己的 files 表中排除。[148] [155]

16 个真实生成输出形成 **f36db62a8e67ca8dcd4010346af0ecf8a08783d6**，完整树 **f5212c4d84bb02460389f7dc5a150d892e716ed1**，11,433 文件／726,721,039 字节。Root 独立重算该树，与实际 after-tree 相同。原 61 次 preseed 的 343 个成员仍是被完整保留的旧原件，本轮没有再执行 fresh61。[155]

### Runtime Session 和独立原 owner 验证

**21c1573ab20e0185d174f7d5c53ea84a89bc3914** 已接已有 MCPStdio、ToolClient、Session 与精确有序的 12 项 C703 工具。请求意图在启动前持久化；恢复沿同一 campaign、sequence、key 和原 job；UNKNOWN 不触发新请求。场景包含旧 lease、新代采用、rollback、两代 lease 释放及已释放 lease 拒绝。controller 重启只重开传输，同一 observation_id 恢复原观察，同时核 job 库存不新增。场景退出码经 main 和 SystemExit 传播。[139]

Root 完整核读原 capture 的 cursor、EOF、独占流文件、finally 保管和实际 Service HIASCE01／HIASCP01 身份；Service 与 Worker HIAWEC01 的角色清单不同。10 项控制全部通过、零跳过，0.515873018 秒，MCP 路由明确使用 mock，未运行真实安装原生场景。[139]

后继 **fe1e1d507d6c9ab69418a9d743859be6a848233c** 重建 Rust 的全部 10 个 RequestBinding 字段，比对完整 JobRecord、FrozenOwner、subject canonical LF、ledger 字节及六项 authority。捕获只读取原私有记录，保留前后完整内容与物理身份；没有增加 lock、初始化或 recovery。Root 对照真实 jobs、provider、release owner、worker release、ledger 五份 Rust，核清 null/default、序列化及 snapshot 的 report_artifact=None。新增两项内存记录控制通过、零跳过，0.616432921 秒；未重复前 10 项，也没有把内存记录控制称为实际文件或 Worker 验收。[140]

两提交的完整文件及逆补丁均已核对。产品源码分支为 `audit/runtime-installed-native-session-source-38b4-v2`。新增 Hepta 原生 CLI 候选 **f7c97ad3df73a9b84b801834387450c6618d04ba** 共 11,440 文件／726,895,541 字节；Root 独立重算树 **90568daa6f044cac010e88b6ebfb123c193b3e42**，9 处变化全文读回，两处登记的新增行逆去后精确恢复 4a53。[149] [150]

HIA packer 用原结构化 x86 编码器的 12 个函数和 5 个真实 rel32 调用点串接 frontend、object、frontend、object、linker。当前完整 127 函数拆成两个模块，54 项导入与真实签名保持，输出保留全部请求、前端包、对象、link frame 和 HIACPA01。新 packer 正常渲染并装配为 90,916 字节 HIA、15 函数／190 块／1,508 操作，0.967571154 秒，65 份 Python 输入前后相同。实际由原生组件生成机器码的调用尚待验证。[149] [150]

8 项 source/data 控制全部通过、零跳过，外层 5.345636061 秒，原 180+3 owner 完成且 ECHILD；77 份输入前后完整字节与物理记录相同。HIA VM 在该检查中只解释 packer 产生字节，没有执行 x86、Worker 或安装环境。三次缺失导入、两次测试 oracle 绑定错误的原结果保留。最终候选相对该 77 份实测输入仅有未执行 CLI 路径的一行差异：release_compiler_calls 改用完整 report_bytes，符合原 callee；不能借用 8 项结果作为这行的原生验收。[150]

Root 发现结果解析模块在最后源码捕获之后才惰性加载，且作者渲染也可能在模块枚举之后增加依赖。**01f87d03e3b886f72d74ed450b80f5e1440046e2** 已修复：先完成作者渲染和解析依赖加载，再捕获完整源码，结束时重新核对全部模块及固定文件。原 15 个函数和旧八项控制不变；新增两项数据控制实际通过，3.847136601 秒，79 份输入前后完整记录相同，清理 1,209,659 ns／ECHILD。Root 完整公开回读并逆回两文件差量，未把这两项数据控制当作原生调用。[156]

**69466d89** 新增显式 1,918／1,917 来源后继，只在原目录加入实际 packer；原 1,917／1,916 profile 保持独立。正常目录作者、check 和八项数据控制实际通过，输出形成 **bbe46b2683e908885bd22c5f1cadd63d6879242e**。Root 完整回读 108 个物化输入的前后记录，只有两个目录各新增 65 字节，逆去精确恢复旧目录；其余 106 文件不变。三个阶段分别 0.670984128、0.452308087、1.168951054 秒；八项零失败／错误／跳过，全部 owner 原限额、清理与 ECHILD 已核对。这是源目录准备和数据控制，没有执行新 normal11、NDU 205 次或完整冷链。[157]

CLI 仍要求完整同源冷报告、三代实际编译器、construction、七阶段 journal／receipt 及三份真实 raw-flat publication；正常组件生产记录也须来自其自身实际生产链。Worker／HIASET01 消费者和最终已安装实际调用继续开放。新的共同输入 **b8540852a833cd58e93c5fd4db3c728eccc49931** 合并真实 16 输出与 CLI 后继，完整树 b66e053d、11,445 文件／726,962,949 字节。包域后继 **fe62f0480cb718afe8a41a6400768f5be3fb4a87** 保留旧默认及 1,917 profile，新增显式 1,918 检查；reader 的两处变化及两份登记均可完整逆回。它移除两份失效的旧 package 派生数据，待同源正常作者重新生成三输出，未删除产品能力。Root 独立重算完整树 4525c16b、11,446 文件／713,341,935 字节。[157] [162]

该 package 域的五项数据控制已实际通过，零跳过；Root 重新读取全部 225 个来源文件、5,801,016 字节及物理记录，精确匹配 fe62 的公开 Git 树，前后图及三份固定输入完全一致。进程 0.918130378 秒、外层 1.252373247 秒，原 180 秒和 3+3 清理保留，根进程已回收且无残组；没有宣称 ECHILD。首次恢复目录缺少导入文件导致的 loader 失败完整保留，产品源码未为此改动。正常 11 调用的唯一 run49810302076 / job153465277146 已实际返回 FAIL。原件显示内部十一条命令 rc0，后置物理检查拒绝了三项内容及模式不变、仅 mtime/ctime 改变的幂等重写；Root 已独立全读 107 成员、34,335,000 展开字节，逐项核对十一组 owner/request/streams 和两对完整 11,446 文件源码／物理图，并重建前后 Git 树。三项写入均有固定正常作者来源，只有 mtime/ctime 不同。14 个实际内容变化形成 **5851ea5204d12190c0ca5df701148313b8c89951**，tree **d49631cbd321252e44278184564a51c81e5e48e6**，11,446 文件／713,342,496 字节；没有创建或补造 prepared.index。原 FAIL 保留，十一条产品命令没有重跑。[162] [163] [164]

在这份 5851 实际源树上，正常发行包 generate／check／八项全源 controls 已分别返回 rc0：25.419894617、15.507688484、53.684643093 秒，外层 107.869484955 秒，八项零失败／错误／跳过。Root 已独立全读 20 份原件、四份完整源码图、当前 11,448 个文件的全文及物理记录，并将 379 个历史端点／43,024,824 字节逐项对上真实 d869 Git 对象。原压缩 history 为 13,538,800 字节／033e8e02，解压 59,549,950 字节，小于原 64 MiB 上限。只有原定三输出变化，最终实际树为 **8dad5fcd2ca818a61c3791c72d680bbb1aabe93e**，11,448 文件／726,986,034 字节。原 observer 的正常准备 FAIL 独立保留，不授予冷链或安装资格。[165] [168]

### 安装后包内输入归属：源码和五项数据控制

**d9621e84531b96b34b69177cfc0cc64d955e36dc** 已增加显式 `owned-native-inputs-v1` 阶段：保留原完整安装链回执后，正常导出包内输入、安装／验证、使用归属本包的 source、compiler、cold 和 depot 路径进行重建，结束时复读来源与包内目录。原默认入口、旧 owner 及失败处理保持；Root 完整逆回既有四文件的差量。[158]

五项纯数据控制实际通过，0 失败／错误／跳过；测试 0.058 秒、进程 0.314998142 秒、外层 0.531571307 秒。11 份来源共 822,656 字节及固定观察器／解释器前后记录相同，Root 全读原结果及嵌套回执。控制使用显式命令替身与静态字节，实际安装／重建调用为零；`origin_unavailability_observed` 和 `isolated_independence_qualified` 保持 false，宿主 Python 依赖与真正安装独立性仍需验收。[158]

### 原冷链的工作量和尾部归因

60 阶段完整计划有 **479,890 节点、25,091 次 op5 目标调用**。原观察已开始 24 阶段、189,938 节点／9,947 次调用；其余 36 阶段有 289,952 节点／15,144 次调用。22 阶段已有归档；另两阶段虽写完各 22,544 条 signed journal 记录，阶段资格仍失败。Root 按全部原计划重新求和，没有运行新冷链。[141]

两 signed 阶段分别有 390／391 条未截断计时与 786／785 条截断值。结合原清理终点，只能得到尾部窗口上界 **11.558387430／11.623868355 秒**，不能把它写成 SHA 或 fsync 自身耗时。全部 389／390 段未截断相邻区间重新计算后，目标调用内部计时之外分别还有 **7.083512152／7.073099337 秒**，发生在最后复读之前。因此，仅凭完整 journal 记录不能断言“只优化最后一次 SHA 就能闭合”。[141]

25,091／9,947 约为 2.53；按既有平均成本外推只是一种条件场景，不是剩余时间实测、下界或承诺。实现改进还须覆盖 driver 常规工作、子进程与流处理、journal、归档和阶段调度。copying 原本已使用 sendfile；共享相同计划也不能省掉 B3/M3 的独立实际执行与回执。

原纯数据 reader 曾误断言所有目标 exit0，实际每个 signed 阶段是 1,076 次 exit0 与 100 次 SIGILL。原 reader、失败、修正均保留；修正后逐项对应既有 trace，没有重跑这些故障目标。[141]

### 三函数工作区：普通编译与有限原生对照已完成

候选默认 `frame_workspace=False`，仅改 frame、copying、view 的已知工作区 word_store。短缓冲、越界 index 与 zero-count 分支仍走原逻辑；73 函数中另外 70 函数全文相同，完整逆变换恢复旧作者及 policy。边界分别为 frame 3,144、copying 888、view index<128／最大范围 333,072；系统调用顺序、参数、其余状态与错误路径保持。消除函数调用会影响预算和 VM tick，任意耗尽预算等价性没有宣称。[142]

9,204 对纯数据模型逐项比较全部 word 写入顺序、完整缓冲、返回及第一个边界错误，其中 5,525 对为边界错误，2.461604406 秒。正常作者／HIA／portable Core 往返随后实际通过，8.827567531 秒；82 份显式输入、79 份实际模块前后字节与物理记录一致，0 native／VM／外部汇编器调用。默认 False 精确重现原 376,461 字节 HIA；候选 380,272 字节、canonical Core 941,416 字节。[142] [147]

| Core 指标 | 原实现 | 候选 |
| --- | ---: | ---: |
| 函数 | 73 | 73 |
| 基本块 | 1,286 | 1,293 |
| 操作 | 6,280 | 6,360 |
| 操作加终结项 | 7,566 | 7,653 |
| 最高数字 SSA | 1,423 | 1,423 |
| 最大边参数 | 12 | 12 |

Root 全文读回 observer、RESULT，重算行合计及来源前后相等。小函数 SSA 确实上升：frame 50→91、copying 43→76、view 16→61；全局容量通过不能代替实际栈预算验证。源码原件固定于 **cf6a85e2**。v1 曾将 release_owner 标成 master_common，错名原件保留，另增加完整来源纠正，没有改产品或模型字节。[142] [147]

随后 **8 次正常原生构建均 rc0**，外层 6.336287463 秒，30 份输入前后完整记录相同。原 flat 237,359 字节、候选 239,892 字节，增长 2,533 字节；这不等于性能收益。有限对照再运行 6 次 driver：三组原／候选，每次完整 258 条逻辑记录；没有执行 op5 目标、故障目标或 installed entry。全部 rc0，外层 10.737830527 秒，清理 0.000770540 秒、ECHILD。24 件物理输入由 14 份程序／数据和 10 份观察／支持源码组成，全部前后相同。[151] [152]

Root 完整读回 phase／outer／独立数据 reader，并核读本地原 ZIP 的全部 93 成员、8,382,882 字节、CRC、模式与摘要；三对物理 journal 和 64 字节回执全文相同。独立 reader 已校验全部逻辑记录；Root 此次没有重跑该逻辑 decoder 或任何产品。[152]

| 单次顺序对照 | 原实现（秒） | 候选（秒） |
| --- | ---: | ---: |
| policy | 0.165789431 | 0.064321296 |
| HIA source | 0.465132161 | 0.317660457 |
| result data | 0.671638311 | 1.126757844 |

第三组约慢 67.8%。三组各一次不能支持统计提速或全链收益，候选继续 **HOLD、默认 False**；不重复筛选出更好看的样本。[152]

### 编译器固定字段：源码域和普通 Core 容量

原 779 段未截断相邻区间中，compiler 内部约占 46.5%，调用外部约占 45.4%／45.6%。这是该区间的成本归因，不能当作全链剖析或提速预测。下一候选直接处理编译器的固定字段读取，同时保留完整原 HIAOBR02 输入／输出／workspace 快照。[153]

冻结的完整作者源程序有 187 个 state_get32 调用，其中 179 个固定头部读取、8 个动态 names 表读取，只改前者。Root 独立核对 107 个相关函数、1,337 条 w 传递边、入口至少 1 MiB 的 guard 与最大 256 字节读取范围；所有 w 都是原缓冲，没有重绑定。新增 helper 采用 word_load 后掩掉高 32 位，不假定高四字节为零；逆去改名并移除新增 helper 后，全部 127 个原函数 AST 逐一相等。[154]

唯一普通作者／portable Core 观察实际通过，17.062737317 秒，85 份输入前后完整内容与物理记录相同，0 native／VM／外部进程。默认 False 精确复现原 477,114 字节 HIA；候选 477,549 字节，Core 1,190,239 字节。Root 全读 9 个产品，自行逆转 179 个 Core 调用并去掉 f127 后，完整 canonical bytes 精确恢复原 aa9e47ca。[154]

| 固定源码指标 | 原实现 | 候选 | 原上限 |
| --- | ---: | ---: | ---: |
| 函数 | 127 | 128 | 128 |
| 基本块 | 1,526 | 1,527 | 1,536 |
| 普通操作 | 8,183 | 8,187 | 8,192 |

含 terminators 时为 9,709→9,714，原上限计的是普通操作；最大数字 SSA 1,382、边参数 14。容量检查之后，已完成以下实际原生观察及独立 128 源契约，仍保留原 127 默认选择。[154] [159] [160]

**四次真实编译均 rc0。** 旧编译器编译原源、旧编译器编译新源、新编译器编译原源、新编译器编译新源，分别得到原 650,214 字节／0dcf581f 与新 650,370 字节／684cc0ed 两个完全相同的对应输出。两组相同源的整个 HIAOBR02 响应逐字一致，只排除原协议中 8 字节 elapsed 字段；输入、全部输出缓冲、完整 1 MiB workspace 均参加比较。Root 全读 5,147,397 字节原 ZIP 的 64 成员、26,427,014 展开字节，核对全部 25 个外部输入和实际请求／owner；外层 3.815880792 秒，原 20 秒调用限额、180+3 owner 与 ECHILD 均保留。[159]

| 相同源的单次顺序对照 | 原编译器（秒） | 新编译器（秒） |
| --- | ---: | ---: |
| 原 compiler source | 0.837047008 | 0.623677194 |
| 新 compiler source | 0.741312857 | 0.502467888 |

这两组各一次，支持的是具体输入的完整输出关系；不能推出统计提速、全部输入等价或冷链已过。候选仍默认关闭，耗尽预算的行为关系单独保留为未证明义务。[159]

独立 **128 函数 Core 源契约** 对候选与 predecessor 两份 HIA 均完整准入，179 调用逆转并删去完整 f127 后必须逐字恢复旧 canonical Core。六个原类型／资源检查函数全文不变，分区算法只将总数 127 改为 128。实际前端 64 定义＋53 imports、925 块／4,620 操作，helpers 64 定义、602 块／3,567 操作；仍只有前端到 helpers 的导入。8 项源数据控制通过，15.872498733 秒；Root 全读 159 成员、23,601,164 字节原件，对 95 个固定输入、9 个实际产品和四个完整 BP 请求独立核对，另将 81 份既存输入绑定到各自原 Git 来源。随后七个实际阶段／五次原生组件调用全部成功，外层 14.251263511 秒；两个 frontend、两个 object 和 linker 均使用原 30 秒预算，prepare／inspect 使用原 60 秒，3+3 清理后 ECHILD。两个模块形成 **720,896 字节 ELF／1b3af582ff3ebbfb83db968aae596f0cf7d540e1**。Root 全读 443 成员、58,954,519 展开字节，核对 155 个源码与 119 个已归档固定输入，逐项重算全部 **1,116 处实际 rel32**，两对象全文仅施加实际重定位后与最终 ELF 对应区域逐字相等。[160] [166]

f127 的完整 227 字节对象正文与最终 ELF 对应正文相同，函数内部没有重定位，存在 99 个实际跨模块调用点。该七阶段观察本身只生成机器码。后继已实际用这份 720,896 字节编译器完成两次完整自身源码编译：477,114 字节原源得到 650,214 字节／0dcf581f；477,549 字节候选源得到 650,370 字节／684cc0ed。两次各 3 阶段／1 原生调用，外层分别 11.078382962、11.104972918 秒，原 60／30／60 与 3+3 清理不变，均 ECHILD。Root 全读 346 成员、39,387,276 展开字节，两份完整输出缓冲（含 A5 尾）、各 1 MiB workspace、输入与 16 字节结果槽均匹配绑定原件。新编译结果在这两次观察中未再执行，也未登记正常 COMPONENT_PRODUCTION 或冷资格。[169] 该 helper 的 internal slots／budget ABI 返回 u64，不能直接套用现有要求 packed-u32 结果的 public SafeCore profile。已保管的 120 个固定输入包含一份配置解释器声明，解释器本体未塞入 ZIP；没有把声明当成执行代码证明。[166]

### 私有读取的初始化前提与实际 Lean 检查

八字节读取扩大了原四字节读取的访问范围，低位 mask 本身不能证明新增字节可读。实际 Core 的入口数据分析确认：三个早返分支之外，f0 必须先完成 b8 / operation 5 的 `fill_range(w,0,256,0)`，随后才有相关读取；此前唯一 f36 是无 buffer load 的 `put(w,432,1)`。f127 的逆向调用闭包为 106 个 workspace 函数、1,320 条原 w 传递边，179 处最大 offset=248，因此每次八字节仍在局部已初始化头部内。此计数针对 f127 闭包，与先前包含原 names-table 域的 107 函数集合不同。[160]

**14 条局部数学与部分内存读取命题已由固定 Lean 4.19.0 实际检查通过。** 前十一条覆盖任意八个 byte 的小端打包、低 32 位提取、字宽界、256 字节前缀初始化、写入保持初始化和 workspace 范围；新增三条把这些结论连接到 Option 表示的真实可失败读取：在八字节已初始化的前提下，32／64 位读取均成功，mask 后相同，并可由 fill＋任意有限普通 writes 推出。[161] [170]

最终 source **8aaf8b2b98717a2eab067198eb6645ab342c35fe**，run **49821445064 / job153504639819**，实际 **5.448513337 秒**，两模块 rc0。Root 全读 25 成员、1,293,632 展开字节，七份提交来源与 809 份 checker 完整前后记录相同，原 180+3 owner 清理均 ECHILD；十四条 axiom 输出完整，只用 propext／Classical.choice／Quot.sound，无 sorryAx、native reduction 或 trustCompiler。新增连接命题首轮 run49819213506 有两个未解目标，原因是局部等式中的 index+0 未与目标同步归一化；唯一修复为证明体添加一行 Nat.add_zero 重写，完整逆去恢复原文件，命题、定义、假设及 checker 均未改变，失败原件保留。[170]

首轮 run49805697358 因误将保留字 `at` 用作变量名而失败，全部诊断、24 成员原 ZIP 与未完成状态保留。修复只有 26 处绑定变量 alpha 改名，完整逆变换可恢复原源，命题与假设未改变。该 Lean 模型尚未机器检查实际 f0 CFG 的支配关系、物理借用生命周期、目标 ISA／ABI、全编译器或耗尽预算语义；这些仍是后继证明义务。AI MAX 的一次 checker 环境准备在首个文件写入时遇到磁盘配额错误，未启动 Lean，未混入成功结果。[161]

### 新主分支与官方既有结果

main 合入 PR1314 后到 **0ca4420df08f2223a8b8a8bcf83363d0ab7729d1**。相对 bd5874cc 是 11 提交、115 变化路径；与本轮产品逐叶比较，20 路径已完全相同、12 路径仍等于旧 main、2 路径仅新 main 存在、81 路径两边都变化。使用完整树，未依赖截断 compare 列表。[143] [146]

main 将旧 v1 keyword table 从 98 改到 103 项，schema_state 放在 1 MiB 末 word；当前候选保留旧 v1 98 项，另设 `keyword-modules-v2-general-v9`：schema_state=1,016,592，后接 scalar constants、flags 与起点 1,035,032 的新表。正式 profile 不同，不能将 main 的生成物直接覆盖。核心 word-memory/Rust shadow 等 20 个变化已经精确相同，其余按语义合并。[143] [146]

官方既有 run49760122505 和 formal run49760122169 成功，实际 PR head **a64e8162** 的 tree 与 merge main 相同。三份完整日志已保管：selfhost replay 明确 **11/11 PASS**、三代摘要相同；word-memory **1,824 次 scalar comparisons、complete=true**。日志仍含既有选择器跳过，不能称全仓零跳过；旧/混合工具链的 selfhost 结果也不能转授本轮完整 HIA 冷链。[144] [145] [146]

main 的 process-owner 增加内核 children 快读及 pidfd wait；源码和新增三项单测已读，Root 没有执行这些测试，也没有改动 4a53 的 owner，保留完整 preseed 输入关系。

### 性能、安装与现场仍按实际结果记账

窄 stdout 分块的 6 次 driver／192 次普通编译真实完成，416,362,182 逻辑字节全部对应。三组原→候选耗时为 2.532810054→2.371225846、2.532933012→2.270815299、2.479886187→3.077535604 秒；第三组退化保留，性能 HOLD。SHA 八轮 820 次流入口／410 对全状态输出一致，但 9 对 CPU 仅 5 对更快，中位 old/new=1.007127，同样 HOLD。组件正确性没有被当成全链提速。[128] [133]

安装自重建 rc65 尚未闭合。合法 namespace PID1 的源码缺陷已修，但原失败 stdout/stderr 为空，不能证明它就是唯一实际原因。当前已补显式包内输入阶段和五项数据控制，实际包内安装／重建尚待原前置链完成。额外安装诊断夹具曾被自动审查拒绝，理由 possible cybersecurity risk；未更换机器、ref 或 workflow 重试该夹具。[135] [17]

现场 manifest 原请求保留历史启动 rc127／认证输出 UNKNOWN；路径后来存在不改变历史失败，未换 key 重放。当前手机只读身份为 XT2551_3、Android16、API36、arm64-v8a、SM8750，没有安装新 APK 或执行本次 HIA 原生产物。旧完整结果及失败保留在[修订19](https://github.com/TrillionniumFoundation/Hepta/blob/b0ab236186c4d541777ddfd240a4e1f299dfc3df/docs/audit/HEPTA_ARCHITECTURE_AUDIT_38B4_ZH.md)及固定原件。[119] [136]

后续正常接线正在增加显式 1,919 项来源版本，将新的私有头部 HIA 纳入真正冷启动来源；旧 127／1,918 路径保持独立。通用模块容量工作将保持每模块原 8,192 操作界，验证总程序超过该数的多模块路径，不以修改旧上限代替实际验证。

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

因此，下一步应在现有原生管线、标量及有限借用多对象 ABI 上扩展明确的控制流、effect、owner／loan／returned-loan 和多结果接口，保留各模块容量限制，再通过普通发行、实际安装、默认 Agent/Worker 和同源自重建验收。内部资源语义不能直接塞入当前标量公开 ABI；需要独立定义和校验跨对象约束。此外，已逐项核对完整 primitive pipeline：前端与编译器确实接受 v6–v9，旧指南、宿主合同作者和原生 metadata 三处仍写 v6–v8。三处声明已经 85011b6a 合入当前共同来源，只改三个 `8→9` 字节，完整逆回原件。生成的 support 合同没有人工修改；metadata 是原生合同输入，必须由正常 producer 从新来源重生合同。[116]当前源码存在 v9 SHA 正例及旧版本 word-op 拒绝控制，但这次只核读代码，未新增原生 v9 pipeline 执行资格。[37] [29] [31]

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

实际部署仍有差异：live `h` catalog 为 **61325aad…**，绑定旧 Worker **7f767953…** 与 backend profile **8014880e…**，后端资料明确 self_hosted=false。它不构成当前新目录或 1,914 项来源组合的部署资格。历史三项原请求曾保持原 owner/job 恢复 completed，完整响应与原 stdout 一致；这是此前三个特定请求的恢复。后继 manifest 原请求另有 rc127／认证输出 UNKNOWN，仍未闭合，详见最新现场状态。七个配置别名在固定 SSH challenge 中健康，不直接计作七台不同物理设备或手机本地资格。[58]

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
| 同源完整冷链 | 27cf 和当前 1900c038 均在首阶段内部 180 秒超时，后五阶段未执行 | 局部 VM 改善没有解决整链期限 [65] [114] |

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

当前顺序是：完成 fe62 的正常 11 调用后，把真实生成输出冻结成新的共同输入，再执行正常 package 三输出和独立八项全源控制；继续按原种子链构建、完整冷资格、正常三组件生产记录和新 Core 构建推进。128 候选先完成明确实验域的对象／链接／完整输出验证，其局部 Lean 证明与旧四次单体观察分别保留，不当作正常发行资格。安装包内输入、Runtime Session／owner 绑定已有源码及数据控制，实际 installed Worker/MCP、rc65、跨重启采用和平台出口仍开放。[155] [156] [157] [158] [159] [160] [161] [162]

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
[112]: evidence/current-progress-38b4/v22/COMPLETE_REPOSITORY_INVENTORY.json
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

[138]: https://github.com/TrillionniumFoundation/Hepta/tree/12eaeb7c01b0dec653b561a077e2a328d5d01b64/docs/audit/evidence/current-core-package-binder-normal-38b4/v1
[139]: https://github.com/TrillionniumFoundation/hepta-runtime/tree/62e0c890d2e80241f02285951c056d15a8281e9b/docs/audit/evidence/installed-native-session-38b4/v1
[140]: https://github.com/TrillionniumFoundation/hepta-runtime/tree/c84e774c6cfdbc5eed96a805def3901f24fba2c4/docs/audit/evidence/installed-native-session-38b4/owner-evidence-v1
[141]: https://github.com/TrillionniumFoundation/Hepta/tree/b4d100d27ebe8d72d7262569bae380ae2096082d/docs/audit/evidence/native-archive-lz-branches-38b4/original-cold-timing-v1
[142]: https://github.com/TrillionniumFoundation/Hepta/tree/ac28acd6d2be80b88fa2387993da591993ad681a/docs/audit/evidence/native-archive-lz-branches-38b4/frame-workspace-candidate-v1
[143]: https://github.com/TrillionniumFoundation/Hepta/blob/0ca4420df08f2223a8b8a8bcf83363d0ab7729d1/docs/HIA_WORD_MEMORY_V9.md
[144]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/49760122505
[145]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/49760122169
[146]: evidence/current-progress-38b4/v22/PROGRESS_SUMMARY.json
[147]: https://github.com/TrillionniumFoundation/Hepta/tree/cf6a85e222108a23ca61f8effc203eda21c9191c/docs/audit/evidence/native-archive-lz-branches-38b4/frame-workspace-candidate-v1/normal-source

[148]: evidence/current-progress-38b4/v21/CURRENT_PREPARE_SOURCE_ROOT_PEER.json
[149]: https://github.com/TrillionniumFoundation/Hepta/blob/f7c97ad3df73a9b84b801834387450c6618d04ba/tools/hia_current_core_pipeline.py
[150]: evidence/current-progress-38b4/v21/CORE_PIPELINE_SOURCE_DATA_ROOT_PEER.json
[151]: evidence/current-progress-38b4/v20/FRAME_NORMAL8_ROOT_READBACK.json
[152]: evidence/current-progress-38b4/v21/FRAME_FINITE_ROOT_PEER.json
[153]: evidence/current-progress-38b4/v20/ORIGINAL_COLD_COST_ATTRIBUTION.json
[154]: evidence/current-progress-38b4/v21/PRIVATE_HEADER_SOURCE_ROOT_PEER.json
[155]: evidence/current-progress-38b4/v21/CURRENT_PREPARE_ORIGINAL_ROOT_READBACK.json
[156]: evidence/current-progress-38b4/v21/CORE_PIPELINE_CUSTODY_ROOT_PEER.json
[157]: evidence/current-progress-38b4/v21/CORE_PIPELINE_1918_DATA_ROOT_PEER.json
[158]: evidence/current-progress-38b4/v21/OWNED_STAGE_SOURCE_DATA_ROOT_PEER.json
[159]: evidence/current-progress-38b4/v21/PRIVATE_COMPILER4_DATA_ROOT_PEER.json
[160]: evidence/current-progress-38b4/v21/PRIVATE_CORE128_SOURCE_DATA_ROOT_PEER.json
[161]: evidence/current-progress-38b4/v21/private-header-lean/README.md
[162]: evidence/current-progress-38b4/v21/CORE_PIPELINE_1918_PACKAGE_ROOT_PEER.json
[163]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/49810302076

[164]: evidence/current-progress-38b4/v21/CORE_PIPELINE_1918_NORMAL_ROOT_READBACK.json
[165]: evidence/current-progress-38b4/v21/CORE_PIPELINE_1918_PACKAGE_BOUND_ROOT_PEER.json
[166]: evidence/current-progress-38b4/v21/PRIVATE_CORE128_NATIVE_ROOT_READBACK.json
[167]: https://github.com/TrillionniumFoundation/Hepta/commit/8aaf8b2b98717a2eab067198eb6645ab342c35fe

[168]: evidence/current-progress-38b4/v22/CORE_PIPELINE_1918_PACKAGE_ROOT_READBACK.json
[169]: evidence/current-progress-38b4/v22/PRIVATE_CORE128_ORDINARY_ROOT_READBACK.json
[170]: evidence/current-progress-38b4/v22/private-header-lean/README.md
