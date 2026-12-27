# 两份正式检查的投影如何绑定到一份超限 HIA Core

**已对一份固定的 310 函数文档完成独立语义复核。原验证器仍对整份文档返回 E_HIA_LIMIT。** 本实验把每个真实函数体、调用位置、参数名、效果、基本块和资源流绑定回唯一的规范输入。输出为审查材料，没有颁发整程序 `VerifiedProgram`，没有放宽任何预算，没有调用后端、加载对象或执行目标代码。

| 输入 | 真实函数体 | 导入占位 | 节点 | 原 `verify_program` |
|---|---:|---:|---:|---|
| 第一页 | 150 | 1 | 186,502 | 通过 |
| 第二页 | 160 | 18 | 182,426 | 通过 |
| 固定整程序 | 310 | 0 | 368,250 | 字典和规范字节两条路径都拒绝 |
| 独立合法对照 | 218 | 0 | 247,139 | 整体通过，两份新投影也通过 |

完整文档为 `hepta.hia.program.v9`，模块 `full_handoff`，规范字节共 3,405,736 字节，SHA-256 为 `181ebd24e25b8e59063e00f2077b8424c2cc218963bdc5b8cee4f03e71a4f02d`。原节点上限 262,144，超过 106,106。JSON 最大深度为 9，单函数最多 217 个基本块。控制器来源、原验证器和两页身份见 `audit.json`。两份 xz 文件只含原投影的规范 JSON 文本。

## 实测

| 逐项对照 | 310 函数的两份原页 | 218 函数的两份新页和合法整程序 |
|---|---:|---:|
| 基本块 | 4,906 | 3,273 |
| 指令 | 21,579 | 14,322 |
| CFG 边 | 5,719 | 3,746 |
| 已知目标的汇合或回边 | 1,123 | 691 |
| 边上传递的资源能力 | 11,030 | 7,802 |
| 调用位置 | 3,377 | 2,494 |
| 跨页调用位置 | 896 | 72 |
| 返回点 | 1,397 | 1,007 |

`model.py` 独立实现固定子集的标量指令、内存指令、调用、SSA、借用生命周期和 CFG 传递。生产端对照只读已经由原 API 准入的每一页，按原始接口重放 `_BlockCheck`。每条指令后比较局部类型环境、完整能力状态和已需效果，每个终结点和每条边比较状态。合法的 218 函数对照额外对整份正式通过的程序做同样重放，逐函数结果与两份新页完全一致。310 函数的超限整程序无法取得同样的整体生产对照。

额外检查覆盖以下情况。

- `aliases.py` 枚举所有合法的共享只读根划分，得到 379 种函数入口、5,097 种块状态和 3,581 个调用上下文，其中 45 个调用出现共享根。覆盖全部 3,377 个静态调用位置。两个会共享可写根的错误入口都被拒绝。
- `effects.py` 对 1,061 对不同的调用者和被调函数构建全局效果约束。四轮有效传播后收敛，125 个函数声明比最小闭包更宽。按声明逐条检查仍然保留。Z3 和 cvc5 均找不到比所算闭包少任一必需效果的合法解。移除唯一的 `B_4` 到 `A_120` 调用约束，两个求解器均允许 `B_4` 漏掉 write。完整图中存在 `B_182` 自递归。
- `controls.py` 复现 23 个独立变更。15 个调用、CFG、SSA、效果或资源错误同时被原页验证和独立检查拒绝。另 8 个替换对单页类型合法，仍被组合身份检查拒绝，覆盖改形参名、改效果、插入空的返回借用声明、换占位陷阱、改常量、调序、换模块和跨页重名。

[PROOF.md](PROOF.md) 说明组合推理、实际覆盖和不能推出的全局规则。当前结果适用于固定文档及指定参考实现，未证明验证器本身正确、任意源码等价、进程安全或机器指令精化。

## 独立离线复验

以下操作只使用 Python 标准库，工作目录为本目录。它们重建规范文档、逐指令复算、核对别名、拒绝 23 组变更，并导出效果求解器输入的摘要。此过程不重新运行生产验证器，也不认证先前生成的收据。

```bash
set -euo pipefail
sha256sum -c SHA256SUMS
python3 -I -S -B offline.py | cmp - inventory.json
python3 -I -S -B aliases.py | cmp - aliases.json
python3 -I -S -B controls.py --standalone | cmp - standalone.json
python3 -I -S -B effects.py --export full | sha256sum
python3 -I -S -B effects.py --export missing_edge | sha256sum
```

后两项与 `effects.json` 中的 `smt2_sha256` 对照。保留管道之前的标准输出即可取得完整 SMT-LIB。原求解器为 z3-solver 4.15.4 和 cvc5 1.3.1。若包未安装在解释器默认路径，可重复指定 `--solver-dir` 和相应包父目录。

```bash
set -euo pipefail
python3 -I -B effects.py | cmp - effects.json
```

## 从原源码重新生成并比较生产校验

原环境为 Linux x86-64、CPython 3.12.16、Git。使用干净 Hepta 检出 `9628db1b819d5b7c1d2ea5fdb2836c347795802a`，将 CHECKOUT 设为检出根并清除 HIA_、HEPTA_ 环境选择器。本目录默认与 `native-module-unified`、`native-module-handoff`、`native-module-admit`、`native-module-source`、`native-module-frame`、`native-link-pair` 同级。可以用 `--unified-dir`、`--hand-dir`、`--admit-dir`、`--source-dir`、`--frame-dir`、`--pair-dir` 指定各来源。

```bash
set -euo pipefail
python3 -I -B audit.py --checkout "$CHECKOUT" | cmp - audit.json
python3 -I -B controls.py --checkout "$CHECKOUT" | cmp - controls.json
```

`audit.py` 按原 A、B、监督器和冻结的等价函数复用规则重新生成精确文档，用两种独立的切分方法生成两页并逐字节比较，再检查页身份和原验证器结果。所有摘要用于标识版本与重放，不能单独授权运行。
