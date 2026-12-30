# 用一个 HIA 进程重建五目标汇编器

首个静态 Linux AArch64 ELF 可以从仓库源码冷启动。随后在同一进程中依次完成模块解析、发码、模块定位、启动段重定位和整幅 ELF 写出。每一代只读取十一份连续的 HIA 原文。自举阶段无需 Python、Clang、外部链接器、单独的组合工具或以前的目标文件。x86-64 上运行 AArch64 程序需要指令模拟器。

| 输入或输出 | 字节 | SHA-256 |
| --- | ---: | --- |
| 十一份 HIA | 2,531,633 | `f42080e110e266a785a01cf43ba9a076c94e71246f740eeec7e6bfd297c7b80c` |
| g0 到 g4 每份 ELF | 3,145,728 | `7dc84ddb59c9c7461956937b71e79f6bffb9fe70d35cadc9da452d49a1af2584` |

## 生成和使用

从可信的 Hepta 检出目录运行。示例使用 Linux、Bash、Python 3.14 标准库、qemu-aarch64、sha256sum 和 cmp。临时目录应只有当前用户能读写且允许执行。

~~~bash
set -euo pipefail
umask 077
H=$PWD
D="$H/experiments/hia_arm64_platform_boot"
W=$(mktemp -d)
python3 -ISB "$D/start.py" "$H" --source >"$W/stream"
python3 -ISB "$D/start.py" "$H" --seed >"$W/g0"
image=7dc84ddb59c9c7461956937b71e79f6bffb9fe70d35cadc9da452d49a1af2584
printf '%s  %s\n' "$image" "$W/g0" | sha256sum -c -
chmod 500 "$W/g0"
for i in 1 2 3; do
    qemu-aarch64 "$W/g$((i-1))" <"$W/stream" >"$W/g$i"
    cmp "$W/g0" "$W/g$i"
    chmod 500 "$W/g$i"
done
printf 'targets\n' | qemu-aarch64 "$W/g3"
{ printf 'arm64-apple-ios16.0\n'; cat "$H/experiments/hia_arm64_entry_binding/probe.hepta.inc"; } |
    qemu-aarch64 "$W/g3" >"$W/probe.o"
~~~

- [启动程序](start.py)用标准库恢复[九模块原文](../hia_arm64_cold_start)，应用路由与写出模块的两份 HIA 差分，再加入[平台选择与 Windows 写出](../hia_arm64_runtime_targets)的两个模块。首代依赖种子的受限编码器与 HIA 布局解释器。可用 Python 3.12 在已配置的项目环境中以 `author.py H 空目录` 复验差分的产生过程。
- 工具接收不超过 1 MiB 的单个请求，格式为 `targets\n` 或目标三元组、LF 和一份 HIA 原文。成功时输出列表或可重定位目标文件。支持 Linux、Android、macOS、iOS、Windows 的五种 ARM64 配置。入口绑定是[另一工具](../hia_arm64_entry_binding)的显式操作。
- 大于 1 MiB 且不超过 4 MiB 的输入走十一模块构建协议，每份不超过 1 MiB。固定顺序和具体布局见[模块回执](differential.json)。此路径仅供可信的自举输入。实际暂存占用 3,538,944 字节。映像使用 3,138,788 字节，向上取整到 64 KiB 边界后还余 6,940 字节。

## 差分、指令与语料复验

另需 Clang 21 和 Lean 4.19。R 和 X 分别保存 [Runtime 原始 791 份和后增五份](../hia_arm64_runtime_objects)。全量复验并发四路。

~~~bash
python3 -ISB "$D/differential.py" "$H" | cmp - "$D/differential.json"
lean "$D/Calls.lean"
python3 -ISB "$D/words.py" "$W/g3" "$D/differential.json" | cmp - "$D/calls.json"
python3 -ISB "$D/replay.py" "$H" "$R" "$X" "$W/g3" | cmp - "$D/results.json"
~~~

[差分检查](differential.py)复验四次连续自举。在十一个模块中轮流把常量替换为有实际计算的表达式。十一份新映像互异，每份与标准库模型逐字节相同。正文分别增长 40 或 56 字节，其他模块正文不变。另有七种错误输入按约定退出 75，输出为空。未执行改写后的镜像。Clang 只用作 864 字节模块间连接代码的[独立对照](bridge.py)。

[Lean 证明](Calls.lean)限于向前、四字节对齐、位移在范围内的 BL。检查指令字段、目标、返回位置、代码增长后的重定位、映像向上取整以及固定表的 21 项。[提取器](words.py)从 ELF 实际扫描这些指令，核对十一段正文、模块起点和改写影响的调用位置。提取器、表到源文件的绑定、其余指令、系统调用和执行环境仍在证明之外。

[语料复验](results.json)从 g3 发出 Hepta 570 和 Runtime 794 份完整输入的五种对象，共 6,820 个，逐个核对大小和 SHA-256。去重后为 1,145 份不同原文。两个片段在五种目标上均按预期拒绝。这里未执行生成的应用。固定点只覆盖这些后端模块和约定的组合方式。通用 Core、宿主工具、跨平台应用行为和任意输入的安全仍需独立验证。
