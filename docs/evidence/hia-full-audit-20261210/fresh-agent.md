# Fresh-context HIA MCP 工具发现实验

## 结论

本实验完成了通过真实 MCP 文档发现语言、独立写出基线源码、冻结工作负载和上下文、实际通过基线 Core admission、检查基线 Core 和 canonical lowering。优化候选源码也已写出并通过 artifact 工具保留；其导入请求只得到 dispatch acknowledgement，随后原 operation 无法取得终态，最终两次同 key、同参数观察都返回 `HIA_OPERATION_UNKNOWN`。因此完整的“优化—等价证明—机器码验证—实际性能评估”闭环未完成。

基线源码是本 agent 在未得到本轮其他审计 agent 的源码、语法示例或优化实现的条件下，仅根据现有 MCP 返回的 assembly grammar、opcode catalog 和文档自行写出的。没有调用外部 LLM、安装依赖、adopt、rollback 或修改在线安装。父 agent 的后续消息只解释原 operation 的恢复契约，没有提供语言实现。

## 目标及实际源码

输入是一个 `u8`，要求先加 17 再减 17，两步均模 256 回绕。

基线（`baseline.hia`，250 字节）：

```text
hia-asm.v1 hepta.hia.program.v8 fresh_u8_cancel
fn roundtrip(x:u8) -> (u8) effects() entry(entry)
block entry(x:u8)
  amount:u8 = const() {"value":17}
  shifted:u8 = int.add.wrap(x,amount)
  result:u8 = int.sub.wrap(shifted,amount)
  ret(result)
end
```

候选（`candidate.hia`，129 字节）：

```text
hia-asm.v1 hepta.hia.program.v8 fresh_u8_cancel
fn roundtrip(x:u8) -> (u8) effects() entry(entry)
block entry(x:u8)
  ret(x)
end
```

我提出候选的数学理由是：在模 256 的整数环上，`((x + 17) mod 256 - 17) mod 256 = x`，因此原式可以直接返回输入。这个解释不是 HIA 工具出具的等价证明。源级指令由 3 条变为 0 条也不构成提速结论。

已发布的中性 examples 文档包含一个 identity 函数，提供了“直接返回参数”的语法样例；本实验不是没有任何文档示例的自由创作。它最多检验这个小型标量任务上的工具发现、语法学习和实验执行，不代表一般语言学习能力。

## 真实安装身份

- catalog SHA-256：`61325aadc2fa6740c84037227c9410f5e299267d908cfbbd0be6b05eedfbfbf8`
- worker SHA-256：`7f767953145e722f4cf62cbb4e3617fa2f9b388f3940ad926b5bb9a7309ae642`
- backend SHA-256：`929d12c5e99c8df5cc8c138aad7e9d527560b31dd8953126beec0a2920f0febe`
- 发现的最新语言 schema：`hepta.hia.program.v8`
- 语言 catalog artifact SHA-256：`1b2680291060df62d51179b38628fbbc9e7a1af30e17990e4e120502af2b5d32`
- opcode 文档内部 catalog SHA-256：`ca5e51df74cd7cc7ad8eeb1354c98a403f1278a115c9016ccb88ca0a627f7f10`。此值与 installation catalog 是不同层级身份，没有替代使用。

| Profile | 真实 ID | SHA-256 |
| --- | --- | --- |
| artifact | hia-artifact-v1 | 446331ac5e87a161a49a3df0330aabf3d38273b481c4637ebc15ff28635c1d1a |
| backend | hia-backend-v1 | 8014880ee9d746896b56ca255831d2722a47cc2a93364eb5a5ef70e4bad6c8ee |
| compiler | hia-compiler-v1 | 94bfd4ff8f4710cbbcebcdbec9fc4bc509ddae5e1bf29c22f401dca129bdcc06 |
| lowering | hia-lowering-v1 | d13a846da4b85467a82d2bae42d57bc452f9bc0c468aa945d2f4443cb7a50f29 |
| plan | hia-plan-v1 | b96e69280dcb5e9105e406efa7b16f5595fa9d90e1c5d24020c25f7ac42f0162 |
| target | hia-target-v1 | 7713a9bb956eb35d0b6f0863918f63687b331f475fa4e2e0917d83f52e609538 |
| validation | hia-validation-v1 | 32cab06e6b8b75e9afb7aea35041e69c6ab002b8084930c8fa6477b07d1f7b32 |

全部 profile 引用均复制自本轮真实 manifest，并读取对应 manifest 内容。没有推测 profile ID 或 SHA。

## 发现顺序与工具学习

