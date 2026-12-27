# 用 HIA 原生校验显式寄存器计划和编码指令

本目录提供 10 个真实的 HIA 纯函数、一个宿主驱动和可离线复核的实验记录。Agent 需要给出完整的步骤、每一步的目标寄存器、指令形式、是否交换左右操作数，以及返回值所在寄存器。组件按计划逐项检查并输出候选指令字节，不替换计划或搜索其他实现。

## 已有实现和新增范围

Hepta 在 `examples/hia_bootstrap/machine_plan.hepta` 中已有原生计划检查。常规计划用含端点的生命区间，输入与输出在同一时刻也算干涉。另有 `scalar_leaf_immediates_native.hepta` 实现单参数 u8 叶函数的寄存器和立即数检查以及发码。这些入口保持原有约束。

本次试验沿用独立的 `hia.external.u64-register-plan.v1`。适用范围是 Linux x86-64 SysV 下 1 至 6 个 u64 参数、单个 u64 结果、无副作用、单块、最多 64 个定义。只允许无符号常量和 64 位 wrap 加减乘。支持调整定义的拓扑顺序，以及在最后一次读取时把第一操作数的寄存器直接作为指令目的地。可用 RAX、RCX、RDX、RSI、RDI、R8、R9、R10、R11，无溢出到栈的分配方案。没有修改生产仓库或默认行为。

## 以 weighted 为例

`example/weighted.hepta` 计算模 2⁶⁴ 的 `x * gain + bias - charge`。合法计划在 RDI 上就地乘加，最后复制到 RAX 并减去 RCX，函数体为 14 字节。

```asm
imul rdi,rsi
add  rdi,rdx
mov  rax,rdi
sub  rax,rcx
ret
```

`example/clobber.plan.json` 仅将第一步目标改成 RSI。此时为了执行双操作数乘法，必须先将 RDI 复制到 RSI，这会在读取 gain 前覆盖它。即使 gain 在此后不再使用，这个计划仍会以 `hia.overlap` 拒绝。若交换乘法输入并同步调整后续位置，便可让 RSI 成为合法的第一操作数。减法禁止交换。

## 责任边界

| HIA 组件 | 检查或产出 |
|---|---|
| plan_input、plan_claim | SysV 参数位置、唯一写入、允许的寄存器和形式 |
| plan_operand、plan_last | 交换条件、定义先于读取、记录最后一次读取，包含返回 |
| plan_overlap | 比较每一对较早值和后续写入，保护仍活跃的值和同点的第二操作数 |
| plan_alu、plan_const | 允许的操作数形式、常量用途、MOV32 精确性及 MOV 编码 |
| plan_rr、plan_imm | MOV、ADD、SUB、IMUL 的 REX、操作码、ModRM 和立即数宽度 |
| plan_return | 确认结果所在寄存器，必要时复制到 RAX，生成 RET |

宿主负责读取身份锁定的源码和计划，调用官方汇编器得到 Core，检查范围与签名，将名字转换为编号，并遍历定义、读者及写入对。传入的步骤顺序决定各定义的位置。参数在位置 0 可用，定义从 1 开始编号，返回占末尾额外一个位置。无读取的值最后使用位置记为 0。常量内嵌位置用 16 表示。寄存器编号采用 x86 编码。宿主只在 HIA 通过前置检查后调用三个受限编码器。

编码函数返回一个 u64。低 32 位按小端存放最多四个指令字节，位 32 至 39 存放其长度，位 40 至 47 指定立即数字节数 0、1、4 或 8。零表示拒绝，2⁴⁸ 表示无须发码。宿主按这个描述拼接原常量的低位字节，最后调用官方 ELF 对象写入器。该方案仍依赖 Python 的遍历、封装、身份验证、链接与验证工具。每个函数最多 70 个 SSA 值，采用逐对检查，未验证整套宿主循环的普遍正确性。尚无独立完整的 HIA 自举后端。

## 证据

