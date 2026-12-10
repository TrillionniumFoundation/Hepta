# HIA 第六个显式机器计划候选：独立实测

## 结论

**删除 product→rbx 映射没有建立性能改善。** 新候选确实缩短机器码并消除了 RBX 保存/恢复，但本次同轮配对结果无法确认其比原 v4 更快；相对于 canonical 和本次 C++ 对照，它仍更慢。

这是一项已有公开 machine-plan surface 上的显式候选实验。没有修改产品代码、冻结源、原测量、原报告、生产安装或 runtime；不归因于 NDU、自动学习或自举编译器。

## 冻结源与唯一变化

- 本地源 commit：`3ce46028148a3cfb5e5098a1ddc7b869073e58a4`。
- 对应远端 commit：`0ca52f59a568e778648b719f9c53d925b3bc1b3b`。
- 同一 tree：`bc045f0ea0d843e986b89eec6e8edf0563a4e08b`。
- 独立 checkout：`/dev/shm/hepta-affine-plan-source-6e0`；原 root 工作目录未修改。
- 原五个最终 ELF、四个 HIA 对象、原 driver binary/source 逐字节复用。原有四份机器码证明保留并重新核对 subject、checker、query 与 solver pins；没有对它们重复运行 solver。
- 第六个变体 `hia_mul_explicit_v4_stack_product` 仅删除 `value_registers.affine.product = "rbx"`，x→r8、factor→r9、one→r8、answer→r9 及全部其他计划字段不变。
- 同一 Core SHA：`a4509f0bb5cd2e08421a6408cc91c721afe9f8478d6513e8cd051f15239c5e43`。

## 方法

复用了原 driver 的精确二进制和 C 源，未重新编译 driver。实际加载六个 ELF，每个先检查全部 256 个 u8 输入。语义仍为 `(3*x+1) modulo 256`。

31 轮，每变体每轮 2,000,000 次 dependent function-pointer ABI calls；另有 200,000 次 warmup。共 **186 行 CSV、372,000,000 次计时调用、37,200,000 次 warmup**。每轮仍使用原 shuffle 算法和 seed 764391；加入第六个 entry 自然改变每轮排列，不能宣称排列与原五变体实验逐项相同。CPU affinity 保持 8，CLOCK_MONOTONIC_RAW 不变。

比较使用新实验同一轮内的候选/对照比值。没有把前一次实验的不同轮次时间拼成配对样本。百分位 bootstrap 按原方法对 31 个配对比值做 10,000 次抽样、中位数估计、固定 Python seed 729412，取排序位置 249 和 9749。

## 本轮实际时间

| 变体 | 中位 ns/call | HIA machine text bytes |
|---|---:|---:|
| add canonical | 4.651684 | 261 |
| mul canonical | 4.7794695 | 247 |
| mul explicit v3 | 5.526354 | 236 |
| 原 mul explicit v4 | 5.5991975 | 205 |
| C++ GCC 14.2 -O3 -flto | 2.0523005 | 不使用 HIA text 指标比较 |
| **新 v4 stack product** | **5.613719** | **199** |

下表比值是每轮“新候选时间 / 对照时间”的中位数，**小于 1 才表示新候选更快**；它不必等于两个独立时间中位数之比。

| 同轮对照 | 配对中位比值 | bootstrap 95% 区间 | 候选较快/较慢轮数 |
|---|---:|---:|---:|
| 原 v4 | 1.015907 | 0.987599–1.030177 | 13 / 18 |
| mul canonical | 1.169038 | 1.149695–1.192000 | 1 / 30 |
| C++ | 2.703724 | 2.618466–2.779674 | 0 / 31 |

对原 v4 的区间跨过 1，不能宣称优化成功，也不把该区间当作已证明两者等价。对 canonical 的配对中位时间增加约 16.9%；对 C++ 的配对时间约为其 2.70 倍。只描述此 workload 和此实验条件。

## 实际字节与结构变化

