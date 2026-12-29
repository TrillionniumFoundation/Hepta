# 保留声明版本的 v6 和 v7 原生读取

这个单独的 Linux x86-64 编译器继承[显式标量入口](../exports/README.md)，增加 HIA 汇编 v1 和紧凑 v2 对 primitive Core v6、v7 的直接读取。v8 和 v9 继续使用原有操作集。运行时选用新命令 legacy，发行版的命令和默认配置不变。

```bash
set -eu
"$L/legacy" < benchmarks/hia_upstream_factorial/floor_reference.hepta > floor.o
```

## 结果与范围

[语料回归](coverage.json)覆盖原快照和两个增量。456 份汇编中，434 个结果保持一致，4 个 v6 原文从退出码 2 变为生成预期 ELF，18 个仍拒绝。56 份 JSON 中，27 个经原配置渲染后通过，15 个渲染后仍拒绝，14 个仍在渲染范围外。逐项记录输入摘要、退出码和对象摘要。仅将四个新增结果替回原拒绝，得到的完整记录摘要与[上一版](../exports/coverage.json)相同。旧方案 53 项、MCP 产物 124 个和拒绝对照 74 个均保留原结果。

[执行核对](execution.json)对上面四份 v6 汇编原文和另外八份按原版本渲染的 v6、v7 JSON 执行 32,977 次，包括一次预期的越界陷阱。八份 JSON 需要单独提供标量入口列表。全部对象与[历史显式迁移](../residual/README.md)的对象逐字节相同。四份原文的导出已经声明，八份额外输入的函数、作用、签名和版本在添加导出元数据前后完全相同。渲染 JSON 与执行对照依赖宿主。命令只接受汇编字节。

上版的 10 份显式请求保持同一对象。连同新通过的八份显式请求，合计另有 5 份汇编和 13 份渲染 JSON 可以显式导出，均未计入裸输入通过数。上版的 16 个请求负例中，两个仅因版本而拒绝的合法 v6、v7 请求现按设计通过，其余 14 个仍拒绝。原版工具对这两个请求照旧拒绝。

## 具体门槛

[五处接入](author.hepta)只修改旧函数 f0、f6、f10、f103 和 expand2，并增加[三个 HIA 辅助函数](schema.hia.inc)。读取完整的 20 字节 schema 标记后才记录实际版本。v6 不能使用 chain 类型和六条递归链操作。只有 v8 起允许声明 return_loans。四条固定宽度内存操作继续要求 v9。标识符可以取名 chain 或 return_loans，判断发生在真实语法位置。HBR1 继续限制在原版本范围。

[版本矩阵](check.py)的 48 组中 29 组通过，19 组拒绝。它覆盖链类型、返回借用、空来源元数据、四条固定宽度内存指令、普通入口和 HBR1。另测 10 种不支持的版本拼写和 v7 递归链程序的错误降版。v1 到 v5 primitive Core、复合类型及未知版本未纳入此配置。

[局部符号校验](verify_versions.py)从具名函数和赋值定位五处接入，独立还原预期源码并比较 Core。假设读取的词法字段、工作区访问、固定长度匹配、错误标志和消耗已验证标记的操作按接口工作，使用实际 HIA 中的常量和分支条件建模。[记录](versions.json)包含完整标记、版本写入、递归链指令、链类型和返回借用声明的五条差异查询，均无解，两个版本的正例均有解。该检查未证明完整分词器、前端、所有权校验器或机器码生成的正确性。

## 重建与复现

在干净的 [12e3f4f](https://github.com/TrillionniumFoundation/Hepta/commit/12e3f4f69129d92593fc5a3c87b5bb4a3cd3e992) 根目录运行。S 指向本目录，Y 指向[显式标量入口构建](../exports/README.md)，L 是工作树外的新目录。DELTA、PRODUCTS、W 与上级语料检查相同。构建使用 HIA、shell 和基础文件工具。独立测试另需 Python 3.12、仓库依赖、GNU ld 和 Z3。

```bash
set -eu
ulimit -c 0
bash "$S/rebuild.sh" "$Y" "$L"
python3 -IB "$S/verify_versions.py" "$L"
python3 -IB "$S/check.py" "$L"
python3 -IB "$S/corpus.py" "$L/legacy" "$DELTA" "$PRODUCTS" "$W/selector"
```

legacy.hepta 共 586,366 字节，有 164 个函数、2,030 个块和 9,707 条操作。legacy 共 794,941 字节，三代 SHA-256 一致，均为 `a81d0766e4f47f09f5378ae19208d21871a9da70e61c0ea18a45add2644a3caa`。重建还会核对上级命令、源码生成器和 B3。
