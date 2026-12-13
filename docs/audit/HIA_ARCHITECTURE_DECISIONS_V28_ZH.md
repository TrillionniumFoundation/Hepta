# HIA 架构结论与下一阶段验收计划（V28）

本文保留已发布 V27 的历史，当前快照冻结于 **2026-12-13T18:08:54Z**；采用的最新实际观察为 18:08:54，各项另保留自己的 UTC 时间。当前状态由 Root 的实际 API、原日志与固定源码绑定；源码发布、仅作者提交、metadata、诊断执行和产品资格分别记录。

**HIA 已具备独立的类型化抽象汇编语义、有限直接机器码后端和真实有限自举。整套 Core、后端、服务、规范作者源及全部设备支持尚未闭环；形式化保证必须说明性质与假设，当前不能宣称无条件绝对安全、普遍快于 Rust/C++ 或一份二进制通用于所有设备。**

本轮实际发布的审阅源码头如下：

| 仓库与实际提交 | 唯一父／完整树 | 完整源码规模 | 本次发布的含义 |
| --- | --- | --- | --- |
| Hepta [dbeb755](https://github.com/TrillionniumFoundation/Hepta/commit/dbeb7559c148af938892b84fa227f24ac223ccf2) | 父 1c4fced；树 cf0eb2d237b70b834536f225b3bdc23b340bf3f3 | 3303 文件／87537945 字节 | 1c4f 已包含实际读回的 13 份官方派生正文；dbeb 仅补 execution-request fixture 的 35 字节初始化，13 份派生原字节不变 |
| Runtime [fee4c1b](https://github.com/TrillionniumFoundation/hepta-runtime/commit/fee4c1b6407e6c6f7a865ed27e4b23ac8f728823) | 父 347b839；树 a38a54af4bcb96dcb4e4670823407d267c0eb3aa | 5365 文件／163313373 字节 | 对实际原 rustfmt 差异作四文件格式修正，保留原 Python fixture 修复 |

另有 [6e09099](https://github.com/TrillionniumFoundation/Hepta/commit/6e0909949a1340a1f9a8861ac09895d13614bba5)：它是唯一父为 dbeb 的**未引用作者提交**，只改 JSON preflight 的一个生成器 hunk；没有产品 ref、没有实际再生成结果，派生文件仍是旧字节，不能替代上述产品头。[单行 fixture 发布与独审][fixture-fix] · [展开候选及条件性分析][word-unroll]

这些提交都不等于整套产品验收。已交接的 main 引用观察仍是 17:14:54 的 Hepta f501602／Runtime 388d668，本文没有重新查询。父提交 1c4f 的 Formal 已实际成功，Source 在前置 fixture 检查失败，后面的完整 Core 与 Source95 均跳过；其 Native 在 18:08:54 仍运行，49／89 步 completed。dbeb 自己的 Formal 已有新的实际成功，152 唯一测试全 ok；Source 已通过 fixture、再生成、Core-only 和 git diff，主套件与 Native 仍运行。Runtime fee4c 已到 Clippy all-features 首败；旧 048 的 Host 后继工作流报告成功，但产物正文尚未读回。Source58 的通过只绑定 347b；两处原 2000000 步 VM 错误不因后来的 4000000 步诊断通过或条件性优化估算而关闭。[Hepta 原派生源码发布][current-source] · [Runtime 格式修正发布][runtime-format] · [实际 Formal 窄验收][formal-exact] · [当前观测索引][current-observations]

| 用户目标 | 当前判断 |
| --- | --- |
| 独立智能化汇编语言 | 独立类型、语义和控制流已存在；智能主要来自 agent 契约与优化过程 |
| 直接机器码后端 | 有有限直接生成路径，须逐 target/profile 声明 |
| 整套自举闭环 | 有真实有限自举，完整作者源、服务和全 Core 未闭环 |
| 新 agent 经 MCP 学习调用 | 已有 11 工具和新的官方目录正文；同源安装与真实 Runtime/MCP 配对仍待验收 |
| AI 主导优化 | 可以由 agent 搜索和提出计划，确定性翻译、验证及测量仍不可省略 |
| NDU 宏观优化 | 能管理搜索顺序与预算；真实模型参与的净收益未证实 |
| 绝对安全与超越 Rust | 只能比较明确性质和假设；当前没有全实现精化证明 |
| 机器码全面快于 Rust/C++ | 有局部结果，缺乏普遍优势证据；相同机器码不可能严格快于自身 |
| 一套源码跨全部设备 | 可移植 Core 分别生成 ISA/ABI/OS 产物；全设备能力未完成 |

## 1. 语言独立性与直接机器码

HIA 可以准确称为面向 agent 的、带类型和显式控制流的抽象汇编语言。它具有自己的表示、整数语义、类型及控制流约束；语言是否独立，不取决于首个编译器用了什么实现语言。已有直接后端能生成机器指令和目标文件，指定路径无需先转成 C/Rust 再调用其编译器。[语言与直接后端范围][architecture]

“抽象汇编”仍需要确定的降级、寄存器／栈安排、调用约定和对象封装。Python 构建驱动、Rust 服务和 HIA 目标代码可以同时存在，须按实际职责说明。有限原生入口不依赖某些宿主语言运行时，也仍依赖它所声明的操作系统、机器、装载和引导条件；不能把六命令入口的性质推广到整个安装产品。

因此，“独立语言”“直接生成机器码”“汇编器由HIA实现”“整个产品由HIA维护与运行”是四个不同验收项。指定原生Linux x64入口已有capabilities、verify、compile、render-assembly、assemble、check-assembly六条命令路径；这支持有限独立后端，不能由命令存在推定所有target/profile/系统服务均已自持有。

## 2. 自举闭环到了哪一层

现有有限编译器链有真实固定点：B1、B2、B3 同为 673413 字节，SHA256 为 9f5b9d548974b60156912bc56a9660a62a87b8021f8be3db305ad99d0c0e9c3e；受控变异还得到 M1 不同于 M2、M2 等于 M3 且不同于 B 的结果。这支持所声明源码与引导条件下的有限自举，不证明种子、宿主、全部后端或全产品无条件可信。[原固定点证据][bootstrap]

必须区分“某阶段执行由 HIA 持有”和“规范作者源也由 HIA 持有”。目前仍有 Python 规范生成器、Python worker/service 与 Rust Runtime 路径。扩展 HIA 组件并不自动使这些作者源、安装、恢复和调用方完成迁移。文件后缀统计也不是迁移完成百分比。

完整编译器的 125 函数／1470 块／8136 操作已经接近 128／1536／8192 约束；关键词语义片、helper-v2 与 f47 闭包是不同范围，不能互相代替。f47 闭包为 14 函数／55 块／335 操作，helper-v2 为 71／858／4640。模块化需要真实解决接口、容量、调用图和状态所有权，而不是提高上限后宣布同一验证目标已通过。[完整源码边界][architecture]

主线与作者源的三方整合先形成 13ff：按共同祖先分类，202 个差异分为 22 个主线独有、130 个作者独有、50 个双方改动；相对 f501 的实际源码提交有 174 路径变化，91 新增、83 修改、0 删除。45 个源码冲突逐项处理，5 个派生文件留待官方生成。这与端点比较的“19／91／92”是不同统计问题。[三方整合与实际树](evidence/v27/current-main-composition.json)

这一步的官方生成现在已有实际结果。固定 13ff 的 metadata 原 job 151134801663 完成两轮、共 20 次生成命令；独立 publisher 原 job 151145613648 成功。13 份实际正文共 2757807 字节已通过逐份 Git 读取和摘要核对，完整 map 精确重建后形成 1c4f：5 新增、6 修改、2 份官方输出与父树相同，3292 个父树文件保持原字节。map 的重建不等于下载原完整 ZIP；collector receipt、publisher 完整结果及部分运输原件仍明确未读。源码接受范围不会由这条运输链扩大。随后 dbeb 只给绕过构造器的测试 fixture 补上 typed_workspace=None：增加 35 字节，另 3302 路径及全部 13 份派生输出不变；当前产品树因此是 cf0eb，仍须接受自己的原 CI。[13 份正文与生成树][current-source] · [fixture 单行发布][fixture-fix]

metadata 实际加载的是 **27 selectors／156 定义，即 99 Source＋50 Native＋7 SMT，运行测试为 0**。Journal 的 **22 方法另列为 4 Source＋18 Native**。普通 CI 已有这些入口：156 范围中的 95 个 Source ID 在 source job，其余 4 个 Source ID 随 leaf 完整模块在 native job；JournalSource4 也在 source job。Journal native 步骤会加载整个 journal 模块并重跑其 4 个 Source，同时还有 ExecutionRequestBindingNativeTests，不能把该步骤的完整分母写成 22。实际 Native 需绑定同次 fresh cold；这些是入口和加载范围，均不是测试通过。[完整既有入口映射][coverage]

此前 journal 静态误判修复只精确识别唯一 Typed retained-build 读取：原 12 个拒绝控制保留，在同一方法增加 10 个 subcase，未放宽产品访问守卫，也未因此新增 22 个测试方法。Typed 三 owner 的编译工作区链，与 borrowed 资源片的四 role／独立 ABI 是不同路径；前者的编译或 metadata 结果不能证明后者的指针、长度、读写和 trap 语义。原 f96 的资源读写、f98 的调用以及一般 CFG／资源闭包仍须按真实入口逐项验收，不能由 v8 leaf 或单个资源叶子转签整套 Core。[Journal 原修复](evidence/v27/journal-retained-read-fix.json)

旧 33bc→4ff0 的 Source95 实际结果仍是 93 成功、2 个 E_HIA_BUDGET_STEPS error。工作负载约 58.60 秒，没有耗尽 Source120＋3 秒外层；完整 Core 与 fresh cold 随后为 NOT_RUN。新的固定诊断 [256a4ac](https://github.com/TrillionniumFoundation/Hepta/commit/256a4ac3de12ebb2e5b0e09daa29bea3ae5581b0)，在 [49132951325](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49132951325) 中实际运行原两个方法，保留原输入与断言，仅把诊断实例步数固定为 4000000：

| 原方法中的 VM 实例 | 实际 tick | 与原 2000000 上限的关系 |
| --- | ---: | --- |
| partial-module frontend 正例 | 2118626 | 超过原上限，诊断内正常完成 |
| packet 完整 frame 正例 | 2405303 | 超过原上限，诊断内正常完成 |
| packet 重复 effect 拒绝例 | 1921693 | 原上限以内，仍返回原拒绝结果 |

两方法共三个实例，诊断 **2／2 成功**，同一 120＋3 秒 owner 实际退出约 18.49 秒。对这两个固定正例，已观察到有限的超额工作量；这不是普遍终止证明，也没有把产品预算改为 400 万。热区落在逐字节 get／put 的参考 VM 成本，带记录开销的时间不能当原生性能。原两项错误和旧 4ff0 的资格边界保留。[原 Source95 失败](evidence/v27/early65-source95-original-failure.json) · [实际诊断与独立分析][vm-diagnostic]

针对这个实测成本，6e09099 的一个生成器 hunk 将固定八字节 get／put 按原顺序展开。静态审阅要求继续使用逐字节边界检查、原 wrapping／窄化、read／write／trap effects 和先前写入前缀；没有合并为先做全范围预检的 bulk 操作。它意在减少 VM tick，因而不声称有限预算的耗尽位置也相同。作者树为 **1d182984d86805ae8622e5c6f94f0050740240a3／3303 文件／87538479 字节**；实际新生成、新 tick 和新测试结果都尚未取得。[作者原件与独立语义复核][word-unroll]

在旧三个实例的真实 get／put 调用次数、现有 Builder 降级规则和控制轨迹保持的条件下，静态推算分别为 **1219508／1391493／1073453 tick**；这些是条件性数值，不是运行结果。20 个受影响 body consumer 的条件性最大计数为 **93 函数／1497 块／6518 操作**，原上限没有提高。完整 compiler 的独立 SOURCE 不消费这份 preflight SOURCE，其 **125／1470／8136** 原计数不受此 hunk 影响，不能把两组容量混算。新 canonical 节点、重定位、映像大小和原生行为仍待实际生成验证。

本次需要明确覆盖 **30 个官方输出路径**：原 13 项与 20 个 body 输出有 3 项重叠。已审计划为 **27 条官方命令×两轮，共 54 次**，保留原 180＋3 秒 metadata、30 秒生成子命令及其他原预算；没有证明 54 次实际一定能在预算内完成。metadata 草稿仍在准备，没有实际 run。运输计划固定为 30 份生成正文加 1 份完整原 summary 证据，共 31 个 blob；所有正文须在首次 POST 前完成预检，summary 不进入产品树。原 summary 已是紧凑 JSON，不能依靠删字段或再次压缩空白回避增长，也不提高原 collector 的成员／总输出界。只有取得新官方正文和同源原门结果后，才可判断原 200 万步错误是否真正闭合；没有把未引用作者树当作已生成产品。

## 3. 新 agent 从哪里学会使用它

新语言不要求模型在训练时已经会写它。合理入口是版本化能力描述、语义和示例、结构化候选、确定性诊断、验证及评测闭环；MCP 是发现和调用这些工具的协议。机器码后端是这条链的执行目标和受控产物接口，agent 不应只面对没有类型和约束的裸机器码。官方 MCP 架构也区分 host、client 与 server，以及工具和资源能力。[MCP 官方架构](https://modelcontextprotocol.io/docs/learn/architecture)

现有工具覆盖 describe、artifact/read、context、inspect、candidate、verify、emit、evaluate、adopt、rollback 等 11 个接口。新 agent 可以先读能力和 target/profile 支持矩阵，再创建候选，接受确定性错误反馈，获取同源验证和测量，最后在被允许的 profile 内采用或回滚。工具可发现性解决使用门槛，不能证明模型必然会生成正确、最优或安全的任意程序。[既有 Agent 契约][agent]

Runtime 前移到实际 main 388d 后的八路径整合保留原 16 字段，新增 7 个显式 Typed 参数并要求成组提供；主线 leaf 的两阶段处理、上下文限制和 120000 ms 生命周期保留。三个 server 描述保留主线前缀再追加 Typed 说明；catalog、部署及两条产品 workflow 没有用旧配对结果替换。当前 Hepta 新目录已经生成并发布，但新 Runtime／Hepta／installed worker 的实际配对仍待完成。[主线前移原审阅](evidence/v27/runtime-current-main-peer.json) · [当前两仓源码][current-source]

Typed 当前只开放编译／Core 准入场景。三份 HIA image 的来源、工作区、拒绝及重启回放需要实际安装验收，生成目标 ELF 不在该场景中执行。新增路径许可限于三对 manifest/image 的六个精确文件，原 Hepta、output、private、Python 目录和 /usr/bin roots 保留；不能用“可发现新参数”代替真实工具链执行。[原源码与安装边界](evidence/v27/runtime-current-main-publication-and-source55.json)

原 Source55 控制器曾漏列三个实际继承方法，真实运行是 58 项、57 成功、1 错误。首因是测试用不完整对象替换 sys.flags，导致 Python 3.14 的 argparse／异常报告读取缺失属性。347b 只修复该测试替身：局部代理覆盖 isolated，其余属性委托真实 flags；原 CLI 场景、hosted guard、Popen 拒绝及断言保留。原失败和 expected55 清单错误均已封存。[原失败及单 hunk 修复](evidence/v27/runtime-source55-original-failure.json)

后继 [49132703141](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49132703141)／job 151139308084 已实际成功：**58 唯一 ID，51 非 Typed＋7 Typed，全为 ok，Ran 58／1.078s／OK**；外层返回 0，作业全部步骤成功。接受范围是 347b 的这 58 个 Python Source 控制。完整原 stdout/stderr 和 terminal marker 已读；84147 字节 summary、command 原件及完整 source map 没有在这份窄验收中另行读取。13 个新增 Rust 测试定义、Rust 编译、MCP、native、cold、SMT、安装和 SSH 都不由此变为通过，结果也不自动转给 fee4c。[Source58 实际原件与独立验收][source58]

另一条固定 643c 的原编译检查 [49129194645](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49129194645) 首项 fmt-check 返回 1，后四项 NOT_RUN。现已取得原格式差异，按其 53 个块对四份原 Rust 文件作精确修正，形成 fee4c；另 5361 路径不变。四个 Rust before 在 643c 与 347b 相同，因此格式修正不会覆盖此前 Python fixture 修复。本地没有运行 rustfmt 或编译器；原失败不改写为成功。[四份原件与 53 块格式差异][fmt-readback] · [实际源码发布][runtime-format]

绑定 fee4c 的独立 compile-only 后继 [d8b22ea](https://github.com/TrillionniumFoundation/hepta-runtime/commit/d8b22ea18f32d2fa24605823dd4822c38f7449c6) 已在 17:17:53 发布；控制器唯一父为 c65b，产品源码父仍是 347b，二者分别绑定。[49139513458](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49139513458)／job 151160918815 已在原终态报告 failure：`clippy-all` 返回 101，`command_count=34`；约 267 秒，未耗尽总预算。已审阅的首败即停执行顺序说明它已跨过 fmt 与两组 check，最后一组 Clippy 为 NOT_RUN。200007 字节失败 summary 与原 command/stdout/stderr 尚未读回，具体 lint 原因仍未知，不能猜测或省略告警。原日志只请求一次并完整封存。原五命令保持：fmt --check、locked all-target check 的 all-features／no-default-features 两种配置、locked Clippy 两种配置且 -D warnings；Rust 1.95.0、JOBS=1、INCREMENTAL=0、150 分钟 job 上限、8400 秒内部总预算与 3 秒清理均不变。Cargo 的 build.rs 和过程宏可能执行，compile-only 不能写成“不执行代码”。即使五项后来都成功，也不能替代 nextest、release 或实际 MCP／Hepta 安装配对。[新编译检查控制器与独立审阅][compile-successor]

## 4. Agent 与 NDU 应负责什么优化

Agent 适合提出算法、数据布局、分块与机器计划，NDU 可安排候选搜索、证明顺序、预算和停止条件。后端仍负责确定性翻译；独立检查和实际测量决定是否接受候选。优化由模型提出，不会自动消除规格、验证器或目标实现的错误。

可以把优化搜索放在agent侧，让后端处理确定性合法化与编码。仓库已经实现受限的显式机器计划：block-layout v1及machine-plan v2／v3／v4，涵盖块／函数顺序、r10／r11 scratch置换、有限立即数与select实现、对齐及显式标量寄存器赋值。当前检查器会绑定已重验Core，检查闭块内包含定义点的活跃区间，要求边参数先存临时槽再写目标；v4只对明确leaf白名单开放r8／r9，并保留ABI固定寄存器约束。已有选择到HIA原生machine-plan组件的适配入口。因此下一步是扩展现有计划与证明的覆盖范围、约束链和成本评估，不能将机器计划整体描述为尚待从零增加。该检查器验证给定分配，不自行搜索最优分配或证明收益，也不等于通用全局优化器。[现有计划及独立活跃区间检查](https://github.com/TrillionniumFoundation/Hepta/blob/f501602a677fc4fc85ea8344299f1e94c1e555c4/hepta/hia_machine_plan.py) · [HIA原生适配](https://github.com/TrillionniumFoundation/Hepta/blob/f501602a677fc4fc85ea8344299f1e94c1e555c4/hepta/hia_machine_plan_native.py)

历史上确有新会话 agent 通过工具完成有限数学任务的观察，但不能由此证明它训练时从未接触 HIA，或对任意程序都可靠。保留的64例 NDU 选择器实验中模型调用为0，候选选择相同且 NDU 路径更慢；普通 NDU CI 通过也不等于真实 agent 已产生净优化收益。[Agent 与 NDU 原范围][ndu]

下一阶段应对同一批任务、同等预算比较普通策略和 NDU，记录失败、超时、模型 token、构建、证明、测量及部署成本。目标程序快了多少与获得该产物花了多少成本必须分别报告；未知项继续记为未知。

对反复运行的程序，先比较“调用次数×每次节省的时间”是否覆盖新增搜索、构建、证明、测量和部署时间，再分别比较token与费用。一次性的很小内核可能不值得昂贵搜索；长期服务或固定硬件上的热点更可能摊薄这部分成本。这是实验设计上的判断，不是已测得的NDU收益。

## 5. 形式化安全、可信计算基与 Rust 的比较

可承诺的是明确语义模型和假设下的具体性质，例如有限函数的结果、规定的内存约束或实际供给字节与 Core 的对应。必须继续串起用户规格、Core、降级、目标对象、链接／ABI、真实加载字节和服务状态；其中一层成功不能代替其他层。[证明与可信基][formal]

例如，将无符号定宽乘法改成左移，必须保持相同的溢出语义；只有数学公式相似还不够。去掉数组边界检查，则必须证明所选执行域内的全部索引条件，或保留可检查的前提。静态证明能省去已经证明多余的运行时检查，但不会自动免费提供所有输入、并发、外部资源和硬件环境下的安全性。

现有 114 项抽象 Lean 定理不能直接变成完整实现精化证明。旧翻译验证的 v1–v7 范围也不能转给 Typed v8 跨模块调用。新 v8 leaf 的 20 项 Source 在旧精确生成树 4ff0 的 Source95 中全部通过，该局部结果仍不转签新源码，也不消除当次另两项 VM 错误。

1c4f 有自己的实际 Formal 结果：[49137792693](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49137792693)／job 151155469330 全 **15 条 API 步骤记录成功**；从原日志独立重新数出 **7＋112＋21＋12＝152 个唯一测试，全为 ok**。固定 Lean inventory 报告 **114 kernel_checked_abstract_models**；selected Core 报告 2 个负控和 native_cases=0，register 报告 14 定理／3 负控／272 VM cases，initialization 报告 16 定理／3 负控。这些模型相关报告不能简单相加为更多独立实现定理。[原日志与完整 API][normal-CI] · [独立范围验收][formal-exact]

Formal 不能概括为“全无 native”：112 项 Safe-Core／最终字节／scalar 控制和另列的 loaded qualifier，确实含**受限 Linux x64 机器码、已加载映像与有限调用**；后者原命令报告 scalar_add、guarded_update、read_byte 三个固定示例通过。另一方面，ARM64 的 21＋12 项分别验证供应对象的受限语义和显式 Agent proof 的实际 bounded public CLI，**不执行 A64 指令、不代表 Mac／Android 设备资格**。ARM 模型限于单函数／单块、至多六个 unsigned 参数、一个结果和有界 const／wrapping add/sub/mul，信任其记录的 Python／Z3 模型与调用前提，不证明完整 ISA／ABI。

原 **5221536 字节 artifact 正文仍未独立读取**；逐项 Lean／SMT 附件、三个 loaded 示例的完整映像和调用记录没有在该窄验收中再次取回。接受的是 exact 1c4f 的原作业与源码约定范围，不能转给 dbeb，更不能由它覆盖 Native50 或整套后端。[实际 Formal 精确范围][formal-exact] · [旧 Source20 与整次失败](evidence/v27/early65-source95-original-failure.json)

新 v8 leaf 的接受范围限于已验证的公开单块叶子，无 call、resource、return_loans，effects 不超出 trap；它保留原始 v8 身份并独立重验投影，不覆盖 f96 的读写或 f98 的调用。1c4f 的 SMT7 已实际成功；该有限投影与反例回放结果不覆盖整套 Core、跨模块调用或所有目标 ABI。查询文本、hash 和 solver 回执也不能一概称作由独立小 checker 验证的证明证书。

可信基仍包括适用的语义和检查实现、编译／解码／证明工具、链接与装载、OS、硬件和明确外部假设。原生 RX 映射不等于 OS 隔离沙箱。有限 HIA 功能证明可能强于仅编译普通 Rust 对某项业务性质的保证；公平比较须使用相同程序、性质和环境，也允许 Rust 使用验证工具。无条件绝对安全不能成为这一阶段可勾选的成果。

可以把“难以信任的优化搜索”放在agent侧，把最后接受权放在小而独立的checker中；但必须证明实际机器字节与批准语义对应。编译器、汇编器或模型换了名字都不会自动消除这条证明责任。Lean官方同样保留逻辑、checker实现、规格正确性与隔离等假设；使用native计算证明还会扩大可信基。[Lean证明验证](https://lean-lang.org/doc/reference/latest/ValidatingProofs/) [CompCert语义保持](https://compcert.org/)

**dbeb 的新实际结果：**原 run49140793029／job151165015469 已全部15步成功，原日志重新计数为152唯一ok ID（7／112／21／12，分别0.672／14.862／16.331／18.340秒）；114模型与三个loaded示例亦有本次报告。5221610 B artifact正文未读。这是dbeb自己的新运行，有限语义、native／A64和TCB边界保持。[新原日志与API](evidence/v28/originals/hepta-dbeb-formal-observation.json)。

## 6. 相对 Rust／C++ 的性能结论

已有数据支持局部优势和局部劣势，并不支持普遍胜出。历史三内核记录中，leaf v2 的 quad 对两种对照较好；bitmix 对 Rust 较好、对 C++ 较差；affine 没有全面优势，canonical 路径还明显较慢。这些有限、特定源码和 ABI 的观察不能转给当前默认 MCP 或新 Typed 链；其中私有保留原件的复核范围也须继续注明。[性能口径和保留数据][performance]

相同 ISA 上不同语言可以产生相同机器码，因此“每个程序都严格更快”不能由语言身份保证。下一次测量应覆盖循环、内存、调用、向量化、并发和真实应用，使用同语义、同目标、合理优化配置，记录硬件与干扰条件，并把搜索及验证成本纳入收益判断。

将高层优化交给agent，并不消除指令选择、SSA消解、寄存器/栈安排、调用约定和链接等确定性工作。LLVM公开的后端结构展示了这些职责；HIA可以选择更小、更透明的实现，但仍须把相应决策做对。[LLVM后端文档](https://llvm.org/docs/CodeGenerator.html)

## 7. 跨平台和手机支持

仓库有受限 Linux x64、macOS ARM64 和 Android ARM64 的路径及历史运行证据，但它们绑定各自源码、profile、ABI 和设备条件。旧六端点各 868 项合计 5208，与另一组三端点 2604 属于不同活动，不能合并成新整合版本已经覆盖全部设备的结论。[既有平台范围][platform]

平台生产当前仍固定旧 **04874475c36ef4548f99bbb9c6948d3bc3e7c0a5／146b81935adce50218282855464ccdf1cb8f92ec**，不使用新的 dbeb 或未引用的 6e0909 作者树。旧 Host642 的完整原件显示固定 jsonschema 入口的命名文件 mode 为 0100777、uid 1001、nlink 1；原内部 fstat 与确切失败子条件仍不能补造。后继 a229 中，该 195 字节入口实际完成 0777→0755，内容不变；随后原依赖检查又拒绝 attr/__init__.py，记录的命名模式为 0100666。准备仍失败、producer 被跳过，原失败没有被权限修订覆盖。[Host 原失败与后继证据][host-current]

新的 [ff02fc3](https://github.com/TrillionniumFoundation/Hepta/commit/ff02fc344ad258d88b46f1d7122084ad067c89e6) 是 12 文件控制器，唯一父为 a229，树 6765133b1437ab02925987cd29438e2e1f4702d8，位于 audit/048-six-owner-platform-dependency-modes-a6095。修复限定五个已绑定版本的 distribution 完整文件集合：先保存实际路径、stat 和全部内容，只对属于当前用户、单链接、正常且有组／其他写位的文件，经同一持有 FD 去掉 022，再逐字复核内容、身份和原读取守卫。没有放宽 UID、类型、nlink、non022 条件，没有新增 sudo/chown、目录修改或内容写入。17:59:06 观察到 [49138842838](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49138842838)／job 151158800305 已 success，13 条步骤全部成功，包括要求原两个 controller 步骤成功的最后门。唯一原日志请求返回 Transport closed，未重试。38867833 字节 artifact 已有固定 SHA256，但目录、producer 原结果与对象正文尚未读回；工作流成功与逐件接受分开记录。[实际控制器发布、根审与独立审阅][host-current]

**本轮已独立接受的新平台对象仍为 0，物理产出数因正文未读而未知；新的 Mac／Android 设备执行仍为 0。** 旧 048 producer 工作流成功仍不能自动覆盖 dbeb 或之后的新生成树。Linux x64 的 HIA image 不能映射成 Mac ARM64 的实现；生产侧对象、原请求及 typed receipts、六 manifest/pin，与消费侧源码、目标对象、设备工具和硬件身份要分别绑定。现有 11 fixtures／每端 868 预期可以保留作 oracle，但必须重新取得这条新路径的实际对象和执行结果，不能把历史输入结果当证明。

Android 还须分别验证 ARM64 ABI、Bionic／NDK 接口、实际 loader 与 JNI／应用集成；手机 GPU／Hexagon NPU 需要自己的后端、驱动、内存和同步验证，不能从 CPU 汇编器存在推出。[Android ABI 文档](https://developer.android.com/ndk/guides/abis)

## 8. “一套源码”的可实现边界

可共享的是语言语义、算法和满足可移植约束的模块；ISA、ABI、对象格式、OS 接口与驱动应保留明确的目标适配。一份源程序分别生成多个目标产物，与同一份二进制在所有设备直接运行是两种目标。需要用同一语义输入、各目标实际产物和独立预期来检验前者。

| 层次 | 共享内容 | 每目标必须验证 |
| --- | --- | --- |
| 语言／算法 | 明确位宽、溢出、effect与可移植Core | 操作支持集和语义一致性 |
| 机器产物 | 可复用模块图与高层契约 | x64／ARM64指令、ABI、对象格式、重定位 |
| OS与装载 | 统一外部接口定义 | Linux、macOS、Android的系统接口、权限、加载字节 |
| LAN／MCP | 版本化调用、发现、身份和结果契约 | 每设备实际worker、产物、取消和恢复 |
| GPU／NPU | 可复用任务或算子语义 | 独立后端、驱动、内存与同步、真实硬件执行 |

全产品自持有还涉及作者工具、安装、并发、取消、持久状态和恢复。现存 Python／Rust 路径应在真实替代调用方通过原契约后再移除。REA 仍为229 OPEN／0 qualified／NOT_REVERIFIED；这描述该迁移账本的资格，并不否定已有有限产品场景的通过，也不能靠改字段关闭。

## 9. 本轮已经完成什么，下一步如何验收

### 已有结果与仍缺的结果

| 工作 | 已经核实 | 尚不能据此宣称 |
| --- | --- | --- |
| Hepta 产品源码 | 13 份官方正文实际读回并形成 1c4f；dbeb 又发布 35 字节 fixture 修复，cf0eb／3303／87537945 | dbeb 已完成整个 Source、Native 或安装；它自己的 Formal 已有独立通过 |
| 未引用作者 6e0909 | 一个生成器 hunk；静态八字节顺序／effects／边界审阅；30 输出、27×2 官方生成计划 | 新派生正文已生成，条件性 tick 已测得，原 2M 错误已修复 |
| 实际加载与入口 | metadata 156＝99 Source＋50 Native＋7 SMT，运行 0；Journal 另 4＋18；现有普通 CI 有相应入口 | 156 全执行，或 source job 总共只有 95 项 |
| 1c4f Formal | 原 15 API 记录全成功；152 唯一测试全 ok；114 抽象模型及 3 个 loaded 示例报告分列 | 全实现精化、无条件安全、dbeb 转签或未读 artifact 全部复核 |
| 1c4f Source／Native | Source 前置 5 方法中 1 成功、4 errored，共 5 error 记录；Core／Source95 SKIPPED；Native 仍运行 | Source 总体通过、已达到后续 95 项，或 Native 已终局 |
| Runtime Source58 | 347b 上 58／58、1.078s、原 streams 与 job 成功 | fee4c 自动继承通过，或 Rust／MCP／native 已通过 |
| VM 诊断 | 原 Source95 有两次 2M error；后继只运行两方法／三个 VM，4M 诊断 2／2 成功 | 产品预算已提高或优化候选已实际达到预测 tick |
| Runtime 格式修正与编译 | 原 fmt 首败保留；fee4c 已越过 fmt 和两组 check，Clippy all-features 返回 101；最后一项 NOT_RUN | 五命令全部通过、已知具体 lint 原因或已通过 Rust 测试／MCP |
| 原字节读取 | Rust 固定四成员 228762 B 闭合；旧 15 分片完整读回六正文 1406698 B | Rust 其余 180 项全 CRC，或旧 ZIP／full map／collector receipt 全读 |
| Host 准备与生产 | 原失败保留；ff02 原工作流 13 步成功，38867833 B artifact 正文待读 | 22 对象已逐件验收、当前 dbeb 平台通过或新 Mac／Android 执行 |

[产品源码][current-source] · [fixture 发布][fixture-fix] · [展开候选][word-unroll] · [Formal 独审][formal-exact] · [Source58][source58] · [VM 原诊断][vm-diagnostic]

Rust 原 ZIP 的全量读取器按 128 成员上限正确拒绝实际 184 项目录，旧拒绝与限制保留。新的固定选择读取器只解 191130 字节失败 summary、2120 字节 fmt command、35512 字节 stdout 和空 stderr，合计 228762 字节；目录、本地头及范围结构已核，只有所选四项做了 inflate／CRC。原 summary／command／streams 摘要闭合，足以定位四文件格式问题；不代表其余 180 项已经逐件校验。[四原件与读取范围][fmt-readback]

旧 de049 的 [15 分片矩阵 49106276605](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49106276605) 在整 run 和全部 15 job 成功后，才依原 inventory／无缝范围拼接六份正文；各原日志仅请求一次。它补齐旧 de049／e877 的文件，不替代当前 integrated13 或新 30 输出。完整 ZIP 的独立重哈希、full map 与 collector receipt 不在该次读取范围。[六正文与小索引][slice-readback]

### 当前原作业与接受顺序

以下记录各自最近一次实际观察；它们不是实时状态，快照已冻结于 18:08:54 UTC。

| 精确来源 | 原 run／job | 已观察状态 |
| --- | --- | --- |
| 1c4f Core source | 49137792711／151155469420 | 原 failure；前置 5 方法／5 error 记录，Core／Source95 SKIPPED；原日志一次已封存 |
| 1c4f Core native | 49137792711／151155469581 | 18:08:54 in_progress；89 条步骤中 49 条 completed，不等于整个门通过；原日志请求 0 |
| 1c4f Formal | 49137792693／151155469330 | 原 success，15 API 记录；只接受 1c4f 的限定范围 |
| dbeb Core source | 49140793024／151165016353 | 18:08:54 in_progress，23／26 步 completed；已过 fixture、再生成与 Core 检查 |
| dbeb Core native | 49140793024／151165015996 | 18:08:54 in_progress，13／89 步 completed |
| dbeb Formal | 49140793029／151165015469 | success，自己的原152唯一测试全ok；限定范围，非父结果转签 |
| 旧 048 的 ff02 | 49138842838／151158800305 | 17:59:06 success；13 步成功；原 artifact 未读，新对象独立接受 0，新设备执行 0 |
| fee4c 的 d8b22 compile-only | 49139513458／151160918815 | failure；Clippy all-features 返回 101，最后一项 NOT_RUN；原诊断成员待读 |

Source 原失败来自经 object.__new__ 建立的 HIAAgentService fixture 缺少 typed_workspace；dbeb 已实际补上 None，保留九个方法与全部断言。代码修复与后继通过分别验收。各项时间和结论来自 Root 的实际 API 与唯一原日志观察；原字节、读回范围和当前未完成项均写入可达的证据文件。[fixture 发布与原错误][fixture-fix] · [当前观察索引][current-observations]

1. **先收既有普通 CI 的原结果。** 更早的前置控制可以使 Core／大 Source 套件跳过；source 与 native 是并行 job，不能把一边状态推给另一边。Native 使用同次 fresh cold 的原 180＋3 秒 owner，较早 cold／keyword／caller 失败会使后续门 NOT_RUN。普通 CI 不提供旧独立 Source120＋3、Core180＋3 或 195／210 观察层的相同回执，不能移植这些生命周期保证。[精确入口与顺序][coverage]
2. **对 6e0909 完成官方生成，再检验优化。** 固定 30 输出，保留原 27×2 命令、断言及全部时间／容量界；取得实际正文和完整新树后，使用原 2M 条件检验两项 VM 错误及相关消费者。当前 metadata 还没有 run，三个预测 tick 与 20 consumer 容量只用于选择可验证的候选，不是成功凭证。[条件性分析及未读边界][word-unroll]
3. **完成 Runtime 编译与安装配对。** 先读回 fee4c 原 Clippy 诊断并按具体原因修复，保留原五命令和首败后 NOT_RUN；按实际结果决定尚缺的普通测试、nextest、release 和 MCP。绑定新 Hepta 正式目录、同源 cold B3、image／manifest、拒绝、未执行 ELF 与重启回放。Source58 和格式修正不替代实际配对。[编译后继][compile-successor]
4. **完成具体平台生产和设备验证。** 先读回 ff02 成功作业的准备／生产原结果；只有原六组件、请求、typed receipts 与 22 个实际对象匹配后，才能进入各目标真实设备验收。分别记录 Mac／Android ABI、工具、硬件、加载字节、oracle、退出与清理。旧六端点历史结果、关键词 38 项矩阵和部分阶段记录不自动覆盖新路径。[平台边界][host-current]
5. **继续完整自持有和实际字节证明。** 扩展一般 CFG、store、资源 join、分配、别名、返回、跨模块调用以及作者工具、worker、安装、取消、升级、持久状态与恢复。替代路径先通过真实调用方，再移除旧实现；Lean、SMT 与 loaded 示例只支持各自声明的性质和可信假设。
6. **测真实 agent／NDU 和性能收益。** 使用同任务、同预算、真实模型调用，对算法、布局及已有 MachinePlan 搜索；记录失败、token、构建、证明、运行、部署总成本。再判断哪些设备和任务优于合理配置的 Rust／C++。

REA 仍为 **229 OPEN／0 qualified／NOT_REVERIFIED**，它是迁移账本，不是语言完成百分比。没有关闭全部 blocker，没有证明整套代码重写或全行覆盖，也没有声称连续执行 40 小时或创建每小时续研任务。旧章节和旧结果保持历史原貌；Root 仅追加本轮记录，并将[当前状态 JSON](HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.json) 的当前指针切至 latest_followup_v28。

[architecture]: https://github.com/TrillionniumFoundation/Hepta/blob/cd81b3f627a39b91d3c0291a9258683d4521d104/docs/audit/HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.md
[bootstrap]: https://github.com/TrillionniumFoundation/Hepta/blob/cd81b3f627a39b91d3c0291a9258683d4521d104/docs/audit/evidence/a7a68d6-qualification-summary.json
[agent]: https://github.com/TrillionniumFoundation/Hepta/blob/cd81b3f627a39b91d3c0291a9258683d4521d104/docs/audit/HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.md
[ndu]: https://github.com/TrillionniumFoundation/Hepta/blob/cd81b3f627a39b91d3c0291a9258683d4521d104/docs/audit/HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.md
[formal]: https://github.com/TrillionniumFoundation/Hepta/blob/cd81b3f627a39b91d3c0291a9258683d4521d104/docs/audit/HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.md
[performance]: https://github.com/TrillionniumFoundation/Hepta/blob/cd81b3f627a39b91d3c0291a9258683d4521d104/docs/audit/HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.md
[platform]: https://github.com/TrillionniumFoundation/Hepta/blob/cd81b3f627a39b91d3c0291a9258683d4521d104/docs/audit/HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.md

[current-source]: evidence/v28/hepta-published-source.json
[runtime-format]: evidence/v28/runtime-format-publication.json
[source58]: evidence/v28/runtime-source58-acceptance.json
[vm-diagnostic]: evidence/v28/reference-vm-actual-diagnostic.json
[coverage]: evidence/v28/current-functional-entry-map.json
[host-current]: evidence/v28/host-048-dependency-modes.json
[compile-successor]: evidence/v28/runtime-fee4c-compile-publication.json
[fmt-readback]: evidence/v28/runtime-original-fmt-four-members.json
[slice-readback]: evidence/v28/old-derived-six-file-readback.json
[current-observations]: evidence/v28/decisions-observation-index.json
[normal-CI]: evidence/v28/hepta-current-normal-CI.json
[fixture-fix]: evidence/v28/execution-request-fixture-fix.json
[formal-exact]: evidence/v28/formal-exact1c4f-acceptance.json
[word-unroll]: evidence/v28/json-preflight-word-unroll-authoring.json
