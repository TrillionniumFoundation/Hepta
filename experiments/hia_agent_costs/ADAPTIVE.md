# 在第二台 CPU 上重新选择 HIA 计划

延续[多阶段模型](HORIZON.md)。同一批五个函数、六种调用序列、每期变更数和预算不变。历史计划在 Ryzen 上定价。新试验用 EPYC 9V74 共享宿主，计入实际 dlopen、dlsym、dlclose 和回退。两版计划均从原始函数开始并回到原始状态。

## 校准、求解与复核

[三份独立启动的计时](recalibrate.py)共 360 对调用，每次一批 1,048,576 次，另有 2,232 次非空正反向装卸计时。每一轮每组的单批节省取 12 对中最小值，包含一次 −613,006 ns。单项变化报价取非空装卸耗时除以变化项数后向上取整的样本最大值 697,699 ns。这是估计量，不能保证未来不超时。重新定价时仍保留历史价格下能变动的最大项数，防止通过放宽预算换取收益。

[HIAPATH2](signed.sh)基于原有 HIA 动态规划代码生成。负价保留为有符号 32 位数加 2^31。选中集合对应的总批数在三组定价中相同，可以在三组总收益取最小值后统一减掉偏置。每条可达路径从 2^60 开始计分，零仍表示不可达。每阶段批数至多 10×65,536，变化和公共费用各不超过 2^40，阶段数至多 512。这些边界允许中间值在 u64 范围内运算。[核对报告](check-signed.json)包含四项界限反例查询 unsat，一项可达对照，x86-64 原生与 ARM64 QEMU 共用的 56 个序列、1,736 期，其中 45 个短序列另穷举 169,088 条路径。每端各拒绝 35 个非法输入。

[六条预测](priced.json)在重新计时前固定。字段 greedy 复用旧驱动槽位，实际装的是此前的联合计划，original_greedy 才是逐期策略。前两轮共 96 组配对。重新定价相对不优化版本赢 96 组，相对不受变更预算约束的全部折叠版本赢 18 组。与旧联合计划比较，三条改变的路径只赢 24/48。[逐项结果](reprice-test.json)保留全部数据。

看完这两轮后，先固定[确认规则](confirmation-plan.json)，再取后两轮数据。每轮 8 组，四轮各自至少 7 组严格省时才可复核。由 [HIA 判断器](paired.hepta)和独立 Python 计算同时检查。仅对首两轮已达标的改变计划评估采用资格。后两轮复用负载，只更新计时，不能作为全新工作负载泛化证据。

| 已变化的负载 | 四轮各自胜数，额外费用为零 | 后两轮相对旧计划的节省中位数 | 处置 |
|---|---|---:|---|
| retirement | 8、7、7、8 | +81.392 ms | 提请复核 |
| interleaved | 0、0、0、0 | −92.375 ms | 保留原计划 |
| concentrated | 4、5、4、4 | −0.871 ms | 保留原计划 |

[实际判定](confirmation.json)中，retirement 的新掩码为 28、28、31、28、0，与先前的逐期策略恰好相同。额外费用必须严格小于 25,597,226 ns，达到边界即保留原计划。此阈值取四轮各自第二小差额的最小值。不能把模型、网络、验证、构建、重启或人工复核当作免费。没有自动部署，也没有把候选对照加速等同于对 Rust 和 C++ 的加速。

## 复验

沿用 [HORIZON](HORIZON.md) 的 P、X、A、Q、I 和 O。先从固定的三组校准和四组装卸原始计时逐字节重建报告。

```sh
set -eu
D=experiments/hia_agent_costs
sh "$D/signed.sh" > "$O/signed.hepta"
cp "$D/paired.hepta" "$O/paired.hepta"
for k in signed paired
do
    "$X" < "$O/$k.hepta" > "$O/$k"
    "$Q" "$A" < "$O/$k.hepta" > "$O/$k-arm"
    chmod 500 "$O/$k" "$O/$k-arm"
done
"$P" -IB "$D/adaptive.py" "$O/signed" "$O/signed-arm" "$Q" > "$O/priced.json"
"$P" -IB "$D/check_signed.py" "$O/signed" "$O/signed-arm" "$Q" > "$O/check-signed.json"
"$P" -IB "$D/report_reprice.py" > "$O/reprice-test.json"
"$P" -IB "$D/confirmation.py" "$O/paired" "$O/paired-arm" "$Q" > "$O/confirmation.json"
for k in priced check-signed reprice-test confirmation
do
    cmp "$O/$k.json" "$D/$k.json"
done
```

独立取样时分别执行 `"$P" -IB "$D/recalibrate.py" "$I"` 和 `"$P" -IB "$D/trial_reprice.py" "$I"`，将各次 stdout 存为新文件。第二条命令仍使用本目录中已经固定的预测。新校准若要进入下一轮，需要单独建立试验，保留现有输入和判断规则的版本。
