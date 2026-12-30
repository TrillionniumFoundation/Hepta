# 两组真实 HIA 批量文本计算链和累计覆盖清单

基于 [hepta-runtime 27536d0](https://github.com/TrillionniumFoundation/hepta-runtime/tree/27536d056f1e61517b6e3a02358461c034c149f6)。仅用固定输入在内存里验证字符串、行号和字节数组的转换。示例中的 notes 是内存报文中的标识符，不对应文件。工作只覆盖固定计算模块和宿主拼接的确定性顺序，未接入线上流程。

## 新覆盖

| 计算阶段 | 当前下标 | 历史下标 | 每条路径的成功终态 | 拒绝 |
|---|---:|---:|---:|---|
| batch_plan | 266 | 773 | 9 | 过期行号、截断报文 |
| batch_apply | 259 | 772 | 7 | 重复插入、范围重叠、截断报文 |

历史路径与对应当前路径的源码和直接产物摘要一致。四条路径独立重建和实测，按摘要只有两份不同源码和两个不同产物。每组十个场景，七个完成到两版差分渲染。包含插入、跨行替换、删除、中文、CRLF、多行载荷和两条互不相交的操作。过期行号在计划阶段终止。重复和重叠操作可先形成计划，随后在应用阶段收到完整冲突诊断。另对四条路径各做一个截断输入。

1. 263、265 分别解析单项和批量 JSON，校验嵌套请求一致。329 或 775 生成规范化行文本。267 或 767 将上述实测结果转换成计划输入。
2. 266 或 773 借助 394、395 或 777、778 解析端点、核对行标。259 或 772 用 329 或 775 检查和变换文本。仅接收固定槽位 2、3、5 的内存子调用。每次核对 HIACAL01 序号、缓冲区范围、预期子请求及返回字节，再将实际结果接回原状态。
3. 成功时把原文字节、实际编辑后文本和计划交给 262 与 268。两版差分正文完全相同，并分别对照独立计算的全文和头部。部分模块仅返回头部长度，检查覆盖随后的有效载荷和零填充。

[独立判据](oracle.py) 用 Python 行向量反向应用互不相交的操作，重建二进制布局、规范化字节偏移、行标签、差分和诊断。限定于给出的固定场景。未将示例扩展为任意编辑序列的规范。

[实测记录](events.jsonl) 和 [汇总](summary.json) 包含 16 个模块。每条路径从原件经两次直接汇编得到相同产物，并核对冻结台账。342 次 VM 与 Linux x86-64 原生调用对照包含 32 个成功终态、10 次拒绝、96 次中间请求和 204 次依赖调用。总计比较返回值、完整输出、完整工作区共 23,613,590 字节。单次 VM 限 300 万步，最高 408,993 步。两次独立重放产生完全相同的 JSONL。原生适配器和宿主保持既有信任边界，本实验没有给出普遍等价证明或内存安全证明。

## 累计清单

[receipt_ledger.py](receipt_ledger.py) 只读 JSONL，通过原台账和已审阅记录的摘要检查路径、源码、Core 和直接产物。以 126 条业务样例之后的 [541 条待补清单](../hia_runtime_business_examples/remaining.jsonl) 为起点，依次扣除文本批 18、数组批 7、本批 4。得到 [512 条待补记录](remaining.jsonl) 和 [逐批统计](inventory.json)。合并所列四批共 155 个路径、114 份不同源码、113 个不同产物。这个口径只涉及指定批次。

依赖、拒绝、中间请求和重复路径不会增加覆盖。263、265 在本批只记为依赖，未计入并行批次。此前 500 仅用作共享表。相同摘要的不同路径必须各有自己的实测记录才扣除。跨批出现相同路径时只扣一次。即使台账中存在其他同摘要路径也不会自动外推。

## 离线复核

使用 Python 3.12。D 为此目录，LEDGER 为冻结的 791 条原始台账，C、E、G 分别指向 hia_runtime_business_examples、hia_runtime_text_entries、hia_runtime_array_entries。T 为私有临时目录，输出均保存到其同级位置。只核对归档和去重可运行以下步骤。

```text
python3.12 -IB "$D/review.py" --ledger "$LEDGER" --records "$D/events.jsonl" > "$T.summary.json"
cmp "$T.summary.json" "$D/summary.json"
python3.12 -IB "$D/test_batch.py" --ledger "$LEDGER" --base "$C/remaining.jsonl"
python3.12 -IB "$D/receipt_ledger.py" --ledger "$LEDGER" --base "$C/remaining.jsonl" \
  --business "$C/events.jsonl" --text "$E/events.jsonl" --array "$G/events.jsonl" \
  --batch 488a155fba35f48d4858465a9248ba6573222f6e6b3dddbf5e480e2107973466 "$D/events.jsonl" > "$T.remaining.jsonl"
cmp "$T.remaining.jsonl" "$D/remaining.jsonl"
```

[复核程序](review.py) 使用 --new-only 可仅输出本批四条主记录。累计脚本接受数组批完整文件或其 --new-only 七条子集，--summary 输出逐批统计，--business 可省略，此时不统计含首批 126 条的合计。继续合并时可在上一命令增加多组 --batch SHA256 EVENTS.jsonl。每组指定经独立语义审阅的记录和预先确认的摘要。后续批次各检查需明确 role，成功样例为 positive 并有 ABI、初始和回读摘要、实际比较字节数、步数与普通返回值。只有冻结的文本批使用无 role 的旧格式。累计脚本仅核对记录格式与计数，新增批次的语义结论仍须由其专用判据提供。

## 完整重放

使用 [前批运行说明](../hia_runtime_entry_batch/README.md) 中的可信 Linux x86-64 环境、H、R、W、F、SEED、LEDGER。H 是 Hepta 91abfa71，R 是上述 Runtime 的原始路径集。F、B 分别为 hia_runtime_entries 和 hia_runtime_entry_batch。T 为支持执行的新私有空目录。

```text
python3.12 -IB "$D/pipeline.py" --root "$H" --runtime "$R" --ledger "$LEDGER" \
  --scratch "$T" --compiler "$SEED" --dispatch "$W/hia-linux-x86_64/hia" \
  --first "$F" --second "$B" --base "$C" > "$T.events.jsonl"
cmp "$T.events.jsonl" "$D/events.jsonl"
```

离线复核可重新推导每一阶段的请求、有效输出、初始状态和每次子调用的连接。中间工作区只保留摘要。核对完整工作区的实际字节必须运行 [完整重放](pipeline.py)。
