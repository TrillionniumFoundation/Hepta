# 文本与字节分片的纯内存对照

使用 [hepta-runtime 27536d0 的 view_read](https://github.com/TrillionniumFoundation/hepta-runtime/blob/27536d056f1e61517b6e3a02358461c034c149f6/hia/native/view_read.hepta) 与 [workdir_render](https://github.com/TrillionniumFoundation/hepta-runtime/blob/27536d056f1e61517b6e3a02358461c034c149f6/hia/native/workdir_render.hepta) 原文。621 只对给定字符串做 JSON 与诊断文本格式化。610 使用已知分片、固定名称和纯内存 HVRDFX01 应答。无任何消息被投递到系统，未读取名称所指资源，也未切换工作目录。

## 数据与检查

[夹具和参考模型](samples.py) 把 621 的 7 份实际成功正文交给 610 的文本和二进制两种模式。输入含控制字符、转义符及多字节 Unicode。首片刻意停在多字节字符的首个字节之后。另测从 U+0080 至 U+10FFFF 的五个代表字符逐字节输入、空正文、65536 加 1 字节、二进制的全部 256 个字节值、不完整 UTF-8 和坏前导字节。65536 加 1 测试分两次应答，单块上限 65536。文本模式在结束时拒绝非法和未完成编码，二进制模式保留相同字节。

参考模型使用 Python 的 UTF-8 增量解码器与 Unicode 合法续字节范围预测每步状态。逐项核对位置、长度、片数、零区以及 155648 字节工作区。每一轮结束时先核对实测状态，下一步只叠加预先定义的应答和本片内容。中间返回 0xfffffff0 属交接。610 的最终值是 80 字节结果头，成功时指向工作区内的正文。621 返回 32 字节头，正文另按头中的实际长度检查。621 的诊断和两个模块的截短帧另记拒绝。

两次独立重放产生相同的 212823 字节事件台账。每轮 4 次构建、224 次 VM 与 Linux x86-64 的全字节对照，合计 33384000 字节。成功包括 610 的 31 个终态和 621 的 7 个格式化结果，另有 178 次交接、8 个拒绝。去重后新增 2 条原文路径和 2 份机器码，累计剩余从 485 降至 483。该测试只评价指定输入、状态转换与输出。

## 离线复验

使用 Python 3.12。LEDGER 是冻结的原始台账，D 是本目录。C、E、G、Q、V、X、Y、Z、A 分别指向 hia_runtime_business_examples、hia_runtime_text_entries、hia_runtime_array_entries、hia_runtime_batch_text、hia_runtime_data_forms、hia_runtime_vectors、hia_bellman_input、hia_runtime_memory_io、hia_runtime_multi_read。T 为私有临时目录，输出放在同级路径。

```text
python3.12 -IB "$D/review.py" --ledger "$LEDGER" --prior "$A/remaining.jsonl" \
  --records "$D/events.jsonl" > "$T.summary.json"
cmp "$T.summary.json" "$D/summary.json"
python3.12 -IB "$D/test_frames.py" --ledger "$LEDGER" --prior "$A/remaining.jsonl"
python3.12 -IB "$Q/receipt_ledger.py" --ledger "$LEDGER" --base "$C/remaining.jsonl" \
  --business "$C/events.jsonl" --text "$E/events.jsonl" --array "$G/events.jsonl" \
  --batch 488a155fba35f48d4858465a9248ba6573222f6e6b3dddbf5e480e2107973466 "$Q/events.jsonl" \
  --batch 073dffb368e26faefd010721e4e7338bf5e183df408d2ed29c59edee1ba74d09 "$V/events.jsonl" \
  --batch 028ac461790fda78dd66bed444884c0094a1405be6885e64ef6875709e17de61 "$X/events.jsonl" \
  --batch 34e5590ec6dc407895df7fe0aa8b1eb07d34665608f79d98f18aee1ae6e72409 "$Y/events.jsonl" \
  --batch 6697b890683c16c29dd29ffc1d24504a157795a44384cb1c389dfeea5ca18944 "$Z/events.jsonl" \
  --batch 3049413e53f3c2669725dc5c8aff9e3f560853210396e776b8718aa926b3e48f "$A/events.jsonl" \
  --batch 0eb205815c042dc8e1d478e1ae327febb852b6424d2beaa21484de8820211372 "$D/events.jsonl" > "$T.remaining.jsonl"
cmp "$T.remaining.jsonl" "$D/remaining.jsonl"
```

附加 --summary 可复算 inventory.json。重复追加本批或调换最后两批的顺序均得到相同剩余记录。[复核程序](review.py) 重建输入、输出及完整工作区，核对包含返回字的读回摘要。复核原生产物的执行结果须进行完整重放。

## 完整重放

使用[前批运行说明](../hia_runtime_entry_batch/README.md)中的可信 Linux x86-64 环境、H、R、W、F、SEED、LEDGER。H 是 Hepta 91abfa71，R 是上述 Runtime 的原始路径集。F、B 分别为 hia_runtime_entries 和 hia_runtime_entry_batch。T 为支持执行的新私有空目录。

```text
python3.12 -IB "$D/compare.py" --root "$H" --runtime "$R" --ledger "$LEDGER" \
  --compiler "$SEED" --dispatch "$W/hia-linux-x86_64/hia" --scratch "$T" \
  --first "$F" --second "$B" --base "$C" --prior "$A/remaining.jsonl" > "$T.events.jsonl"
cmp "$T.events.jsonl" "$D/events.jsonl"
```
