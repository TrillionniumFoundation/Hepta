# 用 Lean 检查新寄存器计划的最终指令字

[Frame.lean](Frame.lean)给出一个可判定的 ARM64 直线指令子集。接受 1 至 6 个 u32 参数及至多 257 个指令字。最后一条必须恰好是 ret x30。模型从最终指令字重取操作数，不读取计划给出的寄存器清单。参数以外的寄存器值、各个 X 寄存器的高 32 位、标志、栈和存储内容均可任意不同。

## 定理和边界

`RegFrame.sound` 证明，若 `accept n words = true`，则对于声明的 n 个 W 寄存器输入相同的任意两组初始状态，解释器在两次运行中均有以下性质。

- 到达最后的 ret 并以各自初始的 X30 为返回地址。
- X10 及以上的寄存器、栈指针和存储内容保持不变。
- 结果 W0 相同。没有约束 X0 的高半部，空函数可原样返回第一个参数。

由 Lean 验证单步写入范围与寄存器值的一致性，再归纳到整段指令。初始时仅前 n 个参数已定义，零寄存器始终可读。每条指令检查所有读，写入后才能读取新值。未设置条件时不允许选择，tst.1 后只接受 EQ 和 NE，cmp 后还接受 HS、LO、HI 和 LS。模型没有加载、存储、系统调用、中间分支或外部调用。含这些操作的程序需要单独语义。

这是对[所列位域和操作语义](Frame.lean)的证明。实际 CPU、指令解码模型的正确性、对象解析、链接和加载、异常与微架构行为均在证明边界外。模型允许一些合法别名。前置读取器还会要求原始计划与指令逐一对应。要证明某个特定函数的返回值，还应核对业务原文、Core 和对象的等价关系。可对照[固定公式的计算证明](../hia_arm64_leaf_proofs)。

## 一次提案

采用 Lean 4.19.0、Linux Python 3.12 和[八工具套件](../../docs/HIA_ARM64_AGENT.md)或带诊断的九工具套件。设 H、KIT、LEAN 和已有的临时目录 T 为绝对路径，LEAN 指向可执行文件。索引依次为 Linux、Android、macOS、iOS 设备、Windows，均为 ARM64。

```sh
set -eu
D="$H/experiments/hia_arm64_leaf_frame"
printf 'HIAREG02 2 sum\nadd w0 w0 w1\nret\n' > "$T/plan"
{ printf 'aarch64-unknown-linux-gnu\n'; cat "$T/plan"; } |
   /usr/bin/qemu-aarch64 "$KIT/hia-leaf" > "$T/sum.o"
python3.12 -ISB "$D/certify.py" "$LEAN" "$KIT" 0 "$T/plan" "$T/sum.o"
```

[核对脚本](certify.py)绑定对象、正文、位置、目标、符号、参数个数、原计划、读取器、模型、命题及公理报告。仅把从正文提取的整数和参数个数代入固定命题。每次从固定的 Frame.lean 编译模型，在新建临时目录内以 `decide +kernel` 核对具体实例。任何一步失败均不产生通过回执。验收方应从同一对象独立重放并比较摘要。JSON 本身不能替代重放。未执行待验对象。

## 批量复核

R 为 [hepta-runtime](https://github.com/TrillionniumFoundation/hepta-runtime/tree/da86e747b0e1949f5a41070f8aa4356d7b258b2b) 的检出目录。先前的 73 个输入来自[诊断对照](../hia_arm64_reg_diagnostics)，新增 6 个字面量边界和一个六参数输入。

```sh
python3.12 -ISB "$D/replay.py" "$LEAN" "$KIT" "$R" > "$T/replay.json"
cmp "$T/replay.json" "$D/results.json"
```

[记录](results.json)含 80 份输入的 400 份目标对象，按对象内容去重为 268 份。五个目标按同一计划读回同一正文，按参数个数与正文去重后实际检查 66 个具体定理。每个目标条目依次为代码偏移和完整对象 SHA-256。另有 16 个直接对指令列表和参数数量的拒绝测试，包括超长、读取未定义寄存器、缺少标志和返回不完整。内核报告均只依赖 propext 和 Quot.sound。
