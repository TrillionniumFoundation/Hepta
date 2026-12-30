# 从固定 JSON 字节到完整结果的离线核对

以 [hepta-runtime 27536d05](https://github.com/TrillionniumFoundation/hepta-runtime/tree/27536d056f1e61517b6e3a02358461c034c149f6) 的原件为准。本批仅在缓冲区中处理预定数据，不开服务、不发送请求、不读取任何样本指向的资源。下游直接使用前一模块输出的字节。所有模块用宿主 VM 与 Linux x86-64 机器码分别执行，核对返回字、输出区及工作区。

## 两条链

| 路径 | 正例 | 终点 |
|---|---:|---|
| 526、527 | 8 | 模式 2 生成的四个版本描述。另以模式 6 检查错误文本，错误响应只计负例 |
| 531、533 | 8 | 非空 initialize 的完整 JSON 结果。两版分别报告 3.4.1 及 3.9.0 |
| 534 | 16 | 从上一步的实际输出帧取得编号，生成 tools/list 与 ping 的默认结果 |
| 274、751 | 24 | 模式 2 对已给定的标签输出最终 JSON 计划，覆盖三种参数结构 |

第一条链用 536、537 解析固定字节。每组从清零的工作区开始，依次传入初始化、通知、列表查询和 ping。保留上一步 531 或 533 的真实状态。列表、ping 的交接帧与通知均不算终端成功。534 是默认样例，列表为空。版本描述来自 526、527 的真实输出，同时独立重建字段和值。固定的说明字符串从此版本原件回执提取，属于兼容性对照数据。不同模块的字段顺序和版本号分别比对。

第二条链用 350、279、281 生成参数帧，正文超出 256 字节返回头。两份同源计划器接收完整帧和预设的根标签。仅验证计划的 JSON 表达，不验证或执行计划所指操作。[参考模型](samples.py) 直接按字段和长度构造预期字节，独立核对文本、帧头和列表内容。

每轮 24 次构建、139 次调用。56 次完整正例、15 次拒绝与错误响应、24 次中间消息、44 次既有依赖。两轮独立临时目录产生相同事件，每轮对照 42,009,132 字节。原文和输入序列去重有 44 组正例。新增 7 条路径、6 份原文和 6 份机器码。

## 合并前两批

P1 的 412 条和 P2 的 414 条剩余记录均以同一 415 条清单为祖先。先将两组事件交给累计脚本，得到本目录的 prior.jsonl 共 411 条。两组事件交换顺序后字节相同。本批新增后为 404 条，累计含业务批次 263 条路径、202 份原文、201 份映像。复算 prior.jsonl 时，从下列累计命令中去掉 D 的最后一项，保留 P2 即可。

## 离线复验

使用 Python 3.12。LEDGER 是冻结的原始台账，D 是本目录。C、E、G、Q、V、X、Y、Z、A、J、K、L、M、N、O、P0、P1、P2 分别指向 hia_runtime_business_examples、hia_runtime_text_entries、hia_runtime_array_entries、hia_runtime_batch_text、hia_runtime_data_forms、hia_runtime_vectors、hia_bellman_input、hia_runtime_memory_io、hia_runtime_multi_read、hia_runtime_view_frames、hia_runtime_render_schema、hia_runtime_profile_replay、hia_runtime_frame_families、hia_runtime_record_streams、hia_runtime_fields、hia_runtime_envelopes、hia_runtime_projections、hia_runtime_window_replay。T 为私有临时目录，输出放在同级路径。

```text
python3.12 -IB "$D/review.py" --ledger "$LEDGER" --prior "$D/prior.jsonl" \
  --records "$D/events.jsonl" > "$T.summary.json"
cmp "$T.summary.json" "$D/summary.json"
python3.12 -IB "$D/test_chains.py" --ledger "$LEDGER" --prior "$D/prior.jsonl"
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
  --batch 4e82eecd0b5fd7223af35ebdb45796bca24125f659c0be78f05dbf66c7abf166 "$D/events.jsonl" > "$T.remaining.jsonl"
cmp "$T.remaining.jsonl" "$D/remaining.jsonl"
```

附加 --summary 可复算 inventory.json。重复追加本批或调换最后两批的顺序均得到相同剩余记录。[复核程序](review.py) 重建输入、预期输出和返回字，核验完整的输出区及各副本的回执。复核实际执行及工作区变化须进行完整重放。

## 完整重放

使用[前批运行说明](../hia_runtime_entry_batch/README.md)中的可信 Linux x86-64 环境、H、R、W、F、SEED、LEDGER。H 是 Hepta 91abfa71，R 是上述 Runtime 的原始路径集。F、B 分别为 hia_runtime_entries 和 hia_runtime_entry_batch。T 为支持执行的新私有空目录。

```text
python3.12 -IB "$D/compare.py" --root "$H" --runtime "$R" --ledger "$LEDGER" \
  --compiler "$SEED" --dispatch "$W/hia-linux-x86_64/hia" --scratch "$T" \
  --first "$F" --second "$B" --base "$C" --prior "$D/prior.jsonl" > "$T.events.jsonl"
cmp "$T.events.jsonl" "$D/events.jsonl"
```
