# 独立的上下文规划 MCP 入口

[本地适配器](context_stdio.py)只公开 `hia_context_plan` 一个工具。它调用[上下文规划器](CONTEXT.md)，返回候选、证据标识、成本建议和原实现回退。没有生成包、加载候选、安装或部署入口。此前的 `typed_stdio.py` 服务不变。

## 启动与调用

在仓库根目录使用 Python 3.12、项目依赖和 MCP Python SDK 1.29.0。将下面命令配置为本机 stdio 服务。

```bash
python3 -IB experiments/hia_portable_agent/context_stdio.py
```

启动时会先核对规划器、HIA 汇编前端及 Core 验证器的源文件摘要，再检查实际导入路径。返回结构包含适配器摘要和上述三个源文件的摘要。参考产物表首次加载时另行核对四份历史报告。

调用参数的 `request` 直接使用[整表归约](context-records.json)或[图像](context-images.json)的完整 JSON 对象。通过已初始化的 MCP SDK 会话可以这样调用。

```python
import json
from pathlib import Path

path = Path("experiments/hia_portable_agent/context-records.json")
request = json.loads(path.read_bytes())
reply = await session.call_tool("hia_context_plan", {"request": request})
if not reply.isError:
    plan = reply.structuredContent
    assert not plan["execution_authorized"]
    assert plan["cost"]["suggestion"] == "original"
```

若工具报错或没有可用候选，调用方保留原实现。计划中的 packet 是给后端的固定格式请求，不能直接当作机器函数调用。

## 计时来源

可选的同级 `timing` 字段把证据和来源放在一起。没有 timing 时返回 `origin=none`。每次只评估一个与当前 timing_key 匹配的候选。

| 字段 | 调用方实测 | 合成测试 |
|---|---|---|
| origin | caller_measured | synthetic |
| run_id | 1 至 64 个字母、数字、下划线、点或连字符 | 同左 |
| clock | perf_counter_ns 或 monotonic_ns | synthetic |
| report_sha256 | 必须提供原报告的 SHA-256 | 必须省略 |
| evidence | [成本证据](CONTEXT.md)对象 | 同样的字段 |
| evidence_sha256 | evidence 规范编码的 SHA-256 | 同左 |

规范编码可用 `json.dumps(evidence, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")` 得到。服务复算证据摘要，并返回整个 timing 对象的提交摘要。它不会读取外部报告，所以报告摘要和时钟均为调用方声明。返回值的 `measured_by_server`、`report_verified` 和 `measurements_verified` 始终为 false。合成样本的假设选择仅出现在 `cost.simulation`，实际建议仍为 original。即使调用方声明为实测，也不会自动切换。

## SDK 复核

```bash
set -euo pipefail
D=experiments/hia_portable_agent
python3 -IB "$D/context_mcp_trial.py" | cmp - "$D/context-mcp.json"
```

[客户端](context_mcp_trial.py)在独立临时目录中启动两次服务，核对示例和导入源摘要、工具列表、结构化结果及文本结果。计时样本全部为合成数据，拒绝测试涵盖摘要损坏、来源不完整、时钟不符、跨 CPU 复用、可见中间结果、缺失向量特性、未知参数和未知工具。最后再次检查初始请求的结果及工作目录。

[实测记录](context-mcp.json)中两个独立进程各收到 13 次调用，4 次返回候选，9 次按预期拒绝。两次完整的调用序列摘要一致。通过项包括一次仅供模拟的成本比较，未采集真实内核计时。该结果限于本机 SDK 协议及拒绝路径。
