# Agent 入口选择、回退损失和七个渲染产品的同边界试验

[前一次预检](PRETTY_PREFLIGHT.md) 对紧凑 JSON 有效，在末尾空格与截断文本上却触发了两遍扫描。此次保留前版代码、历史作用域与所有损失。新选择器用动作、长度和小段首尾内容作成本判断，在固定产品上比较。它只影响 Python 参考预检的尝试顺序，不能批准程序或改写 Core。

| 固定项 | 身份 |
| --- | --- |
| [选择器与预检](pretty_intake_agent.py) Git blob | `8fb2d84f95832b71b825291f4f3e0c48c64bca5e` |
| [资格脚本](check_pretty_intake.py) Git blob | `9f426f929ee53ef4847b73f43a1812d046c22f17` |
| [资格收据](pretty-intake-qualified.json) SHA-256 | `e18f304f87de6105ece69e328466b7d93df33b9dcd3f4e45adefb2ab07828a93` |
| [计时与回放](time_pretty_intake.py) Git blob | `55123bb26edd7a4c5c33764f0a09ef8094ae30c3` |

## 选择规则与完整性

每次完整读取后，`observe` 构造本次动作、总字节数和至多各 64 字节的首尾。只有 normalize、2 至 262144 字节、观察到 JSON 对象起止括号且开头符合紧凑对象时，`choose` 才建议尝试。其他上下文保持原版。选择器不依赖文件名、样本标识或后续时钟。可以将一份输入经标准输入交给 `python3 -IB pretty_intake_agent.py normalize` 查看提示。此辅助命令最多读取上限加一字节。计时通过进程内函数调用同一规则。

获准尝试时，内部确认器重新检查实际解码文本，只跳过至多 63 个 JSON 首尾空白字符，用下标限定原文中的扫描范围。沿用紧凑子集的键唯一性、节点与深度计量。边界提示不能代替内部检查。遇到转义、疑义、其他不支持的内容或拒绝，一律把完整原文及预算交给原版。所有实现继续进行相同值解码、结构计量、规范重读、Core 检查和展示选择。收到错误则比对原始拒绝信息，不调用展示。临时绑定限定在隔离单线程进程的一次准入，退出立即恢复。

## 输入与产品

固定项目树 `23b69e6a46105c3ea88e4c7c2d635ca41656e84c`，沿用[原先的按内容分组规则](PRETTY_VECTOR_PROTOCOL.md)，在之前 74 个不同规范 Core 之外再选 30 个。三个目录和全部动作共 104 个不同规范 Core 及 208 个独立路径。派生格式只在另一临时目录排他创建。主样本是在此前没有排版与准入计时的 10 个中档和 10 个大档，不执行其程序。

七个既有静态产品为 HIA 直接发射器、G++、Clang++、Rust 的原 O3 版本和各自手写 SIMD 版本。每个产品必须重建到历史记录的准确摘要。全部原生产品使用共同 C 适配器、静态链接、密封映像、标准输入输出及等待边界。第八路为 Python 的一次展示缓存版本。全部引擎的展示缓存均在全量验证之后选择。合格变更内容的 16 KiB 原阈值保持不变。

## 观测

Linux x86-64、Ryzen AI MAX+ 395、单核 CPU 1、CLOCK_MONOTONIC_RAW。新种子 721901、721902。首轮构建顺序为 G++、HIA、Rust、Clang++、G++ SIMD、Rust SIMD、Clang++ SIMD。第二轮反转，关闭按各自构建的反序。

- 主比较为八个展示引擎各取原版及 Agent 两个入口，共十六路。20 份输入各四次，每次打乱顺序，组成五组 16 行的 Williams 顺序，平衡位置和有序邻接。每轮共 1280 次动作，每个中大档每臂 40 次。
- 另固定相同 HIA 产品对照原入口、前版预检与新版选择器。十组各十份，逐份均经历全部六种三路次序，每组 60 对，合计 1800 次动作。其中 old_spaces、old_cut 保留上一轮中档的末尾空格及截断。新中档含 spaces、cut、首尾混合空白 framed、格式化文本 pretty、接近末尾的非法逗号 late、等价 Unicode 转义键 escaped 和汇编入口 assembly。新小档 small 走 Python 展示。晚期格式错误可能继续付出双扫描代价。
- 每次动作从会话建立或访问开始，分列读入、上下文和决策、临时绑定、准入、恢复、展示、清理。子进程区间已经计入展示。动作边界不包含父解释器启动、最后终端写入和事后比对。保留前版及新版策略的首次模块导入实测。各产品分别计构建、校验绑定与关闭。整轮记录墙钟。选样、离线资格、模型、审查及部署成本不计入单个动作。

## 预登记判据

各判据要求两轮都达标。出现身份、资格、输出、拒绝、调度、计费不符即退出。观察到 CPU 变化会使该轮判据失败。

1. **入口改进**要求两个大小档、八路引擎各自的准入与完整动作均通过。每 40 对的候选/原版中位时间比小于 0.95，至少 28 对严格更快，合计节省为正。完整动作还要各扣一次策略模块导入后为正。判据检验同一引擎改入口的效果。
2. **空白与截断**分别判定。old_spaces、spaces、framed 都须达到候选/原版动作中位比小于 0.95，扣一次导入净额为正。old_cut、cut 都须达到候选/原版中位比至多 1.05、候选/前版中位比小于 0.95，且相对前版扣除导入差额后为正。其余对照同样报告损失。
3. **引擎比较**只比较双方同用新版策略的完整动作。分别报告已就绪、双方有映像再绑定、双方从源码、仅 HIA 从源码四种账本，另报热展示。各口径均须两个大小档对六家原生版本共 12 项全部严格领先才算通过。每档独立扣一次适用准备费，双方均用新版时共同导入成本相抵。仅 HIA 冷时，HIA 另付一次新版策略导入。Python 差额单列，不纳入原生判据。

```bash
taskset -c 1 "$P" -IB check_pretty_intake.py --source-root "$M" --repo "$T" --compiler "$X" --rustc "$R" > pretty-intake-qualified.json
taskset -c 1 "$P" -IB check_pretty_intake.py --source-root "$M" --repo "$T" --rustc "$R" --replay pretty-intake-qualified.json | cmp - pretty-intake-qualified.json
for seed in 721901 721902
do
  taskset -c 1 "$P" -IB time_pretty_intake.py --source-root "$M" --repo "$T" --compiler "$X" --rustc "$R" --seed "$seed" > "pretty-intake-$seed.json" || exit 1
  taskset -c 1 "$P" -IB time_pretty_intake.py --source-root "$M" --repo "$T" --rustc "$R" --replay "pretty-intake-$seed.json" > "pretty-intake-$seed.score.json" || exit 1
done
```
