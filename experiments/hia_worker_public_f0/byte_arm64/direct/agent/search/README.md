# 外部 Agent 提案与受限选择

[search.py](search.py) 通过真实的 [HIA MCP stdio 服务](../README.md) 检查同一份基线和每个外部候选。它只根据验证结果、目标和预算给出建议。所有源码都来自外部客户端。编译器和 Worker 保持原样。检查结果不授予执行、采用或发布权限。

## 实测

[demo_agent.py](demo_agent.py) 是独立的、可重放的脚本客户端。这轮没有调用语言模型。它从工具发现结果读取合法入口，生成带三个函数调用和一个分支的图。设 `f(t) = ((t*t + k) mod 256) XOR m`，基线返回 `max(x, f(f(f(x))))`。脚本独立算出全部 256 个预期返回值，并核对服务给出的摘要和首个反例。

前三个上下文都用 `k=19, m=173`。为探索更小的镜像，客户端先尝试删除末尾的分支和回退。输入 15 得到 9，基线返回 15。客户端据此恢复回退，用 `select` 代替分支。以栈上界为目标时，保留辅助函数的版本没有降低栈上界，于是客户端提出展开三次调用并共用两个常量的版本。

| 目标及限制 | 推荐结果 | ELF 字节 | 函数体静态指令数 | 栈上界字节 |
| --- | --- | ---: | ---: | ---: |
| 原始程序 | 基线 | 488 | 58 | 256 |
| 最小化 ELF，最多三次比较 | 保留调用，改用 select | 464 | 52 | 256 |
| 最小化栈上界，最多两次比较 | 展开调用，改用 select | 512 | 64 | 128 |
| 最小化栈上界，ELF 不超过 488 字节 | 保留基线 | 488 | 58 | 256 |
| 改用 k=47、m=26，只允许一次比较 | 首个反例为 39，保留新基线 | 488 | 58 | 256 |

最后一组还提交了第二个候选。选择器在调用 MCP 前拒绝了超额比较。对比范围仅限收到的候选。表格中的静态指令数包含全部函数体，不含固定调用桩。即使实际输入只经过某个分支，也统计另一个分支。没有测量 AArch64 执行时间、功耗或相对其他语言的性能。

## 搜索成本

[实测报告](search.json)包含一次完整客户端会话。它发出了 15 个 MCP 请求和一条初始化完成通知。四次基线检查和八次比较共核验 20 份程序实例，含重复基线，对应 5,120 个 Core 输入。第一次基线核验包括受信任的编译器冷构建及原有打包负例，后续请求复用同一进程中的工具。各次比较独立重查原始基线。脚本计入候选生成、预期输出计算、传输和关停耗时，整轮约 23.28 秒，其中第一次基线核验约 15.67 秒。另一次同条件冷启动约 19.97 秒。复跑会单独记录本次开销。

`wall_ns` 从演示客户端开始创建子进程计至子进程退出。各项开销会重叠，不能重复相加。子进程的用户和系统 CPU 时间使用微秒。外部 Agent 的独立推理费用需由调用方另记。验证开销和目标程序运行时间分属不同过程。

## 复跑

以可信 Hepta 仓库根目录为工作目录。按[父目录说明](../README.md)设置 PYTHON 和 SEED。现有 MCP 服务 SHA-256 固定为 `4210271ac60eef01e1ac741e099f18d9e613ec10164f047a2ebcf1821250c73b`。

```sh
set -eu
D=experiments/hia_worker_public_f0/byte_arm64/direct/agent/search
OUT=$(mktemp -d)
env -i PATH=/usr/bin:/bin LC_ALL=C.UTF-8 TZ=UTC \
  "$PYTHON" -I -B "$D/demo_agent.py" --approve-compiler-selftest --seed "$SEED" > "$OUT/observed.json"
"$PYTHON" -I -B "$D/test_search.py" --replay "$OUT/observed.json" -v
```

测试重算源程序与算式，核对每次建议和预算。它先检查计时与计数的一致性，再比较两份报告中除测量时间外的全部内容。不同的源码、版本或反例都会使复跑检查失败。

## 接入新的外部提案

以相同命令启动 `search.py` 替代 `demo_agent.py`。只允许宿主在进程启动时传入已批准的种子。客户端通过标准输入和输出读写 JSON，每条消息占一行，包含 LF 最多 65,536 字节。每次会话最多 128 条客户端消息。启动后先读取 `discovery`，随后按以下顺序交互。这里的 `baseline`、`candidate` 和 `pin` 是调用方的变量。

```python
guide = receive()
baseline = guide["examples"]["baseline"]
candidate = guide["examples"]["candidate"]
ready = exchange({"op": "begin", "baseline": baseline, "objective": "elf_bytes",
                  "max_proposals": 3, "max_stack_bytes": 256, "decision_window_ms": 120000})
pin = ready["baseline"]["source_sha256"]
trial = exchange({"op": "propose", "expected_baseline_sha256": pin, "candidate": candidate})
result = exchange({"op": "finish"})
closed = exchange({"op": "close"})
```

- `exchange` 发送一个对象并读取下一条响应。真实实现可参考演示的 `Demo.ask`。调用方可替换为自己的受限源码，并根据上一轮反例和剩余次数提交后续候选。
- `objective` 允许 `elf_bytes`、`function_words` 或 `stack_bound_bytes`。每组 `max_proposals` 为 0 至 8。可选的 `max_elf_bytes` 和 `max_stack_bytes` 约束替换候选。只有通过全域比较、符合上限且严格改进目标的候选才能成为新建议，平局保持现状。
- `decision_window_ms` 默认 300,000，最大 3,600,000。从接收基线开始计时，含等待下一条提案。超时停止派发新的比较，结束时保留原始基线。已开始的比较仍要结算其开销。该窗口不承诺抢占正在运行的子进程。
- `finish` 只返回推荐源码摘要和序号。序号 0 表示保留基线。可开启下一组，最终发送 `close` 并核对 `closed` 及零退出码。遇到 HOLD、超时、陈旧摘要、未完成会话或协议错误，应丢弃建议并保留原始源码。

服务只返回静态证明和受限解释器结果。候选 ELF 始终留在服务内存中，没有目标执行、模拟、句柄交付或自动采用。
