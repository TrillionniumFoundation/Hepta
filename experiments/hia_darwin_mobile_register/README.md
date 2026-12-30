# 在 Apple Silicon 上直接从 HIA 原文构建 mobile-reg

实测 Mac M5、macOS 26.6.2、Apple Clang 21.0.0、SDK 27.3。取得已验证的 [Darwin 原生双工具](../hia_darwin_core/USAGE.md) 后，可在 Mac 本机构建和运行 [mobile-reg](../hia_mobile_register)。此步不需要 Linux、x86 代发对象、Python、Z3 或网络。先取得初始 Darwin 工具仍涉及前序引导和 Apple 工具链。

## 使用

在可信私有目录运行。以下路径用绝对路径。H 为 Hepta 源码根目录，BIN 为前述已核对、含 hia、hia-cross 和 mac.self 的离线包目录。如果使用前序复验的第三代目录，单独将 MACSELF 指向当时的 mac.self。

~~~bash
set -euo pipefail
umask 077
E="$H/experiments"
D="$E/hia_darwin_mobile_register"
CORE="$E/hia_darwin_core"
REG="$E/hia_mobile_register"
PORTABLE="$E/hia_portable_sdk_corpus"
MACSELF="$BIN/mac.self"
W=$(mktemp -d)
bash "$D/build.sh" "$CORE" "$REG" "$BIN/hia" "$MACSELF" "$W/tools"
for target in arm64-apple-macos13 arm64-apple-ios16.0 aarch64-linux-android; do
    { printf 'reg %s\n' "$target"; cat "$E/hia_register_x64/saturate.reg"; } |
        "$W/tools/mobile-reg" > "$W/$target.o"
