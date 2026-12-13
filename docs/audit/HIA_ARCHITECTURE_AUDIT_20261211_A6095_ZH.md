# HIA 全仓架构审计与实施结果

审计日期：2026-12-11（America/New_York；执行记录同时保留 UTC）。
后续状态快照：2026-12-13T14:29:35Z。新65原元数据及176原件已核验，完整map身份已重建；Source95/Core/fresh-cold执行器已发布。两仓main已推进，固定f501/388d三方整合进行中；最新状态见第25节，第1–24节保留各自时间的历史观察。

核心架构结论固定于 Hepta **a7a68d6f06dac75012c8d49970a3984231c27a42** 和 hepta-runtime **c3ad0db7857a8f257a8f8f4ba42f0a8ba409d876**；后继 Runtime 修复 **46ee84c1810709fa28b0791a64f13d8303ffe542** 与 Hepta CLI 控制修复 **c6d8ea6d0a6406a43aaa4227992510ee8f3374d3** 的独立状态见第 11 节。这份文档与公开证据是独立的文档提交；不会把文档提交或后继提交当成已运行原资格的源码身份。

## 1. 直接回答

**HIA 已具备独立语言、直接机器码后端及有限范围编译器自举的实质能力。整套后端、Core、服务、Runtime、生成工具和所有设备的产品闭环尚未完成；“绝对安全”和“任何程序都快于 Rust/C++”也没有可成立的证据。**

| 问题 | 审计判断 | 当前边界 |
|---|---|---|
| 是不是独立的智能化汇编语言 | 是，可以准确称为“面向 agent 的、带类型和显式控制流的抽象汇编语言” | 抽象操作仍需确定性的降级、寄存器与 ABI 处理，不等同于逐条物理 ISA 文本 |
| 能否直接产生机器码 | 能，已有自己实现的 x86-64 编码与 ELF 路径，以及有限 ARM64 指令和对象路径 | 不能把某条原生路径推广为所有命令、后端和平台 |
| 是否已完全自行实现整个后端/Core | 未完成。存在真实的自举编译器、HIA 原生 Core 组件和原生入口 | 普通服务、部分验证/调度适配、存储、Python 作者工具和 Rust Runtime 仍有所有权 |
| 新 agent 是否需要 MCP/tools | 已有 11 项 HIA 工具；需要继续完善能力发现、示例、限制和结构化诊断 | 机器码后端是实现层，agent 接口应是有版本、可验证的源代码与构建契约 |
| 优化能否由上下文中的 agent 完成 | 可让 agent 负责算法、数据布局、候选与机器计划选择 | 确定性汇编、验证、ABI、对象格式、加载与测量仍不可省略 |
| NDU 能否宏观优化 | 可以作为策略层的方向；已有机制不足以证明真实任务的净收益 | 现有有限选择器实验不能替代模型调用、搜索成本和真实代码优化实验 |
| verifier 是否能保证绝对安全 | 不能作无条件保证；可证明明确模型与假设下的性质 | 已有证明不覆盖完整语言、实现、系统与硬件 |
| 是否比 Rust 更安全 | 某个受限子集、某项功能正确性可以比仅使用 Rust 类型检查更强 | 不能因此宣布整门语言或所有部署更安全 |
| 汇编器能否普遍超过 Rust/C++ | 没有证据；同一 ISA 上可产生相同机器码，也存在相同最优解 | 当前部分小内核胜出、部分落后，不能推出全局优势 |
| 一份代码能否兼容所有局域网设备 | 有限计算内核的同源跨 Linux x64、Mac ARM64、Android ARM64 执行已有证据 | 不是一份通用二进制，也不是完整 App、NPU/GPU 或全系统接口兼容 |

本审计把全仓文件清单、核心执行与所有权路径、两仓契约、现有证明与实测证据结合起来判断。它没有将“所有 tracked 文件存在于冻结清单”说成“每个实现都已获得形式化证明”。新改动和原始失败均保留在明确提交、PR 和证据摘要中。[本轮公开资格](evidence/a7a68d6-qualification-summary.json)、[文件分布](evidence/a7a68d6-language-inventory.json)。

## 2. 审计对象、主干与证据身份