| 产物 | SHA-256 |
|---|---|
| 原 v4 对象 | a184aa20e5da1d6250f0bb35fb01508e468fc6d36e8dc07ea970fff42b98ae5e |
| 原 v4 最终 ELF | 51da06a1ddf14940f669b0182ec55c1e4bac095ee6ef06973a48cef23325f4d2 |
| 新候选对象（976 B） | 955155237d4fc5b1b23625e563e9c49b6009958954aaac26fb1bf70c9715ccb3 |
| 新候选最终 ELF（13,712 B） | fd487e403963d52f77068b91a15a64d0e99bd906dfdaffa73238a57c4681d8ef |

反汇编确认新候选不再读写 RBX；内部正常返回路径由 31 条减为 29 条。product 使用原先保留的栈槽。**内部 112 B frame、公共 16 B wrapper frame、公共入口到内部函数的额外 call、输入/输出栈搬运和 u8 归一化仍然保留。** wrapper 正常路径仍为 16 条。完整反汇编与派生结构表在 DISASSEMBLY_COMPARISON.json。

静态变化和计时负结果一起说明：在这条调用路径上，缩短 6 B、删去两条指令仍不足以建立收益。这个实验没有隔离确定具体微架构原因，不能由此泛化“寄存器分配无用”或“栈一定更快”。

## 已测字节的独立证明

计时结束后才启动独立证明进程，使用原 pinned Z3 4.15.4 环境：
`/tmp/hepta-verifier-venv-6e0f/bin/python -B verify_new_measured_bytes.py`。

证明程序对 producer modules 同时设置 import hook 和 meta-path 拒绝；不导入 emitter，不重发码，不修改计时报告。只读取新候选原对象、原最终 ELF 和同一 Core。原始证明耗时记录为 **352,154,574 ns**；该耗时不是模型/构建/部署成本的完整统计。

五项义务按既有有限 Safe Core profile 全部满足：

| 义务 | 结果 |
|---|---|
| caller_contract_nonvacuous | SAT（调用契约非空） |
| machine_memory_access_bounds | UNSAT（模型内无反例） |
| sysv_stack_alignment_and_preservation | UNSAT |
| all_inputs_reach_a_terminal_model_outcome | UNSAT |
| core_to_final_image_return_abort_and_caller_bytes | UNSAT |

solver binding SHA `47a3218e5e032a0d5b3ea0fdd581a721d1cb64f2ab7b7320549a8e2f41c86f61`，library SHA `56d9977b9276bcb8cda9973a14058fcaa9f3bfee14ed57408b9faacd76d4d8f3`。

check_study_results.py 另行从保留数据重新计算配对统计，核对全部六个 ELF、原四个 HIA 对象及证明、新对象与证明、25 个既有或新增 query 文件、checker source identity、solver pins，以及原报告未改变，结果 PASS。它没有重新计时或重新调用 solver。

“证明通过”限于所列模型、Core 范围和调用者/ISA/solver 假设，不等于整个 HIA 绝对安全，更不等于性能收益。

## 后续含义与限制

该候选应保留为负结果；没有依据把它作为更快默认计划采用。已有静态证据指出更值得独立检验的是公共 scalar-leaf 入口的数组 ABI 包装成本，但这需要实际产品 lowering、相应 proof support 和新的精确字节资格，不能靠本次计划变更宣布闭合。

CPU 固定但未保留独占核，频率与共同租户不受控。它是一个极短 u8 标量 ABI 调用延迟实验；没有 Rust 对照，没有整个应用或跨设备性能结论。构建、模型、证明、搜索和部署成本不计入 ns/call。所有原始数据，包括没有收益的结果，都保留在原实验目录及后继归档中。

## 公开证据映射

[本轮 186 行计时](affine-plan-study-measurements.csv)与[原始观察](affine-plan-study.json)是原文件逐字副本。文中提到的反汇编、查询、证明、驱动及其他文件位于完整 `hepta-affine-plan-study-6e0-v2.zip`，293,770 字节、163 文件，SHA-256 `4c581a73a80a429afc7b0949c500106cd61dd0612ebd158b82d3972482e767d1`。原实验报告 SHA 为 `e5d47174b277a3ad1ea1a8c1a80144754022167c1e4f54120864d60499cddf44`，此公开页仅增补归档映射与措辞。
