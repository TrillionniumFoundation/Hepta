# 从源码构建 Linux ARM64 三件工具

[构建命令](assemble.py)只读取本仓 HIA 和 Python 源码、布局差异和固定摘要。无需下载旧版编译器、链接器、目标 SDK 或历史 ELF。Linux x86-64 复验环境需要 Python 3.12 或 3.14 标准库，以及 PATH 中可用的 qemu-aarch64。工作目录应私有，允许执行本次生成的固定工具。

~~~bash
set -euo pipefail
umask 077
H=$PWD
D="$H/experiments/hia_arm64_toolkit"
W=$(mktemp -d)
python3 -ISB "$D/assemble.py" "$H" "$W/dist" | cmp - "$D/results.json"
(cd "$W/dist" && sha256sum --strict -c SHA256SUMS)
qemu-aarch64 "$W/dist/hia-as" <"$H/experiments/hia_arm64_entry_binding/probe.hepta.inc" >"$W/probe.o"
printf 'targets\n' | qemu-aarch64 "$W/dist/hia-target"
~~~

| 文件 | 用途 | 字节 |
| --- | --- | ---: |
| hia-as | 九模块 Linux ELF 汇编和已登记的九模块自举 | 3,014,656 |
| hia-target | 选择五种 ARM64 目标之一并生成可重定位对象 | 3,145,728 |
| hia-bind | 在原对象的副本中给局部 f0 加链接名 | 131,072 |

**绑定请使用[上层命令](../hia_arm64_entry_binding/README.md)。** 宿主需先确认原文、对象、入口、栈和别名，原始 hia-bind 只负责内部对象协议，无法自行核实用户意图和来源。目标工具的三元组、参数及调用限制见[原始五目标试验](../hia_arm64_runtime_targets)。

## 重建边界

- [冷启动](../hia_arm64_cold_start)先用标准库解释首份 HIA 布局、编码并产生首镜像。已核对的首镜像在单个进程内重建同一汇编器，三次连续重建逐字节相同。
- 对 driver、windows、combine 和 bind，使用新生成的汇编器直接从原文产生可重定位对象。再用独立编码计算核对正文。这里的包装步骤仍由标准库种子解释 HIA 布局函数，生成组件的独立可执行文件。由新生成的 HIA 组合程序完成三件输入的拼接和目标重定位。
- 本实验省去从历史工具目录取用 G3、BUILDER 和 WIDE 映像的步骤。首份种子、构建组织、布局解释和外层检查仍依赖 Python。五目标程序在本试验中未以单进程读取全部组件原文并重建自身。
- 两次在不同的空目录使用 Python 3.14.4 和 3.12 构建，三件产物、SHA256SUMS 和[报告](results.json)内容相同。清单本身的 SHA-256 为 `e1ddb6b0cc6a9412ae504a17e6b09645fe3800c8f71476b617b76cc6b631de0f`。检查包含目标列表、两个无效请求和同一算术样本的五份对象。生成的应用没有执行。
