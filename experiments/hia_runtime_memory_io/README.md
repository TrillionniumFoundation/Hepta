# 纯内存的字节、JSON 和整数偏移适配

在 [hepta-runtime 27536d0 的原生模块](https://github.com/TrillionniumFoundation/hepta-runtime/tree/27536d056f1e61517b6e3a02358461c034c149f6/hia/runtime_support/binary_inode/native) 上，本批新增 7 个路径、7 个源码摘要和 7 个机器码摘要。前一批剩余 494 条，本批后剩余 487 条。686 与 687 是已经覆盖的解码模块，只标为依赖。所有模块共用 f0(readbuf, mutbuf, mutbuf) → u32 接口。固定夹具只包含数据字节、整数和字符串，名称字段无实际目标。没有打开、读取或写入任何名称所指的资源。

## 实际数据流

[固定输入与参考计算](samples.py) 使用前一步的实测输出组装后一步的输入。Python 负责固定测试数据、字段提取、帧头和独立判据。逐段校验所有输出字节后再交给下一段。用两次独立重放验证 245702 字节的 events.jsonl 完全相同。

| 原文索引 | 纯计算部分 | 正例 |
|---|---|---:|
| 695 | HINPVQ01 只用模式 1，将二进制转为带引号的 Base64 | 14 |
| 690 | 从类型化字符串严格解码，逐字节比较原始数据 | 14 |
| 700 | 组装 JSON，覆盖数据字段有值或缺省、标签转义及 Unicode | 15 |
| 704 | 把类型化值还原为 UTF-32LE 中间文本 | 37 |
| 691 | 从 UTF-32LE 生成最终 JSON，检查类型、真值和内容 | 37 |
| 694 | 将整数转换为有符号 64 位偏移 | 9 |
| 709 | 先加 5，再检验结果的有符号 64 位范围 | 9 |

14 组数据覆盖 Base64 的三种尾块、二进制零、非 ASCII 以及 15/16/17 和 63/64/65 字节相邻长度。695 的实测正文经 686 和 687 两段 HIA 解码形成的 HPYJSR01 直接交给 690。另取同一字符串作为 700 的数据字段，输出再经 686、687、704、691 还原，逐字节核对最终 JSON 并再次解码比对原数据。23 组值覆盖布尔值、整数边界、1.25、负零、控制字符、数组和对象。整数偏移只做数值计算，没有真实读写操作。

每次重放对 9 份原文分别构建两次，核对 Core、原台账固定的 flat 映像及实际产物。VM 和 Linux x86-64 比较返回字、整个输出区与工作区共 9,570,968 字节。294 次调用包含 135 个正例、43 个拒绝对照、116 个依赖调用。拒绝涵盖 7 个截短帧、尾逗号、7 个 Base64 诊断和 28 个类型或数值范围诊断。带正文的错误逐字节匹配 Python 3.12 的错误类型与说明或明确的 C long 越界消息，截短帧及尾逗号返回 0xffffffff，输出区全零。以上只覆盖指定数据分布、消息模式和返回格式。

## 离线复验

使用 Python 3.12。LEDGER 是冻结的原始台账，D 是本目录。C、E、G、Q、V、X、Y 分别指向 hia_runtime_business_examples、hia_runtime_text_entries、hia_runtime_array_entries、hia_runtime_batch_text、hia_runtime_data_forms、hia_runtime_vectors、hia_bellman_input。T 为私有临时目录，输出放在同级路径。

```text
python3.12 -IB "$D/review.py" --ledger "$LEDGER" --prior "$Y/remaining.jsonl" \
  --records "$D/events.jsonl" > "$T.summary.json"
cmp "$T.summary.json" "$D/summary.json"
python3.12 -IB "$D/test_io.py" --ledger "$LEDGER" --prior "$Y/remaining.jsonl"
python3.12 -IB "$Q/receipt_ledger.py" --ledger "$LEDGER" --base "$C/remaining.jsonl" \
  --business "$C/events.jsonl" --text "$E/events.jsonl" --array "$G/events.jsonl" \
  --batch 488a155fba35f48d4858465a9248ba6573222f6e6b3dddbf5e480e2107973466 "$Q/events.jsonl" \
  --batch 073dffb368e26faefd010721e4e7338bf5e183df408d2ed29c59edee1ba74d09 "$V/events.jsonl" \
  --batch 028ac461790fda78dd66bed444884c0094a1405be6885e64ef6875709e17de61 "$X/events.jsonl" \
  --batch 34e5590ec6dc407895df7fe0aa8b1eb07d34665608f79d98f18aee1ae6e72409 "$Y/events.jsonl" \
  --batch 6697b890683c16c29dd29ffc1d24504a157795a44384cb1c389dfeea5ca18944 "$D/events.jsonl" > "$T.remaining.jsonl"
cmp "$T.remaining.jsonl" "$D/remaining.jsonl"
```

附加 --summary 可复算 inventory.json。重复追加本批或调换最后两批的顺序均得到相同剩余记录。[复核程序](review.py) 重建固定输入、完整预期输出并核对相邻阶段输入摘要。复核真实产物与完整工作区须执行重放。

## 完整重放

使用[前批运行说明](../hia_runtime_entry_batch/README.md)中的可信 Linux x86-64 环境、H、R、W、F、SEED、LEDGER。H 是 Hepta 91abfa71，R 是上述 Runtime 的原始路径集。F、B 分别为 hia_runtime_entries 和 hia_runtime_entry_batch。T 为支持执行的新私有空目录。

```text
python3.12 -IB "$D/compare.py" --root "$H" --runtime "$R" --ledger "$LEDGER" \
  --compiler "$SEED" --dispatch "$W/hia-linux-x86_64/hia" --scratch "$T" \
  --first "$F" --second "$B" --base "$C" --prior "$Y/remaining.jsonl" > "$T.events.jsonl"
cmp "$T.events.jsonl" "$D/events.jsonl"
```
