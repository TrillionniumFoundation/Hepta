# 两组原件从 Base64 到非空字节数组的内存重放

冻结 hepta-runtime 27536d056f1e61517b6e3a02358461c034c149f6。对 424、719、727、760 四份正文状态机和 746、763 两份替换状态机，用[同一模型](samples.py)验证固定输入、返回帧、最终 JSON 和效果顺序。424、719、727 同源同像，746、763 也同源同像。从 376 条剩余记录中加入六个路径，按原文、映像分别去重各三，按原文与完整输入历史去重共六例。

- 外层输入既有五字节 ASCII，也有含 0 和 0xff 的 32 字节数组，使用中文标签。第二组首段只接收 7 个字节，验证下一次请求精确包含剩下的 25 个字节。所有标签和数字只在内存中比较。模型以字典模拟替换前后的内容。
- 在同一流程中用 736 处理标签摘要、756 执行 Base64 解码、765 计算版本串。完整转交实际替换帧，按外层标记填入内层参数槽。替换状态机的非空输入与替换事件都经过比较，字典中的真实非空数组须与原始字节相等，并且状态机回送完成头，才计内层正例。外层接收完成头后继续回读并校验最终 written、mode、size、sha256 和 version。中间描述符均不计正例。
- 未进行实际存储和设备交互。所有外部交接均由确定性内存应答替代。临时标签是固定文本，元数据接收为合成确认，最后的摘要和长度等字段由字典中已核对的字节构造。这不验证真实文件、原子性、随机性或生产可部署性。

每轮九份原件各两次独立汇编并核对初始清单。474 次 VM 与 Linux x86-64 原生比较覆盖返回字、输出、工作区共 728,889,128 字节，两轮各在新目录生成相同回执。共八次外层和八次内层完成，均非自含。404 次交接、48 次依赖、6 次短帧拒绝不计正例。附[十项复核](test_arrays.py)。[累计台账](inventory.json) 现为 297 路、232 份源、231 份映像，剩余 370 条。

## 离线复验

使用 Python 3.12。LEDGER 是冻结的原始台账，D 是本目录。C、E、G、Q、V、X、Y、Z、A、J、K、L、M、N、O、P0、P1、P2、P3、P4、P5、P6、P7、P8、P9、P10、P11、P12、P13 分别指向 hia_runtime_business_examples、hia_runtime_text_entries、hia_runtime_array_entries、hia_runtime_batch_text、hia_runtime_data_forms、hia_runtime_vectors、hia_bellman_input、hia_runtime_memory_io、hia_runtime_multi_read、hia_runtime_view_frames、hia_runtime_render_schema、hia_runtime_profile_replay、hia_runtime_frame_families、hia_runtime_record_streams、hia_runtime_fields、hia_runtime_envelopes、hia_runtime_projections、hia_runtime_window_replay、hia_runtime_data_chains、hia_runtime_pure_catalog、hia_runtime_pure_frames、hia_runtime_typed_text、hia_runtime_protocol_groups、hia_runtime_bundle_replay、hia_runtime_lexical_metadata、hia_runtime_symbol_sets、hia_runtime_hex_frames、hia_runtime_bundle_fields、hia_runtime_body_envelope。T 为私有临时目录，输出放在同级路径。

```text
python3.12 -IB "$D/review.py" --ledger "$LEDGER" --prior "$P13/remaining.jsonl" \
  --records "$D/events.jsonl" > "$T.summary.json"
cmp "$T.summary.json" "$D/summary.json"
python3.12 -IB "$D/test_arrays.py" --ledger "$LEDGER" --prior "$P13/remaining.jsonl"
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
  --batch 5e5585e5c479d97b68389abeb536e45153e2bc32dad850e101013101e8e0a301 "$P11/events.jsonl" \
  --batch 06c15e3f751732e2d8113e4ac7a4ce1b1112d922c4a2afaa5bd89aed98f5b195 "$P12/events.jsonl" \
  --batch 90e546053a4415ce22a58673150a94b03831196808eaacc1b6da9c3d18030d5b "$P13/events.jsonl" \
  --batch 1436138e477a14526b963c3367732d19f3c3575330846c93b8b7dcd2bf6ea20a "$D/events.jsonl" > "$T.remaining.jsonl"
cmp "$T.remaining.jsonl" "$D/remaining.jsonl"
```

附加 --summary 可复算 inventory.json。重复追加本批或调换最后两批的顺序均得到相同剩余记录。[复核程序](review.py) 重建输入、预期输出和返回字，核验有效区与各模块回执。复核实际执行及工作区变化须进行完整重放。

## 完整重放

使用[前批运行说明](../hia_runtime_entry_batch/README.md)中的可信 Linux x86-64 环境、H、R、W、F、SEED、LEDGER。H 是 Hepta 91abfa71，R 是上述 Runtime 的原始路径集。F、B 分别为 hia_runtime_entries 和 hia_runtime_entry_batch。T 为支持执行的新私有空目录。

```text
python3.12 -IB "$D/compare.py" --root "$H" --runtime "$R" --ledger "$LEDGER" \
  --compiler "$SEED" --dispatch "$W/hia-linux-x86_64/hia" --scratch "$T" \
  --first "$F" --second "$B" --base "$C" --prior "$P13/remaining.jsonl" > "$T.events.jsonl"
cmp "$T.events.jsonl" "$D/events.jsonl"
```
