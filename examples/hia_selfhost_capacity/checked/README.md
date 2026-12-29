# 从 Core 单命令重建自身

[独立结果](evidence.json)记录 Linux x86-64 私有自举。扩容命令读取完整 v9 primitive Core，在同一进程执行原生准入、汇编渲染和直接机器码发射。它既能从自己的 Core 生成自己，也能从普通版 Core 生成普通版。两代重建后两个文件分别与种子逐字相同。普通命令再从 745 函数的 Core 生成 2,505,016 字节的多函数处理程序，与上一阶段结果相同。

| 入口 | 函数 | 节点 | ELF 字节 |
|---|---:|---:|---:|
| compiler | 244 | 276,460 | 1,370,223 |
| wide | 244 | 276,478 | 1,370,234 |

## 复现

进入干净的 [12e3f4f](https://github.com/TrillionniumFoundation/Hepta/commit/12e3f4f69129d92593fc5a3c87b5bb4a3cd3e992) 根目录。S 为本目录，W 为 [whole](../whole/README.md) 构建目录，C 为 [guard](../guard/README.md) 的 combined 目录。O 为工作树外新目录，P 为带依赖的 Python 3.12。后两个参数为 [multi](../multi/README.md) 同一冷启动报告及其实际摘要。

```bash
set -euo pipefail
ulimit -c 0
bash "$S/rebuild.sh" "$W" "$C" . "$O"
"$P" -IB "$S/check.py" "$O" "$COLD" "$SHA" > "$O/evidence.json"
"$O/second/wide" < "$O/wide.json" > "$O/rebuilt"
cmp "$O/rebuilt" "$O/second/wide"
"$O/second/compiler" < "$O/aggregate.json" > "$O/filter"
cmp "$O/filter" "$W/direct"
```

[重建脚本](rebuild.sh)依赖初始可信种子、shell 和文件工具。单次从 Core 生成 ELF 不调用 Python 或外部汇编器。独立审计用 Python 检查完整输入和布局改动，覆盖键顺序变化、超限、所有权和旧版 schema 拒绝。冷启动的报告摘要依执行目录与时间而变。普通命令和扩容命令分别绑定其输出。平坦模式继续拒绝带局部缓冲区所有者的源码。

公开 Core 入口的 262,144 节点上限未改，两份命令源码仍触发其 E_HIA_LIMIT。任意 Core 输入、所有平台、编译器语义精化及从空机器开始的完整发布流程仍未验证。
