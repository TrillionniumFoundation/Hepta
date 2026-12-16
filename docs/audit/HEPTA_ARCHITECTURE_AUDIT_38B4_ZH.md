# Hepta / HIA 架构审计：独立语言、原生生成、自举与实际验收

## 一、目前可以作出的工程结论

**Hepta 已有独立的 Core 表示、语义检查和多条直接机器码生成路径，也有真实原生组件、有限自举、MCP 集成与形式化证据；当前还不能称为“全 Core 自举、完整原生产品交付、所有设备可用或全语言编译正确性已经证明”。** 这些是不同的工程命题，必须由各自的实际调用链和原件支持。

下文保留的旧正常基线与不断更新的主分支分别记账；旧基线有 11,344 项文件，已核读的主分支证明原件对应 3,428 份受跟踪文件。目录大小包含实现、工具、测试、文档与原件，不能解释为语言覆盖率，也不能直接换算成完成百分比。本次审计包括精确来源核对、针对性源码审查、正常作者、有限执行及原件复核，不等于对整仓每一行作了形式化证明。

## 最新实施增量与剩余验收（修订 15）

**准备入口兼容已经修复；当前正常来源已固定为 1900c038，并实际通过 72 项源码控制。该来源自己的 61＋11 原流程及完整原件独立复核均已通过，公开归档的运输仍在完成。完整 127 函数编译器、主分支证明增量及 MCP 计数修复也已合成一个独立源码候选，尚未取得联合版本的正常生成、冷链和安装资格。**

| 实施项 | 本检查点的实际结果 | 下一道验收 |
| --- | --- | --- |
| prepare 精确版本兼容 | ae7d172e 的八项控制通过；完整逆变换恢复原入口，旧六项方法保留 | 已进入真实 normal11，不再停在旧摘要拒绝处 |
| normal11 attempt004 | 十一个实际调用全部返回 0；外层因额外的真实正常输出而仍记 FAIL | 原失败保留，十四份实际输出固定后使用同源原门 |
| 当前正常来源 | 1900c038：11,353 文件、722,521,819 字节；1,914 项原生来源、4,955 计划节点、50 项计划安装输出 | 构建、导出及原六阶段整链 |
| 当前 source72 | 72 通过、零跳过；完整原 ZIP 与全部方法选择核对 | 该结果只属于 1900c038 |
| 同源 fresh61／normal11 | 原 run 49740569038 成功；343 份原件独立读回通过，实际来源零差量 | 公开完整原归档，再绑定原 construct／export |
| 正常 Core 接入 | 原 56 文件组件闭包与新入口已接入；补齐正常构建原始请求和回复的保管 | 普通 builder／provider、三模块来源 authority 及实际产品执行 |
| MCP 工具数量 | d5cfa9e8 的八项新控制通过；旧 14／16 与新 15／17 两域明确区分 | 联合正常作者、旧 23 项完整控制和实际安装调用 |
| 联合源码 | 7e9b27d1 已包含当前 Core、主分支 13 路径和计数修复，完整公开读回一致 | 还须接入正在修复的正常 builder 与入口版本控制 |

ae7d172e 对 prepare 的处理只承认完整、精确的新入口：先逆回新 NDU 选择，再逆回已有 VM 片段，恢复原完整入口；旧拒绝路径没有删除。八项实际控制零跳过通过，进程组退出且根进程已回收。这次观察没有完整历史后代清单，因此没有声称取得 ECHILD 或全原生执行资格。[101]

随后唯一 normal11 attempt004 的十一个调用全部返回 0，总观察约 133.033 秒；原生合同生产步骤约 0.171 秒。外层保留 FAIL：实际十四份正常生成文件比内部报告列举的十三份多出 cold_report_admit.hepta。源码和原流程确认正常作者本来就同时产生两份冷报告入口；Root 与独立读者核对了全部实际差量、11,353 份来源清单、232 份冻结输入及原终态，没有把原 FAIL 改写成 PASS。完整 100 成员原 ZIP 为 3,420,522 字节，公开读回一致。十四份真实输出固定后得到 1900c038，全部公开完整文件均与原生成结果相同。[102][103]

新来源的 source72 原 run 49739069073、job 153223130199 实际完成 72 项、零跳过，测试输出 57.915 秒，owner 58.525 秒，外层 62.800 秒。原 180＋3＋3 限制保持不变，清理确认根进程回收及 ECHILD。完整 2,076,134 字节原 ZIP、十二个成员、两份完整 11,353 项来源地图和实际 raw commit 已核对。原九组选择器加两组当前版本控制，共 5＋5＋9＋4＋5＋4＋1＋16＋7＋8＋8＝72；没有跳过旧方法或借用旧来源的结果。[104]

同源 fresh61／normal11 使用 1900c038，唯一原 run 49740569038、job 153227994283 已显示 completed／success；原两个 600＋3＋3 owner 及内部 120／30 秒边界没有改动。新构建必须绑定真实 1,914 项来源、4,955 节点和 50 个安装资产，不能沿用旧来源的 1,913／4,751／48 数字。独立数据读者已核完原 13,274,599 字节 ZIP 的 343 个成员、51,550,571 展开字节；三份完整源码地图相同，全部 253 份捕获输入逐项对应原件或源码，两个内部差量列表和实际差量均为空。fresh owner 14.854 秒，normal owner 71.461 秒，11 项内部 owner 的终态和清理均核对。读回没有导入项目模块或新执行原生程序。五个原 ZIP 分片正在公开运输；这次同源通过允许接续构建，尚不等于 construct／export 或完整冷链通过。[109][111]

完整 127 函数编译器的实际正向编译结果仍如修订 14：已处理完整自身 HIA 输入并复现 B3 字节。新的正常接入 e1a685d1 保留当前 12 工具目录，将 57 个新增文件和四个已有注册文件合入当前来源。独立审查进一步发现正常 batch 尚未保留三份 HIA 请求与原 bundle 回复；正在补齐这条普通生产链的完整数据记录与 builder 接线，默认旧接口保持原行为。当前三份 HIA 还没有在新联合来源的原生 authority 中通过实际正常生成，不能把组件产物写成已安装默认后端。[105]

主分支 bd5874cc 的 13 项证明相关文件已精确并入，六个已有路径在联合基线中与共同祖先完全一致，七个新增路径此前不存在，不需要人工冲突改写。0aad3696 是这次静态合并结果；其父来源上的 Lean 成功仍只属于原来源，联合版本需自己的证明门。[106]

工具计数修复源 d5cfa9e8 修改五个已有文件。它从闭合的 11／12 个 HIA 工具域导出数量，再加原 SDK 的 history／archive／usage 三项和两个版本化作业控制，得到 14／16 或 15／17。内部 resource alias 不计入公开工具数；旧兼容别名、ABI、采用／回滚与 CAS 保持原样。唯一 session65815 在环境离线前已得到 exit 0，八项控制、零跳过，测试 0.662 秒；实际 20,753 字节当前入口配方除两个计数字段外完全相同。这是 3,638 文件的独立源码视图上的数据／固定模板检查，没有执行生成的原生服务。完整 stdout、stderr、观察器和终态现已公开；两份本地物理地图尚待恢复，不能声称全部原件已独立公开核读。[107]

Root 将上述五份原 blob 合到 0aad3696，得到 7e9b27d1、树 34e01730541695a3ccc3b7ca830df275133f1b6c，共 11,417 文件、725,590,517 字节；其余 11,412 路径、模式和大小完全不变。该候选仅做静态合并，没有继承 1900c038 的原生资格。审查旧测试又确认 D3468 历史入口域与当前带 scalar tail 的入口不同，正在保留完整历史控制并增加精确的当前版本接线；旧 23 项未重跑，尚未登记通过。[108]

