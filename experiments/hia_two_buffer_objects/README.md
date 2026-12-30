# 从两个原始缓冲区参数直接生成 AArch64 对象

[上次清单](../hia_fragments/other.json)中 scalar_interval.hia 和 joint_safe_filter.hia 均能产生 Core，但原三缓冲入口和可移植 mutable 接口均拒绝。此处给出独立的[完整 HIA 汇编器源码](objects.hepta.inc)，直接接受这两份文本原件，生成 Linux AArch64 ELF64 可重定位对象。没有在输入中追加工作区参数，也没有把状态码解释成输出长度。

同一源码在 Linux x86-64 和模拟的 Linux AArch64 上分别构建一个静态汇编器。两个汇编器对下述 90 份成功发码输入产生逐字节相同的对象。发码阶段不使用外部编译器或链接器。测试单独使用 Clang 与 LLD 构建固定的[测试调用方](call.c)。

## 接口与条件

- 面向经过 Core 验证的可信单函数 v8/v9 程序，使用显式的 readbuf、mutbuf 参数和 u32 状态。一个对象对应一个原无导出声明的受信入口。为测试链接，生成固定符号 f0，实参分别是输入指针、输入字节数、输出指针、输出字节数。调用方负责分配独立、稳定且足够长的内存。原函数名保留在源码记录中。固定符号无法原样把两份对象同时链接到同一命名空间。
- 沿用 [ARM64 参数与发码器](../hia_arm64_formals) 的框架。新增无符号 u8、u32、u64 和 usize 的受检加、减、乘，布尔取反，i64 的常量、位模式转换、选择及有符号比较。受检溢出和内存越界沿用进程退出 86。仅限独立测试进程，勿作为可恢复错误处理的库函数。
- 宿主程序接收的标准输入是 HIA 文本。每个宿主的输出区是 1 MiB，工作区下限 1 MiB。旧写法要求工作区恰好 1 MiB，导致实际提供 3 MiB 的 x86-64 启动器被拒绝。现仅把这个尺寸判断从相等改成下限，沿用内部 858,112 字节记录预算和 786,432 字节正文上限。

## 实测

| 原文 | 对象字节 | 状态 0 | 预期非零状态 |
| --- | ---: | ---: | ---: |
| scalar_interval.hia | 18,864 | 18 | 18 |
| joint_safe_filter.hia | 11,560 | 4 | 28 |

[独立参考](tw_reference.py) 从验证过的 Core 分配位置，重建机器指令与七节 ELF，另用 Clang 编码[算术锚点](arith.S)。参考模型需要随标志生产者解释进位，初版将 36 个加法后的分支误判为不符，现显式使用带标志的加减和比较操作。完整对象均相符。模型与工具仍共享既有接口和部分编码约定。

[固定测试](results.json) 使用两份原程序的既有 68 个合成输入，含 131,072 行的容量上限。每项都比较独立数学判据、Core VM 和链接后在 QEMU 上调用的实际返回值、整个输出区及输入保持性质。执行只允许通过固定身份和编码对照的本批对象。非零状态均检查输出区未改动。另有 [88 个算术测试](boundary.json)，其中 32 个 i64 比较与布尔取反、28 个正常无符号算术和 28 个溢出控制。9 项不支持的输入拒绝且无输出。

[Checked.lean](Checked.lean) 在 Lean 4.19.0 验证算术层条件。无符号加法先要求 64 位无进位，小位宽再检查高位为零。乘法在 64 位检查高半积，在 8 和 32 位利用完整积可容纳于 64 位的性质。有符号比较由减法的 N、Z、V 关系得到。公理限于 propext、Classical.choice 和 Quot.sound。尚未把指令执行、前端、系统和调用方精化到这套模型。

## 使用与复验

H 是含本目录的可信 Hepta 根目录，R 为 [Runtime 固定版本](https://github.com/TrillionniumFoundation/hepta-runtime/tree/107d40e34acf546bd0f6a9e6d5d83f2cd5d384b8)。X 为 [x86-64 双工具](../hia_dual_rebuild)，N 为 [ARM64 新包](../hia_arm64_formals) 目录。构建使用 Linux x86-64、Bash、GNU 工具和 qemu-aarch64。验证另需 Python 3.12、Clang 21、LLD 和 Lean。

~~~bash
set -euo pipefail
D="$H/experiments/hia_two_buffer_objects"
B="$H/experiments/hia_arm64_regions"
W=$(mktemp -d)
bash "$D/build.sh" "$X/hia" "$N/hia" "$W/bin"
SRC="$R/experiments/weight/hia_b49_scalar_interval_20261222_0b80/source/scalar_interval.hia"
"$W/bin/objects-x64" < "$SRC" > "$W/example.o"
T="$W/bin/objects-arm64"
qemu-aarch64 "$T" < "$SRC" | cmp - "$W/example.o"
python3.12 -IB "$D/author_two.py" "$H" "$B" "$H/experiments/hia_arm64_formals" | cmp - "$D/objects.hepta.inc"
python3.12 -IB "$D/boundary.py" "$H" "$B" "$T" | cmp - "$D/boundary.json"
python3.12 -IB "$D/fixtures.py" "$H" "$B" "$R" "$T" | cmp - "$D/results.json"
lean "$D/Checked.lean"
~~~
