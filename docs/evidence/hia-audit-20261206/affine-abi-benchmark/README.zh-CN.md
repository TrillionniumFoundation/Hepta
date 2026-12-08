# HIA 与 GCC C++：有限 u8 ABI 微基准

## 结论与范围

在精确 HIA 候选 `b01c3587d94d6d5383b11e138d0761c114bfb9bc`、同一 Linux x86-64 主机、同一动态函数指针调用循环下，本次四种 HIA 发码的 paired median 耗时约为 GCC 14.2 `-O3 -flto` C++ 的 **1.95–2.06 倍**。这个实际反例不支持“当前直接汇编后端自动全局优化即可全面超过 C++”的说法；也不能据一个微基准推导整门语言的性能排名。

| 产物 | median ns/call | 相对 C++ 的逐轮 paired median | paired bootstrap 95% 区间 |
| --- | ---: | ---: | --- |
| HIA 三次加法、canonical | 4.7722865 | 2.0360 | [1.9507, 2.1193] |
| HIA 乘加、canonical | 4.8347095 | 2.0598 | [2.0103, 2.2255] |
| HIA 乘加、明确 v3 register plan | 4.5484945 | 1.9756 | [1.8253, 2.1142] |
| HIA 乘加、明确 v4 leaf register plan | 4.6557940 | 1.9495 | [1.9083, 2.0155] |
| C++ GCC 14.2，O3+LTO | 2.4704510 | 1.0000 | [1, 1] |

paired 比值逐轮计算后取中位数，故不必等于两个边际中位数相除。单机 31 轮不是独立多主机重复；bootstrap 区间只描述此样本。此处没有 Rust 编译器，所以没有 Rust 数字。

## 可重放条件

函数均为 `affine(u8)->u8`，结果 `(3*x+1) mod256`，C++ 用无符号算术和最终显式缩窄，HIA 用 `int.add.wrap` / `int.mul.wrap`。每个实际加载 image 在计时前对全部 256 输入比较同一个独立 C 期望公式。五种产物都通过；该有限观察不替代独立机器码形式化证明。

共享的 C driver 先 `dlopen` / `dlsym` 实际产物，每个测量做 200,000 次预热、2,000,000 次串行依赖调用，31 轮按固定种子打乱产物顺序，用 CLOCK_MONOTONIC_RAW 计时。五个产物一共 310,000,000 次计时调用，另有预热和全域正确性检查。计时不经过 Python/ctypes；外层 Python 仅准备与记录。进程固定到当时允许 CPU 集合最后一核（CPU8）。主机不是独占，频率与共租户未受控。ns/call 包含共同的间接调用/循环开销。

C++ 命令是 `g++ -std=c++20 -O3 -flto -march=x86-64 -mtune=generic -fPIC -shared -fno-exceptions -fno-rtti affine.cpp -o cpp_gcc14_o3_lto.so`。HIA Core 直接发 object，GNU ld 只链接共享 ELF；所有 Core、显式 plan、build receipts、artifact bytes 和完整反汇编均保留。v4 在此是 direct API 范围，不冒充当前 MCP 已公开的 profile。

C++ 导出的函数是一个 LEA 加 RET；HIA scalar public ABI 当前有参数规范化、数组参数/结果适配和到内部函数的调用。完整反汇编显示这些实际开销。因此后续性能工作应评估可检查的 scalar ABI 专用 lowering、寄存器/栈消除、显式融合计划，并为新实际字节补齐 verifier；不能只改性能宣称。

此处不计 model、搜索、证明、构建、部署费用，不是 NDU 净收益实验；也没有将 v3/v4 之间很小的观测差异当作可靠优化收益。源文件 before/after SHA 相同，仓库 clean；OBSERVED.json 和 environment.json 给出身份与限制。

## 文件与复现

`run.py`、`driver.c`、`affine.cpp` 为完整执行输入。运行器中的 SOURCE 指向本次隔离 checkout；跨环境重放须定位同一提交并使用新的输出目录，保留原证据。`measurements.csv` 为全部155行测量；`commands.json` 保留编译/反汇编/执行命令与实际输出。`artifacts-base64.json` 保存十个实际 ELF/object/driver 二进制，可解码并按内嵌 SHA-256 读回。

`MANIFEST.producer-snapshot.json` 是运行器退出前的原始快照，可能尚未包含 stdout 的最终追加及后续 full-disassembly；它保留以说明写入顺序。最终 `MANIFEST.json` 在全部文件关闭、额外反汇编封存后生成，作为此目录完整读回清单。没有覆盖测量或重新挑选有利轮次。


## 计时后的独立实际字节证明

计时完成后，使用项目声明的固定 Z3 4.15.4，对保留的四对 HIA object/final ELF 做独立 readback。新进程在导入层禁止 producer 模块，直接调用 `validate_safe_core_artifact`；没有重发或更换已测量机器码。四份报告均 `complete=true`、`status=smt_validated`、`ok=true`，每份 caller contract nonvacuity 为 SAT、四个违反性质查询为 UNSAT。四份 Core/object/final hash 与原 receipt、计时 OBSERVED 和早期 snapshot 对应，完整20个SMT文件保留。v3/v4只对这两份实际样本成立，不推广到任意机器计划。

原 OBSERVED 中 `independent_machine_refinement_performed=false` 是计时时的观察，原文件保持不变。事后结果在 `INDEPENDENT-PROOFS.json` 和四份 `*.independent-proof.json` 中单列。执行脚本 `verify_measured_bytes.py` 是 observation collector：它捕获每项异常并记录，进程 exit=0 本身不授予通过；本次结论逐项检查实际 report 的 ok/status/complete、对象/ELF/Core身份与SMT摘要后得出。该脚本入口只对 final SHA显式断言；本次独立复核补核了全部原 object/core pins。未来若把它用作自动 gate，应增加所有pin的前置检查以及任何异常/unknown/不完整时的非零退出，不能直接复用 collector 的退出码。

这些证明仍依赖有限独立 x86/ELF/loader 的 Python模型、Z3、live caller stack等假设，未证明整个ISA、checker健全性、并发/信号/侧信道。证明不授予执行或采纳权限。本次原始计时报告、实际二进制、保留的早期manifest与原collector字节均未被改写。
