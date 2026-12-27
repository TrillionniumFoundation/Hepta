# 给智能体的通用 v5 计划工具

这四个工具使用 [Hepta 1f4cca1 的文本计划](https://github.com/TrillionniumFoundation/Hepta/blob/1f4cca1f35bd5ee2b93d5c3d8b9e92b676192636/docs/HIA_MACHINE_TEXT.md)。它们支持 Linux x86-64 的多函数、调用、控制流、部分借用缓冲区、效果清单、正文和局部栈帧限额。它们独立于 Runtime 的 12 个生产操作，也独立于[仅处理单块纯算术的 HIA 写出器](../agent-machine)。当前进程采用参考宿主实现。另一组[独立原生组件对照](../v5-bootstrap)显式选择 HIA 原生的计划检查和函数生成组件。

## 启动与复验

将 HEPTA 设为上述版本的干净、无并发写入、完整检出的绝对路径。启动程序位于其外部。保留相邻的 [agent-stdio](../agent-stdio) 和 [agent-contract](../agent-contract)。实测 Linux、CPython 3.12。第一条命令启动 MCP 标准输入输出服务。第二条启动独立的真实会话复验，客户端用 jsonschema 检查工具声明和结构化结果。

```sh
python3 -I -S -B preview.py --checkout "$HEPTA"
python3 -I -B session.py "$HEPTA" | cmp - observed.json
```

输入只接受内联文本，原始源码最多 32 KiB，计划最多 128 KiB，完整请求最多 256 KiB。每个调用在独立子进程中进行，进程同时最多处理两个请求。请求前后对 4,611 个源文件的原始内容和权限进行检查。程序拒绝环境中的 HIA 或 HEPTA 选择器。不接受可执行文件、路径、任意字节、环境参数或加载指令。响应只含摘要、预算、诊断和可选位置。该接口依赖可信启动环境和干净 Git 检出。大于内联限制的自举源，可由操作者使用同一提交的离线 CLI 处理。

## 会话

1. 以空参数调用 `hia_v5_profile`，取得 ABI、合法形式、上限和 next_call 示例。
2. 将 next_call 作为 tools/call 的参数交给 `hia_v5_template`，取得确定性基线。需要借用缓冲区时显式指定 borrowed 的 function 和十进制字符串 extent。
3. Agent 决定函数与块的顺序、寄存器和指令形式。给 `hia_v5_choices` 提交 source、sidecar、function 和 value。工具仅在其它选择固定的情况下计算单项合法范围。它不替 Agent 选取，也不承诺候选能通过预算和最终汇编。
4. 用 `hia_v5_check` 提交 source、sidecar 和可选 core_path。逐项核对预期的源码、规范 Core 和对象摘要。若修改源码，必须重新绑定。

[原始 v2 程序](branches.hepta) 的两种计划都产生相同 Core。基准计划正文 536 字节，helper 与 choose 的局部帧为 80 和 144 字节。[智能体候选](branches.hiamachine) 为 528、64 和 128 字节。取第 17 行调用处的实际机器位置，完整重启后再取一次，两份回执完全相同。限额 527 字节被拒绝。在 choose 入口错误地共用 rbx 时，单处修复仅允许 stack、r12、r13、r14、r15。选定 r12 的动作发生在调用端。

同一会话还检查改动源文本、缺失操作、未知参数和尺寸限制。详见[会话结果](observed.json)。这些差异不能用于推断时延。完整对象偏移反查见 [v5-byte-map](../v5-byte-map)。
