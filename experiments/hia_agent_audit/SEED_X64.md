# 从文本启动 Linux x86-64 自举种子

[seed_x64.sh](seed_x64.sh) 的三个固定输入是 [selfhost.hepta](../../examples/hia_bootstrap/selfhost.hepta)、[lower.awk](../hia_a64_awk/lower.awk) 和 [machine.awk](../hia_a64_awk/machine.awk)。整个冷启动过程不读以前生成的 ELF，不要求 QEMU、Python、C 编译器、外部汇编器或链接器。输出为 [35 阶段 FRAMES 配方](../../examples/hia_selfhost_capacity/frames/README.md) 所需的独立种子。

## 原理

原有的 awk 初始翻译器处理编号形式的 HIA，按基本块生成 awk，整数由两个 32 位字组成。这里保留它的命令集、内存实现和缓冲区容量。去掉原先专供 ARM64 构建请求使用的 40 字节消息头，让 x86-64 自举程序直接读取源码。用模块头选择已有的 selfhost_exec 入口，原文件的全部 HIA 指令不变。分别展开原头和新头两份文件，检查 awk 基本块逐字节相同。派生文本均有[固定的摘要](seed_x64.products.sha256)。

首次解释用 650,000,000 步预算。实测 468,877 字节输入、632,173,697 步、628,650 字节输出。步数是按 HIA 基本块加总的解释器计数。首代 c0 必须先通过既有种子摘要检查，随后 c0 运行自举源码产生 c1，c1 产生 c2，c2 产生 c3。各代直接比较所有字节。由 x86-64 原生解释得到的种子与[经 AArch64 自举的独立路径](../hia_portable_word/COLD_ROWS.md)相同，二者共享编译器源码。

在 Linux x86-64 的 AMD Ryzen AI Max+ 395 和 Intel Xeon Platinum 8573C 上运行同一脚本，[启动日志](seed_x64.log)和产物清单摘要均一致。这里移除了预编译种子的输入依赖。awk、Bash、GNU 工具和操作系统仍在初始信任范围内。相同的固定点不能证明整个编译器的语义正确，更不能证明任意输入安全。

## 复现

从包含此实验的检出目录运行，ROOT 为固定的 [586d7e1](SNAPSHOT_586.md) 树。需要 Linux x86-64、Bash、mawk 和 GNU 基础工具，输出放在工作树外的私有可执行文件系统上。

```bash
set -euo pipefail
D="$PWD/experiments/hia_agent_audit"
O=$(mktemp -d)
bash "$D/seed_x64.sh" "$ROOT" "$O/start" > "$O/seed.log"
cmp "$O/seed.log" "$D/seed_x64.log"
cmp "$O/start/products.sha256" "$D/seed_x64.products.sha256"
(cd "$O/start" && sha256sum --check --strict --quiet products.sha256)
```

接入完整构建时，保留上一步目录和 O。该阶段还需取得 FRAMES 配方和对应的源文件。

```bash
A="$ROOT/examples/hia_selfhost_capacity/frames"
bash "$A/bootstrap.sh" "$O/start/c3" "$O/build" > "$O/bootstrap.log"
cmp "$A/bootstrap.log" "$O/bootstrap.log"
```
