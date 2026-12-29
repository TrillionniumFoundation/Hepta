# 原生 HIA 渲染 primitive Core JSON 并组装

本目录为仓库的 `assembly_renderer.hepta` 增加标准输入输出入口，配合[支持显式借用选择的编译器](../borrowed/README.md)。Linux x86-64 上的构建和 42 份固定输入的重放无需 Python。宿主 shell 和系统工具负责文件传输、选择行、超时、摘要与字节比较。原始 HIA 渲染器读取 JSON，HIA 编译器检查汇编并生成机器产物。这里不更改发布默认值。

## 复现

从干净的 [12e3f4f](https://github.com/TrillionniumFoundation/Hepta/commit/12e3f4f69129d92593fc5a3c87b5bb4a3cd3e992) 根目录运行。S 为本目录，B 是已经完成的[借用入口构建](../borrowed/README.md)。N 和 R 为工作树外两个新目录。最后一条命令使用仓库的 Python 参考实现独立复核。

```bash
set -eu
bash "$S/rebuild.sh" "$B" examples/hia_bootstrap/assembly_renderer.hepta "$N"
bash "$S/replay.sh" "$N" . "$R"
python3 -IB "$S/check.py" "$N" "$R"
```

也可单独用 `"$N/render" < examples/hia_safe_core/read_byte.core.hepta` 查看汇编。渲染成功只说明得到文本。继续生成对象时，应明确指定入口与输出约定，并保留程序语义校验。重放脚本只处理[固定的输入和目标](plans.list)，依次核对原始文件、汇编和产物的字节摘要。计划第三列为选择请求，`-` 表示沿用程序自己的入口。重放目录保留每个文件的原文、汇编、实际请求和机器产物。不执行这些机器产物。

## 证据与边界

[构建脚本](rebuild.sh)固定输入并用两代 HIA 编译器分别组装[提取程序](body.hepta)，保留渲染器 50 字节标题之后的全部内容，在前面接入[新入口](entry.hia.inc)。两次生成的 167,781 字节源码和 222,897 字节可执行渲染器分别相同。入口保留原 v8 程序及函数语义，给原渲染器的工作区设置表示模式 0、14,336 个 JSON 节点以及 128 层深度的上限。输入最多 196,608 字节。最坏情况下记录、字符串和头部共占 999,488 字节，键表和深度栈也都适合原有缓冲区。超出限制、空结果或渲染失败时拒绝并且不输出。

[独立复核](check.py)仍对冻结的 56 份 JSON 原文分别运行原始 schema 校验，核对渲染前后的完整 Core 以及两条流程的机器结果。[记录](evidence.json)覆盖 7 份 v6、1 份 v7、33 份 v8 和 1 份 v9。27 份走普通入口，13 份显式选择标量入口，2 份显式选择借用入口。额外 9 份旧 schema 与 5 份复合输入在本模式下仍拒绝。

九项对照覆盖最大输入、越界、截断、重复键、未知字段、旧 v2、未声明入口块、返回值类型错误和未知指令。最后三项能生成汇编，但原始 Core 校验与后端分别拒绝。渲染器本身不具备完整的程序验证能力，以上结果只说明固定模式、输入和对照的行为。
