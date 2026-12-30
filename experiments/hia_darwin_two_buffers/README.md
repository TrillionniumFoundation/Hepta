# 在 Apple Silicon 上直接汇编两个原始双缓冲区程序

本次只处理 [原实验](../hia_two_buffer_objects) 的两份受信 HIA 数值程序和固定离线输入。程序都接受一个 readbuf、一个 mutbuf 并返回 u32 状态码。接口、形参和算法原文不变。每份程序独立链接，C 名为 f0，Mach-O 符号为 _f0。两个同名对象不能直接一起链接。

| 原文 | Linux ELF 字节 | macOS Mach-O 字节 | 状态 0 | 预期非零返回 | 异常守卫数 |
| --- | ---: | ---: | ---: | ---: | ---: |
| scalar_interval.hia | 18864 | 18528 | 18 | 18 | 120 |
| joint_safe_filter.hia | 11560 | 11224 | 4 | 28 | 91 |

[实测记录](result.json) 来自 Apple Silicon，macOS 26.6.2、Apple Clang 21.0.0 和 macOS SDK 27.3。Mac 本地生成的两份 Linux ELF 均与原实验已由 Linux 两个工具及独立参考核对的整个对象一致。两份 Mach-O 在本机链接并执行 68 次，其中 46 次返回明确的非零状态且输出保持初值。比较涵盖返回状态、全部输出和未改变的输入。输入、输出两端各有 64 字节哨兵。此处的非零状态是程序正常返回。没有触发溢出、越界或任何硬件陷阱。

## 异常和 ABI

Linux 的原守卫由一条满足条件即向前跳 16 字节的条件分支、两条立即数加载和 `svc #0` 组成。失败路径用 x8 = 94 请求 exit_group，x0 = 86 是退出码。在 Darwin 上不能依赖这个 Linux 调用。Mac 专用 HIA 发码器保留条件分支和位移，失败位置直接生成三条 `brk #86`。它是不可恢复的硬件陷阱，未提供错误返回、信号处理或写入回滚能力。这个选择不会改变算术成功路径或显式返回码。

- [源码组合](merge.py) 在固定 HIA 编译器 f42 和新 Darwin 目标发码器 f43 的守卫生成函数中替换三项指令常量。复用旧包单对象入口中的 HIA 头部函数。新的 [HIA 对象布局函数](mach.hepta.inc) 直接生成 320 字节头、正文、单符号和字符串表。正文起点相对输入为零，长度在原入口验证，按八字节对齐符号表。Python 只在构建和验收时使用，两个独立 HIA 工具从原文分别直接输出 ELF 和 Mach-O。
- [自举与回归](replay.py) 从 [Mac 形参工具包](../hia_darwin_formals) 构建。旧受信种子及其首代临时产物仍带有原守卫，只用于本地受限引导。临时宿主只接收固定的组件包和两个入口原文，随后清除。后续宿主再生的三个对象与上一代逐字节相同。专用宿主内部沿用 ELF 作为中间容器，带 Darwin 守卫的中间镜像不能当作 Linux 工具分发。Linux 目标汇编器本身使用 Darwin 守卫，它输出的 Linux 对象继续遵循 Linux 原有约定。
- [独立核对](verify.py) 逐字检查应用和两种汇编器相对于已绑定 Linux 正文的差异。仅允许原守卫处三条指令按上述方式改变。独立组装预期 Mach-O 元数据并比较整个对象，再比对链接后符号处的完整正文。Apple otool 回读固定应用的指令数量、BRK、实参寄存器、栈帧及全部 19 个返回点。未使用 Apple 保留的 x18。最终受检 HIA 正文没有 SVC。这个检查限于固定指令流，未证明整个 ABI 或通用编译器正确。
- [C 适配器](adapter.c) 给两个工具各提供 1 MiB 输出及工作区。调用数值函数时改用 x0 至 x3 传递两个独立缓冲区的指针和实际长度。形状头为两个小端 u32，分别给出输入字节数和结果区容量。结果区以 0xa5 填充。比较回执按小端 u32 状态、结果区、输入区拼接。沿用 Apple 系统工具和默认本地链接流程。这里只核验固定案例，未作为动态库、服务或应用部署。

## 复验

使用可信 Hepta 根目录 H，Runtime 固定为 [107d40e34acf546bd0f6a9e6d5d83f2cd5d384b8](https://github.com/TrillionniumFoundation/hepta-runtime/tree/107d40e34acf546bd0f6a9e6d5d83f2cd5d384b8)，根目录记作 R。按照 [Linux 原实验](../hia_two_buffer_objects/README.md) 核验两份 ELF 和参考回执。在 Linux 上用 Python 3.12 与 Clang 21 执行下列命令。准备阶段重算两个工具的指令参考和 68 个固定数学样例，并与已有结果逐项核对。

~~~bash
set -euo pipefail
umask 077
W=$(mktemp -d)
export TMPDIR="$W"
E=$H/experiments
D=$E/hia_darwin_two_buffers
python3.12 -IB "$D/prepare.py" "$H" "$E/hia_arm64_expanded_host" "$E/hia_arm64_regions" \
  "$E/hia_two_buffer_objects" "$E/hia_darwin_mobile_register" "$R" "$W/batch.xz" |
  cmp - "$D/inputs.json"
~~~

按 [原生形参升级](../hia_darwin_formals/README.md) 在 Apple Silicon 重建工具包。K 为解包后的目录，内含 hia 与 SHA256SUMS。将上面的 batch.xz 放在 Mac 的私有目录 W。重新设置 H、W、K 的绝对路径。Mac 复验只读参考数据，并在新目录内从原文发码，未使用 Linux 端生成的可执行文件或目标对象。

~~~bash
set -euo pipefail
umask 077
E=$H/experiments
D=$E/hia_darwin_two_buffers
python3 -IBS "$D/replay.py" "$K" "$E/hia_darwin_core" "$E/hia_darwin_arm64_host" \
  "$E/hia_two_buffer_objects" "$W/batch.xz" "$W/verify" | cmp - "$D/result.json"
~~~

复验只执行固定输入的已绑定产物，避免把测试脚本当成任意程序执行器。其他 SDK 或链接器版本可能产生不同的可执行文件元数据。新基线需单独复核，不能沿用本次记录。
