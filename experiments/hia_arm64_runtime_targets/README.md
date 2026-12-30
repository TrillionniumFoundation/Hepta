# 在 Linux ARM64 上用一个 HIA 命令生成五种 ARM64 对象

同一输入可显式选择 Linux、Android、macOS、iOS 设备或 Windows。工具在一个进程中完成原文解析、机器码生成、调用重定位及容器写入。运行时无需 Python、LLVM 或其他汇编器。当前工具宿主为 Linux AArch64，实测使用 Linux x86-64 的 QEMU 用户态。

## 结果

| 原文清单 | 完整条目 | 不同原文摘要 | 含公开接口的条目 | 公开符号 | 对象及链接件各 |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Runtime](runtime.jsonl) | 794 | 639 | 9 | 12 | 3,970 |
| [Hepta](hepta.jsonl) | 570 | 567 | 53 | 79 | 2,850 |

两库合计有 1,145 份不同字节的原文。[全量验收](results.json)覆盖 1,364 条完整输入及五个目标。另两份 Runtime 前缀单独提交时，每个目标都返回 75，标准输出为空。受限 HIA 组合器加上各自项目的辅助函数和组件后，逐字节恢复原件第 238、242 项及全部对应对象，采用从零开始的索引，详见[组合记录](joins.json)。这两个重复结果不另计入覆盖。

[发码器](build.json)为 3,145,728 字节，SHA-256 为 `af9922f5edd48a6bab1f73a0a390e6fa376b0183c5963633a68a01dc44ee5d1e`。[原先的五目标工具](../hia_arm64_targets)对应的 2,850 个对象完整保留。Runtime 的 794 个 Linux 对象与[浮点协议版](../hia_arm64_fp_words)逐字节身份相符。所有对象从 Linux 参考模型、源签名及帧映射独立重建并比较全部字节。共 6,820 个链接结果用 LLD 21.1.8 实际生成两轮，逐件读回、比较，清单相同。所有编译和链接均针对固定清单，未执行其中任何应用。

## 请求与回读

每个进程处理一次标准输入。首行 `targets` 加 LF 列出下表五项。编译时首行必须是确切目标名加 LF，后接未经修改的 HIA 原文，总长度至多 1 MiB。只使用退出 0 的标准输出。没有自动重试其他目标的路径。构建方法见下。以下示例以固定清单中的两个宽参数入口为例，R 指向 Runtime 根目录，H 指向 Hepta 根目录，TOOL 为构建出的 hia-target。

| 首行 | 对象 | 本轮全量链接及回读 |
| --- | --- | --- |
| `aarch64-unknown-linux-gnu` | ELF64 | AArch64 共享库 |
| `aarch64-linux-android` | ELF64 | AArch64 无外部依赖的共享库，16 KiB 段对齐 |
| `arm64-apple-macos13` | Mach-O | macOS 13 动态库 |
| `arm64-apple-ios16.0` | Mach-O | iOS 16 设备动态库，不含模拟器 |
| `aarch64-pc-windows-msvc` | ARM64 COFF | PE32+ 无入口 DLL，含展开表 |

~~~bash
set -euo pipefail
umask 077
D="$H/experiments/hia_arm64_runtime_targets"
P=$(mktemp -d)
host=()
if [[ $(uname -m) == x86_64 ]]; then host=(qemu-aarch64); fi
key=experiments/weight/hia_live_admission_gate_20261221_0b80/source/admission_gate.hepta
printf 'targets\n' | "${host[@]}" "$TOOL" >"$P/targets"
while IFS= read -r target; do
  { printf '%s\n' "$target"; cat "$R/$key"; } |
    "${host[@]}" "$TOOL" >"$P/$target.obj"
  python3.12 -IB "$D/lookup.py" runtime "$target" "$key" <"$P/$target.obj"
done <"$P/targets"
~~~

[回读命令](lookup.py)按库名、目标和清单内的相对路径键读取固定记录，通过长度与完整摘要后核对代码区、函数数目及导出名。输出的链接摘要引用已有 LLD 记录。当次回读不链接或加载对象。[截断对照](catalog.json)覆盖全部 6,820 个对象，每个删去尾部一字节后均被拒绝。新源码可独立编译，需另建参考，旧清单没有涵盖新源码。