1. 从 `ALL_TOOLS` 筛选 HIA 工具，记录其真实声明。
2. 调用 `hia_describe(section=manifest)`，取得 catalog、manifest artifact 和已安装语言/backend profile。
3. 读取 manifest，并调用 language/examples/backend 章节。部分请求返回 accepted 的异步 job。
4. 从工具目录发现 `process_read/status/wait`，通过原 host/job 读取实际 worker report；没有把 accepted 当 completed。
5. 读取 assembly grammar、workload/objective/cost-policy schemas、proof contract/guide、machine validation guide、compiler/backend/target/lowering/validation/artifact profiles、exact opcode catalog、schema registry 和 core language。
6. 从 `const` 的 `value` 属性、`int.add.wrap`/`int.sub.wrap` 的同类型规则及明确的 `u8` 位宽，自行写出两个源码。
7. 保留源码、256 案例 workload、objective 和 cost policy；创建隔离 context；按顺序提交 baseline 和 candidate 两个 import。
8. 基线返回真实 `core_admitted: true`；候选的 accepted job 后续未得到终态。
9. 继续用原 host/job 只读观察，并用完全相同原 `hia_candidate` 参数和 key 观察同一 owner；两次均 UNKNOWN。
10. 基线的 function/lowering inspect 完成，实际视图与 object/text hash 保留。按父任务要求停止扩大读取并收尾。

完整带参数的顺序见 `raw-final.json`；紧凑事件顺序见 `discovery-timeline.json`。并行批次的日志顺序按提交顺序记录，不声称是服务端完成时间顺序。

## 实际结果分层

| 阶段 | 结果 | 证据及边界 |
| --- | --- | --- |
| 语言发现 | 成功 | 文档、真实 opcode 和 profile 内容已取得 |
| 基线源码 retention | 完成 | source SHA `48c2326a16d0e4524f687b5f423536389be1c8a5466bac895e02ed38b2c54893` |
| 候选源码 retention | 完成 | source SHA `c0ea38fa0380783afb0fd0d2fa3b4b1765b7ed940eafc1aebc219776d70caf21` |
| 基线 Core admission | 成功 | 实际候选 Core SHA `0e282dc54e5e76a67c8aee12276704b7382ab8a3da5754961ef80cacb26a5085`；首次源码导入即通过 |
| 优化候选 Core admission | UNKNOWN | accepted 不证明 worker 启动、导入发生或 Core 通过 |
| 基线 inspect | 完成 | function 视图确有 const 17、u8 wrapping add/sub；lowering 返回 frame 96 字节、text 229 字节、optimizer_used=false |
| 明确的 HIA 等价证明 | 未执行 | 没有候选 Core 引用，也没有可发现的完整 verify 请求 schema |
| hia_emit 及其 build receipt | 未执行 | lowering inspect 的 object 引用不冒充 emit build receipt |
| 独立机器码 refinement | 未执行 | 文档可发现受限 shared-ELF unsigned scalar profile；没有实际 proof |
| 实际 evaluation | 未执行 | 256 个输入只被保留为 workload，没有执行覆盖结果 |
| 实测提速/退化/不变 | 未知 | 未测量，不从源码长度或指令数推断 |
| 完整成本/净收益 | 未知 | 外部成本及模型 token 不可得，全部为 null/incomplete |

基线 lowering inspect 返回 object SHA `dbf266176e854942bcf5c5a24b7315196efaf62c63a45b81daa2d4e9fbec635b`、text SHA `8dd62c8016e91724eabe01be8d51f0ff69521f98a4c8a3f8ec9e78bda8deb909`。没有 final shared image、native execution 或独立 ISA 证明。

## 冻结的工作负载、目标与预算

工作负载列举输入 0..255，每个预期结果就是该输入，`warmup_iterations=5`、`repetitions=100`。发现的 schema 允许最多 512 案例、100 warmup、10,000 repetitions，本次均在其内。验证 profile 说明 pure acyclic scalar 最多 12 输入位可完全枚举，本任务只有 8 位；这只是被发现的能力上限，未冒充本次已经验证。

objective 为 latency_ns，要求 core_admission、behavior_equivalence 和 encoding_check，allow_unchanged=true、min_improvement_ratio=0、require_net_benefit=false。原计划另行显式请求 independent native lowering_refinement；不能把 encoding_check 当成独立语义验证。

原始预算始终保持：2 个 candidate、268,435,456 字节内存、60,000 model tokens、60,000 ms native wall、300,000 ms total wall。没有扩预算或新建替代 context。

cost-policy 的 model_tokens/model_wall_ns/discovery_wall_ns 全部为 null，external_costs_complete=false。`expected_invocations="0"` 表示本隔离实验没有计划部署调用，不是把任何成本填成零。

## 阻断一：原候选 operation 无终态

原调用 `hia_candidate`：

- request_key：`fresh6e0-u8-import-candidate-v1`
- context：`ctx-b89588a182434f44934a72dece512b5b`
- host：`configured-host`
- job_id：`1a25fdd6a6c-10ced-3906`
- request_sha256：`28901cfc919b0984966ae855516cfdcc8b090f14c2b05ccc32bfedc2a6142306`

最初返回 status=accepted。后续 `process_read` 与 `process_status` 返回 isError=true、structured error_code=INVALID_ARGUMENT；原始 text 是：

```text
remote helper on configured-host failed with 1
stdout:

stderr:
Traceback (most recent call last):
  File "<string>", line 358, in <module>
  File "<string>", line 25, in private_job_directory
FileNotFoundError: [Errno 2] No such file or directory: '1a25fdd6a6c-10ced-3906'
```

两次完全相同原调用观察最终均返回：