当前九项整体出口继续开放。下一段执行顺序是：完成 1900c038 原件公开运输、实际 construct／export 与原六阶段冷链；并行完成联合源码中的普通 Core builder、工具计数与入口版本接线，再统一正常生成、冻结、运行完整源码和证明门。每份通过结果只归属于其真实来源。完整原生发行、安装后自重建、默认 Agent／Worker、全 Core 语义和全部平台能力都仍需自己的实际验收。


## 上一检查点实施记录（修订 14，保留历史来源）

**当前 NDU 构造、正常 NDU 包生成，以及完整 127 函数编译器的实际正向编译均已通过。normal11 已越过旧 NDU 失败点，随后在准备入口的精确版本兼容处拒绝；该新问题正在修复。** 以下结果各自绑定真实源码，不能代替完整发行、同源冷启动与安装验收。

| 实施项 | 新取得的实际结果 | 仍须完成 |
| --- | --- | --- |
| 当前 Core 的 NDU 构造 | 原五阶段成功，记录 205 次原生调用，两个构造的八个完整发布成员相同 | 后续正常产品与同源构建 |
| NDU 原件复核 | 原 267 文件、169,679,243 展开字节全部核读；131 个唯一压缩流对象解压核对，820 次调用流引用相符 | 不把有限构造推成全产品资格 |
| 正常 NDU 包 | generate、check 与八项来源控制全部成功、零跳过；唯一实际 HIA 输出已固定至 d2737841 | 完整旧 16 项与最终 source gate |
| 完整编译器实际调用 | 新编译器处理完整 477,114 字节 HIA 输入，输出与 B3 相同的 650,214 字节机器码 | 正常产品入口、后端自身固定点与语义变化 |
| 当前 normal11 | 前四个正常步骤成功；第一个冷构造调用拒绝新的 prepare 入口摘要，原 180+3 秒预算未触发 | 精确兼容新入口后再完成原完整流程 |
| 原始记录恢复 | 修订 13 的完整归档已推送，四个 Git 分片与原件完整读回相等 | 历史失败继续保留 |

新 NDU 的原 run **49727016006**、job **153183875840**、attempt 1 成功，外层观察约 **125.798 秒**。来源 **47e6609d** 包含 11,348 文件、722,402,927 字节；两份完整源码清单逐字节相同，Git 根保持 281f06ed。实际捕获 325 项输入。205 条记录按调用方分为 5／64／68／68；独立 seed、flat 观察与初始打包没有混入此计数。完整 71,519,110 字节原 ZIP、全部调用流与发布成员已核对，未额外声称这些字节清单证明了全程物理身份历史。[89][90]

另一次独立原件核对明确确认 B0→B1→B2→B3 的真实 producer／input／output 关系：三次输入均为完整 477,114 字节源码，工作区初始填充值为 0／90／0，三份完整 1 MiB 输出及各 650,214 字节 image 均相同，receipt 与原报告逐项相符。这是该有限编译器链的真实字节固定点，不是全语言语义证明。[100]

实际 profile 已绑定至 **5a624b9a**。其正常 package run **49732189114**、job **153200663718** 成功：generate 1.918 秒，check 1.918 秒，八项控制所在进程 3.271 秒，总观察 16.609 秒，零跳过。完整原 ZIP 为 4,377,116 字节、18 成员、20,657,772 展开字节；Root 独立核读全部字节及四份 11,353 行来源地图，独算前后 Git 根吻合。唯一变化为正常产生的 274,660 字节 NDU 包源码，固定后来源为 **d2737841**、树 **76493eaa**、总计 722,503,440 字节；其它 11,352 路径保持相同。旧 16 项保留测试尚未运行，不能由这八项替代。[91][92]

完整 Core 编译器的唯一新调用，实际执行既有两对象构建产生的 720,896 字节 ELF。准备、编译和检查三阶段共 **6.466 秒**，包含选择、输入检查与记录成本，并非纯机器码延迟基准。完整 477,114 字节原 HIA 源进入编译器，实际输出 650,214 字节，SHA256 为 `66494bfb1bd0824bf956e25c387d1cd38950a1b26445de92b685f07293dfdb9a`，与原 B3 逐字节相同。生成出的机器码在此项观察中没有再次执行。Root 独立读取全部 53 原件、6,337,277 字节；151 项组件源码与 27 项冻结输入的完整字节、模式和物理记录相同，完整输出尾部、结果槽和参数槽也已核对，三个阶段均正常回收。[93][94]

此结果证明新生成的完整编译器完成了该完整自身 HIA 输入的编译并重现参考输出，尚不能单独推出全语言编译正确性。Root 对正常源码与组件闭包核对：94 路径相同、56 路径尚待接入，唯一已有路径差异是旧 11 工具和当前 12 工具的目录摘要。正常整合须保留当前目录，并补齐实际构建、provider 与安装入口。[98]

**normal11 的新实际失败仍是 FAIL。** d2737841 的唯一 attempt003 耗时 40.165 秒，前四项 release-source-dependencies、release-stage-recipes、worker-native-authority、source-qualification-phases 全部返回 0；其后 `hia_reference_word_current_cold_profile.inverse_prepare` 拒绝新增 NDU 选项后的准备入口。清理约 0.002528 秒，leader 已回收，内核确认 ECHILD；没有进入剩余调用。原 48 件、13,810,978 展开字节及五份实际生成差量已保存。修复必须精确承认新版本并完整恢复旧版本进行比较，保留原拒绝规则，不删除摘要检查。[95][96]

外层观察另有七份开发描述文件的记录问题：原正常作者会无条件重写它们，实际字节、设备、inode、模式、大小和链接数均相同，只有 mtime／ctime 改变。待执行的观察器后继仅对这七个明确路径允许该时间变化，仍要求全部其它字段一致，仍把所有字节变化限制在原生来源或原两份计划元数据内；五个 helper、180+3 秒限制均未改，已有独立同行核对。它没有改变 attempt003 的失败结论。[97]

修订 13 的 10,347,940 字节 ZIP 现已完整公开，106 成员、21,347,140 展开字节与四个分片均已核对。此前的“尚未上传”属于旧检查点状态，已在此更新；历史 normal11 与 fresh61 外层失败原件均保留。[99]

继续推进精确入口兼容、完整 normal11 与正常生成差量冻结，再在同一最终来源执行 fresh61／normal11／construct／export 和原 cold、post-bootstrap、release、install、verify、installed-source-rebuild。完整 Core 的正常产品接入并行进行；九项整体出口仍开放。

## 上一检查点实施记录（修订 13，保留历史来源）

当前正常组合来源 **1c220c2b** 已合入 33 项真实差量，共 11,347 文件、722,368,835 字节；新 NDU 构造来源 **47e6609d** 在此基础上仅新增独立构造入口。新来源的资格必须来自其自身运行。[79][86]

| 实施项 | 实际结果 | 待完成 |
| --- | --- | --- |
| 第 12 个工具 | 34 个正常作者覆盖 94 个输出；最后 23 次调用成功，三项一致性方法零跳过通过；31 项差量已合入 | 安装后 Worker、MCP 与持久恢复 |
| 汇编作者同步 | 两个作者通过；基础 Core 从 451,157 减到 449,947 字节，bulk Core 464,026 字节保持原样 | 新来源完整构建与冷启动 |
| 目录验收器 | 原三项控制两项通过、一项夹具错误；仅修正并重跑该项后通过 | 实际新 Agent 与安装后 MCP 验收 |
| fresh61 | 61 次 producer 调用全返回 0，完整六产品／16 来源／七根核同 | 外层 adapter 保留 FAIL；身份记录策略修正尚未执行 |
| normal11 | 两个生成器通过，第三项因新 Core 的 NDU 来源摘要不符而拒绝；未超时、源字节未变 | 新 NDU 的原五阶段构造 |
| 完整编译器 | 127 函数、1,526 块、8,183 操作完成两对象链；5 次原生组件调用通过 | 最终程序实际编译、固定点与语义变异 |

