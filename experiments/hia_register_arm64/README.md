# HIAREG01 的 Linux AArch64 直接对象

[assemble.hepta](assemble.hepta) 用 HIA 读取[原始显式寄存器计划](../hia_register_x64/README.md)，直接写出小端 AArch64 ELF64 ET_REL。汇编器负责指令、符号、映射符号 `$x`、节表和对齐。生成对象时不启动外部进程。原有 x86-64 汇编器保留，同一计划可以分别交给两个后端。

## 直接使用

在可信私有、可执行的 Linux x86-64 目录中运行。D 指本目录，R 指相邻 hia_register_x64，B 为 [hia-self](../hia_inprocess_build/) 可执行种子。E 指 Hepta 完整检出，实测使用 574d910 的作者工具和 ARM64 启动源。

~~~bash
set -euo pipefail
umask 077
W=$(mktemp -d "$PWD/reg.XXXXXXXX")
"$B" < "$D/assemble.hepta" > "$W/hia-reg-arm64"
(cd "$W" && sha256sum --check - <<'SUM'
f59de527ae018eab37ac774c3a8851e090775f83168b581616f5247f38d9a764  hia-reg-arm64
SUM
)
chmod 500 "$W/hia-reg-arm64"
"$W/hia-reg-arm64" < "$R/saturate.reg" > "$W/saturate.o"
(cd "$W" && sha256sum --check - <<'SUM'
b48d5376e1bafeffee22ccedd949329796385797e35bba7968272387ab567cbf  saturate.o
SUM
)
~~~

输出是待链接的单导出叶函数。只接受退出码 0 且完整核验的结果。该 x86-64 宿主程序的格式拒绝通常为退出码 2，后述 ARM64 宿主封装为 75。拒绝时丢弃全部输出。普通 HIA 源文到显式提案的选择由上层完成。

## 计划与 ABI

首行是 `HIAREG01 2 flow_saturate` 这样的接口声明。所有行单个 ASCII 空格分隔，以 LF 结尾。导出名长 1 至 63，首位英文字母，之后可有数字和下划线。全篇上限 4096 字节。允许 1 至 6 个 u32 参数，1 至 128 个操作，最后单独一行 `ret`。每次读取都要求寄存器已定义。只允许 `mov rD rS` 和 `lit rD 1234abcd` 初始化新寄存器。常量用八位小写十六进制。

| 逻辑位置 | AAPCS64 寄存器 |
| --- | --- |
| r1 至 r6 | W0 至 W5，按声明个数初始化 |
| r0 | W9，最后复制到 W0 |
| r7 和 r8 | W10 和 W11，开始时未定义 |

`add sub mul and ior xor` 将两个操作数的低 32 位结果写回左侧。`inv` 就地按位取反。`cmp` 只比较，不写寄存器。条件移动 `cxx rD rS` 满足条件时选择 S，否则保留 D。二者都要已定义。

| 最近一次条件来源 | clt | cge | ceq | cne | cle | cgt |
| --- | --- | --- | --- | --- | --- | --- |
| cmp 或 sub | LO | HS | EQ | NE | LS | HI |
| add | CS | CC | 拒绝 | 拒绝 | 拒绝 | 拒绝 |

ARM 的减法 C 表示无借位，加法 C 表示有进位。减法比较使用运算前的操作数。加法后的 clt 取进位，cge 取无进位。mov、lit、inv 和 CSEL 保持条件。乘法与按位二元操作清空计划可用的条件，即使处理器仍保留旧标志。字面数通过一条 MOVZ 或 MOVN，或一对 MOVZ 和 MOVK 生成。最多 258 条机器指令，共 1032 字节，含返回复制和 RET。无分支、调用、显式数据内存访问或栈帧，依赖调用方提供有效的 X30 返回地址。

## 重放

