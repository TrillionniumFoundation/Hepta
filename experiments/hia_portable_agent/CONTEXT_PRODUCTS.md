# 由上下文建议直接重建 HIA 产物

[规划器](CONTEXT.md)从 HIA 和显式使用条件中推导候选。[产物入口](context_artifact.py)需要原始请求和调用者选中的两个键。它重做规划，只接受在本次结果里同时匹配的一个候选。调用者不能直接指定机器字节、发射器程序或链接参数。

先指定本地已知的 HIA 工具 X 或[从 35 个阶段得到的命令](../../examples/hia_selfhost_capacity/frames/README.md)。产物入口使用该工具从固定 HIA 原文和重新打印的规范语法各重建一次对应发射器及链接器。只有两者输出均与登记的程序逐字节相符才继续。用从当前上下文恢复的请求重新发射 ELF 对象、生成链接映像、核对代码段与符号。输出回执分别记录实际使用的工具和历史参考工具。

产物入口运行指定身份的 HIA 构建工具。它只生成该目录已有静态报告中的算法族，不执行用户的输入程序或生成的业务代码。产物的语义假设、指针可读性、CPU 和 OS 特性仍由调用现场核实。生成成功不能代替部署授权、机器功能验证或收益评估。

## 复验与使用

在 Linux x86-64、Python 3.12 和 [WIDE](WIDE.md) 环境的根目录运行。P 为 Python，X 为已核对的旧版工具，NEW 为分段输出构建目录中的 second/compiler。

```bash
set -euo pipefail
D=experiments/hia_portable_agent
O=$(mktemp -d)
"$P" -IB "$D/context_artifact_trial.py" "$X" "$NEW" > "$O/replay.json"
cmp "$O/replay.json" "$D/context-products.json"
"$P" -IB hepta/hia_context_planner.py "$D/context-records.json" > "$O/plan.json"
read -r proof timing < <("$P" -IB - "$O/plan.json" <<'PY'
import json,sys
with open(sys.argv[1]) as stream:
    plan=json.load(stream)
choice=next(item for item in plan["candidates"] if item["name"]=="avx2")
print(choice["proof_key"],choice["timing_key"])
PY
)
for mode in receipt object image
do
  "$P" -IB "$D/context_artifact.py" "$D/context-records.json" --compiler "$NEW" \
    --proof-key "$proof" --timing-key "$timing" --format "$mode" > "$O/$mode"
done
```

此例明确请求 AVX2 用于重建，未判断当前设备是否应启用。可以从[只读 MCP](CONTEXT_MCP.md)获得相同的两个键。计时键选择具体工作量和可用指令集，证明键绑定语义和参考产物。对复用旧回执的情形，必须另核对回执记录的原始请求摘要。

## 实测边界

[逐项回放](context-products.json)分别使用两个已固定的汇编器，重建四个发射器和一个链接器。每组 598 项直接候选包括 124 个 serial、124 个 split、124 个 packed、112 个 avx2、112 个 avx512 及两项图像展开。112 份分组请求另产生 560 次选择，复用同一批算法。两工具在 1,158 项逐对比较中均产生相同对象和相同链接映像。另核对六次命令输出，四次过期或不匹配选择均拒绝。全程没有替换在用版本。