- 10 个 `.hepta` 文件合计 255 条 Core 操作。用官方 MACHINE_V3 的显式 cmov 选项构建这些辅助函数，逐个对实际目标文件和最终镜像执行 `validate_safe_core_artifact`。共 50 项义务全部符合预期，包括调用约定非空、边界、栈与寄存器保持、终止、返回值与调用方可观察状态。每个镜像保留 15 秒预算。
- `spec.py` 用独立位段规格对照各个 Core。10 个输入域各自得到 `sat`，10 个返回值差异均为 `unsat`。其中 plan_rr 与 plan_imm 要求寄存器已准入，plan_const 要求内嵌常量使用位置 16，其他形式使用准入寄存器。其余七项没有额外的输入限制。对十个故意写错的 Core，均得到 `sat` 差异。没有为变异件发码或执行。
- 只加载通过上述检查、与 `pins.json` 一致的十个固定辅助函数。调用前后均通过官方 `bind_loaded_safe_core_artifact` 检查密封文件、符号和实际 RX 映射。全套回归对这十个函数作 253,759 次有界调用。**所有辅助函数生成的候选目标均未加载或执行。**
- 原有 49 份与化简后 47 份固定计划共 96 次对照，涵盖 83 份不同 Core、85 份不同计划。指令体与冻结 Python 参考实现和先前记录完全相同，重新封装的 ET_REL 对象也与此前逐字节相同。另对目标字节独立解码并核对模 2⁶⁴ 的稀疏多项式。
- 对 weighted 的三条运算固定原始顺序和寄存器形式，枚举所有 9³ 种目标组合和 2³ 种交换向量，返回位置声明为最后一步目标。5,832 项与 Python 实现的接收、拒绝和实际字节一致。其中 1,344 个有效指令体均通过独立解码及多项式等价核对。2,916 项因交换减法拒绝，1,572 项因寄存器干涉拒绝。枚举仅属于对照测试。
- 另有 31 项错误计划、1,341 项字段及宽度对照，以及相同输入双读、死定义写入和未使用常量检查。覆盖立即数符号扩展边界、9 个寄存器的 REX 组合和返回位置。

证据适用于限定规则、已验证的辅助函数和列出的目标。其可信边界包括宿主、调用约定、求解器、指令模型和装载环境。验收计划不授予任何运行或发布权限。这里没有速度或整语言安全性结论。

## 离线重放

使用 Linux x86-64、CPython 3.12、Git、GNU binutils 2.44、z3-solver 4.15.4.0。令 `CHECKOUT` 指向干净完整的 Hepta 提交 `0ef53ce37e3faf910b85c13d7d74c731cc16f481`。验证前后核对提交、树和 4,555 个文件的原始字节清单。不要设置 HIA 或 HEPTA 环境选择器。若 Z3 安装在单独目录，可在子命令之前加 `--solver-dir` 指向 Python 包的父目录。生成镜像要求与固定摘要匹配。

从本目录运行。第一条命令只进行编译、链接和静态证明，不加载或调用新编译的函数。第二条显式运行固定辅助函数，接收源码与计划并给出静态候选。第三条验证同一源码的错误计划，应返回退出码 2，回执中无候选机器码。

```sh
python3 -I -B run.py --checkout "$CHECKOUT" prove > static.json
python3 -I -B run.py --checkout "$CHECKOUT" inspect example/weighted.hepta example/weighted.plan.json > valid.json
python3 -I -B run.py --checkout "$CHECKOUT" inspect example/weighted.hepta example/clobber.plan.json > refusal.json
```

两份单例回执的候选、拒绝信息和原回执摘要保留在 `example/observations.json`。本机两次完整回归报告逐字节相同。

完整回归还需在同一父目录保留 `scalar-general`、`scalar-compare`、`scalar-fallback`。它们仅用于固定用例和独立对照。报告保留义务的查询摘要和判定，移除会随运行变化的耗时、求解器剩余时限与系统映射标识。

```sh
python3 -I -B run.py --checkout "$CHECKOUT" campaign > reproduced.json
cmp reproduced.json campaign.json
```