| 对象 | 本轮精确身份 | 说明 |
|---|---|---|
| Hepta 原资格候选 | a7a68d6f06dac75012c8d49970a3984231c27a42 | tree 2d904fd4dfbccc3442c0aeeeb150f291dd03f042；原两条 native CI 失败均保留 |
| Hepta CLI 控制后继 | c6d8ea6d0a6406a43aaa4227992510ee8f3374d3 | tree 091c5aa3a13fd750f8796743bd210524ee4c8cd1；parent a7；同 [PR #1285](https://github.com/TrillionniumFoundation/Hepta/pull/1285)，独立 matching-source cold 与原 24 CLI 已通过；原 push/PR Core source/native 及已追踪 formal/NDU 均 SUCCESS |
| Runtime 原候选 | c3ad0db7857a8f257a8f8f4ba42f0a8ba409d876 | tree 528943261d71cbe84bac530aa867e4d2949ac4e0；[PR #454](https://github.com/TrillionniumFoundation/hepta-runtime/pull/454) |
| Runtime 最小修复后继 | 46ee84c1810709fa28b0791a64f13d8303ffe542 | tree 590467540e01a5463ecd5e3f0514a9b2b744114f；原三条 HIA 与三个 broad job 均 SUCCESS，配对固定 a7 |
| Hepta main 观察值 | 4eb5d1242f49745f5bceb2134e2db5f189952478 | 候选已推送不等于已合并主干 |
| Runtime main 观察值 | 7f0d5f16ed0a44fd111e906aad73dbc7cf90ec0d | 必须与候选和旧资格分别记录 |
| Hepta 完整源码（a7） | 3195 文件，83,287,753 字节 | 清单 SHA256 5baaaad4c0fbf4b7868e691ef8d7d4aa0eb2364710ef593d2c7d346829a6b352 |
| Runtime 完整源码（c3） | 5362 文件，163,353,218 字节 | 清单 SHA256 8cfb16e89fa3264d3f3ab2bdd9d2eb47fc981ac10a5a970055c72f833b1b171e |
| 配对能力目录 | 244,672 字节 | SHA256 946d9b5fb2fbcd6768c6de1810ce03e879d70717bdef1e8640e37e908c9ff140；Runtime 两条 HIA 联调工作流均固定 a7 提交 |

a7 的后缀清单有 183 个 .hepta 文件、20,982,363 字节；全部 .py 有 1237 个、16,719,465 字节，其中 hepta/ 下有 211 个 Python 文件。另有 C 68 个、C++ 6 个、Rust 49 个、Lean 8 个。**这些是文件分布，不是“重写完成百分比”**：测试、参考实现、作者工具、运行时与生成产物的职责不同；部分位于 examples/ 的 HIA 文件实际参与生产构建，也不能仅凭目录名称降格为演示。[清单](evidence/a7a68d6-language-inventory.json)


## 3. HIA 的独立性与“汇编”的准确含义

判断语言是否独立，关键不是编译器本身最初由哪种语言实现，而是它是否拥有独立的语法与语义、验证规则、目标表示和代码生成路径。现有 HIA 使用 hia-asm.v1 形式、显式类型、SSA 值、基本块、控制流、整数语义、内存与借用约束。诸如 int.add.wrap 这样的操作有明确的位宽和溢出语义；控制流和数据依赖不会靠自然语言临时猜测。

在已实现的直接后端中，HIA 程序可以通过自己的机械翻译路径生成机器指令与目标文件，不需要先生成 C/Rust，再依靠 GCC、rustc 或 LLVM 完成该条代码生成路径。由 Python 编排构建、由 Rust 提供 MCP 服务，不能据此断言目标程序是 Python 解释执行；同样，有一个 HIA 原生 helper 也不能据此宣布整个系统已脱离 Python/Rust。[原生构建契约](https://github.com/TrillionniumFoundation/Hepta/blob/a7a68d6f06dac75012c8d49970a3984231c27a42/docs/HIA_PROGRAM_SELFHOST_BUILD.md)、[原生 stdio 入口](https://github.com/TrillionniumFoundation/Hepta/blob/a7a68d6f06dac75012c8d49970a3984231c27a42/docs/HIA_AGENT_STDIO_NATIVE.md)

HIA 比传统逐条 ISA 汇编更抽象，因此“汇编器”内部仍需要决定如何把抽象值和控制流表示成物理寄存器、栈、指令序列与调用约定。可以限制它只做公开、确定、可验证的机械转换，把高层优化交给 agent；但不能通过改名消除这部分实现责任。跨平台也依赖这层抽象，而不是把同一份 x86 指令交给 ARM 运行。

“智能化”目前最坚实的含义是：语言与契约适合 agent 发现、生成、检查、评估和迭代。它不意味着汇编器内部已经有一个学会全局优化的模型，也不意味着任何模型第一次接触时必然能正确使用所有能力。

## 4. 自举已经做到哪里，整套闭环还缺什么

### 4.1 真实成立的部分

本轮 a7 从固定输入执行 fresh cold，原 180 秒资格与 3 秒清理边界保持，结果为 **11/11 外层检查、5049/5049 内层检查、38/38 阶段完成**。CLI 总耗时 74.640135792 秒。三代编译器 B1、B2、B3 的实际字节相同：

- 图像大小：673,413 字节。
- B1 = B2 = B3 SHA256：9f5b9d548974b60156912bc56a9660a62a87b8021f8be3db305ad99d0c0e9c3e。
- 修改源码实验：M1 与 M2 不同，M2 = M3，且不同于原 B 系列。
- M1：3e3df79ae9915007949b4925ab841f686963d25d3ff00bcf328b77cb06372e32。
- M2/M3：b533bc415e7251a36d948e00dcd2ac22b04b9d472f928610d868f59bed15765f。

这比“让原二进制拷贝自己”更强：修改源码后确实收敛到另一份稳定产物。它证明该固定源码闭包和受支持能力的可重复自举，不自动证明 seed 的全部正确性或整个项目的功能闭包。[资格原摘要](evidence/a7a68d6-qualification-summary.json)

现有 Linux x86-64 原生 stdio 入口有 **六项**命令：capabilities、verify、compile、render-assembly、assemble、check-assembly。该固定入口的运行可以不依赖 Python、Rust、LLVM、libc、动态加载器或另一个可执行文件；构建驱动和普通产品入口仍须分别分析。[六命令契约](https://github.com/TrillionniumFoundation/Hepta/blob/a7a68d6f06dac75012c8d49970a3984231c27a42/docs/HIA_AGENT_STDIO_NATIVE.md)

仓库还已有 HIA 原生的 Core 与服务内部组件，并非只剩一个玩具标量编译器。例如预算、日志请求绑定、slot 决策、调度、名义类型相关构件已存在真实 HIA 执行路径及调用者测试。现有两图像原生 CLI 的控制路径与 15 项动作也应计入已实现能力；其外部语义函数、JSON、文件策略与持久化适配仍不能一起算作 HIA 自持有。[组合原生集成](https://github.com/TrillionniumFoundation/Hepta/blob/a7a68d6f06dac75012c8d49970a3984231c27a42/docs/HIA_COMPOSITE_NATIVE_INTEGRATION.md)、[Core 支持矩阵](https://github.com/TrillionniumFoundation/Hepta/blob/a7a68d6f06dac75012c8d49970a3984231c27a42/docs/HIA_SELFHOST_CORE_SUPPORT.json)

### 4.2 整套闭环需要逐层验收

| 层次 | 当前判断 | 关闭标准 |
|---|---|---|
| 用户 HIA 程序直接机器码 | 有真实路径 | 每个公开 profile 的源语义、生成和执行契约均可追踪 |
| 编译器有限源码自举 | 已有固定点与修改源码固定点 | 扩容、模块边界和新能力也通过原始 cold 资格 |
| HIA 实现后端局部功能 | x64 路径及 ARM 编码/对象功能已有进展 | 解析到 ABI、指令、对象与装载的剩余实际所有者均迁移或明确保留 |
| Core 与服务组件原生化 | 多个实际组件已实现 | 原调用者行为、错误顺序、并发、持久化和恢复语义全部保持 |
| 普通产品命令与 MCP 服务 | 仍有 Python/Rust 实际职责 | 用户正常入口无需绕到特殊演示路径即可满足同等契约 |
| 作者工具闭环 | 仍有 Python 生成器维护规范性 HIA 源 | 要么 HIA 成为规范性源，要么生成器本身也具备相应原生闭环 |
| 构建、安装、升级、恢复 | 部分独立路径有验证 | 干净环境、真实打包、升级失败与回滚均有原始证据 |

特别要区分**运行时所有权**和**作者工具所有权**。一段由 Python 生成器生成、随后确实以 HIA 机器码执行的程序，运行时可以已经属于 HIA；如果每次维护仍必须依赖那个生成器，就不能同时声称作者工具闭环已完成。删除旧代码之前必须先完成原入口的行为替代，而不能靠删目录提高 HIA 文件占比。

B1=B2=B3 也不消除“编译器信任链”问题。多样化编译或独立语义检验处理的是另一类保证，应与固定点分开。DDC 是可参考的独立验证方法，而不是给现有固定点追加一个未经执行的结论。[DDC 原始研究与说明](https://dwheeler.com/trusting-trust/)


## 5. Agent 接入、上下文优化与 Runtime

### 5.1 入口已经存在，下一步是把契约做完整

现有 HIA 工具目录包含 11 项有版本的工具与有限资源。Runtime 负责把这些能力以固定接口接给 agent。MCP 的工具列表、输入 schema、工具结果和能力发现适合传递一门新语言的用法；它们不会自动赋予模型正确语义，因此仍需要可运行的小例子、明确的 profile/target 支持矩阵、容量限制及结构化错误。[Runtime HIA MCP 契约](https://github.com/TrillionniumFoundation/hepta-runtime/blob/c3ad0db7857a8f257a8f8f4ba42f0a8ba409d876/docs/HIA_AGENT_NATIVE_MCP.md)、[MCP 官方工具规范](https://modelcontextprotocol.io/specification/2025-11-25/server/tools)

建议 agent 看到并操作的是：源程序与类型约束、当前目标与可用 profile、构建/证明/评估请求、不可变产物身份及明确的失败信息。机器码后端负责生成与证明的实现，不应让模型通过猜测未声明的加载参数来使用能力。

这次 Runtime 新增显式选择 selfhost-scalar-shared-execution-v1：必须同时具备匹配的 compiler/source pins 和 shared-delivery 选择，禁止与 ARM 选择混用；调用者参数不能悄悄更改服务端后端。默认配置省略该字段，已有工具名、持久 key 所有者与默认行为保持。请求、后端选择和执行证明的主体必须绑定在一起。[提供者实现](https://github.com/TrillionniumFoundation/hepta-runtime/blob/c3ad0db7857a8f257a8f8f4ba42f0a8ba409d876/src/mcp/hia_provider.rs)

本轮联调脚本新增的是一条实际 stdio/SSH 执行生命周期：对任务私有的纯 u8 函数构建候选，经实际服务 evaluate/adopt，再验证租约、回滚、释放、旧 CAS 拒绝和重启后的同 key 回放。独立预期不能由被测后端自己的输出提供；已审脚本保留 256 输入的独立算术结果、完整 RAX 和高位参数控制、真实加载字节与原始查询。**脚本已审查与 source controls 通过，不等于实际联合运行已经通过**；最终运行状态见第 11 节。

外部 MCP 客户端或桥接层由 Rust/Python 实现，并不妨碍 HIA 成为独立语言，也不必然妨碍 HIA 编译器自举。只有把验收范围扩大为“整个 Runtime 产品都由 HIA 实现”时，这些外部所有者才一并成为迁移对象；不能把两种目标混在一起。

### 5.2 新上下文中的 agent 已有一次实际观察

保留的历史实验固定于 Hepta 89028d51093ad1f2aa4010bda62d7ae2c4285cb6 和 Runtime 6774115f7563ec69d32bd4ee0d83eb5119c2ddf0。新会话 agent 只获得数学任务 ((x XOR 90) + 17) modulo 256、固定入口与 30 分钟/60 次工具预算，通过真实工具与资源完成一个候选，实际使用 53 次调用、743 秒。独立消费者另外检查了 256 个 Core 期望、5 项 fresh SMT 义务及 1024 次完整 RAX 原生执行，执行前后 sealed/live 字节一致。[原始试验说明](https://github.com/TrillionniumFoundation/Hepta/blob/a7a68d6f06dac75012c8d49970a3984231c27a42/docs/audit/evidence/fresh-agent-890-677/README.md)

它支持“模型可以在上下文中通过工具学会一个有限 HIA 任务”。它不证明模型训练中从未见过 HIA，也不证明对任意程序、错误修复、多目标或长程工程均可靠。模型 token 与费用未知，必须记为未知；这份旧提交实验不能标成 a7/c3 新实验。

### 5.3 推荐的优化分工

Agent 负责算法、数据结构、数据布局、分块、显式机器计划和候选选择；后端负责确定性翻译和目标约束；独立验证与测量决定候选是否可接受。这能把优化意图放在可读源码/计划里，但不能消除代码生成、寄存器分配、调用约定、对象/链接或加载器的责任。

下面是后续验收应覆盖的结构，不能将图中的每一条边都当作当前已完成能力。

```mermaid
flowchart TD
    A["Agent 与 NDU 策略"] --> S["HIA 源码和显式候选"]
    S --> C["确定性检查与汇编"]
    C --> P{"语义、机器码和 ABI 义务"}
    P -->|拒绝| A
    P -->|通过| E["私有环境实际测量"]
    E --> G{"成本和发布契约"}
    G -->|拒绝| A
    G -->|通过| R["版本发布与可回滚租约"]
    R --> A
```

编译器优化并非天然“不可验证的黑盒”。可以选择很小的机械后端以降低信任复杂度，也可以对某些优化建立验证或逐次翻译检查。CompCert 给出的保证恰好说明：被验证的编译变换与明确的保证边界可以并存。[CompCert 正确性保证](https://compcert.org/man/manual001.html)

## 6. NDU 的可行作用与尚未证明的收益

NDU 更适合决定“下一步做什么”：选择值得投入的内核、对失败候选分类、安排证明与测量顺序、分配搜索预算、选择数据布局或目标方案、停止收益不足的搜索。这些决策可通过减少无效编译/证明、找到更好算法而改善总代价，属于宏观优化。

现有保留实验有 64 个匹配的有限选择器案例，模型调用为 0。完整选择调用耗时中位数为：普通路径 0.0507015 毫秒，NDU 路径 11.865674 毫秒；NDU 在这 64 个案例中均更慢。这说明这组实现的额外策略成本没有产生该任务的净速度收益；它不能支持“已经学会全局代码优化”，也不能推翻未来在昂贵搜索任务上的可能作用。当前这个 profile 对每个可行候选使用同一个保守标量成本，普通路径和 NDU 最终选中了同一候选；这组 NDU 没有增加决策信息。该结果是历史有限选择器观察，不是 a7/c3 新运行。[原公开结果与成本边界](https://github.com/TrillionniumFoundation/Hepta/blob/a7a68d6f06dac75012c8d49970a3984231c27a42/docs/HIA_NDU_SCALAR_CONTROL_RESULTS_20261108.md)

应分别报告至少三种量：

- 目标程序运行时间、内存、能耗或延迟分布。
- 候选生成、模型调用、构建、证明、测量和发布的成本。
- 在预期调用次数与设备分布下，优化能否收回成本。

时间口径可以写成：N ×（原程序耗时 − 新程序耗时）− 搜索/构建/证明/发布的时间成本。金额、token、能量应另列，不能把美元、token 与纳秒直接相加。若某项成本未知，应保留未知。本轮 c3 场景允许产物大小不变，是执行闭环验收，不会因此制造“性能优化”或“净收益为正”的结论。

下一次 NDU 验收需要真实 agent 多步任务、同等预算的普通策略、多个任务与目标、失败和超时成本、预先约定的停止条件，以及独立的运行时测量。只优化测试分数、取消昂贵的必要证明、增加预算后冒充原预算成功，都不能关闭这个 blocker。


## 7. 形式化验证、安全性与编译器信任边界

### 7.1 应该承诺“明确性质的证明”，不能承诺无条件绝对安全

形式化证明需要明确程序、性质、语义模型和假设。对一段有限纯函数，可以证明所有输入上的函数结果；对某个借用规则，可以证明该模型内的内存约束；对固定机器码，可以证明其抽象执行与 Core 等价。它们不是同一项证明，不能用一个 UNSAT 结果代替整个系统的安全结论。

本仓库的有限 Core、供给对象字节、最终图像与部分 ABI 义务有实际价值，sealed/live 可执行字节前后检查也缩小了“证明的是 A，运行的却是 B”的差距。但仍有几条必须独立闭合：

| 保证层 | 要回答的问题 | 不能替代它的证据 |
|---|---|---|
| 程序规格 | 源程序是否表达了用户真正想要的行为 | 编译器成功或机器码与错误源码等价 |
| Core 语义与约束 | 类型、借用、控制流和效果约束是否成立 | 仅看几个测试样例 |
| 代码生成与对象格式 | 每条实际转换是否保留规定语义 | 抽象模型存在若干定理 |
| 最终链接与 ABI | 重定位、调用方约定、寄存器与栈是否满足契约 | 仅验证未链接对象中的部分字节 |
| 装载与执行身份 | 实际被调用的内存是否仍是已检查字节 | 构建时文件 hash |
| 服务与持久状态 | 请求、预算、租约、并发、回滚与恢复是否一致 | 单个纯函数的等价证明 |
| 系统环境 | OS、硬件、外部库与设备假设是否成立 | 语言层定理 |

已有 Lean 抽象模型中的定理，不能不经实现对应证明就推广到完整 Python/HIA 编译器、全部 Core 操作、完整 ISA/ABI 或服务状态机。SMT 查询 hash、查询文本与 UNSAT 回执有助于复核；它们本身并不是由一个独立小型 checker 验证过的证明证书。

下一步应缩小并明确可信计算基：规范语义、前端和降级器、解码器、证明生成与 solver、对象/链接/加载器、OS 与硬件分别列出；能通过独立 checker、逐次翻译验证或实现精化证明移出的部分才移出。原生 helper 的匿名 RX 装载器仍是受信任的执行机制，不能称为 OS 隔离沙箱。


当前已有一条明确的 ARM 供给对象证明路径，不应把它遗漏为“只有对象生成”：管理员可以显式选择 hepta.hia.arm64-scalar-supplied-object-semantics.v1，再请求 lowering_refinement。独立 checker 读取既定 Core 与实际 ELF/Mach-O 对象，覆盖可满足的调用前提、已初始化私有栈访问、整数保存状态与栈指针、恢复 LR 后正常返回、完整零扩展 x0 结果五项有限模型义务。默认仍是 Core-only；encoding 重新推导、behavioral equivalence、evaluate/adopt/rollback 在这条 ARM profile 中仍不可用。它不重新调用 producer 来代替供给字节验证，也不构成目标设备执行、全部 ISA/ABI 或整套产品的证明。[精确 Runtime 契约](https://github.com/TrillionniumFoundation/hepta-runtime/blob/c3ad0db7857a8f257a8f8f4ba42f0a8ba409d876/docs/HIA_AGENT_NATIVE_MCP.md)、[Hepta 供给对象 checker](https://github.com/TrillionniumFoundation/Hepta/blob/a7a68d6f06dac75012c8d49970a3984231c27a42/hepta/hia_arm64_object_validation.py)

### 7.2 与 Rust 的比较需要同一口径

普通 Rust 的类型和借用检查主要处理一组语言层安全约束，不能自动证明任意业务逻辑、数值算法或分布式协议正确。对于“全部 u8 输入必须满足某一数学关系”这类性质，受限 HIA 的显式功能证明可以比仅编译普通 Rust 得到更强保证。

但 Rust 也能结合 Verus 等验证工具；其证明同样有可信计算基和环境假设。公平比较应是相同程序、相同性质、相同外部调用和相同目标 ABI。HIA 使用有限纯函数 profile，不能与允许任意 FFI 和 unsafe 的完整 Rust 产品直接做整门语言排名。[Rust 官方未定义行为说明](https://doc.rust-lang.org/reference/behavior-considered-undefined.html)、[Verus 的可信计算基](https://verus-lang.github.io/verus/guide/tcb.html)

“原生汇编性能与强静态保证兼得”对具体性质是可能的：若证明在构建时完成，程序不一定需要为那项保证在每次运行时付费。但不能保证所有检查都可静态消除，也不能免费获得任意系统的终止性、并发正确性、侧信道隔离或外部环境正确性。

### 7.3 降低黑盒风险的实际办法

公开的确定性后端、可追踪机器计划、独立反汇编/语义模型、精确源到图像绑定、可重现构建、修改源码后的固定点、必要时多样化编译，这些措施分别消除不同风险。agent 本身可以保持不可信：它提出候选，受信任的小检查路径决定是否接受。

不过，让 agent 在上下文中完成优化，只是改变“谁提出优化方案”。如果验证器、规格或生成器有错，模型没有自动补上保证。CompCert 与 Verus 的官方说明也明确各自保证范围及信任假设，应以同样严格的口径描述 HIA。[CompCert](https://compcert.org/man/manual001.html)、[Verus](https://verus-lang.github.io/verus/guide/tcb.html)


## 8. 性能：已看到哪些优势，不能推出什么

### 8.1 当前汇编器没有已证明的普遍全局优化优势

跨函数内联、常量传播、循环变换、向量化、寄存器分配、布局和链接期优化是不同层次的工作。传统 C++/Rust 工具链已经能做跨模块优化；LLVM 的 LTO 明确包含链接阶段的跨模块分析与优化。HIA 的独立机器码生成并不会自动获得更好的全局解。[LLVM LTO 文档](https://llvm.org/docs/LinkTimeOptimization.html)

对固定 ISA 和程序，HIA 与 C++/Rust 可以产生完全相同的机器码，因此不存在“语言身份本身保证每个程序更快”的逻辑。agent 可能利用任务特定知识选择更好的算法或布局，这是值得做的方向；结论应落到具体工作负载、预算、目标和实测分布。

### 8.2 保留的三内核实测是混合结果

已审保留实验包含 5 个方案、3 个小内核、31 轮，共 **465 条计时记录**。下表是每次调用中位数，单位 ns；各臂按原协议分别冻结，改进臂与既有 baseline 臂不应被统称为同一源码提交，完整逐臂身份以原包 MANIFEST 为准。它属于原记录的源代码与工具链，**不是 a7/c3 的重新测量**。

| 小内核 | HIA leaf v2 | HIA leaf v1 | HIA canonical | C++ | Rust |
|---|---:|---:|---:|---:|---:|
| affine | 1.247646 | 1.517889 | 4.823960 | 1.248942 | 1.230754 |
| quad | 1.492222 | 1.864026 | 4.705871 | 1.583920 | 1.577922 |
| bitmix | 1.788499 | 1.961163 | 4.850295 | 1.655096 | 1.981658 |

配对比率比“分别取中位数后相除”更适合利用同轮控制。leaf v2 / 对照的保留区间如下；小于 1 表示 leaf v2 在该口径更快。

| 内核 | 对 C++ 的配对比率及 95% 区间 | 对 Rust 的配对比率及 95% 区间 |
|---|---|---|
| affine | 1.040226 [0.995461, 1.059275] | 1.049308 [1.023338, 1.069440] |
| quad | 0.945813 [0.920519, 0.991405] | 0.945291 [0.923460, 0.976140] |
| bitmix | 1.070743 [1.030320, 1.095770] | 0.897412 [0.884600, 0.930279] |

因此，quad 对两个控制有优势；bitmix 对 Rust 有优势、对 C++ 落后；affine 对 C++ 区间跨 1、对 Rust 落后。canonical 在这组内核中明显更慢。配对比率与上一表中位数的比值不同不是数据冲突，二者统计量不同。

这些是微小标量内核和特定调用 ABI；共享 CPU、频率与共租资源未完全控制，区间是逐项区间，模型/搜索/构建/证明/发布成本未计入 runtime-only 时间。leaf 方案的结果也不能自动借给当前 selfhost canonical 或默认 MCP 路径。对应的[保留三内核记录](https://chatgpt.com/library?file_id=libfile_fde3_f-1d99e4eceae08191b749793fb54b43d9_8da960a3c0b48191a74898256d846263&account_id=personal)尚无本仓库中的公开原件路径。这里明确标为私有保留观察；不能用较旧的公开单内核实验代替它。

下一轮性能工作应先扩大实际内核和数据规模，固定可重复控制，分别考察循环、内存带宽、调用、SIMD、并发和真实应用瓶颈；同时把优化成本与预期调用次数一起报告。只追求几个 ns 级例子而不解决当前完整产品路径的开销，无法支持用户提出的整套性能目标。


## 9. 跨平台与局域网设备

“一套代码”需要区分三个目标：同一份平台无关源程序可为不同目标生成产物；同一套应用可通过不同系统适配层运行；同一份二进制可直接在所有设备执行。HIA 对第一个目标已有有限实证；第二个目标需要继续补系统接口；第三个目标不适用于 x86-64/ARM64 及 Linux/macOS/Android 之间的本机机器码。

| 目标 | 已有能力与观察 | 未闭合部分 |
|---|---|---|
| Linux x86-64 电脑 | 自有指令/ELF 路径、有限自举、原生入口与实际纯函数执行 | 完整产品服务和作者工具闭环 |
| Mac ARM64 | 受限无符号标量 Mach-O；历史真实机器调用、整数 ABI 与加载字节观察 | 一般 Core、全部系统接口、原生 ARM 编译器和完整发布 |
| Android ARM64 手机 | 受限标量 ELF；历史 freestanding 产物通过实际手机执行 | Bionic/JNI、App 生命周期、系统权限、GPU/NPU、手机端完整编译工具链 |
| 更宽 Linux AArch64 | hosted Core v1–v8 对象路径，覆盖更多 CFG、调用、字节和借用；有 34 组 Clang 编码对照及 467 个 QEMU 正例 | 这些模拟/编码观察不能替代所有真实 ARM 设备；不等于 HIA 自举 A64 后端 |
| Windows、iOS、其他 ABI | 不能仅因 CPU 为 x64/ARM64 就推定支持 | PE/COFF、系统 ABI、安装/签名/沙箱和发布验收等 |

较早公开的 890 源码三平台实验有 11 个程序、22 个冻结 fixture、每个平台 868 次调用，共 2604 次。另有固定于 a662e1d5572904ffc9cc2861351a81300c2e35cf（tree 6a6d25bce5e81493d991bae0416bdd1c8075da76）的已审保留六端点实验：AI395、ROG、台式机、Pocket4 的 Linux x64，加上 Mac ARM64 和 razr Android ARM64，每端点同为 868 次，共 **5208 次**。[追加三台 Linux 原档与六端点汇总](https://chatgpt.com/library?file_id=libfile_fde3_f-2f66f8af2db481919e51958faebbc273_8da960a3c0b48191a74898256d846263&account_id=personal)与原 a662 三平台档共同支持这一六端点观察；不能把追加包说成单独包含全部六端原件。对应新原件尚无本仓库公开路径，属于私有保留观察。两轮是不同源码身份与原始证据；不能相加后说成 a7 的设备验收。本轮 a7 的编码器和对象封装资格没有新增 ARM 设备执行。[较早公开的 890 平台摘要](https://github.com/TrillionniumFoundation/Hepta/blob/a7a68d6f06dac75012c8d49970a3984231c27a42/docs/audit/evidence/final-89028d51/PLATFORM_SUMMARY.json)

历史 Mac 观察包括整数寄存器/栈、对象到链接产物到实际加载字节及 RX 映射。历史 Android 观察包括整数 ABI 和加载字节，但映射权限没有独立观察；不能把 Mac 的 RX 观察复制过去。手机实验使用 XT2551-3、Android 16/API 36 的具体环境；它不是 Bionic/JNI App 接入、不同 page-size 设备或 NPU 推理验证。Android 的 ABI 和平台约定是独立要求。[Android NDK ABI 官方说明](https://developer.android.com/ndk/guides/abis)

更宽 Linux AArch64 路径和 Mac/Android 窄标量路径必须分别列出：前者的能力不能自动借给后者，Mac/Android 硬件证据也不能替前者证明完整 Core。现有目标约束和 scratch/保留寄存器、栈对齐及容量检查有意义，但每函数栈容量和探测不等于整个调用图的栈界限或终止性证明。

新 ARM HIA 组件运行于 Linux x64，属于跨目标产物生成。把现有编译器前端搬到 ARM 上运行，也不会自动改变其内置 x64 代码生成：需要将目标后端拆分并为 ARM 生成链建立独立的宿主/目标矩阵。

建议长期采用共享语义 Core、分别声明的 target/ABI、目标特定对象与系统适配、同一组跨平台契约测试。对你局域网内的设备，验收应按“设备的实际 OS + CPU + ABI + 运行入口”登记；机器名本身不能决定兼容性。

## 10. 本轮实际实施的改动

### 10.1 合并实际主干语义并修复原调用路径

Hepta 集成候选先基于实际 main 整合已有原生执行、ARM 证明与后端分支，解决真实冲突，并保留主干新增的执行/日志约束。显式 backend/target 的闭集合验证在输入处理前发生；默认省略字段与显式无效值分开。请求日志绑定增加所选择执行后端的身份，不改变默认请求所有者。缺失的安装资源已补入原始对象验证 fixture 集，原调用者仍接受相同约束。

父提交 9d59 的原完整源码 CI 暴露了测试 harness 的 addTests 支持缺失；两条原 CI 各自 566 项、各 1 失败，均保留。a7 修正该 harness 并保留对不完整、失败、跳过等结果的拒绝控制。另一个新断言的缩进错误也保留原始失败后修正，没有把测试删掉或降低分母。

### 10.2 新增 HIA 原生 ARM 对象封装所有者

a7 在已有 HIA 指令编码器旁加入 HIA 对象封装程序，让 Android ELF64 和 macOS 13 Mach-O 的 header、section、symbol、string 与 padding 字节由 HIA 生成，并要求两份原生图像来自同一个 B3 编译器身份。[对象封装契约](https://github.com/TrillionniumFoundation/Hepta/blob/a7a68d6f06dac75012c8d49970a3984231c27a42/docs/HIA_ARM64_NATIVE_OBJECT_CONTAINER.md)

范围刻意明确：primitive v8、一个函数/一个基本块、最多 6 个 u8/u32/u64 参数、最多 64 个 const 和 wrapping add/sub/mul 操作，无导入、重定位、效果或调用。实际原生资格覆盖 22 个对象、边界控制和真实 sdist → wheel → 隔离安装后的使用。

Core 准入、SSA/slot 遍历、封送、文件持有和发布仍有 hosted 责任；没有将新路径设为默认 CLI/MCP，也没有扩大更宽 Linux A64 路径。完整对象字节由 HIA 产生是实质进展，仍不等于整个后端都由 HIA 持有。本轮没有把这六项封装测试称为新的 ARM 目标执行或机器码 refinement 证明。

### 10.3 Runtime 增加真实执行配置及联调

Runtime c3 配对固定到 a7 的源码与能力目录。三个 source/control 分组实际通过 11/11、61/61、29/29；显式执行 profile 的 closed enum、配置互斥、工具目录、请求绑定、响应身份和实际路由均有对应控制。

新联调路径保留原 worker/transport/scene 限制，不把持久服务 key、预算或 slot 所有者换成测试替身。原六项非执行证据控制只检查数据拒绝条件，不冒充真实 native 结果。完整 Rust 与真实 hosted stdio/SSH 结果须以其独立运行终态为准。随后私有两种 Rust 模式已各通过 75 项；独立官方 HIA Rust 也各通过 75 项，官方 common 通过；新增 audited execution 场景前的返回类型错误保留为原失败，后继46ee已发布，原 broad 三个 job 最终 CANCELLED。[Runtime 实现与契约](https://github.com/TrillionniumFoundation/hepta-runtime/blob/c3ad0db7857a8f257a8f8f4ba42f0a8ba409d876/docs/HIA_AGENT_NATIVE_MCP.md)


### 10.4 46ee/a7 的真实有限执行闭环

46ee 的三条 HIA 专项原运行已各自成功，实际源码配对仍为 46ee/a7：[common run 48932744556](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/48932744556) 完成 10/10，[audited run 48932744663](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/48932744663) 完成 37/37，[HIA Rust run 48932744560](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/48932744560) 在两个 feature 模式分别完成 75/75，含两项真实注册 router 回归。两条联合原冷门各保持 11/11、语言门各为 1242/1242。完整原日志、ZIP 全包 CRC 与成员哈希均已保留；artifact 名称包含 prospective merge 499bae，但原 checkout 日志与报告确认联合场景实际运行的是 46ee/a7。

新增执行场景通过实际 Rust stdio→SSH→固定 selfhost worker，在一次性私有 slot 内比较两个写法不同但均实现 (x+7) mod 256 的纯 u8 程序。两次评估与三次未来租约调用分别启动五个 child；每个 child 在执行前留下五项 fresh supplied-byte SMT 义务与实际完整可执行区域绑定，原件共保留 45 份查询文件，其中本次五个执行 child 对应 25 份。内容寻址使这些查询只有五个不同字节摘要，不能把去重后的内容数量与实际求解/进程次数混用。原记录包含 2060 次完整 RAX 探测、512 次工作负载返回和3次未来租约返回；26个 owner 的回放前后完整库存相同，旧条件 CAS 被拒绝，rollback仅改变未来调用，最终恢复baseline且0租约。169项只读一致性核对覆盖50个选定原成员，未新增native或SMT运行。

这是一条限定范围的执行闭环。完整RAX与读取实际RX字节的原记录没有取消调用约定、活跃栈、受控加载器、Python模型和Z3的信任前提；完整硬件ISA、全语言、并发、故障、信号和侧信道仍未被证明。该场景允许 unchanged，评价指标为 artifact_bytes；两份 shared ELF均为13168字节，结果是unchanged。原 object 从872字节减到824字节，最终text从214字节减到167字节，这是另外两个尺寸观察，不能替代本次预先选定指标，也不证明运行时间或能耗收益。原成本账本将外部成本与完整搜索成本标为不完整，净优化收益未证明；私有slot操作不是生产激活，也不是NDU总体收益或代表性性能比较。

### 10.5 新的有限 HIA ARM64 整函数 lowering

独立后继 0aaaec24339c107a0319d8a26d692bd4eb921e26 / tree ed7f42ddaab997510c212df12e61320ae969f964 将有限 ARM64 单函数的 SSA 名称解析、操作数选择、slot/frame 分配和指令文本进一步交由 HIA 处理，并与既有 HIA 对象封装组件按同一编译器身份组合。它保留 hosted Core 准入、参数封送、产物持有与发布责任；默认 CLI/MCP 和更宽 AArch64 路径不因此改变。原 DevelopmentOnly 7 项结果不等于新源码的冷启动或目标设备执行。

随后唯一原 source-tree cold ce26 已取得权威 PASS，完整原摘要亦已按字节 SHA 读回核对：72.4948 秒，原 180+3 秒边界，11 项 outer 与 5049 项 nested 全通过，B3 仍为 9f5b9d548974b60156912bc56a9660a62a87b8021f8be3db305ad99d0c0e9c3e。该次完整 3201 文件/83402141 字节清单 SHA256 728678ca066022111206dccf1d6fa2f1f8fe9b877b1d7d875f02950749b8bee3 与已发布 ed7 tree 逐项相同；正式内层通过不包含 Git 元数据的 source_export 验收。实际外层工作目录的 Git HEAD 仍是 c6，index/tree 为 ed7，差异如实保留；不能把它描述为 clean HEAD 0aaa。此前 Git 准备失败、已封住未来启动的未知 metadata 请求及 desktop 的 fetch 超时均不计入 cold 尝试。

同一源码随后完成唯一 matching-source 后继控制：7 项 Source 与 7 项 Native 共 **14/14、0 skip**，unittest **5.017 s**、whole **5.840311115 s**，原 command150/whole180/cleanup3 与内部限制均不变。两份 HIA owner 使用同一次 matching cold 的 B3 构建，实际产生 22 个 fixture 对象，并通过真实 sdist→wheel→隔离安装后的两个目标对象使用。完整两份原摘要按其字节 SHA 读回后，16 项来源、预算、计数、同编译器和范围交叉核对全部通过；这次读回没有重新执行 native 或 solver。该资格没有 ARM 目标执行、机器码 refinement 证明或全后端闭环声明，也没有改变 46ee/a7 的 Runtime 配对。[原公开投影](evidence/0aaaec2-scalar-lowering-qualification.json)保持提交时 `draft_for_review` 字段和原始字节，根代理对原件的复核状态单独记录。该源码自己的原 hosted Core 四项 job 在保留的07:32 UTC观测仍queued；private PASS不改写为完整官方CI通过。

### 10.6 对 22 个保留 ARM 对象的独立证明

后续独立验收读取 0aaa 对应的 **22 份实际保留对象**，没有重新调用 producer 发码，也没有执行 ARM 目标指令。Mac Mach-O 与 Android ELF 各 11 个对象，分别通过一项原始目标门；每个对象有五条义务，共 **110 条查询执行记录、28 份不同 SHA256 的查询内容**。两目标各自保持 180 秒资格与 3 秒清理边界，每次公开证明 CLI 仍限制 15,000 毫秒，原持有进程均完整退出且清理确认。两目标实际 worker wall 分别为 4.313569986 秒和 4.278955532 秒；这不是目标程序性能测量。

五条义务检查：调用前提可满足、栈访问处于已初始化私有 frame、整数保存状态和 SP 保持、直线执行恢复 LR 后返回、完整 x0 等于 Core 结果的零扩展。这是明确位向量模型与前提下的输入性质，cases 文件只保留输入来源，未当作目标执行结果。它们没有证明整个 lowerer、所有程序、完整 ISA/ABI、浮点/SIMD、最终链接图像、装载图像或设备执行。CPython、独立解码/语义模型、Z3、OS 和硬件仍属于相应信任边界。

原 cec9 摘要绑定完整双 owner 选择与计数，没有绑定整个原始 Core/cases/object 表或原 manifest 的完整字节摘要。此次证明绑定本次捕获、与保留 producer receipt 和原 owner 选择一致的字节；**不能补写为自 cec9 起连续原始文件保管已获证明**。首次 metadata 准备对系统 Python 误用私有文件 owner 约束而失败，发生在对象捕获和 solver 运行之前；原失败保留。修正为固定 root-owned 系统解释器增加独立严格读取，私有对象与源码约束没有放宽。

[公开说明](evidence/0aaaec2-retained-arm64-proof/README.md)、[逐对象结果](evidence/0aaaec2-retained-arm64-proof/summary.json)、[包清单](evidence/0aaaec2-retained-arm64-proof/manifest.json)和[原始 Core、对象及 SMT2 复核包](evidence/0aaaec2-retained-arm64-proof/Hepta_HIA_0aaa_Retained_ARM64_Object_Proof_Public_20261212.tar.gz)一并提供。压缩包 39,217 字节，SHA256 **17774f7636cbf1255dfec3e6ba8a1a91620f7fb1b30a4b47cd8fc36a65e425a7**；75 个成员包含 11 Core、11 cases、22 对象、28 去重查询及 summary/manifest/README。公开包省略私有原进程与完整报告；公开摘要不授予执行或生产激活权限。

## 11. 本轮资格、原始失败与外部状态

### 11.1 a7 的实际本地结果

| 资格 | 结果 | 实际耗时与身份 |
|---|---|---|
| Fresh cold | 11/11 outer、5049/5049 nested、38/38 phases PASS | 原 CLI 74.640135792 s；180 s + 3 s cleanup |
| Workflow controls | 16/16 PASS | 2.0647 s；与下面部分内容重叠 |
| Source/Core VM controls | 53/53 PASS | 4.9409 s；先前 2 项失败的尝试保留 |
| HIA ARM 编码器 native | 6/6 PASS，attempt 02 | unittest 3.905 s；whole 4.595936712 s |
| HIA ARM 对象封装 native | 6/6 PASS | unittest 3.877 s；whole 4.661678397 s |
| 显式 selfhost execution | 10/10 PASS | unittest 58.369 s；whole 59.103540036 s |

各分母互相独立，嵌套检查、phase、source 和 native 不相加成一个“总通过分数”。三组 native 资格使用同一份实际 a7 cold 和同一 B3，完整源码、HEAD、index 和方法前后稳定。编码器与封装的新聚合预算为 command 150/whole 180/cleanup 3 秒，执行模块为 300/330/3；原内部 package、compiler、context 和 refutation 限制未改变。不能把较宽聚合预算说成“原超时重跑后通过”。

编码器首次尝试在 setUpClass 失败，实际运行 **0 个测试方法**：任务私有源文件 mode 0664 被现有普通文件读取约束拒绝。后续先核对全部 3195 个 tracked regular files 的内容、Git mode、owner 与单链接属性，仅清除 group/world write 位，3182 个文件改变文件系统写权限，源码字节、Git 执行位与 owner 均未改变。guard 没有被放宽；原失败及 fixture 保留。独立 attempt 02 才得到 6/6 PASS。公开摘要同时记录两次，不把第一次重命名为成功。[本轮完整公开摘要](evidence/a7a68d6-qualification-summary.json)

### 11.2 官方 CI 与 Runtime 配对状态

<!-- CI_SNAPSHOT_START -->
本节更新至 2026-12-12 07:54 UTC；各 job 的原始身份和具体观测时间分别保留：

- a7 两条原 Core 源码 job 均为 SUCCESS。完整原日志分别为 push job 150464693955：576 tests / 540.845 s / OK；PR job 150464700762：576 tests / 863.287 s / OK。
- a7 两条原 Core native job 已结束，均为 **FAILURE**：每条前 44 个主步骤成功，第 45 步的 CLI 测试失败，后 26 个主步骤跳过。push job 150464694306 为 24 tests / 18.846 s / 1 failure；PR job 150464700940 为 24 tests / 18.772 s / 1 failure。旧测试只传 ARM target，保留默认 native x86 backend，却期待 ARM helper 拒绝消息；现有显式 backend/target 检查先返回 “the selected backend requires target x86_64-unknown-linux-gnu”。后继 c6d 已修正测试的语义分组，保留实际拒绝、无输出和禁止回退要求；原失败不改签。两条原日志、artifact 身份和后续跳过步骤已记入[完整终态摘要](evidence/a7a68d6-hosted-native-terminal.json)。
- PR 原运行的 checkout 是 0aea1da8c5a6067204d58c41f8fa8b845947bd08，其 tree 经独立 GitHub GET 确认为 2d904fd4dfbccc3442c0aeeeb150f291dd03f042，与 a7 完全相同；这不是同一个 commit。formal、NDU 与 dynamic 原检查已观察成功。
- Hepta 最小后继 [c6d8ea6d0a6406a43aaa4227992510ee8f3374d3](https://github.com/TrillionniumFoundation/Hepta/commit/c6d8ea6d0a6406a43aaa4227992510ee8f3374d3) 的 parent 是 a7，tree 为 091c5aa3a13fd750f8796743bd210524ee4c8cd1。仅 README、CLI 测试及官方 source contract 改变，生产模块和能力目录字节未变。原 CLI 模块 **24/24 PASS、0 skip**（21 native / 3 source），whole **8.504890987 s**；保留 build 60 s、test command 150 s、whole 180 s、cleanup 3 s 与原内部限制。该次明确为 **DEVELOPMENT_ONLY**：运行时 HEAD 仍为 a7，工作树/index 为后继 tree，3195文件前后稳定；使用原 a7 B3，该次没有执行新的 matching-source cold。新 Core push run48934945442 / PR run48934949206 在保留的05:20 UTC历史观测中仍queued；后续原始终态另列如下。[公开CLI摘要](evidence/c6d8ea6-cli-refusal-summary.json)
- c6d 随后完成自己的独立 matching-source 资格，实际 HEAD/index/source 均绑定已发布 c6d/tree091c。原 cold job **1a268bc9c73-10ced-c861** 为 **11/11 outer、5049/5049 nested、38/38 phases PASS**；原 CLI wall **75.924243340 s**，180+3 秒边界不变。B3 SHA256 仍为 **9f5b9d548974b60156912bc56a9660a62a87b8021f8be3db305ad99d0c0e9c3e**，但新的 cold report SHA256 是 **68ff173cae0aa0c08440fa3ac1261964b9af6381f991f0cbf0cfe2495f608b77**，未借用 a7 报告。原 CLI job **1a268c4f8d1-10ced-c930** 使用同一次 cold 构建，实际 **24/24、0 skip**，unittest **8.867 s**、whole **9.563234833 s**；command150/whole180/cleanup3 及原内部限制不变，真实 wheel 安装控制明确为 **MATCHING_SOURCE_COLD_BUILD**。3195 文件、HEAD/index、方法和工具前后稳定。此前 DEVELOPMENT_ONLY 与 a7 原失败均保留；这不等于全套 native delivery、ARM 目标设备执行、完整 hosted CI 或新的 Runtime 配对通过。
- c6d 的原官方 Core push/PR 两组 source 与 native 均已 **SUCCESS**。push 的实际 checkout 为 c6；PR 为 **33c92a35c071d0d3d002789a7a672f1bc917a4fb**，独立 Git 读回确认 tree 同为 **091c5aa3a13fd750f8796743bd210524ee4c8cd1**。原 source 两组分别 **576 tests / 700.217 s** 和 **576 tests / 452.055 s**；每份完整 native 日志保留 **11/11 cold、1242 language、49 个 unittest 摘要**及后续全部步骤成功。特定第45步 CLI 分别 **24 tests / 15.820 s** 与 **24 tests / 13.719 s**，不混用 PR 更早另一24项组的18.504秒。push native 日志 **510368 B / SHA256 17a11ffcf1aea496555dbfb534f9399030987247403f502a4b3750624554d792**；PR native 为 **511455 B / SHA256 a9ff0a3a9eb86c198b156eb76f19487547ad5443abc7e32d94812ea37ddf0223**。原 artifact **16604464374 / 787354943 B** 与 **16604513600 / 787353097 B** 只保留元数据，未在本次复核中下载整包。两条 formal 和 PR NDU 研究检查也已成功；这些独立结果不把 a7 原失败改签，也不改变 Runtime 的 a7 pin。
- Runtime c3 的 source/control 11/61/29 已通过。独立私有 Rust 原资格已在 1783.310 秒内通过，原总时限 2640 秒、jobs=1；all-features 与 no-default-features 各 75/75、0 失败、0 忽略，两项真实 router 回归均成功。5362 个源码文件、HEAD/tree 和工具身份前后稳定。该结果不替代实际 hosted 联调。 独立官方 HIA Rust run **48925914588** / job **150476239021** 也已 SUCCESS，实际checkout精确c3，原日志记录 **75+75**，两项真实router回归均成功。私有与官方结果分别保留，不相加成唯一测试数。
- c3+a7 的原 common run 48925914504/job 150476238089 已获得 SUCCESS，原报告 **10 项检查通过**，包含原 cold、language 和真实 stdio MCP/SSH/native consumer。
- audited run 48925914533/job 150476238328 保留第 12 步 **FAIL/HOLD**。原 artifact 16597353168 为 70,288,495 字节，SHA256 ce947d2ebbd312ee925c430fa08e9f9785d15d70b403bbd3cff49562089ad71a。原报告显示：安装查询已 exit 0，stdout 253 字节、stderr 为空；新增 harness 随后误对 subprocess.CompletedProcess 访问 raw_stderr，引发 AttributeError，新 execution MCP 请求尚未开始。此前 21 项检查通过不能代替这个场景。 安装查询本身已实际发生，不能说整个场景零操作。
- c3原 broad 三个实际job最终均为 **CANCELLED**，不是PASS：PR exact **150476238426**（实际c3）、PR prospective **150476242174**（实际cdd1067a1008fcfbdaf435be0b7ab6a72528e02f）、push exact **150476058925**（实际c3）。push all-features nextest已完成 **2762 passed / 46 skipped**，但后续no-default未完成；两条PR也无完整终态测试摘要。原取消及日志均保留，本轮没有主动取消或重跑旧job。
- Runtime 最小修复 [46ee84c1810709fa28b0791a64f13d8303ffe542](https://github.com/TrillionniumFoundation/hepta-runtime/commit/46ee84c1810709fa28b0791a64f13d8303ffe542) 的 parent 是 c3，tree 为 590467540e01a5463ecd5e3f0514a9b2b744114f。仅两个 Python 测试/联调文件改变；source/control **11/65/29 PASS**，6 个 retained-command 调用站点的静态复核未发现剩余同类接口误用。Rust、catalog、REA 与 **a7** producer pin 未改变。三条 HIA 原运行分别 **SUCCESS**：common 48932744556/150498733835 为 **10/10**，audited 48932744663/150498734350 为 **37/37**，HIA Rust 48932744560/150498733712 为 **75+75**，含两个真实 router 控制。两条联合各自保留 **11/11 cold** 和 **1242/1242 language**。原实际 checkout 是 46ee/a7，artifact 名称中的 merge 499bae 不取代这一来源身份。截至 **07:26:07 UTC**，三个原 broad job 已全部 **SUCCESS**：PR exact **150498814491**、PR prospective **150498814659**、push exact **150498794955**。三个原日志分别记录 all-features **2762 passed / 46 skipped**、no-default **2717 passed / 34 skipped**，Release 与原 release-MCP 控制全部通过。两个 exact 的实际 checkout 是 **46ee**；prospective 的实际 checkout 是 **499bae398ed6739fb0fd8d80b361353311854ea4**，GitHub 原 commit tree 独立读回为 **590467540e01a5463ecd5e3f0514a9b2b744114f**，与46ee同树但不是同一commit。两个exact另保留search-worker原17方法中的1项skip，精确源唯一显式条件为可选pypdf不可导入；prospective事件条件skip也保留。不能把成功写成全仓零skip，或把重复模式/运行相加成唯一测试数。
- 03:51:58 UTC 曾出现 GitHub API rate limit 403；约 04:00 UTC 已恢复读取。工具会话重置后，远端资格继续使用原任务身份，没有重新启动。
<!-- CI_SNAPSHOT_END -->

以前的 Runtime 84b83a352c0ec92070a2f5594007909313318a18 / PR #453 已通过自己的完整原 CI，包含两个 HIA 69 项模式、common/audited 联调及 broad CI；其绑定的是旧 Hepta 7fed 源码。它保留为那个配对的成功，不能代替 c3/a7 的新结果。

文档中的源特定观察不构成生产选择或新执行授权。本轮没有声称激活生产服务，也没有声称单次调用已实际连续执行 40 小时。


### 11.3 后续复核与原 CI 观察

截至 **2026-12-12 09:15:56 UTC**，主干观察仍为 Hepta 4eb5d124、Runtime 7f0d5f16。候选发布与主干合并分别记录。

| 后继 | 已取得的结果 | 尚未完成的结果 |
|---|---|---|
| 0aaa / PR #1287 | 原 push/PR 两个 source job 均 SUCCESS；第 10.6 节两个独立供给对象证明门均 PASS | 原 native jobs 150525336929、150525492825 分别在第 46、59 步运行；整套官方 CI 尚未通过 |
| 3650 / [PR #1289](https://github.com/TrillionniumFoundation/Hepta/pull/1289) | 已发布六命令 discovery 修正；第二次独立 source owner 原 3 项全通过、0 skip，源码与原 Git 元数据前后稳定 | 原 source aggregate FAIL 保留；没有沿用 0aaa 的 cold/native 资格 |
| c220 / PR #1288 | 原 push/PR source 均 SUCCESS；私有 classic/module PASS 保留；PR native 的 module 步骤已成功 | **原 push native 在 module 原时限失败**；PR native 仍在第 33 步，不能覆盖 push 失败 |

3650 attempt 01 内层三项通过，外层 index 原字节稳定检查失败。后继审计方法对自己的 Git 查询使用独立复制的 index，继续检查 live HEAD/index/source，没有回滚原 index 或删门。attempt 02 原进程 **1a2694a1fff-10ced-d571** 完整成功：原 3 项 / 0 skip，unittest 5.529 秒、whole 5.916511630 秒，120+3 秒限制不变。首次 index 写入者仍未由原证据确定。[3650c850](https://github.com/TrillionniumFoundation/Hepta/commit/3650c8506b03ffc8e8775a337a8af22fe9fc5db5) 的 tree 为 057201caa7d49a582a714b1c32b3d31b0a6c4784；四路径含两份资源、契约源清单及官方派生契约，没有生产编译器功能变更。[独立记录](evidence/3650c85-discovery-source-followup.json)

c220 原 push run **48941780404** / native job **150528258033** 的完整日志已读取并哈希核对。经典 cold 完成 11/11；随后 module 原时限未完成，报告 `owned_process_completed_before_original_deadline=false`、`nested_checks=null`，源码/前驱保管与清理检查为真。包装器只接收按原时限完成的嵌套报告，所以 null 不能解释为语义检查已经失败。日志步骤边界约 180.397 秒，不是 CPU 归因。原 artifact **16608175468** 已取得下载引用，但本快照尚未独立解析 ZIP 成员；下一步读取原 phase 和归档记录，不重跑旧资格或提高时限。[原失败公开记录](evidence/c220037-hosted-module-original-failure.json)

### 11.4 原始 CI 终态与新 worker 接入失败

本节快照为 **2026-12-12 09:51:55 UTC**。完整身份、原日志哈希和资格原件身份见[跟进记录](evidence/original-ci-and-worker-admission-followup.json)。没有重跑旧失败或提高时限。

**0aaa 原 PR native job 150525492825 已整 job SUCCESS**。完整日志 517,156 B 已读；实际 checkout 2a80fa68a269cb825323e22b17e469d1d984f4b1 的 Git tree 独立核对为 ed7f42ddaab997510c212df12e61320ae969f964。原 ARM lowerer 模块 14/14、10.344 s，原 cold 11/11 与两组固定点通过。两条原 source 日志各记录 584 项通过，push 601.150 s、PR 872.184 s；原 push native 仍在运行。这些不是新 MCP 候选的资格。

**c220 原 PR native job 150528410668 已整 job SUCCESS**。完整日志 500,851 B 已读；实际 checkout 319c169ded7f85e3bafbdebcd3ad93b05de00b9a 的 Git tree 独立核对为 06fe6de6ce1e8b475ea9ba3b3c61226b81769e9b。原 module 五项外层检查均真、5163 内层通过。其原 push native job 150528258033 的 FAIL / 180 s timeout 仍保留。

该失败原 artifact 16608175468 为 66,054,914 B / SHA256 610aef2e69073587da09ad516818118a578363525ea69f04b78f4240b366ba8c。独立只读作业 dd37 完成整包 size/SHA 与选读成员 CRC 检查；没有声称所有嵌套归档均已核验。原 984 成员来源闭包一致，**32/38 阶段完成且全部 PASS，6 项未完成，0 phase exceptions**。首个 family 距 owner 起点 53.946773028 s，最后记录的阶段进程完成于 173.553802200 s；32 段 process wall 合计 238.166559807 s，重叠区间并集 119.607029172 s，均不是 CPU 时间。原 180+3 s owner 超时后清理完成、leader 已回收、ECHILD 已观察；完整历史后代清单仍为 false。未完成不等于从未启动。已审 SHA 复用草稿只删除同次 invoke 对不可变输入的重复计算，保留晚期原文件逐字节检查；尚未证明它足够关闭时限。

新 MCP tree 74a096bc3eb68fbb29f1669475032090a14eed3a 的 **Source31 PASS、fresh matching cold 11/5049/38 PASS，但 Native10 整体 FAIL：9 通过、1 失败**。原作业分别是 dba7、dc0c、dcbb，完整 ID 与原件哈希在跟进记录。cold 官方 wall 126.120978301 s，CLI 观察 126.369440196082 s，原 180+3 s 与 1004 成员来源闭包保持。Native 是 exit 1、非超时，真实 worker 安装查询返回 `native helper executable is outside the pinned worker bundle`。该测试尚未进入其 emit/replay 主体。这是生产组合路径缺口，不能归为仅测试夹具问题。

修复只在原锁定 scope 中登记两个固定 Selection/source/schema/factory 与 manifest SHA，保留原进程/线程所有者、文件一致性、默认 helper 拒绝及环境恢复。四文件补丁已严格逐 hunk 与全字节复核，新回归覆盖两个 target 的真实 worker 身份查询、Core 准入、对象生成和同键重放。仍需新源码的 Source39、matching cold、Native11，不能继承旧候选 cold。Core-only 配置可初始化固定映射，但不调用 lowering/container 字节入口，也不因此取得机器证明。

Runtime 原 metadata dd89 因 donor 缺少精确 tree 失败；de45 已恢复原 46ee/590467、核对 5362 文件、完成 Rust 1.95 格式化和官方元数据生成，再因缺少 rg 整体失败。72 个测试定义的 AST 计数不是测试执行。后继拟仅用标准库扫描相同范围与表达式完成元数据收尾，保留原失败；此快照没有新 Runtime Rust 或联合资格。


### 11.5 普通 MCP 的 HIA ARM 所有者修复已发布

截至 **2026-12-12 10:41:02 UTC**（CI 最近读取于 10:28:34 UTC），[5e52a3f / PR #1290](https://github.com/TrillionniumFoundation/Hepta/pull/1290) 已发布。完整 tree **3a85f6bcc36abb387b6e2a6a0a4de52fb92d251d** 与实际受测源码相同，parent 为 3650，15 个变更文件均从精确基线还原并核对最终字节。实际私有 HEAD 为 unborn；cold 以 source_manifest/source_export 为来源权威，后来创建的 commit 不改写当时的身份。[完整资格投影](evidence/5e52a3f-native-arm64-ordinary-mcp-qualification.json)

修复将 HIA ARM64 整函数 lowering 和 HIA 对象封装两个固定组件接入原 worker scope，保留原进程/线程锁、固定 source/schema/factory、完整 manifest/source/image pins、同 compiler 检查和环境恢复。五字段仅供 operator 选择，11 个 caller inputSchema 保持。Core-only 可建立固定 RX 映射，不调用 lower_packet/wrap；Core 接纳、封送和文件持有仍有 hosted 职责。

| 新源码资格 | 原始结果 | 原边界 |
|---|---|---|
| Source/domain/VM | **39/39，0 skip**；12.693 s | 120 + 3 s |
| Fresh matching cold | **11 outer / 5049 nested，38 phases PASS**；official wall 71.083835537 s | 180 + 3 s |
| Matching Native | **11/11，0 skip**；unittest 16.653 s；owned lifecycle 17.4640132268 s | 180 + 3 s；命令 150 s |

Cold 的 B1=B2=B3、M1≠M2=M3≠B 均成立。全 3201 文件 / 83,486,446 B、1004 成员 cold closure、raw HEAD/index、原 method/tool 和 cold 输入稳定。原 owner 确认按时退出、回收及 ECHILD，但完整历史后代清单仍未建立。

两个 target 的真实一请求 worker 各启动 **17 个独立请求进程**，完成 installation、Core 接纳、emit、对象/receipt 读取及同 key replay。另一个进程内控制观察到 lower_packet=2、wrap=2，Core-only 和 replay 附加调用为零。跨进程重放的证据是原响应与保留产物一致，不能冒充跨进程入口计数。实际 sdist→wheel→隔离安装生成了两个普通 MCP 对象。

两次独立 supplied-object owner 各执行原五项义务，保留 **10 条执行记录、5 种 query 内容**，各为一项 SAT 与四项 UNSAT。原 checker 时限、Python/Core/ARM 模型与 Z3 假设不变，proof owner 不声称 detached-descendant containment。没有新增 ARM 目标执行、完整语言/ABI/ISA 精化、最终/加载图像证明或 adopt 权限。

第 11.4 节原 tree 74a096 的 Native10 **整体 FAIL** 保留。后继 metadata 的首次失败也保留；独立收尾只修正审计基线和新仓库的已声明对象库布局。根代理按原 SHA 核对 19 份完整文件、5 个原进程终态、118,780 B cold outer 和 141,986 B proof，并读完整 worker/installed 原件；没有声称重读全部 33.6 MB nested report。只读复核新增资格为零。

**Runtime 新配对尚未通过。** 中间 tree 71a19b9 经两处实际 5e52 pin 和配对文档更新后，已冻结最终 tree **0b653d9600f9c9cd2c91a25a01f0f5e6009f74cb**：12 个变更文件，完整 5362 文件 / 163,461,261 B。原两次 metadata 失败保留，后继收尾及官方 family/REA 两轮生成成功且幂等。根代理逐 hunk 复核 142,805 B 原 patch 和 3,756 B 最终 pin diff，12 个最终文件全部匹配；REA 仍为 229 OPEN、0 qualified。Source、Rust 和真实 stdio/SSH 联调仍待执行，不能继承旧 46ee/a7 的资格。

原 CI 的更新：0aaa push native **150525336929** 于 10:09:04 UTC 成功，其原 push/PR source/native 现均成功。3650 原 PR 的 source **150560121335** 与 native **150560121030** 因语言清单未同步而失败；两者实际 checkout 34ca5f7 的 tree 已独立核对为 057201。原生成日志给出的清单 SHA **948370b0647e9c9a790a708c889437690066ff60840f9aec31d6d3f168aa01f5** 等于 5e52 已提交的清单。修正已发布，**5e52 原 CI 仍排队**，旧失败没有重跑或改记。

### 11.6 来源修复、Mac/razr 实测与三 owner 组合冻结（2026-12-12 12:06:02 UTC）

本节记录新结果。第 11.5 节关于 Runtime、5e52 CI 的较早待办仍代表其原观察时间；当前状态以本节及原证据时间为准。后继通过不覆盖原失败。

**Core 来源清单修复已发布。** [af936a9 / PR #1292](https://github.com/TrillionniumFoundation/Hepta/pull/1292)，tree `874ee8516435b253c809d836eb5f34bcddf62f88`，parent 5e52，仅修改显式来源清单与相应官方 contract。真实 transitive import closure 是 32 项，旧显式表是 29 项；补齐 scalar lowering、object container、encoding 三个 native bridge 文件。原 5e52 两条 formal CI 的清单失败保留。

| af936 精确源码的独立原资格 | 结果 | 原边界 |
| --- | --- | --- |
| Formal | 112/112，0 skip，8.464 s | 原 formal15分钟；新私有 owner180+3 s |
| Source | 39/39，0 skip，13.548 s | 120+3 s |
| Matching cold | 11 outer /5049 nested /38 phases | 180+3 s；official wall72.042766473 s |
| Native | 11/11，0 skip，17.820 s | 180+3 s，命令150；package120/worker20/proof15/context60 不变 |

实际源码3201文件/83,486,569 B。现场 raw HEAD=5e52、donor index=3a85 与私有观察 index=874ee 分开记录。B1=B2=B3、M1≠M2=M3≠B 均成立。root复核四个原终态/完整原流与小型原件，没有声称重新下载33,677,016 B nested report。早期准备失败保留。[发布与资格索引](evidence/af936-core-source-inventory-publication.json)。

**Runtime9ba 已发布并通过 Source。** [9ba5bb5 / PR #455](https://github.com/TrillionniumFoundation/hepta-runtime/pull/455)，tree `0b653d9600f9c9cd2c91a25a01f0f5e6009f74cb`，实际 pin5e52；11 catalog、72 integration-controls、29 REA controls 分别通过且0 skip。这不是新 Rust 或 stdio/SSH 资格。窄五文件后继正在把两处 pin更新为af936，并给 broad CI 补 `feat/**` PR base 匹配；现有CI-contract六方法须独立验证。旧 `feature/**` 不匹配 `feat/**`，未触发的 prospective-merge 不能记成功。[Source原件](evidence/runtime-9ba5-source.json)、[发布记录](evidence/runtime-9ba5-publication.json)。

**Observer 的重复 digest 工作已修正。** [537aba2 / PR #1291](https://github.com/TrillionniumFoundation/Hepta/pull/1291)，tree `72b31ae744a2ea3760f0617a770a8de5f90dc35a`，沿c220支线仅改observer、其控制及两个contract来源叶子。独立Source10、NativeObserver11、classic11/5049/38、module5/5163/38均通过，cold仍为180+3 s；classic official wall70.470706651 s，module nested wall76.896961879 s。旧c220 push module timeout FAIL不变。修正观察器工作量不代表生成代码变快，也不完成一般模块ABI。[原campaign](evidence/537aba-observer-original-campaign.json)。

**Mac 与 razr 已实际执行5e52保留对象。** 两端各11程序/868输入，完整结果与整数ABI观察通过；全部函数实际加载指令在执行前后与原text一致。Mac实际RX映射已观察；Android未观察RX，不能替它作此声明。手机私有测试文件/目录已确认清理。

| 新原运行 | Mac | razr / Android |
| --- | --- | --- |
| 原job | 1a26a0a5a9b-10ced-e7eb | 1a26a110b4a-10ced-e8ae |
| 完整原终态 | succeeded/exit0/full/durable | succeeded/exit0/full/durable |
| 程序/输入 | 11/868 | 11/868 |
| 原child stdout字节 | 269626 | 268315 |
| 最终可执行文件字节 | 85320 | 133952 |
| 新HIA producer/owner进入次数 | 0 | 0 |

这是 **standalone retained22对象**，不等于两个普通MCP安装输出的设备验收。consumer没有重新发码；exporter核验完整3201文件、原对象/Core/cases、owner/compiler及支持源码前后身份。root完整读取ZIP、两份原stdout和最终可执行文件，另用BigInt独立重算868期望值，并检查完整x0、x18、x19–x29、SP恢复/16字节对齐、前后完整text。功能验收的wall不是性能benchmark。[完整设备证据和复核方法](evidence/5e52-retained-arm-device/README.md)。

只读比对进一步确认22对象与旧0aaa的raw Core、cases、canonical Core、whole object、text完全一致，可以将**同一对象/Core的旧模型证明记录**对应到**新设备观察**。旧110条query执行记录只有28种SMT2内容；此次join新query=0、新目标执行=0。两种源码/方法/假设独立，不继承source资格，也未证明整lowerer、完整ABI或历史连续保管。[逐对象join](evidence/5e52-retained-arm-device/proof-device-subject-join.json)。

**P1完成metadata冻结，尚无运行资格。** tree `4ea115c8839c7462bde1f555a2d98922353c6e8f` 基于af936，3204文件/83,641,389 B；22实际差异为18作者文件与catalog/schema/journal/contract四派生文件。两轮官方生成幂等、Core相对import闭包精确32、原六边界保持。首次metadata用错文件入口失败；改用官方 `python -m tools.generate_hia_*` 后新attempt在20.7048 s完成，保留180+3 s。实际loader仅计数Source79、旧Native11+新Native9、observerNative11、helper26+scheduling10；**loader不是执行**。正式Source/cold/Native及原request/journal/budget/caller-view回归仍待完成。P1移交native Core admission并组合HIA lowerer/container；Python对象桥接、部分输入/封送/存储仍有职责。

下一缺口也已定位：af936的 `AgentService._program`、`_hia_candidate` 先 `decode_json(data)` 再verify，未走已有raw Core canonical hook。仓库已有HIA decoder/canonicalizer，可在P1独立验收后以显式新profile接入。外层edit depth128、Core depth64，两级8 MiB/262144 nodes及原错误顺序/replay必须保持。agent_snapshot仅buffer descriptor；HIALOW01 packet renderer、SQLite authority与publication生命周期应分别核算。[实际caller审阅](evidence/af936-hosted-ownership-next-slice.md)。

原CI最近一次观察区间为 **11:40:05–11:41:45 UTC**：5e52两source成功，最后aggregate各585（不是job全部分组总数）；formal保留已知清单失败，NDU成功，native当时仍运行。537 push source成功，23项keyword/source与555最后aggregate分开计数；另六checks当时queued。Runtime9ba provider当时在step7，另四job queued，push prospective明确skipped。run endpoint的queued与实际completed job/check不一致也保留。[CI快照](evidence/original-ci-snapshot-20261212T1142.json)。af936新原CI已登记；没有将queued/running或旧分支通过记成新资格。


### 11.7 三组件实际验收完成、Runtime后继与下一批实现（2026-12-12 13:26:43 UTC）

本节记录前一快照之后的独立结果。三组件源码为 **53e90949dc85aa9677ee1631d12d63c6fbf5ef2c**，tree **bf2838a1c7eeba0f2cb63c242e08db4f8f38ca7d**，parent **af936a9bdc8000d23e060f89df86020266150925**；[源码PR #1293](https://github.com/TrillionniumFoundation/Hepta/pull/1293)。全部 **3204个文件、83,644,443字节**经过前后完整清单比较，修改范围仍为parent之后的22个路径。原生Core、整函数ARM64 lowering和对象容器由同一个当前B3编译器绑定。

#### 11.7.1 当前修正源码的原义务

| 原验收组 | 实际结果 | 原记录耗时与边界 |
|---|---|---|
| Source79 | 79/79，零异常 | workload16.621000906s；原120+3s |
| matching-source cold，attempt02 | 11/11 outer、5049/5049 nested、38 phases | official wall69.872009511s；原180+3s |
| Native20，原11加新9 | 20/20，零异常 | workload38.131452416s；原180+3s，子测试150s |
| 原observer11 | 11/11，零异常 | workload3.462607178s；构建自己的同源B0/B1，没有冒称复用cold B3 |
| 原helper/request/journal/budget/caller-view26 | 26/26，零异常 | workload24.377094293s；原180+3s与原子限制 |
| 原scheduling10 | 10/10，零异常 | workload24.567849974s；真实安装及worker路径保留 |

“零异常”包括零错误、失败、跳过、预期失败和意外成功。五组unittest共 **146个不同的实际test ID**；cold内部检查另记，没有把测试数和检查数混成完成比例。源码、原始HEAD/index、方法和cold输入在各组执行前后均一致。完成组保留原终态与清理记录；cold观察到leader reaped、ECHILD、24.387502ms cleanup，同时其历史descendant清单完整字段仍为false，不能写成完整历史进程证明。

B1=B2=B3的SHA256仍为 **9f5b9d548974b60156912bc56a9660a62a87b8021f8be3db305ad99d0c0e9c3e**，M1≠M2=M3≠B；六图像各673413字节。源码闭包为1006项authority加契约本身，共1007项；实际Core导入闭包仍为32项。相同编译器字节没有被用来继承旧源资格：当前整树重新运行了原义务。

Native20的实际记录包含六个公开API对象、两目标普通MCP、真实单请求worker、sdist→wheel→独立安装，以及两个各5query的供给对象证明。公开API实际计数Core12/lowerer6/container6；服务Core60/lowerer2/container2；安装后Core44/lowerer4/container4。重放可重新核验Core，不能说“完全零native调用”；其原byte生成没有重发，原观察没有换成当前新观察。安装测试与独立proof测试分别成立，不把它们合称安装后proof资格。

[完整记录索引](evidence/bf2838-core-arm64-composition/index.json)包含各阶段原件、完整终态和root只读核验。root完整读取119144字节cold outer、十份实际Native20观察以及所有小原件；33MB左右的nested report未在root再次完整下载，保留其原摘要和SHA，未为搬运证据重跑资格。这里的耗时不是速度基准。

#### 11.7.2 失败与修复的准确关系

前一tree4ea的matching cold曾通过，但首轮Native20是 **18 OK /1 ERROR /1 FAIL**。两个问题分别是复制后的测试manifest仍使用失去原目录含义的相对image_path，以及在服务初始化前开始累计Core调用次数。修复保留全部20方法，绑定原图像绝对路径，并在初始化后取计数基线；旧版本request-key冲突仍须在新增调用或观察之前拒绝。另将v2 discovery文字准确表述为三个组件。这是独立修正源码上的重新验收，原FAIL没有被改成PASS。[原失败](evidence/bf2838-core-arm64-composition/failed-native20-4ea-originals.json)、[最小修复](evidence/bf2838-core-arm64-composition/fixture-repair.patch)。

修正treebf的cold attempt01又遇到 **OSError 122 / Disk quota exceeded**。正式replay已被调用，但原summary、owner report和cold report为零字节；分类保持 **基础设施失败，formal outcome unknown**。不能称为语义失败、未启动，也不能从后来成功推断这次结果。[原故障](evidence/bf2838-core-arm64-composition/cold01-quota-failure-originals.json)、[原现场](evidence/bf2838-core-arm64-composition/cold01-quota-scene.json)。

恢复仅清理三份已逐字核对、另行保全的自有重复index缓存，共1,214,076字节；源码、live/frozen index和原失败证据保留。一个未确认启动的只读诊断任务保留历史unknown，通过正式接口完成future launch fence，没有换key重放。新只读探测确认整树一致；随后在新的私有/dev/shm目录实际分配并释放2GiB、核对挂载可执行属性并运行原系统true字节。这些探测本身不算HIA资格。attempt02仅改变输出与临时目录，observer、源码和180+3边界不变，随后取得新PASS。[恢复原件](evidence/bf2838-core-arm64-composition/quota-recovery-originals.json)、[缓存与fence原件](evidence/bf2838-core-arm64-composition/quota-cache-fence-originals.json)、[新方法绑定](evidence/bf2838-core-arm64-composition/cold02-method.json)。

#### 11.7.3 Runtime：已发布修复与不同配对的CI

Runtime **e8983d4ce1a803e6eeb1777963f58fc8c3523fa8**，tree **66e01030f91979b34683b751c5021c9a0b129877**，parent9ba，已发布为[PR #456](https://github.com/TrillionniumFoundation/hepta-runtime/pull/456)。五文件后继把两条HIA集成工作流固定到af936，补齐feat/** PR触发条件，并强化原有CI契约测试；没有修改Rust产品代码。实际Source为catalog11、integration72、REA29、CI-contract6，另有mapper和parity命令；这些是Source验收，不是新Rust编译或stdio/SSH资格。[发布原记录](evidence/runtime-e898-publication-original.json)、[Source原件](evidence/runtime-e898-source-originals.json)。

旧 **9ba/5e52** 配对的两个原CI此后成功：Rust原job两种feature模式各通过 **82项HIA过滤测试**；common原job包含11项cold、1242项language与10项integration检查。完整原log已经读取并保全，两个artifact ZIP只有metadata、未下载。不能把82+82称为全Rust套件，也不能用于e898/af936或当前三组件配对。[原CI摘要](evidence/runtime-9ba-original-ci-success.json)、[Rust完整原log](evidence/runtime-9ba-original-rust.log)、[common完整原log](evidence/runtime-9ba-original-common.log)。

原hosted状态在13:26:43 UTC核对了run与job两个接口：53e的5个run、7个job仍queued；e898的4个run、5个待执行job仍queued，runner ID均为0。e898 push的prospective-merge job按原event明确skipped。[原CI快照](evidence/original-ci-snapshot-20261212T132643.json)。未启动、排队与跳过均不算通过。新的Runtime三组件增量已写出9个文件，保留旧v1场景，并增加两目标各Core-only/独立proof选择四场景；必须在真实published P1 pin及当前源码上执行新Source、Rust和实际stdio/SSH，不能用候选tree充当已发布commit。

#### 11.7.4 并行写出的下一批实现

**五组件raw Core JSON调用链**已有16文件完整草稿：只在两个真实raw-artifact caller中启用HIA decoder/canonicalizer，保留原8MiB、262144节点、editing深度128与Core深度64；将三次decode、一次canonicalize和一次primitive admission的原始输入、输出与五组件身份分别绑定。公开dict/Program builder、Agent envelope、host值物化、目标域检查和持久化仍有hosted职责。root严格重构16文件并审完生产变更与8项Source定义；另一代理全文审完7项Native定义，均未确认静态阻塞。**尚未执行AST、官方生成、冷启动或Native7，不计作已关闭。**

**HIA原生scalar packet**已有10文件草稿，将原Core字节直接变成保留原name字段的HIALOW01表示，随后仍由独立Core和原lowerer检查语义、变量与槽位。六项native控制草稿包含原11程序、22对象的同次字节保留、u64/名称边界、无效输入、节点/深度/字节限制、旧成功失效与小输出缓冲边界。独立静态复核确认custody写入；CI草稿已补完整native gate、原artifact上传路径及官方generator loop。新generator仍使用现有Python作者工具，生成、容量、安装和实际执行全部待完成；此片尚未接入普通MCP配置，不能据此宣布完整后端已用HIA闭环。[下一批边界与静态复核](evidence/next-native-input-slices/index.json)。

以上推进没有改变“有限三组件集成通过”与“全后端/Core/Runtime产品完成”的区分，也没有产生新的ARM设备执行、无条件安全、全局性能优势或40小时已运行时长结论。

### 11.8 Runtime新配对与原生packet已发布，六组件等待实际资格（2026-12-12 14:27:05 UTC）

本节将“已发布源码”“实际源码检查”“原生运行资格”分开记录。此前通过完整私有验收的三组件仍是 **53e9094**；新发布的 packet 提交不是新的已通过 cold/Native 的整套后端。

#### 11.8.1 Runtime 692be 与 53e 的实际配对

Runtime **692be734bc5cf6623912a972e10bcdf8758d9c98** 已推送至 [PR #457](https://github.com/TrillionniumFoundation/hepta-runtime/pull/457)，tree **a15347fe61082b323ce29025f48242c1f875f390**，parent e898。两条联调工作流实际固定 Hepta **53e90949dc85aa9677ee1631d12d63c6fbf5ef2c**，目录 SHA256 为 **b4145a959eff56aee36b7c3e03101c4bb98214e2273cbd92ab4e9bace9d03c4a**。新源码共5362文件、163,570,733字节，12个变化路径。

| 实际源码检查 | 独立实际test ID |
|---|---:|
| HIA能力目录 | 11 |
| 联调脚本控制 | 82 |
| REA账本控制 | 29 |
| CI选择契约 | 6 |
| 合计 | **128** |

128项均通过，零失败、错误或跳过；另有mapping正常退出0及require-parity预期退出3。其含义仍为229 OPEN、0 qualified、NOT_REVERIFIED，不是新增编译错误。root已严格重建全部12个文件，核对实际commit/ref/PR和完整非截断远端树，并读取原Source报告、方法与原流；没有把未重复读取的全部未变化源码或私有大清单称为本次重新完整下载。[发布及Source原件](evidence/runtime-692be/publication-original.json)、[完整Source128记录](evidence/runtime-692be/source128-originals.json)、[root复核](evidence/runtime-692be/root-publication-review.json)。

**87项Rust测试乘两个feature模式仍是待执行义务，不是128项Source中的一部分。** 新的私有Rust/stdio方法已写出并经独立静态审阅：2640秒总预算包含原fmt、两个原Cargo模式、真实product build及至多180秒的stdio发现，jobs=1，保留30秒最终身份核对。stdio从实际53e worker查询默认三项installation pins，启动实际新Runtime二进制，核验真实tools/list中的11项完整类型契约。它只覆盖initialize/发现，不覆盖tools/call、SSH、六组件选择或四个新联调场景，也不伪造hosted环境标志。[冻结方法](evidence/runtime-692be/rust-stdio-method-draft.json)、[独立审阅](evidence/runtime-692be/rust-stdio-independent-review.json)。

首次环境准备 f276 在实际2 GiB分配处收到EDQUOT，原0.106946844秒失败记录中尚无clone、Cargo、测试或SSH请求。原方法及1608字节summary已保留；尚未取得可用容量，不能将方法审阅计成执行结果。[原环境失败](evidence/runtime-692be/rust-preflight-EDQUOT-originals.json)。

#### 11.8.2 HIA原生scalar packet的源码发布

**15d7a3038f59e02cd18ee8b8dba4b5fe030b9e46** 已推送至 [PR #1294](https://github.com/TrillionniumFoundation/Hepta/pull/1294)，tree **0ae40c693cd170462719785935d5a48683bdcb64**，parent 53e。它把有限Core JSON到原字段HIALOW01 packet的表示工作写入HIA，保持独立Core语义检查、原生lowerer与对象容器的职责。现有v1/v2 MCP profile尚不选择这个新组件。[组件完整契约](https://github.com/TrillionniumFoundation/Hepta/blob/15d7a3038f59e02cd18ee8b8dba4b5fe030b9e46/docs/HIA_ARM64_NATIVE_SCALAR_PACKET.md)。

最终源码3210文件、83,840,382字节，12个变化路径；HIA程序150,840字节，37个函数、595个block、2426个操作，均在原编译器容量内。Core import closure仍为32；source contract包含1012项，加contract自身构成1013项cold闭包。编译器原容量和11项调用者输入schema没有通过放宽来容纳该组件。

原metadata01因作者Builder不支持一处布尔not表达式而失败，修为明确布尔比较；metadata02已完成相关官方生成与幂等检查，但容量检查脚本错误地把动态Python文件当作必须出现在静态SOURCE_FILES中的条目，因而失败。修正检查器后metadata03通过；这些失败的原记录均保留。**Source25实际通过**，原120+3秒下workload4.071291306秒，25个不同实际ID且零异常。它包含源码/资源/fixture/闭包检查，不包含native执行。[metadata与Source索引](evidence/15d7-scalar-packet/index.json)。

root从准确父提交严格重建12份变化内容，完整读回全部12个远端blob，并核对非截断3527项Git树的3210个文件mode/blob/size。发布的就是冻结0ae40树，未用一个不同源码树冒充该Source25结果。[发布复核](evidence/15d7-scalar-packet/root-publication-review.json)。

#### 11.8.3 配额错误、未知结果与原记录

原packet cold **1a26a985fdf-10ced-f2de** 已实际启动正式180+3秒owner，随后受到EDQUOT影响；外层权威终态为exit1，原920字节stderr完整、持久、未截断。最终summary、cold报告和部分原流为零字节，因此结论是 **基础设施失败，正式自举结果未知**。既不能说“没有启动”，也不能说“自举语义失败”或“已经通过”；后继Native6尚未启动，失败后的完整源码postcheck也没有成功保存。[原失败](evidence/15d7-scalar-packet/cold01-quota-failure-originals.json)、[现场只读观察](evidence/15d7-scalar-packet/cold01-scene-originals.json)。

此前540,167,548字节的真实分配预检确实成功并已移除探针，但它只证明当时可以分配该量。失败cold现场8196文件、612,913,790字节，已经超过用于估算的旧成功运行完成态271,732,092字节；完成态不能代表过程峰值。另一份资源前检 f294 没有权威终态，历史状态保持unknown，后来unit inactive/MainPID0不能补造其历史ECHILD或OOM结论。[资源原件](evidence/15d7-scalar-packet/resource02-originals.json)、[先前未知记录](evidence/15d7-scalar-packet/resource01-unknown-originals.json)。

本UID正常只读quota查询取得如下原值，未修改配额或挂载：

| 文件系统 | 用户hard限额（字节） | 当时可用用户配额（字节） |
|---|---:|---:|
| /dev/shm | 52,695,429,120 | **0** |
| /tmp | 52,695,433,216 | **1,216,512** |

当时statvfs仍显示约13 GB空闲，说明仅看文件系统剩余空间不足以放行新任务。当前恢复工作只针对本任务已保全、可以重建且无活动进程引用的副本和构建缓存；本快照不把尚在核对的回收写成已释放空间。[本UID配额原件](evidence/15d7-scalar-packet/own-uid-quota-originals.json)。

#### 11.8.4 六组件组合的精确新父提交

原未执行的五组件草稿已保留，并由六组件草稿接续。当前16文件checkpoint **b5247282714d99426185a62476eedac464cad715** 已准确基于发布的15d7/0ae40，保留packet父树的生成循环、Native6完整步骤、fixture上传和五项显式资源。root独立用实际父文件和完整65-hunk补丁重建全部16文件，再用旧六组件checkpoint的4路径/6-hunk增量交叉检查，逐字节一致。[完整checkpoint](evidence/next-native-input-slices/six-owner-checkpoint-manifest.json)、[root审阅](evidence/next-native-input-slices/six-owner-root-static-review.json)。

新v3使用13项管理员字段，先核六组件同一compiler pin再映射。原始artifact的intake完成次数为decoder3、canonicalizer1、Core1、packet/lowerer/container均0；发码阶段从紧邻的Core admission取得同一份canonical bytes，交给实际HIA packet，再交lowerer与container。公开dict/Program接口仍保留hosted输入快照，不能冒称经历了原raw intake。

packet SHA属于原producer观察，普通服务由带正确kind和完整内容hash的原build receipt保存其来源；局部checker只核digest形状、输入/owner和有限长度，没有保留并独立重算packet bytes。这不是packet或整个lowerer的精化证明。重放不得重新调用packet/lowerer/container或独立proof owner。新Native7还定义了两个公开API对象、两个普通MCP对象、真实worker、安装隔离及两个各五查询的fresh proof控制，**这些当前仍是待执行定义**。

六组件checkpoint尚无AST/官方生成/Source/cold/Native资格；它不能继承15d7的Source25或53e的146项结果。下一步需要在可用资源恢复后执行两轮官方生成、派生真实closure/catalog/resources，冻结最终树，再运行同源原门；随后还要将Runtime显式配置和真实配对联调推进到新profile。

#### 11.8.5 原CI与主干观察

在本节快照，原run endpoints显示53e的5个run、692be的6个run、15d7的5个run均queued、conclusion=null、attempt1。本次没有据run状态补造job通过，也没有重跑或取消原CI。两仓main仍分别为4eb5d1242f49745f5bceb2134e2db5f189952478、7f0d5f16ed0a44fd111e906aad73dbc7cf90ec0d；本轮新工作为候选/草稿发布，未合并main。[原CI与ref快照](evidence/original-ci-snapshot-20261212T142705.json)。

### 11.9 原生 packet 实际通过，Runtime 与六组件继续验收（2026-12-12 15:14:39 UTC）

这一轮新增的是准确 **15d7 / 0ae40** 源码上的实际 packet 资格，不改变已经发布的源码，也不把上一轮磁盘失败改成成功。三组件完整调用链的最近合格来源仍是 **53e / bf2838**；两者的资格范围分别记录。

| 门 | 实际结果 | 证据范围 |
|---|---|---|
| Source25 | 25/25、零异常，保持原结果 | 原源码控制 |
| matching cold02 | **11 outer / 5049 nested / 38 phases PASS**；正式 wall **70.889518875 s** | 原 180+3 秒；1013 成员闭包；原 source/HEAD/index 前后相同 |
| Native6 | **6/6、零异常**；workload **1.8045603199861944 s**，整个拥有者流程 **1.9696454959921539 s** | 实际 11 packet、11 lowerer、22 container 调用；55 份保留产物 |
| 新设备执行 / solver / 普通 MCP / 安装包 | 本门没有新增这些资格 | 不能用 packet 测试代替完整产品验证 |

Source25 与 Native6 是两个不同门，共 31 个实际 unittest ID；不与 53e 的146项混成一份“新整仓验收”。cold 的 B1=B2=B3 为 `9f5b9d548974b60156912bc56a9660a62a87b8021f8be3db305ad99d0c0e9c3e`；修改输入后保持 M1≠M2=M3≠B。耗时是预算内完成观察，不是与 Rust/C++ 的性能比较。

根代理完整读取 cold 的6份摘要/phase/owner/command/diagnostic 原件及 Native6 的14份原件，核对字节、SHA和全部6个实际测试名，独立匹配11行矩阵与55份保留产物的身份。截至本快照，根代理尚未下载 **119,835 B** 的整个 cold outer report 或 **33,622,472 B** 的 nested report；没有把摘要读取描述成这两份大原件的全文检查。进程拥有者记录 leader 已回收、ECHILD 成立，但历史 descendant 清单完整性字段为 false，保留这一边界。[完整 packet 索引](evidence/15d7-scalar-packet/index.json)、[原 cold02](evidence/15d7-scalar-packet/cold02-originals.json)、[原 Native6](evidence/15d7-scalar-packet/native6-originals.json)、[根复核](evidence/root-review-20261212T151439.json)。

**普通磁盘恢复已实际奏效。** 原 /dev/shm 与 /tmp 用户配额结果不变；本任务自己的 /home/qq 普通 ext4 目录完成真实 **3 GiB 分配、首尾写读、同 inode 清除，以及可执行副本运行**。随后 packet 的两个新门在该普通文件系统实际成功。没有改 quota、mount、HOME 或删除其他缓存；配额查询 ESRCH 不等于“无限配额”，一次分配成功也不是未来容量预留。[容量原件](evidence/runtime-692be/ext4-capacity-originals.json)、[packet准备原件](evidence/15d7-scalar-packet/ordinary-disk-preparation-originals.json)。

**Runtime 尚未因这些结果自动合格。** 692be/53e 的普通磁盘准备在工具身份、版本和5362文件 donor 来源核对之后，遇到新 shared clone 缺少 `.git/objects/info/alternates` 的具体失败。只读诊断确认 donor 的准确 tree 对象存在、新clone看不到该对象，且没有环境 Git 覆盖。已写并逐行复核最小收尾方法：只在原空新clone create-only 写入 donor 明示的有界 alternates 链，核原 commit/tree，再 checkout 和 locked offline metadata；前后 source、donor、链、工具及原失败均检查。原 f4ed 保持 FAIL，未修改 published 692be。此时版本命令已实际执行，但新 Rust 编译/测试、stdio、SSH仍为0。[原失败与诊断](evidence/runtime-692be/clone-preparation-failure-originals.json)、[收尾方法](evidence/runtime-692be/clone-recovery-method.json)、[原 Rust/stdio v3 方法](evidence/runtime-692be/rust-stdio-method-v3.json)。

**六组件的代码和运行状态分别记账。** 16文件源改动、metadata v2 driver/input及全部后续原预算已冻结；普通文件系统仅改变运行位置，源改动不变。唯一 metadata 启动 f53b 返回 launch_unknown，后续原身份检查没有提供可用资格终态。官方同身份管理 fence 成功，明确 historical outcome unknown、current process quiescence false、business effects reverted false；只读有界目录只看到 staging 和3份冻结材料，不能由“未见输出”推出历史没有运行。旧原请求不再重放，Source/cold/native 无任何新 PASS。[完整原 API](evidence/next-native-input-slices/six-owner-metadata01-unknown-originals.json)、[准确方法](evidence/next-native-input-slices/six-owner-metadata-v2-method.json)、[冻结输入](evidence/next-native-input-slices/six-owner-metadata-v2-input.json)、[固定后续计划](evidence/next-native-input-slices/six-owner-qualification-plan-v2.json)。

Runtime 六组件 provider/router 的6文件补丁已在准确692be逐文件重建核对。13个管理员字段约束 decoder、canonicalizer、Core、packet、lowerer、container；保留旧v1/v2、11个caller schema和原控制，新增测试仍待运行。两段工具描述与Hepta官方generator的字符串逐段匹配，但最终catalog、family/source身份和双端pins仍须官方生成，不能手填后宣布配对完成。独立SSH改动在另6文件引入显式管理员 known-hosts 路径及digest绑定，保持默认省略与旧行为；静态复核已读原OwnedChild持有关系，新增9项控制、全调用者检索、fmt/compile、实际私有SSH联调均待执行。[provider补丁](evidence/runtime-692be/six-owner-provider.patch)、[生成依赖](evidence/runtime-692be/six-owner-generation-requirements.json)、[SSH checkpoint](evidence/runtime-692be/ssh-trust-checkpoint.json)。

另查到旧v2联合harness使用不存在的 `native_core_arm64_owner_guide`，而准确53e发布的是 `native_arm64_owner_guide`。单行修复已独立冻结，根代理严格应用并核对完整前后字节以及实际producer资源注册。它是静态发现，当前692be仍原样；没有声称已经执行并观察到该失败。[一行修复](evidence/runtime-692be/native-owner-guide-key-fix.patch)、[原来源与清单](evidence/runtime-692be/native-owner-guide-key-fix-manifest.json)。

**设备对应关系进一步明确，但没有新设备跑分。** 这次15d7实际生成的22对象，与原5e52 Mac/razr retained subjects 在target、size/SHA256、canonical Core、packet及text身份上全部吻合。根代理读取新矩阵、旧export以及两设备原summary并独立重算22组、每组12项记录对应。历史pretty JSON与新canonical JSON原始字节并不相同；规范化语义对应不能伪装成原文件相同。新增ARM执行/solver均为0，直接二进制逐字节比较方法已冻结但尚未执行；旧source资格、完整ABI、安装或连续保管证明均不因此转移。[精确记录对应](evidence/15d7-scalar-packet/device-subject-sha-join.json)。

分支复查也明确：537上的keyword-module family没有并入53e/15d7，后两者仅含相同的两份通用observer文件。先前已通过的独立module切片继续保留，但完整组合仍需要实际集成与资格，不能把独立分支状态算在当前产品上。[分支边界核对](evidence/15d7-scalar-packet/module-branch-boundary.json)。

14:49:02 UTC只读检查的原packet Core PR run与Runtime helper PR run及各自job仍queued、runner ID 0、无steps；没有重跑、取消或放宽workflow。本轮新通过的是私有准确源码门，不能代替未运行的hosted CI。[这两组原记录](evidence/original-ci-selected-20261212T144902.json)。

### 11.10 六组件源码已发布，Runtime 两模式与旧版 stdio 实际通过（2026-12-12 16:25:25 UTC）

这一节是新的独立快照。第11.9节及此前的“待执行”只描述各自当时状态，保留原文，不覆盖原失败、未知结果或此前源码身份。

#### 六组件源码与实际 Source95

**Hepta [04874475c36ef4548f99bbb9c6948d3bc3e7c0a5](https://github.com/TrillionniumFoundation/Hepta/commit/04874475c36ef4548f99bbb9c6948d3bc3e7c0a5) / [PR1295](https://github.com/TrillionniumFoundation/Hepta/pull/1295)** 已发布，tree **146b81935adce50218282855464ccdf1cb8f92ec**，准确父提交为15d7。该版本接通 JSON decode、JSON canonical、Core admission、scalar packet、ARM64 lowering 和对象 container 六个原生职责；它有3214个文件、83,994,755字节与20个改动路径。

根代理严格重放228,989字节补丁的90个hunk，核对全部16个作者文件及4个实际官方生成文件，再全文回读全部20个远端blob和完整非截断tree。11项agent工具的caller输入schema与此前53e逐项相同。contract内 `source_identity.files` 为1016项，加contract自身形成1017文件冷启动来源闭包。完整803,406字节本地源清单的直接全文回读仍未完成；这不等同于远端tree未检查，也不被隐藏为已经读取。[发布与验收索引](evidence/048744-six-owner/index.json)

第二次官方元数据生成已实际PASS：162条命令、两轮146次生成、两次checker和一次loader，返回码均为0，两轮字节幂等；23个selector只完成加载，不能算作执行测试。原metadata01未知及其后续fence保留。元数据观察中原Git alternates顺序产生的警告已通过仅将原12个对象库改成leaf-first顺序修正；没有增加、删除或修改donor对象库，源码、HEAD和index均保持原身份。

随后原Source95任务 **1a26ae716d4-10ced-f63e** 实际通过全部95个精确有序测试ID，零FAIL/ERROR/SKIP/预期失败/意外成功。工作负载21.211338460秒，完整方法21.398345576秒，仍在原120+3秒与2GiB边界内。原terminal为exit0/full/durable/confirmed；根代理已完整核对其summary、launcher、owned-result及工作负载stdout原字节。639字节h外层stdout和原工作负载stderr的独立读取尚未完成，保留该窄边界。[Source95原件](evidence/048744-six-owner/source95-originals.json)

**本快照不宣称048的matching cold、Native20、Native7、Native6或Runtime六组件联调通过。** 53e和15d7各自已通过的祖先资格不会自动转移。raw intake明确记录decoder3/canonicalizer1/Core1，packet/lowerer/container为0；emission才将同一份已admit的canonical Core交给HIA packet，再传给lowerer/container。packet digest仍是原生产者观测，由完整receipt保留，不是独立重新取得packet字节后的精化证明。

#### Runtime 原Rust任务与独立stdio后继

准确692be副本的create-only alternates恢复已实际完成，原f56f任务exit0/full/durable；5362个文件和163,570,733字节与原工具、donor和Git身份均稳定。f4ed原clone失败与f556未知记录保留。[恢复原件](evidence/runtime-692be/clone-recovery-actual-originals.json)

原 **f580 / 1a26ad62d31-10ced-f580** 在原2640+3秒、jobs1、6GiB边界内执行1798.276688359秒，取得：

| 实际阶段 | 原结果 |
|---|---|
| cargo fmt | PASS |
| HIA过滤测试，all-features | **87/87 PASS** |
| HIA过滤测试，no-default-features | **87/87 PASS** |
| 新public Runtime二进制构建 | PASS，57,270,256字节 |
| 第一次实际public stdio私有方法 | **FAIL**，在版本断言处结束 |
| 整个f580原任务 | **FAILED / exit1，非timeout** |

两个模式的87个实际唯一测试ID已由根代理从原stdout逐个提取，三个router测试在两模式均存在。很多其他测试被明确filter；这不是整个Runtime的all-target/nextest/release完成。新binary的SHA256为 **d974b161bc6a5ec546811fd56f94b1c37ce8d07f6c602dcb07cc573160ea716d**，有独立0700、nlink1的制品副本。原源码、HEAD/index、工具及方法前后稳定。[完整原Rust/stdio记录](evidence/runtime-692be/f580-rust-and-first-stdio-originals.json) · [权威原terminal](evidence/runtime-692be/f580-original-terminal.json)

失败根因已按准确锁定的rmcp3.9.0源码定位。crate checksum与Cargo.lock相同，记录的三个实际SDK源码文件与锁定archive成员字节相同：SDK在legacy `initialize` 路径只协商 `has_initialize()` 的版本，最高为2025-11-25；2026-07-28走另一个生命周期。私有方法同时请求并强制接受2026，混用了两条协议路径。**产品源码、wrapper、依赖及声明版本均未为此修改。** 根代理独立重放方法4个hunk，并检查实际协商源码；没有独立重新下载外部crate archive的额外主张。[SDK诊断与方法](evidence/runtime-692be/legacy-stdio-v4-method-and-sdk.json) · [独立方法复核](evidence/runtime-692be/legacy-stdio-v4-independent-review.json)

方法后继只将legacy请求和精确断言改为2025-11-25，保持原180+3秒，并补回standalone执行所需的完整源码、Git、工具和binary保管前后检查。**f72c / 1a26b04fd6e-10ced-f72c** 实际PASS，elapsed1.790380299秒、exit0/full/durable/confirmed，复用同一份新binary，0次新Cargo。实际返回124项工具，其中11项HIA契约及typed family匹配，观察到完整stdout EOF和进程exit0；5362文件Runtime、3204文件Hepta及原binary inode/权限/nlink/时间戳均稳定。[后继原件](evidence/runtime-692be/legacy-stdio-v4-originals.json)

这只完成**真实legacy握手与tools/list**；没有调用SSH、执行worker request或证明2026新生命周期。根代理已全文回读小原件；760,769字节原stdout/tools-list的独立全文回读在此快照仍待完成，2,089,013字节pretty工具投影亦未另行回读。原f580 aggregate始终保留FAILED，不因后继通过而改写。[Runtime新验收索引](evidence/runtime-692be/index.json)

#### 已写出的下一批实现与剩余真实验收

Runtime SSH后继已完成7文件的静态严格重构，管理员known-hosts路径与SHA成对配置，使用异步同FD读取、截止时间检查和sealed memfd，持有原OwnedChild直至实际reap；不增加生产测试钩子。12项控制已编写，尚未执行。Tokio已提交的文件I/O可能在取消后结束，不宣称硬取消。元数据v3已补齐全部5365路径的文本引用盘点、同一显式rg文件集、`--no-config`、ARG_MAX和工具前后身份；原180/60/3秒不变。**f752元数据任务已实际PASS**：原任务1a26b07f5a0-10ced-f752为exit0/full/durable/confirmed，3.900877473秒，34条命令均返回0。最终candidate tree为8f8f47c9442139993cadd224dd5cd00bb90cecc7，5365文件/163,602,238字节；原live HEAD/index仍为692be基线，candidate另行冻结。两轮官方family/REA产物相同，REA仍229 OPEN/0 qualified/NOT_REVERIFIED。rg实际不可用，按方法使用stdlib检查同一全部tracked文件，5219文本与146二进制均记录。根代理完整读回60,879字节summary与原terminal；实际格式化patch和543,599字节完整引用记录尚待回读、语义检查。AST/格式通过，12项控制仍为定义而非执行，0Cargo/测试/SSH。[实际元数据原件](evidence/runtime-successors/ssh-metadata-v3-actual-originals.json)[异步源码检查点](evidence/runtime-successors/ssh-async-source-checkpoint.json) · [元数据方法](evidence/runtime-successors/ssh-metadata-v3-method.json) · [私有真实SSH验收计划](evidence/runtime-successors/private-ssh-acceptance-plan.json)

Runtime六组件后继已扩大到9文件完整草稿，根代理严格重放27个hunk；包含实际048 catalog、4个新增安装/证明场景和8项新增source控制，保留原v1/v2场景与82项控制。预测Source90和Rust95只表示已写定义，尚未经实际loader/AST/rustfmt/测试。最终worker/backend pins、两个workflow pins/v3开关及官方family/REA生成仍未完成。[完整草稿](evidence/runtime-successors/six-owner-full-manifest.json)

关键词模块15文件已准确重基到048；根代理严格重放22个hunk，只有workflow和contract两个重叠路径随父版本改变，其余13份与此前审过草稿逐字相同。3个HIA产物及contract/language必须正式双轮生成，再按Source16、matching cold、Native4及原模块矩阵验证；旧537的5163结果不是新组合结果。[重基清单](evidence/module-successors/keyword-048-rebase-manifest.json)

另一个有类型的独立模块草稿已实际写出7个生产文件，使用HIA生成的带ABI/参数/返回类型信息的内部符号、真正undefined symbol与PLT32 relocation，以及已有HIA静态ELF linker。它限制为有限纯标量子集，不接受borrow/cap/effect/递归/导入环。独立复核检查了名称编码、16字节slot ABI、call/return、原链接器的精确符号匹配与保管链；指出ambient selector即使空字符串也应在入口拒绝，该建议已交实施。它仍是**未生成、未编译、未执行的部分草稿**，测试/资源/CI及048重基待完成；不能称一般模块ABI已经闭合。[生产草稿](evidence/module-successors/typed-scalar-production-manifest.json) · [独立复核](evidence/module-successors/typed-scalar-independent-review.json)

所有这些都没有合并main或生产激活，也没有改写原hosted CI结果。源码切片、元数据生成、source测试、机器码执行、安装联调、形式化义务和产品迁移继续分开验收。

## 12. 尚未关闭的 blocker 与工作顺序

本节表格保留原发布时的历史状态；不再作为当前阻塞清单。最新状态以第22节、[当前入口](../CURRENT.md)及JSON current_operational_state_pointer为准。

| 顺序 | 工作 | 完成条件 | 当前状态 |
|---|---|---|---|
| P0 | Keyword 完整原生回归 | bd2e/ac7 上原冷启动、模块代际、交付和原有普通调用链全部结束，保留原预算和真实终态 | Source、正式重新生成、完整 Core、Formal、NDU 通过；Native 已通过冷启动和模块门，余项运行中 |
| P0 | Typed 生成与资格 | 真实bd2e父树；三项官方生成两轮一致；完整树；Source32、matching cold、Native6；原 Core Source 门无条件保留 | 13文件／17hunks重基及方法独立复核完成；实际生成与测试尚未执行 |
| P0 | Runtime 六角色配对 | 修复index／实际文件不一致；原13路径及5,365文件守卫；格式化冻结、Source136、两模式Rust/stdio和048跨仓集成 | 原metadata已失败，确认common workflow新字节未进入临时index；确定性内容暂存修复准备中 |
| P0 | 新六角色对象的设备验收 | 完整原自举报告和原来源关系；22个新对象；实际Mac/Android输入、ABI和加载检查 | 六组件及两条worker原件已读取；nested提取排队；新对象和新设备执行均为0 |
| P1 | 一般模块、控制流和容量 | 可组合类型／效果、跨模块CFG／借用／资源／结果、递归策略、链接拒绝及实际大程序 | Keyword是专用模块；Typed是单块无符号／布尔纯函数子集 |
| P1 | 规范HIA作者源及整套Core | HIA源码成为维护权威；作者改动、构建、诊断、验证与发布在明确引导种子下闭环 | Python生成器及部分materialization仍有所有权；编译器固定点不等于全部作者工具自举 |
| P1 | 普通产品与完整Runtime | 新源码上的实际MCP／CLI／worker、安装、持久化、恢复、取消、回滚、更新及权限验收 | 已有多个有限原生角色；Runtime迁移账本仍229 OPEN／0 qualified |
| P2 | 完整平台接口 | 按OS＋CPU＋ABI＋运行入口逐设备验收，覆盖系统接口、安装和实际应用 | Linux x64及Mac/Android窄内核有历史实测；不能推出完整App、Windows原生或手机工具链支持 |
| P2 | 独立安全证明和净性能 | 语言到发布机器字节的证明工件、小型独立checker；同输入同硬件的代表性任务，计入模型、搜索、验证、失败和部署成本 | 抽象定理和有限字节验证存在；完整实现精化、种子多样性和全面净收益未建立 |

“绝对安全”和“任何程序都严格快于Rust/C++”不能通过有限测试关闭。应分别改写成明确模型和信任假设下的性质，以及预先确定任务、同等条件和完整成本下的性能目标。否则所有现有测试通过也不能证明这些无条件命题。

独立语言、直接机器码、编译器自举、原生服务、整个产品、具体设备和性能分别验收。删除Python/Rust文件或把账本改为零不构成迁移完成；替代实现必须接管实际调用并通过新源码资格，才可移除对应旧路径。

## 13. 证据阅读与更新规则

本轮 [a7 资格摘要](evidence/a7a68d6-qualification-summary.json) 为 17,737 字节，SHA256 为 eee74253017f15440f68509a1974fd97de0d9346050591ad20d9f32124cf4f30；它是从 32 份原始证据只读生成的公开投影，明确省略私有路径、完整原始清单与部分原件字节。原文件的待审状态字段保持原样，root 的复核结论另记在发布清单，避免静默改写原摘要身份。

a7 的原统一归档另经完整保管核验：**159,502,642 字节**，SHA256 **cfaf8035f66eb6fc332a66f36d91317d0c672579a821a38d9df86f2dfcba4294**，包含 **6477 个 outer 成员与 1336 个 nested 成员**。这是保管完整性观察，新增 qualification 为 0；已按原流程删除的执行临时 fixture 图像没有被重建，两份约 629 MB 的 hosted native ZIP 也未在该复核中下载。旧 17,737 字节 a7 资格摘要与原语言清单保持原字节；后续文档保留失败终态、c6d CLI 和 b999 时间线投影，并原字节加入独立0aaa整函数lowerer投影，没有把这些结论写回旧a7摘要。

本轮 [文件分布](evidence/a7a68d6-language-inventory.json) 从冻结源码清单派生，其意义是文件清点。完整代码、具体目标/profile 与执行主体以精确 commit 链接为准。旧设备、旧 Agent、旧性能结果保留各自时间与源身份；没有对应公开原件的私有观察已明确标注，不作为本轮发布资格。

部分测试的临时 fixture 已按原方法清理，公开摘要没有声称那些已删除字节仍在原件包中。原始 FAIL、timeout、未确认 launch、观测不可用和 PASS 分别记录。只修正测试夹具错误或私有环境条件的后续尝试保留原失败，不通过合并计数、遗漏失利结果或换一份源码继承资格。

README 少列 check-assembly 的一行补正已经与 CLI 测试及官方 source contract 一起应用在 [c6d8ea6 后继](https://github.com/TrillionniumFoundation/Hepta/commit/c6d8ea6d0a6406a43aaa4227992510ee8f3374d3)，不再是未应用补丁。README 属于 source authority；本独立文档提交仍只改 authority 之外的 CURRENT 和审计路径，不能改变原 a7 的被测源码。六命令的专门文档与静态声明保持原语义。

此报告的“下一步”是实际剩余验收依赖，不是已经完成的承诺。代码提交、文档更新、测试通过、合并主干和生产激活是不同事实，应分别报告。

## 11.11 六角色同源资格、93269原始跨仓验收与模块接续

本节快照：**2026-12-12T17:55:36Z**。第11.10节及以前保留各自的原时间与源身份。

### 六角色后端的新实际结果

Hepta **04874475 / tree146b819** 的Source95之后，matching cold与三组既定原生测试均取得原始成功结果：

| 门 | 原作业 | 实际结果 | 整门耗时 |
|---|---|---|---|
| Cold | f7df | 11外层／5049嵌套／38阶段 | 80.442372541秒；官方阶段77.318765321秒 |
| Native20 | f87a | 20个原ID全序一致，零异常 | 49.101887119秒 |
| Native7 | f9b7 | 7个原ID，零异常 | 40.984178061秒 |
| Native6 | fa7b | 6个原ID，零异常 | 2.671052982秒 |

各门保持原180+3秒边界，native命令保留150秒和各自inner limits。原3214文件／83,994,755字节、raw HEAD/index及冷启动输入均稳定；1017文件闭包、B1=B2=B3与修改源码固定点均按原协议检验，没有继承祖先资格。[Cold原件](evidence/048744-six-owner/cold-originals.json)、[Native20](evidence/048744-six-owner/native20-originals.json)、[Native7](evidence/048744-six-owner/native7-originals.json)、[Native6](evidence/048744-six-owner/native6-originals.json)

Native7包含真实sdist/wheel安装、普通MCP、单请求worker和有限供给对象证明；安装路径记录packet、lowering、container各4次入口。Native6单独保留11个packet和22个对象，未执行ARM目标、安装或solver。packet hash仍是producer观察及原始调用记录，不是独立packet精化证明。

Root已完整读回Cold小原件、Native7/6摘要、owner与原stdout并互绑。Native20的10223B摘要、727B stdout和权威终态已读；其单独owner原字节在运输timeout后仍待读，不能把stdout中的hash与完成声明写成独立读过文件。大的观察、查询、包与完整源码快照也未声称全量下载。计算成功与证据阅读深度分别记录。

原GitHub **Formal**在exact048上成功：114项抽象模型定理检查、既定112／20／12测试组和3个加载字节案例通过。原PR **Source**成功，主Core测试组607项；其实际checkout为prospective merge **c42e57fd**，Root读取该提交并确认tree与048的146b819完全相同，仍保留commit区别。原广泛Native工作流在观察点仍运行。[原Source／Formal日志及身份](evidence/048744-six-owner/original-source-formal-ci.json)

NDU原工作流也在048成功，覆盖有限反馈、反转、退化与native workload机制。它仍是未校准的机制检查，不能覆盖历史64个有限选择器案例均较慢的结果，也没有新增真实Agent净收益结论。[NDU原证据](evidence/048744-six-owner/original-ndu-ci.json)

这些结果接通六项有限执行职责。host值物化、文件与持久化、一般ABI、作者工具及更广Core/后端职责仍需逐项迁移。此轮没有新增Mac或手机实机执行。

### Runtime新源码与原始真实SSH联调

**93269cf7 / tree8f8f47** 已发布于[PR458](https://github.com/TrillionniumFoundation/hepta-runtime/pull/458)。七路径改动让管理员成对指定known-hosts文件与SHA；Linux控制端经同一异步descriptor校验，创建封存、读回检查的memfd快照，并由原SSH请求持有至child回收。准备过程使用调用方原绝对期限，省略选项保持既有配置身份。

Root严格重放实际格式化37741B patch，完整核对七个远端blob及5365文件／163,602,238字节的tree。原metadata通过与真正运行分别记录。[发布核对](evidence/runtime-93269/source-publication-review.json)、[实际patch](evidence/runtime-93269/formatted-source.patch)

原GitHub两条工作流都在 **Runtime93269 + Hepta53e** 配对上成功：

| 工作流 | 原run／job | 实际覆盖 |
|---|---|---|
| Common | 49000920113／150717243737 | 82项source controls、fresh build、原cold、语言与真实stdio/SSH生命周期 |
| Audited | 49000920119／150717243693 | 原扩展selfhost、共享执行、ARM对象、二／三角色全部场景；最终71个检查标记均为true |

Audited原命令带全部七个扩展选项；三角色两个目标、Core-only/proof共四场，检查真实安装worker、当前Core接纳、不同请求的原owner、同key旧结果回放及两个fresh供给对象证明。71是报告标记数，不是71个独立测试。两条完整job日志与artifact元数据已保留；约68.9MB／89.6MB ZIP的内部字节尚未由Root独立全读。[Common](evidence/runtime-93269/original-common-ci.json)、[Audited](evidence/runtime-93269/original-audited-ci.json)

这两条原脚本使用默认SSH配置，**未选新known-hosts文件选项**。它们关闭默认SSH兼容与原四场组合缺口，不单独关闭新选项的真实OpenSSH验收，也不属于048六角色跨仓资格。新选项只再验一条有界MCP实链：启动本任务/usr/bin/true，读取同一owner终态与清理，不重复cold、四场或证明。

原完整私有四场方法在执行前发现启动失败清理缺陷：构造后调用start仍处于同一次赋值，start异常会使外层拿不到对象。最小v2先保留对象，并登记失败keygen已产生私钥的实际inode供核对后清理；原四场body、产品及900+3不变。随后因原Audited成功，该完整计划在stage/AST/执行前取消，未执行方法没有被记成PASS。[原缺陷](evidence/runtime-93269/private-four-scene-v1-review.json)、[v2静态修正](evidence/runtime-93269/private-four-scene-v2-review.json)

新原Rust/stdio作业fa3b已用新树启动，保留2640+3秒、单Cargo作业、6GiB；预期每模式87项HIA和12项新trust控制。原权威终态现为success/exit0，1251B原stdout报告PASS且与hex/EOF互绑；79462B详细摘要首次读取运输timeout，组别、构建和stdio明细仍待读，不凭聚合结果冒称已全文核查。原广泛exact-HEAD与prospective-merge Rust任务已通过check/Clippy，nextest仍运行。f580失败及f72c成功保持各自692be身份。[原资源与冻结输入](evidence/runtime-93269/fa2f-probe-fa3b-inputs.json)、[fa3b原终态小链](evidence/runtime-93269/fa3b-original-terminal-small-chain.json)

原543599B完整caller inventory后缀仍待读；Root已核对65536B前缀中49个完整Rust引用及12个远端整文件，不补造末尾不完整记录。health有独立只读SSH路径，本改动不宣称统一全部SSH/SFTP/观察通道。[已读范围](evidence/runtime-93269/caller-prefix-review.json)

### 模块实现与下一步

关键词模块已重基到048，保留15个作者文件与需实际生成的5个文件。最终方法v3完成Root与独立审阅，修复cold/module观察器在timeout清理后丢失最后累计输出的问题，未放宽成功条件或原期限。create-only staging已开始；运输timeout沿原upload ID、offset与bytes恢复，metadata和资格尚未通过。[方法清单](evidence/module-successors/keyword-v3-manifest.json)、[Root复核](evidence/module-successors/keyword-v3-root-review.json)、[独立复核](evidence/module-successors/keyword-v3-independent-review.json)

带类型模块已补为完整13文件v5：显式类型slot符号、真实undefined函数与PLT32重定位，使用既有HIA ELF链接器。控制定义包括聚合129函数、完整64位结果及16个不同高位参数的顺序检查。它仍无AST、生成、测试或native执行；当前父树是048，最终必须接实际keyword提交，不能把JavaScript算出的期望值当作HIA实测。[v5 manifest](evidence/module-successors/typed-scalar-v5-manifest.json)、[v5 patch](evidence/module-successors/typed-scalar-v5.patch)、[空selector窄审](evidence/module-successors/typed-empty-selector-review.json)

后续按实际依赖接续：

1. 完成keyword实际metadata、Source16、classic cold、Native4与完整module矩阵，发布真实生成树。
2. typed v5接该真实父提交，重新生成并执行原Source/cold/Native门；保持纯标量子集边界。
3. Runtime六角色源码接93269，读取真实048安装query的worker/backend身份，再做官方family/REA生成与新配对资格，不填推测pin。
4. 收当前93269原Rust终态、完成全caller审查及单一显式trust实链。
5. 继续作者工具闭环、持久化与恢复、一般模块/ABI、设备系统接口、独立证明检查与代表性性能/Agent成本实验。

“绝对安全”或“全部程序都比Rust/C++快”不能通过测试打勾成立。可验收目标应固定性质、规格、可信基、目标与工作负载，并保留失败、成本和未覆盖范围。本节没有main合并、生产激活或已运行40小时的声明。

## 11.12 原始广泛 CI 完成、私有摘要全文恢复与剩余实施路径

本节快照：**2026-12-12T18:49:41Z**。以前各节保留各自观察时刻；本节更新当前验收状态，不改写旧失败、未知请求或已经限定的证明范围。

### Hepta 六角色实现的原始 Native CI 已完成

**04874475 / tree146b819** 对应的原始工作流 **48994784763**，Source 与 Native 两个 job 均成功。Native job **150697321123** 的 **79个步骤全部成功**；完整原日志531,549字节，SHA256为 `81463b912a8a65ffa13a6890de5009535be7cfc402b428da360f6d276b190be7`。日志实际checkout仍是PR合并预览 **c42e57fd**，其完整tree已独立核实等于048的146b819；没有把合并提交改称精确头提交。[原Native CI及Root核对](evidence/048744-six-owner/original-native-ci.json)

原日志含53组unittest输出，均为OK；这些组可能重叠，不累加为独立测试总数。六角色JSON/Core/ARM64组实际运行7项，耗时69.977秒。该结果补足此前仍运行的广泛Native门，与既有Source95、matching cold和Native20/7/6分别保留。它仍不是新Mac/Android实机资格，也不覆盖未发布的keyword或typed模块。

原artifact元数据记录874,179,361字节ZIP及SHA；Root没有下载并逐项审阅这个ZIP。此前Native20单独owner文件、大的私有源码快照等待读范围也没有因CI成功被抹去。

### Runtime 两条原始广泛 CI 与私有 Rust/stdio 都有实际成功结果

**Runtime93269cf / tree8f8f47** 的原始工作流 **49000920130** 已全部完成：

| 原作业 | 实际checkout | 结果 | 完整原日志 |
|---|---|---|---|
| exact-head /150717243681 | 93269cf7 | 30个步骤全部成功 | 1,330,567字节 |
| prospective-merge /150717243990 | 6e068419 | 26个步骤全部成功 | 1,312,933字节 |

Root另读Git原始commit对象：6e068419的父提交为692be和93269，完整tree等于93269的8f8f47。两份日志均完整取得、计算SHA、保存并全文读回；源码身份、所有测试结果行及关键Release段已核对，不把逐项保存日志描述为对每一行通用构建输出都做过语义审查。[原CI证据](evidence/runtime-93269/original-broad-ci.json)、[精确头日志](evidence/runtime-93269/original-exact-head-ci.log)、[合并预览日志](evidence/runtime-93269/original-prospective-merge-ci.log)

每一条lane的实际nextest结果相同：

| 配置 | 运行且通过 | 跳过 | 其中HIA / trust |
|---|---:|---:|---:|
| all-features | 2,786 | 46 | 87 /12 |
| no-default-features | 2,741 | 34 | 87 /12 |

两种配置、两条lane不相加为独立用例数；跳过项仍明确保留。两条lane均完成Release构建、真实JavaScript MCP取消后同owner恢复、stderr阻塞下的回复检查。Release二进制SHA均为 `86054ecc6345d2fe0766e4a5204704e5b8e8f1907f78351dbc6a5e67ef4a1fc6`。精确头lane还通过原有REA parser、Linux syscall-denial与独立ZIP结构检查。它们不使229 OPEN /0 qualified /NOT_REVERIFIED的广泛迁移清单自动关闭。

原私有Rust/stdio作业 **fa3b** 的79,462字节摘要现已完整恢复。Root从两个原生SDK结果分别解码原0–65,535与65,536–79,461字节，核对相同文件version、连续offset、EOF及各段和全文件SHA，确认与保存的Git原字节一致；纳秒整数按原十进制值保留。全过程没有重跑资格，也没有重发那个状态未知的只读诊断进程。[完整原摘要](evidence/runtime-93269/fa3b-complete-summary.json)、[原前缀](evidence/runtime-93269/fa3b-prefix-originals.json)、[原尾页与恢复](evidence/runtime-93269/fa3b-tail-originals.json)、[Root核对](evidence/runtime-93269/fa3b-complete-root-review.json)

摘要记录整个私有门1,843.1938266023062秒，保留2640+3秒、单Cargo作业和6GiB。四组实际记录为每模式HIA87、trust12，failed/ignored均0；Root逐组核对实际完整测试名集合，与同源码原始GitHub日志一致。21条命令均按原预期退出；源码、raw Git/index、工具、controller和17个旧产物前后身份稳定。

实际新私有debug二进制为57,471,616字节，SHA `7cefff9a200cc194bd39933a094d25b160099b721cc2951ed83552f2b9b0eba1`。原记录如实区分build输出nlink2与新私有artifact的0700/nlink1，并记录逐字节相同、未复用旧二进制。它与GitHub Release镜像是不同构建，不互相替代。原摘要记录公开legacy stdio目录124项；原2,876字节publication文件及23,753字节stdio详细摘要仍待单独读回，不能把摘要引用写成这些原件已读。

fa3b没有发起SSH或worker请求，原最终状态仍为 **HOLD_PENDING_COMPLETE_CALLER_REVIEW_AND_ACTUAL_SSH**。目前完整543,599字节caller清单后缀和一次显式known-hosts选择的真实MCP→SSH→终态链仍在推进。已审阅的窄方法保持180+3秒，只执行本任务的 `/usr/bin/true`，不重复已有四场或冷启动；实际绑定仍须完整caller、新binary publication和当前工具身份。[实际trust方法](evidence/runtime-93269/selected-trust-live-method.json)、[独立审阅](evidence/runtime-93269/selected-trust-independent-review.json)、[Root审阅](evidence/runtime-93269/selected-trust-root-review.json)

### 新候选的实际状态与运输阻塞

新Runtime六角色接入的11个作者文件已严格重放于93269；官方生成后预期13路径。metadata v1在执行前发现带引号workflow SHA的regex问题，v1r1已做单hunk修正，并获Root与独立审阅。Source136方法和预测每模式95项HIA＋12项trust的Rust绑定模板也已读完；95个函数名已在精确作者稿或不变父源码中逐项匹配。**实际metadata、格式化生成树、048安装worker/backend pin和新配对执行仍未完成**，方法审阅不能计成运行通过。[metadata修正](evidence/runtime-successors/six-owner-metadata-v1r1.json)、[Root审阅](evidence/runtime-successors/six-owner-metadata-root-review.json)、[Source方法](evidence/runtime-successors/six-owner-source136-method.json)、[Rust模板](evidence/runtime-successors/six-owner-rust-stdio-template.json)

keyword的两次分块upload均已通过官方abort结束，未commit输出。后续固定公开Git blob的HTTPS下载原请求返回transport timeout且没有job id，执行历史仍UNKNOWN；只读file_info得到FileNotFound，原process_list则因1MiB原响应预算失败。它们是读取结果，均不构成下载进程终态。原下载没有重发，stage和metadata仍为0。当前准备独立GitHub metadata-only执行入口：固定048和同一payload，使用官方Python3.14.10，保留原180+3秒、官方生成两轮和20路径冻结；此入口尚未触发，不能提前记为恢复成功。[原读取失败与未知状态](evidence/module-successors/keyword-original-recovery-read-failures.json)

typed v5已完成keyword作者稿上的临时并集合并及九个metadata/binder/gate方法的静态审阅；实际keyword父提交仍为空。独立审阅发现的三个audit-Git timeout输出留存缺陷已用严格三hunk v2修正，原成功标准和期限不变。3237源文件、1040闭包及Source32/Native6仍是待实际生成/收集核对的预测，不是新的运行结果。[方法Root复核](evidence/module-successors/typed-v5-methods-root-review.json)、[独立复核](evidence/module-successors/typed-v5-methods-independent-review.json)、[修正后的门](evidence/module-successors/typed-v5-corrected-gates.json)

### 跨平台新缺口与实施顺序

Root直接读了048的现有Mac与Android qualifier：它们仍调用宿主ARM发射器。另一个底层事实是 `NativeHiaJsonImage` 明确要求Linux/x86-64/LP64；public dict/Program builder即使映射JSON组件，也明确不宣称执行了原始JSON intake入口。这些边界决定了新实机验收必须改为：

1. 在Linux/x86-64上，用真实raw-artifact worker经过六组件链，产生11个程序、两个目标共22个新对象；保留原import/emit请求、typed回执、六manifest和原owner终态。
2. Mac及手机只消费这些固定对象，并核对对象text与源/回执身份，保持原每设备868输入的独立oracle和原设备边界。
3. 分别报告producer与device consumer源码身份；没有新对象或原件时拒绝执行，不能替换为旧22对象或hosted发射器。

正在编写严格reader和两个官方qualifier的retained分支；本快照没有新的Mac/Android运行。[精确源码与缺口核对](evidence/048744-six-owner/platform-original-route-review.json)

当前推进依赖为keyword实际metadata→发布真实生成父树→原Source/cold/Native/module门→typed实际重基；另一条为Runtime六角色实际metadata与048身份→新配对验证；设备链与显式SSH trust继续独立推进。已有独立语言、机器码和有限自举结论成立，但整套后端/Core、作者工具、持久化/恢复、一般ABI、设备系统接口、独立证明检查和真实Agent/NDU净收益仍各有明确验收工作。

## 14. Keyword发布、Typed实际重基与Runtime首败修复

本节快照为2026-12-12T21:59:00Z。再次读取后，两仓main仍分别为Hepta4eb5d124和Runtime7f0d5f16。本轮特性提交及其独立资格不等于已合入main或已部署。

### 14.1 Keyword新实现与原始Source

[bd2e6a9 / PR1296](https://github.com/TrillionniumFoundation/Hepta/pull/1296) 唯一父为048，完整树ac7b497，共3,229文件／84,710,966字节，实际修改19路径。原metadata返回20份文件，其中覆盖清单未变，没有将它虚计为第20项修改。所有发布内容、递归树和父身份已实际核对。

这次把keyword table、compiler core及bundle packer拆成有界HIA组件，保留原容量、语义拒绝顺序和资格矩阵。它解决专用keyword模块闭环；一般模块ABI、任意编译器容量及规范HIA作者源仍另行验收。

原[Core PR run49028317004](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49028317004) 的Source job150806039062全部26步成功。实际prospective merge e1a98dbc与ac7完整源树相同。独立Keyword16项、原607项广泛Source组均通过；不同组不相加冒充唯一测试总数。官方生成、无条件完整Core检查、contract/coverage及干净差异检查均通过，真正履行了原metadata中延后的完整Core义务，原PENDING记录不改写。Source门仍明确whole_native_delivery_qualified=false。

Formal和NDU工作流通过；Native已通过cold、Keyword原生交付和模块代际矩阵，仍在执行原有普通调用链回归。没有通过删门、放宽上限或转移旧结果来制造通过。[完整Source证据](evidence/module-successors/keyword-original-source-ci.json)、[原日志](evidence/module-successors/keyword-original-source-ci.log)、[metadata与发布核对](evidence/module-successors/keyword-publication-original.json)。

### 14.2 Typed绑定实际父树，资格尚未执行

13份作者文件／17hunks已严格重基到bd2e/ac7。六份既有before同时匹配原字节和父完整清单；七个新增路径在父树不存在。两个重叠文件保留Keyword增量，其余11份after与先前已审版本相同。

Root及独立复核分别重建修改。方法仅两文件／五hunks变化：固定真实父身份，并将完整Core门保留在产品原无条件Source CI，metadata及binder记录DEFERRED/PENDING、accepted_as_pass=false并绑定workflow SHA。原六份资格方法及30/120/150/180+3等边界不变。

该有限接口含真实HIA-to-HIA调用、ELF未定义符号与PLT32重定位、原生导入导出类型名及独立对象链接执行。内部槽ABI与公开SysV wrapper分开。计划129定义控制只针对两个真实模块，不证明任意工作区或一般自举编译器。资源、借用、一般CFG和递归等仍未支持。

尚未观察的环境字段保持空值；没有把模板当作实际绑定。三项官方生成两轮、Source32、matching cold和Native6均未运行。下一步在新runner实际观察父源码、HEAD/index及工具后执行。[Root重基核对](evidence/module-successors/typed-actual-keyword-rebase-root.json)、[独立方法复核](evidence/module-successors/typed-actual-keyword-rebase-independent.json)。

### 14.3 Runtime原失败：工作树与临时index不一致

原controller b498/run49019259308/job150776701356保持失败。原归档131成员已通过完整结构、长度、CRC及成员身份检查。最初128上限的读取拒绝也保留；后续例外只适用于固定归档，读取成功不代表产品通过。

原metadata31条子命令均完成且退出0，最终精确13路径守卫却只发现12个变化，没有额外未审路径。唯一缺项common integration workflow的原8,866字节已含048 pin／新blob4ddd8d8；临时index仍持有旧blob5abcf1c。完整5,365条index及校验和已解析并重算tree，确认了字节与index脱节。

原owner退出1、非超时、约6.039秒且清理完成；没有candidate freeze或成功candidate-source。collector保全失败并记录publication0，因此不能从归档内13个工作树文件拼造“成功冻结”。修复将由已验证字节生成Git对象，直接写入私有index条目，再执行原完整路径和源码守卫。产品源码、13路径要求及预算不缩减。具体内部stat-cache机制仍未唯一确定。[原失败与index对照](evidence/runtime-successors/six-owner-original-metadata-failure.json)。

93269原资格独立保留。此前未完整读取的543,599字节调用者清单／审计、原二进制发布和原stdio现已补齐。清单60引用中52条Rust引用涉及22文件；完整语义阅读实际覆盖14份Rust调用者文件，不能写成22份全读。私有stdio实际3.781894322秒、124工具中11项HIA、零SSH、一次安装查询。[调用者全文核对](evidence/runtime-93269/full-caller-readback.json)、[发布原件](evidence/runtime-93269/private-binary-publication.json)、[stdio原件](evidence/runtime-93269/private-stdio-original.json)。

### 14.4 原组件材料与新设备资格的边界

048原小归档完整解码，53份选定原件包括六组件manifest、镜像、build/compile receipt及两条worker安装查询，其共同编译器、源闭包和typed receipt关系已核实。该读取没有执行新机器码。

原hosted cold实际130.895563233秒，11outer检查、1,017源闭包文件，符合180+3及清理要求；stdout报告5049nested检查，phase index记录38通过。这与私有77.318765／80.442373秒是不同执行，不能选择短时间替换hosted观察。

约33.39MB的完整nested报告仍只有原大小及摘要，新[只读提取](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49030112258)只取原成员、不重跑资格。原件完整后才继续精确路径材料化与22个新目标对象生产。当前新增对象0、新Mac/Android执行0，历史设备结果不转移到048。[六组件及查询原件复核](evidence/048744-six-owner/original-retained-components.json)。

### 14.5 活的Agent发现接口与未完成的定义交付

本轮实际只读hia_describe(manifest)成功，返回hepta.hia.agent-native.v1、hepta.hia.program.v8、hia-backend-v1、hia-artifact-v1及服务器生成的资源引用。这提供了新agent从工具发现语言的实际入口证据。

但部署catalog61325aad不同于审计候选，不能推断部署commit。随后原资源、backend、language三次首段请求均返回MCP超时，无正文或应用终态；没有重试、candidate、emit、evaluate、adopt或SSH探测。只能确认manifest发现成功，不能确认定义已交付，也不能把超时解释为语言能力缺失。[发现原件](evidence/runtime-93269/live-discovery.json)、[三次原超时](evidence/runtime-93269/live-discovery-original-timeouts.json)。


## 15. 原始完整 CI、Runtime 发布与剩余资格

本节快照为 2026-12-12T23:56:07Z。材料读取、源码发布、测试通过和设备执行分别记录，不互相替代。

### 15.1 Keyword 原始门完成

bd2/ac7 的原 PR run49028317004 与 push run49028262987 均已完整成功，各含 Source26 步、Native82 步；82 是工作流步骤数。完整 PR Native 日志 538,844 字节已保全、全文回读，实际 prospective merge e1a98dbc 的树等于 ac7。matching cold、模块矩阵及普通调用链均在原作业内通过，metadata 原 PENDING 原件不改写。Formal、NDU 通过，NDU 仅证明其有限机制。这闭合专用 Keyword 切片，不证明一般模块 ABI、资源语义和全语言自举。

[Native 核对](evidence/module-successors/keyword-original-native-ci.json)、[完整日志](evidence/module-successors/keyword-original-native-ci.log)。

### 15.2 Runtime 六组件接口发布，HIA95 两模式通过

[Runtime b5af / PR459](https://github.com/TrillionniumFoundation/hepta-runtime/pull/459) 实际父为 93269，完整树 46cca9 含 5,365 文件、163,747,206 字节、13 处修改；完整树及各源字节已核实。实际格式化 25 hunks、142 处引用已独立审阅。既有 11 项 HIA 工具及默认 v1/v2 保留，v3 显式携带六组 manifest/digest 并绑定 048 producer。

[原 run49039216282](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49039216282) / job150841336792 成功，完整日志明确 checkout b5af。all-features/no-default-features 各运行同一组 95 个 HIA 测试，均 0 failed/0 ignored，不能宣传为 190 个不同测试。105,054 字节原日志已回读；artifact 名称中的 merge 字符串不能覆盖实际 checkout。

原 b498 失败保留；后续 58581 的 prepare/metadata 成功与 collector/job 失败分别保存。固定原件重建及实际格式化审阅支持源码发布，不把原 collector FAIL 改写为 PASS；原 parent 错字仅用外部 erratum 对账。

Source136 专用 controller 仍禁用审阅，四组 11/90/29/6、mapper exit0、parity OPEN/exit3。原 180/60/3 秒及尾部保留 15 秒不变；不重复已通过的 HIA95 编译。新 broad、common/audited、Trust12、二进制及 stdio 各取自身真实结果，旧 93269 资格不转移。REA 仍为 229 OPEN/0 qualified/NOT_REVERIFIED。

[发布核对](evidence/runtime-successors/six-owner-publication-root.json)、[实际格式化与调用者](evidence/runtime-successors/six-owner-actual-formatted-callers.json)、[原 HIA95](evidence/runtime-successors/six-owner-original-hia95-ci.json)、[原日志](evidence/runtime-successors/six-owner-original-hia95-ci.log)。

### 15.3 Typed 原 metadata 失败，产品提交与树仍未生成

[原 run49033231157](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49033231157) / job150821924805 的 prepare 成功、metadata 与 inline collector 失败、artifact 上传成功。产品 commit/tree 仍为空。两次巨大原日志下载均 Transport closed，无日志正文，首因 UNKNOWN。

只读 controller15a44a / run49041608406 仅取固定原 artifact16643979658，不重跑资格。固定 reader/decoder 已审；128 成员、32 MiB raw、16 MiB 单件、5 MiB ZIP 上限不变。若首次真实原件不满足限制，保留拒绝后依据实际中央目录考虑精确例外，不静默扩限。

另一个尚未执行的资格适配器存在静态问题：外层 210/195 秒被传给最高接受 180 秒的产品 owner。现已将外层改为独立进程领导者和原始管道捕获，Source120/cold180/Native150、whole180、cleanup3 等原边界不变。这不是已经证实的原 metadata 失败原因。13 作者文件、六份正式方法及真实产品资格仍待原 metadata 成功。

[原失败/API/读取错误](evidence/module-successors/typed-original-metadata-failure.json)、[外层捕获静态修复](evidence/module-successors/typed-qualification-capture-review.json)。

### 15.4 048 原大报告读全，新平台任务已发布

只读 carrier54ea 成功。Root 从完整原日志还原 3,374,633 字节 ZIP，核全部 9 成员长度、CRC 和摘要。原 33,390,025 字节 qualification.json 已全文读取：5,049 true 检查、1,017 源文件、38 成功阶段、6 generations，原 B1=B2=B3 相同；报告明确 whole_HIA_language_self_hosted=false、compiler_correctness_formally_proved=false。原外层 130.895563233 秒与 nested 自报时间分别保存，不替换为私有较短观察。读取旧材料没有新增资格。[完整 nested 核对](evidence/048744-six-owner/complete-original-nested-read.json)。

新 producer eb657a / run49041774631 已发布，唯父 048，完整 11 文件树已核实；启用只更新实际原件身份及 workflow 输入摘要。新 runner 必须实际观察环境、工具所有权、完整源闭包。54 条历史路径按原字节 create-only 材料化，不声称与历史连续 custody。计划 22 个新 ARM 对象不等于设备执行。

Consumer 六份作者源码已独立复核；官方契约 metadata controller68f303 / run49042561230 已发布，唯父 bd2。只在原 90/30/3 边界内核实际完整源清单、官方生成两轮和 check-only。最终七路径和产品树待原运行给出；Source8、Mac/Android 执行和新 Runtime 配对均未通过，历史 868 输入不转移。

[Producer 启用](evidence/048744-six-owner/hosted-subject-producer-activation.json)、[Consumer metadata 启用](evidence/048744-six-owner/retained-consumer-metadata-activation.json)。

### 15.5 实际编译器 helper-v2 完整作者稿

15 路径、32 hunks 已 Root 严格重构并独立复核，采用实际编译器 f96 integer_type、f98 scalar_type 原函数体及 read/write/trap effects；f98 实际调用 f96。新增比较、布尔/select 六种纯操作及明确 v2 槽 ABI、签名/effect 覆盖。原 v1 ABI、生成器和容量保持。

新测试检查 E8/PLT32、unsigned 高位、两侧布尔/select、v1/v2 隔离、warm custody、full-u64 observer。Source5/Native4 只是尚未加载执行的定义数；三代机器码、完整 u64 输出等均为待检验条件。依赖尚未生成的实际 Typed 产品父，不使用预测树造产品提交。没有 AST、正式生成、cold 或 native 执行。一般 CFG、内存、资源、递归及全后端迁移仍未闭合。[完整静态核对](evidence/module-successors/compiler-helper-v2-root.json)。

### 15.6 执行次序与文档旧基线

并行推进 Typed 原失败定位、Source136 controller 审查和缺失门、新平台 producer/consumer 实际材料、b5af 其余原 CI；实际 Typed 产品父成立后继续 helper-v2。每个结果保留真实源码、原运行及失败边界。

旧文档 push Core49032350390 的 Source 成功，Native 的 test_explicit_target_parsing_keeps_selected_arm_emission_refused 失败：期待 native helper selections，实际返回 selected backend requires target x86_64-unknown-linux-gnu。它属于文档分支继承的旧源码，不是 bd2/b5af 新回归；另一个原 PR Core 仍在执行。本批文档不改写原结果。

此批仅新增报告和证据，所有路径须核在源码资格闭包外。文档提交使用 GitHub 官方支持的 [skip ci] 避免再次触发同一批长期源码作业；它不会产生通过结果，required checks 可能保持 Pending。PR 保持 draft，不合并 main，不激活部署。

## 16. 实际失败定位、修复发布与已有覆盖

本节快照为 2026-12-13T00:59:17Z。新修复不改写旧失败，未生成的产品与未执行的资格仍为空。

**Typed 首因已确认。**固定 carrier 原日志与七份 API 恢复了 3,568,565 字节原 ZIP。首次默认128成员检查拒绝后，依据实际149成员中央目录，仅增加固定artifact/大小/SHA的149例外。全部149成员、11,699,901字节 raw 完成结构、CRC、长度和SHA核验。原metadata39条命令的前38条均退出0，官方三项生成两轮源图逐字相同，生成检查通过；最后 git diff --cached --check 返回2，68字节原stdout指向 tests/test_hia_scalar_modules_native.py:788 的末尾空行。非超时，原owner清理完成。Collector preservation_complete=true，按设计返回1保留metadata失败，publication0。Loader实际6/20/1/3/2/6，测试执行仍0。

修复只删除测试文件最后一个LF，45,264→45,263字节，仍保留最终LF和全部断言；其余十二作者文件不变。新[e06eb5f / run49046932070](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49046932070)已发布，六文件完整树04f00a，唯父和独立产品checkout均bd2，原a57d/ref不改。Workload/launcher/collector、180/30/15/3、确定性index、diff检查、16路径/3237文件/1040闭包及Core DEFERRED/PENDING全部保留。新run49046932070/job150866495205现已实际SUCCESS，prepare/metadata/collector/upload四项全部成功。原artifact16647163493为4,565,316字节，SHA a3a294120d424554df7691a8e269c6b01ca62e3d89fedba4987f29274df40e2a。一份专用完整log请求返回0字节Transport closed，已保存且不重试；固定原ZIP读取继续。成功流程在旧command38后还有命令，不能把旧失败的39条前缀当完整成功总数。实际16生成文件、完整源图及产品树须由新原件验收，不接收旧失败产物。Helper-v2十五份after不变，待实际Typed产品后重绑完整before-map。[新原API与读取错误](evidence/module-successors/typed-eof-original-api.json)。[原诊断](evidence/module-successors/typed-original-metadata-root-cause.json)、[修复核对](evidence/module-successors/typed-eof-repair-root.json)。

**Runtime common 已完整通过。**原run49039216228/job150841336667真实checkout b5af/048，Source90、cold outer11、language1242、report assertions10与实际MCP/SSH/native consumer十项布尔检查分别通过。Common只有原disposable-sshd选项，不能冒充audited八选项/v3资格。随后独立audited原run49039216249/job150841336553也SUCCESS，原b5af/048、八个选项和104项true检查已全文核；其中四个v3六组件场景共32项。大artifact93,040,858字节仅核身份，未下载nested worker/query/object原件；不据摘要宣布新Mac/Android执行。原push broad49039188709则FAIL：2,794执行、2,793通过、1失败、46 skipped，exit100；no-default/release均跳过。唯一失败为cancelled_rpc_retains_both_owner_guard_and_store_lock_through_late_rename，在weight_artifact_cohort_tests.rs:392 unwrap了unsafe owner-record length，0.013秒且非timeout。代码首因继续审阅，原HIA95/trust12均逐名PASS。[原broad/audited索引](evidence/runtime-successors/six-owner-original-broad-audited-ci.json)、[逐项原证据](evidence/runtime-successors/six-owner-original-broad-audited-projection.json)。[原索引](evidence/runtime-successors/six-owner-original-common-ci.json)、[原日志](evidence/runtime-successors/six-owner-original-common-ci.log)。

原hygiene也通过。逐名核对确认catalog11由hygiene通过、Source90由common通过、REA29是hygiene362大套中相同的29个方法，真实229库mapper exit0也有原记录。原push完整日志确认CI-contract6六项通过。真实默认库的独立parity CLI exit3仍缺，两个合成工具的fixture不能替代它。完整Source136 v2保持禁用；只为缺项发布21313e0/treee1bac5、唯父b5af的六文件独立控制器，原run49048286105读取时排队。仅执行一次真实库--require-parity，保留原60+3、15秒最终核对预留；新监督120+3，预期实际exit3，完整5365文件原映射前后逐字核。不重复11/90/29/6、mapper0或95。[单CLI启用](evidence/runtime-successors/real-parity-cli-activation.json)。REA仍229 OPEN/0 qualified/NOT_REVERIFIED。[Hygiene](evidence/runtime-successors/six-owner-original-hygiene-ci.json)、[覆盖核对](evidence/runtime-successors/six-owner-source-coverage.json)。

**两项平台适配失败已定位。**Producer eb657的prepare真实outcome=failure：相对配置参数被绝对路径守卫拒绝；API conclusion因continue-on-error显示success，但produce skipped、最终gate失败、artifact0。修复仅改quoted绝对位置参数，并同步新分支/prepare/input身份。新[f390d77 / run49045952501](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49045952501)已发布，唯父048，三文件四hunks，八文件及六方法和预算不变；原run现已FAIL，prepare原exit1，produce skipped，上传原287,105字节artifact16647477554成功，最终guard失败。原summary3,509字节尚未读取，精确exception/stat仍UNKNOWN，不能从API continue-on-error的success猜准备已成功，也不猜Python为首因。固定原小ZIP读取在准备，未重跑producer。[新原失败](evidence/048744-six-owner/hosted-producer-absolute-path-original-failure.json)。[原失败](evidence/048744-six-owner/hosted-producer-original-failure.json)、[路径修复](evidence/048744-six-owner/hosted-producer-absolute-path-repair.json)。

Consumer68f在c.tool(sys.executable)读取托管Python时被private-file的regular/nlink/owner/mode/size合取检查拒绝。原日志无具体stat，子条件未知；commands=[]，TASK尚未创建，官方生成skipped，后续collector/upload因无目录文件失败，artifact0。新稿为固定预安装Python/Git建立明确工具类别并保全早期stat/异常；私有输入守卫、产品官方生成器、预算和final7保持。Root与独立二审完成后已发布1e3c635/tree5f6784，控制器父68f、产品仍独立bd2；run49048104219读取时queued。21 hunks严格重放、十文件完整GET，启用只改workflow/plan/manifest；还没有新最终七文件产品或设备结果。[修复启用](evidence/048744-six-owner/consumer-tools-repair-activation.json)。[原失败完整核对](evidence/048744-six-owner/consumer-original-tool-identity-failure.json)。

结构化报告将旧blockers移入明确历史字段，再更新当前数组；第15.3标题已澄清“产品提交与树仍未生成”，已知基线父bd2不再写成未知。当前继续Typed成功原件→实际产品→Source32/cold/Native6、平台失败原件与修复→新22对象→设备、Runtime唯一原broad失败修复与parity缺项，再将helper-v2绑定实际产品。全套HIA作者源、一般模块/内存/资源/CFG、产品恢复、完整平台接口、实现级证明及全成本NDU/性能仍开放。


## 17. Typed 产品发布、Runtime 原 PR 通过及平台环境修复

本节快照：**2026-12-13T02:41:28Z**。这是当前状态；第15、16节的“待读取”“排队”“尚未生成产品”等描述保留历史含义。新增代码、原始产物验收、功能资格与部署分别记录。

### 17.1 Typed 完整原始元数据已验收，实际产品已发布

原e06控制器run49046932070/job150866495205的artifact16647163493现已完整读取。ZIP为4,565,316字节，SHA256为`a3a294120d424554df7691a8e269c6b01ca62e3d89fedba4987f29274df40e2a`；164个成员合计14,947,870原始字节，全部经过结构、CRC及SHA核对。运输包对相同内容去重为86个对象，不改变164个原始成员。完整42条命令、84份stdout/stderr保留，所有返回码为0，无timeout；两轮官方生成结果一致。完整Git索引、16个最终文件、全部源码及1040文件closure分别核对。[原始索引](evidence/module-successors/typed-eof-original-index.json)、[原始ZIP](evidence/module-successors/typed-eof-original.zip)。

| 项目 | 实际身份 |
| --- | --- |
| 产品提交 | `9e6ffecbb022d18ebbacf97edbe96ec2878fb9f1` |
| 产品完整tree | `aecd65cf36d4d9ad3096b9f843591550da30e7f4` |
| 唯一父提交 | `bd2e6a9bdb44a1a40f9eecb2eb55f3af7329c3ab` |
| 变更 |16文件，13作者文件及3正式生成文件 |
| 完整源码 |3237文件，85,070,975字节 |
| 自举声明closure |1039 authority文件加契约本身，共1040 |
| 审阅入口 |[草稿PR1297](https://github.com/TrillionniumFoundation/Hepta/pull/1297) |

16个blob及完整tree、commit、branch和PR均远端回读核实。[Root验收](evidence/module-successors/typed-product-root-acceptance.json)、[独立验收](evidence/module-successors/typed-product-independent-acceptance.json)。二进制ZIP由已核对原始字节创建Git blob，返回内容寻址身份一致；文本工具不支持二进制blob全文UTF-8回读，未将该检查写成已完成。

本次扩展是Linux x86-64纯标量模块：HIA原生类型签名、跨模块call、符号和重定位。支持u64、usize、u32、u8、bool、u16，最多16参数、单一结果；HIA处理接口匹配和最终代码/重定位，Python仍负责准入、封装和发布。资源、能力、借用、返回loan、一般效果、分支、多结果、带符号类型、递归及导入环不在该profile。它推动模块闭环，尚不能证明整套Core或所有语义自举。

旧a57的EOF失败、一次零字节日志运输失败和首次164成员策略拒绝均保留。原metadata中的历史后代清单完整性仍为false，不因命令成功而改写。

### 17.2 Typed 专项资格绑定实际9e6

控制提交`7974d68b031475285fd615c43073d1a16795dd50`，tree`5ee0dbf6995e1a41a433b085cc7e1d892d8d783d`，唯一父提交为9e6。13控制文件、11元数据原件均核对；3份原API逐字一致、8份artifact成员hash一致。启用只改workflow开关、plan开关及状态，六个正式方法不变。[Root启用记录](evidence/module-successors/typed-qualification-root-activation.json)。

[run49056849391](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49056849391)排队中，顺序为Source32 → 一次同源码的全新官方cold → Native6。原预算保持Source120秒、cold180秒、Native整体180秒/命令150秒、compiler20秒、自有ELF/u64子进程2秒、cleanup3秒。新runner环境必须实际观察，不能继承父版本的通过值。完整Core Source门仍在普通产品CI无条件保留，metadata中的DEFERRED/PENDING不等于通过。**截至本快照，9e6的Source32/cold/Native6尚未通过。**

### 17.3 Runtime 原PR两条分支通过，旧push失败保留

原b5af PR run49039216252已SUCCESS。exact-head job150841336639实际checkout为b5af；prospective-merge job150841336951实际checkout为7b1444c，tree与b5af的46cca9完全一致，父提交为93269和b5af。两条分支分别完成以下原始门：[汇总](evidence/runtime-successors/six-owner-original-pr-both.json)、[exact原日志](evidence/runtime-successors/six-owner-original-pr-exact.log)、[merge原日志](evidence/runtime-successors/six-owner-original-pr-merge.log)。

| 原门 | exact与merge各自的实际结果 |
| --- | --- |
| CI contract |6通过 |
| all-features |2794通过，0失败，46跳过 |
| no-default-features |2749通过，0失败，34跳过 |
| HIA与信任测试 |每模式95/95与12/12，逐名核对 |
| release取消/恢复 |通过 |
| release背压 |通过 |

两条release实际二进制SHA256相同，为`c1f3a2379763c37624e5c54b18d6e9c1a7cd58c5a6bf8011bb7efd6a01d40d92`。但原push49039188709仍是2793通过/1失败：取消测试在准入时报告owner record长度不安全，实际数字未保留；后续no-default/release被跳过。同一旧fixture在PR通过不能消除该不稳定性。

修复`23aa91f83e29c2da9f7cf70516b797fdf91fac92`、tree`fcbbc9c38fd8d1a379257c72c25a1a7c9ac7897f`已发布到[PR460](https://github.com/TrillionniumFoundation/hepta-runtime/pull/460)。仅测试文件增加注释及`record.flush().await.unwrap()`，在drop及另一标准FD读取前等待Tokio排队写入完成。没有削弱owner检查、断言或时限，也不将flush称为崩溃持久性保证。该新源码自己的普通CI仍独立进行，不能借用b5af结果。[精确作者稿与依据](evidence/runtime-successors/cancellation-fixture-flush-authoring.json)。

真实b5af parity CLI已在run49048286105/job150870912198执行：实际exit3、stdout1329字节、stderr0、耗时3.176307829999999秒，229 OPEN/0 qualified/NOT_REVERIFIED。退出3与不满足parity的内容均完整保留，不能称作229工具资格通过；Source136仍disabled/unexecuted。[实际CLI证据](evidence/runtime-successors/real-parity-cli-original.json)、[完整日志](evidence/runtime-successors/real-parity-cli-original.log)。

### 17.4 平台修复：先恢复运行环境，再跑原正式方法

f390 producer原run49045952501仍FAIL，生产步骤SKIPPED。19个artifact成员已完整读取，原ZIP287,105字节。5条Git命令成功后，`current_ref(..., trusted_python=True)`被原复合文件守卫拒绝；守卫要求常规文件、root所有者、无022写权限及大小边界，但原记录未保存Python stat，因此**具体失败条件UNKNOWN**。[原始ZIP](evidence/048744-six-owner/hosted-producer-v2-original.zip)。不能用另一个consumer作业的stat补填这次缺失。

新控制器`647fb5848a9d0bc9b0f9d4841f8fafcd89d061f6`、tree`12ba1db973a27b61c964a6291ebb74d2277e8f79`，唯一父提交048，已发布；[run49056982464](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49056982464)排队中。新prepare首先测量固定解释器的实际字节、路径和stat；符合原守卫的文件不修改。确有需要时，只允许在实际GitHub托管runner上、实际非交互sudo授权成立后，对同一固定文件FD改UID为0、去掉022写权限，保持全部文件字节及其他禁止变更的metadata一致。随后重新通过原trusted-Python守卫和原封闭环境启动探针。[Root启用记录](evidence/048744-six-owner/hosted-producer-v3-root-activation.json)、[独立审计](evidence/048744-six-owner/hosted-producer-v3-independent.json)。

六个正式方法及958字节methods清单逐字不变；90/10/3 metadata预算、180+3正式owner、210外层transport和660入口时限保持。sudo/工具/UID/前后stat均待实际测量；普通wrapper没有证明root后代全部清理，因此该字段继续false。环境准备成功也不能代替22个目标对象和真实设备执行。

另一条consumer原1e3c/run49048104219实际记录uid1001、nlink1、17,856字节Python、mode0777，准确失败项是`not mode & 0o022`。新`dc77a35d14dba210949cdfcbeb375b06372a6c17`、tree`a42c813daacdeb28de725b06ba60479846cd3ede`，唯一父1e3c，允许实际同UID单link文件的0777→0755收紧并完整比较同FD前后字节/stat。[原失败](evidence/048744-six-owner/consumer-tools-original-failure.json)、[修复启用](evidence/048744-six-owner/consumer-mode-root-activation.json)。[run49052079042](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49052079042)仍排队；旧68f未保留stat的失败继续UNKNOWN。

截至快照，新ARM目标对象0、新设备执行0。历史11程序/868输入和另一个源码身份的六设备5208结果均未被当作新源码的平台验收。

### 17.5 下一步代码闭环及未闭合目标

helper-v2的15作者文件已绑定实际9e6父树，8个现存before逐字匹配、7个新增路径确实不存在，Typed旧测试的EOF变化不影响这15个文件。[实际before复核](evidence/module-successors/helper-v2-actual-typed-before.json)。六文件metadata控制器已写完，严格6路径43hunks；固定输入保留15作者文件，使用原180+3 owner、30/15子命令、prepare60及collector60/32MiB/512/3072边界。双disabled开关经过独立审查后已开启，实际控制提交为`5714195b02ac093c3225a81a31b6a6d63925b2db`、tree`8d276a1e058cd230de5a35b93f8b0a503e05db82`，唯一父提交9e6；[run49057464552](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49057464552)排队中。[Root启用记录](evidence/module-successors/helper-v2-metadata-root-activation.json)、[独立审计](evidence/module-successors/helper-v2-metadata-independent.json)。预计18最终文件、3245源码、1048closure、73component仅是待执行断言；预计38Source/10Native的loader也未运行。不能将纯静态差异审计写成生成或机器码通过。

后续实际顺序是：完成9e6自身Source/cold/Native及普通Core门；运行helper元数据并读取原始输出后，才发布其真实产品和独立资格；读取两条平台修复的原结果，再处理具体阻断。一般memory/resource/CFG、规范HIA作者入口、剩余Python/Rust所有权、持久性与恢复、完整目标ABI和手机系统接口、实现级证明、计入全部搜索成本的真实NDU收益继续开放。

“绝对安全”“所有程序都快于Rust/C++”“一份通用二进制覆盖所有设备”没有被列为能用几个测试关闭的工程事实。它们仍按第1—10节的模型、适用条件和证据边界回答。

本轮独立main读取仍为Hepta`4eb5d1242f49745f5bceb2134e2db5f189952478`与Runtime`7f0d5f16ed0a44fd111e906aad73dbc7cf90ec0d`。[原API比较](evidence/current-main-ref-comparison.json)。所有新源码保持审阅分支/草稿PR；未合并main，未激活生产。这次文档提交自身不是产品资格。

本次新控制器的实际commit/ref/run/job原API见[发布与排队原件](evidence/v18-publication-and-queue-receipt.json)；23aa原push/PR exact于02:39:33 UTC均进入no-default测试step20，其merge/audited仍排队，尚无新终态日志，[原CI进度](evidence/runtime-successors/cancellation-fixture-original-ci-progress.json)。


## 18. Runtime 修复原始通过、消费端字段修复和下一段 HIA 所有权

本节快照：**2026-12-13T03:32:44Z**。第17节及更早记录按原时间保留；当前状态以本节和结构化报告的 latest_followup_v19 为准。已发布源码、静态作者稿、实际运行结果分别记录。

### 18.1 Runtime 新修复自己的 push 与 PR exact-head 已通过

23aa的原push run49050337818/job150877649675于02:49:02 UTC完成SUCCESS；原PR run49050340835的exact-head job150877658033于03:05:23 UTC完成SUCCESS。两份完整原日志分别为1,333,486与1,333,479字节，均只请求一次，保全后全文回读核hash。两条实际checkout均为23aa。

| 原门 | push的结果 | PR exact-head的结果 |
| --- | --- | --- |
| CI contract |6通过 |6通过 |
| all-features |2794通过，0失败，46跳过 |2794通过，0失败，46跳过 |
| no-default-features |2749通过，0失败，34跳过 |2749通过，0失败，34跳过 |
| HIA与信任测试 |每模式95与12逐名通过 |每模式95与12逐名通过 |
| 旧失败fixture |两模式0.081/0.104秒通过 |两模式0.086/0.107秒通过 |
| release取消/恢复及背压 |通过 |通过 |

[Push索引](evidence/runtime-successors/fixture-flush-push-original-index.json)、[逐项核对](evidence/runtime-successors/fixture-flush-push-semantic.json)、[原日志](evidence/runtime-successors/fixture-flush-push-original.log)、[原API](evidence/runtime-successors/fixture-flush-push-original-api.json)；[PR exact索引](evidence/runtime-successors/fixture-flush-pr-exact-index.json)、[逐项核对](evidence/runtime-successors/fixture-flush-pr-exact-semantic.json)、[原日志](evidence/runtime-successors/fixture-flush-pr-exact.log)、[原API](evidence/runtime-successors/fixture-flush-pr-exact-original-api.json)。

两条release镜像SHA256均为c1f3a2379763c37624e5c54b18d6e9c1a7cd58c5a6bf8011bb7efd6a01d40d92。原JSON的纳秒整数保留为原始UTF-8字符串，未先转JavaScript Number再声称逐字原件；artifact身份已核，ZIP未下载。

修复仍只是测试写入后显式await flush再经另一FD准入，未改生产守卫、断言、时限和重试策略。旧b5af原push的唯一fixture失败仍保留。23aa PR整体尚不能称作通过：prospective-merge job150877658348，以及独立audited run49050340733/job150877657574已经启动，尚未收尾。上述两条成功不替代它们，也不证明新设备或Typed新源码的配对。

### 18.2 消费端模式收紧已生效，原输出字段失败已精确修复

原dc77/run49052079042/job150883271450实际FAIL。mode receipt报告同UID1001、单link、17,856字节Python文件从0777收紧到0755，字节身份比较true；该环境修复不等于consumer或ARM资格。本次完整读取210,479字节原日志，按固定协议恢复53条记录对应的7份原始文件，共99,712字节。每份均核长度、canonical base64、SHA256和Git blob，原JSON文本不改写。[完整原记录与诊断](evidence/048744-six-owner/consumer-mode-original-output-key-failure.json)、[原日志](evidence/048744-six-owner/consumer-mode-original-output-key-failure.log)。

21条准备命令在summary中报告返回0且无timeout；7.509197898秒是prepare整体到failure记录的耗时，不是21条命令耗时之和，但未另外完整读取42份命令stdout/stderr，也未下载解释器前后原始二进制。不能扩大这两项核验范围。真正使prepare失败的是末尾写GITHUB_OUTPUT时使用prepared_sha256，而原common要求名称匹配[a-z_]+。summary先前的PREPARED不能覆盖随后ValueError: one output field；generation仍SKIPPED，collector失败，upload成功，最终七文件产品未生成。

修复7dd63911c156c6299c41d4c3b0f577d84db34852的完整tree为543d2e27ccc1acddc074204533b61b7fd779bcfc，唯一父dc77。producer及workflow reader同时改为prepared_sha，common与plan的父身份改为真实dc77，methods manifest刷新这四个变更文件的pin。合计5路径7hunks，10文件完整树回读一致，三个写入名与三个读取名一致。原正则、换行/value守卫、GITHUB_OUTPUT所有权、权限修复、source payload/authority、generator、collector及90/30/3时限全部不变。[Root发布审查](evidence/048744-six-owner/consumer-output-key-root-publication.json)、[独立完整审查](evidence/048744-six-owner/consumer-output-key-independent.json)。

新[run49060029352](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49060029352)/job150909175570排队中。它是新源码运行，旧dc77没有重跑。另一条Host048 successor647fb58/run49056982464现已实际FAIL：03:22:49–03:23:05 UTC，prepare原outcome=failure、exit1，producer_has_not_run=true、launch=null，produce SKIPPED。prepare的API success来自continue-on-error，不能据此签通过。原完整31,263字节日志及三份API已回读；artifact16652994319为303,063字节、SHA256 f7077c851d055d99601a45f5c50f9815ae7ce8024f951fd28b59cda8d0b2725f，upload称26文件。8,073字节preparation-summary尚未读取，精确首因UNKNOWN，正在准备固定原ZIP读取，不重跑producer。[该次原失败、日志和API](evidence/048744-six-owner/hosted-producer-v3-original-failure.json)。更早f390失败仍缺stat，不能借consumer的stat补填。新22个目标对象、新七文件consumer产品及新设备执行均未接受。

### 18.3 Typed 的 NDU 原门与 v8 证明边界

9e6原NDU run49055460836/job150894309230于02:40:05 UTC完成SUCCESS。完整26,293字节原日志和API已回读，实际checkout9e6，snapshot、guard-controls、reference、prepare、native与publication步骤成功。日志未打印新测试分母或真实agent优化净收益值；37文件artifact身份已核，ZIP未下载。[原始索引](evidence/module-successors/typed-original-ndu-index.json)、[完整日志](evidence/module-successors/typed-original-ndu.log)。

这里仅增加“NDU既有机制的原工作流通过”，不改变第6节对模型调用、搜索总成本和实际净收益不足的判断。9e6普通Core/Formal与7974专项Source32→新cold→Native6仍独立等待，Core完整Source门的DEFERRED/PENDING不是通过。

实际9e6的[hia_translation_validation.py](https://github.com/TrillionniumFoundation/Hepta/blob/9e6ffecbb022d18ebbacf97edbe96ec2878fb9f1/hepta/hia_translation_validation.py)将QUALIFIED_CORE_SCHEMAS固定为v1到v7。Typed/helper输入为Core v8，两个输入均通过verify_program完整重新准入后，该入口仍因v8 schema返回unknown，原因为core_schema_outside_qualified_v1_v7_profile。这里只讨论该标量translation入口，不能由此说仓库完全不存在其他call-proof入口；旧profile成功也不证明Typed跨模块调用或最终链接字节。

没有扩大原白名单。下一步准备单独声明已验证v8到重新验证v7的有限语义投影，保留原始v8完整身份，先限制公开leaf、单block、无call/resource/return_loans和至多trap效果。含read/write声明的真实f96及含call的f98仍应unknown；覆盖它们需要权限上界、调用组合及实现语义的额外证明义务。此方案不是已取得的证明。

### 18.4 下一段真实所有权：原生逐模块文本渲染

完整10作者文件、22hunks、44,403字节patch已经Root逐字审阅、严格重构并核对全部before/after。6个现存before精确等于实际9e6或已审helper作者overlay，4个新路径不存在；实际helper产品父仍为空。[完整作者稿](evidence/module-successors/helper-native-frontend-authoring.json)、[Root静态审查](evidence/module-successors/helper-native-frontend-root-review.json)、[三生产文件独立审查](evidence/module-successors/helper-native-frontend-production-independent.json)、[测试/CLI/CI独立审查](evidence/module-successors/helper-native-frontend-controls-independent.json)。

新路径显式选择graph、helper-object、linker及已有core-frontend四个HIA原生组件，四个compiler digest一致后才进入原生调用。既有构造器可能先映射经检查的可信代码，因此只能说首次entry前一致，不能说任何映射前一致。每个真实partial module Core JSON交给HIA frontend生成汇编文本，entry模块用原elf表示，其余flat；helper对象和linker继续负责接口、机器码、符号及重定位。新入口缺frontend直接拒绝；已选frontend失败不会回退Python renderer。

原JSON、汇编、packet和对象逐模块保留，receipt记录输入字节/hash、表示profile和第四组件身份。Python仍负责JSON/Core准入、graph结果物化、函数与import/export抽取、JSON序列化、HIAMODC2封装及文件发布。本次仅移动文本渲染。

新增2个Source、3个Native和1个workflow控制定义：未解析import不得伪造函数体，缺第四组件在映射前拒绝；实际f98→f96的汇编/packet/object/ELF须与旧v2逐字一致；核真实ctypes entry计数、E8/PLT32-4重定位、完整u64返回；原生拒绝不得回退或发布；错误compiler/schema及warm镜像变更在entry前拒绝。沿用原2秒owned u64 observer和20秒compiler时限。loader的三个warm缓存项通过实际选中对象计数，退出时恢复。

实际compiler的125函数span分析找到8个f96/f98直接caller、11处call。只有f98→f96在当前helper slice内，其他7个caller含9至62个block以及资源/缓冲类型，因此两个helper不能代表整套compiler的多对象闭环。当前稿尚未AST、正式生成、加载测试、cold或Native执行；预计source/closure是待检验断言。必须先接受原helper-v2元数据真实产物并发布产品，再重基此稿。

### 18.5 Agent 发现稿及后续验收

另一份3路径6hunks的v2稿将Typed说明纳入DISCOVERY_FILES和hia_describe资源；把组件名误当可选backend的调用仍返回E_HIA_PROFILE，并给已有choose_supported_profile诊断。11工具schema和可选backend集合不变，没有Typed graph/object/linker执行授权。既有native artifact store若已被选择，保存guide仍可能调用它，所以文档仅声明不调用Typed三组件。[完整作者稿](evidence/module-successors/typed-discovery-v2-authoring.json)、[首轮独审](evidence/module-successors/typed-discovery-v1-independent.json)、[v2增量独审](evidence/module-successors/typed-discovery-v2-independent.json)。

MANIFEST.in既有条目解决sdist输入，setup.py实际按DISCOVERY_FILES复制wheel资源；新登记覆盖后者，尚未构建或验收新wheel。三作者文件属于源码身份闭包，需官方生成器重建、实际查询新worker/backend，不沿用父安装digest。agent_contract.py与helper作者文件重叠，必须保留真实helper after新增的清单。

| 接下来的门 | 关闭所需实际证据 |
| --- | --- |
| Runtime23aa |原merge及audited分别完成，精确checkout/pair和完整日志 |
| Typed9e6 |普通Core/Formal、专项Source32、新cold、Native6均绑定实际9e6 |
| helper-v2 |原metadata完整产物、双轮一致、真实产品，再Source/Native |
| 原生frontend与发现稿 |在真实helper产品叠加、官方生成、新Source/cold/Native、安装资源与身份核验 |
| 新ARM平台 |原producer/consumer方法成功，取得22真实对象后在实际设备执行 |
| v8证明 |独立scope和原始身份、严格拒绝、真实solver/反例及独立check |
| 更广目标 |一般CFG/资源/内存、自身作者工具、hosted所有权、持久恢复、完整ABI/系统接口、全成本NDU与代表工作负载 |

本轮新文档路径仍核在实际源码资格闭包之外，文档不产生产品通过结果；源码与控制器保持审阅分支，未合并main或激活生产。

[本轮原发布与排队观察](evidence/v19-publication-and-observation.json)。

本节前25路径投影的五项精度修正见[独立审查](evidence/v19-independent-precision-review.json)；随后新Host原FAIL由Root另行读取并补入，首因仍待原summary。[v8投影的精确源码分析](evidence/module-successors/v8-leaf-projection-primary-analysis.json)不构成已运行证明。

## 19. 原配对通过、v8证明修复与Typed安装路径实作

本节冻结于2026-12-13T04:17:06Z。各已发布产品、未验收作者稿、原运行与取回方法均保留独立身份，文档提交不产生产品资格。

### 19.1 Runtime23aa原audited取得实际结果

原run49050340733/job150877657574于03:44:21 UTC完成SUCCESS。完整145,154字节日志、原API、语义索引及小索引均全文回读；Root把148条保留原始行逐条对应，零差异。实际检出Runtime23aa91f83e29c2da9f7cf70516b797fdf91fac92与Hepta04874475c36ef4548f99bbb9c6948d3bc3e7c0a5，不能移作新Typed安装产品的资格。[原索引](evidence/runtime-successors/fixture-flush-audited-index.json)、[完整日志](evidence/runtime-successors/fixture-flush-audited-original.log)、[原API](evidence/runtime-successors/fixture-flush-audited-original-apis.json)、[语义核对](evidence/runtime-successors/fixture-flush-audited-semantic.json)。

原日志报告Source90/1.249秒、cold11/11、language1242/1242及10项本次调用断言；原八个集成flag覆盖已有stdio MCP、SSH worker和native consumer生命周期。报告104个具名Boolean检查为真，104不是unittest或独立solver查询数。93,050,678字节artifact只核身份、未下载，不能声称已读其嵌套cold/原worker/query。ARM对象生成仍不等于ARM设备执行。

同一23aa的原push、PR exact-head已分别通过两feature模式和release，此次新增的是独立audited。PR merge以自己的原job终态为准；旧b5af push的fixture失败继续保留。REA仍229 OPEN/0 qualified/NOT_REVERIFIED，配对门通过不等于整套Runtime迁移。

### 19.2 v8公开leaf独立证明入口拒绝未绑定native准入

Root发现原稿存在身份缺口：verify_program可选择native Core/instruction/shape/JSON/hash组件，新回执却仅记录Python实现。v2采用窄拒绝：任何HEPTA_HIA_*_MANIFEST键包括空值、任何helper scope包括空worker、构造标记或占用锁都会unknown。纯查询只观察原锁和七标记，不调用owner.check、不读组件文件、不映射或进入native。移除唯一新增query后原helper整文件逐字一致；旧checker和proof contract均不改。[完整七作者文件](evidence/module-successors/v8-leaf-v2-authoring.json)、[Root审查](evidence/module-successors/v8-leaf-v2-root-review.json)、[独立增量审查](evidence/module-successors/v8-leaf-v2-independent.json)。

新入口先完整重验两份原始primitive-v8，再选择公开单block标量leaf；拒绝call、资源、return_loans或超出trap的效果。完整函数字段复制为独立v7投影，重新准入后调用旧checker。原raw、完整canonical、选中函数、投影与嵌套旧回执分别绑定；SAT必须回放两份原v8，使用回执时重算。旧v1–v7白名单未扩大，真实f96的read/write和f98的call仍unknown。

各阶段及最终接受前检查选择状态不等于持有原子锁；同进程任意并发篡改、已加载代码和solver完整性仍是可信假设。本片不证明目标字节、跨模块ABI或完整实现。Root严格重建实际9e6到七文件七hunks及v1→v2四文件17hunks。20 Source/7 SMT仅为定义，尚未AST、正式生成或实际求解。两个官方派生文件会重新生成；重新发布的路径数与实际差异路径数须分别记录，不能强造差异。

### 19.3 Typed安装入口、producer及worker已实作

已确认普通安装的两处缺口：旧源码树builder依赖未装入wheel的tools.current_sources，ELF linker HIA源也未进入Agent显式资源。新稿保留原源码树完整守卫，另设安装入口，绑定实际worker/catalog/backend及graph/object/linker三组件；不接收调用者的Selection、身份快照或callback，也不在源码树失败后切换安装模式。[固定接口](evidence/module-successors/typed-installed-interface.json)、[共享管线v2](evidence/module-successors/typed-installed-shared-v2-authoring.json)、[独立审查](evidence/module-successors/typed-installed-shared-v2-independent.json)。

准入实际调用graph并完整验证Core；构建再次调用graph，在object/linker前逐字比较canonical Core和保留候选。既有有限类型、packet、对象和ELF算法保留，保存原workspace、Core、graph回执、各模块汇编/packet/object、未执行ELF和build.json。每个native byte entry前重核完整安装身份，写完build.json后再核一次。独立installed_binding不能冒充完整source_manifest或cold。

固定producer用七个管理员字段选择同compiler的三组件，保留进程/线程scope和原文件custody；tool caller不能指定镜像路径。worker新增七固定argv，全有或全无且与旧ARM/selfhost/helper互斥；installation_manifest绑定实际Typed backend，并补入ELF linker资源。helper15与发现v2的真实before组合逐字核对，未覆盖其新清单。pure-query组合加入两个Typed标记。[producer稿](evidence/module-successors/typed-installed-producer-v1-authoring.json)、[scope组合](evidence/module-successors/typed-native-scope-query-combination.json)、[worker/contract稿](evidence/module-successors/typed-worker-contract-authoring.json)、[Root审查](evidence/module-successors/typed-installed-root-review.json)、[producer/query独审](evidence/module-successors/typed-installed-producer-independent.json)。

worker/contract原patch及manifest实际为两文件六hunks（四加二）；只有交付消息曾误写七，旧blob和源码不变。所有新代码仍未验收。service候选/context/verify/emit、compile-only workload与executable schema、Rust管理员路由及目录继续实施。十一tool名保留，但新功能需要明确schema变体；第一片只产出未执行ELF并拒绝evaluate/adopt/rollback/slot。未来parent/generated tree/worker/backend/catalog/Runtime pair保持空值，直到真实生成与安装。

后续必须在无源码tools目录的安装wheel中、实际三组件和真实Rust stdio/SSH配对上验收。共享管线仍依赖冻结frontend稿，并须重基真实helper产品。Python仍拥有Core准入、graph物化、接口抽取、封装和发布；两模块及一条安装路径不能代表125函数compiler的一般CFG/资源/内存闭环。

### 19.4 原Host失败待summary；排队仍是排队

Host647fb原失败保留：prepare实际exit1、producer未运行；continue-on-error造成的API success不改变失败。只读carrier4474b51bd41e07cd4cdb791be18128a9b1a8e761/tree0aac4181ddbf53e78c97730d6ac378b1c735e884已发布，唯一父647fb；run49062862494只取固定artifact16652994319/303,063字节/SHA f7077c851d055d99601a45f5c50f9815ae7ce8024f951fd28b59cda8d0b2725f。[激活审查](evidence/048744-six-owner/hosted-producer-v3-zip-root-activation.json)、[取回方法](evidence/048744-six-owner/hosted-producer-v3-zip-method-review.json)。

读件工具仅新增固定policy，保留原FAIL、128成员、32 MiB总raw与16 MiB单件界限。JavaScript V8工具运行时的21项framing、59项ZIP/DEFLATE方法控制通过；这不是HIA v8证明或原ZIP取回。原8,073字节preparation summary仍未读，首因UNKNOWN，不以consumer的stat推断另一个Host，也不复跑原资格。

Typed专项49056849391与consumer7dd修复49060029352于04:05:04 UTC仍queued/runner0/steps0。普通Typed及helper元数据各有原run，未执行的门不补造结果。顺序为原结果/原产物→实际派生树和源码发布→严格Source/SMT/cold/Native→安装及同源Runtime→22个新对象和设备执行。完整跨平台系统接口、原生作者工具、一般CFG/资源/内存、独立实现精化、全成本NDU及代表工作负载继续开放。[完整原观察](evidence/v20-original-observation.json)。

本节文档与证据保持review分支；未合并main、激活生产或宣称全目标闭合。

本节补充原观察：04:08:27 UTC，Typed原Core push49055448535实际运行，native150894266156完成13/82 workflow步骤、source150894266471完成22/25，均未终态、未抓log。分母是workflow步骤而非测试数；另四run/五job仍queued。[十份完整原API与摘要](evidence/module-successors/typed-original-ci-observation-0408.json)经Root逐项核对。

## 20. 原始修复验收、设备消费产品与 Typed MCP 源码（2026-12-13T05:07:56Z）

本节是2026-12-13T05:07:56Z的历史快照；第1–19节也保留各自原始源码、观察时间和失败记录。当前状态见第22节。本次闭合了几个明确的实现或验收阻塞，整套HIA后端/Core/Runtime自举、全部设备支持、完整证明和真实agent优化收益仍未闭合。

### 20.1 Runtime23aa四条原始验证链通过

23aa的原push、PR exact、PR prospective merge和Runtime23aa/Hepta048配对audited均有各自原始成功结果。最后merge job150877658348在04:36:12 UTC完成；实际checkout19cf4c0经原Git API确认树fcbbc9与23aa一致。Root读取完整1,315,852字节日志及API，核对两模式全部2,794/2,749条有序且唯一的PASS记录和243条保留证据行。两模式分别跳过46/34项、失败0；每种模式包含95项HIA和12项trust，原取消fixture均通过。Release取消、同owner恢复和诊断背压通过，二进制SHA256仍为c1f3a237…1d40d92。[Merge索引](evidence/runtime-successors/fixture-flush-pr-merge-index.json) · [语义及原始行](evidence/runtime-successors/fixture-flush-pr-merge-semantic.json) · [完整日志](evidence/runtime-successors/fixture-flush-pr-merge-original.log) · [原API](evidence/runtime-successors/fixture-flush-pr-merge-original-apis.json)。

修复是在另一个文件描述符读取fixture前显式执行Tokio flush，没有减弱owner检查，也不等于断电持久性。旧b5af原push失败保留。超出JavaScript安全整数范围的纳秒JSON仍为原始字符串。Artifact ZIP未下载；这四条成功链不验证新Typed路由或全Runtime重写，真实库替代仍为229 OPEN、0 qualified、NOT_REVERIFIED、exit3。[原parity结果](evidence/runtime-successors/real-parity-cli-original.json)。

### 20.2 Typed原Core失败定位，最小修复进入官方生成

9e6原Core push49055448535已失败。Source150894266471在614项中失败1项，Native150894266156的应用测试组在292项中失败1项。二者均为未改动的test_sdist_manifest_explicitly_preserves_every_agent_resource：MANIFEST.in列入Typed指南，但DISCOVERY_FILES遗漏。后续Typed Native6尚未执行。这是实际产品注册错误。[失败索引及原API](evidence/module-successors/typed-original-core-two-failures.json) · [Source日志](evidence/module-successors/typed-original-core-source-failure.log) · [Native日志](evidence/module-successors/typed-original-core-native-failure.log)。

6855仅在hepta/hia_agent_contract.py加入一行38字节注册，不改原测试、MANIFEST、setup、service或guide。静态集合由17→18个指南、160→161项资源，加2个sdist支持成员后匹配163项manifest。安装身份会变，旧worker/backend散列不能继承。[完整作者](evidence/module-successors/typed-resource-registration-authoring.json) · [独立资源审查](evidence/module-successors/typed-resource-registration-independent.json)。

首版禁用controller8c7另有静态错误：writer排序三个“不变生成文件”，collector却与未排序literal直接比较。它没有执行，不能称为已观察运行失败。76ac只让canonical report比较使用sorted，并更新方法散列；原config顺序校验不变。Root与独立审查严格重放6路径40hunks及v1→v2的2路径2hunks，其他4文件和payload原字节不变。隔离controller d0c4f8ec/tree0da443/parent9e6已发布；原run49068986078/job150937888976在记录时queued。[原问题稿](evidence/module-successors/typed-resource-metadata-v1-blocked.json) · [修订稿](evidence/module-successors/typed-resource-metadata-v2-controller.json) · [独立审查](evidence/module-successors/typed-resource-metadata-v2-independent.json) · [Root激活](evidence/module-successors/typed-resource-metadata-root-activation.json) · [实际发布](evidence/module-successors/typed-resource-metadata-publication.json)。

流程要求官方两轮生成及幂等，5个publication成员仅2处差异；catalog/schema/language coverage必须重生为父版本原字节。原180+3、单生成30、Git15、prepare/collector60秒及32 MiB/512文件/3072字节chunk界限不变。3237文件/1040闭包是待验预期；5个Source方法只是loader盘点，完整Core Source仍为独立原CI。04:59:19观察到原Core PR与Formal PR/push正在执行、结论null；helper和独立Source32→fresh cold→Native6保持各自未完成状态。[原CI观察](evidence/module-successors/typed-original-ci-observation-0459.json)。

### 20.3 ARM64保留对象消费代码已发布为PR1298

7dd的原run49060029352/job150909175570成功。Root读取完整2,678,838字节原日志，严格恢复26个inline文件、1,886,847原字节、627个chunk；offset、canonical base64、UTF-8、SHA256、Git blob及BEGIN/END索引均吻合。两轮官方support生成加原check共3命令全部返回0，生成约0.988秒，保持90/30/3原界限。该owner收据记录进程组和leader回收，没有ECHILD观察。Preparation记录21命令全0，但42条独立stream和Python前后原始二进制没有分别读回。[成功原材料](evidence/048744-six-owner/consumer-output-key-original-success.json) · [完整日志](evidence/048744-six-owner/consumer-output-key-original-success.log)。

Root重放实际7文件32hunks，重算3231文件/84,782,279字节的最终tree d72f4d2并核对远端全树。Support除source_identity外的语义不变，新增authority恰为保留对象工具与测试。e857745以bd2为唯一父提交发布到[PR1298](https://github.com/TrillionniumFoundation/Hepta/pull/1298)。普通Source8、Native、Formal、NDU均未获得原始终态。Root另核对prospective commit df68eded的tree与产品相同、parents为bd2/e857，但实际job checkout仍未观察。[Root验收](evidence/048744-six-owner/consumer-retained-product-root-acceptance.json) · [独立验收](evidence/048744-six-owner/consumer-retained-product-independent.json) · [实际发布](evidence/048744-six-owner/consumer-retained-product-publication.json)。

Host048生产器是另一身份链：647fb原prepare失败、生产未开始，8073字节summary未读取，第一原因仍UNKNOWN。4474b51 carrier只恢复原303063字节ZIP，在记录时queued。不能用consumer chmod/stat推断Host失败，新的22个对象和Mac/Android执行均未验收。[当前平台原观察](evidence/048744-six-owner/consumer-and-host-original-observation-0455.json)。

### 20.4 v8 leaf进入metadata，Source/SMT尚未执行

七文件有限leaf作者进入controller15414b6/tree5db49/parent9e6；原run49066860970/job150931132847在记录时queued。Source20、SMT7仍是定义，官方生成预期9个publication成员/8处实际变化，coverage须原字节不变。旧v1–v7白名单不变，未把Python准入假设转移给native owner。Native manifest空值及空worker scope也拒绝；边界观察不是原子selection锁，f96读写effects和f98调用仍不在首个leaf切片内。[完整控制器](evidence/module-successors/v8-leaf-metadata-controller.json) · [独立审查](evidence/module-successors/v8-leaf-metadata-independent.json) · [Root激活](evidence/module-successors/v8-leaf-metadata-root-activation.json) · [实际发布](evidence/module-successors/v8-leaf-metadata-publication.json)。

### 20.5 Typed MCP服务与schema已写出，完整组合与Runtime资格待闭合

51b6含真实helper/service/contract/generator/guide/MANIFEST六路径、42hunks，Root已完整静态阅读关键新代码并严格重放。原e457证据误带旧048控制器缓存结果；51b6保留并标记INVALID_UNRELATED_CACHED_RESULT，仅纠正证据说明，六个作者文件与补丁字节全部未变。旧缓存没有用作当前patch或资格结果。[纠正后源码](evidence/module-successors/typed-mcp-service-schema-authoring.json) · [Root审查](evidence/module-successors/typed-mcp-service-schema-root-review.json)。

默认关闭的compile-only profile仍使用原11工具/权限，7个管理员字段全有或全无。Workload只有schema/entry，不虚构baseline/cases，目标仅artifact_bytes/core_admission。服务分别保留raw workspace和canonical Core，绑定上下文、candidate、entry、graph及当前安装身份，再进入实际graph/object/linker。Build保留3N+4文件，上限64模块/196文件/64 MiB，包含未执行ELF与原build.json。Completed emit重放核对原字节/当前身份而不重入图/对象/链接；verify重放需要fresh graph准入。该profile拒绝evaluate/adopt/rollback/slot与旧producer fallback。现有store仍是信任边界，不宣称防御特权数据库任意篡改。

0ff定义2个Source、3个Native方法，installed child覆盖4个子情形，实际流程为sdist→wheel→pip并在源码/tools之外用隔离进程加载。它比较原workspace/Core、2组source/packet/object及ELF。两模块fixture的admission加build应观察graph2/object2/linker1；build.native_entries.graph=1仅代表build内部，不能说整次MCP只有一次图准入。这些控制尚未执行。[安装控制](evidence/module-successors/typed-installed-controls-authoring.json) · [独立审查](evidence/module-successors/typed-installed-controls-independent.json)。

b0cc显式拆出pure state与底层graph image，避免新custody经旧producer或高层graph拉入禁止的Core依赖。原producer共享同一ContextVar对象，名称/defaultNone/get/set/reset不变；public graph与selector共享同一类，原类体、协议常量和容量上限原样。Root及两份独立审查未确认9路径15hunks中有新的静态阻断。Backend从真实9e6与显式overlay独立词法遍历，重现旧34、新38依赖及原6排除边界；Root核对46个输入身份和集合。它不等于AST测试已通过；3个新Source方法及完整组合inventory/selector验收仍待完成。[完整作者](evidence/module-successors/typed-scope-dependency-authoring.json) · [Root](evidence/module-successors/typed-scope-dependency-root-review.json) · [Backend摘要](evidence/module-successors/typed-scope-dependency-backend-independent.json) · [完整词法图](evidence/module-successors/typed-scope-dependency-full-graph.json) · [Verifier窄审](evidence/module-successors/typed-scope-dependency-verifier-independent.json)。

Rust路由、官方catalog/schema重生、真实组合父提交、安装worker/backend/catalog身份和匹配Runtime pair未闭合；helper-v2原metadata仍queued，不能凭草稿指定已生成产品。后续以实际验收源码组合补丁，保留各层inventory变化，运行原AST、Source、native、installed与MCP门禁。任何旧来源的PASS都不转移到新组合。


收到的新登记片f7cc为安装控制和scope控制补充SOURCE_FILES/workflow接线，本快照尚未完成Root对此附加接线的审查，真实父提交、生成、loader和资格仍为空。[登记源码](evidence/module-successors/typed-installed-pipeline-registration-authoring.json)。

### 20.6 原目标与下一步

全Core/后端闭环需要继续消除hosted所有权，并验证真实产品调用方；跨平台需要各目标ABI、系统接口和设备执行，不只生成对象。证明需要明确规格、可信基和实现精化，性能需要代表性负载、编译预算和agent完整搜索成本。本次未建立绝对安全或普遍快于Rust/C++的结论，没有合并main或启用生产默认值。[当前原观察](evidence/v21-original-observation.json)。

## 21. 四十文件源码发布、原 CI 验收与实际修复（2026-12-13T07:14:28Z）

本节及 JSON 的 latest_followup_v22 是 V22 冻结状态。早期各节保留原观察。**有限独立语言、直接机器码和有限编译器自举成立；整套后端/Core/Runtime 自闭环与全部设备资格仍未完成。** 文档与静态审查不会给产品增加资格。

### 21.1 实际发布与仍待执行的边界

| 工作 | 实际提交 / tree | 已完成 | 尚未完成 |
| --- | --- | --- | --- |
| 组合作者源码 | [9f76ded](https://github.com/TrillionniumFoundation/Hepta/commit/9f76ded83401d8cb798e38eab6f9e466b3ed4882) / ee2ef16 | 40 路径、22 新路径；完整 3259 文件实际 tree 独立核对 | 六份官方生成物及 Source/Formal/cold/installed/native/MCP |
| 统一官方元数据 | [de04918](https://github.com/TrillionniumFoundation/Hepta/commit/de04918319eafe4edc1a1b2c50ccc4ad922e42d8) / 7e3403d | Root、独立审查及六文件 metadata-only 控制器发布 | run49079230701/job150970210538 原观察 queued，输出仍为空 |
| Host048 路径修复 | [843b8de](https://github.com/TrillionniumFoundation/Hepta/commit/843b8de4a1e8fae444071c4c9ec0d71b11256021) / 73d56d7 | 完整原 ZIP 确认失败原因，两份静态审查及发布 | run49079560780 queued；新能力、对象和设备执行未知 |
| 旧失败原件读取 | [fa5a2a6](https://github.com/TrillionniumFoundation/Hepta/commit/fa5a2a672ad0bd199362d7374e02b0f48e9b5a9e) / 7e1d2be | 固定两案例只读控制器发布；Root 独立执行 115 个合成控制通过 | run49074664990 首 job150955783855 queued；第二 job 尚未出现 |
| Runtime Typed 路由 | 六份完整作者源码和 Root 审查已封存 | 新路由、schema、接线的源码核对；旧 catalog 阻断已确认 | 尚无新 Runtime 产品提交或新 CI，需真实新目录 |

9f76 与 de049 的唯一父提交都是产品 9e6，但前者是完整作者源码预览，后者是独立控制器。843 的父提交是失败控制器 647fb，真正产品 checkout 仍为 048。不能互换产品、控制器、预览和文档身份。[实际 ref/commit/API](evidence/v22/publication-and-original-observations.json)。

### 21.2 本批源码改动与统一生成

40 份作者字节合计 984448 B，生成前完整 tree 为 85417921 B；Root 从真实 9e6 的 3237 文件 map 重放来源并核对完整实际 tree。改动包括 Typed 工作区服务/worker、原生 helper 前端、共享构建管线、安装包路径、受限 V8 leaf 等价检查，以及两个共享 ContextVar 和低层 graph bridge 的依赖拆分。原状态对象、生命周期与六项依赖边界排除保持，实际相对导入闭包的静态预测从 34 扩为 38。**这批文件包含 Python 作者工具和适配层，不能称作 40 个文件全部改写成 HIA。** [作者源码审查](evidence/v22/source-authoring-root-review.json)。

新服务/worker 控制有三项 Source、三项 Native 定义。作者代码包含真实 sdist→wheel→源码目录外 installed 路径、禁止借用 tools/tests 作者模块及实际子进程原流保留。两模块一次完整 emit 预期 graph2/object2/linker1；builder 子集 graph1 与完整请求 graph2 是两个计数域；完整会话预期 graph5/object2/linker1。以上均为待执行期望，尚无六项测试、实际安装或目标 ELF 执行通过。[接线 Root 审查](evidence/v22/service-worker-controls-root-review.json)。

统一输入固定为 e599 原字节，以真实 9e6/aecd 为来源。五条官方命令各运行两轮，只允许六份派生文件：catalog、schema-check、helper HIA、agent journal HIA、coverage 和 support。journal 中的四个 catalog digest u64 字属于一个文件。此任务没有重新运行其他全部组件生成器；完整 Source 工作流的生成循环和 full Core gate 保持为独立待执行项。

预计生成后 3260 文件；SOURCE_FILES 为 847 字面条目、836 唯一条目，预计 authority1062、含 support 自身的 cold closure1063；预计 loader 发现 17 选择器、95 个具体 ID。**这些都是预执行守卫；loader 发现不执行测试，不能称 95 项通过。** 原 owner180+3 秒、collector60 秒保持；为实际 1112703 B 固定输入，HTTP envelope 从 1 MiB 改成 2 MiB，因此不能说所有字节上限都未改。[Root 审查及精确激活差异](evidence/v22/unified-metadata-root-review.json)。

首读按完整 UTF-8、base64 和 framing 计入 448 KiB 上限；受控制的方法日志预算512 KiB，GitHub 平台额外日志大小另行观察。单份 inline 原件上限128 KiB，必须整份返回或显式列为待补取；mandatory 原件也可能因总预算省略。产品发布前须取得六份实际生成字节、完整新 map 与实际 tree，重新接合40作者及9e6全量map；未读 round map/patch/index/stream 不用摘要冒充。补取只按实际返回的大小和摘要决定。[最小 readback 计划](evidence/v22/unified-metadata-readback-plan.json)。

### 21.3 Runtime 的确定性前置阻断

旧 Runtime23aa 四条原验证链和048配对成功继续有效，但不能转给17d新路由。当前嵌入的 catalog edae36、SHA1487a2ca985e5b99951cc1e2b4bd900c4ff3a4d8de04e64777d564762472f91a，只允许旧输入/emit/backend和闭合结果 schema。实际 contract 在 worker 之前验证输入，之后验证结果，因此新正控与旧目录静态矛盾。**这是源码/schema 确认的阻断，不是假造的一次 Cargo 失败。** 不能跳过正控、手改官方目录或借用旧配对 PASS。[阻断审查](evidence/v22/runtime-typed-catalog-dependency-review.json) · [路由审查](evidence/v22/runtime-typed-routing-root-review.json) · [完整作者稿](evidence/v22/runtime-typed-routing-authoring.json)。

必须复制真实新 Hepta 官方目录的相同完整字节，再运行原 family/REA、完整 source projection、Rust 和真实安装配对。已封存官方生成子步骤与禁用计划，但完整 hosted 控制器尚未完成。预计产品11路径，未来 Hepta commit/catalog/backend/worker、Runtime commit 与 pair 均为空。REA仍229 OPEN、0qualified、NOT_REVERIFIED；旧八标志回归不是新 Typed MCP 场景。[接续子步骤及明确缺口](evidence/v22/runtime-continuation-disabled.json)。

### 21.4 consumer 的原 Source、Formal、NDU 已实际通过

| 原任务 | 实际 checkout | 原结果 |
| --- | --- | --- |
| push Source150933796268 | exact e857 | 八个不同 ID 与定义逐项相同；8 tests /11.476s/OK；broad607/635.858s/OK |
| PR Source150934090564 | df68ededed12d14eb1b1543f399d916bfd811211 | 八个同 ID；8 tests/11.328s/OK；完整原 Source 成功 |
| push Formal150933795974 | exact e857 | 112+20+12，共144 verbose OK；114 abstract Lean theorem |
| PR Formal150934090179 | exact e857 | 同三组144 verbose OK；114 abstract Lean theorem |
| PR NDU150934090402 | exact e857 | 原 job/steps成功；日志未输出子报告分母，不编造 |

Root 独立 GET 了 PR 实际 merge commit，tree=d72f4d2316694fc432504bcf12b9d9d1e3bed6ee，与 e857 tree 相同；没有把 PR checkout 写成 e857。两条 Source 的原 API 都含27条记录（含 Complete job）；排除该末项才是26。旧回执未限定“26”的文字另有勘误，原日志与API未改。Root核对原字节摘要、八个ID、实际源码/工作流/gate及终态API。[push Source 原件](evidence/v22/consumer-source8-original.json) · [PR Source 原件](evidence/v22/consumer-pr-source8-original.json) · [计数勘误](evidence/v22/consumer-source8-step-count-correction.json) · [Formal/NDU 原件](evidence/v22/consumer-initial-formal-ndu-originals.json)。

这没有执行新 V8 Source20/SMT7，也没有证明全实现 refinement。Source8 的合成22对象 fixture 不等于新真实22对象或目标设备执行。两条原 Native 在最近所属观察中尚未终态，新 Mac/Android 执行仍为零。

### 21.5 原 Host 失败已读全，修复保持原守卫

原 artifact16652994319 完整 ZIP 为303063 B、SHA f7077c851d055d99601a45f5c50f9815ae7ce8024f951fd28b59cda8d0b2725f。通过原carrier4474取得后，Root独立核对七份API和冻结framing/ZIP解码，验证26成员/894099原字节。原摘要的大整数纳秒保留原文并无损解析。[完整原件](evidence/v22/host048-original-artifact-and-first-failure.json)。

失败点是原prepare第237行把/usr/bin/sudo直接传入trusted read_file；实际lstat是UID0/GID0符号链接、mode41471、nlink1、size22，触发 requested!=strict canonical 的守卫。原件没有保存readlink/目标，不从22字节猜测；privileged_operation_requested=false，实际sudo能力未知，producer跳过。这不能追溯解释更早未记录stat的复合失败。

843只在准备边界观察固定requested与实际canonical，核对root/non022父目录，再用原trusted守卫读取canonical可执行文件；root子进程独立复查绑定。六正式方法及共八个文件逐字不变，原固定Python的同FD UID/写位收紧、before/after字节、finally与期限保留。仍依赖可信runner/root namespace，不声称原子抵御任意并发特权mount替换；新能力/对象结果须实测。[Root审查](evidence/v22/host048-sudo-canonical-root-review.json) · [独立审查](evidence/v22/host048-sudo-canonical-peer-review.json)。

### 21.6 两个新终态与归因纠正

旧V8 metadata49066860970/job150931132847原API成功，但唯一原日志请求Transport closed、零日志字节，未重试。artifact16660472855实际存在（4198262 B），完整生成原件未读，不据此接受生成物或Source20/SMT7。

资源metadata49068986078/job150937888976完整34008 B原日志确认：第一次固定Git blob GET遭HTTP403 rate limit exceeded，commands=[]，没有运行生成器或资格。原失败保留。禁用备用稿正在把已合法取得的固定输入/map随controller checkout封存，减少网络依赖，不换端点、加凭据或加权限绕限流。[原错误日志](evidence/v22/resource-metadata-original-failure.log)。

对V21把旧Source/Native合并归因资源遗漏的表述，**这里明确更正：资源登记解释已确认的Source失败；旧PR Native在keyword matrix失败，具体原因须由自己的原件确认。** 独立Native6原失败同样不据步骤状态推断超时。

固定两案例V8读取器的完整源码与控制已审；Root独立执行115个合成控制，9限定接受、106拒绝，与作者结果一致。它验证原任务/源身份、原失败保留、连续frames、SHA/Git/CRC、大整数/空/不完整原流及最终期限。全ZIP、全central与keyword hash-only nested仍未由该读取器取得，输出保留限制。实际carrier仍queued，不用合成结果升级产品。[Root复核](evidence/v22/failed-original-reader-root-review.json) · [读取器](evidence/v22/failed-original-reader.js) · [控制](evidence/v22/failed-original-reader-controls.js) · [固定依赖](evidence/v22/failed-original-reader-dependencies.json)。

### 21.7 下一段工作的依赖顺序

先接合统一生成的实际原字节和必要固定输入修复，再发布生成后产品并完成原Source/Formal/cold/installed/native/MCP；Runtime真实目录/family/REA与新Rust/配对随后接上。Host原环境修复和实际对象、同源Mac/Android设备验证继续并行；原失败取证与剩余HIA所有权迁移也继续。

一般内存/资源/CFG模块、canonical作者工具、其余hosted owners和持久服务尚未完全迁移。跨平台仍须分语言语义、ISA、ABI/对象格式、OS接口和设备驱动；FP/SIMD、JNI/Bionic应用、GPU/NPU、Windows PE、手机本机编译未建立完整资格。

“无假设绝对安全”和“所有程序普遍超过Rust/C++”不能列为已经可勾选的工程成果。可验收目标是明确模型、语言子集、实现与目标上的证明和公平工作负载性能；agent/NDU应优化候选与宏观策略，确定性编码和验证仍必要。没有main合并、生产激活、全部blocker闭合或已连续运行40小时的宣称。

## 22. 九路径修复、原始终态及新源码接合（2026-12-13T08:54:05Z）

本节与 JSON latest_followup_v23 是当前投影。第1–21节保留相应源码、时间和当时观察；其中“最新”“当前”只在原快照内成立。完整九问结论和验收设计见[架构结论与下一阶段计划](HIA_ARCHITECTURE_DECISIONS_V23_ZH.md)。

### 22.1 已实际推送的源码

| 对象 | 实际提交与完整树 | 已完成 | 待完成 |
| --- | --- | --- | --- |
| Hepta 修复 | [c673187](https://github.com/TrillionniumFoundation/Hepta/commit/c6731872ef49825d557d4126a0d04dedd4c7613d)，tree 5b4e43752c5df3e0246125798b5bf85455c8dc5a | 相对9f76修改9文件；统一作者集合43，完整3259文件/85420654 B；实际commit/ref/fulltree逐项核对 | 新官方生成和所有产品资格 |
| Runtime Typed 路由 | [fbf1a55](https://github.com/TrillionniumFoundation/hepta-runtime/commit/fbf1a551202bdb0b3270f331b08ff9485e5a64db)，tree 88b61de3e8bb880c8411e80e75ecd1901e644b94 | 相对23aa写入5 Rust文件和1文档；5366文件/163787917 B；Root独立核对5951 tree entries | 新目录、派生文件、完整CI与真实安装配对 |
| 43作者生成控制器 | [ef60d2f](https://github.com/TrillionniumFoundation/Hepta/commit/ef60d2faf2d42a62cbfbba16d088b42dc81ec3c5)，tree 1f586a1fddc5d81afb6a7b8489bc76096c44ff61 | 独立8文件，soleparent9e6；43作者+6允许派生=49发布路径 | run49088766304/job151000256578原结果仍queued |

两个源码快照均使用[skip ci]，其用途是精确审阅；没有假装旧生成物已适配新源。生成控制器是另一棵只含方法与固定输入的树，生产源parent仍为9e6；该控制器提交不冒充产品提交。新packet v4草案也不在43作者输入中。

资源修复补齐两份指南的安装资源登记，并修正共用原生模块的多角色SOURCES映射。Path修复覆盖三组fixture与三个CLI：只将这些调用点已知的Path值显式变成绝对路径文本，生产接口仍拒绝非文本、控制字符、相对与父路径等非法输入。原测试方法库存完全保留；在一个原Source方法内新增3角色×8非法输入，共24子例，不把它们称作24个新测试方法。新源码没有借用旧PASS。[Hepta源码与Root复核](evidence/v23/hepta-nine-source-repairs-root-review.json)。

Runtime“九行计划payload”只有六行有实际作者字节。目录与两条联调工作流的三行after/content为null，不能算成另三份已完成源码；两个官方派生文件也保留原字节。Root已对实际全树逐行匹配已审map。完整禁用生成控制器已写成，但真实新Hepta/catalog/backend/worker/pair身份未齐；旧目录仍会在worker之前拒绝新输入、之后拒绝新结果。REA保留229 OPEN、0 qualified、NOT_REVERIFIED。[独立Root发布核对](evidence/v23/runtime-six-source-publication-root-review.json) · [完整发布回执](evidence/v23/runtime-six-source-publication.json)。

### 22.2 Native6 首因已由原件确认

原run49056849391/job150898896108为失败，实际0 tests、1 setUpClass ERROR，returncode1，未超时；原owner在180+3边界内完成清理并确认ECHILD。完整错误栈进入严格manifest路径检查。与对应caller源码接合后，直接原因是build返回Path，而调用点未转换就传入只接受显式文本的接口。这里依据原traceback及精确源码推导，未宣称在当时进程里额外观测了参数类型。

Root通过唯一原reader日志独立复核34份完整文件、172165原字节，与另一读取结果逐字一致。原两个选中但缺失文件、完整ZIP/central未取得的限制仍保留；没有用这些局部原件冒充整个失败归档。[原始读取与因果范围](evidence/v23/native6-original-root-review.json)。

为允许读取已成功的native6子作业，读取器仅允许同一carrier总run仍queued/null；该被选job、reader及upload仍须success。Root独立跑125个纯V8控制，原114个不变，一项旧queued拒绝被明确替换，另加10项。合成控制不是产品测试，也没有改写原API状态。旧keyword matrix失败仍等它自己的原件，不与此Path原因合并。

### 22.3 原40作者 metadata 已成功，新43作者尚待实测

de049原run49079230701/job150970210538于08:09:07Z成功。Root只取得一次完整原日志，解析88个完整inline记录/253212 B，核对原API、owner与生成结果：五条官方命令执行两轮且幂等；17选择器实际载入95定义ID；完整源报告3260文件/85775761 B，authority1062、加support自身的closure1063、Core38。

**loader发现95定义ID没有执行95个测试。** 原metadata不执行Source、Core完整门、cold、Native、SMT或Runtime联调。Core完整检查继续由原Source CI执行，当前为DEFERRED/PENDING。

六份实际派生身份已由原记录给出，共1406698 B；完整原字节尚未全部取回。Root用实际9e6 map、40份精确作者及六份实际派生身份独立重建map/tree，得到c7f251768e059d62b8bb0b0d5382e58935c6ff84；这是原candidate index tree，不是一个已经发布的产品commit。重建map也不冒充已取得原始full-map文件。[原88记录、API及重建范围](evidence/v23/unified40-original-metadata-records.json)。

新ef60固定输入62a1含43作者：旧41作者里37整行不变、4调用方替换，再加入2个原base已有路径。六个Path调用修复和三资源修复与c673树完全相同。全6路径30hunk重放、所有43行before/after、49个upload路径及完整8文件tree均独立核对。原时间/资源边界、95定义库存、38 Core、1062/1063保持；实际新派生tree/catalog/runtime pair均null。[新控制器Root审查](evidence/v23/unified43-controller-root-review.json)。

旧40作者的成功不能代替43作者的新结果。为补读旧de049原件，另发布[501eb5e](https://github.com/TrillionniumFoundation/Hepta/commit/501eb5e2804cb3466040fd2b0587b17ceae88fc8)：只读固定6114690 B、既定SHA的原ZIP，首probe打开0成员，观察目录和6个压缩range身份。每次方法60+3秒、首probe512 KiB、API聚合128 KiB、stdout1800 KiB；六个range SHA仍未知，未伪造。该reader的46个纯V8合成控制已由Root独立通过，但真实run49088940944/job151000798566仍queued，未读原日志。[激活审查](evidence/v23/de049-probe-root-review.json) · [读取器独立检查](evidence/v23/de049-frame-reader-root-review.json)。

### 22.4 Consumer 的七条已追踪原普通验证作业均通过

旧快照中尚在运行的两条Native现已成功；加上原push/PR Source、push/PR Formal及PR NDU，已追踪七条原普通作业均终态成功。

| Native原任务 | 实际checkout | Root独立完整原日志核对 |
| --- | --- | --- |
| PR run49067792183/job150934090232 | df68ededed12d14eb1b1543f399d916bfd811211 | 54组、1559条结果、1436个不同ID、3条跨行描述、82个成功API步骤 |
| push run49067694477/job150933796452 | e857745f58af1d253158047b5130b1995ccaef57 | 同上；所有ID与结果顺序和PR完全一致 |

PR实际merge checkout与push具有相同d72f4d2316694fc432504bcf12b9d9d1e3bed6ee树，没有将它写成e857 checkout。54组包含不同测试组的重复执行，因此1559不是1559个不同测试。Root重算原日志/原API哈希、独立解析各组计数/Ran/OK、逐个比较ID与结果；未重复原job日志请求。[Root核对](evidence/v23/consumer-native-originals-root-review.json) · [PR完整原件](evidence/v23/consumer-pr-native-original.json) · [push完整原件](evidence/v23/consumer-push-native-original.json)。

原stdout还记录cold11/11和keyword外层五项为true、nested_checks5163；这里只接受原stdout观察，不声称已经全读其大型嵌套owner归档。合成22对象fixture、普通native编译或CI成功均不等于新Host产生22个真实目标对象，也不等于手机运行。

### 22.5 Host843失败，取回独立原件后再修

新Host843原run49079560780/job150971254805于08:09:41Z失败。prepare真实returncode1，producer被跳过，新22对象为0。某prepare API step为success是continue-on-error包装，最终失败结果没有被覆盖。

完整原日志和API已读，实际13277 B summary尚未取得，故本轮首因保持未知；不能套用旧647fb已确认的sudo符号链接原因。原artifact16663829181为321093 B，已有精确SHA，完整ZIP未返回。只读补取controller[9ff538c](https://github.com/TrillionniumFoundation/Hepta/commit/9ff538ce91308e305d7c1342aaf2730e23ef72e6)的run49086975216/job150994590486仍queued。Root审了固定读取方法和只增加该artifact的两源3hunk解析policy，三个新增V8负例按预期拒绝，旧预算/算法/policy保留。[原Host失败](evidence/v23/host048-original843-failure.json) · [carrier审查](evidence/v23/host9ff-carrier-root-review.json) · [decoder增量审查](evidence/v23/host9ff-reader-root-review.json)。

新Mac/Android设备资格仍为0。历史同源执行与本轮consumer通过保留各自身份，不能用于替代新源的对象、ABI、最终加载字节及实际设备输入输出。

### 22.6 剩余工作与不可越过的结论

先接合43作者的原生成物和完整源码身份，执行原Source/Core/Formal/cold/installed/native/MCP；Runtime再接真实官方目录、family/REA派生、完整Rust CI与实际安装配对。Host首因读取/修复、同源对象和设备验证继续独立推进。

一般CFG、内存、资源、效果、规范性作者工具以及剩余服务所有权仍要逐片迁移。新的packet v4源码草案属于独立下一片，尚未生成或验收，也没有悄悄进入正在排队的43作者任务。

HIA已有独立语义与直接机器码能力；agent/NDU可以提出更好的算法与机器计划，但不能代替确定性编码、ABI和独立验证。明确模型下的内存/功能证明可以增强安全性，114项抽象Lean和有限SMT并未关闭实现、链接、OS与硬件可信基。“任意程序严格超越Rust/C++”与“无假设绝对安全”不能从这些结果推出。单一可移植源应分别生成各ISA/ABI/OS目标；JNI/Bionic、GPU/NPU、FP/SIMD、Windows PE及手机本机编译仍需独立资格。

审阅分支、原始失败、未知指标和未执行项均保留；尚未合main、激活生产或关闭全部原目标。[机器可读当前阻塞](HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.json)。


## 23. V24：模块包原生前端已发布，原失败证据已取回

状态冻结于 **2026-12-13T09:35:42Z**；第1–22节保留各自观察时间。本节与 JSON `latest_followup_v24` 共同描述当前状态。新增结果没有把旧资格转给新源码，也没有修改主干或生产默认选择。

### 23.1 已实际提交的源码

模块包 v4 的16个作者文件已提交为 [42342a1](https://github.com/TrillionniumFoundation/Hepta/commit/42342a19b03aa5d442a12023dd9697ab581f7e3e)，唯一父为c673；完整tree为 `e6a19053ba3c6d8140f3fb4e00e091389b6312e3`，3266个文件、85499536字节。Root逐项核对16个blob、完整tree、commit与分支。新显式profile将模块JSON解码、名称边界、类型码、effect掩码、记录长度、import/export和HIAMODC2包生成交给HIA；沿用原Core renderer、helper对象生成器和ELF链接器。整工作区准入、模块切分、原字段传输与文件保存仍由宿主处理。

独立复审确认并修正了唯一声明差异：原桥接器和新桥接器的JSON表示层一直是1048576节点、深度128；原稿把它误写为另一个Core入口的限制。只修正指南与组件声明，未改实现预算。完整源码没有运行生成、Source、cold或Native。两份HIA资源仍须由官方命令实际生成；已发布源码不是一个已验收产品。[Root审阅](evidence/v24/packet-v4-root-source-review.json) · [独立审阅](evidence/v24/packet-v4-peer-source-review.json) · [实际提交回执](evidence/v24/packet-v4-source-publication.json)。

后继统一输入预计为50个作者文件、7个允许派生文件、57个发布路径；完整loader预期为 **19 selectors／105 IDs**，不是先前不完整的18／101。原95项加5项Source、4项Native和1项既有workflow方法；新Native类也必须进入绑定。这只是源码定义及后继计划，实际加载和执行尚未发生。既有43作者ef60原任务仍排队，其输入未加入v4。

### 23.2 封存输入的原40作者 metadata

[e877原运行](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49082448277)／job150980295166已SUCCESS。Root唯一取得终态日志，用单FIXED头适配并独立复审的原字节读取器恢复86份完整原件、254161字节，14个必需小记录全部收到。实际记录为17.829127451秒、76个命令返回0、五条官方生成命令执行两轮且幂等；加载17个selector的95个定义，**测试执行数0、编译器执行数0**。

六份派生输出的身份行、46个发布路径及候选tree `c7f251768e059d62b8bb0b0d5382e58935c6ff84` 与原de049完全相同。现有重构source-manifest也匹配本次原摘要所声明的完整摘要值；这不能改写为独立读到了本次原完整manifest、六个派生正文或整个ZIP。下载接口已返回该原ZIP的文件引用，但没有可用的工作区原字节；未独立散列或解压它。原40成功不会验收43或50作者。[完整选中原件](evidence/v24/e877-original-metadata.json) · [原始终态日志](evidence/v24/e877-original-terminal.log) · [读取器作者稿](evidence/v24/e877-inline-reader-authoring.json) · [独立审阅](evidence/v24/e877-inline-reader-peer-review.json)。

### 23.3 关键词资格的原180秒超时

原失败是run49055460721／job150894309120。取证载体job150981002112成功只表示取回原件。Root与独立审阅者分别用同一个已审读取器得到相同的14份原件／302803字节／102帧；原owner明确为 `QUALIFICATION_TIMEOUT`、`timed_out=true`、返回-9、原期限180秒，3秒清理限内完成并观察到ECHILD。总报告仍FAIL，nested报告摘要和测试计数为null；没有把source-match=false推断为源码漂移。[完整原件](evidence/v24/keyword-original-evidence.json) · [索引](evidence/v24/keyword-original-index.json) · [Root复核](evidence/v24/keyword-root-review.json) · [载体原日志](evidence/v24/keyword-original-terminal.log)。

原phase-index有32个completed/PASS标签、6个pending标签。数组按调度顺序排列，`effects/modified`只是completed项中的最大数组位置，时间上最后完成者和超时实际active项都未知。Root核对原四源码与资格manifest及六段原文：原生工作已结束但archive future未完成时，原实现仍保留pending；外层worker只在整体返回后打印。四条选中外层stdout/stderr的实际空内容不能证明所有嵌套阶段无输出，也不能证明哪个算法卡住。[原源码诊断](evidence/v24/keyword-original-source-diagnosis.json)。

诊断后继正在单独编写：记录每项调度、开始、原生结束、归档等待／开始／完成和单调时间。该后继不会改变原38项矩阵、PASS条件、180秒工作／3秒清理或任何原子阶段预算；此快照没有新诊断源码提交或新资格结果。

### 23.4 下一片真实资源调用

下一最小单块资源闭包为原 `f15 → f37`：2函数、2块、76操作、1次调用。**这些正文原本已经是HIA**；新工作是接入多模块原生对象／链接路径的资源ABI，不是重新把函数宣布为HIA迁移，也不是声称HIA语言整体不支持CFG。原mutbuf指针与长度占16字节，read/write/trap声明的mask14必须保留，即使这两个正文没有store。

需要新的显式profile、资源type7和符号域、来源一致的借用描述符、wrap cast、先检查索引再load、checked-shift语义，以及真实u64借用入口。旧标量observer不能冒充这个ABI；原direct borrowed wrapper只有u32返回和不同外部装载方式，不能直接复用。裸指针／长度的有效内存前提也必须明确，不能由描述符本身证明。

f47自身9块，完整闭包为14函数／55块／335操作，包含原允许的checked tail-self f45；它不是一般递归已支持的证据。f47自身块数最少，不代表其传递闭包在所有指标下最小；f121闭包10函数／47块更小。整个原编译器词法库存125函数／1470块／8136操作，接近128／1536／8192限制；单独helper-v2组件的原生成库存是71／858／4640，两者不能混称。下一片资源功能还没有实现验收。[资源推进表](evidence/v24/resource-module-frontier.md) · [原函数与ABI](evidence/v24/resource-module-frontier-source.json) · [独立审阅](evidence/v24/resource-module-frontier-peer-review.json)。

### 23.5 仍在等待和仍须验收

43作者ef60原run49088766304／job151000256578仍queued。Host9ff与de049的501eb原件读取任务在各自最近完整API观察中仍queued、0步骤、0终态日志请求；排队原因未知。[原始观察](evidence/v24/original-readers-queued.json)。Host843原prepare失败和0新对象不变；新设备运行0。Runtime六作者fbf1已发布，但官方新目录、完整派生、Rust CI和新的实际安装配对仍未接合。

已有旧consumer七条普通验证作业及旧Runtime23aa／Hepta048配对结果保留。全后端/Core／规范作者源迁移、一般跨平台系统接口、实现级证明、真实agent/NDU净收益仍开放；这些不能通过扩大预算、重写失败或把定义数改叫通过数来关闭。


## 24. V25：借用资源和当前主线 Runtime 已发布，新65源进入独立生成

快照：**2026-12-13T12:05:34Z**。第1–23节保持为各自历史观察；本节、[V25完整架构结论](HIA_ARCHITECTURE_DECISIONS_V25_ZH.md)与JSON `latest_followup_v25`描述当前状态。代码、生成、定义加载、测试执行和设备验收分别记账。

### 24.1 实际源码与根审

| 项目 | 实际身份 | 已有结果 | 仍须验收 |
| --- | --- | --- | --- |
| Hepta统一作者源 | 33bc191 / tree53b0c6b8 | 3279文件，85674995B；65作者路径 | 新65官方生成与同源资格 |
| 当前main基础Runtime | 666101e / sole parent13867 | 六路径；16原字段＋7Typed；13新增定义 | 实际新catalog、Rust CI、安装配对 |
| 借用资源模块 | fd3d7c0 | 20文件；保留f15→f37；2函数/2块/76操作 | 3个新资源HIA生成；Source/cold/Native |
| 官方工具说明 | aa089d4 | 两段说明；11工具schema与ARM资源保持 | 新官方目录完整JSON对齐 |
| 关键词诊断 | 585906d，已并入33bc | 两文件；原38项、180+3保持 | 实际阶段时间与具体超时首因 |

[实际提交和完整树](evidence/v25/source-runtime-publication.json) · [资源模块根审](evidence/v25/resource-module-root-review.json) · [Runtime main兼容性](evidence/v25/runtime-main-compatibility.json) · [六路径根审](evidence/v25/runtime-main-typed-root-review.json) · [官方说明独审](evidence/v25/generator-description-peer-review.json)。

新资源片保留mutbuf内部16字节slot和effect mask14，新增有限模块对象/链接路径和u64借用适配器。入口描述符及桥接核对对象、符号、签名/effect和镜像；完整工作区/Core/模块图由构建回执及adapter另核，不能据此证明外部指针有效。原测试qualification_seconds=2，清理和外层另有边界，没有独立native RAM限制。五个新增HIA资源（含v4的两个）仍须官方生成；全Core与规范作者源迁移未完成。

Runtime候选保留实际main的16字段及原类型，增加7项全有或全无、默认关闭的Typed配置；没有恢复旧分支额外15项ARM配置。三套原测试文件作为完整前缀保留，13新增定义尚未执行。Typed仅compile-only x64 ELF与Core admission，不启用evaluate/adopt/rollback，不继承旧机器证明。

### 24.2 原43和原50的真实读取范围

| 原运行 | 原件和实际观察 | 未读取或未执行 |
| --- | --- | --- |
| ef60 / run49088766304 / job151000256578 | 70原件，260139B，115chunks；原metadata23.857883606秒PASS；79命令记录rc0；17类95IDs；0测试 | 109条命令流正文、完整map、6派生正文、collector receipt、ZIP |
| cb1d / run49094766467 / job151019132953 | 197原件，160630B，138chunks；19JSON＋176命令流＋2外层流；19类105IDs；0测试；原owner/launcher PASS | 原summary145950B未inline；6条stdout缺失，故不能称91命令返回码全部独立核验；完整map、7派生正文、collector receipt、ZIP |

Root分别重新解码全部选中原字节。ef60的60+19读取器控制与661个引用核验是审计控制，不是产品测试。cb1d再次从原准备记录绑定真实task/input摘要，严格解析19JSON，保留未知历史；其投影tree7b0d11ac／3268文件／86057910B依报告hash重构，不能叫完整源接受。原43、原50成功均不资格化新65。

[原43根审](evidence/v25/ef60-root-original-review.json) · [原43正文](evidence/v25/ef60-originals.json) · [原50根审](evidence/v25/cb1d-root-original-review.json) · [原50正文](evidence/v25/cb1d-originals.json) · [原50索引](evidence/v25/cb1d-original-custody-index.json)。

### 24.3 新65控制器已实际启用

独立控制器 [ea293ee](https://github.com/TrillionniumFoundation/Hepta/commit/ea293ee06c0f2512c38243340f0f7f02c00a078c)，tree `84bf1e67967f152daeae6cdf599ead48c4f11a1c`，唯一父与产品checkout仍为9e6；33bc是被精确重构的作者并集来源。完整控制树8文件，Root全部GET并重算树，独立复审确认65作者＋10允许派生＝75路径、22 selectors／129 IDs、Core39、authority1086/self1087、9条官方生成命令各运行两轮。预期生成后3284文件不是实测。

针对原50 summary超128KiB，后继只改变新summary的JSON空白，保留全部字段/值、排序、Unicode、非有限数拒绝、UTF-8/LF及create-only写入。共享序列化和其他文件格式不变；实际新大小和是否可inline仍未知。Root另把collector旧“50作者＋7派生”错误提示修正为65＋10，实际检查原已正确。原180+3、child、collector和448KiB全帧边界保持。新run49106885661／job151057458823在12:03:20Z为queued、0steps、0原日志请求；这不代表生成或资格通过。[根审](evidence/v25/unified65-controller-root-review.json) · [独立复核](evidence/v25/unified65-controller-peer-review.json) · [实际发布](evidence/v25/unified65-controller-publication.json) · [原API](evidence/v25/unified65-initial-original-apis.json)。

### 24.4 原派生正文与Host首因

原probe501eb成功，Root重建实际3文件控制树、唯一父和6个完整frame，共121472B；central观察271成员、声明raw20857236B，尚未解压成员或独立重算全ZIP。已启用 [fea2d43](https://github.com/TrillionniumFoundation/Hepta/commit/fea2d43cbe26ec883e2dbf5a45b8bf6a6ec28c46) 固定15段只读任务，唯一父e669，原方法33020B逐字保持，max-parallel2、60+3、448KiB不变。Root72个纯V8控制通过（5接受片段、67拒绝），仍无实际六正文正例拼接。run49106276605原15jobs在最近快照均queued；只在整matrix成功及逐件CRC/SHA/Git/UTF8通过后接受六正文，不把片段成功改写为完整源或资格成功。[根审](evidence/v25/derived-slices-root-activation-review.json) · [实际发布](evidence/v25/derived-slices-activation-publication.json)。

Host843原小ZIP现由Root独立解码321093压缩字节、36成员、958995原字节；8条原准备命令及16流全部匹配。原prepare在2.302762635秒失败，已修正的解释器身份通过，后续依赖文件普通文件/UID/mode/link/size复合检查失败。原路径和具体子条件没有记录，不推测库名。新 [6427740](https://github.com/TrillionniumFoundation/Hepta/commit/6427740d7330c2857243411ef86f976e49cb6c5c)只增加当前位置、lstat和traceback诊断，保留正式方法与期限；run49102841802／job151044665676仍queued、0step。新22对象与新设备运行仍为0。[Host原件根审](evidence/v25/host048-original-root-review.json) · [完整原件](evidence/v25/host048-originals.json) · [新诊断](evidence/v25/host-dependency-diagnostic-root-review.json)。

### 24.5 完整目标和下一次接受条件

先取得新65实际官方源与完整map，再做同源Source/Formal/cold/安装/Native/MCP；把真实新catalog接到666101并完成Rust CI与安装配对；依据Host原诊断关闭首因、产出对象后再做Mac/Android ABI及实际字节/结果验收。资源片须先实际资格，再扩展CFG/store/join/分配/更一般模块和规范作者源。原关键词超时需要新阶段记录定位，不调整原38项或180+3。全实现证明、通用OS/ABI与手机GPU/NPU、真实模型NDU净收益和代表性性能仍开放。

独立文案复审纠正了“基于main”与“合入main”、入口描述符与完整图绑定、qualification两秒与总过程期限这三项范围。[精度复核](evidence/v25/architecture-precision-peer-review.json)。全目标未闭合，REA仍229 OPEN／0 qualified／NOT_REVERIFIED；没有凭代码提交、定义数、旧资格或作业排队勾选完成。[完整当前阻塞](HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.json) · [V25架构答复](HIA_ARCHITECTURE_DECISIONS_V25_ZH.md)。


## 25. 原新65实得结果、当前主线整合与实际早期资格（V26）

冻结快照：2026-12-13T14:29:35Z。[本版完整架构回答和计划](HIA_ARCHITECTURE_DECISIONS_V26_ZH.md)。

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



## 26. V27：主线整合、两项实际失败与已发布修复

状态快照：2026-12-13T16:17:29Z。本文较早章节属于各自历史状态；当前机器可读指针为 latest_followup_v27。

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
 

实际当前源码为 Hepta13ff/tree2efb（13派生输出待官方生成）与 Runtime347b/tree97201d（643c之上仅测试flags单hunk）；均未合main。完整架构判断、现有MachinePlan v1-v4、形式化与目标边界见[V27九项回答](HIA_ARCHITECTURE_DECISIONS_V27_ZH.md)。

Runtime Source55 原件已完整读取：49 ZIP成员、2957105字节，58实际case中57成功、1错误；3继承方法曾漏入expected55。后继Source58控制器已发布，暂无新运行结果。Rust原五项检查首项fmt失败，其余NOT_RUN。[Source55原件](evidence/v27/runtime-source55-original-failure.json) · [347b单hunk](evidence/v27/runtime-source58-product-publication.json) · [Source58控制器](evidence/v27/runtime-source58-controller-publication.json) · [Rust原失败](evidence/v27/runtime-compile-only-original-failure.json)

当前13ff的metadata控制器eb891已发布，预期27selectors/156definitions（99Source/50Native/7Formal）；该清单没有代替实际加载或资格。旧4ff0的VM诊断256a只处理原两个错误，最大3实例、各固定4m步、共同120+3；原2m失败保留。Hosta229仍失败，bbab仅取回原件。[metadata发布](evidence/v27/integrated13-metadata-publication.json) · [VM诊断发布](evidence/v27/reference-vm-diagnostic-publication.json) · [Host原结果](evidence/v27/host-jsonschema-mode-original-observation.json)


## 27. V28：实际生成、限定 Formal 成功与后续阻塞

快照冻结于 **2026-12-13T18:08:54Z**；最新实际观察 18:08:54，各项保留原时间。历史原字节不变，当前 JSON 指针为 latest_followup_v28。[完整九项架构答复](HIA_ARCHITECTURE_DECISIONS_V28_ZH.md)。

Hepta 13 份官方正文实际读回后形成 1c4f；dbeb 仅增加 35 B fixture 初始化，3303 文件／87537945 B，全部 13 输出不变。1c4f Formal 的 152 唯一测试全 ok，114 抽象模型与三个 loaded 示例分列；含有限 Linux x64 native，ARM64 两组不执行 A64，5.2 MB artifact 未读，不是全实现／ABI／TCB 证明，不转给 dbeb。1c4f Source 前置五方法为1成功、4 errored、5 error记录，Core／Source95 SKIPPED。dbeb 三 job 于17:58:11 queued；父 Native 于17:59:06为34／89步completed、仍运行。[原观察](evidence/v28/originals/hepta-1c4f-formal-observation.json) · [fixture发布](evidence/v28/originals/hepta-dbeb-fixture-publication.json)。

旧两项 2M VM 失败仍开放。4M诊断三个实例实测2118626／2405303／1921693，不改产品预算。6e090994仅为未引用作者提交，展开固定八字节get／put并保留逐字节检查、部分写入、wrapping／窄化和effects；1219508／1391493／1073453只是条件性推算，尚无新生成与实测。20 consumers的93／1497／6518为条件性容量，完整compiler独立SOURCE的125／1470／8136不变。计划30官方输出、27命令×两轮；运输30正文＋1完整summary、全31预检、summary不入产品树，原时间与容量界不变。[原诊断](evidence/v28/originals/reference-vm-observation.json) · [完整作者](evidence/v28/originals/word-unroll-author.json) · [独审](evidence/v28/originals/word-unroll-peer.json)。

Runtime fee4c已按原53个fmt差异块修正四文件。其原run49139513458／job151160918815现clippy-all返回101，command_count34；首败即停序列跨过fmt与两组check，最后一项Clippy NOT_RUN。原200007 B summary和具体lint成员待读，未耗尽原8400＋3预算，不猜原因、不关闭-D warnings。347b的Source58真实58／58、1.078s不转给fee4c。[原编译终态](evidence/v28/originals/runtime-fee4c-compile-observation.json) · [Source58](evidence/v28/originals/runtime-source58-observation.json)。

Host ff02固定旧048：原依赖权限失败保留，后继13步成功。唯一原日志请求Transport closed，未重试；38867833 B artifact目录和正文未读，独立接受新对象0、物理产出数未知、新Mac／Android执行0，不转当前dbeb。[原API](evidence/v28/originals/host-048-terminal-observation.json)。

后续验收依次绑定实际Clippy诊断与修复、新生成及原2M条件、普通CI、同源cold／安装／MCP、平台对象和真实设备。完整自持有、一般资源／调用、规范作者源迁移、实际机器字节证明、真实模型NDU净收益和普遍性能仍开放。REA229 OPEN／0 qualified／NOT_REVERIFIED不变；不声称全部blocker或连续40小时已完成。

冻结补充：dbeb的原Formal run49140793029／job151165015469全15步成功、152唯一测试全ok，独立绑定本提交。5221610 B artifact正文仍未读。其Source截至18:08:54已过fixture／再生成／Core-only／git diff，主套件与Native仍运行；父1c4f Native为49／89步completed。[新Formal原观察](evidence/v28/originals/hepta-dbeb-formal-observation.json)。
