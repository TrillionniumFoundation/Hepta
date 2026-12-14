# HIA 架构判断与持续实现 V36

本版接续 [V35 固定报告](https://github.com/TrillionniumFoundation/Hepta/blob/866238c54da51ff5e759e06dbe9f5e37f7fcdbc2/docs/audit/HIA_ARCHITECTURE_DECISIONS_V35_ZH.md)。审计区分完整文件库存、重点实现审阅、静态检查、原生执行、正式证明和部署观察。完整源码树核对不等于每个文件已完成语义证明；通过记录只归属于其实际提交、方法和目标。

## 一、九个问题的结论

**HIA 已具备独立的抽象汇编语言身份和有限目标的直接机器码路径。整套后端和服务的 HIA 自闭环仍在实现；现有证据不能支持绝对安全、任意程序普遍快于 Rust/C++，或一份二进制覆盖所有设备。**

| 问题 | 判断 | 实际边界 |
|---|---|---|
| 是否是独立的智能化汇编语言 | 独立语法、Core、类型、SSA、效果和资源语义已成立；“智能化”适合描述 Agent 驱动的开发与优化方式。 | 宿主实现与语言身份是两个问题。存在 HIA 源码不证明宿主职责全部被替代。 |
| 是否能直接生成机器码 | 受限目标和 profile 已有直接发码、对象、链接与装载证据。 | 直接发码不免除指令选择、寄存器/栈、ABI、符号和重定位的正确性责任。 |
| 能否自己实现整个 backend Core | 原生自举链和多个后端职责已有实际结果，完整 f0 公共路径正在补齐。 | 完整原 f0 实际自编译、全部宿主服务替代、移除旧实现后的恢复构建，须分别验证。 |
| 是否需要 Runtime/MCP | 需要可发现的契约、样例、能力查询、诊断和构建接口；现有11工具是基础。 | 工具被列出不等于该 profile 授予所有操作。资源编译尚不授予资源目标执行或采用。 |
| 能否由 contextual AI 完成优化 | 可把算法选择、布局、特化、跨模块改写和搜索预算放到 Agent。 | 必须保留确定的 lowering/发码和独立验收；模型信心不替代证明或测量。 |
| NDU 能否宏观优化代码 | 可优化 Agent 动作、验证预算、候选选择与停止策略。 | 选择器与离线合同没有证明真实模型净收益或全局最优。 |
| 能否绝对安全并超越 Rust | 可在明确假设下证明超出类型安全的具体应用性质。 | 抽象模型不是整个实现到 ISA/OS/硬件的证明；Rust 也可与形式化工具组合。 |
| 能否全局优化并超过 Rust/C++ | 固定任务、数据和硬件上可能找到更优实现，应公平对照。 | 没有任意程序的普遍优势；达到目标最小实现的程序未必还能提升。 |
| 一套代码能否覆盖所有设备及手机 | 共享 Core、分目标生成、将平台服务放在明确接口后是可行方向。 | ISA、ABI、对象格式、系统库、App、GPU/NPU不能由局域网可达自动解决。 |

历史实现、原失败和平台原件仍见V35。本版只按明确的新证据更新，不把静态候选转成运行资格。

## 二、直接机器码与 Agent 优化怎样分工

HIA 当前更准确的定位是**有类型、效果和资源语义的抽象汇编**。它比每个操作对应特定CPU指令的传统汇编更高一层：同一Core仍需目标合法化、指令选择、寄存器与栈布局、调用约定及编码。称它为assembler不会消除这些职责。[LLVM公开后端文档](https://llvm.org/docs/CodeGenerator.html)

“不用LLVM发码”“不依赖外部assembler”“不运行启发式盈利优化器”“没有编译阶段”是四个不同陈述。前三项可以按路径实现；输入不是完全确定的目标字节时，第四项不能由改名实现。链接器、系统库和宿主文件服务也须单列。此次保留契约区分了直接发码、GNU ld链接与仍未自举的宿主职责。[保留契约观察](evidence/v36/live-hia-contract-projection.json)

建议保留尽可能小、确定、可检查的语义到机器码路径。Agent按上下文选择算法、数据结构、布局或指令策略，每次形成新的候选身份。Verifier判断规定的语义和权限，机器码检查与测量链核实际字节和收益，采用逻辑只选择满足这些条件的候选。

| 层次 | 职责 | 仍需独立完成 |
|---|---|---|
| Agent / NDU | 提出改写、选择实验、分配预算、决定继续或停止 | 语义检查、机器码身份、真实测量 |
| 语言与 Core | 类型、控制流、效果、资源、可移植语义 | 每个目标ABI和系统服务 |
| 确定后端 | 合法lowering、ABI、对象和机器码 | 证明每个候选有性能收益 |
| Verifier | 在明确模型与假设下检查规定性质 | 未建模的环境、驱动和硬件 |
| Runtime | 能力、来源、任务身份、预算与结果观察 | 新目标自己的执行和部署资格 |
| 基准与采用 | 同任务正确性、性能、成本与回退比较 | 普遍最优或任意程序优势 |

复杂搜索可以移出编译器，确定后端仍需审计。若Agent负责寄存器、布局与调度，应把决定表达为可检查的机器计划。


下面是建议的职责关系；它表示目标架构，各目标的实际开放范围仍以工具契约为准。

```mermaid
flowchart TD
    A["任务、硬件与预算"] --> B["Agent / NDU 提出候选"]
    B --> C["HIA Core 与显式机器计划"]
    C --> D["确定性后端与链接"]
    C --> E["独立验证器"]
    D --> E
    E -->|通过| F["原生测量与成本核算"]
    E -->|拒绝| B
    F --> G{"满足采用条件"}
    G -->|是| H["采用并保留可回退版本"]
    G -->|否| B
    H -.反馈.-> B
```

## 三、自闭环须覆盖完整职责

自闭环至少有四层：语言能表达编译器；HIA生成的编译器能编译HIA；它能重建完整编译器并产生一致后继；移除已替代的旧实现后仍能构建、安装、运行和恢复。有限输入上的固定点只覆盖其中一部分。

完整原f0保持466227字节源码、125个可达函数、1470个块、8136条操作和1849个调用。入口是有序readbuf / mutbuf / mutbuf，返回u32；其余124个函数返回u64。f110的bool是参数和内部值，不是返回类型。五处fill_range、f45直接尾调用及mask14效果保持原样。历史B0方法在新image选择前的路径类型错误及五次编译观察继续保留；那不是五次目标执行。[V35自举边界](https://github.com/TrillionniumFoundation/Hepta/blob/866238c54da51ff5e759e06dbe9f5e37f7fcdbc2/docs/audit/HIA_ARCHITECTURE_DECISIONS_V35_ZH.md)

### 已确认的容量问题

原v2规定每个payload不超过1MiB，合计不超过2MiB。完整输入和工作区占466227 + 1048576字节，输出只剩582349字节。同96c2源码的原CI artifact中，完整B3原字节为673413字节，SHA256为9f5b9d548974b60156912bc56a9660a62a87b8021f8be3db305ad99d0c0e9c3e；相差91064字节。

这是同源CI二进制的完整读取，不再只是旧报告长度；它仍不是待执行新方法自己的fresh B3，也不能替代新f0输出。准确结论是旧预算无法容纳这份已观察的对照，完整成功不能预先填写。[原MCP主审与B3观察](evidence/v36/runtime-5ea30-mcp-root-review.json)、[字段与字节投影](evidence/v36/runtime-5ea30-mcp-semantic-projection.json)

原2MiB是已登记的产品内存契约，不能只改实验脚本并沿用旧authority。新实现采用独立compiler-owned三缓冲区配置，仍限定完整原f0、R/W/W顺序、每区1MiB和原目标2秒。完整输入加两个1MiB可写区共2563379字节；3MiB仅是三个payload的合计界，不是整个进程RSS上限。

新配置重建原workspace、核对象/描述符及来源，建立自己的只读输入、独占可写区和实际不相交检查。旧v2代码证据继续标UNEXECUTED，不授予新内存权限。审查发现Python普通相等比较会合并不同JSON类型，最终policy改为有限canonical JSON精确比较，四个provenance数值及两个ABI尺寸均要求真正的int；各次候选和Source结果保留原身份。最终9路径候选已补齐Source selector，12个纯Source/安装清单控制通过，正式生成器的六条生成/检查命令成功；独立主审核过全部补丁、来源登记及生成差异。[最终Source主审](evidence/v36/compiler-owned-final-root-review.json)

正式生成包装器在六条命令完成后因自己的新增路径判断错误exit1，后继只读检查另行验收；首次Source包装器也因标准库ctypes初始化被拒而在测试前停止。这些原方法失败保留，不写成整次无失败。该Source候选已发布为[16c0d20](https://github.com/TrillionniumFoundation/Hepta/commit/16c0d20089eefc270a65229c18b2c42fc9ae61b2)，独立peer同意Source范围发布。新配置尚未执行原f0。实际一次纯Source子集计时显示：本地Python3.12.16导入0.110秒、完整workspace重建4.513秒、canonical序列化0.975秒，合计5.599秒；此子集已超过原2秒owner，完整适配器还包括其它检查和执行。不能外推托管3.14.10速度，当前明确HOLD，另做保持完整原字节的性能修复。[原计时](evidence/v36/compiler-owned-reconstruction-original.json)、[方法](evidence/v36/compiler-owned-reconstruction-method.py)、[发布与范围主审](evidence/v36/compiler-owned-publication-root-review.json)

正式清单、真实公共构建、原期限内的完整前置检查、小输入执行和全输入自编译须按最终新源验证。Source检查和容量算术均不是目标成功。新的适配器仍包含宿主Python，不计为整套HIA宿主替代完成。

### 实际执行的完成条件

先确认固定源码、实际工具身份、同源fresh cold及四个native owner，再通过公共builder生成完整f0对象和链接结果；构建回执仍是UNEXECUTED。随后分别编译固定小输入与全部原输入，各核完整输出和未写尾部、只读输入、canary、对象/源码前后身份及原owner清理结果。

wrapper status、进程退出值、逻辑编译长度不同。INVALID、NO_SPACE、期限耗尽和输出不一致保留为各自非成功结论。小输入结果不证明完整自编译；完整编译器自编译也不证明JSON、文件、安装、服务及全部工具后端已由HIA接管。

## 四、Agent发现和实际MCP

新语言不依赖模型预训练里已有其知识。Runtime应提供版本化语言说明、类型/操作、目标能力、最小样例、诊断和明确schema。MCP适合承载发现与调用；协议不证明编译器或模型建议正确。[MCP tools](https://modelcontextprotocol.io/specification/2025-06-18/server/tools)

现有11个HIA工具形成发现、读取、上下文、检查、候选、验证、生成、评测、采用和回退接口。Agent须先读实际profile能力。目录中有evaluate/adopt/rollback，不代表每个资源profile开放这些操作。Agent的入口应绑定版本、目标profile、源码/机器计划和来源摘要；直接机器码是后端能力，原始地址、任意宿主指针或未经验证的字节不应成为语言学习接口。模型可先获取最小规格和样例，再提交检查、按诊断修正，获得构建与证明回执后请求该profile实际允许的评测。它不需要先重新训练才能读懂新语言，也不能凭发现结果自行增加权限。

原Runtime5ea30 / Hepta96c2 MCP留下完整结果：Python五组90个唯一测试名OK，cold11、语言1242通过；Typed和Resource各40项true，存在重叠，不能合计80个独立检查。完整报告分别有67和71次调用，列出124个工具，其中HIA11个；来源前后相同，replay保留原owner，清理错误为空。

资源工作区实际选择四个owner并核编译产物关系，但target_executed、resource_pointer_ownership_established、general_Core_or_selfhost_compiler_closed均为false。[原作业主审](evidence/v36/runtime-5ea30-mcp-root-review.json)

原artifact完整ZIP摘要已核；7774个成员未全部展开作语义审阅。已完整保存并解析六份关键原报告共106255011字节，其中两份约51MB。主审核了列明的来源、清理、replay、编译profile和边界字段，不声称逐字段独立复审全部嵌套RPC。六份完整原报告另行保留，摘要列于证据索引。

**该MCP作业整体仍为CANCELLED。** 功能检查、stage报告及附件上传成功；job API显示45分03秒，上传和清理跨过配置的45分钟边界。workflow没有concurrency配置，读取的同源及同分支运行集合没有替代作业证据。这高度支持外层时间不足的解释，但原日志没有直接写明原因，不能改写成确定原因或整体PASS。外层作业时限与内部编译/调用期限不同，已发布的81f59后继仅把外层job时限45改为50分钟，20个步骤、命令、Hepta96c2固定版本和内部期限/断言逐字不变。这不等于保证有5分钟收尾余量；新原作业仍须观察最终结果。[外层时限最小改动主审](evidence/v36/runtime-mcp-outer-root-review.json)[GitHub job timeout定义](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#jobsjob_idtimeout-minutes)

实际发现还读到了六份完整保留契约，包括语言、后端、编译器、宏策略和目标。它们属于保留安装身份，并非当前96c2已部署的证明。语言契约列50个操作、16个类型，不声称完整实现精化或安全证书；宏策略是caller advice、默认拒绝执行，没有学得宏动态或已计算递归效用。[契约观察](evidence/v36/live-hia-contract-projection.json)

旧manifest查询的任务失败不会因文件恢复自动变为成功。已发布Runtime诊断增量从同一次收到的原status保留有界字段，明确属于原任务，不重启、不输出原私有路径或任意launch_error。来源投影由官方方法生成；这是改善失败解释，不覆盖历史失败。[诊断发布主审](evidence/v36/runtime-diagnostics-root-review.json)

## 五、NDU对宏观行为的作用

NDU的合适对象是Agent策略：改哪段代码、先证明什么、选择哪些基准、给候选多少预算、何时停止或采用。状态包括已验证版本、目标、剩余预算、候选质量和证据不确定性；动作必须在允许能力集合中。

可以先用明确的受约束控制目标表达设计意图：

V(s) = max over a in A_allowed(s) of [r(s,a) - lambda*C(a) + beta*E[V(s')]]。

收益应由真实任务质量或性能改善定义，成本包含模型、编译、证明、测量及回退。此式说明如何建立可检验的控制问题，不声称仓库已实现完整NDU连续时间求解器。若只是评分相加，不能宣布递归效用、学得动力学和全局最优都已成立。

正确性、内存权限、来源和执行能力应是硬约束。NDU可以选择花更多预算证明候选，不能把“证明失败但收益高”当成可采用方案。允许同一Agent随意改验收阈值，会让所谓收益混入评价标准的变化。

已有64个配对选择器场景、128项选择器检查及64次有限原生对照；公共completion合同18项是离线检查。这些流水线尚未建立实际模型提供方调用、真实usage和净优化收益。当前对话中Agent编写代码也不是预注册的NDU基准，不能替代实验。[V35 NDU范围](https://github.com/TrillionniumFoundation/Hepta/blob/866238c54da51ff5e759e06dbe9f5e37f7fcdbc2/docs/audit/HIA_ARCHITECTURE_DECISIONS_V35_ZH.md)

后续应比较固定策略、无NDU的Agent策略、NDU策略，使用同一任务集、总预算和验证器，配对分析并保留失败、回退及全部成本。分别报告代码质量、运行性能、搜索时间和净成本，避免只统计最佳候选或成功样本。

## 六、形式化安全和可信基础

Verifier能证明的是带前提的明确命题，例如访问落在授权区域、写入不越界、资源不别名、效果不越权、算术满足约定或结果符合规格。功能正确性、非干扰和资源性质可以超出Rust类型检查直接提供的保证。但限定系统证明更多性质，不等于所有条件下绝对安全或全面超越Rust。

实际96c2 Formal原日志支持152个检查、7份Lean模型源码内114项经内核检查的定理，状态为kernel_checked_abstract_models。不能把114写成114个模型文件，也不能把计数转成实现证明覆盖率。[96c2 Formal主审](evidence/v36/hepta-96c2-formal-root-review.json)

完整链还须连接规范与实现、实现与机器码、机器码与实际加载字节。解析、准入、lowering、编码、重定位、链接、装载、FFI、操作系统、硬件及证明检查器都可能属于假设或可信基础。Lean只检查提交的形式命题；CompCert与Verus也描述各自边界。[Lean propositions](https://lean-lang.org/doc/reference/latest/The-Type-System/Propositions/)、[CompCert scope](https://compcert.org/man/manual001.html)、[Verus TCB](https://verus-lang.github.io/verus/guide/tcb.html)

绕开大型优化器可能缩小部分依赖，也可能把信任迁到自研assembler、模型机器计划、链接器和加载器。自举固定点不能排除种子污染；多样化双重编译可帮助检验源与二进制对应，也有前提，不能替代功能证明。[DDC原作者资料](https://dwheeler.com/trusting-trust/)

安全与速度的合理结合是静态证明能消除的检查，生成独立可核的转换证据，核最终对象和加载字节；不能静态证明的运行条件仍要检查。Rust的unsafe/UB边界与形式化工具组合也是公平比较对象，不能将HIA加完整证明的子集与Rust单独类型检查作全面比较。[Rust UB](https://doc.rust-lang.org/reference/behavior-considered-undefined.html)

当前七个模型的范围也有实质差异，不能用总定理数抹平：

| 模型 | 已陈述的性质 |
|---|---|
| HiaSelectedCore | 选定直线u32环绕算术寄存器机的组合 |
| HiaRegisterSafety | 寄存器读取已定义、选定机总执行、死字面量保持 |
| HiaCapabilityRenaming | 单射能力重命名、闭合图、有限轨迹rank保持 |
| HiaCapabilityLifecycle | 分配、借用、释放转换的结构保持 |
| HiaCapabilityBorrow | 有守卫的借用兼容、暂停父访问及轨迹独占 |
| HiaInitializationPrefix | 初始化前缀、精确完成边界和不完整/跨步反例 |
| HiaNduBudgetErasure | 有限确定树、非负标量成本下的预算消去 |

NDU模型具体证明：在该有限非负成本树中，每步检查剩余预算，与先求无预算最小成本再检查一次预算等价。它不证明随机多目标NDU、真实耗时、Python实现或任意Agent优化。

此外，Safe Core已实现**独立翻译验证**：分别建模准入Core和提供的最终ELF/x86-64字节，核符号、重定位及loader信息，交固定Z3求解规定义务并拒绝unknown。它能在自己的受限、无环、有界模型下检查全输入性质；它仍信任独立Python语义和Z3，也不自动授予加载和执行。因此不宜把现状写成“完全没有机器码验证”，也不宜扩写成“完整语言已证明”。[实际96c2 formal说明](https://github.com/TrillionniumFoundation/Hepta/blob/96c2c0279c2390e3c3d67d52ac36b7d648a289d6/formal/README.md)、[实际NDU模型](https://github.com/TrillionniumFoundation/Hepta/blob/96c2c0279c2390e3c3d67d52ac36b7d648a289d6/formal/HiaNduBudgetErasure.lean)

## 七、性能与跨平台能力

直接机器码可避免部分中间环节，允许明确选择硬件策略，但“直接”不是性能证明。指令、寄存器压力、访存、分支、向量化、ABI和算法共同决定结果。Agent改变选择，确定后端负责正确落实。现有MachinePlan v1—v4、三个内核和31轮历史测量方向不一，不能推出普遍优于Rust/C++。[V35性能范围](https://github.com/TrillionniumFoundation/Hepta/blob/866238c54da51ff5e759e06dbe9f5e37f7fcdbc2/docs/audit/HIA_ARCHITECTURE_DECISIONS_V35_ZH.md)

后续基准应固定输入语义、任务规模、硬件、系统、编译器版本和选项，区分冷启动与稳态、构建与运行、内存与能耗，记录噪声及全部失败。只有实现完成同一工作、采用同一安全前提，耗时比才有解释意义。

| 平台 | 已有证据 | 仍未涵盖 |
|---|---|---|
| Linux x86_64 | 多条原生对象、链接、装载及调用链；原f121双资源执行 | 完整HIA宿主替代、任意程序精化、完整新f0自编译 |
| Mac ARM64 | 历史同源22输入、11程序/868用例；22个loaded-text和22个RX map观察 | 完整ARM64自举、全部SIMD/浮点、系统服务 |
| Android ARM64 | 历史同源22输入、11程序/868用例；对象、可执行和loaded-text关系 | 未观察runtime RX map；Bionic/JNI、全部App、GPU/NPU |
| Windows及其它组合 | 本轮未建立相应完整实机资格 | 各自ABI、对象格式、系统调用与运行库 |

Mac/Android历史实测仍含Python ARM64发码和外部观察工具，不是新源完整ARM64自举。Android证据仅对应声明的Android16/API36范围，不能扩至全部设备版本。[V35平台原件入口](https://github.com/TrillionniumFoundation/Hepta/blob/866238c54da51ff5e759e06dbe9f5e37f7fcdbc2/docs/audit/HIA_ARCHITECTURE_DECISIONS_V35_ZH.md)

“一套源码”可用可移植Core及目标能力查询，再按ISA/ABI/object/OS生成和验证。AArch64 CPU后端不等于Hexagon NPU或GPU后端；App操作还有服务和权限。ROG、AI MAX、pocket4、台式机、Mac和手机须按实际OS/架构逐机验收，不宜只按设备名称推定兼容。[Android ABI说明](https://developer.android.com/ndk/guides/abis)

## 八、原失败和证据边界

原b384失败的部分artifact仍未恢复，首因保持UNKNOWN。后来同类测试成功不证明旧失败只是偶然计时。9d87关键词bundle的原失败则已恢复更完整证据：67份原正文共401564字节经主审核对，38个phase中32个归档完整PASS，两个并行子项开始但无最终结果，另4个尚在计划中。最后两个子项启动时，全局余量约7.866和7.463秒。

其原owner为180秒加3秒清理，最终QUALIFICATION_TIMEOUT、rc=-9，清理完成并有ECHILD；历史descendant inventory仍为false。缺少最终nested报告，使nested source identity不能成立，但已另证source custody，并没有据此证明源码漂移。不能把并行子项耗时简单相加，也没有确认哪一段首先造成整体超时。[9d87详细主审](evidence/v36/hepta-9d87-keyword-detail-root-review.json)

本版保留所有原失败及原任务身份。诊断改动只保全已收到的有界信息，后继作业另立结果；Source、方法、元数据、编译、执行、形式证明和部署不互相替代。原Actions日志由Root统一一次取得，恢复时读已封Git原件，不用重复取证生成另一份相同作业的记录。

实际环境观察控制器a79已单独发布，其10项Source控制通过，但原环境观察作业FAIL：venv Python解析到托管工具目录中的可执行文件，实际mode为0777，首个保管检查据此拒绝group/other writable。可执行正文尚未读取、16项工具探测尚未开始，approved_environment为空。这不是编译器执行失败，也没有形成可批准的新Python摘要。[原失败与五份原文本](evidence/v36/resource-v2-environment-original-failure.json)

后继正在准备完整私有Python副本、权限和真实ELF依赖观察。仅复制launcher、仅改变版本字符串或放松原保管条件都不能解决完整运行时身份。真实RPATH/RUNPATH和解析依赖必须由实际字节确定；必要的重定位也须另有精确before/after审核。qualification继续关闭。新传输控制器另行审查，不能通过把更大超时塞给旧run_owned来绕过其原<=180秒界。内部目标、编译子进程、清理和外层编排分别有明确契约。[环境控制器主审](evidence/v36/resource-v2-environment-root-review.json)

## 九、本版已经完成的代码与实际验证

以下每个结果都保留其原提交和原作业身份。不同版本、嵌套检查和重复执行不相加为“新增通过数量”。

| 对象 | 已确认的结果 | 当前限制 |
|---|---|---|
| Hepta 96c2整合提交 | Source 14组/925项；Formal 4组/152项及7个Lean模型内114项定理；Native 66组/1630次执行/1507个唯一测试ID，全部原作业成功。 | 资格归于96c2现有profile；新3MiB、所有设备和完整宿主替代另验。 |
| Native关键阶段 | cold11/11、语言覆盖1242/1242；keyword模块nested5163通过，原期限、来源与清理检查均true。 | 不据本次成功改写9d87原超时首因；未下载并逐件审阅1.126GB总artifact。 |
| Runtime 5ea30正式Rust CI | 两套feature配置的check/clippy/nextest及release集成原作业整体SUCCESS；nextest分别2773通过/46跳过和2728通过/34跳过。 | 两组重叠，不相加为独立测试；34组Python摘要948次含1跳过，部分仅打印点，未声称唯一ID总数。原MCP CANCELLED不变。 |
| Runtime诊断6c327 | 已发布6路径/17hunks，保全同一次原任务的有限诊断；官方REA投影核对。 | 新Rust控制已经定义，实际CI尚待终态；旧失败不变。 |
| Runtime MCP外层81f59 | 已发布一行45→50分钟改动；20步骤及所有内层约束保持原字节。 | 新MCP原作业待验；此前5ea30功能结果成功但整体CANCELLED保留。 |
| compiler-owned3MiB发布提交16c0d20 | 9路径/17hunks，3382文件，完整tree a269256c9b072e8e6887a7daaab1be9d6c4277f9；9新＋3原Source控制成功，正式报告两轮一致。 | 未启用新Native、installed或MCP；完整前置处理及2秒边界的性能问题仍在处理。 |
| 环境观察a79 | 原10项Source通过；五份原输出已收齐，准确定位Python0777保管拒绝。 | 环境观察FAIL，approved_environment为空，新资格没有开始。 |
| 新480/120外层transport | 默认禁用源码与原Source19记录已冻结，旧180/20/2/3内层约束不变。 | Root复核发现固定Git查询存在先reap再按数字PGID清理的身份问题，正在单独修复；未发布为可执行资格。[复核与阻断](evidence/v36/transport-root-hold-review.json) |

本轮新代码的具体入口：[Runtime诊断提交](https://github.com/TrillionniumFoundation/hepta-runtime/commit/6c3276083e5d2d840827a25bb40a5f1b7a9873ef)、[MCP外层时限提交](https://github.com/TrillionniumFoundation/hepta-runtime/commit/81f59a0f7e5157c1ab7143ab3a999a663675796f)。Runtime原验证见[Rust原作业主审](evidence/v36/runtime-5ea30-rust-root-review.json)。Hepta完整原作业依据：[Source主审](evidence/v36/hepta-96c2-source-root-review.json)、[Formal主审](evidence/v36/hepta-96c2-formal-root-review.json)、[Native主审](evidence/v36/hepta-96c2-native-root-review.json)。

## 十、接下来的闭合顺序与验收条件

| 优先级 | 正在推进的工作 | 完成条件 |
|---|---|---|
| P0 | 消除完整f0前置重建与序列化冗余 | 保留完整原件重建、所有字节/节点/深度/字符串/循环与Core准入检查；完整workspace/provenance逐字相同；原2秒边界内取得实际结果。默认JSON路径与显式自定义浮点路径分别验证。 |
| P0 | 固定可用的运行环境和进程清理 | 完整私有Python副本、权限、真实ELF依赖及来源明确；新环境观察通过后才固定身份；清理时保持进程身份，最后由原父进程取得ECHILD。 |
| P1 | 新profile完整公共构建及自编译 | 同一最终源码fresh cold、四个实际selected owner、完整f0公共builder、两种固定输入的完整输出与未写尾部、共享内存及canary、来源前后和原清理结果全部通过。 |
| P1 | Host职责逐项退役 | 解析/准入、lowering、发码、对象/链接、JSON/文件、构建/安装/恢复、服务与Agent协议各有替代证据；禁止旧路径后仍可恢复构建。 |
| P2 | 证明连接到实际实现和加载字节 | 将抽象模型、Python/HIA实现、机器码与实际映射之间的精化或独立验证逐层建立；公开TCB和未建模条件。 |
| P2 | 真实Agent/NDU优化闭环 | 同任务/预算/验证器比较固定策略、普通Agent和NDU；记录实际模型调用、完整成本、失败及回退；报告净收益与不确定性。 |
| P2 | 各设备与系统能力 | 逐机识别ISA/ABI/OS，分别验收对象、链接、加载、执行、服务；再扩展浮点/SIMD、Bionic/JNI、GPU/NPU和App路径。 |
| P2 | 公平性能对照与仓库收敛 | 同语义、硬件、编译设置、安全假设及完整工作量；按职责验收后合流最终源，再清理确已替代的实现与过程分支。 |

这些工作是同一持续任务的后继，不是周期性提醒或每小时两项自动化。发布源码、保留测试回执和推进并行线程都不是40小时已完成的证据。整体目标继续为OPEN；“绝对安全”和“任何程序普遍快于Rust/C++”也不是可由有限测试宣布闭合的工程指标。

完整原件目录见[本版证据索引](evidence/v36/index.json)。历史V35及更早记录仍可按固定提交读取；未完成的原失败不会因后继通过而消失。
