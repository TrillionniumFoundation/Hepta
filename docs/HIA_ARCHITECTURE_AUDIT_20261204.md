# HIA 全仓架构、闭环与安全审计（2026-12-04）

> 最新核验快照见 [2026-12-04 18:28 EST 更新](evidence/hia-architecture-audit-20261204/checkpoint-20261204-2328.md)：F8b自身完整cold通过；D8b与Runtime6ed已发布，6ed完整来源门通过；7ae三套Rust和原历史native整工作流成功。当前common的轨迹HOLD、原9e首次MCP UNKNOWN及所有未闭合边界继续保留。[16:35 EST快照](evidence/hia-architecture-audit-20261204/checkpoint-20261204-2135.md)按原时间范围保留。

## 结论

HIA 已经是一门具有独立语法、类型、Core 语义和直接机器码后端的低层语言。把它称为“智能化汇编语言”有技术依据；更精确的描述是：**由 Agent 显式优化、由确定性后端发射机器码、带类型和能力约束的抽象汇编语言**。它不是把另一门语言换一个名称，也不只是 LLVM 的前端。

已经存在真实的、有边界的自举闭环。它不能推出“整个 HIA 语言、全部后端、运行时、证明器和所有平台都已经自行闭合”。当前主线、最新原生候选、发行包和正在提供服务的 MCP 是不同对象，必须分别验收。

当前代码不能支持“任何程序的绝对安全”“任何负载都快于 Rust/C++”或“一套 HIA 源码已经兼容局域网内所有设备”的结论。同一套可移植 Core 可以按目标生成不同机器码；是否能在手机和其他设备运行，仍取决于各目标的后端、ABI、系统调用、运行时与安装资格。可实现且应作为交付目标的，是：明确语义和支持域、可检查的最终机器码、声明并收缩可信基础、每个平台的实际资格，以及包含全部成本的可复现实测收益。

本次工作已经提交具体代码修复，且仍在推进原始失败的诊断、原生部件实验和完整 Rust 门禁。**本报告不是所有 blocker 已闭合的声明。**

可复查的摘要、原始报告身份、逐项证明边界及机读能力矩阵见[证据索引](evidence/hia-architecture-audit-20261204/README.md)。

## 2026-12-04 18:28 EST：新的闭合与精确失败范围

