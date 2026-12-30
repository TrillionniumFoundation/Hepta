# Apple Silicon 五目标汇编器从 HIA 原文冷启动

在真实 macOS 26.6.2 arm64 上，从 11 个 HIA 源模块和 Python 标准库生成器得到完整的 Mach-O 主程序。首代只用四份文本文件。每次自举仅把同一份 HIA 源流交给上一代编译器，输出新的未签名 MH_EXECUTE。全程无需旧 HIA 映像、目标文件、C 编译、外部汇编器或系统链接器。Apple 系统工具单独处理主程序的本地临时签名与验证。

| 实物 | 字节数 | SHA-256 |
| --- | ---: | --- |
| 11 个 HIA 模块连续原文 | 2,554,043 | `d319d82260a92d09d861cd89f6919499bdbc1f74dbdaee949d99cc02d79ef3a1` |
| 首代和其后四次自举的未签名主程序 | 3,424,544 | `3580638a0dcf7667db3e2e5a05cd99d4d5a358d1775f5f08df8c2da79aab5b0d` |
| 本次运行的四代本地签名命令 | 3,449,504 | `366cd663e6ae64879cd505123af5c2605f70958452e7217942e3af87dc606700` |

## 构建和使用

从审阅过的 Hepta 检出目录执行以下命令。测试环境有系统 Python 3.9、codesign 和 shasum。在私有、无并发写入的目录运行。版本、签名或任何已绑定的输入有变化时构建会停止，须重新评估平台及编译工具。这里没有证书、分发签名和安装步骤。

~~~bash
set -euo pipefail
umask 077
H=$(pwd -P)
E="$H/experiments"
D="$E/hia_darwin_targets_cold"
W=$(mktemp -d)
/usr/bin/python3 -ISB "$D/prepare.py" "$H" "$W/src"
/bin/sh "$W/src/build.sh" "$W/src" "$W/build" | cmp - "$D/generations.sha256"
TOOL="$W/build/g3"
printf 'targets\n' | "$TOOL"
while IFS= read -r target; do
  { printf '%s\n' "$target"; cat "$E/hia_arm64_entry_binding/probe.hepta.inc"; } |
    "$TOOL" >"$W/$target.o"
done < <(printf 'targets\n' | "$TOOL")
(cd "$W" && shasum -a 256 -c "$D/probe.sha256")
~~~

[准备脚本](prepare.py)复用 [Linux 十一模块](../hia_arm64_platform_boot/start.py)及[原文恢复逻辑](../hia_arm64_cold_start/source.py)，仅替换第九个模块的[写出代码](writer.patch)。可在另一台受信主机完成此步。离线冷启动只需生成的 src 目录，包含 stream、seed.py、bootstrap.py 和 build.sh 四个文本文件。[构建脚本](build.sh)持有固定未签名与签名摘要，每代签名前后检查精确身份，签名后由操作系统验证，再逐字节比较生成物。进入下一代后，Python 生成器不再参与编译。

- 每次请求启动单个进程。正常请求不超过 1 MiB，显式目标名和 LF 后接一份源程序。另可发送 `targets` 和 LF 查看目标。只使用退出码为零的结果。退出码 4 表示 I/O 错误，64 表示携带命令行参数，74 表示超过 4 MiB，75 表示请求拒绝。没有自动目标或失败回退。
- 五个 ARM64 目标为 `aarch64-unknown-linux-gnu`、`aarch64-linux-android`、`arm64-apple-macos13`、`arm64-apple-ios16.0` 和 `aarch64-pc-windows-msvc`。常规请求写出可重定位对象。对外接口及栈、借用、宽形参和可见性限制沿用[五目标约定](../hia_arm64_runtime_targets/README.md)，1,364 条记录中只有 62 条有公开接口。
- 大于 1 MiB、至多 4 MiB 的输入进入固定的自举协议，模块顺序固定且单模块至多 1 MiB。只接受本地受信材料。本实验仅运行上表绑定的编译工具和下述固定算术用例。没有运行语料应用或改写后的编译器。

## 编码和可信边界

[首代生成器](bootstrap.py)复用[标准库种子](../hia_arm64_cold_start/seed.py)对固定 HIA 子集进行解析和 AArch64 编码。种子仅解释 HIA 写出器的最终布局过程。命令自身重建时由 HIA 模块逐个汇编原文，并从内存中的 11 份模块提取指令，生成 Mach-O 头、入口、调用位移、动态链接元数据和存根。编译工具的 Linux 异常退出三指令组由精确匹配的 BRK 守卫替代。这里的变换只作用于编译器自身。

