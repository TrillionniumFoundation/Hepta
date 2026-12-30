# Apple Silicon 稀疏形参和四目标标量工具

原先的 Mac 宿主要求形参从 v0 开始顺序编号。保留原工具包不动，在私有副本套用 [ARM64 形参补丁](../hia_arm64_formals/formals.patch)，由旧 HIA 宿主编译新版 HIA。原文无需手工重编号。新宿主可以生成此前拒绝的 601417 字节标量命令。该命令本身在 Apple Silicon 上执行。

## 复核范围

- [升级脚本](upgrade.sh) 从 [旧 Mac 包](../hia_darwin_core) 复制 3 份宿主组件和 16 份目标组件。仅修改编译器，保留 HIA 调度入口和系统 I/O 适配器。连续三代重建两个入口对象、两个组件对象和两个可执行文件。每代回读 21 个组件调用位置和链接后的正文。旧 Mac 包的四份输入在三代上仍生成原有的四份输出，Linux 宿主和跨目标工具也重现固定摘要。
- [本机记录](result.json) 中的 604 份固定原文含 419 个旧通过项、38 个区域操作扩展通过项、113 个预期拒绝和 18 + 16 个模块。所有已接受镜像保持逐字节兼容。这里只比较输出，未执行该语料中的应用。97 个内存样本另作对照，70 个正常样本在 Mac 实调，27 个越界样本只核对镜像。跨目标入口仍通过 738 次请求，其中 715 次成功、23 次拒绝，3 个既有函数共完成 12288 次本机调用。
- [新增形参复验](replay.py) 用原 Linux 参考核对 7 个算术原文和 1 个双描述符复制原文。其中 1 个是原有顺序编号对照，另外 7 个旧宿主拒绝。覆盖 64 个形参逆序、v3519、非顺序的读写缓冲区实参。逐个比较 Linux ELF 正文、Mach-O 对象正文和链接后的入口正文，原生检查算术返回长度与 14 种长度的全部复制字节。10 个不合规原文在两种入口均拒绝，含重号、超限、类型和个数不一致。
- [桥接脚本](bridge.sh) 用原生 HIA 生成单工具入口对象，再生成四目标命令对象。732560 字节指令与 [Linux 命令参考](../hia_arm64_formals/comparison.json) 的实际 ELF 正文完全一致。[标量复验](scalar.py) 对 77 份固定 Core v8 生成 308 份对象，与 [已发布记录](../hia_arm64_scalar_command/result.json) 核对 14 组逐项摘要及 63 组有序汇总摘要。每组四份正文一致，Linux 和 Android 对象相同，两个 Apple 平台字段不同。87 个负例均拒绝且没有输出。11 个 macOS 对象再与 C 调用者链接，868 次实调覆盖 0、1、6 个参数和 u8、u32、u64。此轮没有在 iOS、Android 或 Linux 上执行这些新对象，也没有在 Mac 重跑 SMT。
- [独立链接对照](controls.json) 包括 21 个原入口负例和 4 组链接。最初试装用相对输出名，正式重建脚本用绝对输出名。Apple 链接器在两种输出名下生成的可执行文件相差 16 个 UUID 字节和签名区的 32 字节。相同对象的输入路径拼写不影响本次结果。保留系统默认 UUID 与签名行为。
- [离线归档重建](package.json) 从独立目录回读 37 个文件，再生成 4 个相同的可执行文件。仓库只保存复验代码和结果。完整工具仍依赖受信旧种子、Apple SDK、系统链接器和共用 stdio.c，首次合并源码还用到 shell、patch 和 awk。上述测试覆盖固定工具 ABI 与标量子集，未证明任意原文、系统异常行为或整个编译器的安全性。

## 重建

本次环境为 macOS 26.6.2 arm64、Apple Clang 21.0.0、macOS SDK 27.3。工具包严格核对固定身份。其他环境生成的系统元数据可能不同，遇到不符会停止，需要独立复核新的基线。

先按 [原宿主说明](../hia_darwin_core/README.md) 的 Linux 首次准备与 Apple Silicon 复验得到私有目录 W、旧包 hia-core-macos-arm64 和 requests.bin、bulk.xz、seed、cases。旧语料使用文档指定的 `91abfa71d5a5046958fc09f796f351652b27d77e`。形参和辅助工具取自包含 `7c93ab2a880243c3d7a363a74988a0389e9bafd9` 的 Hepta 检出，H 指向该仓绝对路径。F 指向本实验。另在可信构建环境用项目 Python 生成固定测试输入，复制到 Mac 的 W 下，生成包本身不依赖这份测试数据。

~~~bash
"$ZPY" -IB "$F/vectors.py" "$H" "$W/ledger.xz"
~~~

Mac 端用绝对路径设置 H、W、OLD。OLD 指向已核验的旧工具包解包目录，内有 SHA256SUMS。各输出目录须为新路径。

~~~bash
set -euo pipefail
umask 077
E=$H/experiments
F=$E/hia_darwin_formals
N=$E/hia_darwin_core
D=$E/hia_darwin_arm64_host
T=$E/hia_arm64_regions_rebuild
R=$E/hia_arm64_regions
A=$E/hia_arm64_formals
S=$E/hia_darwin_mobile_register/single.hepta.inc
B=$W/formals
bash "$F/upgrade.sh" "$OLD" "$A/formals.patch" "$S" "$H" "$B"
python3 -IBS "$F/replay.py" "$OLD" "$B" "$N" "$D" "$A" "$T" "$W/seed" "$R" "$W/cases" \
  "$W/requests.bin" "$W/bulk.xz" "$W/ledger.xz" "$W/check" | cmp - "$F/result.json"
python3 -IBS "$F/controls.py" "$B" "$D" "$W/controls" | cmp - "$F/controls.json"
python3 -IBS "$F/pack.py" "$B/kit" "$W/offline" | cmp - "$F/package.json"
~~~

## 直接调用

[双工具原有协议](../hia_darwin_core/USAGE.md) 保持不变。hia 读取受信三缓冲区工具原文时输出 Linux ARM64 ELF。hia-object 对相同受信工具原文输出 Darwin Mach-O 对象。两者限私有受信工具链使用。hia-scalar 接受一个区分大小写的目标标签和 LF，随后是 [受限标量 Core JSON](../hia_arm64_scalar_command)。标准输入每个进程一份，Darwin 适配器将语言拒绝统一映射为退出码 2。普通应用按 hia-cross 的 targets 选择子集。

~~~bash
K=$B/kit
(cd "$K" && shasum -a 256 --check --strict SHA256SUMS)
printf 'targets\n' | "$K/hia-cross"
"$K/hia-object" < "$K/scalar.hepta.inc" | cmp - "$B/extra/scalar.o"
for target in linux64 android macos13 ios16.0; do
    { printf '%s\n' "$target"; cat "$K/portable.json"; } |
        "$K/hia-scalar" | cmp - "$B/extra/$target.o"
done
bash "$K/rebuild.sh" "$K/hia" "$K/mac.self" "$K/mac.cross" "$W/rebuild"
bash "$K/bridge.sh" "$W/rebuild" "$W/bridge"
~~~
