# HIA 汇编器直接汇编自己的源码

在 Linux x86-64 的实验入口，汇编器可以读取自身完整的 HIA 文本，进行解析、Core 准入和渲染，再直接发射下一代机器码。每次自编译只启动一个 HIA ELF，标准输入是源码，标准输出是新 ELF。先前 [Core 入口](../checked/README.md)负责产生第一代。后续两代均从 HIA 文本重建。

[独立检查](check.py)核对源程序、实际 Core、全部函数体、原生发射结果和冷启动来源。[实测结果](evidence.json)涵盖两个汇编器目标和一份大程序。

| 构建目标 | 源码字节 | 函数 | 块 | 操作 | 机器字节 |
|---|---:|---:|---:|---:|---:|
| 普通输出命令 | 1,284,986 | 284 | 4,403 | 20,101 | 1,677,074 |
| 扩容输出命令 | 1,285,072 | 284 | 4,403 | 20,103 | 1,677,085 |
| 多函数处理程序 | 2,038,791 | 745 | 7,683 | 33,136 | 2,505,016 |

扩容命令能生成与自身完全相同的文件，也能生成普通命令。普通命令生成先前的多函数处理程序。两个命令的输出缓冲配置不同，不能互换二者的期望摘要。原始核验规则仍拒绝这三份大程序。

## 从已有 Core 工具继续重建

在干净的 [12e3f4f](https://github.com/TrillionniumFoundation/Hepta/commit/12e3f4f69129d92593fc5a3c87b5bb4a3cd3e992) 根目录，S 指本目录，B 和 W 分别是 checked 与 whole 构建目录，O 是工作树之外的新目录。P 为带项目依赖的 Python 3.12。COLD 与 SHA 取自同一冷启动。独立检查器还读取前一阶段的 cases.py、whole/check.py 和 checked/check.py。

```bash
set -euo pipefail
ulimit -c 0
bash "$S/rebuild.sh" "$B" "$W" . "$O"
"$P" -IB "$S/check.py" "$O" "$S/.." "$COLD" "$SHA" > "$O/evidence.json"
env -i PATH= "$O/second/wide" < "$O/wide.hepta" > "$O/next"
cmp "$O/next" "$O/second/wide"
env -i PATH= "$O/second/compiler" < "$O/whole.hepta" > "$O/application"
cmp "$O/application" "$W/direct"
```

## 适用范围

仅大容量 v1/v9 路径采用提高后的限制。限制分别测试，包括 8 MiB 源码、65,536 行、16,384 字节行长和 768 个函数。它们不构成所有组合均可处理的承诺。旧版输入、未结束的借用、重复定义、截断、缺失依赖与空输入另有对照。语言覆盖、机器码精化、平台发布和可信种子仍需独立判断。本目录不替换公开产品入口。

## 从单个种子完整重建

在本提交的仓库根目录执行。需要 Linux x86-64、Bash、GNU coreutils 和各阶段脚本使用的常规文本工具。SEED 指向已独立取得的 standalone 种子文件，脚本先核对摘要才运行。W 由以下命令创建，位于工作树之外。构建过程不修改工作树。

```bash
set -euo pipefail
umask 077
D=examples/hia_selfhost_capacity
W=$(mktemp -d)
OUT=$W/build
bash "$D/checked/bootstrap.sh" "$SEED" "$OUT" > "$W/log"
cmp "$D/checked/bootstrap.log" "$W/log"
env -i PATH= "$OUT/source/second/wide" < "$OUT/source/wide.hepta" > "$W/next"
cmp "$W/next" "$OUT/source/second/wide"
```

[重建脚本](../checked/bootstrap.sh)串联 25 个阶段，逐项核对[输出摘要](../checked/bootstrap.log)。每个阶段的完整输出留在构建目录的 logs 下。汇编器输入通过脚本从仓库中的 HIA 片段组装。最后一次往返直接给可执行文件送入同一份完整文本，无需再拼装片段。

本次采用的种子也由 hepta-runtime 中的 [JavaScript 解释器](https://github.com/TrillionniumFoundation/hepta-runtime/blob/9eab11a/tests/check_hia_source_execution.mjs)在 Node.js 22.23.3 上独立生成，并与此前冷启动产生的文件逐字节比对。在该 runtime 检出根目录，HEPTA 指向 [7d96c9e](https://github.com/TrillionniumFoundation/Hepta/commit/7d96c9e54585fd892b5c29338acd584831f9af23) 的干净检出，TMP 指向工作树外私有目录，seed 子目录须尚不存在。

```bash
node tests/check_hia_source_execution.mjs "$HEPTA" seed "$TMP/seed"
SEED=$TMP/seed/compiler
```

两条产生种子的路径一致，仍需信任输入、系统工具、解释器和机器执行环境。脚本验证相同输入重建出相同字节。机器码与源语义等价需要单独证明。
