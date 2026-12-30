# Apple Silicon 本机的五目标 HIA 汇编命令

在 macOS 26.6.2、Apple Clang 21 上用本机 HIA 种子从 11 份 HIA 源码重建 `hia-target`。运行时只有一个进程，不调用 Python、Clang、Linux 或外部汇编器。命令接受标准输入，写出 ARM64 目标文件。

[全量记录](result.json)覆盖 Runtime 794 条及 Hepta 570 条完整输入，共 1,145 份不同原文。实际启动 Mac 工具生成 6,820 个对象，逐件比较原文 SHA-256、对象长度和完整对象 SHA-256，全部与 [Linux ARM64 宿主的记录](../hia_arm64_runtime_targets)一致。另两份缺失组件的 Runtime 前缀在五个目标上都返回 75 且无输出，组合方法和边界见[对应实验](../hia_arm64_runtime_targets/README.md)。未执行任何语料应用。

| 精确首行 | 输出 | 本轮主机 |
| --- | --- | --- |
| `aarch64-unknown-linux-gnu` | ELF64 | macOS arm64 |
| `aarch64-linux-android` | ELF64 | macOS arm64 |
| `arm64-apple-macos13` | Mach-O | macOS arm64 |
| `arm64-apple-ios16.0` | Mach-O，设备平台 | macOS arm64 |
| `aarch64-pc-windows-msvc` | COFF，含展开表 | macOS arm64 |

一个进程处理一份请求。首行必须以 LF 结束，后接原文，总长至多 1 MiB。发送 `targets` 加 LF 只列出目标。超限返回 74，目标或语法拒绝返回 75。仅读取成功退出时的输出。无自动回退。以下示例中 TOOL 指向本机命令，R 指向固定 Runtime 树。

~~~bash
set -euo pipefail
umask 077
P=$(mktemp -d)
src="$R/experiments/weight/hia_live_admission_gate_20261221_0b80/source/admission_gate.hepta"
printf 'targets\n' | "$TOOL" >"$P/targets"
while IFS= read -r target; do
  { printf '%s\n' "$target"; cat "$src"; } | "$TOOL" >"$P/$target.obj"
  shasum -a 256 "$P/$target.obj"
done <"$P/targets"
~~~

## 组成与可信边界

- 原文处理、目标选择、指令及文件格式写入由原有 9 个 HIA 模块及新增的两个 HIA 目标模块负责。Mac 采用带 BRK 守卫的 Darwin 种子 `single`，SHA-256 为 `9e06181849a3b47695d14de5779b05fd89dcad5d1e3eb9c60aad95cc97a87b65`。编译器自身各段代码与固定 Linux 宿主对同模块生成的 macOS 代码段相同。链接前只为每个模块的唯一导出改名，不改指令。
- [汇编入口](bridge.S)由[两份既有入口参考派生](adapt.py)。它负责参数转发、分支、工作区清零及中间对象复制。用 Apple ABI 的被调用者保存寄存器 x28 指向系统分配的暂存区，14 处绝对工作地址改用相对偏移，拒绝 Linux 的自举请求。[C 文件](stdio.c)提供标准流、输入上限、静态零初始化的工作区和退出码。静态数据区包括输入 1 MiB 加一字节、输出和工作区各 4 MiB、暂存区 81 MiB。静态地址空间与驻留内存用量有区别。
- [独立构建读回](build.json)确认 HIA 模块共 3,123,756 字节，完整 Mach-O 命令 3,171,528 字节，摘要 `8f1b2dc186f98da86de5aeee757728b6214476c5f8e73981e3e490c1eadf6784`。系统编译器仅构建本机适配与执行标准链接。[实物检查](abi.json)逐件检查 780,939 条模块指令、x18 和 x28 的使用限制、入口保存恢复及模块跳转目标，记录系统导入符号，并通过系统代码签名校验。没有关闭签名或平台保护。
- 公开 ABI、局部函数、借用、写入可见性和栈预算遵守[同一份目标约定](../hia_arm64_runtime_targets/README.md)。其中仅 62 条有公开接口。四份动态栈区样例需要额外约 4 MiB 栈和下层调用余量。局部函数没有被提升为公共接口。
- [实调对照](calls.py)用本机命令直接编译 9、18、108、128 个 u32 参数的四个固定折叠函数。验证对象身份后再用 SDK 构建 C 调用者，macOS 实际执行 527 组，iOS 只链接。输出与 [Linux 侧发码的同一测试](../hia_arm64_runtime_targets/apple.json)一致。没有在手机、Windows 或 LAN 设备上执行或部署。

## SDK 验收

