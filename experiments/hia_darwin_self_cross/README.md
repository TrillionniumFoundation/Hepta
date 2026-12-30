# 在 Mac 上自举六目标 HIA 命令

先前的[双程序方案](../hia_darwin_cross_source/README.md)由 hia-maker 读取 17 个模块，生成 hia-cross。这里六目标命令本身接受包括编译器和写出器在内的 19 份 HIA 原文并重建整个主程序。普通请求继续使用原先的 17 个模块。

在 Apple Silicon 的 macOS 26.6.2 实测。初始离线包共四个文本文件。首代使用标准库种子汇编 HIA，在种子解释器上调用固定的 HIA 布局函数。后续四次重建各由一个重新生成并验证过的本地进程完成，均直接输出完整 Mach-O 主程序。运行时包含手写启动汇编和 HIA 生成的机器码，系统动态库提供 read 与 write。正常自举不调用其他编译器、C 代码、外部汇编器或系统链接器。临时签名由系统 codesign 独立执行。

## 在 Mac 复现

仅在受信的一致源码树、无其他写入者的本地目录运行。准备步骤使用 Python 3.9 以上版本。离线包不含预编译程序。系统临时签名只用于已经核对的固定编译工具，签名或系统版本改变时应重新核验。没有签名发布、应用执行或设备部署。

~~~bash
set -euo pipefail
umask 077
H=$(pwd -P)
E="$H/experiments"
D="$E/hia_darwin_self_cross"
P="$E/hia_darwin_cross_source"
C="$E/hia_darwin_targets_cold"
A="$E/hia_darwin_core"
W=$(mktemp -d)
S="$W/source/offline"
K="$W/kit"
python3 -ISB "$P/sources.py" "$H" "$W/source"
python3 -ISB "$D/prepare.py" "$S" "$K"
(cd "$K" && shasum -a 256 -c "$D/offline.sha256")
~~~

可单独将 K 中的四个文件转入 Apple Silicon 私有临时目录。新工具不依赖旧的 hia-maker 或 hia-cross 二进制文件。

~~~bash
X="$W/hia-self-cross"
/usr/bin/python3 -ISB "$K/build.py" "$X" | cmp - "$D/boot.json"
printf 'targets' | "$X"
printf 'demo' | "$X" >"$W/tiny.hia"
{ printf 'flow arm64-apple-ios16.0\n'; cat "$W/tiny.hia"; } | "$X" >"$W/tiny.o"
/usr/bin/python3 -ISB "$K/build.py" frame >"$W/six.bundle"
"$X" <"$W/six.bundle" >"$W/successor.unsigned"
(cd "$W" && shasum -a 256 -c <<'DIGEST'
e2d2112eb62ae100e438f0f36f03527ac70d162bc994d9d3298e05e092f454cd  successor.unsigned
DIGEST
)
~~~

命令不接受参数。标准输入至多 8 MiB。普通请求小于 1 MiB，沿用[六目标原文接口](../hia_cross_native/README.md)，结果至多 1 MiB。目标为 x86-64 Linux、ARM64 Linux、Android ARM64、macOS ARM64、iOS ARM64 设备和 Windows x86-64。flow、buffer、mutable、rollback、寄存器计划等仍有各自的限制。此处 Windows 使用 x86-64。另一个[五种 ARM64 目标的工具](../hia_arm64_darwin_targets/README.md)提供 Windows ARM64。

自举请求长度大于 4 MiB 且至多 8 MiB。头为八字节 HIASIX06，之后是 19 次“小端 u64 长度、对应字节的 HIA 原文”。单段 32 字节至 1 MiB，精确计数并要求换行结尾。[准备代码](prepare.py)组合原有 17 份跨目标原文、原平台编译器和[专用于六目标的 HIA 写出器](writer.py)。写出器由相邻 HIA 程序的固定子集、调用重编号和新入口指令表生成。标准输入在进入内部对象布局前检查自举标识。仅内部编译结果使用该布局接口。错误参数返回 64，超限或大请求标识不符返回 74，普通请求或构建拒绝返回 75，I/O 错误返回 4。

