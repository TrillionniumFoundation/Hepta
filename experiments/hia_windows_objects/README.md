# Windows ARM64 对象、PE 链接与算术复验

两台主机都从 [570 份既有原文](../hia_arm64_regions/result.jsonl) 得到了同一份[逐例记录](cases.jsonl)。承载目标是 `aarch64-pc-windows-msvc`，不含 x64、ARM64EC 或 Windows 系统执行。全部 570 份都经 LLD 链入独立的无入口 PE32+ DLL。53 份源码合计声明 79 个导出，其余 517 份保留局部符号。无公共函数的 DLL 只证明结构与链接。所有应用语料均未载入运行。

| 核对项 | 三缓冲原文 | 其他文本及 Core JSON |
| --- | ---: | ---: |
| 对象 / DLL | 457 | 113 |
| 命名函数 | 13,907 | 302 |
| 实际展开记录 | 13,907 | 367 |
| 函数尾声 | 63,881 | 498 |
| 逐页栈访问 | 111,326 | 574 |
| 内部直接调用 | 247,303 | 407 |
| 改写的 Linux 退出保护 | 315,626 | 0 |
| 原始 .text 字节 | 74,223,972 | 267,700 |
| Windows .text 字节 | 75,058,952 | 270,636 |

## 实现和边界

Linux 路径先用 [hia-as](../hia_arm64_source_single/README.md) 读取原始汇编或 Core JSON，再把固定的 Linux AArch64 ELF 可重定位对象传给 [HIA 发码器](windows.hepta.inc)。两步都在 HIA 可执行程序中完成。没有运行时 C、Python 或 LLVM 代码生成。实验保留中间 ELF，尚未合成单一多目标命令。开发用 [Python 作者工具](author_windows.py) 可从受限构造式重建发码器源码。末尾五个不可达的函数为已有 Darwin 绑定器预留位置。Linux 工具直接运行首函数。

Mac 端使用 [Darwin 宿主](../hia_darwin_complete_objects/README.md) 从这份源码生成 Mach-O，再由 Apple 系统工具链接已验收的 stdio、组件与宿主。113 份走同源 HIA 前端和类型化发码器。其余 457 份从既有 Mac 原生 HIA 生成的 Linux 工具镜像中提取正文，使用之前的 Python ELF 参考写入器重建中间容器。中间 ELF 均先与原有 570 个固定摘要比较。两端的 COFF 转换完整使用 HIA，Python 负责验收编排。Mac 端还依赖已有本地 LLVM 的 ARM64 COFF/PE 支持。

- 每段真实函数都有 x29/x30 帧链，包括编译器生成的内部包装函数。每减少 4096 字节 SP 立即写入该页一次，栈始终 16 字节对齐。重算所有跨函数 BL 位移，局部分支仍须落在当前正文内。保留原来的 x0 至 x7 传参及私有调用约定。公共入口按原 HIA 签名解释。三缓冲根入口为 x0 至 x5 中三对指针和长度，辅助函数仍为私有。保留调用者须满足的借用、有效内存及输出容量前提。
- 三缓冲旧保护中的三条 Linux 退出指令改成等长的三条 BRK #86。其他路线保留现有 BRK。没有引入可恢复错误或写回回滚语义。没有执行异常指令。逐条反汇编检查 x18 和 x19 至 x28、FP/LR、分支与尾声，回读本地及公开符号。没有对浮点、变参、栈传参、语言异常处理、外部链接调用或任意其他 ABI 作保证。
- 生成完整 .pdata、.xdata、ARM64 ADDR32NB 重定位。独立 [Python 模型](model_win.py) 重新编码整个对象。反向核对从实际展开描述和正文恢复旧帧、守卫、直接调用，与原 ELF 的 .text 比较。链接后核对 PE 入口、指令、按地址修正的展开表、无导入和导出名称及地址。过程依赖原 HIA 发码器的约定，面向经过固定身份核验的输入。底层 HIA 工具不承担通用 ELF 解析或安全准入。
- [独立控制](controls.py) 用 Clang 的 .seh 指令生成 1 到 16 页、0/2/31/32/65 个尾声的 80 种参考，比较代码和展开字节。覆盖短头与扩展头，原语料有 111 个扩展头。对 7,840 个抽象状态检查已执行指令的反向恢复。对固定算术资料做 8 项单点变化控制，变化对象只读不执行。这些检查未覆盖 Windows 的栈保护页处理、内核异常派发、加载器或真实展开过程。深调用链可能耗尽系统线程栈，未测系统资源上限。
- [算术测试](math_win.py) 严格固定两个纯数值样例和实际指令摘要。只在此处将 PE 中已核对的指令原样置于本机测试文件，保留内部相对位移。从 C 以 64 位载体调用，覆盖全部 65,536 个 u8 加法对、布尔取反、8 参数末位选择、窄输入高位和三缓冲长度。每台主机 66,119 次外部测试调用，含一次 x19、x20、FP、SP 与嵌套返回检查。三缓冲示例使用测试专有局部地址。单独编译的 Windows C 调用者与 HIA 对象也已链接并读回。实际执行环境只有 Apple Silicon macOS 与 Linux qemu-aarch64，均未将 PE 当作系统应用运行。

