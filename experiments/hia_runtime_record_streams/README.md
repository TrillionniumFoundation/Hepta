# 固定内存记录的双向转换与分段消息

本批核对 [hepta-runtime 27536d05](https://github.com/TrillionniumFoundation/hepta-runtime/tree/27536d056f1e61517b6e3a02358461c034c149f6) 的原始路径。输入是合成的数字、文本和字节串。所有步骤严格由样本确定，消息中的标号只当作数字，名字只当作 UTF-8 文本，不交给操作系统，不对实际资源发起读写或其他操作。之前的试验草稿不参与累计统计。

## 已核对的两类转换

1. 对 635、641、678、739、761 五份同源文件，分别从两条相同的 144 字节记录和一条空记录构造固定 73,856 字节快照，检查 128 字节头中的字段和两段空白数据区。再把真实快照交给同一模块的第二种模式。该模式调用已覆盖的 638 取得空正文的标准摘要文本，验证最终 JSON 的完整内容、字段顺序、数字和大小。只测无附加数据的固定格式。两次数字记录大小不同时验证独立的错误帧。
2. 对 650 逐段核对一个、两个、四个 UTF-8 分量，包含汉字、希腊字母和四字节字符。检查中间名称含尾零的字节长度、末段名称、顺序及最后的完成帧。每个新增原件另验一次截短请求。中间消息和已覆盖依赖不计新增。

[参考模型](samples.py) 手工定义字段布局和小端编码。主回放从零工作区开始，按序传递上次返回的完整状态，每一步用宿主 VM 和 Linux x86-64 平坦映像核对整个输出、工作区和返回字。同源副本逐件独立构建并要求所有检查记录相同。

每轮 14 次构建和 151 次调用，包含 33 次通过、11 次预期拒绝、92 次中间消息与 15 次已覆盖依赖。逐字节对照 645149380 字节。新增路径 6 条、原文和机器码各 2 份。正例按原文和从零状态开始的完整输入帧序列去重为 9 组。重复重放生成相同回执。累计剩余从 451 降至 445，含业务批次累计 222 条路径、165 份原文和 164 份映像。

## 离线复验

使用 Python 3.12。LEDGER 是冻结的原始台账，D 是本目录。C、E、G、Q、V、X、Y、Z、A、J、K、L、M 分别指向 hia_runtime_business_examples、hia_runtime_text_entries、hia_runtime_array_entries、hia_runtime_batch_text、hia_runtime_data_forms、hia_runtime_vectors、hia_bellman_input、hia_runtime_memory_io、hia_runtime_multi_read、hia_runtime_view_frames、hia_runtime_render_schema、hia_runtime_profile_replay、hia_runtime_frame_families。T 为私有临时目录，输出放在同级路径。

```text
python3.12 -IB "$D/review.py" --ledger "$LEDGER" --prior "$M/remaining.jsonl" \
  --records "$D/events.jsonl" > "$T.summary.json"
cmp "$T.summary.json" "$D/summary.json"
python3.12 -IB "$D/test_records.py" --ledger "$LEDGER" --prior "$M/remaining.jsonl"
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
  --batch 7b2c683bd2a596abf0fdedbbca822dae011a1579ac36bbaa8718f17cfb72eaa9 "$L/events.jsonl" \
  --batch a0af08c1df6f42d037138bbd07daea11cd5f446f8cb022c9def0b626cbe5d589 "$M/events.jsonl" \
  --batch 2244ba941b04382144efdcfada18817a29ed3c4ff49316479e7fb41d296ef4f0 "$D/events.jsonl" > "$T.remaining.jsonl"
cmp "$T.remaining.jsonl" "$D/remaining.jsonl"
```

附加 --summary 可复算 inventory.json。重复追加本批或调换最后两批的顺序均得到相同剩余记录。[复核程序](review.py) 重建输入、预期输出和返回字，核验完整的输出区及各副本的回执。复核实际执行及工作区变化须进行完整重放。

## 完整重放

使用[前批运行说明](../hia_runtime_entry_batch/README.md)中的可信 Linux x86-64 环境、H、R、W、F、SEED、LEDGER。H 是 Hepta 91abfa71，R 是上述 Runtime 的原始路径集。F、B 分别为 hia_runtime_entries 和 hia_runtime_entry_batch。T 为支持执行的新私有空目录。

```text
python3.12 -IB "$D/compare.py" --root "$H" --runtime "$R" --ledger "$LEDGER" \
  --compiler "$SEED" --dispatch "$W/hia-linux-x86_64/hia" --scratch "$T" \
  --first "$F" --second "$B" --base "$C" --prior "$M/remaining.jsonl" > "$T.events.jsonl"
cmp "$T.events.jsonl" "$D/events.jsonl"
```

## 单独的 VM 对照

[补充样例](vm_chain.py) 检查 640 如何消费 650 提取的末段文本、643 的版本文本、635 的快照与 JSON、638 的空正文摘要文本。144 字节记录、编号和首个摘要说明帧由样本提供，不执行其描述的任何外部动作。本批 640 使用 9,500,000 字节工作区，另以 5 字节名称 title 与 6 字节完整名称 /title 做容量复验，VM 返回的工作区需求为 9,442,160 字节。现有逐步适配器的输入、输出区与工作区总上限为 8 MiB。本批保持上限不变，640 仅有 VM 证据，仍在剩余清单内。独立复验时用新的空目录作为 U。

```text
python3.12 -IB "$D/vm_chain.py" --root "$H" --runtime "$R" --ledger "$LEDGER" \
  --compiler "$SEED" --dispatch "$W/hia-linux-x86_64/hia" --scratch "$U" \
  --first "$F" --second "$B" --base "$C" --prior "$M/remaining.jsonl" > "$U.vm_only.json"
cmp "$U.vm_only.json" "$D/vm_only.json"
```
