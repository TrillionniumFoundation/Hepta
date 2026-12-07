# HIA MCP 无继承工作上下文入门实验

## 结论

**部分完成。3 个程序通过 Core admission，正确候选完成一次 direct shared emit；等价验证、负控等价拒绝、独立机器验证和 256 输入原生执行均未完成。主要阻点是本次工具注册表没有公开可用的 `hia_verify` 参数结构。**

实验仅依赖实际 MCP 注册表、`hia_describe`、返回的语言、schema、示例、profile 和诊断。执行者没有读取仓库源码、父线程示例或其他 agent 结论。这是本次工作上下文的边界，不证明模型未曾接触 HIA 训练材料。

首次注册表观察：2026-12-07 02:52:54 UTC。56 次 HIA／原 job 恢复调用的时段：02:52:58–03:07:28 UTC。停止记录：03:08:33 UTC。请求和原始返回完整保留在 [mcp-trace.json](mcp-trace.json)，不是事后重建的成功示例。

## 本次输入

三个源程序均为显式 `hepta.hia.program.v8`、单函数 `affine(x:u8)->u8`、无 effect、只含 `const` 与 `int.add.wrap`。精确操作码来自 MCP opcode catalog。

| 程序 | 编写意图 | 实际 Core admission |
|---|---|---|
| [baseline.hia](baseline.hia) | `((x+x)+x)+1`，即模 256 的 `3x+1` | true |
| [candidate.hia](candidate.hia) | `(x+(x+1))+x`，语法结构不同 | true |
| [negative.hia](negative.hia) | `(x+(x+2))+x`，故意偏移 1 | true |

“正确候选”表示编写意图与数学推导，未被本轮 HIA 等价工具证明。负控通过类型／Core 检查是预期现象，不能据此声称它通过功能正确性。

[workload.json](workload.json) 包含 x=0…255 的 256 个案例，每个期望值由 `(3*x+1)%256` 生成；warmup=0、repetitions=1。该 workload 已由服务器保留，但未运行。

## 阶段结果

| 阶段 | 本轮证据 |
|---|---|
| 冻结 context | completed；最多 3 候选，128 MiB，native 120000 ms，context 总预算 720000 ms；这不是资源预留 |
| Core admission | baseline、candidate、negative 均 completed／core_admitted=true；均 adopted=false |
| 正确候选对 baseline 等价 | 未完成；没有行为等价 receipt |
| 负控等价拒绝 | 未完成；没有反例或 refuted 结果 |
| Direct emit | candidate shared emit completed；`codegen_backend=hia-direct`、LLVM=false、外部 assembler=false、linker=true |
| 实际 native artifact 的独立验证 | 未完成；无 encoding_check／lowering_refinement 结果 |
| 256 输入原生 evaluate | 未调用；emit 明确 `native_execution_observed=false` |
| adopt／rollback／生产 slot 修改 | 未调用、未修改 |

发射请求使用公开的 canonical emit schema，`verification_receipts=[]`，在停止指令到达前已完成并沿同一 request key 观察到终态。该发射阶段接受空 receipt 不等于等价、独立机器验证或执行通过。本轮没有弱化已冻结的 objective，也没有尝试 evaluate/adopt 消费缺失的证据。

## 可复现的接口阻点

注册表实际显示：

```ts
mcp__codex_apps__h_hia_verify(args: unknown & unknown & unknown)
```

已读取完整 assembly grammar、opcode catalog、schema registry、examples、objective/workload schema、validation profile、proof contract／guide、machine validation guide、machine plan guide 与 diagnostics；它们解释了证明范围，却没有给出完整 verify inputSchema 或完整请求实例。

六次明确标记为 schema-discovery 的请求只用实际返回逐步发现必填字段；均以 RPC `INVALID_ARGUMENT` 结束。反馈依次为缺少 `catalog_sha256`、`candidate`、`base_program`、`validation_profile`、`subject`。提供空 subject 后，只剩：

> arguments: allOf constraints are not satisfied

没有可发现的分支字段或可用 alternatives。随后停止猜测，没有把将来从源码或修复得到的 schema 回填进本轮。底层验证 profile 宣称支持最多 12 输入位的纯无环等价，以及 supplied ELF 的独立验证；本轮的阻点是可达接口，而不是已证实这些算法不支持该函数。

## 保留的 unknown 与身份

target profile read、backend profile read、backend describe 返回 `HIA_OBSERVATION_UNAVAILABLE / publication_invalid`；cost-policy schema read 返回 `HIA_OPERATION_UNKNOWN`。target/backend 原 job 的 bounded read 得到空 stdout/stderr，未据此假定域操作成功或失败。相关重复观察始终保留原请求／原 job，没有换 key 掩盖未知。停止前 context-manifest read 仅 accepted，也保留为未决。

[retained-references.json](retained-references.json) 含完整 `{id,sha256,uri}`、context、catalog／profile 身份、三次 admission、native artifact、build receipt 和每个未决 job。

## 成本与结论边界

所有 h 调用串行。没有启动额外主机 shell 构建、I/O 程序、adopt 或 rollback。外部模型 tokens、模型时间、provider 费用与发现费用均未知，cost policy 保留 null／incomplete；没有把未知成本记为零。上下文预算是上限，不是实际消耗；build receipt 内容未读取，实际 native/build wall 消耗未测量。

本轮不声称性能改进、NDU 收益、生产可用性、全语言安全、独立硬件 ISA 证明或无 HIA 预训练。后续修复与使用完整 schema 的实验必须独立标识。

## 仓库物理源码路径修正

后续精确 `83ad974f` 的原 Core-only guard 拒绝本目录三份 `.hia` 物理文件。现仅将它们改为 `baseline.hepta`、`candidate.hepta`、`negative.hepta`；三份原始字节和 Git blob 完全不变，guard 未被豁免。原工具请求、trace 和最初 publication manifest 中的 `.hia` 名称保留为当时的逻辑观察；对应的新物理路径见 `SOURCE-PATH-MIGRATION.json`。原 gate 失败与后续未执行状态另行保留，不将重命名当作完整源码/native 验收通过。