## ABI 与边界

- [HIA 组合器](combine.hepta.inc)把固定 g3 的代码、[HIA 目标选择及移动端发码](driver.hepta.inc)和[HIA Windows 发码](windows.hepta.inc)放入一个程序。[入口参考](bridge.S)核对这 200 字节衔接逻辑。非 Linux 目标通过私有 4 MiB 区间传递中间 AArch64 ELF。Linux 输出保留原指令与原陷阱约定。其他目标将旧私有路径中的 Linux 退出守卫改为 BRK。所有内部 BL 与重排后的符号偏移一同重算。
- Runtime 中 764 条采用既有三缓冲帧，26 条沿用带类型帧，另 4 条使用共 43 个动态栈区初始化入口。局部符号继续保持局部。内部多机器字传参、分配游标及私有函数不能直接当作 C 接口。公开借用参数由调用者提供有效、足长、满足分离与生命周期要求的基址和长度。陷阱前的写入可以保留。
- 宽入口要求固定参数列表，所有参数均为 u32。头八个占用 w0 至 w7，其后 Linux、Android、Windows 每槽 8 字节，macOS 和 iOS 每槽 4 字节。Windows 在固定保存 x29、x30 后从 x29 加 16 恢复入栈参数基址。[适配器源码](adapters.py)检查入口的参数归一化、逐个装入和保存指令，避免将深栈局部寻址误作来参。实测 9、18、108、128 个参数以及 129 参数和混合 u64 的拒绝路径。未声明浮点寄存器传参、可变参数、向量或结构体栈布局。研究版浮点样例通过两个缓冲区传递二进制位，仍以 w0 返回状态，保持 FPCR/FPSR 设置与恢复。
- 动态初始化逐次触碰 1,024 个 4 KiB 区间，留出 16 字节后设置游标和上界。Apple 和 Android 记录 x29、x30 并设置帧指针。Windows 先建立固定帧，之后才执行动态探栈，展开记录通过帧指针表达恢复。要求额外约 4 MiB 栈空间和下层函数所需的栈余量。手机线程不一定满足。没有检查运行时栈预算或硬件异常展开。
- [对象模型](model_runtime.py)逐件复算正文、符号、容器和 Windows 展开表。[链接检查](link_check.py)对每个目标读取链接后指令、公开名和地址。Windows 额外读取展开范围、返回位置和重定位，LLVM 反汇编检查 x18、非易失通用寄存器和分支去向。各目标复用同一固定来源及部分模型，因此这层检查不能排除共同错误。全量链接使用 LLD 的独立链接模式，未在端侧系统加载。

## 数值测试

[合成程序](synthetic.py)动态构造 9、18、108、128 个参数的 u32 乘加折叠，对每个入参单独置位，再检查全零、全一和伪随机向量。每个目标使用对应 Clang 调用者，链接后核对调用者的 BL 直达原始 HIA 函数，并把整对已链接的纯计算指令保留原相对位置交给 Linux AArch64 测试程序。QEMU 用户态核对 [2,635 个返回值](synthetic.json)。这验证了具体指令对的传参和返回，仅 Linux 环境负责运行，未通过其他平台的系统加载器。

在 Apple Silicon 上另用 Apple Clang 和真实 SDK 生成调用者。[macOS](apple.json)原生执行 527 组均通过，iOS 设备 SDK 交叉链接四个动态库。[Android NDK r28b](android.json)对同一组合成程序分别生成四个含 C 调用者的 API 24 共享库和四个静态 bionic 测试程序，回读代码、符号、API 标记及 16 KiB 对齐。仅 macOS 执行。没有 Windows 系统、Android 或 iOS 真机运行、安装、签名发布、LAN 调度、设备配对或性能结论。

## 复验

