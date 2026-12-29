# 对完整的多函数处理程序直接发射机器码

[构建](rebuild.sh)在 Linux x86-64 上从 HIA 源生成发射器及其封装工具。它按固定的提供者清单重命名函数及调用点，把控制器和 12 个模块合并为一份完整的 v9 汇编。发射阶段读取这份文本，输出完整的 ELF 映像。先前分模块路径的映像只用作独立比较基准。

## 复现

在干净的 [12e3f4f](https://github.com/TrillionniumFoundation/Hepta/commit/12e3f4f69129d92593fc5a3c87b5bb4a3cd3e992) 源码根运行。S 为本目录，M 是 [multi](../multi/README.md) 构建目录，C 是 [guard](../guard/README.md) 的 combined 子目录。W 是工作树外尚不存在的目录。P 使用带仓库依赖的 Python 3.12。

```bash
set -euo pipefail
ulimit -c 0
bash "$S/rebuild.sh" "$M" "$C" . "$W"
"$P" -IB "$S/check.py" "$W" > "$W/evidence.json"
cmp "$S/evidence.json" "$W/evidence.json"
```

## 结果

- 发射器连续重建两代，三份 ELF 逐字节相同。再次汇编原始 selfhost.hepta 得到固定的 B3 映像。
- 新输入为 2,038,791 字节、745 个函数、7,683 个块、33,136 个操作。对各模块分别解析后拼出的 5,042,854 字节 Core 与 guard 的输入逐字一致。
- 两次直接发射和旧分模块构建都得到 2,505,016 字节，SHA-256 为 `f4fbaf5ecc15e94b1623f00f3a8d6cb829eb37a77e01842bd540d3b9fccbd8e8`。
- [独立复核](check.py)逐函数解析容量测试的输入，因公开文本入口另有函数数和长度限制。对每组仍将完整 Core 提交给原检查器及扩容候选。12 组测试中，发射上限分别为 768 个函数、9,216 个块及 40,960 个操作。各组单独测量，不能据此认定任意组合都能装入。合法样例在受限子进程执行。详情见[结果](evidence.json)。

原公开验证器和原发射器仍分别拒绝整份大程序。扩大容量的工具仅用于受控试验。这里沿用已核验的种子、HIA 源生成配方、shell 和系统工具。没有证明所有输入上机器码精化成立，公开默认值未变。
