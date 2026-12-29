# HIA 源码和机器码全量重放 · a2f28ea

固定 [Hepta 开发提交 a2f28ea](https://github.com/TrillionniumFoundation/Hepta/commit/a2f28ea9a35354ce76457f73071683b85b34a960)，Git 树为 `2aa8988573da7c4aa4bd3fcd5d85c6e558c5b0dd`。相对 [586d7e1](SNAPSHOT_586.md) 新增 642 个文件，修改 4 个文件，没有删除。分母固定在该提交。后续实验及本文档不在该树内。

[整仓清点](inventory-a2f28ea.json)逐路径核对全部 8,656 个 Git 文件，合计 259,134,662 字节。220 项作者输入、2,198 项支持输入、329 个 Python 包成员与清单相符。[631 份 HIA 输入](inputs-a2f28ea.json)合计 68,019,092 字节，其中汇编 v1 有 484 份，v2 有 91 份，Core 或复合 JSON 有 56 份。从上个快照新增 20 份源码。文件清点不能替代逐行语义证明。

## 方法和实测

在 Ryzen 主机上按 Git 对象取回固定树并核对全部文件及模式。首次检查发现工作副本以硬链接复用文件，仓库的来源检查拒绝了工具文件，第二次又拒绝目录清单文件。为受检查的文件创建独立副本后，原版 make check 通过，包括 2 项源码和 52 项单元测试。初始清点还发现新增或修改文件的权限为私有暂存模式。按 Git 模式修正这 646 个文件后再次运行清点，未修改仓库内容、检查规则或 HIA 默认限额。

Xeon 另取相同的 631 份 HIA 输入并逐文件核对。两台 Linux x86-64 主机分别以 [FRAMES](DIRECT_586.md) 和 [独立构建的普通编译器](../../examples/hia_selfhost_capacity/standalone/README.md)执行同一份矩阵。4 轮均产生相同的接收和拒绝记录。每轮有 640 件非空产物，633 种摘要，合计 84,815,639 字节。另以三种工具分别核对了 [74 项历史拒绝](controls_a2.py)，每种每台均通过。

| 入口 | 不同输入 | 产物数 | 产物字节 |
|---|---:|---:|---:|
| 原文 | 582 | 582 | 82,193,217 |
| 导出 | 18 | 18 | 87,560 |
| 借用 | 12 | 17 | 99,568 |
| HBR1 | 3 | 6 | 2,283,558 |
| 旧版本升级 | 9 | 9 | 103,128 |
| 复合 | 5 | 5 | 33,520 |
| 适配入口 | 2 | 3 | 15,088 |

582 份原样生成，占 92.23%。其余 49 份原始输入必须返回 2，标准输出和标准错误均为空。随后才按固定入口重放。适配入口增加 HIA 代码。本矩阵没有执行产物，不据此声称每个产物都满足运行语义。

## 启动配置的独立选择

[新增 20 份输入](new-read-a2f28ea.json)分别由 FRAMES、普通版、强制大程序版处理，按该顺序记录返回值、字节数和 SHA-256。三种均能处理这 20 份，最后一种的启动代码不同。扩展到全部 582 份直接输入后，[强制大程序版](startup-a2f28ea.json)有 375 份相同、188 份只改变 12 个启动字节、19 份被拒绝。19 份为 8 份 v1 和 11 份 JSON。

[双路径配置](../../examples/hia_selfhost_capacity/standalone/DUAL.md)保持原发射器选择并为两条路径提供大启动区。[全矩阵记录](dual-a2f28ea.json)每行给出路径、产物序号、先前强制大程序的分类、新结果、产物字节及 SHA-256。原先的 19 份全部恢复，58 件带显式入口的产物也全部保持原字节。总计 452 件不变、188 件只改变启动区，49 项裸输入拒绝不变。核对变化时按预先固定的位置和两个方向的字节值，将大启动区还原后核对完整原产物摘要。缓冲区长度会被程序读到，不能从这一结果推断运行结果保持不变。

## 复验

ROOT 指向干净的 a2f28ea 检出，D 指向包含本文件的新版本目录。F 是 FRAMES，P 是 [profile.sh](../../examples/hia_selfhost_capacity/standalone/PROFILE.md) 输出目录，U 是 [dual.sh](../../examples/hia_selfhost_capacity/standalone/dual.sh) 输出目录。所有路径均为绝对路径。使用 Python 3.12 以及项目测试依赖。

```bash
set -euo pipefail
T=$(mktemp -d)
cd "$ROOT"
make check PYTHON="$(command -v python3)"
python3 -IB "$D/inventory.py" "$ROOT" | cmp - "$D/inventory-a2f28ea.json"
bash "$D/replay_a2.sh" "$ROOT" "$F" "$T/frames"
bash "$D/replay_a2.sh" "$ROOT" "$P/compiler" "$T/ordinary"
for n in receipts refused sources.sha256
do
    cmp "$T/frames/$n" "$T/ordinary/$n"
done
for tool in "$F" "$P/compiler" "$U/both"
do
    python3 -IB "$D/controls_a2.py" "$tool"
done
python3 -IB "$D/compare_startup.py" "$ROOT" "$P/compiler" "$P/full" "$T/ordinary/plan" > "$T/startup"
cmp "$T/startup" "$D/startup-a2f28ea.json"
python3 -IB "$D/compare_dual.py" "$ROOT" "$U/both" "$T/ordinary/plan" "$T/startup" | cmp - "$D/dual-a2f28ea.json"
```

[重放脚本](replay_a2.sh)将 [旧矩阵](products.plan) 和 [20 项增量](additional-a2f28ea.plan)按路径及序号合并。每次从头枚举全部 HIA 路径，并在运行后复查摘要。生成的 plan、sources.sha256、receipts、refused 的 SHA-256 顺序如下。

```text
2e76404c989e94e0e2aa33d44cd8c531b899eea0008b7c775a642da2aa41ca75
6337f1c71659bcc3360e02f333e1eaec2920bb4e114143c0d30026d5568f7582
fe989fb42297be26c6f4d1015b1944a7eaa68d5b10e9896293a72555a61feb25
2824ab006b335e4892fb05eba4200a52725d83cc5a25bf0d4f302837c3c031c1
```
