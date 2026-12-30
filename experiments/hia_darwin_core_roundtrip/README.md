# 用同一个 Mac 原生 HIA 宿主核对原文、Core 和目标对象

本实验处理一个实际差异。六个已审阅工具从原文直接发码时，原宿主的五目标对象都能产生。把这些原文交给原生前端，再把输出的 Core JSON 直接送入旧对象入口，结果会改变。新宿主保留旧行为，并提供显式原文往返路径。实测设备为 Apple Silicon，构建从四个文本文件开始，命令每次请求只运行一个进程。

| 工具 | 旧 JSON 入口的五个目标 | 新 JSON 入口与原文字节相同 |
| --- | --- | ---: |
| frontend、driver、renderer | 各拒绝五次 | 15 / 15 |
| bind、coff、check | 各有五个不同的对象 | 15 / 15 |

[逐项对照](compare.json)保留原文、Core、旧对象、新对象的 SHA-256 和拒绝状态。三个差异涉及 Linux ELF 指令本身，旧、新正文分别为 42,296 / 58,308、50,312 / 76,524、39,084 / 51,928 字节。这个结果没有给出旧后端的语义反例，也未证明新编码速度更快。

[同一分流器的读回](probe-record.json)定位了两种原因。六份原文全部返回标签 5。bind、coff、check 的 JSON 进入标签 1。其余三份 JSON 超过分流器 f0 的 b25 所设的 262,144 字节上限，都在 b26 返回 0。另以同一份 bind JSON 在结尾补空格，仅测试这个分流阶段，长度 262,143、262,144、262,145 的返回标签依次为 1、1、0。这个实验没有改旧分流器。

[入口](entry.S)中的 Linner_admit_input 和 Linner_emit_input 处理既有 JSON 路径，Linner_region 处理另一类可直接编译的 HIA 原文。新路径用[原生渲染器](../../examples/hia_bootstrap/assembly_renderer.hepta)重建规范 v1 文本，再用同一个原生前端重新解析。只有生成的 Core 与所给 Core 长度、每个字节均相等，才把文本送入原有编译流程。[组合脚本](reroute.py)仅在准备源码时为两个固定模块重新编号，并插入按工作区大小选择入口的 HIA 函数。请求期间没有宿主 JSON 重写、隐式改版或失败回退。

## 命令接口

标准输入按字节拼接，命令行不传参数。下表的 LF 是单个 0x0a。标准输出只含结果，成功返回 0。对象编译器、语法前端和渲染器是同一个 Mach-O 文件。

| 输入前缀 | 其余输入 | 输出 |
| --- | --- | --- |
| to-core + LF | 支持的 HIA 原文 | 原生前端的 Core JSON |
| to-text + LF | 字节规范的 Core JSON | 往返核对过的 v1 文本 |
| core-v1 空格 TARGET + LF | 字节规范的 Core JSON | 从上述 v1 文本直接生成的对象 |
| TARGET + LF | HIA 原文或旧入口接受的输入 | 原有目标对象 |
| 无前缀 | 完整的自身源码流 | 未签名的宿主主程序 |

显式选择 aarch64-unknown-linux-gnu、aarch64-linux-android、arm64-apple-macos13、arm64-apple-ios16.0 或 aarch64-pc-windows-msvc。core-v1 是管道版本。渲染器按原有模式处理 hepta.hia.program.v6 至 v9，具体操作还需各阶段支持。请求总长含前缀最多 1 MiB。重新排版 JSON、改变字段顺序或添加末尾换行都可能使字节检查失败。该路径比较规范文本和目标对象，未承诺复原注释、空白或 v2 简写。

## 可重建演示

从 Hepta 根目录进入独占的本地工作区。在受信 Mac 上使用系统 Python 3.9 以上版本和 codesign。首次从旧实验恢复的只是原文。可将四个经核对的文件单独移到另一台受信的同平台机器冷启动。

~~~bash
set -euo pipefail
umask 077
H=$(pwd -P)
E="$H/experiments"
D="$E/hia_darwin_core_roundtrip"
P="$E/hia_darwin_cross_source"
R="$H/examples/hia_bootstrap/assembly_renderer.hepta"
W=$(mktemp -d)
B="$W/source"
S="$W/offline"
X="$W/hia-round"
python3 -ISB "$P/sources.py" "$H" "$B"
python3 -ISB "$D/prepare.py" "$E/hia_arm64_cold_start" "$B" "$R" "$S"
(cd "$S" && shasum -a 256 -c "$D/offline.sha256")
/usr/bin/python3 -ISB "$S/cold.py" "$X" | cmp - "$D/boot.json"
~~~

[小程序](add.hia.inc)用 v2 接收两个 u32，返回模 2³² 的和。下面的命令直接从 v2 和 Core 分别生成目标对象，也提供可复查的规范原文。

