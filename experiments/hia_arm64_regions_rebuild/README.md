# 让扩展后的 ARM64 工具重建自身和六目标汇编器

此次直接使用 [区域操作扩展](../hia_arm64_regions) 的 HIA 编译器替换两种宿主里的首段，保留原先的两个构建过程。Linux ARM64 上的 `hia` 每次读取一个源码包，在单个进程里生成完整的静态 ELF。Apple Silicon 上的 `hia` 对应输出为 Mach-O 对象，再由本机 Apple Clang 和链接器与原有 C 入口组合。没有改动六目标的应用发码子集。

| 固定对象 | Linux ARM64 ELF | macOS arm64 Mach-O 对象 |
| --- | --- | --- |
| hia | 393216 字节，`a71868a1b5cb3cf7f2723ca209c63bfdbbf9bc118f5cb96cc2cfecc93cdb176b` | 383133 字节，`37ed51795ff5ec9a0969f53f175f061c55ba00998ca8f71cf3e1267b86c8c19c` |
| hia-cross | 5832704 字节，`7a696b52fc78a7f51c7f86280ebc16e1e56f8d92d623a5b253f2fabeb682d6a3` | 5796516 字节，`de2f60ad7921ce483f86524e51b41d8d60d1d404c48f7fbafe7e6df9797eb395` |

两种宿主的新旧源码包均可交叉复查。前一版能生成新版本，新版本也能重建旧版。六目标汇编器的两个目标文件均保留前一版的完整摘要。[固定基线](fixed.py) 同时约束上一版编译器、补丁、新版编译器和输入包。新的 Linux `self.bundle` 为 318959 字节，新 `mac.self` 为 342334 字节。两种包重用已有的其余模块。

## 已验证的范围

- [Linux 构建](upgrade.json) 在 x86-64 上用 QEMU 用户模式运行。新镜像由旧版直接生成，再从新镜像开始连续重建三次。独立路径只为对照而运行，从受检 Core 得到各个函数体，由 Clang 和 LLD 独立编码入口，核对全部字节。新镜像还重建独立编译器和前一版宿主。
- [604 个固定输入](corpus.json) 按 [原始账本](../hia_arm64_regions/result.jsonl) 逐项比对。固定树中原先通过的 419 个文件保持整个 ELF 和函数体不变，新增 38 个成功，仍有 113 个拒绝。另有 18 个工具模块和 16 个目标模块保持原输出。各分组可能重复。原命令拒绝码 75 在双工具入口映射为 2，均未输出部分镜像。没有执行这 604 个输入生成的应用。
- [受控调用](controls.json) 单独固定 97 个 HIA 小程序及每个镜像的摘要，使用相同的 97 字节输入。Linux 路径只执行逐一核对过的镜像。正常 70 个对比长度和全部返回数据，27 个越界样本按预期退出 86。另有 23 个构建请求被拒绝。独立的虚拟机与 A64 参考见[区域测试](../hia_arm64_regions/probes.jsonl)。
- [Mac 实机](mac.json) 为 macOS 26.6.2 arm64，Apple Clang 21.0.0，SDK 27.3。三代原生工具在该环境逐字节一致。分别重建两份 Linux ELF 和两份 Darwin 对象，另有 12 个拒绝。38 份新增原文在本机旧工具均拒绝，在本机新工具发出的 Linux ELF 均与参考相同。Mac 侧没有重跑全部 604 项。
- 对 97 个内存小程序，Mac 重新生成并核对了 97 份 Linux 镜像。在 macOS 上实际执行其中 70 个正常函数，覆盖复制 18、同区移动 36、大小端 12、只读借用 4。按 [五组固定对象](groups.json) 调用既有十六模块生成入口，复用其符号槽，末组重复最后一个合规函数补齐。仅调用有效槽。每个 Mach-O 已先对比独立构造的整个对象，并由 LLVM 读回符号及寄存器。[C 调用者](normal.c) 检查三个区域的前后哨兵、全部输入、返回长度以后的所有输出和整个工作区，脚本另核对有效输出的长度与摘要。正常输出账本与 Linux 相同。私有边界失败路径使用 Linux 约定，Mac 没有执行 27 个越界例。
- 同一 Mac 上的新工具重跑 738 个跨目标请求，715 个成功，23 个拒绝。651 次返回目标对象。两次查询的宿主名称归一化后，账本与原 Linux 对照相同。三个固定原生算例共运行 12288 次。未运行手机或 Windows 应用。

## Linux 重放