Runtime 最后一段生成耗时 166.767 秒，816 份完整原件已公开；新服务尚未部署。汇编正常作者耗时 29.208 秒，仅基础 Core 和 source map 两项字节改变，未采用收益不稳定的 scalar 快路。[79][80][81]

fresh61 的 producer owner 耗时 13.677 秒。外层 adapter 将同一来源的 identity=True 与 identity=False 记录直接比较而失败。独立完整读回 240 原件、183 调用流及全部源清单，确认实际字节和物理记录未变；原 FAIL 保留，修正未执行。[82]

normal11 观察耗时 12.236 秒，清理完整。NDU 的 89 项来源中仅基础 Core 改变，其余 88 项相同。47e6609d 保留原 205 次调用、双重完整构建、八个发布成员及 180／120／20／30 秒内层限制；新 CI 观察器全文审查完成，构造完成前仍记未通过。[83][86]

完整编译器生成 720,896 字节 ELF 与 256 字节描述。全部 127 个函数体、54 个导入接口、1,117 处重定位及最终完整 text 已独立核对；原 128 函数／1,536 块／8,192 操作上限保持不变。目标程序尚未执行。[84]

26 文件独立审查发现宿主 frame 模型把最大零基槽索引与槽数混用，多算 16 字节；未确认原生误编译。新 ABI 的 u32 结果物理写入 8 字节，调用方配置 16 字节结果槽。四份普通调用入口源码已固定到6bd09728，主模块全文审查完成；八项数据控制与目标调用均未执行。[85][87]

接下来依次完成新 NDU、显式 profile 与正常生成、同源 fresh61／normal11、construct/export、原完整 cold／post-bootstrap／release／install／verify／installed-source-rebuild；编译器正向调用与语义闭环并行推进。九项整体出口仍开放。

工作区离线前已完整检查的 Root 归档为 106 成员、21,347,140 展开字节，10,347,940 字节 ZIP 尚未上传。本修订区分已有公开完整原件、Root 观察摘要与待恢复归档；远端源码、Runtime、fresh61 和完整 Core 构建原件均已固定。[88]

## 上一检查点实施记录（修订 12，保留历史来源）

当前实际开发已超过下面记录的 `27cf7220` 旧基线。原验收结果仍只属于其自身源码；新增源码必须经过自己的正常生成、构建、冷启动、安装及重建。当前正在推进两条直接解决旧冷启动超时的实现：参考 VM 的受检查字宽访问，以及汇编准入中纯标量边的资源检查快路。完整冷链的 180 秒上限、两个 worker 和清理要求保持原样。

| 实施项 | 已有实际结果 | 尚未取得的结果 |
| --- | --- | --- |
| 参考 VM 的受检查字宽访问 | 三个 VM 的 24 次正常构建及三组旧／新 VM 的 6 次实际调用全部返回 0，完整结果与黄金输出相同；独立读回 169 份文件、33,727,513 字节 | 完整冷链通过、统计性能结论 |
| 当前正常构建接入 | `ccb39cac` 新增显式 `current-guarded-word-v1`；保留原 56 个 root、60 个阶段及 factory，只追加两个 root，改动 49 个 VM 绑定；其余 858 个绑定完全相同 | 新来源自己的正常 11 项与构建／导出资格 |
| NDU 来源目录兼容 | `db06386a` 接受精确新增的第 1,914 项来源，真实捕获新旧 bundle，历史目录只用于完整比较；16 项实际控制全部通过 | 新 normal11 尚待 Runtime 生成差量合入后继续 |
| `hia_slot_status` 的完整消费者 | 两个目录的旧／新 Journal 等价检查达到 138 对；角色作者保留 32 份完整旧输出，141 次新 CoreVM 调用通过；随后消费者链 186 次实际 CoreVM 调用通过 | 安装后的 Worker、MCP 与持久恢复验收 |
| 当前编译器多对象控制流 | `f25 → f38/f39` 的三个真实模块完成正常生成与链接；9 阶段中的 7 次原生组件调用通过，产出 4,096 字节 ELF 与 256 字节描述 | 最终程序执行、完整编译器自举及机器码证明 |
| 当前编译器循环与混合资源 | 独立循环来源 `1c22ede4` 支持真实 `f112 → f39`：8 块循环、只读与可写资源前缀、跨对象调用；三份正常作者和 8 项源码控制通过；7 阶段、5 次原生组件调用构建两对象链通过 | 原件与最终数据流的独立复核、更大闭包扩展 |

参考 VM 的三组单次配对分别从 3.862、3.162、8.713 秒降至 1.578、1.121、3.064 秒，约为 2.45、2.82、2.84 倍。它们解释了继续把此实现接入正常冷链的理由；单次配对没有形成统计性能资格，更不支持 HIA 普遍超过 Rust／C++。新 VM 比旧 VM 增长 13,259 字节。执行观察器曾漏掉原 projected header 的 offset 56 前置断言；后来对六份实际产物的独立读回确认该值均为零且完整帧匹配。遗漏原件保留，当前正常构建仍保留原断言，不能把事后核对写成原观察器已执行该断言。[70][71]

第一次接入正常准备流程的实际结果是失败：`ccb39cac` 下前两个原生成器通过，第三个 worker-authority 生成器因 NDU 只识别旧 1,913 项完整目录而拒绝。观察耗时 19.583 秒，未超时，进程完整回收；这时尚未进入新 VM 构建或冷链。修复 `db06386a` 保留两个历史目录的完整字节比较，只接受精确新增 bundle 的当前目录，使用实际物理来源继续捕获和校验，未替换 NDU 算法。其 16 项控制零跳过、全部通过，11,347 份源文件前后字节及物理记录相同。[72][73]

Runtime 的角色和消费者修改处理了新增第 12 个公开工具之后，内部资源工具编号和 native role 编号偏移的问题。旧目录的完整字节输出保持不变，新目录使用由闭合工具集合导出的编号。186 次消费者 CoreVM 调用实际覆盖规范化参数、持久 owner／key、重复观察身份、变化请求碰撞及最大长度边界。最初该控制把 72 字节响应截断上限误当作生产输出缓冲区，导致一次失败；仅修正控制的输出映射为原正常过滤器的大小，保留原截断断言，重跑受影响的方法通过。原失败、修正和成功都已保留；这批结果属于有限 CoreVM 语义验证，没有被记成原生安装或线上部署。[74][75]

控制流和循环后端复用当前编译器的调用栈／深度预算，未在局部循环边重新补充预算。该预算限制活动调用深度及栈空间，不是总执行步数或循环终止证明。真实 `f25` 对象链检查了全部对象 text、两处外部重定位与公开包装入口；最终 ELF 的 OS 入口仍为 trap，未调用所生成的最终程序。`f112` 的实际两对象链耗时 7.467 秒，135 份选中源码及 99 份 producer／support 输入前后相同，最终 ELF 未映射或执行。此循环扩展必须继续进入更大编译器闭包，不能按新增几个独立 profile 的数量计算全 Core 完成率。[76][77]

