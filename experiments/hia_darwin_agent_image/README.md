# 用一个可自举的 Mac 原生程序承载四个 Agent 工具

[原六目标命令](../hia_darwin_self_cross/README.md)已能从 19 个 HIA 模块自举。其 MCP 包仍另需三个原生程序。本实验把四个角色放进同一个 Mach-O 程序，复用内部原有的 HIA 原文前端，新增原来的移动端寄存器计划发码器和 Win64 结构检查器。总计 21 个 HIA 模块和一个固定的手写启动段。本地 MCP 层使用 Python 标准库，继续逐请求启动原生进程。无需后台守护服务。

## 入口

每个进程处理一次标准输入，不接受命令行选项。普通的六目标操作按[原协议](../hia_cross_native/README.md)调用，包括 v1/v2 原文子集、受限分支、只读/可写借用、显式寄存器计划等。各目标的支持范围保留原有差异。

| 角色 | 新命令标准输入 | 原生执行模块 |
| --- | --- | --- |
| hia-cross | 原请求不加前缀，长度小于 1 MiB | 0 及原有分派 |
| frontend | @front1 加 LF，再接 HIA 文本 | 2 |
| mobile-reg | @m-reg1 加 LF，再接显式移动目标和 HIAREG01 原文 | 19 |
| wcheck | @wcheck 加 LF，再接 Win64 计划首行和对应 COFF 对象 | 20 |

新增三个前缀各为八字节，载荷各至多 1 MiB。移动目标是 ARM64 Android、macOS 和 iOS 设备。Win64 结构检查只用于已批准的 x86-64 计划和相应对象，不构成任意代码的语义证明。MCP 接口维持单行上限、固定工具摘要、已知操作及路径约束。客户端不能指定执行程序或路径，不能启动自举流程，不能要求执行候选。普通跨目标模式禁止使用新命令前缀。

单独运行原生命令可用 HIAMCP07 自举帧。其内容为 21 份 HIA 原文，每份前缀是八字节小端长度。帧大于 4 MiB 且至多 8 MiB。命令直接输出完整未签名程序。首代生成需要标准库种子和 HIA 布局器，后续各代直接由同一程序重建。四代签名均由系统临时签名工具完成，仅对逐字节核对过的受信工具执行，未使用分发凭据。

## 结果

- [冷启动](boot.json)从四个文本文件开始。原生工具本体包含 6,344,476 字节模块正文。之前四个签名程序共 9,431,360 字节，本次一个 6,864,048 字节，少 2,567,312 字节，约 27.2%。这些数字只计原生命令，不包含 Python、本机开发工具或操作系统。静态虚拟工作区仍为 30 MiB，未测常驻内存或端到端加速。
- [完整 MCP 对照](session.json)在 Apple Silicon 真机通过本地标准流完成，412 个请求与先前结果相同。含 59 次查询、38 次文本解析、210 次发码、90 对候选和 15 次拒绝。另核对原生响应的完整字节摘要，分别为 frontend 128 次、hia-cross 558 次、mobile-reg 45 次、wcheck 48 次。计数来自原生回放过程，不代表每个 MCP 请求只启动一次进程。
- [对象与自举差分](comparison.json)对每个模块分别改动一处常量，用独立种子和布局器计算预期，核验本机新程序对这些原文的输出。21 个变体各有且仅有一个字节变化。原有六目标 demo 仍逐字节等于旧命令的结果。变体未签名、未执行。
- [独立布局验证](verification.json)对照 181 个启动指令字、16 个 ABI 槽、调用地址和完整的未签名主程序。另由 [Lean](AgentImage.lean)核对 28 条 BL 的编码与目标、21 个模块的布局预算、三种工作区、长度表及复制索引。
- [固定机器码检查](machine.json)以输入接收结束为起点。Z3 对 0 至 8 MiB 的任意输入长度和任意首个 64 位字，检验读取条件、首个 HIA 调用的模块和参数、区域不重叠以及直接拒绝的分支。对四个只在字表中改变的标识、跳转或容量控制都拒绝。路径到首次调用为止。后续 HIA 模块、系统 I/O、ABI 的硬件实现和返回语义未被此检查证明。工具输出仅比较，不作为应用运行。

## 复验

使用固定、已审核的 Hepta 树和新的私有目录。准备需要 Python 3.9 以上版本。本机使用系统 Python 与 codesign。系统或工具版本改变时请重新核对映像与签名摘要。正常启动不使用 Clang，独立验证另用 Clang 和 Lean。

