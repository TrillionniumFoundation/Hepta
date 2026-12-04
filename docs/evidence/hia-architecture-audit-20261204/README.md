# 审计证据索引

本目录配合 [HIA 全仓架构审计](../../HIA_ARCHITECTURE_AUDIT_20261204.md)。这些文件是保留原始身份与摘要的审计材料，不是运行时 discovery、执行授权或新的产品资格凭据。`pass` 必须按各文件写明的源码、运行和范围解释。

| 文件 | 内容与边界 |
| --- | --- |
| [capability-matrix.json](capability-matrix.json) | 固定源码、语言/自举/证明/平台支持范围及已发布修复；明确保留未关闭事项 |
| [proof-contract-matrix.md](proof-contract-matrix.md) | 独立源码审查：七份 Lean 模型、Safe Core v1–v6、加载 API 和 Agent 证明接纳的精确范围；该项自身不是新证明运行 |
| [main-original-cold.json](main-original-cold.json) | 原 main 完整 cold 的精简投影，保留原报告 SHA 和固定点身份 |
| [main-sealed-cold.json](main-sealed-cold.json) | 兼容 runner 修复后另一次完整 cold；不是复用旧运行 |
| [main-sealed-archive.json](main-sealed-archive.json) | 完整 post-patch 原件归档的 SHA、大小、文件数与逐文件回读结果 |
| [runtime-fresh-original.json](runtime-fresh-original.json) | 原 R=0a7727 / D=c379 fresh campaign：cold、默认原生包与安装成功，首次 HIA 服务 describe 仍 HOLD |
| [original-artifact-reader.json](original-artifact-reader.json) | 同一 3,013,470,386-byte 原始 ZIP 的全流 SHA 与 22 个原 members 的逐项身份；未重放原请求 |
| [native-owner-classification.json](native-owner-classification.json) | 原 owner 观察与取消失败、实际原生纯分类器的 12 个控制；不证明 worker 未执行或原启动失败的完整原因 |
| [native-owner-source-publication.json](native-owner-source-publication.json) | 新 F′ 的精确源码身份、15 文件发布读回、实际原生分类修复；整链构造/cold/新交付仍待完成 |
| [runtime-custody-and-diagnostics.json](runtime-custody-and-diagnostics.json) | 严格历史关系的 exact-head 与独立 merge CI、50 个失败诊断控制、原 ec98 release 的完整身份；各结果不跨 head 继承 |
| [ndu-scalar-original-summary.json](ndu-scalar-original-summary.json) | 原 64 对 scalar control 的完整 ZIP 身份与摘要逐字节 pin；128 次历史调用的中位成本、零真实用户任务和收益未成立保持；不是新的性能实验 |
| [archive-window-negative-result.json](archive-window-negative-result.json) | 实际原生封包 A/B，正常与拒绝控制通过但 2/3 场景变慢，因此不合入、不宣称性能修复 |
| [mac-platform-readonly.json](mac-platform-readonly.json) | Mac/SDK、零有效签名身份、已配对实体 iPhone 记录与 details 超时；无真机安装/执行资格，无设备姓名或标识 |

## 原运行链接

- [Hepta delivery 原 cold timeout](https://github.com/TrillionniumFoundation/Hepta/actions/runs/47335018990)
- [Runtime installed 原 cold timeout](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/47337675076)
- [Runtime fresh 原运行](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/47337595887)
- [第一轮完整只读 reader](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/47372019669)
- [第二轮完整只读 reader](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/47378493443)

## 已发布修复

- [Hepta #1169](https://github.com/TrillionniumFoundation/Hepta/pull/1169)：历史恢复、候选兼容 runner 与作者复现测试。
- [Hepta #1170](https://github.com/TrillionniumFoundation/Hepta/pull/1170)：main 兼容 runner 的实际加载字节绑定；新完整 cold 通过。
- [Hepta #1175](https://github.com/TrillionniumFoundation/Hepta/pull/1175)：新的 HIA 原生 owner 状态修复；新 F′ 正式构造/cold 在推进。
- [Runtime #380](https://github.com/TrillionniumFoundation/hepta-runtime/pull/380)：main 首次及后续观察的不确定性。
- [Runtime #382](https://github.com/TrillionniumFoundation/hepta-runtime/pull/382)：原生异步路径、观察绑定、严格源码历史关系及原任务失败诊断；新 head 仍需完整资格。
- [Runtime #381](https://github.com/TrillionniumFoundation/hepta-runtime/pull/381)：原始大 artifact 的只读完整回收。
- [Runtime #383](https://github.com/TrillionniumFoundation/hepta-runtime/pull/383)：URI authority 与含 @ 的路径正确分离。

原始超时、UNKNOWN、取消拒绝、负优化结果和前置环境失败均保留。新的代码、不同运行、其他分支上的 PASS 不会改变这些原记录的结果。
