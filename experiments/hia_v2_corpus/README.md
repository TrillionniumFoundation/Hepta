# HIA v2 在 441 份汇编源码上的对照

固定 [13127fd](https://github.com/TrillionniumFoundation/Hepta/tree/13127fddfeb53bae9c595f2df8f5b1cc92237fd9) 的 Linux x86-64 实验。该提交有 502 个 Git 跟踪的 `.hepta` 文件。选取全部 441 份以 `hia-asm.v1 ` 开头的文件，按路径计数，保留样例、生成代码和历史副本。其余 5 份已是 v2，56 份使用 JSON。见[整仓审计](../../docs/audit/HIA_20261229_ZH.md)。

建议新写程序优先用 v2 简写，继续保留 v1 作为交换文本。441 对程序通过宿主前端产生完全相同的规范 Core。UTF-8 源文本从 59,911,718 字节减至 50,475,973 字节，减少 15.75%。替换了 12,885 组重复的入口参数、468,311 个常量和 234,361 处直接调用。没有推断整数溢出语义、类型、权限、生命周期或副作用。测试未改写原文件，未测模型词元或执行速度。

## 如何解读结果

同一行的两种拼写使用相同的命令、调用约定和编译选项。每个文件只计入一个成功入口。记录原始路径、源文本长度、规范 Core、前端帧和产物摘要。没有装载或执行语料生成的机器码。

| 发码入口 | 两种拼写产生相同字节的文件数 | 验证范围 |
| --- | ---: | --- |
| G3 flat | 336 | 裸机器码 |
| G3 elf | 4 | ELF 可重定位对象 |
| G3 exec | 74 | 前两路都拒绝的 101 份再测可执行文件 |
| wide3 | 4 | 剩余 27 份使用 HIA v2 展开器和扩容后端 |
| HBR1 | 3 | 显式选择有界递归后端 |
| 宿主 emit_program_machine | 20 | 目标为 x86_64-unknown-linux-gnu，核对完整 ELF 对象和代码段 |

前三路共 414 份。独立的 HIA 简写展开器保留 v1 输入，在全部 437 份 Core v8/v9 上将 v2 恢复成逐行去除两端空白后相同的 v1 文本。它拒绝 4 份 Core v6 短写。扩容和有界递归组直接使用原生展开结果发码，编译这 7 对无需宿主重排文本。HBR1 计量递归调用。这里只比较同一执行策略下两种写法的产物。

合计 421 份通过 HIA 原生工具发码。余下 20 份经宿主库生成相同的机器码，14 份明确列出要导出的缓冲区函数和上限。测试驱动、独立 Core 对照及这最后 20 份仍使用 Python。某条路线的拒绝不代表语法无效。产物一致也不能取代源语义、装载后字节和实际调用的验证。

## 为何 11 份无法从原生前端读回 Core

[ARM 文本流水线的第一段](../hia_arm64_scalar_assembly)输入带八字节的目标行。原始 1 MiB 输出配置有 430 对成功，11 对因输出过长被拒绝。测试从自举汇编源码临时重建另一份编译器，使它为相同前端源码生成 2 MiB 输出包装器。内存映射增加 1 MiB，暂存区起点顺移，输入、暂存区容量和解析规则保持原样。脚本核对了两个工具的四处字节差异。默认发布程序保持不变。

这 11 对用扩容版都成功。帧长为 1,086,398 至 1,467,224 字节。扩容版本重放全部 441 对后，所有帧按拼写逐字节相同，解码后的 JSON 与宿主 Core 相等。430 份原有成功结果全部保持原字节。该入口只翻译文本到 Core，不能由此推断 ARM64 后端能编译所有样本。

[74 次边界检查](boundary.json)覆盖 25 个双前端控制样本，以及六个精确长度分别经过两种语法和两个前端。生成的合法输入保持在 1 MiB 内。每个输出容量都能接受上限减一和恰好到达上限的帧，上限加一拒绝且输出为空。超长输入、超长行、行数超限、无效 UTF-8、未知目标、非法语法和截断仍被拒绝。

## 复验

使用可信的 Linux x86-64 干净检出、Python 3.12、Bash、GNU 文件工具、awk、patch 及可执行的私有临时目录。固定提交必须已在本地 Git 历史中。按[冷重建步骤](../hia_release_replay/README.md#reproduction)准备独立审核过的 G3 可执行编译器种子。先将 SEED 设为其绝对路径。工具摘要会被核对。测试驱动依赖可信的源文件、工具和无其他写入者的私有目录。

~~~sh
set -eu
umask 077
here=$(pwd)/experiments/hia_v2_corpus
out=$(mktemp -d)
root="$out/source"
git worktree add --detach "$root" 13127fddfeb53bae9c595f2df8f5b1cc92237fd9
bash "$root/experiments/hia_portable_assembly/install.sh" "$SEED" "$out/build"
bash "$root/experiments/hia_wide_direct/native.sh" "$root" "$SEED" "$out/wide"
python3 -IB "$here/boundary.py" "$root" "$out/build" "$out/wide" --scratch "$out" > "$out/boundary.json"
python3 -IB "$here/replay.py" "$root" "$out/build" "$out/wide" --scratch "$out" --jobs 4 > "$out/paired.jsonl"
python3 -IB "$here/sweep.py" "$root" "$out/build" "$out/wide" --scratch "$out" --jobs 3 < "$out/paired.jsonl" > "$out/sweep.json"
(cd "$out" && sha256sum -c "$here/results.sha256")
git worktree remove "$root"
~~~

只有命令成功退出、441 条记录齐全且摘要相符，才算复验通过。保留输出目录供逐项复查。本实验不会重试生产请求、安装软件或改变运行时选择。
