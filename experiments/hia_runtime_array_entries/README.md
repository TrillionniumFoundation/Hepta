# 内存中的文本差分、缓存和正则数组验证

基于 [hepta-runtime 27536d0](https://github.com/TrillionniumFoundation/hepta-runtime/tree/27536d056f1e61517b6e3a02358461c034c149f6) 的原始 HIA 文件。程序只处理内存里的字节和整数，使用固定的 Linux x86-64 离线对照环境。未连接运行中的服务，未加载用户输入。

## 去重和覆盖

先按台账核验 [126 条业务样例](../hia_runtime_business_examples/events.jsonl) 与 [18 条文本样例](../hia_runtime_text_entries/events.jsonl) 的来源。下标、路径、源码摘要、原生产物摘要这四个集合的交集均为空。合计 144 个路径、105 份不同源码、104 个不同产物。此处完整计入文本批的 18 条，未把其他并行工作当作基线。

从业务样例剩余的 541 条中扣除 18 条文本样例后，仍有 523 条。此处再补 7 条、7 份不同源码，得到 [516 条待补清单](remaining.jsonl)。三批合计 151 个路径、112 份不同源码、111 个不同产物。本批只核对所选计算，待补清单也包括本批范围之外的其他业务。Unicode 表生成器 500 之前已有正例，仅作共享依赖。

| 下标 | 程序 | 新正例 | 独立判据 |
| --- | --- | ---: | --- |
| 319 | delta | 16 | 用序列对齐重建保留、增删和替换索引，计算显示文本、CRLF 归一及按行切片 |
| 603 | view_cache | 12 | 有序映射模型，逐次核对完整状态数组。包括命中、未命中、更新、移除、清空 |
| 499 | regex_unicode | 22 | 11 个标量的分类和单字符折叠同类，含 Kelvin 符号、希腊语 sigma 及汉字 |
| 497 | regex_syntax | 9 | 独立构造带 UTF-8 字节坐标的语法树，补齐此前只走到表请求的入口 |
| 492 | regex_hir | 9 | 从同一模式独立构造简化表示，检查字面量拼接及相邻分支合并 |
| 495 | regex_nfa | 9 | 解码实际输出的状态、分支及区间表，分别核验整串匹配和子串搜索 |
| 494 | regex_match | 90 | 每个模式在 10 个输入上与 Python 的正则搜索布尔结果对照 |

每次重放共 167 个正例、7 个拒绝、4 个内部取表步骤和 1 个共享表生成步骤。所有调用合计比较 216,707,759 字节，含 u32 返回值、完整输出及完整工作区。对每个入口先分别汇编同一原文两次，核对规范化 Core、机器码、台账摘要及 ABI。全部 8 个入口共 16 次汇编。未把重复构建、取表步骤或依赖计作新的业务覆盖。

## 如何获得正则结果

[执行器](paired.py) 在固定的原生表生成器上重建 171,683 字节的 Unicode 表。其 SHA-256 应为 `2f88dcfcd1f679869d98b1ef9aa6569da5a351505905d3e2cd2d805d36182ff0`。四个使用方先提出相同的内部取表请求，确认请求字节与工作区完全相符后才按既定格式写入表和完成字数。第二次起沿用各自上次的工作区。表来自真实配对调用。测试中没有其他请求处理器。

九个固定模式为 `a`、`cat`、`红X`、`é`、`[a-f]`、`[0-9]`、`a|b`、`a+`、`b?`。语法树实际进入 492，简化结果实际进入 495，输出的 NFA 记录作为数据送给 494。每个环节的字节同时与宿主 VM 核对。90 个布尔结果包含 30 个命中和 60 个未命中，含可匹配空串的模式。每个新入口另有一个截短输入拒绝。

[模式判据](patterns.py) 仅为这九个固定表达式给出独立语义。按字节解析 HRGNFA01 格式，把捕获标记当作空转移。将它的状态集合与独立判据的状态集合配对，从整串入口及搜索入口出发，分别遍历可达状态对的全部 256 种字节转移。搜索模式中，已匹配的前缀使后续输入的存在性结论固定。两侧的接受状态必须一致，循环通过已访问状态对收敛。此判据覆盖模型中的所有有限字节串，仅限这九个自动机的布尔识别。真实匹配器另做 90 个固定输入的差分。没有证明其全部实现、捕获位置、任意模式、机器码或内存安全。

[向量判据](vectors.py) 对固定的无歧义序列计算编辑脚本，仅涵盖至多一处变更。Unicode 简单折叠的对照仅用于这些选定标量，在这些标量上选用 Python 单标量 casefold 同类集合。缓存只核对内存数组，未访问任何实际文本文件。

## 复验

使用 [前批运行说明](../hia_runtime_entry_batch/README.md) 中的可信 Linux x86-64 环境、H、R、W、F、SEED、LEDGER。H 为 Hepta 91abfa71，R 为上述 Runtime 原文路径集。F、B、C、E 分别指向 hia_runtime_entries、hia_runtime_entry_batch、hia_runtime_business_examples、hia_runtime_text_entries。D 是本目录，T 是支持执行的私有空目录。Python 3.12 的每次标准 VM 调用限 300 万步，表生成器及四个入口的首次解表限 4,000 万步。实测单次最高 33,231,166 步。沿用既有受限原生适配器，未改默认预算或生产配置。

```bash
python3.12 -IB "$D/paired.py" --root "$H" --runtime "$R" --ledger "$LEDGER" \
  --scratch "$T" --compiler "$SEED" --dispatch "$W/hia-linux-x86_64/hia" \
  --first "$F" --second "$B" --base "$C" --text "$E" > "$T.events.jsonl"
cmp "$T.events.jsonl" "$D/events.jsonl"
python3.12 -IB "$D/review.py" --base "$C" --text "$E" --ledger "$LEDGER" \
  --records "$T.events.jsonl" > "$T.summary.json"
cmp "$T.summary.json" "$D/summary.json"
python3.12 -IB "$D/review.py" --base "$C" --text "$E" --ledger "$LEDGER" \
  --records "$T.events.jsonl" --remaining > "$T.remaining.jsonl"
cmp "$T.remaining.jsonl" "$D/remaining.jsonl"
python3.12 -IB "$D/test_arrays.py"
```

只检查已有证据时，可让 [复核脚本](review.py) 的 --records 指向 [events.jsonl](events.jsonl)。使用 --new-only 可只输出新增七条路径。脚本重算输入、预期输出、缓存状态、状态传递摘要及全部已保存的自动机语义。其他工作区和 500 的表只保留摘要，完整字节比对必须重放。详见 [汇总](summary.json)。