实测使用 Python 3.12、带 z3-solver 4.15.4.0 的 Python 3.14.4（ZPY）、GNU Awk 5.3.2、Clang 与 LLD 21.1.8、QEMU user 10.2.1。临时目录应允许可信程序执行。测试只执行内置的合成函数，且事先核对实际机器码。不要将验证脚本改作未知对象的运行器。

~~~bash
export TMPDIR="$W"
python3.12 -IB "$D/generate.py" "$E" | cmp - "$D/assemble.hepta"
"$B" < "$R/assemble.hepta" > "$W/hia-reg"
chmod 500 "$W/hia-reg"
bash "$D/arm_host.sh" "$E" "$W/arm"
"$ZPY" -IB "$D/verify.py" --x64-root "$R" --x64 "$W/hia-reg" \
  --arm64 "$W/hia-reg-arm64" --arm-host "$W/arm/reg-arm64" | cmp - "$D/verified.json"
~~~

[generate.py](generate.py) 只在编辑和重生成 HIA 源文时使用。[arm_host.sh](arm_host.sh) 复用 [ARM64 CLI](../hia_a64_cli/) 的源代码启动到 stage0，之后在 QEMU 中自举三代，三代完整程序均与 stage0 逐字节一致。该 ARM64 CLI 又从同一份 assemble.hepta 生成 131072 字节的 ARM64 宿主程序。其完整映像与仓内独立模型一致。省略 arm_host.sh 和 --arm-host 仍可单测 x86-64 宿主，报告将不含 arm_host 项。

[验证报告](verified.json) 的 340 个对象包括原 247 例、全部 1134 个二元有序寄存器组合、跨字面数和 MOV 等保留条件、所有符号长度及最大正文。两种宿主的 ARM64 对象逐字节相同。45 个非法输入均被两个宿主及原 x86-64 后端拒绝。Clang 只汇编测试参考和调用桩。逐个比较 .text，LLD 链接后另核对函数未变，QEMU 下每个程序跑 64 组输入，与独立计划解释器核对完整 X0，共 21760 次。

[arm_read.py](arm_read.py) 重新构造 ELF 并解码实物。对任意 32 位减数和被减数，先用位向量证明带进位加法与减法结果、进位和上述六个条件的对应，再将该引理用于复合程序。Z3 对每组实际 x86-64 和 ARM64 返回值模型检查任意 64 位实参字下的差异，340 个查询均为 unsat。另有规格比较 234 个 unsat 和一个预期 sat。反例来自误用 clt 的饱和加法提案。它可被两个后端一致装配，但输入 1 和 2 时会返回 UINT32_MAX。正确 carry、forward、reverse 版本正文分别为 20、24、28 字节。

## 可选的 Agent 对照

使用已在可信目录装配好的 hepta-runtime 实验 hia_checked_register_policy。HOME_TOOL 指该实验 stage.py 的输出目录，EXP 指 Runtime 的 experiments 目录，HIA 指摘要前缀 e4ff3f3 的 hia-self-whitespace。脚本只通过本地 stdio 调用已有工具，收集提案，再独立汇编 ARM64 对象。没有改动工具选择规则、部署服务或执行该路径的候选。

~~~bash
"$ZPY" -IB "$D/against_policy.py" --home "$HOME_TOOL" --arm64 "$W/hia-reg-arm64" \
  --hepta-root "$E" --checker "$R" --experiments "$EXP" --hia "$HIA" --reg "$W/hia-reg" \
  | cmp - "$D/policy.json"
~~~

[结果](policy.json) 记录 65 次真实 RPC、53 个任务和 9 个无效请求。122 份候选均得到与 x86-64 等价的返回值模型。与原 Core 比较时 121 份未发现差异，1 份得到预期反例。此处未在 ARM64 上重新排序。跨架构返回值等价不能代替算法规格验证。

## 范围

以上覆盖受限的无符号寄存器叶函数。依赖所建模的 ISA、调用约定、可信种子和验证工具。未证明整个汇编器的全域正确性，未测试物理手机、安装许可、真实性能或其他操作系统。QEMU 结果只用于功能对照。
