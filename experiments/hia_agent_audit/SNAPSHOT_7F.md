# HIA 源码与产物全量回放

[Hepta 7f2349d](https://github.com/TrillionniumFoundation/Hepta/commit/7f2349d5231c8ee3e1aea0dea461ccb1aba461c9)的 Git 树为 `f09d415ee69186681dc68998a26f8f9b3dc722c8`。在上次固定的 c3b3bdf 源码树上应用两次快照间 105 份文件的变化，按树摘要核对 Git 索引和工作副本。这里记录的是完整树的观察，暂存副本的 HEAD 仍落在较早的 a3b05d1。下面几个入口接受同树的干净检出。

| 层次 | 观察 | 范围 |
|---|---|---|
| [逐项清点](inventory-7f2349d.json) | 7,760 个文件，236,205,131 字节。220 个作者输入和 2,197 个支持输入的现行身份都相符 | 校验文件内容与模式，没有逐行人工判定全部语义 |
| [语法回放](../hia_author_agent/corpus-7f2349d.json) | 478 份 v1、57 份 v2、56 份 JSON。535 份文本全部恢复，含 54 个注释。原文共 66,091,548 字节，源端和目标端共 30,987,944 个位置 | JSON 单独核对。双向语法恢复需要原始材料，未推断任意编译器可用 |
| [单命令回放](frames-7f2349d.json) | 591 份输入产生 599 个匹配产物。544 份原样，18 份选导出，12 份选借用，3 份 HBR1，9 份早期版本迁移，5 份复合输入 | 一个 35 阶段自举得到的 Linux x86-64 命令。47 个原始拒绝和 74 个历史拒绝仍成立。未运行所有产物 |
| 构建检查 | make check 通过，末组 52 个单元测试通过 | 只覆盖 Makefile 约定的检查，后续新增工具另测 |

## 复验

P 指带有仓库依赖的 Python 3.12，ROOT 为上述 Git 树的干净目录，D 指包含新检查脚本的实验根目录 experiments。F 是[从种子重建](../../examples/hia_selfhost_capacity/frames/README.md)的 frames 输出目录。G3 是[作者工具说明](../hia_author_agent/README.md)指定的固定引导工具目录。

```bash
set -euo pipefail
cd "$ROOT"
make check PYTHON="$P"
"$P" -IB "$D/hia_agent_audit/inventory.py" "$ROOT" --index-7f2349d
"$P" -IB "$D/hia_agent_audit/single.py" "$F/second/compiler" --index-7f2349d
"$P" -IB "$D/hia_author_agent/corpus.py" "$ROOT" "$G3" --index-7f2349d --jobs 3 --progress
```

[新增八份源码](additional-7f2349d.json)先由独立固定的旧工具 X 和本轮工具分别生成产物，按摘要比较。其余条目沿用先前记录，不重新定义预期值。每次生成只运行固定的工具。两种 HIA 构建路径共享实现来源，产物字节相同不能代替独立的机器码语义证明。之后发布的 Python 规划器及 MCP 适配实验不在这一快照中。
