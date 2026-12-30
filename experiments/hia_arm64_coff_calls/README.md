# 在 Linux AArch64 用 HIA 从文本生成 Win64 COFF

显式选择 h201、h558、h561 三个原始 HIA 私有 f0。用固定 hia-target 重新生成三个程序在 Linux、Android、macOS、iOS 和 Windows 五目标的 15 份 ARM64 对象，按[清单](../hia_arm64_runtime_targets)逐个核验摘要和大小。仅将三个 Linux AArch64 对象显式绑定，经检查链接映射后在 QEMU 用户态实际调用。

- h201 分别读取 13 份仓内 v2 原文和按同一 Core 渲染的 13 份等价 v1 拼写。每一对原文的摘要都与历史记录一致。逐项对照独立 Core 模型，要求两次实际输出完全相等且符合历史 Core 摘要。
- h558 用其中 9 份只读切片 Core 产生 AMD64 COFF。h561 接收另 4 份标量控制流 Core。输入全部使用上一步 HIA 前端真实返回的 v2 结果。Python 只负责协调、准备 v1 样例和核对。每份共同 Core 只送到相应写入器一次。
- 分别按[缓冲区](../hia_win64_buffer/results.json)和[控制流](../hia_win64_source/results.json)的独立历史记录核对完整输出摘要和 .text 字节数。复用[格式读取器](../hia_cross_entries/cross_entries.py)逐一重建节描述、展开信息、重定位表和符号等外围字节。对象正文长度在 173 至 2,126 字节之间。未执行、链接或部署本批 Win64 产物，实际平台执行仅指三个 Linux ARM64 工具。
- 7 次明确拒绝包括 3 次错误的写入器、两次缺失 Core 模式和两次输出区短 1 字节。[回执](results.json)共 46 次实际调用，逐帧与 Core VM 比较 96,522,457 字节，包括完整工作区和边界标识。h201 既有记录保留，本批去重后新增 2 份原件。累计 449 个入口、400 个不同 Linux 对象。

共 55,157,846 个 VM 步。7 次先验证 300 万步的默认档确实耗尽，在独立离线档重试。6 次正例最多 2,400 万步，最高实际 12,296,738 步。另一次跨类型拒绝上限 400 万步。客体单次 CPU 20 秒、墙钟 12 秒、栈 8 MiB、地址空间 2 GiB 和测试帧 32 MiB 均不变。

## 复验

使用包含前序验收实验的 Hepta 根目录 H，核验的 hia-target 和 hia-bind 目录 KIT，以及私有可执行临时目录 W。Linux x86-64，Python 3.14 及 Hepta 依赖，qemu-aarch64、clang-21、ld.lld-21。

```sh
set -eo pipefail
D="$H/experiments/hia_arm64_coff_calls"
TMPDIR="$W" python3.14 -IB "$D/verify_coff.py" "$H" "$KIT" | cmp - "$D/results.json"
```