使用 Hepta `91abfa71d5a5046958fc09f796f351652b27d77e` 的固定树作为 `H`。若相邻实验在另一个工作树，可把 `E` 设为那个工作树的 `experiments` 路径。按 [x86-64 双工具步骤](../hia_dual_rebuild/README.md) 先生成原始的 `source` 目录，把该目录的绝对路径赋给 `X`。安装环境沿用 [Linux 双工具](../hia_arm64_dual_rebuild/README.md) 和 [Darwin 宿主](../hia_darwin_arm64_host/README.md)，包括 Python 3.12、LLVM 21、GNU patch 与 QEMU。已有同一组原始文件时可直接使用，所有临时输出都用新目录。

~~~bash
set -euo pipefail
umask 077
H=$(pwd -P)
E=$H/experiments
A=$E/hia_arm64_expanded_host
B=$E/hia_arm64_dual_rebuild
D=$E/hia_darwin_arm64_host
R=$E/hia_arm64_regions
T=$E/hia_arm64_regions_rebuild
W=$(mktemp -d)
export TMPDIR="$W"
bash "$H/experiments/hia_register_arm64/arm_host.sh" "$H" "$W/old"
bash "$H/experiments/hia_cross_native/prepare.sh" "$H" "$W/inputs"
bash "$B/prepare.sh" "$H" "$A" "$W/inputs/src" "$W/source"
bash "$B/build.sh" "$A" "$W/source" "$W/old/stage3" "$W/linux"
python3.12 -IBS "$T/linux.py" upgrade "$H" "$A" "$B" "$R" "$W/source" "$W/linux" "$W/built" | cmp - "$T/upgrade.json"
python3.12 -IBS "$T/linux.py" corpus "$H" "$A" "$B" "$R" "$W/built/hia" "$X" | cmp - "$T/corpus.json"
python3.12 -IBS "$T/export.py" "$H" "$R" "$W/cases"
python3.12 -IBS "$T/controls.py" "$B" "$W/source" "$R" "$W/cases" "$W/built" | cmp - "$T/controls.json"
python3.12 -IBS "$T/kit.py" linux "$B" "$W/source" "$W/built" "$W/packed" | cmp - "$T/kit-linux.json"
~~~

## Mac 对照与重放

先在 Linux 上继续。旧的 Darwin 种子对象、两个宿主的四个原始源码包和请求集可以直接复用。其余对象均由本次工具重新生成。

~~~bash
python3.12 -IBS "$D/prepare.py" "$H" "$A" "$B" "$W/source" "$W/linux" "$W/seed"
python3.12 -IBS "$D/collect.py" "$H" "$A" "$W/linux" "$W/requests.bin"
python3.12 -IBS "$T/darwin_reference.py" "$H" "$A" "$B" "$D" "$W/seed" "$W/built" | cmp - "$T/reference.json"
python3.12 -IBS "$T/probe_groups.py" "$B" "$D" "$W/cases" "$R" "$W/built/hia" | cmp - "$T/groups.json"
~~~

将 `W` 中的 `seed/{self.o,mac.self,mac.cross,linux.self,linux.cross}`、`requests.bin`、`built/compiler.hepta` 和 `cases/{delta.bin,probes.bin}` 按相对路径带到 Mac。重新指定 `W`、`D`、`T` 和 `R` 的绝对路径，后者只需两个 JSONL 账本。用 Apple Silicon 的原生终端运行。

~~~bash
set -euo pipefail
umask 077
export TMPDIR="$W" CLANG_MODULE_CACHE_PATH="$W/cache"
python3 -IBS "$T/mac.py" "$D" "$W/seed" "$W/requests.bin" "$W/built/compiler.hepta" "$R" "$W/cases" "$W/mac" > "$W/local.json"
python3 -IBS "$T/kit.py" mac "$D" "$W/seed" "$W/mac" "$W/local.json" "$W/packed"
cd "$W/packed/hia-macos-arm64"
shasum -a 256 --check --strict SHA256SUMS
bash frame.sh HIAMAC01 src | cmp - mac.self
bash frame.sh HIAMAC02 targets | cmp - mac.cross
bash rebuild.sh "$W/again"
~~~

## 本地工具包

[Linux 归档记录](kit-linux.json) 与 [Mac 归档记录](kit-mac.json) 绑定本次环境。各自包含本地工具、源码包、可编辑模块、分帧脚本、使用说明和清单。在独立解包目录重建源码包并逐字节核对两个工具。不同工具链下 Apple 最终链接的 UUID、其他平台元数据或压缩结果可能变化，应先核对四份直接输出。脚本不签名分发，不安装服务。

所有直接工具入口仅用于受信源码。普通原文入口服务于受限的三缓冲区工具程序，应用使用独立的 `hia-cross` 子集。本次验证不保证任意 HIA、执行环境、借用语义或机器指令的绝对安全。
