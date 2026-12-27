# HIA 只读 stdio MCP 服务

Agent 可以先发现后端与汇编示例，再提交原文、查看真实诊断、核验一个受限修正并取回修正后的源码。服务不启动生产 Runtime，不变更生产工具目录、Worker profile、租约或执行权限。对象只在内存中生成并比较，响应给出摘要和位置。

## 在本机注册

使用 Linux、Git 和可信的 CPython 3.11 或以上版本。服务只需要标准库。请将 `agent-stdio` 与原 `agent-contract` 两个目录同级放在源码树外，服务直接复用旁边已固定摘要的 `agent_contract.py` 和 `weighted.hepta`。源码根使用预先准备好的完整、干净、只读 Hepta Git 检出。

- Git 提交固定为 `9628db1b819d5b7c1d2ea5fdb2836c347795802a`，树为 `3ebe6be0cb2ca01acc51ec17948ee789435dc85d`。
- 启动时，以及每次工具请求的计算前后，使用冻结的 Hepta 原始 Git 文件核验器检查提交、树、状态、全部 4,604 个文件的原始内容与执行位。脚本拒绝非空的 HEPTA_ 或 HIA_ 环境选择器。保持 Git 对象在本地可读，源码树不得有并发写入。
- 只能由启动方指定 `--checkout`。它必须是无符号链接的绝对目录。把 `mcp.example.json` 中的三个占位符替换为本机绝对路径后，可将其中单个服务加入接受此配置格式的 MCP 客户端。无需访问令牌或 SSH。脚本不会安装或注册自身。

可用下列命令作为 stdio 启动入口。CHECKOUT 是 shell 变量，不属于 MCP 输入。

```sh
python3 -I -S -B preview.py --checkout "$CHECKOUT"
```

## 第一次调用

一行一个 UTF-8 JSON-RPC 2.0 消息。先发 initialize，等响应，再发 initialized 通知和查询。下面的第 3 个请求返回 `result.structuredContent.result.mcp_example`，直接作为下一条 tools/call 的 params 即可核验示例。示例里已有 inline source、backend、target 和 core_path，调用者无需读取服务器文件。

```jsonl
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"local-agent","version":"1"}}}
{"jsonrpc":"2.0","method":"notifications/initialized"}
{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}
{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"hepta_preview_catalog","arguments":{}}}
```

支持 2025-03-26、2025-06-18 和 2025-11-25 的基本 stdio 工具调用。后两种版本提供 outputSchema、structuredContent 和内容相同的 JSON 文本。2025-03-26 客户端从 `result.content[0].text` 解析相同的信封。测试覆盖 Hepta 自带的 MCPStdio 传输的 `rpc` 和 `list_tools`。该服务独立使用 `hia.read-only-agent-contract.v1`，没有冒充生产 HIA Agent Native 的操作信封。完整的 tools/list 结果见 `tools.json`。

| 工具 | 参数及结果 |
| --- | --- |
| hepta_preview_catalog | 可选 backend、target、opcode。列出六个配置。四个可直接核验，其余只提供说明。选择 in_memory_check 为 true 的项目再调用 inspect。 |
| hepta_preview_inspect | 传 backend、target、source。可选 core_path 例如 `/functions/0/blocks/0/ops/1`。返回对象和 Core 摘要、源码指令范围。仅 Linux x86-64 提供对应对象字节范围。 |
| hepta_preview_repair | 在相同参数上去掉 core_path，提供原本应得到的可信 expected_core_sha256。仅在被拒绝时尝试相邻两个 ASCII 字母交换。SSA 使用点还必须有可信 reference。 |
| hepta_preview_apply | 原样复用 repair 参数，加上完整 proposal。在内存中重新计算并核对后返回 candidate_source。调用者自行决定是否保存。 |
| hepta_preview_package | 提供 native、x86_64-unknown-linux-gnu、源码和 exports 字符串数组，构造单闭合模块的内存清单、接口和快照。 |
| hepta_preview_validate_package | 同样参数加上完整 bundle。只比对重建的包和接口。没有开放文件解析、依赖解析、链接和程序执行。 |

传入的源码一律为字符串。原合同的 action 已编码在工具名中。core_path 是源码节点标识，包中固定的 module.hepta 和 hia.package.json 仅指向内存映射。机器计划、外部路径、命令、主机、用户传入的 profile 及部署参数均不接受。四种可核验目标是 Linux x86-64、Linux AArch64、macOS arm64 和 Android arm64。独立 iOS 构建实验未注册在此 API。跨目标的单例匹配不能说明任意程序可移植。

## 失败、并发与取消

每个工具调用各用一个全新 Python 子进程和进程组。最多两个同时活动的请求。并发上限达到后立即返回 -32001，没有自动重试或排队。每个工作进程预算 45 秒。单帧与内部请求上限各 256 KiB，每段源码上限 32 KiB，工作进程结果上限 512 KiB。响应输出缓存上限 8 MiB。

- 工具拒绝的响应中 `isError` 为 true。查看合同信封内的 diagnostic.code、diagnostic.phase 和可用的官方行列范围。畸形 JSON 或重复键为 -32700，协议状态错误为 -32600，未知方法为 -32601，工具名或参数错误为 -32602。
- 在 tools/call 的 params._meta.progressToken 中指定一个独立字符串或整数，第一次源码复核完成会发 progress 通知。若收到 `{"jsonrpc":"2.0","method":"notifications/cancelled","params":{"requestId":3}}`，服务只终止该活动调用所属的进程组并回收原工作进程。取消没有回复，不补发请求，已送出的结果不会撤回。可用不同 ID 的 ping 检查服务可用性。
- 启动器清空环境，禁用 Git 的网络协议、延迟取对象、可选锁、fsmonitor 与 hooks。处理真实请求期间另用 Python 审计钩子阻止写操作、网络、外部进程、动态加载和可执行映射。源码核验阶段仍需运行固定的本机 Git 命令。这里信任本机解释器、标准库、Git 与经过审核的源码文件。它不提供内核沙箱或对恶意同用户的防护。

## 复验

仅测试入口额外需要 jsonschema。保持上级目录中的原始请求样本和 observed.json 不变。测试启动独立服务进程，重放旧版与新版协议、并行工具调用、取消、超大帧、权限拒绝、对象摘要、过期修复和篡改包。

```sh
sha256sum -c SHA256SUMS
python3 -I -B test_stdio.py "$CHECKOUT"
```

`observed.json` 记录本次运行。启动耗时从新建服务进程计至收到 initialize 答复，含完整源码检查。并发的返回次序及墙钟耗时会变动。测试必须满足原样例的 Core、对象、源码位置、修复提案和模块包快照身份，不能把一次通过当作时延承诺或生产通道资格。
