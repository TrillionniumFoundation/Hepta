# 先验证真实整程序 Core，再放行标量模块发射

这项实验把相邻 `native-module-source` 的 11 个整程序对照改为两段 HIA 实际调用。**正式 Core VM 和隔离原生路径各 11 组，均有 8 组通过、3 组在发射前拒绝。** 两个控制器都在 Hepta 的原始验证限额内。运行的原生代码仅为固定研究控制器，生成的 ET_REL 和 ET_EXEC 均未装载、未执行。

## 结果

下列四例拥有相同的模块图输入和图解析结果。其完整工作区 JSON 和合并后的整程序 Core 各有四个不同摘要。HIA 准入和宿主正式 `verify_program` 的诊断一致。拒绝例中两块目标输出均保持原字节。

| 源码 | HIA 阶段 B 状态 | 正式诊断 | 观察 |
|---|---:|---|---|
| launch | 0 | 通过 | 链接与原验收字节一致 |
| wrong_call_arity | 4294967283 | E_HIA_CALL | 提供方接收一个实参，传入两个 |
| invalid_provider | 4294967285 | E_HIA_SSA | 提供方返回未定义的值 |
| signature_mismatch | 4294967283 | E_HIA_CALL | 调用方传 u64，提供方要求 u32 |

另外七例为 one、spread、weighted、pricing、six、comments 和 alias。8 例阳性覆盖 6 份不同的整程序 Core。每份链接输出与先前同输入的整段字节一致。四组额外 VM 负控分别在导出名、模块头、符号解析及提供方语法阶段拒绝。十组传递负控包括不同程序体互换、声明替换、目标改写、重复 JSON 键和旧图记录。将常量 30 改成 31 后，新程序单独通过正式验证，但无法冒充原程序的结果。

## 哪些步骤由 HIA 完成

| 阶段 | Core 函数数 | 节点数 | VM 峰值步数 | VM 峰值堆字节 |
|---|---:|---:|---:|---:|
| A 从两份 v2 文本形成完整 Core | 161 | 194312 | 3010045 | 109106179 |
| B 先执行整程序准入，再按结果发射 | 211 | 235861 | 5274373 | 16801800 |

1. A 复用已核验的声明提取、v2 展开、名称及类型约束。它保留原 `source_pair`、`frame_pair` 调用前缀，改接新的 `make_frames` 函数。该函数检查并将调用模块单独一行 `exports(entry)` 转为工作区导出可见性。仓库 HIA `assembly_core_frontend` 解析两份完整定义。A 从真实名称和函数体写出工作区，交由 HIA `core_workspace_materialize` 解析模块图、分配内部名称、替换调用目标并生成合并汇编，再用同一个 HIA 前端生成整程序 Core JSON。未补造导入函数体。固定 JSON 标点由 `fragments.py` 在编写阶段产生相应的 HIA 字节写入指令。真实名称、函数体与组包在 HIA 内处理。
2. A 的 16384 和 8208 字节输出各以小端 u64 长度开头，分别装入最长 16376 字节的 Core 和 8200 字节的工作区 JSON。此时没有目标对象。受信宿主对本次不可变原始输入重新解析，校验输出长度、尾部、完整工作区、函数体、声明、原始调用与合并后的函数索引关系，执行正式 `verify_program` 并核对历史通过摘要。只有三个固定的预期拒绝案例允许作为私有负控继续送入 B。任何未预期的拒绝、输入或结果不匹配都停止。没有可提交预制计划、工作区、Core 或重放令牌的用户接口。
3. B 的 `gated_pair` 收到 A 刚返回的整程序原始字节和同次两个 v2 快照。HIA `core_admission` 在私有工作区上完成整程序检查。非零状态直接返回，不进入发射。仅零状态调用原有 134 函数 `source_pair`，继续校验标量 ABI，写出 HIAMODC1、含两份 ET_REL 的 HIALNK01 和 4096 字节的 Linux x86-64 ET_EXEC。两份 HIA 程序中同名 `source_pair` 的后续动作不同，驱动同时固定两个整体 Core 身份。
4. 三个上游程序独立计数为 61187、99877、102478 节点，合计 263542，已高于单个 Core 文档 262144 节点上限。这里保留原校验预算，按两份独立 Core 文档装配。宿主在构建时对已核验上游函数和调用标签做前缀改名，组装后再次走正式验证。两阶段分别使用 128 MiB、32 MiB VM 堆预算。初次试验的 2000 万步配置超过 VM 账本上限，拒绝后将两阶段都收紧为 1000 万步并全量重跑。隔离原生采用每次独立构建的 `invoke_byte_program`，每次子进程限 5 秒、256 MiB，外部构建另计。初次和最终四项原生对照除驱动身份外全部字段一致。

