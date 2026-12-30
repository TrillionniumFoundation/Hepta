# 在 Linux AArch64 上构建并运行 u8 前端

[冻结的 v2 前端](../hia_portable_u8_frontend/lower.hepta.inc)和[新增 v1 语法的前端](v1v2.hepta.inc)都由 Linux AArch64 版 HIA 汇编器构建并执行。测试环境为 Linux x86-64 上的 QEMU AArch64 用户态。每个前端分别由 [g3](../hia_arm64_regions) 和工具包内的 hia 从同一份 HIA 源码重建。两者共享部分代码，每次得到相同的完整 AArch64 ELF。[独立编码对照](check_image.py)在赋予执行权限前逐字节比对整个文件。x86-64 的 hia-cross 只参与最后一步的对象比对。

## 接口

前端从标准输入接收一份纯标量程序，输出一份带显式导出声明的 v2 文本，供 hia-cross 的 flow 入口使用。调用方必须改用 port_原函数名_u32 及 u32 参数和结果。输出模块名记录原模块名和签名。原 u8 参数取低八位，原 u32 参数保留全宽，原 u8 加减乘的每一步均按八位环绕。超出 255 的 u8 输入只在新接口上通过投影定义。相同函数名存在链接冲突的可能。

扩展版沿用[上轮的语法和容量约束](../hia_portable_u8_frontend/README.md)，限 Core v8、单函数、单块、纯计算、1 至 6 个参数、至多 40 个操作和 8192 字节输入。v1 的块参数列表必须逐个匹配函数形参的名称、次序与类型，常量使用 const() {"value":255} 这样的标准写法。v2 继续使用 (*) 和 const 255。两者都只接受规范 LF 拼写。[作者脚本](v1.py)修改前端自身的语法规则并重建 HIA 源码，不读取待转换程序。日常转换和发码只用 HIA 工具。

## 重放

令 H 指向可信 Hepta 源码，K 为 Linux AArch64 工具包目录，G3 为 [g3 构建产物](../hia_arm64_regions/README.md)，X 为 Linux x86-64 的 [hia-cross](../hia_cross_native/USAGE.md)。在 Linux x86-64 上准备 qemu-aarch64、Bash 和允许执行的私有临时空间。下列示例生成 Android AArch64 对象，无需执行对象。

~~~bash
set -euo pipefail
umask 077
D="$H/experiments/hia_portable_u8_arm64"
W=$(mktemp -d)
printf '%s  %s\n' a71868a1b5cb3cf7f2723ca209c63bfdbbf9bc118f5cb96cc2cfecc93cdb176b "$K/hia" \
  7a696b52fc78a7f51c7f86280ebc16e1e56f8d92d623a5b253f2fabeb682d6a3 "$K/hia-cross" | sha256sum -c -
qemu-aarch64 "$K/hia" <"$D/v1v2.hepta.inc" >"$W/lower"
printf '%s  %s\n' ce0033aa85eae8ea3e156427cdf3d62bfb3e7dba7d3460f3ea42dbdd332f25fd "$W/lower" |
  sha256sum -c -
chmod 500 "$W/lower"
qemu-aarch64 "$W/lower" <"$H/experiments/hia_line_endings/u8.hepta" >"$W/adapted.hepta"
{ printf 'flow aarch64-linux-android\n'; cat "$W/adapted.hepta"; } |
  qemu-aarch64 "$K/hia-cross" >"$W/work.o"
~~~

[全套验收](measure.py)还需要 Python 3.12 或以上、z3-solver 4.15.4 和 Clang 21。Clang 仅供编码模型核对固定汇编段。下列实验目录可来自独立检出。工具、前端、清单和历史数据的摘要由验收脚本校验。

~~~bash
R="$H/experiments/hia_arm64_regions"
M="$H/experiments/hia_arm64_deferred/matrix.jsonl"
V="$H/experiments/hia_portable_u8_frontend"
P="$H/experiments/hia_portable_u8"
TMPDIR="$W" python3 -IB "$D/measure.py" "$H" "$R" "$G3" "$K" "$M" "$V" "$P" "$X" |
  cmp - "$D/results.json"
~~~

## 证据与边界

[结果记录](results.json)按一轮统计。两次完整复验输出逐字节一致。

| 项目 | 冻结 v2 | 扩展 v1/v2 |
| --- | --- | --- |
| ELF 文件大小 / 函数代码总字节 | 131072 / 76544 | 131072 / 83856 |
| 接受次数 | 17 份 v2 | 同 17 份 v2、17 份等价 v1、5 份原始 v1 |
| 拒绝次数 | 29 个控制和 5 份范围外的 v1 | 同 29 个控制和 10 个 v1 错例 |
| 进入对象校验的案例 | 17 | 22 |

- 17 份 v2 包括 5 个原始路径和 12 个另写的程序。验收器以 Core 渲染出各自的 v1 文本并核对其原始 Core 摘要。每份程序的冻结版 v2 输出、扩展版 v2 输出和扩展版 v1 输出逐字节一致，故相同输出只对照一次。新增 v1 错例包含参数不匹配、关键字混用、常量越界及键重复。
- 另测 5 个仓内 v1 原始路径，来自固定 113 项中的 4 个 exports 和 1 个 entry。mcp-cold-onboarding 的 baseline 和 candidate 均为 (3x + 1) mod 256。negative 是合法但结果不同的 (3x + 2) mod 256。portable-v1 与 portable-v2 对应 (x − 1) mod 256。hia_line_endings/u8 的三参数结果为 (p0 + p1 + p2 − 255) mod 256。
- 汇总的 22 个案例包含 21 份不同原文和 20 份不同 Core。单计仓内的 10 个原始路径，对应 9 份不同原文和 8 份不同 Core。转换结果没有计入任何原文直接发码通过数，也未改变原 u8 ABI 的准入范围。
- 前端 Core VM 上限为 300 万步、1 MiB 托管堆和 128 层调用。AArch64 汇编器和前端的每次 QEMU 进程限制为 10 秒墙钟、20 秒 CPU、2 GiB 虚拟地址空间、8 MiB 栈并关闭 core dump。末段 hia-cross 对照沿用每次 30 秒超时。成功时核对长度和有效输出。拒绝时 VM 返回 0xffffffff，AArch64 程序退出 75 且无输出。上轮 x86-64 程序的拒绝退出码为 2。未观测原生进程全部内部缓冲区。
- 5641 个向量由 Python 数学规则、原文 Core VM 和适配后 Core VM 三方比对。源与适配程序共检查 202 个符号等式。使用实际 AArch64 前端输出，两个宿主的 hia-cross 各生成 132 个对象，逐对完全相同。目标为 Linux x86-64、Linux AArch64、Android AArch64、macOS 13 ARM64、iOS 16 ARM64、Windows x64。102 对复现历史记录，另 30 对来自新增路径。
- 复用[逐值与指令验证](../hia_portable_u8_frontend/validate.py)，检查每个对象的代码段及 132 次常量变异。变异均检出，未使用的常量变化可能不影响返回值。结论依赖受限文法、Core 验证器、编码与指令模型、有效独占栈、Z3 及运行环境。没有运行目标对象、部署到设备、测量性能或证明任意输入的安全性。
