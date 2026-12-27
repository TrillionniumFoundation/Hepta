# 首次接入 HIA 的离线示例

从空的 Worker 状态开始，客户端获得工具目录、操作语义、模板和目标约束，提出一个有界的 Core 补丁和一个显式机器计划，最后依据完整产物大小保留原版。**目标代码没有加载或执行**。这里用真实的 Hepta Python Worker 发码，读取 hepta-runtime 的工具目录核对协议。未启动 Rust Runtime、MCP 会话或 SSH。

客户端需事先知道 Worker 传输格式、发现入口、JSON 格式、u8 模运算和下述有限策略。没有预先发放的资源 ID、程序、验证收据或运行中状态。此例能检验首次接入时能否拿到材料并完成一次受约束的修订。没有调用模型，也不能据此判定陌生模型能自动学会 HIA 或普遍找到最优实现。

## 结果

| Linux x86-64 交付物 | .text 字节 | 可重定位对象字节 | 最终共享 ELF 字节 | 再验证 |
|---|---:|---:|---:|---|
| 扩写的原任务，常规发码 | 246 | 1024 | 13712 | 5 项满足 |
| 消除两次相抵的加法，常规发码 | 148 | 928 | 13712 | 5 项满足 |
| 同一修订，显式 v5 计划 | 134 | 912 | 13712 | 5 项满足 |

已发放示例的目标为 `artifact_bytes`，允许不变。客户端按交付的完整共享 ELF 字节数比较，平局保留原版。仅显式计划这一步使修订版的 .text 再减少 14 字节。没有测吞吐量、时延或能耗，不能把代码段变小当作运行提速。示例预计调用次数为零，外部成本未齐。

## 从空状态到判定

1. 由可信管理员选择本地检出和默认直接后端。先用 `--installation-manifest` 取出 Worker、后端及目录的 SHA-256，随后每次请求固定这三项。首条工具请求是 `hia_describe({"section":"manifest"})`。按签发的引用和游标调用 `hia_read`，逐份核对 SHA-256。先发现 12 个工具，再和 Runtime 的 `src/mcp/hia_tool_catalog.json` 比对。读示例、验证模板、计划规范、汇编语法、Core 说明、计划指南和目标规范。首报默认语言是 v8，示例用 v6，按示例版本再次请求 `hia_describe` 的 `language` 分区取得 v6 指令目录。
2. 真实的 `discovery_identity` 只有 `ret(value)`。为提供可简化的原任务，客户端从其负载取出 23，构造同接口的 `(x + 23 + 233) mod 256`。这是人为扩写的测试输入。用 `hia_artifact` 登记示例负载、目标、成本和输入。先以空基线调用 `hia_context`，经 `hia_candidate` 导入 Core 后，再将该程序固定为基线。后续原版、修订、发码及证明共用第二个上下文。
3. 用 `hia_verify` 检查原版。客户端从 `hia_inspect` 的函数视图精确匹配单块、纯 u8、两个常数和两条回绕加法的完整数据流，只有常数互为加法逆元且目标为产物大小时才提出 `replace_function` 补丁。补丁含原程序的 `expected_sha256`，经 `hia_candidate` 准入后，按发现的验证模板核对 Core 及行为。真实的 `behavior_equivalence` 完整枚举了 256 个输入。模板中的占位引用无授权能力，客户端只用本次签发的引用。
4. 从允许的机器计划及目标中选取 `hepta.hia.agent.machine-plan.v5`，将 `identity.value` 分配为 `r8`，显式指定指令形式、次序、对齐及暂存寄存器。先用 `hia_verify` 为该计划取得限定主题的 `lowering_refinement` 收据。计划检查报告 `implicit_optimizer_used=false`，修订版常规和显式发码对象的摘要均与计划证据对应。计划检查依赖常规降低及编码器正确等假设。
5. 各自用 `hia_emit` 直接生成并链接共享库。回执报告 `hia-direct`，使用链接器，未使用 LLVM 发码或外部汇编器。对每个实际产物再次请求 `encoding_check` 和 `lowering_refinement`。编码一致性检查使用同一实现，存在共同缺陷的可能。另取回三个实际对象和三个 ELF，离线用 Hepta Safe Core 的 Z3 验证器重新核对每组 Core、对象及 ELF。每组的调用条件可满足，终止、访存边界、SysV 保存及栈对齐、返回或中止与调用者可见字节四类违规条件均不可满足。结论限于此处无外借、无外部入口的单个无环标量函数，依赖检查器、模型、求解器、调用及加载假设。复算沿用同一验证器。