下一步按依赖顺序继续：合入 Runtime 正常作者的真实生成差量；执行新来源自己的 normal11、construct/export；再运行原六阶段 cold／post-bootstrap／release／install／verify／installed-source-rebuild 链。与此同时把当前 127 函数完整编译器的实际资源、循环、递归和模块依赖映射到共享后端，扩大最终机器码验证的覆盖。完整原生交付、完整自举、安装恢复、全 Core 语义、平台设备矩阵等九项出口仍开放；上表列出的子项通过会保留，不以扩大预算、跳过检查或旧来源的通过记录来关闭出口。

本次原件归档保存 237 个成员、57,403,427 展开字节；完整 ZIP 为 11,180,883 字节，SHA256 `7d7ce3b95c5da2b0b2133d9a84fcd273d24e4bffb804207fb31f1d9cca086efa`，以四个有独立完整摘要的 Git 分片公开保存。所有成员已完整读取并核对 CRC、内容及清单。归档保存实际执行时记录的物理身份，重新解压不被视为重建了原执行环境。[78]

## 已有正常基线与其实际结果

| 用户关心的命题 | 当前证据支持的结论 |
| --- | --- |
| 独立智能化汇编语言 | 有独立 Core、类型／effect／资源语义及直接生成路径；更精确地说是面向 Agent 的有类型抽象汇编 |
| 自己编译完整后端 core | 有有限自举与多对象基础；整套一般借用、循环、递归和多结果模块闭环仍未完成 |
| Agent 经 MCP 使用 | 已有 11 工具协议与 Runtime 集成；新增第 12 个 slot 工具的目录、角色和持久消费者控制已通过，安装后验收仍待完成 |
| 完全由 Agent 决定优化 | 可以把候选与盈利性选择移到 Agent；确定性的语义降级、编码、ABI 与重定位仍由工具正确执行 |
| NDU 优化宏观行为 | 可用于搜索、测量、调度和停止决策；当前没有超过强普通基线的端到端收益证据 |
| 形式化绝对安全 | 已有不同有限域的形式化与最终机器码检查；没有无条件、全语言、全环境的绝对保证 |
| 全面超过 Rust/C++ 性能 | 未成立；有局部收益、相近结果与退化，需同任务完整成本比较 |
| 一套源码覆盖所有 LAN 设备 | 共同子集可分别生成目标产物；完整产品与全部手机能力尚未覆盖 |

已通过下述正常生成与构建检查的旧基线包为 **27cf72205df9af0c740f13c1f54acc078ee2b0df**，树 **21d6514982d9a055a45e321b7de81a98d41835b2**，共 **11,344 文件、722,051,693 字节**。真实正常 package run **49653875265** 的生成、原检查、8 项控制全部通过；三阶段约 14.803、12.246、17.758 秒，外层 52.746 秒。完整原 ZIP 30 个成员、32,548,549 展开字节、340 份旧端点和两个 Git Merkle 树均已核对；原生合同的 1,912 项输入摘要全部与这份来源一致。[50]

这份来源自己的 source53 原 run **49661615011**、job **152961452148**、attempt 1 已得到 **53 通过、零跳过、rc 0、未超时**，owner 68.411 秒、外层 73.978 秒。随后同源 run **49664052864**、job **152970173406** 已完成 **61 次 fresh 调用和 11 项 normal 调用全部 rc 0**；各 owner 16.706、78.916 秒，外层 108.872 秒。完整 343 个原成员、51,544,387 展开字节已独立核读。实际前后 Git 根均为 21d65149，`changed_sources=[]`，不需要再造一份新产品源。原合同 1,912 摘要、60 阶段与 1,913 来源域一致。同源 construct/export 的原 run **49670329044**、job **152992413594** 已实际通过：构建 57.933 秒、导出 18.685 秒，外层 83.947 秒；实际产生 48 个产品，导出 1,913 份源码、350,760,204 字节。原包 2,039 个成员、465,140,358 展开字节已完整核读，全部源码字节／模式／Git 根及 1,951 个显式物理输入前后相同。构建的 4,751 个计划节点与完整冷链的 479,890 个节点不能混算。原完整冷链唯一 run **49697254040** 已实际失败：内部 owner 到达原 180 秒期限，返回 124；外层首阶段返回 1，耗时 201.142 秒，整个观察 218.587 秒。清理 0.026810 秒完成，leader 已回收且内核确认 ECHILD，后五个原阶段没有执行。全部 2,027 个原成员、653,574,160 展开字节已由两个独立读者核对；完整 11,344 源文件的字节／模式／Git 根和 3,964 个显式物理输入前后相同。两 worker、180+3 秒以及原阶段均未放宽。[65][51] [54] [60] [61]

源码投影的跨模块签名补全为 **fd716859**：仅在真实参数类型之前加入原序的参数名序列，修复两个同类型借用参数的 returned-loan 归属表达。新增真实控制实际通过，原 10 项方法保持不变且未重复运行；源码和独立同行审查均已公开。[52]

归档候选已完成真实 HIA→Core→投影→机器码生成。后续使用原 HIA archive packer 的六次正常构建调用全部通过，旧 ELF 的 236,773 字节与原产品完全相等。三组实际冷链数据上的六次正向归档调用，各自完整复现原黄金归档与 128 字节响应；两次损坏 journal 的原拒绝控制均返回 74，stdout、stderr 与归档均为空。原 180+3 秒 owner 完整清理，整个局部观察 19.289 秒。候选代码增长 3,317 字节，三个单次配对有快有慢，因此暂不采用，也不登记为全冷链或统计性能通过。原冷链未留 64 字节 driver stdout，本次仅按实际 plan/journal 逐字节重建组件元数据，明确不继承 driver 资格。[53] [68]

当前预算模块候选 **3dafdf1b** 已生成 frontend／object／linker 三份原生机器码，分别为 **128,666／178,344／167,174 字节**；其后独立 adapter **0b9bce83** 的正常两对象链已实际通过。七阶段中五次原生组件调用全部 rc 0，两份 frontend packet 为 998／344 字节，两个对象为 1,408／904 字节，链接产出 4,096 字节 ELF 加 256 字节描述数据，总观察 5.859 秒。全部 111 份选中源码与 71 份冻结输入前后相同；两个独立读者核对完整数据流、对象表、唯一外部重定位和全部链接 text 字节。最终 ELF 尚未调用，完整多借用／控制流／递归编译器闭环仍开放。[55] [56] [66]

已读取的 Hepta 主分支快照为 **bd5874ccb94fd4419ce6555224d269672c9d0ac2**。其 13 路径 selected proof 增量的既有原 run **49628926079** 已成功；本审计独立读回 96 份原件和完整日志，核对原 29 项 Source、7 项 Evidence 与九次 Lean 调用，完整 Git 根吻合。该结果属于其自身来源，没有转移给原生候选。[59]

### 本轮已经落地的修改

- 已将五个公开 build provider 的真实能力、目标和选项接到发现资料；重写重复的发现数据生成，使产物保持在原 8,192 操作上限内，并保留旧版本完整输出比较。相关源码与数据均在 cf0 组合中。
- 已实现当前组合的构建资料选择与正常作者，保留当前物理输入和历史比较缓冲区的区别；正常生成、原 `--check` 与 8 项控制实际通过，公开完整三份产物和独立核读。[1]
- 已合入有完整旧／新输出比较的 LZ 归档局部变换；原生组件配对通过，完整冷链的预算仍需实测。[18]
- 主分支已合并 PR1313 的有限具名 SSA 形式化桥接；Runtime 已合并 PR474 的只读 owner/lease 观察与 PR475 的目录配对说明。PR475 的合并后原 CI **49610967832** 已成功：30 个实际步骤成功，两组 nextest 分别为 2,852 通过／46 跳过和 2,807 通过／34 跳过，不能写成零跳过。取消／原 owner 回收／同 owner 恢复和诊断背压消费者使用同一实际 release image；三个原包 43 个成员已全部完整核读。ZIP 结构观察没有扩大为签名验证，整个结果没有扩大为线上部署。[8] [21] [22] [36]