## 可核查的结果

- [四代记录](boot.json)中，原文合计 5,153,626 字节，带头输入 5,153,786 字节。19 个模块的正文合计 6,202,712 字节。编译器中间模块按 64 KiB 补齐后合计 6,946,816 字节，写出器最后生成 6,832,416 字节的主程序。四个未签名映像逐字节相同，四个临时签名映像的长度和 SHA-256 也完全相同。
- [差分](comparison.json)逐个改动模块中首个 u64 常量的低位。19 份新程序各只改变输出映像中的一个字节，均逐字节等于独立种子和布局计算的预期，未签名或运行任何变体。另有 11 个拒绝控制，旧命令拒绝新的自举流。demo 的六个目标对象都和原入口相同。
- [布局](verification.json)用 Mac 和 Linux 两边的 Clang 交叉汇编启动段与 16 个 Apple ABI 适配槽，再从 HIA 原文、独立布局与相对调用重建整个未签名映像。两个工作区的独立核对产生相同的记录。新增写出器、编译器宿主与输入应用目标分开处理。只对编译器本体沿用原有 Darwin 守卫检查与 BRK 替换。
- [Lean](SelfCross.lean)绑定物件中 9 个入口调用和 16 个控制器调用，核对目标、返回位置、模块容量、帧表与工作区、复制步长和清零索引的算术边界。普通模式与重建模式共用 30 MiB 的静态虚拟区，分时使用不同布局。未测进程常驻内存。未证明整个汇编器、操作系统 ABI 或任意生成程序的安全性。
- [MCP 回放](session.json)在本地新目录让现有 stdio 工具包使用新的六目标命令。412 个请求和旧工具包的逐条回执相同，包括 59 次查询、38 次前端、210 次发码、90 对候选、15 次拒绝。实际记录的六目标子命令调用为 558 次。上层服务依赖 Python、本机前端、mobile-reg 和 Win64 检查器。没有运行候选或重配既有服务。

## 独立复核

在 Mac 的准备工作区，先构建用于差分的旧工具包。另按[原语法实验](../hia_darwin_syntax/README.md)准备 TRANSPORT 和 TRACE，TRACE 同目录应含 trace.wire.xz。以下仅在新目录使用现有 MCP 入口。

~~~bash
/usr/bin/python3 -ISB "$S/build.py" "$S" "$W/previous" | cmp - "$P/build.json"
TMPDIR="$W" /usr/bin/python3 -ISB "$D/verify.py" "$K" "$C" "$A" "$P" >"$W/fresh.json"
cmp "$W/fresh.json" "$D/verification.json"
TMPDIR="$W" /usr/bin/python3 -ISB "$D/compare.py" "$X" "$K" "$C" "$A" "$P" \
  "$W/previous/hia-cross" | cmp - "$D/comparison.json"
/usr/bin/python3 -ISB "$D/session_test.py" "$X" "$P" "$W/previous" \
  "$E/hia_darwin_syntax" "$TRANSPORT" "$TRACE" "$W/local" | cmp - "$D/session.json"
~~~

在 Linux 也从第一段命令准备离线包，再用 Python 3.12、Clang 21 和 Lean 4.19.0 复核。PATH 需有 clang，目标包括 AArch64 和 Apple ARM64。Lean 的输入由[绑定脚本](proof.py)与前一步重新得到的回执逐项核对。

~~~bash
TMPDIR="$W" python3.12 -ISB "$D/verify.py" "$K" "$C" "$A" "$P" >"$W/fresh.json"
python3.12 -ISB "$D/proof.py" "$W/fresh.json" | cmp - "$D/proof.json"
(cd "$E/hia_arm64_platform_boot" && lean -o "$W/Calls.olean" Calls.lean)
(cd "$P" && LEAN_PATH="$W" lean -o "$W/Cross.olean" Cross.lean)
LEAN_PATH="$W" lean "$D/SelfCross.lean"
~~~