## 四个负控

| 提交 | 实际判定 |
|---|---|
| 将函数改为 `x+1` | Core 准入通过，等价性被反例 `x=0` 推翻，原值 0、改后 1。客户端阻止发码 |
| 把原补丁用于已修订的基线 | Worker 返回 `E_HIA_REJECTED` |
| 直接送入相邻 scalar-general 实验的 `weighted.plan.json` | Worker 在计划规范检查返回 `E_HIA_SCHEMA`。此文件属于另一个 Core，公开 v5 接口没有登记其外部 u64 格式。本次拒绝不评判该实验的程序语义 |
| 将 `r8` 换为 `r9` 却附上旧计划收据 | Worker 返回 `E_HIA_PLAN_RECEIPT` |

## 复算

从本目录运行。用可信且完整的 Hepta `0ef53ce37e3faf910b85c13d7d74c731cc16f481` 和 Runtime `69204b81f1cbf0a3cb40ec60a556a1cf44401a2c` 的源码分别设置 `HEPTA`、`RUNTIME`，`PY` 指向已装依赖的 Python 绝对路径。实测 CPython 3.14.10、jsonschema 4.26.0、z3-solver 4.15.4.0、GNU ld 2.44。直接复算不需链接器。请勿向复算环境注入 HIA 或 HEPTA 的后端选择变量。包内摘要可检测文件变化，未提供第三方认证。

```sh
sha256sum -c SHA256SUMS
env -i PATH=/usr/bin:/bin LC_ALL=C.UTF-8 "$PY" -I -B replay.py \
  --evidence evidence --hepta "$HEPTA" --runtime "$RUNTIME"
"$PY" -I -B test_replay.py --runtime "$RUNTIME"
```

`evidence/summary.json` 包含原任务、补丁、计划、反例、摘要与决策。`evidence/transcript.json.gz` 包含 60 对真实 Worker 请求和报告，覆盖 8 个工具，含 30 次分页读取和三次预期拒绝。采集分为发现、提交与验证、追取对象三段，共用同一个隔离状态及相同安装身份。复算检查请求摘要、报告绑定、全部输入输出规范及 24 份读回资源，按原策略逐条重新导出调用参数和决策，再做静态证明。它不启动 Worker。期望结果见 `replay.json`，另有 1 项正向和 9 项篡改或不适用对照，结果见 `controls.txt`。

如需用空状态重新采集，在可写副本运行以下命令。`fresh` 必须是新目录。临时 Worker 状态及产物只写在该副本，源检出按只读方式使用。每次资源 ID、上下文、配置路径摘要等可能变化。环境必须提供 Hepta Worker 所需的依赖和 GNU 链接器。

```sh
"$PY" -I -B demo.py --hepta "$HEPTA" --runtime "$RUNTIME" \
  --external weighted.plan.json --out fresh
env -i PATH=/usr/bin:/bin LC_ALL=C.UTF-8 "$PY" -I -B replay.py \
  --evidence fresh --hepta "$HEPTA" --runtime "$RUNTIME"
```

## 接入现场的边界

正式 MCP 客户端先完成初始化，用 `tools/list` 查看管理员实际开放的工具，再把本例的工具名和参数作为 `tools/call` 的 `name` 及 `arguments`。每次从当前会话重新取得引用和目录，不向客户端开放后端配置、目录路径、传输封装或旧收据。发现到工具名也需继续核对实际选择的目标、输出和可用计划。此例只验证默认直接后端。当前 `hepta/hia_agent_service.py` 的 `_subject` 针对设置了 selfhost producer 的 `agent_machine_plan` 返回 `E_HIA_SELFHOST_PROFILE`，所以不能把默认直接后端结果推广到 v97 自举配置。独立 u64 实验的接入还需要计划模式登记、与原始 Core 及实际对象绑定的验证和管理员配置。

本例没有调用 `hia_evaluate`、`hia_adopt`、`hia_slot_status` 或 `hia_rollback`。未验证生产部署、现场发布权限、进程隔离、运维恢复、跨设备兼容或运行时净收益。
