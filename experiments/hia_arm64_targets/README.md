# 一份原文直接选择五个 ARM64 目标

单个静态 Linux AArch64 工具 `hia-target` 读取一个显式目标和一份 HIA 原文，向标准输出写入一个可重定位对象。已在 Linux x86-64 上用 QEMU AArch64 用户态复建，工具大小 3,014,656 字节，SHA-256 为 `40dd4391884e37d09d44bce0b0c804d95b06c3ec7e81fa0e4fd154a99da6becf`。在 Linux ARM64 上可直接使用该文件的标准流接口。此次未测实际 ARM64 Linux 设备。

[首轮结果](results.json)和[逐例记录](cases.jsonl)覆盖原有 570 个原件，每个目标 14,209 个命名函数。全部 2,850 份对象都匹配各自既有证据。53 个程序声明公共接口，合计 79 个公开符号，其余 517 个对象集仅有局部符号。

| 请求首行 | 输出 | 总字节 | 对照证据 |
| --- | --- | ---: | --- |
| `aarch64-unknown-linux-gnu` | ELF64 | 75,143,320 | [单命令原件](../hia_arm64_source_single/results.json) |
| `aarch64-linux-android` | ELF64 | 75,144,824 | [NDK r28b API 24 链接](../hia_android_arm64_objects/README.md) |
| `arm64-apple-macos13` | Mach-O | 74,977,064 | [Apple 宿主 SDK](../hia_darwin_three_objects/README.md) |
| `arm64-apple-ios16.0` | Mach-O | 74,977,064 | [iOS 设备 SDK](../hia_darwin_typed_objects/README.md) |
| `aarch64-pc-windows-msvc` | COFF | 76,799,306 | [Windows ARM64 对象和 DLL](../hia_windows_objects/README.md) |

## 使用

每次启动传一份请求。发送 `targets` 加一个 LF 列出五种完整名称，合计上限 1 MiB 的编译请求由目标名称、一个 LF、未经改写的原文组成。禁止隐式目标、大小写替换、CRLF 目标行和拒绝后重试其他目标。只使用退出 0 的标准输出。已测超限返回 74，未知目标或语法拒绝返回 75。命令不接受用户指定的宿主路径，也不会执行生成物。

以下使用 H 为固定 Hepta 树绝对路径，TOOL 指向已核对的可执行文件，选取原有一个导出名为 target 的例子。临时目录必须私有。Agent 可以直接用进程标准流发送同样的字节，读取结果后按需调用 [readback.py](readback.py) 返回 JSON。

~~~bash
set -euo pipefail
umask 077
D="$H/experiments/hia_arm64_targets"
W=$(mktemp -d)
run=()
if [[ "$(uname -m)" == x86_64 ]]; then run=(qemu-aarch64); fi
key=benchmarks/hia_upstream_factorial/c_stb_div_floor-before.hepta
printf 'targets\n' | "${run[@]}" "$TOOL" >"$W/targets"
while IFS= read -r platform; do
  { printf '%s\n' "$platform"; cat "$H/$key"; } |
    "${run[@]}" "$TOOL" >"$W/$platform.obj"
  python3.12 -IB "$D/readback.py" "$platform" "$key" <"$W/$platform.obj"
done <"$W/targets"
~~~

回读器通过名称选择明示目标，按语料键在本地固定清单查找，不打开语料键所表示的路径。只在长度和 SHA-256 均匹配后解码，返回格式、目标、原文和对象摘要、代码段位置、长度、摘要、函数数和实际公开符号。该工具是固定语料验收接口。[第二轮](readback.json)使用再生的工具，倒序处理原件及目标，逐件解析所有 2,850 个完整对象，并确认 2,850 个末尾截短一字节的对象均被拒绝。生成命令允许编辑受支持的源码。新程序需要独立对照，不能拿旧清单给新程序背书。

## 实现

