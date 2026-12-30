# 在 Apple Silicon 上原生运行两条 HIA 工具链

[使用本地工具包](USAGE.md)。本次在 macOS 26.6.2 arm64 实机上完成了从 HIA 源码、工具模块重建、六目标发码到 macOS 纯函数调用的验证。主机用 Apple Clang 21.0.0 和 SDK 27.3，最低版本设为 macOS 13。没有连接设备、签名发布、安装 SDK 或运行移动应用。

| 输入 | HIA 直接输出 | 字节数 | SHA-256 |
| --- | --- | ---: | --- |
| mac.self | 三模块 Mach-O 对象 | 358973 | `c50fbb9a21aae8cfdb5d8339e24c7144043c068e37ef61ad2e257517b9e3f621` |
| mac.cross | 十六模块 Mach-O 对象 | 5796516 | `de2f60ad7921ce483f86524e51b41d8d60d1d404c48f7fbafe7e6df9797eb395` |
| linux.self | Linux ARM64 hia | 393216 | `26e94bd3c456c1d64376abdbdde97ffe87d853f3d4e11261893463bfa683ec0e` |
| linux.cross | Linux ARM64 hia-cross | 5832704 | `7a696b52fc78a7f51c7f86280ebc16e1e56f8d92d623a5b253f2fabeb682d6a3` |

## 分工与证据范围

- [darwin.hepta.inc](darwin.hepta.inc) 是可独立汇编的 HIA 程序。负责解析请求、检查分段长度，并根据实际程序体尺寸生成 Mach-O 文件头、平台标记、节、符号位置和名称表。每个工具模块都是按位置无关方式生成的 ARM64 原生函数。模块通过私有三缓冲区 ABI 调用。固定入口只接收受信工具源码，未加入通用类型和借用证明。
- [driver.c](driver.c) 和 [cross.c](cross.c) 是可阅读的 Darwin 主机入口。它们实现标准 I/O、分配静态区、调用相应 HIA 组件及组合输出。应用文本解析、准入与目标编码由原生 HIA 组件执行。生成的 Mach-O 对象仍需 Apple 编译器与链接器配合这两份入口生成宿主可执行文件。实验没有独立实现 Darwin 动态装载或签名机制。保留系统链接器默认 UUID 和必要的本地可执行文件元数据，未使用分发证书。
- [prepare.py](prepare.py) 用固定 Linux ARM64 种子进行首次引导。HIA 生成完整的启动对象和对照对象，Python 另从受检 Core 重算函数体并独立构造两份 Mach-O 比较全部字节。LLVM 读回所有导出，并检查代码不使用 Apple 保留的 x18 寄存器。Mac 重建只需要三模块对象和源码包。十六模块的对象始终由 Mac 本地 HIA 命令重新生成。
- [mac_replay.py](mac_replay.py) 在两个不同工作目录独立重放，每次连续重建三代。每一代生成四个固定输出，重建 Darwin 对象和链接后的可执行文件各自逐字节一致。完整记录见 [observed.json](observed.json)。[variant.py](variant.py) 另验证了两种源码变化，分别在首模块加入一条定义，各增加 20 字节。变化后的整个对象也与独立参考相同，未运行变体。
- 738 个应用请求按 [Linux ARM64 的请求账本](../hia_arm64_expanded_host/cross.json) 逐项复验，715 个成功，23 个拒绝，含 651 次目标对象输出。两条 `targets` 查询的宿主名按真实架构变化。对其余输出直接比对每份摘要。重建工具还单独测试了 12 个拒绝。
- [sample.c](sample.c) 只调用固定原文 `mix`、`loop`、`late` 对应的三个 macOS 对象。先对由 Linux ARM64 工具生成的相同对象做一次本机对照，再用本机 HIA 自己生成的两种拼写逐项核对并原生链接。在每轮 4096 个输入对上各比较乘法或异或、循环交换、饱和加法，合计 12288 次。其余应用对象不执行。[上一阶段](../hia_portable_sdk_corpus) 另有 49 个样本在 Mac 实机上的独立结果，不能将两批计数相加视作新程序种类。

## 从受信 Linux 材料重放

使用 Hepta `91abfa71d5a5046958fc09f796f351652b27d77e` 与 [原扩展宿主](../hia_arm64_expanded_host)、[Linux ARM64 双工具](../hia_arm64_dual_rebuild)。若这三个实验在独立目录，改用相应的 `A`、`B`、`D` 路径。依赖前两项的离线环境、Python 3.12、LLVM 21 与 GNU patch。

~~~bash
set -euo pipefail
umask 077
H=$(pwd -P)
E=$H/experiments
A=$E/hia_arm64_expanded_host
B=$E/hia_arm64_dual_rebuild
D=$E/hia_darwin_arm64_host
W=$(mktemp -d)
export TMPDIR="$W"
bash "$E/hia_register_arm64/arm_host.sh" "$H" "$W/old"
bash "$E/hia_cross_native/prepare.sh" "$H" "$W/inputs"
bash "$B/prepare.sh" "$H" "$A" "$W/inputs/src" "$W/source"
bash "$B/build.sh" "$A" "$W/source" "$W/old/stage3" "$W/linux"
python3.12 -IBS "$D/prepare.py" "$H" "$A" "$B" "$W/source" "$W/linux" "$W/seed"
python3.12 -IBS "$D/collect.py" "$H" "$A" "$W/linux" "$W/requests.bin"
python3.12 -IBS "$D/variant.py" reference "$H" "$A" "$W/seed" | cmp - "$D/variants.json"
~~~

## Mac 原生复验

将上述 `seed` 目录的 `self.o`、`mac.self`、`mac.cross`、`linux.self`、`linux.cross` 及单独的 `requests.bin` 带到 Mac，设 `W` 为它们的父目录，`D` 为本实验目录。使用新的工作目录。Python 只在构建和测试时运行。工具本身不启动子进程。

~~~bash
set -euo pipefail
umask 077
python3 -IBS "$D/mac_replay.py" "$W/seed" "$W/requests.bin" "$W/linked" > "$W/local.json"
python3 -IBS "$D/variant.py" mac "$W/seed" "$W/linked/3/hia" | cmp - "$D/variants.json"
python3 -IBS "$D/kit.py" "$W/seed" "$W/linked" "$W/local.json" "$W/kit"
cd "$W/kit/hia-macos-arm64"
shasum -a 256 --check SHA256SUMS
bash rebuild.sh "$W/another"
~~~

不同 Apple 工具链环境的版本、UUID 或最终链接结果可能变化，应优先核对 HIA 直接输出的四个摘要与请求账本。[Mac 记录](observed.json) 保存实际环境和本次的链接结果。

## 离线包

本次 Mac 上的归档 `hia-macos-arm64.tar.xz` 有 32 个文件，共 549780 字节，SHA-256 为 `88fdfd9b902697b87328ad455c5b592fd6e5ca1c9b4c37bd7ad894fdab45b67a`。归档含两个可执行文件、固定入口、两组可编辑的 HIA 源码、源包、重建脚本与摘要。已从独立解包目录完成 [使用说明](USAGE.md) 中的命令。

本机链接器对命令行的路径写法敏感。初次对照用不同写法链接同一对对象，可执行文件各相差 48 字节，涉及 UUID 和本地签名元数据。本机系统会拒绝无 UUID 的可执行文件。[rebuild.sh](rebuild.sh) 保留平台默认元数据并统一使用绝对路径。解包后重建的 `hia`、`hia-cross` 在该环境分别与包内可执行文件逐字节相同。未使用开发者账号或发布证书。
