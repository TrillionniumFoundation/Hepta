# HIA 单块 u64 寄存器计划与双求解器复核

这是独立、默认关闭的开发实验。它把自动规划、显式计划汇编和成品验证分开。输入来自 Hepta 的 HIA 汇编前端，结果是 Linux x86-64 SysV 的 ET_REL 对象和由 GNU ld 链接的 ET_DYN 共享库。全部实验只分析字节，未加载或执行任何候选代码。没有更改 Hepta 检出、原有 u8 验证标准或运行时准入。

## 静态结果

47 个不同程序覆盖 1 至 6 个参数和 Core v8/v9。其中含 36 个按固定规则生成的共享子表达式图。另有 2 个替代计划。49 对对象及镜像各通过 5 项 Z3 义务，合计 245 项。独立 cvc5 对同一批 49 对成品均未找到返回值差异。21 个负控如期拒绝。将 weighted 的最后一次减法改成加法、重新打包并重新链接后，双求解器均判定存在差异。输入 (7, 6, 9, 2) 时正确值为 49，改错后的值为 53。

| 实例 | 通用直接后端的 .text 字节 | 自动计划的 .text 字节 | 观察 |
|---|---:|---:|---|
| weighted | 277 | 14 | 4 个参数，3 次算术 |
| shared | 278 | 18 | 一个乘积的两个消费者 |
| bounds | 475 | 54 | 相同机制关闭立即数后为 76 字节 |
| peak9 | 516 | 46 | 活跃值占满 9 个寄存器 |
| reschedule | 568 | 56 | 源序要求第 10 个寄存器，重排后只需 9 个 |
| limit64 | 1692 | 196 | 64 次运算 |
| 47 个原始实例合计 | 25,524 | 2,908 | 替代计划不重复计入 |

对照取同一 Core 经原版 `emit_program_machine` 生成的整段代码，包含通用内部函数、公开 ABI 包装和异常路径。这里的叶函数没有这些通用结构。表中只计机器指令区，未计 ELF 元数据、填充和动态表。没有测量运行时间，不能推断加速比或跨语言性能排名。

## 复算

从本目录运行。使用干净完整的官方 Hepta 提交 `3f622aba742181d329ff87e59e1868bad097c658`。将环境变量 `CHECKOUT` 设为检出目录。主入口要求 Git、Python 和标准路径下的 GNU ld、GNU objdump，使用 `z3-solver==4.15.4.0`。隔离复核另需 `cvc5==1.3.1`。实测 GNU binutils 2.44，主流程 CPython 3.12 和 3.14，cvc5 流程 CPython 3.12。不同工具构建的二进制摘要可能不同。

如求解器安装在解释器环境外，主脚本在子命令前、独立脚本在报告名后加 `--solver-dir`，后接对应 Python 软件包的父目录。主脚本要求 Python `-I -B`，环境中不应设置 `HIA_*` 或 `HEPTA_*` 选择器。它在运行前后校验 Git 提交和树、4,564 个文件的原始字节清单、输入及工具摘要。

```sh
# 直接复核留档的 49 对原始字节，不再生成计划或链接。
python3 -I -B scalar.py --checkout "$CHECKOUT" recheck campaign.json > replay.json
python3 -I -B crosscheck.py campaign.json > arithmetic.json

# 从头生成整个静态实验，含负控。可用 --weighted 指定同一份源文件。
python3 -I -B scalar.py --checkout "$CHECKOUT" campaign > regenerated.json
cmp regenerated.json campaign.json
```

`campaign.json` 嵌入所有待验源文件、规范 Core、计划、ET_REL 十六进制、压缩并 Base64 编码的完整 ET_DYN、五项查询各自的摘要、反汇编和控制试验记录。`recheck.json` 与 `cvc5.json` 分别绑定该报告的 SHA-256。只复算 cvc5 时无须 Hepta 或 Z3。重放只检查已保存的正例，重新运行 campaign 才复测所有拒绝行为。字节级 cmp 还要求相同工具构建及压缩实现。

### 单个 Agent 计划

```sh
src=../six-targets/weighted.hepta
python3 -I -B scalar.py --checkout "$CHECKOUT" propose "$src" > candidate.json
cmp candidate.json weighted.plan.json
python3 -I -B scalar.py --checkout "$CHECKOUT" build "$src" --plan candidate.json --out trial > built.json
python3 -I -B scalar.py --checkout "$CHECKOUT" verify "$src" --object trial/program.o --image trial/program.so > checked.json
```

