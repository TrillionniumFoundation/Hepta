# 对 Agent 使用的两套 ARM64 寄存器计划做指令级复核

[Leaves.lean](Leaves.lean) 为 16 个程序各自的新旧计划写出 32 条定理。输入是任意 64 位寄存器初值和任意 Z 标志。对指定的机器字序列，解码并计算得到的 X0 必须是预期 32 位值的零扩展，最后一条为 RET，目标为进入时的 X30。另有两条通用定理。该模型允许的任一步都保持编号不小于 10 的通用寄存器不变。任何成功的指令列表都返回原始 X30。模型执行中没有栈、内存或系统调用。

10 个算例的规格是分别对两个参数做乘加再相加。6 个低位分支算例使用 3 个加数和 2 种源控制流写法。算术均为模 2³²。模型包含立即数、移位、乘加、按位清除、可变左移、条件选择和低位测试等实际使用的字段组合。不支持的编码、提前返回、缺少返回均无有效结果。解码器使用手写的 ARM64 语义子集，只建模影响这些结果的标志和寄存器。未证明真实硬件、完整 ABI、加载、并发、异常或耗时。

[绑定程序](bind.py)从固定的十份清单各取 16 个寄存器计划，使用 HIA 汇编器重新生成对象，调用独立读取器检查导出名、计划和目标格式，核对历史对象摘要。它从对象正文提取小端指令字，并将完整字序列、算术规格和定理名与通过 Lean 检查的声明逐字比对。macOS 还检查当时使用的两个计时方案及原对象摘要。固定的源程序摘要和原 Z3 请求标识可在[结果](bindings.json)中查到。源文本到算术规格的对应仍需人工核对，Z3 为另一条证据链，这里未重新证明解析器或编译器。

- 两次独立安装各重建 160 个对象。Linux、Android、macOS、iOS 设备和 Windows 的 ARM64 正文在每个计划上相同。32 个计划共 136 个指令字位置，包括 RET。按原始字节去重，得到 96 个对象和 18 种正文。
- 使用 Lean 4.19.0。34 项定理依赖检查只允许 propext、Quot.sound 和 Classical.choice。未使用原生布尔求值或占位证明。这里核对了构建得到的对象，没有执行目标程序。

## 重放

H 指向本仓，R 指向 [Runtime](https://github.com/TrillionniumFoundation/hepta-runtime/tree/27d59ce1f5a782c557491d6177f4e163c477e4d3)，K 为用该修订的 [八工具安装器](https://github.com/TrillionniumFoundation/hepta-runtime/tree/27d59ce1f5a782c557491d6177f4e163c477e4d3/experiments/hia_arm64_native_profile)构建的新私有目录。安装器用完整源码或已核验的前一版工具生成相同文件。LEAN 变量使用 Lean 4.19.0 可执行文件的绝对路径。Linux 主机需 /usr/bin/qemu-aarch64 和 Python 3.12。

```bash
set -euo pipefail
umask 077
D="$H/experiments/hia_arm64_leaf_proofs"
python3.12 -ISB "$R/experiments/hia_arm64_native_profile/install.py" "$H" "$K"
"$LEAN" "$D/Leaves.lean"
python3.12 -ISB "$D/bind.py" "$R" "$K" "$LEAN" | cmp - "$D/bindings.json"
```
