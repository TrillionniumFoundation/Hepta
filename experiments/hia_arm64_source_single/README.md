# 一条 Linux AArch64 命令从 570 个原文生成 ELF 对象

[实测](results.json)对[区域清单](../hia_arm64_regions/result.jsonl)中 570 个 tree 原件逐个调用同一份静态可执行程序。每次从标准输入接收一份未改动的原文，标准输出只写对应的 Linux AArch64 ET_REL 对象，无模式头、临时文件或运行时脚本。对象总计 75,143,320 字节，保留 14,209 个函数。未运行生成的样本。实测主机是 Linux x86-64，使用 QEMU AArch64 用户态。

| 入口 | 原件数 | 原文到对象 |
| --- | ---: | --- |
| 三缓冲区 v1 | 457 | 区域汇编器生成机器码，同进程 HIA 对象写入器提取代码并建立局部符号 |
| 其他汇编 v1/v2 | 57 | HIA 文本前端生成基础 Core，由新版带类型发码器准入并直接发码 |
| 基础 JSON | 51 | 直接准入、版本适配、发码器再次准入并输出 |
| 复合 JSON | 5 | 记录和枚举 3 份，协作任务和递归链 2 份，先经 HIA 降级再走基础 JSON 路径 |

[路由](route.hepta.inc)按输入语法、首函数的参数形状和 JSON 结构选择一次，解析失败不重试。57 份文本使用 [typed_text](../hia_arm64_typed_text) 的直接路径，避免旧版单独准入器的节点容量限制。之前在跨目标入口成功的 29 份也走同一带类型路径，保留原文的类型和导出范围。输出遵循 Core 直接写入和陷阱语义，不提供额外的回滚接口或其他目标格式。

## 重建与调用

H 为可信 Hepta 树，C 为[区域版构建目录](../hia_arm64_regions)，含 g3、new.hepta。S 指向[双工具源码](../hia_dual_rebuild)的 src，F 指向同次构建的 targets/frontend.hepta。使用 Linux、Bash、GNU 工具和已有 HIA 引导程序，在可执行且无并发写者的私有目录构建。已有经过核对的 B 目录可复用。

~~~bash
set -euo pipefail
umask 077
E="$H/experiments"
D="$E/hia_arm64_source_single"
J="$E/hia_arm64_core_json"
G="$E/hia_arm64_json_single"
P="$E/hia_arm64_owned"
T="$E/hia_arm64_typed_text"
W=$(mktemp -d)
B="$W/bin"
bash "$J/rebuild.sh" "$C" "$C/g3" "$S" "$B"
bash "$D/build.sh" "$C/g3" "$B" "$G" "$F" "$T/emit.hepta.inc" "$W/built"
qemu-aarch64 "$W/built/hia-as" <"$H/experiments/hia_v9_arm64/word.hepta" >"$W/word.o"
qemu-aarch64 "$W/built/hia-as" <"$H/examples/hia_recursive_chain/composite_v2.hepta" >"$W/chain.o"
readelf -h -s "$W/word.o" "$W/chain.o"
~~~

最终命令 hia-as 的 SHA-256 为 5ce7df1ee6fa3586d3857f80e777c75cb3aa5e6c47a3738d886338c08f037bcf，共 2,883,584 字节。在兼容的 Linux AArch64 用户态可直接运行。只采用退出状态为零的结果，出现错误时丢弃全部输出。

## 复验

额外使用 Python 3.14 和 Clang 21。先重建所有程序并核对完整命令镜像，再检查固定清单。复用上述环境。

~~~bash
R="$W/region"
mkdir "$R"
cp "$C"/{new.hepta,g3} "$E"/hia_arm64_regions/{oracle.py,extend.py,anchor.S,result.jsonl} "$R/"
TMPDIR="$W" python3 -IB "$D/replay.py" "$H" "$P" "$J" "$R" "$B" "$G" \
  "$F" "$T/emit.hepta.inc" "$T/results.json" | cmp - "$D/results.json"
~~~

- [打包器](pack.hepta.inc)按固定次序提取九个经过核对的 HIA 组件体，计算调用位移并生成进程布局。[独立参考](bridge.S)核对衔接指令和位移。打包器输入恰好 3 MiB，复用上一版构建工具。打包器依赖外部组件来源与顺序校验，不能独自认定任意构建包可信。Clang 用于独立验收。
- [三缓冲区对象](writer.hepta.inc)的 13,907 个函数全部保留局部绑定。按照当前发码器特有的函数序言与原声明次序定位，不适用于任意 ELF 或任意编译器。独立脚本检查 457 份完整代码段的历史摘要、三条序言指令、原函数名、范围和全部 ELF 字节。可变栈帧页数按编码解析。原区域程序的代码 ABI 不变。不同对象不必具有可供外部链接的公开符号。
- [另 113 份](../hia_arm64_typed_text/results.json)逐个核对输入、对象摘要和大小。另有 10 项错误输入、3 项错误构建包以及改动局部函数名、改动标量常量和名称的两个新例子。验收只读取对象。之前 13 份纯算术的[实际调用](../hia_arm64_pure_calls)是单独的运行级实验。
- 原进程读取上限 1 MiB，两块可写区各 4 MiB，另外保留互不重叠的两块 1 MiB 临时区。三缓冲区汇编器只接收精确的 1 MiB 输出与工作区描述符。基础或生成的 Core 限 262144 字节，复合输入限 131072 字节。每次 QEMU 编译限 12 秒墙钟、20 秒 CPU、2 GiB 地址空间、8 MiB 栈，关闭 core dump。三缓冲区批次最多三个并行验收进程。
- 统计限于清单中的 570 份固定程序。没有测试任意扩展语法、整个应用运行、物理设备或性能。输出格式统一并不消除后端能力、错误语义和资源限制的差异。
