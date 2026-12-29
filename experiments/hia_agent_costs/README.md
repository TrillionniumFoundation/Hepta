# 根据调用上下文评估五个机器计划

这是面向可信开发机的显式建议接口。运行中的服务和发布选择保持不变。[本地 MCP](../../examples/hia_assembler/agent_bridge/README.md) 新增可选参数 `--costs`。Agent 先通过 `hia_asm_guide` 读取 costs.profile 和 costs.example，再通过 `hia_asm_costs` 提交建议。该工具不接收程序、文件路径或命令行。需要汇编时仍须通过普通验证入口。

## 适用范围

[五组对象](../hia_multi_leaf/native/links.json)是有两个至六个 u8 参数的加减函数。每一位对应一组固定的普通映像与优化映像。主机型号、十个映像、Core、统计方法与打分工具摘要都进入配置标识。调用者必须确认配置适用。工具不能远程辨识用户机器。统计来自[第一轮](../hia_multi_leaf/run1.json)各 24 组配对时间差的最小值。这是样本统计量，没有置信下界保证。

每个批次为 1,048,576 次调用。chain 表示调用依赖上一次结果，free 表示相互独立。预期次数由 Agent 填写。选择非空集合时扣一次公共开销和每项增量开销。应包括增量规划、构建、验证、切换和回退成本，已发生且各方案相同的开销不影响排名。任一开销为 null 时建议保留原版。满足总预算、变更数量限制的方案按净节省最大优先，其次为变更较少、付费较低和掩码较小。空集始终可行，净收益相同的改动不会替换空集。

[HIA 评分器](score.hepta)读取小端二进制 HIACOST1，随后是 3 个 u64 字段和 5 行各 5 个 u64。头部给出最大变化数、总预算及公共开销。每行给出 chain 与 free 的批次数、对应每批节省和增量开销。共 232 字节。回复为 32 行各 4 个 u64，按掩码从小到大给出变化数、付费、节省及是否可行。最大节省小于 10×2^48 ns，最大付费不超过 6×2^40 ns。主机重算所有字段，使用有符号净收益并排序。任何分歧拒绝整次评估。服务只执行固定工具，未调用生成的用户代码。

这是一个五个独立决策的可穷举模型。真实跨函数内联、缓存、并发和代码位置可能使可加假设失效。未在混合业务流中测量预算，模型不能决定上线。

## 冻结预测与新测量协议

[预测](forecast.json) 在新测量之前固定，SHA-256 为 `16cc333550643ce2ce7ad8928b2418ff23382314d6d54fc932da418e0146e7a6`。12 项合成上下文中，2 项缺价，10 项可比较。实测时固定[程序](../hia_multi_leaf/measure.py)、全部映像、调用者、工具链、处理器及样本定义。新一轮仅允许计时变化。[重算](reprice.py)保持预测及未来流量假设不变，代入新的配对最小值，允许负差值。记录最佳掩码改变次数与原建议净值变负的次数。保留全部上下文。

[第二轮旧数据](known-reprice.json)已在设计上下文时看过。10 项有定价的上下文中，6 项维持原选择，2 项原建议在重算后净值为负。该结果仅作诊断。

```sh
D=examples/hia_assembler/agent_bridge
C=experiments/hia_agent_costs
python3.12 -IB "$D/trial_cost.py" "$CLASSIC" "$FUSED" > /tmp/hia-forecast.json
cmp /tmp/hia-forecast.json "$C/forecast.json"
python3.12 -IB "$C/reprice.py" experiments/hia_multi_leaf/run2.json
```

## 新一轮与混合调用

