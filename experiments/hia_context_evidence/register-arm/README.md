# AArch64 六参数选择器的寄存器计划

本实验只接受同一份 `compact/choose_short.hepta` 和它的已固定 Core。
`evidence.json` 包含源码、Core、ELF 和指令摘要、每条指令的 SSA 来源以及两组全输入查询的结果。
生成的 AArch64 ELF 可重定位对象长 760 字节，唯一导出为 `choose`，无导入和重定位。
函数体 76 字节，共 19 条指令，含一条末尾的 `ret`。没有读写数据内存、栈帧或其他控制转移。

## 复核

使用干净的 [Hepta 3f622aba](https://github.com/TrillionniumFoundation/Hepta/tree/3f622aba742181d329ff87e59e1868bad097c658)
检出。复测环境为 Linux x86-64、Python 3.12、Git、LLVM 19.1.7
（系统提供 `libLLVM.so.19.1`，带 AArch64 反汇编支持）和下列 Python 包。

- `z3-solver==4.15.4.0`
- `cvc5==1.3.1`
- `unicorn==2.1.4`
- `pyelftools==0.32`

进入本目录，设置 `MOBILE` 为该 Hepta 检出目录。默认只打印结果。
下面的输出目录位于证据目录之外。只复核时可省略 `--emit-object`。
输出对象必须使用尚不存在的 `.o` 路径。

```sh
out=$(mktemp -d)
python3 -I -B verify_register_arm.py "$MOBILE" --emit-object "$out/choose.o" > "$out/replay.json"
cmp "$out/replay.json" evidence.json
python3 -I -B test_register_arm.py "$MOBILE" -v
```

## 固定计划与证据边界

- `register_plan.py` 遍历已核验 Core 的单块 SSA，按显式计划消费全部 23 项操作。六个 u64 参数放入 X0 到 X5。X6 保存未知开销，X7 保存可接受成本上限。X1 和 X2 原地更新为两个分数。X0 先保存回退结果，最后返回 0、1 或 2。X3 在其输入最后一次读取后保存 2。位置编号 31 表示 XZR。常量 1 由 CSET 产生。
- 三处布尔合取用比较与条件比较融合。前一条件为假时，CCMP 将 NZCV 设为二进制 0010，保证后续 LO 和 LS 均为假。无符号加减按 64 位环绕。编码器直接写出小端指令字，由 Hepta 的 A64 ELF 写入器封装。此处的寄存器分配与指令选择由实验直接给定，尚未接入生产后端。
- 独立读取 ELF 段、符号与重定位后，由 LLVM 反汇编实际指令，逐项比对计划。`disassembly.py` 从反汇编重建有界语义，跟踪无符号条件依赖的 C、Z 标志和寄存器。解码仅接受 X0 到 X7、XZR 和最终经 LR 返回的指令子集，拒绝未定义寄存器与标志读取。
- 对任意六个 64 位输入，分别搜索机器模型与 HIA Core、机器模型与 66 位成本目标之间的分歧。Z3 和 cvc5 对两份公式均返回 `unsat`。两者使用相同的反汇编和语义模型。七项控制测试还检查错误源码、寄存器活性、不受支持的指令和语料摘要等，六处语义错误均找到可由整数计算复核的反例。
- `corpus.py` 复用 `compact/timing/benchmark.py` 的向量与整数参考算法，锁定 4,096 组输入和输出拼接后的摘要。Unicorn 只映射本次生成并核准的代码页，逐次检查全部 19 个执行地址、返回值、SP、LR、X8 至 X29 和 D8 至 D15，并拒绝数据访存。结果为保留 1,622 次、选择 planned 1,229 次、选择 leaf 1,245 次。
- 本实验依赖可信的源码检出、汇编器、ELF 读写、LLVM 解码、受限指令模型及求解器。假设代码按记录映射，入口参数和返回地址遵守 AAPCS64，执行期间无外部干扰。未在物理 ARM 设备执行、未测量性能、未验证链接装载或手机系统，也未证明通用后端正确性或 AArch64 自举。