```json
{
  "contract_version": "hepta.hia.agent-native.v1",
  "error": {
    "code": "HIA_OPERATION_UNKNOWN",
    "details_artifact": null,
    "message": "The original job has no confirmed terminal outcome. Observe this same tool and request key; do not allocate a replacement.",
    "phase": "runtime_observation",
    "retry_action": "observe_original"
  },
  "operation": {
    "host": "configured-host",
    "job_id": "1a25fdd6a6c-10ced-3906",
    "report_artifact": null,
    "request_sha256": "28901cfc919b0984966ae855516cfdcc8b090f14c2b05ccc32bfedc2a6142306"
  },
  "request_id": "hia_28901cfc919b0984966ae855516cfdcc8b090f14c2b05ccc32bfedc2a6142306",
  "status": "unknown",
  "error_code": "INVALID_ARGUMENT"
}
```

没有换 key、新建替代候选、补目录或制造 receipt。该证据不说明谁删除了目录，也不说明 worker 是否曾执行；不归因于 cleanup、某个未部署修复或特定模块。缺失条件是原 operation 的可认证终态及对应 retained candidate Core 身份。

## 阻断二：verify 请求结构未能从当前发现面取得

实际工具目录中，`hia_verify` 唯一参数声明为：

```ts
mcp__codex_apps__h_hia_verify(args: unknown & unknown & unknown)
```

本轮读取的 manifest、proof contract、proof guide、machine validation guide、validation profile、schema registry 和 core language 解释了 subject/claim 语义，但没有给出完整的工具 inputSchema。其他 HIA 工具参数结构可以在目录声明直接读到。为遵守“不猜接口”的任务约束，没有试拼 verify 参数。这个问题是当前工具发现面与客户端声明渲染的观察，不据此声称服务器内部没有 schema。

建议独立于本次成功与否考虑：将 verify 的完整 JSON inputSchema 作为可通过 describe/read 发现的 retained resource，或保证交叉/联合 schema 被工具目录完整呈现。实验没有修改安装来补救。

## 调用数、时间与记录质量

H 插件 MCP 调用共 73 次（包括只读分页、同 operation 恢复读取和两次同 key observation；不包括本地 JavaScript 运算、文件写入、clock 或协作消息）：

| 工具 | 调用数 |
| --- | ---: |
| hia_describe | 4 |
| hia_read | 22 |
| process_read | 34 |
| hia_artifact | 5 |
| hia_context | 1 |
| hia_candidate | 4 |
| process_status | 1 |
| hia_inspect | 2 |

manifest/discovery 阶段的开始时间未记录，不能计算精确总耗时。context 实际 sampled_at 为 `2026-12-10T12:10:54.553423+00:00`；最后 UNKNOWN 已在 `2026-12-10 12:14:31 UTC` 前观察到；报告收尾时间为 `2026-12-10 12:16:01 UTC`。实际模型 token、工具和服务端累计墙钟、货币成本均未知。

记录质量限制：一次本 agent 的并行读取记录代码在处理非 stream 错误响应时抛出 TypeError，导致该批 5 次原始 process_read 返回没有写入原始日志。它们的请求和计数已明确补记为 `result:null` + `client_recording_failure`，没有伪造丢失响应。随后对同五个原 job 做只读恢复并保留实际返回，五个 artifact 均恢复到 confirmed completed。此批客户端记录缺口与后续候选 import 的真实 UNKNOWN 是不同问题。最终包保留所有成功捕获的原始响应和这些明确缺口，不能称为无缺损全量逐字录制。

## 学习与证明范围

这项实验支持的有限结论是：一个未收到其他 agent 源码的 agent，能够从当前 MCP 文档独立表达这个 wrapping-u8 小函数，并让该基线实际通过安装的全程序 Core verifier。候选源码已经提出并保留，但端到端成功尚无证据。

没有测试循环、多函数、资源所有权、借用、I/O、自举编译器或一般优化能力。即使之后受限 profile 的等价及 native SMT 都成功，也仍受 checker、solver、Core/x86/ELF 模型、调用者栈/loader 等假设限制，不会自动成为整门语言的 soundness、硬件 ISA refinement 或生产执行授权。


## 保留归档

原始响应、源码、workload、profile 和记录缺口保留于 `hia-fresh-agent-experiment-6e0.zip`（171,636 字节），SHA-256 `9294cadb0ea028e4ed9c056ac2197fe0a8b7b76e8a17f0c533cf1df640261ff7`。本公开副本只替换配置主机别名，不改实验结论；独立复核已检查 11 个文件、73 次调用计数及基线接纳和 UNKNOWN 结论。

## 当前主干的分别验收

上面的 schema 发现缺口属于旧在线安装。当前主干已在本轮审计基线之前实现精确 `resources.tool_catalog` 和 `verification_examples`。本轮对该实现重跑原四项 discovery 集成测试，4.473 秒、零跳过/失败/错误；见[固定源码与原日志身份](current-discovery.json)。这不回填旧在线实验的 UNKNOWN，也不把本地 service 测试当作 fresh-model 或实际原生安装门禁。
