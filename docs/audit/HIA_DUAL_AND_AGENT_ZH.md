# HIA 从源码到机器码的两仓复核

**HIA 能用自己的源码产生机器码并重建特定汇编器。** 它有自己的文本、类型、块参数、控制流、效果、数据表示和执行约定，属于带类型的抽象汇编语言，另有接近具体机器的显式寄存器计划。Agent 通过工具读取约定、提出新方案、解释反例并决定是否重新提案。执行这些步骤的 Agent 不属于语言语义。

**两项最重要的实测结果。** 第一，Linux 和 Apple Silicon 都能用 HIA 原文直接写出命令行工具，特定后端的自举链已能跨多代稳定复现。第二，Agent 能提交等长但速度不同的寄存器计划。Apple M5 上 16 个微基准的第二组 96 轮，显式调整后相对上版寄存器计划耗时为 0.863 倍，相对 Rust 和 C++ 分别为 1.002 和 0.998 倍。两项强对照的区间都包含 1。工作负载、硬件和测量方法见第 4 节。

**尚无全栈闭环、绝对安全、通用性能优势或任意手机兼容的证据。** 这四项需要分开验收。语言层能定义精确语义，汇编器能稳定发码，验证器可证明受限性质，Agent 可以用上下文选择计划。这些能力需要在同一份源码、目标和产物上衔接。

**Linux ARM64 已能在一个进程内用十一模块 HIA 原文重建五目标汇编器。** [从源码生成首代](../../experiments/hia_arm64_platform_boot)只需要 Python 标准库和固定源码。其后连续四代直接输出完整、相同的 ELF。Hepta 570 份及 Runtime 794 份完整输入合计生成 6,820 个可重定位对象。两个片段单独输入时应拒绝，组合后恢复两份已计数的原件。另在 Mac 本机复验了同一批对象。Hepta 与 Runtime 的生产工具、证明系统、设备 SDK 和服务仍有非 HIA 依赖。

