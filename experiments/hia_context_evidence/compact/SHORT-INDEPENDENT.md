# 定长 choose 对象的独立复核

仅接收 object.json 中与固定 SHA-256 一致的 1,448 字节 ELF64 可重定位对象。脚本在调用 GNU readelf 和 objdump 之前核对摘要。它检查导出符号、无重定位条件、反汇编逐字节覆盖和整个顺序执行路径。只做静态解码和符号推导，不链接、装载或执行待检对象。

| 项目 | 结果 |
|---|---|
| 对象 SHA-256 | `8ce9545bf7fb6a6d997805f777b65e279eb33933f58ea86275ef9446c323261f` |
| .text | 792 字节，144 条指令，入口 0x2b5 |
| 主体与包装 | 主体 693 字节、123 条指令，包装 99 字节、21 条指令 |
| 私有栈区 | 1,240 字节，包含 1,056 与 160 字节两个帧、两个保存的 RBP 和一次内部调用的返回地址 |
| 查询 SHA-256 | `b965026cb9e2a1a514d83af77c48de0a5ea96403afb3f59c8cbb34bacf41f0c7` |
| 反例查询 | Z3 4.15.4 与 cvc5 1.3.1 均返回 unsat |

独立模型改编自 Runtime 的 experiments/hia_selector_proof/independent.py 和 replay.py，不导入 HIA 项目代码。对六个任意 u64 输入，预期目标使用 65 位无符号总成本，可容纳两个 u64 的精确和。基准与最低收益已知、最低收益为正且不超过基准时，只有在候选可用、总成本唯一最低并满足最低收益时才切换。零基础成本代表不可用，u64 最大值代表未知，候选费用允许为零。查询搜索机器返回值与该目标不一致或两个候选同时胜出的输入。

模型显式跟踪内部 call、leave、ret、控制槽、参数和返回槽。私有区域底端有一次探测读取，初值任意，最终结果不得依赖该值。假设遵循 x86-64 SysV ABI、入口 RSP 加 8 按 16 字节对齐、栈区无地址回绕且可读写、与代码分离、调用者返回地址有效、执行中无外部修改。求解结论受反汇编器、符号语义实现、求解器和这些前提约束。cvc5 重解同一查询，两次结果共享语义模型。此次检查不能证明源码到对象的生成过程、整个编译器、已链接镜像行为或任意程序的安全性。

## 复算

在包含这些文件和 object.json 的目录运行。首组使用提供 z3-solver 4.15.4 的 Python 和 GNU binutils 2.44。第二组可使用另一个安装 cvc5 1.3.1 的 Python。若 object.json 位于其他目录，直接传入对应路径。

```sh
python -I -B independent_short.py object.json
python -I -B independent_short.py object.json --query | cmp - short-direct.smt2
python -I -B test_short.py model object.json
python -I -B replay_short.py
python -I -B test_short.py solver
```

两组测试分别为 5 项和 3 项。测试包括对象摘要、输入歧义、控制流与帧隔离、返回值、查询一致性及正反例。仅在解码后的符号指令中把一次小于等于改成严格小于，输入 (100, 90, 0, 0, 0, 10) 即能触发可满足的反例。
