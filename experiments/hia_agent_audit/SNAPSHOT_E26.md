# HIA 整仓复验与支持清单修复

[固定版本 e26c470](https://github.com/TrillionniumFoundation/Hepta/commit/e26c470be7857d846cbe9c12ecc453e1ac1d868f) 的 Git 树为 `8eac5fad1b666b1076e0fffc6f68eafde8945ca4`。将从 7f2349d 到 06c6ec7 的 87 项变化和之后的 25 项变化应用到两个独立的工作副本，核对各自的索引、文件、模式和树摘要。由于使用本地暂存的树，HEAD 仍是 a3b05d1。下列脚本也接受同树的干净检出。

## 清单修复

06c6ec7 当时列出的 2,197 项支持文件全部匹配，但 make check 失败。原有清点只核对清单内文件，漏掉了新文件。重新生成完整清单，唯一变化是增加 `hepta/hia_context_planner.py` 的身份。补入清单后，make check 通过，含前两项检查和最后 52 项单元测试。清点脚本也开始独立检查 hepta 下面所有受 Git 跟踪的 Python 模块是否列入清单。软件包以外的支持输入仍以仓库生成器为准。

| 观察 | 结果 |
|---|---|
| [逐项清点](inventory-e26c470.json) | 7,867 个文件、238,690,113 字节。220 个作者输入和 2,198 个支持输入无摘要差异，329 个软件包 Python 文件均在支持清单内 |
| [语法回放](../hia_author_agent/corpus-e26c470.json) | 478 份 v1、65 份 v2、56 份 JSON。543 份汇编文本恢复原文共 66,212,343 字节和 144 条注释，核对 31,047,176 个位置。全转 v1 为 67,080,717 字节，转 v2 为 56,742,852 字节，减少 15.41% |
| [新源码](additional-e26c470.json) | 六个较早的新增程序、ARM64 后端和规范语法前端共八份，由固定的 X 与 frames 两个工具分别发射并比较 |
| [单命令回放](frames-e26c470.json) | 599 份输入重建 607 份已记录产物。552 份直接接受，18 份选导出，12 份选借用，3 份 HBR1，9 份历史升级，5 份复合输入。保留 47 次原始拒绝和 74 次历史拒绝 |
| Agent | 9 项规划单元测试通过。[MCP 回执](../hia_portable_agent/context-product-mcp.json)和[离线核验报告](../hia_portable_agent/context-verification.json)逐字节复现 |

语法回放在前一版临时目录中首次缺少 author.hepta，复制该版本的完整依赖后跑通。上表记录的是固定版本 e26c470 的独立运行。位置恢复需要原始材料。文件核对不代表逐行人工检查，两版构建工具有共同来源，未逐个运行全部产物。

## 重放

使用 Linux x86-64，Python 3.12 和仓库依赖。ROOT 指上面固定的 Git 树，D 指本报告所在检出的 experiments 目录。F 为[单种子构建](../../examples/hia_selfhost_capacity/frames/README.md)产物目录，G3 为[作者工具](../hia_author_agent/README.md)的固定工具目录。X 为[上下文构建](../hia_portable_agent/CONTEXT_PRODUCTS.md)指定的引导工具。交互测试使用 MCP SDK 1.29.0，求解器版本为 Z3 4.15.4。

```bash
set -euo pipefail
cd "$ROOT"
make check PYTHON="$P"
"$P" -B -m unittest tests.test_hia_context_planner
"$P" -IB "$D/hia_agent_audit/inventory.py" "$ROOT" --index-e26c470
"$P" -IB "$D/hia_agent_audit/single.py" "$F/second/compiler" --index-e26c470
"$P" -IB "$D/hia_author_agent/corpus.py" "$ROOT" "$G3" --index-e26c470 --jobs 3 --progress
A="$ROOT/experiments/hia_portable_agent"
"$P" -IB "$A/context_product_trial.py" "$X" "$F/second/compiler" | cmp - "$A/context-product-mcp.json"
"$P" -IB "$A/context_verify_trial.py" "$F/second/compiler" | cmp - "$A/context-verification.json"
```