两个仓库的工作分支已提供[八工具安装入口](../HIA_ARM64_AGENT.md)。用 `make arm64-agent` 构建，用 `make check-arm64-agent` 复验。另有[带诊断的九工具安装](https://github.com/TrillionniumFoundation/hepta-runtime/tree/da86e747b0e1949f5a41070f8aa4356d7b258b2b/experiments/hia_arm64_diagnostics)。要直接构建新命令，请使用同一 Hepta 版本下的 [Linux ARM64](../../experiments/hia_arm64_direct_cli) 或 [macOS](../../experiments/hia_darwin_cross_source) 路径。

使用 [HIA 自举包](../../experiments/hia_dual_rebuild) 和 [Agent 六目标验证](https://github.com/TrillionniumFoundation/hepta-runtime/tree/3c7f55c6dc461e97cf3a74c02103f30356383f25/experiments/hia_six_live) 可以分别试用，也可通过 [Runtime 十工具版](https://github.com/TrillionniumFoundation/hepta-runtime/tree/32f3d4fc2150720b228a407d10508690cf5b3e4e/experiments/hia_arm64_dual_corpus)从 Agent 调用原文汇编。新增构建目标可显式选用，现有默认安装和生产服务继续保留。前版报告的 [Android 真机证据](HIA_20261230_ZH.md) 已更正。

**前版复核范围**　[Hepta 36ce7a5](https://github.com/TrillionniumFoundation/Hepta/tree/36ce7a5d6833d1befeab5af523edd70cd2f9ea0e) 和 [Runtime ffb38f7](https://github.com/TrillionniumFoundation/hepta-runtime/tree/ffb38f7e67760c02616ca6d5880b9513a554f5c0) 的文件盘点固定在这两个提交。路径调用统计另计[后续 Linux 复验](https://github.com/TrillionniumFoundation/Hepta/actions/runs/52863810691/job/163651801979)。最新的 [Linux 双轮复验](https://github.com/TrillionniumFoundation/Hepta/actions/runs/52873818294/job/163685587361)在 788 条常规 Runtime 原件上确认 464 条非空输入或状态对照。余下 324 条分成 227 条输入读取和 97 条特殊接口。1,218 条 ARM64 三缓冲原件有 472 条做过实际调用，746 条待测。后者包括用户态模拟器调用。两个分母不同。

## 1　仓库覆盖与版本

下表固定为审计起点。后续提交按各节链接另列。Runtime 的非空路径分母只覆盖 27536d0 固定清单，后续为性能实验新增的汇编器源码单列，未作为新的业务正例。

[四棵 Git 树](trees.json)均逐文件读取内容，核对路径、文件模式、长度和 Git blob 身份，对 Python 逐份建立 AST。所有 Python 文件解析成功。两个工作分支增加的 HIA 文件都在 experiments，既有 HIA 文件保持原字节。文件数包含测试、资料和重复的实验版本，不能据此计算迁移完成率。

| 仓库版本 | 文件 | 读取字节 | .hepta 路径 / 不同内容 | Python / Rust |
| --- | ---: | ---: | ---: | ---: |
| [Hepta main](https://github.com/TrillionniumFoundation/Hepta/tree/809f3523b585a33f2229db941de052cce9b35be8) | 6,283 | 212,760,389 | 497 / 497 | 2,668 / 63 |
| [Hepta 工作分支](https://github.com/TrillionniumFoundation/Hepta/tree/91abfa71d5a5046958fc09f796f351652b27d77e) | 7,274 | 226,177,329 | 570 / 567 | 3,060 / 65 |
| [Runtime main](https://github.com/TrillionniumFoundation/hepta-runtime/tree/41091c355af0eb91dc3d9eff1bc72ef3944e4ac2) | 11,678 | 457,725,999 | 787 / 632 | 2,684 / 687 |
| [Runtime 工作分支](https://github.com/TrillionniumFoundation/hepta-runtime/tree/6ff33752e7392618563e74a912df353b02ddc3fc) | 12,120 | 465,167,614 | 791 / 636 | 2,833 / 700 |

Hepta 相对 main 新增 991 个路径，17 个同名文件不同。Runtime 新增 442 个路径，7 个同名文件不同，其中含云计算路由工具。两边均无仅存在于 main 的路径。Runtime 生产 src 下仍有 487 份 Rust。Hepta 包目录下有 331 份 Python。后续提交的证明、性能和 MCP 结果分别列出，不混入四个固定快照。

复验时 H 和 R 指上述对象可达的两个本地 Git 仓库。D 指包含本页的绝对目录。设备检查只读仓内历史记录，使用 CPython 3.12，不启动手机。

~~~bash
set -euo pipefail
python3.12 -IBS "$D/paired_trees.py" "$H" "$R" | cmp - "$D/trees.json"
W=$(mktemp -d)
git -C "$H" archive 91abfa71d5a5046958fc09f796f351652b27d77e | tar xf - -C "$W"
(cd "$W" && python3.12 -IBS "$D/android_archives.py") | cmp - "$D/android.json"
~~~

全量覆盖指 Git 文件、Python 语法树与指定 HIA 清单。语义检查另有明确的函数、平台、输入和证明范围。逐文件读取不能证明每一行代码正确。

### 后续增量核对

[增量复核](delta.json)沿用以上两份工作树的逐文件结果，按相同路径和 Git 对象继承未改文件。对每一个新增或变更路径读回原始字节，重算 Git 身份和清单摘要，对全部新增或变更的 Python 建立 AST。两棵树都没有删除原路径。可用 `python3.12 -ISB "$D/delta.py" "$H" "$R" | cmp - "$D/delta.json"` 复核，两仓需包含指定前后树和对应变更对象。

| 固定工作分支 | 全树文件 | 总字节 | 这次读取的路径 | 新检查的 Python | .hepta 路径 / 不同内容 |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Hepta c83ea71](https://github.com/TrillionniumFoundation/Hepta/tree/c83ea7136ea35aed83147aa7e57603551e82c21c) | 8,083 | 243,896,271 | 810 | 349 | 570 / 567 |
| [Runtime 32f3d4f](https://github.com/TrillionniumFoundation/hepta-runtime/tree/32f3d4fc2150720b228a407d10508690cf5b3e4e) | 12,496 | 484,140,191 | 376 | 104 | 796 / 641 |

Hepta 另有 56 份 `.hepta.inc`，其中 49 份来自本轮增量。部分自举源码还以受校验的差分存放，不计为独立应用。Runtime 的五份后增原文参加跨平台发码复验。下文 788 条非空输入的统计继续按原始普通入口清单计算。

### 直接命令和寄存器工具的固定版本

重新读回两个 main 的 Git 引用，仍与上表一致。在两份工作分支初始清单上再次按 Git 对象核对至以下提交。所有变化文件均重新读取，所有变化 Python 文本均解析成功。[增量结果](delta_tools.json)与[重建脚本](delta_tools.py)可用同一对本地仓库重放。

| 提交 | 全部文件 | 总字节 | 重新读取文件 | 重新解析 Python | .hepta / .hepta.inc | Python / Rust |
|---|---:|---:|---:|---:|---:|---:|
| [Hepta 85544a9](https://github.com/TrillionniumFoundation/Hepta/tree/85544a9b269f87ffb516fa649d65d4bd52b2ba4b) | 8,376 | 248,836,281 | 1,103 | 484 | 570 / 61 | 3,544 / 66 |
| [Runtime 3ebd02e](https://github.com/TrillionniumFoundation/hepta-runtime/tree/3ebd02e069ac06d25816b5ddb92c682eff596b53) | 12,584 | 485,171,774 | 464 | 136 | 796 / 0 | 2,969 / 705 |

```bash
python3.12 -ISB "$D/delta_tools.py" "$H" "$R" | cmp - "$D/delta_tools.json"
```

上表冻结于本文更新之前。Hepta 路径中 1,102 个新增，另 1 个为先前审计文档更新。Runtime 路径全部新增。Python 源码包括测试和复验工具。对 Python 标准库种子、动态工具结合、Lean 证明、模拟和实机分别记录，不能通过后缀数量推导自举比例。

### 新增来源复核

[外层输入清单](../../experiments/hia_fragments)另查 Hepta 76eadf4 的 22 份 HIA 片段、2 份寄存器计划，以及 Runtime 107d40e 自前批以来新加的 5 份 .hepta 和 5 份 .hia。两棵树分别有 7,476、12,407 份文件，.hepta 路径仍单独计作 570、796 份。新加的实验如下文单独记录。各数字只对固定快照成立。

- 7 条前缀必须拼接其他模块。对其中最长的 601,417 字节标量工具，原 ARM64 后端把形参编号与参数顺序绑定，遇到第二个参数 v124 即拒绝。[新版](../../experiments/hia_arm64_formals)按第一块读取槽号，7 条都能生成两种架构的独立 ELF。原 457 条、34 个组件、97 个内存探针的输出字节不变。补丁、三代重建、ABI 测试和 7 项主要 Lean 结论可复验。
- [两缓冲区工具](../../experiments/hia_two_buffer_objects)又使两个原本只到 Core 的 .hia 程序生成实际 ARM64 对象。两种 Linux 宿主运行同一份 HIA，90 份输入的对象相同。68 组固定输入与 88 个算术测试核对了参考值、VM 与 QEMU 下实际返回值或预期异常。此实验使用显式私有链接约定，不能直接替代生产 ABI。[Mac 复验](../../experiments/hia_darwin_two_buffers)还用 HIA 写出两个 Mach-O，将 Linux 异常路径改成 Darwin 硬件陷阱。68 个实机案例中 22 次成功，46 次正常返回非零并保持输出不变。

### 加入根目录构建和诊断后的复核

[复算程序](delta_agent.py)按 Git 对象身份复用前述内容，对变更后的文件重新读取并核对，新版本统计见[回执](delta_agent.json)。以下范围固定在加入通用寄存器证明之前。有绝对版本号的链接指向单独验证的实验节点。

| 本次固定版本 | 路径数 | 字节 | 相对最初工作树重读 | 重建 Python AST | .hepta 路径 / 去重 | .hepta.inc |
|---|---:|---:|---:|---:|---:|---:|
| [Hepta 27e00f3](https://github.com/TrillionniumFoundation/Hepta/tree/27e00f34106fe8e9ff2ddb1a0f391ac9092ae11f) | 8,634 | 253,562,503 | 1,364 | 593 | 570 / 567 | 63 |
| [Runtime da86e74](https://github.com/TrillionniumFoundation/hepta-runtime/tree/da86e747b0e1949f5a41070f8aa4356d7b258b2b) | 12,594 | 485,232,890 | 474 | 142 | 796 / 641 | 0 |

Hepta 相对 91abfa7 新增 1,360 个文件，修改 Makefile、README、支持清单和第一份审计文档。Runtime 相对 6ff3375 新增 474 个文件。此时两仓仍分别包含 66 和 705 个 Rust 文件、3,653 和 2,975 个 Python 文件。不能按后缀统计生产依赖是否可以移除。两仓主分支分别复核为 [809f352](https://github.com/TrillionniumFoundation/Hepta/tree/809f3523b585a33f2229db941de052cce9b35be8)、[41091c3](https://github.com/TrillionniumFoundation/hepta-runtime/tree/41091c355af0eb91dc3d9eff1bc72ef3944e4ac2)。工作分支结果与主分支分开报告。

本次在 [f827b59](https://github.com/TrillionniumFoundation/Hepta/tree/f827b59c110da74414270b731a45fd7ab15f88fc) 的干净目录执行默认检查、冷重放及固定核心自举，核对 2,204 个源条目和 11 件冷启动产物。可选的八工具安装在四个位置产生相同的 31 份文件清单，其中含带空格的路径。新入口没有更改默认工具选择。远端 CI 仍需按相同提交逐项确认。

### 多目标与 Agent 工具的增量复核

[完整树摘要和增量](delta_portable.json)以 [delta_agent.json](delta_agent.json) 两份固定提交为起点。用 Git 树重新枚举全部路径、模式、字节数和对象身份，逐个读回增量原文并解析其中 1,505 个 JSON 值。前一阶段已核对的未变对象按 Git 身份衔接。全树盘点不代表逐行证明所有实现。

| 固定版本 | 路径 | 字节 | 不同 blob | 新增 / 改动 / 删除 | 本段读回字节 |
|---|---:|---:|---:|---:|---:|
| Hepta 36ce7a5 | 8,744 | 255,192,580 | 8,511 | 110 / 1 / 0 | 1,677,654 |
| Runtime ffb38f7 | 12,753 | 486,081,072 | 11,267 | 159 / 0 / 0 | 848,182 |

可在两个含对应提交及基线的 Git 检出上运行 `node docs/audit/delta_portable.mjs "$H" "$R"`。[脚本](delta_portable.mjs)按路径排序复算清单与内容摘要。这里的记录由 GitHub 树、blob 和 V8 生成。唯一同名变化是本报告的较早修订。两仓现有完整 .hepta 文件分别为 570 份和 796 份，另有 65 份及 1 份 .hepta.inc。Python、Rust、JS、Lean、目标 SDK 以及测试依赖分布在不同环节，无法用文件占比估算自举完成度。

### 五代复现、带条件标志的后端及向量循环

本节更新到 [Hepta 68fb61a](https://github.com/TrillionniumFoundation/Hepta/tree/68fb61adf5de202ac3e450cc2e895e58d49d0e6c) 和 [Runtime 6235d07](https://github.com/TrillionniumFoundation/hepta-runtime/tree/6235d07a7ff33e9126add34fa73dde03d1a40e4b)。两棵 Git 树合计 21,740 个文件，742,859,399 字节。相对上一对固定提交逐件读取了 250 个新增或修改路径，合计 1,673,834 字节。原始文件盘点、结构检查和针对关键路径的动态复验分别记录。覆盖全部路径不表示证明全部代码的语义。

| 仓库 | 文件 | 字节 | .hepta 路径 / 原文 | .hepta.inc | Python | MJS | Rust | Lean |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Hepta | 8,823 | 255,740,966 | 570 / 567 | 65 | 3,727 | 19 | 66 | 74 |
| hepta-runtime | 12,917 | 487,118,433 | 796 / 641 | 4 | 2,984 | 191 | 706 | 1 |

[增量清单](delta_neon.json)和[复算程序](delta_neon.mjs)使用 `delta_portable.json` 为基准。在有两个版本 Git 对象的工作树执行 `node docs/audit/delta_neon.mjs "$H" "$R"`。工具重建树列表，检查新增与修改路径的 Git 标识、长度、UTF-8 和结构化记录，记录排序后内容及目录的摘要。它不会联网拉取缺少的历史。

[第一次五代全件复现](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/52871006449/job/163676161405)用 Linux ARM64 原生汇编器处理 570 份 Hepta 应用原文和 11 个工具模块。每代在五个目标分别生成 2,905 件，后四代对首代逐件核对 11,620 件，合计检查 14,525 张符号表。自编模块再核对 55 份正文。该步骤运行的是工具，未运行全部生成的应用。

专用 CLI 修复了启动段把两个容量都设成 4 MiB、而入口各要求恰为 1 MiB 的问题。[HIA 原文修订](https://github.com/TrillionniumFoundation/hepta-runtime/tree/6235d07a7ff33e9126add34fa73dde03d1a40e4b/experiments/hia_flag_native)保留原有入口检查，旧镜像与新镜像的两个指令各变化一个字节。平台的 11 模块自举和此独立命令分开验收。[原生作业](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/52875685679/job/163691768535)检查了三次后续自编、诊断器、发码器、前端、Core 验证器和绑定工具。带标志的寄存器计划获 165 个诊断、141 份对象和 44 个拒绝。

[七目标计划汇编器](https://github.com/TrillionniumFoundation/hepta-runtime/tree/6235d07a7ff33e9126add34fa73dde03d1a40e4b/experiments/hia_call_bootstrap)用 HIA 处理目标分派、操作数、指令和对象封装。三组函数、两种计划、七个目标产生 42 个组合，分体与合体命令共 84 次输出逐字节相符，另有 161 次预期拒绝。它的输入是寄存器计划和目标名。Agent 仍要完成从应用原文到意图与约束的提取。独立 [MCP 复验](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/52871006478/job/163676161358)通过 stdio 往返核对工具发现、上下文绑定、反例、显式选择与恢复。三组函数在共享表达式计划下正文缩到 112 字节，显式计划共 60 字节。对同样两组计划，[Linux x64](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/52871006442/job/163676161247)、[Linux ARM64](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/52871006442/job/163676161265)、[Windows x64](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/52871006442/job/163676161396)及 [Windows ARM64](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/52871006442/job/163676161388)各完成 393,216 次跨函数用例调用。

[带标志的五个标量函数](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/52871006415/job/163676160663)有位向量返回值与终止界检查，Lean 证明了相应模型的帧性质。[Linux ARM64 首轮样本](https://github.com/TrillionniumFoundation/hepta-runtime/tree/6235d07a7ff33e9126add34fa73dde03d1a40e4b/experiments/hia_flag_timing/36cec259)来自[这次实测](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/52871006415/job/163677373876)。2,170 个计时样本中，四条独立计算链的五个逐对耗时比中位数分别为 0.938、0.965、0.894、0.739、0.716，分母是同轮 Rust 和 C++ 较快者。单链的 exchange 和 z 分别约为 1.372 和 1.250。旧批处理为较快者的 2.58 到 3.94 倍。应当让 Agent 看到布局、依赖、目标和成本，不能把任何模式的优势推至另一个模式。

[新 HIAVEC01 计划](https://github.com/TrillionniumFoundation/hepta-runtime/tree/6235d07a7ff33e9126add34fa73dde03d1a40e4b/experiments/hia_arm64_neon)直接描述可用的向量寄存器、比较、选择、移位与算术。HIA 生成含四行主循环和逐行尾部的 ELF。原生工具通过长度 77,425 字节的 Core 验证，五件输出匹配固定对象。五件正文又与 GNU as 一致。[Z3 作业](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/52875685806/job/163691768133)核对两段各自的逐通道返回值、分支位置、装卸宽度、索引不变量和下降量。其前提包括所有有效列具有 n 个元素、输出不重叠、地址可表示、调用期间内存有效。[首次三方计时](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/52875685806/job/163696389229)因 Rust 的 exchange 没有生成向量操作而在计时前停止。此轮没有可用的 NEON 胜率。

## 2　自举与直接发码

| 问题 | 本次结果 | 剩余边界 |
| --- | --- | --- |
| 是否直接发机器码 | [HIA 编码器与静态链接器](../../experiments/hia_dual_rebuild)能产生裸机器码、可重定位对象和指定静态 ELF。正常使用无需外部 C 编译器、汇编器、LLVM 或模型。 | SSA、类型与块仍要经过确定性校验、降级和布局。可重定位对象需要最终链接和正确调用方。 |
| 能否自己写后端 | Linux x86-64 的 hia 用 18 段 HIA 重建自身，另用 16 段 HIA 重建 hia-cross。三代逐字节相同。各改一个常量，两个 ELF 各改变预定一字节。 | [无旧二进制冷启动](../../experiments/hia_source_bootstrap)仍借助受限模型和宿主工具。源生成、通用验证、测试、SDK、Runtime 等没有全部由 HIA 接管。 |
| 原件是否可组装 | [实测](../../experiments/hia_dual_rebuild/corpus.sha256)覆盖 Hepta 570 条原文路径和 481 份短写，Runtime 789 条完整程序和 785 份短写。另两条是片段，作为独立输入正确拒绝。 | 依赖明确选择入口和 ABI。Hepta 有 56 份 JSON。Runtime 有 2 份宽标量、1 份研究浮点。不能把这些计成同一配置通吃。 |
| 是否能实际执行 | [Runtime 第一批](../../experiments/hia_runtime_entries)分类 792 个入口，直接测 54 个路径、57 个入口。另有 104 个原件及机器码同时吻合历史记录。[增量对照](../../experiments/hia_runtime_entry_batch)再测 630 个常规完整路径及 1 个 HBF1 研究入口。 | 788 个常规完整路径已有固定输入对照。首批 75 个、本批新增 46 个有非空正例，当时有 667 个缺少这类检查。四个带 selfhost_elf 名称的对象实际为 ET_REL，要按头和符号处理。 |

增量对照中 1,371 次普通调用与 VM 核对了 182,073,333 字节。单看空输入和 `{}`，624 对里只有 35 对的返回值、输出或工作区发生变化。应通过真实请求、状态迁移或独立语义判据区分正常结果、等待和拒绝。HBF1 独立运行了 7 个正例与 13 个拒绝例，未计入普通 Core。

[第三批](../../experiments/hia_runtime_business_examples)又在 126 条路径上验证了非空报文或状态。288 次原生与参考端对照包含 68 次预期拒绝或容量控制。两轮记录一致。**截至这三批，固定的 788 份常规完整路径中，247 份有非空正例，541 份仍缺。** 46 份打包或链接用例只检查字节，28 份移交只检查状态。两份来源映射在默认 1 MiB 堆下停机，离线分别在 3 MiB 与 2 MiB 限额下通过，未改生产配置。

[纯文本处理](../../experiments/hia_runtime_text_entries)以独立判据再补 18 路径，比较了 8,356,320 字节。与已发布的 126 路按路径和摘要去重后，18 路均可计入。[数组与匹配](../../experiments/hia_runtime_array_entries)另增 7 条，依赖用的表生成器不重复记入。9 个固定表达式另有自动机状态集合对照，90 次匹配中 30 次命中。[批量编辑](../../experiments/hia_runtime_batch_text)、[数据与消息](../../experiments/hia_runtime_data_forms)、[Bellman 计算](../../experiments/hia_runtime_vectors)和[输入规范化](../../experiments/hia_bellman_input)再补 4、5、9、4 条。公开 JSON 需先交给现有 HIA 模块规范化，私有报文采用规范字节。**截至这些批次，788 条常规完整路径有 294 条非空正例，仍缺 494 条。** 正例均有明确输入、ABI 和预算，不代表线上验收。

[内存读写](../../experiments/hia_runtime_memory_io)、[多项转码](../../experiments/hia_runtime_multi_read)与[文本、二进制分片](../../experiments/hia_runtime_view_frames)将累计非空正例推进到 305/788。按有意义请求帧与确定输出计数。656 是专门保留的旧版对照，只能以空正文产生完整 JSON。非零正文时旧版占用保留字段，编码器拒绝。649 的两组非空正文通过。单独替换编码请求后的对照未当作旧版直接成功。[兼容补丁](../../experiments/hia_multi_read_compat)只修改旧版副本的一处赋值，四组非空正文与 649 全部交接和工作区一致。生成器已经包含修正，无须覆盖原始历史样本。[渲染与协议版本](../../experiments/hia_runtime_render_schema)又补三项，达到 308/788。

[配置回放](../../experiments/hia_runtime_profile_replay)、[报文族](../../experiments/hia_runtime_frame_families)、[记录流](../../experiments/hia_runtime_record_streams)、[字段](../../experiments/hia_runtime_fields)、[封装](../../experiments/hia_runtime_envelopes)合计新增 65 条。[分窗回放](../../experiments/hia_runtime_window_replay)补第 640 项。[投影](../../experiments/hia_runtime_projections)、[数据链](../../experiments/hia_runtime_data_chains)和[纯内存样本](../../experiments/hia_runtime_pure_catalog)另补 15 条。[源映射报告](../../experiments/hia_runtime_pure_frames)和[三种文本适配器](../../experiments/hia_runtime_typed_text)再补 4 条。到这批为止，393/788 有非空正例，[剩余 395 条](../../experiments/hia_runtime_typed_text/remaining.jsonl)。合成交接中仅计完成的正文，不把依赖、等待、扩容、失败和恢复步骤重复计为正例。

接续上述 393 条，新增三组复验。

| 固定 Runtime 普通入口 | 增量 | 累计有非空正例 | 剩余 |
|---|---:|---:|---:|
| [协议组](../../experiments/hia_runtime_protocol_groups)与[打包回放](../../experiments/hia_runtime_bundle_replay) | 8 | 401 | 387 |
| [词法](../../experiments/hia_runtime_lexical_metadata)、[符号](../../experiments/hia_runtime_symbol_sets)、[十六进制分窗](../../experiments/hia_runtime_hex_frames)、[字段](../../experiments/hia_runtime_bundle_fields)、[父子交接](../../experiments/hia_runtime_body_envelope)、[数组](../../experiments/hia_runtime_binary_arrays) | 17 | 418 | 370 |
| [计划](../../experiments/hia_runtime_plan_envelope)、[Bellman](../../experiments/hia_runtime_arithmetic)、[变长文本](../../experiments/hia_runtime_pure_text)、[替换和回读](../../experiments/hia_runtime_edit_body) | 5 | 423 | 365 |
| [逐行投影](../../experiments/hia_runtime_line_projection)、[字节视图](../../experiments/hia_runtime_byte_views)、[批处理](../../experiments/hia_runtime_batch_body)、[协议帧](../../experiments/hia_runtime_protocol_frames)、[标签](../../experiments/hia_runtime_label_sources) | 8 | 431 | 357 |
| [合成请求](../../experiments/hia_runtime_composed_arrays)、[扩展数组](../../experiments/hia_runtime_further_arrays)、[内存树](../../experiments/hia_runtime_memory_tree)、[文档数组](../../experiments/hia_runtime_document_arrays) | 6 | 437 | 351 |
| [大数组](../../experiments/hia_runtime_large_arrays)与[大格式](../../experiments/hia_runtime_large_formats) | 5 | 442 | 346 |
| [正则和数组](../../experiments/hia_runtime_regex_arrays) | 2 | 444 | 344 |
| [大型目录](../../experiments/hia_runtime_large_catalog) | 1 | 445 | 343 |
| [内存和打包](../../experiments/hia_runtime_memory_packing) | 7 | 452 | 336 |
| [两条 JSON 投影](../../experiments/hia_runtime_linux_replay) | 2 | 454 | 334 |

[剩余清单](../../experiments/hia_runtime_linux_replay/remaining.jsonl)可用[累计复核](../../experiments/hia_runtime_linux_replay/review.py)从固定的原始清单重算。非空正例包括使用合成内存应答完成的调用。不能据此判定网络传输、外部事务、撤销、持久化或设备服务已完成。上述统计与 ARM64 三缓冲入口的 472 条覆盖有交集，分母和通过条件也不同，不相加。

在 452 条的阶段，除最初的 121 条外，新增部分为 331 条业务或状态路径、266 份不同原文和 265 份机器码，含历史测试。最后七条的 63 次合成调用两轮逐字节一致，每轮比较 30,797,716 字节，覆盖输入、输出、工作区和边界。对应 [V8 数据](https://github.com/TrillionniumFoundation/hepta-runtime/tree/ffb38f7e67760c02616ca6d5880b9513a554f5c0/experiments/hia_arm64_portable_inputs)单列，未重复累计。

[逐路径分析](../../experiments/hia_runtime_input_scope)将这一步剩余的 336 条归并为 287 份不同原文。334 条是三缓冲接口，239 条有静态读取输入字节的路径，2 条只读长度，93 条没有找到读取首个缓冲区的路径。另外两条是无参和宽整数。因而仅向每一项传非空数据会误报进度。对无读取路径须核对可变状态、输出与拒绝行为，另列无输入契约。185 条路径名属于宿主相关模块，是否真要访问外设必须逐个看语义。[两套 JSON 投影](https://github.com/TrillionniumFoundation/hepta-runtime/tree/ffb38f7e67760c02616ca6d5880b9513a554f5c0/experiments/hia_portable_projection)已核对 12 对正文和 58 次解释调用，[Linux 原生两轮](../../experiments/hia_runtime_linux_replay/summary.json)分别执行 146 次，每轮比较 2,723,665,405 字节。791 条原始账本及前一批打包结果与历史摘要相符。新计入 529 和 535，其他仅为依赖、对照或拒绝。累计增量按路径、不同原文、不同机器码分别为 333、268、267。

[Linux 增量实跑](https://github.com/TrillionniumFoundation/Hepta/actions/runs/52873818294/job/163685587361)在原有样本上追加五批。每批执行两次，重建前序输入和摘要。下表的调用数包含依赖和拒绝。仅在原路径有新的非空输入或状态对照时递增。

| 增量 | 每轮调用 | 新增路径 | 累计 | 余项 |
| --- | ---: | ---: | ---: | ---: |
| [文本分页](../../experiments/hia_runtime_text_pages/summary.json) | 51 | 3 | 457 | 331 |
| [行编解码](../../experiments/hia_runtime_row_codec/summary.json) | 61 | 2 | 459 | 329 |
| [记录视图](../../experiments/hia_runtime_record_view/summary.json) | 60 | 3 | 462 | 326 |
| [目录回读](../../experiments/hia_runtime_catalog_readback/summary.json) | 23 | 1 | 463 | 325 |
| [存储编解码](../../experiments/hia_runtime_storage_codec/summary.json) | 30 | 1 | 464 | 324 |

原有 121 条和增量 343 条组成 464 条。后一部分为 278 份不同原文、277 份不同机器码。[剩余清单](../../experiments/hia_runtime_storage_codec/remaining.jsonl)的 324 条里，227 条静态读取输入字节。其余 97 条共 60 份不同源码，单列[固定 ABI 验证](../../experiments/hia_runtime_abi_scope/summary.json)。每轮 483 次调用，其中 463 次针对 93 个状态接口，得到 365 次状态见证。另有 12 次长度接口、2 次无参及 6 次宽整数调用。每轮检查 601,861,713 字节，10 组改错控制生效。97 条均未重复计入非空正例，固定输入没有触发宿主动作。

### 新增的后端和原件调用

- [Linux ARM64 命令](../../experiments/hia_arm64_direct_cli)从旧 HIA 工具重建新版并对照独立冷启动。装入十一模块 HIA 源码之后，HIA 自己生成 Linux 命令行程序和入口绑定器。首代以前仍需种子。独立生成命令、生成五目标对象与自举是三项不同的验收。
- [Apple Silicon 四代冷启动](../../experiments/hia_darwin_targets_cold)、[命令和显式绑定](../../experiments/hia_darwin_command_bind)以及[六目标工具](../../experiments/hia_darwin_cross_source)从原文重建主程序。四代分别构建自身和跨目标工具，未签名字节稳定。28 个变体与独立结果一致，另测 9 个拒绝。原生管道复验 412 条 MCP 请求与 779 个工具请求和响应摘要。系统本地临时签名、加载器、libSystem 和人工入口仍在依赖内。
- [双模块一次构建](../../experiments/hia_arm64_module_fusion)用一个 HIA 入口解析、发码并静态链接两份有关联的模块，得到 4096 字节的 Linux x86-64 静态 ELF。[带借用形参的五组](../../experiments/hia_arm64_borrowed_fusion)各产生带描述符的 4352 字节映像。20 个正例及 20 个拒绝比较 1,006,678,023 字节。上述结果只读回字节。派生代码含尾调用改循环与实验内存布局调整，不增加原件计数。默认版对这些较大输入仍会拒绝。
- Linux ARM64 的 1218 条三缓冲入口已能绑定。[首批](../../experiments/hia_arm64_entry_calls)、[扩大调用](../../experiments/hia_arm64_entry_batch)、[跨模块组](../../experiments/hia_arm64_link_calls)、[状态和发码路径](../../experiments/hia_arm64_machine_calls)、[语言处理](../../experiments/hia_arm64_language_calls)当时累计 440 条，391 份不同对象，2252 次调用，含预期拒绝与阶段结果。另 778 条仍缺这一级调用证据。不能拿同一个字节对象替代不同的原件调用。

[Darwin Core 往返](../../experiments/hia_darwin_core_roundtrip)补充了另一个关键条件。原先六个命令的文本和直接 JSON 经五个目标发码出现 15 个拒绝与 15 个字节差异。现在显式选择新入口，规范 Core 先往返核验再走同一套文本发码。30 对对象均相同，另有 18 个不合约定的例子被拒绝。三个小算例的 15 段、240 个指令字与 Lean 表匹配，证明覆盖给定模型中的任意输入高半字、返回寄存器、栈、帧指针和链接寄存器恢复。该范围不涵盖一般程序，1 MiB Core 预算也不足以覆盖全部自举模块。

相同输入得到相同输出可以证实重建稳定。要减少对编译器的信任，还需独立的源码语义、异源冷启动、最终字节读回和性质验证。

### 同一流程的实际进展

[六目标镜像](../../experiments/hia_darwin_self_cross)从 19 个 HIA 模块继续自举。[21 模块镜像](../../experiments/hia_darwin_agent_image)把跨目标分派、前端、移动寄存器发码、Windows 结构核对四个角色合到同一 Mac 原生程序。四代重建稳定，合并前后签名文件总量从 9,431,360 变为 6,864,048 字节，412 个协议请求涉及 779 次角色调用。种子、签名和宿主协议仍存在。[Core 扩容](../../experiments/hia_darwin_wide_core)验证 28 份先前受限的输入。[反向转换](../../experiments/hia_darwin_lift_core)处理 56 份已登记 JSON。34 份逐字节往返，17 份需区分版本，5 份先降成原语。转换后核对 280 个目标对象。不能把这 56 份全算作无损 JSON 编辑。

- [Win64 对象写入](../../experiments/hia_arm64_coff_calls)由 Linux ARM64 原件将 13 对 v1/v2 拼写转为同一份 Core，并选取实际对象写入器。另有[ARM64 ELF 写入](../../experiments/hia_arm64_elf_calls)、[整段映像合并](../../experiments/hia_arm64_elf_fusion)和[可重定位对象合并](../../experiments/hia_arm64_object_fusion)。最后一组把前端、降级、指令和目标对象生成合并进一份 HIA，实现受限标量子集内的直接调用。构建时存在显式的去冗余和局部计算改写。没有证据表明汇编器能全程序自动找到最优方案。
- [正则原件](../../experiments/hia_arm64_regex_calls)和[控制器](../../experiments/hia_arm64_regex_controller)参与的后续工作将三缓冲原件扩到 452 条。[复合构造](../../experiments/hia_arm64_composite_calls)另有 10 份原件，188 次实际调用，逐次比较状态和完整帧。至此为 462/1,218 条路径、413 种 Linux 对象，余 756 条尚缺该级调用。没有因工具合并而多计。部分测试用 336 MiB 专用调用者和提高的离线步数上限，生产服务的资源保证仍需单独检验。

[四模块工作区](../../experiments/hia_arm64_workspace_calls)新增 7 条原件入口，去重后为 469/1,218 条路径、420 种 Linux 对象，仍有 749 条待实调。13 个工具在 Linux ARM64 用户态模拟器中对照 51 次，其中 7 次按预期拒绝。两份仅常数不同的程序分别经三种路径在五目标上发码，三个结果在同一程序、同一目标下逐字节一致。独立指令核对使用 LLVM 工具，运行后端由 HIA 完成。历史封装有一次采用 58,312,064 步的离线限额，实际 22,471,365 步，无法按默认 300 万步复现。

[22 模块 Mac 命令](../../experiments/hia_darwin_mcp_router)进一步把请求的首阶段路由移到原生 HIA。412 条请求中，397 条完成查询、Core、发码或成对比较，9 条由路由器拒绝、2 条由第一阶段模块拒绝、4 条由后续核对拒绝。Python 仍负责标准流、状态、成功响应序列化、摘要和部分后续核对。此处有四代镜像重建和逐帧证据，没有执行所提交的候选。

[JSON 和双段打包](../../experiments/hia_arm64_wire_calls)在 QEMU 中新增 h350、h351、h352，按源路径计达到 472/1,218，去重后 422 份 Linux 对象。872 次非空交换含 856 次 JSON 状态交换和 6 次预期拒绝。h352 和已测的 h456 具有相同的 ELF 字节。

### 哪一层已经能写自己

- [自举复现](https://github.com/TrillionniumFoundation/hepta-runtime/tree/ffb38f7e67760c02616ca6d5880b9513a554f5c0/experiments/hia_portable_bootstrap)在干净的解释环境中用 HIA 工具产生 Linux ARM64 编译器镜像。[CLI 原生复验](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/52859910219/job/163638485348)从 V8 产生的首代启动，后续四次都是上代工具读入自己的 HIA 原文。五代 ELF 均为 327,680 字节，逐字节相等。首代引导、可执行文件格式、加载器和运行环境仍需单独说明。
- [完整前端回译](https://github.com/TrillionniumFoundation/hepta-runtime/tree/ffb38f7e67760c02616ca6d5880b9513a554f5c0/experiments/hia_portable_full_core)在 V8 内由 h201 读取自身 225,810 字节原文，生成 565,947 字节 Core，再由 h202 一次还原原文。此处需要 514,038,834 个解释步，用的是 6 亿步离线预算。工作区解释、装载和核对仍由 JS 完成。字节不动点不能独立证明源码语义或所有 Core 操作正确。
- [Darwin 单进程会话](../../experiments/hia_darwin_mcp_session)把分帧器加入此前的 22 个 HIA 模块。五种分块方式各生成相同的 418 个描述符。该条记录止于模型验证。把多个工具编进同一进程、重建自己的编译器、脱离宿主实现整套服务是三个不同的验收条件。

## 3　Agent 应在哪里接入

已安装的 HeptaRuntime Agent 服务和工作分支的 stdio 实验有不同的能力。2026 年 12 月 30 日实际读回的服务目录摘要是 `e2f7a2377812edd8fe500e27da70aa702ca5be16fe9510f7feb405b6e5ec84a9`。发现请求的语言目录项为 v8。完整清单声明支持 hia-asm.v1、hia-asm.v2、Core JSON，汇编前端相应的 Core 版本为 v6 至 v9。由 Python 托管的服务选择 hia-direct、Linux x86-64、对象与共享库。常规证明和无环标量调用的证明配置分开，不能把工作分支的 ARM64 测试写成该服务已部署的能力。

在已安装工具上，使用两个 u32 参数验证回绕算术 `(3x+5)+(3y+5)` 与 `3(x+y)+10`。不保留返回值名时结构检查为 unknown，按原件命名后返回 proved，改成加 11 时返回 refuted。两版代码均使用 hia-direct，链接共享 ELF，未使用 LLVM 发码或外部汇编器。编码核验与独立机器语义核验通过。以整体共享库大小为目标时两者都是 13,712 字节，完整工作负载评估结果 unchanged，未采用。这个例子表明验证前提和优化目标都应在开始改写时交给 Agent。

[HIA 返回值对齐工具](../../experiments/hia_return_binding)显式保留最后一个标量返回名，验证了 49 种命名组合和 10 项拒绝控制。四条 Lean 命题涉及回绕算术等价、实例、错误常量反例和长度界。对齐后的提案仍需重新做 Core 准入与等价验证。

建议通过 Runtime 的 stdio MCP 暴露可检查的编程接口。Agent 看到所选目标、调用约定、源码、指令规范和测量预算后，提交一份显式文本计划。确定性工具执行组装和核验，只有核验通过并满足指定目标才返回候选。保留原件、输入身份、目标与回执，允许用同一条件重放。无需把大模型放进每次应用调用。

- 新 Agent 可先用 [教学入口](https://github.com/TrillionniumFoundation/hepta-runtime/tree/875974056bf4ea2d3e9f65d3303080a8fa426e47/experiments/hia_teach_mcp)或 [HIA 原生查询](../../experiments/hia_native_help) 获取可直接运行的 v2 示例、54 份操作码契约和拼写建议。
- [现场验证](https://github.com/TrillionniumFoundation/hepta-runtime/tree/5d9443a68b46ecbd4d887ae0226c69bcb6ac5010/experiments/hia_live_mcp)接受账本外的 HIA 和 HIAREG01。当前可验证最多 6 个参数的单个无效果 u32 导出函数。验证覆盖 Core、显式计划、普通发码和寄存器发码的返回值。Linux x86-64、Linux ARM64 和 Windows x64 都要核对 HIA 结构回执。两个 Z3 版本对同批原件给出一致的决策与对象身份。
- [六目标扩展](https://github.com/TrillionniumFoundation/hepta-runtime/tree/3c7f55c6dc461e97cf3a74c02103f30356383f25/experiments/hia_six_live)用 33 组已有提案完成 198 次对照，186 次满足缩小条件。六个目标的错误方案都给出反例，修正后重提通过。另有 48 个新常量与六次无求解器回退。对象内容和平台信息由验证进程独立核对。
- 同一份 3a+b 和三个显式计划，x86-64 两个目标选加法版本，95 字节降至 9 字节。四个 ARM64 目标选乘法版本，68 字节降至 20 字节，加法版本为 24 字节。调高节省阈值时原件保持不变。比较的是指令长度。
- [跨函数实验](https://github.com/TrillionniumFoundation/hepta-runtime/tree/6ff33752e7392618563e74a912df353b02ddc3fc/experiments/hia_interprocedural_inventory)覆盖已有纯标量调用链。[有副作用的提案](https://github.com/TrillionniumFoundation/hepta-runtime/tree/6ff33752e7392618563e74a912df353b02ddc3fc/experiments/hia_effect_call_plans)只处理部分调用、读写和分支。未知调用或副作用不应被自动删除。尚无通用全程序优化器，也未证明陌生模型能持续找到更快的程序。

- [跨函数入口验证](https://github.com/TrillionniumFoundation/hepta-runtime/tree/107d40e34acf546bd0f6a9e6d5d83f2cd5d384b8/experiments/hia_global_returns)已能核对一整个受限纯调用图和消去调用后的提案。10 份输入在六目标上选择 48 份寄存器计划，保留 12 份无参数 flow。10 个错误提案以反例重放。双调用提案另测 Linux x86-64 和 QEMU ARM64 各 65,536 对参数。顶层反例的 expected 表示原始调用图。MCP 的 core_vs_proposal 回执采用相反方向，observed 是 Core，expected 是计划。
- [Mac 本地 MCP](../../experiments/hia_darwin_syntax)用 Apple Silicon 实际运行 412 条请求。语法、前端、对象和检查回执可在 Mac 复现。[独立等价核对](../../experiments/hia_darwin_equiv)中，24 份固定程序在六目标上的 144 个基线均符合原返回值。156 份寄存器候选有 144 个等价、12 个反例。Mac 本地的有限表达式化简与 Linux 的 Z3 复核一致。此证明入口只适合已经覆盖的程序形状，普通语法工具不会给任意输入自动认证。

[接入自举后端的 MCP](https://github.com/TrillionniumFoundation/hepta-runtime/tree/89e1a423fedde925e7c449117da33d6cc0a6c842/experiments/hia_arm64_live)在 Linux x86-64 用 QEMU 调用第三代 ARM64 汇编器。570 份原文经同一工具交付，37,143 页回读匹配。16 个纯函数提案直接对比多函数原始机器码与显式寄存器方案，10 组从 196 字节减到 28，6 组从 272 减到 40。另有 16 组错误提案给出反例。保留原件与门槛不足的各 16 组也已验证。当前证明仅适用于规定的 u32 接口和无环代码，并没有据此宣称耗时降低。

[更新版 ARM64 MCP](https://github.com/TrillionniumFoundation/hepta-runtime/tree/47deaa834f3df24179ddca6aee23dccbcf375e1e/experiments/hia_arm64_contracts)将 ABI、局部符号、浮点示例、内存额度和证据范围提供给 Agent。在相同工具上经公开协议提交两批，570 份 Hepta 和 794 份 Runtime 均与各自原对象一致。Runtime 合计 66,293 页回读，含一份清单外示例。28,170 个函数仅有 12 个公开导出。逐件发码的覆盖率高于可公开调用的覆盖率。

[十工具版入口绑定](https://github.com/TrillionniumFoundation/hepta-runtime/tree/dd7b17f71b1a72468d74e02e306faa9f8af20ade/experiments/hia_arm64_entry_mcp)要求显式确认 Linux ARM64、三缓冲 f0、原对象、别名与剩余栈。1,218 个合格入口各生成独立副本，146 个按规则拒绝。[1.6.0](https://github.com/TrillionniumFoundation/hepta-runtime/tree/32f3d4fc2150720b228a407d10508690cf5b3e4e/experiments/hia_arm64_dual_corpus)把十一模块自举映像接入 `hia_arm64_target_object`。五目标对象经标准输入输出全部回读，合计 1,053,339,117 字节，正文和对象共 518,785 页。调用方能区分两仓清单、共用原文和未登记输入。此接口未授权设备执行或自动采用优化。

### Agent 如何给出可核对的机器码提案

[独立工具包](https://github.com/TrillionniumFoundation/hepta-runtime/tree/4cf0036a5db4ac8b1f1daa4f8f684e05290f79a5/experiments/hia_arm64_standalone)可以从两个源码树开始安装，原有十工具版仍可用。Agent 先读 `hia_cross_describe`，提交原始 HIA 和目标，再把上下文中的形状、数值范围、ABI 约束转成显式候选。以 `hia_arm64_compare_sources` 对照源码，或用[寄存器工具](https://github.com/TrillionniumFoundation/hepta-runtime/tree/c7597d21b933fd6a5ac7d2f5eb8beb49512077c8/experiments/hia_arm64_leaf_mcp)的 `hia_arm64_compare_leaf` 提交精确的寄存器计划。最后用 `hia_cross_read` 读取同一代对象和正文，不能把候选提交成功当作候选获选。

建议把 Agent 放在**提交可核对计划**的位置。候选生成可以动态利用上下文，发码、字节读回和验证保持可重放。输入范围或硬件能力若只在部分请求上成立，需要写清前置条件、运行时检查和回退路径。现有纯 u32 验证按全输入域检查，不接受提示语作为假设。选择哪个计划与如何确定性编码该计划是两件事。没有证据证明 Agent 已能自主优化任意全程序。

[HIAREG02](../../experiments/hia_arm64_leaf)支持显式 W 寄存器、三地址算术、乘加、移位和条件选择。[可变移位版](../../experiments/hia_arm64_leaf_shift)延续同一语法，380 个既有对象按输入和对象成对重算摘要一致。补充 7 条运算后，五平台分别核对 13,904 个指令字和 139 个对象。Linux ARM64 模拟器上完成 42,395 次纯计算返回对照。Agent 的[等长计划](https://github.com/TrillionniumFoundation/hepta-runtime/tree/849f180898bc8ac58e3e67fa4284ec95d807f3f5/experiments/hia_arm64_shift_mcp)覆测 560 条比较和 40 条额外控制。接口仅支持特定纯函数，不能直接交给它任意原始机器字节。

建议先保留 v1 和兼容 Core，默认教 v2。主源码保持类型、块参数、读写、所有权、陷阱和溢出语义显式。通过独立计划表达特化。优先增加目标感知补全、可机读的约束和源位置诊断，尤其是导出、借用上限、调用约定与标志生命周期。语法变更先在全量旧源码做往返和等价校验，再考虑引入不兼容的 v3。

### 从报错到重新提案

[独立诊断程序](../../experiments/hia_arm64_reg_diagnostics)在 Linux ARM64 模拟器和 Apple M5 上对 645 个输入逐项重放，386 条通过。21 类拒绝带源位置、寄存器和条件信息。[第九个工具](https://github.com/TrillionniumFoundation/hepta-runtime/tree/da86e747b0e1949f5a41070f8aa4356d7b258b2b/experiments/hia_arm64_diagnostics)从同一个 MCP 会话读回不同提案的对象，核对了 160 个目标结果。语法可接受、语义等价、测量通过和最终采用分开记录。提供给 Agent 的优先信息应包括目标 ISA 与 ABI、已定义寄存器、内存权限、成本目标、源位置和反例。只有在这些信息明确后，才有条件用上下文重新安排寄存器或更换算法。

[十一模块整机复验](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/52862992548/job/163648975688)从 V8 解释 HIA 生成的 3,145,728 字节工具起步，在 Linux ARM64 连续四次自编。五代对 23 份输入各按计划发码，475 个对象包含 103 个不同摘要，360 次跨代逐字节核对通过。每代新增一个不同常数，另有两次预期拒绝。生成的应用对象仅核对字节。

### 建议稳定的语言与工具接口

先教 Agent 使用 v2 的显式类型、块参数、效果和目标声明，保留 v1 作为兼容输入。让通用算法留在 HIA，另交 HIAREG02 作为可丢弃的目标提案。语法优先加可机读的操作签名、出错位置、允许的寄存器与修复样例。涉及整数溢出、别名、边界和可观察效果时先冻结语义与迁移测试。现有证据不要求强制迁移到第三套语法。

[四工具 stdio MCP](https://github.com/TrillionniumFoundation/hepta-runtime/tree/ffb38f7e67760c02616ca6d5880b9513a554f5c0/experiments/hia_scalar_agent)按 `hia_scalar_guide`、`hia_scalar_assemble`、`hia_scalar_diagnose`、`hia_scalar_select` 提供示例、原件、诊断与选择。命令为 `node experiments/hia_scalar_agent/server.mjs "$H" stdio`，H 指向 Hepta bd83e57。V8 重放 29 条带编号请求，逐件核对 38 份对象。六种分段处理 131,613 字节，回复逐字节相同。[Ubuntu Node 子进程测试](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/52861038345/job/163642331997)另行复验了标准输入输出管道。现有生产 Rust 服务的工具列表没有随实验自动改变。

以 `3x + 3y + 10` 为例，原始指令区从 264 字节减至 16 字节。ELF 文件节约 320 字节，Mach-O 节约 248 字节。Agent 若要求每个目标至少节约 300 字节，同时请求四目标就保留全部原件。只请求两种 ELF 则两者可一起选用。改变的是目标集合和代价约束，等价条件没有放宽。动态优化还需要用实际输入分布、冷启动、验证成本和留出指标决定何时切换。目标不匹配或测不到收益时继续使用原件。

## 4　证明与性能

[公式证明](../../experiments/hia_arm64_leaf_proofs)把 32 个计划和 2 条一般定理的核查结果绑定到 160 份目标输出。它和[新计划的寄存器证明](../../experiments/hia_arm64_leaf_frame)作用不同。后者从对象提取实际指令，将参数数量和指令字作为 Lean 的输入。对通过判定的直线代码，证明任意两个状态的声明参数相同则返回的 W0 相同，且各自从原 X30 返回，X10 及以上、栈指针和内存保持不变。80 份计划产生 400 份对象，按参数数量和指令字去重后是 66 组定理。这个模型不接受内存访问与跨函数调用，不会证明返回值正是用户想要的函数。

[成对计时判定器](../../experiments/hia_arm64_trial_gate)用 HIA 读取配对记录，独立统计四个组及每种链接顺序。两台宿主的 289 次记录相同。[MCP 重放](https://github.com/TrillionniumFoundation/hepta-runtime/tree/27d59ce1f5a782c557491d6177f4e163c477e4d3/experiments/hia_arm64_native_profile)在五个阈值下对可区分的候选核查 40 次，保留 36 次，选择 4 次，涉及两个函数。七项判定器不可用或数据不一致的测试都保留原始方案。不同阈值使用同一批测量，不能当作独立性能试验。

[40 条 Lean 定理](../../experiments/hia_dual_lean)对两份工具的入口参数、四种流的选择、指定内存区域和 40 个静态调用建立了可复验的性质。37 项对照要求指定定理失败。完整 ELF 和指令地址的独立核对可减少对生成器的信任，但还需信任指令模型、提取器、系统、硬件和内核。部分形式模型把内部模块抽象成遵守容量约定的函数。

[连接段的五条 Lean 定理](../../experiments/hia_arm64_platform_boot/Calls.lean)验证受限的 A64 前向 BL 编码和重定位，提取器将 21 条实际指令和目标逐一关联。十一份模块各改变一次表达式，所生成的十一幅映像互异且与独立模型字节相同。任一结论都不能覆盖程序的其他读写、系统调用或真实设备状态。

可以针对返回值等价、内存边界、控制流、资源约束、并发协议等分别声明性质。离线证明无需在热点执行证明步骤。动态边界检查、装载校验与上下文求证仍有成本。当前不能承诺绝对安全或全面超过 Rust。要做可比较的安全主张，应指定同一 API、输入域、并发与外部调用假设、最终二进制，以及双方各自排除的错误类别。

| 实验 | 实际得到的结果 | 不能据此推出 |
| --- | --- | --- |
| [区间复制与并行转义](https://github.com/TrillionniumFoundation/hepta-runtime/tree/6ff33752e7392618563e74a912df353b02ddc3fc/experiments/hia_effect_range) | 24 个热点及 24 个进程内调用都超过前一版 HIA 至少 4%。在两种布局下同时胜过优化 Rust 或 C++ 的点为零。 | 优化旧 HIA 自然会赢强基线。 |
| [原密集转义基线](https://github.com/TrillionniumFoundation/hepta-runtime/tree/2a5e1a7d87a6b857b3772436601227aad71d2720/experiments/hia_effect_wide) | 9,337 与 10,624 字节的两组输入在此前较小的对照组有优势。 | 该优势没有通过后续同算法复测，不能据此判定汇编器优于 Rust 和 C++。 |
| [扩大至十种 Rust 与 C++ 对照](https://github.com/TrillionniumFoundation/hepta-runtime/tree/f3ceb508fa2e69feb042732a366c211174b2355e/experiments/hia_effect_match) | 回测相同输入的重复热点，最快同分支同查表对照耗时除以 HIA 耗时为 0.899、0.912。复测 0.869、0.915。稀疏转义八帧轮换的新 HIA 计划较旧 HIA 加速 7.36、7.90 倍。 | 稀疏方案仍慢于最佳同算法对照。对十种实现逐轮取最快，在新的 216 帧样例中，重复热点、轮换热点、完整调用各自的留出胜点均为 0/18。胜点需两种布局各领先 4% 且至少赢 13/17 轮。 |

[配对写入](https://github.com/TrillionniumFoundation/hepta-runtime/tree/caf4903362d0641322220ce2967fe16615d3ea5c/experiments/hia_effect_tune)在新的原件字节组上较旧 HIA 约快 5.2 倍，与最快跨语言对照比值为 1.032、1.038，仍未满足稳定领先判据。[第二个真实函数的分块方案](https://github.com/TrillionniumFoundation/hepta-runtime/tree/89fe9aa7aa8173a47d514102cc6be72afbc81499/experiments/hia_effect_block)覆盖 65 条请求。长短转义混合负载两轮稳态比值为 1.023、1.022，完整调用为 1.010、1.008。非 ASCII 样本稳态只有 0.050、0.049，实验范围内没有一类达成稳定跨语言领先。

[多语言文本](https://github.com/TrillionniumFoundation/hepta-runtime/tree/b72a807cdaa7338c389d173077d025018a17b49a/experiments/hia_effect_unicode)针对上次回退修订了策略。非 ASCII 帧比上版最快 HIA 的稳态、完整调用分别快 57.08 和 11.03 倍，相对最快 Rust/C++ 则为 0.930 和 0.986。短 ASCII 稳态两次留出中位数为 1.177 和 1.133，但最低分层只有 1.023，未达到 1.04。

[Apple M5 实机](../../experiments/hia_apple_arm64_perf)记录 120 组配对和 48 组布局补测。留出组热循环每次更新的中位时间依次为原多函数 15.062 ns、显式源内联 10.432 ns、寄存器计划 2.190 ns、针对表达式融合 1.482 ns。优化 Rust 1.466 ns、C++ 1.459 ns。融合版热循环相对两者的配对 95% 区间都包含持平。六种函数正文另做循环语义核对。该结果适用于受测算术表达式和硬件，仍需更多独立工作负载。

[跨函数同 ABI 测试](https://github.com/TrillionniumFoundation/hepta-runtime/tree/af53ee18bb1e7be2043e3ff67f3cd0c7aa363fb2/experiments/hia_global_performance)在 Linux x86-64 上显示，消除调用且保持原后端可将直接调用加速 1.11 至 3.03 倍，加入显式寄存器计划后较原程序快 2.75 至 6.06 倍。24 个直接与 24 个间接场景中，均未达到领先最快 Rust/C++ 的预设条件。新加的 14 字节计划只在直接依赖链的独立数据上比上次 18 字节版快约 25%，与其他语言每轮最快对照耗时相近。

[Apple Silicon 本机计时](../../experiments/hia_darwin_mobile_register)同样区分了大小与速度。3a+b 的 68 字节基线约 2.54–2.57 纳秒，20 字节与 24 字节两种提案均约 1.25 纳秒。后二者配对耗时比的置信区间都包含 1，不能仅按长度宣布 20 字节版本更快。

### 四种实现的同进程复验

在同一台 Apple M5 上，先测试 16 个 u32 纯函数，分为十个仿射算例和六个低位条件算例。源码保留两处调用或合并为一次计算，再由 Agent 提交显式寄存器计划。低位条件的两个控制流版本有相同语义。Rust 与 C++ 使用等价的手工简化表达式，均开启三级优化，外部直接调用。以下均为计时比，数值越低越快。

| 阶段 | 观察 | 判读 |
|---|---|---|
| 改写 HIA 源码 | [原测试](https://github.com/TrillionniumFoundation/hepta-runtime/tree/4cf0036a5db4ac8b1f1daa4f8f684e05290f79a5/experiments/hia_arm64_standalone)第二组 24 轮改写版相对原版 0.693，相对 Rust 6.072、C++ 6.724 | 少调用和少代码能省时间，栈读写和中间搬运仍有代价 |
| 显式寄存器 | [同进程](https://github.com/TrillionniumFoundation/hepta-runtime/tree/c7597d21b933fd6a5ac7d2f5eb8beb49512077c8/experiments/hia_arm64_leaf_mcp)第二组 36 轮相对 Rust 1.129、C++ 1.105 | 条件算例仍慢，需看依赖链 |
| 等长新调度 | [四方交错](https://github.com/TrillionniumFoundation/hepta-runtime/tree/849f180898bc8ac58e3e67fa4284ec95d807f3f5/experiments/hia_arm64_shift_mcp)第二组 96 轮相对旧寄存器 0.863，Rust 1.002、C++ 0.998 | 旧版和新版的 16 例都为 272 字节。低位条件用位清除和寄存器移位，两组乘法换移位减法。另八个未改对照相对旧版为 1.000 |

每轮计算同一实现对同一对照的逐例耗时比，再取几何平均，跨轮取中位数。计时包含循环和外部直接调用，未固定核心或频率。各阶段的样本和进程布局不同，不能把表内多个比值连乘。性能目标若要求对所有代码严格更快，则存在直接反例。两个后端对应到同一段机器码、同一布局、同一硬件状态时，可以得到相同执行结果和开销。可以对清晰界定的负载族验证收益，也应保留退化和未复现结果。

[带历史计时的选择器](https://github.com/TrillionniumFoundation/hepta-runtime/tree/3ebd02e069ac06d25816b5ddb92c682eff596b53/experiments/hia_arm64_profile_mcp)把来源、原对象、目标、初始计划、挑战计划和测量环境绑定在一起。新协议 `hia_arm64_profile_choice` 先核对目标、源码与验证结果，再在明确登记的场景内按计时选择。不会把调用方声称的速度作为测量结果，也不探测设备。未登记场景和未证成方案都有明确回退。这里只解决了 16 个固定场景的选择与回放。

**用新输入复验后，7 个初始入选计划只有 2 个再次达到门槛。** 初次观测后规定每个种子下 96 轮至少 64 轮节省 5%，且每种链接次序各至少 13/24 轮达标。冻结后新增两组种子共 192 轮。两个通过者是同一低位条件、同一步长的不同控制流写法。所有 16 个算例最终保留 14 个原寄存器计划。即使在同一台机器上，整体接近强基线也不能保证每项选择都可复现。

最有价值的指标是独立留出业务负载上的净收益，应包含选择、验证、编译、切换、冷启动和回退成本。需要同时复验同算法、同 ISA 和各语言允许采用自身最强策略的比较。

### 验证器到底证明了什么

[带验证的客户端](https://github.com/TrillionniumFoundation/hepta-runtime/tree/ffb38f7e67760c02616ca6d5880b9513a554f5c0/experiments/hia_arm64_checked_client)在同一会话下对三种计划、五个 ARM64 目标共 15 次实际调用证明器并选用。另有 20 次主动保留或未过条件，12 次证据异常检查并随后恢复。Z3 验证受限返回值，Lean 从对象指令字验证 [寄存器与返回约定](../../experiments/hia_arm64_leaf_frame)。后者保证只要声明的低 32 位输入一致，W0 结果就一致，并保留 X10 及以上寄存器、SP 和存储内容，返回入口 X30。它本身不保证 W0 是业务所需的值。

[单块多项式检查](https://github.com/TrillionniumFoundation/hepta-runtime/tree/ffb38f7e67760c02616ca6d5880b9513a554f5c0/experiments/hia_portable_choice)把有限的无副作用 u32 算式变换到二项式基底，最高总次数 48。可识别 2³¹x(x−1) 在每个输入上都按模 2³² 为零，也能在系数降为 2³⁰ 时给出 x=2 这个反例。它不处理普通循环与内存程序。[控制流对照](https://github.com/TrillionniumFoundation/hepta-runtime/tree/ffb38f7e67760c02616ca6d5880b9513a554f5c0/experiments/hia_portable_flow_semantics)覆盖 55 条目标记录、50 份不同对象、两套指令集和 25,014 次检查。七份改变过的副本全部拒绝，其中五份有明确输出反例。逐块解释和有限输入回放不等于全域证明。

[五个显式计划](https://github.com/TrillionniumFoundation/hepta-runtime/tree/ffb38f7e67760c02616ca6d5880b9513a554f5c0/experiments/hia_flow_plans)把比较、交换循环、六参数谓词、饱和加法和常数乘法化成 33 条 ARM64 指令。五个函数指令区合计 132 字节，原 flow 和 typed 分别为 1,144 和 1,408 字节。HIA 产生的 25 个对象均逐字节核对。[首次检查日志](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/52862131789/job/163646096989)显示五组 Core 与指令模型的全输入返回差异、漏返回及越过 34 块上限均不可满足。交换循环把上限降至 33 就有反例。分别改变一条指令后五组都有输出反例。首轮随后因缺少 Lean 的 Std.olean 中断。补齐同一锁定发行版的标准库后，[五条 Lean 定理](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/52863429744/job/163650480524)均通过，报告仅列 propext 和 Quot.sound。

[Linux ARM64 原生复测](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/52863429744/job/163651877297)在 Neoverse N2 上用 g++ 13.3.0 和 rustc 1.100.1 的 O3 实现对照。两边均用相同的代数简化，单独编译，不做链接期优化。每个函数两种分布，每种六组输入，每组轮换五种顺序，共 300 行原始计时。按每组耗时中位数之比再取中位数，候选相对 typed 为 0.0201 到 0.7449，相对 flow 为 0.0223 到 0.8604，相对 Rust 为 0.9999 到 1.0037，相对 C++ 均四舍五入到 1.0000。常数乘加和 C++ 的三个指令字相同。饱和及逻辑函数各比两个强对照多两条。计时包含共同的间接调用和循环，无法证明语言整体更快。

[HIA 工作负载选择器](https://github.com/TrillionniumFoundation/hepta-runtime/tree/ffb38f7e67760c02616ca6d5880b9513a554f5c0/experiments/hia_arm64_workload)用 16 组配对耗时，在预算内枚举最多 8 个提案的 256 种集合，选择最差组收益最高者。至多改一项且要求改善 5% 时，等权重选 bitcase1_31，改为 2 比 1 后选 bitcase0_31。要求 7% 时保留原件。这里给出历史测量上的策略变化，独立留出速度仍须实测。

## 5　跨平台与真机

同一份受限 HIA 原文可分别发出 Linux x86-64、Linux ARM64、Android ARM64、macOS ARM64、iOS ARM64 和 Windows x64 对象。六目标输入是单函数的 flow、buffer、mutable、rollback 等指定子集，另有三个寄存器目标。另有五个 ARM64 配置，包括 Windows ARM64。最终对象分 ELF、Mach-O 和 COFF，需要匹配 ABI 和宿主。没有一种二进制能直接装到所有设备。

- [AArch64 Linux 宿主](../../experiments/hia_arm64_expanded_host)在 QEMU 下按原文直接接受 419/570 个输入和 34/34 个双重建模块。[单进程版](../../experiments/hia_arm64_dual_rebuild)用 3 段和 16 段源码连续三代重建自身及六目标工具 hia-cross，四处源码改动都符合独立重算。跨目标命令获 715 次成功和 23 次预期拒绝，651 个对象与 x86-64 宿主产生的字节相同。模拟主机的结果不能替代手机测试。
- [新版 ARM64 后端](../../experiments/hia_arm64_regions)使普通入口扩大至 457/570，旧 419 份字节不变。[双工具重建](../../experiments/hia_arm64_regions_rebuild)分别在 Linux ARM64 模拟器和 Mac 实机通过三代复验。Mac 还直接调用了 70 个正常样例。27 个越界样例的实际退出行为由 Linux QEMU 核对。Lean 证明范围为抽象复制和重叠移动算法，另有八条 Z3 字级算术及字节顺序检查。尚缺从指令执行到这些算法的完整精化证明。
- [额外入口对照](../../experiments/hia_arm64_deferred)为另 29 条原文在六目标生成 252 对相同的对象，当时有 84 条两套入口均拒绝。其中五个 u8 程序有[显式 u32 适配版](../../experiments/hia_portable_u8)，当时仍计作原文未通过。
- [ARM64 上的 HIA 前端](../../experiments/hia_portable_u8_arm64)可从另 10 条原始文本转换出有明确新符号的 u32 接口。这里只算有适配版，未把 ABI 改写计入原文直接通过。
- [JSON 前端](../../experiments/hia_arm64_core_json)可将 56 条 JSON 全部转为规范文本。[保留类型与可见性的对象后端](../../experiments/hia_arm64_owned)再以 51 条原文和 5 条经 HIA 展开的基础程序生成全部 56 份 Linux AArch64 对象。共有 182 个函数、88 个可观察入口。1,730 组指令模型与 VM 比对中，正常返回 1,390 组、按预期原因触发陷阱 340 组。每个入口可用分配区 16 KiB，单次申请上限 4 KiB。发码与证明范围不包括无限制内存、任意线程或外部调用。
- [新类型化后端](../../experiments/hia_arm64_typed_text)包含实际入口块定位、64 位字访问、检查算术和负数字面量。原先两套入口均拒绝的 28 份文本已保持原符号与接口完成对象发码，另 29 份也通过同一入口。57 份文本和 56 份 JSON 生成的 113 个 ELF 对象与独立参考逐字节一致。另有 2,081 组 QEMU 计算，1,660 组符合预期值、421 组按预期触发陷阱，7 条 Lean 命题覆盖部分字级语义和工作区界限。
- [统一单命令](../../experiments/hia_arm64_source_single)将这 113 份与原 457 份合并。单一进程直接接收各自原文，不需要模式头。570 份 ELF 可重定位对象总计 75,143,320 字节、14,209 个函数、79 个全局符号。457 份保留既有指令，函数均为局部符号。原来 56 份 JSON 的[独立入口](../../experiments/hia_arm64_json_single)也可复验。
- [进程内自举](../../experiments/hia_arm64_inprocess_boot)直接读入 9 份连续 HIA 文本，输入 2,315,858 字节。第零至第三代的每个 ELF 均为 2,949,120 字节且内容相同。各模块分别改变一次算术，九次输出均相应变化并与独立模型一致。第三代对全部 570 份原件发码与前一实验相同。受信种子、固定九模块链接约定和 QEMU 仍是明确前提。本次未把 570 份对象当成应用执行。
- [宽形参](../../experiments/hia_arm64_large_frames)将指定纯 u32 公开接口扩大到 128 个参数，2,220 次 C 与汇编互调，含栈上传递。再用[大程序版](../../experiments/hia_arm64_runtime_owned)扩大内部传参与堆空间，保留 786 份原对象后增加 7 份。两份前缀各自缺 25 和 11 个被调定义，组合器用 20 和 9 个项目辅助函数及 7 份原始组件拼回原程序，逐字节核对通过。
- [栈和分配预算](../../experiments/hia_arm64_heap_bounds)核对四份大型程序，按无递归可达调用链估算栈上界为 4,243,456 至 4,276,224 字节。4 MiB 临时区中 4,194,288 字节可用。简单地归还额度会改变 12 个探针中的 6 个结果，现有实现保留累计分配语义。[逐次分配对照](../../experiments/hia_arm64_heap_traces)在 Core VM 重放 238 与 564 的五组固定输入，最大累计量分别为 2,774,408 和 384 字节。32 处首次拒绝的额度边界符合参考。原生端仅运行计量器，历史记录只对指定输入有效。
- [FP64 研究版](../../experiments/hia_arm64_fp_words)将直接发码推进到 794 份 Runtime 完整原文、134,705,688 字节。更新的九模块输入是 2,396,603 字节，第一至第四代同为 3,014,656 字节并与独立镜像一致。重建保留 570 份 Hepta、793 份 Runtime 对象。新增算术对象的五处浮点操作逐字匹配 Lean 的十指令序列，320 次合成调用核对 12,323,840 字节。证明假设单条浮点操作的语义，未证明完整 IEEE 754 实现。
- [五目标完整清单](../../experiments/hia_arm64_runtime_targets)覆盖 1,145 份不同原文，所有 6,820 个对象都实际链接过。原文 237 和 241 与各自辅助模块组合后分别恢复 238 和 242。用[三工具冷启动](../../experiments/hia_arm64_toolkit)可去掉旧镜像依赖，进一步的[十一模块自举](../../experiments/hia_arm64_platform_boot)在一个进程内重建整个目标汇编器。
- [显式入口](../../experiments/hia_arm64_entry_binding)对 41,991 个函数和 51,795,490 个指令字做受限的调用约定检查。选择 Hepta 44 条、Runtime 41 条路径进行[实际调用](../../experiments/hia_arm64_entry_calls)。Linux AArch64 用户态模拟器下，139 个非空调用中有 123 个正例和 16 个约定错误或拒绝，和 Core VM 逐字节比对 272,068,269 字节。
- [Mac 原生汇编器](../../experiments/hia_arm64_darwin_targets)两轮产生相同的 6,820 个对象。再用 Apple 的 macOS 与 iPhoneOS SDK 和 Android NDK r28b 链接 4,092 个动态库并读回检查。未加载这批库。Mac 本机执行的 527 个算术用例另计。
- [13 份无效果的实际调用](../../experiments/hia_arm64_pure_calls)覆盖 2,499 组数值，原 ABI 和显式提升的接口分别在 QEMU 执行 7,497 次，含不同的未用位填充。5 份原私有符号仅由专用测试入口调用。没有把模型对照当作另外 43 份程序的实际调用。
- [Mac 三代宿主](../../experiments/hia_darwin_complete_objects)原生重建五种工具，每代逐字节核对 10 个工具镜像、62 份中间 Core 和 113 份 Linux 对象。[两种 Apple 平台后端](../../experiments/hia_darwin_typed_objects)分别对这 113 份原件生成 macOS 13 和 iOS 16 的 Mach-O，并用 Apple SDK 完成逐件链接和回读。[另 457 份三缓冲区原文](../../experiments/hia_darwin_three_objects)也在两个目标分别完成 Mach-O 发码和链接回读。两组工具合计每个目标 570 份、74,977,064 字节，仅 79 个导出符号。Mac 另以 21 个纯数学函数实调 67,710 次。iPhone 尚无本版真机调用。
- [Darwin 调度](../../experiments/hia_darwin_core)把组件选择、布局和拼接迁入 HIA，保留 C 标准流适配器、Apple SDK 和系统链接器。[后续三代重建](../../experiments/hia_darwin_formals)保持已有输出，77 份标量输入生成 308 份四平台对象，11 个 macOS 函数共实调 868 次。指定输出名会改变 Apple 链接器的 UUID 与签名数据，需固定路径约定方可比较完整文件。
- [Android 新版](../../experiments/hia_android_arm64_objects)用 NDK r28b、API 24 为 570 份原文分别链接并读回，PT_LOAD 满足 16 KiB 对齐。457 份保留局部符号。另在 Linux QEMU 中用静态 bionic 调用 21 个算术函数 67,710 次。未在本版 Android 系统或真机运行。
- **Android 已有真机证据。** [离线检查](android_archives.py)对 22 个历史目录执行 36 条检查并全部通过。包括 [18 个扫描函数的 1,872 次观察](../../experiments/hia_android_lifecycle)、[规划器的 250 个结果](../../experiments/hia_partition_android)、[ARM64 编译器多代重建](../../experiments/hia_a64_cli)和[手机生成 x86-64 工具](../../experiments/hia_compiler_android)。[设备冷启动](../../experiments/hia_a64_cold)首轮使用 Linux 上的解释器，另一条 CLI 启动路线使用手机上的 shell 和 awk。复核仓内记录无法重新证明设备身份，本次没有重新启动真机。
- [显式寄存器后端](../../experiments/hia_mobile_register)核对了 340 条计划的 Android、macOS、iOS 对象共 1,020 个。Mac 真机及 Linux QEMU 中的 Android NDK 静态镜像分别运行 21,760 次对照。iOS 仅做未签名链接和 340 个函数正文回读。保留饱和加法规格的一项已知反例，不能把所有计划当作语义正确的提案。
- [iPhoneOS](../../experiments/hia_ios_scan)有未签名链接映像和指令读回。新版 [移动应用示例](../../experiments/hia_mobile_app)未在 Android 或 iPhone 真机复验。[SDK 语料](../../experiments/hia_portable_sdk_corpus)含 macOS 真机调用。[Windows ARM64](../../experiments/hia_windows_objects)在 Mac 和 Linux QEMU 分别完成 570 份 COFF 和 PE DLL 的链接读回，两端逐件相同。另有 66,119 次合成算术调用在两台主机各通过一次。这批 DLL 的 Windows 系统加载、异常展开、实际保护页和 Windows x64 全量兼容仍待验收。
- [设备能力实验](https://github.com/TrillionniumFoundation/hepta-runtime/tree/4a0a6384bc3b7630594cdcdbb22773694ab17444/experiments/hia_local_device_contract)在 Linux 和 macOS 调用受信的预装函数。局域网还需明确授权、能力协商、版本管理、撤销与断线恢复。手机只接收受支持的函数标识和数据。不能把主机代算记作手机执行。

### 同一份源码在不同系统上的实际调用

[多目标标量](https://github.com/TrillionniumFoundation/hepta-runtime/tree/ffb38f7e67760c02616ca6d5880b9513a554f5c0/experiments/hia_portable_multitarget)对两种语法做了 160 次对象比对。[控制流发码](https://github.com/TrillionniumFoundation/hepta-runtime/tree/ffb38f7e67760c02616ca6d5880b9513a554f5c0/experiments/hia_portable_flow_targets)对五份程序的两种语法共做 110 次对象比对，覆盖七个目标，其中 88 次有历史摘要可核对。下表仅列本轮已查到执行日志的 [原生例子](https://github.com/TrillionniumFoundation/hepta-runtime/tree/ffb38f7e67760c02616ca6d5880b9513a554f5c0/experiments/hia_platform_probe)，固定用 v2。每条发码路径在本系统链接后调用五个函数，每个 65,536 次，所有结果先与同一独立判据逐项比较，校验值均为 c6a18805。

| 系统及架构 | 发码路径 | 本机调用 |
|---|---|---:|
| [Linux ARM64](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/52859910219/job/163638485348) | flow 和 typed | 655,360 |
| [Linux x64](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/52859910219/job/163638485803) | flow | 327,680 |
| [Windows 11 ARM64](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/52859910219/job/163638485662) | typed | 327,680 |
| [Windows x64](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/52859910219/job/163638485939) | flow | 327,680 |

本机调用验证了这些固定目标对象可以通过对应 C ABI 工作。SDK、链接器、签名、托管权限与设备支持仍须按目标提供。跨局域网共享的最小接口是有版本的预装函数、参数、设备能力与回执。[离线设备模型](https://github.com/TrillionniumFoundation/hepta-runtime/tree/ffb38f7e67760c02616ca6d5880b9513a554f5c0/experiments/hia_device_recovery)重建五目标包，使用 52 组数据、六个逻辑节点与 13,122 条四步事件序列。派发后失联保留未确认状态。该模型假定记录仍在内存，不能证明进程重启、真机断电、用户授权或真实网络可靠性。

[本地持久化实验](https://github.com/TrillionniumFoundation/hepta-runtime/tree/a3d1a1de182feeede55fe377685902f5122082d0/experiments/hia_device_restart)另在 [Linux x64 实跑](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/52862992548/job/163648976160) 75 个子进程、10 次固定位置强制退出和 100 次身份不符检查。四个进程同时竞争同一请求时，只有一个获得派发权。记录派发后若没有提交结果，恢复时维持未确认，不能推定远端已完成，也不能重派。实验使用本机 SQLite 和模拟计算，假定数据库完整。没有真实设备调用、网络传输或物理断电。

## 6　按依赖推进

1. 把已验证的对象发码纳入日常安装与变更测试。扩展其他平台的直接链接、真实调用与资源控制，分别记录原始 ABI 和适配接口。
2. 优先为 Runtime 补充非空协议对照。将服务外部行为、纯内存状态、错误处理、恢复与部署分别验收。
3. 以前端、编码器、对象核验和显式回退作为 Agent 接口的稳定部分。保留独立反例与强基线，逐步增加跨过程、缓冲区和指令语义证明。
4. 使用同一修订的源码、目标和签名应用完成真实系统验收。先测授权节点，再测设备间断连、撤销、流量和恢复。
5. 在统一候选上重放默认安装、CI、兼容性和生产验收。只有替代功能、边界与回滚路径都经过验证后，才能移除旧路径。
