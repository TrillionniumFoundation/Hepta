# Agent 从语法糖定位到 x86-64 对象，再修回已知 Core

本机研究服务使用真实 MCP stdio。它复用冻结的六个预览工具，额外提供两个只读查询。独立客户端从工具列表和示例开始，复核应用前后的源码、Core、目标位置与包。无需访问网络、凭证、生产 Runtime 或 SSH。它没有修改 Hepta 的语法、正式工具目录或运行权限。

实测 Hepta 提交 `9628db1b819d5b7c1d2ea5fdb2836c347795802a`。回放含 29 次工具调用。11 次成功，4 次在协议参数层拒绝，14 次返回预期的业务诊断。`observed.json` 保留 32 个输入帧，以及所有有 ID 请求的完整响应。`frames` 中的 `label` 是客户端索引，`request` 和 `response` 是实际 JSON-RPC 消息。通知没有响应。重复运行的格式化 JSON 字节一致，SHA-256 为 `1f294e23ef2acb99d6b02400df2bb29f7ce64238ada89d93ee95f53c863fb619`。

## 作为 MCP 客户端使用

将外部只读的干净 Git 工作树路径设为变量 `H`，必须是规范绝对路径。`PY` 指向可信的 Python 解释器，实测 Linux CPython 3.14.10。当前目录为本目录，保留相邻 `agent-stdio/preview.py`、`agent-contract/agent_contract.py`、`agent-contract/weighted.hepta`、`syntax-trial/trial.py` 和 `syntax-trial/duplicate.wrap`。旧试验 CLI 固定在其他提交，此处仅复用已固定摘要的模块。

```sh
"$PY" -I -S -B context.py --checkout "$H"
```

在 Agent 的 MCP 配置中把解释器作为命令，参数依次为 `-I`、`-S`、`-B`、本目录 `context.py` 的绝对路径、`--checkout`、`H` 的实际值。只有操作者配置本地路径。工具参数只接收内联数据。服务器不接受环境中非空的 `HIA_*` 或 `HEPTA_*`。客户端先发送以下逐行 JSON，再读取目录和契约。`replay.py` 演示完整收发与校验。

```json
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"weighted-replay","version":"1.0"}}}
{"jsonrpc":"2.0","method":"notifications/initialized","params":{}}
{"jsonrpc":"2.0","id":3,"method":"tools/list","params":{}}
{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"hepta_preview_catalog","arguments":{"opcode":"int.add.wrap"}}}
{"jsonrpc":"2.0","id":5,"method":"tools/call","params":{"name":"hia_context_contracts","arguments":{}}}
```

虚拟机、原生执行、对象装载、远程设备与仓库写入均不在本例的调用面。工具使用真实上游 API 在内存中产生对象以核对原始字节。返回的机器位置是 ELF 可重定位对象中的范围，运行地址未知。

## 逐字段跟踪 weighted

下表用 `R[i]` 表示第 i 号响应的 `result.structuredContent.result`。先核验 Hepta 身份和 `ok`，同时检查文本内容与结构化结果一致。工具拒绝返回 `result.isError=true` 和结构化 `diagnostic`。协议级拒绝直接返回 `error`。

| ID | 输入和可复核结果 |
|---|---|
| 4、5 | `R[4].mcp_example` 给出普通 HIA 工具参数，`R[5].example` 给出试验简写。客户端分别核对预先固定的两个原文指纹与 Core 指纹。工具返回的指纹本身不构成独立信任依据。 |
| 6 | 直接把 `R[5].example` 作为 `tools/call.params`。`hia_context_expand` 要求 `source`、`expected_source_sha256`、`expected_core_sha256` 全部存在。核对 `R[6].assembly` 与第 4 号原始普通源码逐字节相等。 |
| 7 | 在 `R[6].mapping.operators` 通过字节定位找唯一的 `+`。取其 `path` 为 `core_path`，用相同后端和目标调用 `hepta_preview_inspect`。核对映射的 `expanded` 与 `R[7].location.source_span`、对象映射中的 `node.source` 三者完全一致，再核对源码、Core、对象指纹和 24 字节摘要。 |
| 8 至 18 | 依次拒绝任意计划、配置、文件字段、缺失指纹、错误语法入口、隐式运算顺序、过期原文和语义偏移。第 16 号将 `+` 改成 `-`，第 17 号证实相应普通汇编确实可以通过，但产生不同的 Core 和对象。第 18 号检验中文注释和 CRLF 下重复定义及关联行。 |
| 19、20 | 把第 6 行使用点 `product` 改成 `prdouct`，更新新输入的源码指纹，保留可信 Core。`E_EXPANDED_ASSEMBLY` 返回原文位置及普通 HIA 拒绝项 `rejected_expansion`。第 20 号用普通工具重新拒绝该输入，核对全部官方诊断。失败结果没有候选或准入权限。 |
| 21 至 24 | 无参考、错 Core、已合法的源依次拒绝。第 24 号用第 19 号的被拒绝展开文本、可信普通原文和可信 Core 请求 `hepta_preview_repair`。核验 `proposal` 内源、参考、Core 和候选对象，以及 `candidate_location`。 |
| 25 至 29 | 替换提案中的对象指纹，或在源尾添加一个换行，均收到 `E_STALE_EDIT`。第 27 号用完整原提案与原请求执行 `hepta_preview_apply`，只返回修正文本。第 28、29 号再展开、再汇编，逐字段复核。 |
| 30 至 32 | 用修正后的普通文本和 `exports=["weighted"]` 请求 `hepta_preview_package`。把整个 `bundle` 原样送 `hepta_preview_validate_package`。模块改名被拒绝。独立核对内存源、清单与接口摘要。未生成锁、链接模块图或部署。 |

