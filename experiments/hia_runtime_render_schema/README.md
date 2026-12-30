# 内存中的 JSON 文本与两版结果结构

固定 hepta-runtime 27536d056f1e61517b6e3a02358461c034c149f6。使用 [filesystem_render](https://github.com/TrillionniumFoundation/hepta-runtime/blob/27536d056f1e61517b6e3a02358461c034c149f6/hia/native/filesystem_render.hepta) 给出的 7 份 JSON 正文，离线核对两个原始输出结构检查器。名称、描述和 URI 均为合成字符串，没有对它们所指对象执行任何操作。测试从 HIA 函数的字节缓冲区开始和结束，不调用真实工具。

## 边界与判据

[当前目录](https://github.com/TrillionniumFoundation/hepta-runtime/blob/27536d056f1e61517b6e3a02358461c034c149f6/hia/authoring/public_hia_service_current/docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json) 和 [历史目录](https://github.com/TrillionniumFoundation/hepta-runtime/blob/27536d056f1e61517b6e3a02358461c034c149f6/hia/authoring/public_hia_service_upstream/docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json) 的第 3 个工具均为 hia_read，其 outputSchema 在两个版本中相同。33 和 97 的 HIA 原文各自绑定不同的目录摘要。测试只覆盖 completed 分支，两个版本分别在工作区写入自己的角色号和固定摘要。[参考模型](samples.py) 独立检查字段集合、必填项、类型、大小、枚举和格式。构造测试数据时按实际字节计算内容摘要。结构检查本身不保证正文与摘要相符，也不表示外部对象存在。

| 组 | 通过 | 拒绝 | 实测内容 |
|---|---:|---:|---|
| 364 | 7 | 1 | 三种纯格式化模板、普通和转义字符、多字节字符、截短帧 |
| 33 | 15 | 6 | 七份正文各用 UTF-8 与 Base64 表达，再加 256 个字节值 |
| 97 | 15 | 6 | 同一组字节输入，使用历史结构与历史摘要 |

两版结构检查器都验证数字内容、未列编码、数字游标、空游标、额外字段和缺失字段的拒绝结果。原始 ABI 接受时返回 0，拒绝时返回 1，缓冲区只供解析器暂存。格式化模块返回 32 字节头，正文长度取自头中的字段。VM 与 Linux x86-64 原生逐字节比较完整输出区、工作区和返回字。

两轮重放在各自独立的临时目录中生成相同事件。每轮 6 次构建、50 次调用、6030024 字节对照。按路径、原文和映像摘要排重，累计剩余从 483 降到 480。

## 离线复验

使用 Python 3.12。LEDGER 是冻结的原始台账，D 是本目录。C、E、G、Q、V、X、Y、Z、A、J 分别指向 hia_runtime_business_examples、hia_runtime_text_entries、hia_runtime_array_entries、hia_runtime_batch_text、hia_runtime_data_forms、hia_runtime_vectors、hia_bellman_input、hia_runtime_memory_io、hia_runtime_multi_read、hia_runtime_view_frames。T 为私有临时目录，输出放在同级路径。

```text
python3.12 -IB "$D/review.py" --ledger "$LEDGER" --prior "$J/remaining.jsonl" \
  --records "$D/events.jsonl" > "$T.summary.json"
cmp "$T.summary.json" "$D/summary.json"
python3.12 -IB "$D/test_schema.py" --ledger "$LEDGER" --prior "$J/remaining.jsonl"
python3.12 -IB "$Q/receipt_ledger.py" --ledger "$LEDGER" --base "$C/remaining.jsonl" \
  --business "$C/events.jsonl" --text "$E/events.jsonl" --array "$G/events.jsonl" \
  --batch 488a155fba35f48d4858465a9248ba6573222f6e6b3dddbf5e480e2107973466 "$Q/events.jsonl" \
  --batch 073dffb368e26faefd010721e4e7338bf5e183df408d2ed29c59edee1ba74d09 "$V/events.jsonl" \
  --batch 028ac461790fda78dd66bed444884c0094a1405be6885e64ef6875709e17de61 "$X/events.jsonl" \
  --batch 34e5590ec6dc407895df7fe0aa8b1eb07d34665608f79d98f18aee1ae6e72409 "$Y/events.jsonl" \
  --batch 6697b890683c16c29dd29ffc1d24504a157795a44384cb1c389dfeea5ca18944 "$Z/events.jsonl" \
  --batch 3049413e53f3c2669725dc5c8aff9e3f560853210396e776b8718aa926b3e48f "$A/events.jsonl" \
  --batch 0eb205815c042dc8e1d478e1ae327febb852b6424d2beaa21484de8820211372 "$J/events.jsonl" \
  --batch 99205e321be102cf5a8b453ad428960fabb7d230d8482cdd8fbde98859fdd4ac "$D/events.jsonl" > "$T.remaining.jsonl"
cmp "$T.remaining.jsonl" "$D/remaining.jsonl"
```

附加 --summary 可复算 inventory.json。重复追加本批或调换最后两批的顺序均得到相同剩余记录。[复核程序](review.py) 重建各个输入、格式化输出和独立结构判断。两个解析器的临时区由原始台账摘要固定，复核实际执行字节须进行完整重放。

## 完整重放

使用[前批运行说明](../hia_runtime_entry_batch/README.md)中的可信 Linux x86-64 环境、H、R、W、F、SEED、LEDGER。H 是 Hepta 91abfa71，R 是上述 Runtime 的原始路径集。F、B 分别为 hia_runtime_entries 和 hia_runtime_entry_batch。T 为支持执行的新私有空目录。

```text
python3.12 -IB "$D/compare.py" --root "$H" --runtime "$R" --ledger "$LEDGER" \
  --compiler "$SEED" --dispatch "$W/hia-linux-x86_64/hia" --scratch "$T" \
  --first "$F" --second "$B" --base "$C" --prior "$J/remaining.jsonl" > "$T.events.jsonl"
cmp "$T.events.jsonl" "$D/events.jsonl"
```
