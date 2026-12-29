# 基于历史实测的展示选择预登记

**目标**　测量一个 Agent 在已有本地条件下，是否值得为接下来一批 normalize 请求改换展示程序。决策只用已知的调用数量、相邻变化下界、大小档、CPU、现有引擎及可用产品清单。两侧全部采用[单次预检](PRETTY_SINGLE.md)和同一份最近展示缓存。试验不部署策略，不更改主 CLI，不运行样本程序逻辑。

| 工件 | 冻结身份 |
| --- | --- |
| [画像生成器](make_pretty_offer.py) Git blob | `80358c40f1e920baed89c7cb1ff62ececaeca743` |
| [本地历史画像](pretty-engine-profile.json) SHA-256 | `c7bf433ab94c0d9d7e9e476fe1acaa385e00cdf7f40739e6ee158d673f17ceee` |
| [独立建议入口](pretty_offer.py) Git blob | `0f0dd02dcbba34c38816c0b895dc852b4dbbce5a` |
| [资格程序](check_pretty_offer.py) Git blob | `7ce4179e2faf632dfd0b23726ed3b3d042b5c396` |
| [资格收据](pretty-offer-qualified.json) SHA-256 | `4fea8b09366bb7065c1bd7a2000956c19c017922cc8055784add21f857fcdc63` |
| [计时程序](time_pretty_offer.py) Git blob | `e75fd7263d6867ed7fbc2ff4a73fa6660ce3fac3` |

## 建议规则

画像仅使用[前期两次入口对照](PRETTY_INTAKE.md)的 721901 和 721902 原始记录，使用当轮的 Agent 入口。七个原生产品包括 HIA 直接发射、G++、Clang++、Rust 各自的优化版及三家手写 SIMD 版，另有 Python 缓存基线。历史样本采用了较早的预检。新的预检可能改变工作负载和端到端收益，因此这里检验规则能否跨版本和输入转移。

1. 每轮每档十个文件，各引擎每个文件有四次样本。分别对完整动作和展示耗时取每文件中位数。对一个既有引擎和一个候选，分别取两种耗时的中位数差额，正值表示候选更快。
2. 每档使用两轮共 20 个展示差额中的最小值，以及两轮各自十个完整动作差额中的第三小值。三者取最小值并向下取整到 ns，得到用于决策的每次变化预计节省。该估计没有统计置信保证。
3. 变化数包含初次缓存未命中。预计净额等于该下界乘预计节省，再扣准备费。五个要素均需匹配，包括产品、动作、预检、CPU 和画像。原生产品已绑定时准备费为零。从源构建时，准备费取历史两轮构建、绑定和关闭合计的较大值。
4. 每次预计节省须为正，预计净额须严格超过 2 ms 与准备费八分之一向上取整的较大值。在符合者中按预计净额最大者切换，同额时按画像中固定顺序取首项。没有符合者、未知请求或不匹配的画像均不建议更换。建议无执行权限，客户端仍需检查可用性和实际产品身份。

[资格](pretty-offer-qualified.json)包括 10 个请求的独立命令行复核及 31 个异常上下文保留原方案的检查。对固定项目树 `23b69e6a46105c3ea88e4c7c2d635ca41656e84c`，排除已抽取的 104 份 Core，按[既定规则](pretty_vector.py)取第四批小、中、大各十份。全部 134 个规范摘要互异。所有引擎对这 30 个新样本均须逐字节复现参考输出。计时只用中档和大档，各为 [16,64) 和 [64,160) KiB 的规范 Core。全局树和资格版本在计时前锁定，计时结果不改选择。

## 会话和留出

默认既有引擎为 Python，候选为所有七个原生引擎。已就绪指本地产品已核对并绑定，仍须为实际展示支付子进程和管道费用。源码场景仅能在新目录重新构建所选产品，单独绑定，用完释放并清理。试验进程内另备的一套已就绪映像只供已就绪场景使用。不清空 OS 文件缓存。

