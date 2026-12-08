# S 原生源码派生：原始失败的独立只读复核

**结论：本次 15 步原生源码派生流程失败。** `direct_edges` 执行了 291 个测试方法，另有一个测试类在 `setUpClass` 报错，导致该类四个原方法没有启动。不能把这次结果写成“291/291 通过”，也不能据此授予 S 或后继 F 的 cold、原生发行物或 formal 资格。

本说明只整理现有源码、原始日志与终态。复核期间没有修改 S，没有重跑原生二进制，没有启动新的门禁作业。完整执行测试 ID、原脚本与逐阶段日志身份保存在同名 JSON 中。

## 精确源码与原计划

- 已发布提交：[`2bb265f9f7833fe0b541e20337a75ad8a6c8a7c5`](https://github.com/TrillionniumFoundation/Hepta/commit/2bb265f9f7833fe0b541e20337a75ad8a6c8a7c5)。
- Git tree：`245c8d19029b2c7631643b84d19455e15cf80803`。
- 原计划：[`.github/workflows/hia-native-source-derivation.yml`](https://github.com/TrillionniumFoundation/Hepta/blob/2bb265f9f7833fe0b541e20337a75ad8a6c8a7c5/.github/workflows/hia-native-source-derivation.yml)，Git blob `479b503e2ef41ff92cd8aaed9321457f377f2eff`，32,985 B，SHA-256 `d434e41fc4ebe684f95c0e789de732657b3667d125da967d491315ac6ceb3dd0`。
- 完整读取了 2,123,061 B 的原 `PLAN.json`，以不可变读取版本分块核对；其中有 **9,323 个唯一 tracked source 路径**和 15 个原 run block。
- 将 PLAN 中每个 run block 与 S 的 workflow 文本按 YAML 缩进还原后比较，**15/15 全字节相等**。本次没有改变原命令、测试选择器或预算。
- 此派生 workflow 的总预算为 **1,200 秒**；constructor 原 work/cleanup/outer 限额为 **180 / 3 / 360 秒**。执行环境记录 Python **3.12.14**、jsonschema **4.26.0**。这些数值属于本次派生流程，与将来单独运行的 formal workflow 分开记账。

`PLAN.json`：2,123,061 B，SHA-256 `cb99a7c185ef4bee09c74558a32719563106c22c2c736e29402cf4f4e78a174f`。

## 实际失败与测试分母

独立读取完整 `04-direct_edges.stdout` 后，得到 **291 个互不重复的实际测试 ID**，每个已执行方法的结果行均为 `ok`；另外存在一行 `CallerQualifierProjectionTests.setUpClass ... ERROR`。原 unittest 终行是：

```text
Ran 291 tests in 183.979s
FAILED (errors=1)
```

没有记录普通方法失败、普通方法异常、skip、expected failure 或 unexpected success。**初始化错误依然使完整门禁失败**。从精确 S 的原测试类可另外确认四个方法未启动；291 加这四个为 295，是源码与日志共同得出的计划数量推断，不是日志打印的“Ran”数。

原 strict runner 在 [`tools/run_hia_unittest_gate.py`](https://github.com/TrillionniumFoundation/Hepta/blob/2bb265f9f7833fe0b541e20337a75ad8a6c8a7c5/tools/run_hia_unittest_gate.py) 要求实际执行数等于发现的测试数，并且没有错误、失败、跳过或预期失败。本次不满足这些条件。

实际调用选项是 **`project_qualifier_caller=True`**。精确 S 的公开签名没有名为 `project_additive_caller_gates` 的选项。

失败路径为：

1. [原 `CallerQualifierProjectionTests.setUpClass`](https://github.com/TrillionniumFoundation/Hepta/blob/2bb265f9f7833fe0b541e20337a75ad8a6c8a7c5/tests/test_hia_caller_qualifier_source_gate.py#L124) 请求完整 43 文件 qualifier 域。
2. [当前 source-generation 入口](https://github.com/TrillionniumFoundation/Hepta/blob/2bb265f9f7833fe0b541e20337a75ad8a6c8a7c5/tools/hia_current_source_generation.py#L2493) 转入 merged source adapter。
3. [merged adapter](https://github.com/TrillionniumFoundation/Hepta/blob/2bb265f9f7833fe0b541e20337a75ad8a6c8a7c5/tools/hia_merge_source_history.py#L494) 在独立历史数据 stage 上调用原 reader。
4. [additive group admission](https://github.com/TrillionniumFoundation/Hepta/blob/2bb265f9f7833fe0b541e20337a75ad8a6c8a7c5/tools/hia_current_source_generation.py#L792) 要读取 `tools/hia_additive_caller_gate_history.py`；该文件存在于 S 仓库，但没有被 `_prepare` 物化进这个 stage，最终触发 `FileNotFoundError`。

这是来源视图的依赖闭包缺口。它没有提供机器码语义错误或机器码安全通过的证据。对应的修复必须留在新的精确源码身份下验证；本次失败保留原样。

`04-direct_edges.stdout`：62,934 B，SHA-256 `f902d3a34ab1c39e645082140f7ca476779a865cdd9aef71a1e2b7ff178d7eeb`。独立步骤记录 `04-direct_edges-result.json`：721 B，SHA-256 `78c4000a4bcf62a4aa94eb26d7aaee88e30a9cb5bb0a995375c65997dd7031f6`。

## 15 个步骤的实际状态

| 步骤 | 原职责 | 实际状态 |
|---|---|---|
| 00-inputs | 固定源码与七个原始构造输入 | 命令退出 0 |
| 01-source_capture | 捕获 1,911 项原生源码 authority | 命令退出 0 |
| 02-tracing | 确认原 tracing 支持 | 命令退出 0 |
| 03-preseed | 原 preseed 调用 | 命令退出 0 |
| 04-direct_edges | 原单元组合，随后应运行 endian qualifier | **退出 1，失败** |
| 05-digest_memo | digest memo | 未启动：前序原门禁失败 |
| 06-preparation | 源码 preparation | 未启动：前序原门禁失败 |
| 07-preparation_products | 失败后仍执行的诊断产物保存 | 命令退出 0 |
| 08-page_controls | Page 控制 | 未启动：前序原门禁失败 |
| 09-worker_controls | Worker 控制 | 未启动：前序原门禁失败 |
| 10-authoring | frontend source authoring | 未启动：前序原门禁失败 |
| 11-construction | 七阶段 constructor | 未启动：前序原门禁失败 |
| 12-bootstrap | 八个 bootstrap 输入导出 | 未启动：前序原门禁失败 |
| 13-frontend | frontend 两次独立构造 | 未启动：前序原门禁失败 |
| 14-delivery | 十三项 delivery 绑定 | 未启动：前序原门禁失败 |

共执行六个步骤：四个前置步骤退出成功、`direct_edges` 失败、一个 `always` 诊断保存步骤退出成功；另外九个步骤因前序失败没有启动。**不能把五个命令退出 0 写成五个构造阶段全部完成。**

`direct_edges` 自身包含先后两个命令。第一个单元测试管道退出 1；原脚本启用 `set -euo pipefail`，因此后面的 **240 秒 endian 原生 qualifier 没有启动**。constructor、bootstrap 导出、frontend 两次构造和最终 delivery 也没有启动。unittest 耗时 183.979 秒；包含进程和日志处理的步骤耗时 186.9768665819429 秒；整个观察作业耗时 212.36651557683945 秒，三个计时范围不同。

## 诊断步骤成功的准确含义

`07-preparation_products.stdout` 的实际正文写明：

- `status = "not_started"`；
- `complete_preparation_snapshot = false`；
- `files = []`；
- before/after source pins 和 preparation report 均为空；
- 原因是 preparation 的 before-source snapshot 不存在；
- `whole_cold_qualified = false`、`whole_native_delivery_qualified = false`。

因此它只保存了“未启动”的诊断状态。记录文件为 999 B，SHA-256 `65ccd1d863059b0e50a1a3fa90b67efa2161149980e94d01eea2fb27f6f5113d`。

## 源码未变与终态绑定

初始源码身份记录与最后诊断记录均为同一 S commit、同一 tree、空 tracked status。总 RESULT 另记录 `source_before_after_equal = true`、`source_error = null`，表示原 observer 的完整前后来源比较通过。本复核独立读取了这些结果和完整 PLAN；没有重新读取并哈希整个 9,323 文件工作树，也没有用这种只读复核替代原门禁。

源捕获步骤的 **1,911 项 native authority** 是另一层输入范围：其 manifest 为 191,545 B，SHA-256 `be7e6737a5d7c6f8c9f9b553747a2e341a2834fb7cfa3b82a004e349414098cf`。它与 PLAN 的 9,323 tracked 文件不能混用分母；manifest 捕获成功也不是 cold qualification。

持久作业 `1a255727104-e37d-1c0a2` 的权威终态为 **failed，exit 1**；无 timeout、无 cancel、无日志截断或日志错误，终态与完整输出已持久化。该作业最终 stdout 明确绑定下列原 RESULT 身份，与独立文件读取相同：

- `RESULT.json`：7,853 B；
- SHA-256：`4265854634ea51d43d0922281d1decef3604df95d375847a7172c9ddf26a4863`；
- `passed = false`；
- `final_delivery_commit_created = false`；
- `final_head_fresh_cold_qualified = false`；
- `whole_worker_qualified = false`。

下一次验收必须使用修复后单独冻结的 S2/F 身份。新的通过结果不会覆盖本次原始失败，也不会把尚未执行的阶段补记为通过。
