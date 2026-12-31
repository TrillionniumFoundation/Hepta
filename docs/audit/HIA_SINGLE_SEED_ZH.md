# HIA 审计续篇　一次冷启动能重建哪些工具

**一个 320 KiB 的种子汇编器，已能用 HIA 源码生成前端、Core 检查器、回译器、链接器、五目标平台汇编器和上下文选择器。** 这条路径在 Linux x86-64 上以 QEMU 执行 ARM64 指令。两代重建都按字节比较输入、Core 和镜像。另有 [Linux ARM64 五代交叉构建](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/52875685679/job/163691768893)独立通过。两项试验的入口和覆盖范围不同。

[上轮审计](HIA_DUAL_AND_AGENT_ZH.md)保留了完整的架构、语料版本和历史设备记录。以下结论固定到 [Hepta bbe0079](https://github.com/TrillionniumFoundation/Hepta/tree/bbe0079425dadb5cad491042700aba1f0f1d3bd1) 及 [Runtime 8b07bff](https://github.com/TrillionniumFoundation/hepta-runtime/tree/8b07bff9b93c96f3b43f16ea1b7a76a66caf2b9a)。它们是工作分支上的提交。没有修改默认安装、生产服务和线上设备。

## 1　语言的独立性与自举边界

HIA 可以独立定义文本语法、整数运算、块参数、控制流、效果和 Core 表示，能从 HIA 直接生成机器指令、对象和特定的可执行文件。就这个意义而言，称为**带类型的抽象汇编语言**是成立的。一个 HIA 运算可以产生多条目标指令。“智能化”来自 Agent 的上下文选择与反馈，普通离线汇编不需要模型。解析、检查、指令编码、寄存器分配和平台约定依然必须有确定的实现。

[单种子重建](https://github.com/TrillionniumFoundation/hepta-runtime/tree/8b07bff9b93c96f3b43f16ea1b7a76a66caf2b9a/experiments/hia_native_roundtrip)把启动后仍依赖宿主生成平台镜像的路径改成以下可重放步骤。

1. 用冷启动种子编出单模块汇编器，编出 HIA 链接器需要的大输入入口。独立生成 11 份 ELF。把合计 3,538,944 字节的输入交给 HIA 链接器，生成 3,145,728 字节的平台 ELF。
2. 用 HIA 编写的前端将 21 份 HIA 源文转成 Core。每轮源文共 4,706,014 字节，Core 共 11,636,902 字节。用 HIA 检查器逐件接纳，再回译成源文。最大的 Core 为 1,299,755 字节，原 1 MiB 入口不足。新命令分别为回译、检查和链接设置缓冲区，并同步修改边界检查。
3. 让平台汇编器从回译后的 11 个模块重建自身。同时用重建的小汇编器再组装、再链接，比较两条路径的完整 ELF。以子代继续重复。共 202 次命令调用，43 次成功接纳、5 次预期拒绝、33 个中间镜像和 3 个相同的选择器镜像。见[逐项摘要](https://github.com/TrillionniumFoundation/hepta-runtime/tree/8b07bff9b93c96f3b43f16ea1b7a76a66caf2b9a/experiments/hia_native_roundtrip/expected.json)。
4. 把最后的选择器交给真实 stdio MCP 宿主。Linux QEMU 和 Apple Silicon 的历史上下文复验得到相同决策摘要。通过条件包含保留原方案和拒绝错误请求。

冷启动首个种子仍由参考解释器生成，也能使用已核对的同一份种子。Node 控制器负责文件、固定源码变换、进程和比较。Python 承担一部分 MCP、验证与测试。完整工具链还依赖宿主、SDK 及外部证明工具。字节固定点能证明可重复生成，不能排除共同的翻译错误。要减少种子信任，需要用独立实现从同一语义说明交叉生成和验证。

## 2　如何让新 Agent 用起来

[七目标本地包](https://github.com/TrillionniumFoundation/hepta-runtime/tree/8b07bff9b93c96f3b43f16ea1b7a76a66caf2b9a/experiments/hia_flag_package)可从固定的两仓源码构建。下面的命令在 Runtime 仓库根目录运行，H 指向 [Hepta bd83e57](https://github.com/TrillionniumFoundation/Hepta/tree/bd83e57e522d5717e22e8b2bd2aded9208f0caaa)。保留 LF，使用 Node 22 或以上。构建产物包含 89 个文件。执行 stdio 后由 MCP 客户端驱动。

```sh
W=$(mktemp -d)
node experiments/hia_flag_package/build.mjs "$H" "$W/agent"
node experiments/hia_flag_package/accept.mjs "$W/agent"
node "$W/agent/agent.mjs" stdio
```

- **先发现能力。** 查询目标架构、ABI、语法版本、允许的 Core 和效果，再决定是否发码。已验证的 15 个工具组合可以让 Agent 查看原计划、提出候选、选择并取回目标对象。选择条件改变时需要重新生成上下文。测试含 80 条回复和 182 个对象输出。
- **让 Agent 决定优化。** 把性能目标、设备、负载分布、正文预算和调用次数加入上下文。候选与原版同时保留。确定性后端负责翻译和报告。检查、等价、实测和是否采纳分别记录。选择器的 810 个 NEON 请求均保留原版。另 20 个条件计划请求中 4 次满足正文缩小的门槛，来自两份各节省 8 字节的候选，允许人工或后续验证复核。
- **避免把两个入口混在一起。** 上面的工具包含有界计划发码能力。[由单种子生成的选择器](https://github.com/TrillionniumFoundation/hepta-runtime/tree/8b07bff9b93c96f3b43f16ea1b7a76a66caf2b9a/experiments/hia_simd_context)另外提供三个只读工具，按已核对的计时或正文开销提供建议。它没有自动采用或运行用户代码的权限。目前尚缺任意应用级别的闭环优化、全局耗时模型和生产路由。

## 3　形式化证明可以承担的责任

[ARM64 返回值](https://github.com/TrillionniumFoundation/hepta-runtime/tree/8b07bff9b93c96f3b43f16ea1b7a76a66caf2b9a/experiments/hia_arm64_flags/RETURNS.md)用 Lean 对五个纯 u32 函数验证返回值，绑定 29 个指令字和五个平台的 25 个正文。循环采用递归关系。[x86-64 检查](https://github.com/TrillionniumFoundation/hepta-runtime/tree/8b07bff9b93c96f3b43f16ea1b7a76a66caf2b9a/experiments/hia_x64_flags/RETURNS.md)用 Z3 对 SysV、Win64 共十段实际正文和相同 Core 做位向量比较，核对约定的栈访问、返回地址和 34 个块的路径上界。它要求无截断，另以更小边界检验截断确实能被发现。

这些性质可以覆盖 Rust 类型系统通常不会单独保证的函数级规格。不同证据之间没有统一的安全高低次序。特别是静态接纳、返回值等价、对象格式正确和实际硬件执行需要逐层对齐。尚需形式化 Core 到指令的细化关系、内存所有权与别名、部分初始化、跨调用效果、并发、异常、外部代码和加载器假设。证明系统与指令模型自身也有可信边界。任意程序绝对安全或整体超过 Rust 的结论没有依据。

## 4　测得的速度与下一项优化

[前瞻性测试](https://github.com/TrillionniumFoundation/hepta-runtime/tree/8b07bff9b93c96f3b43f16ea1b7a76a66caf2b9a/experiments/hia_simd_forward)在 Apple M5 上使用 280 个新输入种子、28,000 个计时块、1,792,000 次计时调用。比较对象是开启本机优化和向量化的 Rust 和 C++。训练先选两组或四组展开，留出阶段不再换候选。下表列出留出集的宏中位耗时比及 14 组中第 3 到第 12 顺位。小于 1 表示分子较快。顺位区间仅描述组间波动。

| 分子 / 分母 | 耗时比 | 顺位区间 |
|---|---:|---:|
| 原 HIA / Rust | 1.0267 | 1.0086–1.0664 |
| 原 HIA / C++ | 1.0183 | 1.0058–1.0496 |
| 预选 HIA / Rust | 1.0023 | 0.9914–1.0093 |
| 预选 HIA / C++ | 0.9994 | 0.9917–1.0042 |
| 预选 HIA / 原 HIA | 0.9800 | 0.9459–0.9993 |

40 个场景没有一个达到事先固定的逐组收益要求，全部保留原方案。预选相对原版的宏中位数改善不能当作已采用的收益。不同工作负载间有向量展开开销、指令缓存和内存带宽的取舍。下一步应逐个验证短输入、对齐方式、主循环与尾部，在独立输入和第二台设备上重测，再决定是否纳入 Agent 的候选空间。

## 5　一份源码能覆盖哪些设备

[离线分发](https://github.com/TrillionniumFoundation/hepta-runtime/tree/8b07bff9b93c96f3b43f16ea1b7a76a66caf2b9a/experiments/hia_offline_targets)对五个纯 u32 程序的 v1、v2 原文生成七种链接输入。ARM64 支持 Linux、Android、macOS、iOS、Windows。x86-64 支持 Linux、Windows。12 次请求产出 84 个可接收包，18 个不匹配组合和 20 项错误对照按预期拒绝。即使两个目标的 ELF 字节相同，仍然要校验接收端平台、ABI、容器和部署环境。

[Apple 验收](https://github.com/TrillionniumFoundation/hepta-runtime/tree/8b07bff9b93c96f3b43f16ea1b7a76a66caf2b9a/experiments/hia_offline_apple)用 SDK 分别核验 macOS、iOS 设备和 iOS 模拟器各五份对象。macOS 实际运行 327,680 次，iOS 两类均只到链接和读回。本轮 Mac 没有可用的模拟器运行时。Android 有[历史真机记录](HIA_DUAL_AND_AGENT_ZH.md)，不能替代新版包的真机验收。当前分发只读取显式设备清单。没有连接局域网设备、安装 App 或申请签名。

可复用的是受约束的源码、逻辑和测试向量。每个设备还需要合适的目标编码、系统 API、链接、签名、允许的宿主和兼容的升级策略。移动端优先采取发布前生成、经 SDK 签名打包、设备侧运行已获准代码的路线。

## 6　语法、覆盖和后续顺序

建议以 [v2 新手例程](../../experiments/hia_v2_examples)作为默认书写入口，保留 v1 规范化输出。保留显式类型、溢出方式、效果和借用来源。三个纯标量例程逐一比较 v1 与 v2 的 Core 和对象，覆盖全部 256 个输入，合计 1,536 次 VM 和 768 次 Linux x86-64 调用。12 个错误中有 5 个由 HIA 展开器拒绝，另外 7 个由宿主语法或 Core 检查发现。另有[只读修订预览](../../experiments/hia_v2_hints)按 UTF-8 字节定位，23 个样例恢复原文并复验 Core，14 个对照保留错误提示。宿主不自动写回。

[清单和增量审计](delta_core37.json)覆盖 8,864 与 13,042 个路径，共 21,906 个文件和 745,143,926 字节。两仓本次重新读取 175 个变化路径，合计 2,433,770 字节，核对路径、模式、大小、摘要及结构化记录。[复算程序](delta_core37.mjs)与此前的清单衔接。全量清点与变化文件复核不能等同于逐行证明全部源码。

[固定 Runtime 的两轮原生回放](https://github.com/TrillionniumFoundation/Hepta/actions/runs/52883019074/job/163716098818)目前达到 498/788 条路径，包括 121 条既有路径和 377 条带业务输入的路径。新增 [状态关联](../../experiments/hia_runtime_state_links) 11 条与[归档配置](../../experiments/hia_runtime_archive_profiles) 7 条。剩余 290 条中，97 条另有 ABI 契约证据，193 条仍缺非空业务输入回放。不要把 ABI 测试重复加进分子。五代交叉构建产生的 34,505 次对象输出含复核，未执行这些应用。

验收顺序为补齐非空输入与独立语义对照，扩展跨平台正文证明与自举，再将上下文选择绑定到实际服务、设备和独立留出测量。每项保留原版、候选、验证器版本和可重复证据。任何覆盖数字都需附上对应的固定语料和检验层次。