1c4823 是已有 source53 与 61/11 原件的前一来源；1c2a56cd 保留其真实合同，27cf7220 是其后正常生成并通过自身 source53、fresh61 与 normal11 的完整来源。它们尚未作为完整原生交付合并至 Hepta 主分支。审计文档和原件的发布分支与被测试的产品源码各自固定，避免写报告改变正在验证的源码。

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

三个新模块已通过真实 HIA→Core→wire→机器码，原三次观察的全部 42 个流已完整核读。新的普通组件链又实际完成两次 frontend、两次 object 与一次 linker 调用，未重复已成功的模块编译。唯一跨对象 relocation 在 text 偏移 343，解析后位移为 181、目标为 784；18 字节公共 wrapper 位于 764，调用内部入口 256，原预算只在公开入口初始化。首次观察器在零组件调用前拒绝固定宿主 Python 的 ownership；只为这一个真实路径、完整摘要与实际 uid/gid/mode 建立明确的宿主工具记录后，第二次实际成功，普通项目输入的检查未变。先前错误 backend、错误 v8 断言及零调用失败均保留。其后已完成 f25、循环及完整 127 函数编译器的实际构建与一次完整输入编译；各层实际结果见修订 14、15，原容量保持不变。[56] [66]

不能直接将新机器码放入旧借用 manifest：旧接口固定 v8、旧 magic/flags、13 字节 wrapper 与共同编译器身份；新模块分别由 bulk-word 和 div profile 构建。独立正常入口必须如实保留这些身份和 18 字节预算 wrapper，而不是冒用旧域资格。[40] [47] [55]

因此，下一步应在现有原生管线、标量及有限借用多对象 ABI 上扩展明确的控制流、effect、owner／loan／returned-loan 和多结果接口，保留各模块容量限制，再通过普通发行、实际安装、默认 Agent/Worker 和同源自重建验收。内部资源语义不能直接塞入当前标量公开 ABI；需要独立定义和校验跨对象约束。此外，已逐项核对完整 primitive pipeline：前端与编译器确实接受 v6–v9，旧指南、宿主合同作者和原生 metadata 三处仍写 v6–v8。最窄候选已固定，只改三个 `8→9` 字节，完整逆回原件；没有修改生成的 support 合同。metadata 属于 1,912 项原生合同输入，未来集成会形成新的来源，必须由正常 producer 重新产生合同。当前源码存在 v9 SHA 正例及旧版本 word-op 拒绝控制，但这次只核读代码，未新增原生 v9 pipeline 执行资格。[37][29] [31]

字节固定点是很强的可复现性证据，但不是独立的正确性证明：一个始终产生同一错误程序的编译器也可能稳定。需要把固定点与真实变异、独立语义判断、失败输入及运行结果结合。对历史源码作完整可逆投影，也只是解释来源关系；不能把投影出的历史缓冲区说成当前磁盘源码，或当作当前安装者已经消费过它。

现有有限闭环是重要积累，不能据此删除 stage0、宿主、内核、ABI 和加载器等信任边界。扩展到全 Core 时，还需逐项覆盖模块、内存、借用、控制流、外部调用和目标后端；不能靠提高函数数、基本块数或操作数上限，把没有实现的语义变成“支持”。

历史基线 27cf7220 已通过正常包、source53、fresh61、normal11 和同源 construct/export；该来源的完整 cold/post/install 原门在首个冷阶段的 180 秒内部期限处失败，后续五阶段未执行。最新 1900c038 的结果单列于修订 15，不能从旧基线继承。[65] 旧 da664 的 `full-cold` 子阶段观测耗时约 **196.766 秒**、入口返回 1；更内层的原生 owner 触发 **180 秒内部期限**、返回 124。这里是不同层级的返回值，后续五个阶段均未执行。[4] 另一个独立安装重建链停在 **rc65**。当前组合已纳入 `getppid` 接受合法 namespace PID 1 的最窄修正，仍保留父进程死亡设置和第二次父身份检查；原始安装失败的 stdout/stderr 均为空，不能据此断言已经证明该修正就是根因并解决 rc65。这些实际失败不能被新源码单测或局部优化覆盖。额外安装入口夹具曾在新执行前被平台自动安全审查拒绝，给出的原因为“possible cybersecurity risk”。没有换机器、ref 或 workflow 重试该夹具；原正常构建链和只读审计继续进行，安装门仍开放。[17]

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
| 当前同源完整冷链 | 27cf 首阶段内部 180 秒超时，后五阶段未执行 | 全链预算问题仍开放；清理正常，不能用局部成功覆盖 [65] |

leaf 比较保留了完整输入正确性和 ABI 约束，但计时没有包括 AI、搜索、证明、编译、传输和部署成本。[11] LZ 配对中还有一次相同 driver 变慢，提示单次运行存在环境变动，不能只摘 archive 的正值，也不能跨机器拼接 old/new 比率。[18]

端到端收益应看：一次性搜索、验证、构建、传输、安装与维护成本，加上未来执行次数乘以每次运行成本。可用 \(T_{total}=T_{search}+T_{prove}+T_{build}+T_{deploy}+N T_{run}\) 表示同一工作负载的总成本。若每次执行实际节省 \(\Delta T_{run}>0\)，额外前期成本为 \(\Delta T_{upfront}\)，至少需要 \(N>\Delta T_{upfront}/\Delta T_{run}\) 才可能回本；这只是成本恒等关系，不是已取得的实验收益。

内核快一点，在调用很少时可能回不了本；稍慢但省掉大量构建或传输，也可能更适合某个任务。应分别报告冷启动、稳态、总任务成本和尾部延迟，保留重复测量、失败及原预算。已有 source-only 压缩或组件成绩不能清除旧全链超时。

## 八、LAN 与手机：连得到、能生成、能运行是三件事

**共同支持子集中的一份 HIA 源程序，可以分别生成不同平台的产物；目前完整 HIA 产品还不能覆盖局域网内包括手机的所有设备。** 跨平台至少要同时匹配 ISA、操作系统、调用 ABI、对象格式、加载方式和实际能力。Android 官方 ABI 定义包含指令集、寄存器与栈约定、数据布局及二进制接口；“都是 ARM64”不足以互换 Linux、Android 和 Apple 平台产物。[12]

目前 7 个 LAN 别名健康，可以支持后续任务规划；别名可能指向同一物理机器，Mac/main 也不能未经核实算作两台独立设备。健康检查只证明对应连接或工具可响应，不证明最新产品已安装、全部指令域支持或持久恢复正常。手机通过网络调用服务器工具，与手机本地加载和执行生成代码，也应明确区分。

历史 Android 观察覆盖 **11 个程序、868 个有限调用场景**，包括特定加载字节、寄存器/ABI 和清理观察。这是有用的真机证据，但不是全语言、完整应用/JNI、长期后台运行、商店分发或所有 Android 设备的资格。当前 hosted scalar object 路由也不能直接冒称手机原生执行通过。[13]

给新 Agent 的机器可读描述应当列出精确 Hepta 配对、profile、目标 ISA/OS/ABI、object-only 或 executable、宿主能力和缺失能力时的错误。缺少目标 helper、profile 不符或设备能力不足时，保留明确拒绝；避免自动选一台别的机器，再把远端成功写成目标设备成功。

## 九、下一阶段验收应当怎样推进

建议按既有九项出口顺序闭合，先让最终来源真正走完原链，再扩大语言或设备域。以下是待验收工作，不是本稿已经执行的结果。[3]

