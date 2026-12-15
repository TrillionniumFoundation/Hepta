# HIA 架构、机器码、自举与 Agent 接入审计（证据系列 V38，修订 R57）

**HIA 的独立语言身份、自有直接机器码后端、有限自举和真实 MCP 接入已有实际依据。全 Core／Worker 自托管和逐设备交付仍有具体工程缺口；性能按明确任务、设备与全部成本验收净收益。无条件绝对安全与对所有程序普遍超过 Rust／C++ 不作为可保证关闭的工程结论。**

本报告把结构设计、现有实现、原始执行记录和形式化命题分别列明。[当前结论](../CURRENT.md)是简明入口；第 2—10 节解释架构，第 11 节保留历史推进与失败，第 11.23 节记录本轮新的实际结果。

## R57 当前已核结果

已完成的真实 MCP 验收绑定 [Hepta 4e49ae94](https://github.com/TrillionniumFoundation/Hepta/commit/4e49ae94601dfc000218a929ac12c354da412134) 与 [Runtime 85be54b0](https://github.com/TrillionniumFoundation/hepta-runtime/commit/85be54b00fbe151c7bae272e3cd63dda5ca372c2)。CI157 的 151 个选中单元测试全部通过、零跳过；三个场景各自的 18／41／15 项断言全真，实际调用 11 项 HIA 工具。冷启动 11 项及语言覆盖 1,242 项分别通过；两个有限自举执行方案各覆盖全部 256 个 u8 输入。Worker 的 JSON／日志层仍使用 Python，compiler-owned 完整 f0 与 complete-pipeline source 场景仍是编译对象边界。三份大报告的完整正文和所选原件已核，不把归档全部 8,272 个成员声称为已独立完成语义审计。[真实 MCP 原件复核](evidence/v38/r57-ci157-real-mcp-root-review.json)

Runtime 的四项 HIA 合同矩阵全部通过：两个 default 模式各 193 项、两个 c703 模式各 179 项，共 744 次观察、193 个不同测试 ID，零选中失败／跳过。该提交普通 Rust CI159 也已成功结束：all-features／no-default-features 分别 2,885／2,840 次通过，去重为 2,887 个 binary/test ID；分别报告 46／34 次跳过。34 组 Python 共 952 次观察，951 通过、1 跳过，其中 742 个可逐名核对。23 段实际 shell 命令与冻结工作流逐字相等。三个原始 artifact、43 个完整成员核对了取消与同 owner 恢复、stderr 背压回复及有限 ZIP 结构检查。[矩阵](evidence/v38/r57-runtime85be-contract-matrix.json)、[CI159](evidence/v38/r57-ci159-runtime-root-review.json)、[artifact 复核](evidence/v38/r57-ci159-artifact-root-review.json)

[Hepta 70bcd773](https://github.com/TrillionniumFoundation/Hepta/commit/70bcd773ce063419eee533abfd3532efb2356e19) 自身完整 Source 已在 CI158 通过：17 组、1,059 个不同测试 ID、零跳过。CI154 的 selected 证明链也已通过：Source29、证据检查7，以及九次 Lean 检查中预期的五接受／四拒绝。独立复核重建了实际 Lean 输入、真实 Core／SSA 绑定及全部九次检查。它证明限定程序在明确模型中的性质，不扩展为整个 Python 实现或物理 ISA 的正确性。该提交自己的 Native CI156 在原 180 秒 keyword 总限额内超时，失败保留。原归档已定位相邻重复源码扫描；四路径修复候选 7f5566b1 已双审，保持全部 38 阶段、两 worker、固定点、前后来源验证和原限额。正式生成载体 b50c4b10 的十条官方命令全部成功，两轮及最终的五份派生正文逐字相同；随后 Source8 因测试夹具漏接原 PROFILES 常量报 10 项 NameError，原失败及缺少 after-tests 映射的证据 HOLD 保留。夹具修复 [f5b629c1](https://github.com/TrillionniumFoundation/hepta-runtime/commit/f5b629c1077c1ebcb0f78c92f352ee8d3205151f) 已双审并发布，仅恢复受原源码 AST 约束的常量绑定和相关身份；产品源码、八方法、两轮生成及限额均不变，等待新提交自己的结果。[首次失败](evidence/v38/r57-ci162-generation-failure-root-review.json)、[夹具后继](evidence/v38/r57-native-scan-r2-publication.json)[Source](evidence/v38/r57-ci158-source-root-review.json)、[证明 Root](evidence/v38/r57-ci154-selected-proof-root-review.json)、[证明独审](evidence/v38/r57-ci154-selected-proof-peer.json)

与 main 的接口冲突已实现为 [bd5874cc](https://github.com/TrillionniumFoundation/Hepta/commit/bd5874ccb94fd4419ce6555224d269672c9d0ac2)：以 de567cf3 为唯一父，13 个路径改变，3,415 个原叶及全部 1,142 项 SUPPORT authority 保持；来源闭包和新的五字段输出均已接合。新提交自己的 Formal CI160 已通过 152 个不同测试、零跳过，八段命令与该提交的工作流逐字相等；selected CI161 的 Source29、证据7及九次 Lean 中五接受／四预期拒绝也已通过，96 份完整原件与 3,428 叶完整 Git 树已核。Source／Native 仍须各自终态，旧提交结果不转授。[自身 Formal](evidence/v38/r57-ci160-main-formal-root-review.json)、[自身 selected](evidence/v38/r57-ci161-main-selected-root-review.json)[移植复核](evidence/v38/r57-selected-main-port-root-review.json)、[发布](evidence/v38/r57-selected-main-port-publication.json)

Android R4 的浮点 timeout 被 API 拒绝，历史链接和目标执行次数仍为零。R5 对请求剩余 timeout 取整数下界，12 项 Source 控制和独审后，唯一一次实际运行的五阶段均成功。两个准备阶段先于原 120 秒验收时钟；链接／部署／执行在不重置时钟的 57.535 秒内验收，8 个实际 C ABI 返回值匹配。结束后的原件回读错误及 EVIDENCE_HOLD_AFTER_FINITE_OBSERVATION 保留；独立保存恢复已完成，3,327,172 B 完整状态从保存端逐字回读相同。Root 的 1,672 项数据核对及独审核到全部 89 份阶段原件、13 次内部捕获和 7,192 B 最终文件与手机前后完整回读相同；恢复没有重跑链接、ADB 或目标。[R4](evidence/v38/r57-android-r4-hold-root-review.json)、[R5 修复](evidence/v38/r57-android-r5-source-root-review.json)、[R5 原件与恢复 Root](evidence/v38/r57-android-r5-actual-root-review.json)、[独审](evidence/v38/r57-android-r5-actual-peer.json)

ARM64 固定对象的实际五项证明已通过并经 Root 独立复核：一项 SAT 非空性、四项 UNSAT，完整 172 B／43 指令与原 864 B ET_REL 对象绑定，owner／worker／outer 均为 0，13 份 owner 原件齐全。实际捕获 2.3021994028240442 秒。它只覆盖原 Python／Z3 模型中的固定对象；R5 的最终 PIE 中完整函数仍为相同 172 B，八处实际 C 调用和动态重定位不覆盖函数均由独立 ELF 解析核实；这项文件绑定尚不等于 PIE／ET_DYN 装载内存、C 调用方或整个进程的语义证明。[实际对象证明](evidence/v38/r57-arm64-actual-root-review.json)

整套 Core／Worker 自托管和逐设备交付仍有具体缺口。高性能以明确工作负载、设备和全部成本下的净收益验收；无条件绝对安全、对所有程序普遍超过 Rust／C++ 不作为可保证关闭的工程结论。

下文的 b602、R53 至 R56 段落是各自封存时点的源码与证据记录；其中“当前”“待”不能覆盖本节的新终态。历史失败和原预算保留。


## 1. 本版来源与证据范围

| 对象 | 精确来源 | 本版证据 |
|---|---|---|
| 真实 MCP 配对 | Hepta 4e49ae94601dfc000218a929ac12c354da412134／Runtime 85be54b00fbe151c7bae272e3cd63dda5ca372c2 | CI157 原始日志、完整归档哈希和 7 份所选原件正文；151 个不同单元测试、各独立场景、有限证明与执行逐项核对 |
| selected 证明扩展 | Hepta 70bcd773ce063419eee533abfd3532efb2356e19／tree aa028909b6d2942d17b891ec28124e663f07a54f | 自身 Source1,059、既有 Formal154、selected Source29／证据7／九次 Lean 预期结果；Native180 秒失败分别保留 |
| main 接口移植 | Hepta bd5874ccb94fd4419ce6555224d269672c9d0ac2／tree c2553f81897689f035c337c45c635e8a8440a8bf，唯一父 de567cf3f21b6f80865ee087923d3c24c76a362c | 13 路径改变，3,415 原叶和 1,142 SUPPORT authority 保持；静态复核与实际发布已完成，自身 Formal152／selected36 已通过，Source／Native 待终态 |
| 平台执行 | 各设备的固定来源与原机结果 | Mac／桌面有限 C ABI、Android R5 实际八输入及 ARM64 固定对象五项证明分别记录；Android 保存恢复与最终映像证明单列 |

完整 Git 文件清单覆盖不表示每一行都取得同等深度的审阅或证明。本轮保留已有失败、测试选择器、原预算和 source／artifact 身份；数字只有在相同证据层和来源下才可比较。运行中或排队中状态是封存观察，不是实时状态服务。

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

已有冷启动和自重编译证据是真实进展。已复核的1c2和main167原Native作业均取得cold11/11、语言1242/1242、keyword内嵌5163项检查通过，分别形成各自的B1=B2=B3，以及修改后的M1不同而M2=M3。main167的固定点图像与1c2不同，不能混用。它们验证的是各自精确源码及工作流；新的 compiler-owned 方法由自身 CI81 原件另行验收。[新增Native复核](evidence/v38/ci50-root-review.json)

**这些结果证明被测编译器及对应链路的固定点性质；它们不等于整套产品已经摆脱宿主。** 在16c0的完整清单中，仍有207个 .hepta 文件和1358个 Python 文件，其中249个属于 Python package。文件数不是能力比例，但说明不能宣布整个宿主栈已经删除。当前 2f 的完整叶清单另计 208 个 .hepta 文件、1,386 个 .py 文件，其中 252 个位于 hepta package；这些统计包含测试与工具，也不能当作重写完成百分比。正式合同仍未宣布 whole native delivery 完成。

整套闭环至少应逐项覆盖：

1. 词法、解析、类型、效果、资源与 Core 检查。
2. lowering、寄存器/栈布局、ABI、机器编码、对象、链接。
3. JSON/包入口、文件与错误处理、诊断和工具协议。
4. 冷启动、重编译、差异输入、固定点和非固定点检查。
5. 安装、模块查找、动态依赖、独立运行与故障恢复。
6. Agent 服务、请求生命周期、事务和发布控制。

源码能描述自己只是第一层；必须由已绑定的原生链路处理完整原始编译器输入，保留输出并确认实际来源。最后退役宿主也必须按职责完成，不能先删除仍在承担能力的旧实现。

当前新增的 compiler-owned 配置允许三块各1MiB payload，合计3MiB；这不是进程 RSS 上限，也没有改写旧 v2 的2MiB合同。原完整输入466227B配两个最大可写区需要2563379B。原同源 B3 曾为673413B，旧布局留给输出582349B，差91064B，因而新增配置有具体容量依据。但旧 B3 不能替代新方法自己的 fresh cold 结果。CI81 的后继现已实际通过两个固定输入；原完整历史输入、活跃 bootstrap 输入和两份 oracle 身份保持分离。大 cold／compile／build 报告在本轮小记录选取中只提供 pin，完整归档、机器图像和原共享缓冲区没有被 Root／peer 全量独立读回，因此报告只授予已取得原件支持的有限执行结论。

固定历史f0为125函数、1470块、8136条Core操作。29ce活跃源增加到1475块、8192操作，触发完整bootstrap编译器生成体的strict assertLess(8192)验收条件及历史样本身份不匹配。main167将一个u64模运算表达式从(t-320)+1简化成t-319，减到8190操作，并将历史样本放入明确fixture。独立peer已核查原35个hunk、未变的操作及错误路径和历史函数span；Root另外复核了正式Source/Formal/Native原始日志。其capacity条件没有放宽。[main167独立审阅](evidence/v38/main167-peer-review.json)

这里需区分两个不同边界：上述strict <8192是测试对完整bootstrap生成体的要求；Selfhost-Core v5实际指令准入允许8192条，第8193条才拒绝。一般Core verifier没有独立的8192操作上限，而采用8MiB、262144节点、深度64、1024函数及每函数4096块等边界。这些实现/profile限制不能写成整个语言的语法表达上限。具体静态对应见[新兼容审阅](evidence/v38/main-r2-compatibility-review.json)。

自举固定点也不能排除被共同继承的种子缺陷。若要削减种子信任，应明确种子、构建环境以及多样化编译比较的假设，而不是把固定点当成任意工具链的可信证明。参见 [Diverse Double-Compiling](https://dwheeler.com/trusting-trust/)。

## 5. Agent 是否需要 MCP，以及本轮真正接通了什么

MCP 或等价工具接口是适合的接入方式。新语言没有预训练知识并不构成不可用：Agent 可以先读取版本化语法、目标 profile、例子、诊断和工具 schema，再提出候选并根据检查结果修订。[MCP 工具规范](https://modelcontextprotocol.io/specification/2026-07-28/server/tools)

现有公开接口已经包含11个 HIA 工具，覆盖 describe、artifact、read、context、inspect、candidate、verify、emit、evaluate、adopt、rollback。Runtime81的原作业并非只检查目录：Typed/Resource两组各40项检查成功，分别记录67/71次实际调用，每组11次 transport session。此时 workspace 仍为 compile-only，target_executed=false，独立机器语义证明和资源指针所有权字段不能推成 true。[原 MCP 复核](evidence/v37/runtime-81-mcp-root-review.json)

以下是 06a／1c2／7db／d835 的历史 compiler-owned 接线阶段，必须按当时来源区分。当前 4e49／85be 固定配对的 compile-only MCP 链已在 CI157 验收；任意程序、目标执行和安装服务仍分别开放：

| 阶段 | 实际结果 | 未覆盖 |
|---|---|---|
| 06a discovery | 新合同与说明可被 Agent 读取；原11工具 schema 保留 | 不等于可编译新 profile |
| 1c2 producer | 重建完整固定 workspace；逐字确认调用方候选；绑定四原 owner 的 manifest/source/image；保全12个输出与独立3MiB policy | Source使用受控边界回调；没有新 Native、安装或 MCP 资格 |
| service/worker/Runtime 接线 | Hepta 7db保留桥接与请求内复用；Runtime d835保留source-export选择、四owner身份与compile-only约束 | 同源Source47通过；早期新full-f0的2秒adapter超时保留。后继CI81在原界内通过两固定输入；该历史时点的新profile全链MCP仍开放；后继 CI157 已闭合固定配对的 compile-only 调用链，任意Agent程序与全部安装路径另验 |

1c2正式Source935的实际ID集中没有新增Discovery6与Producer7，其新增producer7项通过来自独立本地方法。后继bba正式Source曾在journal生成门提前失败；b5修复后正式Source955成功，包含显式新增组及完整源码检查。最新7db另有同一最终源的47项本地通过，覆盖Bridge7、Companion13、Affected15、Compatibility12，不能把不同源码的旧结果拼接为这一轮通过。1c2早期两轮生成、1188项authority及31份原件仍单独保留。[producer原件](evidence/v37/compiler-owned-producer-final-index.json)、[b5 Source955原日志复核](evidence/v38/ci57-b5-source-root-review.json)、[Source47实际最终索引](evidence/v38/source47-final-index.json)

旧 build.json 保留原 authority 和 UNEXECUTED 状态，新 policy 独立保存。read_retained_build 的 admission 是读取观察值，不是调用方的执行授权；原 builder 的 graph=1也不是整个 producer 路径的总 graph 次数。新入口继续拒绝 ambient owner scope、任意 manifest、目标执行及把安装环境自动别名到源导出环境。


新接线首次实际验证：16项监督控制通过，8条官方生成与检查全部返回零；Bridge7为6通过、1失败，后续13和15项未启动。失败是原完整路由测试重放时收到E_HIA_BUDGET/context60000ms到期，不能将其写成35项通过。两轮生成及最终源码图相等这一独立观察，也没有改写原结果中的HOLD字段。后继仅移动同一方法中的重放与输入读取顺序，保留同一context、60秒、12份原件检查及全部断言；生产代码和预算不变。该后继也已实际完成：16项监督及8条生成命令通过，Bridge7仍为6通过、1失败，这次在提前后的重放第256行触发同一context检查；89.398秒是七项测试合计，不能当成单个调用耗时。后续13和15项再次未启动。两次HOLD分别保留，未启动第三次无修改重试，后继转向同请求重复处理的有界诊断。[原失败索引](evidence/v38/source35-first-failure-index.json)、[顺序后继失败索引](evidence/v38/source35-r6-failure-index.json)

此固定f0入口承担编译器自举任务，接受的是完整固定的原编译器workspace。它不能直接充当接受任意Agent优化程序的通用编译器接口。通用程序入口应继续使用有明确语义边界的Core/Typed/Resource profile；扩展新的优化与输入能力时，需要另外的等价性、机器码与执行验收。

Runtime新选择包含十项管理员字段，必须全部提供或全部省略；它们不进入Agent公开调用schema。显式源目录、固定launcher和四manifest身份参与请求绑定，原安装profile不会被自动别名为源导出profile。所有现有默认配置保持原行为。最终catalog与配对Hepta提交必须由正式生成取得，再执行Rust格式、类型和实际MCP检查。

## 6. 完全由 Agent 做优化，是否还需要编译器优化

可以让 Agent 主导程序优化，并让确定后端承担透明、可预测的映射。Agent可根据应用上下文改变算法、布局、批处理、分支结构、专门化条件和指令计划；这些选择往往超出传统单次局部优化的上下文范围。

但“无需传统优化器”不等于无需正确性处理或后端决策。即使 Agent 明确给出寄存器和调度，后端仍要检查它们与语义、ABI和机器限制相容。若让后端自动安排这些内容，就必须将相应确定规则写清楚。也应保留一个可理解的默认生成路径，否则简单代码都依赖昂贵搜索。

当前默认 reference 路径仍包含 SSA 栈槽与 edge／call staging。显式 register plan 是受检计划，并非自动盈利搜索；它可能减少搬运，也可能增加保存成本。优化应分别测量这些变化。[实现与成本](../HIA_OPTIMIZATION_AND_PERFORMANCE_A6095_ZH.md)

用户同时提出Agent主导优化与最终机器码性能目标，合理的职责是：**Agent与确定后端共同构成优化系统；汇编器执行已选择的计划，最终性能由等价性和测量决定。** 不需要为了名称把全程序分析、布局和代码生成的职责藏起来。

下面是建议的最终闭环，图中接口关系不是对当前实现覆盖率的声明：

```mermaid
flowchart TD
    U["任务、输入分布与设备"] --> A["Agent 与 NDU 候选规划"]
    A --> C["HIA Core 与显式机器计划"]
    C --> V["语义、类型与资源检查"]
    V --> B["确定后端与最终机器字节"]
    B --> P["机器语义核验与实测"]
    P -->|"通过验收"| R["Runtime 发布、版本与回滚"]
    P -->|"反例或成本反馈"| A
    R -->|"运行观察"| A
```

代码生成耗时、生成代码的运行速度、Agent 搜索成本是三个不同指标。本轮前置处理曾取得不同方法下的2.060s、4.297s、7.780s等子集观察；它们包含范围和环境不同，不能直接排列成产品性能曲线。早期原两秒完整 adapter 失败仍按原提交保留；CI81 新源码的单次固定完整输入已在 1.961436555 秒内通过，但余量仅 38.563445 毫秒，尚不构成稳定性能或因果提速结论。没有移出三次 Core 准入、完整 wire／源码检查，也没有放宽原时限。[前置处理最终复核](evidence/v37/compiler-span-discovery-root-review.json)

## 7. NDU 如何优化 Agent 的宏观行为

这一方向可行，但目前更适合表述为待验证的控制框架。令状态包含程序版本、任务与设备上下文、预算、已取得证据、失败历史和性能分布；动作是选择候选、请求证明、运行测试、测量、停止或提交。收益包含正确性约束下的速度、内存、能耗和质量改善，成本包含 Agent 推理、证明、编译和测试资源。

一个设计形式是预算化 Bellman 递推：V(s,b)=max_a E[r(s,a)+γV(s',b-c(a))]，只在满足安全与资源约束的动作集合中取最大值。这里的公式是本报告提出的工程表达，并不是仓库已经证明的连续 NDU 定理或全局最优保证。

可用于宏观控制的具体问题包括：本轮应该优化哪个瓶颈；何时停止搜索；何时做昂贵证明；哪个设备值得重新专门化；何时已有收益不足以抵消维护或推理成本。正确性和来源验收应作为硬约束，不能成为可以用性能分数补偿的软奖励。

现有证据包括有限的64对场景、128项选择器检查、64次原生有限比较，以及独立的18项离线完成控制；它们不是可任意相加的一组新训练样本。尚未证明 fresh model provider 在线学习的净收益，也未证明真实复杂工作负载中的全局最优。

下一轮应预注册预算和保留测试集，把固定策略、同预算随机或贪心搜索、无 NDU 的 Agent，以及 NDU 策略进行配对比较。主要指标应该包含端到端质量和全部成本，避免只统计成功候选或只报告最优一个种子。

## 8. Verifier 能否保证绝对安全，是否可以超过 Rust

**可以为明确定义的程序集合和性质给出很强的保证；不能据此承诺整个系统的绝对安全。**

既有形式化工作为 7 个 Lean 抽象模型、114 项定理以及 152 项正式测试；随后 CI83 又核过一个固定四操作 SSA 程序的 14 项新定理，详见 11.9。旧套件未在 CI83 重跑，定理数量与测试数量也不能相加。原日志把状态明确写为 kernel_checked_abstract_models。[16c0 Formal](evidence/v37/hepta-16c0-formal-root-review.json)、[后续原 Formal 结果](evidence/v37/ci42-root-review.json)

Safe Core路径还具有独立 Core 与最终 x86/ELF 字节检查，使用非空性SAT和若干UNSAT证明义务，并拒绝unknown。它当前限定在单函数、16块、64操作、一个借用、六个ABI字、无环及有限文本范围。这个范围不能自动延伸到125函数和八千余操作的完整编译器。

需要最终建立的性质可写成：在明确前提P和输入域D内，检查器接受源程序、机器字节与证明之后，机器执行的可观察行为符合HIA语义，并满足声明的安全性质。输入域、异常、整数溢出、内存模型和外部调用必须进入这个命题。证明内核检查了某个抽象定理，并不能自动证明实际解析器、编码器和装载器满足该命题。

当前缺口是实现到数学模型以及模型到实际机器的连接，包括：规范化 SSA 导出与 Lean 模型是否一致；解码器和执行语义是否对应真实 ISA；对象、重定位和装载器是否保持证明前提；FFI、OS、并发及硬件属于什么可信假设。[形式化精化边界](evidence/v37/formal-refinement-frontier.json)

形式化验证可以在构建或发布前完成，已证明的性质不必每次执行都重复检查。因此，某个精确子集可以同时具有很强的静态保证和接近手写机器码的运行成本。但这需要证明实际输入前提成立，并把所有被消除的动态检查纳入证明；外部输入、FFI、并发和系统调用仍需相应合同或运行时保护。当前adapter中的身份、来源和所有权验收属于完整调用成本，也不能从计时中删掉再宣称零开销。

Rust 的保证也有明确边界，尤其是 unsafe、FFI 和未定义行为约束。[Rust Reference](https://doc.rust-lang.org/reference/behavior-considered-undefined.html) 对特定函数的功能、边界或资源性质，HIA 的额外证明可以强于只依赖 Rust 类型检查所得的保证。但公平比较还要包含 Rust 加 [Verus](https://verus-lang.github.io/verus/guide/) 等验证工具；不能只根据语言名称排序安全性。

减少对大型编译器的依赖，可以缩小一部分信任边界；自有编码器、verifier、证明内核、loader和运行环境则形成新的边界。与 [CompCert](https://compcert.org/) 类似，强结论必须有明确的语义保持定理和适用条件。Agent生成代码也不能成为可信假设的替代品。

R57 已完成上述方向中的限定 u32 Core／SSA 输入绑定和模型桥接，以及有限 u8 机器模型与执行接合，详见 11.23。下一步应继续证明实际 exporter／checker 与模型的一致性，再扩展分支、循环、调用、多借用和链接／装载，逐项说明新增性质和假设。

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
| Android ARM64 | 历史同样的11程序、22输入、868用例，22组 object→loaded-text；Android16/API36范围 | 历史 RX 未取得资格，不转授当前分支、App 或 R5 C ABI；R5 八输入为另一次固定对象实机结果 |
| Windows | 本版没有闭合完整对应验收 | 仅靠x86-64编码就支持Windows ABI与系统服务 |
| 手机GPU/Hexagon NPU | 与ARM64 CPU后端不同的目标 | CPU代码可以自动作为GPU/NPU程序执行 |

Android官方 [ABI说明](https://developer.android.com/ndk/guides/abis) 也表明CPU指令与ABI不是可省略的一层。对ROG、AI MAX、Pocket4、台式机、Mac和手机，最终需逐台固定系统、ISA、ABI、工具与设备身份，运行相同语义测试和相应平台的对象/装载/调用检查。手机App操作还依赖系统权限与服务集成，不能只靠语言后端解决。

既有局域网HIA profile观察仍有DENY_ALL、execution=false、MCP未注册及宏观学习未启用的范围。这不是说通用远程操作工具不可用，而是不能把通用工具访问设备当作HIA产品部署已经通过。

## 11. 本轮关闭了什么，哪些失败仍有效

| 工作 | 已完成 | 仍保留的边界 |
|---|---|---|
| 编译器前置处理 | 减少重复处理；单次 span 索引；保留独立 Core 检查及原始正文 | f08 小输入报告通过，完整历史输入的原两秒 owner 仍超时；新结果不构成目标代码性能比较 |
| Agent discovery与producer | 06a、1c2已发布；本地Source11和Source7分别有原件；最终源码authority闭合 | 不是全链MCP、安装或完整自举资格 |
| 主线关键词生成与后继修复 | main167原Source842/Formal152/Native1622成功；7db合流最终源Source47及两轮正式生成成功 | 7db正式Source955/Formal152通过，Native cold180失败单列；旧2b0及bba失败保留 |
| Runtime格式与诊断 | b503原Rust门成功；nextest2779+2734=5513次执行，2781个唯一名称，2732重叠 | 不能等同5513唯一测试；其MCP cold失败仍保留 |
| Runtime81 MCP | 原作业整体SUCCESS；Typed/Resource各40项；cold174.727s在原180s内 | workspace目标执行、独立机器证明、生产激活仍未成立 |
| Runtime b503 MCP失败定位 | 原cold为180.2646s超时；同源码清单和六个图像哈希已比较；36/38阶段完整 | 不能猜最后两个阶段的准确开始时间；不能靠拉长内限关闭 |
| 私有Python复制与观察 | 5526原作业保全9881条目、81件ELF；来源前后相同 | 被复制Python3.14.10从未执行；21依赖及包闭包尚未批准 |
| RUNPATH源码、ZIP处理与默认禁用接线 | Source14、独立本地stager14＋wiring6、独立ZIP Source16均通过；50bef与45993已发布；实际81原件中80件完成RUNPATH候选，1件ET_REL原样保留 | 原远端Source20终态仍UNKNOWN；字节处理退出2，依赖、stdlib/venv及被复制Python运行资格尚未成立 |

2b0正式Source共报告828个测试方法，821通过、2失败、5方法错误，另有2个class setup错误；最后一组报645项、2失败7错误。其失败是“8192严格小于8192”的断言，以及历史编译器完整源码身份拒绝。[原失败与完整分类](evidence/v37/ci42-root-review.json)

主线167的历史fixture与活跃源码职责现已真实合入7db。历史fixture的owned adapter路径、完整SHA与字节重建、前后读回及active别名拒绝均保留；请求内复用R2的生命周期修复也在同一最终树。相对b5为32路径、102个hunk，4新增、28修改、无删除；最终3394文件、92299655B。两个原--check、两轮10条正式生成、四个Source组共16命令全部exit0；47项唯一方法全部通过，方法总耗时199.948756秒。生成前后实际只coverage和SUPPORT变化，catalog、schema report与journal不变；1195项源码authority逐一吻合。Root检查所有59个唯一产品before/after正文及严格正逆补丁，另由独立peer全文核验78条原字节记录对应47个唯一正文。外层exit0来自实际工具结果的结构化快照，不冒称传输wire原字节。[最终索引](evidence/v38/source47-final-index.json)、[Root复核](evidence/v38/source47-root-review.json)、[独立实际复核](evidence/v38/source47-peer-review.json)、[发布回执](evidence/v38/source47-publication.json)

监督方法也存在版本边界：主线关键词修复使用的旧方法在实际九条正常路径完成，但后续静态审阅发现它在ECHILD异常路径信号前缺少原wait relation确认。这个缺口保留为附加发现，不重跑或篡改旧Source22；新的b286监督方法另行增加该确认，并有14项模拟控制。原进程组清理证据不证明没有逃逸后代，也不证明完整系统级进程隔离。

Runtime的0bc基线中，source-map开发已有八个组件，包括regular admission v4尾逗号修正和indexed report encoder。Root核对完整Git树及相关说明，不能继续把这两项写成完全未实现。作者现有累计计数为3029次Native、2608次VM和1844次Rust请求；这些新包未在本线程全部重新逐原件验收，也不能冒充Root新执行数。它们绑定Hepta09固定开发B3，公开路由、生产激活、整套替换与旧栈退役仍为false。相对31aa的108个叶路径变化与本次六路径selector不重叠；完整并集与两个真实rustfmt输出形成a8c。其独立分支保留9279文件，全部16个已有任务差异均在，正式CI保持原门槛。[最新Runtime并集复核](evidence/v38/runtime-main0bc-union-review.json)、[选择器发布回执](evidence/v38/runtime-selector-publication.json)

新增环境接线的Root复核完整读回17份公开记录：7份原字节、10份明确隐私投影；两个测试组的原stderr、精确20个ID、结果pin、输入与解释器前后身份均闭合。该验证使用实际Python3.12.16，和远端未能恢复的尝试独立记录。产品workflow、候选hook及激活pin继续默认false/null，观察与转换不能签发可用解释器资格。[Source20本地复核](evidence/v38/stager-source20-local-root-review.json)、[五路径发布](evidence/v38/stager-wiring-publication.json)

### 11.1 实测重复计算与最小修复

一次有界剖析运行实际完成：四项记录器控制通过，原完整路由方法仍因E_HIA_BUDGET失败，单项测试65.408秒，Native调用为零。源码和工具前后相同，诊断错误为零。已保全18个原记录的身份，公开正文中13份为原字节、5份为明确隐私投影。下表时间包含记录器开销，不能当作原生程序运行速度或与其他机器的横向基准。[完整诊断原件](evidence/v38/compiler-route-profile-originals.json)

| 同一测试中的调用 | 实测秒数 | 完整Core验证次数 | source合同验证次数 | workspace构造次数 |
|---|---:|---:|---:|---:|
| context | 0.452 | 0 | 4 | 0 |
| candidate | 8.645 | 5 | 24 | 2 |
| verify | 11.302 | 5 | 27 | 2 |
| emit | 36.742 | 17 | 88 | 5 |
| candidate重放，遭期限拒绝 | 3.379 | 2 | 11 | 1 |

整个剖析包含准备阶段，共32次Core验证、167次source合同验证、11次workspace构造。Core验证的独占累计时间为22.238秒；workspace构造24.463秒是包含嵌套工作的累计值，不能与Core数字直接相加。原失败得到保留，未启动相同输入的盲目重试。

据此实现四路径、11个hunk的请求内纯值复用：每次service.call只保存一个完整workspace/provenance字节组和一个已实际验证过的完整Core字节组；每次候选比较前后仍读取完整源码，owner、安装、文件和当前绑定的检查全部保持。独立审阅发现R1的旧copy_context可在退出后保留缓存，R2用单独生命周期标记在finally中先失效再reset；正常退出、异常退出、嵌套请求、后续请求和独立返回字典均有控制。完整3390文件作者树、四份before/after及严格正逆补丁已由Root与peer核对。该R2随后实际运行，原Bridge7全部通过，包含完整路由及同一context中的三次重放；七项测试合计94.372秒，不是单个context或机器程序用时。16项监督控制与两轮8条官方生成命令均通过，round1、round2、最终完整图相等。后续companion13因调度器把完全限定方法ID交给默认__main__ loader而产生13个_FailedTest错误，13个目标正文均未进入，affected15未启动，因此原整体状态仍为HOLD。这个方法缺陷以前被Bridge的提前失败挡住。针对loader的修正已通过独立静态审阅，使用已登记的tools/run_hia_unittest_gate.py且不传-v。原拟补齐13＋15的方案后来保持禁用、零执行：其中包含journal再生成测试，而bba随后正式CI已经证明该生成结果失配。这一依赖随后已由b5正式生成修复与7db同源Source47完成；旧Bridge7仅保留为旧源结果，没有跨源码拼接成新源成功。[实际部分结果](evidence/v38/compiler-request-reuse-actual-index.json)、[产品发布](evidence/v38/compiler-source-agent-publication.json)。原result.source_before_after_equal=false保留；Root对已保全的完整图另作相等判断，不覆盖原字段。[纯值复用独立审阅](evidence/v38/compiler-request-pure-reuse-peer.json)、[本次执行范围](evidence/v38/compiler-request-pure-reuse-root-review.json)

Runtime a8c的原标准CI现已完整取得失败结果：guard、Format、两种cargo check及两种Clippy成功；nextest共2790次执行、2790个唯一方法，2785通过、5失败，末尾明确46个skip。五个失败均指向陈旧的嵌入catalog/contract投影；后续门没有被记为成功。d835使用实际官方生成修复三份metadata，Source11通过，两轮生成与检查一致；仅REA五字段来源身份改变，229份既有snapshot/qualification不变，toolsqualified仍为0。d835自己的正式Rust CI现已终态成功，原a8c失败继续按原提交保留。[d835原日志复核](evidence/v38/ci65-d835-rust-root-review.json)[a8c原失败复核](evidence/v38/ci54-runtime-a8c-root-review.json)、[配对metadata原件索引](evidence/v38/runtime-paired-metadata-index.json)

bba新提交自己的Formal作业已完成SUCCESS：原日志明确checkout bba，四组为7、112、21、12项，共152次执行和152个唯一方法，全部通过；114项定理仍标为kernel_checked_abstract_models。同一bba的Source与普通Native已取得原始失败日志：Source前10组共121个方法全部通过，之后官方生成只改动agent_journal.hepta的四个目录指纹常数；Native七组共192个唯一方法，其中190个没有失败子项，另两个方法共五个子项均报E_HIA_JOURNAL_NATIVE。后续Native门未执行。冷启动11项、B1=B2=B3以及M1≠M2=M3本身通过，语言覆盖1242项检查通过；这些局部成功没有覆盖整个作业的失败。[新Formal原件复核](evidence/v38/ci51-bba-formal-root-review.json)、[同提交Source/Native失败复核](evidence/v38/ci52-53-bba-root-review.json)

Root后续已核Runtime主线3266，相对6d35有58条路径差异（57新增、1修改README），9424文件，真Git树完整重算；新增路径与16项既有任务修改及385项metadata输入无重叠。仓库报告stage2组合为83函数、1138块、7009操作，150次Native、141次完整Native/VM比较、142份ledger观察，其中1次预算停止；另有43次VM分配失败及2个基线。indexed decoder同预算重放398/398现已完成，不能继续标为未实现。严格补充累计2608候选，2607完成、1预算停止；补充自身0新Native/Rust。这些仍是组件报告的范围，Root未把全部组件归档重新执行或逐包重新授予资格。固定Hepta09开发编译器绑定、公开路由/生产激活/旧栈退役false继续保留。[3266范围复核](evidence/v38/runtime-main3266-scope-review.json)

### 11.2 固定原环境数据处理已执行到哪一步

新的ZIP wrapper采用原有字节处理组件；独立Source16实际全部通过，Root重新核对13个公开记录、精确16个方法ID、原stderr、marker/result以及输入与解释器前后身份。产品默认启用值仍为false，普通发布没有自动许可候选解释器执行。[Source16原件](evidence/v38/wrapper-source16-originals.json)、[Source16复核](evidence/v38/wrapper-source16-root-review.json)

经单独固定输入审阅后，实际原ZIP只处理了一次：完整72197479B原ZIP前后SHA相等；92条目录及局部范围检查完成；81个选定原件共60688904B取得完整CRC/SHA/Git校验，产生80个RUNPATH候选与1个未改ET_REL。原件及候选共162个ELF、121377808B，完整保全并再次校验后保存。另11项payload未解压，不能宣称原ZIP全部payload CRC已核。wrapper耗时3.837秒，退出2表示REQUIRE_DEPENDENCY_AND_RUNTIME_REVIEW；21个直接依赖名称中，libpython3.14.so.1.0已有完整同源原件及候选字节，另20个仍缺同一环境文件身份；PT_INTERP、传递依赖、完整stdlib及jsonschema/rpds私有环境闭包仍待解析。这里是证据缺口，不表示宿主未安装相应库。未执行被复制Python或任何候选ELF。[实际字节验收](evidence/v38/wrapper-byte-actual-originals.json)

Root完整重算23份公开记录的pin，核对11份原字节与12份明确投影、内外结果链、输入前后、目录CRC与81份manifest到162份body索引的连接；二进制正文完整读取由实际方法和独立保全完成，Root没有重复解压或再次下载原Actions档案。一次事后metadata采集因将atime纳入稳定身份比较而失败，该错误及只修采集比较的后继保持可查，没有重跑已完成数据任务。[Root字节验收复核](evidence/v38/wrapper-byte-root-review.json)

普通Hepta Source/Native与新增Runtime full-f0工作流使用正常GitHub Actions环境，不依赖这批私有搬迁Python。d835专项真实执行了新的固定方法：公开compiler/linker输出已形成；第一次小输入的原owned adapter触发2秒超时并被回收，cleanup记录complete与ECHILD均为true。父记录native_entry_count=0、target_outcome=PENDING及空流不能证明目标绝未进入；只能说明没有获得完成资格，完整输入没有成功记录。失败不是由现有证据认定的cold180或外层480/120秒超时。保持原预算并定位启动/验证耗时，后继active/historical oracle分离另作方法修改，不能声称它已解决此超时。[普通GHA发布](evidence/v38/runtime-fullf0-publication.json)、[实际失败复核](evidence/v38/ci56-runtime-fullf0-root-review.json)

### 11.3 新普通Actions方法与原始记录保全

新fixed full-f0方法的Source9控制及四份Python AST检查已实际通过；发布前Root核7文件、严格正逆差异、5处激活和实际9431叶Git树。它的目标是同一作业fresh cold、四个原生owner、公开builder、小输入和完整125函数输入，经完整R/W/W观察后取得执行资格；Source9本身不授予此资格。现有失败归档66599632B，2187个条目，总展开大小298303703B，完整ZIP的SHA与GitHub artifact摘要一致。一次本地ENOSPC和过期签名URL403是取证传输事件，不是产品重跑；原artifact endpoint只请求一次。失败ZIP已保存并逐字回读。[Source9复核](evidence/v38/runtime-fullf0-source9-root-review.json)、[激活复核](evidence/v38/runtime-fullf0-activation-root-review.json)、[失败原ZIP保全](evidence/v38/runtime-fullf0-private-retention-review.json)

环境重置曾丢失journal59个私有原件的原临时inode。后续用已保全的确切原字节及原观察metadata恢复完整档案，恢复后原始JSON的Git身份与丢失前记录相同；14份公开投影仍明确是投影。Source61和journal59两档案已独立持久保存，Root完整读回压缩包并校验120条内部记录身份。恢复的是已捕获字节，不是原inode，也没有重新运行生成或测试。Source9另有17份私有原件已保存，并完成整ZIP及17项原正文回读；原12份公开原件与5份隐私投影身份不变。[保全索引](evidence/v38/private-original-retention-index.json)、[Root完整字节复核](evidence/v38/private-original-retention-root-review.json)、[Source9私有原件保全回执](evidence/v38/source9-private-retention-review.json)

### 11.4 独立命名空间修复与新的原始观测

compiler adapter 要求 `owned-compiler-resource-*`，此前复用的 CFG 构造器只接受 `owned-cfg-*`；两个接受集合不相交。c660 为 compiler 定义独立构造器，初始化正文只改名称正则与对应拒绝文字，并直接继承原 check、bytes、flush、close 及上下文管理方法。旧 CFG 文件完整字节保持不变。权限0700/0600、独占创建、禁止跟随链接、UID和single-link、完整初值、数据映射身份与异常清理均保留。[源码束](evidence/v38/compiler-namespace-source-bundle.json)、[严格补丁](evidence/v38/compiler-namespace.patch)、[独立peer](evidence/v38/compiler-namespace-peer-review.json)

本次只执行受影响的一个既有Source方法；它真实创建共享数据映射，检查读写、canary、关闭、互斥前缀、路径逃逸、已有文件、symlink、hardlink后的身份和目录权限。Source1耗时0.026秒，七条实际命令全部退出0，完整方法11.806855767秒，外层退出0。两轮正式生成、测试后和最终3394文件图相同，1195项源码authority逐项对应。SUPPORT只更新两个源文件SHA，coverage不变。Root完整核过42原记录、26唯一正文，并将全部原记录路径纳入本版；这不是目标机器码执行或原2秒资格。[Root复核](evidence/v38/compiler-namespace-root-review.json)、[最终源图](evidence/v38/compiler-namespace-source-map.json)

旧b5的完整Native作业已经取得终态SUCCESS。原日志显示66组、1630次执行、1507个唯一方法全部成功；cold11/11、language1242/1242和keyword5163也分别记录。三条unittest说明文字换行已在计数时保留，重复调用没有当作新方法。这些成功不能转授7db或c660，更没有替代仍失败的compiler-owned完整f0方法。[CI61原日志复核](evidence/v38/ci61-b5-native-root-review.json)

两份已保全cold归档的只读对比，区分了b5的38份完整phase报告与7db的36份完整phase报告；后者最后两个explicit-traps阶段已有局部输入与结果，最终资格仍缺失。CLI增加了每标签50项检查及39个owned-exec owner案例；多个未变reference的阶段也变慢。旧新两次观测的源码、CPU或负载条件不完全相同，不能据此指定唯一超时原因。Root完整核过448份公共正文身份，其中233份是原字节，215份是明确投影；没有声称独立读回全部二进制及所有嵌套归档成员。[对比材料](evidence/v38/cold-comparison-capsule.json)、[Root范围说明](evidence/v38/cold-comparison-root-review.json)

旧7db的active/historical后继保留自己的Source12结果与14份私人原件。重绑f633的默认禁用后继随后实际Source12通过：12个唯一方法、0失败／错误／跳过，unittest 0.093秒；Root完整核27个原文件、observer与工具／七件源码前后身份。[f633实际索引](evidence/v38/source12-f633-actual-index.json)、[完整Root复核](evidence/v38/source12-f633-complete-root-review.json) 旧版本原件继续独立保留。[旧Source12复核](evidence/v38/source12-root-review.json)、[旧原件保全](evidence/v38/source12-private-retention-review.json)

五开关启用稿的75个函数体及全部pin链保持；一次本地Source12已派发，环境离线后终态UNKNOWN，不记作测试失败、超时或通过。Root另发布f08b，让正式GHA先验证本稿Source12、成功后再进入compile／owned。原 CI68 日志先只给出后一步 exit1；后续 CI75 从已经保存的捕获归档恢复了 Source12 原 stderr 的 12 个唯一方法／0.166 秒全通过、完整编译／链接结果及 owned-failure 正文，才将失败定位到 full-selfhost 的原两秒 owner。没有重跑资格、转签本地未知结果或扩大原2／20／180+3界。[发布](evidence/v38/historical-f633-publication.json)、[本地未知观察](evidence/v38/historical-f633-local-unknown-index.json)、[CI68 原记录](evidence/v38/ci68-f633-historical-root-review.json)、[CI75 恢复复核](evidence/v38/ci75-original-recovery-root-review.json)

为恢复 CI68 必需原件，Root 先发布只读归档提交 [55240abe](https://github.com/TrillionniumFoundation/hepta-runtime/commit/55240abeccb3788312264fb09a9963fb94dc0298)。CI71 作业 metadata 为 FAIL，两个原日志工具请求均 Transport closed、没有正文；旧远端运输 UNKNOWN 与本地 Source12 UNKNOWN 继续保留。之后 CI75 的小读者只读取 CI71 已保存的 capture artifact，没有再次请求原 CI68 artifact 或重跑资格。其原日志恢复出旧 CI71 实际退出 2、`ARCHIVE_VERIFIED_TEXT_SELECTION_LIMITED`，而非未能核验整 ZIP；原 endpoint 断连的原因仍未判定。[CI75 读者原日志](evidence/v38/ci75-capture-reader-original.log)、[有限原件胶囊](evidence/v38/ci75-limited-original-capsule.json)

CI75 自身也以退出 2 保留选择范围：73 个预期名字中输出 55 个、5 个不存在、13 个存在但未输出，38 个完整唯一正文共 523,167 B。外层 121 成员 CRC 和内层原 ZIP 的 SHA 已核；没有核完全部 2,221 个内层正文 CRC，也没有用截断代替完整原件。已完整读回的 compile-result 与内嵌 build-child 对应 f633、1,196 项源码 authority 和四个公开构建入口；fresh B3 分别产生小输入与历史 466,227 B 输入的 oracle。小输入的嵌套记录报告 `FINITE_INPUT_COMPILATION_PASS`，原 owner 返回 0／未超时；full-selfhost 嵌套 owner 为 `QUALIFICATION_TIMEOUT`、返回 -9，cleanup 和 ECHILD 为 true，最终输出未闭合。父记录中的 completed entry count 为 1 不能证明第二个目标未进入。独立 small/full owner、request、small parent/stdout 等 13 份正文未再次输出，所以这里不是完整 owner 原件链验收，也不是完整自编译成功。[Root 范围](evidence/v38/ci75-original-recovery-root-review.json)、[独立 peer](evidence/v38/ci75-f08-f633-independent-peer.json)

### 11.5 同次 wire 复用、真实成本与当前 CI

f633 保留原 `compiler_resource_workspace()` 两值接口，增加返回已经产生的不可变 wire 的内部通路。adapter 仍重新构造完整历史 workspace、核对 125 个函数及全部源片段，并与保留的完整 wire 比较；仅移除了构造后对同一 workspace 的第二次编码。严格 ASCII 快路只在原下界检查之后，对精确 `str`、ASCII、可打印、无双引号和反斜线的字符串按 `len + 2` 计数；其他路径和所有原拒绝规则保留。没有共享可变缓存，也没有复用其他请求的验证结论。[严格补丁](evidence/v38/wire-ascii.patch)、[完整源码束](evidence/v38/wire-ascii-final-bundle.json)

实际 Source12 为 12/12、0 失败／错误／跳过，10.011 秒；完整 13 阶段包括两个原生成检查、两轮各五条正式生成／检查及 Source12，全部退出 0，外层 33.348733 秒。四份最终源图一致，工具前后身份一致；SUPPORT 仅更新已登记的五个源文件 SHA，catalog、schema、journal、coverage 没有变化。Root 全文核过 59 份原记录、32 个唯一正文，并独立读完整 64 文件加一目录的原捕获包。Source 的进程组和 leader 清理不被扩大描述为 ECHILD 或任意逃逸后代保证。[原件清单](evidence/v38/wire-ascii-original-records.json)、[最终图](evidence/v38/wire-ascii-final-source-map.json)、[保全范围](evidence/v38/wire-ascii-private-retention.json)

一次有序 before／after 成本观察使用相同的 1,161,321 B 原始 workspace；两次输出与该输入逐字相等。实际 Python 3.12.16，首次 `bounded_json_wire` wall 为 349.924866／340.134509 ms，CPU 为 349.381491／339.747723 ms；完整 child wall 为 1.156632007／1.182663235 秒。两 child rc 0、stderr 空、完整清理及 ECHILD 为 true。Root 独立核过 37 份原文件的全部 9,189,392 字节、所有 marker→terminal→result→outer 关系、源码与解释器前后身份，以及 29 个唯一公开正文。公开材料明确区分 24 份原字节和 13 份投影。源码身份校验预先读取全部源码，因此这是首次编码调用的观察，不能称为冷文件缓存实验；也没有测 immutable-wire API 复用。编码少约 9.8 ms、完整 child 多约 26.0 ms，不能据此宣称净提速或原生资格通过。[小索引](evidence/v38/bounded-json-cost-r2-index.json)、[完整记录束](evidence/v38/bounded-json-cost-r2-capsule.json)、[Root 原字节复核](evidence/v38/bounded-json-cost-r2-root-review.json)

成本方法的 R1 曾在任何 child 启动前因源码清单排序假设失败：0 child、0 编码，无性能结果。R2 只删除不适用于原目录分量排序的全路径排序要求，保留 3,394 路径唯一性、完整集合、模式、大小和哈希核对，原清单字节不重排。另一个更早 7db cProfile 诊断实际 outer137：A imports 完成、B 没有最终结果，原因未知；原 A profile 全体字节未保存，只保留明确投影及可恢复的 16 份文本原件。没有把它解释为 OOM 或确定超时，也没有原样重跑。后继成功不补写这些历史缺失。[R1 失败](evidence/v38/wire-cost-R1-failure-capsule.json)、[R2 最小修正](evidence/v38/wire-cost-R2-bundle.json)、[旧137诊断最终范围](evidence/v38/diagnostic-7db-outer137-final-index.json)、[旧137 Root 复核](evidence/v38/diagnostic-7db-outer137-root-review.json)

| 原作业证据 | 实际结果 | 不能据此推出 |
|---|---|---|
| c660 Source／Formal，CI62／63 | 955／152 个唯一方法全通过，无 skip | c660 Native 或完整自托管成功 |
| c660 Native，CI64 | cold 前 64 项通过；cold 180.204207527 秒被回收，顶层6/11 | 没生成机器码，或放宽180秒即可交付 |
| Runtime d835 Rust，CI65 | all-features 2790通过／46 skip；no-default 2745通过／34 skip；5535次通过观测、2792唯一(binary,id) | 两模式观测相加就是5535个唯一方法 |
| 同一 Rust job 中 Python | 34组948次观测：947通过、1 skip；14组未逐条输出ID | 948个已逐条证明唯一的方法 |
| 同一 Rust job 的构建与发布检查 | fmt、check、clippy、release及日志所示JS/静态预览/背压控制通过；30个实际返回步骤成功 | push时被跳过的prospective-merge也执行成功，或full-f0／MCP已获新资格 |
| f633 Formal，CI66 | 7／112／21／12四组共152唯一方法全通过 | 114条抽象定理已连接整份实现及全部机器码 |
| f633 Source，CI67 | 14 组、955 个唯一方法全通过，无 skip；正式生成及 git diff 成功 | 单独的 Source 结果替代 Native 或新 compiler-owned 历史输入资格 |
| f633 Native，CI69 | 66 组、1,630 次成功观察／1,507 唯一 ID；cold 11/11、language 1,242、keyword 5,163 分列 | artifact／cold／owner 正文已全部独立读取，或新 3 MiB full-f0 已通过 |
| checked-data Source15，CI70 | d4fcc 原托管作业：15 个精确 ID 全通过，13 阶段全 0，四份最终图一致 | Source15 等于目标 Native、端到端加速或两秒资格 |
| 2f Formal，CI72 | 7／112／21／12 四组、152 唯一方法全通过；114 项定理仍为 kernel_checked_abstract_models | 全部实现、ABI 或机器路径已获证明 |
| 2f Source，CI73 | 14 组、961 唯一方法全通过，无失败／错误／跳过；包含全部六项新增 CheckedDataReuseSourceTests 方法 | Source 结果本身能够授予 Native 或新的 full-f0 资格 |
| f08b 历史 oracle，CI68／CI75 恢复 | 原 Source12 为 12/12；公开编译／链接成功，小输入报告通过；完整历史输入的原两秒 owner 超时 -9、cleanup／ECHILD 成立 | 完整 selfhost 已成功，或父计数能够证明超时目标未进入 |
| CI68 只读恢复作业，CI71／CI75 | 两次 CI71 原日志请求均无正文；CI75 从已保存 capture 恢复其实际退出 2／文本选择受限，55 名字对应 38 完整正文 | 全部原归档／13 份未输出 owner 等正文均已读，或原日志传输失败的原因已经确定 |
| f08b 自身 Rust，CI74 | nextest 2,790／2,745 全通过；5,535 次通过观察、2,792 唯一 (binary,id)，46／34 skip 分列；Python 34 组共 948 次观察、947 通过／1 skip | 5,535 或 948 是唯一方法数，或 Rust 成功替代 full-f0 两秒资格 |
| Runtime 来源投影／Source40 | 40 个唯一方法全通过、0.812 秒；3 个子阶段退出 0，两轮派生相同，最终完整图相同 | 严格 parity 通过、229 个工具已获资格、历史 raw 已重新认证或 Native 已执行 |

c660 归档中实际已有 33 份完整阶段报告、4,539 项检查及相应进程成功；归档索引只标记 32 阶段完成，额外的 multi-original 报告在 owner 开始后 179.968824241 秒生成，距期限约 31.176 ms，但没有完成归档封口，所以不能改成最终通过。multi-modified 的 334 份调用 receipt 也不替代其缺失的聚合与最终进程结果。Root 全文核过公开对比束的 149 份记录，其中70份原字节、79份明确投影；没有声称读过该归档全部二进制和33份阶段原报告。源码差异与主机条件同时存在，不能从单次观察指定唯一耗时原因。[阶段对比](evidence/v38/ci64-c660-cold-comparison.json)、[完整公开束](evidence/v38/ci64-c660-cold-capsule.json)、[Root 范围](evidence/v38/ci64-c660-cold-capsule-root-review.json)

checked-data 作者的六项修改保留公共 verify 递归、structured 输入双形式重验、第二次 workspace 准入和三次完整 Core admission；helper scope 或 decoder 键存在（包括空值）时，仍走原额外快照。本地 Source15 的 NOT_STARTED 观察继续保留；首个托管 controller [d3cfbc27](https://github.com/TrillionniumFoundation/hepta-runtime/commit/d3cfbc27dd92ef89707ce1ec89d302dd8e484566) 因 job-level env 使用 runner context 在派发前失败，0 jobs／0 Source。后继 [d4fccda4](https://github.com/TrillionniumFoundation/hepta-runtime/commit/d4fccda4fd0fd33c5a66365534f272e6b9308f2c) 只修任务目录初始化，保持源、方法、监督器、plan 和预算。[旧未启动观察](evidence/v38/checked-data-local-not-started.json)、[首次 controller 原失败](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49407795238)

CI70 后继实际成功：15 个精确 Source ID 全通过，10.347 秒；13 个阶段全返回 0，完整方法 33.95659889 秒。Root 完整恢复并逐项哈希 64 份原记录、36 个唯一正文，共 3,367,336 B；两轮生成、测试后与最终四份图相同，工具前后相同。唯一派生变化是 SUPPORT 的六项登记源码 SHA。2f338f 以 5ea10125 为唯一父，只补入该正式 SUPPORT，承接六项作者源码；不得把这个提交描述成重新执行了 Native。[CI70 原作业](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49408299864/job/152076350842)、[Root 完整闭合](evidence/v38/ci70-source15-root-review.json)、[独立原件复核](evidence/v38/ci70-source15-independent-peer.json)、[产品提交](https://github.com/TrillionniumFoundation/Hepta/commit/2f338f92064e5b67f2d3b77f15ab4469ab4a67b1)

新产品自己的 CI72 Formal152 和 CI73 Source961 随后均通过。CI73 包含全部六项新增 CheckedDataReuseSourceTests 方法；CI70 专项的 15 项本身已全部通过，其中两项 CompositeExecutionTests 不在 CI73 普通 Source 分区，也不据此猜测它们属于 Native 分组。两套选择和原结果分别保留，不宣称普通 CI 覆盖了全部专项 15 项。2f 的 CI80 普通 Native 已取得自己的成功原日志；f08b 自己的 Rust 门已由 CI74 原日志核实成功，不能转授 2f、80a 或完整 f0 资格。[CI72](evidence/v38/ci72-formal-root-review.json)、[CI73](evidence/v38/ci73-source-root-review.json)、[CI74 原日志](evidence/v38/ci74-f08-rust-original.log)、[CI74 独立复核](evidence/v38/ci74-f08-rust-peer.json)

CI74 的两组 nextest 各自顺序与分母完整，组间有 2,743 个 (binary,id) 重合，不能相加为唯一方法。Python 原日志有 34 组、948 次观察，其中 947 通过、1 skip；210 次没有逐条名字，因此不报全局 Python 唯一数。fmt、两种 check／Clippy、release 均完成；实际 JS 取消／恢复与 MCP backpressure JSON 只证明各自 smoke 范围，REA preview 仍为 partial。三条 artifact 上传记录已观察，其归档未下载。[CI74 Root 复核](evidence/v38/ci74-f08-rust-root-review.json)

CI80 的当前 2f Native 原日志共 66 组、1,630 次通过观察、1,507 个唯一方法和 123 次重复观察；每组名字数量与原 Ran 分母相等、组终态全为 OK。三条含 docstring 的双行 unittest 输出按紧接的原 `... ok` 归并。cold 摘要为 11/11，三代原编译器 SHA 相等，修改代际为 M1≠M2=M3；language 1,242 与 keyword 5,163 独立记录，不加入唯一 unittest 数。两个 artifact 只观察上传 metadata，未读取 ZIP 或 cold／owner 全文。Source15 的两个 CompositeExecutionTests 同样未出现在这 1,507 个 Native 名字中，专项本身的成功继续单列。[原日志](evidence/v38/ci80-2f-native-original.log)、[完整计数](evidence/v38/ci80-2f-native-ordered-ids.json)、[Root 范围](evidence/v38/ci80-2f-native-root-review.json)

针对 2f 的八路径资格载体 [c55baf08](https://github.com/TrillionniumFoundation/hepta-runtime/commit/c55baf083b249e72be402f553631cf936ef85004) 已推送独立分支；唯一父 f08，tree e9148546，9,432 文件／388,384,051 B。启用只改变五开关和依赖身份链；原 Source12 的 12 个方法、两条完整执行命令、三次 Core 准入及 2／20／180+3 秒界不变。新增只读日志出口列出 60 个小原件与 3 个大原件 pin，完整预组装上限 4.4 MB，超界整件省略，不把截断当成功；所有成功／失败备选缺件明确列出。自身作业 49428083816 已完成成功，CI81 原始小记录与独立复核支持两固定输入在原两秒界内通过；具体计时及未读大报告边界见 11.8。[源码束](evidence/v38/compiler-owned-2f-eight-source-bundle.json)、[日志独立 peer](evidence/v38/compiler-owned-2f-logger-peer.json)、[启用差异](evidence/v38/compiler-owned-2f-activation-review.json)

### 11.6 前缀观察与当前 Runtime 合流

f633 的一次无 profiler 前缀观察保留8项Source控制与单个受限child。Python3.12.16中，带诊断前缀为2.714748295秒，停止在policy读取之前；三个Core admission内部decode累计1.218250126秒，workspace wire为0.472298068秒，linked resource policy为0.020405021秒。时钟包含嵌套工作，不能相加，也不能用来判定Python3.14.10正式环境中的未插桩2秒结果。[原child](evidence/v38/prefix-f633-child-original.json)、[原边界记录](evidence/v38/prefix-f633-boundaries-original.json)

Root核过25份公开正文，其中13份原字节、12份明确投影；Source8原stderr与报告一致，child、boundaries及40个progress事件完整绑定，9个别名恢复。完整压缩包的1295817字节、SHA和35成员清单已读；环境离线使Root对34原成员的逐项CRC／pin复核尚未执行。作者的完整原件及持久版本回读回执保留，未冒充Root已经完成的成员复核。[实际索引](evidence/v38/prefix-f633-actual-index.json)、[Root精确范围](evidence/v38/prefix-f633-root-scope-review.json)

Runtime 原合流基线为 [afa46b43](https://github.com/TrillionniumFoundation/hepta-runtime/commit/afa46b43a4c305079911666f87dbf8f8729a525f)，当时 9,594 文件的完整树已核。合流作者 [059391dc](https://github.com/TrillionniumFoundation/hepta-runtime/commit/059391dcacf5e9c8cb621d99afcb117ee8893ee9) 的两父按 afa、d835 排列，tree `f9779254d34770a8fdfbf5e93ef5553f1a63896b`；9,601 文件、404,072,351 B，相对 afa 为 22 路径／113 hunks。Root 已核全部变更正文及完整图，173 条 main-only 变更保留；14 条 d835-only 变更中 13 条原样导入，common workflow 只将 Hepta 绑定 f633。作者提交发布时 ledger 确为 STALE；下述 Source40 和 80a 关闭这一固定来源的投影缺口，没有覆盖 main。[原 afa 范围](evidence/v38/runtime-main-afa-static-review.md)、[作者索引](evidence/v38/runtime-afa-d835-candidate-index.json)、[原静态复核](evidence/v38/runtime-afa-d835-root-static-review.json)

合流补齐 ARM 与 Resource／compiler-source 配置互斥，保留无选择 target 拒绝和各自结果绑定；已注册可选 null 继续省略，真 unknown 字段拒绝。finally 同时收集 Resource 和各 ARM client 的 UNKNOWN 原 worker 输出。audited 外层保持 50 分钟、common 保持 45 分钟；ARM context 的 60000／180000 ms 与 proof owner 的 15000 ms 分别约束。上述源码语义有独立静态 peer；Source40 仅验证规定的 catalog 和 REA 来源合同，不替代新 Rust／MCP 路由回归。[独立语义审阅](evidence/v38/runtime-afa-d835-independent-peer.json)

托管 controller `54196719` 的 Source40 实际只运行一次：11 项 catalog 加 29 项 REA ledger 控制，共 40 个唯一 ID、无失败／错误／跳过，原 stderr 为 0.812 秒，完整方法 14.298731856 秒。两轮正式投影和 Source40 三个受监督子阶段全部返回 0；每轮普通 `check-mapping` 返回 0，而 `--require-parity` 保留返回 3。两份 family 合同与原文完全相同，两份 ledger 逐字相同；两轮、测试后和最终四份完整源码图相同，工具前后相同。只有 `docs/rea-native/compatibility/REA_6_8_0_LEDGER.json` 改变：三个实际源文件的 bytes／SHA 以及 source-manifest SHA，共七个标量字段；373 条来源逐项对应最终图，229 份完整 qualification 行及其余字段不变，仍为 0 qualified、raw `NOT_REVERIFIED`。[原 producer 日志](evidence/v38/source40-producer-original.log)、[Root 完整复核](evidence/v38/source40-complete-root-review.json)、[独立原件 peer](evidence/v38/source40-independent-peer.json)

三份独立只读日志按相同 producer inventory 分配完整正文；各自 `PART_COMPLETE` 不代表全局完成。Root 和同行分别核定三个分片的 Base64 顺序、正文大小／SHA／Git blob、公共 inventory 和名字并集，恢复 33 份逻辑原件、24 个唯一完整正文，共 7,872,917 B。原 artifact ZIP 未独立下载核验；六个控制文件别名通过另行完整 Git 正文及 pins 对应，未混入 33 份日志正文计数。监督清理仅声明原进程组与 leader，不扩大为 ECHILD 或无逃逸后代证明。这次没有 Native、live MCP 或历史上游 raw 再认证。[part0](evidence/v38/source40-part0-original.log)、[part1](evidence/v38/source40-part1-original.log)、[part2](evidence/v38/source40-part2-original.log)

正式投影已发布为 [80a404c0](https://github.com/TrillionniumFoundation/hepta-runtime/commit/80a404c0f6d35d37f384e5125c7423ab13de7923)，唯一父为 059391，最终 tree `a5a7cc5aca3e4b6a271cab63b8fa96290636fe44`，9,601 文件／404,072,351 B；分支 `fix/hia-runtime-integration-a6095`。自己的 Rust run `49424259280` 仍在途；f08 和 d835 的成功不转授该提交，固定 pair 的 MCP 结果仍待。

最新只读观察显示 main 已由并行工作推进到 [70ff5927](https://github.com/TrillionniumFoundation/hepta-runtime/commit/70ff5927b1605cef632ea5c15c2bd6847a2d4886)，两父为 afa46 与 70d80，tree `4b1f8793faf5daca5f786f6c40ea04c86e903064`，9,750 文件／406,452,836 B。Root 已核完整树：相对 afa 有 179 条路径变化，本分支 80a 有 23 条，两边 9 个交点正文全部不同，涉及 common workflow、ledger、contract/provider/server 及测试、Native helper harness 及测试。新增 Worker／C703／Typed 修改与本分支的三方合流源码已发布为 8cad，详见 11.11；格式化、正式派生和新源码验收仍待。目前不声称读完全部 179 份源码，也不把提交自述 CI 成功当作本线程已读原日志。Source40 继续只对 059391／80a 有效。[最新 main 范围](evidence/v38/runtime-main70ff-root-review.json)、[完整叶清单](evidence/v38/runtime-main70ff-full-leaf-observation.json)

### 11.7 selected SSA reflection 的实际失败与最小修复

[Hepta e19e93fc](https://github.com/TrillionniumFoundation/Hepta/commit/e19e93fc6bd67bf1daae8fed71bcf278faaae110) 的四个组件文件已由 [Runtime f07fba87](https://github.com/TrillionniumFoundation/hepta-runtime/commit/f07fba875708bd3ce34a3e413c1ec8673be0864e) 执行固定 Lean 4.19.0 检查。[CI82](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49428918999) 的实际结果为 **REJECTED、kernel_checked=false**；六个解析控制通过，准备输入及固定 Lean 安装成功，正例在 1.127471828 秒返回 1，四负例零次启动。完整 45 个选定正文及失败输出已保留，缺失的 after 观察和未执行负例仍明确缺失。[原日志](evidence/v38/ci82-reflection-original.log)、[原件包](evidence/v38/ci82-reflection-capsule.json)、[Root 复核](evidence/v38/ci82-reflection-root-review.json)

实际错误来自固定 WellFormed 上的 decide 无法合成可判定实例，以及两个未限定 read 的 simp 引用；由此七个新增定理依赖 sorryAx。不能因为输出了 22 行依赖报告就算证明通过。原 7 个模型／114 项抽象定理的统计不增加，也没有新的实现级安全资格。

最小修订 [e3675e4e](https://github.com/TrillionniumFoundation/Hepta/commit/e3675e4e1ccec0ae3f62fc48c29591ec7affe21a) 以 e19e 为唯一父，完整树 0b004826、3,398 文件／92,373,018 B。三个路径、四个 hunk 仅改三处证明正文及两份 fragment 内容校验值：显式展开已有 WellFormed／ValidCode／ValidOperation，另外两处引用 HiaSelectedCore.read。14 项完整声明、固定 SSA／certificate、准备函数、15 个原源 pin、所有预算及默认禁用状态保持不变。Root 已逐字读取前后正文、严格正逆应用补丁、重建并核对完整实际树和 ref；此处保留源码发布时的边界；它后来的实际 kernel 成功另列 11.9。[完整修订束](evidence/v38/selected-ssa-reflection-ci82-repair-bundle.json)、[严格补丁](evidence/v38/selected-ssa-reflection-ci82-repair.patch)、[发布复核](evidence/v38/selected-ssa-reflection-ci82-repair-root-review.json)

这一证明只针对固定四操作、两个 u32 参数的命名 SSA 与寄存器模型。正例应有 8 项原声明加 14 项新增，共 22 项；四负例分别改变 operand 顺序、output slot、return register、literal，每份共 23 项。必须要求原 22 项依赖逐项等于正例、唯一新增接受断言失败且错误定位该断言。正例禁止 sorryAx；标准基础公理集合仍为 propext、Quot.sound、Classical.choice。该范围并非通用 checker soundness、Python exporter 正确性或最终机器字节精化。

### 11.8 原两秒限制下的两个固定输入已实际通过

[Runtime c55baf08](https://github.com/TrillionniumFoundation/hepta-runtime/commit/c55baf083b249e72be402f553631cf936ef85004) 以 f08 为唯一父，八个受审文件绑定实际 Hepta 2f。所有原 2／20／180+3 秒限制、三次独立 Core admission、125 个原函数、完整 wire 比对和同 fresh B3 的双 oracle 保持。[CI81](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49428083816) 的 Source12 为 12 个唯一方法／0.072 秒全过；离线控制本身没有 Native 副作用，随后两个实际 Native 入口分别执行一次。

| 固定输入 | 输入大小 | 输出大小 | 请求开始到退出观察 | 原两秒剩余 | 清理 |
|---|---:|---:|---:|---:|---|
| small-bytesum | 1,116 B | 1,636 B | 1.545860669 s | 454.139331 ms | 6.125471 ms，ECHILD |
| full-selfhost，原 AFE 历史编译器 | 466,227 B | 673,413 B | 1.961436555 s | 38.563445 ms | 6.195149 ms，ECHILD |

两原 owner 均返回 0、没有超时，parent 均记录 FINITE_INPUT_COMPILATION_PASS，输入未被改写、三个区域的 canary 与所有权检查保留，实际产物 pin 与固定 oracle 对应。Root 和独立 peer 对 37 个唯一小正文／95,430 B、57 个名称完成原请求、owner、stdout、parent 与外层结果关联；独立复核的 110 项字节／身份／结果检查均通过。[Root](evidence/v38/ci81-2f-owned-root-review.json)、[peer](evidence/v38/ci81-2f-owned-peer.json)、[完整小记录](evidence/v38/ci81-2f-owned-capsule.json)

这里使用完整请求计时 1.961436555 秒，而非较短的 child 计时 1.915594844 秒；两者都不是机器函数自身 CPU 时间。三个大 cold／compile／build 报告仅有完整 pin，原 binary／shared buffers／整体 ZIP 未在本次独立读回。466,227 B 历史输入也没有被 469,038 B 活跃源替换。这个有限结果不推成全输入等价、任意 Agent 编译入口、全部安装／MCP、三代 v2 bootstrap、整个 Python／Rust 宿主退役、绝对安全或稳定性能。旧 d835 小输入超时和 f08 完整输入超时继续成立。


### 11.9 修订后固定 SSA 证明实际通过

[Runtime 18b95b70](https://github.com/TrillionniumFoundation/hepta-runtime/commit/18b95b708ade760f57eff4ead97bef813530969b) 固定实际 [Hepta e3675e4e](https://github.com/TrillionniumFoundation/Hepta/commit/e3675e4e1ccec0ae3f62fc48c29591ec7affe21a)，[CI83](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49431748940/job/152158383254) 已完成成功。R2 明确区分直接父 e19e 与未变的 2f 内容基线；24 个原方法函数逐字不变，只有准备来源核对所需字段、固定源码绑定及其依赖身份改变，正负验收与预算未放宽。[载体完整束](evidence/v38/selected-ssa-reflection-r2-bundle.json)、[独立载体审阅](evidence/v38/selected-ssa-reflection-r2-peer.json)、[实际发布核验](evidence/v38/selected-ssa-reflection-r2-publication.json)

| 原始 Lean case | 退出码 | 依赖报告数 | 原始 wall 秒 | 实际验收 |
|---|---:|---:|---:|---|
| positive | 0 | 22 | 1.594343499 | 22 项全通过，无 sorryAx |
| wrong-operand-order | 1 | 23 | 1.647078970 | 唯一错误在本份接受断言的 431:2 |
| wrong-output-slot | 1 | 23 | 1.654545511 | 同上，原 22 项依赖与正例逐项相同 |
| wrong-return-register | 1 | 23 | 1.622310945 | 同上，原 22 项依赖与正例逐项相同 |
| wrong-literal | 1 | 23 | 1.605330860 | 同上，原 22 项依赖与正例逐项相同 |

正例为原模型 8 项声明加 14 项新定理，实际依赖只观察到 propext、Quot.sound。每个负例的第 23 项故意错误接受断言含 sorryAx，Lean 在该断言的 decide 步骤证明目标为 false；它们是拒绝控制，不能算为成功定理。完整方法为 30.371110078 秒，31 个子阶段均有终态；六个解析器控制是独立的离线控制，不加入 Lean 定理数量。

Root 从一次原日志请求中恢复并核过 64 份完整选定正文／584,851 B，完整 framing payload 为 834,096 B。请求、准备输入、原 stdout、process result、依赖列表、总报告及 completion 已关联；源码、载体和工具身份前后相同。独立同行另从原日志解码，重新构造五份完整 Lean 输入并核对 70 项原文和身份关系，结果一致。其余 89 个路径只有 pin，不能称为正文已读。[原日志](evidence/v38/ci83-reflection-r2-original.log)、[完整小原件包](evidence/v38/ci83-reflection-r2-capsule.json)、[52 项 Root 关联检查](evidence/v38/ci83-reflection-r2-root-review.json)、[70 项独立检查](evidence/v38/ci83-reflection-r2-peer.json)

Lean 安装身份记录列出 810 行，必需支持集为 777 个 olean 加三个库；本轮读取了身份记录，没有独立下载并逐字重读整个工具链归档。监督记录成立的是原 leader 和进程组的正常清理，general_descendant_ECHILD 原字段为 null，不将它写成通用后代证明。

证明对象是一个有两个 u32 参数、四个操作的固定程序：先加两个参数，再加常量 17，再减同一常量。命名 SSA 求值与对应寄存器程序的结果，对全部 x、y ∈ BitVec 32 都等于模 2³² 的 x+y。这不是只试若干输入，也不是 14 个不同程序，更不是所有 HIA 程序的正确性定理。这里核对了实际已导出的固定数据，但未证明 Python exporter 或一般 certificate checker 的正确性。

精确映射与优化等价也是不同的要求：调换加法输入，或在这一个程序中返回较早的和，可能保持数学结果，却不再满足原固定 certificate。后续 Agent 优化必须分别建立“原程序与候选语义等价”以及“候选与最终机器产物对应”，不能拿精确映射拒绝控制当成优化正确性证明。原 114 项抽象定理、Formal152、CI82 失败与此次新增结果分别保留。

### 11.10 已发布的 Hepta 配对源码合流

[Hepta c505e854](https://github.com/TrillionniumFoundation/Hepta/commit/c505e8547f4049a052cf1e60757fc5aaf18c2f89) 已作为源码作者稿发布，两父依次为 2f338f92 和 208aaa49；tree 为 c4baebfdb9d2f9ac71fc3512b73fef336956b6d0，3,401 文件／92,440,516 B。2f 保留 main167 的工作以及 Resource／compiler-source 全部实现；本次将 208 独有的七个 ARM linked-function 文件和五个登记／工作流增量合入，没有将旧 SUPPORT 或旧 catalog 覆盖回来。[完整作者束](evidence/v38/hepta-common-source-merge-bundle.json)、[106 路径完整差异](evidence/v38/hepta-common-source-merge-differences.json)、[发布核验](evidence/v38/hepta-common-source-merge-publication.json)

Root 完整核验 11 个文本路径／12 个 hunk 的正逆应用、35,487 B 原二进制 fixture、全部 3,401 叶路径及实际两父提交和 ref。五个现存文件的原函数正文保留；七个新文件与实际 208 完整树逐字相同。新 ARM 路径检查一个静态 ELF 函数区间与原 object text 相同，仍不声称整个可执行文件、装载后的内存、完整 ABI 或实际手机运行。

c505发布当时使用skip-ci，SUPPORT保留2f原文且为STALE。此阶段的后续官方生成现已由CI85完成并发布97750；自身Source／Formal通过和Native失败见11.12。catalog 的全字节相等要求及 Runtime common 的 HOLD 均保持，父提交通过不能转授新合流。


### 11.11 Runtime 主线语义合流已发布，格式与自身验收待执行

[Runtime 8cad1765](https://github.com/TrillionniumFoundation/hepta-runtime/commit/8cad176519fa1a9ba9cfac8d799f6999fd985025) 的两父依次为 main70ff 与 80a；tree bf63331d2aaa32e05cd2f8ea48e6e6757b73dcf8，9,758 文件／408,476,708 B。相对 main 为 25 路径／125 hunks，17 修改、8 新增、0 删除，9,733 个原路径不变。Root 已核全部 26 份前后正文（含不变 server）、严格正逆补丁、完整真实树、两父次序及 ref；独立同行完成九个不同正文交点的语义复核，没有新增确认性静态阻断。[完整源码束](evidence/v38/runtime-main70ff-merge-author-bundle.json)、[保持不变的分支增量](evidence/v38/runtime-main70ff-merge-preserved-bundle.json)、[独立审阅](evidence/v38/runtime-main70ff-merge-peer.json)、[发布核验](evidence/v38/runtime-main70ff-merge-publication.json)

原 Worker／Typed／C703、请求身份、资源限额和原作业观察链保留；Resource 的九字段和 compiler-source 的十字段只由管理员配置，各选择互斥，不能由公共参数取得新执行权限。原 ecba catalog 以精确 330,970 B 原字节保留，供既存 owner 只读观察；它永远不是 current，也不能授予新 admission／publication／terminal 权限。EF881 仍保留其原先不支持 Typed 的边界。所有十九个新增 Resource／compiler 字段在 retained 视图中被拒绝。[retained 独立审阅](evidence/v38/runtime-retained-ecba-peer.json)

main 的 server.rs 逐字保留，十一项动态工具描述与当前完整 catalog 一致。独立同行核对了 family 的十一份完整定义及 f637392c 规范摘要；这仍是静态核对，不替代官方生成或现场 tools/list。common 工作流明确为 false，45 分钟界保留；原 audited 50 分钟、cold 180+3 秒、各自 60,000 ms context 和 15,000 ms proof 限额未放宽。历史 b5bf／f633 载体逐字保留，CI81 的独立 2f 资格没有转签到此合流。

REA ledger 保持实际 main 原文且明确 STALE；其中 server_tests.rs 和 native_observation.rs 两条源记录待正式投影，229 项历史资格仍 OPEN、0 qualified、raw NOT_REVERIFIED。先运行固定官方 Rust 1.95.0 的 rustfmt 并封存实际格式变化，再对格式后的固定源码执行当前 profile-aware family／REA 生成器两轮，随后才是它自身的 Source／Rust／MCP。该作者提交标记 skip-ci；静态审阅、格式化、编译与运行的结论不能互相替代。

### 11.12 CI90 封存时的同源结果与新失败

官方CI85在固定c505上实际执行两轮、每轮五条原生成命令，10条命令均返回0，全程11.231116689秒。Root核41项关联，独立peer核208项；64个逻辑原件、31完整唯一正文／3,597,517 B均可从原日志还原。首图为c4baeb，其后四份完整源图逐字相同为b9a4ec；3,401文件成员、模式及所有非SUPPORT正文均保持。唯一SUPPORT增加812 B，只在source_identity.files新增7条并刷新5条哈希，1195→1202；其他能力、限制和安全字段全文不变。[Root](evidence/v38/ci85-c505-generation-root-review.json)、[peer](evidence/v38/ci85-c505-generation-peer.json)、[最终全图](evidence/v38/ci85-final-source-map.json)

实际生成后继[97750a09](https://github.com/TrillionniumFoundation/Hepta/commit/97750a09f9de5728e8859a57597ae56b42575571)唯一父为c505，tree b9a4ec8002278d9c92fe7f077e09802f7d46475e，3,401文件／92,441,328 B。catalog仍是4b190270、完整522,325 B／597fcaee…，未手写派生身份。CI88自身Source为15组、969唯一方法、0skip，较CI73多8个ARM64静态函数绑定方法、无删除；原生成、SUPPORT check及git diff均通过。[Source Root](evidence/v38/ci88-own97750-source-root-review.json)、[完整ID](evidence/v38/ci88-own97750-source-ids.json)

CI86自身Formal为7＋112＋21＋12＝152唯一方法，全部OK。七份retained模型114声明另计；register14中8项已在114，另6项是旧selected实例；initialization16全部已在114，不相加。selected两负例、register三负例／272 VM cases、initialization三负例、loaded SafeCore三例分列。e367新SSA14未纳入CI86。独立peer核7份模型源哈希与声明库存，Root逐行关联152测试ID；完整theorem stdout、Lean二进制与artifact ZIP正文未独立读回。[Root](evidence/v38/ci86-own97750-formal-root-review.json)、[peer](evidence/v38/ci86-own97750-formal-peer.json)

**同一97750的CI87 Native实际失败。** 前置4＋60方法通过后，cold只6/11，generation两数组为空，后续Native步骤全部跳过。约180秒日志间隔不能独自证明TIMEOUT；replay仅在owner完整且嵌套qualification存在时采纳generation，空数组不证明B0/B1未执行。原artifact16831938678含7,002文件、61,078,582 B，ZIP SHA256 a563e6cea878b683b12532bc82687af70500411352c258573c6cda03e8e53f3f。正文尚待独立只读恢复cold／owner／request／stdout／stderr及完整中央目录，先判根因再最小修复。[Root](evidence/v38/ci87-own97750-native-root-review.json)、[原日志](evidence/v38/ci87-original.log)

Runtime80a自身CI84 Rust成功。两feature组2,828／2,783次PASS，共5,611观察、2,830唯一(binary,id)，交集2,781、仅all47、仅no-default2。两组skip摘要46／34没有逐项ID，不称80个不同skip；较旧f08多38个HIA／ARM唯一ID、无删除。Python34组948观察＝947非skip＋1skip，738唯一显式打印ID与210点状观察不混称完整唯一覆盖。固定Rust1.95.0／nextest0.9.137、fmt/check/clippy/test及release成功；原取消、stderr背压等按各自输出保留。三个ZIP和release binary正文未独立下载；本结果不授予8cad合流资格。[Root](evidence/v38/ci84-own80a-rust-root-review.json)、[peer](evidence/v38/ci84-own80a-rust-peer.json)、[2830完整ID](evidence/v38/ci84-own80a-rust-ids.json)

Runtime formatter R3两项失败保全修复独审后实际运行。CI89在工具安装阶段返回1，CI90唯一只读part回收29个已产生名称、25完整唯一正文／2,913,751 B。install-rust耗8.28969372秒，timed_out=false，stderr报告rustup不在新cargo-home；fmt0/check0，9,758文件前后图逐字相同。27个后续成功序列名称仍missing，原HOLD保留；PART_COMPLETE只认证该片传输。[完整失败复核](evidence/v38/ci89-ci90-rustfmt-failure-root-review.json)

修订[4de01afe](https://github.com/TrillionniumFoundation/hepta-runtime/commit/4de01afece32e220eb90540bb5a0a91c0948e3dc)只为原install命令增加官方--no-self-update，并更新实际父身份和控制pin，4路径／10hunks；原固定1.95.0、fresh目录、proxy、源码及全部界限保持。Root核完整9,599叶／真树db78f7bf及实际父b0d6，独立peer核四份前后全文。新实际run尚待原件，不从静态审查推定成功。[Root](evidence/v38/runtime-rustfmt-r4-root-preexecution.json)、[peer](evidence/v38/runtime-rustfmt-r4-peer.json)、[官方选项](https://rust-lang.github.io/rustup/basics.html)

另确认catalog两条旧测试期望过期：default固定旧ecba、最外层假设Typed，当前实际为Compiler→Resource→Typed。作者补丁保留15个方法、C703独立pin、交叉拒绝及原leaf／ARM摘要，增加三层完整then固定摘要。待实际格式化源码上单独应用；当前官方投影应选择15 catalog＋29 ledger＝44项，不移用旧Source40结果。REA229行仍OPEN／0 qualified，raw NOT_REVERIFIED，common配对仍HOLD。

### 11.13 CI91—95：Runtime 修复与 cold 原件取证

CI91—94确认Rust1.95.0安装、一次fmt及一次check返回0；fmt1.713714152秒、check1.764890694秒，全方法19.425382365秒。三片完整恢复66名称、50唯一正文／6,762,296 B，Root核262项关联，原始inventory一致。9,758叶输入图绑定8cad，格式化只改五份Rust文件、27个hunk；独立同行逐字核源码，除排版外只有13个可选尾逗号，未涉及单元素tuple或macro，其他9,753叶不变。类型检查、Rust测试与MCP仍须另行取得。[Root](evidence/v38/ci91-ci94-rustfmt-root-review.json)、[源码peer](evidence/v38/ci91-ci94-rustfmt-source-peer.json)、[完整源码束](evidence/v38/runtime-rustfmt-actual-source-bundle.json)

格式化后继[d0583e9f](https://github.com/TrillionniumFoundation/hepta-runtime/commit/d0583e9f45a4fba341dcdd2e8d57e7d712cb2356)唯一父8cad。[53083f5f](https://github.com/TrillionniumFoundation/hepta-runtime/commit/53083f5ff4f8df996006ba74e970d9976d12e604)随后以d058为唯一父，仅修catalog测试两处旧期望；15方法保留、13方法逐字相同。default完整pin改为当前597fcaee…，verify／emit从Compiler→Resource→Typed逐层固定六份完整then摘要，原两份leaf／ARM摘要、C703独立pin及交叉拒绝保留。Root以保留整数精度的实际catalog独立重算摘要。当前tree727013b48943e57f4a5078cc97cd5c46939d613a，9,758文件／408,478,945 B，实际树、父及ref已回读。官方Source44、当前Rust／MCP尚未执行。[修复Root](evidence/v38/runtime-catalog-tests-root-review.json)、[完整修复束](evidence/v38/runtime-catalog-tests-source-bundle.json)、[当前全图](evidence/v38/runtime53083-source-map.json)

CI95使用独立三文件只读载体[824c0a56](https://github.com/TrillionniumFoundation/Hepta/commit/824c0a56a5c3308d9d32e14d110ce3f90c31161f)，没有重跑Native。固定原artifact16831938678的完整ZIP为61,078,582 B／a563e6cea878b683b12532bc82687af70500411352c258573c6cda03e8e53f3f；读取器核完整ZIP身份及所选CRC，恢复八个原件和全部7,002项目录。六个离线控制通过、reader和tee返回0、after-check成功。Root独立核46项关联，9名称／6唯一正文／1,270,735 B；不表示Root本地下载或逐项读取整个ZIP。[原日志](evidence/v38/ci95-original.log)、[Root完整复核](evidence/v38/ci95-cold-recovery-root-review.json)、[选择manifest](evidence/v38/ci95-selection-manifest.json)

原owner明确记录QUALIFICATION_TIMEOUT、timed_out=true、returncode=-9，原预算180秒，cold wall180.174686204秒。cleanup47.022961毫秒，leader已回收、观察到ECHILD、无剩余子进程和错误。历史后代全量库存仍为false；四个完整stdout／stderr为空。最终嵌套qualification缺失，汇总generation数组为空不能证明B0/B1未执行。coldmanifest1,203项逐条匹配当前97750源码SHA：SUPPORT登记1,202项加SUPPORT自身，无身份漂移。[cold](evidence/v38/ci95-recovered/hia-cold.json)、[owner](evidence/v38/ci95-recovered/hia-cold.cold/process-owner.json)、[完整目录](evidence/v38/ci95-central-directory.json)

phase-index为18,166 B，B0为87,722 B，B1为1,683 B，B2/B3/M1/M2/M3各1,675 B。这些收据目前只有目录大小与CRC，正文未读；下一步读取阶段原件确定耗时，不从存在推定成功或放宽预算。

另已发布通用SSA候选[b9adf40d](https://github.com/TrillionniumFoundation/Hepta/commit/b9adf40dd7974132e9b8bc54d17063eb988a7bca)，tree7bfebe94a9d197af4c0a9737199e89c90a37cff1，唯一父e367，四个新文件／50,105 B，原3,398叶不变。18项新声明连接原checkCertificate和原SSA／register语义，范围是1至128条literal/add/sub的u32直线程序、任意两个Word输入。静态同行审阅未发现确认反例或缺失前提；实际Lean仍为0，40项正例／四个41项负例载体准备中，不加入已有14或114的成功数量。[作者束](evidence/v38/generic-ssa-author-bundle.json)、[完整图](evidence/v38/generic-ssa-source-map.json)、[静态peer](evidence/v38/generic-ssa-static-peer.json)

原日志台账现为95个不同作业、96次请求；仅CI71记录过两次Transport closed，后续不再请求其endpoint。V45续接记录早于CI95最终Root复核，其中NOT_SEALED作为历史原件保留，由本节a5f041f…完整复核补足。

### 11.14 CI96—101：当前实际证明、源码投影与自举阶段结果

以下取代先前段落中的待执行状态；原失败及各版本范围继续保留。

#### 当前实际结果

| 对象 | 已完成 | 当前边界 |
|---|---|---|
| [Hepta97750](https://github.com/TrillionniumFoundation/Hepta/commit/97750a09f9de5728e8859a57597ae56b42575571) | 自身Source969、Formal152通过；原cold的owner、58个阶段原件及完整目录已恢复。 | 总cold仍6/11、原180秒超时；最终qualification缺失，后续Native跳过。 |
| [Runtime1073](https://github.com/TrillionniumFoundation/hepta-runtime/commit/1073f32b68eb36eb934cd1b437fb0072c898f574) | 固定53083的官方两轮生成与Source44通过，实际ledger已采用；9,758文件／408,478,945 B。 | [自身Rust在途](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49453547689)，共同MCP仍HOLD。 |
| [Heptab9ad](https://github.com/TrillionniumFoundation/Hepta/commit/b9adf40dd7974132e9b8bc54d17063eb988a7bca) | CI96实际Lean：40项正例通过，四负例各41项且仅指定断言被拒绝。 | 受限SSA／register证明；未覆盖Python exporter、最终机器码或全Core。 |

#### 自举阶段取证

[CI101 Root复核](evidence/v38/ci101-stage-root-review.json)核208项关系：58个原成员与7,002项目录，59名称／56唯一正文／1,790,174 B，全部选定成员大小、SHA、CRC对应。原B1=B2=B3，各677,119 B；修改后M1≠M2=M3。38阶段中32份完整process收据返回0，multi-original另有335项PASS报告及原owner回收returncode=0。其外层归档收据仍缺，modified-multi及最终qualification仍未完成，不能据局部成功改写总失败。

[CI95原owner](evidence/v38/ci95-recovered/hia-cold.cold/process-owner.json)的180秒超时保持；清理47.022961毫秒、ECHILD成立。qualification开始至首个names阶段启动为52.514921秒，仍需分解。并行阶段墙钟、嵌套native计时不是可相加的CPU时间。本次只读取原归档，没有重跑产品或放宽预算。

#### Runtime实际生成与测试

[Source44 Root](evidence/v38/source44-root-review.json)和[独立审阅](evidence/v38/source44-peer.json)确认15 catalog＋29 REA测试全过、0skip；三片完整恢复35名称／24唯一正文／7,968,064 B。两轮派生文件原字节一致，最终四份全图一致。

373条源码登记仅更新两个路径，其余371条不变；family正文及历史资格字段保留。[1073发布核验](evidence/v38/runtime1073-publication.json)确认以53083为唯一父，仅ledger一文件／两hunk改变，实际tree94d2ce84。REA仍229 OPEN／0 qualified、raw NOT_REVERIFIED。原Rust工作流、150分钟、两feature模式、nextest零重试和release保持。历史80a的2,830唯一Rust身份不转授新提交。

#### 通用SSA实际证明

[CI96 Root](evidence/v38/ci96-generic-ssa-root-review.json)核316项关系，[独立复核](evidence/v38/ci96-generic-ssa-peer.json)一致。40项＝保留22项＋新增18项（16条通用结果、2个实例推论）；四负例原40项依赖逐项相同，唯一错误在794:2的错误接受断言。正例无sorryAx，基础公理为propext、Quot.sound、Classical.choice。

证明覆盖原checker接受的两个u32参数、1至128条literal/add/sub直线SSA程序：寄存器程序良构，且对任意两个Word输入，两种解释器结果相同并有定义。完整方法29.77966006秒（原值取小数位）；65正文完整恢复，另89成员仅pin。原七模型／114项库存未重跑或相加。Lean进程收据的general_descendant_ECHILD仍为null。


独立阶段审阅补充：32已完成进程区间覆盖118.882778秒，其中双worker118.264409秒、单worker0.618369秒、零worker0秒；累计worker墙钟237.147217秒不是CPU。32份归档在cleanup前7.340084秒已结束，不能将最终超时直接归为仍在归档。[阶段peer](evidence/v38/ci101-stage-peer.json)

## 11.15 三项生产修复、旧时钟控制及 bf66 生成准备时的快照

本轮将三个独立作者包合入 [17b230d](https://github.com/TrillionniumFoundation/Hepta/commit/17b230dc7c2321b3a181d5365931049b5d7d0210)，再以 [bf66eb9](https://github.com/TrillionniumFoundation/Hepta/commit/bf66eb9d8d5214055bc88b58cd15254889a5bbfe) 修正合流审阅发现的旧测试时钟。最终 tree 为 `412b0fc85c8b87e1b978298365840fa9a564f249`，3,411 文件／92,569,797 B。17 路径作者变更包含证书11路径、NDU3路径、参考写入2路径和原 Source workflow 一个 selector；后继只给现有测试补一个时钟值。作者源码已推送，SUPPORT 在真实官方生成前仍是 STALE。[合流独审](evidence/v38/three-repair-integrated-peer.json)

### 修复与实际局部控制

| 修改 | 已取得证据 | 尚未取得 |
|---|---|---|
| NDU 派发前预算重算 | 两新方法在旧生产代码上六项断言失败；修复后两新加四旧，Source6全部通过。只收紧剩余 native 相对时限，耗尽则不派发。 | 绝对端到端期限；在线学习或宏观净收益。 |
| 实际 Core／mapping 证书连接 | 新 helper 与原 qualifier 连接四个命题；Source9＝四旧控制加五新控制，均通过。八个既有证明组件原字节导入。 | 新四桥的实际生产 Lean 调用；Python exporter或最终机器码正确性。 |
| 参考 JSON 两处紧凑写入 | Source2：旧封装控制加新真实写入／消费者控制均通过；1331物化源文件、39已加载源与固定树接合。 | 原180秒 cold 是否改善；52.5秒前置间隔的CPU归因。 |
| 旧 helper-identity 时钟 | 实际 before 进入方法后 StopIteration；仅增加第五个400后，同一方法通过。22源／21加载模块逐项接合两个实际树。 | 新提交完整 Source 套件；不转授旧 Source6。 |

[NDU Root](evidence/v38/ndu-dispatch-budget-root-review.json)、[独立审阅](evidence/v38/ndu-dispatch-budget-peer.json)、[证书 Root](evidence/v38/selected-certificate-connection-root-review.json)、[证书独审](evidence/v38/selected-certificate-connection-peer.json)、[Source9公开胶囊](evidence/v38/selected-certificate-source9-capsule.json)、[参考写入 Root](evidence/v38/compact-reference-root-review.json)、[时钟 Root](evidence/v38/clock-fixture-root-review.json)。

时钟控制的首次准备因缺少 `hepta.hia_core_admission_sources` 导入而失败，目标正文未进入，after未启动。该记录与随后实际 StopIteration／PASS 分别保留；没有重新解释早期失败，也没有重跑原 Source6。证书公开胶囊的外层返回明确是投影，已去掉私有 chunk 标识；原件与投影分母保持13条＝8原字节＋5显式投影。

### 复用原生成与后续门

[Runtime 8827066](https://github.com/TrillionniumFoundation/hepta-runtime/commit/88270669c1eb00f7a3d8ab82505ed9eab5ffa45b) 沿用 `audit/hia-common-source-generation-a6095` 原 workflow。唯一父856a，tree `3ea73ba2e470a352dec2323add9ea5d4a1553a19`，9,600文件／403,421,166 B；五文件／14hunks仅重绑实际bf66源码、父提交、完整map及control pins，其余9,595叶不变。Root严格正反重放、精确身份替换重建、完整Git树读回与独立peer均通过。原两轮五命令、600／30／60+3秒、4MiB流、16MiB输出、64必需原件和6MiB去重正文界均保持。[发布](evidence/v38/common-generation-bf66-publication.json)、[独审](evidence/v38/common-generation-bf66-rebind-peer.json)

[生成作业49460607006](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49460607006)目前观察为QUEUED，没有终态原件或生成结果。只有实际两轮完整图与输出、完整catalog不变以及最终源码／工具重读成立，才采用实际生成产物形成后继。旧CI85不转授；本次方法本身也不执行Source、Lean、Native或MCP。

后继使用原 `hia-formal.yml` 三个Python profile。selected_formal内部仍是positive与两个实际Core mutation，共三次Lean；每次旧两项＋新四项，共六条具名依赖。正例不得含sorryAx；负例旧run_append和新前三桥须逐项等于正例，只允许旧规格定理及最后规格桥继承预期sorryAx。需要完整Core、mapping、Lean及内嵌stdout／stderr／退出码接合，不能只读末尾ok摘要。[终态解析说明](evidence/v38/selected-certificate-terminal-review-protocol.md)

[Runtime1073原Rust](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49453547689)仍在途，当前metadata显示步骤1至19成功、步骤20无默认特性测试进行中；没有终态原日志资格。双方自身门通过后可复用既有共同MCP流程；默认脚本候选的11工具闭环已有方法，Typed／Resource保持compile-only，compiler-owned／full-f0没有该harness覆盖。最小workflow重绑会产生真实新的Runtime提交，必须记录其SHA，不能写成字面1073。[现有MCP方法](evidence/v38/common-mcp-reuse-plan.json)


## 11.16 CI102—103：Runtime 自身 Rust 与 Hepta 实际生成已完成

本节取代11.15中的排队／在途状态；旧版失败及各自分母继续保留。

### Runtime1073 自身原 Rust 结果

[Root](evidence/v38/ci102-runtime1073-root-review.json)及[独立审阅](evidence/v38/ci102-runtime1073-peer.json)核[完整原日志](evidence/v38/ci102-runtime1073-original.log)：30个实际步骤全部成功。原Rust1.95.0／nextest0.9.137、150分钟、单线程、零重试、no-fail-fast和两feature模式保持。

两组2,879／2,834次PASS，共5,713观察、2,881个唯一(binary,id)，交集2,832、all-only47、no-default-only2。原Starting报告20／19个binary，实际PASS标签14／3个，两者不混称。skip只有46／34摘要，无逐项ID，不声称80个不同skip。Python34组952观察＝951通过＋1跳过；742个显式唯一ID与210个点状观察不能外推完整唯一分母。

fmt、两模式check／clippy、原nextest及release通过。release镜像原SHA为4b8c7cd0c1582e076199aa1166803414f0e5a2f7b0e2331494ee397e13df14b4。JavaScript MCP实际经历baseline、owned SIGSTOP、取消观察0.020974131秒、同owner恢复及回收；stderr背压两case分别关闭／开启trace，均在释放stderr前完成拒绝响应、退出0。三份上传ZIP仅有原元数据，正文未独立下载；ZIP worker控制只验证静态结构和framing，非APK密码学签名。这些generic release结果不转授compiler-owned或两仓共同HIA MCP。REA仍229 OPEN／0 qualified、raw NOT_REVERIFIED。

### bf66 两轮官方生成与实际发布

[原日志](evidence/v38/ci103-bf66-generation-original.log)完整恢复64必需名称、31唯一正文／3,603,946 B，四控制pin精确。Root与独立同行分别核十原命令的argv、独立command、aggregate/result和20份流；全部EXIT_ZERO、stderr空、无timeout。方法记录15.542086532秒，外层退出0；方法内计时早于最终stdout，不冒充精确端到端总时。原group custody、signal、leader reap均在3秒边界内；ECHILD_claimed和escaped_descendants_excluded仍为false。[Root完整核验](evidence/v38/ci103-bf66-generation-root-review.json)

before完整图对应bf66／412b，其后round1、round2、after-generation及final四图逐字相同。20份派生输出完整正文逐项相接；catalog、schema、journal、coverage原字节保持。唯一SUPPORT为77d5bae3632eaf5497730d494903d717a36a5485、252,118 B，只更新六个source SHA字面；1,202项source identity全部接合最终图。tools前后同字节，并匹配准备记录Python3.14.10／jsonschema4.26.0。本方法没有Source、Native、cold、证明检查器、installed-worker或MCP资格。

[实际Hepta1f8f4cc](https://github.com/TrillionniumFoundation/Hepta/commit/1f8f4cc5d6eff42dd951c3b09eee404b0c23f13b)唯一父bf66，真tree ca3c2d55245b6c03c7db95f53e18710d1a3c9fc3，3,411文件／92,569,797 B。Root全量读取实际Git树、唯一父及非强制lease更新后的ref；只有SUPPORT一文件变化，没有手写资格字段。[发布核验](evidence/v38/hepta-1f8-generated-publication.json)、[最终完整图](evidence/v38/ci103-final-source-map.json)

### 本提交自己的验收与后续连接

1f8的[Source／Native](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49465719422)与[Formal](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49465719394)已触发。当前三个job152273526849／152273527258／152273526941观察为QUEUED，尚未读终态原日志。旧97750 cold超时继续保持，紧凑参考写入尚无本版cold实测收益。

新四个生产证明桥须读取当前三次实际Lean调用及完整artifact。受限selected certificate到x86最终字节的后续作者候选保留原五SMT义务、同一deadline，并明确未消费Lean内核结果；当前只做静态审阅。compiler-owned／full-f0共同MCP场景也处于现有harness的最小作者改动阶段，未扩展compile-only和预算。

原日志台账103不同作业／104次请求，下一新原件序号104；CI71两次Transport closed例外保留，不重新请求。[V52续接状态](evidence/v38/root-checkpoint-v52.json)

## 11.17 CI104—106：同源三门通过，compiler-source MCP 已发布

本节更新11.16中尚在排队的状态。实际产品为Hepta [1f8f4cc](https://github.com/TrillionniumFoundation/Hepta/commit/1f8f4cc5d6eff42dd951c3b09eee404b0c23f13b)，三门均使用这个实际提交。终态原日志分别保留reservation、完整正文与Root复核；Native另有独立复核。

| 正式门 | 原作业 | 实际结果 |
|---|---|---|
| Source／CI105 | [152273526849](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49465719422/job/152273526849) | 28步骤成功；15组、977次观察／977个唯一ID，全ok、零skip。 |
| Formal／CI104 | [152273526941](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49465719394/job/152273526941) | 15步骤成功；四组、152个唯一测试、零skip；新四桥在原三次Lean调用实际检查。 |
| Native／CI106 | [152273527258](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49465719422/job/152273527258) | 95步骤成功；67组、1,638次通过观察／1,515个不同完整打印ID，零fail/error/skip。 |

[CI104 Root](evidence/v38/ci104-1f8-root-review.json)、[CI105 Root](evidence/v38/ci105-1f8-root-review.json)、[CI106 Root](evidence/v38/ci106-1f8-root-review.json)、[Native独审](evidence/v38/ci106-1f8-native-peer.json)、[完整有序ID](evidence/v38/ci106-1f8-native-ids.json)

### 计数与冷启动边界

Source比原969个打印ID增加八个、没有移除：两项派发前预算、五项证书导出、一项紧凑参考写入。ID集合相同不等于正文相同。Native三项结果在下一行docstring后出现，正确接回后才是1,638／1,515。103个ID重复一次、10个ID重复两次，共123次重复观察；不报告为1,638个独立native入口。

同次cold为11/11；B1=B2=B3为`42a041509bf4c692912e24ff21ed8fb2ad8cf6051ab38de39b9f67369193b28d`。修改源M1为`f459d3a3dec5271d1bb4caa59f2127edaec588b8586def7a9324f3e36145bcaf`，M2=M3为`7b795907c45ab1d33cd04152df33db9ecaef507a85df9e90bd0ea4d942dfc232`。language1,242/1,242与keyword5,163 nested checks分列；keyword五个外层检查均true，不与unittest或caller汇总反复相加。

Native artifact16848048523为1,140,938,160 B，摘要`f27ac4667ab91482251a597783fad2a92cbeb5af6d7f24c8e766b43157f12701`；keyword16844159665为67,172,271 B，摘要`daa3edcb3556a6c70896019eb0b6e64c089a2784d8105add5888e944c46dad66`。二者正文尚未读。Native压缩原件的一次现有下载工具调用返回Action failed／UNKNOWN，没有file reference或正文；不推断文件过大、过期或其他根因，也不重复同一请求冒充新结果。[实际下载尝试](evidence/v38/ci106-native-artifact-download-attempt.json)

因此本节确认原日志中的通过结果，不把它改写为每个cold／image／owner产物均已独立检查。新cold成功不证明紧凑JSON单独造成提速，也不改变旧97750的180秒超时。

### 真实 Core／mapping／Lean 已连接

Formal ZIP16844229420已完整下载：5,615,243 B，SHA256`52421561834df6c8eda6078757e8f6bb92679b861ab9432dc41417faa767dfe4`。1,315成员全部CRC通过，十份选定原Core、mapping、正负Lean、资格与支持清单已逐件保存。实际输入1,017 B、canonical Core745 B，四条add/lit17/add/sub指令与返回寄存器5一致；15项生产源pin均接合1f8。[原输入](evidence/v38/ci104-selected-originals/source.core.hepta)、[canonical Core](evidence/v38/ci104-selected-originals/program.core.hepta)、[mapping](evidence/v38/ci104-selected-originals/instruction-map.json)、[positive Lean](evidence/v38/ci104-selected-originals/positive.lean)、[实际资格](evidence/v38/ci104-selected-originals/qualification.json)

新四结论为`actual_certificate_checked`、`actual_export_matches_certificate`、`actual_export_matches_ssa`、`actual_ssa_meets_fixed_specification`。positive实际exit0、stderr为空，旧两项与新四项依赖无sorryAx；允许依赖有propext、Quot.sound及适用结论的Classical.choice。两个实际Core变异分别改首次add为sub、直接返回首参数，各exit1、精确一个未解目标；旧规格与新规格结论留下预期失败诊断，其他三个新连接仍不含sorryAx。失败未算成已证明。

这证明固定受限程序的实际导出连接与任意两u32输入的模型结论。三次六项依赖是18项观察／6个名字，不能算18个独立定理。Python exporter、机器编码、ELF解释器、ABI、OS及全Core仍未由此证明；资格中的native/refinement仍false。777个olean加3共享库构成780项支持清单；清单核验不等于重新读取全部运行器二进制。

### 最终机器字节第六查询仍待实际执行

后续五路径作者包从规范化Core的实际mapping导出结构化register certificate，连接实际对象与最终ELF的符号机器语义。原公开SafeCore签名、26个普通报告键、原五查询表达式/顺序/期望保留。新增第六查询在同一期限检查机器abort或返回值不等于证书寄存器解释；unknown、过期、源漂移或缺行都拒绝。[完整作者包](evidence/v38/selected-machine-formal-author-bundle.json)、[独立静态审阅](evidence/v38/selected-machine-formal-peer.json)

新SMT类使用真实emitter、compiler、GNU ld与Z3，保留text/object/final image、链接命令和原查询/结果；正例要求sat随后五个unsat。字节负例只改对象与最终text中的同一个add opcode，要求原第五查询SAT并保留反例，再拒绝；第六查询明确不执行。该image没有加载、执行或获得执行权。新五路径方法尚未在最终合流提交执行，旧Formal152和Source6不能替代。

旧三路径Source6首次constructor profile错误保留；修正后六方法实际通过。Root核公共正文与原件pin关系，独立peer曾读取私有原件；这只是包装器及拒绝控制，solver/native使用mock。[Source6 Root](evidence/v38/selected-machine-source6-root-review.json)、[R1](evidence/v38/selected-machine-source6-r1-capsule.json)、[R2](evidence/v38/selected-machine-source6-r2-capsule.json)

### Runtime 新提交及 Source5 的真实范围

[adfc83b](https://github.com/TrillionniumFoundation/hepta-runtime/commit/adfc83befbde4598ca7b1fef492f8ac7b7470304)唯一父1073，真实tree`9895cfc49d0b51fce0074393d2d9f558279bb24e`，全部9,758叶回读一致。原20步骤保留顺序、18个完整步骤对象不变；另外两个仅扩展outcomes和artifact，再新增四v2-owner准备与compiler-source场景。原45分钟job、每compiler子进程20秒、四owner180+3秒与post30秒不变。[发布回执](evidence/v38/runtime-adfc83-compiler-mcp-publication.json)、[Root](evidence/v38/runtime-compiler-source-r2-root-review.json)

新场景绑定同一cold B3、四份v2 graph/object/frontend/linker manifests、完整125函数输入；candidate/verify/emit原请求在transport重启后检查复用，原artifact、worker回执、源identity、失败取消等待与清理保留。该profile的refinement/evaluate/adopt/rollback仍拒绝，compile-only不等于f0执行、RWW authority或full bootstrap。[自身Rust](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49478581509)和[共同MCP](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49478581576)已触发，本节尚无终态。

首次Source5新负控误写`typed_workspace_profile`，5进入／4通过／1失败，正常exit1而非timeout。R2只修为真实`typed_scalar_workspace_profile`；生产harness/workflow不变，同五方法5/5、零skip、exit0。Root核所有公共正文、before/after、stream原pin、方法/plan/supervisor；peer全文读取两个私有ZIP全部45份命名原件。公共投影不冒作原件，部分argv仍保留标准解释器路径。[R1](evidence/v38/runtime-compiler-source5-r1-capsule.json)、[R2](evidence/v38/runtime-compiler-source5-r2-capsule.json)、[独立peer](evidence/v38/runtime-compiler-source5-peer.json)

三处修改不在373个正式REA输入内，family、ledger与producer输入保持。既有新提交Rust工作流将运行15项catalog、29项ledger与官方check-mapping，common运行完整harness Source模块；因此无需新Source44载体或手改生成哈希。仍须读取新SHA的实际44个ID、零skip和check-mapping，不转用旧CI102。[覆盖分析](evidence/v38/runtime-zero-projection-coverage.json)

### 主线与最终生成

最新实际读到main为a860309。五显式build profiles、CLI assembly/JSON入口、最终预算撤回及campaign replay，与1f8派发前预算、证书和紧凑JSON合流。05ced静态候选3,444叶／93,952,459 B，14路径30hunks加32个main原文档叶；五处时钟仅补同值100ns读数，原断言和两个预派发控制保留。163个Source选择器为两父集合的并集，与局部names tuple计数区分。[合流审阅](evidence/v38/main-a860-merge-review.md)、[作者包](evidence/v38/main-a860-merge-bundle.json)、[machine兼容审阅](evidence/v38/selected-machine-main-compat-peer.json)

最终合流还需组合五路径machine包，保留共享hia-core selector；SUPPORT明确stale，必须由原官方两轮生成更新。历史f9d700／70ff配对workflow不改作新资格。新提交需自己的Source／Formal／Native及同次Lean／machine原件连接。当前台账106作业／107次原端点尝试，下一序号107；未知终态作业不重启为“第一次”。[检查点](evidence/v38/root-checkpoint-v54.json)

## 11.18 R52：已发布修复、实际机器证据与自托管边界

本节更新 11.17 的历史快照。实际 Hepta 合流 [4d3](https://github.com/TrillionniumFoundation/Hepta/commit/4d3e67afd390eef77a48da6e2dd1428a1def8e0a) 依序合入 1f8 与 main a860；3,446 叶、35 新增、15 修改、0 删除，Source selector 为 164。它的 Formal 154 个唯一测试全部通过，Source 与 Native 因旧 SUPPORT 前置拒绝。现已完成官方两轮生成并发布唯一子提交 [b602](https://github.com/TrillionniumFoundation/Hepta/commit/b6020051d146601d8ba2a270f9d0f76c0331ec47)。新提交只更新 SUPPORT，完整树为 `2ae3add5a324e44976ffabbcd09109ee20fa765f`，3,446 叶、93,996,115 B；全部实际叶、父和非强制 ref 更新均已读回。[发布](evidence/v38/hepta-b602-publication.json)

### 官方生成已完成，源门仍按实际提交判定

CI111 固定 c315 控制器与 4d3 完整源码。两轮每轮 catalog、journal、coverage、support、check 五条正式命令均 exit0；二十条 stdout/stderr 全文闭合。原 64 个必需名称、31 个不同 body、3,624,400 B 完整读回；两轮、after-generation 与 final 全图逐字相同。五份输出两轮及 final 字节一致，唯一变化是 SUPPORT：12 项 SHA 更新、4 项新增、无删除；1,206 条来源全部对应最终源，其余 claims 和权限字段不变。522,325 B 的整份 catalog 保持原字节。

Root 的 1,350 项与独立 peer 的 1,538 项数据检查分别完成；后者额外核更细的命令、图和产物关系，不能将两个数字相加作为产品测试数。方法记录 19.025848286 秒，只指该生成方法，不是原生编译、端到端产品或性能比较。原 600 秒总期限、60+3 单命令和 post30、流／文件边界保持；cleanup 只覆盖原进程组和 leader，不升级为 ECHILD 或所有逃逸后代排除。

[生成原日志](evidence/v38/ci111-c315-original.log.txt)、[Root](evidence/v38/ci111-c315-root-review.json)、[独立复核](evidence/v38/ci111-c315-peer-review.json)

b602 自身 Source job 152365255472、Native job 152365255930仍排队；Formal job152365254928/run49493382424已完成success，15个实际步骤全部成功。CI113原日志完整读回：7／114／21／12四组，共154个唯一方法，全PASS、零skip。另有114个抽象模型定理、14项register与16项initialization以及3个loaded cases的各自摘要，分别列证，不与154测试相加。新artifact16859547857仅核日志上传元数据（5,681,837 B、1,363件、SHA09ce427d…），尚未读取ZIP正文；下节4d3的58件完整原件不冒作本次新artifact已读。[CI113原日志](evidence/v38/ci113-b602-original.log.txt)、[Root](evidence/v38/ci113-b602-root-review.json)、[peer](evidence/v38/ci113-b602-peer-review.json)CI109/110 的失败不被后继生成改写；它们分别在129与64个前置测试后失败。Native 的 cold_replay 在首句支持合同核验即拒绝，尚未启动此次 cold owner；这不是新的180秒超时。1f8历史三门通过仍只限其原来源。[旧共同首因](evidence/v38/ci109-ci110-4d3-peer.json)

### 同次 Lean、实际 certificate 与最终 ELF 模型已接合

CI108 Formal ZIP 5,678,443 B，SHA256 `30b7ed1780a4bfb0ee6dd47e71fa5b1349122a47705b077a1887f51b8ebfd741`。Root完整核压缩字节及1,363成员CRC；选定10+48件共386,159 B的全部正文逐件检查。独立审阅者先从同一ZIP读取这58件，再与Root保留正文逐字比较；未把其余1,305件读成本侧语义证据。

15项selected、16项bridge、50项machine及一项测试来源接到4d3全图。原Core、canonical Core、mapping、positive Lean在两前缀逐字相等；实际程序四条add/lit17/add/sub与return5由Core和mapping独立核得。三份Lean输入按实际程序与固定proof源逐字重建：正例exit0、两Core负例各exit1。原两项加新增四桥的六份依赖报告分别核对；正例没有sorryAx，负例固定规格失败保留原诊断。

同次build真实使用direct emitter、compiler和GNU ld，object 1,088 B、ELF 13,728 B、text 293 B。六份正查询及六份终态原文为sat后五个unsat；字节负例五份查询为sat、unsat、unsat、unsat、sat，随后拒绝，第六义务未到达。全部11份SMT及11份terminal、原result-index与report字段一致，共享15,000ms期限保持。

object仅file offset138、最终ELF仅offset4202将01改29；其他字节完全相同。指令由48 01 c8改48 29 c8，指令起点text73，实际opcode为text74。链接的另外两处位移字段单独核对。真实反例ABI输入0与1073741824，模2^32加法返回1073741824，变更式返回3221225472。大整数initial_rsp以精确十进制字符串9223372036854775816保留，不经JavaScript浮点改写。

这完成同一次实际Core→certificate→Lean结果和certificate→SMT→最终ELF解码模型的证据连接。回执中Lean kernel result consumption、Python checker soundness、完整ISA refinement、loaded image、native execution、execution authority仍为false。模型／exporter、Z3、Lean kernel、caller、loader与系统假设未消失，不将该固定scalar实例推广到全Core、所有机器计划、ARM、并发或side-channel。

[58件完整原件束](evidence/v38/ci108-selected-originals-capsule.json)、[Root316项内容复核](evidence/v38/ci108-selected-root-review.json)、[独立审阅](evidence/v38/ci108-selected-peer-review.md)、[readset与连接](evidence/v38/ci108-selected-peer-readset.json)

### compiler-source 的实际错误与最小修复

CI107共同MCP原有143个前置测试、default／Typed和Resource场景以及四个v2 owner准备均通过；新增compiler-source场景HOLD、exit1。Root与作者完整读取同次22,294,750 B report，实际首因已确认：1,161,321字符／字节的完整workspace被送进最大65,536字符的utf8分支；客户端jsonschema在workspace intent落盘及派发前抛ValidationError。先前43个compiler调用均完成，candidate／verify／emit均未进入。不是运行中workspace的未知终态。

三路径修复将完整workspace写入已有管理员inputs根，用原path接口携带实际SHA和精确max_bytes。原文独占0600创建、根0700、owner/nlink/FD/路径身份均检查；capture后核实际返回的完整SHA、字节长度和两项false权限字段。原input/provenance、十二份producer原件、原candidate/verify/emit重放以及失败保全逻辑保留。原文本上限、8MiB path上限、60秒context、20秒compiler子进程与其他预算未扩大。

修复已实际发布为 Runtime [a4b8](https://github.com/TrillionniumFoundation/hepta-runtime/commit/a4b8afc537fa7eaa1789d4469a9053d887819711)，唯一父adfc，tree a39bb0d1c7bcc09275aed1772a12b001f4a9739a；9,758叶／408,560,955 B。三路径六个补丁块严格正逆、实际所有叶、父与非强制ref均已读回，其他9,755叶不变。新四项Source覆盖大输入路径、已有文件／符号链接拒绝、owner/mode/nlink、变更及伪造回执；既有198个test函数正文全部保留。[发布](evidence/v38/runtime-a4b8-publication.json)、[Root审阅](evidence/v38/runtime-path-root-review.json)

Source9已在真实Python3.12.16／jsonschema4.26.0中一次有界方法完成：原五项与新增四项，9个唯一方法／9通过／零skip。独立子阶段使用CI107留下的完整1,161,321 B workspace，经实际catalog：旧utf8分支按65,536字符界拒绝，新path分支schema通过；recording client实际读取并逐字核同完整输入，非MCP、admission、Native或采纳运行。原workspace与合成同尺寸fixture分别列证，不混淆。

Root完整核私有归档42个成员的CRC和41个原件pin，再独立完成68项内容检查；peer另读同一原件并核同。公共capsule保留41个逻辑记录，其中28份原字节与13份明确投影；32个body描述中28inline、4external reference，四份引用原文另从原件取得，不能称32inline。方法1.79280628700144秒仅是这次Source/data方法，不是产品吞吐。保留600总界、每child30+3、post30和每流4MiB；清理只覆盖原进程组与leader，不升级为ECHILD或逃逸后代排除。[Source9原件束](evidence/v38/runtime-path-source9-public-capsule.json)、[Root](evidence/v38/runtime-path-source9-root-review.json)、[peer](evidence/v38/runtime-path-source9-peer-review.json)

a4b8的唯一common HEPTA_SOURCE_SHA已改为b602：33关键源和整份catalog逐字保持，新SUPPORT的1206项加自身形成动态1207项authority；现有流程会重新取得fresh cold、四owner、worker/backend身份。新common run49497863004/job152380452747与Rust run49497863122/job152380453879目前排队。流程没有复用旧1f8的B3或实际成功资格。[错误投影](evidence/v38/ci107-actual-error-projection.json)、[Root完整report核对](evidence/v38/ci107-actual-report-root-review.json)、[path与新配对独审](evidence/v38/runtime-workspace-path-peer.json)

### adfc 自身 Rust 已通过；计数与能力边界保留

CI112实际run49478581509/job152316144819，来源adfc/tree9895cfc49d0b51fce0074393d2d9f558279bb24e，30个实际步骤全部success。原日志1,367,549 B完整封存、Root与peer分别读取，未重复请求原端点。

两模式nextest分别2,879 PASS／46skip和2,834 PASS／34skip；合为5,713次PASS观察，按binary＋ID去重2,881项。34个Python终态组共952次观察，951PASS／1skip。742个不同打印ID中有29项LedgerIntegrity在直接运行和discover时分别带__main__和模块名前缀，因此规范化后713个具名ID；另210次dot输出含209PASS、1skip，不能拼称952唯一测试。skip来自search_worker_tests的17项组，具体方法／原因未打印。

15项catalog与29项ledger控制全部实际打印通过；正式check-mapping保持18families、229OPEN／0qualified、187absent／23partial／19related、37native interfaces、raw NOT_REVERIFIED。mapping PASS并非229工具全部等价。release build、JavaScript cancellation、静态ZIP与stderr backpressure步骤成功；三份artifact只核原日志中的名称、大小、ID、digest，未下载内容，ZIP静态检查也不是APK签名验收。旧adfc通过不能转授新a4b8。[原日志](evidence/v38/ci112-adfc-original.log.txt)、[Root](evidence/v38/ci112-adfc-root-review.json)、[独立复核](evidence/v38/ci112-adfc-peer-review.json)

### 最新 main 与首次 Agent CLI 观察

Hepta最新观察main为9821f0f6e07612eab26e564580aa465ecda02eb0，唯一父a860；完整tree为dc01ef4df64fbfcb7720aadc1ea9c92751d9b4f2，3,409叶／93,097,897 B。独立审阅者重建两份非截断全树，40条delta均为docs，3修改37新增0删除；与b602的1,206项SUPPORT来源无交集。Root将全部40行逐一接实际commit元数据与authority。文档所述keyword实现仍在Hepta PR1311与Runtime PR472的独立候选中，没有通过docs提交合入main；不为此次纯文档增量改动b602的正在排队门。[main Root](evidence/v38/main9821-root-review.json)、[完整独立审阅](evidence/v38/main9821-fresh-agent-peer.md)

新增Agent试用严格固定历史b32/tree70686b9781897c19a05ca4617e63111f2b674a88。独立审阅者取得256,300 B原始tar.xz并核全153普通成员的长度与SHA，共1,158,551 B内容，无symlink/hardlink；读全部15套命令/请求/owner/结果/流、两错误稿与最终稿、四对象及独立C caller原件。原input manifest的3,376叶可重建actual b32 tree；这不等于本次又逐字读取3,376份产品源码。

一名新对话参与者的15次CLI命令为8次发现/help、3次verify、4次build，13次rc0、2次rc2；两个格式拒绝和修正真实保留。wrapper只转发到固定hosted CLI，未嵌入成功程序。最终同一单函数u32 Core产生Linux x64 ELF1024 B、Linux ARM ELF1088 B、Mac ARM Mach-O518 B、Android ARM ELF856 B。四对象原文、receipt与target/profile接合，三个ARM对象未执行。

控制者随后两条独立owned命令以C caller链接原HIA x64对象并运行12边界＋4,096确定性输入，共4,108例PASS；它们不属于参与者15命令，all_u32_inputs_exhausted仍false。两次格式修正支持一次发现和学习观察；“无继承对话／限制非CLI阅读”仍属程序性设置，未证明OS隔离或排除预训练，也无完整模型交互、token／费用记录。15是CLI命令数，不是模型轮数或学习成本；这不是新b602/a4b8 MCP、keyword producer、ARM设备或全Core资格。

Runtime最新main为7616e33b9aab8deca1caa2182f1902400822f2bd，父70ff与2e090；仅audited workflow一处旧Hepta pin与MCP文档27行增加。其固定19a／330,970 B catalog是另一历史路线。本审计分支common固定b602／522,325 B catalog，audited旧路线仍固定f633。两份实际after正文与本分支当前正文全读并核pin，没有用main较短workflow覆盖已扩展版本，也不借其cold结果签新配对。[两路径Root复核](evidence/v38/runtime-main7616-root-review.json)

### 对用户目标的架构判断

[职责矩阵](../HIA_RESPONSIBILITY_MATRIX_A6095_ZH.md)区分11项责任，HIA的语言独立性不要求其当前assembler必须先由HIA写成。现有Python宿主实现、Rust Runtime和HIA原生组件需要分别列账。B1=B2=B3只覆盖那次指定源、seed、输入及边界；固定f0的125函数历史输入也不是整个活跃Core后端。

[Agent指南](../HIA_AGENT_STARTUP_A6095_ZH.md)列出11工具、required keys、真实MCP启动argv、两个分页协议及输入上限。入口应让Agent先读manifest/schema/grammar/examples/profile，再产生候选并使用实际收据；现有b32有一次有限CLI首次使用观察；它与脚本演示及新的MCP配对分别列证，不能扩大为一般化自主学习或成本优势。直接机器后端提供生成执行产物的能力，MCP提供受约束发现与操作入口，两者各负其责。

[优化源码说明](../HIA_OPTIMIZATION_AND_PERFORMANCE_A6095_ZH.md)核当前18个完整来源：默认stack slots、显式register-plan、块内常量提案、模块验证、受限call/loop、LLVM-O3及特定SSE2、历史PGO/LTO与后台候选均分别标明。默认direct没有自动全程序盈利优化管线，但仓库确有其他优化路线。Agent/NDU可以主导算法、布局、特化及计划搜索，确定性后端仍须正确实施类型、ABI、分配、编码与relocation。

[自托管边界](../HIA_SELFHOST_FRONTIER_A6095_ZH.md)逐项列出公共输入与准入、composite/nominal lowering、代码生成、当前compiler覆盖、workspace pipeline、Agent持久化及平台安装的宿主责任。SUPPORT的native_retirement_state是foreign资源释放状态，不是宿主语言退役开关。现有raw workspace→policy→完整primitive admission→frontend→bounded compiler路线已存在，但工具入口还需有界读流、稳定FD、绝对期限和发布回读才能提升为支持的公开入口；不能只改脚本名宣称全Core完成。

[平台矩阵](../HIA_PLATFORM_MATRIX_A6095_ZH.md)列五个显式backend/profile及LAN设备条件。Mac/Android目前公共输入是有限标量v8，三个ARMproducer均只交付对象；历史设备记录与新b32四对象试用单列。五profile不包括Windows PE/COFF＋Win64，也不授予手机GPU/NPU驱动或执行权限。

宏观Source53完整通过，固定28文件／27实际loaded modules；两项派发前预算和五项clock controls保留。它支持控制逻辑，不是净收益实测。[Root](evidence/v38/macro-source53-root-review.json)、[公共原件](evidence/v38/macro-source53-public-capsule.json)

完整成本应为推理、候选生成、证明、构建、测量、失败重试与N次实际执行之和。仅当每次执行收益为正、且累积收益超过这些前置及运维成本，才能称净优化；未知模型成本保持null。对更高安全性的目标，应以明确功能／资源／并发性质与可信基础比较Rust及其验证工具，不能以语言名称推出绝对优越。跨平台目标则需逐ISA、ABI、OS、runtime与driver验收；同源、多种二进制、LAN分发和手机GPU/NPU分别列条件。

## 11.19 R53：当前执行结果、源码入口与实际设备观察

### 已完成的结果及相互边界

| 固定来源与工作 | 这轮取得的实际结果 | 资格边界 |
|---|---|---|
| Hepta b602 Source / CI115 | 15组、1,027个唯一方法PASS、0skip；其中宏观87项包含原53项 | Formal154另有原件；Native仍独立跟踪。 |
| Runtime a4b8共同门 / CI114 | Source128、构建及language1,242/1,242通过；cold在180.186452785秒超时，完整清理成立 | cold总资格6/11；默认MCP HOLD，后续Typed/Resource/v2/compiler-source均未执行。 |
| R2 pipeline修复 / 5be8 | 60文件闭包的专项Source9实际PASS | process/authority受控观察；不是真实Native或全Core自托管。 |
| R2正式派生 / CI116、8862 | 两轮各五条原生成命令全部exit0，64个命名记录完整；两轮五产物相同，仅SUPPORT两份源码SHA改变 | 正式生成不替代Source、Native、MCP；之后376的四份源码需要再生成。 |
| 复制组合 / 376dcc | 完整observer9＋archive15一次实际PASS，共24项、0skip；六个实际源文件、五个加载模块、工具/控制前后相同 | 3,440个未物化叶只属于来源图；没有新Native/cold或提速结论。 |
| Runtime a4b8自身Rust / CI117 | 30项实际步骤全success；两组nextest2,879/2,834 PASS，合计5,713次、2,881个唯一(binary,id) | 两组46/34个skip仅原summary；不改写CI114失败，不授予安装服务资格。 |

[CI115原日志](evidence/v38/ci115-b602-source-original.log.txt)、[CI115复核](evidence/v38/ci115-b602-source-root-review.json)、[CI114原件](evidence/v38/ci114-actual-originals-capsule.json)、[CI114独审](evidence/v38/ci114-actual-peer-review.json)、[R2修复](evidence/v38/pipeline-r2-root-review.json)、[CI116生成](evidence/v38/ci116-r2-generation-root-review.json)、[CI116发布](evidence/v38/ci116-r2-generation-publication.json)、[Source24](evidence/v38/combined-copy-source24-capsule.json)、[Source24独审连接](evidence/v38/combined-copy-source24-root-peer-join.json)、[376发布](evidence/v38/combined-copy-publication.json)、[CI117](evidence/v38/ci117-a4b8-rust-root-review.json)。

CI114的六个generation都已实际返回，B1=B2=B3完整字节相同；这仍不等于完整cold通过。38个阶段中36份返回报告共4,962个布尔检查为真，而阶段索引只有33份完成封存。原资格文件未生成；四个依据缺失而不成立的资格条件不是四个已确认实现错误。原180秒、两个worker、完整oracle及fresh execution要求保持。

CI117 Python为34组952次观察：951 PASS、1skip。742条打印ID中有29条同一LedgerIntegrity方法的直接运行/发现别名，规范化具名集合为713；210条dot-only观察没有完整原ID，不能虚构全局unique。独审另外对202条具名`__main__`按原单文件命令规范化，Root逐命令核对；这是命名策略差异，原ID/行号/结果与713计数相同。三个artifact只读原日志元数据，没有下载其正文。[CI117完整计数](evidence/v38/ci117-a4b8-test-accounting.json)、[独审及逐原ID连接](evidence/v38/ci117-a4b8-root-peer-join.json)。

### 新公开源码入口已实现，当前仍需执行资格

九路径组合候选Git对象为 `a246515e7557c0f7610ddcd3c790cef57e717e80`，sole parent376dcc；真tree `43a870c4f6eb62d0c451fbea264f786530357fe4`，3,449文件、94,108,123 B。Root已回读实际Git完整树并逐path/mode/size/blob核对。当前文档快照尚未移动代码分支；SUPPORT保持原件，明确待正式生成。[候选索引](evidence/v38/complete-source-candidate-index.json)、[完整before/after](evidence/v38/complete-source-candidate-bundle.json)、[全来源图](evidence/v38/complete-source-candidate-map.json)、[严格九路径/21hunks补丁](evidence/v38/complete-source-candidate.patch)。

`hepta.hia_core_api.build_core_pipeline_object`只接受显式source-export的primitive-v8 Core和Linux x86-64 object目标。实际hosted verifier准入后，全部函数、私有/不可达函数及调用保持，原exports移入一个无外部imports的workspace。显式exports由原属性原样返回；不存在把显式导出静默过滤掉的行为。原生四阶段pipeline仍独立执行自己的Core准入和容量限制。

公开函数在lazy import之前起算同一有限、至多20秒的绝对期限。调用者独立给出完整manifest SHA，已加载模块必须位于同一源码根并属于注册来源；保留有界同FD读取、密封可执行描述符、原有界进程收据。发布前核完整stdin/stdout哈希与字节计数、EOF、空stderr、exit0、leader reap及精确ELF exports/imports。两输出失败回撤、最终关闭和首因保留。实际返回对象不加载或执行。[Root范围核对](evidence/v38/complete-source-candidate-root-review.json)、[公开入口独审](evidence/v38/public-pipeline-static-peer-review.json)。

这仍是受信Python进程中的来源观察，不能声称内存字节码证明、任意同UID并发抵抗、所有后代ECHILD、两文件崩溃原子性或全编译器语义证明。原五个build profiles、CLI/Agent/Rust选择器没有扩展；新API不是第六个profile，也不是安装或MCP迁移完成。

另合入上游58062对应的四处child文件I/O调用优化：正常私有POSIX绝对字符串避免导入Path，其他路径类型和归一化仍调用原Path；二进制buffer验证在创建/截断文件之前。逆换四处调用后完整旧main逐字恢复，旧测试全部保留；只新增五项Source控制和其显式选择器。该改动不影响CI114的4,823个native-observer旁路调用，不能把那些数据量算作本改动提速。[child独审](evidence/v38/child-io-static-peer-review.json)、[最终组合独审](evidence/v38/complete-source-candidate-peer-review.json)。

新增九项公开Source与五项child Source合计14项，实际执行尚在准备；Native1另外要求同源cold，实际调用原四阶段builder和新API并保留完整对象/收据，不能由mock Source代签。原八项pipeline Native正文未改。Runtime主线7a32775相对7616仅改历史Hepta pin与文档两路径；该另一来源的142.935秒cold不是当前组合的结果。[两路径原文核对](evidence/v38/runtime-main7a-source-pin-review.json)。

### Agent发现、平台和手机

现有安装服务实际完成`h_hia_describe`及按服务器引用读取manifest/backend/compiler/target，合同声明Linux x86-64、SysV AMD64、primitive-v1–v8 direct对象、非自托管、不用外部assembler/LLVM/隐式profitability optimizer。其catalog/worker/backend身份尚未与当前审计分支完整接合，这只证明发现资源实际可读，没有新增candidate/verify/emit/evaluate/adopt或部署结果。[只读观察](evidence/v38/installed-mcp-and-lan-readonly-observation.json)。

本轮硬件实际读到AI MAX、desktop、pocket4为Linux x86_64，Mac为Darwin arm64/Apple M5；ROG读取失败。随后按实际USB授权设备列表读取Motorola XT2551-3的八项getprop，设备报告Android16/API36、arm64-v8a、QTI SM8750；原两任务exit0且完整EOF/空stderr。公开投影省略serial/私有地址，没有启动App、安装HIA或执行新HIA目标。[手机补充](evidence/v38/attached-android-readonly-observation.json)。

这给出逐设备验证的实际起点，不代表有限对象生成已经完成Mac/Android装载、JNI/Bionic/App或GPU/NPU适配。/dev/accel可见也不是HIA后端支持。最新职责和路线分别见[平台矩阵](../HIA_PLATFORM_MATRIX_A6095_ZH.md)、[Agent指南](../HIA_AGENT_STARTUP_A6095_ZH.md)、[自举缺口](../HIA_SELFHOST_FRONTIER_A6095_ZH.md)、[优化与性能](../HIA_OPTIMIZATION_AND_PERFORMANCE_A6095_ZH.md)。


## 11.20 R54：实际生成、Source失败与三种目标文件

37fa在b370上只改5条路径：四份CI122实际生成产物，以及Source workflow的两类进程隔离。全部3,454文件/94,330,234 B、唯一父提交、完整Git树和非强制ref回读已核；它是待自身资格的作者后继。Runtime948397已发布两份provider/test源文件，完成原工具实际格式化及独立静态审阅；嵌入目录、family/REA、Rust、真实新profile stdio MCP和安装服务迁移分别未取得新资格。[发布](evidence/v38/hepta-source-isolation-generated-publication.json)、[Runtime静态审阅](evidence/v38/mcp-runtime-integration-peer-review.json)

内层公开Core pipeline及child I/O的Source14，首轮13通过/1失败，修正了测试在冻结源码后迟延导入依赖的构造顺序，第二轮14/14通过。生产守卫未改；86份冻结源文件、73个加载模块以及前后控制/工具身份已接合。CI119两轮共10条正式生成命令全部0，五产物与完整来源图逐字一致，实际SUPPORT已发布86b。[Source14原件](evidence/v38/complete-source14-r2-capsule.json)、[Root](evidence/v38/complete-source14-r2-root-review.json)、[CI119 Root](evidence/v38/ci119-generation-root-review.json)

历史b602自身Native的CI118已完整核读：95步骤成功，67组1,638次PASS观察/1,515唯一打印ID，零skip/error，cold日志11/11且B1=B2=B3。Native和keyword大artifact目前仅核日志元数据，正文未下载；该旧门不覆盖37fa。[Native Root](evidence/v38/ci118-b602-native-root-review.json)、[独审接合](evidence/v38/ci118-b602-native-root-peer-join.json)

86b自身CI120 Formal的4组7+114+21+12方法，共154唯一ID全ok、零skip。114项抽象模型定理、register_safety的14定理/272 VM、初始化16定理以及3项loaded检查按各自范围记录；不能把其中某个native_cases=0扩展为整项Formal没有加载执行。1,363文件/5,684,291 B artifact仍仅是日志元数据，未读取其单独证明或机器正文。[Formal Root](evidence/v38/ci120-86b-formal-root-review.json)、[独审接合](evidence/v38/ci120-86b-formal-root-peer-join.json)

86b自己的组合Source在CI121失败：15组共1,051个唯一方法，1,046个ok；5个方法产生13条错误记录（3条直接错误、10条subtest错误），主组817项用时848.046秒。首因已由源码和原日志接合：loadTestsFromNames预先导入公共completion测试，正常的tools.provider_adapter namespace package没有具体__file__，与完整pipeline的封闭来源要求冲突。37fa将公开Source9和Agent Source8分别移入原gate的独立进程，所有Source selector及整个Native job保持；生产守卫和测试正文未改。修复自己的实际结果仍待取得。[失败原日志](evidence/v38/ci121-86b-source-original.log.txt)、[Root计数](evidence/v38/ci121-86b-source-root-review.json)、[因果与修复](evidence/v38/ci121-source-isolation-review.json)

新接线的CI122已完成两轮、共10条正式生成命令，全部exit0；5份产物在两轮与最终回读中逐字一致，原11项工具顺序、名称及全部输入schema保持。随后Source8在原120秒期限超时：前5方法ok，第6进入后没有终态，最后2项未进入；不能由最后打印位置判为死锁，也不能把结果中的source_tests=0解释为未运行任何测试。原清理50.21毫秒并回收leader；独立source-final完整，专门的source-after-tests记录缺失照实保留。4份实际变更产物已进入37fa；同源观察载体7acbb已发布，保留原预算与完整8项，并增加分段耗时和调用栈，结果待取得。[原日志](evidence/v38/ci122-source8-original.log.txt)、[Root完整接合](evidence/v38/ci122-source8-root-review.json)、[实际部分stderr](evidence/v38/ci122-source8.stderr.txt)

CI123对Runtime adc915／Hepta86的联合门已取得取消终态与完整原日志：冷启动11/11及B1=B2=B3、语言覆盖1,242项、默认＋Typed MCP的15项报告检查、Resource MCP的41项报告检查分别打印PASS；5组147个具名Source/控制测试均ok，四个v2 owner准备也完成。固定f0 compile-only场景随后被取消，整项仍为CANCELLED，不能转授新37fa／948资格。完整169,184,756 B artifact已经下载并核SHA；其中固定编译器报告为STARTED，保留三操作、重放及后续原件分页，仍缺最终成功与收尾验收。下一步定位原件读取成本，原45分钟及cold180＋3预算保持。[原日志](evidence/v38/ci123-adc86-common-original.log.txt)、[Root日志范围复核](evidence/v38/ci123-adc86-common-root-review.json)

新source-pipeline保持六项管理员配置和11项工具入参，连接真实Core准入、原件保管、candidate/verify/emit及重启重放。Source控制只替代进程执行边缘；真实MCP必须使用同源cold和完整manifest，固定profile、原权限、请求归属及对象输出合同。前五Source方法通过不等同于stdio、安装或目标执行。[Agent接线](evidence/v38/mcp-pipeline-integration-peer-review.json)、[实际完整目录生成](evidence/v38/ci122-source8-root-review.json)

后继R2复用已核验的固定源码，在独立的小控制目录中实际完成三个目标：Linux x64 ELF 1,024 B、macOS ARM64 Mach-O 524 B、Android ARM64 ELF 864 B，三个子进程及原outer均exit0。Root与独立审阅分别核对完整二进制、59个逻辑记录/31份正文、8份260文件来源快照、83个已加载模块，以及控制/Python前后身份；两个ARM对象的172 B文本相同，格式与符号约定不同。Linux精确保留abort导入，两ARM无未定义符号。原R1 HOLD及旧复制准备UNKNOWN保留，未知任务没有重启。桌面后续C阶段已完成一次链接和一次8输入调用：完整144 B stdout与Root独立BigInt oracle一致，stderr空，原outer与目标均exit0；16,344 B PIE前后逐字一致。Root另读全部45名字/34正文及9份原transport响应，并将247 B HIA文本接合到最终PIE：239字节不变，两处共8字节PLT32重定位逐项算符号地址。260源文件、16项工具、4份前后快照与4个加载模块身份一致，原同一120秒case实际15.849秒，含编排与回读，不作性能成绩。该有限桌面ABI结果不覆盖Mac/Android执行、JNI/App或全部输入安全。[C完整原件](evidence/v38/lan-desktop-c-capsule.json)、[C Root复核](evidence/v38/lan-desktop-c-root-review.json)[R2完整原件](evidence/v38/lan-desktop-r2-capsule.json)、[Root](evidence/v38/lan-desktop-r2-root-review.json)、[独审](evidence/v38/lan-desktop-r2-peer-review.json)、[C阶段准入](evidence/v38/lan-desktop-c-root-admission.json)

## 11.21 R55：实际生成、验证接缝与Mac运行

| 对象 | 已取得的实际结果 | 资格边界 |
|---|---|---|
| Agent完整pipeline Source8 | CI129原8方法全部通过、零skip；84.487秒，原120秒上限保持；10条正式生成命令均exit0 | 不是当前配对真实MCP或全Core自托管 |
| Hepta7e741 Formal | CI130四组7＋114＋21＋12，共154个唯一方法通过、零skip | 114项抽象定理、14寄存器定理/272VM等分别记录，不等于全机器安全 |
| Hepta e8b Native | CI131原67组1,646次PASS观察／1,523个唯一ID、零skip；公开Native1、cold11/11实际通过 | 大artifact只核日志元数据，不转授新014725全部门 |
| Hepta7e741 Source | CI134共1,042方法观察，1,038打印ok；808项聚合组2failures＋4errors，涉及4个方法 | 原失败保留，隔离的Source9与AgentSource8未到达 |
| Hepta014725修复 | 两路径／五hunks，新增9行、删除0行，全部原断言和生产代码保留 | 后继CI138的十条生成命令全部成功并发布2eed；Source8再超时，后继自身门待 |
| Runtime Source44 | 两轮官方结果相同，44/44、零skip；只有family变更，REA ledger不变 | live MCP为false，raw真实性未重验，qualified_tools为0 |
| Runtime Source2 | CI139已冻结1,531文件／62,170,939 B；随后外部工具复读合同HOLD，child未发起、0测试 | CI132原8,192文件上限失败保留；当前仍未取得2方法实际结果 |

CI129完整收齐68名字／34正文，Source8保持原测试及预算后已通过；旧CI122超时仍保留，observer采样不证明唯一热点或提速比例。[原日志](evidence/v38/ci129-generation-source8-original.log.txt)、[Root](evidence/v38/ci129-generation-source8-root-review.json)、[同行连接](evidence/v38/ci127-129-root-peer-join.json)

CI134的两个fixture用object.__new__绕过构造器，漏设新complete_pipeline_source字段；另外两个方法仍按旧schema层级取compiler/resource分支。生产构造器已有该字段。014725仅补None、明确断言新外层并进入原else，包括resource末尾独立emit读取；所有原错误码、拒绝输入和断言保留。SUPPORT未手改；CI138实际生成只更新两个测试身份，已进入2eed。[原失败](evidence/v38/ci134-7e741-source-root-review.json)、[修复](evidence/v38/ci134-test-fixture-repair-root-review.json)

7e741 Formal154与e8b Native的计数均从完整原日志独立核对。有限B1=B2=B3与公开Native1确实成立；大artifact正文未下载的边界保留。7e741自己的Native在本次封存时仍执行中。[Formal](evidence/v38/ci130-7e741-formal-root-review.json)、[Native](evidence/v38/ci131-e8b-native-root-review.json)

Source44三分片合并为35名字、24正文、7,808,482 B。before来源图与d2bd全9,758叶相符；after只把family更新为实际632,979 B。官方普通mapping检查返回0，严格parity仍返回3；REA qualified仍0。58f0发布的是生成字节，没有人为改成功标记。[完整复核](evidence/v38/source44-r55-root-review.json)、[发布](evidence/v38/source44-generated-publication.json)

Source2原6份完整正文和14项缺件均保留，具体超额子树未知。新冻结选择固定工具module origin和缓存、完整实际package目录、metadata与启动文件；独立child前后继续拒绝未知加载来源，不允许测试后扩充清单，原2IDs及所有cap不变，已通过Source44不重跑。[原失败](evidence/v38/ci132-page64-source2-root-review.json)

CI138当前Source8再次于120.051秒超时：前五方法完成，第六已进入，最后两项未进入；67名字／35正文完整收齐，缺source-after-tests但source-final完整。十条生成命令、两轮五产物及最终完整来源图相同，只有SUPPORT两项测试哈希变化，1,214项来源逐一接合。发布生成字节不宣布Source8通过。CI129的通过保留为其来源结果。[CI138](evidence/v38/ci138-generation-source8-root-review.json)

Source2 R2已实际把冻结收窄到1,531文件／62,170,939 B，在4.483秒完成；随后工具复读使用要求有界、普通文件、单链接且禁止组／其他用户写入的sealed-input读取合同而HOLD，child仍未启动。具体被拒文件的属性没有在原失败中保留，正在核查工具观察与产品密封输入的不同职责，不改共享系统文件权限。[CI139](evidence/v38/ci139-page64-tool-contract-root-review.json)

### 11.21.1 真实MCP、NDU与性能

完整pipeline source-object profile的API、Agent和Rust provider已实现，11工具及调用输入保持。管理员固定profile、source root、manifest及SHA、cold报告及SHA；当前范围是生成未执行对象。Agent先读实际schema、语法、示例和拒绝反馈即可在上下文中学习，不要求模型预训练掌握HIA。当前配对真实MCP与安装服务迁移仍待。

旧CI123曾通过cold11/11、language1,242项和默认／Typed／Resource的有限MCP报告，固定f0场景最终取消，不能转授当前配对。407次完整read合计1,088.327秒是原件传输成本，不是机器码速度。当前16→64KiB分页保持完整捕获上限；尚无实际4倍提速结论。旧adc的CI128 Rust两组2,879／2,834次PASS、46／34skip，合计5,713次观察、2,881个唯一ID；Python952次观察含1skip，不能记成952唯一方法。[CI128](evidence/v38/ci128-adc-rust-root-review.json)

Agent可提出算法、数据布局、融合、专门化和机器计划；NDU可优化候选次序、复用、验证深度、测量与停止策略。确定性ABI、编码和独立checker仍需执行。总收益须包含模型、失败搜索、证明、构建、测量与运行成本。默认direct x64存在栈槽路线和受限显式计划，没有全程序最优或普遍快于强Rust/C++基线的证据。

### 11.21.2 同一Core的真实设备进度

| 设备 | 本轮已取得证据 | 尚缺 |
|---|---|---|
| desktop Linux x64 | 固定799a生成1,024B ELF；C链接与8输入调用通过；247B HIA文本与两处重定位接合到16,344B PIE | 全输入、当前工作分支及完整服务迁移 |
| Mac ARM64 | 同一来源524B Mach-O由C调用；一次链接＋一次8输入运行成功；144B输出与独立oracle一致 | 当前新分支、全部Core、App/GPU与全输入 |
| Android ARM64 | 同一来源864B ELF已生成；主机NDK11文件、ADB、唯一USB身份和设备资源已只读观察 | Android链接、装载和ABI执行，JNI/App/NPU另验 |
| AI MAX／pocket4 | CPU/OS及部分加速器节点已观测 | 当前HIA逐设备运行与安装；节点不等于NPU后端 |
| ROG | 固定硬件读取曾失败 | 可达性、OS/ISA及执行资格 |

Mac完整收齐52名字／41正文及原私有传输响应；33,736B PIE前后相同，172B HIA指令完整位于最终文件，8次C main的BL均到calculate。四份快照、五个已加载模块及工具身份接合。61.843秒case含约59秒编排，桌面15.849秒也含链接与读回，均不作为函数性能。签名结构和文件映射标志不等于签名密码学验证或实测运行时页权限。[Mac原件](evidence/v38/lan-mac-c-r2-capsule.json)、[Root](evidence/v38/lan-mac-c-r2-root-review.json)

Android新的一次只读匹配观察确认唯一已授权USB设备仍为XT2551-3／Android16／API36／arm64-v8a／SM8750，页大小4096，shell UID2000；五个Bionic/linker/toybox文件前后身份一致，/data/local/tmp所在挂载未见noexec。它是新的身份观测，不称作恢复旧serial；公开投影不含serial，完整私有原件另保留。当前0编译、0链接、0目标运行、0安装。[只读完整投影](evidence/v38/android-new-identity-resources-capsule.json)

五个公开CPU build profiles是输入域和目标对象格式选择；在共同支持域内同一Core可分别构建各ISA/ABI。源码相同不等于binary相同，更不等于OS API、Windows PE/COFF＋Win64、JNI/App或GPU/NPU自动可用。



## 11.22 R56：当前来源的完整Source通过，真实MCP与设备边界分开推进

### 11.22.1 当前固定来源与真实终态

本轮生成与初始MCP配对的产品基线是[Hepta4e49ae94](https://github.com/TrillionniumFoundation/Hepta/commit/4e49ae94601dfc000218a929ac12c354da412134)／[Runtime58f0](https://github.com/TrillionniumFoundation/hepta-runtime/commit/58f0e7ea4d31ad597673e1b90171cbc63fb2eb5b)。4e49是af5cb的一份实际生成SUPPORT后继，3,454叶／94,330,875 B完整图已核。Runtime的旧真实MCP载体22394是58f0的工作流单叶后继，产品代码未改，完整9,758叶身份已核；正式来源投影仍不宣称重验历史raw真实性。[Hepta发布](evidence/v38/r56-hepta4e49-generated-publication.json)、[配对准入](evidence/v38/r56-current-pair-admission.json)、[配对发布](evidence/v38/r56-current-pair-publication.json)

| 作业／来源 | 本轮实际结果 | 保留的范围 |
|---|---|---|
| CI140，分页Source2 R3 | 2/2、零skip；20名字／15正文完整；1,531工具文件及253个loaded模块接合 | 六份固定输入的mock-edge Source；不是真实MCP、机器执行或分页性能实验 |
| CI141，af5cb正式生成＋Source8 | 十条原命令exit0；两轮五产物、final及after-tests图一致；8/8、零skip | 原120秒门不变；发布同一实际生成结果为4e49 |
| CI142，7e741自己的Native | 67组，1,646次ok／1,523唯一ID，零skip／failure／error；cold11/11、公开Native1通过 | Native job成功，整个run因旧Source CI134仍失败；不转授4e49或当前MCP |
| CI143，4e49完整Source | 17组，1,059个唯一ID，零重复／skip／failure／error；原聚合808、公开Source9、Agent8都完成 | 89生成组件及315 wire检查分列；不加成测试数，也不改成Native或证明 |
| CI144／CI145，22394的c703合同矩阵 | 各179个选中ID中178 PASS／1 FAIL、零选中skip | 首个默认catalog SHA断言过期；修复已随85be发布，尚无新矩阵终态 |
| CI146／CI147，同一Runtime的default合同矩阵 | 各193个选中ID中191 PASS／2 FAIL、零选中skip | 另有retained-schema旧外层预期失败；85be显式检查新外层并保留全部旧断言，尚无复验结果 |
| CI149，旧Runtime22394普通Rust | 2,885选中项中2,883 PASS／2 FAIL，20个binary、316.261秒 | 同两类陈旧断言；46项skip在选中数之外，后续gate跳过，非全CI成功 |
| CI148，4e49／22394真实MCP | CANCELLED：原45分钟总额度，第三compiler-owned场景未完成 | 151个unittest全ok；前两份MCP摘要18／41项全真，artifact仅日志元数据，非全作业PASS |

CI140保留原两个ID和全部cap。外部工具采用同FD完整读取和前后属性观察；产品／控制仍走原sealed-input读取，未知加载来源或cache仍拒绝。1531份文件合计62,170,939 B；253个loaded模块与206份存在的cache有身份接合。工具权限和硬链接只是被观察的事实，不把外部系统工具提升为不可变可信基。CI132原8,192文件上限失败和CI139准备HOLD永久保留，CI139具体失败路径／权限属性仍未知。[Root](evidence/v38/r56-ci140-source2-r3-root-review.json)、[完整记录](evidence/v38/r56-ci140-source2-r3-capsule.json)

CI141收齐68名字／34正文、3,828,449 B。unittest本体103.943秒，包含启动等成本的命令104.807741527秒，原120秒上限不变；全方法122.663936271秒，不与单条Source命令混称。SUPPORT只更新bridge源码哈希，catalog／schema／journal／coverage未变。af5cb删除一次重复check_selection，紧接的installation_manifest与producer入口仍进行两次即时完整重验，无缓存、无跨请求复用、无删测试或改时限。多故障情况下首因顺序和瞬态观察窗口不保证完全一致；受信宿主假设不升级。[Root](evidence/v38/r56-ci141-generation-source8-root-review.json)、[完整记录](evidence/v38/r56-ci141-generation-source8-capsule.json)、[修复独审](evidence/v38/r56-source8-fresh-check-fix-peer-review.json)

CI143固定实际4e49／tree37ee，32个元数据步骤成功。28个配置步骤中26份实际run正文，逐字接合原24份Hepta脚本及两份身份守卫，前后commit／tree／工作流和tracked diff均一致。原聚合808、独立公开Source9和Agent8全部完成；Agent8本次88.486秒，原120秒门保持。这次完整Source确实覆盖了CI134四个fixture/schema修复方法所在的原门，不借用专项8项的结果；旧CI134失败仍保留。[CI143完整Root复核](evidence/v38/r56-ci143-4e49-full-source-root-review.json)

CI144／CI145属于Runtime22394的独立HIA contract矩阵run49598217798。c703-native-v1的all与no-default两个模式各实际选中179个唯一ID（两者为同一组ID），各178 PASS、1 FAIL、零选中skip；2,738／2,681是nextest筛选排除，不能记为已选中测试跳过。唯一失败均为`hia_build_contract_exact_catalog_and_descriptions_are_fixed_at_build_time`，停在第719行的第一个默认catalog SHA断言。该方法无论选中哪个profile，都会同时核两份catalog；实际默认catalog SHA为270ff722…c371f846，测试仍固定旧597fcaee…3e34b83，C703的5fa3f5dd…9913ca68保持正确。[CI144原流](evidence/v38/r56-ci144-c703-all-original.log)、[CI145原流](evidence/v38/r56-ci145-c703-no-default-original.log)、[Root复核](evidence/v38/r56-ci144-145-catalog-pin-root-review.json)

随后取得的CI146／CI147分别为同一run的default/no-default与default/all：各193个选中唯一ID、191 PASS／2 FAIL、零选中skip；摘要分别21.971／22.821秒。除同一哈希断言外，default-only方法`hia_retained_ecba_old_schema_remains_the_exact_nested_default_branch`在第319行期待compiler_owned_source_profile，但实际外层已是complete_pipeline_source_profile。全四项共744次观察、738 PASS／6 FAIL，跨模式只有193个唯一ID；失败复述行不重复计数。这个新失败必须单独保留，不能以单行哈希修复宣布矩阵已关闭。[CI146原流](evidence/v38/r56-ci146-default-no-default-original.log)、[CI147原流](evidence/v38/r56-ci147-default-all-original.log)、[四项独立复核](evidence/v38/r56-ci144-147-contract-matrix-addendum.json)、[default矩阵Root核对](evidence/v38/r56-ci146-147-default-root-review.json)

新后继在原单行哈希修复上补入retained测试的明确新外层：先要求allOf恰好一项及complete_pipeline_source_profile条件，再沿else执行原compiler、resource与ECBA完整相等断言。全部11项inputSchema、按这三层明确条件取得的旧outputSchema，均由完整catalog独立比较一致；生产代码、catalog和旧拒绝控制不变。两个测试路径未进入已读family／REA来源登记，本片没有额外派生更新义务。原单行稿在未发布时被替代；两文件合并修复已完成静态审阅，仍须正式矩阵验证。[原单行稿](evidence/v38/r56-runtime-catalog-test-pin-fix-bundle.json)、[最终三路径候选](evidence/v38/r56-runtime-three-loop-closure-bundle.json)、[最终独审](evidence/v38/r56-runtime-three-loop-closure-peer-review.json)

旧Runtime22394的普通Rust作业随后在CI149失败：首个all-features组于20个binary选中2,885项，2,883 PASS／2 FAIL，316.261秒；仍是同一默认SHA与retained外层断言，没有新增失败类型。另有46项runner报告的skip位于该2,885项之外，后续依赖步骤未执行，不能记为普通CI通过。新85be的普通Rust、四项合同矩阵与MCP共六个job已观测为QUEUED，尚无任何新终态。[CI149 Root原件复核](evidence/v38/r56-ci149-old-runtime-rust-root-review.json)、[85be初始排队状态](evidence/v38/r56-runtime85be-initial-queued-status.json)

CI148是独立MCP run49598217749／job152733948080的真实终态为取消，第三个compiler-owned场景没有完成报告。原45分钟总额度与日志时间戳一致，因此“总额度耗尽”是当前解释；已读API只报告cancelled，未单独提供取消原因。此前151个唯一unittest ID全部ok；Typed Agent三项98.565秒、Resource Agent三项108.177秒。两份完整MCP stdout摘要分别18／41项全真，第一份包含新complete-pipeline对象／原件接合、执行与机器证明拒绝、三owner重启重放；cold11／language1,242分列，不加到151个测试数。日志支持已完成部分，不支持全MCP作业PASS；176,918,768 B artifact正文未下载，不能声称全部对象、收据和镜像已独立重读。[CI148原流](evidence/v38/r56-ci148-mcp-cancelled-original.log)、[Root复核](evidence/v38/r56-ci148-mcp-cancelled-root-review.json)

三路径后继[Runtime85be54b0](https://github.com/TrillionniumFoundation/hepta-runtime/commit/85be54b00fbe151c7bae272e3cd63dda5ca372c2)已发布在独立分支，唯一父22394，tree db32af99df1eacc42f024395ee3a3e954136ddd1、9,758叶全部核对。它包含两份测试修正，以及MCP工作流两行说明和总作业额度45→60分钟；原脚本、cold180秒、两worker及所有操作／证明／capture预算逐字保持。原前两段MCP组时间戳约为644.423／866.387秒，第三段开始约379.322秒后遇到总作业取消；这不是第三段完整耗时或死锁证据。新额度是明确的作业安排变化，不是编译提速或成功保证。新分支不取消旧Rust运行，也未重复手动dispatch；当前只确认发布，新的Rust、四项矩阵与MCP终态仍待。[准入](evidence/v38/r56-runtime-three-loop-closure-admission.json)、[发布](evidence/v38/r56-runtime-three-loop-closure-publication.json)

Source的CI143成功、合同矩阵CI144–147失败与MCP的CI148取消分别记录；发布回执中更早的QUEUED／RUNNING保留当时状态，不用partial PASS覆盖取消。

### 11.22.2 CI142的真实对象路径与原件上限

CI142原checkout确为7e741。首份reservation曾使用未经验证的fallback身份；该字段无效，原reservation与显式更正同时保留，最终来源由实际run及原checkout接合确定。95个job步骤成功，87个原工作流脚本逐项对应，67个测试组完整计数；3条多行docstring ID与10条动态local ID按完整原文恢复。1,646是含Source／控制在内的作业内观察，不能解释为1,646次独立目标机器执行。[身份更正](evidence/v38/r56-ci142-reservation-correction.json)、[Root](evidence/v38/r56-ci142-7e741-native-root-review.json)、[独审](evidence/v38/r56-ci142-7e741-native-peer-review.json)

公开Native1真实经过同源cold、原四阶段builder和公开source-export API，得到并核对完整manifest／image来源、对象符号和导出、收据及capture。它生成的对象没有执行，machine_semantics_proved、Agent_MCP_integrated、installed_worker_qualified仍为false。cold11/11及B1=B2=B3、language1,242与keyword5,163分别记录，不互相相加。旧local service／Typed／Resource场景不能代填新complete-pipeline真实MCP结果。

两个artifact仅取得上传日志元数据，约1.15 GB主包及keyword包未下载；因此不能声称已独立重读其全部冷报告、原始镜像、对象、SMT或环境文件。本次结论是完整原日志及工作流接合支持的范围，区别于早先CI108对58件选定原文的完整读取。


### 11.22.3 形式化连接、源码接线与可信基础

现有selected x86链已取得实际Core／mapping／证书、三次Lean调用、真实对象和最终ELF之间的连接；CI108完整58件原文中，正例第1项SAT、后5项UNSAT，实际字节负例在第5项SAT形成反例并拒绝，第6项未执行。机器checker的Lean_kernel_result_consumed仍为false：同次输入和输出可接合，不等于Python机器检查器消费了Lean内核的授权。原114项抽象声明、register_safety的14项／272VM、初始化16项及新证书桥分列，不累加为全语言或完整ISA证明。[CI108独立原件接合](evidence/v38/ci108-selected-peer-review.md)

当前ARM工作复用原公开对象checker，固定799a来源的261份导出、1,920 B原Core和864 B Android ET_REL；完整calculate文本172 B。载体只调用原CLI一次，owner总15,000 ms覆盖捕获、全部五查询、清理和终端发布，不是每query15秒。一个SAT确认前提非空，四个UNSAT分别检查私有已初始化栈范围、整数callee状态／SP、恢复LR后的完整返回及full x0等于Core零扩展结果。控制与源图已经静态核对，实际READY解释器／Z3身份及solver终态仍待，不将计划或原件hash称为证明结果。[ARM载体独审](evidence/v38/r56-arm64-object-proof-controller-peer.json)

该ARM模型依赖private576 B栈、对齐SP、有效LR、完整文本不变映射，以及可信Python／Core／A64解码和整数栈模型、CPython及固定Z3。文件身份不证明加载内存与文件对应；没有完整ABI、FP/SIMD、并发／信号、侧信道或Lean证明。现有linked-image profile要求受限静态ET_EXEC并拒绝动态解释器、元数据和未定义导入；拟用Bionic／linker64的Android ET_DYN PIE不能借此获证。对象证明、链接字节关系、设备有限调用和OS权限必须各自取证，不绕过不兼容判定。

### 11.22.4 Android准备失败与Mac有限运行

| 阶段／设备 | 原终态 | 准确解释 |
|---|---|---|
| Android R1 desktop准备 | 260份源／12项工具核验通过，exit0 | 数据与工具准备，不是链接或目标执行 |
| Android R1 ai395准备 | 写android_case.py时errno122 EDQUOT、exit1 | 在120秒case钟、链接、ADB和目标之前停止 |
| Android R2 desktop准备 | 同一固定输入的独立准备exit0 | 不改写R1结果 |
| Android R2 ai395准备 | 改用另一tmpfs后，同一写入位置仍EDQUOT、exit1 | 总free和W_OK不足以证明每UID配额；没有Android runtime PASS |
| 固定799a Mac R2 | 原一次链接＋一次八输入运行通过，144 B stdout等于oracle | 与新Android准备失败不同；不转授当前4e49或全输入／全平台 |

R1／R2私有wire分别1,303,940／1,320,978 B；本版所据Root准备回执记录本地保存，耐久归档需另接明确后继回执。失败不是UNKNOWN，也不是A64代码／ABI失败。R3实际第一次desktop状态观察遇到SSH255，随后只恢复同一个原job，取得outer0、完整420 B stdout及124,408 B准备结果；Root已接合全部260源。控制器没有恢复派发后续阶段，仍为HOLD：relay、120秒case时钟、链接、ADB与目标均未开始。恢复成功的准备结果不改写R1／R2，也不构成Android执行资格。后继保存回执已确认R2／R3共七份私有原件、2,109,217 B完成保存与完整字节读回；本版核对的是公开保存回执及原pin，不重新展开私有原件，也不扩大执行资格。[七份原件保存回执](evidence/v38/r56-android-r2-r3-private-preservation-receipt.json)[R3实际Root复核](evidence/v38/r56-android-r3-actual-root-review.json)[R1 Root](evidence/v38/r56-android-r1-preparation-root-review.json)、[R2 Root](evidence/v38/r56-android-r2-preparation-root-review.json)、[desktop准备](evidence/v38/r56-android-r1-desktop-preparation.json)

Mac独审核52名字／41正文，33,736 B Mach-O前后逐字相同，172 B HIA文本与8次C调用目标接合；HDG1内层link/run的0与外层0分别核对。原R1环境拒绝保留，未单独序列化的OS waitid不是已取得原件；签名结构和段标志不等于密码学签名验证或实时RX页检查。61.843秒包含约59秒编排，desktop15.849秒也包含链接和回读，均非函数benchmark。[Mac独审](evidence/v38/r56-mac-r2-peer-review.json)

五个公开CPU build profiles仍表示各自输入域和目标对象格式。共同支持域的一份Core可以分别构建不同对象，不能承诺一份binary在x64 Linux／Windows、Mac ARM、Android和GPU/NPU通行。设备CPU／OS、当前源码安装、Runtime远程调用、App API和每个加速器驱动／backend分别验收；ROG、AI MAX、pocket4及手机的历史可达性／资源观察不替代当前执行收据。

### 11.22.5 main合流与“高性能＋强安全”的实质下一步

本轮时效审阅先固定Hepta8b635141，最后读取已推进到de567cf3（PR1313）；Runtime仍ba5360fc。它们与4e49／58f0不是同一图。PR1312区分HTTP(S)文档链接和本地引用，保留实际本地缺件拒绝；PR1313新增named模型／桥接profile，但没有自动纳入原普通Source／Formal选择器。这是静态实现与声明，不能算已执行的新Lean结果。[main完整静态审阅](evidence/v38/r56-main-freshness-static-review.json)

已确认的未来合流阻断是跨文件接口：新named-binding期待旧exporter的固定后缀及恰好四个mapping字段；4e49的真实exporter已有certificate尾部和ssa_certificate字段，新的来源清单还未包含这些实际依赖。路径没有冲突也不能直接合入并改名转签。最小修复应显式定位原register数据、同时保留和验证完整证书扩展，更新真实来源闭包与profile身份，保持旧固定spec／负控，再验新profile；不能截掉尾部、忽略任意未知字段或删除旧证明来求通过。Runtime五处路径交点及派生身份亦须另候选处理，旧owner缺失仍保留原UNKNOWN，不授权重放或替代owner。

用户所要的高性能可由Agent主导搜索，但候选实施仍需要确定性的lowering／寄存器栈计划／ABI／编码和独立验证。默认栈槽、显式受检register plan、特定fold／call／loop变换及LLVM研究路线各有域，不能统一称自动全程序最优。af5cb关闭一次重复检查，CI141和CI143取得真实Source成功；CI129的84.487秒、CI141命令104.807741527秒、CI143 Agent8的88.486秒来自不同作业，不能相减后宣传提速或唯一根因。[性能职责与实测边界](../HIA_OPTIMIZATION_AND_PERFORMANCE_A6095_ZH.md)

接下来最有价值的闭环是：完成85be的全部MCP场景，将CI148已有日志结果与来源／对象／重放原件接合；再对一个checker可覆盖的负载，固定相同算法、布局、整数与错误语义、ABI、硬件及强优化Rust/C++基线，测完整收益。NDU账本要包含模型推理、token／费用、失败候选、编译、证明、捕获和传输；报告无收益或更慢的例子。全Core自托管、扩大证明域和每台设备部署继续按具体职责完成，不把更多抽象定理数或更多测试数当整体安全和性能结论。

## 11.23 R57：真实 MCP 已通过，selected 证明完成并移植 main

### 11.23.1 MCP 的实际结果与原件

CI157 对 4e49／85be 的 19 份实际 shell 正文与冻结工作流逐字匹配，28 个 job 步骤成功，151 个不同 unittest ID 全部通过。原归档 187,098,173 B，SHA-256 为 d48e188e13605c156916e8c163d601c17ee1e1d6afbe36809640c7f7b07b7d2e，共 8,272 成员；本轮完整读取并语义核对 7 份关键原件，包含三个大型场景报告。553 项独立数据接合全部成立。这些审计断言不另算产品测试或定理。[CI157 Root](evidence/v38/r57-ci157-real-mcp-root-review.json)

cold 11 项在 136.899542935 秒内通过，B1=B2=B3 且 M1≠M2=M3；language1,242 项通过。三个场景各 18／41／15 项布尔断言全真，实际触达 11 项 HIA 路由。独立 C harness 消费对象并核全 256 输入的恒等函数；两个 selfhost leaf／shared 方案分别核全 256 输入的 u8(x+7) 模 256、VM／native／期望及完整 RAX。五项机器模型查询各为 SAT、UNSAT、UNSAT、UNSAT、UNSAT；这是 Python ISA 模型和 Z3 假设下的有界性质。

whole_worker_native、production_activated、compiler_source_full_f0_execution_qualified、fresh_model_learning_test 均为 false。typed／resource／compiler-owned／complete-pipeline source 对象场景的运行权限仍按原合同；实际工具存在不扩大该权限。两种执行方案的 artifact_bytes 都为 13,168→13,168，外部成本不全，没有证明净优化收益。

### 11.23.2 新证明与 main 连接

70bc 的 CI154 完整原始帧恢复为 96 份文件，九份 Lean 输入已由独立审阅者按原 Core／SSA／模型重建。Source29、证据7通过；九次 Lean 的五接受／四拒绝符合预期，负例仅在指定的错误绑定处失败，正例无 sorryAx。u32 的双输入语义结论覆盖模型中的全部 2^64 组合；它不证明 Python exporter 的全部实现和真实物理 ISA。[Root](evidence/v38/r57-ci154-selected-proof-root-review.json)、[独审](evidence/v38/r57-ci154-selected-proof-peer.json)

此前 main 的四字段导出与五字段扩展及来源闭包存在接口冲突。bd587 的 13 路径移植把新接口、named binding、模型桥接及 CI 选择器完整接合，并保留 main 其余 3,415 叶及全部 SUPPORT authority。自身 Formal152 和 selected 的 Source29／证据7、五接受／四预期拒绝已通过；Source／Native 尚待终态。70bc 的成功不转授这个新提交。[移植](evidence/v38/r57-selected-main-port-root-review.json)、[发布](evidence/v38/r57-selected-main-port-publication.json)

### 11.23.3 Runtime 完整 CI 与实际协议结果

Runtime85be 的 CI159 普通作业全部 30 步成功，23 段实际 shell 正文与冻结工作流逐字一致。all-features 2,885 次通过／46 跳过，no-default-features 2,840 次通过／34 跳过，合计 5,725 次通过观察对应 2,887 个不同 binary/test ID，其中 2,838 个出现在两种配置。34 组 Python 报告共 952 次观察、951 通过／1 跳过；742 个具备逐名 verbose 记录，其他 210 次观察不声称为不同测试。prospective-merge 作业因本次 push 条件跳过，不替其授予资格。[CI159 Root](evidence/v38/r57-ci159-runtime-root-review.json)

三份原始 artifact 共 23,113 B、43 个成员已逐字取回、核完整 ZIP digest 和全部 CRC／成员 SHA。原 JavaScript worker 在同一存活 owner 下取消、回收并成功处理下一请求；两种 trace 配置下，stderr 尚未释放时均已返回原 fail-closed MCP 错误回复。ZIP 结果仅为结构预览，保留四项预期拒绝，不声称 APK 签名验证。实际协商版本分别是 2025-11-25 与 2025-03-26；它们与源码声明的最新版本分别报告。[artifact 复核](evidence/v38/r57-ci159-artifact-root-review.json)、[完整原始 ZIP 束](evidence/v38/r57-ci159-original-artifacts.json)

### 11.23.4 ARM64 实际对象证明与 Android R5

原固定 ARM64 对象的五项查询实际结果为 SAT、UNSAT、UNSAT、UNSAT、UNSAT。31 个逻辑原件／25 个唯一正文完整保留；Root 将完整 864 B ET_REL、172 B 函数及 43 条指令逐一接合，并核对 261 个来源文件、43 个 checker、10 个 Z3 binding、7 个 metadata 及 Python／库身份。13 份必需 owner 原件齐全，owner／worker／outer 均退出 0，实际捕获 2.3021994028240442 秒。501 项数据接合用于审阅原件，不是新增产品测试或求解器执行。[Root](evidence/v38/r57-arm64-actual-root-review.json)、[完整原件束](evidence/v38/r57-arm64-actual-capsule.json)

isolated validation 文件仍保留 ok:false／partial_diagnostic、computed_ok:true 和空 claims；成功不是从它单独推导，而由完整 owner／worker 结果、stdout 的 receipt SHA 和权威 outer 终态共同接合。所有原 JSON 正文按原字节保留，未以 JavaScript 重序列化的大整数代替原始 witness。结论依赖明确 Python／Core／A64／Z3 模型及调用前提，不覆盖 Android PIE／动态装载、完整 ISA／ABI、FP／SIMD、侧信道、OS 或绝对进程安全。

Android R4 的原 timeout 浮点 API 拒绝仍保留，实际链接与目标执行数为零。R5 用新鲜剩余总时钟向下取整至 API 整数，拒绝非有限值和不足一秒；五阶段共用同一逻辑。12 项 Source 控制、Root95 与独审172 项数据接合后，唯一一次实机运行五阶段成功，实际链接产物为 AArch64 ET_DYN。两个准备阶段先于原 120 秒验收时钟；链接／部署／执行在该不重置窗口的 57.535 秒内验收。Root 独立核到完整 7,192 B 文件、手机端两次完整回读和八个 C ABI 返回值相等，全部 89 个阶段原件和 13 次捕获齐全。

执行结束后的保存回读出现工具错误，原 EVIDENCE_HOLD_AFTER_FINITE_OBSERVATION 不改写。完整原始状态 3,327,172 B 已另行保存并从保存端完整取回，逐字相同；Root1,672 项数据核对与独立审查均完成。原控制器 HOLD 不改写，单列 COMPLETE_PRIVATE_ORIGINAL_SAVED_AND_REMOTE_BYTE_READBACK_EQUAL。恢复未执行新链接或手机运行。有限八输入执行与上述对象证明分别承担设备观察和模型性质，不能相互代签全部输入、全部设备或动态装载证明。[R4](evidence/v38/r57-android-r4-hold-root-review.json)、[R5 Source 修复](evidence/v38/r57-android-r5-source-root-review.json)

### 11.23.5 Native 超时修复与全 Core 下一接缝

70bc 的 Source CI158 已取得 1,059 个不同测试通过、零跳过；Native CI156 keyword 原 180 秒失败保留。完整归档显示 38 阶段中 32 完成、6 未完成，已完成部分的 4,158 个不同检查不覆盖其余阶段。Root 已完整核选定 80 个逻辑原件／77 个正文；独立审阅者另遍历所有嵌套原件。四路径候选 7f5566b1 复用同次新鲜来源验证结果，删除相邻重复源码扫描；原前后完整来源／输入检查、固定点、38 阶段、两 worker、隔离与回读不变。Root232 和独立静态审查未发现该范围的确定阻断；SUPPORT 仍必须由原官方生成。固定两轮生成已在 b50c4b10 的十条命令成功，随后 Source8 夹具缺失 PROFILES 绑定导致失败；后继 f5b629c1 仅修复该绑定及固定身份，9,602 叶与唯一父已核，仍须自己的完整 Source 与产品资格。[Source](evidence/v38/r57-ci158-source-root-review.json)、[扫描修复 Root](evidence/v38/r57-native-scan-root-review.json)、[扫描独审](evidence/v38/r57-native-scan-peer.json)

全 Core 的新定点分析确认，既有 HIA 内核已能承担 composite constructor／types／functions／outer；缺口在多镜像身份闭合、显式调用和真实 structured 输入与现有 primitive pipeline 的接合。先按原依赖及限额连接 scalar record 子域，保留旧 primitive guard 和独立 admission；作者阶段不记为新的实际能力。完整 compiler、task／资源／借用、JSON／协议及 Worker 仍逐项推进。

### 11.24 R58：正式扫描生成、main Source 与两个原生入口的源码推进

[扫描优化后继 c96c3e03](https://github.com/TrillionniumFoundation/Hepta/commit/c96c3e03dfc8362ef6fb3d09307ddc05f81b1840) 已保留正式生成的 SUPPORT。CI164 的十条官方生成命令及八项 Source 控制全部成功；两轮五份产物相同，完整 3,469 叶的生成后、测试后及最终映射一致。只有 SUPPORT 内四项预定源码指纹改变。完整原始日志和 100 成员归档已复核，Source8 为 0.767 秒、生成与控制合计 22.198765491 秒；这不是编译性能成绩。保持原 38 阶段、两 worker、180 秒的同源冷启动和 Native 资格仍待取得。原 CI156 超时和 CI162 的夹具 NameError／HOLD 均保留。[CI164 原件复核](evidence/v38/r58-ci164-generation-root-review.json)、[生成后源码发布](evidence/v38/r58-native-scan-generated-publication.json)

[main 接口移植 bd5874cc](https://github.com/TrillionniumFoundation/Hepta/commit/bd5874ccb94fd4419ce6555224d269672c9d0ac2) 自身 Source CI163 已成功：14 组、888 个不同测试 ID，零失败、错误和跳过；21 段实际命令与冻结工作流逐字相同。Root 与独立审阅一致。三次 tracked diff 都发生在最后一组测试前，因此不将其称为所有测试后的完整快照。自身 Formal152 和 selected Source29／证据7／九次 Lean 五接受四预期拒绝仍分别有效；selected 的独立复核也已完成。该提交 Native 仍在执行。[Source Root](evidence/v38/r58-ci163-source-root-review.json)、[Source 独审](evidence/v38/r58-ci163-source-peer.json)、[selected 独审](evidence/v38/r58-ci161-selected-peer.json)

结构化 Core 的 scalar record 入口已发布为 [72c59f1d](https://github.com/TrillionniumFoundation/Hepta/commit/72c59f1dce4aa204965647834ec19a74ee8fa04a)。原始 structured 输入经同源的 HIA constructor／types／functions／outer 镜像后，进入独立 primitive admission 和既有对象生成链；当前范围是无递归、无泛型、无资源字段的 bool／整数 record、单 block 及 make／get／unpack。完整十路径补丁、来源图及两份专项独审已接合，原公开默认行为与同一 20 秒总期限保持。正式两轮生成与 Source7 载体已发布为 [Runtime ddec02f9](https://github.com/TrillionniumFoundation/hepta-runtime/commit/ddec02f947e922565ac411f7eb230845de2f636c)，等待其自身结果；Native1 尚未执行。Source 正例中的两处进程模拟不能充当真实原生阶段结果。[源码静态复核](evidence/v38/r58-scalar-source-root-review.json)、[发布](evidence/v38/r58-scalar-source-publication.json)、[夹具独审](evidence/v38/r58-scalar-fixture-peer.json)、[capture 接缝独审](evidence/v38/r58-scalar-capture-peer.json)、[生成载体](evidence/v38/r58-scalar-carrier-publication.json)

新的 Android PIE 函数绑定源码已发布为 [dab87763](https://github.com/TrillionniumFoundation/Hepta/commit/dab87763adc007474050d4eb2a43c3e76732b4e4)。它检查原 7,192 B ET_DYN 的完整 172 B 函数、八处直接 BL 编码、LOAD 映射、14 项 RELA 和 DT_DEBUG／PLT GOT 写区间，并显式复用原五项对象语义义务与同一 15,000 ms 预算。R2 修复了页对齐末端达到 2^64 时空加载偏移区间仍可被接受的问题，并补全测试与夹具的来源登记。后续独审又发现：已有证据目录被拒绝后，诊断写入仍可能覆盖旧记录；该源码仍未执行，R3 正在按“目录新建成功后才取得写入资格”修正。SUPPORT 待正式生成，Source9 与实际五项求解均未取得结果。统一加载偏移关系以正确私有/COW loader、OS 地址可用性、函数字节不变及原调用/栈条件为假设，不等于物理装载、C main、完整 ABI 或整个进程已证明。[R2 静态复核](evidence/v38/r58-pie-source-root-review.json)、[源码发布](evidence/v38/r58-pie-source-publication.json)

这些新结果分别绑定各自提交。新的 scalar、PIE 和扫描后继须取得自己的原生验证；两个新增 profile 尚无实际运行结论。完整 Core、Worker 与逐设备安装仍是开放工程事项。

## 12. 按依赖推进的关闭条件

| 顺序 | 当前进展与下一关闭条件 |
|---|---|
| 1. 当前来源普通门 | 4e49 完整 Source 已通过；Runtime85be 合同矩阵、真实 MCP CI157 与普通 CI159 均有自身成功终态。70bc Source 与 selected 证明通过，Native CI156 的原 180 秒失败保留。四路径重复扫描修复须由官方生成、必要 Source 与完整后继资格验收。 |
| 2. 同源 Agent 接入 | CI157 已在固定配对实际接合 discover、context、candidate、证明、emit、对象回读与重放。CI148 取消保留。后续闭合对象为安装服务与尚未取得的执行／发布能力；cold180 秒、两 worker 及各操作限额保留。 |
| 3. 全 Core 自托管 | 已有 HIA composite 内核，先接通显式多镜像身份、真实 structured 输入、原生 constructor／types／functions／outer、独立 primitive admission 及对象链。有限 scalar record 子域先实际验收；完整 compiler、task／资源／借用、JSON／协议与 Worker 继续逐项验收。 |
| 4. 证明到机器 | selected Core／SSA 到 Lean 已扩展；固定 ARM64 对象五项证明也已通过。下一步是分支、循环、调用、多借用及 PIE／ET_DYN 与加载内存的对应模型，不能将 ET_REL 对象结论套到动态映像。 |
| 5. Agent／NDU 净收益 | 隔离后端成本时固定算法、布局、语义和 ABI；评价整体 Agent／NDU 时固定问题、可观察语义、输入分布、设备和搜索预算，允许更换算法。两者都使用强优化 Rust／C++ 基线，完整计入失败搜索、推理、证明、构建、部署摊销并保留无收益样本。必需验证门不由 NDU 跳过。 |
| 6. LAN 与手机 | Android R5 已实际完成固定对象的链接与八输入执行；原保存回读 HOLD 保留；完整原件的独立保存恢复和保存端逐字回读已完成。当前源码安装、完整 ABI、App API、GPU／NPU 与每台设备分别验收，R1—R4 历史失败不改写。 |
| 7. 新 main 合流 | PR1313 相关 Hepta 接口与来源闭包移植已形成 bd587，该提交自身 Source888、Formal152 和 selected36／九次 Lean 已通过，Native 继续验收；Runtime 最新 main 的交点另做同源整合。保留负例与资格边界，不以 Git 可合并替代语义兼容。 |

CI157 与 CI159 已有同次真实终态和完整原件；bd587 自身 Source、Formal 与 selected 已成功；Native 的终态继续单列。历史失败、取消、unknown 和未读取 artifact 按原记录保留。整套自托管与逐设备产品交付继续按具体职责闭合。数学保证明确程序集合、性质、输入域与可信假设，性能保证明确基线、设备、分布与全部成本；不承诺无条件绝对安全、普遍性能优越或未经记录的连续运行时长。

## 参考与证据入口

- [V38证据索引](evidence/v38/index.json)：本版新增固定Git对象及完整文件身份；[V37证据索引](evidence/v37/index.json)保留既有结论来源。
- [编译器producer原件束](evidence/v37/compiler-owned-producer-source-bundle.json)：四路径完整before/after、严格补丁和执行依据。
- [主线关键词修复复核](evidence/v37/main29-keyword-root-review.json)及[发布回执](evidence/v37/main29-keyword-publication.json)。
- [原b503 cold诊断](evidence/v37/runtime-b503-cold-root-review.json)和[5526环境复核](evidence/v37/runtime-5526-environment-root-review.json)。
- [形式化边界](evidence/v37/formal-refinement-frontier.json)、[MCP能力差距](evidence/v37/compiler-mcp-gap-matrix.json)。
- 外部原始文档：上文所链LLVM、MCP、Rust、CompCert、Verus、Android及DDC。引用这些文档是说明职责与保证条件，不是替HIA签发资格。