| 场景 | 调用 | 变化下界 / 实际 | 当前条件 | 冻结决定 |
| --- | ---: | --- | --- | --- |
| medium_source | 64 | 64 / 64 | 中档，源码 | 保留 |
| large_source | 64 | 64 / 64 | 大档，源码 | Clang++ |
| medium_resident | 64 | 64 / 64 | 中档，已就绪 | Clang++ |
| large_resident | 64 | 64 / 64 | 大档，已就绪 | G++ SIMD |
| large_hia_only | 64 | 64 / 64 | 大档，仅有 HIA 源码 | HIA |
| large_repeat | 64 | 1 / 1 | 大档，源码 | 保留 |
| large_native | 64 | 64 / 64 | 大档，已有 Rust SIMD，其余就绪 | 保留 |
| large_unknown | 64 | 未知 / 64 | 大档，已就绪 | 保留 |
| large_short | 1 | 1 / 1 | 大档，源码 | 保留 |
| stress | 64 | 64 / 1 | 故意违背变化承诺，大档，源码 | Clang++ |

每轮随机打乱十个场景的顺序。各场景随机打乱相应档十个文件并循环至规定总数。实际只变化一次时，始终重复第一个文件。相同文件序列先后采用两个相反的会话顺序，首次顺序随机。每个会话都重置缓存。每次调用从完整读入开始，重新做准入，直到完整响应可用并释放。不论选择还是保留，均实测现有及建议两侧，不把保留的差额置零。每轮共 2308 次完整动作。

## 计费和判据

运行环境为前期同一台 Ryzen AI MAX+ 395、Linux x86-64、CPU 1 亲和性、CLOCK_MONOTONIC_RAW，固定种子 722101、722102。会话墙钟覆盖调用、逐字节校验、控制代码和清理。建议侧额外覆盖上下文构造、JSON 往返、画像读取与摘要核对、判定、需要时的构建、绑定和关闭。通过同一进程内函数调用进行建议。会话中没有另起解释器调用独立建议 CLI。首次建议模块导入只实测一次，保守地对每个建议会话重复扣费。双方相同的启动、通用运行库及预检模块导入不计入差额。计时以已有调用和变化承诺为前提，不包含获得这些承诺的工作。

- 主口径为现有会话墙钟减建议会话墙钟，再减模块导入。每轮四个符合承诺的切换场景都要求两种顺序分别净额为正，且所有九个符合承诺的场景合计净额为正。两轮均达到才通过。
- 次级口径分别报告每个切换场景两种顺序合计是否为正，全部有效场景再扣整套就绪产品费用及重建画像费用后是否为正，再加扣前期两次实测总时长 93685660669 ns 后是否为正。每项都要求两轮独立通过。额外报告按照内部动作分段实耗、选择、准备和导入核算的差额。
- stress 的承诺已知错误，单列所有正负额，不能并入主口径。不以单项切换或相对 Python 获益推断原生语言全胜。
- 身份、样本、选择、输出、顺序、缓存命中、费用或区间不符即停止。观察到 CPU 变化使该轮判据失败。所有原始观测和失败都保留。未测成本包括模型、未另行记录的开发和资格、生产部署、父解释器启动及终端写出。

## 复验

与[单次预检](PRETTY_SINGLE_PROTOCOL.md)使用同一环境。历史画像需要原始两次记录和评分、此前的脚本和静态收据。回放检查资格、重建样本和决策，复算原始时钟，不重新计时。

```bash
taskset -c 1 "$P" -IB make_pretty_offer.py | cmp - pretty-engine-profile.json
taskset -c 1 "$P" -IB check_pretty_offer.py --source-root "$M" --repo "$T" --compiler "$X" --rustc "$R" > pretty-offer-qualified.json
taskset -c 1 "$P" -IB check_pretty_offer.py --source-root "$M" --repo "$T" --rustc "$R" --replay pretty-offer-qualified.json | cmp - pretty-offer-qualified.json
for seed in 722101 722102
do
  taskset -c 1 "$P" -IB time_pretty_offer.py --source-root "$M" --repo "$T" --compiler "$X" --rustc "$R" --seed "$seed" > "pretty-offer-$seed.json" || exit 1
  taskset -c 1 "$P" -IB time_pretty_offer.py --source-root "$M" --repo "$T" --rustc "$R" --replay "pretty-offer-$seed.json" > "pretty-offer-$seed.score.json" || exit 1
done
```
