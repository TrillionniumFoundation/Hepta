# HIAREG01 的 Apple 与 Android ARM64 目标

[mobile.hepta.inc](mobile.hepta.inc) 是完整的 `hia-asm.v1`、Core v9、`selfhost_exec` 原文。可信 HIA 种子将其直接编成 Linux x86-64 上的 `mobile-reg`。本地重建只需要一个现有种子和此文件。发码时不使用宿主 Python、LLVM、目标链接器或外部服务。每次仅生成一个可重定位对象。

## 使用

`H` 指 Hepta 源码树。`SEED` 可以指 [hia-self](../hia_inprocess_build)、[源码自举的 hia](../hia_source_bootstrap) 或 [双工具 hia](../hia_dual_rebuild)。[构建记录](build.json) 中的五个种子均已复验，输出逐字节相同。使用可信的 Linux x86-64 工作目录。

~~~bash
set -euo pipefail
umask 077
H=$(pwd -P)
E=$H/experiments
D=$E/hia_mobile_register
W=$(mktemp -d)
bash "$D/build.sh" "$SEED" "$W/bin"
for t in arm64-apple-macos13 arm64-apple-ios16.0 aarch64-linux-android; do
    { printf 'reg %s\n' "$t"; cat "$E/hia_register_x64/saturate.reg"; } |
        "$W/bin/mobile-reg" > "$W/$t.o"
