# 批量计算上下文对应的机器计划

[plan.hepta](plan.hepta) 在 HIA 中逐个枚举同一组五个表达式的 32 个子集。调用方提供三组测量，每组记录串行依赖与独立调用的预计节省。对每个子集，在每一组内先计算总收益，再从三个总数中取最小值，扣除一次共用费用和本次所选项目的费用。它保留符合预算和最大变更数的最高正收益，平局依次选择变更更少、费用更低、掩码更小的子集。空集费用和收益均为零。这个模型不考虑五个表达式之外的其他代码、非线性交互或未来测量的变化。

## 输入与输出

一个标准输入流由 1 至 2,674 个完整的 392 字节帧组成。每个整数都按 8 字节小端无符号数编码，所有耗时都以纳秒计。

| 字节位置 | 数据与限制 |
|---|---|
| 0 至 7 | ASCII 标记 HIAPLAN1 |
| 8、16、24 | 变更上限 5、预算上限 2^43、共用开销上限 2^40 |
| 32 + 72i | 第 i 项串行批数、独立批数、该项开销。批数上限 65,536，开销上限 2^40 |
| 56 + 72i | 按组排列的三对预计节省。每对均为串行和独立批次各一项，上限 2^32−1 |

输出为每帧 32 字节，依次为掩码、变更数、总开销和所选子集的三组最小毛节省。任何帧出错时整批失败，不返回部分决定。Python [调用端](batch_plan.py)使用已有的五个精确映像和 AMD Ryzen AI MAX+ 395 的三组记录，逐个复核选择。每批对应 1,048,576 次函数调用。缺失费用保留原有代码。其他 CPU 应重新测量。ARM64 测试只校验相同输入的计算结果。

## 复现

P 是有 Z3 的 Python 3.12。X 是 x86-64 的 borrowed，A 是 QEMU 下运行的 [ARM64 选择版](../hia_a64_driver/README.md)，Q 是 qemu-aarch64，O 是空白的私有工作目录。程序身份在调用前核对。

```sh
set -eu
D=experiments/hia_agent_costs
"$X" < "$D/plan.hepta" > "$O/plan"
"$Q" "$A" < "$D/plan.hepta" > "$O/plan-arm"
chmod 500 "$O/plan" "$O/plan-arm"
"$P" -IB "$D/check_batch.py" "$O/plan" "$O/plan-arm" "$Q" > "$O/checked.json"
cmp "$D/batch-evidence.json" "$O/checked.json"
"$P" -IB "$D/time_batch.py" "$O/plan" > "$O/timing.json"
```

[复核](batch-evidence.json)包含 2,674 个合成上下文和 10 个费用齐全的历史请求，独立枚举 85,888 个子集。每个架构还拒绝 55 个错误输入。三个整数约束检查覆盖输入偏移、输出长度和选定上限下的金额总和，未证明完整代码翻译。

[共享 x86 主机计时](timing-batch.json)每个批量做 10 次，均包含新进程、管道和读取结果。10 帧一次调用中位数 0.630 ms，分成 10 次启动为 5.137 ms，1000 帧为 9.162 ms。10 帧经 Python 重新读取证据并核验为 12.045 ms。以上只计选择，不能代替[完整启动和证明成本](REVIEW.md)。

## 本地 MCP

[独立服务](../../examples/hia_assembler/agent_bridge/planning.py)在启动时用 fused 汇编器生成确定的 HIA 决策程序和链接器。它为五个表达式重新构建、验证并锁定候选字节，完成前不接受任何请求。进程结束即释放本次缓存。身份、请求形状或证据校验失败会拒绝整批。模板没有覆盖的混合负载、样本有损失或成本不全时，最终决定为 retain，不返回对象。pricing 字段保留单独的估算。服务不会执行候选代码或授予部署权限。

```sh
B=examples/hia_assembler/agent_bridge
"$P" -IB "$B/trial_planning.py" "$FUSED"
"$P" -IB "$B/planning.py" --assembler "$FUSED"
```

连接 stdio 后从 hia_plan_guide 取得示例、成本单位、处理器与配置身份。将 example 交给 hia_plan_batch，最多 64 个请求，可用 include_objects 切换对象输出。需要新增或修改表达式时使用原有[汇编与比较服务](../../examples/hia_assembler/agent_bridge/README.md)。此处没有改变 hepta-runtime 的远端工具目录。

[实测](planning-session.json)的两次服务启动至发现和读取说明分别为 2.040 和 1.739 秒。10 次已启动后的批调用各处理 12 个上下文，返回 10 个对象，耗时中位数 18.283 ms。每个进程还核对 8 次拒绝、最大批量和拒绝后正常调用。两次回执一致。启动成本、业务收益、局域网传输及发布切换需要分别核算。
