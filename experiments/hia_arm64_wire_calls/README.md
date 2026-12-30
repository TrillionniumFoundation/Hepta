# ARM64 原文 JSON 编码与双段打包

[结果](results.json)覆盖四份原始 HIA 的 20 个五目标对象，分别对显式绑定的 Linux ARM64 入口做 QEMU 用户态调用。872 次完整客体收发全部使用非空载荷，含 6 次预期拒绝。按源路径计新增 h350、h351、h352，h201 已测。h352 和 h456 的 Linux ELF 逐字节相同。累计 472 条路径和 422 个不同 Linux 对象。

## JSON 编码

[编码器测试](wire.py)在 Python 提供内置类型观察、对象标号和报文转交。h350 原文负责 HIAWIR02 编码状态迁移，每次响应都和独立 Core VM 对照状态、整个输出、工作区、保护字和输入。下一轮直接用已比对的客体结果。8 个会话合计 856 次交换。含负整数、中文、换行、补充平面字符、布尔、空值、保持顺序和 ASCII 排序两组正例。分别核对键碰撞 107、循环容器 104、字符串长度 108 和编码后超限 116。

另有两个成功会话各含 358 次交换。对只导出 f0 的无参 u64 例子，h201 从汇编读取常数 37 或 73。先确认完整 Core，h350 对其重新编码，要求与 Python 紧凑排序 JSON 字节完全一致。用五目标 hia-target 分别编译汇编、h201 原始 JSON、h350 排序 JSON。30 次发码在同一常数和同一目标下逐字节相同。分别确认机器码、公开符号与常数变化。Linux 代码 44 字节，Android、macOS、iOS 各 48 字节，Windows 52 字节，比对独立 LLVM 助记符参考。

## 打包

[打包测试](keyword_cases.py)沿用历史 x86-64 格式。用受信 hia-complete 构造两份固定的纯算术载荷，对长度 n 分别按 37n+3 和 73n+3 计算 u32。五个长度只在 Core VM 核对数值。载荷作为字节，未调用历史设置器或打包出的程序。

h351 对两种顺序和三种模式生成六个 574 字节 HIAKWB01 帧，直接交给 h352。检查 937 字节平坦格式、1,520 字节 ELF ET_REL、1,479 字节 ELF ET_EXEC。使用固定的 Python 模板计算调用位移、入口和尺寸。平坦格式与 ET_EXEC 逐字节对照模板，ET_REL 独立核对标识、机器类型、节头表边界和完整代码区，其节表内容未逐项复算。三个格式均另外对照完整的 Core VM 输出。另检查未知模式和截断帧的 0xffffffff 拒绝。

## 限制和复跑

每个方向共 85,118,940 字节，Core VM 合计 4,002,989 步。每次限 300 万步，深度 128，堆 4 MiB 减 16 字节。h350 每会话至多 1,200 次，输出预算最高 512 字节，工作区小于 128 KiB。客体 CPU 20 秒、墙钟 12 秒、地址空间 2 GiB、栈 8 MiB。未调整生产限值。只运行已固定的编译工具，没有执行其产生的代码。其余四个目标只核对对象。

Linux x86-64，Python 3.14 和 Hepta 依赖，qemu-aarch64、clang-21、ld.lld-21、llvm-objcopy-21。H 为含工作区等前序实验的源码根。KIT 含 hia-target 和 hia-bind。COMPILER 为 SHA-256 `801f1099dc08ff2b0aa14096f44d7746830742720cd109782bf20c1bd176376e` 的 hia-complete。W 为私有可执行临时目录。

```sh
set -eo pipefail
D="$H/experiments/hia_arm64_wire_calls"
TMPDIR="$W" python3.14 -IB "$D/verify_wire.py" "$H" "$KIT" "$COMPILER" | cmp - "$D/results.json"
```
