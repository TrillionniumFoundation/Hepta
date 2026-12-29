# 两种 CLI 动作的准入分项

[同算法 SIMD 比较](PRETTY_VECTOR.md) 中，准入占 HIA 主样本动作总时间约九成。进一步分解得到两个不同的首要阶段。**normalize 的第一项是 JSON 分配前的语法和预算检查，import-assembly 的第一项是汇编语法解析。** 两次同机观察中，每个动作的分项排序完全一致。

分母是各自插桩后的准入时间。各单元格为 721701 和 721702 两次的百分比。嵌套调用采用独占时间，子阶段不会在父阶段重复计入。

| 分项 | normalize | import-assembly |
| --- | ---: | ---: |
| JSON 预检 | 42.12 / 41.74 | — |
| 汇编语法解析 | — | 29.12 / 28.03 |
| 可变输入脱离快照 | — | 19.24 / 19.78 |
| 结构、深度与规范字节预算 | 17.58 / 17.48 | 16.74 / 17.21 |
| 逐函数语义与能力流验证 | 14.98 / 14.58 | 14.34 / 14.23 |
| Core 结构、声明与 CFG | 8.11 / 8.03 | 7.77 / 7.75 |
| 输入 JSON 值解码 | 6.54 / 6.50 | — |
| 规范字节回读 | 4.47 / 5.22 | 3.84 / 4.03 |
| 规范 JSON 编码 | 4.43 / 4.53 | 4.21 / 4.30 |
| 汇编源码边界 | — | 1.69 / 1.68 |

表格只列主要分项。完整的阶段、调用次数、未归入包装器的时间和动作边界均保留在[第一轮原始记录](pretty-profile-721701.json)、[评分](pretty-profile-721701.score.json)与[第二轮原始记录](pretty-profile-721702.json)、[评分](pretty-profile-721702.score.json)。

## 解释限制

测量期间宿主机存在其他负载。进程固定在 CPU 1，未观察到迁移。插桩相对无插桩的准入总量变化在 normalize 为 −9.75% 和 −3.04%，在 import-assembly 为 −6.49% 和 +2.77%。绝对差额混有调度、频率、分配和包装开销，不能据此推断加速。用稳定的占比和排名选择下一步实验。预检只负责语法、重复键与预分配预算。任何候选都须保留后续值解码、独立结构计量、规范编码和完整 Core 验证。

## 观测和复核

[诊断脚本](profile_pretty_admission.py) 沿用固定的 20 份中大档样本与同一 HIA 展示映像。每个动作每份输入各跑四次未插桩和四次插桩，合计每轮 320 次完整读取、准入、展示与清理。每十个样本为一组，在两种顺序下成对运行。包装器只在单线程诊断进程内的指定会话生效，离开会话即恢复原绑定。每次输出均与未修改的 CLI 核对。展示与准入分开计时。

```bash
for seed in 721701 721702
do
  taskset -c 1 "$P" -IB profile_pretty_admission.py --source-root "$M" --repo "$T" --compiler "$X" --rustc "$R" --seed "$seed" > "pretty-profile-$seed.json" || exit 1
  taskset -c 1 "$P" -IB profile_pretty_admission.py --source-root "$M" --repo "$T" --rustc "$R" --replay "pretty-profile-$seed.json" > "pretty-profile-$seed.score.json" || exit 1
done
```

对已发布数据运行以下[独立审计](audit_pretty_profile.py)可重算交叉顺序、逐次分项、嵌套区间、覆盖数与排名。[独立收据](pretty-profile-audit.json)仅复核时钟账目，不能证明宿主机的物理时间或重现当时负载。

```bash
python3 -IB audit_pretty_profile.py | cmp - pretty-profile-audit.json
```