本例的 `+` 位于第 6 行第 21 列，UTF-8 区间 [192,193)。源码指令区间 [176,198)，展开到第 5 行 [175,213)，Core 路径为 `/functions/0/blocks/0/ops/1`。ELF 的 `.text` 区间为 [112,136)，文件区间 [176,200)。这是整条加法指令对应的机器片段，不能将一个符号与其中某个机器字节直接等同。

拼写纠正的普通源码区间为 [200,207)，简写中为 [184,191)。本例只处理等长的相邻字母交换。沿已知映射回投前，客户端对两种文本分别检查该区间，并确认单处替换后全文与可信原文完全相等。不能对任意长度修改照搬旧偏移。行列从 1 开始，列按 Unicode 码点计，字节偏移从 0 开始，区间右端不含。

## 机器计划和证明契约

`hia_context_contracts` 无参数，`machine_plan_choices` 与 `hepta_preview_catalog` 的 `profiles.native.machine_plan_choices` 完全比对。字段给出布局 v1、机器计划 v2 至 v5、对齐、受限叶寄存器和操作码清单等。实际许可还取决于版本、目标、语义和活跃区间。客户端没有提交机器计划，实际对象映射中的 `machine_plan_sha256` 为 null。该工具不接受用户自行选择 Worker 配置。

`proof_contract` 直接取自 `hepta.hia_proof_contract.proof_contract_description()`，保留完整说明和各项适用范围。调用方应保留结果的 `subject`、`property`、`profile`、`assumptions`、`checker`、`unproved_obligations` 六项。本例只读取契约，没有运行证明器。重生成相同对象不能证明后端语义、全局安全或性能。代码由用户提供的指纹约束，指纹不能自行证明需求正确。

语法糖由 `hia_context_expand` 显式开启，保留正式 `hia-asm.v2` 头与普通 HIA 字节。局限于单一纯函数、单入口、1 到 6 个 `u64` 参数、1 到 64 个定义、十进制常量和命名值的单次 `+`、`-`、`*` 包裹运算。输入与展开各自不超过 32768 个 UTF-8 字节。普通工具依旧拒绝简写。新程序需先取得独立认可的参考 Core，客户端不能把一次任意改写的结果反过来当作原始要求。

## 复验

```sh
sha256sum -c SHA256SUMS
"$PY" -I -S -B replay.py --checkout "$H" | cmp observed.json -
"$PY" -I -S -B tests.py --checkout "$H" | cmp controls.json -
"$PY" -I -B audit.py | cmp audit.json -
```

前两条 Python 命令仅需标准库与本地 Git。测试包括 UTF-8 字节上限、展开后超限、控制字符、九种拒绝、两个独立并发调用、第三个超容量、已入场后取消与取消后的再次展开。`audit.py` 只读记录，在独立环境使用 `jsonschema` 4.26.0 复核 16 份 Schema、全部 29 次工具参数、25 份结构化结果及三个摘要。要验证服务行为，仍须运行 `replay.py`。每个已接收工具请求单独启动进程，沿用原 45 秒上限及调用前后源码核验。需要可信、无并发写入的干净工作树、解释器和隔离运行环境。Python 审计钩子无法替代宿主安全边界。
