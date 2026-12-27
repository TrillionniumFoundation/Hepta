# HIA 终端区间选择器的等价化简

范围限于 [Runtime 5603084 的 terminal_interval_v1](https://github.com/TrillionniumFoundation/hepta-runtime/tree/560308443a2e274e591177b2a98c0eec9b8e2003/tools/wsp-quality/terminal_interval_v1)。保留 `wsp_terminal_interval(parent_action:u64,lower_bits:u64,upper_bits:u64) -> u64` 的原导出、参数顺序、空效应、单块结构和返回。两份源码是互斥的同名实现，需分别组装。

| 文件 | 操作数 | v2 源码字节 | 规范 Core 字节 |
|---|---:|---:|---:|
| [interval29.hepta](interval29.hepta) | 29 | 1,867 | 3,728 |
| [interval27.hepta](interval27.hepta) | 27 | 1,737 | 3,486 |

[INTERVAL_SELECTOR.core.json](INTERVAL_SELECTOR.core.json) 和 [EDGE_DOMAIN.json](EDGE_DOMAIN.json) 保持上游原始字节。前者包含末尾 LF，SHA-256 为 `a21e9f6bfeb7f84c87303ce949474ac900e61a8c220442221673db79f44ac81a`。去掉 LF 后的规范 Core SHA-256 为 `10401d7b61d6707e4a54703cf944ba95cbbc29468e22bd5ce08a68b95be52c74`。脚本以任意精度整数读取所有常量。

## 等价理由

记 N = 2⁶⁴，Z = 2⁶³，H = 0x3fe0000000000000，O = 0x3ff0000000000000，均按无符号整数解释。Z 是 binary64 负零。令 norm(x) 在 x = Z 时取整数零，其余取 x。对于任何 u64 字，

```text
(x <= O) or (x == Z)   ==   (norm(x) <= O)
```

x 等于 Z 时两边都真，其余情况两边都是 x ≤ O。原实现已经为端点排序计算 norm(x)，因此可以先规范化再比较，每端消掉一个 bool.or。原文第 15 至 22 行的两段由候选第 15 至 20 行替换，其余运算和常量保持原样。保留负零的精确归零很重要。例如 L 为负零、U 为正零时，把 L 改成位型 4 会把合法零区间误判成逆序。

IEEE 解释采用 binary64 位型约定。无符号区间 [0,O] 包含从正零到 1 的所有非负有限编码，符号位为零时指数和有效数字的词典序与数值序一致，次正规数也适用。唯一额外合法的负号编码为 Z。动作非法先返回 7，再按端点非法返回 6、逆序返回 8。合法时仅动作 4 且 L > 0.5 改成 5，或动作 5 且 U < 0.5 改成 4，其余保持父动作。尤其 [0.5,0.5] 对动作 5 返回 5。

## 证明为何覆盖 2¹⁹² 个输入

[replay.py](replay.py) 固定上游 Core，机械执行两处替换。默认还通过仓内正式 HIA 汇编器将两份 v2 原文和各自规范 v1 重新组装，要求与预期 Core 逐字节一致。用正式位置表检查每个操作的原文行号。

1. 动作划为 0 到 5 六个单值和 [6,N) 一段。原始端点各按 0、1、H、H+1、O、O+1、Z、Z+1、N 九个切点划成八个左闭右开段。不同段的大小关系已知。两个端点落入同一个多值段时再分 L < U、L = U、L > U，单值段只取等号。因此共 7 × (8² + 4 × 2) = 504 个互斥且穷尽的类。
2. 每个 u64 值保留原始参数标识和整个区间，或为确切常量。比较由区间分离、同一变量、同值单点或已分出的端点次序决定。bool 操作输入均为已确定的真值，select 保留被选中的参数或常量。因此按 SSA 顺序归纳，每个比较结论在全类上成立。遇到不确定比较、新运算或不能确定为单个数值的返回立即拒绝。逐类核对全部保留的具名值、两个返回值和单独的决策规则。
3. 不同段的端点对权重为两段宽度之积。宽度 m 的同段等号权重为 m，两个严格次序各为 m(m−1)/2。再乘动作段宽度。每类均有具体见证。权重总和必须等于 2¹⁹²。归零后的相等对有 N+2 个，另两个次序各有 (N²−N−2)/2 个，再各乘 N 个可能动作。报告使用十进制字符串保存大整数。
4. 独立计数采用 F(v) = (v²+v+2)/2，表示含两个等价零编码的 v 个字中的有序对数。有效编码有 V = O+2 个，有序对数 W = F(V)，严格低于半点的有序对有 B = F(H+1) 个，严格高于半点的有序对有 P = (O−H)(O−H+1)/2 个。结果 0 至 3 各 W，结果 4 为 W−P+B，结果 5 为 W−B+P，结果 6、7、8 依次为 6(N²−V²)、(N−6)N²、6(V²−W)。脚本核对每项与 [counts.json](counts.json) 一致。

## 复验

在当前目录使用 CPython 3.14.4 和可信的 Hepta 源码树。本次汇编器使用 [0785eef](https://github.com/TrillionniumFoundation/Hepta/tree/0785eef9cebb818efdf88cfb31617acaeb839466) 的干净检出。默认从仓库根导入汇编器。若本目录单独复制，可加 `--hepta "$H"` 指向受信的树。清除以 HIA_、HEPTA_ 开头的环境选择器。操作者自行固定检出身份，脚本不调用 Git 或下载依赖。

~~~bash
set -euo pipefail
python3 -I -S -B replay.py
out=$(mktemp -d)
python3 -I -S -B replay.py --cells > "$out/interval-cells.json"
python3 -I -S -B replay.py --positions > "$out/interval-spans.json"
python3 -I -S -B replay.py --source 29 | cmp - interval29.hepta
python3 -I -S -B replay.py --source 27 | cmp - interval27.hepta
python3 -I -S -B replay.py --core 29 | sha256sum
python3 -I -S -B replay.py --core 27 | sha256sum
~~~

默认摘要包括操作位置、精确字节数与摘要、归一化后的次序计数、返回值计数及 12 个有具体反例的语义负控。另有不可判定比较和超出范围的算术两项拒绝对照。负控仅作用于内部模型。完整类别表以十六进制闭区间记录每个参数，次序 −1、0、1 分别表示小于、相等、大于。`--positions` 提供 v2 与 v1 的逐节点位置。`--model-only` 独立使用标准库，明确返回 `official_assembly=false`，不提供组装结果。

公开网格为 10 × 21 × 21 = 4,410 组输入，按返回值 0 至 8 的计数为 67、67、67、67、90、44、1920、1764、324。另可用 Node.js 18 或更新版本运行 `node crosscheck.mjs`，独立读取两份源码的指令行，以 BigInt 和 DataView 比较该网格及 504 个类的具体代表，并对照固定计数。代表值与网格是抽样对照，普遍性来自上述逐类推理。

信任边界包括 HIA 前端、有限解释器、计数和 IEEE 位型约定。没有独立内核验算、机器发射、目标执行、私有 TRAIN 回放或任何性能结论。原 29 操作实现的 ELF 收据不自动适用于新 Core。新机器计划须另行绑定对应的源码、规范 Core、发射字节、ABI 及最终链接映像。

## Linux 复验

两份源码分别经官方 HIA 前端验证，规范化到 v1 后再次装配，逐字节返回各自的 Core，提取每条操作的源码位置。原始和简化版本有不同的 Core 标识。语义等价化简需要新的身份和证据，不能作为保持同一 Core 的语法糖。正式运行核对了 504 个类别、4,410 个边界组合、12 个具体反例及两个超范围拒绝，见 [observed.json](observed.json)。

首轮检查在变异对照中触发了预期范围外的比较。变异后的常数 4 可将原有区间进一步切开，原来的类别对变异程序未必可判定。现仅在负控中寻找并核对具体反例。原版、候选及参考规格的全类别比较原样保留，遇到不可判定比较照常拒绝。
