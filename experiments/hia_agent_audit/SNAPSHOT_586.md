# 开发分支整仓复验和两份内部模块的入口

[固定提交 586d7e1](https://github.com/TrillionniumFoundation/Hepta/commit/586d7e1678220e7e73c0de4fb0be21a01cb29757) 的树是 `23b69e6a46105c3ea88e4c7c2d635ca41656e84c`。以已核对的 e26c470 为底，逐文件应用 31 个提交涉及的 151 项净变化。在独立工作树中比对 Git 索引、文件内容、权限、额外路径和树号。工作树的 HEAD 仍为 a3b05d1，下面脚本使用固定索引校验，允许同树的干净检出。此后新增的文件不在分母中。

| 检查 | 观测结果 |
|---|---|
| [文件和依赖](inventory-586d7e1.json) | 8,014 个文件共 242,051,437 字节，220 份作者材料和 2,198 份支持材料摘要一致。329 份 Python 包成员 |
| [语法回放](../hia_author_agent/corpus-586d7e1.json) | v1 有 483 份，v2 有 72 份，Core JSON 有 56 份。555 份文本均可还原，共 66,478,109 字节、165 条注释，31,179,114 个位置对应。统一转换为 v1 是 67,363,276 字节，转成 v2 是 56,984,341 字节，减少约 15.41% |
| [单命令回放](frames-586d7e1.json) | 611 份输入重建 620 份产物。562 份原样接受。49 份原始拒绝为 18 份选导出、12 份选借用、3 份 HBR1、9 份升级、5 份复合、2 份附加入口。74 项旧版拒绝不变 |
| 回归 | make check 通过。另有 9 项规划测试通过，[上下文工具](../hia_portable_agent/context-product-mcp.json)和[翻译核验](../hia_portable_agent/context-verification.json)记录均逐字节相同 |

## 为什么需要附加入口

[新增的 12 份材料](additional-586d7e1.json)经 X 和 FRAMES 两版工具回放，10 份直接得到相同的结果。word_frames.hepta 和 word_quotient.hepta 在两版工具中裸输入均返回 2 且无输出。它们原本是内部函数，包含借用和额外参数。两版工具的既有借用入口要求固定签名。

在这两份源码之后显式加入 HIA 小函数，使用现有 bufpair 前缀选择，保留原文和原拒绝。清单按顺序记录前缀、产物摘要和后缀。decode_frame 以两个零参数调用解码器。encode_frame 调用正常结果编码并用数据长度做状态码。divide_words 以小端序读取两个 u64，拒绝错误长度、输出容量不足和除数为零，再写出八字节结果。该接口显式改变调用约定，不能把这三个对象当作原始模块裸输入成功。

[运行脚本](adapters.py)逐个检查两种工具和三件对象的摘要及完整字节，再仅对固定对象用 GNU ld 链接和 Linux x86-64 实机调用。[调用记录](adapters-586d7e1.json)共 1,362 次，661 次成功，701 次预期拒绝。该检查独立于整仓单命令的产品比较。其余文件没有在该步全部执行。两种工具有共同来源，位置恢复依赖原始材料，这些结果都不能替代对完整语言和硬件的语义证明。

## 重放

使用 Linux x86-64，Python 3.12 和仓库依赖。ROOT 指上面固定的 Git 树，D 指本报告所在检出的 experiments 目录。F 为[单种子构建](../../examples/hia_selfhost_capacity/frames/README.md)产物目录，G3 为[作者工具](../hia_author_agent/README.md)的固定工具目录。X 为[上下文构建](../hia_portable_agent/CONTEXT_PRODUCTS.md)指定的引导工具。交互测试使用 MCP SDK 1.29.0，求解器版本为 Z3 4.15.4。

```bash
set -euo pipefail
cd "$ROOT"
make check PYTHON="$P"
"$P" -B -m unittest tests.test_hia_context_planner
"$P" -IB "$D/hia_agent_audit/inventory.py" "$ROOT" --index-586d7e1
"$P" -IB "$D/hia_agent_audit/single.py" "$F/second/compiler" --index-586d7e1
"$P" -IB "$D/hia_author_agent/corpus.py" "$ROOT" "$G3" --index-586d7e1 --jobs 3 --progress
"$P" -IB "$D/hia_agent_audit/adapters.py" "$X" "$F/second/compiler" | cmp - "$D/hia_agent_audit/adapters-586d7e1.json"
A="$ROOT/experiments/hia_portable_agent"
"$P" -IB "$A/context_product_trial.py" "$X" "$F/second/compiler" | cmp - "$A/context-product-mcp.json"
"$P" -IB "$A/context_verify_trial.py" "$F/second/compiler" | cmp - "$A/context-verification.json"
```
