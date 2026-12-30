# 五段回读的十六进制转换

冻结 hepta-runtime 27536d056f1e61517b6e3a02358461c034c149f6 两份历史测试原件。780 和 782 均为小写十六进制编解码，分别输出操作编号 4 和 1 的描述符。输入分别是六字节二进制、UTF-8 加零和 0xff。先按独立布局核对全部解码后的工作区，再把解码正文原样回填固定回复区。检查最终长度、8 位十六进制长度和冒号、原字节编码，以及清零范围。另验两个奇数长度拒绝。未调用描述符对应的处理程序或服务，未操作任何外部资源。这里只测历史传输格式，不能据此判断批处理或记录操作可用。

## 核验条件

- 使用前一项[分段观察方案](../hia_runtime_window_replay)的固定 ABI。保留 8 MiB 请求、8 MiB 回读、16 MiB 工作区。主机对旧工作区按 4 KiB 提取非零页，恢复后与原件逐字节核对。每次 HIA 观察生成器输出需与独立机器码布局逐字节一致。只接入两份固定合成输入和已核定的原件及映像。
- 工作区 16,777,216 字节，输出 4,194,320 字节。[HIA 观察器](slices.hepta.inc) 选取五个连续窗口，前四个各 3,500,000 字节，最后 2,777,216 字节。每个窗口从同一状态执行一次，连同完整输出和返回字一并比较。只适用于确定性、无外部行为的计算。分段重放无法证明一次调用的原子性。
- 原程序逐字节清零超过 2 MiB，且循环内每次重取边界。因此完成分支分别用 272,634,047 与 272,635,585 个宿主 VM 步骤。原测试适配器上限 90,000,000。这里用原 Hepta VM 单独设置 320,000,000 步的有限预算，不改变先前适配器或原生容器。完整重放耗时显著高于普通样本。
- 同一轮 VM 结果与各自两份独立汇编的原生结果逐窗口交叉验证。六个逻辑调用合计 125,829,240 字节，每轮原生回读包含重复输出，共 226,493,016 字节。两个轮次共执行 60 次原生调用。另有[十项复核](test_hex.py)。两个终态均依赖合成回填，两次交接和两次拒绝均不计为正例。

[累计统计](inventory.json) 从 382 条减至 380 条，累计 287 路径、225 份源与 224 份映像。

## 离线复验

使用 Python 3.12。LEDGER 是冻结的原始台账，D 是本目录。C、E、G、Q、V、X、Y、Z、A、J、K、L、M、N、O、P0、P1、P2、P3、P4、P5、P6、P7、P8、P9、P10 分别指向 hia_runtime_business_examples、hia_runtime_text_entries、hia_runtime_array_entries、hia_runtime_batch_text、hia_runtime_data_forms、hia_runtime_vectors、hia_bellman_input、hia_runtime_memory_io、hia_runtime_multi_read、hia_runtime_view_frames、hia_runtime_render_schema、hia_runtime_profile_replay、hia_runtime_frame_families、hia_runtime_record_streams、hia_runtime_fields、hia_runtime_envelopes、hia_runtime_projections、hia_runtime_window_replay、hia_runtime_data_chains、hia_runtime_pure_catalog、hia_runtime_pure_frames、hia_runtime_typed_text、hia_runtime_protocol_groups、hia_runtime_bundle_replay、hia_runtime_lexical_metadata、hia_runtime_symbol_sets。T 为私有临时目录，输出放在同级路径。

```text
python3.12 -IB "$D/review.py" --ledger "$LEDGER" --prior "$P10/remaining.jsonl" \
  --records "$D/events.jsonl" > "$T.summary.json"
cmp "$T.summary.json" "$D/summary.json"
python3.12 -IB "$D/test_hex.py" --ledger "$LEDGER" --prior "$P10/remaining.jsonl"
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
  --batch 72f55ff01d594ddda5b4e4b0a424432c6fc3e0aa708943e33e9e1e0de9fe9aae "$P4/events.jsonl" \
  --batch 8537f30dce1265019b197f3e0022e29b26288b18f488b7c94ff34c6a264f9540 "$P5/events.jsonl" \
  --batch d8fcfa066303916c800d199245fd981159f5a23a9011808d6bb57a81083fecf6 "$P6/events.jsonl" \
  --batch 360b2ce7a10c7e6f20bcecde3da5443a81652c630d9d49c917b55af4ddcd2a4f "$P7/events.jsonl" \
  --batch 2e1ccb79e2fa1b172244431ab60d6f8b245f503d664ca919fdc093e3c994a2e3 "$P8/events.jsonl" \
  --batch 0abae1f09d58f3f4e90295c10518c3efac39d02ec22cbf5d2dc7ca9e5685814b "$P9/events.jsonl" \
  --batch a211ec4ce5196eb4eee74d0b446cc70ffc6e9159d4626cb61b2d8aa9f3512f67 "$P10/events.jsonl" \
  --batch 5e5585e5c479d97b68389abeb536e45153e2bc32dad850e101013101e8e0a301 "$D/events.jsonl" > "$T.remaining.jsonl"
cmp "$T.remaining.jsonl" "$D/remaining.jsonl"
```

附加 --summary 可复算 inventory.json。重复追加本批或调换最后两批的顺序均得到相同剩余记录。[复核程序](review.py) 重建输入、预期输出和返回字，核验有效区与各模块回执。复核实际执行及工作区变化须进行完整重放。

## 完整重放

使用[前批运行说明](../hia_runtime_entry_batch/README.md)中的可信 Linux x86-64 环境、H、R、W、F、SEED、LEDGER。H 是 Hepta 91abfa71，R 是上述 Runtime 的原始路径集。F、B 分别为 hia_runtime_entries 和 hia_runtime_entry_batch。T 为支持执行的新私有空目录。

```text
python3.12 -IB "$D/compare.py" --root "$H" --runtime "$R" --ledger "$LEDGER" \
  --compiler "$SEED" --dispatch "$W/hia-linux-x86_64/hia" --scratch "$T" \
  --first "$F" --second "$B" --base "$C" --prior "$P10/remaining.jsonl" > "$T.events.jsonl"
cmp "$T.events.jsonl" "$D/events.jsonl"
```