done
sha256sum "$W/bin/mobile-reg" "$W"/*.o
~~~

`mobile-reg` 为 82353 字节，SHA-256 为 `032c33e75a4003130545c1768367eb5874cfaa223446fc5d581435ccd2bc3e62`。标准输入为下表中的一行 ASCII、一个 LF 和完整的 [HIAREG01](../hia_register_arm64) 原文。末尾也需要 LF。成功返回 0 并向标准输出写出对象，协议或计划拒绝返回 2 且不输出对象。调用者对任何失败均应丢弃结果。没有默认目标或失败后改选目标的行为。

| 首行 | 对象 | 目标 |
| --- | --- | --- |
| `reg arm64-apple-macos13` | Mach-O arm64 | 平台 1，最低 macOS 13 |
| `reg arm64-apple-ios16.0` | Mach-O arm64 | 平台 2，最低 iOS 16，设备 ABI |
| `reg aarch64-linux-android` | ELF64 AArch64 ET_REL | 与已有 Linux ARM64 寄存器对象字节相同，Android API 在链接时指定 |

## 接口与检查器

原文中的 `HIAREG01 N symbol` 声明 1 至 6 个 u32 参数，返回 u32。名称首字母为英文字母，其后可有英文字母、数字和下划线，长度 1 至 63。计划限 4096 字节、128 个操作和最终的 `ret`。复用 [ARM64 选择器](../hia_register_arm64/generate.py) 的寄存器与标志规则。逻辑 r1 到 r6 对应 W0 到 W5，r0 对应 W9，r7 和 r8 对应 W10、W11。返回用 `mov w0,w9` 和 `ret x30`。只支持无调用、无数据内存访问、无栈帧的直线叶函数。不会使用平台保留的 X18 或非易失寄存器。Apple 封装沿用 [flow](../hia_portable_flow/author.py) 的单函数 Mach-O 写入逻辑。

[mobile_check.py](mobile_check.py) 仅用标准库，适合由本地验收端导入。以下示例要求先独立从**同一计划**的 Linux ARM64 对象验证接口、ELF 和正文，并从已核对的计划获取 `arity` 和无前缀的 `symbol`。应将不匹配视为拒绝。

~~~python
from mobile_check import ANDROID, leaf, mach

leaf(body, arity)
expected = linux_elf if target == ANDROID else mach(symbol, body, target)
if actual != expected:
    raise ValueError("object mismatch")
~~~

`leaf` 逐条检查允许的编码、寄存器定义、条件码来源、返回和操作数上限。`mach` 的参数是名称、正文 bytes、完整 Apple 目标名，输出整份预期对象，自动补上 Darwin C 的下划线。它按最多六个入参检查形状。按真实参数数目进行检查时需要像上例一样单独调用 `leaf`。此结构检查并不推导算法规格，也不把任意来源的机器码认定为可信程序。

## Linux 独立复验

实测固定树为 Hepta `91abfa71d5a5046958fc09f796f351652b27d77e`。可将 `D` 指向独立的实验目录。按 [双工具的步骤](../hia_dual_rebuild/README.md) 生成 `hia-cross`，将 `CROSS` 指向 SHA-256 为 `0509d9849004970579408c8db52c07ac2cabf01924055b1827ee94ee96213d60` 的 Linux x86-64 命令。`ZPY` 指安装了 Z3 4.15.4 的 Python，实测为 Python 3.14 和 Clang 21。沿用以上构建产生的 `W`。

~~~bash
export TMPDIR="$W"
python3.12 -IBS "$D/generate.py" "$H" | cmp - "$D/mobile.hepta.inc"
"$ZPY" -IB "$D/replay.py" "$H" "$CROSS" "$W/bin/mobile-reg" "$W/check" | cmp - "$D/replay.json"
~~~

[generate.py](generate.py) 用于维护和重生成 HIA 原文。[replay.py](replay.py) 使用先前的 340 个固定计划，各自生成三个目标，比较 Clang 独立编码、`hia-cross reg aarch64-unknown-linux-gnu`、完整 ELF 和两种独立构造的 Mach-O。原始 Android 和 Linux ARM64 对象流的 SHA-256 均为 `a470c87a5fecc1bc84743fd10adbc0c6fc27aa0784d1607c776ecf30fe45a965`。脚本另以唯一符号名重新发码，保证可以同时链接整批函数，全部重新核对正文。45 个非法计划在三个目标均被拒绝，另有 37 个拒绝请求和 16 个检查器负对照。

[验证结果](replay.json) 包括 340 个基于现有机器码模型的 x86-64 和 ARM64 返回等价检查。与另给的算法规格比较有 234 个符合、一个已知不符。错误饱和加法 `external0` 也能跨后端一致，足见汇编一致性不能保证用户算法正确。没有证明任意输入计划到机器码的全域正确性。

## 真实 SDK 与 Mac 实机

把 `$W/check/sdk.xz` 带到 Apple Silicon 主机，令 `PACKET` 指向该文件。`D` 指向本目录，`PORTABLE` 指向相邻 [hia_portable_sdk_corpus](../hia_portable_sdk_corpus)，`NDK` 指向 Android NDK r28b 28.1.13356709 的安装根目录。脚本限定受信测试包的 SHA-256，使用现有的 Xcode、NDK 和 SDK 校验器。只执行固定的 macOS 示例。

~~~bash
set -euo pipefail
umask 077
M=$(mktemp -d)
python3 -IBS "$D/sdk.py" "$PORTABLE" "$NDK" "$PACKET" "$M/linked" > "$M/local.json"
~~~

[SDK 记录](sdk.json) 对应 macOS 26.6.2 arm64、Apple Clang 21、macOS 和 iPhoneOS SDK 27.3。对每个函数用 64 组参数，Mac 原生的 21760 次调用与解释器及原 QEMU 返回账本一致。C 调用者按 u32 签名运行，将结果零扩展到 64 位记录。iOS 设备目标链接成未签名动态库，Android API 24 构建静态库、共享库及单独的静态测试程序。逐项读回各个链接结果的所有函数正文。版本、UUID 或主机链接环境可能改变最终文件摘要。

## Android 静态镜像的有限复验

把 `$M/linked/ndk-static.xz` 带回 Linux，设置 `ANDROID_TEST` 为其绝对路径。脚本严格锁定本次 NDK 静态测试镜像，先复核 ELF、API 24 标记和 340 处调用目标，再使用 QEMU 用户模式执行。

~~~bash
python3.12 -IBS "$D/static_calls.py" "$W/check/sdk.xz" "$ANDROID_TEST" | cmp - "$D/static.json"
~~~

[静态调用记录](static.json) 中的 21760 次结果也与相同的参考账本一致。此项使用 Linux 和 QEMU 10.2.1 运行静态链接 bionic 的受控程序，没有在 Android 系统、iOS 系统或手机上执行。没有部署、连接设备或测试局域网访问。
