# HIAREG01 的原生 ELF 检查器

[check.hepta](check.hepta) 直接读取目标文件并核对字节，导出符号名和参数个数由调用方独立指定。它不读取寄存器计划正文，不调用汇编器或 Python 解释器。开发辅助程序 [generate.py](generate.py) 从受限的作者语法生成这份 HIA 源码。检查器只认识下述单一 Linux x86-64 SysV 叶函数格式，任意其他 ELF 不在本实验范围内。

## 输入和输出

标准输入依次为一行 ASCII 和原始目标文件。首行由 HIAREG01、一个空格、1 至 6 的一位十进制参数个数、一个空格、预期符号名、LF 组成。符号名 1 至 63 字节，第一位为英文字母，其余允许英文字母、数字和下划线。调用方需从可信接口约定取得两个预期值，尤其不能从对象自行推断参数个数。参数个数是调用时允许读取的输入寄存器集合，不要求全部用到。

成功退出 0，输出 64 字节记录和已检查的原对象逐字节副本。若继续处理，应使用这份副本，以免再次打开的对象发生变化。格式或语义边界拒绝返回 2，无标准输出。输出容量不足返回 3。调用方必须丢弃任何非零状态的结果。记录没有签名或授权作用。下表每行字段为 8 字节，除首项外均为无符号小端整数。

| 偏移 | 内容 |
| ---: | --- |
| 0 | ASCII HIAOKR01 |
| 8 | 预期 u32 参数个数 |
| 16 | 已核实的导出名长度 |
| 24 | 原对象字节数 |
| 32 | .text 字节数。代码位于原对象偏移 64 |
| 40 | 实际指令数，含最后的 ret |
| 48 | 离开时已定义寄存器位图，位号采用 x86 硬件编号 |
| 56 | 可用的条件类别。0 表示不可用，1 表示只允许进位或无进位，2 表示六种无符号条件 |

## 边界

- f0 核对总长与接口，在写回前检查输出容量。f1 至 f3 从对象实际长度定位末尾六个节头，用受限正文长度推算各区域，逐字段核对 ELF 文件头、节表、符号表、字符串、空条目和对齐填充。只允许一个导出符号、一个完整正文、空的 .note.GNU-stack，因而没有重定位记录、隐藏尾部或额外节。文件中的偏移仅用来比较。
- f4 按硬件编号标记 EDI、ESI、EDX、ECX、R8D、R9D 的前若干项。f5 和 f6 从真实字节解码 REX、操作码、ModR/M 和立即数，限定 EAX 与六个参数寄存器、R10D、R11D。只有 mov 和立即数能初始化寄存器。条件移动须同时能读源和旧目标。cmp 和 sub 提供六种无符号条件，add 后仅允许进位和无进位。mov、立即数、按位取反与条件移动保持条件，其余允许的运算将其清空。
- 最多 128 条操作，另加一条无前缀的末尾 ret。要求 EAX 已定义。只允许寄存器和立即数运算，没有显式内存操作、调用、跳转或栈帧修改。**ret 本身隐式读取调用方栈上的返回地址并调整 RSP**。调用方必须提供有效返回栈与约定的参数。正文最多 769 字节，对象输入上限 1,600 字节，含头的输入最多 1,675 字节。

## 复现

