# 由调用方显式选择标量入口

这是独立的 Linux x86-64 原生 HIA 命令。它从标准输入读取一行 `exports(name1,name2)` 和紧随其后的完整汇编。成功时标准输出是含所选 System V 入口的 ELF64 可重定位对象。原始文件不用写入导出声明。例如在干净的基准仓库根目录运行以下命令。

```bash
set -eu
{ printf 'exports(ascii_digit,ascii_space)\n'
  cat examples/hia_bootstrap/components.hepta
} | "$Y/exports" > selected.o
```

调用方必须明确选择入口。这个请求头只属于新命令，未加入通用汇编语法。没有请求头时继续按[上级编译器](../blocks/README.md)的规则处理。已有导出声明和请求头不能同时使用。请求头和源文件共享原有容量限制。此命令没有链接、运行、安装或部署输出的功能。

## 对应关系与边界

[编译器源码生成器](author.hepta)以固定输入与四处接入片段生成新源码。[HIA 请求处理](request.hia.inc)复用原导出列表读取、标识符匹配、签名检查、标量包装和符号生成。请求只适用于 v1 或紧凑 v2 汇编中的 v8、v9 原始 Core。v2 展开器保留请求行后展开其余字节。HBR1 和标准输入输出执行模式不接受该组合。选择范围仍是 1 到 128 个已有的可导出函数。未选择的辅助函数可能留在对象内部。该操作没有删除未用函数。

[独立校验](check.py)从文本锚点重建四处变更并核对 Core。原有函数中仅 f0、expand0 改变，新增四个函数。新编译器有 161 个函数、2,020 个块和 9,647 条操作。源文件 exports.hepta 共 582,613 字节，可执行体共 791,530 字节，三代一致。可执行体 SHA-256 为 `bab5af193ece2920751fc218a53bf71419ac7dc0c0b797fb1a89c372dfb7b825`。

[执行记录](execution.json)包含 5 个原文汇编、5 个通过原 schema 渲染的 JSON。它们此前都需要在 Core 中显式补入导出元数据。10 个程序在两代命令中裸输入均保持退出码 2，旧命令也不识别新请求。新命令处理请求后与[已固定的显式方案](../residual/README.md)以及重新构造的元数据方案逐字节相同。检查包括源程序函数、目标符号、两种汇编写法和实际对象执行。共重放 952 次调用，包含 30 次预期的越界陷阱。额外 1,664 次覆盖单入口、双入口、逆序、v9 和 128 入口。16 项负例保持拒绝，包括未知名称、重复声明、资源签名、旧版本、模式冲突和 129 个入口。

[裸输入回归](coverage.json)独立统计 456 个汇编和 56 个 JSON。汇编 434 个输出相同、22 个共同拒绝。JSON 经宿主渲染后 27 个输出相同、15 个共同拒绝、14 个无法直接渲染。53 个历史方案、124 个 MCP 产物和 74 个拒绝对照均保持原结果。新请求的 10 个通过项不计入裸输入通过数。

## 重建与验证

使用干净的 [12e3f4f](https://github.com/TrillionniumFoundation/Hepta/commit/12e3f4f69129d92593fc5a3c87b5bb4a3cd3e992) 根目录。S 指向本目录，D 为[上级构建](../blocks/README.md)，Y 为工作树外尚不存在的目录。DELTA、PRODUCTS、W 同上级语料检查。HIA 构建使用 shell 和基础文件工具，独立检查另需 Python 3.12、仓库依赖与 GNU ld。

```bash
set -eu
ulimit -c 0
bash "$S/rebuild.sh" "$D" "$Y"
python3 -IB "$S/check.py" "$Y"
python3 -IB "$S/corpus.py" "$D/blocks" "$Y/exports" "$DELTA" "$PRODUCTS" "$W/selector"
```

构建还核对作者、上级编译器和 B3 的恢复结果。JSON 仍由宿主校验与渲染。有限的字节比对和执行用例没有证明通用等价或整条编译链的安全性。默认发行配置保持不变。
