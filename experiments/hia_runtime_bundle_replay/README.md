# 三份元数据读入状态机的逐包对照

本批冻结 hepta-runtime 27536d056f1e61517b6e3a02358461c034c149f6 原文。路径编号 720、723、742 仅在接收完内存事件、完成 JSON 解释并交回原样正文后计为正例。723 与 742 逐字同源同像，三个样本各自逐包相等。720 的调度、缓冲大小和解析上限有别，终态序号不同，回传的正文相同。合计三条路径、两份源及映像、六条按原文和完整输入历史去重的正例。

[样本模型](samples.py) 从固定字符串生成非空元数据、长度、固定标签、144 字节结构和分片，同步比对下一步所需事件、序号和有效负载。三组是单片纯 ASCII、含换行与制表符转义的两片记录、在汉字“青”的 UTF-8 首字节后分割并包含表情的两片记录。685、713、740 分别处理各分支请求，实际调用 717 和 718 完成解码及 JSON 分析，核对类型、码点与边界并回送真实验证过的值。各模型只在内存中交换不可解释为实际操作的固定测试数据，结构和数字均为合成值。未打开消息指向的资源或接入服务。

每轮 8 个程序各独立汇编两次，与原始摘要核对。165 次宿主 VM 与 Linux x86-64 原生比较覆盖返回字、全部输出和工作区，共 134,883,300 字节，两个新目录中的独立轮次回执逐字相同。9 次完成均依赖合成回调，没有自含业务调用。108 次交接、45 次依赖、3 次短输入拒绝均不计正例。f0 的完成返回字为 64，须同时比对 64 字节头后全部有效正文。此证据只覆盖指定数据路径和内存协议，不能推出真实资源可用、生产系统运行正确或任意输入性质。

[累计统计](inventory.json) 从 390 条减至 387 条，累计 280 条非空业务路径、218 份不同源和 217 份不同映像。[十项复核](test_bundle.py) 包括多字节分片、别名、缺失子步骤、角色、回执与状态连续性。

## 离线复验

使用 Python 3.12。LEDGER 是冻结的原始台账，D 是本目录。C、E、G、Q、V、X、Y、Z、A、J、K、L、M、N、O、P0、P1、P2、P3、P4、P5、P6、P7 分别指向 hia_runtime_business_examples、hia_runtime_text_entries、hia_runtime_array_entries、hia_runtime_batch_text、hia_runtime_data_forms、hia_runtime_vectors、hia_bellman_input、hia_runtime_memory_io、hia_runtime_multi_read、hia_runtime_view_frames、hia_runtime_render_schema、hia_runtime_profile_replay、hia_runtime_frame_families、hia_runtime_record_streams、hia_runtime_fields、hia_runtime_envelopes、hia_runtime_projections、hia_runtime_window_replay、hia_runtime_data_chains、hia_runtime_pure_catalog、hia_runtime_pure_frames、hia_runtime_typed_text、hia_runtime_protocol_groups。T 为私有临时目录，输出放在同级路径。

```text
python3.12 -IB "$D/review.py" --ledger "$LEDGER" --prior "$P7/remaining.jsonl" \
  --records "$D/events.jsonl" > "$T.summary.json"
cmp "$T.summary.json" "$D/summary.json"
python3.12 -IB "$D/test_bundle.py" --ledger "$LEDGER" --prior "$P7/remaining.jsonl"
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
  --batch 2e1ccb79e2fa1b172244431ab60d6f8b245f503d664ca919fdc093e3c994a2e3 "$D/events.jsonl" > "$T.remaining.jsonl"
cmp "$T.remaining.jsonl" "$D/remaining.jsonl"
```

附加 --summary 可复算 inventory.json。重复追加本批或调换最后两批的顺序均得到相同剩余记录。[复核程序](review.py) 重建输入、预期输出和返回字，核验有效区与各模块回执。复核实际执行及工作区变化须进行完整重放。

## 完整重放

使用[前批运行说明](../hia_runtime_entry_batch/README.md)中的可信 Linux x86-64 环境、H、R、W、F、SEED、LEDGER。H 是 Hepta 91abfa71，R 是上述 Runtime 的原始路径集。F、B 分别为 hia_runtime_entries 和 hia_runtime_entry_batch。T 为支持执行的新私有空目录。

```text
python3.12 -IB "$D/compare.py" --root "$H" --runtime "$R" --ledger "$LEDGER" \
  --compiler "$SEED" --dispatch "$W/hia-linux-x86_64/hia" --scratch "$T" \
  --first "$F" --second "$B" --base "$C" --prior "$P7/remaining.jsonl" > "$T.events.jsonl"
cmp "$T.events.jsonl" "$D/events.jsonl"
```