[Hepta #1180](https://github.com/TrillionniumFoundation/Hepta/pull/1180) 的实际F8b自身完整cold已通过：83.519818671秒、60阶段/479882节点/14检查/19家族双编译器，原180+3秒内完整回收。[#1182](https://github.com/TrillionniumFoundation/Hepta/pull/1182) 正常生成F8b的四文件交付子提交；它自己的原formal cold仍触发180秒期限，不能借F8b成功宣称整包合格。此次cold停止在安装器SHA变更作用阶段之前，83.5秒不能作为该补丁的加速比。

[Runtime #385](https://github.com/TrillionniumFoundation/hepta-runtime/pull/385) 三份完整Rust门各2706/2664通过，后续步骤全部成功；原historical_public58 native工作流23个jobs也全部成功，包括11分区和8组81个原参考配方。该历史支持域仍与当前安装/MCP分开，最后原aggregate的小收据继续独立回收。[#387](https://github.com/TrillionniumFoundation/hepta-runtime/pull/387) 的实际6ed完成213项控制、29892文件完整来源核对、正常materialize与两套身份；其原common内部完整cold132.755秒通过，但外部轨迹6条opaque路径未获空字符串证据，workflow仍HOLD/失败。自己的Rust、安装和MCP资格继续分别验收。

原9e+D67安装已从完整原件确认：自身cold、两路线构建/安装/源码自重建及19个worker角色都通过。第一次`hia_describe`原服务实际启动后191.187毫秒exit65/DATAERR，缺可信Runtime终态，故仍UNKNOWN；随后取消exit65是另一事件。89-byte launch已按实际submit源码重建并全SHA相同，它本来是systemd提交元数据，不能误判为空身份的损坏文件。正在定位具体拒绝分支，不重放原请求。

性能审查已把最重17条调用绑定到真实compiler与完整输入；线性函数名查找是具体候选，但当前8188/8192条指令只余4条，须先审等价压缩再实现有完整名称验证和回退的快路径。源码计数没有冒充性能实测。所有原报告、无损回执/trace包及资格边界见[最新完整快照](evidence/hia-architecture-audit-20261204/checkpoint-20261204-2328.md)。本报告仍不宣称所有blocker闭合。

## 2026-12-04 16:35 EST：已推进的闭合与剩余门

[Runtime #384](https://github.com/TrillionniumFoundation/hepta-runtime/pull/384) 的 SSH 退出窗口修复已完成精确 head 与实际 merge 两套完整 Rust 检查，各自 2651/2610 个测试通过；[Runtime #382](https://github.com/TrillionniumFoundation/hepta-runtime/pull/382) 的 `9e` 在 push、head、实际 merge 三套完整 Rust 门中各自 2703/2661 通过。两组各自的 fmt/check/clippy/release 与后续检查均已成功。保留的 skip 数、完整日志与真实 parent/tree 见[本次快照](evidence/hia-architecture-audit-20261204/checkpoint-20261204-2135.md)。原 UNKNOWN 和原生业务失败没有被这些结果覆盖。

[Hepta #1180](https://github.com/TrillionniumFoundation/Hepta/pull/1180) 已将集合安装器的 SHA 选择改为已有的 `cold_sha256_stream`。原同包组件 A/B 返回相同 182-byte 校验结果，wall 从 41.798 秒变为 23.754 秒，约减少 43.2%；该测量仅适用于这次 verify 组件比较。新源码通过正常作者的九项检查、双次确定性生成和原十一项来源控制；五个发布文件完整回读一致。新提交 `8b284fb584bf9c414b509a1511430e924aed9137` 的原自动来源与七阶段工具构造已运行；该 workflow 明确不含完整 60-phase cold，缺失的 cold replay 需单独执行，新发行包安装与 MCP 也尚待资格。

[Runtime #385](https://github.com/TrillionniumFoundation/hepta-runtime/pull/385) 将已经通过 main Rust 门的完整 URI parser 正常接入当前原生来源关系。它完成 194 项完整来源控制及原预算内的正常 materialize，全部 29891 来源文件前后相同；自己的完整 Rust 门仍独立运行。该分支的历史 public58 完整构建已通过，但目标 F31d/D67 common cold 再次失败，后继发布和 MCP 被跳过。两条链路分别保留。

目录复制候选只显示约 2.07% 的单次组件改善，旧版同预算也通过，故未扩大为整线修改；同一 archive baseline 的 getter 内联旧实验也未显示稳定收益。纯 HIA Agent 证明桥在原 native 第一个 anchor 遇到 fixture scratch 边界错误，只有来源模型解释、没有更正后 native PASS；平台随后以 possible cybersecurity risk 拦截子任务，两个 fixture 的修改和后续 native 派发已冻结。继续推进的工作是安装器新实际提交的闭环、冷启动原件成本分析、现有原 CI 的完整结果与未闭合的平台能力。

## 1. 审计对象与方法

### 固定源码身份

| 对象 | 完整 commit | 本次使用方式 |
| --- | --- | --- |
| Hepta main | 7ee785c601009ffe1ae4b215fe20cf4e3232391a | 全树清点、源码审查、实际完整 cold replay、证明/控制测试 |
| Hepta 原生 source F | 85a66ead02ef996a2988be86e8522a2afe434549 | 原始 source construction / 60-phase cold 证据、实际产品字节对照 |
| Hepta 原生 delivery D | c3796719e1a57028d33ae3de28a67a39c14466d1 | 历史默认安装、原始失败及 fresh 成功原件、独立闭环边界审查 |
| Hepta source F′ | eb8c0bf3faafbe3f795f2c357563552377eddbfe | owner 修复的独立完整 cold 105.844376522 秒 PASS；后续版本化 source author 校正保留为 F″ |
| Hepta 当前 source F″ | 31d0243bb21602af401ed578d94c701997ed245c | 13 个正式 workflow cells、60-phase cold 独立完成；native work 143.317251645 秒 PASS |
| Hepta 当前 delivery D″ | 67addb8bf0b92e6620da7c7ec7b126ac6464c957 | 正常四文件 sole-child、source transport、自身完整 cold 与原生重建通过；完整 public gate 后续安装超过原 60 秒，整体失败保留 |
| Runtime main | 0d6496483b0119bc8a55ee08779ac4e4d4ec0366 | 全树清点、MCP owner 映射、实际已注册服务审查 |
| Runtime 原生候选 R | 0a7727ea05da105dc13269b87c437d8f38c682f3 | #378 异步原生响应、source tuple、private release / installed campaign |

F 的 tree 是 1bf17dacfd25c56bc6f08ee8aa68d4ccb970ca2b；D 的 tree 是 b12552eafd58fa5fe742761ad9228889cde56f2c；D 的实际 sole parent 是 F。R 的 tree 是 73517c4b4313dad8d7eece4bd9d3463026717e01。

Git 全树清点结果：

| 快照 | 跟踪文件 | .hepta | .py | .S | .lean |
| --- | ---: | ---: | ---: | ---: | ---: |
| Hepta main | 2,580 | 178 | 1,150 | 10 | 7 |
| Hepta D=c379 | 8,696 | 1,733 | 4,042 | 334 | 7 |
| Runtime main | 5,306 | 0 | 590 | 1 | 0 |

这些数字是 Git 文件清单，不是安装时的依赖统计。Python 作者工具、oracle、历史证据和测试的存在，不能单独证明已安装 native Worker 依赖 Python。反过来，很多 HIA 文件和一个 native 构建声明，也不能单独证明实际安装闭环完成。

进一步核对实际 source authority：main 的 915 项中有 150 份 HIA、610 份 Python、8 份 `.S`；c379 的 1,909 项中有 **1,447 份 HIA、181 份 `.S`，没有 Python/C/Rust 源文件**，其余是数据、规格、文档等。c379 的 `.S` 合计 1,871,820 bytes，仍有实质性的 ABI/OS/运行时桥接可信边界，不能笼统称为整个系统每一部分均由 HIA 编写。数量和字节数也不是语义复杂度或正确性的度量。

本次覆盖语言入口、Core verifier、直接后端、自举源、native author/seed 链、打包与安装、MCP 工具、owner/lease/恢复、NDU、Lean/机器码验证器、CI 原始日志与 artifact、主要跨平台候选。全树清点不等于对全部历史分支逐行完成了数学证明；没有作出这种声明。审计中保留原始失败，不用别的 commit、别的 run 或局部成功覆盖它。

## 2. HIA 是否为独立汇编语言

### 已经成立的部分

以下是实际实现入口：

- [hia_agent_assembly.py](../hepta/hia_agent_assembly.py)：HIA assembly 的解析与结构化 Core。
- [hia_program.py](../hepta/hia_program.py)：Core 接纳、类型、控制流和资源约束。
- [hia_program_native.py](../hepta/hia_program_native.py)：原生程序构造。
- [hia_machine_x64.py](../hepta/hia_machine_x64.py)：x86-64 指令编码。
- [hia_machine_elf.py](../hepta/hia_machine_elf.py)：对象和 ELF 布局。
- [selfhost.hepta](../examples/hia_bootstrap/selfhost.hepta)：用 HIA 编写的实际自举语言处理和后端代码。

HIA 有自己的源语法、版本化 Core、SSA 值、基本块、显式 effects、owner/borrow/capability 规则及目标 ABI。直接路径可以写出机器指令与对象字节，不要求把 HIA 先翻译成 C 或 Rust 再编译。

“汇编”并不要求每个源操作都恰好对应一个物理指令。HIA 的某些操作比传统寄存器汇编更抽象，需要展开、布局、寄存器/栈安排与 ABI 处理。因此它同时具有抽象汇编和低层 IR 的特征。是否称之为新语言，应看语法、语义与实现边界，而不是文件扩展名或是否完全没有其他语言工具。

### 需要准确区分的依赖

直接机器码发射、共享库链接、作者阶段装配 OS adapter、参考实现是不同步骤。当前直接对象路径不必调用 LLVM 或外部汇编器，但某些共享产物仍使用 GNU ld；构造机械 OS adapter 的作者工具可能使用 GNU as。仓库还存在明确的 LLVM/Clang 参考 API。不能把这些路径混成“全部都经过 LLVM”，也不能声称整个仓库每条路径都不需要链接器或宿主工具。

即使取消传统优化器，语法/语义接纳、lowering、ABI、编码、重定位仍然必须有人完成。把这个组件称为 assembler 是合理的；说它完全没有广义的编译工作则不准确。

## 3. 自举闭环做到哪一层

### 本轮实际完成的 main cold replay

在原 main=7ee785 上实际运行了 Core-only 检查、support contract 检查和完整 cold replay：

- profile：selfhost-core-linux-x86_64-v92p-native-closed-output-before-exec。
- 915 个 source-identity 文件。
- 11/11 外层检查，5,049/5,049 内层检查，38 个完整 phase。
- 原 work budget 180 秒、cleanup budget 3 秒保持不变。
- 实际 wall：158.912299301 秒；结果 COLD_SELFHOST_REPLAY_PASS。
- B1=B2=B3，均为 673,413 bytes。
- 三代共同 SHA-256：bfd603dd2b40974d2083b567b4295fb3975938da8435dd636514fc197c485de0。
- 修改后的实验满足 M1 不同于 M2，M2=M3，而且不同于未修改产物。它确实检验了修改沿自举链传播。
- 清理报告 ECHILD、无剩余 child。

这比“有一个 .hepta 编译器文件”强得多：它证明这个固定支持域上的实际自举执行成立。但 B1=B2=B3 不是完整正确性证明，也不能单独排除共同来源错误或 trusting-trust 问题。

上述是修复兼容 runner 之前的原 main 运行。随后，对实际发布安全修复 b8bd2111bd21d775eb4f0d212d034e0a9be44f04 的相同源文件另做了全新 source-only export 和完整 cold replay：**154.960860923 秒 PASS，11/11 外层与 5,049/5,049 内层检查通过**，原 180+3 秒预算保持不变，B1/B2/B3 和修改传播三代字节均保持上述身份，cleanup 为 2.596138 ms、ECHILD、无剩余子进程。它是独立 post-patch 运行，不是将原 PASS 重新贴到新源码上。完整新原件归档含 1,778 个文件、302,960,696 bytes，逐文件回读一致；归档 SHA 为 f0b2c40a8554cb8204259e739fb1df5ac286bf34d30eca544452825675ef2907。

主线修复的 GitHub [Core-only run 47371414069](https://github.com/TrillionniumFoundation/Hepta/actions/runs/47371414069) 也已完整成功：source job 与 native job 全部完成。实际 checkout 是预合并提交 `02c938297ed8428195b1e91a6b1759f8abe7d973`，不是把前述精确修复源码的独立 cold 当作 CI。两份完整原日志分别为 166,727 与 456,199 bytes，其身份见 [完整 CI 记录](evidence/hia-architecture-audit-20261204/main-sealed-core-ci.json)。它没有代替 F″/D″ 的单独资格。

### 最新候选的能力与边界

D=c379 的声明 profile 已到 v95 bounded recursion：输入/Core v8/v9、16 参数上界、6 结果上界、128 functions、8,192 instructions、1 MiB source/output 容量、最多 256 个活跃递归 frame、6 MiB 私有 frame 预算。支持域比主线 v92p 更大，但仍然有边界。

[HIA_SELFHOST_CORE_SUPPORT.json](HIA_SELFHOST_CORE_SUPPORT.json) 明确保留以下 false：

- whole_HIA_language_self_hosted；
- compiler_correctness_formally_proved；
- native_execution_is_security_sandboxed；
- support_declaration_is_execution_evidence；
- whole_native_qualified；
- production_activation_claimed。

“已用 HIA 编写许多 backend/core 模块”与“单个自举编译器已支持任意语言组合、任意模块图、任意链接和每个目标平台”是不同主张。**单个 selfhost compiler 的支持域**将通用 Core checker、一般 object linking、任意资源结果组合与其他 ELF/OS 目标列为未实现项。整仓另外已有完整 primitive v1–v8 native admission 与 native module resolver；后者仍声明 whole_module_build_install_complete=false。不能把 selfhost compiler 的限制泛化成整仓没有这些组件，也不能用组件存在自动取消整套构建安装的剩余条件。

这里也不能低估当前覆盖：c379 的语言清单统计 54 个 general Core opcodes，`general_core_opcodes_outside_profile=[]`。剩余差距主要在组合能力、模块文法/图、超出六结果的 ABI、资源公共签名、任意外部符号/重定位及目标平台，而不是仍缺一大批基本 opcode。普通调用、循环、borrow/owner/chain、参数来源受约束的返回借用和有预算的直接/互递归已经在声明支持域内。

### 原始 source PASS 与 delivery FAIL 同时存在

F=85a66 的原始 60-phase source cold 记录为 479,882 nodes、132.560655125 秒 PASS，B1=B2=B3 为 641,344 bytes，SHA acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9。

D=c379 的原始 CI 却在 180.005832349 秒到期。独立 Runtime installed campaign 也在 cold 的 180.009388518 秒到期。这两次失败均保留，不能由 F 的另一次 PASS 覆盖。

对第一份失败 ZIP 完整读取并核对 370,036,567 bytes / SHA ccfc9f39633a0debc6eaf4571169aa7a0b6527f57aabd8263403677a2d571637 后，得到：

- 51 个失败 ZIP 内 toolchain product 均已完整读取，其 SHA-256 和字节数逐项匹配 F 原始成功报告的 pins；未将 F 的全部 raw products 再取回做逐对 cmp。
- source manifest 和 B1 身份相同，没有证据表明换用了另一套后端。
- 60 个计划中只有 45 个 archive 完整封存，sealed nodes 为 436,412/479,882。
- 多个 phase 的 child wall 普遍慢约 1.3–1.5 倍。
- 若干 journal 已完成但 archive 尚未封存，证据封包确实占据临界路径。

这些失败表明预算稳定性仍需要关注；它们不证明同一候选在任何原始运行都没有通过。下面的完整 fresh artifact 给出了必须同时保留的成功证据。

原始记录：[Hepta cold run](https://github.com/TrillionniumFoundation/Hepta/actions/runs/47335018990)、[Runtime installed run](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/47337675076)。

### 完整取回的 fresh R 原件：cold 与安装通过，MCP 首次 discovery 阻塞

对原 [Runtime fresh run 47337595887](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/47337595887) 的 3,013,470,386-byte artifact 做完整流式 SHA-256 校验，结果为 63acacaca4ccc34015141e8eaaf940503d960c6c0845ff6d1bfa3cb8b8c81160；再逐字节核对导出的原始小报告，发现：

- c379 的原 native cold 实际 **PASS**：60 个完整、唯一、已封存 phase，19 families，479,882/479,882 nodes，14/14 checks。每个 phase 都 rc=0、cleanup_complete=true、sealed=true。
- work 区间为 148.704432805 秒，cleanup 为 4.427638 ms，原预算 180+3 秒；整体 wrapper 166.104024236 秒。B1=B2=B3 仍为 acb6478…，修改传播固定点也成立。
- public default 与 explicit false 两条 PEP517 原生 build/install 及完整 source rebuild 均通过，reference build 没有调用。必须说明：explicit false 复用了 omitted 的已合格 first cold/B3，**不是两次独立 cold 重跑**。
- 实际 native Worker 安装及 19 个 controller roles 的接纳通过，同源码 private Rust release 已接纳。
- 真正业务阻塞发生在第一次 `hia_describe`：137 次观察仍是同一个原 job 的 accepted，没有完成结果；随后原 job 清理控制也失败。campaign 仍是 HOLD，whole_worker_qualified=false，production_activated=false。

还需区分这一次具体执行入口：`hia_current_native_acceptance.py` 启动的是已安装 ELF `hia-mcp-service`，它以精确 runtime-config/controller-manifest hashes 绑定 HIA 原生服务；不是 Rust `hia_provider` 的服务进程。新 Rust 状态修复是独立成立的修复，尚不能用于解释或宣称解决这个 HIA 原生服务现场。对 fresh 报告的全部 1,910 项 source manifest 另做了本地完整流式回读：346,761,421 bytes，missing=0、mismatch=0。

第二次只读 reader 又从同一完整 ZIP 核对取回 4 份控制原件，累计 22 份，未替换原运行。原 owner 观察有请求身份与 witness，但 starter/observed owner 字段为空，systemd unit 为 not-found/inactive/dead，MainPID=0，没有 terminal witness。取消控制在 65.074799 ms 返回 65，未超时。对原始实际 `hia-worker-prepare` 的纯分类 frame 做 12 项控制，可复现 lifecycle=1 被 bridge phase32 映射成与第 137 次完全相同的 accepted；取消策略则因 owner authority 不足拒绝。这里没有重放原取消请求、操作原 job，或证明 worker 从未执行。原 unit 的此前日志不在 artifact 中，启动失败的完整因果仍未知；HIA 生命周期映射修复正在单独生成与验收。

因此当前已经有“源码自举—原生默认包—安装—源码重建”的实际成功链；“已安装 Worker 通过全部 MCP/恢复/发布业务”仍不成立。不能把另一个 run 的 180 秒超时挪过来解释这一轮失败，也不能把 reader 成功当成业务成功。

## 4. Agent、MCP 与 contextual AI native

### MCP/tools 是合适的入口，仓库也已经实现

新语言不需要等待模型训练语料包含它，才能被 Agent 使用。模型可以从工具发现精确 grammar、Core schema、样例、target、ABI、proof profiles 和结构化 diagnostics，再迭代生成、检查和执行代码。

已有十一类工具覆盖：

| 工具阶段 | 作用 |
| --- | --- |
| describe / read | 发现语言、目标、协议与 retained artifact |
| artifact / context | 固定输入、目标、工作负载与预算 |
| inspect / candidate | 读取所需代码片段，创建独立候选或精确 base patch |
| verify | 区分 Core admission、行为等价、编码一致性、特定后端 refinement |
| emit | 确定性直接发射机器码，接纳显式 machine plan |
| evaluate | 对冻结的 baseline/candidate/workload 实际运行和测量 |
| adopt / rollback | 按准确 generation、epoch、授权和租约发布或回退 |

Agent 应在 HIA Core 与显式 MachinePlan 层选择优化策略；最终机器码后端是关键接口的一部分，运行时还必须负责身份、授权、预算、加载、租约和恢复。把原始未校验机器码直接交给 agent 执行，不会因为它叫 AI native 就获得安全性。

合理的分工是：Agent 负责搜索与改写，确定性后端负责兑现已选计划，独立 verifier 负责限定域的可检查结论，runtime 负责实际执行的身份和生命周期，真实测量再反馈给 Agent。这允许去掉隐式传统优化器，仍然保留必要的语义和机器实现工作。

当前 Agent discovery 明确给出 `implicit_profitability_optimizer=false` 和 `profitability_passes=[]`。默认 lowering 使用固定栈槽、scratch registers 和显式控制转移；MachinePlan v2–v4 接受显式 block/function 顺序、有限立即数形式、对齐、经过 live-interval 检查的有限寄存器分配和 scalar CMOV 选择。它会检查和实现已给出的方案，不会自动搜索一个全局最优方案。v4 的 r8/r9 还限定在完整 lowering 不含 returning calls 或隐式 clobber 的 leaf 域；保留旧 stack slots 的实现也尚未等于全局 frame compaction。

因此，“优化决策由 contextual Agent 做”与当前接口设计相符；“任何智能全局优化已经自动具备”不符合实现。仓库另有明确的 rewrite 验证、背景实验和作者阶段 specialization 工具，不能因为文件名含 optimization 就认定它们被 Agent emit 隐式调用，也不能把整仓描述成完全没有确定性变换。

### 当前 live 服务没有等于最新候选

本轮实际调用了已注册的 h MCP。它返回的 catalog、worker 和 backend 身份与 main 和 c379 均不同；报告的支持域是 Linux x86-64 scalar、Core v1–v8、self_hosted=false。它不是本次新候选已部署的证据。

一个隔离 live campaign 的 discovery 和三个输入 artifact 完成；第四个 artifact 的原 job 随后成为 UNKNOWN，原远端目录查询 FileNotFound。沿同一个 request key 观察仍然是同一个 job。后来从本地 owner inventory 读到该原 job 的 launch_state=launch_unknown。没有生成替代 intent 来制造“成功”。

此 campaign 尚未进入 context、candidate、verify、emit、evaluate、adopt、rollback，不能标为十一工具闭环完成。目录缺失加 host 健康仍不足以证明此前绝无效果。

源码中的确定缺陷已经修复：原 hia_provider 只识别字面量 unknown，遗漏 pending、launch_unknown 和明确非权威观察，可能把首次没有 status 的失败启动映射成 accepted。主线修复见 [Runtime #380](https://github.com/TrillionniumFoundation/hepta-runtime/pull/380)，异步原生候选移植见 [Runtime #382](https://github.com/TrillionniumFoundation/hepta-runtime/pull/382)。它们保留原 request/job 身份，不伪造恢复成功。

进一步发现并修复了同一请求的后续观察问题：第二次读取失去身份或返回 unavailable/incomplete 时，原观察器可能返回无终态，provider 转而使用较旧的 launched 响应判定 accepted。新 bound observer 对精确原 job 进行约束；缺失身份返回 unknown，身份变化拒绝绑定，缺失/null/未知状态不再复用旧证据。完整、合法的 terminal witness 优先接纳，因而仍可解除先前 launch_unknown；只有确认 launched 且当前为权威 running/activating 的未终态观察继续等待。已有 public unbound API 保持原约定。最终源函数的 15 组控制通过，这不等于完整 Cargo.lock 或已安装产品门禁通过。

### Native Worker 的判断不能只看字段名

Runtime main 的所读配置路径以 Python 调用 hepta.hia_agent_worker。#378 原生候选则要求已安装 entry 是 ELF hia-agent-worker，并核对 controller roles、worker manifest、catalog 和完整 image hashes。它沿用了 python_executable 字段名，但该字段在 native installed profile 中实际指向 ELF。测试和构建观察层使用 Python，也不能证明运行中的 native Worker 在用 Python 解释 HIA。

## 5. NDU 是否能通过宏观行为优化代码

可以把它用作宏观决策层：决定优先优化哪段代码、何时补测量、分配多少搜索和证明预算、是否复用 prepared context、何时停止或回滚。通过减少低价值尝试，它可能间接改善最终代码及总任务成本。

但当前仓库的证据没有证明这种一般收益已经成立：

- live macro guidance 是 caller-side advice；不是单独注册的 NDU MCP 优化器。
- main 的 macro discovery 指向 source-pinned Rust bridge；c379 候选已改为 HIA 的 `ndu_evaluator.hepta` 和 native ranking/policy roles，Rust 条目保留为 reference。两条路线的候选 plan/forecast 仍由调用者提供；把最新候选笼统称为 Rust NDU 实现不准确。
- recursive_utility_evaluated=false，learned_macro_dynamics=false。
- 2026-11-07 两组保留 campaign 中，NDU 相对最强 ordinary control 的收益符号翻转：一次 -111,832,528 ns，一次 +91,885,430 ns，且缺完整模型/provider 成本证据。
- 2026-11-08 scalar control：ordinary 中位约 0.0507015 ms，NDU 约 11.865674 ms。
- persistent ranking 在较长流上优于 repeatedly prepared NDU，但所记录的全部 24 次比较仍由 ordinary minimizer 获胜。

也存在实际调用模型的历史 campaign，不能称为只做过纯模拟：2026-11-07 的后续 exact-v4 原运行保留了 32 个 provider 进程，27 份完成提案和 22 个正确原生结果。四个 arm 都未完成全部 8 项任务，失败与成本均保留；其中 fixed 只完成 2/8，其较低原始墙钟不能作为合格 ordinary control 的收益基准。该原 campaign 的结论仍为 HOLD，未建立完整任务或经济收益。

这些负结果不说明宏观规划永远无用；它们说明重新包装同一个标量最小值计算，不能证明 Agent 的宏观行为更好。

应优化的目标是整个任务生命周期：收益 = 运行期累计节约 - 模型、搜索、构建、证明、测量、发布和回退的成本。证明与授权应是硬约束，不能被 NDU 的高分覆盖。实验应使用相同任务、信息、预算、工作负载、独立结果判定与多 seed；允许 NoUpdate 成为正确结果。

来源：[strong ordinary control 与原 provider campaign](HIA_NDU_STRONG_CONTROL_20261107.md)、[scalar control 协议](HIA_SCALAR_CONTROLLER_CONTROLS.md)、[原 scalar ZIP 的只读摘要](evidence/hia-architecture-audit-20261204/ndu-scalar-original-summary.json)、[persistent ranking](HIA_NDU_PERSISTENT_RANKING.md)。

## 6. 形式化证明、安全和“超越 Rust”

### 已有的真实能力

七个 Lean 模型涉及 selected Core、寄存器安全、能力重命名/生命周期/借用、初始化前缀和 NDU budget erasure。原 c379 formal CI 中 114 个定理检查成功；本轮没有把本地被环境中断的 Lean 尝试称为成功。

机器码验证也不是只有重新发射比字节。Safe Core 的独立路线会读取给定 object/final ELF，按受支持 x86 语义检查 return、abort、caller bytes、内存边界、SysV 保存状态和模型终止覆盖。源码还存在 selected HIA decoder/native CNF route；不能把整个实现写成“全部由 Lean 证明”或“全部只用 Z3”。

本轮的执行证据包括主线 81 项 Safe Core/translation 控制、42 项 Agent proof/refinement 控制，候选 66 项扩展控制，以及 3 个实际 loaded-machine qualification cases。不同组属于不同支持域，不相加声称覆盖整个语言。

### 四个不能混淆的层次

| 层次 | 已有保证 | 尚未涵盖 |
| --- | --- | --- |
| Lean 模型 | 明确前提下的数学性质；能力图模型可量化任意有限轨迹 | 生产 verifier/exporter、机器编码、完整 ISA、OS 的实现对应 |
| Safe Core raw validator v1–v6 | 精确 Core/object/final ELF 上的独立、受限机器语义检查 | 任意函数图、一般循环、任意堆、并发、全部资源和 FFI |
| verified scalar / SIMD loader | 重新验证原 proof inputs、CPU、sealed image、实际映射和 live text | 所有调用者都满足 ABI/内存活性；恶意宿主或硬件；一般程序 |
| Agent service proof profile | 当前声明的 unsigned scalar supplied-ELF v1，shared 输出、空 foreign exports | raw validator v2–v6 的全量接入、borrowed loaded 范围、SIMD 全部 profile |

Raw Safe Core 的上界包括单 primitive function、16 blocks、64 operations、6 ABI words、1 个 borrowed range，range 最多 1 MiB。v2–v6 增加 u16/casts、checked shifts/negation、multiply、division/remainder 和 signed integer；这些扩展不能自动视为 Agent 工具已全部接入。

本轮还推进了 Agent 对既有 final-byte profiles v2–v6 的接入。开发树上的 26 项 host 控制和 40 项实际 current-native 控制已通过，40 项无 skip，75.125 秒；覆盖实际 v1–v6 retained ELF、跨 profile/未知版本拒绝、变更机器码、solver/deadline、九个 Core 方法、八个 import capsule 与 336 个故障入口。native mode 7 有 2,088 次记录，mode 8 有 2,494 次记录；discovery 的七个 profile/resource 保留原容量守卫。这组证据的精确范围是 **eb8c 基础上的修改后开发组件**，没有自己的新 source cold 或 installed release 资格；之后把源迁到 F″ 不能改写这份原运行身份。已发布 F″/D″ 的 discovery 仍不能据此标为已完成升级。见[开发组件完整控制记录](evidence/hia-architecture-audit-20261204/agent-proof-development-components.json)。

后续对实际调用链的复核进一步明确了这 40 项测试的边界：HIA 控制状态机实际执行，但 profile 选择、raw validator 调用和证据 profile 绑定仍经 Python `ServiceVerificationFrame` 的 effect ports。禁止回退到两份旧的完整 Python workflow，并不等于禁止全部 Python 端口。安装后的独立 Worker/MCP 另走 `hia-agent-verify-worker-carrier` 与 `worker-verify-*` ELF 路径。原纯 HIA Verify 生产链已按实际 Core 自动选择 numeric v2–v6，原六元素 native 消费链也会比对新鲜回执；不能把它们误称为只有 v1。真实 v1 限制位于另一条 hosted `SAFE_CORE_METHOD` 证明被安装 HIA 消费的四元素桥及其 property scope。新桥须把重新打开的实际 Core 全字节 SHA、raw/service/numeric 三元组、显式 prover version 和新鲜 final-byte 回执绑定。其初版超过原函数/块/操作数/块参数容量，已保留前置拒绝；压缩版保持完整字面匹配并回到原限额内，通过 host admission，实际 HIA 执行、后继来源关系和安装验收仍在推进。见[调用链边界](evidence/hia-architecture-audit-20261204/agent-proof-runtime-route-scope.json)、[既有纯 native 路线](evidence/hia-architecture-audit-20261204/agent-proof-installed-native-scope.json)和[26 项原 host 控制](evidence/hia-architecture-audit-20261204/agent-proof-host26-original.json)。

明确前提下的 Lean 定理和对接纳程序实施的完整符号验证，才对相应模型中的所有输入作出结论；其范围受程序模型、机器模型与证明前提约束。上述 26/40 项控制、完整 cold 的 concrete witnesses、装载测试和 benchmark 都是执行证据，数量再多也不能自动替代通用语义定理。

verified scalar loader 自动选择 v2–v6，接受 0–6 个 scalar integer/bool 参数和一个 scalar 返回值，拒绝 borrowed ranges。SIMD 的循环模型是 sum_u8、all_zero_u8、copy_u8 的特定 SSE2/AVX2/AVX-512 形状，不是任意循环证明。

Agent 的 _required_claims 会核对 context、installation、candidate、baseline 和准确 native artifact，但是否要求哪些 claims 来自冻结 objective。generic evaluate 不是“所有可运行程序都必须取得 Safe Core 证明”。

相关实现：[Safe Core](../hepta/hia_safe_core.py)、[verified loader](../hepta/hia_verified_kernel_load.py)、[SIMD checker](../hepta/hia_verified_simd_check.py)、[Agent service](../hepta/hia_agent_service.py)、[proof contract](../hepta/hia_proof_contract.py)、[Lean scope](../formal/README.md)。

### 本次实际修复的加载问题

兼容 runner 原先两次 hash 后，通过普通文件的打开 inode 加载共享库。同一个 inode 仍能被写入。用两个正常 HIA 函数实际复现：报告仍绑定“返回 7”的 image hash，运行结果却是 99。

修复把已经核对的 bytes 放入完全 sealed memfd，读回数据，在调用前核验实际 dlsym entry 的设备/inode、RX 映射和 seals，并保持 dlopen 与 fd 的共同所有权直到调用结束。释放顺序是先 dlclose 后 close，避免 descriptor pathname cache 复用。主线和候选均有 6 个真实原生回归通过，见 [Hepta #1170](https://github.com/TrillionniumFoundation/Hepta/pull/1170) 和 [#1169](https://github.com/TrillionniumFoundation/Hepta/pull/1169)。

另一条匿名 native loader 是独立边界：它按 HIA plan 把 text/PLT 拷贝到匿名内存、绑定固定 runtime GOT 后再设 RX/R。已准备独立机械读回补丁，检查 text/PLT、零 padding 以及全部 GOT 授权槽；正常运行与不可执行数据拒绝 fixture 共 6 项通过。它的后续原生生成受到自动风险检查拦截，尚未形成新的 source contract / distribution / 完整 cold 资格。因此该补丁不能被记为已交付的完整闭环，也不是新增的全语言语义证明。

### 可以更强，但不能承诺无条件绝对安全

Rust 的通常安全保证侧重在其模型、safe/unsafe 边界内防止内存不安全；它并不自动证明业务功能、无死锁、无泄漏或所有外部接口正确。对特定 HIA 程序，若独立证明了完整功能规格和最终机器码对应关系，保证可以在这些维度上强于“仅通过 Rust 类型检查”。

这不是语言的总体安全排行榜。Rust 程序也可以再做形式化验证。HIA 的结论同样依赖规格正确、模型准确、checker/solver 或 proof checker、binary parser、加载绑定、ABI、外部调用、内核与硬件等前提。CPU 特性和内存范围的实际活性也必须继续成立。数学证明不能凭空消除其前提之外的实现错误、设备故障或未建模行为。

独立最终字节验证可以显著减少对优化器的信任，却把关键可信基础集中到更小的 verifier/decoder/loader 链；这个链仍需审计和逐层证明。现有 encoding_check 的相同实现重发射一致性，也不能冒充独立的完整后端正确性。

参考：[Rust 非不安全行为](https://doc.rust-lang.org/stable/reference/behavior-not-considered-unsafe.html)、[Rust UB](https://doc.rust-lang.org/stable/reference/behavior-considered-undefined.html)、[CompCert 的证明范围](https://compcert.org/man/manual001.html)、[seL4 的假设](https://www.sel4.systems/Verification/assumptions.html)。

## 7. 极致性能与全局优化

直接后端能输出与 C++、Rust 相同 ISA 上的高效指令，Agent 可以显式决定算法、布局、向量化、寄存器安排和 specialization。由此可以在具体负载上超过某份 C++/Rust 实现；“汇编器会自动在所有程序上超过成熟编译器”并不成立。

仓库保留的历史 verified-kernel campaign 有真实胜负，而非全胜。以该历史机器与工具链的 AVX-512/Rust 数据为例：

| kernel | HIA ns | Rust ns | 观察 |
| --- | ---: | ---: | --- |
| sum，4 KiB | 12.930 | 67.402 | HIA 约 5.21 倍快 |
| all-zero，4 KiB | 13.095 | 12.669 | HIA 稍慢 |
| copy，4 KiB | 20.516 | 17.585 | HIA 较慢 |
| sum，64 KiB | 290.150 | 1,139.131 | HIA 约 3.93 倍快 |
| all-zero，64 KiB | 321.060 | 285.600 | HIA 较慢 |
| copy，64 KiB | 578.600 | 768.850 | HIA 较快 |

这是历史特定 kernel 的数据，不是本次对所有最新代码重新测得的平均收益；该历史布局还存在 allocation phase/distance 等控制不足。AVX-512 69 组中 42 组较快、27 组较慢，不能只取最快分支、忽略选路成本，称为已经实现的 universal dispatcher。

本次冷启动诊断也保留负优化结果：64-byte LZ match grouping 在合成长重复输入快约 17%–22%，真实原始 journal 的短 match 则没有稳定收益；另一项 SHA author 改写在约 6.55 MB 数据上仅改善约 2%，代码体积增加，不足以作为冷启动 blocker 已修复的依据。没有把这两个候选冒称成产品收益。

只读 journal window 第一版已经在 AI395 完成真实带 strace 的原生部件 A/B：18 个正常封包都与原 archive 全字节相等，16 个负例全部拒绝。但 base 中位 2.46776→2.65727 秒，original-signed 3.80232→4.02473 秒，original-scalar-casts 3.15457→2.99294 秒；两个场景变慢，因此没有合入。原报告 SHA-256 为 087f7463f60a610674fb6cecf1cd259dd6b29eb1cb03f2403df3ba3a6b91c2c3。回引窗口导致读取放大的成本模型已定位，后续收敛候选仍需自己的真实性能证据。component controls 通过仍不等于完整 60-phase cold 通过。

后续性能结论必须同时固定输入语义、目标 CPU/ISA、编译器版本和 flags、对齐/距离、cache 情况、调用边界、采样与置信度，并计入证明和优化开销的摊销。对延迟、吞吐、能耗、体积、构建成本之间的取舍，也需要明确任务目标。

来源：[verified kernels](HIA_VERIFIED_KERNELS.md)、[Rust comparison](HIA_RUST_COMPARISON.md)。

## 8. 跨平台与手机

必须区分源语言可移植、机器码后端、ABI/文件格式、OS runtime、安装签名、MCP 连接和实际设备资格。

| 目标 | 已读真实证据 | 尚未闭合 |
| --- | --- | --- |
| Linux x86-64 | 直接后端、主线 bounded cold replay；c379 原 fresh cold 与两种 native build/install/source rebuild 通过 | 已安装 Worker 的 11 工具、恢复、完整业务与最终 release qualification |
| Linux AArch64 | #1160 原 native VM 记录：34 scenarios、354 正常 ABI calls、25 traps、2 observer negatives | 合并发行、installed/MCP、loaded-machine proof、物理手机 |
| macOS arm64 | #1163 原 macOS 记录：36 scenarios、447 正常 calls、25 traps、2 negatives；Mach-O 与明确 BL relocation 核对 | 全后端证明、统一发行、installed/MCP、iOS 真机 |
| iOS arm64 | #1167 有真实 unsigned UIKit app 构建与链接后的 HIA atom 核对 | 原记录 0 valid signing identity；签名、真机启动、LAN 断连/恢复尚无成功证据 |
| Android arm64 | AArch64 的 ISA 工作可复用 | Bionic/NDK ABI、包/权限/生命周期、实际手机运行与恢复 |
| 其他 LAN 设备/OS | 没有全设备资格记录 | 明确平台矩阵、对应后端、runtime adapter、分发和实机验收 |

因此可以追求“一份可移植 HIA Core，按设备构建各自机器产物”；不能让一份 x86 ELF 自动变成 ARM64 Mach-O，也不能把 Linux ARM64 VM 当作 Android 手机或把 macOS 当作 iPhone。

局域网可达只说明传输能力。手机还需要安装和调度允许的执行入口，ABI/签名/沙箱/后台生命周期和断连恢复。运行时可以统一发现、分发与原任务身份，却不能替代这些平台要求。

原始候选：[AArch64 #1160](https://github.com/TrillionniumFoundation/Hepta/pull/1160)、[Apple #1163](https://github.com/TrillionniumFoundation/Hepta/pull/1163)、[iOS #1167](https://github.com/TrillionniumFoundation/Hepta/pull/1167)。平台规范：[Android ABI](https://developer.android.com/ndk/guides/abis)、[Apple code signing](https://developer.apple.com/documentation/xcode/using-the-latest-code-signature-format)。

本轮还只读检查了配置中的实际 Mac：arm64、活动 Xcode/iPhoneOS SDK/devicectl 存在；有效 codesigning identity 数为 0。CoreDevice 返回一项 simulator 和一项已配对的实体类别 iPhone（localNetwork、developerMode enabled、tunnel disconnected）；随后对该单一匹配设备的只读 details 请求在 15 秒限额内超时。这里证明的是已知设备记录存在，并未证明当前可达、应用可签名或真机执行已合格。未读取私钥、安装应用或公布设备姓名/UDID。

## 9. 本轮已提交的具体修复

| 交付 | 已完成内容 | 验收边界 |
| --- | --- | --- |
| Hepta #1169 | 保留冻结 predecessor 原件与 hash，补齐 wheel-backend、installed-resource、caller-view 的完整历史恢复链；候选兼容 runner sealing；修复 codec 复现测试使用过时作者 | 历史控制 26/26、runner 6/6、codec/guarded-write 7/7 根独立复测；相邻 72 tests 通过；native source contract 检查通过；不等于已安装产品资格 |
| Hepta #1170 | main 的 same-inode overwrite / loader-cache 安全回补，并正常刷新 main source hash | 6/6 根独立复测；完整 post-patch cold 154.960860923 秒、11/11 + 5,049/5,049 PASS；原预算未改 |
| Hepta #1175 | HIA 原生 owner 分类与二次传输失联修复；历史/runner 修复；正常版本化 source author 与当前 front-word-c2 契约闭合 | 原生组件与 ABI 控制通过；F′、F″ 各自完成独立完整 cold；当前 F″ 的 60 phases/479,882 nodes/180+3 原预算 PASS |
| Hepta #1178 | F″ 的正常四文件 sole-child D″，完整原始构造产物与 manifest | 八个正常 workflow cells 全 exit 0；13 个新输出及六个保留历史文件完整校验；实际 source admission/staging/re-admission PASS；D″ 自身完整 cold 在原预算内 PASS；完整安装/MCP 尚未得到合格结论 |
| Runtime #380 | main 的 pending / launch_unknown / 非权威状态映射、后续 bound observation 修复 | 首轮旧 3 组失败、新 3 组通过；19 个输出过 schema；后续 15 组控制通过；新 head 的完整锁定依赖门在推进 |
| Runtime #382 | native async path 与 bound observation；严格六文件源码逆关系；原任务失败控制入账和清理前有限诊断 | bound controls 15 组通过；源码逆关系完整 66/66 控制及 830a exact-head 历史 CI 通过；最终诊断 50/50 控制独立复审通过；新 head 的完整 release/安装仍需验收 |
| Runtime #381 | 只读流式验证原 3 GB artifact 并提取完整小报告 | reader runs 47372019669、47378493443 均成功；第二版 10 个拒绝/正常控制通过；同一完整 ZIP hash、累计 22 个原 members；此成功是证据读取成功，不是原产品资格成功 |
| Runtime #383 | SSH/SFTP URI 先分离 authority 与 path，再解析 user@host | 实际 cgroup 路径 user@1000.service 触发旧错误；20 个源函数控制旧 16 pass/4 fail、新 20 pass；端口、IPv6、路径字节与访问控制保留；c2100cf exact-head 与实际 a1e495 merge 的完整 Rust 门均已成功 |

此记录下 #380 head 为 0a894de999fbbe5c4da65d0bfdf54eee422fa9e5；#382 已推进到 a911119a803123967b7ca5f9784334a51c29c615，tree 533b42f5a8fcded6701fd6e32d85afe26b52d6d3，sole parent 是已通过 exact-head 历史门的 830a7790289be5230ebf46b97f1e77f84df78385；#383 head 为 c2100cf5f87e9842cb245e493ce15f1a06522321。各次新增代码均从发布后的精确 GitHub head 独立全文读回，与已审字节一致。#382 当前仍选旧 F85a/Dc379；不能将它称作新 F′ 的已安装产品。

#1175 的 F′ tree 为 9bfb96662086a5195a05a8c3a490cc26aee2b25c，sole parent 是原 F85a；15 个发布文件全部独立读回一致。进入 native authority 的变化只有 contract 与两份 HIA，没有把 Python 作者加入原生源码权威。1,909 项 source pins 已重新逐项核对；front-word-c2 的 1,910 authority、60 phases、479,882 nodes、14 checks、180+3 预算以及原 build-plan/recipe 保持。一次未发布的准备尝试误用了旧 generic cold_prepare：虽报 9 checks PASS，却回退了前端 profile；该原件保留为诊断，最终改用当前 hia_native_front_word_c2_prepare.py 后核实其余 21 份 profile/authority/plan/recipe 文件与原 F 完整字节相同。局部 PASS 没有被当作正确 profile 的全链资格。

F′ 的首条正式链仍保留为 preparation 失败：私有 umask 使普通 checkout 文件成为 0600，原守卫要求 0644；未进入 construct/cold。之后在独立 0700 父目录中以 umask 022 物化同一 commit，全部 8,700 项完整 bytes/Git blob/index/mode/regular/singlelink/owner 校验通过，再执行全部原 workflow cells。该独立 F′ cold 最终为 **105.844376522 秒 PASS**，cleanup 23.370050 ms；原 180+3 秒预算未改。

后续 F″ 只增加正常作者生成的 versioned process source 与 contract 更新，修复 source CI 发现的旧版本化源不一致；没有手工替换构造产物。F″ 又完成自己独立的全部 13 个正式 workflow cells：60 phases、479,882 nodes、1,910 sources，native work **143.317251645 秒**，cleanup **22.495040 ms**，ECHILD、无残留 child。B1=B2=B3 仍为 641,344 bytes / SHA `acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9`。构造/输入检查/包装的整链墙钟为 587.937814892 秒；没有把它误写成 native 180 秒受限区间。原报告明确限定 `NATIVE_COLD_COMPILER_ONLY`，未授予完整交付/安装资格。

D″ 已发布为 [Hepta #1178](https://github.com/TrillionniumFoundation/Hepta/pull/1178)，commit `67addb8bf0b92e6620da7c7ec7b126ac6464c957`、tree `07bfe4154e66185395dd182f2387c5fce5f21bde`，sole parent 为 F″。八个正常构造 cells 全部 exit 0；随后附加观察器把 13 个新生成输出误当成整个 Git 前缀，忽略六个原有历史证据文件，导致该外层脚本失败。原失败保留；仅做只读续查后，完整 19 文件域、13 个新输出、四个实际差异和其余 8,696 个 Git 文件均核对通过，六份历史证据没有被重贴为当前构造证据。源码与所有原始输出无删除、无重跑；完整原件归档为 750,445,915 bytes，14,192 个文件逐项校验。

Runtime 的新 distribution reader保留旧发行格式的原门禁，另外接纳正常九字段 manifest、四文件更新关系、完整 1,910 项 source table、八个 bootstrap roots、frontend 九输入绑定和固定六个历史证据文件；终末再次读取实际源字节及 Git 身份。25 项控制通过，真实 clean F″/D″ 上的 `admit_distribution → stage_distribution → admit_staged_distribution` 三步也已通过。该步骤没有执行交付 binary，不是安装/MCP 资格。D″ 自己的正式 default/explicit-false 冷构建与安装 campaign 已单次启动。其自身新 cold 已通过：60 phases、479,882 nodes、1,910 sources、14 checks，native work **86.476263842 秒**、cleanup **17.785231 ms**，原 180+3 秒预算不变，B1=B2=B3 保持同一完整身份，ECHILD、剩余进程为零。263,423-byte 原始 final-cold 报告及 464-byte owner receipt 已完整回读；它不继承 F″ 的 cold。同一原任务随后完成普通 release、原生安装、验证、安装后自行重建和 native wheel。首次与重建的完整 205-byte 结果相同，314,639,704-byte package 的 SHA 为 `5fae638c5c23ed5b47a96712783fcba15dfa4db9912ba323c161cf51e63fda54`；wheel 为 314,696,088 bytes，完整 ZIP 回读、1,910 源和 369 成员绑定通过。

该原 public campaign 最终仍为 **FAILED**：之后 `ordinary-native-install` 的原 exec 跟踪命令超过 60 秒，含原清理实测 61.166928351 秒，`cases=[]`，尚未进入 artifact/七项 CLI 门或第二条 explicit-false 路径。整体任务 2,944.917843171 秒，末次清理 ECHILD、无遗留；03–07 各阶段的成功不改写此原终态。三路独立组件诊断随后分别为 untraced 49.251867352 秒、原 exec trace 50.947042899 秒、seccomp trace 50.488375099 秒，均返回与原安装相同的完整回执。因此没有根据把超时归因为 strace，也未为它改 qualifier。诊断使用同字节私有副本、新 depot、不同 cgroup 内存限制，且先前重 I/O 的物化任务已经结束；这些差异与一次结果不能构成稳定性能排名。详情见[原生阶段](evidence/hia-architecture-audit-20261204/delivery-d67ad-native-stages.json)、[完整原 wheel 报告](evidence/hia-architecture-audit-20261204/delivery-d67ad-wheel-original.json)、[原 public gate 失败](evidence/hia-architecture-audit-20261204/delivery-d67ad-public-gate-failure.json)和[source/delivery 记录](evidence/hia-architecture-audit-20261204/native-source-delivery-closure.json)。

F′ 上的通用 verified-kernel 发行检查也保留为失败：[run 47387115327](https://github.com/TrillionniumFoundation/Hepta/actions/runs/47387115327) 前置 98 tests 通过，随后旧 bootstrap 子进程 exit 65，native-owner exit 74，约 7.53 秒，未进入 cold。原 2,985-byte ZIP 的八份文件已完整读回；实际 F′ native subtree 仍与旧 F 相同，其 bootstrap ELF offset 832 的 authority/recipe pins 对应更旧 c2af0a75，明确不同于新 F′ 源文件。源代码给出的首个拒绝条件是 embedded authority pin 不匹配；原 exec trace 只直接记录子进程与退出码，没有逐指令 PC。这份原失败不因 D″ 已形成而改判；新 D″ 的完整 tuple 需要自己的发行验收，不能重复运行旧 F′ 路径并继承别处的 PASS。

#382 的历史 custody CI 在 ec98 和 fb558 都曾被原 frozen main tuple 检查正确拒绝；原 0a7727 相同门曾通过。830a 补充完整六产品文件的精确逆关系，再进入保留不变的旧五文件关系，完整核验 bytes、Git blob、mode、父目录成员集合和终末物理读回；62 个新旧混合 tuple 均拒绝。根复测 66/66 通过；最初稀疏测试夹具的一份 transport.py 为零字节，占位导致两项失败，补回 exact-base 原 blob 后通过，原失败仍保留。[exact-head push 47384662996](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/47384662996) 六步全部成功；PR merge run 47384674870 也成功，但 checkout 是 b03a04b35cf45e0b5d0fb8181a8bc2cd9f0a7213，二者没有混为同一提交。新的 a911 及后续 F′/D′ selector 仍需自己的资格。

a911 的诊断仅观察已接纳的原 job：保留四份原发布文件的完整 hash 与有限身份投影，再读该原 unit 的状态和最后 64 条日志，不赋予终态或执行权威。每条命令最多 5 秒、每路最多 64 KiB，共享 30 秒观察窗口；既有 TERM/KILL/reap 与普通文件 I/O 不被伪称为包含在 30 秒硬墙钟内。日志 MESSAGE 只进入私有 artifact，不宣称任意内容都已脱敏。独立复审先发现未发布初稿在中断/重复写盘错误时会漏执行清理；原 15 例真实 finalizer A/B 保留，最终嵌套 finally 修复并经两次完整 50/50 控制确认。原错误、HOLD、清理和原请求身份保持。

旧 ec98 的 [private release run 47375012811](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/47375012811) 已实际完成 verify-release，包含其隔离测试与锁定 Rust release 构建。11,061,929-byte 新 ZIP 和 116 份 manifest 文件完整读回一致；这是 ec98 的真实新 release，不是 a911 或未来 F′/D′/R′ 的安装资格。

本轮实际远程完整门禁也保留了前置失败：ROG 首次文件写入因 EDQUOT 失败，未开始 clone/build；AI395 后续完成精确 clone/head/merge 和 pinned nextest 安装，但缺 rg；私有 rg 补齐后，continuation launcher 误将 Git 环境变量传入 qualification，被原环境守卫拒绝。这些是环境/launcher 失败，不能说成 Runtime 测试通过或产品回归；修正只限任务脚本，不放宽资格守卫。

清理 launcher 环境后的原 9c9 gate 已实际结束：source controls、fmt、all-feature/no-default-feature check 和 clippy 通过；all-feature nextest 为 2,633 passed、4 failed、44 skipped，338.271 秒。4 个失败均在 OpenSSH temporary publication 的 socket 路径长度守卫，因任务私有 TMPDIR 过深触发。保留原失败，以更短的独立私有目录继续；新 0e3 head 仍须自己的完整 head/merge 两套门，不能继承旧 head 的部分通过结果。

新 0e3 首次短 /tmp 尝试已核定 head 与真实 merge，但在 git worktree 文件写入前置阶段失败，未开始 Rust 检查；原 helper 只保留 stderr 前 500 个字符，不能推断缺失的 errno 或称为 ENOSPC。后续使用 home 同文件系统上的独立短私有 TMPDIR，实际 ControlPath 最坏长度 85 bytes，未修改 90-byte 守卫。32 MiB 写入/fsync 预检通过，原失败夹具未改。该原 AI395 完整门随后在 all-feature nextest 的 1,800.013 秒命令期限结束：可观察到 2,615 PASS、两个 SSH post-exec identity guard 失败，另有测试未完成；无完整 nextest summary，不能推称剩余项通过。no-default、release 和 merge 后续门未完成。

### 当前 Runtime 源码与完整门禁的剩余链

旧 0e3 的两次 GitHub exact-head all-feature 运行各为 2,641 PASS、44 skipped，之后被 REA source ledger 的旧 `native_observation.rs` 身份正确拒绝。新 0a894 通过原 generator 只更新这份 source mapping，所有非 source 内容、229 OPEN/0 QUALIFIED/37 interfaces 和未重新验证的原证据状态保持。29 个原控制、mapping check 与预期非合格 parity 输出通过；GitHub Repository Hygiene 已完整成功。新 0a894 的 exact-head 与真实 prospective-merge 两套完整 Rust 门现均成功。每套 all-features 为 2,641 PASS / 44 skipped，no-default 为 2,600 PASS / 32 skipped；fmt、双配置 check/clippy、release 和后续恢复/安全控制均完成。实际 merge 是 `13d9a033f612c28fe17f9b70b97c2edcd3ecc838`。这是真实原提交资格，不继承为后续 55ad SSH 修复或 9e13 原生候选的 PASS。见[完整原门记录](evidence/hia-architecture-audit-20261204/runtime-0a-complete-ci.json)。

对 AI395 SSH 失败另做固定四 case 因果实验：原未插桩 file pool 通过、many-hosts 原 case 仍失败；两份 strace case 都通过。插桩改变了时序，因此两份 passing trace 不能解释原失败的 errno。随后固定八对 baseline/仅错误诊断的实验已完整完成：两组各六次通过、两次失败。两份实际 diagnostic 失败均持有 pidfd，原 `/proc/<pid>/exe` metadata 返回 ENOENT(2)，紧接着的原 try_wait 尚非终态；最后 identity 为空、proof=false。它直接捕获了身份读取消失与退出可回收状态之间的观察窗口，具体内核 teardown 阶段仍是推断。原 proof 条件和清理逻辑未变，未增加次数挑选成功；后续修复须等该原 owned Child 的真实终态，不能把 ENOENT 当活进程身份。见[固定原实验](evidence/hia-architecture-audit-20261204/runtime-ssh-exit-window-original.json)。

原 ec98、a911 的后续 installed campaign 也已准确定位：两者在 public distribution cold 分别于 180.001453250 与 180.007173064 秒到期，cleanup 均完整/ECHILD，尚未进入 MCP。这是与早先 fresh campaign“安装已过、首次 discovery accepted 卡住”不同的原失败，不能相互替代解释。

新 R tuple 已先形成真实不可变 Git object `4f73b6393b2ef9b691883f2b83d7fe01c5e151b9`，sole parent 是 a911；两份 selector 完整字节绑定实际 F″/D″；该对象形成时未移动 branch 或 release alias。新的严格逆关系必须先把这整对 selector 恢复到精确 a911 前像，再经过原六文件和五文件 frozen 关系。当前协调器新增源码验收逻辑后，历史构建入口仍须拿到完整原 57,999-byte owner；修复只在历史执行副本中恢复这份固定原件，并逐字节核对双方六个进程管理定义一致，当前协调器保持原状。新旧整对源码、目录成员、模式、hardlink/symlink、终末替换与混合 profile 的控制正在整合。已有新 tuple 24/24 通过；第一轮完整 97 控制中的两个缓存正对照被外层 PYTHONPYCACHEPREFIX 设置扰动，原失败保留。仅移除外层脚本的该变量后，原源码、测试及守卫字节不变，完整 **97/97 PASS**，实际 6.391 秒；全部 proposed 源文件的终末完整读回相等。见[源码关系控制](evidence/hia-architecture-audit-20261204/runtime-native-tuple-input-controls.json)。完整 source/transport/partition 与新 commit CI 仍需各自验收；不能将 source-only 映射 PASS 记为已安装 Runtime PASS。

发布前对新 Runtime 对象 `2f3f361f1acacf928b8b17d3096c39649354dd98` 的独立复审又发现真实来源问题：archive sparse checkout 漏掉旧 owner fixture；三组旧测试直接读取当前 owner，但旧 consumer 严格绑定的是原 57,999-byte 输入。修复分成实际 workflow-only 对象 `727d0270c546e9d3b3107d4c943b4f8ecc6e040c` 和合并源码对象 `e54adf527f161f24d2a6e5a210d5fb9543f79d2e`：完整复制已检出的来源，只有旧测试副本中的 owner 恢复原件，其他源码与原断言不变；新工作流的完整正逆关系再进入原冻结逆关系。精确 e54 上的原 archive 九组、176 项全部通过，clone/checkout/完整旧 owner 副本与末次源码回读合计 133.566606301 秒，在原 300 秒限内。另五个原命令均 exit 0：prepare 120、tuple 24、workflow 13、transport 16、bootstrap 25；prepare 已通过 `load_tests` 包含 tuple/workflow，去重后另有 161 项控制。外层原 b0f4 仍保留 FAIL，因为其计数预期错写为 83，并曾将历史输入目录传给要求执行资格目录的 identity。

随后独立 b17a 使用正式 `materialize` 入口，正确生成执行资格目录，再通过当前及保留历史 partition 的两套 identity；总计 774.444193329 秒，在原 prepare 900 秒内。完整 29,889 个源文件、模式及原失败证据末次回读不变，ECHILD、零遗留，未重跑上述 161 项控制。两次运行及完整原 materialize 收据见[源码验收记录](evidence/hia-architecture-audit-20261204/runtime-e54-source-readback.json)。

这套来源修复与在 native 自有 pool 上移植的 SSH 修复已合为 `9e13ee817116668ecc5b6118bee7813ee188e78b`，tree `6c058e0af74edf843b44b741e9269ad5303d8e0d`，发布到 [Runtime #382](https://github.com/TrillionniumFoundation/hepta-runtime/pull/382)。只替换 native pool 的两个已审块，保留其原 `ObservationInput`、`capture_native`、`capture_input` 和 `write_to`；最终四个新文件全部从 GitHub 独立读回相等。实际 PR merge `55b8936871a509ec6383b60eec825f4fa106cc82` 的 tree 与 head 相同。新 archive、PR historical custody、Hygiene 已有各自 CI 成功；完整 Rust、native build、common integration 与 installed campaign 仍沿原新任务验收。release alias 未移动，生产未激活，原 af87/b050 UNKNOWN 未重放。

SSH 退出窗口的三文件修复也已完成源码复审：只有精确 `/proc/<pid>/exe` metadata 的 ENOENT 带有专用类型，且必须持有原 owned Child 与 pidfd，才会在原 deadline/cancel/stop 下等待这个 Child 的实际终态；不会重读数字 PID 或凭缺失身份批准活进程。原 proof 条件、清理和旧 empty-argv helper 全字节保持，新添十个控制。原 A/B 启动 `ai395:1a242731839-e37d-b050` 状态不明，精确原目录只读查询无结果，故仍为 UNKNOWN，没有算作编译或测试通过。修复现已独立发布为 [Runtime #384](https://github.com/TrillionniumFoundation/hepta-runtime/pull/384)，head `55ad305e243b6addca01004eff86ecc04874f3ff`，sole parent 是 #380 的 0a894；保留原 #380 正在运行的完整 CI，不因移动同一分支而取消它。实际 REA 投影的 792,075-byte ledger 完整不变，373 项 mapped source 中没有这三个路径，229 OPEN/0 QUALIFIED 保持；这是静态来源控制，不能代替 Rust 门禁。新分支已进入自己的 head/预合并验证，完整资格仍待结果。见[已发布源码与原观察记录](evidence/hia-architecture-audit-20261204/runtime-ssh-exit-window-public-source.json)。

### 15:55 EST 后续：原始失败与新来源资格

URI #383 的原 c2100cf 与真实 a1e495 merge 已完成两套完整 Rust 门：每套 all-features 为 2,637 PASS / 44 skipped，no-default 为 2,596 PASS / 32 skipped，fmt/check/clippy/release 及后续控制均成功。[完整原记录](evidence/hia-architecture-audit-20261204/runtime-uri-383-complete-ci.json)保留全部步骤和原日志身份。这不自动证明新的 native 来源组合。

实际 9e 的 common cold 原运行已失败。完整 owner 回执与全部 30 份 journal 的只读核对表明，原内部 180 秒期限已耗尽；最后 original-chain 的 failure 74 也对应同一个绝对期限与 SIGTERM，不另列为编译逻辑错误。28 个完整 journal 节点域不能代替 60 阶段整体资格。另一条历史 native build 的目录 packer 被 SIGKILL，未产生输出；10.287 秒与原 CPU10 限制相符，但完整原因还需实际对照。新的单函数复制候选保留 23 段 SHA、原 loader、原限额和完整最终 ELF 身份。两项原失败与待验证改动见[完整后续记录](evidence/hia-architecture-audit-20261204/checkpoint-20261204-2055.md)。

URI 后继现固定为 `7ae9cb7ff5e653318040bdfb627b1533877fd775`，parent 为 9e，tree `1c927129ffca35fea5ee6b71eb3d220b536b60f3`。八个源码文件从 Git 完整回读相等，17 项独立来源控制已实际成功；另一个完整来源任务已通过 194 项控制，正常 materialize 仍继续。实际产品保存修正后的 URI 语义，历史关系只供旧来源比较；原 53 路径和六个执行定义保持。分支尚未移到该对象，新 Rust/native/installed 资格均不继承旧结果。


## 10. 下一步按什么标准关闭 blocker

| 优先级 / 项目 | 关闭条件 |
| --- | --- |
| P0：一个可发布 source/delivery/runtime 组合 | 新 F′/D′/R′ 的 commit/tree/catalog/worker/checker/binary 完整一致；禁止跨 run 拼接 |
| P0：原生完整 cold | 原 c379 fresh、F′、F″、D″ 均已有各自完整 cold PASS；所有原超时仍保留。未来新源码仍须自己的完整 seal/清理与独立回读，且在目标设备上有足够性能余量 |
| P0：完整安装与真实 MCP | 默认包与 reference=false 资格、已安装完整字节、十一工具、原 job 断连/重连、adopt/rollback/租约/重启通过 |
| P0：运行字节绑定 | 兼容路径修复并入目标发行；匿名 loader 新 source contract、完整构造/cold 和产品验收完成 |
| P0：严格安全入口 | 明确哪些 profile 强制独立 final-byte proof；不支持的程序拒绝进入该入口；proof/loaded bytes/lease 对同一 subject 绑定 |
| P1：证明覆盖 | 逐一扩展 calls、loops、借用/分配、FFI、资源与并发模型，分别建立实现对应；保持 unsupported 显式 |
| P1：Agent proof profile 接入 | 将已经实现的 validator/loader profiles 按明确 ABI 接入 discovery 和工具，并做真实协议与执行验收 |
| P1：宏观 NDU 价值 | 实际 Agent 轨迹、公平 ordinary control、独立结果判断、完整成本，证明有可重复净收益 |
| P1：性能与优化 | 有代表性的负载/平台矩阵，保留慢例、选路与安装成本；不把局部 microbench 当全局结论 |
| P1：跨平台发行 | Linux arm64、macOS、Android、iOS 各有完整后端/ABI/runtime/签名/安装矩阵和真实设备证据 |
| P2：维护和可解释性 | 文档版本与实际 discovery 一致；冻结历史与当前作者链清晰；一份可机读支持/证明/资格矩阵作为入口 |

“无条件绝对安全”和“所有程序必胜所有 C++/Rust”应保留为不成立的主张，不能通过把目标文字改小后声称原目标已经达到。可交付的严格保证必须写出规格、量化范围、前置条件和可信基础。

## 11. 记录纪律

- 已发布源码、单元/控制测试、实际 cold、已安装 MCP、生产激活是不同状态。
- PASS 必须属于准确的源码、输入、目标、原运行和完整字节。
- UNKNOWN 保留原任务身份；缺失或超时不自动变成“没有发生效果”。
- 没有把新的小时调度当作连续工作，也没有把后台作业或排队时长记成已经完成二十小时审计。
- 已完成的可复查修复和仍未关闭的项同时保留；不以审计报告或计划代替实际验收。

