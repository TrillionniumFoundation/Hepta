# 用 HIA 转换受限 v2 字节运算

[完整前端](lower.hepta.inc)由 Linux x86-64 静态 HIA 汇编器发码，通过标准输入接收一份完整 v2 汇编文本。它读取原声明、构建符号表、检查类型和定义顺序，输出一份带显式 u32 导出的 v2 文本，可交给 [hia-cross 的 flow 入口](../hia_cross_native/USAGE.md)。它未读取输入路径、哈希、样本清单或预置输出。[作者脚本](author.py)仅用现有 HIA Builder 生成前端自身的可审查源码，日常转换和发码无需 Python、C 或 LLVM。

## 接口变化

- 原文的模块名、参数类型和返回类型记录在输出模块名里。例如原函数 root_action 对应模块 abi_native_root_coin_from_u32_u32_to_u8。目标函数名统一为 port_ 加原名再加 _u32，显式导出。调用者须按新声明传参。不同源模块或版本的同名函数会生成同名符号，不能直接链接到同一命名空间。
- 参数和结果的机器接口均改为 u32。原 u32 全宽保留。原 u8 参数读取低八位，原 u8 返回值为 0 到 255 间的 u32。适配输入高于 255 时相当于先投影再按原类型调用，原 Core 并不接受越界 u8 参数。既有调用点不能直接沿用 u8 原型。
- 对每个八位加、减、乘，先以 u32 环绕计算再取低八位。位运算的两个操作数均已处于原位宽。比较使用原位宽的无符号值，选择保留原布尔条件和两个同类型分支。不删除未使用的运算。原 added 例程虽有乘法及减法，最终仍返回加法结果。

## 支持范围

只接受[用例](corpus.py)及仓内五份原文所用的规范拼写。仅有一个函数和一个入口块，零效果，1 至 6 个 u8 或 u32 参数，一个 u8 或 u32 结果。可省略 exports，给出时必须与函数名一致。模块、函数、块、参数和变量名为最多 48 字节的 ASCII 标识符，首字符只能是字母或下划线。必须使用 v2、Core v8、LF、行末换行、两空格缩进、无注释、无空行。参数、操作数之间只用逗号，块参数写成 (*)。

最多 40 个单结果操作，再以 ret 和 end 结束。支持十进制非负 const、int.add.wrap、int.sub.wrap、int.mul.wrap、bit.and、bit.or、bit.xor、六个无符号 compare 谓词及 select。常量必须位宽合法且无多余前导零。布尔值仅由比较产生并作为 select 的条件。未处理调用、多块、内存、其他运算、任意排版或通用语法。输入最多 8192 字节。工作区最少 1024 字节，输出容量最少 65536 字节。每次 emit 最多写 32 个字节，只公开成功时返回的长度，失败时整个缓冲区均不应使用。

## 使用

令 H 指向可信 Hepta 检出，HIA 为 [离线 Linux 汇编器](../hia_dispatch_release)，X 为 x86-64 宿主版 hia-cross。以下仅运行已核对摘要的前端，应用程序只生成对象。可按需要显式改用另一个目标。

~~~bash
set -euo pipefail
umask 077
D="$H/experiments/hia_portable_u8_frontend"
W=$(mktemp -d)
printf '%s  %s\n' 157b4221e22b411d0df81b7f4ab3eddfadf8fad10c9379257bdabfd001b5493e "$HIA" \
  0509d9849004970579408c8db52c07ac2cabf01924055b1827ee94ee96213d60 "$X" | sha256sum -c -
"$HIA" < "$D/lower.hepta.inc" > "$W/lower"
printf '%s  %s\n' 8f48647acab62f62fd7a3beb27782c06d3972a35258e0726426aee45a8455fcd "$W/lower" |
  sha256sum -c -
chmod 500 "$W/lower"
"$W/lower" < "$H/examples/hia_ndu_root_coin/root_coin.hepta" > "$W/adapted.hepta"
{ printf 'flow aarch64-linux-android\n'; cat "$W/adapted.hepta"; } |
  "$X" > "$W/root.o"
~~~

## 复验与结论

使用 Linux x86-64、qemu-aarch64、Python 3.12 或以上和 z3-solver 4.15.4。A 为 Linux AArch64 宿主的静态 hia-cross。D、P、M 也可以指向独立目录中的本实验、[上轮实验](../hia_portable_u8)及[113 路清单](../hia_arm64_deferred/matrix.jsonl)。临时目录应私有并允许执行。

~~~bash
P="$H/experiments/hia_portable_u8"
M="$H/experiments/hia_arm64_deferred/matrix.jsonl"
TMPDIR="$W" python3 -IB "$D/validate.py" "$H" "$M" "$HIA" "$X" "$A" "$P" |
  cmp - "$D/results.json"
~~~

[两轮逐字节一致的记录](results.json)按一次复验统计。

| 问题 | 实测 |
| --- | --- |
| 能否直接读取指定原文 | 5 个路径全部成功，含 4 份不同原文 |
| 能否处理新的表达式 | 12 份新程序成功，含更名、不同常量、混合位宽、6 参数、6 个谓词和 40 步边界 |
| 非法或超范围输入 | 29 个案例，前端 VM 返回 0xffffffff，原生前端退出 2 且标准输出为空 |
| 数学对照 | 2,869 组输入，独立 Python 数值预期、原文 Core VM 和适配 Core VM 一致 |
| 目标对象 | 两种工具宿主分别发码，Linux x86-64、Linux ARM64、Android ARM64、macOS ARM64、iOS ARM64、Windows x64 共 102 对完全一致 |
| 位向量检查 | 17 个程序逐结果对应，102 个实际代码段按模板检查，修改 102 处首个常量均检出差异 |

[验证器](validate.py)重建前端，逐例将前端 Core VM 成功时的有效输出与 Linux x86-64 原生前端的 stdout 比较。它检查原始和适配的接口、每个变量及返回值的位向量等价性。每个源程序的每个参数在模型中均为任意 32 位向量，原 u8 参数按低八位解释。两个宿主仅指末段的跨目标工具，未在 AArch64 上运行本前端。工具宿主分别为 Linux x86-64 和 QEMU 用户态 Linux AArch64。

[代码段检查](decode.py)在上轮受限模型上补足参数载体、比较和位指令，要求匹配实际指令、栈槽、序言和尾声。差异公式均为 unsat。修改常量的检查覆盖未使用的值，不能由此推断每个变异都会改变返回值。目标对象没有运行或部署。证明依赖固定文法和样本、解析器、解释器、对象读取器、指令语义、有效独占栈和 Z3。未证明任意输入、完整 ISA、链接装载、设备运行或性能。此入口是显式转换步骤，原有跨目标汇编器的 u8 准入范围与外部 ABI 均未更改。