~~~bash
set -euo pipefail
umask 077
H=$(pwd -P)
E="$H/experiments"
D="$E/hia_darwin_agent_image"
P="$E/hia_darwin_cross_source"
C="$E/hia_darwin_targets_cold"
A="$E/hia_darwin_core"
SIX="$E/hia_darwin_self_cross"
SYN="$E/hia_darwin_syntax"
W=$(mktemp -d)
S="$W/source/offline"
K="$W/kit"
python3 -ISB "$P/sources.py" "$H" "$W/source"
python3 -ISB "$D/prepare.py" "$S" "$SIX" "$K"
(cd "$K" && shasum -a 256 -c "$D/offline.sha256")
~~~

K 目录可独立在 Mac 上构建。下面的本机接入还依赖相邻实验的已固定 Python 源码。TRANSPORT 和 TRACE 按[语法工具](../hia_darwin_syntax/README.md)的回放说明准备。

~~~bash
X="$W/hia-agent-image"
/usr/bin/python3 -ISB "$K/build.py" "$X" | cmp - "$D/boot.json"
printf 'demo' | "$X" >"$W/tiny.hia"
{ printf '@front1\n'; cat "$W/tiny.hia"; } | "$X" >"$W/core.json"
{ printf 'flow arm64-apple-ios16.0\n'; cat "$W/tiny.hia"; } | "$X" >"$W/tiny.o"
/usr/bin/python3 -ISB "$D/adapter.py" "$X" "$SYN" "$S/mobile_check.py" "$W/local" |
  cmp - "$D/adapter.json"
printf '%s\n' '{"name":"hia_lookup","arguments":{"query":"spec int.add.wrap"}}' |
  /usr/bin/python3 -ISB "$W/local/agent.py" "$W/local"
/usr/bin/python3 -ISB "$D/replay_test.py" "$W/local" "$SYN" "$TRANSPORT" "$TRACE" |
  cmp - "$D/session.json"
~~~

也可以准备一个[七文件纯文本目录](bundle.sha256)，包含冷启动原文、生成器、安装脚本及 MCP 所需的两份 Python 文件。第一条准备命令可在 Linux 上执行，之后只需携带这七个文件。在独立的 Apple Silicon 私有工作区，先核对清单，再执行 install。上面的 local 目录仅用于最后一步独立对照。下列命令不创建系统服务。

~~~bash
python3 -ISB "$D/kit.py" pack "$K" "$SYN" "$S/mobile_check.py" "$W/pack" |
  cmp - "$D/bundle.sha256"
(cd "$W/pack" && shasum -a 256 -c "$D/bundle.sha256")
/usr/bin/python3 -ISB "$W/pack/kit.py" install "$W/fresh" | cmp - "$D/boot.json"
/usr/bin/python3 -ISB "$D/smoke.py" "$W/fresh" "$W/local" | cmp - "$D/standalone.json"
~~~

在本地将 MCP 客户端的启动命令设为 /usr/bin/python3，依次传入 -ISB、上述本地 agent.py 的绝对路径、本地目录绝对路径和 --stdio。只有三个运行文件，分别为 agent.py、mobile_check.py 和 hia-agent-image。

独立差分还需要之前的可信 Mac 工具包。该工具包只提供对照。

~~~bash
/usr/bin/python3 -ISB "$S/build.py" "$S" "$W/previous" | cmp - "$P/build.json"
TMPDIR="$W" /usr/bin/python3 -ISB "$D/verify.py" "$K" "$C" "$A" "$P" "$SIX" |
  cmp - "$D/verification.json"
TMPDIR="$W" /usr/bin/python3 -ISB "$D/compare.py" "$X" "$K" "$C" "$A" "$P" "$SIX" \
  "$W/previous/hia-cross" | cmp - "$D/comparison.json"
~~~

Linux 上同样先生成 K，用 Python 3.12、Clang 21、Lean 4.19.0 和 z3-solver 4.15.4。ZPY 指向已含该包的 Python。

~~~bash
TMPDIR="$W" python3.12 -ISB "$D/verify.py" "$K" "$C" "$A" "$P" "$SIX" >"$W/fresh.json"
python3.12 -ISB "$D/proof.py" "$W/fresh.json" | cmp - "$D/proof.json"
(cd "$E/hia_arm64_platform_boot" && lean -o "$W/Calls.olean" Calls.lean)
(cd "$P" && LEAN_PATH="$W" lean -o "$W/Cross.olean" Cross.lean)
LEAN_PATH="$W" lean "$D/AgentImage.lean"
"$ZPY" -IB "$D/machine.py" "$K" | cmp - "$D/machine.json"
~~~
