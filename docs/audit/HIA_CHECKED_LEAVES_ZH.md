# HIA 的独立性、自举和可验证的机器码优化

**HIA 已能作为独立的、有类型和效果约束的汇编语言使用。** 对已支持的指令、对象格式和入口，HIA 汇编器能直接生成机器码。Agent 负责发现能力和提出变换。核心已有可重复的自举循环。把整个后端、日常安装入口和运行服务都算入自举，仍有宿主依赖和覆盖缺口。

本次固定 [Hepta 98f46d6](https://github.com/TrillionniumFoundation/Hepta/tree/98f46d64d165f9b5816b32b8dc26383825159738) 和 [hepta-runtime c7fe902](https://github.com/TrillionniumFoundation/hepta-runtime/tree/c7fe902b75c82c1b948c48b467c77d1504a9133f) 两个工作分支快照。后续提交另计。

## 审计覆盖

[双仓清单](delta_leaf47.json)记录两棵完整 Git 树的 22,158 个文件路径、747,523,221 字节。Hepta 有 8,936 个路径，其中 576 个 .hepta、65 个 .hepta.inc。Runtime 有 13,222 个路径，其中 798 个 .hepta、11 个 .hepta.inc。本轮在上次清单上逐件读取 149 个变化文件、1,565,529 字节。相同内容可以出现多次。清单覆盖、人工审读、语义证明和实际执行分别计量。

用含历史提交的两份仓库复核，H 和 R 分别为两个工作目录。

```sh
node "$H/docs/audit/delta_leaf47.mjs" "$H" "$R"
```

[Runtime 398ab99](https://github.com/TrillionniumFoundation/hepta-runtime/tree/398ab992e334d2971b754953bdcc699c91c85d6b) 另有 788 条冻结的历史 HIA 路径。保持旧语料便于逐项比较。它与当前树的 798 个文件有不同的分母。

- [Linux x86-64 双轮原生复验](https://github.com/TrillionniumFoundation/Hepta/actions/runs/52895141314/job/163756388396)通过。此前的 121 条业务路径加上 [419 条非空输入路径](../../experiments/hia_runtime_record_chain/summary.json)，共 540 条。419 条对应 349 份不同源文和 348 份不同映像。
- 最新两批各增加 8、12 条。每轮 98 和 102 次调用，比较 1,781,161 和 111,280,379 字节，包含缓冲区输出、余量和移交结果。数据均为本地合成，没有执行描述符指向的外部动作。
- [剩余清单](../../experiments/hia_runtime_record_chain/remaining.jsonl)有 248 条。其中 [97 条独立 ABI 路径](../../experiments/hia_runtime_abi_scope/summary.json)已有固定调用测试，在非空字节读取统计中不重复计分。待构造有效输入并复核的读取路径为 151 条。不同版本需按对应协议构造，不能把控制返回记作成功读取。

## 自举如何成立

解析器把源文转成有操作数类型、块参数、分支和效果的 Core。接纳、规范回译、再解析后，目标发码器写出具体指令与 ELF、Mach-O 或 COFF。HIA 操作可能对应多条物理指令。对象仍需相应的链接与装载环境。测试里用 C 编写调用者，机器函数本身由 HIA 编码。

[单种子重建](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/52886119920/job/163726601604)从 320 KiB 种子出发。两代各处理 21 个 HIA 模块，原文 4,706,014 字节，Core 11,636,902 字节。记录了 202 次命令、43 次接纳、5 次预期拒绝、3 次链接、33 个中间映像。另一个[五代交叉构建](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/52886119920/job/163726602239)走不同入口。生成的数万个对象没有逐个上机执行。

[冷启动细节](HIA_SINGLE_SEED_ZH.md)说明了种子来源、宿主控制器与 SDK 边界。下一步从两个独立起点重建日常工具，核对 Core、目标正文、链接映像与真实请求。还需将启动脚本的源码生成、派生策略和实际调用者逐项移交给 HIA。共同实现产生的稳定字节可能带有共同错误。

## Agent 应该接在哪一层

建议保留 Runtime 的本地 stdio MCP，并允许同进程工具复用同一套类型化接口。直接机器码后端是接入点。Agent 提交可重放的 HIA 源文或明确的寄存器方案，后端按指定版本编码、报告约束并交给独立验证器。模型推理放在外层，离线重建无需模型。

当前 [u8 工具](https://github.com/TrillionniumFoundation/hepta-runtime/tree/c7fe902b75c82c1b948c48b467c77d1504a9133f/experiments/hia_u8_checked)可按以下顺序使用。

1. 调用 `hia_u8_guide` 取得类型、语法、目标和示例。输入是单块字节函数，最多 32 条 SSA 定义。用 `hia_u8_assemble` 固定原文、目标和上下文。
2. Agent 根据调用次数、热点与目标设备改写，调用 `hia_u8_compare` 或 `hia_u8_leaf_compare`。预览只保留原件。比较覆盖 256 个输入，报告首个差异或节省的字节数。只在测量与实际对象完全吻合时使用记录的速度证据。
3. 用同一上下文和决策摘要调用 `hia_u8_select` 或 `hia_u8_leaf_select`。重新汇编并调用 Lean。用 `hia_u8_read` 和最新代次取回正文或对象。证明不可用时选择失败，旧的读回代次失效。应用应另存原件以便恢复。

[客户端回执](https://github.com/TrillionniumFoundation/hepta-runtime/blob/c7fe902b75c82c1b948c48b467c77d1504a9133f/experiments/hia_u8_checked/results.json)包含正常链路 179 条回复、缺失 Lean 的 9 条回复。23 次选择中 17 次返回候选、6 次保留原件。服务没有执行这些候选。现有机制能验证一次显式提案。要做全局优化，还需函数间调用图、别名与效果、设备实测、跨模块成本、端到端业务留出集和可恢复的版本切换。

## 验证器与性能结论

限定规格内，可以证明比普通类型检查更具体的性质，例如某段机器码对每个输入都等价于原始算术函数。当前[叶函数证明](https://github.com/TrillionniumFoundation/hepta-runtime/tree/c7fe902b75c82c1b948c48b467c77d1504a9133f/experiments/hia_u8_leaf_proofs)把 18 个基线与 9 份叶对象配对。Apple 端要求调用方把字节参数零扩展到 W0，Linux 端显式取低字节。调用方违反前提时不能沿用结论。离线证明的成本无需放入函数热路径。

绝对安全和普遍超越 Rust 的说法没有证据。还需分别证明内存与生命周期、初始化、并发、外部调用、异常和终止等规格，并说明硬件、加载器、指令语义、证明提取与验证内核的信任边界。验证实际发出的字节可以降低对优化器的信任要求。如果链接器会改写代码，就要再次核验最终执行的正文和调用边。

[Apple M5 五方计时](https://github.com/TrillionniumFoundation/hepta-runtime/tree/c7fe902b75c82c1b948c48b467c77d1504a9133f/experiments/hia_u8_leaf)使用固定对照和留出批次。下表为相对前轮选定 HIA 实现的配对节省中位数。恒等的对照是原版，另外两项是前轮改写版。

|函数|原版、改写、叶函数的指令数|独立调用节省|依赖链节省|
|---|---|---:|---:|
|三倍|24 → 19 → 3|50.577%|28.097%|
|平方|34 → 14 → 3|36.889%|54.849%|
|恒等|19 → 9 → 1|53.851%|82.211%|

三份叶函数正文分别与优化 Rust 和 C++ 逐字节相同。相同指令在相同条件下没有理由持续全面超越自身。前一轮 40 个 SIMD 场景也都未达到事先规定的采用条件。实际目标应按设备和负载与最佳对照比较，同时计入搜索、构建、证明、安装和回滚成本。

## 跨平台与语法演进

|证据|能确认的范围|
|---|---|
|[Linux ARM64](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/52895332926/job/163757009578) 和 [Windows ARM64](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/52895332926/job/163757009866)|各有 41 份算术对象，每份 256 个真实 ABI 调用|
|macOS ARM64|M5 原生调用与计时。另有三个目标共 197,376 个对象的参数网格，50,528,256 个输入由独立模型检查|
|[Android](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/52891594665/job/163744662631)|API 35 x86-64 模拟器 327,680 次标量调用。ARM64 的 NDK 链接另计|
|iOS|SDK 链接、调用边和正文核对。iPhone 实机运行仍缺证据|

局域网只提供传输条件。合理的移植单位是共享源文加能力清单，再为各平台生成目标文件。不同设备另需运行时、ABI、OS 版本、签名、安装许可与设备侧验收。不能把一份二进制直接投到所有手机。应先证明 Android ARM64 和 iOS 签名应用上的同一输入集、离线恢复和版本一致性，再测试多设备任务。

语法建议保留 v1 规范文本和稳定 Core，继续扩展 v2 的可读写法。现有 [v2 例子](../../experiments/hia_v2_examples/)覆盖递增、饱和递减和两倍加一，比较 1,536 次 VM 与 768 次原生调用。[诊断测试](../../experiments/hia_v2_hints/)覆盖 UTF-8 位置、23 项修复与 14 项对照。优先加入显式的目标能力、ABI、借用区间、溢出模式、效果、循环不变量和源码位置。每项新语法都要能还原同一 Core 并生成一致正文，优化策略和计时应独立于语法版本。
