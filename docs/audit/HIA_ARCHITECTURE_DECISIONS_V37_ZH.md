# HIA 架构、机器码、自举与 Agent 接入审计 V37

**结论：HIA 已具有独立语言语义、直接机器码路径和有实际证据的限定自举；“整套 Core 已完全自托管”“全语言绝对安全”“全局性能超过 Rust/C++”“一份代码已经覆盖全部局域网设备”仍未成立。** 本版把已执行结果、已发布源码、静态审阅和后续目标分开记录。整体状态为 **OPEN**。

本轮继续实施并发布了编译器源码身份、前置处理、Agent discovery、source-bound producer、Runtime 监督与环境观察方面的修改。最新 producer 提交是 [1c2ab84b](https://github.com/TrillionniumFoundation/Hepta/commit/1c2ab84be0e53369f4f09b26d4eaab7f8da43315)。它已有真实 Source 验证，service/worker/Runtime 对新 profile 的实际接线仍在推进，不能把独立模块的存在写成 MCP 编译入口已经完成。

## 1. 范围、版本与证据规则

本次工作检查了两个仓库的完整 Git 文件清单、关键调用链、语言与后端实现、源码导出和安装约束、正式工作流、原始作业日志、原件归属及设备证据。全仓文件清单覆盖不表示每一个历史文件都取得了同等深度的逐行证明。结论绑定具体 commit、源码集合、方法和设备，避免把某一分支的成功移植给另一分支。

| 对象 | 精确身份 | 本版如何使用 |
|---|---|---|
| Hepta 已完整取得原 Source/Formal/Native 成功的基线 | [16c0d200](https://github.com/TrillionniumFoundation/Hepta/commit/16c0d20089eefc270a65229c18b2c42fc9ae61b2) | 原有各层资格的事实来源；新 compiler-owned 完整 f0 方法仍另行验收 |
| 前置处理和 Agent discovery | [06a32ab7](https://github.com/TrillionniumFoundation/Hepta/commit/06a32ab77f6cf7aadc294388b4c81d6b95344d40) | 已发布；正式 Source935、Formal152 成功；Native 本版最后观察仍运行 |
| 新 source-bound producer | [1c2ab84b](https://github.com/TrillionniumFoundation/Hepta/commit/1c2ab84be0e53369f4f09b26d4eaab7f8da43315) | 新增真实候选与四组件绑定；本地 Source7 与官方生成通过；尚无新 Native/MCP 资格 |
| 主线关键词生成同步修复 | [2b0ca059](https://github.com/TrillionniumFoundation/Hepta/commit/2b0ca0592fd81df886954238c766e711e1415ecb) | 前置 Source22 修复有效；后续正式 Source 暴露容量与历史源码绑定问题，失败保留 |
| 并行推进后的 Hepta main | [167e21a8](https://github.com/TrillionniumFoundation/Hepta/commit/167e21a84ee86a46d62b0c9ec600eb25cfb42e14) | 实际 ref 已观察；新增纯表达式简化和固定历史 fixture；本线程正在独立复核，不继承旧 CI |
| Runtime 原 MCP 成功版本 | [81f59a0f](https://github.com/TrillionniumFoundation/hepta-runtime/commit/81f59a0f7e5157c1ab7143ab3a999a663675796f) | 与固定 Hepta96c2 配对；Typed/Resource 编译调用实证 |
| Runtime 格式与诊断后继 | [b503e211](https://github.com/TrillionniumFoundation/hepta-runtime/commit/b503e211b84365220cc1438ba39a9e7394b54afa) | Rust 原 CI 成功；另一条 MCP 作业因 cold 超时失败，分别报告 |
| 并行推进后的 Runtime main | [199cd498](https://github.com/TrillionniumFoundation/hepta-runtime/commit/199cd498309fceed40f11e4ea2844e5e32463a8a) | 已观察实际提交及新增 source-map 文件范围；不将其提交自述当作本线程重新验收 |

这些 main 更新属于并行工作，不能归功于本次 Root 的发布，也不能用来覆盖已保存失败。Root 本轮自己的产品发布使用独立分支和有预期旧值的 ref 更新，没有覆盖两个 main。运行中状态仅是本版最后一次观察，不能解释为实时状态或持续后台工作的承诺。

关键新增证据见 [CI 原件复核](evidence/v37/ci42-root-review.json)、[producer 独立最终复核](evidence/v37/compiler-owned-producer-root-review.json)、[producer 发布回执](evidence/v37/compiler-owned-producer-publication.json)。既有基线和历史设备证据见 [V36 固定报告](HIA_ARCHITECTURE_DECISIONS_V36_ZH.md)。

## 2. HIA 是否是一门独立的智能化汇编语言

**可以认定其拥有独立语言身份；技术上更准确的描述是“带类型、效果和资源语义的抽象汇编语言”。**

语言独立性应由语法、语义、可表达的程序、诊断与执行规则判定。实现中仍有 Python 或 Rust，不会自动把 HIA 变成这些语言的语法别名。反过来，源码后缀或“原生”命名也不能单独证明独立语言。

仓库中的 HIA/Core 已有函数、基本块、显式数据流、类型和 ABI、控制流、借用和拥有资源、能力与效果约束，以及对象和机器码生成路径。它并非所有操作都一一对应 CPU 指令的传统 ISA 汇编；资源和较高层操作需要确定的 lowering。这种设计可以保持机器级控制，同时保留可验证的中间语义。

“智能化”主要体现为 Agent 使用上下文选择算法、数据布局、专门化和候选变换，以及通过工具获得诊断和测量反馈。它不意味着汇编器已经具有通用最优程序搜索能力，也不要求语言必须出现在模型预训练语料中。

用户提出的直接机器码后端是合理要求。在已经验收的有限路径中，存在自有编码、对象容器、链接和原生执行能力，不能笼统称为“只是 Python 模拟器”。同时必须逐条说明某次操作使用的是 VM、宿主辅助、自有原生组件还是新的完整编译器入口。

## 3. “直接汇编成机器码”仍需要哪些职责

把工具叫汇编器不会消除以下职责：规范化和语义检查、寄存器与栈位置分配、指令选择、调用约定、分支位移、重定位、对象容器、链接、装载与执行环境。LLVM 的[代码生成文档](https://llvm.org/docs/CodeGenerator.html)也明确区分这些职责；HIA 可以自己实现它们，但不能将它们从正确性边界中省略。

建议保持如下分工：

| 层 | 应承担的责任 | 需要的证据 |
|---|---|---|
| HIA/Core 规范 | 程序、类型、效果、错误、资源和并发语义 | 版本化规范及可执行对照 |
| Agent 候选规划 | 算法、布局、专门化、调度、候选搜索 | 完整候选与基线、目标、预算记录 |
| 确定后端 | 将已接受的计划变成 ABI、对象和机器字节 | 可复现输出、独立字节检查 |
| 独立 verifier | 检查候选语义、目标码关系与前提 | 可重放证明义务、失败与 unknown 拒绝 |
| Runtime | 调用、文件与进程身份、限额、测量、发布 | 绑定同一源码和环境的实际调用原件 |

Agent 的公共入口应该是有类型的请求和候选合约。直接机器码后端位于这个入口之后。将任意地址、裸指针、任意入口或调用方自报的“验证通过”交给 Agent，并不是语言开放性的必要条件。

## 4. 自举到哪里了，距离整套自闭环还差什么

已有冷启动和自重编译证据是真实进展。固定版本中存在 B1=B2=B3，以及修改后的 M1 不同而 M2=M3 的限定自举验证。16c0 的原 Native 作业取得 cold11/11、语言1242/1242、keyword 内嵌5163项检查通过。[原 Native 复核](evidence/v37/hepta-16c0-native-root-review.json)

**这些结果证明被测编译器及对应链路的固定点性质；它们不等于整套产品已经摆脱宿主。** 在16c0的完整清单中，仍有207个 .hepta 文件和1358个 Python 文件，其中249个属于 Python package。文件数不是能力比例，但说明不能宣布整个宿主栈已经删除。正式合同也没有宣布 whole native delivery 完成。

整套闭环至少应逐项覆盖：

1. 词法、解析、类型、效果、资源与 Core 检查。
2. lowering、寄存器/栈布局、ABI、机器编码、对象、链接。
3. JSON/包入口、文件与错误处理、诊断和工具协议。
4. 冷启动、重编译、差异输入、固定点和非固定点检查。
5. 安装、模块查找、动态依赖、独立运行与故障恢复。
6. Agent 服务、请求生命周期、事务和发布控制。

源码能描述自己只是第一层；必须由已绑定的原生链路处理完整原始编译器输入，保留输出并确认实际来源。最后退役宿主也必须按职责完成，不能先删除仍在承担能力的旧实现。

当前新增的 compiler-owned 配置允许三块各1MiB payload，合计3MiB；这不是进程 RSS 上限，也没有改写旧 v2 的2MiB合同。原完整输入466227B配两个最大可写区需要2563379B。原同源 B3 曾为673413B，旧布局留给输出582349B，差91064B，因而新增配置有具体容量依据。但旧 B3 不能替代新方法自己的 fresh cold 结果。

新原始 f0 是125函数、1470块、8136条 Core 操作。29ce 的活跃源变为1475块、8192操作；这种变化必须重新确定来源与资格，不能只替换哈希继承旧 f0 的验收。并行 main167e21 又将一个纯表达式简化以减到8190；本版保留独立复核状态。[主线源码差异复核](evidence/v37/main29-selfhost-lexical-root-review.json)

自举固定点也不能排除被共同继承的种子缺陷。若要削减种子信任，应明确种子、构建环境以及多样化编译比较的假设，而不是把固定点当成任意工具链的可信证明。参见 [Diverse Double-Compiling](https://dwheeler.com/trusting-trust/)。

## 5. Agent 是否需要 MCP，以及本轮真正接通了什么

MCP 或等价工具接口是适合的接入方式。新语言没有预训练知识并不构成不可用：Agent 可以先读取版本化语法、目标 profile、例子、诊断和工具 schema，再提出候选并根据检查结果修订。[MCP 工具规范](https://modelcontextprotocol.io/specification/2025-06-18/server/tools)

现有公开接口已经包含11个 HIA 工具，覆盖 describe、artifact、read、context、inspect、candidate、verify、emit、evaluate、adopt、rollback。Runtime81的原作业并非只检查目录：Typed/Resource两组各40项检查成功，分别记录67/71次实际调用，每组11次 transport session。此时 workspace 仍为 compile-only，target_executed=false，独立机器语义证明和资源指针所有权字段不能推成 true。[原 MCP 复核](evidence/v37/runtime-81-mcp-root-review.json)

新 compiler-owned 路径的三个阶段必须区分：

| 阶段 | 实际结果 | 未覆盖 |
|---|---|---|
| 06a discovery | 新合同与说明可被 Agent 读取；原11工具 schema 保留 | 不等于可编译新 profile |
| 1c2 producer | 重建完整固定 workspace；逐字确认调用方候选；绑定四原 owner 的 manifest/source/image；保全12个输出与独立3MiB policy | Source使用受控边界回调；没有新 Native、安装或 MCP 资格 |
| service/worker/Runtime 接线 | 正在实施显式的新 source-export profile | 当前不能写成已完成或已部署到局域网设备 |

1c2 的7个 Source方法实际通过；14项监督模拟控制通过；两轮各3条官方生成/检查命令全部返回零，两轮源码图和生成正文相同，测试前后最终源码不变。最终完整树为183d8c3f，共3387文件、91588011B；仅4路径变化。Root独立核对完整树、全部修改正文、1188项源码 authority、31份小原件和8个实际阶段的16条输出流。[最终原件索引](evidence/v37/compiler-owned-producer-final-index.json)

旧 build.json 保留原 authority 和 UNEXECUTED 状态，新 policy 独立保存。read_retained_build 的 admission 是读取观察值，不是调用方的执行授权；原 builder 的 graph=1也不是整个 producer 路径的总 graph 次数。新入口继续拒绝 ambient owner scope、任意 manifest、目标执行及把安装环境自动别名到源导出环境。

下一步要让 service/worker 真正选择该 producer，并在 Runtime 中加入显式管理员配置和 profile 选择，再用实际端到端工具调用保全来源、候选和输出。若只新增模块、文档或工具名而没有贯通调用链，就不能算接入完成。

## 6. 完全由 Agent 做优化，是否还需要编译器优化

可以让 Agent 主导程序优化，并让确定后端承担透明、可预测的映射。Agent可根据应用上下文改变算法、布局、批处理、分支结构、专门化条件和指令计划；这些选择往往超出传统单次局部优化的上下文范围。

但“无需传统优化器”不等于无需正确性处理或后端决策。即使 Agent 明确给出寄存器和调度，后端仍要检查它们与语义、ABI和机器限制相容。若让后端自动安排这些内容，就必须将相应确定规则写清楚。也应保留一个可理解的默认生成路径，否则简单代码都依赖昂贵搜索。

用户同时要求“由 Agent 负责所有优化”和“汇编器全局优化到超过 C++/Rust”，应把职责重新表述为：**Agent 与确定后端共同构成优化系统；汇编器可以执行已选择的计划，最终性能由等价性和测量决定。** 不需要为了名称把全程序分析、布局和代码生成的职责藏起来。

代码生成耗时、生成代码的运行速度、Agent 搜索成本是三个不同指标。本轮前置处理曾取得不同方法下的2.060s、4.297s、7.780s等子集观察；它们包含范围和环境不同，不能直接排列成产品性能曲线。原2秒完整 adapter资格仍为HOLD，不能通过移出检查、放宽时限或选取最短一次运行来关闭。[前置处理最终复核](evidence/v37/compiler-span-discovery-root-review.json)

## 7. NDU 如何优化 Agent 的宏观行为

这一方向可行，但目前更适合表述为待验证的控制框架。令状态包含程序版本、任务与设备上下文、预算、已取得证据、失败历史和性能分布；动作是选择候选、请求证明、运行测试、测量、停止或提交。收益包含正确性约束下的速度、内存、能耗和质量改善，成本包含 Agent 推理、证明、编译和测试资源。

一个设计形式是预算化 Bellman 递推：V(s,b)=max_a E[r(s,a)+γV(s',b-c(a))]，只在满足安全与资源约束的动作集合中取最大值。这里的公式是本报告提出的工程表达，并不是仓库已经证明的连续 NDU 定理或全局最优保证。

可用于宏观控制的具体问题包括：本轮应该优化哪个瓶颈；何时停止搜索；何时做昂贵证明；哪个设备值得重新专门化；何时已有收益不足以抵消维护或推理成本。正确性和来源验收应作为硬约束，不能成为可以用性能分数补偿的软奖励。

现有证据包括有限的64对场景、128项选择器检查、64次原生有限比较，以及独立的18项离线完成控制；它们不是可任意相加的一组新训练样本。尚未证明 fresh model provider 在线学习的净收益，也未证明真实复杂工作负载中的全局最优。

下一轮应预注册预算和保留测试集，把固定策略、同预算随机或贪心搜索、无 NDU 的 Agent，以及 NDU 策略进行配对比较。主要指标应该包含端到端质量和全部成本，避免只统计成功候选或只报告最优一个种子。

## 8. Verifier 能否保证绝对安全，是否可以超过 Rust

**可以为明确定义的程序集合和性质给出很强的保证；不能据此承诺整个系统的绝对安全。**

当前的形式化工作有实质内容：7个 Lean 抽象模型、114项定理以及152项正式测试；不能把定理数量和测试数量相加。原日志把状态明确写为 kernel_checked_abstract_models。[16c0 Formal](evidence/v37/hepta-16c0-formal-root-review.json)、[后续原 Formal 结果](evidence/v37/ci42-root-review.json)

Safe Core路径还具有独立 Core 与最终 x86/ELF 字节检查，使用非空性SAT和若干UNSAT证明义务，并拒绝unknown。它当前限定在单函数、16块、64操作、一个借用、六个ABI字、无环及有限文本范围。这个范围不能自动延伸到125函数和八千余操作的完整编译器。

当前缺口是实现到数学模型以及模型到实际机器的连接，包括：规范化 SSA 导出与 Lean 模型是否一致；解码器和执行语义是否对应真实 ISA；对象、重定位和装载器是否保持证明前提；FFI、OS、并发及硬件属于什么可信假设。[形式化精化边界](evidence/v37/formal-refinement-frontier.json)

Rust 的保证也有明确边界，尤其是 unsafe、FFI 和未定义行为约束。[Rust Reference](https://doc.rust-lang.org/reference/behavior-considered-undefined.html) 对特定函数的功能、边界或资源性质，HIA 的额外证明可以强于只依赖 Rust 类型检查所得的保证。但公平比较还要包含 Rust 加 [Verus](https://verus-lang.github.io/verus/guide/) 等验证工具；不能只根据语言名称排序安全性。

减少对大型编译器的依赖，可以缩小一部分信任边界；自有编码器、verifier、证明内核、loader和运行环境则形成新的边界。与 [CompCert](https://compcert.org/) 类似，强结论必须有明确的语义保持定理和适用条件。Agent生成代码也不能成为可信假设的替代品。

最小可交付的下一段证明应先选一个纯 u32 直线 SSA 子集或零导入 u8 叶函数，将真实规范化输入、检查器输出、最终机器字节和模型完整连接，再逐步加入分支、调用和资源。这样每次扩展都能说明多证明了什么，而不是宣称一次获得“绝对安全”。

## 9. 能否全局超过 Rust 和 C++

存在在特定任务、输入分布和设备上胜出的可能。更好的算法、上下文专门化、数据布局或更适合目标的指令计划，都可能产生收益。**没有证据支持 HIA 已有普遍超过优化后的 Rust/C++ 的全程序优化器。** 原生汇编也不会仅因绕过高级语言就自动更快。

现有少量内核与31轮 MachinePlan观察结果并非单向胜出，不能外推到全语言、完整应用或全部设备。至少要保持相同语义、整数溢出规则、边界检查、分配与并发条件，使用明确的 release/优化设置、相同硬件和保留输入，分别测量延迟、吞吐、内存与能耗。把 C++ 未定义行为当成合法优化，或让一侧多承担检查，都不是公平比较。

若 Agent 搜索与证明花费较多，还应报告摊销点：部署后累计节约何时超过搜索、编译和验证成本。HIA真正有价值的目标是“在给定上下文与成本约束下，持续产生可证明正确且经测量改善的代码”，而不是预先保证所有程序都更快。

## 10. 跨平台和局域网全部设备

同一份可移植 HIA/Core 可以面向不同目标生成原生程序；同一份机器码不可能仅靠接入局域网就兼容不同 ISA/ABI/OS。应分清源码语义、指令集、对象格式、调用约定、系统接口以及实际设备部署。

| 平台 | 已有证据范围 | 尚不能据此宣称 |
|---|---|---|
| Linux x86-64 | 当前最完整的机器码、对象、链接、cold和多组件验证 | 所有语言特性、整套宿主已退役 |
| macOS ARM64 | 历史有限profile：11程序、22输入、868用例，并有22组已装载文本与22组RX映射检查 | 完整ARM64编译器自举及所有Agent/系统接口 |
| Android ARM64 | 历史同样的11程序、22输入、868用例，22组对象到可执行及装载文本连接；Android16/API36范围 | 该批证据没有实际RX映射资格；不能写成全部Android App可用 |
| Windows | 本版没有闭合完整对应验收 | 仅靠x86-64编码就支持Windows ABI与系统服务 |
| 手机GPU/Hexagon NPU | 与ARM64 CPU后端不同的目标 | CPU代码可以自动作为GPU/NPU程序执行 |

Android官方 [ABI说明](https://developer.android.com/ndk/guides/abis) 也表明CPU指令与ABI不是可省略的一层。对ROG、AI MAX、Pocket4、台式机、Mac和手机，最终需逐台固定系统、ISA、ABI、工具与设备身份，运行相同语义测试和相应平台的对象/装载/调用检查。手机App操作还依赖系统权限与服务集成，不能只靠语言后端解决。

既有局域网HIA profile观察仍有DENY_ALL、execution=false、MCP未注册及宏观学习未启用的范围。这不是说通用远程操作工具不可用，而是不能把通用工具访问设备当作HIA产品部署已经通过。

## 11. 本轮关闭了什么，哪些失败仍有效

| 工作 | 已完成 | 仍保留的边界 |
|---|---|---|
| 编译器前置处理 | 减少重复处理；单次span索引；保留两次Core检查及原始正文 | 全adapter2秒仍未满足；新结果不构成目标代码性能比较 |
| Agent discovery与producer | 06a、1c2已发布；本地Source11和Source7分别有原件；最终源码authority闭合 | 不是全链MCP、安装或完整自举资格 |
| 主线关键词生成 | 2b0仅两路径；官方两轮8命令与Source22通过 | 后续Source失败继续存在；不能用前置局部通过覆盖整组失败 |
| Runtime格式与诊断 | b503原Rust门成功；nextest2779+2734=5513次执行，2781个唯一名称，2732重叠 | 不能等同5513唯一测试；其MCP cold失败仍保留 |
| Runtime81 MCP | 原作业整体SUCCESS；Typed/Resource各40项；cold174.727s在原180s内 | workspace目标执行、独立机器证明、生产激活仍未成立 |
| Runtime b503 MCP失败定位 | 原cold为180.2646s超时；同源码清单和六个图像哈希已比较；36/38阶段完整 | 不能猜最后两个阶段的准确开始时间；不能靠拉长内限关闭 |
| 私有Python复制与观察 | 5526原作业保全9881条目、81件ELF；来源前后相同 | 被复制Python3.14.10从未执行；21依赖及包闭包尚未批准 |
| RUNPATH源码候选 | 默认禁用；固定80个44B域，另一个python.o保留；AST完成 | 纯字节Source14未验收；peer发现原deadline、非阻塞打开和有界目录枚举缺口，修订中 |

2b0正式Source共报告828个测试方法，821通过、2失败、5方法错误，另有2个class setup错误；最后一组报645项、2失败7错误。其失败是“8192严格小于8192”的断言，以及历史编译器完整源码身份拒绝。[原失败与完整分类](evidence/v37/ci42-root-review.json)

另一条并行main167e21已提交历史fixture与纯表达式简化，正在独立验证。不得重复制造同样补丁，也不得把其提交说明中的Source成功当作本线程新的原执行结果。

监督方法也存在版本边界：主线关键词修复使用的旧方法在实际九条正常路径完成，但后续静态审阅发现它在ECHILD异常路径信号前缺少原wait relation确认。这个缺口保留为附加发现，不重跑或篡改旧Source22；新的b286监督方法另行增加该确认，并有14项模拟控制。原进程组清理证据不证明没有逃逸后代，也不证明完整系统级进程隔离。

## 12. 下一步按依赖推进

| 顺序 | 可验收交付 | 关闭条件 |
|---|---|---|
| 1 | 实际新main修复复核及显式Agent compile route | 当前源码与历史fixture职责明确；service/worker/Runtime真实选择新producer；候选、四owner和输出贯通 |
| 2 | 原环境的依赖与调用前提 | 默认禁用候选的Source通过；只处理固定原件；实际依赖、解释器、包与权限闭包独立完成 |
| 3 | 新compiler-owned完整f0原生资格 | 同一最终源fresh cold；四实际owner；小输入与完整原始源码；原2/20/180+3预算；输出和清理原件完整 |
| 4 | 宿主职责逐项退役 | 每个仍由Python/Rust承担的职责有原生替代、对应真实调用、安装与故障对照 |
| 5 | 证明与实现连接 | 从最小真实子集取得规范化输入到最终机器字节的精化证明，再扩张适用范围 |
| 6 | NDU与性能对照 | 固定预算与保留任务；报告所有成本、失败和分布；证明净收益而非只选成功候选 |
| 7 | 逐设备交付矩阵 | 每个OS/ISA/ABI与所需系统接口独立验收，CPU/GPU/NPU分别记录 |

本轮没有设置每小时两项的续研任务，也没有把未发生的长时运行写为完成。已发布代码、原始结果和开放条件可独立审查；“全闭合”仍需上述实际验收。

## 参考与证据入口

- [V37证据索引](evidence/v37/index.json)：固定Git对象及完整文件身份。
- [编译器producer原件束](evidence/v37/compiler-owned-producer-source-bundle.json)：四路径完整before/after、严格补丁和执行依据。
- [主线关键词修复复核](evidence/v37/main29-keyword-root-review.json)及[发布回执](evidence/v37/main29-keyword-publication.json)。
- [原b503 cold诊断](evidence/v37/runtime-b503-cold-root-review.json)和[5526环境复核](evidence/v37/runtime-5526-environment-root-review.json)。
- [形式化边界](evidence/v37/formal-refinement-frontier.json)、[MCP能力差距](evidence/v37/compiler-mcp-gap-matrix.json)。
- 外部原始文档：上文所链LLVM、MCP、Rust、CompCert、Verus、Android及DDC。引用这些文档是说明职责与保证条件，不是替HIA签发资格。
