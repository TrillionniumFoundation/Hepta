# HIAREG02 的首次错误与实际编码

[诊断程序](diagnose.hepta.inc)由 Linux [hia-target](../hia_arm64_direct_cli) 或 macOS [hia-maker](../hia_darwin_cross_source) 直接汇编。它读取一份显式寄存器计划，报告首次错误的字节位置、已完成指令数、已定义寄存器与条件状态。正确的计划返回 AArch64 指令字，含结尾的 ret。它不修改输入、不执行产物，也不判断该计划与业务源码是否等价。

例如，以下二元函数只能直接读 w0 和 w1。诊断代码 12 指向第 25 字节，即第 2 行第 11 列的 w3。若需求是两参数相加，Agent 可以把 w3 改为 w1，预期指令字为 0x0b010000 和 0xd65f03c0。随后仍须向核对工具提交原文与改写计划做等价性检查。

```text
HIAREG02 2 sum
add w0 w0 w3
ret
```

## 二进制约定

标准输入直接给出 ASCII 计划原文，不含目标前缀。运行器还有自己的输入上限。HIADIAG2 为八字节魔数，后接六个小端 u64 字段。依次为代码、字节偏移、完成的指令数、w0 至 w9 的位图、条件状态和详情。偏移从 0 开始，可等于输入长度。条件状态 0 表示未设置，1 表示 tst.1，2 表示 cmp。正常返回时详情为后续机器码字节数。失败时仅返回 56 字节头。代码 12 的详情给出未定义的寄存器号，18 和 19 给出越界立即数。其余错误的详情供调试使用。用直接函数接口时输出缓冲区至少 4096 字节。

| 代码 | 名称 | 给 Agent 的提示 |
|---|---|---|
| 0 | `accepted` | Both assemblers agree. Check the plan against its source before selection. |
| 1 | `size` | Use 17 to 4096 ASCII bytes including LF after ret. |
| 2 | `dialect` | Begin with HIAREG02 followed by one space. |
| 3 | `arity` | Use an arity from 1 to 6 and one space before the export name. |
| 4 | `symbol` | Start with an ASCII letter. Continue with letters, digits or underscores. |
| 5 | `header_end` | Use a 1 to 63 byte export name followed by LF. |
| 6 | `return` | End with the single line ret followed by LF. |
| 7 | `budget` | Use at most 128 instructions before ret. |
| 8 | `mnemonic_format` | Use one instruction name, at most seven bytes, then a space. |
| 9 | `unknown_operation` | Use an operation from the leaf.operations list. |
| 10 | `operand` | Use a single space and a W register such as w0. |
| 11 | `register` | Only w0 through w9 are available. |
| 12 | `undefined` | Read an argument or a previously written register. |
| 13 | `immediate` | Supply an unsigned decimal immediate after a single space. |
| 14 | `decimal` | Use at most ten decimal digits with no sign or suffix. |
| 15 | `leading_zero` | Remove leading zeros. Write zero as 0. |
| 16 | `u32` | Use a value from 0 to 4294967295. |
| 17 | `line_end` | End this instruction with LF immediately after its last operand. |
| 18 | `imm12` | Use 0 to 4095 or put the full constant in a spare register with lit. |
| 19 | `imm5` | Use 0 to 31 for an immediate shift. |
| 20 | `condition` | Use cmp before an unsigned comparison. tst.1 supplies eq and ne only. |
| 21 | `missing_return` | Finish with ret followed by LF. |

## 重放

H 和 R 分别是本仓和 [hepta-runtime](https://github.com/TrillionniumFoundation/hepta-runtime/tree/27d59ce1f5a782c557491d6177f4e163c477e4d3) 的绝对路径。OUT 须不存在。Linux 以 Python 3.12、QEMU 用户模式和八工具套件为基准，AS 指向 KIT/hia-target。Mac 使用 Python 3.14，AS 指向签名的 hia-maker，KIT 中使用 [hia-shift](../hia_arm64_leaf_shift) 和套件内同版 leaf.py。签名摘要对应实测 Apple 工具版本。

```sh
set -eu
D="$H/experiments/hia_arm64_reg_diagnostics"
python3 -ISB "$D/build.py" "$AS" "$OUT"
python3 -ISB "$D/check.py" "$OUT/hia-explain" "$KIT" "$R" > "$OUT/test.json"
cmp "$D/results.json" "$OUT/test.json"
```

在完整源码树中也能复算[生成脚本](diagnose.py)的结果。

```sh
python3.12 -ISB "$D/diagnose.py" "$H" | cmp - "$D/diagnose.hepta.inc"
```

[645 次对照](results.json)中，73 份计划各检查 5 个目标，24 份固定错误覆盖 21 类，另对原有计划做 256 次单字节修改。共 386 次被接受，259 次被拒绝。每次与未修改的目标汇编器比对接受状态。每次接受都解读真实对象，逐字节核对代码段，重算指令数、位图与条件来源。两种主机的记录一致。诊断和发码共享语法来源，因此这些对照不能作为任意输入的独立语义证明。
