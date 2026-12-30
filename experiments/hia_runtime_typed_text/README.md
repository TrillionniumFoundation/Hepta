# 三种文本适配器的内存往返

使用 [hepta-runtime 27536d05](https://github.com/TrillionniumFoundation/hepta-runtime/tree/27536d056f1e61517b6e3a02358461c034c149f6) 中的 13 份 HIA 原件。只处理固定字符串，路径字段作为合成标签，内容在内存中给定。未连接服务、打开样本对应的文件或调用任何系统编辑操作。验证范围是 260、343、593 的参数、子调用、扩容、恢复和结果格式，另有 10 份 HIA 依赖参与生成正文。

## 真实字节的流向

| 入口 | 输入与正文 | 验收 |
|---|---|---|
| 593 | 594 解析替换参数。599 给出命中位置，329 执行内存替换，600 生成行号与文本 | HRCFGM01 的状态、长度、完整替换明细 |
| 343 | 348 解析两个标签及范围。345 选择两行并构造编辑请求，329 产生新文本，345 输出追加明细 | HRCFGM01 的完整明细，包括行移动 |
| 260 | 263 解析插入参数。267 消费 260 工作区内的真实帧，生成计划。329 产生新文本，262 和 268 分别生成差异文本 | 两个渲染结果相同，HBBSPR01 完整保留差异 |

[samples.py](samples.py) 直接构造已知标签帧、固定操作的参数及回调头，在内存中安排上表的子计算。260 的单个插入锚点固定为第一行，宿主核对锚点并构造该样例的已解析差异记录。三个适配器的请求、交接字节和每个子程序的返回字及正文分别与独立预期核对。未连接原服务的资源解析、完整调度和持久化流程，也未测试任意编辑程序。所有成功正文来自真实 HIA 子程序。

每个入口各用 4 种字符串，含中文、引号、非 BMP 字符和较长文本。每条路径都经历一次容量协商，回填实际长度后恢复，检查新槽足够大且原请求字节保持不变。再次传入已完成的子结果后，仅在返回完整非空帧且工作区回到终止状态时计成功。对 343 和 593，返回字 32 仅表示头长，正文另外按长度核对。独立测试截短的顶层帧会被拒绝。

## 计数与限制

每轮 26 次组装、108 次调用，12 次完整正例、12 次拒绝、12 次容量协商、16 次交接、56 次既有依赖。只对 12 次完整结果计分。VM 与 Linux x86-64 原生执行逐字节比较了返回字、输出和工作区，共 14,156,208 字节。回执把适配器工作区去尾零后以 Base64 保存，供只读程序逐步复核，未嵌入可执行二进制。两个独立目录复跑的记录相同。

承接 P5 的 398 条清单，新增 3 条路径、3 份原文、3 份机器码。剩余 395 条，累计含业务批次 272 条路径、211 份原文和 210 份机器码。

## 离线复验

使用 Python 3.12。LEDGER 是冻结的原始台账，D 是本目录。C、E、G、Q、V、X、Y、Z、A、J、K、L、M、N、O、P0、P1、P2、P3、P4、P5 分别指向 hia_runtime_business_examples、hia_runtime_text_entries、hia_runtime_array_entries、hia_runtime_batch_text、hia_runtime_data_forms、hia_runtime_vectors、hia_bellman_input、hia_runtime_memory_io、hia_runtime_multi_read、hia_runtime_view_frames、hia_runtime_render_schema、hia_runtime_profile_replay、hia_runtime_frame_families、hia_runtime_record_streams、hia_runtime_fields、hia_runtime_envelopes、hia_runtime_projections、hia_runtime_window_replay、hia_runtime_data_chains、hia_runtime_pure_catalog、hia_runtime_pure_frames。T 为私有临时目录，输出放在同级路径。

```text
python3.12 -IB "$D/review.py" --ledger "$LEDGER" --prior "$P5/remaining.jsonl" \
  --records "$D/events.jsonl" > "$T.summary.json"
cmp "$T.summary.json" "$D/summary.json"
python3.12 -IB "$D/test_typed.py" --ledger "$LEDGER" --prior "$P5/remaining.jsonl"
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
  --batch d8fcfa066303916c800d199245fd981159f5a23a9011808d6bb57a81083fecf6 "$D/events.jsonl" > "$T.remaining.jsonl"
cmp "$T.remaining.jsonl" "$D/remaining.jsonl"
```

附加 --summary 可复算 inventory.json。重复追加本批或调换最后两批的顺序均得到相同剩余记录。[复核程序](review.py) 重建输入、预期输出和返回字，核验有效区与各模块回执。复核实际执行及工作区变化须进行完整重放。

## 完整重放

使用[前批运行说明](../hia_runtime_entry_batch/README.md)中的可信 Linux x86-64 环境、H、R、W、F、SEED、LEDGER。H 是 Hepta 91abfa71，R 是上述 Runtime 的原始路径集。F、B 分别为 hia_runtime_entries 和 hia_runtime_entry_batch。T 为支持执行的新私有空目录。

```text
python3.12 -IB "$D/compare.py" --root "$H" --runtime "$R" --ledger "$LEDGER" \
  --compiler "$SEED" --dispatch "$W/hia-linux-x86_64/hia" --scratch "$T" \
  --first "$F" --second "$B" --base "$C" --prior "$P5/remaining.jsonl" > "$T.events.jsonl"
cmp "$T.events.jsonl" "$D/events.jsonl"
```