done
shasum -a 256 "$W"/*.o
~~~

[构建脚本](build.sh) 先核对固定输入，生成三个 HIA 对象和一份公共 stdio 对象，两次调用系统链接器。保留 Apple 平台元数据和本地默认签名操作。最后用已知正确的二参数乘加方案核对一个完整的 macOS 对象。此路径产生的六个工具文件与下述独立复验逐字节相同。对引导命令与对象做严格版本约束。SDK 或工具链不同可能导致可执行文件摘要不同，需要独立验收。

- [single.hepta.inc](single.hepta.inc) 是实际入口原文。已有 Darwin hia 接收 HIARUN01 与该原文，直接发出入口对象。用同一宿主编译 mac.self 得到组件对象。两个对象加上原有 [stdio.c](../hia_darwin_core/stdio.c) 即为 hia-object。
- hia-object 接收单份可信的私有三缓冲区 HIA 工具源码，在进程内调用原生 ARM64 编译组件，检查 ELF 窗口中的正文范围并写入仅导出 _hia_entry 的 Mach-O 对象。输入至多 1 MiB，输出区 14 MiB，工作区 6 MiB，正文至多 786432 字节。每进程一次。工具入口沿用私有 ABI，不能代替对任意程序的完整类型、效果或安全验证。
- 本次输入是未经修改的 [mobile.hepta.inc](../hia_mobile_register/mobile.hepta.inc)。84,040 字节正文分别与原始 ELF 模式、旧 HIAMAC01 三组件路径的同一部分相等。正文加上容器共 84,388 字节。只用同一份 stdio.o 连接它即可得到 mobile-reg。机器码由 HIA 生成，标准流和系统链接仍依赖平台。
- mobile-reg 只接受上面三个指定目标的 HIAREG01 请求，使用原有单出口 u32 叶函数、1 至 6 个 u32 参数、无栈与无数据访存等限制。请求成功返回 0，协议拒绝返回 2 且没有对象输出。任何错误均丢弃输出。工具不执行生成的对象，不自动选择其他目标。

## 发码和调用

[Mac 复验记录](native.json) 的 mobile-reg 为 116,312 字节，SHA-256 为 11f3cf39269eac3dd30c2b8bc6288cdaea34fc52ff6925a75103f6c61cb4cca5。[脚本](native_replay.py) 从本机 hia-cross 得到同一计划的 Linux ARM64 ELF，核对叶函数形状和正文。Android 整个对象与 Linux 对象相同。Apple 则逐字节比较独立重算的完整平台对象。

340 份计划各自生成三个目标的原名对象和三组唯一导出名对象。每个目标的原始对象流、全部正文、SDK 输入包与早期 Linux 宿主的固定记录一致。另有 135 次错误计划、7 次目标错误和 4 次 hia-object 入口错误按预期拒绝。

[本次 SDK 记录](sdk.json) 与 [原记录](../hia_mobile_register/sdk.json) 完全一致。每个目标链接后复核 340 份正文。macOS 上调用 340 × 64 次，对照计划解释器。此测试判断是否忠实执行计划，不能保证每份计划都符合某个更高层的意图。iOS 16 设备 ABI 仅链接未签名动态库，Android 24 使用 NDK 28.1.13356709 构建库和调用者，均无手机执行。

## 长度和耗时

另外对照 hepta-runtime 的 experiments/hia_six_live/choices.json 及 choices_report.json。逐项指定上面的三个目标，核对基线及三个提案的原始对象摘要。此处复用固定报告的返回值验证结论。Mac 只链接基线和报告中两个 live_u32_return 方案。错误提案只比较字节和反例，未链接或执行。输入 a=0、b=1073741824 时，原函数的 3a+b 在 u32 中等于 1073741824，错误提案的 3a-b 等于 3221225472。报告字段 observed 为原函数，expected 为被检查的提案。

[调用者](bench.c) 使用 Apple Clang -O3 -fno-lto，只编译一次后分别与三个原始 HIA 对象链接。每个映像回读 17 处直接调用，函数入口地址模 64 均为 32。每次启动先测 49 组边界和 4096 组生成输入。计时前预热 131072 次，计时区间含 4194304 次实际外部调用及循环开销，结束后逐链对照独立 u32 参考结果。串行模式将上一结果用作下一参数。八链模式交错八条独立的依赖链，仍在单线程内执行。

| 方案 | 正文字节 | Mach-O 字节 | 串行首轮 / 复测 ns | 八链首轮 / 复测 ns |
| --- | ---: | ---: | ---: | ---: |
| 原文 flow | 68 | 424 | 2.574 / 2.538 | 0.878 / 0.876 |
| 三次加法 | 24 | 376 | 1.248 / 1.248 | 0.498 / 0.498 |
| 常量乘加 | 20 | 376 | 1.244 / 1.244 | 0.498 / 0.498 |

表中为每次调用耗时的中位数。每轮 12 个区组，每组包含 3 个程序的全部 6 种顺序，各用同一组输入配对，随机打乱次序，交替执行两种模式。首轮和复测的输入与排列种子分别为 991361 和 271828。每轮每模式共 72 对。使用 CLOCK_UPTIME_RAW。对配对耗时比取对数中位数再还原，按整个区组重采样 5000 次给出百分位区间。

| 模式 | 乘加 / 三次加法耗时比 | 95% 区间 |
| --- | ---: | ---: |
| 串行首轮 | 0.996238 | 0.9959555 至 1.0012154 |
| 串行复测 | 0.996983 | 0.9954181 至 1.0002745 |
| 八链首轮 | 0.999980 | 0.9999003 至 1.0000002 |
| 八链复测 | 0.999990 | 0.9999602 至 1.0000005 |

在这一台共享 Mac 和这个函数上，两种提案相对基线的配对耗时比约为串行 0.48 至 0.49，八链 0.57。两种提案间的全部区间都包含 1。按长度选出的乘加方案正文少 4 字节，整个对象大小相同，缺乏足够证据断定它更快。未固定 CPU、频率或系统负载。区间只刻画本次样本的波动。没有比较其他语言、其他芯片、一般程序或提案生成与形式化验证成本。

## 复验

无需 Apple 环境即可运行 `python3 -IBS "$D/check_records.py"` 复算两组原始记录。它检查 [首轮](timing.jsonl) 与 [复测](holdout.jsonl) 的摘要、排列顺序、调用者和三个实现的记录，并重新计算 [首轮统计](timing.json) 和 [复测统计](holdout.json)。这一步只核对数据内部一致性。

以下按上述变量执行。可选生成器使用 Python 3.12。ZPY 指带 z3-solver 4.15.4 的 Python。基础样本树 H0 取 Hepta 91abfa71d5a5046958fc09f796f351652b27d77e。inputs.xz 只含计划文本、整数参数及期望值。若在另一环境生成，仅需将此文件放入 Mac 的 W 目录。

~~~bash
python3.12 -IBS "$D/generate.py" "$H0" "$CORE" | cmp - "$D/single.hepta.inc"
"$ZPY" -IB "$D/inputs.py" "$H0" "$W/inputs.xz"
~~~

在 Mac 本地运行下列命令。NDK 指上述 NDK 根目录。LIVE 指前述 hepta-runtime 的 hia_six_live 目录。[计时程序](timing.py) 固定两份输入报告和已复验的工具摘要。请只使用可信的源码、工具、SDK 和全新输出目录。

~~~bash
/usr/bin/python3 -IBS "$D/native_replay.py" "$CORE" "$REG" "$PORTABLE" "$BIN" \
    "$MACSELF" "$W/inputs.xz" "$W/final" > "$W/native.json"
cmp "$W/native.json" "$D/native.json"
/usr/bin/python3 -IBS "$REG/sdk.py" "$PORTABLE" "$NDK" "$W/final/sdk.xz" "$W/sdk" > "$W/sdk.json"
cmp "$W/sdk.json" "$D/sdk.json"
args=("$CORE" "$REG" "$PORTABLE" "$BIN" "$LIVE" "$W/final")
/usr/bin/python3 -IBS "$D/timing.py" "${args[@]}" "$W/timed" > "$W/timing.json"
/usr/bin/python3 -IBS "$D/timing.py" --holdout "${args[@]}" "$W/again" > "$W/holdout.json"
~~~

每次计时的原始记录分别位于 timed/timings.jsonl 和 again/timings.jsonl。实际计时和摘要会随负载变化。上面的 cmp 用于固定构建和 SDK 记录。
