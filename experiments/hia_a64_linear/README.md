# 两处一次性分配的原生资源检查

[上一版](../hia_a64_owner/README.md)在裸读取器上漏掉了两次拒绝。分别从 fused.hepta 删除 loan.end(workspace) 或 owner.drop(owner)，完整 Core 都会拒绝，原有裸读取器却会输出 ELF。这里在 HIA 读取和发射之间检查每一条具名指令。两个完整输入在 ARM64 主机与 x86-64 主机的裸工具上都退出 2，标准输出和诊断均为空。原版记录保留。

## 检查范围

[linear.hepta](linear.hepta)在声明 alloc,read,write,trap 的函数中处理这六份编译器的分配形状。每个块允许一个所有者、它的一个直接借用，另有一个来自不同可写视图的只读借用。新所有者沿成功与失败两条前向边各传递一次，在目标块末尾的参数接收。检查器追踪调用参数别名、消耗后的值、暂停的父视图、转移位置和正常返回时的释放。显式用户陷阱为终止路径。

多所有者、通用跨块借用、任意重入和可复用堆都在此范围外。该扩展没有验证所有指令、效果、调用图或 ABI，也没有证明任意机器码安全。只对[六份原文](../hia_a64_owner/README.md)使用[受检入口](checked_linear.py)。它保留完整源码身份、Core 检查、独立机器码编码和整份 ARM64 ELF 字节核对。原发行入口和服务配置未变动。

## 核验

[回放记录](observation.json)包含 123 次调用。上一版 ARM64 汇编器由源码生成本版，再连续三代自编译，与独立编码的 655360 字节 ELF 相等。HIA 的两套主机工具读取同一批源码，输出的六个 ARM64 主机到 x86-64 目标的交叉汇编器与上一版逐字节相同。这些运行使用 Linux x86-64 及 QEMU AArch64 用户态模拟。没有新增物理机执行。

原仓 [test_hia_program.py](../../tests/test_hia_program.py) 的 23 项测试原样运行。另有 32 项机器侧拒绝对照，包括两个完整源码删行，以及从原始入口和前端片段构造的 30 个短例。独立 Core 校验和两端裸汇编器对这些短例均拒绝。[八个微程序](cases.py)先核对整份映像，再在 QEMU 下运行 24 次，覆盖空工作区、3 MiB 与 1 MiB 容量边界、分配失败、正常复制和独立的源端、目标端越界。分配超限时本版入口返回 2，复制越界时为 86，均没有输出。

从仓库根目录使用 Linux x86-64、Python 3.12、项目依赖和 QEMU AArch64。B、W、N、R 与[上一版回放](../hia_a64_owner/README.md)相同，U 指向该回放的 stage3，Q 为模拟器路径，OUT 必须是工作树外尚未创建的目录。

```bash
set -eu
D=experiments/hia_a64_linear
python3 -IB "$D/qualify_linear.py" "$U" "$Q" "$B" "$W" "$N" "$R" "$OUT" --jobs 3
python3 -IB "$D/checked_linear.py" borrowed "$OUT/stage3" --qemu "$Q" \
    < "$R/borrowed.hepta" > "$OUT/checked.elf"
cmp "$OUT/borrowed.arm" "$OUT/checked.elf"
```
