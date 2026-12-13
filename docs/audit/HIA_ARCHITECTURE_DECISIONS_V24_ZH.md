# HIA 架构结论与下一阶段验收计划（V24）

**HIA 已有独立的抽象汇编语言、自有直接机器码路径和有限编译器自举；旧 Runtime23aa／Hepta048 配对及 consumer e857 的原普通 CI 已通过。当前新增的 Typed 工作区链仍处于源码、生成物接合和新配对验收阶段，不能据此宣称整个后端、Core、Runtime、全部设备或优化闭环已经完成。** 各项结论应带上源码、profile、目标和原始运行身份；“提交了代码”“生成成功”“测试通过”“在设备执行”分别记账。

状态快照：2026-12-13T09:35:42Z。[模块包v4源码42342](https://github.com/TrillionniumFoundation/Hepta/commit/42342a19b03aa5d442a12023dd9697ab581f7e3e)、[九路径修复c673](https://github.com/TrillionniumFoundation/Hepta/commit/c6731872ef49825d557d4126a0d04dedd4c7613d)与[Runtime六路径fbf1](https://github.com/TrillionniumFoundation/hepta-runtime/commit/fbf1a551202bdb0b3270f331b08ff9485e5a64db)均已实际发布供审查。新源码的生成、冷启动与原生资格尚未完成。原40封存输入e877生成PASS；关键词原180秒超时现有完整选中原件。当前证据与阻塞见[总审计第23节](HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.md)和[状态JSON](HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.json)。

## 1. 语言独立性与直接机器码

HIA 可以准确称为面向 agent 的、带类型和显式控制流的抽象汇编语言。它具有自己的表示、整数语义、类型及控制流约束；语言是否独立，不取决于首个编译器用了什么实现语言。已有直接后端能生成机器指令和目标文件，指定路径无需先转成 C/Rust 再调用其编译器。[语言与直接后端范围][architecture]

“抽象汇编”仍需要确定的降级、寄存器／栈安排、调用约定和对象封装。Python 构建驱动、Rust 服务和 HIA 目标代码可以同时存在，须按实际职责说明。有限原生入口不依赖某些宿主语言运行时，也仍依赖它所声明的操作系统、机器、装载和引导条件；不能把六命令入口的性质推广到整个安装产品。

## 2. 自举闭环到了哪一层

原资格中已有 B1＝B2＝B3，以及修改源码后得到另一组稳定产物的证据。这支持固定源码闭包和受支持语言子集的可重复自举，价值明显高于复制既有二进制；它没有证明引导种子绝对正确，也没有完成全部作者工具和服务的迁移。[原自举与所有权边界][bootstrap]

需要分别验收编译器自身、后端、Core、服务调用方、打包安装、升级恢复和规范性作者源。一段由 Python 生成、随后真正以 HIA 机器码运行的组件，可以具有 HIA 执行所有权；其维护权威仍可能属于 Python 生成器。文件后缀、文件数和固定点都不能换算为“整个项目重写完成百分比”。

已发布的v4把模块JSON表示、类型/effect编码、import/export与完整模块包写入交给HIA，沿用既有Core renderer、对象生成器和链接器；完整工作区准入、切片和文件管理仍由宿主负责。它是16文件源码增量，两份HIA资源还须官方生成，不能借用旧cold结果。原f15/f37/f47本来就是HIA函数；下一阶段扩展的是新多模块对象链的资源/CFG能力，不是证明语言从前没有CFG。[实际源码提交与边界](evidence/v24/packet-v4-source-publication.json)

## 3. 新 agent 从哪里学会使用它

已有 11 项 HIA 工具和版本化目录。新 agent 应先读取当前工具 schema 与 hia_describe 返回的能力、profile、目标和资源引用，再按返回的 URI 阅读语言定义、示例、限制与诊断，最后创建候选、验证和构建。工具名相同不表示各 profile 都支持执行、证明、采用或回滚。[入口与学习边界][agent]

已通过的23aa／048场景保留原资格。新 Typed 路线已有 Hepta 服务／worker 源码及 Runtime 六文件作者稿：默认关闭，七项管理员选择全有或全无，由三个固定原生组件（图准入、对象生成、链接）构建未执行 ELF；evaluate、adopt、rollback 和旧证明扩展均在拒绝范围。当前旧目录不能验证新请求／结果正例，必须接入真实官方新目录及精确安装身份，不能跳过正例或手改目录让测试通过。[Runtime 实际产品][runtime] [目录阻断][catalog]

MCP本身提供工具、资源和提示的发现机制；它不会自动决定模型如何学习新语言或怎样优化程序。Agent应接入版本化源代码、能力和诊断契约；机器码后端位于该契约之后。[MCP官方架构](https://modelcontextprotocol.io/docs/learn/architecture)

## 4. Agent 与 NDU 应负责什么优化

Agent 适合提出算法、数据布局、分块与机器计划，NDU 可安排候选搜索、证明顺序、预算和停止条件。后端仍负责确定性翻译；独立检查和实际测量决定是否接受候选。优化由模型提出，不会自动消除规格、验证器或目标实现的错误。

历史上确有新会话 agent 通过工具完成有限数学任务的观察，但不能由此证明它训练时从未接触 HIA，或对任意程序都可靠。保留的64例 NDU 选择器实验中模型调用为0，候选选择相同且 NDU 路径更慢；普通 NDU CI 通过也不等于真实 agent 已产生净优化收益。[Agent 与 NDU 原范围][ndu]

下一阶段应对同一批任务、同等预算比较普通策略和 NDU，记录失败、超时、模型 token、构建、证明、测量及部署成本。目标程序快了多少与获得该产物花了多少成本必须分别报告；未知项继续记为未知。

## 5. 形式化安全、可信计算基与 Rust 的比较

可承诺的是明确语义模型和假设下的具体性质，例如有限函数的结果、规定的内存约束或实际供给字节与 Core 的对应。必须继续串起用户规格、Core、降级、目标对象、链接／ABI、真实加载字节和服务状态；其中一层成功不能代替其他层。[证明与可信基][formal]

现有114项抽象 Lean 定理不能直接变成完整实现精化证明。旧翻译验证的 v1–v7 范围不能转给 Typed v8 跨模块调用；新 v8 leaf 的20项 Source／7项 SMT 定义仍须实际验收。查询文本、hash 和 solver 回执也不能一概称作由独立小 checker 验证的证明证书。

可信基仍包括适用的语义和检查实现、编译／解码／证明工具、链接与装载、OS、硬件和明确外部假设。原生 RX 映射不等于 OS 隔离沙箱。有限 HIA 功能证明可能强于仅编译普通 Rust 对某项业务性质的保证；公平比较须使用相同程序、性质和环境，也允许 Rust 使用验证工具。无条件绝对安全不能成为这一阶段可勾选的成果。

可以把“难以信任的优化搜索”放在agent侧，把最后接受权放在小而独立的checker中；但必须证明实际机器字节与批准语义对应。编译器、汇编器或模型换了名字都不会自动消除这条证明责任。Lean官方同样保留逻辑、checker实现、规格正确性与隔离等假设；使用native计算证明还会扩大可信基。[Lean证明验证](https://lean-lang.org/doc/reference/latest/ValidatingProofs/) [CompCert语义保持](https://compcert.org/)

## 6. 相对 Rust／C++ 的性能结论

已有数据支持局部优势和局部劣势，并不支持普遍胜出。历史三内核记录中，leaf v2 的 quad 对两种对照较好；bitmix 对 Rust 较好、对 C++ 较差；affine 没有全面优势，canonical 路径还明显较慢。这些有限、特定源码和 ABI 的观察不能转给当前默认 MCP 或新 Typed 链；其中私有保留原件的复核范围也须继续注明。[性能口径和保留数据][performance]

相同 ISA 上不同语言可以产生相同机器码，因此“每个程序都严格更快”不能由语言身份保证。下一次测量应覆盖循环、内存、调用、向量化、并发和真实应用，使用同语义、同目标、合理优化配置，记录硬件与干扰条件，并把搜索及验证成本纳入收益判断。

将高层优化交给agent，并不消除指令选择、SSA消解、寄存器/栈安排、调用约定和链接等确定性工作。LLVM公开的后端结构展示了这些职责；HIA可以选择更小、更透明的实现，但仍须把相应决策做对。[LLVM后端文档](https://llvm.org/docs/CodeGenerator.html)

## 7. 跨平台和手机支持

历史 Linux x64、Mac ARM64、Android ARM64 的有限标量内核已有真实运行和部分 ABI／加载字节证据。它们支持相应源码、目标和设备上的有限能力，不覆盖完整 App、所有 Core 操作或全部系统接口。[平台矩阵][platform]

当前 consumer e857 普通 CI 全通过，证明其覆盖的消费工具和控制成立；合成22对象 fixture不是新 producer 产物。Host843 仍在 prepare 阶段失败，这一新链没有产出或执行新的22个目标对象。不能把历史手机执行、consumer CI 或修复提交借给新048设备验收。[Consumer 产品][consumer] [Host 原运行][host]

Android 的 Bionic／JNI、应用生命周期、系统权限、GPU／NPU，及 Windows PE、其他 ABI、手机本机编译均需独立接入与验收。x64 主机生成 ARM 对象，也不等于编译器已经在 ARM 手机上原生运行。

## 8. “一套源码”的可实现边界

可共享的是语言语义、算法和满足可移植约束的模块；ISA、ABI、对象格式、OS 接口与驱动应保留明确的目标适配。一份源程序分别生成多个目标产物，与同一份二进制在所有设备直接运行是两种目标。需要用同一语义输入、各目标实际产物和独立预期来检验前者。

全产品自持有还涉及作者工具、安装、并发、取消、持久状态和恢复。现存 Python／Rust 路径应在真实替代调用方通过原契约后再移除。REA 仍为229 OPEN／0 qualified／NOT_REVERIFIED；这描述该迁移账本的资格，并不否定已有有限产品场景的通过，也不能靠改字段关闭。

## 9. 下一阶段按什么证据验收

**第一，接合实际生成物。** 原de049及e877均完成五条官方命令的双轮幂等生成，后者86份原件明确95个加载定义、0测试。两次所报六份派生身份及候选tree相同。完整派生正文、原完整map和整个ZIP仍未独立读回；必须完成这些原字节与实际产品源码的接合，才能进入下一资格。[e877原件](evidence/v24/e877-original-metadata.json)

**第二，验收已修源码的新身份。** c673的43作者任务ef60仍排队，不能沿用原40结果。42342的16文件packet-v4增量已静态复审及提交；下一统一集合为50作者、7允许派生、57路径。完整loader预期为19 selectors／105 IDs，先前18／101漏了新增4项Native方法所在的类，后继须更正。这些是定义，不是执行；实际官方生成、全源冻结、Source、cold、安装、Native及MCP必须各自留下同源结果。[v4源码与计数纠正](evidence/v24/packet-v4-source-publication.json)

**第三，补齐 Runtime 的真实目录和配对。** 六作者fbf1仍等实际官方catalog与Hepta worker/backend/安装身份。目录必须原字节复制并通过原family／REA／格式与全源检查、完整Rust CI及真实MCP正负例。当前新Typed路线输出未执行ELF，evaluate/adopt/rollback保持明确拒绝，不借旧23aa/048八标志场景称新联调通过。

**第四，分别处理原失败。** Native6原Path错误已经有源码修复，但新资格未运行。关键词原资格确认是180秒timeout，14份原件保留原FAIL；32个completed/PASS和6个pending只是阶段标签，没有具体active项或完成时间。原代码会把等待archive的已完成native工作保留pending，诊断后继正在补充独立的阶段/单调时间记录，保留原矩阵、期限和PASS谓词。这只改善定位，不等于已经修复超时性能。[关键词Root复核](evidence/v24/keyword-root-review.json) [原源码诊断](evidence/v24/keyword-original-source-diagnosis.json)

**第五，关闭048新设备链。** Host843实际在prepare失败、0新对象；9ff原件读取仍排队，必须先取得真实首因。之后才能生成同源新对象并验Mac/Android输入、ABI、最终/加载字节、结果与清理。Android ABI包含指令集、栈/寄存器约定和二进制格式；仅同为ARM64不足以省掉目标适配。[Android官方ABI](https://developer.android.com/ndk/guides/abis)

**第六，扩展真实资源调用，再推进一般化。** 原f15→f37是2函数/2块/76操作/1调用的最小单块资源闭包。新profile须保留mutbuf的16字节内部slot、mask14、来源一致性与原cast/load/checked-shift语义，并定义真实u64借用入口。旧scalar observer和旧u32 borrowed wrapper都不能直接冒充新ABI。f47完整14函数/55块闭包、资源join、store、尾递归与更一般模块接口仍开放。整个编译器125函数/1470块/8136操作与helper-v2组件71/858/4640是不同容量观察，不应混称。[资源推进表](evidence/v24/resource-module-frontier.md)

之后再把实现级证明与实际机器字节接上，并以代表性任务测量agent/NDU净收益、搜索/证明成本和多目标性能。已有旧资格各自有效；整套HIA目标、无条件绝对安全和普遍胜过Rust/C++均不能在当前勾选完成。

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
