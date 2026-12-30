# Runtime 纯文本和字节转换的 ARM64 调用

在[上一批](../hia_arm64_machine_calls)以外显式选择 25 份 Runtime 原件。每份从原文经 hia-target 生成五目标对象，逐一对照[清单](../hia_arm64_runtime_targets/runtime.jsonl)提供的大小和摘要。仅在 Linux AArch64 用户态运行受信的测试调用者及显式绑定的入口。每次实际 ARM64 返回值、两个可写缓冲区、输入和保护字均与独立 Core VM 全帧比较。再核对样例定义的字节内容、长度和拒绝原因。没有执行返回物。

| 范围 | 路径 | 不同 Linux ARM64 对象 | 正例 | 预期拒绝或错误 |
| --- | ---: | ---: | ---: | ---: |
| 文本 | 16 | 12 | 80 | 26 |
| 数值与字节转换 | 9 | 6 | 105 | 8 |
| 合计 | 25 | 18 | 185 | 34 |

[测试样例](tables.py)复用[文本参考](../hia_runtime_text_entries/cases.py)和[编码参考](../hia_runtime_profile_replay/samples.py)中的固定数据规则。独立运行 ARM64。每条路径均至少一次非空且预期通过。219 次调用中 45 次输入复用了前序客体输出。

- 纯内存文本包括中英文混合、换行符保留与归一化、行号解析与范围、单次和多次替换、编辑摘要、行差异、无效 UTF-8 诊断和正则错误文案。r345 的实际返回送入行验证与编辑入口，r599 的实际匹配帧送入 r600。r262 返回 64 只表示头部大小，还检查头部之后的完整文本。
- 对 0、±1.5 和 NaN 检查 binary32 到 JSON 的输出。r275 编码 1 至 256 字节间的九个固定长度，再交给它自身与三个其他解码入口，独立核对完整字节。另含不支持的模式和短帧拒绝。
- 两个预算入口按固定算式核对 18 个输入长度，包括 8 MiB 前后一个字节。输入只是数字。两个同源错误文案入口收到整数并返回对应的固定文字，未调用宿主文件或进程操作。

[回执](results.json)共核对 12,046,992 字节和 1,789,519 个 VM 步。去除与前四批重复的 Linux ARM64 对象后仍新增 18 份。累计 440 条路径、391 个不同对象、2,252 次调用。按三缓冲显式可绑定的范围，尚余 164 条 Hepta 及 614 条 Runtime 路径未由这五批调用。清单的下标以原 Runtime 语料为准，237 和 241 两个片段没有独立对象。

## 复验

Linux x86-64，Python 3.14.4 和 Hepta 依赖，另需 qemu-aarch64、clang-21 和 ld.lld-21。H 是包含前四批实验的固定 Hepta 根目录，R 是包含原 791 份 Runtime 原文的固定目录，KIT 指经核验的 hia-target 与 hia-bind 所在目录。W 为允许执行的私有临时目录。每步采用 300 万 VM 步、128 层、4 MiB 减 16 字节堆和客体 8 MiB 栈、20 秒 CPU、12 秒墙钟、2 GiB 地址空间上限。

~~~bash
set -euo pipefail
umask 077
export TMPDIR="$W"
D="$H/experiments/hia_arm64_language_calls"
python3 -IB "$D/verify_language.py" "$H" "$R" "$KIT" | cmp - "$D/results.json"
python3 -IB "$D/verify_language.py" "$H" "$R" "$KIT" --details > "$W/runtime-language.json"
~~~

两个独立临时目录的汇总均为 6,280 字节，SHA-256 为 `a8f833625eb1f671fb660bc602a9d3cfeca82dcb920725adf690194cec0d48d7`。每条记录的 digest 绑定详细记录按键排序的紧凑 JSON，object 另列 ELF 摘要。对照信任固定仓内参考和清单、绑定器、链接器、QEMU 以及经过审查的纯内存样本。测试只覆盖这些输入和协议，没有接入真实应用、外部服务或设备。
