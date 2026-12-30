# 两个 ARM64 工具入口的实测并集

对[受限汇编器仍拒绝的 113 个原件](../hia_arm64_regions/result.jsonl)逐一重放。每次将未改动的原文交给 hia-cross，显式选择 flow、buffer、mutable 或 rollback，再选择六种目标。每个请求分别进入原生 Linux x86-64 可执行工具和 QEMU 用户态 Linux ARM64 可执行工具。两个宿主合计执行 5,424 次应用请求，不含查询。未执行任何生成物。

- [逐项结果](matrix.jsonl)中 29 个原文至少在一个子集成功，包括 28 个 v2 和一个带显式导出的 v1。每个成功子集均通过六种目标。flow 6 个，buffer 10 个，mutable 与 rollback 各 13 个，后两组针对相同输入但使用不同的写入语义，不能静默替换。共 252 对输出，逐字节相同，均检查相应 ELF、Mach-O 或 COFF 的基本类型和机器字段。
- 两套程序对 2,436 个请求都返回 2。另 24 次请求来自同一个 143,935 字节的 legacy_core.core.hepta，x86-64 工具返回 3，ARM64 工具返回 2。两端均没有输出。记录中的 exit_pairs 依次为 x86-64 状态、ARM64 状态及次数。跨宿主可以比较接受集合与实际输出，不能假设拒绝状态一致。
- 针对同一组 570 条原文，ARM64 主机的普通入口可以生成 457 份受限三缓冲区 ELF，另有 29 份可以从跨目标入口得到可重定位对象。剩余 84 条包括 56 条 JSON、5 条含 u8 的 v2、13 条其他入口、6 条带导出声明的原件和 4 条旧格式。两套入口合计覆盖 486 条。这个分母只涉及上述入口，未计其他特定命令、显式转换或跨主机代为汇编。

## 复验

准备可信的 Linux x86-64、QEMU AArch64、Python 3.12、[x86-64 工具包](../hia_dual_rebuild)和 [AArch64 工具包](../hia_arm64_dual_rebuild)。H 是包含本目录的 Hepta 源码树。X 和 A 分别为两个包内 hia-cross 的绝对路径。两份程序及输入清单均按固定摘要核对。

~~~bash
set -euo pipefail
D="$H/experiments/hia_arm64_deferred"
python3.12 -IB "$D/recheck.py" "$H" "$H/experiments/hia_arm64_regions/result.jsonl" "$X" "$A" | cmp - "$D/matrix.jsonl"
~~~