| 出口 | 必须取得的真实证据 |
| --- | --- |
| CORE01 正常准备 | 1900c038 已通过 source72，同源 fresh61／normal11 和完整原件独立读回通过；完整 ordinary 的五供应输入、匹配资产与原 1830+3 秒入口仍须验收，前置通过不等于整门关闭 |
| CORE02 冷链与后续消费 | 最新来源的 construct/export；当前 1,914 项来源与 1,913 项合同输入相符；原 180+3 与 2 workers、60 阶段、固定点及变异关系、后续消费者全部完成 |
| CORE03 安装后自重建 | 正常安装、验证、导出、自重建和完整发布读取；解决 rc65 的实际来源，不使用宿主回退冒充 |
| CORE04 已安装接口 | 当前 CLI、Worker、Runtime、MCP 实际调用一致，目录、schema、image 与源码配对完整 |
| CORE05 跨重启选择 | 持久选择驱动真实 Worker；旧 lease 仍绑定旧代，新请求采用新代；丢收据保留原 key/owner/sequence 和 UNKNOWN |
| CORE06 退役与回收 | 最后 lease 前不能回收；pending/UNKNOWN 占用容量；只凭持有身份回收，旧清理失败不逆转成功发布 |
| CORE07 实质自举 | 编译器、packer、recipe、authority 的正常作者和真实语义变化进入机器码，形成可观察的后继固定点 |
| CORE08 Core 覆盖 | 每个承诺的类型、操作、内存、模块与后端域都有正例和拒绝例，不以提高限额代替实现 |
| CORE09 目标平台 | 每个承诺平台完成来源到真实加载、ABI、任务输出、持久行为与清理的完整链，网络健康和对象生成分开记账 |

恢复语义尤其不能靠重试“刷绿”：原请求终态未知时保留 UNKNOWN，不换 key 自动重放；已 BOUND 也不等于完成；原 owner 的终态应在外层清理前实际观察。此前加入的只读 owner/lease 观察改善了诊断能力，但并不单独完成整个已安装 Worker 链。

安全结论同样需要单独验证。当前 security_sandboxed 仍为 false；进程隔离、资源上限、摘要和完整清理是具体机制，不能相加后直接称为对恶意程序的完整安全沙箱。系统应保持当前拒绝路径；本阶段优先完成同源实际链，再按明确威胁模型扩展覆盖，而不是先扩大能力宣告。

当前关键链已推进到新的 1900c038 来源：入口兼容、十四份正常输出、source72 与同源 61＋11 原流程；公开原件保管、构建／导出和原六阶段冷链依次接续。另一条联合来源已经包含完整 127 函数 Core 接入、主分支证明增量及 MCP 计数修复，正在补齐普通生产数据记录、builder、旧／新入口域及统一正常生成。此前各组件的成功与 27cf 冷链超时、独立安装重建 rc65 均保留原来源。九项总出口仍按其完整证据关闭。

---

## 前期失败与来源链原件

以下保留前期实际状态及其修复因果；本节的“当前／下一次”均属于相应历史观察，最新状态以上方冻结来源段为准。

已经完成正常包生成的上一份组合来源是 **cf0d361c**，完整树为 11,344 个文件、722,047,908 字节。正常 package 作者、原检查入口和 8 项控制分别实际耗时约 30.285、18.003、25.733 秒，外层约 94.460 秒，三份输出均来自正常作者并完成原字节核对。该来源自己的 **source52 已实际失败**：原 run 49617478916、attempt 1 的 52 项中，51 项通过、1 项 ERROR、零跳过，测试 owner 约 65.441 秒、返回 1、未超时；完整来源与 runner 前后不变，进程组终止及 ECHILD 检查通过。[1] [20]

固定 artifact 16918260695 的全部 12 个原成员已完整核读；原 12,282 字节 stderr 确认唯一错误来自 codec 阶段比较测试：它截去两个后续优化阶段，却继续进入新增第三阶段的严格 validator，因此被正确拒绝。生产校验器和原三项测试的全部断言保持不变；修复使比较两侧在同一阶段边界停止，并增加拒绝及恢复检查。新的正常包输入 **c5ba1b96** 有 11,342 个文件、709,247,002 字节，完整 Git 树与原未生成输入仅差这一个测试文件。两份旧生成数据去除后，reader 恢复未绑定模板，再由正常作者、原检查与 8 项控制取得这份来源自己的真实三份输出。其后原 52 项加新增 1 项的 source53 已通过，真实后续 61 次预种与 11 项正常准备也已通过；准备生成的新合同须进入自己的包构建，历史通过不迁移到新来源。[24] [25]

正常包第一次启动 run **49632388855** 在产品 job 创建前即被拒绝：jobs 与 artifacts 都为零，没有作者、检查或控制输出。已发现工作流把 `runner.temp` 放在不允许该上下文的 job-level env 中；官方上下文表确认这处配置违反，但没有取得服务器的原始 annotation，不能将推断写成读取过的错误正文。最窄修复将同一路径的设置移到首个 shell step，产品输入、观察器、检查和全部预算不变；仅连带更新工作流摘要与数据读取绑定。普通后继 **487d5e2d** 的真实新 run **49633842651** 已成功，原生成约 10.182 秒、原检查约 8.477 秒、8 项控制约 12.033 秒，零失败、零错误、零跳过，外层约 35.989 秒。实际产生的三份输出组成树 **d62ba5cb**：11,344 个文件、722,051,881 字节；完整 Git 元数据核对只有这三份正常输出发生变化。原 artifact 的 30 个成员与全部原件已独立完整读取；340 份历史缓冲区共 40,025,794 字节全部解码核对，恰好对应原 Git 基线中发生变化的全部旧端点。真实三份产物已固定为新提交 **1c4823c9**，单父为 c5ba；source53 已实际通过，旧失败仍完整保留。[32][27] [28]

当前 **1c4823c9** 的 source53 原 run **49637204289**、job **152874008168**、attempt 1 实际得到 **53 项通过、零跳过、返回 0、未超时**。测试 owner 约 58.980 秒，外层观察约 64.680 秒；完整 11,344 文件来源和 runner 前后不变，进程组终止与 ECHILD 均通过。固定 artifact **16925583879** 的 12 个原成员及完整 ZIP 均已读回并固定，原 RESULT 与原日志的 JSON 内容一致，11 项读取与原门谓词全部通过；7,282 字节 compact 日志行与 8,643 字节 pretty RESULT 的原字节并不相同。其后唯一正常 61/11 后继 **49641799235**、job **152890420155**、attempt 1 已实际成功，外层约 **101.033 秒**；61 次预种和 11 项正常准备全部返回 0，原 owner 终态与回收检查通过。固定原 ZIP 的 **344 个成员、51,923,628 展开字节**已完整核读。实际只生成一个合同文件，树从 d62ba5cb 变成 **1c8a5caf**；合同中的 1,912 项源码摘要全部对应实际 after 映射。[45] 同源 construct/export/cold/install 仍需各自原件。[34] [35]

原先待接的四项原生输入——macro policy 文档、discovery 的 Hepta 产物、cold archive 的 Hepta 产物、core_cli capabilities——现已由真实正常 native producer 更新到合同中。新合同全文 376,045 字节，Git blob 为 2fa1194c；它与旧合同的 JSON 差异严格只有这四项源码摘要。真实输出已固定为 **1c2a56cd**，单父为实际执行来源 1c4823；下一次正常 package 输入 **eef512b1** 只另行恢复原 reader 模板、移除两份旧生成数据，11,342 个文件、709,247,002 字节。没有手工补写生成合同或转授冷链资格。[45] [46]来源关系证明回答“这些输入从哪里来”，实际消费门回答“这些输入能否在原合同内工作”，两者都不可省。