**仍需信任跨阶段驱动。** B 的内部 ABI 本身不从两个 v2 快照重算整程序，不能独立暴露给用户。只依赖一个已通过的 Core、一个模块图或一份历史收据都无法绑定本次源码。下一步可以让固定 HIA 监督程序持有输入和中间缓冲区，直接链接这些控制器并验证调用 ABI。尚未覆盖此类原生跨程序托管、生产发布、运行时身份、自举种子、通用模块或生成目标的安全与性能。

## 顺序性质和适用范围

`prove_gate.py` 从正式验证的 B 提取 5 块分派器，检查 76 个准入函数、134 个发射函数分别在各自封闭的调用图内。它逐条解释有限操作子集，并在 64 位输入长度、两个任意 32 位返回码上查找违反下列规则的路径。

- 长度不在 1 至 16376 时，直接返回 35，无下游调用。
- 长度有效时，恰好调用一次准入器，只传入整程序和两块私有暂存。准入非零则直接返回该状态。
- 长度有效且准入返回零时，依原顺序传递两个源码和两块输出，恰好调用一次原发射入口并传回其状态。

Z3 与 cvc5 对违反分派规则的查询均返回 unsat。把成功条件改成 1、放宽长度一字节或把长度拒绝改成成功时，两个求解器均得到 sat。完整 SMT-LIB 以及三组固定见证保存在 `proof.json`。模型假定分配和被调函数正常返回，依赖已验证 Core 的借用及作用域语义。它不证明被调用的准入器、发射器或机器码本身正确，也没有证明宿主桥接、崩溃行为或整个语言的安全性。

## 复验

本目录默认与 `native-module-source`、`native-module-frame`、`native-link-pair` 同级，也可通过 `--source-dir`、`--frame-dir`、`--pair-dir` 指定。离线检查只用标准库，独立解析这 11 对受限文本的每条语句，逐字节重建工作区、整程序、子进程 stdout 摘要、两阶段输入输出及拒绝状态。它核对 44 份观测和资源账本，不认证收据，不代替正式验证器。

```bash
set -euo pipefail
sha256sum -c SHA256SUMS
python3 -I -S -B fragments.py | cmp - fragments.hepta
python3 -I -S -B review.py | cmp - reviewed.json
```

完整复验使用干净 Hepta `9628db1b819d5b7c1d2ea5fdb2836c347795802a`。将 CHECKOUT 设为检出根，清除 HIA_ 和 HEPTA_ 环境选择器。原环境为 Linux x86-64、CPython 3.12.16、Git、GNU Binutils 2.44。求解器复验额外使用 z3-solver 4.15.4 与 cvc5 1.3.1。若安装在独立目录，可在证明命令后重复附加 `--solver-dir` 和对应 Python 包父目录。

```bash
set -euo pipefail
python3 -I -B run.py --checkout "$CHECKOUT" | cmp - vm.json
python3 -I -B run.py --checkout "$CHECKOUT" --controlled --scope contrasts | cmp - contrasts.json
python3 -I -B run.py --checkout "$CHECKOUT" --controlled --scope extras | cmp - extras.json
python3 -I -B controls.py --checkout "$CHECKOUT" | cmp - controls.json
python3 -I -B prove_gate.py --checkout "$CHECKOUT" | cmp - proof.json
```
