# Hepta / HIA 全仓架构审计与闭环进度

日期：2026-12-13，America/New_York。最新执行状态以本文“当前实际结果”及同目录机器可读审计记录为准。所有结果绑定明确源码；主线、候选分支、组件资格和完整产品资格分别记录。

## 核心结论

**HIA 已有独立低层语言、自有直接机器码后端和真实的有限自举。整套 core、普通交付、Worker 持久生命周期和全部目标平台尚未完成统一闭环。** Agent 可以成为优化决策的主体；形式化验证可以提供明确模型下的强保证；当前证据不能支持无条件绝对安全、全场景严格超过 Rust/C++ 或所有局域网设备通用。

**源码归属：** 本次当前冷自举与安装后重建来自冻结候选 `81635e24`，正常资产及构造后继为 `25c0909d`、`cf63b21d`；当前 Hepta `main` 为 `1f42d962`，Runtime `main` 为 `8da8ca25`。根核对的主线3,335文件中有201个 `.hepta`，候选11,025文件中有1,780个 `.hepta`；两者尚未完成语义整合。主线自己的CI通过记录与候选自举资格分别登记，不能合并宣告“main整套全HIA”。

| 用户问题 | 审计判断 |
| --- | --- |
| HIA 是不是独立语言？ | 是：有自有语法、类型、SSA、控制流、资源和效果规则，具有自有机器码生产路径。更准确的定位是带类型和资源约束的低层抽象汇编。 |
| 是否必须经过 C/Rust/LLVM 才能变成机器码？ | 已审直接后端不需要这条转译链；部分交付仍使用外部链接器，另有 HIA 原生 ELF 链接器。各路径须分别说明。 |
| 能否用 HIA 实现自身后端？ | 有限范围已经实际做到，并取得编译器固定点和修改源码后的因果控制。整个语言、作者工具、安装、Worker、恢复和退役仍有缺口。 |
| 是否适合通过 MCP/tools 让新 Agent 学习和使用？ | 适合，而且已有 11 个 HIA 工具及真实新上下文实验。MCP 是接入协议；完整 CLI/结构化 API 也能承担接入。 |
| 是否可以由上下文 Agent 完成优化？ | 可以把算法、布局、候选、显式机器计划和停止决策交给 Agent。语义检查、布局、ABI、编码、重定位和最终产物验证仍需确定性实现。 |
| NDU 能否优化 Agent 宏观行为？ | 原则上能；现有有限供应成本排序还没有证明这类收益。必须让策略影响搜索和预算决策，并比较完整任务成本。 |
| verifier 是否能保证绝对安全并全面超过 Rust？ | 不能给出无条件保证。可对特定组件和性质提供超出普通类型检查的证明，但当前没有全语言、检查器和系统栈的完整健全性证明。 |
| 汇编器是否已经能全局优化并全面超过 Rust/C++？ | 没有这项证据，也不存在对所有程序都严格更快的语言级保证。现有 leaf 微基准接近基线，未确认优势。 |
| 一套代码能否支持局域网所有设备和手机？ | 同一可移植 Core 可面向不同目标生成不同产物；已有有限 Mac/Android 真机证据。完整平台矩阵、手机应用、GPU/NPU 和全部部署路径仍未闭合。 |

## 当前实际结果

本节是当前状态；此前尝试和失败保留在[完整机器记录](HIA_ARCHITECTURE_AUDIT_20261213_38B4.json)及 Git 历史，不用旧版本的绿色结果替代后继验收。

观察：2026-12-14 01:09 EST / 06:09 UTC；两仓主线身份于06:08:14 UTC重新读取。

| 工作 | 当前事实 | 下一项实际门 |
| --- | --- | --- |
| 当前主线 | Hepta 为1f42d962，3,335文件、201个.hepta；Runtime为8da8ca25 | 候选11,025文件的整套原生来源尚未与主线统一；Runtime新增主线提交只是REA来源清单修正 |
| ARM平台修复 | PR1305已经合入；原合并检查的tree与实际main完全相同，source27/native92/formal15步骤成功，source659项通过 | 保留其限定平台范围；没有新增Windows或ARM实机交付资格 |
| 最终ELF单函数证明绑定 | b140的55项限定控制全部通过、0skip；11个保留Android函数各重新求解5个义务，原对象与Agent拒绝仍在 | PR1306与新主线有冲突；已审5处最窄并集补丁，正常再生成和新来源验收仍待完成 |
| A11当前构造器 | b3ab原76项来源控制及自己的368次原生调用通过；17项检查全真，2,209份实际来源capture，149.218秒 | 此结果只覆盖组件；不能替代ordinary全入口 |
| B8普通入口 | e66的80项来源控制通过；原1830+3秒ordinary运行超时，1832.716秒退出并完成清理，未产出完整业务结果 | 修复同一次操作中的重复根对象构造；原预算与物理检查保留，尚未重跑ordinary |
| NDU成本定位 | 原60秒上限诊断在26.295秒完成；根构造7.194秒，包含自身根的策略构造15.123秒；原源码前后未变 | 只支持“重复构造是具体开销”的判断，未解释超时全部成本，也未证明NDU宏观收益 |
| Runtime原0a18 | c703/all为142通过；default/all为151通过/1条既有无效fixture失败；其余两模式未运行 | 原20成员包及17个公开文件完整保留，不覆盖原失败 |
| Runtime修复9224 | 只修测试fixture；原四模式中的default/all、c703/all、default/no-default分别152、142、152项全部通过，无超时 | 第四种c703/no-default沿原作业运行；没有重新启动真实Worker或授予旧Worker升级资格 |
| 整仓源码整合 | 83处双方修改：44处文本可合并、38处文本冲突、1处删除/修改冲突；根已形成12份源码候选，并保存逐字原件 | AST通过不等于运行通过；Agent/service、工作流、authority与正常生成还需完成 |
| 既有冷自举与生命周期 | 81635原1889/1888冷域、发布安装重建和13产品资格保留；052有限Worker资格保留 | 旧9b5 EACCES原因未知、六条lease仍BOUND；当前整套交付、真实旧代升级与回收仍未闭合 |

