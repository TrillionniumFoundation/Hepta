# HIA 当前判断、已经实现的能力与下一段工程目标

这是第20次证据快照。**HIA是独立的、带类型与资源约束的抽象汇编语言，已有直接机器码后端；有限Core的后端已有HIA实现和有界自举。** 三个当前有限交付blocker仍未全部闭合。本轮已修复作者输出清单与两份Worker DAG容量问题，全新来源的完整作者在原1200秒门限内实际通过；Runtime的Rust42后继完成输入准入，但首个编译/列举阶段耗尽原1800秒资格预算，实际0/42。105项来源验证的夹具后继也再次耗尽原300秒预算，65项完成、第66项开始，后续组与绑定尚未执行。 MCP目录路径与HTTP失败传播缺陷也已修复并有本地控制，真实匹配Runtime/Worker外部联调仍待完成。完整结果见[第20次更新](AUDIT-UPDATE-v20.zh-CN.md)、[逐项账本](BLOCKERS.json)和[原件索引](INDEX.json)。

## 1. HIA 是独立语言，也已有直接机器码后端

HIA 具备自己的语法、版本化 Core、类型与资源语义、控制流、校验器和目标后端。Linux x86-64 路径能直接生成机器指令及 ELF，并存在用 HIA 编写的有界自举编译器。因此，“它只是一层提示词或者 Python 包装”不符合已经核到的实现和执行证据。更精确的分类是**具有类型和资源约束、面向 Agent 操作的抽象汇编语言**。它不像传统 ISA 汇编那样要求每条源指令只对应一条硬件指令。借用、复合值、内部调用等语义仍需要展开、布局和编码。[源码与原始审计](AUDIT.zh-CN.md#3-独立语言和智能化汇编的实质)

“智能化”描述的是谁提出程序和优化方案、如何利用上下文，以及接口如何支持验证和反馈。它并不使程序语义由模型的临时判断决定。一个合格入口必须告诉新 Agent：当前语法版本是什么，支持哪些类型和操作，目标是什么，哪些资源和 ABI 形状会被拒绝，以及怎样取得可核验的构建结果。

直接机器码后端确实是必要部件，但 Agent 的接入应覆盖整个闭环：发现语言、读取上下文、提出候选、验证、发码、测量、采用和回滚。只暴露一个“把文本变成 ELF”的调用，不能完成这些职责。

## 2. 有限 Core 的后端已由 HIA 实现；当前缺口是新能力的产品闭环

前期复核已纠正较早报告的一处范围判断：**当前有限 Core 已有由 HIA 实现的解析、类型与资源检查、控制流检查、x86-64 编码、重定位和 ELF 对象写入**，并已有有界自举固定点、修改传播、恢复和拒绝实测。不能因为支持表中的 general_core_checker 或 general_object_linking 对更一般输入仍写未实现，就反推现有 primitive Core 检查器或整个后端不存在。[有限 Core 逐阶段源码复核](finite-core/FINITE-CORE-CLOSURE.zh-CN.md)

默认发行的判断也已按实际调用链纠正：当前普通 PEP 517 wheel 选择原生 command/Worker；Python import API 和 emitter 属于显式 reference 路径。Python 构建兼容入口、开发作者和观察器仍存在，但它们不等于默认目标程序必须经过 Python 发码器。必须沿具体调用链判断语义、发码、文件与进程调度分别由谁负责。[44份完整源码与12份执行原件清单](finite-core/AUDIT-INPUTS.json)

因此，用户所说“自行写自己的后端整套 core”，对仓库已经声明的**有限 Linux x86-64 Core**，实现和有界自举已有实质基础；对“包含本轮全部新增工作区能力、可从同一冻结源码构建、安装、重建并经 Agent/Runtime 使用”的产品，尚未全部闭合。这两个判断可以同时成立。

| 当前有限合同 | 已核到的边界 |
| --- | --- |
| 输入与语义 | 明确版本的 assembly / primitive Core；54个操作码名称是版本并集，不能当作所有签名组合的覆盖 |
| 编译容量 | 128函数、1536总块、8192操作；输入、输出与workspace各1 MiB；本轮没有提高这些上限 |
| 编译器自身 | 已冻结 selfhost.hepta 的词法清单为127函数、1514块、8144非终结指令、474309字节；这份清单不是新增执行证明 |
| 公开 ABI | 0–16个非unit标量参数，最多一个标量或unit结果；内部资源与借用不会自动成为公共ABI |
| 对象和链接 | 受限 ELF64 ET_REL / ET_DYN；当前资源产物仍使用固定 calloc/free 合同 |
| 平台及信任边界 | Linux x86-64 / SysV AMD64；分配器、loader、内核、硬件和机械适配层仍需明确列入边界 |

枚举、任意泛型、无限资源组合、通用对象链接和任意平台，不应自动加入当前有限 Core 自举的验收条件。只有明确扩大了产品合同，才要求相应能力。这里也不能把单个 ELF、完全不含任何宿主辅助代码、有限 Core 自举和全输入正确性证明当成同一个条件。[范围与剩余工作](finite-core/FINITE-CORE-CLOSURE.zh-CN.md#5-真实剩余项按关闭目标的价值排序)

本轮的工作区扩展已有以下实际进展：

| 版本 | 新能力 | 实际结果与归属 |
| --- | --- | --- |
| v3 | 无环嵌套record、完整字段图和名义身份 | 209方法；真实三模块main(42)=42 |
| v4 | 有界资源record、所有者和借用约束 | 259方法；资源程序及编译前拒绝 |
| v5 | 从原参数或精确嵌套借用字段返回借用 | 319方法；返回借用机器码程序及两项拒绝；完整归档独立复核 |
| v6 | 跨模块chain，以及含chain的有限非泛型record | 362不同方法、零跳过，58.460937秒；独立机器码调用8.006952秒，两个所有权错误在目标编译前拒绝 |

v6源码已发布为[5be2d4a](https://github.com/TrillionniumFoundation/Hepta/commit/5be2d4a900361ede2589b77ce13b9c21c0f354d2)，树542f38c0e18eb2deddb3bb774bad2fd3f5d92e89，唯一父提交a5669cc；14个新文件，全树9386文件、607641566字节。旧319方法保留各自旧版本的owner，新v6组43方法，因此不能说362项全部覆盖新v6 owner。新增34份工作区向量包括7接受、18精确nominal拒绝、5类型拒绝和4 framing拒绝。[原362结果](typed-chain-v6/native362/RESULT.json)

实际机器码链是原始typed JSON→HIA framing与身份检查→HIA materialization→完整原生nominal→HIA entry projection→HIA primitive admission→原生frontend/B3/linker→main(42)=42。两个负例分别拒绝已消费chain owner的使用，以及活跃read loan期间释放owner。当前仍只沿用原来的标量接口；一次调用不构成全输入功能证明。[执行原件](typed-chain-v6/e2e-v2/EXECUTION-RESULT.json)；[拒绝原件](typed-chain-v6/e2e-v2/pipeline/CHAIN-REFUSAL-RESULT.json)

第一轮E2E确实失败，原因是观察器把依赖库符号查找范围当成该ELF自己定义的export范围。第二轮改为核查同一已绑定ELF的自身动态定义符号；两轮目标机器码完全相同。原失败保留。主审已完整独立复读362组件归档的2307成员和E2E归档的505成员，包含完整编译缓冲、实际机器产物、原始诊断及第一轮失败。[组件全件复核](typed-chain-v6/full362/CHAIN362-ACTUAL-ROOT-RESULT-v1.json)；[E2E全件复核](typed-chain-v6/e2e-full/CHAIN-E2E-ACTUAL-ROOT-RESULT-v1.json)

本次已实现并实际验证单个原生coordinator：复用六个HIA语义image及完整nominal程序，形成7615015字节的开发版ELF。51项不同方法全部通过，包含39次真正的协调器进程调用、4次原生packer拒绝和8项来源/布局/契约控制；旧34份工作区向量和17项新控制各自保留。真实子进程的pidfd失败和30秒绝对deadline均经过执行，外层没有代替内部完成成功收尾。第一轮的测试夹具fd假设失败保留，第二轮仅调整子进程fd布局，父进程fd3未被替换。[51项完整主结果](typed-native-coordinator/native51-v2/RESULT.json)；[原方法流](typed-native-coordinator/native51-v2/02-native-coordinator-cases.stderr)

单coordinator后的实际功能链也已通过：原始typed JSON由一个原生入口处理，继续经过原生frontend/B3/linker，最后main(42)=42；两个所有权/借用错误仍在目标编译前精确拒绝。整轮8.324099/300秒，四阶段及5个外层严格owner全部正常收束，完整9395文件来源、环境和既有产物前后相等。这是新增组件功能证据，还不是匹配cold、正式安装或Worker资格；机械OS适配层仍是明确的TCB，也没有声称记录到内部nominal stdin或七份独立阶段receipt。[单协调器E2E](typed-native-coordinator/e2e-v1/RESULT.json)；[实际程序调用](typed-native-coordinator/e2e-v1/EXECUTION-RESULT.json)

正式发布侧已新增用HIA写的canonical JSON清单生成器，26项实际原生控制全部通过；发布DAG捕获38项原生来源、双编译11份HIA输入、全字节核对完整ELF，再产生可执行文件及两份清单。原35阶段/152产物条目原样保留，新增第36阶段后为155产物。四份发布/安装owner与DAG代码已实际原生编译成功，140项注册与导入计划控制通过。完整DAG、同一来源cold、安装后重建及v6 Worker仍需要实际执行；新增目录不是这些门禁已经通过的证据。[发布作者及原生控制检查点](typed-native-coordinator/release-author-v3/RELEASE-AUTHOR-CHECKPOINT-v3.tar.xz)

宿主包的来源资源缺口已经修复：资源并集从384项变为397项，原条目保留，补齐此前缺少的11项原生来源及两份v6说明。4项实际setuptools构建控制通过；独立数据检查实际确认38项生产来源全部在内。这个结果仍需最终wheel的真实安装验收，不能用声明列表替代实际包内容。[397项实际资源检查](typed-native-coordinator/release-author-v4/RESOURCE-CLOSURE-RESULT.json)

随后发现第二个真实安装问题：生产coordinator的布局检查导入了wheel不包含的`tools`模块。已将严格ELF布局与适配器绑定检查收拢到安装包内，原176字节ELF头及完整`.S`来源身份保持精确绑定，未增加宿主HIA解析或发码。旧版本在同一隔离环境实际报缺模块；修复版10项隔离布局控制和2项仓库回归方法通过，覆盖布局/角色篡改及已加载来源变化的拒绝。这里使用的是实际来源绑定加合成布局夹具，尚不等于完整wheel或生产构造器通过。[安装修复与10项控制](typed-native-coordinator/installed-layout-v5-r2/HOST10-RESULT.json)；[2项安装回归](typed-native-coordinator/installed-layout-v5-r2/REPOSITORY-HOST2-RESULT.json)

另一条来源修复已发布[S6：4eb0ef0](https://github.com/TrillionniumFoundation/Hepta/commit/4eb0ef02608b1c0bb5fb8069da6ed39d317eb8d2)，树4713bf94d2d44a323e34d446aff605441c85f210，唯一父提交F5。完整来源9375文件，109项改动；当前123组件和58项历史关系组件已实际通过，完整源码与Git对象已独立复核。S6含typed-v3/Agent接线，尚不含v4–v6；不能将两条开发分支的资格互借。[来源原件复核](S6-native1918/source/ROOT-COMPLETE-REVIEW-v1.json)

S6原15项自举流程第三次实际通过：唯一作业1a25ba73c73-e37d-23cbd，715.150019/1200秒，15阶段与17个严格owner全部通过，完整9375文件/604665602字节来源前后相等。修复保持Git维护启用并让其前台完成，同时在独立准备阶段完整物化所需旧Git对象；没有增加原1200秒或放松收尾条件。第一轮4个脱离后代导致失败、第二轮阶段00耗时829秒后整轮触及1200秒的失败，均保留。[第三轮完整结果](backend-S6-native15-v3/terminal/RESULT.json)；[前两轮及准备记录](AUDIT-UPDATE-v17.zh-CN.md#一s6原15阶段已实际闭合)

通过后已真实组装并私有冻结F6：63556a782010db777c3eca52e8484701366f7348，树ea319e286ff3cd5c87820136606ae92d5346ce2f，唯一父S6；13项原生交付物中4个路径变化。raw commit已经独立核对Git对象散列。该派生结果保持自身来源，不能把S6通过继承成F6、v6合流版或整个Worker的cold资格。[实际冻结结果](backend-F6/private-freeze-v1/COMMIT-RESULT.json)；[原commit字节](backend-F6/private-freeze-v1/COMMIT.raw)

F6原raw提交的三次普通Git传输均未完成：ROG原180秒尝试、本地缺用户名凭据，以及随后ROG缺密码凭据的尝试均保留。最终通过已授权的GitHub接口发布了**明确不同raw身份、相同完整源码树**的[F6-API：85d684b](https://github.com/TrillionniumFoundation/Hepta/commit/85d684b9f79759e60050225c2cac343f2572b519)，唯一父仍是S6。主审独立重算9375文件的完整树、完整核对4份变化正文及公开读回；没有把63556a的raw身份改写成85d684b。发布缺口已按这份新提交闭合，产品资格没有因此继承。[同树新提交公开读回](backend-F6/API-publication-v1/PUBLICATION-READBACK.json)；[S6/F6完整原件复核](backend-S6-F6-full-originals-v1/ROOT-COMPLETE-ARCHIVE-REVIEW.json)

以F6实际派生结果为基础，合入typed40、协调器、发行和Agent接线后，目录及五份HIA schema已经实际生成成功：3条作者命令、95项不同schema/夹具检查、5个严格owner全部通过，完整9439来源的末态逻辑树为`ab5522ea4e99aa282c3868a09b43eb7fb7a1f3b3`。生成目录完整字节与Runtime v6目录一致。最紧的`agent_schema.hepta`为122函数、1524块、6016条赋值指令，仍在原128/1536/8192容量内，但只有12块余量；词法计数不是原生编译通过。这份9439文件历史作者之后，最新安装修复和1926来源选择已合入新的9445文件来源；其后第三轮已完成原生生成与末核，冻结及完整产品验收继续见下文。[生成原件与全归档独立复核](integrated-source/catalog-schema-complete-v1/ROOT-COMPLETE-ARCHIVE-REVIEW.json)


新的完整准备实际通过：9445文件、610833613字节，逻辑树`e5da338f4c5338b5adf3a507424ff8db9cdff825`；准备38.016314/900秒，之后11项宿主方法16.964959/300秒通过。原生作者的61次预生成调用和14项完整生成步骤均返回0，54项source-builder方法通过，但外层在133.132118/1200秒发现未声明的来源变更并判失败。没有取得原作者完整末态来源封存，因此不能宣布NativeSupport产品生成闭合。[准备原件](integrated-source/coordinator-native-source-author-v1/PREPARE.RESULT.json)；[宿主11项](integrated-source/coordinator-native-source-author-v1/HOST.RESULT.json)；[原作者失败](integrated-source/coordinator-native-source-author-v1/AUTHOR.RESULT.json)

随后独立只读诊断两次完整读取9445文件，确认无新增或删除文件、26处内容变化、112处内容不变的物理重写。超出原内容允许集合的两处是`docs/HIA_WORKER_MANIFEST_CURRENT_RECORDS.json`和`examples/hia_bootstrap/cold_report_admit.hepta`。随后已完成每条变更与原生成器实际输出的绑定，并形成严格区分内容变化和仅物理重写的新观察器；不能因生成步骤返回0就重分类原失败，也不能直接在已变动来源上重跑冒充新的完整生成。[完整变化清单](integrated-source/coordinator-native-source-author-v1/failure-observation-v1/CHANGED.json)；[只读诊断结果](integrated-source/coordinator-native-source-author-v1/failure-observation-v1/RESULT.json)

### 本轮生成阻断的实际修复

第19次的作者失败保留为失败。随后对完整生成器输出建立138条来源关系，只补入两项合法内容输出和五项必须保持内容不变的物理重写。新观察器在全新来源上继续执行后，又实际发现协议01/02的两份Worker DAG各为1539块，超过原1536块限制；这次容量失败也完整保留。[完整输出来源](integrated-source/coordinator-native-source-author-v2/WRITE-PROVENANCE.json)；[第二轮容量原件](integrated-source/coordinator-native-source-author-v2/CAPACITY-OBSERVATIONS.json)

实际修复只改已有生成器的一处条件，让协议01/02也使用已经用于03的固定header紧凑展开。没有增加编译器容量：两份DAG现均为81函数、1503块、7518条赋值、443263字节；03的完整来源及assembly字节不变，仍为1533块。完整反向变换、其他函数等价及实际只读生成观察均通过。这里证明的是这处有限生成变换及原容量检查，不能扩张为任意程序全局优化或原生执行资格。[最小修改](integrated-source/worker-protocol-dag-capacity-v1/GENERATOR.MINIMAL.diff)；[实际生成观察](integrated-source/worker-protocol-dag-capacity-v1/RESULT.json)

第三轮从原始来源重新准备，9445文件、610833594字节；准备42.860393/900秒、11项宿主检查20.145984/300秒、完整作者115.192836/1200秒全部通过。61次预生成、14步作者、54个不同source-builder方法和59项原容量检查均完成；产生1926项原生来源、1925项support输入，26处合法内容变化，末态树为`ca4bef83dbfed79d49d8f5dc9fcc6f134d3b101f`。来源、Git、七个原根、固定输入和子进程末态均封存。此后仍须在同一冻结来源执行完整历史/原15/cold/native18/发行/安装重建/Worker，作者通过不会代替这些门禁。[第三轮实际结果](integrated-source/coordinator-native-source-author-v3/AUTHOR.RESULT.json)；[独立复核及边界](integrated-source/coordinator-native-source-author-v3/ROOT-ACTUAL-PASS-REVIEW.json)

## 3. hepta-runtime 的 MCP/tools 是合适的 Agent 入口，但要覆盖完整闭环

现有Runtime有十一项HIA工具，覆盖describe、artifact/read、context、inspect、candidate、verify、emit、evaluate、adopt和rollback。新Agent可以实际发现当前语法、类型、目标、例子、限制与错误协议，再提出候选和取得有来源身份的机器产物；它不必在训练阶段就知道这门语言。[历史工具合同与实现审计](AUDIT.zh-CN.md#5-agent-接入与-hepta-runtime)

直接机器码后端是执行和产物生成的位置，面向Agent的接口还应包含上下文、前提、来源、验证证据、完整字节身份、评估及回滚。不能只开放一个文本转ELF工具，也不能把“构建成功”“准许执行”“已经采用”混成同一返回值。大语法与说明需要分页读取，目标能力需要真实发现，未知版本和超范围输入应明确拒绝。

当前typed-v3目录和Agent33接线已经实现；独立Worker冻结的224项协议仍需在匹配来源上实际执行。外部MCP stdio与HTTP协议已经完成完整源码及客户端静态复核，分别核对工具发现、分页资源、错误封装、会话与产物读取，但尚未因此取得外部调用PASS。[完整外部协议检查点](runtime-mcp-typed-v3/external-transport-v2/external-mcp-plan-and-full-references-v2.tar.xz)

本轮已修复目录变动导致的原生来源图与server历史关系不一致问题。Runtime新源码发布为[9043171](https://github.com/TrillionniumFoundation/hepta-runtime/commit/90431713506d19b98409f6874b7ae09941a08b3d)，唯一父提交73d66a1；全树30998文件，14修改、22新增。实际源码控制为70 prepare、15 registry和17 history，共102不同方法、零跳过，162.594361秒，原300秒预算；3768份选定来源前后完整相等。旧reader的接受路径保留，新增元数据预检只允许提早拒绝。[102项原结果](runtime-history-successor/v5/RESULT.json)；[独立静态复核](runtime-history-successor/v5/PEER-STATIC-REVIEW-v1.json)

这个提交保留public73的两份发行版本声明原字节，没有预写F6。S6派生F6已实际产生并另以同树API提交公开；包含v6正式发布/Worker的最终合流产品仍未取得完整资格，因此两份发行tuple继续HOLD，待对应产品实际通过后绑定。102项源码控制不能替代Rust、原生Runtime、Worker或外部MCP资格；同样，固定767加四份目录/说明修改的Rust实验保持自己的来源身份，不会自动变成9043171的整仓验收。[源码发布与范围](runtime-history-successor/source36/PUBLICATION-READBACK.json)

Rust原19项×两种feature模式的前两次尝试在4 GiB编译内存限额处失败；一次后续启动证据遗失保持未知；完整重建来源后的第四次fresh尝试在1800秒预算内未完成首个编译/列举阶段，实际执行0/38。其source前后完整相等，但清理过3个编译后代，不能标记为无kill通过。失败、原限额、完整归档和终态均保留。[fresh失败原件](runtime-mcp-typed-v3/rust19x2/v4/RESULT.original.json)

原warm数据准备879.798541/900秒通过仍保留其范围。一次启动UNKNOWN后来以原子输出围栏封住可能的迟到启动，历史状态保持UNKNOWN_FENCED；它没有被改写为成功或确定未执行。后续4 GiB/jobs=1的真实warm产品在首个编译阶段发生自身cgroup OOM，实际仍0/38。完整内核原件确认该作业的4 GiB限额，不能把之前别处的2 GiB峰值误当作其上限。[warm产品与OOM原件检查点](runtime-mcp-typed-v3/warm-8g-preparation-v1/CHECKPOINT.tar.xz)

随后两次独立8 GiB后继输入准备均在原900+60秒数据预算内失败，尚未启动8 GiB Rust产品。第二次保留逐文件fsync而调整复制顺序，源读取阶段已耗466秒，复制和完整末核未能全部完成；CoW功能探测返回errno95。失败副本没有用于下一产品。其后已按实际I/O任务量固定独立数据准备profile，保持完整来源/缓存末核和产品原1800+300秒门限；不能用准备超时替代产品失败结论，也不能把warm通过当fresh通过。[第二次完整数据失败](runtime-mcp-typed-v3/batched-preparation-v2-failure/RESULT.original.json)；[复制与外部协议作者检查点](runtime-mcp-typed-v3/batched-copy-external-wire-v1/CHECKPOINT.tar.xz)

v6 Agent/Worker接线已经完成源码和宿主控制：独立显式schema分派、生产版子进程所有权、五项外部来源pin、分页说明和例子均已纳入；原v3六个helper及1 MiB边界保留。34项宿主控制实际通过、零跳过，包含中断收尾与“子进程退出2但结果声称成功”的拒绝；这轮没有执行HIA构造器、Worker或外部MCP。第一轮32项中的6个环境错误保留。[34项实际宿主控制](typed-native-coordinator/agent-v6-host-controls-v2/RESULT.original.json)

Runtime另已形成28路径后继：显式v6目录/历史分派、14个新文件、2113项原生绑定来源；原v3 helper、relation及深层历史reader保留。两个独立静态复核未发现新的阻断问题；新原生validator仅改变9个目录身份常量，不构成v6工作区语义的独立实现证明。这份来源的105项控制已经实际执行，但未通过原300秒门限：64项不同方法完成，第65项开始后被剩余预算终止，后两组及原`bind_sources`完整复算未执行；需要据实际失败继续修复。[新源码完整检查点](runtime-native-v6-source-author-v2/RUNTIME-NATIVE-V6-AUTHOR-v2.tar.xz)；[独立完整静态复核](runtime-native-v6-source-author-v2/VERIFIER-PEER-STATIC-REVIEW-v2.json)

这份Runtime后继已经从固定public904与28项覆盖真实物化：31,012文件、1,226,423,159字节，完整逻辑树`ecab2a5a4237d5a309cf34b83d80635bdaf8b44a`；177.219751/1200秒内通过15条Git命令、17个严格owner及完整源码/Git输入末核，零kill。HEAD仍为public904、28项覆盖位于独立index，没有新建产品提交。先前SSH错误与随后读到的真实成功终态分别保留。[完整源码物化实际结果](runtime-v6-source-materialization-v1/RESULT.original.json)

当前Rust源码合同为21项×两种feature模式，即42次执行；旧19×2尝试不改名、不改结果。两份变动Rust文件已由固定rustfmt实际格式化并二次一致，21个测试标识保留；格式化不是Rust测试。新的缓存数据profile保留七次完整缓存遍历、两份独立拷贝及5742次逐文件fsync，预算明确为3600+失败取证300秒，后续产品仍为原1800+失败取证300秒、8 GiB、jobs=1。缓存现已实际通过791.155208/3600秒：2871文件、3202097663字节的原缓存及两份独立拷贝均完成完整校验，31,012文件来源与固定输入前后相等，两个末态owner均零kill。Rust42的原1800+300秒、8 GiB、jobs=1请求已实际执行，但在140.772152秒因`PATH executable differs: python3`准入失败：缓存尚未准入，编译、列举、具体方法均未开始，实际0/42。13条非产品命令完成、16个严格owner零kill，完整来源/Git前后相等。这不是Rust代码测试失败；该首轮问题随后已通过恢复与既有preflight一致的Python别名目录修复，完整身份检查保留；后继实际结果见下文。[格式化原结果](runtime-v6-rustfmt-v1/RESULT.original.json)；[缓存准备固定请求](runtime-v6-current-source-cache-author-v1/CURRENT-CACHE-REQUEST-v1.json)


来源105项失败的总观察耗时为317.482034秒。最后完整来源映射虽然相等，但已超过功能预算，固定协议与Python的末核没有完成，故不是“仅日志超时、产品实际通过”。旧102项是在另一运行环境完成，不能据127秒旧组耗时和282秒新组耗时直接断言全部差异来自v6。已在失败105的同一Desktop和Python3.12.14上建立独立旧来源投影：3768文件、163845202字节，保留旧70/15/17方法及300/h330原门限。准备31.849771/180秒通过，102项功能诊断随后也失败：65项完成、第66项开始，首组290.663182秒，整轮302.415619/300秒。末态来源虽相等但晚于预算，协议/Python末核未完成，组owner清理1个leader。第65项在旧版本这次完成，不能将两次停止位置混同。旧版本在同一环境也未能完成，因而不能把此前127秒跨环境基准到282秒新组的差异全部归因v6；这仍未证明新增检查无成本。该诊断不为当前105授予资格。[失败原件](runtime-controls105-functional-v1/RESULT.original.json)；[逐路径静态诊断](runtime-controls105-diagnosis-v2/DIAGNOSIS.zh-CN.md)；[同机诊断失败完整复核](runtime-old102-same-host-diagnostic-v1/functional/ROOT-ACTUAL-FAILED-REVIEW.json)

缓存通过与Rust请求完整原件已单独封存并逐成员独立复核。新数据profile是根据完整输入复制和七次遍历固定的3600秒范围，原来两次900+60秒数据准备失败、4 GiB产品OOM及UNKNOWN围栏均保留，未被改成成功。42项Rust若通过，也仍须注明warm输入和21×两种feature范围。[缓存实际结果](runtime-v6-current-cache-v1/RESULT.original.json)；[完整检查点复核](runtime-v6-current-cache-v1/ROOT-CACHE-PASS-RUST42-READY-CHECKPOINT-REVIEW.json)


Rust首轮还暴露一个取证范围问题：失败收尾在补入历史UNKNOWN围栏的6份输入之前就记录了33份输入的末核，最终before清单因此为39、after为33。33份共同输入及6个工具全文相等，但原结果中的整体unchanged标志不能解释成39份全部闭合。原失败和原JSON保持原样；后继第三轮已先完成全部输入准入，再对精确相同的60份完整键域做末核，原首轮失败没有因此改写。[Rust资格流程原失败](runtime-v6-rust42-functional-v1/RESULT.original.json)；[主审独立范围纠正](runtime-v6-rust42-functional-v1/ROOT-ACTUAL-FAILED-REVIEW.json)

全Runtime另有136个声明工具，其中36个源码注册、100个尚未原生注册。语言后端自举、当前HIA工具闭环和整个Runtime全部由HIA替代，是不同交付范围；目前不能把其中一层通过当成另一层已经完成。

### 本轮Runtime后继与真实终态

Rust首轮的Python路径和39/33输入末核缺陷已经修复。第二轮原请求遇到无法确认的执行状态，已按原身份封住可能迟到的启动；历史执行结果仍是未知，没有改写成未执行或成功，也没有重放原请求。第三轮用独立输出重新完整准入31,012来源、工具和两份warm缓存，实际进入编译。[完整后继协议与原始状态检查点](runtime-v6-rust42-v3-and-wire-v2/RUNTIME-V3-RUNNING-AND-WIRE-PATHFIX-CHECKPOINT-v1.tar.xz)

第三轮随后在原1800秒资格预算内未完成首个`all-features-list`，实际0/42；`no-default-features`尚未开始。命令超时后严格owner清理并回收3个所属进程，完整失败取证在1923.357611秒结束。60份输入和6个工具的首末完整键域及值相等，来源、目录、Git和retained缓存的末核也一致，最终owner到达ECHILD且无剩余进程。原JSON内层mode仍保留未更新的RUNNING字段，但整体及权威终态都是FAILED；不会据内层标签继续报告任务在运行。观测memory.peak为6716727296字节，原上限8GiB，不能把超时清理的-9直接解释为OOM。[完整失败结果](runtime-v6-rust42-owner-v3/FINAL-RESULT.original.json)；[主审末态复核](runtime-v6-rust42-owner-v3/ROOT-FINAL-FAILED-REVIEW.json)

105项来源控制的修复保留所有70＋15＋20方法和原300秒门限。具体改动是将重复54次的历史产品夹具构造替换为三份完整固定正文；模块开始和结束仍实际重建历史产品并全字节核对，每次测试仍检查三份夹具及目标写入身份。六份现有文件和三份新增夹具组成新的逻辑来源：31,015文件、1,226,891,586字节、树`28853b0ac2acf151528dd2b169223f8bce4ace39`，完整原生绑定从2113变为2116。这份新来源与上述Rust的31,012来源明确区分。[完整来源独立重算](runtime-v6-controls105-fixture-candidate-v1/integration-v1/full-source-v1/ROOT-FULL-LOGICAL-REVIEW.json)；[候选及完整协议](runtime-v6-controls105-fixture-candidate-v1/FIXTURE105-CANDIDATE-v1-COMPLETE.tar.xz)

新的固定数据准备实际通过：3785文件、165867457字节的独立投影，46.212044/180秒，17份输入首末一致，两个owner正常回收；它不是整份31,015来源的物理checkout。接续的原105项功能轮仍失败：总304.499595/300秒，65项完成，第66项`test_source_relation_and_complete_new_members_cannot_be_substituted`开始但未完成；registry15、history20和2116项完整绑定均未执行。末态来源映射虽相等但已晚于预算，固定协议和Python末核过期，组owner清理1个leader后回到ECHILD。夹具优化尚未关闭这个blocker，下一步针对实际公共来源投影链定位；不增加预算或重分类失败。[实际准备](runtime-v6-controls105-fixture-candidate-v1/preparation-v1/RESULT.original.json)；[原105失败](runtime-v6-controls105-fixture-candidate-v1/functional-v1/RESULT.original.json)；[主审完整stderr复核](runtime-v6-controls105-fixture-candidate-v1/functional-v1/ROOT-ACTUAL-FAILED-REVIEW.json)

外部MCP观察器已修复捕获目录被改名或替换后仍可能接受声明路径的问题，32项本地控制通过。新的stdio/HTTP客户端也已完成17项本地控制：实际7个stdio和5个HTTP夹具子进程、17个本机TCP连接，12个owner全部正常回收；同一RPC的header证据写入失败现在会拒绝当前结果并关闭socket。原43组控制及新增12组v6计划仍需由真实Runtime/Worker执行；这些本地夹具结果不授予55组产品资格。[观察器复核](runtime-v6-external-wire-observer-v2/ROOT-STATIC-AND-PATH-REVIEW.json)；[驱动完整原件复核](runtime-v6-external-mcp-driver-v2/ROOT-STATIC-AND-LOCAL-ORIGINALS-REVIEW.json)

## 4. Agent 可以主导优化，确定性的翻译仍然不可少

用户提出的 contextual AI native 方向可以落地为：Agent 根据程序目标、数据分布、硬件特征、调用频率和已有证据提出候选，选择算法、数据布局、跨函数改写和显式机器计划；确定性工具只接受明确的版本和计划，执行验证、必要的降低、寄存器或栈布局、编码与链接，并返回可追踪的产物和失败原因。

这里有两个需要分开的判断。首先，昂贵的优化搜索不必藏在一个传统编译器的内部启发式中，完全可以由 Agent 发起并显式记录。其次，源程序到机器码的机械转换本身仍是编译的一部分。把该程序叫“汇编器”不会自动消除它的错误，也不能消除对运行时、装载器、ISA 模型和验证器的依赖。

一个可审查的闭环应保留源程序、显式计划、目标与依赖版本、前提、验证结果、最终机器码和加载身份，再决定是否采用候选。这样可以缩小对优化器的信任：允许它提出错误方案，由独立检查拒绝；前提是检查器确实覆盖该转换及最终字节，而不只是重新运行同一生产器并比较输出。

## 5. NDU 能从宏观行为影响代码质量，但收益还未得到真实任务验证

宏观策略能够影响“做什么、何时做、在哪里做、做多久”。例如，它可以改变候选生成顺序，决定先改变算法还是微调指令，减少无价值的重复搜索，选择是否值得付出证明与安装成本，以及何时保留当前版本。最终代码质量和总任务成本都可能因此改变。这是合理的工程方向，不是当前已经证明的结果。

现有 NDU 实测完成的是固定人工标量计划表上的有限选择协议：64 对、128 次 selector 和 64 次 HIA evaluator 调用。它没有真实 provider/model 调用，也没有真实用户任务，因此不能据此宣称 Agent 的宏观代码优化已经带来净收益。若普通基线已经在相同候选集合、相同预测和同一目标下穷举取最优，换一个选择器不会凭空得到更优目标值；改进必须来自候选、预测、反馈、后续行动模型或决策成本。[完整 NDU 范围](AUDIT.zh-CN.md#6-ndu能控制什么尚未证明什么)

未来要验证的是完整任务成本和结果：既计入模型、工具、构建、验证、安装与失败重试，也计入优化后程序的真实收益。没有这些分母，就不能把一次 selector 更快或者一次程序调用更快等同于总体更优。

## 6. 形式化 verifier 可以给出更强的具体保证，不能承诺绝对安全

需要把保证写成精确的条件命题：对于一个明确的语言/ISA 模型、输入前提和加载环境，候选在所有模型内输入上满足某个性质，或者与规格等价。它可以保证某些 Rust 类型检查本身并不保证的功能性质，例如计算结果符合规格、优化前后等价或在特定模型下不越界。但这不是“所有方面的安全性都超过 Rust”。

当前已有 Core 校验、七份 Lean 抽象模型和有限 SafeCore 最终字节验证。实际 F5 formal 流程已通过，七模型共 114 个定理，同时保留原负控。新增v4–v6资源、借用与chain测试的通过不等于这些新实现已被上述旧模型端到端证明；它们各自仍需对应规格与精化证明。模型定理、特定 profile 的机器码验证、公开 Agent 入口开放的证明范围必须分开。公开入口往往比 raw verifier 的全部版本更窄；类型检查通过也不意味着并发、FFI、内核、硬件、侧信道或业务规格都已经得到证明。[形式化原件与独立复核](F5-formal/ROOT-INDEPENDENT-REVIEW.json)；[保证范围与信任边界](AUDIT.zh-CN.md#7-形式化验证安全与信任边界)

证明通常可以在采用代码前完成，因而并非每条机器指令都必须携带额外运行时检查。可擦除哪些检查，取决于已证明的前提是否确实成立；需要动态信息的边界也可能保留检查成本。直接机器码、原生汇编和形式化验证都不能单独保证“性能无代价且绝对安全”。

## 7. 目前没有全局超越 Rust/C++ 的性能证据

已有的同 ABI 有限函数实测中，HIA 两个变体约为 2.484 ns，C++ 和 Rust 约为 1.448 ns；HIA 此例慢约 1.714 倍。这不是语言总体排名，测试主机也未独占，频率未固定，搜索和证明成本未计入。但它足以说明“直接发机器码，所以现在就比 Rust/C++ 快”这个推断不成立。[原始测量及限制](AUDIT.zh-CN.md#8-性能本轮当前-d-的实测结果)

全局优化需要算法、别名、数据依赖、跨函数信息以及目标代价模型；传统汇编器通常只处理其中很小一部分。Agent 有可能在特定任务、特定数据和特定硬件上提出更好的方案，但必须用相同语义、相同接口与合理基线验证。不能保证对所有程序、所有硬件和所有目标同时胜过成熟工具链。

此前额外性能/ABI 研究收到自动审批拒绝，原理由涉及网络安全风险。该被拒研究没有以更名或扩大功能验证的方式继续；这轮单程序调用只沿用既有标量 ABI，证明新语言路径可以执行，不测性能、不扩新 ABI。

## 8. 跨平台应实现“一份受限源码，多份目标产物”

Linux x86-64 已有较完整的有界原生链。Android ARM64 手机上也已经执行 compact profile 的自举、修改传播、指令和有限语义控制，是真实设备证据。但 Android 完整原生发行、完整原始容量、MCP 服务和安装资格仍未闭合；iOS 的 unsigned 原型也不能当成已签名分发。macOS、Windows、RISC-V 及设备加速器还各有 ABI、对象格式、装载和服务接口工作。[平台实证与缺口](AUDIT.zh-CN.md#9-跨平台与手机已经进行实机验证仍有产品缺口)

局域网解决的是网络可达性。手机远程请求 x86-64 服务，与手机本地执行 HIA 机器码是不同能力。合理交付目标是：在声明的可移植 Core 子集中写一份程序，对每个受支持平台分别生成产物，再通过统一能力发现和调用协议使用它们。每个平台必须明确本地执行、远程执行和不支持的区别。

## 9. 下一步按依赖连续关闭实际 blocker

当前工程不再把任意新语法自动追加为有限 Core 的前置条件。下一段工作集中于下表，前置条件满足就继续后继：

| 工作线 | 已完成的关键前置 | 接下来关闭的实际缺口 |
| --- | --- | --- |
| 后端来源与自举 | S6原15、F6同树公开、最新9445完整作者/1926来源及原59容量检查均有各自实际PASS | 完成当前历史映射、冻结和原15，再执行同一来源cold、native18、完整发行及安装重建/Worker |
| 原生typed入口 | 单coordinator的51方法与main42通过；HIA清单26控制、四角色编译和140注册控制；安装修复10+2方法通过 | 同一冻结来源执行完整三产物发布DAG，再接正式Worker与CLI |
| 同一来源交付 | 既有F5默认发行、源码构建和安装后重建已有实际通过 | 合流后的实际冻结来源重新取得适用cold、发行、安装后重建和Worker资格；旧F5通过不能继承 |
| Agent与Runtime | v6宿主34及31,012来源/cache准备通过；Rust v3编译列举超时0/42；夹具105状态：原300秒失败：65完成、66开始，完整绑定未运行 | 保持完整来源身份，定位编译阶段具体阻断，完成当前Rust/Worker及真实外部stdio/HTTP，最后绑定匹配发行tuple |
| 更强安全保证 | 有限校验、114个Lean模型定理和受限最终机器码验证 | 为实际缺少的调用、分配与chain语义定义独立证明范围和实现精化，不能以测试数量代替证明 |
| 跨平台产品 | Linux有限原生链、Android compact实机自举已执行 | 各声明平台独立完成完整发行、装载、安装、服务和来源闭环；LAN远程执行能力另行标明 |

此前F5默认发行在原21600秒预算内通过，耗时5789.232440秒，含1911来源cold、两次原生构建、安装后重建和完整wheel相等；F5 formal也通过。F5 native18仍保留6通过、6失败、6未执行的原结果；S6原15前两次失败及第三次成功分别保留。继续工作不会把它们涂改成通过。[默认发行原件复核](F5-default/ROOT-COMPLETE-READBACK.json)；[第16次更新](AUDIT-UPDATE-v16.zh-CN.md)

本报告的“全仓审计”口径是完整Git清单、来源/构建依赖、关键实现正文、实际产品结果与失败的交叉审计，不是宣称逐行证明所有仓库文件。完整2307/505成员归档的独立读取也不等于重读整个608 MB来源或整个venv正文。冻结的旧文档、实际代码与当前执行状态若有差异，本报告明确纠正解释，同时保留旧原件，不修改旧pin来迁就新结论。

本地执行器再次重置后，已公开源码、Git证据与远端持久作业仍然保留。新本地恢复明确采用新的物理身份；一次文本恢复器给无结尾换行的原件追加LF的问题也已保留并修复，104份缓存原文随后全部通过字节数、SHA-256与Git blob核对，实际Git commit对象身份也相符。原Git blob和来源原件没有被该恢复器改动。未完成的读取不记成成功，也不重跑已通过产品补造遗失证据。[恢复纠错记录](LOCAL-RECOVERY-LF-CORRECTION.json)；[精确字节恢复结果](LOCAL-EXACT-RECOVERY-RESULT.json)

“绝对安全”“所有程序更快”“所有局域网设备本地通吃”不是一个有限检查表能无条件兑现的工程结论。可交付的是明确语义、平台、规格和信任边界下的能力与证据。all_blockers_closed仍为false；没有创建或恢复按小时续研任务，也未将要求的连续40小时虚报为完成时长。