从[浮点协议版复验](../hia_arm64_fp_words/README.md)沿用 H、R、X、F 以及 W。F/as/g3 为该实验的固定三代工具，F/final.jsonl 为该实验输出清单，W/region 为固定区域工具目录。另准备[核心 JSON 实验](../hia_arm64_core_json/README.md)中 SHA-256 为 `b9e6c0f2571938dd5487e7bdd7b500fed6174978cc95b514b80dafeb38b522b5` 的 builder，将其绝对路径置于 BUILDER。使用没有其他写入者、允许执行的私有 Linux 目录。本次主机为 x86-64、Python 3.12、QEMU AArch64 10.2.1、Clang 及 LLD 21.1.8。构建仅使用上述 HIA 种子、Bash、GNU 工具及宿主需要的 QEMU。独立校验另用 Python 和 LLVM。临时 zlib 对象缓存约占 327 MB。各阶段均可离线执行。

~~~bash
set -euo pipefail
umask 077
E="$H/experiments"
D="$E/hia_arm64_runtime_targets"
T="$E/hia_arm64_targets"
O="$E/hia_arm64_runtime_owned"
J="$E/hia_arm64_core_json"
U="$E/hia_arm64_inprocess_boot"
A="$E/hia_arm64_expanded_host"
V="$E/hia_windows_objects"
M="$E/hia_darwin_typed_objects"
L="$E/hia_arm64_typed_text"
C="$W/region"
Z=$(mktemp -d)
export TMPDIR="$Z"
bash "$D/build.sh" "$C/g3" "$BUILDER" "$U/wide.hepta.inc" "$F/as/g3" "$Z/bin"
TOOL="$Z/bin/hia-target"
python3.12 -IB "$D/rebuild.py" "$H" "$A" "$C" "$J" "$U" "$F/as/g3" "$V" "$T" "$Z/bin" |
  cmp - "$D/build.json"
python3.12 -IB "$D/join.py" "$TOOL" "$C" "$O" "$R" "$T" "$F/final.jsonl" |
  cmp - "$D/joins.json"
python3.12 -IB "$D/emit.py" "$H" "$R" "$X" "$T" "$F/final.jsonl" "$TOOL" "$Z/cache"
for i in 1 2; do
  python3.12 -IB "$D/review.py" "$H" "$R" "$X" "$T" "$F/final.jsonl" "$V" "$M" "$L" \
    "$Z/cache" "$Z/check$i"
  for f in hepta.jsonl runtime.jsonl results.json; do
    cmp "$Z/check$i/$f" "$D/$f"
  done
done
python3.12 -IB "$D/check_catalog.py" "$Z/cache" "$T" "$F/final.jsonl" | cmp - "$D/catalog.json"
python3.12 -IB "$D/synthetic.py" "$TOOL" "$T" "$V" "$M" "$L" | cmp - "$D/synthetic.json"
python3.12 -IB "$D/export_apple.py" "$TOOL" >"$Z/apple-input.json"
python3.12 -IB "$D/export_android.py" "$TOOL" >"$Z/android-input.json"
~~~

仅测试夹具中 Clang 生成的 Windows C 调用者在链接后计算摘要时将 COFF 头的四字节时间戳按零计。实际链接输入、HIA 生成的对象、DLL 和指令对均按原样比较。链接器、SDK 和编译器版本差异可能影响摘要。

如另有 Apple Silicon、Xcode 的两个 SDK 及本地 NDK，手动将上述两个固定算术夹具输入复制到 Mac 私有目录 Q。脚本在校验完整输入摘要后才构建调用者。NDK 指向 source.properties 标记为 28.1.13356709 的安装根目录。H 在此指向 Mac 本地同版本的 Hepta 检出。

~~~bash
set -euo pipefail
umask 077
E="$H/experiments"
D="$E/hia_arm64_runtime_targets"
/usr/bin/python3 -IBS "$D/apple.py" "$Q/apple-input.json" | cmp - "$D/apple.json"
/usr/bin/python3 -IBS "$D/android.py" "$Q/android-input.json" "$NDK" \
  "$E/hia_android_arm64_objects" "$E/hia_darwin_three_objects" | cmp - "$D/android.json"
~~~
