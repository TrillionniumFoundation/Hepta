# 用 HIA 生成整个循环

在[单个函数测试](TYPED_TIMING.md)中，间接调用的成本明显。这里把数据读取、逐行计算和循环控制一起交给 [HIA 发射器](fold_loop.hepta)。ABI 限定为 Linux x86-64 System V。每批 32,768 行，每行 6 个 64 位槽，按签名取前 2 至 6 个参数的 32 或 64 位。stream 使用独立输入，chain 把上次结果与下一行首项异或。固定行数入口对其他行数返回 0。调用方仍须保证输入存储有效。

## 两种计划

serial 顺序计算。split 在 stream 按列分别累计，在 chain 先计算不依赖上次返回的尾部。二者都遵循模 2^w 的加减。每个工作负载有两套产物，共 496 组。 [静态检查](check-loop.json)核验每组步骤，另有 10 个地址与计数查询。[输入绑定](binding.json)从 124 个实际 Core 核对 248 种上下文。对 496 项改变算术方向的对照分别获得可重放反例。输入摘要和证据不能代替调用方的内存前提。

## 性能

同一 Linux 开发机上两个独立进程使用相同数据和不同的调度种子，各记录 71,424 个计时样本。12 项实现各测 24 轮，运行顺序平衡。两次计时结束后，仅用第一份计时记录拟合各宽度、参数数量和模式的策略。split 相对 serial 的配对比值中位数小于 0.98 才选择 split。冻结的[策略](strategy.json)选择 split 244 次、serial 4 次。第二份计时记录作为相同输入的离线重放，未用于拟合。它不支持跨数据、跨设备泛化或在线收益的结论。

下表是[重放结果](score.json)中所选 HIA 耗时与各对照耗时的配对比值中位数。参考实现使用同样的长度判断并允许编译器内联。小于 1 代表 HIA 耗时较短。

| 模式 | GCC 15.2 | Clang 21.1.8 | Rust 1.100 | 始终用 split | 旧 HIA 间接调用 |
|---|---:|---:|---:|---:|---:|
| chain | 0.9888 | 0.6039 | 0.6039 | 1.0000 | 0.3677 |
| stream | 1.0018 | 0.6286 | 0.6314 | 1.0000 | 0.3689 |

stream 中 HIA 在 12 个程序上比 GCC 慢超过 2%，在 31 个上快超过 2%。该区间只用于描述。策略的总体中位数没有优于固定 split。没有计入构建、通信、选择和模型开销。不能据此启用自动替换。

## 复核

从仓库根运行，P 为 Python 3.12，依赖及编译器同 [TYPED_TIMING](TYPED_TIMING.md)。X 为 bounded.bin，PROD 为原生宽位构建目录，RUSTC 指真实编译器。

```bash
set -euo pipefail
D=experiments/hia_portable_agent
O=$(mktemp -d)
for k in train holdout
do
    base64 -d "$D/$k.json.gz.b64" | gzip -dc > "$O/$k.json"
done
"$P" -IB "$D/choose_loop.py" "$O/train.json" > "$O/strategy.json"
cmp "$O/strategy.json" "$D/strategy.json"
"$P" -IB "$D/choose_loop.py" "$O/train.json" --frozen "$O/strategy.json" --holdout "$O/holdout.json" > "$O/score.json"
cmp "$O/score.json" "$D/score.json"
"$P" -IB "$D/check_loop.py" "$X" > "$O/check-loop.json"
cmp "$O/check-loop.json" "$D/check-loop.json"
"$P" -IB "$D/trial_core_loop.py" "$X" "$O/train.json" "$O/strategy.json" > "$O/binding.json"
cmp "$O/binding.json" "$D/binding.json"
for s in 97183831 97183832
do
    "$P" -IB "$D/time_loop.py" --compiler "$X" --products "$PROD" --rustc "$RUSTC" --seed "$s" > "$O/$s.json"
done
```

最后两次为新的计时，结果随运行环境变化。原始数据经过 gzip 和 Base64 无损封装。分别见[第一次](train.json.gz.b64)和[第二次](holdout.json.gz.b64)。
