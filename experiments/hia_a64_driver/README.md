# 双端发射、生成器与程序实际回放

[eb126aa](https://github.com/TrillionniumFoundation/Hepta/commit/eb126aa1b68c81116abab1caa94156b744626291) 的 6,931 个路径里有 536 份 HIA 文件。此处按 Git 对象校验 480 份文本汇编。56 份 JSON 有不同的前端工作，单独报告。宿主为 Linux x86-64 和 Linux 用户态 QEMU AArch64。

[汇总与分流清单](corpus.json)逐份记录原始请求结果。只在原始输入未产出文件时使用显式选择。固定的 x86-64 借用汇编器原文接收 462 份，另 10 份选借用、5 份选导出、3 份先用 HIA 选择器指定 HBR1。ARM64 的同一个 [HIA 程序](driver.hepta)接收 466 份原文，另 14 份在最前面加一行 `local-elf` 和 LF，保留所有函数为局部隐藏符号。该行属于请求协议，源码没有改变。已声明公开导出或 selfhost_exec 的输入不能请求该私有模式。

| 观测 | x86-64 | ARM64 |
|---|---:|---:|
| 每个架构至少一种请求产生文件 | 480 | 480 |
| 两边均原样输入 | 462 | 462 |
| 显式 selfhost_exec 可执行文件 | 109 | 109 |
| 全部可执行文件 | 109 | 457 |
| 裸机器码 | 347 | 0 |
| 可重定位对象 | 32 | 23 |

一个源文件可以请求多个 x86 入口。总数按文件身份去重。ARM64 的 457 份可执行文件中，有些只验证了容器和编码。用户程序必须另查函数签名、入口含义与平台调用约定。相同文件名或 ELF 类型不等价于相同 ABI。

## 实跑

[生成与校验](observation.json)对比 28 个固定的独立编码结果和 12 个拒绝对照，两个宿主都运行同一批请求。独立生成的 109 对可执行文件均已通过宿主 Core 检查并锁定[机器映像](explicit.json)。[逐进程回放](execution.json)比较 463 对输入，包含 8 个 HIA 生成器的 9 个真实请求、成本表、读写和格式类测试。72 对同为成功且字节相同，其中 68 对有非空输出，覆盖 48 个程序。其余 61 份还缺少成功且非空的输入，已列在 remaining。373 对相同拒绝。两类原始状态差异分别涉及 10 次陷阱和 8 次容量不足。后者已由[状态修正版本](../hia_a64_status/README.md)解决。以上试验未覆盖所有合法程序或手机部署。

[八个 HIA 生成器](generators.sha256)在 ARM64 运行后由 shell 顺序组合 x86 汇编器源码。每一版用前一版 x86 工具组装，再重建自身及 B3。独立的[双向自举包](kit/README.md)从两份最终源码开始，以已锁定的、支持专用工作区的另一个 ARM64 工具启动。

## 复现

从仓库根目录执行。需要包含上述固定提交的 Git 历史。P 为装有 Z3 的 Python 3.12，Q 为已校验的 qemu-aarch64，U 是 [unit](../hia_a64_unit/README.md) 的 stage3，X 是[借用版](../../examples/hia_selfhost_capacity/borrowed/README.md)，F 是 fused，S 是[宽版](../hia_wide_direct/README.md)的 HIA 选择器。O 是新建的私有临时目录。运行前请先核对文件身份。裸汇编器假定源程序已验证。

```sh
set -eu
ulimit -c 0
D=experiments/hia_a64_driver
"$P" -IB "$D/qualify.py" "$Q" "$U" "$X" "$O/driver" > "$O/qualification.json"
cmp "$D/observation.json" "$O/qualification.json"
A="$O/driver/stage3"
bash "$D/rebuild_eight.sh" "$Q" "$A" "$F" "$O/eight" > "$O/eight.log"
cmp "$D/generators.sha256" "$O/eight.log"
"$P" -IB "$D/replay.py" "$Q" "$A" "$U" "$X" "$S" > "$O/all.json"
cmp "$D/corpus.json" "$O/all.json"
"$P" -IB "$D/prepare_exec.py" "$Q" "$A" "$X" "$O/images" > "$O/images.json"
cmp "$D/explicit.json" "$O/images.json"
"$P" -IB "$D/execute.py" "$Q" "$O/images" "$O/eight" > "$O/paired.json"
cmp "$D/execution.json" "$O/paired.json"
```

## 补充正向输入

[52 对成功调用](positive.json)覆盖上述 61 份中的 37 份。测试包括函数与 ABI 处理、清单、格式转换、对象、启动映像和所有者状态。29 对在调用时还传入预期字节直接比较。另有若干输出在后续步骤核对摘要或一致性。生成的材料只作为数据处理，清单中的控制用标识不代表实际发布许可。部分样本只验证双方有相同的非空成功结果。另有[不重复的 22 份](../hia_a64_pairs/README.md)已配对成功。

沿用上面的变量与映像目录。

```sh
"$P" -IB "$D/positive.py" "$Q" "$O/images" "$X" > "$O/positive.json"
cmp "$D/positive.json" "$O/positive.json"
```
