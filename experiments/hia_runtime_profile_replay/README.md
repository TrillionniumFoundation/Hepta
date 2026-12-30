# 从字段到完整帧的批量重放

冻结 [hepta-runtime 27536d05](https://github.com/TrillionniumFoundation/hepta-runtime/tree/27536d056f1e61517b6e3a02358461c034c149f6) 的原件和 791 行台账。仅调用 f0 处理给定字节，所有名称、路径与 host 字段都是合成文本，不按字段访问任何资源。此前的试验草稿未纳入累计台账。本批重新生成输入、两次重建每个对象，用宿主 VM 和 Linux x86-64 平坦映像核对返回字、整个输出和工作区。

| 台账索引 | 通过 | 拒绝 | 判据 |
|---|---:|---:|---|
| 263、265、279、281、348、350、361、408、594、596、609、620、752 | 65 | 13 | 五组 ASCII、汉字、希腊字母、四字节字符、控制字符，核对各版 JSON 字段、字节长度、内嵌帧和截短输入 |
| 733、756 | 24 | 8 | 分别回读 281、752 转交的 Base64，还原原始字节。另测尾组和三种格式错误及截短帧 |
| 590、779 | 46 | 2 | 文本预算取 2n/7 的上整，覆盖 2 到 16 及 8 MiB 前后等 23 个样点 |
| 322、465 | 20 | 2 | 十个 Linux 数字到诊断文本的固定字典，含未知编号 |

[参考模型](samples.py) 按字段生成帧。输入给 263 的操作对象按插入顺序排列，预期输出按键名排序。265 的内嵌结果需与 263 相同。覆盖单操作和给定字段次序，不推广到全部 JSON 变体。部分模块返回头的长度，正文仍须逐字节比对。Base64 拒绝包含带错误信息的合法响应帧。预算公式只检验取样范围，诊断文本只针对固定语言环境的给定字典。

每轮 38 次构建、180 次调用、25,264,848 字节对照。两轮用独立空目录产生逐字节相同的事件。路径新增 19 条，原文和机器码各新增 15 份。四组同源副本分别重建，要求完整检查记录一致。155 个正例按原文摘要和输入帧摘要去重有 105 对。累计剩余从 480 减至 461，含业务批次累计 206 条路径、158 份原文、157 份映像。各口径分别统计，未把其他路径的同源回执直接计为本批通过。

## 离线复验

使用 Python 3.12。LEDGER 是冻结的原始台账，D 是本目录。C、E、G、Q、V、X、Y、Z、A、J、K 分别指向 hia_runtime_business_examples、hia_runtime_text_entries、hia_runtime_array_entries、hia_runtime_batch_text、hia_runtime_data_forms、hia_runtime_vectors、hia_bellman_input、hia_runtime_memory_io、hia_runtime_multi_read、hia_runtime_view_frames、hia_runtime_render_schema。T 为私有临时目录，输出放在同级路径。

```text
python3.12 -IB "$D/review.py" --ledger "$LEDGER" --prior "$K/remaining.jsonl" \
  --records "$D/events.jsonl" > "$T.summary.json"
cmp "$T.summary.json" "$D/summary.json"
python3.12 -IB "$D/test_profiles.py" --ledger "$LEDGER" --prior "$K/remaining.jsonl"
python3.12 -IB "$Q/receipt_ledger.py" --ledger "$LEDGER" --base "$C/remaining.jsonl" \
  --business "$C/events.jsonl" --text "$E/events.jsonl" --array "$G/events.jsonl" \
  --batch 488a155fba35f48d4858465a9248ba6573222f6e6b3dddbf5e480e2107973466 "$Q/events.jsonl" \
  --batch 073dffb368e26faefd010721e4e7338bf5e183df408d2ed29c59edee1ba74d09 "$V/events.jsonl" \
  --batch 028ac461790fda78dd66bed444884c0094a1405be6885e64ef6875709e17de61 "$X/events.jsonl" \
  --batch 34e5590ec6dc407895df7fe0aa8b1eb07d34665608f79d98f18aee1ae6e72409 "$Y/events.jsonl" \
  --batch 6697b890683c16c29dd29ffc1d24504a157795a44384cb1c389dfeea5ca18944 "$Z/events.jsonl" \
  --batch 3049413e53f3c2669725dc5c8aff9e3f560853210396e776b8718aa926b3e48f "$A/events.jsonl" \
  --batch 0eb205815c042dc8e1d478e1ae327febb852b6424d2beaa21484de8820211372 "$J/events.jsonl" \
  --batch 99205e321be102cf5a8b453ad428960fabb7d230d8482cdd8fbde98859fdd4ac "$K/events.jsonl" \
  --batch 7b2c683bd2a596abf0fdedbbca822dae011a1579ac36bbaa8718f17cfb72eaa9 "$D/events.jsonl" > "$T.remaining.jsonl"
cmp "$T.remaining.jsonl" "$D/remaining.jsonl"
```

附加 --summary 可复算 inventory.json。重复追加本批或调换最后两批的顺序均得到相同剩余记录。[复核程序](review.py) 重建输入、预期输出和返回字，核验完整的输出区及各副本的回执。复核实际执行及工作区变化须进行完整重放。

## 完整重放

使用[前批运行说明](../hia_runtime_entry_batch/README.md)中的可信 Linux x86-64 环境、H、R、W、F、SEED、LEDGER。H 是 Hepta 91abfa71，R 是上述 Runtime 的原始路径集。F、B 分别为 hia_runtime_entries 和 hia_runtime_entry_batch。T 为支持执行的新私有空目录。

```text
python3.12 -IB "$D/compare.py" --root "$H" --runtime "$R" --ledger "$LEDGER" \
  --compiler "$SEED" --dispatch "$W/hia-linux-x86_64/hia" --scratch "$T" \
  --first "$F" --second "$B" --base "$C" --prior "$K/remaining.jsonl" > "$T.events.jsonl"
cmp "$T.events.jsonl" "$D/events.jsonl"
```
