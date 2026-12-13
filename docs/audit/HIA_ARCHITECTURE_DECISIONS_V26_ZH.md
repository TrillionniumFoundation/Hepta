# HIA 架构结论与下一阶段验收计划（V26）

冻结快照：2026-12-13T14:29:35Z；各作业最近观察时间另列，排队状态不代表已执行。

**HIA 已有独立的类型化抽象汇编语义、直接机器码路径和有限编译器自举；整套 Core、后端、服务和规范作者源仍未全部闭环。明确性质的形式化证明可增强安全性，但不能宣称无假设绝对安全、任意程序严格快于 Rust/C++，或一份产物通用于全部局域网设备。**

本轮固定作者候选为 Hepta [33bc191](https://github.com/TrillionniumFoundation/Hepta/commit/33bc191ca295e12ed76ba5a9aa47ca5d87f0d752)。Runtime 的 Typed 接口与真实 MCP 验收场景先基于当时 main13867 接合为 [09a0d28](https://github.com/TrillionniumFoundation/hepta-runtime/commit/09a0d28e3cf83547336834d9de26ec3f635440ea)，父提交为六文件接口补丁 666101e。随后实际读取发现两仓 main 已分别前进到 [f501602](https://github.com/TrillionniumFoundation/Hepta/commit/f501602a677fc4fc85ea8344299f1e94c1e555c4) 与 [388d668](https://github.com/TrillionniumFoundation/hepta-runtime/commit/388d6685cab454080ddbe18b1998600a28bb0060)，包含新的 leaf 路径和生命周期改动；33bc／09a不等于当前main。已冻结这两份main作三方整合，保持双方能力，旧候选仍按自己的源码身份验收。本轮候选尚未合 main 或启用生产。整树清点、原字节复核、加载定义、实际测试和设备资格分别计数。[Hepta 源码提交](evidence/v25/source-runtime-publication.json) · [Runtime 候选提交及完整树](evidence/v26/runtime-typed-harness-publication.json) · [当前主线整合冻结](evidence/v26/current-main-integration-summary.json) · [当前原件索引](HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.json)

| 目标 | 判断 |
| --- | --- |
| 独立智能汇编语言 | 有独立类型与语义；智能主要来自 agent 契约和优化流程 |
| 直接机器码 | 有有限直接后端，每个目标与 profile 单独声明 |
| 整套自举 | 部分真实自举已成立，完整作者源和产品服务闭环未完成 |
| 新 agent 经 MCP 学习使用 | 已有11工具；新 Typed 目录、同源安装和真实 MCP 场景仍须验收 |
| AI 主导优化 | 候选搜索可交给 agent，确定性翻译与独立接受检查仍必需 |
| NDU 宏观优化 | 可管理预算和次序，真实模型参与的净收益未证实 |
| 绝对安全与超越 Rust | 只能就明确性质、语义和假设比较，当前没有全系统证明 |
| 全局性能胜过 Rust/C++ | 有局部结果，没有普遍胜出证据 |
| 同源跨全部设备 | 可移植源分别生成各ISA/ABI/OS产物，通用支持未完成 |

## 1. 语言独立性与直接机器码

HIA 可以准确称为面向 agent 的、带类型和显式控制流的抽象汇编语言。它具有自己的表示、整数语义、类型及控制流约束；语言是否独立，不取决于首个编译器用了什么实现语言。已有直接后端能生成机器指令和目标文件，指定路径无需先转成 C/Rust 再调用其编译器。[语言与直接后端范围][architecture]

“抽象汇编”仍需要确定的降级、寄存器／栈安排、调用约定和对象封装。Python 构建驱动、Rust 服务和 HIA 目标代码可以同时存在，须按实际职责说明。有限原生入口不依赖某些宿主语言运行时，也仍依赖它所声明的操作系统、机器、装载和引导条件；不能把六命令入口的性质推广到整个安装产品。

因此，“独立语言”“直接生成机器码”“汇编器由HIA实现”“整个产品由HIA维护与运行”是四个不同验收项。指定原生Linux x64入口已有capabilities、verify、compile、render-assembly、assemble、check-assembly六条命令路径；这支持有限独立后端，不能由命令存在推定所有target/profile/系统服务均已自持有。

## 2. 自举闭环到了哪一层

原资格中已有 B1＝B2＝B3，以及修改源码后得到另一组稳定产物的证据。这支持固定源码闭包和受支持语言子集的可重复自举，价值明显高于复制既有二进制；它没有证明引导种子绝对正确，也没有完成全部作者工具和服务的迁移。[原自举与所有权边界][bootstrap]

需要分别验收编译器自身、后端、Core、服务调用方、打包安装、升级恢复和规范性作者源。一段由 Python 生成、随后真正以 HIA 机器码运行的组件，可以具有 HIA 执行所有权；其维护权威仍可能属于 Python 生成器。文件后缀、文件数和固定点都不能换算为“整个项目重写完成百分比”。

v4已将模块JSON表示、类型/effect编码、import/export与完整模块包写入交给HIA，沿用已有renderer、对象生成器和链接器。本轮又加入20文件借用资源片，并合入两段工具说明修正和两文件阶段诊断，形成65作者路径的统一候选。完整树有3279文件、85674995字节；10允许派生路径、75联合发布路径、22 selectors／129 definitions 的实际元数据接受状态见本版第9节；定义加载不计作测试执行。[本轮发布](evidence/v25/source-runtime-publication.json)

借用资源片保留原f15→f37正文：2函数、2块、76操作、一次调用。HIA原本已有这些函数；新工作是将它们接入显式资源ABI、多模块对象与链接路径。mutbuf内部仍占16字节，effect mask14不变，新增u64借用适配器与实际入口描述符。完整工作区准入、切片、文件管理和规范性生成器仍有宿主职责。五份原来缺失的HIA资源已在新65官方生成清单中取得实际大小、SHA256与Git身份；完整正文仍须取回并纳入真实产品提交。[源码根审](evidence/v25/resource-module-root-review.json)

入口描述符及桥接检查绑定对象、符号、签名、effect和镜像；工作区、完整内部Core与模块图由构建回执和adapter另行复核。这些绑定不能证明任意外部指针有效。原测试设置qualification_seconds=2，清理和外层运输另有边界；**没有独立native RAM上限**，参考实现16MiB不能写成原生内存隔离。一般CFG、store、资源join、分配、资源返回与更广别名／传递闭包仍须后续验收。

## 3. 新 agent 从哪里学会使用它

已有11项HIA工具和版本化目录。新agent应先读取准确schema与hia_describe返回的语言、profile、目标和资源，再读取定义、示例、限制与诊断，最后创建候选、验证和构建。工具名相同不表示所有profile都支持执行、证明、采用或回滚。[入口与学习边界][agent]

第一版Runtime候选基于当时main13867集成，保留16个原配置字段及原类型，增加7项Typed管理员选择，共23项；七项须全有或全无、默认关闭。现有生命周期和String形式的execution profile验证保留，没有混入旧分支额外15个ARM字段。三套原测试文件逐字作为前缀保留，新增13个普通Rust测试定义，新增测试实际执行为0。独立复核确认旧字段类型、String profile和关键生命周期正文保留。[main兼容性](evidence/v25/runtime-main-compatibility.json) · [六文件根审](evidence/v25/runtime-main-typed-root-review.json) · [独立源码复核](evidence/v26/runtime-current-main-peer-review.json)

Typed只接受明确选择的compile-only工作区profile。完成的emit绑定未执行x64 ELF；verify仅允许Core admission；不把marker当作跨模块机器精化证明，不启用evaluate/adopt/rollback。官方生成器两段说明已与当前Runtime对齐；这两段说明补丁本身没有改变11工具的参数、结果或ARM schema。新65原元数据另明确记录：相对更早9e6目录，hia_candidate与hia_emit的输入schema已经变化，正式生成catalog必须同步，不能继续把旧目录视为兼容。实际新目录正文、family/REA/format、Rust CI及真实安装配对仍须验收。[说明片复核](evidence/v25/generator-description-peer-review.json)

两文件场景补丁已实际推送为09a0d28；它尚未包含后续main388d的新增改动。它把现有真实SSH/stdin MCP集成入口扩展为显式选择的三所有者Typed工作区场景：读取官方目录与示例，导入两个模块，执行Core准入，构建未执行ELF，保存工作区/Core/图回执及10份实际构建文件，拒绝当前profile未支持的机器证明与evaluate/adopt/rollback，再重启原配置并复核同一emission key的回放。它不是把四角色借用资源profile套到三所有者路径上。[集成入口](https://github.com/TrillionniumFoundation/hepta-runtime/blob/09a0d28e3cf83547336834d9de26ec3f635440ea/tests/hia_native_helper_mcp_integration.py)

Root复核发现该场景初稿把安装清单所在目录与镜像所在目录加入读许可范围；最终补丁已缩到六个**精确文件路径**。三个清单及三个镜像都须真实普通文件、身份稳定并匹配固定摘要，真实安装清单与worker/backend/catalog身份只能来自实际worker结果。原40个Source控制定义和正文保留，新增7个，合计47个；本轮7项尚未执行。[根审](evidence/v26/runtime-typed-harness-root-review.json) · [独立复核](evidence/v26/runtime-typed-harness-peer-review.json)

这些是实际提交的测试和控制代码，尚不是新的MCP通过结果。正式catalog、同源cold B3、三份镜像／清单、实际安装worker/backend及新Runtime产物配对仍待生成和验收。现有两个工作流仍固定旧Hepta7486880；没有因增加可选参数就自动覆盖新Typed场景。正式资格须显式传入真实新产物，保留原来worker、传输、读取和清理边界。

MCP提供上下文、工具和资源的发现与交换，不规定模型如何学习或优化。Agent的稳定入口应为版本化语义和工具契约，直接后端位于契约之后；只暴露机器码生成命令不足以教会模型使用新语言。[MCP官方架构](https://modelcontextprotocol.io/docs/learn/architecture)

## 4. Agent 与 NDU 应负责什么优化

Agent 适合提出算法、数据布局、分块与机器计划，NDU 可安排候选搜索、证明顺序、预算和停止条件。后端仍负责确定性翻译；独立检查和实际测量决定是否接受候选。优化由模型提出，不会自动消除规格、验证器或目标实现的错误。

可以把优化搜索放在agent侧，让后端处理确定性合法化与编码。仓库已经实现受限的显式机器计划：block-layout v1及machine-plan v2／v3／v4，涵盖块／函数顺序、r10／r11 scratch置换、有限立即数与select实现、对齐及显式标量寄存器赋值。当前检查器会绑定已重验Core，检查闭块内包含定义点的活跃区间，要求边参数先存临时槽再写目标；v4只对明确leaf白名单开放r8／r9，并保留ABI固定寄存器约束。已有选择到HIA原生machine-plan组件的适配入口。因此下一步是扩展现有计划与证明的覆盖范围、约束链和成本评估，不能将机器计划整体描述为尚待从零增加。该检查器验证给定分配，不自行搜索最优分配或证明收益，也不等于通用全局优化器。[现有计划及独立活跃区间检查](https://github.com/TrillionniumFoundation/Hepta/blob/f501602a677fc4fc85ea8344299f1e94c1e555c4/hepta/hia_machine_plan.py) · [HIA原生适配](https://github.com/TrillionniumFoundation/Hepta/blob/f501602a677fc4fc85ea8344299f1e94c1e555c4/hepta/hia_machine_plan_native.py)

历史上确有新会话 agent 通过工具完成有限数学任务的观察，但不能由此证明它训练时从未接触 HIA，或对任意程序都可靠。保留的64例 NDU 选择器实验中模型调用为0，候选选择相同且 NDU 路径更慢；普通 NDU CI 通过也不等于真实 agent 已产生净优化收益。[Agent 与 NDU 原范围][ndu]

下一阶段应对同一批任务、同等预算比较普通策略和 NDU，记录失败、超时、模型 token、构建、证明、测量及部署成本。目标程序快了多少与获得该产物花了多少成本必须分别报告；未知项继续记为未知。

对反复运行的程序，先比较“调用次数×每次节省的时间”是否覆盖新增搜索、构建、证明、测量和部署时间，再分别比较token与费用。一次性的很小内核可能不值得昂贵搜索；长期服务或固定硬件上的热点更可能摊薄这部分成本。这是实验设计上的判断，不是已测得的NDU收益。

## 5. 形式化安全、可信计算基与 Rust 的比较

可承诺的是明确语义模型和假设下的具体性质，例如有限函数的结果、规定的内存约束或实际供给字节与 Core 的对应。必须继续串起用户规格、Core、降级、目标对象、链接／ABI、真实加载字节和服务状态；其中一层成功不能代替其他层。[证明与可信基][formal]

例如，将无符号定宽乘法改成左移，必须保持相同的溢出语义；只有数学公式相似还不够。去掉数组边界检查，则必须证明所选执行域内的全部索引条件，或保留可检查的前提。静态证明能省去已经证明多余的运行时检查，但不会自动免费提供所有输入、并发、外部资源和硬件环境下的安全性。

现有114项抽象 Lean 定理不能直接变成完整实现精化证明。旧翻译验证的 v1–v7 范围不能转给 Typed v8 跨模块调用；新 v8 leaf 的20项 Source／7项 SMT 定义仍须在最终精确源码上实际验收。源码复核已确认33bc中的leaf、测试及formal文件与此前审查版本逐字一致，并保留既有固定Z3工作流入口；源码一致和入口存在仍不等于新作业通过。[最终源码边界](evidence/v26/v8-final-source-boundary.json)查询文本、hash 和 solver 回执也不能一概称作由独立小 checker 验证的证明证书。

可信基仍包括适用的语义和检查实现、编译／解码／证明工具、链接与装载、OS、硬件和明确外部假设。原生 RX 映射不等于 OS 隔离沙箱。有限 HIA 功能证明可能强于仅编译普通 Rust 对某项业务性质的保证；公平比较须使用相同程序、性质和环境，也允许 Rust 使用验证工具。无条件绝对安全不能成为这一阶段可勾选的成果。

可以把“难以信任的优化搜索”放在agent侧，把最后接受权放在小而独立的checker中；但必须证明实际机器字节与批准语义对应。编译器、汇编器或模型换了名字都不会自动消除这条证明责任。Lean官方同样保留逻辑、checker实现、规格正确性与隔离等假设；使用native计算证明还会扩大可信基。[Lean证明验证](https://lean-lang.org/doc/reference/latest/ValidatingProofs/) [CompCert语义保持](https://compcert.org/)

## 6. 相对 Rust／C++ 的性能结论

已有数据支持局部优势和局部劣势，并不支持普遍胜出。历史三内核记录中，leaf v2 的 quad 对两种对照较好；bitmix 对 Rust 较好、对 C++ 较差；affine 没有全面优势，canonical 路径还明显较慢。这些有限、特定源码和 ABI 的观察不能转给当前默认 MCP 或新 Typed 链；其中私有保留原件的复核范围也须继续注明。[性能口径和保留数据][performance]

相同 ISA 上不同语言可以产生相同机器码，因此“每个程序都严格更快”不能由语言身份保证。下一次测量应覆盖循环、内存、调用、向量化、并发和真实应用，使用同语义、同目标、合理优化配置，记录硬件与干扰条件，并把搜索及验证成本纳入收益判断。

将高层优化交给agent，并不消除指令选择、SSA消解、寄存器/栈安排、调用约定和链接等确定性工作。LLVM公开的后端结构展示了这些职责；HIA可以选择更小、更透明的实现，但仍须把相应决策做对。[LLVM后端文档](https://llvm.org/docs/CodeGenerator.html)

## 7. 跨平台和手机支持

历史 Linux x64、Mac ARM64、Android ARM64 的有限标量内核已有真实运行和部分 ABI／加载字节证据。它们支持相应源码、目标和设备上的有限能力，不覆盖完整 App、所有 Core 操作或全部系统接口。[平台矩阵][platform]

当前平台生产仍未取得新22对象或新设备执行。Host642原run已真实失败，后续producer被跳过；原日志只给出15,674字节preparation-summary的摘要，不能确定本次具体失败路径或子条件。其独立只读任务39bd406只用于取回该322,984字节ZIP，保持60+3秒和既有5MiB上限，不重跑Host。最近原观察仍为排队，尚未取得这次原ZIP字节。[本次原失败](evidence/v26/host642-original-once-receipt.json) · [取回任务发布](evidence/v26/host642-small-zip-carrier-publication.json)

兼容性复核已完整比较048生产源与e857消费源的hepta/包清单：217个Python文件、3,367,789字节的路径、Git blob及大小全部相等。这是清单与内容身份关系，不是217份新正文的逐行审计，也不产生新设备资格。消费分支随后前进到837f428，改变5个路径，包括ARM proof实现；因此原048/e857等式不能直接转给新分支头。新的原作业与旧e857的5 runs／7 jobs分别记录，未读新原stdout的阶段不能声明实际checkout已核实。[固定消费范围](evidence/v26/platform-minimum-acceptance.json) · [新分支边界](evidence/v26/consumer837f-original-boundary.json)

Android 的 Bionic／JNI、应用生命周期、系统权限、GPU／NPU，及 Windows PE、其他 ABI、手机本机编译均需独立接入与验收。x64 主机生成 ARM 对象，也不等于编译器已经在 ARM 手机上原生运行。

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

### 实际提交与实际运行分开记录

| 项目 | 本版已核实 | 尚未取得 |
| --- | --- | --- |
| Hepta统一作者源33bc191 | 65作者路径；完整3279文件树；借用资源模块、工具说明和阶段诊断已发布 | 官方派生正文进入真实产品提交，以及同源资格 |
| Runtime09a0d28 | 六文件Typed接口＋两文件真实MCP场景；16旧字段保留；7显式参数；新13个Rust、7个Python定义 | 新增测试运行、新catalog和真实安装配对 |
| 新65原元数据 | 原run49106885661成功；owner/launcher PASS，43.642904451秒；Root独立恢复176原件／220437字节 | 完整summary、retained inventory、collector receipt、10派生正文 |
| 新生成源码身份 | 实际65＋10＝75；3284文件／86819881字节；完整map按原SHA和Git身份精确重建，独立树4ff0e463…一致 | 10派生正文仍未取得，正式产品commit仍未生成 |
| 加载与资格 | 22 selectors／129唯一定义＝95 Source/库存/契约＋27 Native＋7 SMT；Core静态闭包39 | 产品测试实际执行0；Core、cold、native、solver及Runtime配对均未资格化 |
| 平台准备 | 本次642原失败与producer跳过已保全 | 完整诊断的具体失败条件、22新对象、新Mac/Android执行 |

[新65独立原件复核](evidence/v26/new65-actual-root-review.json) · [176原始正文](evidence/v26/new65-selected-originals.json) · [完整map重建](evidence/v26/new65-reconstructed-full-map.json) · [独立重建复核](evidence/v26/new65-full-map-peer-review.json)

原紧凑summary实际仍为159488字节，超过未改动的128KiB单件界，因此没有被inline取回。Root已取得完整owner、launcher、freeze、projection、generated inventory、Core静态闭包和loader等小原件；没有把未见的summary、全部命令正文或CRC写成已核实。完整map已有与原大小、SHA256、Git blob完全相等的重建字节，不能继续写成“没有完整字节”，也不能把重建描述为从ZIP下载。[缺件精确清单](evidence/v26/new65-recovery-inventory.json)

取回任务273da636已推送：只检查固定6955440字节原ZIP和中央目录，不打开成员、不重跑原生成。提交前以176原字节和75已知出版路径核算：完整一致的目录即使把未知项最小化，旧pretty编码也至少131193字节，会超过131072上限。最终仅把这一处中央目录JSON改为保留全部字段和值的compact排版；共享writer、大小与时间限制不变。92516字节只是相同最小化模型的compact下界，不能据此预测实际大小或保证通过。[实际发布](evidence/v26/new65-archive-probe-publication.json) · [独立复核](evidence/v26/new65-archive-probe-peer-review.json) · [容量证据](evidence/v26/new65-central-capacity-evidence.json)

### 接下来的具体接受条件

**前置整合：固定两仓实际main，保留双方功能。** Hepta f501与33bc完整树有202个路径差异：19个仅在main、91个仅在作者候选、92个双方内容不同；共同祖先为4eb5d124。Runtime388d相对13867有17个改动路径，与八路径Typed候选的5个路径重叠。已有main中的leaf执行、编译服务、协议、证明路由和bounded lifecycle必须保留。整合后的树、正式生成目录和资格重新建立；旧树结果不自动覆盖它，也不以整树替换或手写目录并集跳过冲突。[冻结主线与完整差异](evidence/v26/current-main-integration-summary.json)

**第一，取得正式派生文件并发布同一源码树。** 取回10份生成正文，逐份核对完整大小、SHA256、Git blob与CRC，在33bc作者树上形成精确4ff0e463源码树。正式工具目录为328076字节／Git0f89d8caba3d6b0c4e8a0a9956910d63af483df3；不手写代用品。summary、retained inventory、collector receipt另按原身份核对。旧de049六正文的既有15段任务独立保全，不能替代新65。

**第二，尽早运行同源Source、Core和fresh cold。** 原Source95、完整Core、fresh-cold入口支持经验证的source export，可以先从固定33bc物化官方输出，核对完整map与10原pins，再调用原入口、断言和期限。Source95来自这次14类的实际定义清单；旧另一次“95通过”不继承。完整Core不能略过，也不能套用metadata的30秒子命令界。Formal的exact HEAD／clean规则、完整普通Source workflow的干净生成文件规则保留，等待真实产品commit；不另造私有commit充当已发布资格。 独立14文件执行器已实际发布为[55c82c7](https://github.com/TrillionniumFoundation/Hepta/commit/55c82c72062cfb0759746f5a6f19a26234238680)，[原资格作业49121507063](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49121507063)／job151103644647在2026-12-13T14:28:13Z的观察仍queued、0steps。复核发现的两处重复future import已作最小修订并通过严格差分和独立静态审查；实际Python解析和测试结果等待该作业。Source120+3、完整Core新180+3外层、cold原180+3及195／210捕获界均保留。[发布与原API](evidence/v26/early65-qualification-publication.json) · [独立复核](evidence/v26/early65-qualification-peer-review.json)

**第三，验收合入当前主线的Runtime控制与真实场景。** 09a上的47项Source控制已有独立、默认关闭的执行稿；它因main388d新增功能而保持关闭，先把八路径Typed改动三方前移，保留当前main的leaf目录、生命周期及原测试。实际整合后的测试数量与源码树重新绑定，不能预设仍是47项。随后由实际整合的Hepta源码正式生成catalog，再运行family、REA、格式和Rust检查，取得同源cold B3、三份image／manifest与实际安装身份，执行Typed工作区、Core准入、未执行ELF、拒绝及重启回放场景。0f89目录仅属于33bc→4ff0这份固定候选，不能覆盖388d的新leaf目录；09a的两旧工作流仍固定7486880，也不能描述为当前main的工作流状态。

**第四，验证借用资源与原失败修复。** 新借用片的5项Source、4项Native绑定同一生成源及实际产物。关键词资格保留38项矩阵和180＋3秒；原32个completed/PASS、6个pending只是标签，真正慢阶段由已加入的诊断记录确定。Native6的Path修复也需新的实际资格。原失败不因补丁存在而自动关闭。

**第五，完成平台产物和设备验收。** 先读本次642的15674字节诊断，确定具体路径及失败子条件，修复首因后生产22个真实对象。使用匹配源的consumer，核对Mac/Android最终及加载字节、ABI、独立预期、退出和清理。048/e857的217文件相等只限该组合；837f改变ARM proof，须另绑定。新对象及设备执行当前仍为0。

**第六，继续整套自持有。** 有限片通过后，扩展一般CFG、store、资源join、分配、别名、传递调用与资源返回，迁移规范作者源、安装、实际调用方、取消、升级和恢复。编译器125函数／1470块／8136操作、f47的14函数／55块闭包、helper-v2的71／858／4640属于不同范围；模块化必须解决真实容量与接口问题。

**第七，补全证明与真实收益实验。** 将精确定义的性质证明接到实际编码、链接、ABI与加载字节；把真实模型参与的NDU和基线置于同任务、同预算比较，公布失败、超时、token及完整成本。无条件绝对安全、任意程序严格快于Rust/C++、一份二进制适配所有设备，不是现有证据支持的有限验收目标。

REA仍为229 OPEN／0 qualified／NOT_REVERIFIED。这是迁移账本状态，不能由文件数换算重写百分比。本轮没有把代码发布、元数据、读取器控制、测试定义或排队作业混成“所有blocker闭合”，也没有创建每小时续研任务。实际作业身份及最近原观察见[当前状态JSON](HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.json)。

[architecture]: https://github.com/TrillionniumFoundation/Hepta/blob/cd81b3f627a39b91d3c0291a9258683d4521d104/docs/audit/HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.md
[bootstrap]: https://github.com/TrillionniumFoundation/Hepta/blob/cd81b3f627a39b91d3c0291a9258683d4521d104/docs/audit/evidence/a7a68d6-qualification-summary.json
[agent]: https://github.com/TrillionniumFoundation/Hepta/blob/cd81b3f627a39b91d3c0291a9258683d4521d104/docs/audit/HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.md
[ndu]: https://github.com/TrillionniumFoundation/Hepta/blob/cd81b3f627a39b91d3c0291a9258683d4521d104/docs/audit/HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.md
[formal]: https://github.com/TrillionniumFoundation/Hepta/blob/cd81b3f627a39b91d3c0291a9258683d4521d104/docs/audit/HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.md
[performance]: https://github.com/TrillionniumFoundation/Hepta/blob/cd81b3f627a39b91d3c0291a9258683d4521d104/docs/audit/HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.md
[platform]: https://github.com/TrillionniumFoundation/Hepta/blob/cd81b3f627a39b91d3c0291a9258683d4521d104/docs/audit/HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.md
[runtime]: https://github.com/TrillionniumFoundation/hepta-runtime/commit/23aa91f83e29c2da9f7cf70516b797fdf91fac92
[catalog]: https://github.com/TrillionniumFoundation/Hepta/blob/cd81b3f627a39b91d3c0291a9258683d4521d104/docs/audit/evidence/v22/runtime-typed-catalog-dependency-review.json
[consumer]: https://github.com/TrillionniumFoundation/Hepta/pull/1298
[host]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/49079560780
[metadata]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/49079230701
[repairs]: https://github.com/TrillionniumFoundation/Hepta/commit/c6731872ef49825d557d4126a0d04dedd4c7613d
[runtime-preview]: https://github.com/TrillionniumFoundation/hepta-runtime/commit/fbf1a551202bdb0b3270f331b08ff9485e5a64db
