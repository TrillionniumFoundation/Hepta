# 区间选择器的独立位向量复验

对 [四张显式计划](../hia_interval_choices) 的六段固定正文逐字节解码。把 3 个输入声明为完全自由的 64 位位向量，分别翻译两份 Core 和一条独立分段规则，用 SMT-LIB QF_BV 询问是否存在不同的返回值。没有浮点运算、端点合法性假设或抽样代替全域查询。

**Linux、Python 3.12.16 实测**。Z3 4.15.4.0 和 cvc5 1.3.1 各自对 7 个等价性问题返回 unsat，对 24 个固定反例问题返回 sat。每个查询使用全新的求解器实例。另通过 Z3 CLI 回放整批增量脚本，逐项一致。结果见 [observed.json](observed.json)，包含输入、每个独立查询及整批脚本的 SHA-256，逐项列出求解器结果。七项单元测试通过。未加载或执行这些机器码。

## 运行

在仓库根目录使用保留 LF 的可信检出。PROVERS 指向安装了上述两个 Python wheel 的受信目录。已在 Python 的正常环境中安装时，可用 `python3 -I -B "$D/dual.py"` 代替带 --provers 的命令。

```sh
set -euo pipefail
D=experiments/hia_interval_smt
python3 -I -B -S "$D/test_prove.py" -v
python3 -I -B -S "$D/dual.py" --provers "$PROVERS" | cmp - "$D/observed.json"
```

`prove.py` 和单元测试只用标准库。无参数时输出查询清单及预期结果。以下示例允许独立检查实际公式。批量模式使用 push/pop，要求命令行求解器支持增量求解。--check 只核对从标准输入收到的 31 行状态与顺序，不认证状态来源。它不能替代双求解器重跑。

```sh
python3 -I -B -S "$D/prove.py" --one armmax
python3 -I -B -S "$D/prove.py" --one win26_half_equal
python3 -I -B -S "$D/prove.py" --smt2 |
  "$PROVERS/bin/z3" -in -smt2 |
  python3 -I -B -S "$D/prove.py" --check
```

## 输入与证明范围

- 输入固定在 Hepta [b7e6437](https://github.com/TrillionniumFoundation/Hepta/commit/b7e64374415e7022c32462f183d14c9fd9be3e88)。从 `hia_interval_choices/model.py` 仅按数据读取 REFERENCES 中六段十六进制字串，不导入原解码器、不调用 simulate、不使用原有 504 类划分或反例表。检查 16 条对象记录各自登记的正文长度和摘要、计划头、Core、源参数顺序、计划行数。未重建对象或证明整个封装。Windows x64 的实际寄存器绑定直接按其 ABI 检查，同一计划的原始文本仍列 SysV 入口。
- 以 [上游 29 操作 Core](../hia_interval_source/INTERVAL_SELECTOR.core.json) 为准，重建 27 操作的两处 SSA 变换，按受限语法回印两份 v2，分别核对每个源码字节及两份规范 Core 摘要。独立翻译常量、无符号比较、布尔和选择。单独的 core_rule 查询检查两份 Core 和规格的一致性。其余六个全域查询各自比较实际正文与规格及两份 Core。每项都只有一条差异断言，覆盖 2¹⁹² 组输入。
- 规格仅使用整数位型。正负零都映成 0，其他位型不变。父动作超过 5 时返回 7。否则任一规范端点超过 1 的编码返回 6，逆序返回 8。合法区间只在动作 4 且下界严格高于半点时转为 5，或动作 5 且上界严格低于半点时转为 4。
- x86-64 只接受读写寄存器的 MOV、CMP、XOR、CMOV 与末尾 RET。显式处理写 32 位的零扩展、立即数符号扩展、减法溢出及有符号与无符号条件。AArch64 只接受 MOVZ、CMP、特定 TST、CSEL、CSINC、CCMP 与末尾 RET。条件比较保留全部四位 NZCV 的取值路径，包括前提不成立时的立即标志。
- 每次解码都静态拒绝未初始化寄存器读取、未定义条件、任何越界写寄存器、数据访存及提前返回。下表的写集只列通用寄存器，状态标志允许改写。x86 假设调用者提供有效返回槽且 RET 正常弹出，ARM 假设 X30 有效。ARM 使用目标间保守的可写交集，排除 x18。栈、内存、PC 与调用者环境没有进入求解公式。

| ABI | 输入 | 写入通用寄存器 | 正文 |
|---|---|---|---|
| SysV AMD64 | RDI、RSI、RDX | RAX、RCX、RDX、RSI、R8 | p26 为 113 B，p27 为 118 B |
| Microsoft x64 | RCX、RDX、R8 | RAX、RDX、R8、R9、R10 | p26 为 114 B，p27 为 119 B |
| ARM64 | X0、X1、X2 | X0 至 X7、X9 | arm23 与 armmax 各 92 B |

## 非等价对照

每个正文的四个对照都先修改实际指令字段，再从第零字节重新解码，要求仍满足寄存器写集与指令数量约束。SAT 查询同时固定下表输入、规格结果、两份 Core 结果、原机器码结果和修改后的错误结果。H、O、Z 分别表示 0.5、1、负零的 binary64 编码，O+1 为紧邻 1 的下一编码。

| 对照 | 父动作、下界、上界 | 正确值 → 错误值 |
|---|---|---|
| minus_zero | 0、Z、0 | 0 → 6 |
| half_equal | 5、H、H | 5 → 4 |
| action_first | 6、O+1、0 | 7 → 6 |
| bounds_first | 0、O+1、0 | 6 → 8 |

两套求解器共用本目录的位向量翻译，未以独立证明内核检查 UNSAT 证明。信任边界包含固定输入、已登记正文与对象的对应关系、Python、手写指令语义、规格解释、求解器及合规调用方。本次结果限于固定叶函数及上述可观察结果，不推广到任意 HIA、真实 CPU、系统装载、并发、异常、内存安全或性能。
