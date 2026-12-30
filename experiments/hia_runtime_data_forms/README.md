# JSON 诊断、数值格式化和内存历史

以 [hepta-runtime 27536d0](https://github.com/TrillionniumFoundation/hepta-runtime/tree/27536d056f1e61517b6e3a02358461c034c149f6) 的 791 项固定台账和[前批 512 条待补记录](../hia_runtime_batch_text/remaining.jsonl) 为起点。选择同一 ABI 下能以纯文本和数组串接的程序。输入、数字、标签和消息均为固定测试向量。没有读取实际报错、主机记录或用户数据。

## 链路和范围

| 台账下标 | 原始模块 | 正例调用 | 验收内容 |
|---|---|---:|---|
| 542 | serde_error | 5 | 带指数的小数、空白、中文、转义和嵌套 JSON。另有十种错误及一次截断 |
| 606 | view_error | 7 | 从固定数字格式化英文文本，含两条表外值 |
| 644、653 | structured_error | 各 18 | 两个不同原件路径分别用 HBRDS001、HMDSR001。比较十条诊断、中文多行和七个数字的完整输出 |
| 368 | history | 29 | 内存中按键保存与弹出、单键上限、跨键字节预算、零预算、未命中、冻结和重置 |

[参考计算](samples.py) 用 Python 标准 JSON 解析器区分固定输入的成功与失败，从其字符位置换算 UTF-8 字节列。三个 EOF 用例以最后消费的字节定位。诊断类型和措辞按固定用例明确给出。数字表为少量固定英文常量，运行时仅按整数分类和拼接。表外 700 和 4095 检查十进制格式。所有计算在内存中完成。

[实测驱动](compare.py) 将 542 对十种语法错误返回的实际消息逐条交给 644、653。格式化结果和 606 的两条文本进入 368。历史模块在同一键下连续压入 12 条，保留最近 10 条并逆序弹出。另用不同键的值观察总字节上限。控制状态、未命中和拒绝单列，不作为新正例。历史的参考模型用两张独立的列表记录现存条目和到达顺序，逐步重建每次完整 8,192 字节工作区，并与实测状态核对。该链路是为测试组合的内存调用序列。

每个路径两次重建，确认 Core 和机器码一致，并与原始台账核对。两轮完整重放的 [events.jsonl](events.jsonl) 逐字节一致。每轮 VM 和 Linux x86-64 原生对照 100 次，其中 77 次成功、18 次拒绝、5 次控制。完整比较 u32、输出和工作区共 17,953,168 字节。每次 VM 限 300 万步，实测最高 200,917 步。[汇总](summary.json) 只覆盖所列输入。没有验证所有输入、主机业务或通用内存安全。

## 去重

四份不同源码、四种不同产物、五个实际核验路径。644 与 653 是同摘要的历史副本，分别保留路径，不外推到未测路径。全部路径都属于前批 512 条，且其同源记录没有在早期基线获得计数。沿用[累计脚本](../hia_runtime_batch_text/receipt_ledger.py)复算，五批正例共 160 条路径、118 份不同源码和 117 个不同产物。未合并其他并行工作。见[逐批统计](inventory.json)和[剩余 507 条](remaining.jsonl)。

## 离线复验

使用 Python 3.12。LEDGER 是冻结的原始台账，D 是本目录。C、E、G、Q 分别指向 hia_runtime_business_examples、hia_runtime_text_entries、hia_runtime_array_entries、hia_runtime_batch_text。T 为私有临时目录，输出放在同级路径。

```text
python3.12 -IB "$D/review.py" --ledger "$LEDGER" --prior "$Q/remaining.jsonl" \
  --records "$D/events.jsonl" > "$T.summary.json"
cmp "$T.summary.json" "$D/summary.json"
python3.12 -IB "$D/test_forms.py" --ledger "$LEDGER" --prior "$Q/remaining.jsonl"
python3.12 -IB "$Q/receipt_ledger.py" --ledger "$LEDGER" --base "$C/remaining.jsonl" \
  --business "$C/events.jsonl" --text "$E/events.jsonl" --array "$G/events.jsonl" \
  --batch 488a155fba35f48d4858465a9248ba6573222f6e6b3dddbf5e480e2107973466 "$Q/events.jsonl" \
  --batch 073dffb368e26faefd010721e4e7338bf5e183df408d2ed29c59edee1ba74d09 "$D/events.jsonl" > "$T.remaining.jsonl"
cmp "$T.remaining.jsonl" "$D/remaining.jsonl"
```

附加 --summary 可复算 inventory.json。重复追加本批或调换最后两批的顺序均得到相同剩余记录。[复核程序](review.py) 重建每次请求和完整预期输出，按顺序复核 368 的 38 个状态和全部回读摘要。其他模块的工作区只保留摘要，复核完整字节须重放。

## 完整重放

使用[前批运行说明](../hia_runtime_entry_batch/README.md)中的可信 Linux x86-64 环境、H、R、W、F、SEED、LEDGER。H 是 Hepta 91abfa71，R 是上述 Runtime 的原始路径集。F、B 分别为 hia_runtime_entries 和 hia_runtime_entry_batch。T 为支持执行的新私有空目录。

```text
python3.12 -IB "$D/compare.py" --root "$H" --runtime "$R" --ledger "$LEDGER" \
  --compiler "$SEED" --dispatch "$W/hia-linux-x86_64/hia" --scratch "$T" \
  --first "$F" --second "$B" --base "$C" --prior "$Q/remaining.jsonl" > "$T.events.jsonl"
cmp "$T.events.jsonl" "$D/events.jsonl"
```
