# Bellman 的公开 JSON、私有输入和类型化输出

上一批发现的字段顺序差异发生在私有输入层。按 [hepta-runtime 27536d0 的公开示例](https://github.com/TrillionniumFoundation/hepta-runtime/blob/27536d056f1e61517b6e3a02358461c034c149f6/experiments/weight/native_bellman_20261105/SCHEMA.md#L8-L31)直接拼 HBLPAR01，两个参数模块均返回 0xfffffffd。先经过仓内现成的 HIA JSON 规范化模块后，两条路径均通过。示例三个状态的价值依次为 2、4、3，动作依次为 STOP、SUBMIT_1、WAIT，符合原文预期。

## 哪一层要求排序

| 层级 | 对字段顺序的要求 | 依据 |
|---|---|---|
| 公开请求 | 公开示例用 kind、branches 的顺序，结构声明未要求调用者将对象字段排序。动作槽和分支数组顺序有意义 | [公开结构](https://github.com/TrillionniumFoundation/hepta-runtime/blob/27536d056f1e61517b6e3a02358461c034c149f6/src/mcp/weight_bellman.rs#L40-L77) |
| 私有参数输入 | 私有 Start 帧要求规范 JSON。HBLPAR01 消费者逐对象比较解码后的相邻键，要求严格递增，重复键也不符合条件 | [私有接口](https://github.com/TrillionniumFoundation/hepta-runtime/blob/27536d056f1e61517b6e3a02358461c034c149f6/hia/runtime_support/bellman_port/PORT_ABI.md#L47-L54)及[参数源](https://github.com/TrillionniumFoundation/hepta-runtime/blob/27536d056f1e61517b6e3a02358461c034c149f6/hia/runtime_support/bellman_port/source/native/bellman_params_callable.hepta)中的 f40、f9 |
| 类型化输出 | HBCMTRES 的正文按 Rust 类型声明顺序序列化。浮点字段以浮点数表示，整数索引保持整数。这里摘要的输入是类型化正文 | [原始实现](https://github.com/TrillionniumFoundation/hepta-runtime/blob/27536d056f1e61517b6e3a02358461c034c149f6/src/mcp/weight_bellman.rs#L268-L284)及[写入协议](https://github.com/TrillionniumFoundation/hepta-runtime/blob/27536d056f1e61517b6e3a02358461c034c149f6/hia/runtime_support/bellman_port/worker-source/native/bellman_timed_commitment_abi.md) |

上述三层由[固定版本清单](reference.json)标识。公开示例的正文保留在 [contract.py](contract.py) 的 SPEC_RAW。没有对真实服务入口作行为推断。

## 生成输入

用 [serde_json.hepta](https://github.com/TrillionniumFoundation/hepta-runtime/blob/27536d056f1e61517b6e3a02358461c034c149f6/hia/native/serde_json.hepta) 或 [serde_json_span.hepta](https://github.com/TrillionniumFoundation/hepta-runtime/blob/27536d056f1e61517b6e3a02358461c034c149f6/hia/native/serde_json_span.hepta) 处理对象。两者都接受 HSJVAL01 的模式 1。将其实际输出前 n 字节按小端格式封装，n 必须是有效的返回长度。数组保持原顺序。对于本例，继续动作的对象键依次为 branches、kind，分支内键依次为 fee、probability、reward、successor。公开请求可以使用原示例顺序。

```python
from struct import pack

value_frame = b'HSJVAL01' + pack('<QQ', 1, len(source)) + source
# 在固定的 HIA JSON 模块上计算 value_frame，取得 n 和 output。
if not 0 < n <= len(output):
    raise ValueError("JSON conversion failed")
body = output[:n]
param_frame = b'HBLPAR01' + pack('<7Q', 1, len(body), 0, 0, 0, 0, 0) + body
```

可选的 [framing.py](framing.py) 只封装标准输入字节。serde 接收原 JSON，params 接收上一步取得的有效正文。该辅助工具拒绝重复键，params 也拒绝未排序的对象。它不执行程序，不承担完整 schema 验证。下方完整重放直接调用上述两份 HIA 模块，宿主只拼接报文和独立计算预期值。

## 覆盖与边界

- 两条 HIA 路径各完成四个分支字段的 24 种排列测试。规范化后的请求和 HIA 参数解码结果都一致。另有公开示例及五组图完成数值和类型化输出对照。
- 271、665 生成完整类型化正文及其格式字段。659、669 用确定性整数代替实际时钟，在单状态图和原示例上分别经过 41、189 次中间写入，每一步核对已写前缀、待写片段和序号。终态与普通版本逐字节一致。
- Python 参考用标准库 hashlib 检查原文规定的公开数据摘要。实现来源固定为该版本公开的 weight_bellman.rs。结果格式器接收实际 HIA 数值结果及类型化记录。时间字段固定为 0.5 秒，仅用于数值序列化对照，不提供部署身份、生产资格或性能证据。
- 12 个模块各直接重建两次，核对规范 Core 和机器码。两轮独立重放生成相同 [events.jsonl](events.jsonl)。每轮 628 次 VM 与 Linux x86-64 原生逐字节对照，含 16 个新增正例调用、4 次拒绝、4 次初始化、460 次中间请求及 144 次依赖调用。比较 48,089,552 字节，单次 VM 最高 1,738,451 步，限额 300 万步。[汇总](summary.json)仅适用于这些输入。

本批新增四条路径。271 与 665 同源，合计三种新增源码和三种新增产物。七批累计 173 条路径、129 份不同源码和 128 个产物。见[逐批统计](inventory.json)和[剩余 494 条](remaining.jsonl)。已计入早期批次的辅助模块均不重复计数。

## 离线复验

使用 Python 3.12。LEDGER 是冻结的原始台账，D 是本目录。C、E、G、Q、V、X 分别指向 hia_runtime_business_examples、hia_runtime_text_entries、hia_runtime_array_entries、hia_runtime_batch_text、hia_runtime_data_forms、hia_runtime_vectors。T 为私有临时目录，输出放在同级路径。

```text
python3.12 -IB "$D/review.py" --ledger "$LEDGER" --prior "$X/remaining.jsonl" --vectors "$X" \
  --records "$D/events.jsonl" > "$T.summary.json"
cmp "$T.summary.json" "$D/summary.json"
python3.12 -IB "$D/test_input.py" --ledger "$LEDGER" --prior "$X/remaining.jsonl" --vectors "$X"
python3.12 -IB "$Q/receipt_ledger.py" --ledger "$LEDGER" --base "$C/remaining.jsonl" \
  --business "$C/events.jsonl" --text "$E/events.jsonl" --array "$G/events.jsonl" \
  --batch 488a155fba35f48d4858465a9248ba6573222f6e6b3dddbf5e480e2107973466 "$Q/events.jsonl" \
  --batch 073dffb368e26faefd010721e4e7338bf5e183df408d2ed29c59edee1ba74d09 "$V/events.jsonl" \
  --batch 028ac461790fda78dd66bed444884c0094a1405be6885e64ef6875709e17de61 "$X/events.jsonl" \
  --batch 34e5590ec6dc407895df7fe0aa8b1eb07d34665608f79d98f18aee1ae6e72409 "$D/events.jsonl" > "$T.remaining.jsonl"
cmp "$T.remaining.jsonl" "$D/remaining.jsonl"
```

附加 --summary 可复算 inventory.json。重复追加本批或调换最后两批的顺序均得到相同剩余记录。[复核程序](review.py) 重建固定输入、完整预期输出和写入边界，检查每次写入覆盖的字节范围连续。中间工作区只保留摘要，复核实际的已写前缀、待写片段和完整工作区须执行重放。

## 完整重放

使用[前批运行说明](../hia_runtime_entry_batch/README.md)中的可信 Linux x86-64 环境、H、R、W、F、SEED、LEDGER。H 是 Hepta 91abfa71，R 是上述 Runtime 的原始路径集。F、B 分别为 hia_runtime_entries 和 hia_runtime_entry_batch。T 为支持执行的新私有空目录。

```text
python3.12 -IB "$D/compare.py" --root "$H" --runtime "$R" --ledger "$LEDGER" \
  --compiler "$SEED" --dispatch "$W/hia-linux-x86_64/hia" --scratch "$T" \
  --first "$F" --second "$B" --base "$C" --prior "$X/remaining.jsonl" --vectors "$X" > "$T.events.jsonl"
cmp "$T.events.jsonl" "$D/events.jsonl"
```
