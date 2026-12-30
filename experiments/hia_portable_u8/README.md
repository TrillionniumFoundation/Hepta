# 五个 v2 字节例程的可移植数值接口

针对 [113 路双宿主记录](../hia_arm64_deferred/matrix.jsonl)里 flow 未接受的五个 v2 路径，提供四份完整、可直接送入 hia-cross 的 HIA 汇编文本。两个路径的原文逐字节相同，公用一份适配版。原文均保留原样。这里没有增加直接接收 u8 的后端，也没有把这五项加入原文通过数。

[flow 接口](../hia_cross_native/USAGE.md)要求一个显式导出的纯函数，参数和结果为 u32。前两个原文缺少显式导出且返回 u8。其余三个已有导出，参数和结果仍为 u8。Core 能表示这些原始类型。六目标 flow 的限制出在该发码入口的准入范围。其他 ARM64 标量命令有[独立的准入范围](../hia_arm64_scalar_assembly/README.md)。

| 原文路径 | 新导出和源码 | 预期函数 |
| --- | --- | --- |
| examples/hia_ndu_root_coin/root_coin.hepta | [root_action_u32](root.hepta.inc) | 保留两个完整的 u32，无符号 draw 小于 threshold 时取 1，否则取 4 |
| experiments/hia_arm64_scalar_assembly/portable-v2.hepta | [added_u32](added.hepta.inc) | 返回 (x − 1) mod 256。乘法和减法的结果保留并验证，原文返回的是 added |
| experiments/hia_native_rewrite_proof/before.hepta | [shift_twice_u32](before.hepta.inc) | 先加 14 再加 37，每步取低八位 |
| experiments/hia_native_rewrite_proof/after.hepta、experiments/hia_portable_assembly/example.hepta | [shift_once_u32](after.hepta.inc) | 一步加 51 后取低八位 |

**调用者必须改用新符号和 u32 接口。** 单参数版本先将输入与 255 按位与。对原 ABI 的 0 至 255 完全保留数值，对 256 至 2³²−1 明确定义为输入低八位的扩展。原 u8 Core 入口会拒绝 256。所有新结果均为区间 [0,255] 内的 u32。不能把原有函数指针指向这些不同签名。加、减、乘在模 2³² 运算后取低八位与模 256 的同一运算相容。这个理由不直接适用于除法、比较或右移。

## 实证和限制

- [记录](results.json)按源路径给出。Linux x86-64 和 QEMU 用户态 Linux AArch64 两个固定工具宿主，在 Linux x86-64、Linux AArch64、Android ARM64、macOS 13 ARM64、iOS 16 ARM64 和 Windows x64 六个目标上生成 30 对完全相同的对象。按四份不同原文计为 24 对。另有 72 对拒绝，均返回 2、标准输出为空。包括 30 对原文、12 对仅补导出和 30 对移去新导出声明的控制。两轮完整记录逐字节一致，统计只取一轮。
- [验收脚本](replay.py)对照独立计算、原文 Core VM 和适配版 Core VM。四个单参数路径分别枚举全部 256 个字节值，另用 6 个超出原签名的值验证约定的输入投影。根动作使用 12 × 12 组边界，合计 1,192 组。反例包括把比较方向颠倒、误返回未选中的减法结果和遗漏末次截断。输入 205 时正确加法结果为 0，漏截断得到 256。
- [位向量检查](proof.py)按这四种直线程序的指令语义，对全部 u32 输入检查原文投影、数学定义、每步结果及适配版返回值。另从实际对象读取完整代码段，约束 ABI 寄存器、栈槽及指令字节。逐条恢复常量和栈引用，按受限指令模板计算所有存储结果及返回值，和适配版 Core 比较。所有差异公式求解为 unsat。逐个修改 30 个代码段中的首个常量后均出现语义差异。静态检查不运行任何产物。
- 可信边界包括固定源码、工具、操作系统、QEMU、Core 验证器和解释器、对象读取器、手写指令语义及 Z3。检查只覆盖这些固定代码段，假设正常的调用约定、有效独占栈和正常返回。未证明完整 ISA、链接和装载、所有运行环境、安全性或性能。这里未作手机安装、联网或目标设备实机运行。

## 复验

沿用 [双宿主复验](../hia_arm64_deferred/README.md)的可信 Hepta 根目录 H 及两个静态命令 X、A，需要 Linux x86-64、qemu-aarch64、Python 和 z3-solver 4.15.4。移植文本不需要生成步骤。下面的第一段只用 HIA 工具发码。第二段用 Python 复核固定原文与目标对象。

~~~bash
set -euo pipefail
umask 077
D="$H/experiments/hia_portable_u8"
W=$(mktemp -d)
{ printf 'flow aarch64-linux-android\n'; cat "$D/before.hepta.inc"; } |
  "$X" > "$W/shift.o"

M="$H/experiments/hia_arm64_deferred/matrix.jsonl"
python3 -IB "$D/replay.py" "$H" "$M" "$X" "$A" | cmp - "$D/results.json"
~~~

replay.py 固定两个命令、113 路清单、原始输入和适配文本的 SHA-256。旧树复验时可将 D、M 指向独立实验和清单路径。
