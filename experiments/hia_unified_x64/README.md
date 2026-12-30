# 一个 x86-64 后端汇编全部 441 对 HIA 语料

固定输入为 [13127fd](https://github.com/TrillionniumFoundation/Hepta/tree/13127fddfeb53bae9c595f2df8f5b1cc92237fd9) 的 441 份 v1 汇编文本以及逐份生成的 v2 简写。该提交另有 5 份已使用 v2 和 56 份 JSON 的 `.hepta` 文件，均不计入这 441 对。前一次[语法对照](../hia_v2_corpus)的 421 对可走 HIA 原生发码，另 20 对需要宿主后端。本次全部 882 次输入均走 HIA 前端和同一个 HIA x86-64 发码程序。双拼写在每个程序选定的调用约定内逐字节一致。[全量结果](result.json)以源码路径计数。

## 从一份种子重建

适用 Linux x86-64。请使用可信的干净检出和私有的可执行文件系统。准备 Bash、GNU 文件工具、sed、patch 和[核对过的 HIA 编译器种子](../hia_release_replay/README.md#reproduction)。SEED 是 G3 的 compiler 文件，SHA-256 为 `763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60`。不需要预先安装 G3 的 ELF 工具。

~~~sh
set -eu
umask 077
D=$(pwd)/experiments/hia_unified_x64
W=$(mktemp -d)
ROOT="$W/source"
git worktree add --detach "$ROOT" 13127fddfeb53bae9c595f2df8f5b1cc92237fd9
bash "$D/install.sh" "$ROOT" "$SEED" "$W/build"
BIN="$W/build/bin"
"$BIN/hia-x64" --describe
"$BIN/hia-x64" exec-wide < "$W/build/unified.hepta" | cmp - "$BIN/emit"
"$BIN/hia-x64" exports 1048576 count_lf,count_starts < "$ROOT/benchmarks/hia_source_scan/scan.hepta" > "$W/scan.o"
"$BIN/hia-x64" elf < "$ROOT/experiments/hia_portable_assembly/example.hepta" > "$W/shift.o"
~~~

安装器用 HIA 汇编源码及其[增量](unified.patch)重建命令。作者程序 [author.py](author.py) 是差异来源的独立核对步骤。装配过程和日常使用均无需 Python、LLVM、外部汇编器或外部链接器。调用方若要使用可重定位对象仍需链接。重建后的后端有 131 个函数和 1,613 个块，连续三代 667,277 字节的可执行文件完全相同。HIA 自举从可信种子开始，未消除种子、操作系统和硬件这些信任前提。

## 操作方选择的六种方式

| 参数 | 输入范围与输出 | 通过的对数 |
| --- | --- | ---: |
| flat | 默认三缓冲区调用约定，裸机器码 | 342 |
| exec-wide | selfhost_exec 程序，发出 Linux x86-64 可执行文件 | 75 |
| bounded-flat | 显式选择 HBR1 递归计量，裸机器码 | 3 |
| elf | 原文具备标量导出或对应目标声明，发出 ELF 对象 | 4 |
| exports 上限 名字列表 | 独立声明导出名及借用上限，发出 ELF 对象 | 13 |
| v6-elf | 通过受限 v6 校验、转换与复验，发出 ELF 对象 | 4 |

程序没有按路径选择实现或失败后自动改用宿主。语料驱动根据既有回执和公开导出约定明确选择参数，命令在发码后核对输出格式，拒绝时不发布部分产物。输入包含封装时须合计不超过 1 MiB。运行目录和工具需受信任且无并发写入者。只对可信的程序运行产物。

- [块参数扩展](../hia_a64_x86_replay)只为非入口块增加第 17、18 个 u64 或 bool。函数签名、调用、入口和资源参数限制保持不变。三个原先超限的工具已直接输出裸码。
- [显式借用导出](../hia_native_byte_exports)使用独立 HBE1 信封，保持原始模块源码。函数指针及缓冲区必须由调用方正确提供。两份纯标量程序也用独立清单。后端拒绝重复声明和非法的可写重叠。
- [Core v6 受限转换](../hia_v6_native_bridge)只处理规定的单一整数函数子集。原生验证后只改变版本字节，重验 Core，再经 HIA JSON 渲染器交给同一发码程序。
- [计量递归](../hia_wide_direct)只在显式选择时生效。该调用约定的栈预算仍然有限。

## 对照与证明范围

单侧产物总计 73,067,179 字节。相对原始回执，347 份完全相同，74 份可执行文件只在从零计的 244、387 两个偏移发生变化。启动映射从 3 MiB 变成 5 MiB，其中暂存区从 1 MiB 变成 3 MiB。第 75 份可执行文件之前已经用扩容编译器生成。此前用宿主发码的 20 份改与各自专用的 HIA 原生实验比对，全部一致。不同后端间未要求相同指令布局。

[整合控制](controls.json)复查跳转限制、v6 拒绝和模式不匹配。[原生调用](../hia_native_byte_exports/result.json)覆盖 13 份程序、38 个导出符号及 2,449 组成对调用。独立检查器验证了实物包装器的 29 个范围和 10 个重叠命题。它没有证明函数体、调用目标身份、任意指针存活或完整链接流程。[整数行为](../hia_v6_native_bridge/numeric.json)另核对了 133,292 次限定域内的实际调用。其余语料不因发码成功而自动获得运行或安全资格。

## 独立复验

复验还需要 Python 3.12、z3-solver 4.15.4.0、GNU ld 2.44、GCC 14 和 glibc。保留之前的工作目录。按[原语料的复验步骤](../hia_v2_corpus)生成 `paired.jsonl`，将其绝对路径置于 LEDGER。脚本在比对之前核对原始回执摘要。全量驱动只收集产物，不加载生成的程序。后面的成对调用与整数测试需要可信样本和可执行临时目录。

~~~sh
python3 -IB "$D/author.py" "$ROOT" | cmp - "$W/build/unified.hepta"
python3 -IB "$D/corpus.py" "$ROOT" "$BIN" "$LEDGER" > "$W/native-pairs.jsonl"
echo "271a1cdb2d21929b7ec883e59285c04a31fcaa6445ad9e3e4e2ac4227a848681  $W/native-pairs.jsonl" | sha256sum -c -
python3 -IB "$D/controls.py" "$ROOT" "$W/build" | cmp - "$D/controls.json"
python3 -IB "$D/../hia_native_byte_exports/check.py" "$ROOT" "$W/build" > "$W/abi.json"
cmp "$W/abi.json" "$D/abi.json"
python3 -IB "$D/../hia_v6_native_bridge/numeric.py" "$ROOT" "$BIN" | cmp - "$D/../hia_v6_native_bridge/numeric.json"
git worktree remove "$ROOT"
~~~

完整对照仍依赖独立的宿主语义检查、Python 驱动、外部求解器与测试链接器。此工具保持为可单独复验的开发版本，未更换默认安装或 MCP 服务。