~~~bash
{ printf 'to-core\n'; cat "$D/add.hia.inc"; } | "$X" >"$W/add.json"
{ printf 'to-text\n'; cat "$W/add.json"; } | "$X" >"$W/add.v1"
T=arm64-apple-ios16.0
{ printf '%s\n' "$T"; cat "$D/add.hia.inc"; } | "$X" >"$W/add.o"
{ printf 'core-v1 %s\n' "$T"; cat "$W/add.json"; } | "$X" >"$W/core.o"
cmp "$W/add.o" "$W/core.o"
/usr/bin/python3 -ISB "$D/demo.py" "$X" | cmp - "$D/demo.json"
/usr/bin/python3 -ISB "$D/arithmetic.py" "$X" | cmp - "$D/arithmetic.json"
/usr/bin/python3 -ISB "$D/companions.py" "$X" "$B" | cmp - "$D/tools.sha256"
/usr/bin/python3 -ISB "$D/readback.py" "$X" | cmp - "$D/readback.json"
~~~

[三种编辑](demo.py)逐目标比较原文 v2、规范 v1 和 Core 的产物，三种操作在每个目标上确实改变了机器码。误写成 int.add 仍可语法往返，十次发码都被拒绝。应分别检查结构、操作语义和发码结果。readback.py 额外使用系统开发工具 nm 和 llvm-objdump，核验真实宿主内容。

## 独立复验

在同一台 Mac 上额外从源码重建[上一代工具](../hia_darwin_cross_source/README.md)，即可对照旧入口和新入口。18 个控制输入包括未知目标、非规范 JSON、重复键、截断、模式错误和超长请求。编辑一个原程序常量后也在五个目标上比较变化。

~~~bash
(cd "$B/offline" && shasum -a 256 -c "$P/offline.sha256")
/usr/bin/python3 -ISB "$B/offline/build.py" "$B/offline" "$W/previous" |
  cmp - "$P/build.json"
/usr/bin/python3 -ISB "$D/compare.py" "$X" "$W/previous" "$B" "$R" |
  cmp - "$D/compare.json"
/usr/bin/python3 -ISB "$D/probe.py" "$S" "$E/hia_darwin_targets_cold" \
  "$E/hia_darwin_command_bind" "$X" "$B" "$R" | cmp - "$D/probe-record.json"
~~~

[分流诊断](probe.py)另以同一固定分流器代码构建临时命令，输入、输出和工作区沿用原调用契约，返回 4 字节标签。[诊断入口](probe.S)仅用于复核六个已登记样本，先核实未签名文件、系统签名及签名后文件再执行，完成即删除。这一步独立于正常构建。

Linux 复核使用 Python 3.12、Clang 21 和 Lean 4.19.0。从上一段准备步骤取得 B、S。仅在独立核对时使用外部汇编器。正常自举并不依赖这组复核工具。

~~~bash
C="$E/hia_darwin_targets_cold"
python3.12 -ISB "$D/writer.py" "$H" "$C" "$E/hia_darwin_core" "$P" "$B" |
  cmp - "$D/writer.patch"
python3.12 -ISB "$D/reference_check.py" "$S" "$C" "$P" | cmp - "$D/reference.json"
python3.12 -ISB "$D/probe.py" "$S" "$C" "$E/hia_darwin_command_bind"
(cd "$E/hia_arm64_platform_boot" && lean -o "$W/Calls.olean" Calls.lean)
LEAN_PATH="$W" lean "$D/Round.lean"
lean "$D/Arithmetic.lean"
~~~

## 证明与可信范围

[Round.lean](Round.lean)证明逐字节比较模型的接受条件等价于列表相等，核对字节读取边界、工作区区间、节点与键容量上界，以及 30 个绑定到实际宿主的 BL 编码和返回地址。[宿主核验](readback.py)还检查六条比较循环指令及分支目的地。这里没有完整形式化启动汇编、加载器行为或编译器语义。

[Arithmetic.lean](Arithmetic.lean)对三个操作和三种固定栈布局建立直接按 AArch64 指令字执行的模型。[提取器](arithmetic.py)从对象读取全部 15 段正文，共 240 个指令字，逐字匹配 Lean 中的输入表。对任意两个 64 位寄存器值，包括任意高位，以及任意初始保存寄存器和私有栈内容，核对返回值为两低 32 位的 HIA 规定运算且高位为零，栈指针、帧指针和链接寄存器恢复，读写位置符合清单。假设标准小端 AArch64 语义、可用且对齐的私有栈、正常调用与返回、无异步异常。指令解释、对象提取器和源级规格与硬件之间的对应仍需信任。本实验没有执行示例对象，也没有声称对任意 HIA 程序、安全性、系统加载、展开或手机实机进行证明。

冷启动使用标准库种子和固定 HIA 布局函数，启动段仍由手写汇编给出。四代重建均从原文得到相同的 3,948,832 字节未签名映像。系统 codesign 只在核对固定工具后执行本地临时签名，并严格核对签名和摘要。内存预留 172 MiB，包含新渲染器两个各 32 MiB 的独立缓冲区。本轮未测峰值常驻内存。JSON 和原文的处理成本也不同。请在独立可信目录复验，不要把未审查程序的输出当工具签名、执行或发布。
