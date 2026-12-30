# Runtime 离线纯文本正例

本批针对 [hepta-runtime 27536d0](https://github.com/TrillionniumFoundation/hepta-runtime/tree/27536d056f1e61517b6e3a02358461c034c149f6) 的固定文本例程。采用 [前批业务样例](../hia_runtime_business_examples/README.md) 的 541 条待补清单作为基线。其中 18 条在该清单中只有控制对照。本批给每条路径至少两个不同的有效输入，并保留至少一个拒绝对照。

## 计数和边界

- 合并统计优先取 12 条主记录，11 份不同源码，62 个正例，12 个拒绝。其余 6 条为补充记录，另批也覆盖这些路径，合并时须按下标和来源去重。
- 全部 18 条包含 14 份不同源码，92 个正例，28 个拒绝，9 次将上游输出传给下游。120 次 VM 与 Linux x86-64 原生调用逐字节相符，比较共 8,356,320 字节。每个例子的第一次 VM 预检不计为第二个正例。
- 这里衡量的是纯文本及编码在固定输入下的行为。文本标记 `notes` 仅用于 JSON 字段和字节长度校验。没有读写所描述的文件，没有调用外部编辑服务。正则诊断验证已有诊断码的排版，不涵盖匹配器。未测平台、任意输入的等价性和生产可用性仍无结论。

| 下标 | 直接检查的语义 |
| --- | --- |
| 262、268 | 一项编辑的插入、替换、收缩、删除。独立计算变更前后行号、展示文本、行数差和两个格式的状态字段 |
| 267、767 | 按规范字段顺序解码批编辑 JSON，分别有无原文。核对 UTF-8、端点、行表和嵌套计划。两份源码的摘要不同 |
| 329、775 | 保留或规范化 CRLF、插行、按字节范围替换中文、组合操作和提取后的回填。775 为历史副本 |
| 345、347 | 文本末尾换行计数、提取行、带行标的 UTF-8 行表和精确定位 |
| 599、600 | 唯一匹配、多次匹配、非 ASCII 字节偏移和长度变化。用替换后的行内容重算展示标记 |
| 613、614 | 诊断行及指示符、UTF-8 全文和局部行号展示 |
| 394、777、395、778 | 补充两版行端点、多字节空白、大小写、负数和上下界裁剪 |
| 647、654 | 补充 UTF-8 有效及错误输入。与 Python 严格解码器的错误区间、原因及诊断全文对照 |

[独立判据](cases.py) 明确给出请求、期望状态、输出及各字段位置。格式常量依据目标程序接口，预期字节由 Python 字符串和行表操作计算。行标使用公开的 8 位折叠 FNV-1a 展示约定。262、267、767 返回 64 字节头部长度，后接有效载荷。核对范围包含整段载荷以及未用空间的零填充。诊断 613 的合法输入是格式化请求，UTF-8 诊断 647、654 收到的无效文本一律列为拒绝。

[执行器](text_entries.py) 检查固定台账、复用已有受限适配器，仅调用核对过摘要和 ABI 的固定原件。每次先独立比较 VM 返回值和 4,096 字节输出，符合后再用既有执行器比较 VM 与原生的 u32、完整输出和 65,536 字节工作区。每次 VM 限 300 万步，实测最高 179,886 步。345 的输出实际进入 347、329、775，599 的输出实际进入 600。前置结果与独立拼装的下游请求相符才继续。未加入新的运行器或自动回退。

## 复验

使用 [前批运行说明](../hia_runtime_entry_batch/README.md) 中的 Linux x86-64 环境、H、R、W、F、SEED、LEDGER。H 为可信 Hepta 91abfa71 源树，R 为上述原版的完整 .hepta 路径集。F、B、C 分别指向 hia_runtime_entries、hia_runtime_entry_batch 和 hia_runtime_business_examples，D 指向本目录。T 是新建的私有空目录，支持执行。固定版本 Python 3.12。下列步骤将输出保存到 T 的外部同级位置。

```bash
python3.12 -IB "$D/text_entries.py" --root "$H" --runtime "$R" --ledger "$LEDGER" \
  --scratch "$T" --compiler "$SEED" --dispatch "$W/hia-linux-x86_64/hia" \
  --first "$F" --second "$B" --base "$C" > "$T.events.jsonl"
cmp "$T.events.jsonl" "$D/events.jsonl"
python3.12 -IB "$D/review.py" --prior "$C/remaining.jsonl" --ledger "$LEDGER" \
  --records "$T.events.jsonl" > "$T.summary.json"
cmp "$T.summary.json" "$D/summary.json"
python3.12 -IB "$D/test_entries.py"
```

单独核对归档可把 --records 指向本目录的 [events.jsonl](events.jsonl)。增加 --primary 可只打印 12 条主记录。该步骤根据固定台账、输入、状态及完整输出重算摘要，工作区仅保留摘要，若要确认工作区必须实际重放。[汇总](summary.json) 不对其他批次并行新增的覆盖量作推断。
