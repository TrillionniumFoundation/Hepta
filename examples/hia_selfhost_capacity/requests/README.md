# 经过 Core 检查的显式入口请求

这个 Linux x86-64 实验把[完整汇编器](../assembler/README.md)的语法和 Core 检查与[借用入口后端](../borrowed/README.md)接在一起。调用方可以保留原文件，通过单独一行选择标量导出或借用入口。下面的例子从同一份源码生成两个可重定位对象。命令只写出对象，不链接或执行。

```bash
set -euo pipefail
for entry in count_lf count_starts; do
    { printf 'bufread(%s)\n' "$entry"; cat benchmarks/hia_source_scan/scan.hepta; } |
        env -i PATH= "$R/second/compiler" > "$entry.o"
done
```

`exports(a,b)` 选择标量导出。`bufread`、`bufpair`、`bufseed`、`bufat64`、`bufedit` 和 `bufword` 需要[原调用约定](../borrowed/README.md)规定的签名、版本和效果。请求头必须单独占一行，不能覆盖已有的导出声明。外部调用者仍须确保传入缓冲区的地址、长度、存活期和互斥关系有效。这个入口不接收 HBR1 标记。

## 实现边界

[HIA 入口](entry.hia.inc)记录待选请求头的长度和原字节，将正文交给完整汇编器。检查通过后，它把原头部接到受检 Core 重新渲染出的文本上。机器码后端在解析时核对真实目标函数和调用约定。未选择入口时，已有模块仍按自身声明处理。返回 2 或 3 表示拒绝，标准输出为空。

显式选择路径的请求和重建后的文本各限 1 MiB。后端以 1 MiB 暂存区接收机器产物。16 MiB 私有工作区的前 3 MiB 供该后端使用，偏移 14 MiB 起的 1 MiB 暂存选择行，偏移 15 MiB 处的 8 字节记录模式和长度。无选择的输入若大于 1 MiB，或解析得到超过 192 个函数、3,072 个块或 16,384 条操作，会直接选择原大程序后端。两条路径在发射前确定，失败后不重试其他后端。完整汇编器的版本门、容量和调用图等约束仍适用。

[构建](rebuild.sh)用既有 HIA 作者和片段重建借用后端源码。[组合作者](join.hepta)从两个根函数 `f0`、`module_start` 保留可达的 151 个函数，接入[容量选择](route.hia.inc)，把已经通过检查的最终调用交给 `g0`。两份完整源码均有 438 个可达函数和 6,064 个块。

| 命令 | 源码字节 | 操作 | 机器映像 SHA-256 |
| --- | ---: | ---: | --- |
| compiler | 1,803,187 | 28,975 | `a49088eea26bf418875932a3e25ed1085d860d9d1f26beca1cf4ac95e5680223` |
| wide | 1,803,273 | 28,977 | `cab5496d14a2746c951537bfbc2dc83d824201f9406dcdfbc2a3b50d1c68b3fe` |

通常用 `compiler`。两者在小程序路径上都保留原借用后端的普通命令行封装。大程序路径上，`wide` 为生成的 selfhost_exec 工具保留 8 MiB 输入、8 MiB 输出和 16 MiB 工作区，用于重建两份完整源码。种子与连续两代映像逐字节相同，且能回编上代汇编器、借用后端、B3 和 745 函数应用。

## 重建及独立核验

在干净的 [12e3f4f](https://github.com/TrillionniumFoundation/Hepta/commit/12e3f4f69129d92593fc5a3c87b5bb4a3cd3e992) 源码根执行。S 指向本目录，A 是已核验的上代 assembler 构建目录。P 是 [63dedc1](https://github.com/TrillionniumFoundation/Hepta/commit/63dedc1fc604fa67689e3f9a2f886557629d824b) 中的 examples/hia_selfhost_capacity，D 是同一版本的 experiments/hia_a64_assembler。R 是工作树外尚不存在的新目录。COLD 与 SHA 是经过核对的冻结根冷报告及其外部摘要。

```bash
set -euo pipefail
bash "$S/rebuild.sh" "$A" "$P" . "$R"
python3 -IB "$S/check.py" "$R" "$P" "$COLD" "$SHA"
python3 -IB "$S/corpus.py" "$R" "$P" "$D"
```

原生构建使用 shell、基础系统工具及 HIA 命令。独立核验另需 Python 和仓库依赖。[检查器](check.py)复原调用关系和两处接入，逐函数检查签名、分支、资源及借用，并比较两代输出。[语料对照](corpus.py)比较冻结根的 510 份输入与两份增量，仍用宿主渲染能直接表示的 JSON。两份工具源码都超过公开文档的预算。这里保留公开拒绝，未授予发布资格，也没有给出机器码精化的全输入证明。

[两代独立核验记录](evidence.json) · [512 份语料与 74 个拒绝对照](corpus.json)
