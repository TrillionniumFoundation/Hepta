# 在 Apple Silicon 上用 HIA 生成独立命令和显式入口

在 macOS 26.6.2 上，从[五目标冷启动](../hia_darwin_targets_cold)的受信原文开始，只替换十一模块中的目标驱动。改动由[一份 HIA 差分](driver.patch)给出。原工具读入新原文生成新版编译器，新版重建自身逐字节相同，换回上一版原文又能还原原版主程序。新增命令由 HIA 直接写出 Mach-O 主程序。四个工具的生成和自举均不经 C、外部汇编器或系统链接器。

| 命令 | 输入和职责 | 正文字节 |
| --- | --- | ---: |
| hia-commands | 原有五种 ARM64 目标、显式入口、独立命令和自举协议 | 见[自举回执](build.json) |
| hia-frontend | HIA 文本至 Core JSON，限于解析 | 283,688 |
| hia-bind | [受限内部协议](../hia_arm64_entry_binding)为 Linux ARM64 ELF 加入一个函数别名 | 58,308 |
| hia-coff | HIAREG01 寄存器计划至 Windows x86-64 COFF | 76,524 |
| hia-check | Win64 计划首行及对象至结构回执 | 51,928 |

编译器的签名映像 SHA-256 为 `9e96f05ab9d77a396d7b0d587dc06c55d956bd05dfd269ad64e18d4b427fa00b`。后四个命令各为 835,872 字节的未签名 MH_EXECUTE，本次系统临时签名后各为 855,776 字节。每个程序仅从 libSystem 导入 read、write。运行时各命令独立处理一次请求，无需 Python。上层工具仍使用 Python 标准库做来源、准入、调用及全字节对照。

## 从源码构建

固定使用审阅过的 Hepta 树，在 Apple Silicon 私有工作目录操作。需要本机 Python 3.9 以上、系统 codesign 和已配置的 Apple 开发工具。构建对固定来源、编译器及签名前后摘要有精确限制。操作系统或工具版本改变时请重新核验。仅使用系统本地临时签名，未进行分发签名和部署。

~~~bash
set -euo pipefail
umask 077
H=$(pwd -P)
E="$H/experiments"
D="$E/hia_darwin_command_bind"
C="$E/hia_darwin_targets_cold"
B="$E/hia_arm64_entry_binding"
W=$(mktemp -d)
S="$W/src"
K="$W/bin"
/usr/bin/python3 -ISB "$D/collect.py" "$H" "$S"
/bin/sh "$S/base/build.sh" "$S/base" "$W/base" | cmp - "$C/generations.sha256"
/usr/bin/python3 -ISB "$D/build.py" "$C" "$S" "$W/base/g3" "$K" | cmp - "$D/build.json"
/usr/bin/python3 -ISB "$D/readback.py" "$K" | cmp - "$D/readback.json"
printf 'targets\n' | "$K/hia-commands"
"$K/hia-frontend" <"$B/probe.hepta.inc" >"$W/probe.json"
"$K/hia-coff" <"$E/hia_win64_coff/weighted.reg" >"$W/weighted.obj"
{ head -n 1 "$E/hia_win64_coff/weighted.reg"; cat "$W/weighted.obj"; } |
  "$K/hia-check" >"$W/receipt"
~~~

[构建程序](build.py)在上代冷启动后只用 HIA 编译器产生可执行映像。它另用标准库种子和独立布局复核原始字节，在运行前固定每个完整映像的摘要与系统签名。运行时内部的 `arm64-apple-macos13.cli` 加 LF 后接原文可生成命令。三缓冲区 f0 的签名只表明 ABI。独立命令还要求返回值确实是非空输出的字节数，保留此模式给上述固定工具。每个输入、输出和工作区上限各 1 MiB。超过输入限制返回 74，输出为空或长度超过限制返回 75，无参数模式之外返回 64。

[命令入口](entry.S)用 53 条手写指令读写标准流、调用 f0，调用点及布局编码嵌入 HIA 驱动。编译器先从原文生成内部 ELF，再在同一进程执行 HIA 指令转换与 Mach-O 布局。四个已审核命令的原文入口都是局部 f0，六个整数寄存器对应三个指针与长度，返回值由 w0 传递。命令使用 4 MiB 零填充空间，首地址由 x28 保存。程序保留固定实验 UUID，文件身份以完整摘要核对。手写入口、标准库启动种子、系统加载器、libSystem 及平台的签名策略都在信任边界内。

## 显式别名与真实调用

只对已登记的本地源码调用 [alias.py](alias.py)。操作者需显式指定目标、f0、链接名和栈预算。目标限 `aarch64-unknown-linux-gnu`、`arm64-apple-macos13`、`arm64-apple-ios16.0`。例如为已审核的[算术探针](../hia_arm64_entry_binding/probe.hepta.inc)生成三种对象。

~~~bash
for target in aarch64-unknown-linux-gnu arm64-apple-macos13 arm64-apple-ios16.0; do
  /usr/bin/python3 -ISB "$D/alias.py" --kit "$K" --binding "$B" \
    --source "$B/probe.hepta.inc" --target "$target" --select f0 \
    --alias hia_probe --available-stack 8388608 --out "$W/$target.o"