- [HIA 解析器及移动对象生成器](driver.hepta.inc) 首次调用识别请求。[HIA 组合器](combine.hepta.inc) 写入进程内的参数传递和相对调用，组合原有 hia-as、新生成器及 [Windows 发码器](../hia_windows_objects/windows.hepta.inc)。运行时只需一个 HIA 可执行文件。没有运行时脚本、外部编译器、子工具或磁盘中间件。
- hia-as 接收去掉目标行的原始字节，一次选择既有路径。457 份为私有三缓冲语法，57 份经文本前端，其余 51 份基础 JSON、3 份枚举及记录、2 份任务及递归链。Linux 路径原样返回。其余路径通过额外 4 MiB 私有内存区传递 Linux ARM64 ELF 中间对象，保留原有保护区域、权限及读写上限。该设计增加了中间对象和平台写入成本。
- 移动和 Apple 平台保留旧三缓冲帧，将原 Linux 退出保护改为 BRK。带类型入口补 x29/x30 记录和帧指针，重算函数位置、跨函数直接调用、符号及大小。Android 保留 ELF 格式，Apple 两端写入不同 LC_BUILD_VERSION。Windows 单独采用原有逐页探栈、展开记录和 PE 相对重定位逻辑。保留各自公开 ABI、借用前提、栈深限制和原来可见的写入语义。
- [参考模型](reference.py) 复算 HIA 组件、整段镜像和入口，使用 [独立汇编参考](bridge.S) 核对分支位移。[首轮验证](verify.py) 重建移动端代码和容器，反向恢复 Windows 指令并与原 ELF 比较。没有运行用户语料。旧 SDK 链接仅通过逐例对象身份传递。手机真机、系统加载、异常恢复、LAN 权限和安装部署均在本次范围以外。

## 复建和完整复验

按 [Linux 单命令实验](../hia_arm64_source_single/README.md) 准备 H、C、B 和 A。C 为已核验的区域版目录，B 含 builder，A 为 hia-as 绝对路径。在无并发写者的私有 Linux 工作区执行。构建依赖已有 HIA 程序、Bash、GNU coreutils，在 x86-64 上还需要 QEMU AArch64 用户态。独立复验另外需要项目 Python 3.12 与 Clang 21。

~~~bash
set -euo pipefail
umask 077
E="$H/experiments"
D="$E/hia_arm64_targets"
T="$E/hia_arm64_typed_text"
G="$E/hia_arm64_json_single"
V="$E/hia_windows_objects"
M="$E/hia_darwin_typed_objects"
P="$E/hia_darwin_three_objects"
X="$E/hia_arm64_expanded_host"
J="$E/hia_arm64_core_json"
W=$(mktemp -d)
bash "$D/build.sh" "$C/g3" "$B/builder" "$G/large.hepta.inc" "$A" "$V/windows.hepta.inc" "$W/bin"
TOOL="$W/bin/hia-target"
python3.12 -IB "$D/reference.py" "$H" "$X" "$C" "$J" "$G" "$A" "$V" "$W/bin" |
  cmp - "$D/reference.json"
python3.12 -IB "$D/verify.py" "$H" "$T" "$M" "$V" "$TOOL" "$W/first"
cmp "$W/first/cases.jsonl" "$D/cases.jsonl"
cmp "$W/first/results.json" "$D/results.json"
python3.12 -IB "$D/controls.py" "$H" "$X" "$C" "$J" "$T" "$M" "$P" "$V" "$TOOL" |
  cmp - "$D/controls.json"
python3.12 -IB "$D/again.py" "$H" "$V" "$TOOL" | cmp - "$D/readback.json"
~~~

[编辑控制](controls.json) 把同一合成算例的加法改成减法。五个目标的输出都随之改变，原始和改写结果均与单独构造的参考一致。另检查选择器、组合器及 Windows 写入器自身原文在五个目标的对象输出。合计 25 个正例，另有 30 个显式拒绝和一次超限控制。生成工具组件的对象不代表能在目标系统直接启动整套工具。

如已有先前三个 SDK 实验的原始 comparison.jsonl，可使用 [receipts.py](receipts.py) 独立还原对照摘要。依次传入三缓冲 Apple、带类型 Apple、Android 三个清单的文件路径。脚本绑定三个文件已有的 SHA-256，逐例比较来源与移动版代码后，得到与本轮 [sdk_identity](results.json) 相同的摘要。该摘要按原文键排序，覆盖原文、Linux、Android、macOS 及 iOS 各自的完整对象身份。Windows 逐例核对依据是独立保存的 [Windows 清单](../hia_windows_objects/cases.jsonl)。
