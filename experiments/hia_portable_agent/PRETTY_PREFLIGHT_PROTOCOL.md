# 紧凑 JSON 预检的受控试验

[分项诊断](PRETTY_ADMISSION.md) 在两次测量中都将 normalize 准入时间的约 42% 归到 JSON 预检。本轮把改变限制在单线程实验进程内的 Python 参考预检。每次调用都恢复原有绑定。CLI 读取、值解码、结构与字节预算、规范化、Core 语义和能力检查、展示选择及进程边界保持不变。没有安装变更或跨请求保存的准入结论。

| 身份 | 固定值 |
| --- | --- |
| [候选实现](pretty_preflight.py) Git blob | `d91e1516b22af17fd64691ee60b16c21bc131db9` |
| [资格程序](check_pretty_preflight.py) Git blob | `b2f6708fd3e38c075a256a856b59354a45100517` |
| [资格收据](pretty-preflight-qualified.json) SHA-256 | `e33cea4daa634d16a8e6e990913aea42f026904ee604a40809bf22f11dfc70d5` |
| [计时程序](time_pretty_preflight.py) Git blob | `cf2e106507baf436954a7e2cc0f3a2646d99c118` |

## 候选的约束

只尝试非空、至多 262144 个 ASCII 字符、没有反斜线或 C0 控制字符的输入。限定整数型预算、最大 262144 节点和 64 层。任何未能确认的情况都将完整原文和原预算交给原有预检，原有异常行为由其决定。

- 排除反斜线、非 ASCII 和 C0 后，首个双引号即字符串终点，键名内文与解码结果相同。独立集合检查每个活动对象内的重复键。不会建立值树。
- 每个完整值开始时计一个节点，键名不单计，根深度为零。栈中每个活动的非空父容器对应一级。空容器本身仍要占用节点。对象字段要求键和冒号，数组与对象仅接受相应结束符。逗号之后必须有下一项。
- 原子只接受字符串、指定字面量和符号与数位合法的十进制整数，要求完整消耗输入。额外空格、转义、超限和无效格式可能额外支付一次扫描，计时不得删去。预检成功后，原有解码、独立结构预算和验证仍全部执行。
- 差分覆盖语法、预算、Unicode、少量编辑、真实动作输出及 Core 拒绝信息。该论证和有限检查未形式证明任意输入。

## 样本与对照

保留 [SIMD 试验](PRETTY_VECTOR.md) 的固定 Git 树、当前 44 份排版材料与 HIA 映像。以前一轮的规则重新按 blob ID 顺序取小、中、大三档各十份，排除既有内容和规范 Core。新旧材料分别写入不同临时目录。资格核对 74 份互异 Core 和 148 个不同动作文件路径。选样不采用计时结果。

- 主组为新中档和新大档各十份，执行 normalize。
- 次组为新小档和上轮中大档，执行 normalize。新小档按原规则在 Python 展示。
- 代价组使用新中档产生三种场景。spaces 在末尾加空格，保留规范结果。truncated 删除最末字节，保留原始拒绝种类、代码、说明、定位及相关值。assembly 使用原有汇编入口辅助观察相同改动在其他路径上的成本。

## 测量和判据

固定 Ryzen AI MAX+ 395、CPU 1 单核亲和性、Linux x86-64 和 CLOCK_MONOTONIC_RAW。种子 721801 与 721802。每轮八组，每组十个文件，各四次成对比较，共 640 次动作。每个文件各有两次原版先行与两次候选先行。每十个文件重新建立各自的展示状态。每组准入结果及完整输出或拒绝必须与未改 CLI 一致。子进程时间是展示的子区间。

候选每次都支付安装、恢复临时绑定的费用。每轮首次导入候选模块的实测时间单列，每个主组的净额再各扣一次。显示端 HIA 只构建、绑定和关闭一次，双方共享，费用另计。命令行参数、宿主 Python 的启动、终端打印、离线资格和模型费用不计入单个动作。报告整轮墙钟，保留全部负差额。

每轮的两个主组均须同时满足下列条件，两个种子都达标才通过。

1. 准入和完整动作两个口径，各自的 40 个候选与原版耗时比的中位数均小于 0.95。
2. 两个口径各至少 28 个配对严格更快，并且各自合计节省时间为正。
3. 完整动作减去一次候选导入后仍为正。没有观察到 CPU 变化。

身份、调度、分项加和、样本来源或输出不一致即退出。另一轮只改变顺序，不能视作独立项目。重放复核固定选择、原版输出、动作顺序、费用及判据，沿用历史时钟。

```bash
taskset -c 1 "$P" -IB check_pretty_preflight.py --source-root "$M" --repo "$T" > pretty-preflight-qualified.json
taskset -c 1 "$P" -IB check_pretty_preflight.py --source-root "$M" --repo "$T" --replay pretty-preflight-qualified.json | cmp - pretty-preflight-qualified.json
for seed in 721801 721802
do
  taskset -c 1 "$P" -IB time_pretty_preflight.py --source-root "$M" --repo "$T" --compiler "$X" --rustc "$R" --seed "$seed" > "pretty-preflight-$seed.json" || exit 1
  taskset -c 1 "$P" -IB time_pretty_preflight.py --source-root "$M" --repo "$T" --rustc "$R" --replay "pretty-preflight-$seed.json" > "pretty-preflight-$seed.score.json" || exit 1
done
```
