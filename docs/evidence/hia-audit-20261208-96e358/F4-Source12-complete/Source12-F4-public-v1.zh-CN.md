# F4 原 Source12 完整执行与独立读核

**本次原 Source12 作业完整通过：12 个原步骤全部成功，耗时 2,385.385995 秒，低于原 21,600 秒总预算。** 原作业为 `1a2578ec4bd-e37d-1e44b`，在 AI395 上只有这一次产品执行；权威终态为 succeeded、退出码 0、完整持久、无超时。正式 GitHub Actions 未运行，本记录是保留原脚本与预算的 operator 执行。

## 精确来源及环境

来源为公开 F4 `017242f1b0464149237165772a1d83fb01fbe3ca`，tree `d363c81b38d4b4ad4eb09f8cc648956382b67df1`，唯一父为 S4 `17cd3de53a8da933cbe3425a3e5e11c2469c747e`。原执行完整捕获 9,324 个文件、600,290,683 字节；前后两份 2,755,863 字节的来源图逐字相同，SHA-256 为 `12c930a6aa6b6b246d0db49e246b5c68491218a5565352bcb88af7b57e45ab5d`。独立读核从完整来源图重建 Git tree，并用完整 raw commit 重算提交身份、tree 和唯一父；没有仅依赖 shallow 历史遍历的父字段。

workflow 的 Python 要求是 `3.14`，实际为 `3.14.4 (main, Aug 20 2026, 10:41:58) [GCC 15.2.0]`；原执行检查了 jsonschema 4.26.0、setuptools 78.1.1、z3-solver 4.15.4.0。完整私有输入和环境准备另有原回执，本产品报告没有宣称整个标准库或所有包代码在长流程中逐字冻结。PGO/LTO 等构建选项未观察，不能由本轮通过推断性能原因。

## 实际分母及预算

| 域 | 实际执行与结果 | 范围 |
| --- | --- | --- |
| 原 Source12 | 12/12 原步骤成功；2,385.385995 / 21,600 秒 | 前六个原准备步骤及后六个原协议步骤；不是整个 hia-core job |
| 六个选定协议步骤 | 各自保留原 1,800 秒上限 | 没有扩大预算、缩减输入或启用此前被拒绝的 fastpath |
| Bootstrap Source8 | 8/8 实际方法成功，0 skip；外层 1,789.971272 / 1,800 秒 | 距原上限仅约 10.028728 秒；陈旧步骤标题中的“six methods”不是实际分母 |
| 原独立 bootstrap reader | 37.092379 秒，PASS_READBACK_ONLY | 重新读取本轮完整已产生的原证据 |
| 日志中的 unittest | 36 次方法执行，31 个不同方法，5 次重复执行，0 skip | 五个静态 Source 方法在静态步骤和 Source8 中各运行一次 |
| 进程归属 | 12 个步骤记录加 2 个外层终态，共 14 份 | 全部 ECHILD，无活动后代被杀后冒充成功，无未收束直接子进程 |

Verification Source 步骤运行 7 个来源控制及原 3 个协议方法；imports 步骤同样是 7 个来源控制及原 3 个协议方法。另有 3 个 fixed-word 方法、5 个静态 Source 方法和 Source8 的 8 个方法。机器可读说明包含全部 31 个不同 ID 和重复列表，不把有限案例、子测试或执行次数混成不同 unittest 方法数。

## Bootstrap 有限域的准确含义

本轮实际来源快照含 **613 个文件**，属于该协议完整输入域，不能当作整仓 9,324 文件。所有快照项均与本轮完整 F4 来源图的实际大小和 SHA-256 对应，前后相同。原 232 个基础案例各执行两次，并从完整原观察生成 15,830 个有序案例；完整原案例也各执行两次，然后分别比较 VM 与 unselected 候选。

两个候选 lane 均覆盖全部 15,830 个案例，报告为 `PASS_FINITE_ONLY`。VM 的实际进入次数为 1,358,722，unselected 为 0。两条 lane 的完整业务观察均为 760,288,413 字节，SHA-256 `83b60bf1953d9b54afb8243b9d3d2df3341ce3b5b131897f13ff58a748fa8e72`；原协议及独立 reader 均确认完整原始字节、case-terminal 边界和进程退出后的 late 通道一致。原 traceback 通道分别保留，不被归一化后充当业务观察相等。

这些 15,830 案例的原字段明确写为 **`HISTORICAL_FIVE_BODY_COMPATIBILITY`**。每条 lane 另实际执行当前物理入口的 8 个 init 案例和 12 个 program 案例，状态为 `PASS_CURRENT_INIT_AND_PROGRAM_PROCESS_ONLY`，同时仍明确 `complete_current_semantics_qualified=false`。不能把有限历史兼容域及额外当前入口控制，扩大成全部当前 Service 语义已经证明。

Verification 的两个公开 CLI 同样保留 `EXPLICIT_PREDECESSOR_446_PORT_9_METHOD_DOMAIN` 和 `FIXED_D_DATA_VIEW` 的原来源关系。每个 CLI 实际选择的是各自 3 个方法，当前物理来源在准备前后单独封口；`current_graph_qualified=false` 和 `whole_native_stack_qualified=false` 原样保留。

## 完整证据与独立复核

本轮 v2 原件包包含 **152 份声明范围内的完整原件，共 25,487,144 字节，加 manifest 后是 153 个普通归档成员**。压缩包 807,068 字节，SHA-256 为 `bbbe42a349ddedc60fedae35c66cca1738268d789bf61c73ff4c6a3b5fcccd9b`。它保留全部 12 个原脚本与两条输出流、完整来源图、raw commit、执行 owner/计划/启动回执、完整 Source8 suite/producer/reader 报告、四份原 originals、两条完整候选 lane 及自然退出 receipt、当前 dispatch 报告和完整有限输入表。

所有归档成员完整读取并逐字核验；80 份 JSON 严格解析，252 处引用大小和 SHA-256 交叉验证。原主 RESULT 为 20,321 字节，SHA-256 `1c070c477447e6227f2c1e53c10e7e5e3979fe1ae063d5a18e7008e0b5a4abfe`。独立复核为 92,580 字节，SHA-256 `e7bc7c67a6e7b56fd3a9d5edfe7958c556bae649c13dc014040d916cc12eff5a`。

本地复核没有另行下载全部 600 MB 源码或每份 760 MB bulk 观察流。源码完整读取来自原执行的全来源封口；bulk 字节相等来自原协议和随后实际执行的独立 reader，完整报告与其固定 pins 已回读。不能把报告交叉核验描述为本地重新执行证明或重新读取未下载的二进制/大流。

首次 collector v1 已保留，其 151 份原件均完整有效；来源引用核对发现漏收一份 `suite/report.json`。只读 v2 收集补入该原始 167,485 字节报告，原 151 份逐字相同，未重跑任何测试或产品步骤，也未覆盖原成功结果。

## 保留的失败和未完成资格

旧 F2/ROG/Python 3.14.10 的 Source8 原 1,800 秒超时仍为失败。这次不同环境下 F4 的通过不能倒写旧结果，也不能归因于某项代码修复、Python 版本或 CPU；没有开展补充性能或 ABI 实验。

F4 的 native18 第05步真实失败仍保留，后继修复正在另行验收。本轮没有运行 formal 或 default 后续门禁，两者按当前决定保持 HOLD。本次通过不授予未来新提交、完整原生发行、整个 Worker、全部当前语义、跨平台能力或“绝对安全”资格。
