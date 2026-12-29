# 独立复算四列候选的 MCP 工具

[本地适配器](matrix_offer_stdio.py)将[已有 HIA 候选的选择规则](MATRIX_OFFER.md)作为两个只读工具提供给 agent。结果说明给定的费用和上下文假设是否值得在本机继续检查。工具不接受代码、路径、程序字节或自填的收益样本，不编译、加载、执行或替换矩阵入口。调用端保留现有实现。

## 启动与调用

在可信 Linux x86-64 工作区使用 Python 3.12、MCP Python SDK 1.29.0 和原实验的 Z3 依赖。该单独的 stdio 进程可从仓库根目录按以下命令启动。无需 X、独立上游快照或 C++ 和 Rust 工具链。原有[上下文规划服务](CONTEXT_MCP.md)保持不变。

```bash
python3 -IB experiments/hia_portable_agent/matrix_offer_stdio.py
```

| 工具 | 输入 | 结果 |
|---|---|---|
| `hia_matrix_offer_context` | `incumbent` 和 `task` | 完整的固定描述，默认 `opt_in=false`，额外费用上界未知 |
| `hia_matrix_offer` | `request` 和 `local_upper_ns` | `retain` 或 `eligible_for_local_check`，给出依据与费用门槛 |

现有入口可选 `hia_sse2`、`gxx_avx2`、`clangxx_avx2` 或 `rustc_avx2`。任务为 `short`、`probe`、`primary`、`repeat` 或 `shift`，对应[固定请求序列](MATRIX_OFFER_PROTOCOL.md)。下面以已初始化的 MCP SDK 会话为例，演示明确的假设费用，单位为纳秒。

```python
reply = await session.call_tool("hia_matrix_offer_context",
                                {"incumbent": "rustc_avx2", "task": "primary"})
assert not reply.isError
request = reply.structuredContent["request"]
assert request["opt_in"] is False
# Example assumptions only. An actual caller must check the contract and both cost limits.
query = dict(request, opt_in=True, other_upper_ns=0)
reply = await session.call_tool("hia_matrix_offer",
                                {"request": query, "local_upper_ns": 20_000_000})
assert not reply.isError
advice = reply.structuredContent
assert advice["status"] == "eligible_for_local_check"
assert not advice["execution_authorized"] and not advice["replacement_enabled"]
```

该描述是历史条件模板。调用方需要先核对自己的图、数值语义、入口身份、可用处理器特性、输入布局和任务与模板一致。工具不探测本机，也不核验调用方存在已装入的候选。费用字段按调用方的假设处理。任何身份、费用或本地验证不确定，或工具返回错误时，均应继续使用原实现。

## 决策与来源

启动时核对十份 Python 源文件的 Git 对象标识和实际导入路径。若适用，工具从固定[第一份](reuse-710703.json)和[第二份](reuse-710704.json)历史记录重新合计对应实现与 HIA 候选的原始调用时间。仅主任务及重复任务提供匹配依据。G++ 缺少这组历史对照，因此保留。

- `local_upper_ns` 为调用方对本机检查费用给出的界限，`other_upper_ns` 为其他额外费用的上界。如果任一项未知，传入 JSON 的 null。不得把未知模型或等待费用当作零。
- 两次历史节省都必须严格超过 `2 × (local_upper_ns + 1,000,000 + other_upper_ns)`。服务返回原始差额、费用门槛和历史来源标识。未覆盖的额外费用会改变这个判断。
- 即使满足门槛，工具也只返回待本地核对的候选名。活动入口、浮点约束、CPU、装入字节和上下文仍须由本地受信程序核实。这里不把一次 MCP 交互的费用计入原有的性能数据。

## 独立客户程序

[SDK 客户程序](matrix_offer_mcp_trial.py)不导入规则、适配器或计时模块。在两个独立临时目录中分别启动新进程，核对只读工具列表、结构化与文本响应、源标识和工作目录。独立复算过程如下。

1. 从服务取回 20 个默认关闭的模板，重建两个留出试验中实际提交的请求摘要。使用留出记录的已发生检查时间复算当时的门槛。
2. 直接将较早的两份原始记录逐批相减，独立判断是否跨过费用门槛。对照 [710803](offer-710803.json) 和 [710804](offer-710804.json) 的已记录选择、当前 MCP 答复及自身复算结果，共 40 次。
3. 逐项重算留出记录中的直接调用减实际选择，再扣对应选择费用，核对两次试验各四个现有实现的净额。同时检查费用边界、未知开销、上下文变化、未安装、额外参数和未知工具的处理。

```bash
set -euo pipefail
D=experiments/hia_portable_agent
python3 -IB "$D/matrix_offer_mcp_trial.py" | cmp - "$D/matrix-offer-mcp.json"
```

[实测记录](matrix-offer-mcp.json)中每个进程有 76 次调用。40 个留出决策都一致，其中 12 次满足继续本地检查的条件，28 次保留。另有 20 次模板请求和 16 次边界及重复请求，其中 5 次按预期出现协议或输入错误。故意请求不存在的 hia_matrix_install 时，SDK 会打印未列出该工具的警告。两个会话的完整调用摘要一致，两个独立运行生成相同的 995 字节记录。Rust 主任务在无其他费用时最后一个能通过的整数本地费用上界为 101,051,976 纳秒，增加 1 纳秒即保留。使用历史时间复算没有新增速度证据，不能独立确认早先的时钟或机器执行事实。
