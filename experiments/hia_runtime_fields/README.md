# 合成字段的 JSON 与二进制回读

在 [hepta-runtime 27536d05](https://github.com/TrillionniumFoundation/hepta-runtime/tree/27536d056f1e61517b6e3a02358461c034c149f6) 的固定输入上，核对 20 个只处理调用方字节缓冲区的 f0 入口。使用手工生成的文字、数字和字符串数组，所有名称均留在字节数组中。整个实验不读取或安装实际配置，不启动服务，不按样本字段访问资源。

## 判据和统计口径

[独立字节模型](samples.py) 构造定长头、64 字节字段记录和 8 字节对齐的 UTF-8 数据。每项检查覆盖完整输出区、工作区和返回字。将 HIA 读取器实际产生的图像交给下游模块，检查结果、字节偏移与文本回读。每个入口在同一轮重建两次，验证两次 Core 和机器码相同。宿主 VM 与 Linux x86-64 直接机器码分别执行固定用例。

| 台账索引 | 各入口正例 | 证据边界 |
|---|---:|---|
| 222、296、297、298、299 | 15 | 字符串、布尔和整数共六个值的双格式回读，三种非空复合对象 |
| 221、293、294、295 | 3 | 从字段图像还原紧凑 JSON，逐字节比对并再次解析 |
| 167、223、310、311、312、313、314、315、458 | 3 | 仅计模式 2 报告成功。模式 1 对相对名称或空 hosts 的两种诊断都记拒绝 |
| 489、490 | 3 | 仅验证空 profiles 列表的 JSON 输出 |

三种复合对象分别含一至三个字符串，覆盖 ASCII、多字节字符和补充平面字符。hosts 始终为空，报告模式与列表模式的成功输出在三组中保持相同。这些回执只覆盖**非空对象输入的投影、渲染或诊断**，不表示通过完整配置验证，也没有实测非空主机或非空配置列表。所有入口另有一次截短检测。309 的固定工作区为 256 MiB，超过本适配器的 8 MiB 总上限，仍在未覆盖清单内。

独立工作目录两轮事件完全相同。每轮 40 次构建、120 个正例和 57 个拒绝，共对照 94,249,668 字节。按原文和输入帧摘要去重有 99 对正例。同源三对入口逐一验证完整回执一致。累计剩余从 445 降至 425，新增 20 条路径、17 份原文、17 份映像。含业务批次累计 242 条路径、182 份原文和 181 份映像。未合并此前的未发布试验草稿。

## 离线复验

使用 Python 3.12。LEDGER 是冻结的原始台账，D 是本目录。C、E、G、Q、V、X、Y、Z、A、J、K、L、M、N 分别指向 hia_runtime_business_examples、hia_runtime_text_entries、hia_runtime_array_entries、hia_runtime_batch_text、hia_runtime_data_forms、hia_runtime_vectors、hia_bellman_input、hia_runtime_memory_io、hia_runtime_multi_read、hia_runtime_view_frames、hia_runtime_render_schema、hia_runtime_profile_replay、hia_runtime_frame_families、hia_runtime_record_streams。T 为私有临时目录，输出放在同级路径。

```text
python3.12 -IB "$D/review.py" --ledger "$LEDGER" --prior "$N/remaining.jsonl" \
  --records "$D/events.jsonl" > "$T.summary.json"
cmp "$T.summary.json" "$D/summary.json"
python3.12 -IB "$D/test_fields.py" --ledger "$LEDGER" --prior "$N/remaining.jsonl"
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
  --batch 1a919470f0d78f57925d7765974154b53941dec13f8326ce7b14d61f656828d5 "$D/events.jsonl" > "$T.remaining.jsonl"
cmp "$T.remaining.jsonl" "$D/remaining.jsonl"
```

附加 --summary 可复算 inventory.json。重复追加本批或调换最后两批的顺序均得到相同剩余记录。[复核程序](review.py) 重建输入、预期输出和返回字，核验完整的输出区及各副本的回执。复核实际执行及工作区变化须进行完整重放。

## 完整重放

使用[前批运行说明](../hia_runtime_entry_batch/README.md)中的可信 Linux x86-64 环境、H、R、W、F、SEED、LEDGER。H 是 Hepta 91abfa71，R 是上述 Runtime 的原始路径集。F、B 分别为 hia_runtime_entries 和 hia_runtime_entry_batch。T 为支持执行的新私有空目录。

```text
python3.12 -IB "$D/compare.py" --root "$H" --runtime "$R" --ledger "$LEDGER" \
  --compiler "$SEED" --dispatch "$W/hia-linux-x86_64/hia" --scratch "$T" \
  --first "$F" --second "$B" --base "$C" --prior "$N/remaining.jsonl" > "$T.events.jsonl"
cmp "$T.events.jsonl" "$D/events.jsonl"
```
