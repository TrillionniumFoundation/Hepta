# 独立检查单份 Core 和合并后的程序

在 Linux x86-64、固定 [12e3f4f](https://github.com/TrillionniumFoundation/Hepta/commit/12e3f4f69129d92593fc5a3c87b5bb4a3cd3e992) 干净检出中运行。G 为本目录绝对路径，O 为工作树之外的新目录。P 为带仓库依赖的 Python 3.12。其余输入沿用 [multi](../multi/README.md) 的构建目录、独立冷启动报告和其实际 SHA-256。PARSE 是由 examples/hia_assembler/rebuild.sh 生成的 bin/parse。

```bash
set -euo pipefail
mkdir -m 700 "$O"
bash "$G/rebuild.sh" "$M" . "$O/verify"
bash "$G/guard.sh" "$O/verify" "$N" "$U" "$M" . "$O/checked"
"$P" -IB "$G/audit.py" "$COLD" "$SHA" "$O/verify" "$O/checked" > "$O/guard.json"
bash "$G/combine.sh" "$O/verify" "$D" "$M" "$PARSE" "$O/combined"
"$P" -IB "$G/check.py" "$D" "$M" "$O/combined" > "$O/combined.json"
cmp "$G/combined.json" "$O/combined.json"
```

[原版命令](guard.json)从 HIA 重建，与仓库冷启动 B3 构建器产生相同的校验程序。它验证 51 份原始 primitive Core，拒绝直接读取 5 份 composite 源码，接受其展开结果。每次冷启动单独绑定报告摘要，复跑时相应字段会变化。复合源码仍需独立的 schema 和展开正确性检查。

[合并实验](combined.json)把控制器和十二个组件的实际函数及调用关系纳入同一项检查。合并结果 745 个函数、542,082 个节点，共 5,042,854 字节。公开规则拒绝，原生原版命令返回 3。独立实验映像将节点预算设为 1,048,576，状态和临时存储分别为 268,435,456 和 67,112,960 字节。该映像接受完整程序，对缺失模块、重复定义均返回 2。脚本另用仓库函数逐一定义核对。实验没有改动默认上限，不为编译正确性或整机安全背书。
