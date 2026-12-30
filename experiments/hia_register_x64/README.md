# HIA 显式寄存器计划与 x86-64 直接对象

一个用 HIA 写成的叶函数汇编器。它把**显式寄存器计划**直接装配为 Linux x86-64 SysV 的单导出 ET_REL。它不推测变量的存放位置、不做优化，也不调用外部工具。上层 Agent 可以提交计划，单独的检查器将最终对象与原 HIA 函数的返回值比较。不允许仅凭成功发码认定等价。

本实验沿用原始 [HIA 饱和加法](https://github.com/TrillionniumFoundation/hepta-runtime/blob/c32867884f7fc2ddceece76ff8965eec79363ab5/experiments/hia_flow_policy/job.json)。[示例计划](saturate.reg)为手写的目标端提案。它先令结果寄存器等于 UINT32_MAX，把两个参数相加，在没有进位时把和写入结果。机器码共 11 字节、4 条指令，没有内部调用或栈帧。没有更改通用前端语法或默认编译方式。

## 构建与使用

用[进程内重建](../hia_inprocess_build)得到 SHA-256 以 5bc24e4 开头的 hia-self。D 指本目录，B 指 hia-self，ROOT 指 [Hepta 574d910](https://github.com/TrillionniumFoundation/Hepta/tree/574d910d65d834909229d92c8a2e42ecd49a7943)。使用可信、独占且可执行的 Linux x86-64 目录。前两步只需要现有可执行种子和源码。

~~~sh
set -euo pipefail
umask 077
W=$(mktemp -d)
"$B" < "$D/assemble.hepta" > "$W/hia-reg"
(cd "$W" && echo "35184be981f40b2e82d543fea90045cfcaec00928233817bf3504af07cbf7040  hia-reg" | sha256sum -c -)
chmod 500 "$W/hia-reg"
"$W/hia-reg" < "$D/saturate.reg" > "$W/saturate.o"
objdump -d "$W/saturate.o"
~~~

[assemble.hepta](assemble.hepta) 是可独立修改的汇编器源文。[generate.py](generate.py) 只用于开发时重生成。两台 x86-64 Linux 主机得到相同的汇编器和饱和加法对象，hia-complete 和 hia-self 的构建产物亦相同。两条构建路线共享发码器。

## 语法与边界

首行为 HIAREG01、参数个数和导出名，以一个 ASCII 空格分隔。导出名 1–63 字节，首位英文字母，其余允许英文字母、下划线和数字。所有行以 LF 结束。全篇最多 4096 字节。第一行指定 1–6 个 u32 参数。r1 到 r6 按顺序映射 EDI、ESI、EDX、ECX、R8D、R9D。r0 对应返回值 EAX，r7、r8 对应临时寄存器 R10D、R11D。只允许读已初始化的值。最多 128 条操作，另加最后单独一行 ret。只使用 32 位无符号整数，算术回绕。

| 形式 | 含义 |
| --- | --- |
| lit rD 1234abcd | 固定八位小写十六进制常量 |
| mov rD rS | 复制 S 至 D |
| inv rD | 对 D 按位取反 |
| add、sub、mul、and、ior、xor，后接 rD rS | D 与 S 计算，写回 D |
| cmp rD rS | 比较 D 与 S，不写寄存器 |
| clt、cge、ceq、cne、cle、cgt，后接 rD rS | 无符号小于、大于等于、等于、不等于、小于等于、大于时复制 S 至 D，其他情况保留 D |

cmp 和 sub 提供六种条件。add 后仅允许 clt 取进位和 cge 取无进位。mov、lit、inv 和条件移动保持条件。其他算术或逻辑运算使条件不可用。未定义寄存器、条件、拼写或超限等均应拒绝。只接受退出 0 并完整核验的结果。没有内存、分支、循环、调用、浮点、向量或栈参数。

## 交叉验证与计时

[独立解码器](register_check.py)重建除正文外的每个 ELF 字节，按实际操作码和寄存器字段解释正文。Z3 检查任意 64 位实参字下的低 32 位输入、按位指令、进位和条件移动以及最终零扩展的 RAX。依赖所建模的指令和调用约定、主机和工具正确性。没有覆盖时序、任意二进制、处理器或操作系统的形式化证明。

[功能记录](observed.json)覆盖 247 个与 GNU as 比较的程序、14 个二元操作的 1134 个有序寄存器组合、220 个返回值等价判断和 25 个格式拒绝。GNU as 只用于测试。需要 Python、z3-solver 4.15.4.0、GNU binutils。额外计时使用 Rust、G++、taskset 和 [hepta-runtime c328678](https://github.com/TrillionniumFoundation/hepta-runtime/tree/c32867884f7fc2ddceece76ff8965eec79363ab5) 检出 RT。计时前验证原件、无分支版和寄存器版各自的对象摘要、与同一原 Core 的返回值等价以及链接后正文逐字节一致。原件和无分支版同时核对 Core 本身。

~~~sh
python3.12 -IB "$D/generate.py" "$ROOT" | cmp - "$D/assemble.hepta"
python3 -IB "$D/check.py" "$W/hia-reg" | cmp - "$D/observed.json"
python3 -IB "$D/stats.py" < "$D/samples.csv" | cmp - "$D/stats.json"
bash "$D/benchmark.sh" "$ROOT" "$RT" "$B" "$W/hia-reg" 6 "$W/bench"
~~~

[原始计时](samples.csv)与[统计](stats.json)来自 Ryzen AI MAX+ 395、逻辑 CPU 6、Rust 1.100.0 和 G++ 15.2.0。六组溢出比例各取一万对数，固定种子 319617。五个版本使用同一个函数指针调用循环，逐个检查全部输入，预热后各跑 35 轮，每轮一百万次调用并核验和。五个位置各占七次。没有删除离群值。Rust 和 C++ 使用本机目标、O3、分离编译，没有跨模块内联。计时含调用和循环开销。

| 溢出占比 | 寄存器版 / 原 HIA | / HIA 无分支 | / Rust | / C++ |
| ---: | ---: | ---: | ---: | ---: |
| 0% | 0.343 | 0.424 | 1.002 | 1.005 |
| 10% | 0.303 | 0.422 | 1.014 | 0.991 |
| 50% | 0.284 | 0.423 | 0.996 | 0.999 |
| 75% | 0.294 | 0.425 | 0.999 | 1.007 |
| 90% | 0.326 | 0.413 | 1.001 | 1.003 |
| 100% | 0.388 | 0.430 | 1.002 | 1.002 |

表中为同轮线程 CPU 时间比值的中位数。此次仅一个函数的显式安排在该机器上接近强对照。调用开销和时钟波动可能遮盖函数体的小差异。没有测量内联场景或说明全局最优。
