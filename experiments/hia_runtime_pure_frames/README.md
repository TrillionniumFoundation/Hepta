# Source map JSON、位置查询和完整报告的离线对照

固定使用 [hepta-runtime 27536d05](https://github.com/TrillionniumFoundation/hepta-runtime/tree/27536d056f1e61517b6e3a02358461c034c149f6) 原件。输入是 [samples.py](samples.py) 产生的 v3 声明，只涉及合成字符串和位置。没有 JavaScript 正文，不打开源文件，不解析 URL。位置含义仅限给定的映射声明，无法据此证明源文件和生成代码具有相同语义。

## 同一帧的两条消费路径

248 把 JSON 对象或位置数组解析为 HSRQ0001。独立模型重算整个 128 字节头和 UTF-8 正文，先与真实输出对照，再把同一份实际字节同时交给 231 和相应的分析阶段。

| 输入 | 处理路径 | 最终验收 |
|---|---|---|
| 单个映射 | 238 生成 HSRP0001，再交给 229 | HSRJ0001 内完整 JSON |
| 含一节的索引映射 | 242 生成 HSIX0001，再交给 247 | 同一报告格式，含节偏移与节指针 |

两种路径都逐字节检查 231 的 192 字节结果是否与分析帧内嵌段一致。对原始数据的 SHA-256 独立复算。对分析摘要仅作模块间一致性检查。原始声明使用两个固定单段，AAAAA 对应五个零增量，EACCA 对应 2、0、1、1、0。按增量独立计算原始行列、生成行列和节偏移，检查正好命中与后一列查询，后者仍须回到上一条记录，不允许插值。检查返回的请求位置、匹配位置、原始位置、名字、源名、计数及 summary、sources、names、mappings 四类页。只读复核可从回执中的 Base64 数据重建去尾零前的完整输出区，逐段复查交接。回执只含输入摘要和合成数据，不含程序二进制。

## 执行范围

沿用指定版本业务批次的 maps.py 适配器，分别给 238、242、247 配置 3、2、1 MiB 的 VM 堆上限。对 238 和 242 还记录初始 1 MiB 上限的堆预算失败，未将该失败算作原生执行。每次刻意扩充只限此测试的 VM。核对每次 VM 堆峰值、分配与释放平衡。三份 ELF 原件使用已有静态绑定，另三份直接使用平铺机器码。两个独立目录各完整重跑，原文、Core、产物和记录分别复核。VM 与 Linux x86-64 原生对照包含返回字、输出区和工作区。

每轮包括 6 条原件、12 次组装和 132 次调用。32 个非空 JSON 输入对应 16 种不同请求帧及 16 种完整结果，每对不同 JSON 表达的二进制结果完全相同。另有 4 个错误输入，覆盖字段缺失和集合名错误。只有下游报告完整且坐标和页一致后才保存正例。231、238、242、247、229 的 96 次调用仅列依赖。已验证的 248 新增一条路径。

每轮对照 16,384,528 字节，回执完全一致。承接 P4 的 399 条清单，剩余 398 条，累计含业务批次 269 条路径、208 份原文和 207 份机器码。

## 离线复验

使用 Python 3.12。LEDGER 是冻结的原始台账，D 是本目录。C、E、G、Q、V、X、Y、Z、A、J、K、L、M、N、O、P0、P1、P2、P3、P4 分别指向 hia_runtime_business_examples、hia_runtime_text_entries、hia_runtime_array_entries、hia_runtime_batch_text、hia_runtime_data_forms、hia_runtime_vectors、hia_bellman_input、hia_runtime_memory_io、hia_runtime_multi_read、hia_runtime_view_frames、hia_runtime_render_schema、hia_runtime_profile_replay、hia_runtime_frame_families、hia_runtime_record_streams、hia_runtime_fields、hia_runtime_envelopes、hia_runtime_projections、hia_runtime_window_replay、hia_runtime_data_chains、hia_runtime_pure_catalog。T 为私有临时目录，输出放在同级路径。

```text
python3.12 -IB "$D/review.py" --ledger "$LEDGER" --prior "$P4/remaining.jsonl" \
  --records "$D/events.jsonl" > "$T.summary.json"
cmp "$T.summary.json" "$D/summary.json"
python3.12 -IB "$D/test_frames.py" --ledger "$LEDGER" --prior "$P4/remaining.jsonl"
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
  --batch 8537f30dce1265019b197f3e0022e29b26288b18f488b7c94ff34c6a264f9540 "$D/events.jsonl" > "$T.remaining.jsonl"
cmp "$T.remaining.jsonl" "$D/remaining.jsonl"
```

附加 --summary 可复算 inventory.json。重复追加本批或调换最后两批的顺序均得到相同剩余记录。[复核程序](review.py) 重建输入、预期输出和返回字，核验有效区与各模块回执。复核实际执行及工作区变化须进行完整重放。

## 完整重放

使用[前批运行说明](../hia_runtime_entry_batch/README.md)中的可信 Linux x86-64 环境、H、R、W、F、SEED、LEDGER。H 是 Hepta 91abfa71，R 是上述 Runtime 的原始路径集。F、B 分别为 hia_runtime_entries 和 hia_runtime_entry_batch。T 为支持执行的新私有空目录。

```text
python3.12 -IB "$D/compare.py" --root "$H" --runtime "$R" --ledger "$LEDGER" \
  --compiler "$SEED" --dispatch "$W/hia-linux-x86_64/hia" --scratch "$T" \
  --first "$F" --second "$B" --base "$C" --prior "$P4/remaining.jsonl" > "$T.events.jsonl"
cmp "$T.events.jsonl" "$D/events.jsonl"
```
