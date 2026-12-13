# HIA 架构结论与下一阶段验收计划（V27）

状态快照：2026-12-13T16:17:29Z。每项运行仍以单独记录的原始观察时间为准；排队、源码审查和测试定义不视为实际通过。

**HIA 已具备独立的类型化抽象汇编语义、有限直接机器码后端和真实有限自举。整套 Core、后端、服务、规范作者源及全部设备支持尚未闭环；形式化保证必须说明性质与假设，当前不能宣称无条件绝对安全、普遍快于 Rust/C++ 或一份二进制通用于所有设备。**

本轮已将 Hepta 冻结主线 f501602 与作者候选 33bc191 作完整三方整合，形成实际源码提交 [13ff096](https://github.com/TrillionniumFoundation/Hepta/commit/13ff09669a6cf825078d9aa36aa6372366b4e984)：唯一父为 f501602，树 2efb27f14c2ebad1f98195a8526c0013d0347461，共 3298 文件、86341780 字节。Runtime 的八路径 Typed 改动已前移到主线 388d668，形成 [643cfd3](https://github.com/TrillionniumFoundation/hepta-runtime/commit/643cfd372e2907dddd0879d30fd2d705b9a8e45c)，5365 文件、163312296 字节。随后只修改该版本中的一个测试 hunk，发布 [347b839](https://github.com/TrillionniumFoundation/hepta-runtime/commit/347b839de327c9bef308d97f48dde26a3ebb21ca)：树 97201d06231ddbfbb0925b3199bbedd1a80e66b7，5365 文件、163312474 字节，另 5364 路径不变。两仓这些候选尚未合并 main 或启用新的生产能力；Hepta 的 13 份官方派生输出仍待同源生成与接受。[Hepta 实际源码身份](evidence/v27/hepta-current-main-source-publication.json) · [Runtime 实际发布与原失败](evidence/v27/runtime-current-main-publication-and-source55.json)

这次已经得到真实失败：旧作者源精确物化到 4ff0 后，95 项 Source 控制实际运行，93 项成功、2 项因参考 VM 的 2000000 步上限报错；完整 Core 和 fresh cold 随后被跳过。Runtime 历史命名为 Source55 的原命令也返回 1；完整原件已确认实际 58 项、57 成功、1 错误，原控制器 expected55 漏列了 3 个真实方法。错误位于新增测试对 sys.flags 的不完整替换，不是放宽产品运行条件的理由。[Source95 完整原诊断](evidence/v27/early65-source95-original-failure.json)

| 用户目标 | 当前判断 |
| --- | --- |
| 独立智能化汇编语言 | 独立类型、语义和控制流已存在；智能主要来自 agent 契约与优化过程 |
| 直接机器码后端 | 有有限直接生成路径，须逐 target/profile 声明 |
| 整套自举闭环 | 有真实有限自举，完整作者源、服务和全 Core 未闭环 |
| 新 agent 经 MCP 学习调用 | 已有 11 工具；新增 Typed 目录、同源安装与真实 MCP 配对仍待验收 |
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

当前主线整合已完成静态和 Git 身份验收。202 个主线与作者差异按共同祖先重算为 22 个主线独有改动、130 个作者独有改动、50 个双方改动；双方改动中 45 个源码逐项解决，5 个派生文件保留主线版本等待正式再生成。相对 f501 的实际源码提交为 174 路径变化：91 新增、83 修改、0 删除。44 个解决文件内容实际不同于 main，另 1 个冲突文件保留 main。这与最初按两个端点直接清点的“19 仅主线／91 仅作者／92 内容不同”是不同分类问题，不能混用。[三方整合与实际树](evidence/v27/current-main-composition.json)

独立复核找出并修复了一处 journal 静态测试误判：生产代码合法的 retained-build 读取也访问 native_artifact，旧 Source 控制把它当作非预期访问。新控制绑定唯一 Typed 完成缓存分支、精确导入和调用参数，保留原 12 个拒绝控制并新增 10 个 subcase；产品守卫未被放松。22 个测试方法尚未因这次静态修复而被计作实际通过。[修复全文](evidence/v27/journal-retained-read-fix.json) · [独立复核](evidence/v27/journal-retained-read-peer.json)

13ff 当前有 5 个待生成 HIA 文件缺失，另有旧派生内容，因此不能直接标记完整产品已构建。下一步在同一固定源码上运行官方生成顺序，取得 13 份派生原件、完整 map 和真实最终树；再接受 Source、完整 Core、cold、Native、SMT 与实际安装。旧 33bc→4ff0 的 10 输出和 75 路径数字不能转用于新整合树。现已发布以实际 13ff 为唯一父的 metadata 控制器 [eb89111](https://github.com/TrillionniumFoundation/Hepta/commit/eb89111e1da2bbffcc403c5cc9bdbdb64d96a50b)，[原作业 49131309452](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49131309452) 最近观察仍排队；只读生成 job 与独立 13-blob publisher 分开。新清单预期 27 selectors／156 definitions（99 Source＋50 Native＋7 Formal），并非已经加载或通过 156 项；新增五类的 27 个方法已独立核对直接继承关系。[发布与原 API](evidence/v27/integrated13-metadata-publication.json) · [精度及继承复核](evidence/v27/architecture-precision-peer.json)

两项已发生的 VM 步数错误也继续开放。它们都在 helper 前端/packet 对实际部分模块输入的独立 VM 检查中触发，错误为 E_HIA_BUDGET_STEPS。原 Source120+3 秒外层未超时，工作负载用时约 58.60 秒；“步数耗尽”与“墙钟超时”须分开。固定输入、原断言与原源码下的诊断已发布为 [256a4ac](https://github.com/TrillionniumFoundation/Hepta/commit/256a4ac3de12ebb2e5b0e09daa29bea3ae5581b0)，[49132951325](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49132951325) 最近观察排队。仅执行原两个方法，最多三个 VM 实例，每实例固定 4000000 步，记录第 2000001 步截面，仍共用 120＋3 秒 owner；不会追改原失败，也不把增加步数本身当优化。calls／峰值栈深包含进入深度守卫前的 invoke 尝试；带记录开销的参考执行时间不等同原生性能。[诊断发布与双独审](evidence/v27/reference-vm-diagnostic-publication.json)[原始 stderr 与 owner](evidence/v27/early65-source95-original-failure.json)

## 3. 新 agent 从哪里学会使用它

新语言不要求模型在训练时已经会写它。合理入口是版本化能力描述、语义和示例、结构化候选、确定性诊断、验证及评测闭环；MCP 是发现和调用这些工具的协议。机器码后端是这条链的执行目标和受控产物接口，agent 不应只面对没有类型和约束的裸机器码。官方 MCP 架构也区分 host、client 与 server，以及工具和资源能力。[MCP 官方架构](https://modelcontextprotocol.io/docs/learn/architecture)

现有工具覆盖 describe、artifact/read、context、inspect、candidate、verify、emit、evaluate、adopt、rollback 等 11 个接口。新 agent 可以先读能力和 target/profile 支持矩阵，再创建候选，接受确定性错误反馈，获取同源验证和测量，最后在被允许的 profile 内采用或回滚。工具可发现性解决使用门槛，不能证明模型必然会生成正确、最优或安全的任意程序。[既有 Agent 契约][agent]

Runtime 643c 对当前 main 的八路径改动保留原 16 字段，新增 7 个显式 Typed 参数并要求成组提供；保留主线 leaf 的两阶段处理、上下文限制和 120000 ms 生命周期。原 main 5357 路径逐字保持，三个 server 描述都保留主线前缀后再追加 Typed 说明，没有替换现行 catalog 或生产工作流。[当前源码发布](evidence/v27/runtime-current-main-publication-and-source55.json) · [独立前移复核](evidence/v27/runtime-current-main-peer.json)

Typed 当前只开放编译/Core 准入场景；三份 HIA image 的来源、工作区与拒绝/重启回放仍需实际安装验收，生成目标 ELF 不会在该场景中执行。Typed 新增许可仅限三对 manifest/image 的六个精确文件；原有 Hepta、output、private、Python 目录和 /usr/bin roots 仍保留。13 个新增 Rust 测试定义尚未实际执行；Python 原执行实际为 51 个非 Typed 方法加 7 个 Typed 方法，共 58 项，57 成功、1 错误。原 expected55 清单漏列了 3 个继承方法，新的独立控制器已绑定完整 58 ID。出错测试用只含 isolated 的 SimpleNamespace 替换 sys.flags，Python 3.14 的 argparse 还读取 ignore_environment，异常报告又读取 verbose；实际 347b 修复用局部代理只覆盖 isolated、其余属性委托捕获的真实 flags；两个原 CLI 场景、hosted guard、Popen 拒绝和断言均保留。[单 hunk 实际发布](evidence/v27/runtime-source58-product-publication.json)[完整原 stderr、58 方法与失败 summary](evidence/v27/runtime-source55-original-failure.json)

原失败产物的只读取回任务 [65fb41c](https://github.com/TrillionniumFoundation/hepta-runtime/commit/65fb41c2e8c88549c1374c51c58c286b2f0fa6f9) 已发布，[49126939345](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49126939345) 现已 success，Root 已从一次原日志恢复并核验 49 个 ZIP 成员、2957105 原字节；原 Source55 失败记录保留。另一独立提交 [c65b150](https://github.com/TrillionniumFoundation/hepta-runtime/commit/c65b1508b41608dbb48fc236eb6d3d7253c31c02) 固定同一 643c 源码，按原 CI 命令执行 fmt --check、两个 feature 配置的 check 和 Clippy，作业 [49129194645](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49129194645) 已实际失败：第一项 fmt-check 返回 1，后四项未运行；原 191130 字节失败 summary 和 1624913 字节 ZIP 已保存，格式差异正文仍待读取。新 Source58 控制器 [9f0c102](https://github.com/TrillionniumFoundation/hepta-runtime/commit/9f0c1025a25d568637ae4dde9a33fe2d40cdab68) 的唯一父是 347b；[49132703141](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49132703141) 最近观察排队，原 Source55 失败不会因此改写。未来 fmt/check/Clippy 或 Source58 通过，也不能替代 nextest、release 或真实 MCP/Hepta 安装配对。[Rust 原失败](evidence/v27/runtime-compile-only-original-failure.json) · [Source58 发布](evidence/v27/runtime-source58-controller-publication.json)[失败读取发布](evidence/v27/runtime-source55-carrier-publication.json) · [编译检查发布](evidence/v27/runtime-compile-only-publication.json)

## 4. Agent 与 NDU 应负责什么优化

Agent 适合提出算法、数据布局、分块与机器计划，NDU 可安排候选搜索、证明顺序、预算和停止条件。后端仍负责确定性翻译；独立检查和实际测量决定是否接受候选。优化由模型提出，不会自动消除规格、验证器或目标实现的错误。

可以把优化搜索放在agent侧，让后端处理确定性合法化与编码。仓库已经实现受限的显式机器计划：block-layout v1及machine-plan v2／v3／v4，涵盖块／函数顺序、r10／r11 scratch置换、有限立即数与select实现、对齐及显式标量寄存器赋值。当前检查器会绑定已重验Core，检查闭块内包含定义点的活跃区间，要求边参数先存临时槽再写目标；v4只对明确leaf白名单开放r8／r9，并保留ABI固定寄存器约束。已有选择到HIA原生machine-plan组件的适配入口。因此下一步是扩展现有计划与证明的覆盖范围、约束链和成本评估，不能将机器计划整体描述为尚待从零增加。该检查器验证给定分配，不自行搜索最优分配或证明收益，也不等于通用全局优化器。[现有计划及独立活跃区间检查](https://github.com/TrillionniumFoundation/Hepta/blob/f501602a677fc4fc85ea8344299f1e94c1e555c4/hepta/hia_machine_plan.py) · [HIA原生适配](https://github.com/TrillionniumFoundation/Hepta/blob/f501602a677fc4fc85ea8344299f1e94c1e555c4/hepta/hia_machine_plan_native.py)

历史上确有新会话 agent 通过工具完成有限数学任务的观察，但不能由此证明它训练时从未接触 HIA，或对任意程序都可靠。保留的64例 NDU 选择器实验中模型调用为0，候选选择相同且 NDU 路径更慢；普通 NDU CI 通过也不等于真实 agent 已产生净优化收益。[Agent 与 NDU 原范围][ndu]

下一阶段应对同一批任务、同等预算比较普通策略和 NDU，记录失败、超时、模型 token、构建、证明、测量及部署成本。目标程序快了多少与获得该产物花了多少成本必须分别报告；未知项继续记为未知。

对反复运行的程序，先比较“调用次数×每次节省的时间”是否覆盖新增搜索、构建、证明、测量和部署时间，再分别比较token与费用。一次性的很小内核可能不值得昂贵搜索；长期服务或固定硬件上的热点更可能摊薄这部分成本。这是实验设计上的判断，不是已测得的NDU收益。

## 5. 形式化安全、可信计算基与 Rust 的比较

可承诺的是明确语义模型和假设下的具体性质，例如有限函数的结果、规定的内存约束或实际供给字节与 Core 的对应。必须继续串起用户规格、Core、降级、目标对象、链接／ABI、真实加载字节和服务状态；其中一层成功不能代替其他层。[证明与可信基][formal]

例如，将无符号定宽乘法改成左移，必须保持相同的溢出语义；只有数学公式相似还不够。去掉数组边界检查，则必须证明所选执行域内的全部索引条件，或保留可检查的前提。静态证明能省去已经证明多余的运行时检查，但不会自动免费提供所有输入、并发、外部资源和硬件环境下的安全性。

现有114项抽象 Lean 定理不能直接变成完整实现精化证明。旧翻译验证的 v1–v7 范围不能转给 Typed v8 跨模块调用；新 v8 leaf 的 20 项 Source 在旧精确生成树 4ff0 的这次 Source95 中全部通过，7 项 SMT 实际执行仍为 0。该局部结果不能转签为 13ff 的正式资格，更不能替代完整 Source95 的两项错误。源码复核已确认33bc中的leaf、测试及formal文件与此前审查版本逐字一致，并保留既有固定Z3工作流入口；源码一致和入口存在仍不等于新作业通过。[原 20 项 Source 与整次失败](evidence/v27/early65-source95-original-failure.json) · [原源码边界](evidence/v26/v8-final-source-boundary.json)查询文本、hash 和 solver 回执也不能一概称作由独立小 checker 验证的证明证书。

可信基仍包括适用的语义和检查实现、编译／解码／证明工具、链接与装载、OS、硬件和明确外部假设。原生 RX 映射不等于 OS 隔离沙箱。有限 HIA 功能证明可能强于仅编译普通 Rust 对某项业务性质的保证；公平比较须使用相同程序、性质和环境，也允许 Rust 使用验证工具。无条件绝对安全不能成为这一阶段可勾选的成果。

可以把“难以信任的优化搜索”放在agent侧，把最后接受权放在小而独立的checker中；但必须证明实际机器字节与批准语义对应。编译器、汇编器或模型换了名字都不会自动消除这条证明责任。Lean官方同样保留逻辑、checker实现、规格正确性与隔离等假设；使用native计算证明还会扩大可信基。[Lean证明验证](https://lean-lang.org/doc/reference/latest/ValidatingProofs/) [CompCert语义保持](https://compcert.org/)

## 6. 相对 Rust／C++ 的性能结论

已有数据支持局部优势和局部劣势，并不支持普遍胜出。历史三内核记录中，leaf v2 的 quad 对两种对照较好；bitmix 对 Rust 较好、对 C++ 较差；affine 没有全面优势，canonical 路径还明显较慢。这些有限、特定源码和 ABI 的观察不能转给当前默认 MCP 或新 Typed 链；其中私有保留原件的复核范围也须继续注明。[性能口径和保留数据][performance]

相同 ISA 上不同语言可以产生相同机器码，因此“每个程序都严格更快”不能由语言身份保证。下一次测量应覆盖循环、内存、调用、向量化、并发和真实应用，使用同语义、同目标、合理优化配置，记录硬件与干扰条件，并把搜索及验证成本纳入收益判断。

将高层优化交给agent，并不消除指令选择、SSA消解、寄存器/栈安排、调用约定和链接等确定性工作。LLVM公开的后端结构展示了这些职责；HIA可以选择更小、更透明的实现，但仍须把相应决策做对。[LLVM后端文档](https://llvm.org/docs/CodeGenerator.html)

## 7. 跨平台和手机支持

仓库有受限 Linux x64、macOS ARM64 和 Android ARM64 的路径及历史运行证据，但它们绑定各自源码、profile、ABI 和设备条件。旧六端点各 868 项合计 5208，与另一组三端点 2604 属于不同活动，不能合并成新整合版本已经覆盖全部设备的结论。[既有平台范围][platform]

本轮针对旧 048 平台组合的准备失败已取得完整原件：原 Host642 ZIP 的 36 成员和 964982 原字节、8 条准备命令及 16 条 stdout/stderr 均已复核。失败约在 2.328 秒，producer 没有运行。记录中的 jsonschema 命名路径是普通文件、mode 0100777、uid 1001、nlink 1、195 字节；这个 mode 违反既有非组/其他可写条件，但原内部 fstat 与确切失败子条件没有记录，不能声称唯一首因已经证明。[Host642 完整原件](evidence/v27/host642-full-originals.json)

最小环境修复 [a229547](https://github.com/TrillionniumFoundation/Hepta/commit/a229547ddc8dd7cbe84172b55db925e9620c7798) 只允许固定 jsonschema 4.26.0 入口的同一已校验文件描述符去掉 022 写权限，保持完整内容、身份及其余依赖守卫。它在 [49125178636](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49125178636) 的实际执行仍然失败：准备 summary 20671 字节被保存，producer 被跳过；新的 328179 字节 ZIP、41 文件已上传，尚待读取具体首因。这个结果必须保持失败，不能由权限补丁存在或 GitHub 的 continue-on-error 步骤状态宣布通过。取回固定原 ZIP 的 [bbab70d](https://github.com/TrillionniumFoundation/Hepta/commit/bbab70df5222e17b71f0e77b20fa4494869c2f24) 已发布，[49129903528](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49129903528) 最近观察排队，不重跑 producer。[只读取回发布](evidence/v27/host-a229-carrier-publication.json)[修复与独立复核](evidence/v27/host-jsonschema-mode-peer.json) · [新原始结果](evidence/v27/host-jsonschema-mode-original-observation.json)

本轮 22 个新平台对象与新的 Mac/Android 设备执行仍为 0。该旧 048 组合即使后续通过，也不自动覆盖当前 13ff 的全树。Android 还需要分别验证 ARM64 ABI、Bionic/NDK 接口、实际 loader 与 JNI/应用集成；手机 GPU/Hexagon NPU 需要自己的后端和驱动/内存/同步验证，不能从 CPU 汇编器的存在推出。[Android ABI 文档](https://developer.android.com/ndk/guides/abis)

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

| 工作 | 已经核实 | 仍待完成 |
| --- | --- | --- |
| Hepta 三方整合 | 实际 13ff、唯一父 f501、3298 文件完整树；174 改动且无删除 | 13 份官方生成原件、完整新树与同源资格 |
| Journal 控制修复 | 精确合法调用识别；旧 12 拒绝控制保留，新增 10 subcase；独立复核通过 | 最终整合源上的 22 方法实际运行 |
| Runtime 主线前移 | 643c 八路径整合；347b 已作 flags 单 hunk 修复并保持另 5364 路径 | Source58 已发布待实际结果；Rust 格式失败修复、原测试和真实 MCP 安装 |
| 旧 Source95 原执行 | 95 执行、93 成功、2 错误；完整 75 份小原件、285922 字节已取回 | 两处 VM 首因与有效修复；完整 Core、cold 仍未执行 |
| Runtime 编译检查 | 固定 643c 的 c65b150 实际首项 fmt-check 返回 1，后四项未运行 | 原格式差异与修复；完整 check/Clippy、nextest/release |
| 新65 ZIP 目录探查 | 原 ZIP 6955440 字节与 7 范围 hash、395 目录成员、107282 字节目录已核实 | 打开成员/CRC/10 份正文未由目录探查完成 |
| Host 准备修复 | 旧失败完整原件、新 a229 严格定点 mode 修复已执行 | 新执行仍失败；完整新失败 summary、22 对象及设备验收 |

[整合根审](evidence/v27/current-main-integration-root-review.json) · [Source95 原件](evidence/v27/early65-source95-original-failure.json) · [目录探查实际原件](evidence/v27/new65-actual-archive-probe.json)

Source95 原始 unittest 输出的分组计数如下。它只属于这次 55c 控制器物化出的 4ff0；“错误”列是 unittest error，不应改写为断言 failure 或跳过。

| 分组 | 实际运行 | 成功 | 错误 |
| --- | ---: | ---: | ---: |
| CoreModuleGraphSourceTests | 3 | 3 | 0 |
| ElfLinkerSourceTests | 2 | 2 | 0 |
| InstalledFixtureRoleInventoryTests | 1 | 1 | 0 |
| CoreWorkflowContractTests | 24 | 24 | 0 |
| ScalarHelperModuleSourceTests | 5 | 5 | 0 |
| ScalarHelperFrontendSourceTests | 2 | 1 | 1 |
| ScalarModuleSourceTests | 6 | 6 | 0 |
| TypedWorkspaceAgentSourceTests | 3 | 3 | 0 |
| TypedWorkspaceInstalledSourceTests | 2 | 2 | 0 |
| TypedWorkspaceScopeSourceTests | 3 | 3 | 0 |
| V8LeafSourceTests | 20 | 20 | 0 |
| ScalarHelperPacketSourceTests | 5 | 4 | 1 |
| BorrowedModuleSourceTests | 5 | 5 | 0 |
| KeywordModuleSourceTests | 14 | 14 | 0 |
| 合计 | 95 | 93 | 2 |

两项错误分别为 ScalarHelperFrontendSourceTests.test_partial_module_representation_does_not_fabricate_or_admit_an_import 和 ScalarHelperPacketSourceTests.test_independent_VM_full_frame_and_real_partial_import_not_admitted。二者都从原输入进入独立参考 VM，在第 2000001 次 tick 触发预算错误。当前证据不能据此区分“有限工作量略超测试预算”“低效 helper”与“意外循环”；下一诊断必须提供实际热区和有限退出证据。完整 Core 和 fresh cold 是 NOT_RUN，不是 PASS。

### 接下来的具体接受条件

1. **定位并修复两处实际失败链。** 对 VM 保持原输入、原断言及固定源码，用单一有限诊断窗口记录 tick/call 热区；原 200 万步结果保持失败。对 Runtime 已根据 Source55 完整原 stderr 完成 flags 替身修复并重绑完整 58 ID，下一接受项是实际 Source58 结果；同时取回首个 fmt-check 原差异，修复格式后在真实后继源码继续原五项检查，保留全部原控制。若诊断显示固定宽度数据访问循环是主要成本，再作保持顺序、effects、边界与定宽语义的代码改进；不得特判参考 VM 来制造通过。
2. **完成 13ff 的官方生成。** 按 catalog、helper/packet/borrowed、journal、keyword、coverage/support 的依赖顺序生成 13 个输出，建立完整源码 map。生成 job 使用只读权限；若需要把实际生成正文发布为 Git blob，由另一独立 runner 的固定脚本在验证原件后处理。GitHub contents:write 的权限范围本身较宽，不能把脚本只调用 blob endpoint 说成平台授予了“仅 blob 写权限”。该 publisher 不运行源码、修改 ref 或签发资格。
3. **在真实最终源码上验收产品。** 运行原 Source、完整 Core、一次 fresh cold，再运行对应的普通工作流、Native 和 SMT；每条结果绑定真实提交、目标、工具与完整原输出。旧树结果、源码相等和 metadata 成功均不转签。13ff 当前源码与两处失败测试的字节关联继续公开。
4. **闭合 Runtime 和实际安装配对。** 五项 fmt/check/Clippy 是独立的先行编译观察；还需原 CI 要求的双 feature nextest、release 和实际 MCP 场景。目录必须来自整合后的同一 Hepta 产品，绑定 cold B3、image/manifest、拒绝、未执行目标 ELF 和重启回放，不能覆盖已有 leaf catalog。
5. **完成原生模块及平台。** 借用资源片的 5 Source 已在 4ff0 通过，4 Native 仍须同源验收；关键词保留原 38 项矩阵和 180+3，不用已完成标签冒充整次成功。根据新 Host 完整首因关闭环境阻断，真实生成 22 对象，再验证最终及加载字节、ABI、独立预期、退出与清理。
6. **继续完整自持有与证明。** 扩展一般 CFG、store、资源 join、分配、别名、返回和跨模块调用；迁移规范作者源、实际 worker、安装、取消、升级、持久状态和恢复。先让替代路径通过真实调用方契约，再移除旧实现。补充实现到实际机器字节、ABI 与装载的性质保证，明确可信基。
7. **测真实 agent/NDU 和性能收益。** 同任务、同预算、真实模型调用，对算法、布局和现有 MachinePlan 做候选搜索；记录成功、失败、token、构建、证明、运行和部署总成本。扩大到代表性循环、内存、向量化、并发与应用负载后，才能判断在哪些设备与任务上优于合理配置的 Rust/C++。

REA 仍为 229 OPEN／0 qualified／NOT_REVERIFIED。它是迁移账本状态，不是整个语言的完成比例。当前没有证据证明所有 blocker 已关闭，也没有证据足以声称本次已连续运行 40 小时；本轮没有建立每小时续研任务。最新提交、每次原作业观察时间与未决项见[当前状态 JSON](HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.json)。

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
