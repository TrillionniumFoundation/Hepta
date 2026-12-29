# 将已核验的整循环发射为 AArch64 ELF 对象

目标是 Linux AArch64 的 AAPCS64。与[原实验](LOOP.md)相同，业务 Core 为单导出、无副作用的 u32 或 u64 回绕加减左折叠。每个参数按原顺序使用一次。外层归约方式由调用者指定。导出 `fold_loop` 的原型如下。

```c
#include <stdint.h>
uint64_t fold_loop(const void *unused, const uint64_t *table, uint64_t count);
```

x0 的传入值忽略，x1 指向表，x2 为行数。仅对 32768 行进行计算，其他行数在读取前返回 0。调用者保证普通调用与返回地址有效，正确行数时表的 1572864 字节可读、稳定、8 字节对齐，末地址不回绕。每行六个小端 u64 槽，按元数取前 2 到 6 个，采用相应低位。stream 初始值为零，累加各行结果。chain 用 0x12345678 开始，先把上一行结果异或到本行第一项。u32 结果零扩展。两个版本都不调用其他函数或写入表。

## 选择和核对

- [显式发射器](arm_loop.hepta) 接受已填好策略字节的 18 字节包。它根据模式、宽度、元数、运算和策略直接编码 A64 的 LDR、ADD、SUB、EOR、ORR 及循环控制，沿用[原 HIA ELF 写入器](../hia_a64_leaf/object.hepta)的 f3 到 f9。每份产物为单符号、无重定位的 ET_REL。
- [冻结版本](frozen_arm_loop.hepta) 接受[未填策略的查询](LOOP_POLICY.md)，在 HIA 内完成建议与发射。它的输出必须与同一明确策略的整个对象一致。原训练数据采自 Linux x86-64，其选择只用于检验语义可携性。未测 ARM 最优策略。
- [独立检查器](arm_loop.py) 将实际业务 Core 绑定到逐字节对象记录。重新解析物理 ELF、函数边界、访存模式、操作数、计数器和分支位置，用 QF_BV 检查每个循环的单步归纳关系。表读取及计数的数学条件沿用 x86 试验。翻转算术方向必须出现反例，破坏向后分支必须被拒绝。

## 复核

与[原实验](LOOP.md)使用相同的 Linux x86-64 编译器 X、Python 3.12 及 Z3 环境。Node.js 22 可独立重放记录。QEMU 使用与 `typed_linux.py` 相同的固定版本及摘要。

```sh
set -eu
umask 077
D="$(mktemp -d)"
node replay_arm_loop.cjs > "$D/reference.json"
cmp "$D/reference.json" arm-loop-v8.json
python3 -IB trial_arm_loop.py "$X" --qemu /usr/bin/qemu-aarch64 > "$D/native.json"
```

省略 `--qemu` 时只运行已核验的宿主工具、静态分析与测试映像重建。V8 参考脚本直接解释 HIA 源和受限 A64 指令，并独立构造 ELF、输入及调用结果。每个函数分别使用行数 0、32767、32769、UINT64_MAX 和 32768。原生发射的 496 个显式对象和 248 个冻结对象均通过核对后，独立的主机脚本将原始指令放入静态调用映像。各函数有 128 字节槽，表只读，结果区可写，栈不可执行。执行前检查整个映像摘要。QEMU 调用经过 BLR，返回时检查栈指针，最终比较 19840 字节记录。模拟器观测不等于物理设备运行或硬件性能数据。

[主机发射、符号核验与 QEMU 运行记录](arm-loop-native.json)
