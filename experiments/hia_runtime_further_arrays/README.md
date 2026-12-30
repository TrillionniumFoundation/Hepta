# 两次编辑、逆序撤销与实际回读

冻结 hepta-runtime 27536d056f1e61517b6e3a02358461c034c149f6。通过[前批的数组模型](../hia_runtime_composed_arrays/samples.py)和[字节读取模型](../hia_runtime_byte_views/samples.py)检查第 625 项 write_chain 的完整循环。模型加载前核对摘要。所有输入和标记固定，交接只在进程内的字节数组中完成。

- 397 和 399 先生成原始数据，包含 CRLF、中文、表情和 263 字节的文本。625 在替换前取出 402 的原始读取结果，向 368 保存历史。实际执行 329 的单行替换两次，每次都使用前一步的输出。保存历史只计依赖。
- 移除两次编辑时，625 两次分别从 368 取出第二个和第一个快照。逐次核对序号、请求、字节数、剩余历史、缓存失效以及非空提示。模拟赋值采用 625 发出的 HRAWI001 正文，之后需要从 402 再读回与对应快照相同的字节。603 的操作 2 按给定字节保存视图，样例在此处保留 CRLF。操作 6 创建时的视图另按此前核验做 LF 规范化。
- 四组输入的第三次撤销均须返回精确的历史耗尽提示且保留原件。另有一个短帧拒绝。8 个撤销终态均依赖内存回调。128 次交接、364 次依赖、5 次拒绝不单独计入。模型只验证这些受限路径，不涉及真实目录、服务、并发或持久化。

每轮七份原件各构建两次并核对清单。505 次 VM 与 Linux x86-64 原生共核对 35,166,180 字节。两轮独立重放回执完全相同，含[十项复核](test_history.py)。[累计表](inventory.json)现为 313 条路径、248 份原文和 247 份映像，剩余 354 条。

## 离线复验

使用 Python 3.12。LEDGER 是冻结的原始台账，D 是本目录。C、E、G、Q、V、X、Y、Z、A、J、K、L、M、N、O、P0、P1、P2、P3、P4、P5、P6、P7、P8、P9、P10、P11、P12、P13、P14、P15、P16、P17、P18、P19、P20、P21、P22、P23、P24 分别指向 hia_runtime_business_examples、hia_runtime_text_entries、hia_runtime_array_entries、hia_runtime_batch_text、hia_runtime_data_forms、hia_runtime_vectors、hia_bellman_input、hia_runtime_memory_io、hia_runtime_multi_read、hia_runtime_view_frames、hia_runtime_render_schema、hia_runtime_profile_replay、hia_runtime_frame_families、hia_runtime_record_streams、hia_runtime_fields、hia_runtime_envelopes、hia_runtime_projections、hia_runtime_window_replay、hia_runtime_data_chains、hia_runtime_pure_catalog、hia_runtime_pure_frames、hia_runtime_typed_text、hia_runtime_protocol_groups、hia_runtime_bundle_replay、hia_runtime_lexical_metadata、hia_runtime_symbol_sets、hia_runtime_hex_frames、hia_runtime_bundle_fields、hia_runtime_body_envelope、hia_runtime_binary_arrays、hia_runtime_plan_envelope、hia_runtime_arithmetic、hia_runtime_pure_text、hia_runtime_edit_body、hia_runtime_line_projection、hia_runtime_byte_views、hia_runtime_batch_body、hia_runtime_protocol_frames、hia_runtime_label_sources、hia_runtime_composed_arrays。T 为私有临时目录，输出放在同级路径。

```text
python3.12 -IB "$D/review.py" --ledger "$LEDGER" --prior "$P24/remaining.jsonl" --model "$P20" \
  --records "$D/events.jsonl" > "$T.summary.json"
cmp "$T.summary.json" "$D/summary.json"
python3.12 -IB "$D/test_history.py" --ledger "$LEDGER" --prior "$P24/remaining.jsonl" --model "$P20"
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
  --batch 1436138e477a14526b963c3367732d19f3c3575330846c93b8b7dcd2bf6ea20a "$P14/events.jsonl" \
  --batch 7969c6425e338d5bc05ff278862d5597510f021381d76e91d19bdd920f38119e "$P15/events.jsonl" \
  --batch b857bb7857328db0f631d39d0a2aa769525f10d46afb0628c4905f9673cc9adf "$P16/events.jsonl" \
  --batch 64f29335c9154aab03591d719940c5575db480143647cd8e055ab15e5e2dc5c9 "$P17/events.jsonl" \
  --batch d52a950f44e3458a825d12b8a0b847f526836ecefc376a76332a2ed3d189044a "$P18/events.jsonl" \
  --batch 6e351e5da3f8724325b50f11df68fa28c89c9f39dd843e5a3ba480b69f37751f "$P19/events.jsonl" \
  --batch 195223a0cc72af9ea3885ac82c4c957e3d02f97c2aeeb85af93120cdad494528 "$P20/events.jsonl" \
  --batch 2c79df5e0854de3f9bc1ef5e6ceee34f74b7d271ded23395298379f61402526f "$P21/events.jsonl" \
  --batch f5fbc792b210cd31d28da2274289530769a7274798ae70cbf3149179bb739fdb "$P22/events.jsonl" \
  --batch 3f90cb6667d9564ea6d49458bb3899b9bf600a6822c115581b79e5eefa9ba8ce "$P23/events.jsonl" \
  --batch 9f187ad87d0df5502a4de3774276a992e925c12e9b6d6b24d041eebd4b9d4c49 "$P24/events.jsonl" \
  --batch 9226e74998bb953dc90c25544c0b39504405028f4a53d4766c74a02a1083e674 "$D/events.jsonl" > "$T.remaining.jsonl"
cmp "$T.remaining.jsonl" "$D/remaining.jsonl"
```

附加 --summary 可复算 inventory.json。重复追加本批或调换最后两批的顺序均得到相同剩余记录。[复核程序](review.py) 重建输入、预期输出和返回字，核验有效区与各模块回执。复核实际执行及工作区变化须进行完整重放。

## 完整重放

使用[前批运行说明](../hia_runtime_entry_batch/README.md)中的可信 Linux x86-64 环境、H、R、W、F、SEED、LEDGER。H 是 Hepta 91abfa71，R 是上述 Runtime 的原始路径集。F、B 分别为 hia_runtime_entries 和 hia_runtime_entry_batch。T 为支持执行的新私有空目录。

```text
python3.12 -IB "$D/compare.py" --root "$H" --runtime "$R" --ledger "$LEDGER" \
  --compiler "$SEED" --dispatch "$W/hia-linux-x86_64/hia" --scratch "$T" \
  --first "$F" --second "$B" --base "$C" --prior "$P24/remaining.jsonl" --model "$P20" > "$T.events.jsonl"
cmp "$T.events.jsonl" "$D/events.jsonl"
```
