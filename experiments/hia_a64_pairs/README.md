# 补齐 22 份程序的有效配对输入

[原记录](../hia_a64_driver/execution.json)中 61 份缺少成功且非空的请求。[本次记录](observation.json)对其中 22 份分别取得了至少一次成功、非空、与参考相符且两端逐字节一致的输出。另有原本已经通过的 transport 作为辅助程序，不重复计数。这里关注 Linux x86-64 和 QEMU AArch64 的进程行为。

421 组请求分别输入原 x86-64、原 ARM64 以及[状态修正](../hia_a64_status/README.md)后重新生成的 ARM64。365 组得到非空结果，54 组无效请求退出 2，两组超出容量的请求在修正后退出 3。原版 ARM64 对这两组返回 2，均无输出。修正版只允许替换文件中的启动段，其他字节必须相等。

- 三个分区器各用[原参考](../hia_partition_compare/reference.py)的 62 份源码逐项比对所有输出字节。
- MCP 发行写入器保留[原 148 组请求](../hia_mcp_release/controls.json)的顺序和完整摘要，其中 97 组通过，51 组拒绝。包内数据为控制样本。
- 直接构建的帧与命令使用原仓清单比对结果。用已核准的借用编译器生成测试输入，按原 Store 过程从 v95 源码重建 G0 至 G3，25 个 Store 帧各自核对历史摘要。
- Agent 的记录达到 1 MiB 时成功，再增加一个字节时超限。hash_filter 的合成输入让输出超限一个字节。已保留旧状态和修正后的结果。

没有执行这些程序生成的业务命令、安装部署或启动运行服务。本次额外产生并执行的工具仅含已按原仓指纹核对的构建编译器与已核对启动段的 23 份 ARM64 样本。所有运行文件均为独立临时副本，结束后删除。

## 复现

在仓库根目录使用 Python 3.12 和 Linux x86-64。Q 为原版本 QEMU AArch64，X 为借用编译器，S 为状态修正 stage3，IMAGES 为 driver/prepare_exec.py 产生的 109 对程序目录。REPORT 需是工作树外的新文件。输出包含脚本与工具摘要。

```bash
set -eu
D=experiments/hia_a64_pairs
python3 -IB "$D/replay.py" "$PWD" "$Q" "$X" "$S" "$IMAGES" "$REPORT" --jobs 3
cmp "$D/observation.json" "$REPORT"
```
