# 同一静态适配器下的 HIA 直接发射

沿用 [前一套协议](PRETTY_CONTROLS_PROTOCOL.md) 的四种费用、三家强对照、两个动作、六个会话、缓存策略和判据。前一套比较的 HIA 进程由 X 自带适配器提供。本轮直接在 [HIA 源码](pretty_direct.hepta) 中按指令字段生成一个固定的 `render` 函数，采用所有对照相同的 [C 入口](pretty_main.c)、同一套 GCC 编译入口与静态链接参数。将旧的 [纯 HIA 源版本](pretty_core.hepta) 及其成绩保留在前一套材料中。本轮两个种子使用同一批样本，只改变顺序。

| 固定项 | 身份 |
| --- | --- |
| [发射器源码](pretty_direct.hepta) Git blob | `27017984040e97697f78263b6baeed940f3c36e9` |
| [GNU 交叉检查](pretty_direct.s) Git blob | `4553789679f061055ed3f2c234d1b353b6dda928` |
| [资格脚本](pretty_direct.py) Git blob | `1f7f6f44c5dae7e52ce86fc558522b3e1c61e1a4` |
| [诊断入口](pretty_loop.c) Git blob | `cf5c34f6d1104df32adce91fa71dfbeb73f6b248` |
| [计时脚本](time_pretty_direct.py) Git blob | `a7653b97c78c33f38878a9e0248320b3010c2e3f` |
| [资格收据](pretty-direct-qualified.json) SHA-256 | `446ea9af85e4f0ff4adf1bbb4983ffc0de0f328e2ee4b33985d40ac2f45de5ac` |

## 专门化边界

- 前一步完整验证返回的有序紧凑 Core JSON，经此函数产生与既有 CLI 相同的 UTF-8 展示输出。外层每次重新读取并准入，缓存只针对刚验证过的字节。没有通用 JSON 验证、在线部署或任意源码执行入口。
- HIA 生成接受 SysV AMD64 参数 `src,n,dst,cap` 的叶函数，要求独立的有效输入输出区。输入最多 262144 字节，有效输出区至多 1048576 字节。层深至多 64，每个外层标记开始时为最大展开保留 132 字节。超出长度、深度或预留空间会触发已声明的边界拒绝或外层回退。
- 指令字段包含寄存器、寻址方式、前缀、操作数宽度、掩码、分支位置与相对位移。字符串内用 16 字节窗口比较双引号和反斜线。掩码截到第一个事件，反斜线后单独消费一个字节，尾部和剩余容量不足的窗口逐字节处理。每次缩进写一段或两段掩码空格。要求 AVX-512F/BW/VL、BMI1 和 BMI2。HIA 采用定制指令选择，三家对照保留原有优化源码和 native 编译，未手工转写成同一指令序列。
- 资格检查用 X 编译规范化前后的发射器，要求产物一致，且只接受固定请求。独立 GNU 汇编的 507 字节代码段和参考 ELF 写出器构成 1168 字节对象，须与 HIA 输出逐字节相等。真实计时从 X 编译 HIA 源码、运行发射器到静态链接全部计费。GNU 参考路径仅用于检查与回放。
- 四路各含原先的 161 个布局与 4 个边界样本、两种真实 CLI 动作及 288 个事件位置和 70 个额外拒绝样本。拒绝样本允许重复覆盖。有限样本和机器码一致性不能代替全输入语义证明。

## 冻结时序与判据

固定 Ryzen AI MAX+ 395、Linux x86-64、CPU 1 单核亲和性和 CLOCK_MONOTONIC_RAW。721501 按 G++、HIA、Rust、Clang++ 顺序独立构建，721502 逆序。每次编译各自的入口和函数并静态链接，再密封和绑定，最后按逆序关闭。每轮先用四路平衡次序测量 128 个小对象的完整启动和传输耗时，不从实际调用扣除。

正式面板复用原 [时序函数](time_pretty_controls.py)。十路包括 Python 原版、Python 单条展示缓存、四个独立进程引擎的强制启动和按上下文选择两种模式。每轮 800 次带完整读取、验证和输出构造的动作，全部验证显示字节。每 10 行平衡位置与有序邻接。普通计费不含 Python 解释器启动、终端打印或资格检查。诊断、工具清点和夹具准备纳入整轮实测，单路部署账本只纳入本路所需工作。模型时间、作者实现、生产审查和部署成本未知。

以下四项独立判别。每一项要求两个种子分别在 changes 和 rotating 的两种动作与三家对照共 12 项中，逐项出现严格正的“对照减 HIA”差额。主比较固定双方都使用相同的 context 策略。相同输入会话、无缓存路径、首次请求、预编译后再绑定及六会话共享一次构建单列。

| 字段 | 主比较 |
| --- | --- |
| warm_display_pass | 双方就绪后排版区间 |
| warm_action_pass | 双方就绪后完整动作 |
| source_cold_pass | 双方都从源码开始的完整动作 |
| installed_pass | 只有 HIA 从源码开始的完整动作 |

正式面板全部结束后，诊断入口重用各自刚才的同一个 `test.o`，同一进程内预热一次并计时连续 32 次调用。检查每次返回长度及每批最后一份完整结果。每个固定程序八个四路平衡批次，共 128 个计时区间。报告每批 32 次调用的时间中位数，`loop.all_positive` 要求 HIA 在四份输入对三家共 12 项中全部严格更快。此项仅说明重复处理同一热输入的函数耗时，不能替代正式面板。诊断外层时间与全部构建耗时另行记录。

出现身份、输出、时钟、次序、分支或账目不符即退出。观察到 CPU 迁移将使正式判据失败。保留全部正负结果。回放重新构建对照、独立目标与链接映像，复核工作负载和账本，沿用历史时钟。

```bash
taskset -c 1 "$P" -IB pretty_direct.py --source-root "$M" --compiler "$X" --rustc "$R" > pretty-direct-qualified.json
taskset -c 1 "$P" -IB pretty_direct.py --source-root "$M" --rustc "$R" --replay pretty-direct-qualified.json | cmp - pretty-direct-qualified.json
for seed in 721501 721502
do
  taskset -c 1 "$P" -IB time_pretty_direct.py --source-root "$M" --compiler "$X" --rustc "$R" --seed "$seed" > "pretty-direct-$seed.json" || exit 1
  taskset -c 1 "$P" -IB time_pretty_direct.py --source-root "$M" --rustc "$R" --replay "pretty-direct-$seed.json" > "pretty-direct-$seed.score.json" || exit 1
done
```