原件与当前来源映射见[本次进度索引](evidence/root-review-20261214-0610-38b4/README.md)。[0a18原失败包](https://github.com/TrillionniumFoundation/hepta-runtime/tree/e047860f35a8c5fcbbff394adf141ec06d37ca46/docs/audit/evidence/runtime-retained-observation-0a18-20261214-38b4)保留完整前后来源清单、终态和日志。[B8原超时](https://github.com/TrillionniumFoundation/Hepta/tree/01f53c3254892e529f1754278361778993832f2d/docs/audit/evidence/current-ndu-consumer-b8-20261214-38b4)与[独立成本诊断](https://github.com/TrillionniumFoundation/Hepta/tree/19481defa291c7581ee25d74bc66879d743c318e/docs/audit/evidence/current-ndu-consumer-b8-20261214-38b4/source-cost-v1)分别登记。

**最终ELF验证的精确边界：** 新实现核对单个已证明函数的完整字节、文件/虚拟地址区间及其同一RX非可写PT_LOAD。它没有证明整个ELF的所有函数、loader、运行时映射或实际执行，更没有赋予新的执行权限。[55项原件](https://github.com/TrillionniumFoundation/Hepta/tree/13115327314962fb0f07993d9e808ce8fefc84ee/docs/audit/evidence/arm64-linked-function-b14014df)。

**整合选择：** 两套Agent契约由安装/构建时的固定配置选择，普通请求、环境变量和目标参数不能切换契约。主线扩展接口与原生c703接口各保留原有拒绝和来源检查。曾形成的整模块if/else拼接方案违反唯一顶层资源/公共接口约束，已标为不用于生产；正在完成逐函数的语义合并。12份根侧候选的38成员包保存了全部源码、差量及原始结果，包110,108字节、展开827,877字节；只做了AST检查，没有把它记成产品通过。

**来源与历史：** 原6446失败、0a18失败、A11首次owner丢失未知终态、B7普通失败和B8超时全部保留。主线已有borrowed-write/CFG能力及候选自举域各有界限；19个主线新增HIA文件尚未进入旧1889/1888域，须正常登记与取得匹配的新资格。原1GB级CI artifact仍只登记metadata和已读取日志，没有声称已读完整成员。此前详细状态见[04:26检查点](https://github.com/TrillionniumFoundation/Hepta/blob/32abd9bd138321d4d9bfbf3bd56e43adba797976/docs/audit/HIA_ARCHITECTURE_AUDIT_20261213_38B4_ZH.md)。

### 本次实际闭合的有限缺口

- **原stdin到真实Worker：** 052改用已经打开的原输入文件句柄捕获，真实MCP有限生命周期通过。根完整读取102,940字节最终报告及关键原终态；公开包306成员、24,376,860字节。根已读取32个公开文件并核对889,648字节压缩包哈希；全包解压成员验证由执行Agent完成，根没有把压缩包校验写成自己已逐成员解压。原8c7启动失败、旧BOUND及两个后继driver失败保留。[完整原件](https://github.com/TrillionniumFoundation/hepta-runtime/tree/5da872c91bfe414a3eae54f17f6619f081a1f005/docs/audit/evidence/runtime-core06-selected-worker-052-20261214-38b4)

- **当前1889冷自举：** 根完整核对260,558字节cold报告及60相位，原180+3秒限制不变；nested约87.215秒，报告wall约104.535秒。HIA/native源码域与Python作者职责仍分开登记，不能因此宣告全作者重写完成。[新cold原件](https://github.com/TrillionniumFoundation/Hepta/tree/1f43c0359987b1c0e2af33b81106f03e070f61a0/docs/audit/evidence/unified-runtime-1889-81635e24)

- **主进程退出不代表整个作业退出：** 已实际观察MainPID为0而原cgroup仍populated为1。消费者在此状态拒绝；清空后才让真实HIA账本把独立测试lease从2改为3、sequence从3改为4，完整proof摘要成为原receipt，其他权限仍为false。26项组件检查通过，原五条真实业务BOUND未变；这次26项组件运行自身不包含Rust调用者或真实业务Worker；后续b110两项已编译Rust控制单独登记。[候选及FD原件](https://github.com/TrillionniumFoundation/hepta-runtime/tree/2c93920165eedf4efb41f2637b3e7afbff3b5b5f/docs/audit/evidence/private-terminal-consumer-20261214-38b4)

- **当前来源的发布、安装与重建：** 根完整读取原六命令链、外层结果与终态记录，均为正常exit0；两次335,966,164字节包及205字节回执一致，完整11,025文件来源清单未变。根没有另行下载335MB包本体。随后正常七阶段生成13成员，原结果155.059秒；四资产后继25c090的全部1,112,223字节已根读回，其余native来源未改。[整链原件](https://github.com/TrillionniumFoundation/Hepta/tree/196edc3f0827a082a5c2aa84764a745c8b0619ab/docs/audit/evidence/unified-runtime-1889-81635e24/chain-terminal)、[正常产品原件](https://github.com/TrillionniumFoundation/Hepta/tree/b1cfed97f8d17a371995e5c3a329cd4bc7922afc/docs/audit/evidence/unified-runtime-1889-81635e24/canonical-publication)

- **原Owner到私有终态消费者的Rust接线：** b1107e3保留原OwnerLock和同一JobRecord，再核原请求、租约与完整终态证明；没有新增公开工具或自动GC权限。正常格式、REA生成及29项检查通过，静态独立review未发现新的权限扩张，其后原编译作业已完成，两项新增Rust控制通过、2,852项在筛选范围外；真实Worker消费资格仍未取得。69成员组件包已公开，根只对完整压缩字节与报告独立核验，逐成员解压核验由执行Agent完成。[源码、原控制和独立review](https://github.com/TrillionniumFoundation/hepta-runtime/tree/b1107e3427144a38c5a1904c3306fe66c1d1e03e/docs/audit/evidence/private-terminal-rust-20261214-38b4)

### 已经完成的实质修复与验证

- **直接后端与有限 ARM 路径：** leaf 原生生产器、关键词模块、六个 HIA ARM 对象生产组件及跨宿主证明接口修复已在共同来源 7e9761f6 取得实际生产与消费记录。两台真机分别执行 868 次，检查完整结果寄存器、保留寄存器、栈和实际加载字节。22 个原对象独立完成 110 个证明义务；该对象证明发生于那组消费者运行之后，不能改写成当时的执行前授权。两处旧摘要断言由 e2cd3324 修复后，原完整源码入口 20 条命令和 607 项主套通过。见[共同来源和原件](https://github.com/TrillionniumFoundation/Hepta/tree/c8460fae179b7a07296f4adaafd76394b62f242a/docs/audit/evidence/common-7e9761f6-native)、[手机消费者原件](https://github.com/TrillionniumFoundation/Hepta/tree/7be4bd6bd976c23dcbe489fdab5507696f7cf6d3/docs/audit/evidence/common-7e9761f6-android-retained)。

- **1888 输入的原生后继：** workspace v7 跨模块 enum 已加入实际 HIA owner。新来源 9edc26e5 完成 60 相位、19 类程序双编译器和 479,890 nodes 的冷链，B1=B2=B3、M1≠M2=M3≠B3；冷构建约 90.683 秒，保留原 180+3 秒限制。随后普通发布、安装、校验和安装源码重建五阶段通过，两个 335,935,663 字节 package 及回执相同。root 完整复核冷报告、发布原记录和有限消费者原件；大 package 本体未由 root 另行整包读取。见[冷链](https://github.com/TrillionniumFoundation/Hepta/tree/237e59f7e5e5e7996ed570a97036d3e8a2ec2918/docs/audit/evidence/core08-enum-1888-9edc26e5-7e59285f)、[发布与重建](https://github.com/TrillionniumFoundation/Hepta/tree/b1ef2b41c69e1f284205a07ce51e1d9a721efabb/docs/audit/evidence/core08-enum-1888-9edc26e5-7e59285f/post-release-continuation)。

- **正常 nominal 构建的来源边界：** 7e59285f 修复了把 Python/.S 作者输入错误要求属于 native 冷域的集成问题。HIA 输入仍由真实 cold 绑定，宿主作者另以干净 Git commit/tree/blob/mode 绑定，结束时再次核对。原 7 个消费者方法覆盖 5 个程序、5,120 次完整 RAX 和 13 类拒绝控制。root 对 194 个保留成员独立核对完整字节、ELF、加载文本、公式和高位输入。见[实际修复](https://github.com/TrillionniumFoundation/Hepta/commit/7e59285f92f4bb95f53f7fc2e26d3ed98dd2faf3)、[消费者原件](https://github.com/TrillionniumFoundation/Hepta/tree/0c6f6d3d212b7d2a8b5fc1e6efb9adad35f0cce7/docs/audit/evidence/core08-enum-1888-9edc26e5-7e59285f/retained-consumer)。

- **较早 1885 来源的默认分发：** 6e42e5e6 在 omitted 和 explicit-false 两配置完成完整默认构建、安装后自重建、wheel、实际 pip 和七组 CLI 对照；每组 native/reference 为 1/0。root 对公开 ZIP 全部 210 成员及完整来源清单复核。这个有限默认交付阻塞已经关闭；它不替代新 1888 来源、完整 Worker 或其他平台的门。见[完整原记录](https://github.com/TrillionniumFoundation/Hepta/tree/291b1beac3ec11856d297ea4d83b508ea41094f8/docs/audit/evidence/native-default-6e42e5e6)。

- **真实 MCP 业务与 Store 迁移：** c703 业务续接完成 39 次语义调用、11 路由；root 将全部 273 原件与 39 jobs、677 RPC、36 个原 deadline 关联。原 campaign 的 HOLD 和两次未决观察保留，未重置 owner 或预算。Store 迁移 ffe9860a 的实际 HIA 路径通过十表 122 行、61 个 artifact、请求重放/冲突、分页、租约、回滚和重启；root 独立核对全部 375 原件与 SQLite 原字节。未决 fixture 不是真实崩溃恢复，不能据此关闭完整 Worker 切换或持久退役。见[MCP 业务](https://github.com/TrillionniumFoundation/Hepta/tree/5f1b73f9f5139a49c9d31cdf05495b1de55595c6/docs/audit/evidence/core04-c703-native-business-continuation-20261213)、[Store 迁移](https://github.com/TrillionniumFoundation/Hepta/tree/a9d221722816a763d86213527511b31448223aec/docs/audit/evidence/core05-native-migration-consumer-20261213)。

- **Runtime 69d 的原官方门：** 原 audited run 通过 cold 11/11、语言 1,242/1,242、MCP/SSH/consumer 112 检查。原完整 Rust 的 exact-head 与 prospective-merge 两 job 各为 all-features 2,781 PASS/46 原 skip、no-default 2,736 PASS/34 原 skip，末端 release/control 通过。root 完整核对原日志和 237 个原件；其中十个 x86 执行进程有 1,030 行观测、4,120 次完整 RAX 和 50 项有界证明记录。八组 ARM 证明保有实际原终态和 40 个查询，但该组 ARM 目标执行为零。所选公开包未包含 x86 原查询文本，不能声称已重新读完这些文本。见[原 audited run](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49127404662)、[完整 Rust run](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49127404673)、[原件](https://github.com/TrillionniumFoundation/hepta-runtime/tree/a94c88c438e4dacea9fd80e36d0eb168f50e40e1/docs/audit/evidence/runtime69d-official-audited-20261213)。

### 本次新增的可核对结果

- **完整协议的已验证后继：** [4af1a081](https://github.com/TrillionniumFoundation/Hepta/commit/4af1a0814eb171ef727da438334d8d85398ec84d)在schema/canonical处理前对完整原wire输入作准入检查，并严格匹配原SDK描述跨度；实际HIA编译器产生session组件，原生packer与独立交付检查器产生9,910,821字节服务。23个服务角色保持原字节，session为明确新组件。配合[c5b689e7](https://github.com/TrillionniumFoundation/Hepta/commit/c5b689e7055b399ab6e65ffcbfc4be4409f13a24)的显式stdio单首BOM来源配置，在固定a041参照下完整1,146项全部通过，361.187秒，所有10个测试源和供应物前后不变。根独立读取全部案例输入203,211,289字节及stdout 61,975,067字节，核对8,022个输入/输出/配置文件并重算全部原判据；18处原wire顺序差异只在原允许的pipeline规则内作完整消息关联。原c703/历史framing配置的4项失败仍保持失败。完整8,070成员归档及每成员哈希见[证据目录](evidence/root-review-20261213-2320-38b4/whole-protocol/CAPSULE.json)。

- **BOM来源单独说明：** 单首BOM不是RFC要求所有接收方必须接受的语法。c5b保留历史默认配置，另以a041来源和既有00861引入行为登记显式配置；输入字节不变，正例必须完整初始化并成功ping。HTTP严格拒绝的既有策略不变。首次根数据observer错误要求这个已版本化reader的schema字节仍完全相同，先行失败；修正为核对唯一schema改动及完整逆变换后重读全部原案例，不重跑服务、不改变比较判据，原observer失败也公开保留。

- **持久状态的新实现：** [c50bb173](https://github.com/TrillionniumFoundation/Hepta/commit/c50bb173fc085b4591b9135aaa7b5134aebf1f61)提供HIA原生lease/退役状态转换与持久intent/snapshot协议；[ce8a38df](https://github.com/TrillionniumFoundation/Hepta/commit/ce8a38df1f242d2edd655f60a881c7651f010faf)提供固定operator配置下的私有helper。实现绑定完整subject/collection/worker inventory/authority，并保留原lease/body/job；UNKNOWN持续占用，helper只有bind/observe/fence，没有释放或删除入口。Python仍负责捕获、锁、文件I/O与执行边界；这不是整套host作者已经HIA化。真实中断控制覆盖进程退出与持久化边界，不等于断电或整机崩溃证明。

- **普通入口的具体开销修复：** [23ec3ab4](https://github.com/TrillionniumFoundation/Hepta/commit/23ec3ab4f31461977cb8694cd7d0b35c5c8d1692)已完成47源码控制和368实际native调用；后续组合的原900秒源码门仍超时，故继续定位真实重复构造。[6e711135](https://github.com/TrillionniumFoundation/Hepta/commit/6e7111358cf738a4cbae58d1a1c5573b5b7303e8)把同一同步bridge调用的四次load/三次predecessor reader构造收束为一个实际owner，每层原函数体、defaults、finally及物理验证都保留，无跨调用缓存。完整3条来源命令通过，59项测试、总146.175秒；原900秒不变，11,002文件前后映射一致。首次有限控制因原factory的future-annotations编译标志未纳入预期代码比较而零测试失败，修复完整编译来源后12项有限控制通过；两次原记录保留。A9只取得源码门资格；新的统一1889源码必须消费自己的cold/post与产品原件，再验收普通入口。

- **真实Worker新发现：** [8c7bb34](https://github.com/TrillionniumFoundation/hepta-runtime/commit/8c7bb34cee42b28335051320e52a2268f85e340f)已接入FrozenOwner与私有ledger。实际MCP测试在原生BOUND、私有租约和JobRecord持久化之后，因旧runner已把stdin移入文件而新entry仍读取request字段，在Worker启动前退出127；外层原1549f退出1且未超时。根独立确认原外层终态，完整读取原RESULT、BINARY-READY、子进程exit、8字节stderr和私有lease原件，并读到对应源码。后继052已修复真实文件句柄线路并取得上文有限生命周期资格；旧失败/占用仍保留，原请求未被重放。当前设计限定同一持久controller namespace；换目录后的任务继承另需协议。

- **旧45ce原件补齐：** root已经逐字核对[20a4bce7](https://github.com/TrillionniumFoundation/Hepta/commit/20a4bce73f36ce3b382f95822e6710037d40246d)的59个公开文件、46片完整archive及51个成员，确认原101/101/8/8目标测试与实际ELF来源。它的controller启动失败仍保持失败，不因归档完整而获得a041或新Worker资格。

## 一、独立语言与直接机器码后端

HIA 的独立性来自自己的语法、语义和执行映射。它具有 SSA 值、类型、控制流、资源与效果规则；指令可以表达比单条物理指令更抽象的操作。称为“智能化汇编语言”可以表达产品方向，工程说明应同时给出这些确切含义。

在已审 x86-64 直接路径中，HIA/Core 经检查后由自有编码器产生机器指令和 ELF 对象，不先转译到 C/Rust 再交给 LLVM。部分共享库交付调用 GNU ld；仓库另有 HIA 编写的静态和共享 ELF 链接组件。外部链接与直接机器码生成并不矛盾，但必须计入各自依赖和验证范围。

新增 scalar leaf 路径把显式机器计划交给 HIA 编写、由自举编译器构建的生产器，执行寄存器活跃性、计划政策、指令编码和对象生成。其源包含 21 个函数、243 个块、1,029 个操作。它限定纯 u8、单参数单结果、单块及显式 r8/r9/rdx 分配；不能当作所有 HIA 程序的通用寄存器分配器。[实际 HIA 源和接口](https://github.com/TrillionniumFoundation/Hepta/blob/1a55c26233c0585b39e415d06e4ab65b79831916/docs/HIA_AGENT_SELFHOST_SCALAR_LEAF_V1.md)。

“智能化”主要属于 Agent 的上下文推理、显式变换和反馈策略。处理器执行的仍是目标 ISA 机器码。仓库中保留 Python/Rust 作者、参考和验收工具，不会自行否定语言独立；同样，native 输入域没有 Python，也不会自行证明全仓所有职责已迁入 HIA。

## 二、自举与整套 core 闭环

需要分别验收三个问题：

| 层次 | 实际要求 | 当前范围 |
| --- | --- | --- |
| 编译器自举 | 从指定当前源产生后继，实际执行，并对源码变化作出对应变化 | 已有有限 cold 固定点、修改源见证和真实程序结果 |
| 后端实现归属 | 计划检查、编码、对象和必要链接职责由指定 HIA 实现承担 | 多条 x86/ARM 组件及实际消费者已有证据，范围受 profile 限制 |
| 全产品闭环 | 作者、普通构建、安装、自重建、Worker/MCP、持久状态、升级、恢复和退役整链完成 | 尚未整体闭合 |

B1=B2=B3 支持重复构建；修改源的 M1/M2/M3 支持源码因果关系。两者都不证明所有输入的编译正确性，也不能排除同源继承错误。多样化双重编译可以另外增强源码与二进制对应性，本轮没有实现 DDC。[DDC 原作者资料](https://dwheeler.com/trusting-trust/)。

经典 ac8 profile 的编译器曾有 125 函数、1,470 块、8,136 操作，接近 128/1,536/8,192 上限。关键词模块把语义编译器降到 7,737 操作，没有提高上限；相关机器映像反而增加 2,457 字节，因此不能把这项容量修复当成加速。较大原生分支已有 v96 等不同 profile，不能把经典上限当成所有实现的统一能力表。

较大分支实际具有以下能力，但“有源码或组件”与“完整当前产品验收”仍需区分：

| 能力 | 已实现的具体路径 | 尚不能推广的范围 |
| --- | --- | --- |
| 模块与复合类型 | 原生名称、别名、可见性、调用、依赖及有限 nominal/资源组合；本轮 v7 新增跨模块 enum | 泛型、任意资源 ABI、完整包系统、所有组合 |
| 对象和链接 | 多对象 ELF、strong/common/weak、BSS、COMMON、有限重定位、对象到共享库 | TLS、COMDAT、所有目标格式及通用动态链接 |
| ABI/FFI | 明确 SysV AMD64 标量和专用 buffer/u64 入口、部分 libc 导入 | 任意外部库、调用约定和资源签名 |
| 调用与资源 | 直接调用、循环、有限递归、owner、嵌套借用、CFG 能力连接、边界及字节序操作 | 一般终止、完整并发/异常/所有资源组合的健全性 |
| SIMD 与浮点 | 指定字节循环的 SSE2/AVX2/AVX512 候选及有限 binary64 转换 | 通用浮点/vector 类型、任意向量化和全程序优化 |
| 构建和服务 | 原生 bootstrap、source-build、release、wheel、CLI、Worker/MCP、Job/audit 路径 | 当前全部普通入口、完整服务生命周期、全部平台共同资格 |

来源包括[语言覆盖](https://github.com/TrillionniumFoundation/Hepta/blob/9edc26e5e1af676d639a956b95bd8268ebc9b9cd/docs/HIA_SELFHOST_LANGUAGE_COVERAGE.json)、[自举元数据](https://github.com/TrillionniumFoundation/Hepta/blob/9edc26e5e1af676d639a956b95bd8268ebc9b9cd/docs/HIA_NATIVE_SELFHOST_METADATA.json)、[ELF 链接范围](https://github.com/TrillionniumFoundation/Hepta/blob/9edc26e5e1af676d639a956b95bd8268ebc9b9cd/docs/HIA_NATIVE_ELF_LINKER.md)。

当前运行链正在从有限组件推进至真实入口：8c7把固定安装subject、原任务owner与原生lease账本接入Runtime，实际接线已到BOUND和JobRecord，但首个Worker被stdin文件/字段不一致阻断。完整选择切换、被认证终态、跨namespace继承、持久retirement与已安装release回收仍须单独完成；Store已有generation、slot和lease不自动解决这些缺口。

若目标明确包括“作者工具也全 HIA”，Python AST/Builder 的生成和再生成职责必须迁移或由已验证的 HIA 作者入口取代。删除 generator、删除参考实现或将资格字段写成 true 都不能完成这项迁移。独立测试工具可以继续以别的语言存在；它们是否属于用户要求删除的产品范围，应以真实执行和维护依赖判定，不能只按扩展名统计。

## 三、Agent 接入与 hepta-runtime

现有 11 个工具已经构成新 Agent 的学习和使用入口：

| 工具 | 职责 |
| --- | --- |
| hia_describe、hia_read | 发现语言、目标、能力、文法和已签发工件 |
| hia_artifact、hia_context | 保存不可变输入，建立原始上下文与预算 |
| hia_inspect、hia_candidate | 检查 Core，按精确基线提交候选 |
| hia_verify、hia_emit | 验证明确性质，使用选定生产器输出机器码 |
| hia_evaluate、hia_adopt、hia_rollback | 测量、按代次采用和回滚 |

[实际工具目录](https://github.com/TrillionniumFoundation/Hepta/blob/9edc26e5e1af676d639a956b95bd8268ebc9b9cd/docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json)与[MCP tools 规范](https://modelcontextprotocol.io/specification/2025-11-25/server/tools)说明了接口边界。Runtime 目前承担 MCP/进程桥接；HIA 原生 MCP 服务也已有实现候选。语言并不永久依赖 Rust Runtime，替代服务则必须通过完整协议、业务、持久化和恢复验收。

合理架构如下：

```mermaid
flowchart TD
  C["任务规格与设备能力"] --> A["Agent 提交 Core 和显式计划"]
  N["NDU 搜索与预算策略"] --> A
  A --> V["检查行为与资源约束"]
  V --> E["确定性后端：ISA、ABI、编码"]
  E --> B["最终产物与装载主体核对"]
  B --> R["原生运行、测量、代际采用"]
  R --> N
  R --> A
```

Agent 接入点覆盖完整工具链。仅给一个“输出机器码”工具，无法提供文法学习、行为验证、工作负载、成本、代次和失败恢复。发现资源需要准确公布版本、目标 ISA/ABI、支持范围、限制、最小可运行例子和结构化错误；生产器、验证器和执行者必须绑定同一主体。

已有一次独立新上下文实验：不预先提供 HIA 文法和程序，Agent 通过工具完成 ((x XOR 90)+17) mod 256，记录为 743 秒、53 次工具调用、一个候选、零重置。独立消费者检查全部 256 输入、五个证明义务及 1,024 次完整 RAX。它支持一个任务上的可学性，不证明所有 Agent 都能普遍掌握，也没有完整模型费用数据。[原实验](https://github.com/TrillionniumFoundation/Hepta/tree/4eb5d1242f49745f5bceb2134e2db5f189952478/docs/audit/evidence/fresh-agent-890-677)。

本会话对现有共享安装的只读 discovery 已确认可用；旧相同请求仍观察旧失败 owner，新明确请求得到自己的成功终态。共享安装仍是旧 profile，没有把新候选说成已经生产部署。[当前发现检查](evidence/current-hia-discovery-20261213/README.md)。

## 四、contextual AI native 优化

可以把优化的盈利性和搜索决策交给 Agent：算法替换、数据布局、循环调整、融合、向量化、寄存器分配、候选族和停止策略都可以作为显式提交。后端依据公开契约检查计划并编码，独立 verifier 检查最终产物，测量决定是否采用。

确定性降级、ABI、布局、重定位和指令编码仍然必要。称这些程序为“汇编器”不会自动消除转换风险。当前 A64 compact 路径也有公开的 MOVZ/MOVN 和寻址选择规则；它们是局部代码生成规则，并非每次都由 Agent 指定。如果要求所有局部选择也显式化，需要继续扩展 machine-plan 接口和检查器。[实际 compact profile](https://github.com/TrillionniumFoundation/Hepta/blob/9edc26e5e1af676d639a956b95bd8268ebc9b9cd/docs/HIA_AARCH64_COMPACT_PROFILE.md)。

完整正确性链必须覆盖三个不同关系：

1. 机器码实现提交的 Core。
2. 优化后的 Core 保留原程序需要的行为。
3. 原程序规格表达真实任务要求。

证明第一项不能推出后两项。I/O、并发、浮点和设备状态必须在相应模型中处理。源码公开和可复现构建有助于审计；LLVM 本身也开源，HIA 的优势应来自更明确的决策、验证与信任边界，而不是将所有其他工具链统称为不可审计黑盒。

## 五、NDU 宏观优化：当前设计限制与有效验收

NDU 有机会改进“优化哪个热点、搜索哪类方案、给多少预算、何时停止、何时复用已经绑定的证据、如何调度设备”。这类改进可能降低 Agent 任务总成本，也可能找到更快的代码；两种收益应分别记录。

当前实际宏观控制器接收最多 16 个调用方提供的计划。普通控制 ordinary_plan_selection 已枚举相同可行集合，按“剩余预测成本＋不确定度”取最小值，保留 incumbent 优先处理平局。[实际源码](https://github.com/TrillionniumFoundation/Hepta/blob/9edc26e5e1af676d639a956b95bd8268ebc9b9cd/hepta/hia_agent_macro_policy.py)。

对相同集合 S 和相同标量目标 c，普通控制选出 p*=argmin c(p)，任何从同一 S 选出的方案 p 都满足 c(p)≥c(p*)。这是有限已知目标上的结论，不证明成本预测准确，也不证明普通控制在未知搜索空间最优。它说明：单靠对这个已经完全披露的候选池再次排序，不能建立新的规划优势。不同实现的排序开销可以测量，但它与学习宏观搜索策略不同。

HIA 原生 evaluator、rank、full-cost 算术、账本和 evaluation 控制确实存在。原生化可以改变执行开销，却不会自动产生 learned macro dynamics、递归效用学习、可信外部观测或经济收益。现有代码仍保留相应 false/HOLD 边界。[原生 evaluator](https://github.com/TrillionniumFoundation/Hepta/blob/9edc26e5e1af676d639a956b95bd8268ebc9b9cd/hepta/hia_ndu_evaluator_native.py)、[发现与职责](https://github.com/TrillionniumFoundation/Hepta/blob/9edc26e5e1af676d639a956b95bd8268ebc9b9cd/hepta/hia_agent_macro_discovery.py)。

历史 64 对同池实验全部选相同候选，当时普通控制约 4.46 ms、旧 native bridge 约 938.92 ms；这是固定旧实现和共享宿主上的报告，不是本轮新 HIA evaluator 的性能测量。另一个四组八任务 provider campaign 的正确任务数为 Fixed/Greedy/Ordinary/NDU=2/7/6/7，完整比较仍 HOLD。不能把失败较早的便宜对照算成完成收益，也不能不断重复实验直至出现有利数字。历史原件的读取边界保留在完整审计 JSON。

下一步的有效实验必须让策略作用于搜索/预算/停止选择；冻结代表性任务、相同 Agent 身份、信息、原预算、成功标准和训练/保留集；保留全部失败、未决和原 provider usage。评价完整任务成功率和总成本，同时测量最终代码的真实执行收益。若 N 次使用带来的收益不能覆盖搜索、模型、证明、构建、测量、采用与失败/回滚的一次性成本，就没有该使用期的净收益。时间、能耗和费用必须使用预先声明的统一口径，未知值不能填零。

本轮调整工具调用顺序、将只读证据导出移到业务生命周期之后，确实恢复了原预算内的采用/回滚。它是此次审计设计的调度修复，没有 NDU 自动选择该策略的记录；不能计为 NDU 已证明的宏观收益或机器码加速。

## 六、形式化 verifier 与安全性

**可追求明确假设下的强保证；不能承诺脱离假设的绝对安全。**

当前有限机器验证的五类义务包括调用前提可满足、建模内存访问安全、ABI 状态保持、有限程序终止，以及返回/中止行为符合 Core。典型结果为一项 SAT 加四项反例查询 UNSAT；前提 SAT 用于排除不可满足假设造成的空证明。

ARM 对象 checker 的当前窄范围为单函数、单块、最多六个 u8/u32/u64 参数、单结果、最多 64 个 const/add.wrap/sub.wrap/mul.wrap。它依赖私有且有效的 576 字节栈范围、对齐 SP 和有效 LR，并明确 final_image_checked=false、loaded_image_checked=false。这份对象结论不能扩为最终映像和装载器证明。x86 的一些路径已有最终/实际装载字节检查，应按各自 profile 记录，不能相互替代。[ARM 对象格式与 checker](https://github.com/TrillionniumFoundation/Hepta/blob/7e9761f656f1ebb271f60927faa6514afbc70fcd/hepta/hia_arm64_object_validation.py)。

可信边界仍包括形式模型、检查器实现、求解器、调用者内存/生命周期前提、OS 和硬件。114 个 Lean kernel-checked 抽象定理没有自动证明 Python decoder、实际 emitter、全部链接装载和约 8,000 操作自举编译器都满足端到端精化。有限执行预算也不是一般终止证明；原生执行和 sealed memfd 本身不是完整沙箱。

| 比较维度 | 合理结论 |
| --- | --- |
| 内存/资源安全 | Rust 的类型借用约束与 HIA 的资源 checker 都有范围和外部责任；HIA 当前尚无全实现健全性证明。 |
| 指定功能正确性 | 某个 HIA 组件可取得超出普通 Rust 类型检查的功能证明，但只对明确规格和假设成立。 |
| 最终机器字节 | 独立产物检查能减少对代码生产器的信任；它把相应信任转移到模型和 checker。 |
| 全系统安全 | 还涉及依赖、并发、权限、部署、硬件和未建模行为，不能由一个对象证明推出。 |

公平比较应允许 Rust 使用 [Verus](https://verus-lang.github.io/verus/guide/) 或 [Kani](https://model-checking.github.io/kani/)。[CompCert](https://compcert.org/man/manual001.html)说明机器检验编译正确性的路线；[seL4 的证明假设](https://sel4.systems/Verification/assumptions.html)说明强验证仍有系统和硬件边界。

适合 HIA 的下一步是 proof-carrying code/translation validation：Agent 和后端提交候选，独立检查器确认语义关系与最终实际执行主体，执行前准入只接受覆盖所需性质的证据。已经静态证明的性质可以避免重复动态检查；未证明性质和动态环境前提仍须处理。[PCC 原始项目](https://www.cs.cmu.edu/~fox/pcc.html)。

要进一步缩小风险，需要实际 decoder/语义模型对应、checker 健全性、Core 变换关系、链接/装载组合，以及精确规定的并发和外部效果模型。这些是实质研究与工程工作，不能用更多 PASS 数量替代。

## 七、能否超过 Rust/C++ 的性能

特定算法、布局和热点可以超过特定 Rust/C++ 实现。对已经产生相同最优指令序列的程序，语言名称无法再提供严格优势，因此“所有程序和设备都更快”不适合作为可关闭的工程门。

历史固定调用协议的测量如下，不能改标为当前候选的新性能资格：

| 路径 | 中位时间/调用 | 观察 |
| --- | ---: | --- |
| canonical add | 约 3.015 ns | 耗时约为基线的 2.01 倍 |
| canonical mul | 约 2.838 ns | 耗时约为基线的 1.87 倍 |
| 显式 leaf v1 | 约 1.520 ns | 接近基线，未确认优势 |
| 显式 leaf v2 | 约 1.521 ns | 接近基线，未确认优势 |

该实验固定在 c9f3ca80，使用 GCC 15.2 -O3/LTO、rustc 1.100 优化/LTO，31 配对轮、每轮每变体 200 万调用。leaf 对两个基线的 95% 比值区间均包含 1。HIA 还检查完整 RAX 零扩展，C/Rust 的窄 u8 ABI 未要求相同高位保证，下一轮需统一这一点。[原微基准](https://github.com/TrillionniumFoundation/Hepta/tree/25c565627d74893583af8048899df6dd1330dd0a/docs/evidence/hia-audit-20261211/leaf-affine)。

宿主未独占、频率未受控；这个外部函数调用实验没有覆盖整程序内存、SIMD、并发、I/O、模型搜索、证明和部署成本。文件更小也不等于运行更快。本轮部分业务的 artifact_bytes 是 13,168→13,168，另一次是 17,168→13,072；它们均不构成 NDU 因果收益或通用性能优势。

下一阶段应按实际目标、ABI、正确性、工作负载和固定基线比较，保留编译器版本及优化标志、预热与顺序、失败样本、置信区间和端到端成本。禁止把局部胜出扩写成全语言优势。

## 八、跨平台与手机

“一份源码”应定义为可移植 Core 加目标相关适配，在每台设备选择 ISA、ABI、对象格式和系统接口，生成适合它的产物。局域网负责发现、传输和协作；远程调用能力与本机原生执行能力需要分别验收。

| 目标 | 已有证据 | 未关闭范围 |
| --- | --- | --- |
| Linux x86-64 | 直接机器码、有限自举、发布重建、MCP 业务及多个真实生命周期 | 当前统一来源的普通整门、完整产品闭环和生产升级 |
| macOS ARM64 | 有限对象与真实执行；对象 checker；另有 Darwin 自举/Mach-O 组件记录 | 当前同源整套 cold、普通安装、全 ABI/语言和 Worker/MCP |
| Android ARM64 | 有限 Core 实机执行；部分编译器/packer 自举记录 | 当前整套运行时、应用/JNI、权限、后台服务与手机交付 |
| Linux AArch64 | 较宽直接对象路径和 QEMU 用例 | 宽 profile 物理设备及完整发布资格 |
| Windows | 有部分宿主 helper 路径 | PE/COFF、Win64 ABI、装载、异常、系统接口及整链 |
| iOS | 本报告没有绑定的整套交付资格 | iOS 应用封装、签名、运行限制与真实设备验收 |
| GPU / Hexagon NPU | CPU 对象资格无法覆盖 | 设备图/指令表示、驱动或 SDK、调度、执行和验证 |

最新共同来源 7e 的 Mac/Android 各 868 次调用共有 1,736 次，检查了 X0、x18、x19–x29、SP、对象/链接函数与 live bytes。Mac 观察到 RX 映射，Android 未观察实际映射权限；不能把 ELF 声明当成运行时权限实测。历史更早三平台记录有 2,604 次调用，属于不同来源，不与新结果合并成同源资格。

Android 的 ARM64 ABI 和平台保留寄存器需要专门适配；macOS 对象消费也不能代表 iOS 安装成功。[Android 官方 ABI](https://developer.android.com/ndk/guides/abis)。手机 CPU 本机编译/执行、手机 Agent 操作应用、GPU/NPU 模型推理是三条不同交付链，不能由一个有限整数函数实验同时宣布完成。

## 九、下一步实施与退出条件

完整计划在[core 闭环计划](plans/CORE_CLOSURE_PLAN_C703_38B4.md)。当前工作的先后关系依据真实依赖安排；已经通过的原门只在来源改变或存在具体未决风险时重做。

| 优先级 | 工作 | 可验收的结束条件 |
| --- | --- | --- |
| P0 | 完成当前NDU工厂与普通准备入口 | 既有单initializer与物理检查保留；修正独立工厂选择后，自己的源门、368实际调用和原1,830+3秒普通入口通过，不能转授旧物理回执 |
| 已闭合的限定门 | 4af1 / c5b / a041完整外层协议 | 原1,146项完整通过并公开全部原件；新1889产品若改变实际主体，须取得自己的相应协议资格，不能借用本结果 |
| P0 | 统一新来源与正常交付 | 合并已经核对的源码职责；按真实 authority 判断哪些门需重做，不把1885或1888物理回执移给新的1889来源；默认两配置、安装后自重建和所需接口各有原结果 |
| P1 | 实际 Worker 迁移 | 持久选择记录驱动真实启动；旧 lease 固定原代，新请求用新代；原 request owner、deadline、UNKNOWN 状态和 rollback 前提跨重启一致 |
| P1 | 持久 retirement/回收 | 退役意图、代次与真实资源身份持久化；在 lease 和回滚引用等条件满足后回收；不把旧 fd/句柄数值带入重启后的重试；真实中断/恢复结果保留 |
| P1 | 作者与维护闭环 | 明确所有语义作者、构建治理和必要宿主责任，用实际 HIA 路径完成自身修改、构建、发布和再构建 |
| P1 | 扩展证明闭环 | 行为变换、最终字节和实际装载主体相连；逐项扩大模型及 checker 健全性，始终保留假设 |
| P1 | 确定平台矩阵 | 对指定 Linux/macOS/Android 等目标完成同源生产、真实设备、普通安装、生命周期和回滚；GPU/NPU 单独立项验收 |
| P2 | NDU 宏观净收益 | 策略真正影响搜索/预算；同 Agent/信息/原预算、保留集、真实 provider 成本、全部失败及任务结果完成比较 |

没有将“绝对安全”“所有程序严格更快”“任意设备无条件兼容”伪装成可由有限测试关闭的 blocker。对应可实施目标是：明确目标矩阵、明确语义与系统假设、明确任务和性能阈值，并对其取得完整证据。

## 十、审计覆盖与记录规则

本轮覆盖两仓的源码树、主要语言/后端/证明/Agent/Store/构建与交付入口、关联分支、实际运行和官方 CI。已核对的9ed较大原生来源有10,992个跟踪文件；81635、cf63和A11生产来源有11,025个，B7消费者有11,027个；Runtime0a18有5,438个，均分别保留实际来源清单；root 取得未截断的完整 Git 路径/blob/mode 树，并对关键实现及相关原件做完整读取和独立复核。多次实际门还保存全仓源码前后清单。**这些不等于逐行人工审完所有历史分支、逐个重新下载全仓所有大文件或完成全仓形式化证明。**

完整 SHA/Git 清单证明来源与变化范围；测试证明所列输入和条件下的结果；形式证明只覆盖其模型、主体和假设。原始失败、未知终态、未执行项目和原 skip 均保留。编写验证器、读取证据、原生执行、官方 CI 和生产部署分别记录。

先前完整叙述可在[d76c227e 历史检查点](https://github.com/TrillionniumFoundation/Hepta/blob/d76c227ee22ac93795daebf8e3a303ade6502738/docs/audit/HIA_ARCHITECTURE_AUDIT_20261213_38B4_ZH.md)查看；当前机器记录保留来源、原作业、公开证据、失败与剩余条件。本文没有创建每小时续研任务，也没有把排程或未观察的持续运行计作完成。
