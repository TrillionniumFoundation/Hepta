# 大型函数的分段输出

[声明计数版](../declarations/README.md)在复合函数已经完成类型分析后，要求函数渲染器一次写完整个中间结果。渲染器为单段保留 65,536 字节，含消息头。由此会拒绝仍在语言额度内的程序。这里保留原有单段处理，并为函数增加第二段。首段未完成时核对长度、请求和会话，按下一段编号再次请求。第二段必须完成，再检查各段长度、合并后的边界和类型。只在函数解码时采用这一规则。最多两段，未承诺覆盖所有合法函数。

## 复现

在冻结的 `12e3f4f69129d92593fc5a3c87b5bb4a3cd3e992` 根目录运行。S 为本目录，D 为上一代声明计数版构建目录，F 是未占用的输出目录。

```bash
set -euo pipefail
bash "$S/rebuild.sh" "$D" . "$F"
python3 -IB "$S/fields.py" "$F" > fields.json
cmp "$S/fields.json" fields.json
```

[构建脚本](rebuild.sh)用 HIA 编辑既有模块，重建普通和宽容量命令。分别通过文本及规范 Core 回编，与前一轮产物逐字节比较。普通命令的源为 3,312,272 字节，对应 Core 为 8,116,082 字节，最终 Linux x86-64 映像为 4,211,057 字节。脚本还回编上一代命令并核对五个复合程序的 Core 与对象。

[回归结果](fields.json)来自实际提交的 v4 记录。每个程序返回一个嵌套字段的视图，前面放置不同数量的 u8 字段。分别用只读和可写视图测试偏移 0 到 511。两类各有 200 个先前被拒绝的输入，范围为 312 到 511。现在全部 1,024 个展开结果与公开规则一致。偏移 512 对应总计 513 个槽位，两种权限均保持拒绝。另有 14 次直接请求对象时因没有公开标量入口而拒绝。脚本核对完整 Core，没有运行这些私有函数。

[单命令重放](../../../experiments/hia_agent_audit/frames-a3b05d1.json)覆盖固定版本的 583 个文件和 591 份产物，保留 47 次原始输入拒绝和 74 次旧版本对照拒绝。该实验没有改变发行默认值，也没有证明所有程序的最终机器语义。

## 单种子启动全部 35 个阶段

[启动脚本](bootstrap.sh)从 [统一命令](../unified/README.md) 的 31 个阶段继续重建 elaborate、origins、declarations、frames 四个阶段。仅需提供最初的独立种子，保留其 SHA-256 校验。使用 Linux x86-64、Bash、GNU 基础命令，在工作树外预留足够的可用配额。建议至少 2 GiB 供中间产物使用。运行期间不要复用旧构建目录。

```bash
set -euo pipefail
S="$PWD/examples/hia_selfhost_capacity/frames"
O=$(mktemp -d)
bash "$S/bootstrap.sh" "$SEED" "$O/out" > "$O/observed.log"
cmp "$S/bootstrap.log" "$O/observed.log"
F="$O/out/frames"
"$F/second/wide" < "$F/compiler.hepta" > "$O/rebuilt"
cmp "$O/rebuilt" "$F/second/compiler"
```

[实测记录](bootstrap.log)来自一次从头完成的构建。启动时使用 c3b3bdf 对应 Git 树和这里新增的分段配方。种子摘要为 `763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60`。用普通版源码、宽容量版源码及两份对应 Core 各自重建，再核对全部四个文件。此前一次只运行至声明阶段的尝试在写入临时文件时达到磁盘配额，未用其产物接续本轮。早期阶段的完整构建仍依赖已固定的种子及宿主脚本。SOURCE_REBUILD_PASS 只说明该次流程和字节检查通过。