[预测提交](https://github.com/TrillionniumFoundation/Hepta/commit/9e50e96e4344101501e83a5ab6efc798e7b77f0b)之后在同一台 Ryzen AI MAX+ 395 上重测。新[原始记录](held-1.json)的十个 HIA 映像、Rust 和 C++ 对照、五个调用程序、处理器、版本、编译参数与返回值均与校准记录一致。[重算结果](held-1-reprice.json)中 6/10 项选择相同，原建议在 switch 和 tight 上的净节省由正转负，分别为 −692,269 和 −1,255,507 ns。这仍然是按单独计时推算的净值。

[混合协议](context.py)固定前述六项非空建议及[调用顺序和批次数](context.json)。first 使用原预测，guard 在三个观测配置中最大化最差净收益。固定选择后才开始[混合实测](mix.py)。六条路径依次为普通 HIA、first、guard、全部改写、Rust、C++。全部改写只用于无约束性能对照。所有二十份共享库必须逐字节匹配此前记录才会被装入。进入计时前检查各函数两种模式。每组测量覆盖一个完整序列，10 类批次轮流运行，每批重置依赖链。12 轮中每个位置出现每种路径两次，轮转测试顺序并逐轮验证结果。

主要记录每组相对普通版的配对时间差，中位数和最小值均扣除事先给定的费用。选择空集实际为零改动，另保留两次执行的计时噪声。对全部改写、Rust 和 C++ 只比较原始调用开销。预测预算为合成设定，尚未计时生产环境中的构建和切换。

```sh
python3.12 -IB "$C/context.py"
python3.12 -IB -c 'import base64,json,pathlib,sys
print(json.dumps([base64.b64encode(pathlib.Path(p).read_bytes()).decode() for p in sys.argv[1:]]))' \
  "$VERIFIED_IMAGES" "$C/context.json" | python3.12 -IB "$C/mix.py"
```

## 两轮混合实测

[第一轮](mix1.json)和[第二轮](mix2.json)在上述[冻结协议](https://github.com/TrillionniumFoundation/Hepta/commit/eb6c9c63d8df06e286373bee78b8ce5be1c1a99c)之后执行。六种任务、每轮十二次、六条路径共 864 个时间段，包含 36,238,786,560 次受计时调用。每组输出与各函数独立参考值组合出的结果相同。用 `python3.12 -IB experiments/hia_agent_costs/compare_mix.py` 重算[统计](mix-summary.json)。

下表每行有 24 组配对数据。节省单位为毫秒，取普通版和候选的时间差再扣预设增量费用的中位数。选择原版时决策净值为零。第一列数字表示按入参数量排列的位掩码，十进制的 17 代表二参和六参函数。

| 任务 | first → guard | first 净节省 | guard 净节省 | guard 的最差净节省 |
|---|---|---:|---:|---:|
| all | 31 → 31 | 63.79 | 63.61 | 53.55 |
| focused | 17 → 17 | 113.85 | 114.68 | 70.42 |
| independent | 5 → 20 | 19.54 | 27.57 | −0.23 |
| mixed | 11 → 28 | 7.70 | 13.18 | 9.23 |
| switch | 1 → 0 | −0.67 | 0 | 0 |
| tight | 2 → 0 | −0.94 | 0 | 0 |

同一掩码在两条路径各运行一次，因此同组也会有噪声。independent 有 1/24 组扣费后为负。表中的保留选择仍记录二次运行普通版的实测波动。若采用「每次观测都需净收益为正」的条件，则应当让 independent 暂缓。这是看到这组数据后设置的筛选条件，须用独立任务再确认。

在无预算约束的 raw 调用中，全改写版相对普通 HIA 的中位时间比为 0.53743，胜 144/144。相对 Rust 为 1.00065，胜 66/144。相对 C++ 为 1.00004，胜 71/144。接近 1 的结果受噪声影响。这里的跨语言数字只适用于这五个独立动态库函数和此 CPU，不能外推全程序的优化水平。

[二进制边界测试](check_score.py)在两个编译器产生相同工具后，检查 131 组请求、4,192 行结果和 32 组原生拒绝。覆盖所有 28 个整数的超限值、零、上界、长度、版本以及确定种子生成的混合取值。详见[记录](boundaries.json)。复验命令为 `python3.12 -IB experiments/hia_agent_costs/check_score.py "$CLASSIC" "$FUSED"`。

[Agent 调用方](../../examples/hia_assembler/agent_bridge/portfolio.py)把保留规则和机制校验串起来。推荐用 [MCP 入口说明](../../examples/hia_assembler/agent_bridge/README.md)中的命令重放。该筛选规则根据上述两轮实测得出，需要全新数据评估其泛化。
