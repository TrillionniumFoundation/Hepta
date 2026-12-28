# 在本地用 MCP 比较 HIA 的 AArch64 候选

Agent 可以先读语法和合法示例，再提出改写并对照基线。服务读取完整源码，在内存中检查同一份输入产生的记录和 ELF。它只返回验证结果、差异和摘要。客户端没有文件读写、Shell、目标执行、采用、发布或 SSH 接口。

## 启动与发现

从受信任的 Hepta 仓库根目录启动。宿主使用 Linux x86-64，支持 memfd 和文件密封。PYTHON 为包含仓内依赖及 z3-solver 4.15.4.0 的解释器绝对路径。

```sh
D=experiments/hia_worker_public_f0/byte_arm64/direct/agent
"$PYTHON" -I -B "$D/hia_a64_agent.py"
```

默认可发现工具并获取示例。其余调用返回 `compiler_disabled`。宿主显式批准编译器自测后，可以用下列命令创建独立会话。SEED 是 [前端约定](../FRONT.md) 的已核准种子的规范绝对路径。两个开关必须同时提供，协议参数无法设置它们。

```sh
env -i PATH=/usr/bin:/bin LC_ALL=C.UTF-8 TZ=UTC \
  "$PYTHON" -I -B "$D/hia_a64_agent.py" --approve-compiler-selftest --seed "$SEED"
```

这个独立入口使用 MCP 2025-06-18 的 JSON-RPC 2.0 stdio 子集。每行一条 UTF-8 消息，包含末尾 LF 最多 65,536 字节。单次只处理一条请求，结束输入即可关闭会话。初始化和发现示例如下，每个请求等上一条响应返回后发送。初始化完成通知无需响应。

```jsonl
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","clientInfo":{"name":"local-review","version":"1"},"capabilities":{}}}
{"jsonrpc":"2.0","method":"notifications/initialized"}
{"jsonrpc":"2.0","id":2,"method":"tools/list"}
{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"hia_a64_examples","arguments":{}}}
```

| 工具 | 参数 | 返回 |
| --- | --- | --- |
| hia_a64_examples | 空对象 | 语法边界、基线、折叠常量的候选、调用与分支示例 |
| hia_a64_check | source | 源码、Core、记录、ELF 和 256 个返回值的摘要，栈上界与验证结果 |
| hia_a64_compare | baseline、candidate，可选 expected_baseline_sha256 | 各层逐字节同一性、全域等价判定、首个反例和尺寸差 |

建议先检查基线，把返回的 `subject.source_sha256` 传入比较请求的 `expected_baseline_sha256`，发现陈旧输入时停止。源码仅接受可打印 ASCII 和 LF，保留最后的 LF，最多 4,096 字节。首三行、命名和空格沿用示例。每个纯函数最多六块、24 条赋值和三个调用点。最多四函数，只允许前向边、前向调用、u8 和 bool。

工具参数必须严格匹配已发现的 schema。未知工具和附加执行选项返回 JSON-RPC 错误。已知工具的检查失败设置 `isError`，客户端必须停止使用这次结果。两个有效程序结果不同是成功完成的比较，`status` 为 `different`。通过 `result.structuredContent` 读取结果。标准文本内容提供相同的 JSON。

## 验证边界

首次有效编译请求在私有临时目录中调用 `front.build`，核对整套固定身份并执行 13 个打包拒绝检查。只在当前进程保留经核验的两个编译器。每份源码分别送入 HIA 原生记录工具和 AArch64 编译器。原生记录必须与受检 v9 Core 的独立归一化结果一致。[指令验证器](../PROOF.md)读取实际发射出的机器字。随后解释器遍历所有 256 个 u8 输入，比较时直接逐值对照。验证器或解释器失败均不能给出等价结论。

`refinement_counterexamples` 为 `unsat` 表示该程序通过了有界机器码验证。它不说明两个不同的程序相互等价。归一化器、解码模型、Python、Z3、宿主和受信任种子仍属信任基础。服务没有证明固定调用桩、系统调用或加载环境。候选机器码从未在目标机或模拟器上执行。

[实测报告](agent.json)记录了将 `x + 200 + 97` 折叠为 `x + 41` 的结果。两份程序按模 256 运算，所有输入相等。ELF 从 340 字节减至 312 字节，函数体从 21 条减至 14 条指令。静态尺寸不能直接推出运行速度。只重命名局部变量时，源码和 Core 变化，记录及 ELF 保持相同。一个错误候选仅在输入 255 时返回 255，基线返回 40。

## 复跑与对接

```sh
"$PYTHON" -I -B "$D/test_hia_a64_agent.py" -v
OUT=$(mktemp -d)
env -i PATH=/usr/bin:/bin LC_ALL=C.UTF-8 TZ=UTC \
  "$PYTHON" -I -B "$D/qualify_agent.py" --approve-compiler-selftest --seed "$SEED" > "$OUT/agent.json"
cmp "$OUT/agent.json" "$D/agent.json"
```

后续接入 Runtime 时，宿主可显式选择独立 stdio 子进程，只转发上述三种结构化调用。编译器自测授权、工作目录及种子由宿主管理。比较报告只能提供候选筛选依据。Worker 的来源核验、执行权限和采用流程保持独立。此目录未注册默认 Provider，也未改变任何已有工具目录。

## Runtime 的 Rust 客户端

Runtime 锁定的 rmcp 3.9.0 即使在单页 tools/list 中也会附加 `params._meta.progressToken`。最初的列表检查因此返回 -32602。本版接受省略、空对象或单个字符串或整数标记。整数必须在精确的 JSON 安全整数范围内，字符串最多 256 个字符。标记随传输结束丢弃，不能进入工具实参、修改批准状态或更改编译器行为。请求其他元数据仍会被拒绝。该服务没有发送进度通知。

Rust 客户端实测建立两个独立会话。默认会话能读示例但拒绝编译。显式批准的会话通过三项工具，核对文本和结构化结果、256 个输出的独立摘要、过时基线拒绝、只有一个返回值不同的反例及跨函数图。该测试直接使用 Runtime 的客户端依赖，未经过生产 Provider 和 SSH。