[Linux 报告](linux.json)、[两端摘要](comparison.json)、[控制](controls.json)、[Mac 算术](mac_math.json)、[Linux 算术](linux_math.json) 可配合 [逐例记录](cases.jsonl) 复核。每个对象单独使用固定 DLL 文件名、禁用链接器时间戳和相同的链接选项。两个不同版本的 LLD 输出也一致。此处不验证跨机器性能或安全性。

## Linux 复验

按 [单命令实验](../hia_arm64_source_single/README.md) 准备可信 Hepta 树 H、区域版目录 C、工具目录 B 和已构建的 hia-as 绝对路径 A。下面在 Linux x86-64 使用 Python 3.12、QEMU AArch64 用户态、Clang/LLVM/LLD 21。使用私有可执行临时目录，工具与固定输入均来自无并发写入的受信检出。

~~~bash
set -euo pipefail
umask 077
E="$H/experiments"
D="$E/hia_windows_objects"
T="$E/hia_arm64_typed_text"
J="$E/hia_arm64_core_json"
W=$(mktemp -d)
python3.12 -IB "$D/author_windows.py" "$H" | cmp - "$D/windows.hepta.inc"
python3.12 -IB "$D/linux.py" "$H" "$E/hia_arm64_expanded_host" "$C" "$J" "$T" \
  "$E/hia_arm64_source_single" "$B/builder" "$A" "$W/control"
cmp "$D/cases.jsonl" "$W/control/cases.jsonl"
python3.12 -IB "$D/call_linux.py" "$T" "$E/hia_darwin_typed_objects" \
  "$A" "$W/control/win-coff" "$W/math"
cmp "$D/linux_math.json" "$W/math/arithmetic.json"
python3.12 -IB "$D/controls.py" "$W/math" | cmp - "$D/controls.json"
~~~

已核对工具后，可以用 [one.py](one.py) 单独取一份对象。目标和路径必须精确匹配清单，原文、中间 ELF、工具和最终 COFF 摘要均会再次核对。此命令不加载样本。

~~~bash
python3.12 -IB "$D/one.py" aarch64-pc-windows-msvc "$H" "$A" "$W/control/win-coff" \
  benchmarks/hia_upstream_factorial/c_stb_div_floor-before.hepta > "$W/target.obj"
llvm-readobj-21 --symbols --unwind "$W/target.obj"
~~~

## Apple Silicon 复验

K 是 [形参升级](../hia_darwin_formals/README.md) 自举包的解包目录。R 是 [Darwin 重建](../hia_darwin_complete_objects/README.md) 的 rebuilt 目录，包含 3 和 seed。LLVM_BIN 是现有 Darwin LLVM 工具目录，含 ld.lld、llvm-objdump 和 llvm-readobj。本轮使用本地 Android NDK r28b 提供的 LLVM 19 处理 Windows 格式，宿主使用 Apple Clang 21。工具本身也核对固定摘要。另一个已核对的输入选项是把倒数第六项 H 原文树替换为前述实验生成的 bulk.xz。

~~~bash
set -euo pipefail
umask 077
E="$H/experiments"
D="$E/hia_windows_objects"
W=$(mktemp -d)
python3 -IBS "$D/mac.py" "$E/hia_arm64_typed_text" "$E/hia_darwin_typed_objects" \
  "$E/hia_darwin_three_objects" "$E/hia_arm64_regions/result.jsonl" "$H" \
  "$E/hia_arm64_source_single/results.json" "$K/hia" "$R" "$LLVM_BIN" "$W/check"
cmp "$D/cases.jsonl" "$W/check/cases.jsonl"
cmp "$D/mac_math.json" "$W/check/arithmetic.json"
~~~