done
TMPDIR="$W" /usr/bin/python3 -ISB "$D/sdk.py" "$K" "$B" | cmp - "$D/sdk.json"
~~~

- 仓库其他已登记程序须加 `--ledger "$DATA/expected.bin"`。该固定清单绑定两仓来源及原始对象。脚本验证局部入口签名、别名、原始指令、对应符号和 Linux 栈上界，再用本机 HIA 绑定器复核完整 ELF。Apple 目标还要按原文编译未绑定的原始对象并核验整件身份，然后调用 HIA 显式发码，独立重建全部派生字节。输出只写新文件。不能用内部协议单独替代准入检查。
- Apple 内部请求首行为完整目标、空格、f0、空格、8388608、空格、别名和 LF。只允许 `hia_[a-z0-9_]{1,59}`。指令、局部函数名、符号次序、符号索引和内部调用保持原状。新增唯一的下划线前缀外部名与 f0 指向同一开头。未显式指定别名时，新版保持所有默认对象原样。
- 仅支持固定清单中已遇到的四种 v1 首函数声明。参数类型顺序为 readbuf、mutbuf、mutbuf，返回 u32。调用者保证区域有效、连续、彼此不重叠，满足原程序的长度、初始化以及可用栈要求。传入 8 MiB 仅表达调用者对可用栈的声明。Linux 栈模型不涵盖所有 Darwin 运行条件。任意函数的返回值含义各异，错误前的可见写入和 BRK 语义保持原样。
- [真机复验](sdk.json)中未绑定的两个 Apple 对象均无法用新名链接，已绑定对象经 SDK 27.3 链接后各自保留完整正文。macOS 调用程序请求 16 MiB 主栈，系统核验签名后实际执行 [649 组检查](probe.c)。检查回绕运算、参数长度、0 至 7 的地址偏移、输入未改、写入和保护字。最后一组的 48 字节回执与 Linux 固定结果一致。iOS 只链接设备目标，不执行。另测最短和最长名称及 12 个拒绝请求，未执行拒绝样本。

## 两仓、Agent 和语义边界

按[原有资料准备方法](../hia_arm64_darwin_targets/README.md)准备 DATA、BULK 和 REGIONS，按[语法服务复验](../hia_darwin_syntax/README.md)准备 TRACE 指向 trace.xz 及同目录下的 trace.wire.xz。仅用前两节构建出的可执行工具。

~~~bash
/usr/bin/python3 -ISB "$D/census.py" "$K" "$C" "$B" "$DATA" "$BULK" "$REGIONS" |
  cmp - "$D/census.json"
/usr/bin/python3 -ISB "$D/trace.py" "$K" "$TRACE" | cmp - "$D/trace.json"
/usr/bin/python3 -ISB "$D/paths.py" "$K" "$S" | cmp - "$D/paths.json"
~~~

[全量回执](census.json)覆盖两仓 1,364 条完整输入的五种原始对象，共 6,820 份，核对文件长度和 SHA-256。额外两份不完整前缀在五个目标上均拒绝。可显式绑定的 Hepta 451 条及 Runtime 767 条各自生成三种对象，共 3,654 份，均逐字节核对。每个候选独立使用同一个测试名，未与其他候选合并链接。记录包含重复原文，每目标按派生摘要去重后分别为 445、611 份。没有加载两仓应用。

[原始管道对照](trace.json)对已有 Linux 固定记录复验 128 次 Core 前端、48 次 Win64 发码与 48 次结构检查。按顺序对每对请求和响应先写入两个小端 u64 长度，再写入字节，前端和检查器摘要均与原记录一致。这里测的是原生命令，不重放 MCP 客户端，不证明候选等价，不运行生成的 Windows 程序。

[单独的路径对照](paths.json)记录了保留的限制。前端能读出自身和新版驱动的 Core JSON，但是当前 Linux 与 macOS 两个发码入口对这两份 JSON 均返回 75。另三个工具的 JSON 可以发码，所得对象与 HIA 原文路径的长度和内容均有区别。这里没有证明两条路径的语义等价，自举使用原文路径。

## 源码和证明复验

用 Linux Clang 21、Python 3.12 及 Lean 4.19。下列步骤用于核验来源，Mac 上的自举不调用这些程序。

~~~bash
H=$(pwd -P)
E="$H/experiments"
D="$E/hia_darwin_command_bind"
C="$E/hia_darwin_targets_cold"
W=$(mktemp -d)
python3.12 -ISB "$D/model.py" | cmp - "$D/entry.json"
python3.12 -ISB "$D/author_driver.py" "$H" "$C" "$E/hia_arm64_runtime_targets" |
  cmp - "$D/driver.patch"
(cd "$E/hia_arm64_platform_boot" && lean -o "$W/Calls.olean" Calls.lean)
LEAN_PATH="$W" lean "$D/Command.lean"
~~~

[Lean](Command.lean)沿用前向 BL 算术模型，核对三个入口调用位置、目标和返回位置、工作区布局、代码上限及 Mach-O 新增符号的索引与空间算术。[读回程序](readback.py)在四个实际签名命令中绑定这张表，扫描全部指令并核对寄存器使用限制和映像正文。提取器、完整指令语义、操作系统、应用逻辑和任意输入的内存安全均未纳入该证明。