## 依据与边界说明

下列链接固定到本轮实际源码或原证据；官方文档仅用于解释方法与平台边界，不给 Hepta 转授资格。四臂旧观测、最新 LAN 健康与尚未执行的最终来源门禁沿用本轮根审计账；没有据此新增执行结果。

[1]: https://github.com/TrillionniumFoundation/Hepta/blob/aab9eeec3e374069fc30a633a9d4eb36cb90d142/docs/audit/evidence/current-bound-source-38b4/v1/NORMAL_AUTHOR_INDEPENDENT_READBACK.json
[2]: https://github.com/TrillionniumFoundation/Hepta/blob/cf0d361cd56e951b539e84e526e4256bb25cac78/hepta/hia_routes.py
[3]: https://github.com/TrillionniumFoundation/Hepta/blob/94967acbec8e928eed4c39b09c8f0a4ae4b8dc06/docs/audit/plans/CORE_CLOSURE_PLAN_C703_38B4.json
[4]: https://github.com/TrillionniumFoundation/Hepta/blob/f2dc5ec7effe7ecbe2582095663c71f15a61e083/docs/audit/evidence/native-da664-full-cold-post-actions-38b4/journal-progress-v1/original/qualification.json
[5]: https://modelcontextprotocol.io/specification/2025-11-25/server/tools
[6]: https://github.com/TrillionniumFoundation/hepta-runtime/blob/ba08732ea9f948914baf799e7c4b7466d37a4514/docs/audit/evidence/runtime-pr475-catalog-docs-38b4/v1/deployment/DEPLOYMENT-BLOCKER.json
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

补充源码与原件：

