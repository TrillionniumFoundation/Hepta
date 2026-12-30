# 从 HIA 指令字段到一段实际机器码的 Lean 验证

[被核对的 HIA 函数](../hia_portable_flow/late.hepta)对两个 u32 做饱和加法。原文用回绕加法与无符号比较判断是否溢出。这里证明 [寄存器计划](../hia_register_x64/saturate.reg) 产生的特定 x86-64 函数在所列指令语义下，对全部输入都返回相同的 u32。额外的定理证明该数值确实是数学和与 4294967295 的较小值。

## 如何复核

需要受信任的 Linux x86-64 构建目录和 Lean 4.19.0。H 是含本实验的 Hepta 根目录，KIT 为 [离线包](../hia_self_release) 解出的 hia-linux-x86_64 目录。LEAN 为发行版 bin/lean 的绝对路径。仅使用 Lean 标准库和 CPython 3.12 标准库。脚本只运行身份固定的汇编器、检查器和证明工具，未执行作为数据读入的目标文件。

~~~sh
set -euo pipefail
umask 077
D="$H/experiments/hia_register_lean"
python3.12 -IB "$D/replay.py" "$H/experiments" "$KIT" "$LEAN" | cmp - "$D/result.json"
~~~

[提取和重放](replay.py)先检查原文、工具和计划的身份，再由 hia-self 重新生成寄存器汇编器。从刚装配的 ELF 及原生检查器的记录核对 11 字节正文、接口、可读寄存器、条件类型和完整副本。检查过的字节和汇编器 f1–f4 中读出的常量生成 [RegisterValues.lean](RegisterValues.lean)。变更寄存器表、编码字段、条件码或真实指令的八项对照，必须分别在预期定理处失败。不能用其他报错充当通过。

## 证明范围

- [Proof.lean](Proof.lean) 包含 15 条定理。寄存器表无别名且限于选定的易失寄存器。受限的 REX 与 ModR/M 计算能恢复两个硬件寄存器，模式位都表示寄存器。还检查一元操作数、立即数拆装、每步最多六字节时的临时写入上界、14 个二元操作码和无符号条件。
- 饱和加法用固定字节模板解释 MOV、ADD、CMOVAE 和 RET 的返回值。语义模型从加宽到 33 位的加法独立读出进位。carrySpec、saturation、unsignedClamp、wrongCarry 的证明均不依赖 Lean.ofReduceBool。将 CMOVAE 改为 CMOVB 的具体反例为输入 3 和 5。
- [逐定理依赖](result.json)保留 Lean 打印的公理。部分位向量定理使用 bv_decide，Lean 4.19.0 通过 Lean.ofReduceBool 验证证书，这部分需信任其原生求值。重放检查允许的依赖集合，拒绝未完成的证明及警告。
- 提取器对 f1–f4 的控制流和操作数采用固定源码身份与人工转写，脚本核实操作序列并提取常量。没有建立通用 HIA 求值器到 Lean 的形式化精化关系。单个函数的定理依赖字节提取、手写语义、约定的两个寄存器参数和合法的调用返回栈。未证明整个解析器、链接器、所有机器码、CPU、操作系统或调用者。
