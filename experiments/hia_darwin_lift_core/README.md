# 在 Apple Silicon 上将已准入的 JSON 转成可编辑 HIA

本实验解决两种输入差异。[规范 Core 入口](../hia_darwin_core_roundtrip/README.md)要求前端重建的 JSON 与请求逐字节一致。旧版本、字段顺序不同的 JSON、复合程序等在这个入口会被拒绝。原文前端另有独立的 FP64 研究格式。本包从[扩容和研究工具包](../hia_darwin_wide_core/README.md)继续，保留普通入口及研究标识，额外增加 lift-v1。没有修改已发布的 hia-self、MCP 或普通 verifier 的接受集合。

## 入口

- 单个请求由标准输入送入同一个 HIA 生成的 Mac 命令行工具，结果写到标准输出。无命令行选项。第一行结束符固定为 LF。每次只处理一条请求。
- lift-v1 后接已登记的原始 JSON，首字节必须是左花括号。含请求头至多 1 MiB。输出是原语级 hia-asm.v1 文本，至多 1 MiB。结果采用规范拼写。调度仅接受旧路由返回的三种 JSON 类别。复合程序先调原有两条降为原语的路径之一，原语结果至多 256 KiB。然后执行原有 Core 准入、版本转换和 ARM64 类型发码。最后将发码使用的同一缓冲区交给原生 HIA 渲染器。任一环节失败都不输出结果。
- to-core 后接 HIA 文本，返回上限 2 MiB 的前端 JSON。to-text 后接规范 JSON，仍要求逐字节往返。core-v1 后接空格和明确的目标三元组，再换行传入规范 JSON。不自动改走 lift-v1。解析成功与可生成目标对象是两项检查。
- 这种转换不会尝试把复合类型的抽象结构、原有空格或字段顺序还原。五目标覆盖 ARM64 Linux、Android、macOS、iOS 设备和 Windows，沿用[平台命令](../hia_arm64_runtime_targets/README.md)的目标 ABI 与拒绝条件。未执行任何样本程序或目标对象。

## 证据和边界

[冷启动回执](boot.json)来自 Apple Silicon 本机。四个文本文件构成离线包，首代依赖标准库种子解释 HIA 布局器，此后单进程重建四代，四代未签名及系统本地临时签名后的程序各自固定。启动代码的命令分流与内存布局在[入口汇编](entry.S)和 [HIA 写出器差分](writer.patch)内，语法、复合转换、准入、版本转换、发码、渲染均由原来的 HIA 模块执行。常规构建不需要 Clang。[对照](control.json)也核对了 17 组件六目标程序的未签名主程序。原版对新增 56 个 lift-v1 请求都拒绝，当前严格 to-text 仍拒绝对应的原始 JSON。新增入口拒绝了 12 个错误格式和容量控制。

[基线](baseline.json)在 1,364 条已登记输入中，1,307 条经原文前端及严格 Core 入口通过，56 条直接把原始 JSON 传给严格 Core 入口被拒，另有 1 条独立研究格式在普通前端被拒。先前的原文直出命令可以处理这些输入。本次分别对原文、显式 JSON 转换使用不同的请求，核对每个目标的完整对象长度及 SHA-256。完全相同的输入只合并在五目标对照也相同时。每个测试目录另保留独立的逐条 JSONL 回执，可由下面命令再生。两份源片段仍按原协议单独处理，没有计入可独立编译的 794 份 Runtime 输入。

[完整结果](result.json)经 1,145 份不同输入实际产生 5,725 个规范 Core 与目标的对象组合。映射至清单后，Runtime 794 × 5、Hepta 570 × 5 共 6,820 项均匹配，未发现长度或摘要差异。1,270 份原文逐字节恢复，38 份恢复为不同拼写的规范文本。含 33 条超过 1 MiB 的 Core。旧 JSON 中 34 条结构相同、17 条只发生版本标识提升、5 条复合程序被降为原语。对这 56 条和五个目标，另行生成原始 JSON 和转换后 HIA 文本的对象，执行 280 组三路完整字节比较。复合程序的原结构未保留。这里只核对固定样本三路结果的一致性，未作独立语义证明。

[独立验证](verification.json)从工具包原文再生写出器，并使用已有 Apple 目标的 Clang 汇编入口，对照 532 个指令字和完整的 Mach-O 主程序。[Lean](Lift.lean)核对 34 个调用目标、28 个条件分支的相对偏移，证明状态模型中成功要求准入成功、转换长度相等、发码长度非空且满足对齐，给出逐字节复制的边界及递减量。

[机器检查器](machine.py)重新构建固定未签名主程序。从 1 至 1,048,568 个载荷字节的 lift-v1 已选分支入口开始，按实际指令字解码固定路径中的比较、跳转、寄存器运算和调用参数。用 Z3 4.15.4 遍历可行路径，对所有首字节和各阶段任意 32 位返回值核对到复制开始或拒绝的条件。结果为[3 个成功、31 个拒绝路径](machine.json)，15 处调用参数检查。独立地颠倒四个条件分支的模型输入均破坏结果契约。这些修改只存在于内存中的字表。

