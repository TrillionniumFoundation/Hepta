# Linux AArch64 单命令 JSON 汇编

一份静态 ELF 从标准输入读取原始 JSON，将 AArch64 可重定位对象写到标准输出。直接传入程序原文，无需模式头、参数、临时文件或 Bash 运行编排。构建脚本和对照工具仅用于准备与复验。运行时沿用既有 Linux CLI 和有界读写行为。

[实测清单](results.json)有 56 份固定原文，输出全部与[此前按原始签名和符号可见性核对的对象](../hia_arm64_owned)逐字节相同。51 份是基础 JSON，其中 29 份声明 exports，22 份只有局部符号。另 5 份在同一进程中完成 HIA 降级，包含记录、枚举和协作任务。没有运行样本对象。测试环境为 Linux x86-64 上的 QEMU AArch64 用户态。

## 重建和调用

H 指向可信 Hepta 树。C 包含[区域版](../hia_arm64_regions)的 new.hepta 和 g3。S 指向[双工具源码](../hia_dual_rebuild)的 src 目录。构建使用 Linux、Bash、GNU 工具和已有的 HIA 引导产物，在没有并发写者且可执行的私有目录进行。已有通过校验的 B 目录时可复用。

~~~bash
set -euo pipefail
umask 077
E="$H/experiments"
D="$E/hia_arm64_json_single"
J="$E/hia_arm64_core_json"
P="$E/hia_arm64_owned"
W=$(mktemp -d)
B="$W/bin"
bash "$J/rebuild.sh" "$C" "$C/g3" "$S" "$B"
bash "$D/build.sh" "$C/g3" "$B" "$P" "$W/built"
qemu-aarch64 "$W/built/hia-json" <"$H/examples/hia_recursive_chain/composite_v2.hepta" >"$W/chain.o"
readelf -h -s "$W/chain.o"
~~~

在兼容的 Linux AArch64 用户态可直接运行 hia-json。验证过的最终程序为 2,228,224 字节，SHA-256 为 62241588a2a83d7dfbd499ef390cc79a622fe139983c95e8879c14369c4bbdff。只取退出 0 时的输出，出现非零状态丢弃所有字节。

另有[独立重建与批量核对](replay.py)，使用 Python 3.14、Clang 21 和相同的 HIA 工具。沿用上面的变量。

~~~bash
T="$W/region"
mkdir "$T"
cp "$C"/{new.hepta,g3} "$E"/hia_arm64_regions/{oracle.py,extend.py,anchor.S,result.jsonl} "$T/"
TMPDIR="$W" python3 -IB "$D/replay.py" "$H" "$P" "$J" \
  "$E/hia_arm64_deferred/matrix.jsonl" "$T" "$B" | cmp - "$D/results.json"
~~~

## 运行路径

1. [HIA 路由](route.hepta.inc)检查长度、字符串边界和顶层 schema。基础类型直接交给准入器。复合类型按 kind 是否为 task 选择一次降级器。路由只作分派，具体合法性由目标解析器和准入器决定。拒绝后不会换另一个解析器再试。
2. 复合原文最多 131072 字节。记录与枚举使用 enum，任务与递归链使用 lower。两者都把基础 Core 写入独立区域。基础原件和降级结果均限 262144 字节。此子集拒绝转义字符串。
3. 第一次准入使用已有 admit，成功返回零才继续。version 将旧版基础程序的版本提升为 v8，保留 v8 和 v9，长度必须不变。发码器内置第二次准入，成功才输出对象。这条路径省略中间汇编文本的生成与回读。原名称、位宽、内部多返回值、局部和全局绑定及有界分配策略沿用原发码器。
4. [HIA 打包器](pack.hepta.inc)在构建阶段提取六个已核对的 HIA 模块函数体，计算调用位移，发出入口衔接指令、布局和最终 ELF。复用受限启动代码，保持 1 MiB 初始读取上限和两块 4 MiB 可写区。另有两块互不重叠的 1 MiB 中间区，放置降级和版本转换结果。阶段间清空被复用的临时区。仅构建打包器时需要 [3 MiB 输入版汇编器](large.hepta.inc)。
5. 每个构建组件都必须和固定来源及顺序一致。打包器自身只检验部分结构，不能替代外层来源校验。独立复验按单独的[调用方汇编](bridge.S)核对衔接代码，按[区域模型](large.py)复算入口、地址及栈布局，要求整份 ELF 相等。Clang 只用于验收，不参与生成 hia-json。

额外核对五份更名、换常量和改变空白后的复合输入，逐一要求和主机 Core 规范语义发出的对象相同，并与各自原对象不同。12 份非法或限额外输入返回 75 且无输出。另验收恰好 262144 字节的基础 JSON，以及三份破损构建包的拒绝行为。单次 QEMU 编译限 12 秒墙钟、20 秒 CPU、2 GiB 地址空间、8 MiB 栈，关闭 core dump。有限批次没有覆盖任意 JSON、任意 ABI、其他目标或实际设备，也未建立全程序形式化证明。