[入口参考](entry.S)有 295 条手写 AArch64 指令。HIA 写出器含其编码和 14 处模块调用的目标索引，按当次模块长度生成位移。这个入口负责读写、分派、收集模块和清理暂存区。导入项仅为 libSystem 的 read 与 write。主程序依赖 Darwin 动态加载器、标准库及操作系统签名策略。静态零填充空间为 81 MiB，x28 保存其基址。布局采用固定 16 KiB 页和 SDK 27.3 元数据，最低系统声明为 macOS 13。UUID 为固定实验值，身份核验使用全映像摘要。此处保留手写入口、首代种子和自举专用布局，未实现通用应用链接器。

## 本机检查与形式化范围

下述实物检查额外需要已安装的 Apple 开发工具。命令延用上面的环境。

~~~bash
/usr/bin/python3 -ISB "$D/differential.py" "$TOOL" "$W/src" | cmp - "$D/differential.json"
/usr/bin/python3 -ISB "$D/readback.py" "$W/build" | cmp - "$D/readback.json"
~~~

[差分复验](differential.py)逐个模块用有计算的表达式替换常量。11 个变体互不相同，每个都与标准库编码及[独立布局模型](mach.py)的完整结果相同。正文分别增长 40 或 56 字节，其余十段正文保持不变。检查了所有后继模块的入口重定位以及 7 种错误源流的拒绝。变体只在内存中核对，不签名、不运行。

[读回程序](readback.py)直接比较未签名与签名映像的正文及链接数据，定位 11 个模块，扫描 786,890 条模块指令和全部入口，核实平台寄存器限制、导入存根和 32,352 条模块内直接分支目标。它将入口中 24 条 BL 的位置、编码和目标与 [Lean 表](Darwin.lean)绑定，其中包含入口自身的局部调用、两处系统库调用和 14 处模块调用。

Lean 4.19 复用[前向 BL 的算术模型](../hia_arm64_platform_boot/Calls.lean)。证明含对齐和范围限制的位移增长、目标与返回位置、固定 24 项表、剩余 242,684 字节的正文空间及声明的九个工作区间互不重叠。证明未涵盖提取器的正确性、内存访问、系统签名、所有 AArch64 语义、全部应用和通用安全。

~~~bash
V=$(mktemp -d)
(cd "$E/hia_arm64_platform_boot" && lean -o "$V/Calls.olean" Calls.lean)
LEAN_PATH="$V" lean "$D/Darwin.lean"
~~~

另可在 Linux 用 Python 3.12 和 Clang 21 从独立汇编参考恢复 [295 个入口条目](entry.json)，再从既有 HIA 作者工具重建本次差分。此步骤只用于审核来源。

~~~bash
W=$(mktemp -d)
python3.12 -ISB "$D/reference.py" | cmp - "$D/entry.json"
python3.12 -ISB "$E/hia_arm64_platform_boot/start.py" "$H" --source >"$W/linux-stream"
python3.12 -ISB "$D/author_writer.py" "$H" "$W/linux-stream" | cmp - "$D/writer.patch"
~~~

## 完整语料和固定算术实调

按[上一版的完整复验](../hia_arm64_darwin_targets/README.md)准备 DATA、BULK 和 REGIONS。只需其中的 expected.bin、runtime.xz、folds.json 及两份 Hepta 资料。在 Apple Silicon 本地使用本次 TOOL。

~~~bash
T="$E/hia_arm64_runtime_targets"
/usr/bin/python3 -ISB "$D/replay.py" "$TOOL" "$DATA" "$BULK" "$REGIONS" |
  cmp - "$D/results.json"
/usr/bin/python3 -ISB "$D/calls.py" "$TOOL" "$T" "$DATA/folds.json" |
  cmp - "$T/apple.json"
~~~

[回执](results.json)覆盖 Runtime 794 和 Hepta 570 条完整输入，共 1,145 份不同原文。对 6,820 个 ARM64 对象逐一核对长度和 SHA-256，与 Linux 工具一致。另有两个前缀在五个目标上都按预期拒绝，六种边界请求符合预期。语料只发码，不加载或执行。

[实调](calls.py)只用独立固定的 9、18、108、128 个 u32 参数折叠函数。发码后校验目标身份，再用 SDK 构建调用者。macOS 本机通过 527 组，iOS 只做 SDK 链接，结果与[原有算术记录](../hia_arm64_runtime_targets/apple.json)一致。没有在 Windows、Android、iOS 或局域网终端上运行。此处确认的是指定编译器的可重建性、固定对象的一致性及有限的函数行为。