上述结论依赖入口调用约定、互不重叠且充足的缓冲、标准栈帧、被调过程保留约定寄存器及正确写出。模型摘要处理清零与复制循环，假定 HIA 被调模块为不透明的正常返回过程，未验证其内部逻辑、系统 I/O、硬件实现、任意 JSON 的语义或应用行为。数字是固定语料的兼容性记录，不提供通用程序安全保证。

## 复验

在固定 Hepta 源码树根目录开始，使用独立临时目录。Linux 复核使用 Python 3.12、Clang 21、Lean 4.19.0 和已带 z3-solver 4.15.4 的 Python。Mac 复核使用系统 Python 3.9 以上版本和系统 codesign。在受信的本地环境检查输入与签名前后摘要，工具或 SDK 改变时需要重新核验。

~~~bash
set -euo pipefail
umask 077
H=$(pwd -P)
E="$H/experiments"
D="$E/hia_darwin_lift_core"
C="$E/hia_darwin_targets_cold"
P="$E/hia_darwin_core_roundtrip"
B="$E/hia_arm64_cold_start"
L="$E/hia_darwin_wide_core"
W=$(mktemp -d)
python3 -ISB "$E/hia_darwin_cross_source/sources.py" "$H" "$W/source"
python3 -ISB "$P/prepare.py" "$B" "$W/source" \
  "$H/examples/hia_bootstrap/assembly_renderer.hepta" "$W/base"
python3 -ISB "$L/prepare.py" "$W/base" "$B" "$W/wide"
python3 -ISB "$L/cycle.py" "$W/wide" "$B" "$W/cycle"
python3 -ISB "$L/word.py" "$W/cycle" "$B" "$W/word"
python3 -ISB "$D/prepare.py" "$W/word" "$B" "$W/lift"
(cd "$W/lift" && shasum -a 256 -c "$D/offline.sha256")
~~~

在 Mac 上执行下面的冷启动。DATA、BULK、REGIONS 按[本机五目标的完整复验](../hia_arm64_darwin_targets/README.md)准备。DATA 含固定的 runtime.xz 与 expected.bin，BULK 指向 bulk.xz，REGIONS 指向对应的 result.jsonl。两轮广度核验都遍历 1,145 份不同输入，记录映射回 1,364 个登记位置。会调用大量本地进程，可能需要较长时间。

~~~bash
/usr/bin/python3 -ISB "$W/wide/cold.py" "$W/hia-room" | cmp - "$L/boot.json"
/usr/bin/python3 -ISB "$W/lift/cold.py" "$W/hia-lift" | cmp - "$D/boot.json"
/usr/bin/python3 -ISB "$D/control.py" "$W/hia-lift" "$W/hia-room" \
  "$W/lift" "$C" "$BULK" "$REGIONS" "$W/source/cross.bundle" | cmp - "$D/control.json"
/usr/bin/python3 -ISB "$D/broad.py" "$W/hia-room" "$W/wide" "$C" "$DATA" \
  "$BULK" "$REGIONS" "$W/old.jsonl" | cmp - "$D/baseline.json"
/usr/bin/python3 -ISB "$D/broad.py" "$W/hia-lift" "$W/lift" "$C" "$DATA" \
  "$BULK" "$REGIONS" "$W/new.jsonl" | cmp - "$D/result.json"
~~~

处理单个已核对的 JSON 源码时，令 INPUT 指向该文件。以下以 iOS 设备为目标，仅生成可重定位对象。

~~~bash
{ printf 'lift-v1\n'; cat "$INPUT"; } | "$W/hia-lift" >"$W/source.hia"
{ printf 'to-core\n'; cat "$W/source.hia"; } | "$W/hia-lift" >"$W/normalized.json"
{ printf 'core-v1 arm64-apple-ios16.0\n'; cat "$W/normalized.json"; } |
  "$W/hia-lift" >"$W/core.o"
{ printf 'arm64-apple-ios16.0\n'; cat "$INPUT"; } | "$W/hia-lift" >"$W/original.o"
cmp "$W/core.o" "$W/original.o"
~~~

在 Linux 独立复核原文、实际指令、Lean 与 Z3。ZPY 为带有上述固定版本 Z3 的 Python 绝对路径。

~~~bash
python3.12 -ISB "$D/verify.py" "$H" "$W/source" "$W/word" "$W/lift" |
  cmp - "$D/verification.json"
(cd "$E/hia_arm64_platform_boot" && lean -o "$W/Calls.olean" Calls.lean)
(cd "$P" && LEAN_PATH="$W" lean -o "$W/Round.olean" Round.lean)
LEAN_PATH="$W" lean "$D/Lift.lean"
"$ZPY" -IB "$D/machine.py" "$W/lift" | cmp - "$D/machine.json"
~~~
