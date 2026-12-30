# 工具目录到完整 JSON 结果的字节核对

使用 [hepta-runtime 27536d05](https://github.com/TrillionniumFoundation/hepta-runtime/tree/27536d056f1e61517b6e3a02358461c034c149f6) 的冻结 HIA 原件。所有描述和结果都来自内存中的固定测试数据。无需工具注册、服务或设备。本测试没有执行目录中的操作，也没有解析到任何外部资源。

## 实测路径

| 索引 | 正例 | 核对内容 |
|---|---:|---|
| 100、437 | 3 + 3 | 11 与 12 项目录的名称、标题、顺序、描述、输入输出 schema、注解和末尾换行 |
| 769 | 12 | 测试树中的目录转换原件。模式 2 会精简给定的 nullable string，模式 3 保留原件 |
| 447 | 12 | 完整结果的数值 ID、正文长度、结果标志和逐字节回拼 |
| 441 | 12 | completed 状态的 hia_read 输出 schema 验收。UTF-8 和 Base64 两种封装均完整解回原 JSON |

[输入与参考模型](samples.py) 固定使用两种工具数、三种描述和两种模式。标题、转义、中文、非 BMP 字符及嵌套对象进入实际 HIA 渲染器。去掉渲染器输出的单个尾换行后，依次交给 769、447 和 441。宿主仅按各自 ABI 包装，参考模型独立重建输出值。529 只解读两条 tools/list 输入并给出结果所用的 ID，按依赖计数，继续留在剩余表。ID 1、2 是测试值。结果和工具列表均为合成载荷，仅核对各纯计算入口。

回执中另列 9 个拒绝与诊断。含条目缺失、截短帧、缺少结果、错误回应和结果字段类型等。两条正确解析的错误回应也不计正例。模式 2 的转换会改变字段的可空性，只验证这里指定的输出，不主张转换前后 schema 等价。441 的目录常量来自原件，测试未给合成目录授予任何能力。

## 范围与去重

每轮 6 个模块各组装两次。VM 与 Linux x86-64 原生后端核对返回值、完整输出和工作缓冲区。目录及结果解读器会复用输出缓冲区的尾部作为暂存，独立模型仅判断 ABI 规定的有效区。441 检查状态字。769 也检查补零区。即使返回字仅为固定头长，仍核对完整变长正文。只读复核校验冻结回执，独立重做机器码和 VM 对照须运行完整重放。

两轮独立目录产生相同记录。每轮 53 次调用，42 次正例对应 42 组不同原文和输入，计 14,418,132 字节对照。以 P3 的 404 条清单为起点，新增 5 条路径、5 份原文和 5 份机器码，剩余 399 条。累计含业务批次 268 条路径、207 份原文和 206 份机器码。

## 离线复验

使用 Python 3.12。LEDGER 是冻结的原始台账，D 是本目录。C、E、G、Q、V、X、Y、Z、A、J、K、L、M、N、O、P0、P1、P2、P3 分别指向 hia_runtime_business_examples、hia_runtime_text_entries、hia_runtime_array_entries、hia_runtime_batch_text、hia_runtime_data_forms、hia_runtime_vectors、hia_bellman_input、hia_runtime_memory_io、hia_runtime_multi_read、hia_runtime_view_frames、hia_runtime_render_schema、hia_runtime_profile_replay、hia_runtime_frame_families、hia_runtime_record_streams、hia_runtime_fields、hia_runtime_envelopes、hia_runtime_projections、hia_runtime_window_replay、hia_runtime_data_chains。T 为私有临时目录，输出放在同级路径。

```text
python3.12 -IB "$D/review.py" --ledger "$LEDGER" --prior "$P3/remaining.jsonl" \
  --records "$D/events.jsonl" > "$T.summary.json"
cmp "$T.summary.json" "$D/summary.json"
python3.12 -IB "$D/test_catalog.py" --ledger "$LEDGER" --prior "$P3/remaining.jsonl"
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
  --batch 2244ba941b04382144efdcfada18817a29ed3c4ff49316479e7fb41d296ef4f0 "$N/events.jsonl" \
  --batch 1a919470f0d78f57925d7765974154b53941dec13f8326ce7b14d61f656828d5 "$O/events.jsonl" \
  --batch 6babb8a9e637b1aaa8dcbb1e2775be9856d854294f2a62b6738799a826a3c40a "$P0/events.jsonl" \
  --batch d4865d493b77f5802fb9c76602d61ea452a6da8d090a5805f71500d57cf11f51 "$P1/events.jsonl" \
  --batch e06f713498cbd12782ad9e94b7f9bd42b58078f023d3a4f78b1620ac0a0e19d4 "$P2/events.jsonl" \
  --batch 4e82eecd0b5fd7223af35ebdb45796bca24125f659c0be78f05dbf66c7abf166 "$P3/events.jsonl" \
  --batch 72f55ff01d594ddda5b4e4b0a424432c6fc3e0aa708943e33e9e1e0de9fe9aae "$D/events.jsonl" > "$T.remaining.jsonl"
cmp "$T.remaining.jsonl" "$D/remaining.jsonl"
```

附加 --summary 可复算 inventory.json。重复追加本批或调换最后两批的顺序均得到相同剩余记录。[复核程序](review.py) 重建输入、预期输出和返回字，核验有效区与各模块回执。复核实际执行及工作区变化须进行完整重放。

## 完整重放

使用[前批运行说明](../hia_runtime_entry_batch/README.md)中的可信 Linux x86-64 环境、H、R、W、F、SEED、LEDGER。H 是 Hepta 91abfa71，R 是上述 Runtime 的原始路径集。F、B 分别为 hia_runtime_entries 和 hia_runtime_entry_batch。T 为支持执行的新私有空目录。

```text
python3.12 -IB "$D/compare.py" --root "$H" --runtime "$R" --ledger "$LEDGER" \
  --compiler "$SEED" --dispatch "$W/hia-linux-x86_64/hia" --scratch "$T" \
  --first "$F" --second "$B" --base "$C" --prior "$P3/remaining.jsonl" > "$T.events.jsonl"
cmp "$T.events.jsonl" "$D/events.jsonl"
```