使用可信、私有、可执行的 Linux x86-64 工作目录。E 为 [Hepta 574d910](https://github.com/TrillionniumFoundation/Hepta/tree/574d910d65d834909229d92c8a2e42ecd49a7943)，R 指已有 HIAREG01 实验目录，内含 assemble.hepta、saturate.reg、register_check.py、check.py。D 指本目录。B、C 分别为已核验的 hia-self 和 hia-complete。下面先只用 HIA 种子构建，核对固定摘要后才运行检查器。运行示例所需的 shell 命令只做拼接和比对。

~~~sh
set -euo pipefail
umask 077
W=$(mktemp -d)
"$B" < "$D/check.hepta" > "$W/hia-reg-check"
"$B" < "$R/assemble.hepta" > "$W/hia-reg"
(cd "$W" && sha256sum -c - <<'SUM'
5da8f3ba469cc3e9d0cb2d29795a207b1e561a92cf830b2a98cc73e6fa92c955  hia-reg-check
35184be981f40b2e82d543fea90045cfcaec00928233817bf3504af07cbf7040  hia-reg
SUM
)
chmod 500 "$W/hia-reg" "$W/hia-reg-check"
"$W/hia-reg" < "$R/saturate.reg" > "$W/saturate.o"
{ printf 'HIAREG01 2 flow_saturate\n'; cat "$W/saturate.o"; } |
  "$W/hia-reg-check" > "$W/receipt"
tail -c +65 "$W/receipt" | cmp - "$W/saturate.o"
~~~

[构建对照](build.json)使用两个旧入口生成相同的 53,933 字节检查器、53,391 字节裸代码和相同的寄存器汇编器，逐字节核对启动封装。还在宿主 Core VM 中观察六个输出窗口，覆盖记录、对象首尾、输出容量不足和拒绝路径。两条构建路线共用发码实现，仍需信任旧种子。

复核脚本使用 CPython 3.12、Hepta 测试依赖、libseccomp.so.2。ZPY 指向安装了 z3-solver 4.15.4 的 Python 解释器。运行前清空 HEPTA_HIA_ 开头的选项。脚本对原生子进程沿用已有系统调用和资源限制。只运行固定构建工具及检查器，从不执行待检对象。

~~~sh
python3 -IB "$D/generate.py" "$E" | cmp - "$D/check.hepta"
python3 -IB "$D/build.py" --root "$E" --register "$R" --seed "$B" --complete "$C" \
  --work "$W/new" --reference-object "$W/saturate.o" | cmp - "$D/build.json"
"$ZPY" -IB "$D/verify.py" --root "$E" --register "$R" --build "$W/new" | cmp - "$D/verified.json"
"$ZPY" -IB "$D/induction.py" --root "$E" | cmp - "$D/induction.json"
~~~

## 证据强度

[差分回放](verified.json)覆盖 380 份合法对象。原有 247 份程序的对象流摘要与原实验相符，另有 132 份边界程序和饱和加法示例。逐件核对 Python 独立解码、HIA 结果记录、定义位图、条件类别及对象原字节。覆盖 14 种二元操作的 1,134 个有序寄存器组合、所有 1 至 128 的操作数目和所有 1 至 63 的符号长度。Python 模型另对其中 220 例检查返回值等价性。42 个对象或接口不匹配及 9 个输入头格式错误均拒绝且无输出。

[归纳检查](induction.py)读取真实 check.hepta 的已验证 Core，符号求值 f4、f5 和 f6 的 49 个基本块。使用符号字节数组、64 位无符号运算和独立的指令契约，逐项检查入口状态、读取与位移界限、可读寄存器和条件类别的保持、唯一末尾返回、一步解码结果。五个否定命题在 Z3 的 QF_AUFBV 模型下都得到 unsat，三条可达性对照得到 sat，见 [induction.json](induction.json)。

归纳前提是 f0 已提供合法的正文区间和参数个数，位置不超过正文末尾，末尾不超过输入长度。入口按参数位置定义寄存器。每个继续步骤都与指令契约一致，严格推进位置，保持上述不变量，操作计数增加一且不超过 128。唯一非零退出要求最后一个字节是 ret 且 EAX 已定义。因而这些单步性质可沿本模型内的整段正文延续。

形式化部分不覆盖 f0 至 f3 的封装与布局、HIA 自身到机器码的正确性、处理器和操作系统、动态链接或外部调用环境。它也不证明符合编码条件的对象一定符合用户的算法意图。需要结果正确性时，仍须将具体对象的返回值模型与可信的原始函数或规格比较。
