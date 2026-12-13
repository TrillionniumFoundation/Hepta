# HIA 架构结论与下一阶段验收计划（V25）

**HIA 已有独立的类型化抽象汇编语义、直接机器码路径和有限编译器自举；整套 Core、后端、服务和规范作者源仍未全部闭环。明确性质的形式化证明可增强安全性，但不能宣称无假设绝对安全、任意程序严格快于 Rust/C++，或一份产物通用于全部局域网设备。**

本轮源码已合并为 Hepta [33bc191](https://github.com/TrillionniumFoundation/Hepta/commit/33bc191ca295e12ed76ba5a9aa47ca5d87f0d752)，Runtime 的 Typed 接口已基于实际 main13867 完成接合，候选提交 [666101e](https://github.com/TrillionniumFoundation/hepta-runtime/commit/666101e8620900ce8ae33b450c2d7ade919738dd)。整树清点、原字节复核、加载定义、实际测试和设备资格分别计数。尚未合 main 或启用生产。[实际提交与完整树](evidence/v25/source-runtime-publication.json) · [当前原件索引](HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.json)

| 目标 | 判断 |
| --- | --- |
| 独立智能汇编语言 | 有独立类型与语义；智能主要来自 agent 契约和优化流程 |
| 直接机器码 | 有有限直接后端，每个目标与 profile 单独声明 |
| 整套自举 | 部分真实自举已成立，完整作者源和产品服务闭环未完成 |
| 新 agent 经 MCP 学习使用 | 已有11工具；新 Typed 目录和安装配对仍须验收 |
| AI 主导优化 | 候选搜索可交给 agent，确定性翻译与独立接受检查仍必需 |
| NDU 宏观优化 | 可管理预算和次序，真实模型参与的净收益未证实 |
| 绝对安全与超越 Rust | 只能就明确性质、语义和假设比较，当前没有全系统证明 |
| 全局性能胜过 Rust/C++ | 有局部结果，没有普遍胜出证据 |
| 同源跨全部设备 | 可移植源分别生成各ISA/ABI/OS产物，通用支持未完成 |

## 1. 语言独立性与直接机器码

HIA 可以准确称为面向 agent 的、带类型和显式控制流的抽象汇编语言。它具有自己的表示、整数语义、类型及控制流约束；语言是否独立，不取决于首个编译器用了什么实现语言。已有直接后端能生成机器指令和目标文件，指定路径无需先转成 C/Rust 再调用其编译器。[语言与直接后端范围][architecture]

“抽象汇编”仍需要确定的降级、寄存器／栈安排、调用约定和对象封装。Python 构建驱动、Rust 服务和 HIA 目标代码可以同时存在，须按实际职责说明。有限原生入口不依赖某些宿主语言运行时，也仍依赖它所声明的操作系统、机器、装载和引导条件；不能把六命令入口的性质推广到整个安装产品。

## 2. 自举闭环到了哪一层

原资格中已有 B1＝B2＝B3，以及修改源码后得到另一组稳定产物的证据。这支持固定源码闭包和受支持语言子集的可重复自举，价值明显高于复制既有二进制；它没有证明引导种子绝对正确，也没有完成全部作者工具和服务的迁移。[原自举与所有权边界][bootstrap]

需要分别验收编译器自身、后端、Core、服务调用方、打包安装、升级恢复和规范性作者源。一段由 Python 生成、随后真正以 HIA 机器码运行的组件，可以具有 HIA 执行所有权；其维护权威仍可能属于 Python 生成器。文件后缀、文件数和固定点都不能换算为“整个项目重写完成百分比”。

v4已将模块JSON表示、类型/effect编码、import/export与完整模块包写入交给HIA，沿用已有renderer、对象生成器和链接器。本轮又加入20文件借用资源片，并合入两段工具说明修正和两文件阶段诊断，形成65作者路径的统一候选。完整树有3279文件、85674995字节；10允许派生路径、75联合发布路径、22 selectors／129 definitions 是后继预期，不是已通过测试。[本轮发布](evidence/v25/source-runtime-publication.json)

借用资源片保留原f15→f37正文：2函数、2块、76操作、一次调用。HIA原本已有这些函数；新工作是将它们接入显式资源ABI、多模块对象与链接路径。mutbuf内部仍占16字节，effect mask14不变，新增u64借用适配器与实际入口描述符。完整工作区准入、切片、文件管理和规范性生成器仍有宿主职责；五份缺失HIA资源须官方生成。[源码根审](evidence/v25/resource-module-root-review.json)

入口描述符及桥接检查绑定对象、符号、签名、effect和镜像；工作区、完整内部Core与模块图由构建回执和adapter另行复核。这些绑定不能证明任意外部指针有效。原测试设置qualification_seconds=2，清理和外层运输另有边界；**没有独立native RAM上限**，参考实现16MiB不能写成原生内存隔离。一般CFG、store、资源join、分配、资源返回与更广别名／传递闭包仍须后续验收。

## 3. 新 agent 从哪里学会使用它

已有11项HIA工具和版本化目录。新agent应先读取准确schema与hia_describe返回的语言、profile、目标和资源，再读取定义、示例、限制与诊断，最后创建候选、验证和构建。工具名相同不表示所有profile都支持执行、证明、采用或回滚。[入口与学习边界][agent]

本轮Runtime基于实际main13867集成，保留16个原配置字段及原类型，增加7项Typed管理员选择，共23项；七项须全有或全无、默认关闭。现有生命周期和String形式的execution profile验证保留，没有混入旧分支额外15个ARM字段。三套原测试文件逐字作为前缀保留，新增13个定义，新增测试实际执行为0。[main兼容性](evidence/v25/runtime-main-compatibility.json) · [六文件根审](evidence/v25/runtime-main-typed-root-review.json)

Typed只接受明确选择的compile-only工作区profile。完成的emit绑定未执行x64 ELF；verify仅允许Core admission；不把marker当作跨模块机器精化证明，不启用evaluate/adopt/rollback。官方生成器两段说明已与当前Runtime对齐，全部11工具参数、结果和ARM相关schema保持；实际新目录、family/REA/format、Rust CI及真实安装配对仍须验收。[说明片复核](evidence/v25/generator-description-peer-review.json)

MCP提供上下文、工具和资源的发现与交换，不规定模型如何学习或优化。Agent的稳定入口应为版本化语义和工具契约，直接后端位于契约之后；只暴露机器码生成命令不足以教会模型使用新语言。[MCP官方架构](https://modelcontextprotocol.io/docs/learn/architecture)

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

当前consumer e857普通CI只覆盖旧消费工具与控制，合成22对象fixture不等于新producer产物。Host843原准备失败的小包现已完整解码：修正后的解释器身份成功通过，随后在依赖文件的普通文件／UID／mode／link／size复合检查失败。原记录没有路径或具体失败子条件，不能猜是哪一个库。新诊断控制器642774补充当前依赖位置、检查前状态和原traceback，保留方法与期限；最新原运行状态见当前JSON。新048目标执行仍为0。[Host原件根审](evidence/v25/host048-original-root-review.json) · [新诊断根审](evidence/v25/host-dependency-diagnostic-root-review.json)

Android 的 Bionic／JNI、应用生命周期、系统权限、GPU／NPU，及 Windows PE、其他 ABI、手机本机编译均需独立接入与验收。x64 主机生成 ARM 对象，也不等于编译器已经在 ARM 手机上原生运行。

## 8. “一套源码”的可实现边界

可共享的是语言语义、算法和满足可移植约束的模块；ISA、ABI、对象格式、OS 接口与驱动应保留明确的目标适配。一份源程序分别生成多个目标产物，与同一份二进制在所有设备直接运行是两种目标。需要用同一语义输入、各目标实际产物和独立预期来检验前者。

全产品自持有还涉及作者工具、安装、并发、取消、持久状态和恢复。现存 Python／Rust 路径应在真实替代调用方通过原契约后再移除。REA 仍为229 OPEN／0 qualified／NOT_REVERIFIED；这描述该迁移账本的资格，并不否定已有有限产品场景的通过，也不能靠改字段关闭。

## 9. 本轮进展与下一阶段验收

**第一，固定最新65源的实际官方派生结果。** 原43作业ef60的70原件／260139B已独立核验：79条命令rc0，95个加载定义、0测试；原metadata为23.857883606秒PASS。仍有109命令流正文、完整map、6派生正文、collector receipt和ZIP未读。Root的60+19读取器控制与661个摘要引用连接是审计控制，不是产品测试。[原43根审](evidence/v25/ef60-root-original-review.json)

原50作业cb1d已success；Root取回一次原日志，独立解码197原件／160630B，确认105个唯一定义、0测试。14必需小件中summary未inline：它的原声明大小145950B超过128KiB单件界。176条命令流正文已读，另外6条stdout和完整summary未读，不能宣称91条命令返回码全部独立核对；7派生正文、完整map、collector receipt和ZIP也未读。新65已只对自己将来的summary采用紧凑JSON编码，保持所有字段和值；不改旧原件、不扩大上限，也不预言实际新文件大小。[原50选中原件及边界](evidence/v25/cb1d-original-custody-index.json)

原43／50成功均不资格化新65。最新65作者候选已纳入资源模块、官方说明和阶段诊断；预期22 selectors／129定义、10派生／75联合路径，生成后预期3284文件，实际结果必须由新原作业给出。旧de049六个正文的15段只读任务亦独立运行，不重跑原生成。

**第二，完成同源Source、Formal、cold、安装、Native和MCP。** 每项绑定源码、真实产物、工具、目标和安装身份，保留原期限、错误和PASS谓词。c673修复了原Native6的Path到文本接口问题；修复提交不代替新的资格记录。

**第三，接合Runtime。** 将真正由官方命令生成的新catalog复制到当前main上的666101候选，再运行family／REA／格式、全源检查、完整Rust CI及真实MCP正负例。旧23aa/048结果不自动覆盖新Typed、新资源模块profile或新安装身份。

**第四，定位关键词原超时。** 38项矩阵和180+3秒期限保持。原32个completed/PASS、6个pending只是调度阶段标签，不能确定实际active项；新诊断记录调度、开始、native结束、archive等待/开始/完成与单调时间。诊断已合入33bc，但它自己的原资格还未取得，不能声称性能问题已解决。[诊断发布](evidence/v25/keyword-diagnostics-publication.json)

**第五，完成新平台链。** 依据新Host原记录修复具体首因，产生22个真实目标对象，再由Mac/Android消费同源对象，核对最终及加载字节、ABI、独立预期、退出和清理。原件取回、producer产出和设备执行是三个验收项。Android ABI还包括栈/寄存器约定、对齐和二进制格式，同为ARM64不足以省略适配。[Android官方ABI](https://developer.android.com/ndk/guides/abis)

**第六，继续自持有与证明。** 先验收有限借用资源片，再推进带CFG的传递闭包、store、资源join、分配、一般模块接口、作者源和真实调用方。原f47的14函数/55块闭包、整个编译器125函数/1470块/8136操作和helper-v2的71/858/4640是不同范围。旧宿主路径应在真实替代调用方、安装升级和恢复通过后移除。

之后在同任务、同预算的真实模型实验中比较agent/NDU，报告正确性、性能、token、搜索/证明/构建成本、失败与超时。形式化证据继续接到实际编码、链接和加载字节。REA229 OPEN／0 qualified／NOT_REVERIFIED是该迁移账本状态，不能由文件数量换算全项目完成比例。

没有建立每小时续研任务，没有用延长期限、删失败或放宽通过条件关闭阻塞。新代码和实际CI均可具体复查；整套HIA自持有、全部设备、无条件绝对安全和普遍性能优势仍未完成。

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