`trial` 必须是检出之外的新目录。只在所有检查成功后写入输入、规范化计划、两份 ELF、回执与 5 个独立的 SMT-LIB 查询。可用相同版本的 z3 命令逐个读取 `obligation-0.smt2` 至 `obligation-4.smt2`，预期依次为 sat 和四次 unsat。查询本身基于已构建的模型。复核实际字节应使用 verify 或 recheck。

在 `propose` 后可按上下文直接编辑计划，也可由 Agent 整体构造。只接受一个无副作用的原始 Core 函数、一个块、1 至 6 个 u64 参数、一个 u64 返回值和 0 至 64 个定义。定义可以是常量，或模 2⁶⁴ 的加、减、乘，依赖可任意共享。原语不含内存访问、分支、循环或函数调用。

- 顶层绑定 schema、规范 Core 的 SHA-256、函数名、steps 和 return_from。每个 SSA 定义恰好出现一次，按拓扑顺序排列。逐步给出 value、target、form 和布尔 swap。
- `reg` 使用寄存器双操作数。目标只能是空闲寄存器或已至最后一次使用的左操作数。加法、乘法可交换操作数。若目标另选空闲寄存器，汇编器先将左值复制到目标。最后从 return_from 复制到 RAX，若已经在 RAX 则无需复制。
- `mov32` 将无符号 32 位值零扩展。`mov64` 载入完整值。`literal` 仅用于无需占用寄存器的常量，target 必须为 null。加减法右侧可用 `imm8` 或 `imm32`，仅当符号扩展完整保留 64 位模式时接受。乘法使用寄存器，取 IMUL 的低 64 位。
- 自动调度选择已就绪、优先降低活跃寄存器数的步骤，再比较复制和源码次序等固定因素。参数寄存器为 RDI、RSI、RDX、RCX、R8、R9，另可用 RAX、R10、R11。峰值只计步骤边界仍需保留的寄存器值。无合法下一步就拒绝，不写栈、不代改计划、不自动退回默认后端。启发式失败不代表所有调度均不可行，也不保证计划全局最优。
- `propose` 可带 `--source-order` 或 `--register-constants`。例如把 weighted 三步 target 都设为 rax，保持 return_from 为 rax，可得到另一份同样通过验证的 14 字节成品。两份字节均在 campaign 中。

## 验证边界

`allocate.py` 产生建议并校验显式计划，直接写 x86-64 指令字节。`scalar.py` 调用原有 ELF 写入器和 GNU ld，无需外部汇编器。`prove.py` 不导入计划器，从原版 Core 验证和 ELF 绑定工具取得语义及实际加载映射。它复用固定提交的内部检查函数并设立单独的 u64 实验范围。它要求 ET_REL 和最终镜像的唯一完整函数一致、无重定位或导入、只有允许的寄存器操作及末尾 RET。Hepta 字节解码和 GNU objdump 逐指令核对长度、操作和操作数，拒绝读取未初始化的寄存器。

Z3 检查调用契约可满足、内存访问范围、SysV 栈与寄存器保存、全部输入的终止覆盖、Core 与最终映射的返回值及异常和调用者内存一致。后四项寻找违反条件的输入，要求均不可满足。每对的模型和求解预算 15 秒。超时、unknown 或检查失败均不通过。

`crosscheck.py` 不导入 Hepta、Z3、计划器或原验证器。它固定测试源文件清单，按这些样例的有限语法独立解析源文件、重建规范 Core，以另一套 ELF 读取逻辑核对入口、函数范围和 RX 段，从 GNU objdump 对成品字节的实际输出重建位向量公式。cvc5 使用 QF_BV 和内置 `ext-rew-prep=use`，每式 15 秒；只核对这些样例的返回值等价，不代替加载器及 ABI 验证。两条路径共享 GNU objdump。

全输入结论逐个绑定具体 Core 和最终 ELF。它依赖求解器、Python 语义模型、相符的装载器、SysV 合法调用栈和返回地址，沿用调用方 RSP 下方有 16 KiB 可用栈的假设。函数没有显式栈帧，RET 仍使用调用方的返回地址。范围不含并发、信号、侧信道、硬件故障、任意调用方、跨架构等价或完整语言证明。回执不赋予加载、执行或发布资格。