- [最终来源与正常作者摘要](https://github.com/TrillionniumFoundation/Hepta/blob/aab9eeec3e374069fc30a633a9d4eb36cb90d142/docs/audit/evidence/current-bound-source-38b4/v1/SUMMARY.json)
- [公开 build API 与实际 profile](https://github.com/TrillionniumFoundation/Hepta/blob/cf0d361cd56e951b539e84e526e4256bb25cac78/hepta/hia_core_api.py)
- [NDU 当前能力声明](https://github.com/TrillionniumFoundation/Hepta/blob/cf0d361cd56e951b539e84e526e4256bb25cac78/hepta/hia_agent_macro_discovery.py)

[20]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/49617478916
[21]: https://github.com/TrillionniumFoundation/hepta-runtime/pull/474
[22]: https://github.com/TrillionniumFoundation/hepta-runtime/pull/475
[23]: https://github.com/TrillionniumFoundation/Hepta/blob/cf0d361cd56e951b539e84e526e4256bb25cac78/docs/HIA_AGENT_MACHINE_PLANS.md

[24]: https://github.com/TrillionniumFoundation/Hepta/commit/c5ba1b963bc6c0b993c4b0ed79591526fa154d94
[25]: evidence/final-common-source52-38b4/v1/ORIGINAL_STDERR.bin

[26]: https://github.com/TrillionniumFoundation/Hepta/blob/c5ba1b963bc6c0b993c4b0ed79591526fa154d94/docs/HIA_SELFHOST_CORE_SUPPORT.json

[27]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/49632388855
[28]: https://docs.github.com/en/actions/reference/workflows-and-actions/contexts#context-availability

[29]: https://github.com/TrillionniumFoundation/Hepta/blob/c5ba1b963bc6c0b993c4b0ed79591526fa154d94/docs/HIA_CORE_WORKSPACE_PIPELINE.md
[30]: https://github.com/TrillionniumFoundation/Hepta/blob/c5ba1b963bc6c0b993c4b0ed79591526fa154d94/docs/HIA_TYPED_SCALAR_MODULES_V1.md
[31]: https://github.com/TrillionniumFoundation/Hepta/blob/c5ba1b963bc6c0b993c4b0ed79591526fa154d94/tools/build_hia_core_workspace_pipeline.py
[32]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/49633842651

[33]: https://github.com/TrillionniumFoundation/Hepta/commit/1c4823c96d1223ced35020124fc4467e92bdf9c5

[34]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/49637204289
[35]: evidence/final-common-source53-38b4/v1/CLOUD_READBACK.json
[36]: https://github.com/TrillionniumFoundation/hepta-runtime/blob/9b02d31b5871cc57d2dd2fc80b5ef66a2ac9b4fb/docs/audit/evidence/runtime-pr475-postmerge-ci-38b4/v1/ORIGINAL_READBACK.json
[37]: https://github.com/TrillionniumFoundation/Hepta/blob/5ef51630f3f98dd47a089aa577f8b64ac66a8b2b/docs/audit/evidence/selected-core-named-ssa-38b4/current-package-source-v1/core-workspace-version-contract-001/REVIEW.md
[38]: evidence/archive-get-candidate-38b4/v1/README.md
[39]: https://github.com/TrillionniumFoundation/Hepta/blob/1c4823c96d1223ced35020124fc4467e92bdf9c5/tools/generate_hia_cold_master_common.py

[40]: https://github.com/TrillionniumFoundation/Hepta/blob/17e6240e010477e10588d5282b31332a7c03b0a0/docs/audit/evidence/selected-core-named-ssa-38b4/current-package-source-v1/scalar-multiobject-compiler-gap-001/REVIEW.md
[41]: https://github.com/TrillionniumFoundation/Hepta/blob/1c4823c96d1223ced35020124fc4467e92bdf9c5/docs/HIA_BORROWED_CFG_MODULES_V3.md
[42]: https://github.com/TrillionniumFoundation/Hepta/blob/1c4823c96d1223ced35020124fc4467e92bdf9c5/docs/HIA_SAFE_CORE_MACHINE_VALIDATION.md
[43]: https://github.com/TrillionniumFoundation/Hepta/blob/1c4823c96d1223ced35020124fc4467e92bdf9c5/docs/HIA_AGENT_PROOF_RESULTS.md
[44]: https://github.com/TrillionniumFoundation/Hepta/blob/1c4823c96d1223ced35020124fc4467e92bdf9c5/hepta/hia_scalar_call_validation.py
[45]: evidence/final-normal61-38b4/v1/ROOT_PREDICATE_REVIEW.json
[46]: https://github.com/TrillionniumFoundation/Hepta/commit/eef512b1173168e3dac589ffc03b816ce419d3df
[47]: https://github.com/TrillionniumFoundation/Hepta/blob/026c7965789575bd51d2daa52a24917ead583c40/docs/audit/evidence/selected-core-named-ssa-38b4/current-package-source-v1/current-admitted-projection-001/SUMMARY.json
[48]: https://github.com/TrillionniumFoundation/Hepta/blob/1c4823c96d1223ced35020124fc4467e92bdf9c5/hepta/hia_agent_service.py
[49]: evidence/archive-get-candidate-38b4/v1/render-admission/RESULT.json
[50]: https://github.com/TrillionniumFoundation/Hepta/blob/41c2c1c2e9a89eafcd96dc1ba512b691b64d2942/docs/audit/evidence/normal-after-native-prepare-38b4/v1/README.md
[51]: https://github.com/TrillionniumFoundation/Hepta/blob/1db154160c64e5050afbff53d081eb55c2e5bfde/docs/audit/evidence/native-archive-lz-branches-38b4/after-native-prepare-source53-original-v1/LOCAL_READBACK.json
[52]: https://github.com/TrillionniumFoundation/Hepta/blob/63397b02577b133b8264a1e2361f8c64e6df1f7e/docs/audit/evidence/selected-core-named-ssa-38b4/current-package-source-v1/current-admitted-projection-002/ORIGINAL_READBACK.json
[53]: evidence/archive-get-candidate-38b4/v1/native-emission/README.md

[54]: https://github.com/TrillionniumFoundation/Hepta/blob/9f7513a491766b1eff8784d01afc097e1f4a07e2/docs/audit/evidence/after-prepare-normal61-38b4/v1/root-peer/ROOT_REVIEW.json
[55]: https://github.com/TrillionniumFoundation/Hepta/blob/78b0b6035bfccd2d3eaf356631a55eb233c86a3a/docs/audit/evidence/selected-core-named-ssa-38b4/current-package-source-v1/current-budgeted-object-003/SUMMARY.json
[56]: https://github.com/TrillionniumFoundation/Hepta/blob/9f7513a491766b1eff8784d01afc097e1f4a07e2/docs/audit/evidence/current-budgeted-native-emission-38b4/readback/README.md
[57]: https://github.com/TrillionniumFoundation/Hepta/tree/6dea33ca316ead54d798c7f5e439bb59724ee1df/docs/audit/evidence/slot-status-catalog-successor-38b4/v1
[58]: https://github.com/TrillionniumFoundation/Hepta/blob/768fa462622ff255c081c6b78eaade478b3fe3e6/docs/audit/evidence/live-runtime-readback-38b4/v1/README.md
[59]: evidence/latest-main-selected-proof-38b4/v1/README.md

[60]: evidence/same-source-construct-export-38b4/v1/READBACK.json
[61]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/49697254040
[62]: evidence/slot-status-u64-38b4/v1/ROOT_SOURCE_PEER.json
[63]: https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49681523487
[64]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/49673185326

[65]: https://github.com/TrillionniumFoundation/Hepta/blob/f650e066e3dbb775e01d3b81c0577cf0b0b505eb/docs/audit/evidence/native-archive-lz-branches-38b4/coherent-source-full-cold-original-v1/root-peer/ROOT_REVIEW.json
[66]: https://github.com/TrillionniumFoundation/Hepta/blob/03e536c0a516e2202bfa357792c91f7df02d638f/docs/audit/evidence/selected-core-named-ssa-38b4/current-package-source-v1/current-budgeted-build-002/ORIGINALS_SUMMARY.md
[67]: https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49698183093
[68]: evidence/archive-get-component-38b4/v1/README.md
[69]: https://github.com/TrillionniumFoundation/Hepta/commit/573ee13e6b0a2034bbca493950f392168d099e7a

[70]: evidence/current-progress-38b4/v12/VM_WORD_PEER.json
[71]: https://github.com/TrillionniumFoundation/Hepta/commit/ccb39caca667f00c3341fa690e30bf916aec5529
[72]: https://github.com/TrillionniumFoundation/Hepta/commit/db06386adad8f64a6256f1a5b305a57c18973745
[73]: evidence/current-progress-38b4/v12/NDU_AUTHORITY_RESULT.json
[74]: evidence/current-progress-38b4/v12/RUNTIME_CONSUMER_VM.json
[75]: evidence/current-progress-38b4/v12/RUNTIME_ROLE_RESULT.json
[76]: evidence/current-progress-38b4/v12/CFG_BUILD_RESULT.json
[77]: evidence/current-progress-38b4/v12/LOOP_BUILD_RESULT.json
[78]: evidence/current-progress-38b4/v12/ORIGINALS_PARTS.json

[79]: evidence/current-progress-38b4/v13/COMBINED_SOURCE.json
[80]: https://github.com/TrillionniumFoundation/Hepta/commit/c840adaea83be06bb173d68d4375537665373b1f
[81]: evidence/current-progress-38b4/v13/PROGRESS_SUMMARY.json
[82]: evidence/current-progress-38b4/v13/FRESH61_ACTUAL_READBACK.json
[83]: evidence/current-progress-38b4/v13/PROGRESS_SUMMARY.json
[84]: evidence/current-progress-38b4/v13/CORE_BUILD_READBACK.json
[85]: https://github.com/TrillionniumFoundation/Hepta/commit/4fdd38ace8118b3042f70d48111c4281d2306d37
[86]: https://github.com/TrillionniumFoundation/Hepta/commit/47e6609d0df60ba7862f833e6908a290274ee57e
[87]: https://github.com/TrillionniumFoundation/Hepta/commit/6bd097287051236c7b55ef8d677e8c12521e14f5
[88]: evidence/current-progress-38b4/v13/PROGRESS_SUMMARY.json

[89]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/49727016006
[90]: https://github.com/TrillionniumFoundation/Hepta/blob/bf3da316b8c5680e214139ddc2d1b0341633e37c/docs/audit/evidence/current-base-ndu-38b4/v1/READBACK.json
[91]: https://github.com/TrillionniumFoundation/Hepta/commit/d2737841d0439ecd09e35100bcb9aba57dce01cd
[92]: evidence/current-progress-38b4/v14/NORMAL_PACKAGE_READBACK.json
[93]: evidence/current-progress-38b4/v14/CORE_COMPILATION_RESULT.json
[94]: evidence/current-progress-38b4/v14/CORE_ACTUAL_READBACK.json
[95]: evidence/current-progress-38b4/v14/NORMAL_PREPARE_003_RESULT.json
[96]: evidence/current-progress-38b4/v14/NORMAL_PREPARE_003_INNER_REPORT.json
[97]: evidence/current-progress-38b4/v14/NORMAL_PREPARE_METADATA_PEER.json
[98]: evidence/current-progress-38b4/v14/CORE_INTEGRATION_GAP.json
[99]: evidence/current-progress-38b4/v13/ORIGINALS_PARTS.json
[100]: https://github.com/TrillionniumFoundation/Hepta/blob/da884bcfd9a31b4c7be3620e85e07c6c66751d96/docs/audit/evidence/native-archive-lz-branches-38b4/current-base-ndu-puredata-peer-v1/compiler-generations/READBACK.json

[101]: https://github.com/TrillionniumFoundation/Hepta/tree/0ea8afcafbacdff46d787a976d7ca02cd1a92a63/docs/audit/evidence/current-base-ndu-selector-38b4/prepare-caller-fix-v1
[102]: https://github.com/TrillionniumFoundation/Hepta/blob/9c808f16f52b2150a679ad2eefa2b075b9f7d9d8/docs/audit/evidence/current-base-normal-generated-38b4/v1/READBACK.json
[103]: https://github.com/TrillionniumFoundation/Hepta/commit/1900c0382b5bd5a4fd4dc6d39f94f0c3a46b17b0
[104]: https://github.com/TrillionniumFoundation/Hepta/blob/3c7423b5d62d972df68b04b4522d175c8d141f69/docs/audit/evidence/native-archive-lz-branches-38b4/final-current-source72-original-v1/READBACK.json
[105]: https://github.com/TrillionniumFoundation/Hepta/commit/2df2a78f527c97c15e6457b3c6808b43708d1371
[106]: https://github.com/TrillionniumFoundation/Hepta/commit/0aad369614e3564cfa5d0ed646d549588750b893
[107]: https://github.com/TrillionniumFoundation/Hepta/tree/3024b8e1188d13bf93f00f747c108126359220dd/docs/audit/evidence/native-mcp-public-tool-counts-38b4/v1
[108]: https://github.com/TrillionniumFoundation/Hepta/commit/7e9b27d170fb0c8e653e0c9fa73d4b0b5994bdc5
[109]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/49740569038
[110]: https://github.com/TrillionniumFoundation/Hepta/blob/7e9b27d170fb0c8e653e0c9fa73d4b0b5994bdc5/hepta/hia_verified_simd_check.py
[111]: evidence/current-progress-38b4/v15/COMBINED_ORIGINAL_READBACK.json
