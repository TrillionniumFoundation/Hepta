# 匹配手写 SIMD 的排版对照与留出验证

[上一轮实验](PRETTY_DIRECT.md) 的 HIA 循环在四个样本上快于原有 C++ 和 Rust，同时采用了不同的指令选择。本轮保留其 HIA 目标、入口、链接和上下文选择规则，为 G++、Clang++、Rust 分别编译采用同一算法的向量实现。保留此前所有结果。

| 固定项 | 身份 |
| --- | --- |
| [HIA 发射源](pretty_direct.hepta) SHA-256 | `ac15d6716b9eec309b5f34bfee1e68d7597cee6393c0964e67e055e4c70ad511` |
| [C++](pretty_vector.cc) Git blob | `72f1b82382a83a5257de8a0f8bfc0127607a9b6b` |
| [Rust](pretty_vector.rs) Git blob | `1fc648a68733820c09411dc6f7d0c5269e22e7b8` |
| [资格与选样](pretty_vector.py) Git blob | `6556455b263c7d767a849442fcc14ae070f2fe19` |
| [资格收据](pretty-vector-qualified.json) SHA-256 | `7e6285d75d3f0e478a9f3b1b5027aba988c3fbb1871a7797f41c93856b1b6817` |
| [计时程序](time_pretty_vector.py) Git blob | `2d163acf38a30566d108d30fd4b883ecc59dbfe3` |

四个函数都在已准入的有序紧凑 Core 输入上，用 16 字节窗口比较引号及反斜线，掩码存储到首个事件，单独消费转义字节。缩进最多用两次 64 字节掩码存储。保留相同的容量、深度、标量尾部、拒绝与回退规则。C++ 与 Rust 通过内在函数表达，编译器可以自行调度和选指令。采用先前的优化等级 3、宿主 CPU 和同一静态 C 入口。资格要求 HIA 最终映像与前次逐字节相同，四路通过原有布局、边缘和全部新旧样本检查。

## 真实输入

固定本地 Git 树 `23b69e6a46105c3ea88e4c7c2d635ca41656e84c`。取全部 611 份受跟踪的 .hepta，仅保留非空且源文件至多 64 KiB 的唯一对象。306 份候选按 blob ID 及路径升序排列，排除既有 14 份排版材料的源与规范 Core 摘要。顺序执行官方准入，拒绝的输入保留原因类别。按规范 Core 大小划分 [1,16)、[16,64)、[64,160) KiB 三组，每组收足十份不同内容即停止该组。完整目录、选中身份、审查前缀和两种动作的预期输出摘要由固定树及资格收据绑定。扫描前 52 个候选已满足配额。

“留出”仅表示以前未对这些内容做过本系列排版计时。它们来自同一项目，可能曾在其他任务中出现。试验只读取与验证源文件，绝不运行其程序。资格和选样先于时钟，计时中不得依结果更换源或阈值。

## 正式比较

- Ryzen AI MAX+ 395，CPU 1 单核亲和性，Linux x86-64，CLOCK_MONOTONIC_RAW。721601 按 G++、HIA、Rust、Clang++ 顺序构建，721602 逆序。仍用 [相同的十路组合与平衡次序](PRETTY_CONTROLS_PROTOCOL.md)。先完成 128 次小对象诊断，不从正式时钟扣除。
- 两种动作分别是 normalize 与 import-assembly。主比较只取新中档与新大档两组。每组每个动作十份不同输入各一次。新 mixed 依次执行五组“小、中、同一中、另一小”，每个动作 10 次 Python、5 次子进程和 5 次完整验证后展示复用。另保留原 same、rotating、changes 三组。合计每轮 1600 次读取、完整准入与精确输出比对。
- 相同内容复用上一份展示字节，变化内容小于 16 KiB 转 Python。对四种引擎同时保留强制每次启动与 context 两种路径。Python 还有原版和同一份展示缓存两个独立对照。相同策略的外部引擎和 HIA 必须出现完全一致的选择。
- 费用逐次分成会话建立或访问、读取、准入、展示、清理。子进程调用区间包含启动、管道及退出，嵌在展示时间中，不加第二遍。语义边界从动作开始到完整输出字节可用。父进程启动、命令行参数、写终端和事后独立比对未纳入单路动作。未知的模型时间、实现和审查、离线资格与投产成本单列为未计入。
- 源码准备、X 编译发射器、发射对象、入口编译、外部函数编译、静态链接、回读和剩余边界时间逐项入账。脚本另计映像校验绑定及关闭。每种产品独立编译入口。重建按单次源码编译收费，包含 C++ 向量头文件开销。保留双方已就绪、双方持有映像字节、双方从源码开始、仅 HIA 从源码开始四种账本。首调用、完整会话和多会话共享一次准备分别展示。
- 正式四项判据为双方已就绪的展示、双方已就绪的完整动作、双方从源码开始的完整动作、仅 HIA 从源码开始的完整动作。每项独立要求主比较两个动作、两个新分组及三个强对照共 12 个差额在两个种子中都严格为正。差额为对应实现减去 HIA，均为 context 对 context。旧样本和 mixed 不参与主判据。

## 独立循环诊断

正式比较完成后，用刚才四个 `test.o` 和同一 [循环入口](pretty_loop.c) 处理原四份和新三十份输入。每个进程预热一次，计时 32 次并检查各次长度和最后完整输出。每个样本八批四路平衡，共 1088 个区间及 34816 次计时调用。旧四份、新小档、新中大档分别判别。中大档二十份与三家对照共 60 项，若两轮中每一项的 HIA 时间中位数均严格更小，才支持该函数对主留出样本的全胜。另报超过 2% 的胜负，不用该阈值替换主判据。任何循环诊断均不能替代动作测量。

身份、输出、选择、时间加和、链接目标或调度不符即退出。观察到 CPU 变化使该轮正式判据失败。保留所有损失。回放重新选择样本、重建可执行映像和账本，沿用原时钟。

```bash
taskset -c 1 "$P" -IB pretty_vector.py --source-root "$M" --repo "$T" --compiler "$X" --rustc "$R" > pretty-vector-qualified.json
taskset -c 1 "$P" -IB pretty_vector.py --source-root "$M" --repo "$T" --rustc "$R" --replay pretty-vector-qualified.json | cmp - pretty-vector-qualified.json
for seed in 721601 721602
do
  taskset -c 1 "$P" -IB time_pretty_vector.py --source-root "$M" --repo "$T" --compiler "$X" --rustc "$R" --seed "$seed" > "pretty-vector-$seed.json" || exit 1
  taskset -c 1 "$P" -IB time_pretty_vector.py --source-root "$M" --repo "$T" --rustc "$R" --replay "pretty-vector-$seed.json" > "pretty-vector-$seed.score.json" || exit 1
done
```
