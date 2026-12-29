# ARM64 上运行 HIA 对象写入器、链接器和成本计算器

[程序](bool.hepta)在[显式导出版](../hia_a64_export/README.md)之上加入布尔取反。数字和具名读入器共享操作号 42。验证单一 bool 参数及结果、有效槽位、零立即数和未处于受限借用区间。代码先对 x9 做 TST，再以 CSET EQ 产生 0 或 1。主机仍须先校验完整 Core。标量对象导出路径的指令范围不变。

[独立对照](author_bool.py)为同一位置各生成 bool.or(x,x) 与 bool.and(x,x) 两份已检查的参照布局。要求每个目标恰好对应一处机器字差异，且前两条指令从同一槽位载入操作数。第二次加载和二元运算的位置换入独立编码的 TST 与 CSET，其他字节必须相同。这一比较方法局限于当前槽位布局。参考计算只用于比对，不向原生编译器提交变换后的输入。

[418 次调用](observation.json)在 Linux QEMU AArch64 执行。G0 和三代连续重建的产物相同，可恢复上一版本。编号版和具名版示例相同，全部 256 个输入产生正确布尔值，5 种错误声明或参数被拒绝。在模拟的 ARM64 上原文编译并运行三份工具。

| 程序 | 受检输出 |
|---|---|
| [对象写入器](../hia_multi_leaf/native/object.hepta) | 62 个 Linux x86-64 ET_REL 对象 |
| [链接器](../hia_multi_leaf/native/link.hepta) | 62 个对应的 Linux x86-64 共享映像 |
| [成本计算器](../hia_agent_costs/score.hepta) | 10 个完整定价请求共 320 行评分 |

所有输出都与 x86-64 先前记录逐字节同摘要，另有 8 个输出阶段拒绝对照。此处没有在 ARM64 上运行 x86-64 用户代码。手机上的具体实现仍待单独验证。原始 18 份增量中的 author.hepta 还使用双返回值，单独增加 bool.not 未能解除该限制。

```sh
B=experiments/hia_a64_bool
python3.12 -IB "$B/qualify_bool.py" "$EXPORT_STAGE3" "$(command -v qemu-aarch64)" "$(mktemp -d)/trial"
```

OUT 目录必须是新路径。编译器需要[上代自编译产物](../hia_a64_export/README.md)。脚本只运行固定的测试工具与示例。