[第二轮](mobile.py)重新核对全部 6,820 个对象，额外对 macOS、iOS 设备和 Android 各自的 1,364 份输出进行实际 SDK 链接。[4,092 份动态库记录](links.json)来自 macOS 与 iphoneos SDK 27.3、Android NDK r28b。Apple 端回读完整正文、平台与最低系统版本，调用 llvm-nm 核对每个公开及局部符号。Android 端检查 API 24、bionic 依赖、16 KiB 段对齐、正文、符号与可见性。每份链接件检查后删除，未加载。库中的 objects 与 linked_text 项分别对清单顺序的完整对象及经回读核对的正文取 SHA-256，再拼接 32 字节摘要并取 SHA-256。没有承诺每次系统链接时 UUID 或签名身份不变。

## 本机构建

Mac 上先按 [Darwin 完整对象](../hia_darwin_complete_objects/README.md)准备第三代命令，SEED 指向该轮的 `3/single`。H 是本地可信 Hepta 检出绝对路径。STREAM 是[浮点版](../hia_arm64_fp_words/README.md)构建目录下的 `stream`，里面只有连续九份 HIA 原文。命令使用预先核验的 HIA 种子和系统开发工具。保留系统默认本地签名策略。以下均在无其他写入者的私有目录操作。构建不要求安装 Python 包。系统版本及工具链固定，变更时须重新核对身份。

~~~bash
set -euo pipefail
umask 077
E="$H/experiments"
D="$E/hia_arm64_darwin_targets"
T="$E/hia_arm64_runtime_targets"
P=$(mktemp -d)
bash "$D/build.sh" "$SEED" "$STREAM" "$T" "$P/bin"
TOOL="$P/bin/hia-target"
printf 'targets\n' | "$TOOL"
/usr/bin/python3 -IBS "$D/abi.py" "$P/bin" | cmp - "$D/abi.json"
~~~

## 完整复验

Linux 先按 [Runtime 五目标](../hia_arm64_runtime_targets/README.md) 准备 H、R、X、F、TOOL。此处 TOOL 为 Linux ARM64 命令。复验使用 Python 3.12 与 QEMU 用户态。另按 [Darwin Core](../hia_darwin_core/README.md) 准备先前固定的 BULK，即 bulk.xz。准备 REGIONS 指向区域实验的 result.jsonl，摘要为 `bccb4b96002c5418bd3cb95cc5cb07977761613a3c58830b80f4661b5987db12`。

~~~bash
set -euo pipefail
umask 077
E="$H/experiments"
D="$E/hia_arm64_darwin_targets"
T="$E/hia_arm64_runtime_targets"
W=$(mktemp -d)
python3.12 -IB "$D/adapt.py" "$E/hia_arm64_fp_words/bridge.S" "$T/bridge.S" |
  cmp - "$D/bridge.S"
python3.12 -IB "$D/pack.py" "$H" "$R" "$X" "$F/as" "$F/final.jsonl" "$T" "$TOOL" "$W/data"
python3.12 -IB "$D/fixtures.py" "$T" >"$W/data/folds.json"
~~~

将 data 目录、BULK、REGIONS 置于 Mac 私有工作区。DATA 指向复制后的 data 目录。回到本机构建一节的变量，TOOL 指向 Mac 已构建的 hia-target，NDK 指向 macOS 已有的 NDK r28b 安装根目录。第一段构建使用原文与受信工具。复验脚本读取离线清单和原文包，包中不含要执行的应用程序。

~~~bash
set -euo pipefail
umask 077
/usr/bin/python3 -IBS "$D/assemble.py" "$DATA/modules.xz" "$SEED" "$P/independent" |
  cmp - "$D/build.json"
cmp "$P/independent/hia-target" "$TOOL"
/usr/bin/python3 -IBS "$D/replay.py" "$TOOL" "$DATA" "$BULK" "$REGIONS" |
  cmp - "$D/result.json"
/usr/bin/python3 -IBS "$D/mobile.py" "$TOOL" "$DATA" "$BULK" "$REGIONS" \
  "$E/hia_darwin_typed_objects" "$E/hia_darwin_three_objects" \
  "$E/hia_android_arm64_objects" "$NDK" "$P/linked" | cmp - "$D/result.json"
cmp "$P/linked/links.json" "$D/links.json"
/usr/bin/python3 -IBS "$D/calls.py" "$TOOL" "$T" "$DATA/folds.json" | cmp - "$T/apple.json"
~~~

[模块清单](modules.json)每行三项分别绑定 Mac 种子生成的单入口对象、其正文及 Linux 宿主生成的多符号 macOS 对象。两种对象的符号用途各异，本实验逐字节比较共用正文。本次工具需要种子与系统链接，不主张从零自举、应用跨系统运行或形式化安全证明。
