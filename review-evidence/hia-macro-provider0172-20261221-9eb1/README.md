# Codex 0.172 explicit profile evidence

本目录属于 f8d41f3d3d7f13bdaa685bdcd4b6bb2e5c7e6786 / PR1351
之上的独立后继，记录新 v4 profile 的**只读元数据与拒绝控制**。
真实模型调用为 **0**；Provider 资格与 P2 净收益均为 **HOLD**。
旧 f8 宏观机制原件、历史 1,020 次 NDU 结果及其不利结果均未改动。

## 原始观察与边界

`metadata-observation-r1` 保留两个真实、独立回收的 CLI 子进程：

| 原调用 | 真实退出码 | 原 wall_ns | 原 stdout |
| --- | --- | --- | --- |
| `/opt/codex/bin/codex --version` | 0 | 23,288,534 | 26 bytes；`codex-cli 0.172.0-alpha.2` 加换行 |
| `/opt/codex/bin/codex features list` | 0 | 72,582,260 | 14,843 bytes；完整 226 行 |

两份 stderr 和 stdin 都为空。`PROCESS.json`、全部原始流、前后 CLI/host
字节身份及原观察 JSON 均保留。CLI SHA-256 为
`b8c20a7af7f4608bd02dea61981fa42de10e49101ae19bfa9bff1ed6bc400ec0`，
host SHA-256 为
`9e405bebceecda7cbcdebd5aa42e32528216344eb5cf1dca32adcafba0d64930`。
观察前后身份一致。目录中的 `ADAPTER-SOURCE.py` 是该次元数据观察确实导入的
原版本，字节摘要与 `OBSERVATION.json` 相符；后续源码增加严格的 JSON 标量类型
拒绝控制，不将此前观测冒称为后续真实 Provider 执行。

整份 feature 表 SHA-256 是
`bfa5ab8737d025d41142e6f7e67428a2d5848d3fafdb2e454441549a3acb483e`。
`plugin_discovery_prefetch` 和 `code_mode_host_grpc` 都是 `removed / false`。
新 profile 仍传入它们及所有其他原限制的 `false` 参数；旧 v3 准备器对这份表仍拒绝。
元数据检查不证明实际工具完全隔离、模型权重、账户权限或模型响应协议可用。

`provider-restricted-config-r1.json` 是较早的真实只读配置检查摘要：保留完整请求
参数、退出码 0、169,151,139 ns 与输出摘要，stdout 原文未在本目录发布。
它只支持“CLI 接受了这些配置参数”的有限观察，不能作为模型调用证据。
`provider-model-catalog-r1.json` 保留先前模型目录观察失败：只发送 `initialize`，
在初始化回复前以退出码 1 结束，12,201,150,309 ns，无模型列表、selector 或模型 turn。
该次 stderr 仅留摘要而未留原文，因此没有据此断言网络、认证或其他具体根因。

## 控制与保留的失败

`INITIAL-26-TOOL-TRANSCRIPT.json` 明确标注为原 tool response 的文本副本，
不是重新生成的原进程流。其 26 个早期控制后来纳入更完整的 66 项 Provider
控制。`SOURCE-GATE-R1/R2` 保留中间成功运行与耗时；最终冻结源码的运行另存
`FINAL-PROVIDER-CONTROLS`，不能把中间版本资格转给后继。

`CAMPAIGN-CONTROLS-R1` 的原失败完整保留：稀疏工作树缺少 NDU bridge Cargo
源文件，使 campaign 类初始化失败；90 tests / 1 error 不能作为 103 项通过。
补回 f8 的四份原 Git 文件（总 24,913 bytes）后，同一原 selector 的 R2
完成 **103 tests / 0 failures / 0 errors / 0 skips**。测试内容、门限与产品代码
均未因这次缺失而删减。最终冻结源码结果另外保存。

所有可执行测试 fixture 明确输出 `authored_non_provider_fixture`，其输出会被
原 Provider parser 拒绝；它只验证真实进程的 argv、同 PID exec、字节身份及
原回执控制。没有把 fixture 结果写成真实 AI Agent 收益。
`UNCHANGED-CONTROLS.json` 记录与 f8 逐字一致的 8 个宏观关键文件及 AST
一致的 6 个 Provider 请求、解析、预算和回执函数。

## 验收口径

最终 `VALIDATION.json` 和 `MANIFEST.json` 绑定本增量源码与保留文件。源契约
检查前补齐原 2,001 成员的全部实文件，独立对照 Git 检查动态源目录，未利用
稀疏缺失缩小扫描范围；新增 3 个测试/规范输入后总数为 **2,004**。

| 最终固定源码门禁 | 结果 | unittest 报告时间 | 整个命令时间 |
| --- | --- | --- | --- |
| Provider profile / 原 Provider 控制 | 66/66 PASS，0 skips | 2.182 s | 4.279018925 s |
| 原宏观 / StrongOrdinary / campaign / prospective 控制 | 103/103 PASS，0 skips | 3.060 s | 4.618712546 s |

两组测试前后的 9 个增量源码文件摘要相同。独立 agent 只读审阅了 4 个实现/测试
文件，摘要与最终源码相符；其 `INDEPENDENT-SOURCE-REVIEW.json` 未在本轮元数据
准入范围内发现阻断问题，但没有运行测试或模型，也没有授予 Provider 资格。

完整 Provider 资格仍需实际取得明确 selector，并在原限制下观察首个真实调用的
模型响应、原 usage、退出与清理。之后才可在事先冻结的保留任务上执行完整比较。
每 cell 的 **180 秒 / 32,768 tokens / 3 proposals**、未知成本冻结、所有失败成本、
StrongOrdinary 基线及既有 P2 HOLD 判定均保持原样。本目录不继承历史真实 Agent
净收益，也不因只读 CLI 元数据成功解除 HOLD。
