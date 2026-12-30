# 有限有向无环图的 Bellman 规划与格式对照

基于 [hepta-runtime 27536d0](https://github.com/TrillionniumFoundation/hepta-runtime/tree/27536d056f1e61517b6e3a02358461c034c149f6) 的原版 HIA 数值程序，使用 32 组固定图，共 100 个状态。8 组走两套完整数学计算链，另 24 组直接走两条数值核心。所有输入都是独立构造的普通数值和内存数据。没有实际计时、读取模型、推断真实环境或运行在线业务。

| 计算步骤 | 台账下标 | 实测范围 |
|---|---|---|
| 参数序列化 | 657、663 | 手工规定六个动作槽，比较有序 JSON 到 HIABELL1 的完整二进制输出 |
| 规划 | 272、666 | 两条路径各计算 32 组正例，另拒绝零状态、无动作、引用非前驱和概率和不符 |
| 带时钟输入的规划 | 660、670 | 各计算 8 组。以固定整数应答每次暂停，检验中间帧及最终 HIABPLN1 与普通核心逐字节一致 |
| 诊断 | 662 | 用两版参数模块的五种实际错误结果重建完整文本 |
| 结果序列化 | 658、668 | 对照所有状态、浮点分值、预算和完整 JSON 文本，同时检查截断拒绝 |
| 时间差换算 | 667 | 用合成时间检查纳秒与 binary64 秒的换算。此前已有正例，作为依赖排除 |

两套组合分别使用 657、272、660、658 和 663、666、670、668。组合由[离线驱动](stages.py)按相同 ABI 串接，只供交叉对照。667 和 662 在两套中共享。HBTMIN01、HBTMEF01 与 HBTMAK01 都只是内存记录。每个阶段传给下游的计算结果先与独立参考值核对。结果格式器要求的 HBCMTRES 不透明来源字段在本实验中固定为零，作为格式占位。未运行来源承诺生成或认证模块，不能据此验证结果来源、模型决策或生产适用性。

## 正确性与范围

[参考程序](dags.py) 用有理数计算每个动作的收益。每个非零概率分支按给定顺序累加概率乘以子状态值加奖励再扣费用的结果。检查每一步中间值都能用 binary64 精确表示。并列时取最靠前的合法动作。按接口规定以 binary64 计算归一化分差，另核对恰好并列、接近并列、分支数、零概率、残差和计费单位。

第二种判据直接枚举每张图的所有完整动作组合，共 2,355 组，逐一计算每个选择下的各状态收益。枚举结果与动态规划在合法动作掩码、首个最优动作、最大值和各动作分值上一致。范围仅限这些小型有限图，对任意浮点输入、任意规模、规划最优性或计时可靠性不作推广。

在同一份两状态 JSON 上，两个参数模块都接受按字段排序的编码，并对本例另一种字段顺序返回 0xfffffffd。两份 JSON 经 Python 解析为同一对象。[回归检查](test_vectors.py) 单独核对该事实，避免把这两次拒绝计入正例。是否要求排序需对照上游接口约定，本实验未修改输入语言。

## 覆盖与复验

从[前批 507 条待补清单](../hia_runtime_data_forms/remaining.jsonl)中新增 9 条路径。272 和 666 分别实测，源码、产物都相同。本批去重后新增 8 份源码和 8 个产物。指定六批合计 169 条路径、126 份不同源码、125 个不同产物，见[逐批统计](inventory.json)和[剩余 498 条](remaining.jsonl)。不计未列入累计台账的其他批次。

[完整重放](compare.py) 对每个模块从原件直接装配两次，比较规范 Core、机器码和冻结台账。两轮独立重放生成完全相同的 [events.jsonl](events.jsonl)。每轮 VM 与 Linux x86-64 原生程序共 306 次完整逐字节对照，包含 124 次正例、22 次拒绝、128 次中间请求、16 次初始化和 16 次依赖调用。比较 u32、完整输出和工作区共 13,526,216 字节。单次 VM 限 300 万步，最高 890,979 步。合成时钟值不衡量执行速度。详见[汇总](summary.json)。

## 离线复验

使用 Python 3.12。LEDGER 是冻结的原始台账，D 是本目录。C、E、G、Q、V 分别指向 hia_runtime_business_examples、hia_runtime_text_entries、hia_runtime_array_entries、hia_runtime_batch_text、hia_runtime_data_forms。T 为私有临时目录，输出放在同级路径。

```text
python3.12 -IB "$D/review.py" --ledger "$LEDGER" --prior "$V/remaining.jsonl" \
  --records "$D/events.jsonl" > "$T.summary.json"
cmp "$T.summary.json" "$D/summary.json"
python3.12 -IB "$D/test_vectors.py" --ledger "$LEDGER" --prior "$V/remaining.jsonl"
python3.12 -IB "$Q/receipt_ledger.py" --ledger "$LEDGER" --base "$C/remaining.jsonl" \
  --business "$C/events.jsonl" --text "$E/events.jsonl" --array "$G/events.jsonl" \
  --batch 488a155fba35f48d4858465a9248ba6573222f6e6b3dddbf5e480e2107973466 "$Q/events.jsonl" \
  --batch 073dffb368e26faefd010721e4e7338bf5e183df408d2ed29c59edee1ba74d09 "$V/events.jsonl" \
  --batch 028ac461790fda78dd66bed444884c0094a1405be6885e64ef6875709e17de61 "$D/events.jsonl" > "$T.remaining.jsonl"
cmp "$T.remaining.jsonl" "$D/remaining.jsonl"
```

附加 --summary 可复算 inventory.json。重复追加本批或调换最后两批的顺序均得到相同剩余记录。[复核程序](review.py) 重建每次请求和完整预期输出，按顺序重建时钟输入和输出工作区，并核对普通数值核心成功时的工作区。其余调用的工作区只保留摘要，复核完整字节须重放。

## 完整重放

使用[前批运行说明](../hia_runtime_entry_batch/README.md)中的可信 Linux x86-64 环境、H、R、W、F、SEED、LEDGER。H 是 Hepta 91abfa71，R 是上述 Runtime 的原始路径集。F、B 分别为 hia_runtime_entries 和 hia_runtime_entry_batch。T 为支持执行的新私有空目录。

```text
python3.12 -IB "$D/compare.py" --root "$H" --runtime "$R" --ledger "$LEDGER" \
  --compiler "$SEED" --dispatch "$W/hia-linux-x86_64/hia" --scratch "$T" \
  --first "$F" --second "$B" --base "$C" --prior "$V/remaining.jsonl" > "$T.events.jsonl"
cmp "$T.events.jsonl" "$D/events.jsonl"
```
