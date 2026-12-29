# 跨归约融合与留出测试

假设库存表有六列，依次是收货、发货、退货、报损、调入、调出。调用方只取三项净变动之和。原先分别计算 `Σ(a-b)`、`Σ(c-d)`、`Σ(e-f)`，要扫表三次。现在可将三个 HIA Core 合成 `Σ(a-b+c-d+e-f)`，一次读完。此例采用合成数据和模 2^w 计数。它没有实现实际记账系统所需的溢出处理。

[融合器](fuse_stream.py)是直接机器码后端前的一项可选优化。Agent 提供上下文和各项已验证的 Core。融合器检查类型、参数、列偏移和加减顺序，生成融合后的 Core，给出 [split](LOOP.md) 和 [packed](PACKED.md) 两种 HIA 发射请求。每种请求为固定格式的 18 字节。原汇编器和默认选择策略保持不变。

## 有效范围

- 同一只读表，32,768 行，每行六个小端 u64 槽。各组从第 0 列开始依次覆盖连续且不重叠的列。总共 4 至 6 列，统一按 u32 或 u64 回绕。
- 每组是独立的纯函数 stream 归约。第一项的外部符号必须为正。后续各项可加可减。若前一行参与下一行运算、要保留组内小计、输入会同时写入，或调用方无法确认上述条件，就不能采用这个变换。
- 编译器无法从单个 combine 推断哪些小计对调用方可见。调用方必须明确提供 `final_only=True`，保证内存和同期读写条件。对照组从偏移列开始调用原有 HIA 循环，表尾额外分配 48 字节，确保这些入口也满足可读长度约定。
- 令各组上一轮的小计为任意位向量。Z3 检查投影到最终总和后，分别更新各组与执行一次融合更新完全相同。小计从零开始，已有循环检查负责证明机器码递推和读取边界。实验覆盖 112 个融合配置、112 个反转末项符号的 SAT 对照、6 个应拒绝的上下文。

在该目录导入模块后，可以用下面的代码检查示例。实际调用时把 `partition` 生成的夹具换成同样格式的业务输入序列。每项按顺序给出外部符号、起始列、局部算式和已验证的 Core。

```python
from fuse_stream import fuse, partition

parts = partition("a-b+c-d+e-f", 64)
result = fuse(parts, 64, rows=32768, mode="stream", final_only=True)
assert result["plan"] == "a-b+c-d+e-f"
assert all(len(bytes.fromhex(x)) == 18 for x in result["requests"].values())
```

## 比较方式

[计时器](time_fusion.py)重建并检查已有的 496 个标量和 124 个 SSE2 产物。每轮九项按平衡顺序执行。每项从 Python 发起一次调用。未融合的 separate 用一个 C++ 包装函数调用两到三个已有的 HIA split 整循环。两种融合 HIA 各执行一次整循环。G++、Clang++ 采用 C++17、`-O3 -march=native`，Rust 采用 `-Copt-level=3 -Ctarget-cpu=native`。三者都可看到整个循环，分别比较直接内联分组表达式和两行一块的显式分列累加。各项都检查行数，所有计时返回值均与独立的 Python 大整数列和核对。

训练集为以 `a+b` 开头的 56 个算式与位宽组合，输入沿用原实验的全宽伪随机数。留出集为以 `a-b` 开头的另 56 个组合，使用新生成的库存计数表。每个组合在地址模 64 余 0 和余 8 时各测 18 轮。两个集合都覆盖 4、5、6 列。算式来自同一有限族，测试可以观察换算式和输入分布后的表现。

每次运行在训练阶段结束时，按位宽、列数和对齐共 12 种上下文冻结策略。HIA 默认 split，候选 packed。每个对照编译器默认 direct，候选 blocked。先在每个组合内求同轮候选耗时除以默认耗时的中位数，再对同一上下文取中位数。只有低于 0.98 才选候选。冻结后才对留出集计时，各项保留全部原始样本。汇总采用同样的配对方式。计时包括一次 Python 调用和循环，未计入证明、编译、训练、策略查询和切换。

## 复现

在仓库根目录运行。环境同 [PACKED](PACKED.md)，P 指 Python 3.12，X 指已核实的 bounded.bin，R 指 rustc 的实际路径。仅需核对融合变换时，执行第一条 Python 命令即可。

```bash
set -euo pipefail
D=experiments/hia_portable_agent
O=$(mktemp -d)
"$P" -IB "$D/fuse_stream.py" > "$O/fusion.json"
for s in 738401 738402
do
    "$P" -IB "$D/time_fusion.py" --compiler "$X" --rustc "$R" --seed "$s" > "$O/$s.json"
    "$P" -IB "$D/time_fusion.py" --replay "$O/$s.json" > "$O/$s.score"
done
```

`--replay` 不加载待测机器码。它重算融合证明、输入、算式分组、调度、校验值、选择策略和统计量，并核对源码摘要及构建参数。历史时钟读数和 CPU 编号属于观测值，无法据此独立证明测量发生过。新计时会随 CPU 与调度变化。

## 同机观测

Linux x86-64，Ryzen AI MAX+ 395，进程限制在单个逻辑 CPU。每轮 36,288 个计时结果，未观察到 CPU 编号变化。两轮都在 112 个留出条件中选用 64 次 packed 和 48 次 split。G++ 选用 blocked，Clang++ 与 Rust 选用 direct。每列给出 HIA 耗时除以该列基线耗时的配对中位数。数值小于 1 表示这次 HIA 较快。

| 随机种子 | 留出条件 | 未融合 HIA | 固定 packed | 固定 split | G++ | Clang++ | Rust |
|---|---:|---:|---:|---:|---:|---:|---:|
| 738401 | 112 | 0.482 | 1.000 | 0.968 | 1.399 | 1.251 | 0.389 |
| 738402 | 112 | 0.481 | 1.000 | 0.979 | 1.380 | 1.219 | 0.389 |
| 738401 库存示例 | 4 | 0.481 | 1.000 | 0.966 | 1.423 | 1.274 | 0.384 |
| 738402 库存示例 | 4 | 0.476 | 1.000 | 0.973 | 1.413 | 1.267 | 0.381 |

主要收益来自合并扫描。相对固定 packed，两轮分别有 22 和 32 个条件快过 2%，各有一个慢过 2%。两轮在所有留出条件下都慢于各自选定的 C++ 实现，快于这里的 Rust 实现。该比较仅涉及这组整数归约和实现方式。不同种子仍使用同一台机器。

[第一轮统计](fusion-738401.score.json)和[第二轮统计](fusion-738402.score.json)可以从仓库中的压缩原始记录重算。用上面的变量继续执行。

```bash
for s in 738401 738402
do
    base64 --decode "$D/fusion-$s.json.gz.b64" | gzip -dc > "$O/observed-$s.json"
    "$P" -IB "$D/time_fusion.py" --replay "$O/observed-$s.json" > "$O/observed-$s.score"
    cmp "$O/observed-$s.score" "$D/fusion-$s.score.json"
done
```
