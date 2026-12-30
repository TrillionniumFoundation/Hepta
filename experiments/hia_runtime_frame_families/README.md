# 在原始字节上联测 JSON 适配器与值提取器

使用 [hepta-runtime 27536d05](https://github.com/TrillionniumFoundation/hepta-runtime/tree/27536d056f1e61517b6e3a02358461c034c149f6) 的固定原件。本批只处理内存中的合成 JSON 和已知编码的字节，不启动服务、不进行上传、不读写样本名称指向的任何资源。试验草稿不参与累计计数。每条路径重新构建，在宿主 VM 和 Linux x86-64 直接机器码上比对返回字、输出缓冲区及工作区。

## 传递与核验

[样本生成器](samples.py) 为三条同构的消息路径使用相同语义判据。每一步接收上一次执行的真实响应字节，保留本模块上一轮工作区，清空本轮输出区。调用 717 做字节到 UTF-32LE 解码，718 做 JSON 值解析。两项属于已经覆盖的依赖。宿主参考使用独立的 Python 编解码、字典取值和显式小端帧字段检查。

| 对象解析 | 文本与记录处理 | 值提取 | 额外对照 |
|---|---|---|---|
| 685 | 712 | 711 | 同一实际输入另交 716 比对 |
| 713 | 715 | 724 | 与第一行核对结果 |
| 740 | 748 | 745 | 与第一行核对结果 |

五组 expected_version 分别为 null、ASCII、中文、控制字符和含非 BMP 的文本。原件从完整对象提取值，再按类型检查标签、码点数和正文长度。另有三组由原始格式化器的模式 9 生成的 JSON，分别检查完整转义输出、解析成功和缺少字段的 KeyError 响应。十个新增入口均另验一次截短消息。这里的状态名都只是字符串。值处理只测上述字段和模式，不推断文件、生命周期或真实上传行为。

每轮 24 次构建和 315 次调用，包含 68 次完整正例、31 次预期拒绝、120 次中间消息和 96 次依赖。总计逐字节对照 21,935,340 字节。独立空目录重复构建产生相同事件。分开按路径、原文与机器码计数，新增 10 条路径、5 份原文、5 份映像。正例按原文与从零工作区开始的完整有序输入帧序列排重有 34 组。累计剩余由 461 降至 451，含业务批次累计 216 条路径、163 份原文、162 份映像。

## 离线复验

使用 Python 3.12。LEDGER 是冻结的原始台账，D 是本目录。C、E、G、Q、V、X、Y、Z、A、J、K、L 分别指向 hia_runtime_business_examples、hia_runtime_text_entries、hia_runtime_array_entries、hia_runtime_batch_text、hia_runtime_data_forms、hia_runtime_vectors、hia_bellman_input、hia_runtime_memory_io、hia_runtime_multi_read、hia_runtime_view_frames、hia_runtime_render_schema、hia_runtime_profile_replay。T 为私有临时目录，输出放在同级路径。

```text
python3.12 -IB "$D/review.py" --ledger "$LEDGER" --prior "$L/remaining.jsonl" \
  --records "$D/events.jsonl" > "$T.summary.json"
cmp "$T.summary.json" "$D/summary.json"
python3.12 -IB "$D/test_frames.py" --ledger "$LEDGER" --prior "$L/remaining.jsonl"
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
  --batch a0af08c1df6f42d037138bbd07daea11cd5f446f8cb022c9def0b626cbe5d589 "$D/events.jsonl" > "$T.remaining.jsonl"
cmp "$T.remaining.jsonl" "$D/remaining.jsonl"
```

附加 --summary 可复算 inventory.json。重复追加本批或调换最后两批的顺序均得到相同剩余记录。[复核程序](review.py) 重建输入、预期输出和返回字，核验完整的输出区及各副本的回执。复核实际执行及工作区变化须进行完整重放。

## 完整重放

使用[前批运行说明](../hia_runtime_entry_batch/README.md)中的可信 Linux x86-64 环境、H、R、W、F、SEED、LEDGER。H 是 Hepta 91abfa71，R 是上述 Runtime 的原始路径集。F、B 分别为 hia_runtime_entries 和 hia_runtime_entry_batch。T 为支持执行的新私有空目录。

```text
python3.12 -IB "$D/compare.py" --root "$H" --runtime "$R" --ledger "$LEDGER" \
  --compiler "$SEED" --dispatch "$W/hia-linux-x86_64/hia" --scratch "$T" \
  --first "$F" --second "$B" --base "$C" --prior "$L/remaining.jsonl" > "$T.events.jsonl"
cmp "$T.events.jsonl" "$D/events.jsonl"
```
