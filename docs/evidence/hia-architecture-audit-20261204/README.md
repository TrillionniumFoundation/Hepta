# 审计证据索引

最新结果：[2026-12-04 23:19 EST 快照](checkpoint-20261205-0419.md)。第二阶段整合首次真实运行17项中15通过、2错误，已定位并正在修补既有来源关系漏接；原82及后置链尚未运行。812固定源码组合的独立外部观察资格成功，49原成员与六故障收据回读完成；Core042受限形式化通过，主原生180秒超时和Source失败继续保留。修补、实际后端资格、安装MCP与平台工作继续推进。[21:47 EST旧快照](checkpoint-20261205-0247.md)按原范围保留。

较早已核结果见 [2026-12-04 15:55 EST 更新](checkpoint-20261204-2055.md)。[15:21 EST 记录](checkpoint-20261204-2021.md)作为较早快照保留；后续结果按各自提交与原任务解释。

本目录配合 [HIA 全仓架构审计](../../HIA_ARCHITECTURE_AUDIT_20261204.md)。这些文件是保留原始身份与摘要的审计材料，不是运行时 discovery、执行授权或新的产品资格凭据。`pass` 必须按各文件写明的源码、运行和范围解释。

| 文件 | 内容与边界 |
| --- | --- |
| [checkpoint-20261205-0419.md](checkpoint-20261205-0419.md) | 当前原始结果：d467来源门失败与严格关系修补；812有限资格成功；形式化范围与主原生失败并列 |
| [checkpoint-20261205-0419-inventory.json](checkpoint-20261205-0419-inventory.json) | 本次新增材料、索引和主报告更新的完整字节数与SHA256 |
| [ndu-stage2-first-run-owner-original.json](ndu-stage2-first-run-owner-original.json) · [完整stdout](ndu-stage2-first-run-stdout.txt) · [启动终态](ndu-stage2-first-run-launch-and-terminal.json) | 原d467 17项15通过2错误，其余链未运行，原preseed前后完整一致 |
| [ndu-existing-proof-source-history-gap.json](ndu-existing-proof-source-history-gap.json) · [82项静态范围](ndu-stage2-following82-static-scope.json) | 当前25975/旧24953的既有完整来源关系；证明测试文件仅作为数据，真实Fixture仍需严格绑定 |
| [observer812-original-key20-members.json](observer812-original-key20-members.json) · [admission原片段](observer812-original-admission-readback.json) · [root复核](observer812-root-original-evidence-verification.json) | 原812 60阶段、六故障和撤销后final PASS，限定strace TCB，旧失败与当前新源码资格不继承 |
| [core042ec-formal-original-key-members.json](core042ec-formal-original-key-members.json) · [完整回读](core042ec-formal-original-readback-review.json) · [独立核对](root-independent-original-evidence-verification.json) | 原受限3例15查询成功；原PR主native180秒超时另列 |
| [checkpoint-20261205-0247.md](checkpoint-20261205-0247.md) | 21:47 EST 当前快照：第二阶段真实双生成成功；Core PR formal/运输成功与主原生/source 失败分别保留；观察器终止缺口继续开放 |
| [checkpoint-20261205-0247-inventory.json](checkpoint-20261205-0247-inventory.json) | 本次全部新证据与索引的字节数和 SHA256；原 JSON 保留原始文本 |
| [compiler-stage1-source-semantics-and-current-contract.json](compiler-stage1-source-semantics-and-current-contract.json) | c891 原失败、c978 八项语义通过和第二阶段真实 8129 操作；语义、原21、正常构造与 native 资格分别记录 |
| [compiler-stage2-author-driver-report.json](compiler-stage2-author-driver-report.json) · [完整源码对](compiler-stage2-complete-source-pairs.json) · [精确变更](compiler-stage2-exact-source-delta.json) | ced5 正常作者八命令通过；三文件完整前后像与正反重建，127/1512/8129 且其余126函数不变 |
| [core042ec-delivery-publication-and-current-gates.json](core042ec-delivery-publication-and-current-gates.json) | 4项正常交付、push owner超时、PR运输/形式化成功和 source/native/最终机器门失败的独立状态 |
| [core042ec-pr-formal-full-log.txt](core042ec-pr-formal-full-log.txt) · [运输日志](core042ec-pr-transport-full-log.txt) · [主原生日志](core042ec-pr-native-full-log.txt) | 三份完整原 console；不同流程不能相互代替资格 |
| [core042ec-original-owner-receipts-decoded.json](core042ec-original-owner-receipts-decoded.json) | 原 push owner完整二进制保留及独立解码：180.016秒超时、原3秒清理界限、ECHILD |
| [observer771e-source-publication-and-original-failure.json](observer771e-source-publication-and-original-failure.json) · [全部37原成员](observer771e-all-original-members.json) | 原native确实execve；5.44ms采样拒绝、具体子条件UNKNOWN、tracer终止未确认；37项完整SHA/CRC独立核对 |
| [observer5675-layout-peer-correction.json](observer5675-layout-peer-correction.json) | 原owner布局审查误判与两处偏移更正，原失败保留 |
| [owner0288-source-controls-publication.json](owner0288-source-controls-publication.json) · [全部原成员](owner0288-all-original-members.json) | 76实际控制成功及完整回读；不恢复或重放既有UNKNOWN业务请求 |
| [ndu-final-exact-object-dependency-searches.json](ndu-final-exact-object-dependency-searches.json) | cc82/cde7固定Git对象只读搜索的完整stdout/终态；支持文件和正常suite注册缺口仍在修复 |
| [final7ae-original-cross-reference-complete.json](final7ae-original-cross-reference-complete.json) · [复核边界](final7ae-cross-reference-reviewed-findings.json) | 原14最终报告交叉核；405检查、79/81显式PASS、两项prepared模块差异，仅属历史7ae组合 |
| [capability-matrix.json](capability-matrix.json) | 固定源码、语言/自举/证明/平台支持范围及已发布修复；明确保留未关闭事项 |
| [proof-contract-matrix.md](proof-contract-matrix.md) | 独立源码审查：七份 Lean 模型、Safe Core v1–v6、加载 API 和 Agent 证明接纳的精确范围；该项自身不是新证明运行 |
| [main-original-cold.json](main-original-cold.json) | 原 main 完整 cold 的精简投影，保留原报告 SHA 和固定点身份 |
| [main-sealed-cold.json](main-sealed-cold.json) | 兼容 runner 修复后另一次完整 cold；不是复用旧运行 |
| [main-sealed-archive.json](main-sealed-archive.json) | 完整 post-patch 原件归档的 SHA、大小、文件数与逐文件回读结果 |
| [main-sealed-core-ci.json](main-sealed-core-ci.json) | #1170 实际预合并 checkout 的完整 Core-only source/native CI；不继承为当前交付资格 |
| [native-source-delivery-closure.json](native-source-delivery-closure.json) | F″ 完整 cold、D″ 正常构造与 clean source transport、真实 R tuple 对象及尚未完成的安装门 |
| [source-f31d-workflow-original.json](source-f31d-workflow-original.json) | F″ 全部十三个原 workflow cells 的完整原报告 |
| [source-f31d-cold-original.json](source-f31d-cold-original.json) | F″ 原 native cold 完整报告；scope 仍为 NATIVE_COLD_COMPILER_ONLY |
| [delivery-f31d-complete-readback.json](delivery-f31d-complete-readback.json) | 八个正常构造 cells 后的完整只读续查；保留外层观察器失败，不重执行 native |
| [runtime-fresh-original.json](runtime-fresh-original.json) | 原 R=0a7727 / D=c379 fresh campaign：cold、默认原生包与安装成功，首次 HIA 服务 describe 仍 HOLD |
| [original-artifact-reader.json](original-artifact-reader.json) | 同一 3,013,470,386-byte 原始 ZIP 的全流 SHA 与 22 个原 members 的逐项身份；未重放原请求 |
| [native-owner-classification.json](native-owner-classification.json) | 原 owner 观察与取消失败、实际原生纯分类器的 12 个控制；不证明 worker 未执行或原启动失败的完整原因 |
| [native-owner-source-publication.json](native-owner-source-publication.json) | 较早 F′ 的精确源码身份、15 文件发布读回与实际原生分类修复；这是该时点记录，后续 F″/D″ 见新闭环记录 |
| [runtime-custody-and-diagnostics.json](runtime-custody-and-diagnostics.json) | 严格历史关系的 exact-head 与独立 merge CI、50 个失败诊断控制、原 ec98 release 的完整身份；各结果不跨 head 继承 |
| [runtime-native-tuple-input-controls.json](runtime-native-tuple-input-controls.json) | 实际新 selector pair 与保留 owner 的 24/97 控制，原缓存环境失败完整保留；没有安装声明 |
| [runtime-ssh-exit-window-original.json](runtime-ssh-exit-window-original.json) | 固定十六次原 SSH guard 实验、两份实际 ENOENT/未退出拒绝现场；不是修复或完整 Rust 门禁 PASS |
| [agent-proof-development-components.json](agent-proof-development-components.json) | eb8c 修改后开发组件的四十项 native proof/discovery 控制仍使用 Python effect ports；未证明安装链完全由 HIA 自行闭合 |
| [ndu-scalar-original-summary.json](ndu-scalar-original-summary.json) | 原 64 对 scalar control 的完整 ZIP 身份与摘要逐字节 pin；128 次历史调用的中位成本、零真实用户任务和收益未成立保持；不是新的性能实验 |
| [archive-window-negative-result.json](archive-window-negative-result.json) | 实际原生封包 A/B，正常与拒绝控制通过但 2/3 场景变慢，因此不合入、不宣称性能修复 |
| [mac-platform-readonly.json](mac-platform-readonly.json) | Mac/SDK、零有效签名身份、已配对实体 iPhone 记录与 details 超时；无真机安装/执行资格，无设备姓名或标识 |

D″ 的新冷构建原件另见 [delivery-d67ad-cold-original.json](delivery-d67ad-cold-original.json) 和含无损 owner receipt 的 [delivery-d67ad-cold-evidence.json](delivery-d67ad-cold-evidence.json)。自身 cold 与原生 03–07 阶段已通过；原 public gate 随后在普通安装超过原 60 秒，整体失败，后续 MCP 未验收。

SSH 退出窗口修复的精确三个已发布源码、静态 REA no-op 与原 UNKNOWN 身份见 [runtime-ssh-exit-window-public-source.json](runtime-ssh-exit-window-public-source.json)；[Runtime #384](https://github.com/TrillionniumFoundation/hepta-runtime/pull/384) 的精确 head 与实际 merge 完整 Rust 门现已全部通过，见[完整原记录](runtime55ad-complete-ci.json)。

## 新增完整原件与后继源码记录

| 文件 | 内容与边界 |
| --- | --- |
| [delivery-d67ad-native-stages.json](delivery-d67ad-native-stages.json) | 03–07 实际阶段原 stdout/回执及各自身份，保留整体后续失败 |
| [delivery-d67ad-wheel-original.json](delivery-d67ad-wheel-original.json) | 07 wheel 完整原报告，不能替代普通安装和 MCP 验收 |
| [delivery-d67ad-public-gate-original.json](delivery-d67ad-public-gate-original.json) | 原 D″ campaign 最终失败原件 |
| [delivery-d67ad-public-gate-failure.json](delivery-d67ad-public-gate-failure.json) | 完整原 wrapper、普通安装超时、终末回收及未执行范围 |
| [runtime-e54-source-original.json](runtime-e54-source-original.json) | e54 原 archive/source controls 原报告，保留两个原 harness 错误 |
| [runtime-e54-materialize-original.json](runtime-e54-materialize-original.json) | 后续正常 materialize 与真实 qualification root 两个 identity 检查原报告 |
| [runtime-e54-materialize-receipt-original.json](runtime-e54-materialize-receipt-original.json) | 完整正常 materialize stdout/源码清单回执 |
| [runtime-e54-source-readback.json](runtime-e54-source-readback.json) | 原九组176项、其他独立161项与正常 materialize 的完整取回；不继承业务资格 |
| [runtime-0a-complete-ci.json](runtime-0a-complete-ci.json) | #380 原 exact-head/实际 merge 两套完整 Rust 门及全部原运行 |
| [runtime-uri-383-complete-ci.json](runtime-uri-383-complete-ci.json) | #383 原 c210/a1e495 两套完整 Rust 门、全部步骤和完整原日志身份 |
| [agent-proof-runtime-route-scope.json](agent-proof-runtime-route-scope.json) | 实际 Runtime→native bridge→worker 路径与17份来源身份 |
| [agent-proof-installed-native-scope.json](agent-proof-installed-native-scope.json) | 实际六元素 fresh proof 路线与旧 hosted 四元素 consumer 的不同边界 |
| [agent-proof-host26-original.json](agent-proof-host26-original.json) | 原26项 hosted 兼容控制的完整原记录，不能替代纯HIA安装链 |
| [runtime9e-common-cold-original.json](runtime9e-common-cold-original.json) | 9e common 原 ZIP/回执/trace 的完整只读报告 |
| [runtime9e-common-cold-journals-original.json](runtime9e-common-cold-journals-original.json) | 30份原 journal 全格式解码、60份固定源 plan 和B/M固定点原件 |
| [runtime9e-common-cold-owner-decode.json](runtime9e-common-cold-owner-decode.json) | Root 按完整 exact author 对888B HIACOR01 的独立逐字段解码 |
| [runtime9e-common-cold-failure-analysis.json](runtime9e-common-cold-failure-analysis.json) | 完整 deadline/子进程结果解码，原431B/579B字节及未完成阶段 |
| [runtime9e-directory-lane-original.json](runtime9e-directory-lane-original.json) | 历史 native lane 1 的原 request、SIGKILL receipt、完整原来源与错误栈 |
| [runtime9e-directory-copy-source-review.json](runtime9e-directory-copy-source-review.json) | 仅私有复制函数变化的完整候选与独立复核；不宣称实际性能通过 |
| [runtime7ae-uri-source-controls-original.json](runtime7ae-uri-source-controls-original.json) | 新八文件来源关系的17项实际独立控制原报告 |
| [runtime7ae-uri-source-controls.stderr](runtime7ae-uri-source-controls.stderr) | 上述17项完整原 stderr |
| [runtime7ae-uri-source-identity.json](runtime7ae-uri-source-identity.json) | 真实7ae parent/tree、八文件Git完整回读及新完整来源任务身份 |


## 原运行链接

- [Hepta delivery 原 cold timeout](https://github.com/TrillionniumFoundation/Hepta/actions/runs/47335018990)
- [Runtime installed 原 cold timeout](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/47337675076)
- [Runtime fresh 原运行](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/47337595887)
- [第一轮完整只读 reader](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/47372019669)
- [第二轮完整只读 reader](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/47378493443)

## 已发布修复

- [Hepta #1169](https://github.com/TrillionniumFoundation/Hepta/pull/1169)：历史恢复、候选兼容 runner 与作者复现测试。
- [Hepta #1170](https://github.com/TrillionniumFoundation/Hepta/pull/1170)：main 兼容 runner 的实际加载字节绑定；新完整 cold 通过。
- [Hepta #1175](https://github.com/TrillionniumFoundation/Hepta/pull/1175)：HIA 原生 owner 状态修复与正常 source author；F′、F″ 各自完整 cold 已通过。
- [Hepta #1178](https://github.com/TrillionniumFoundation/Hepta/pull/1178)：实际 F″ 的正常四文件交付子提交；自身完整安装/MCP 资格仍独立验收。
- [Runtime #380](https://github.com/TrillionniumFoundation/hepta-runtime/pull/380)：main 首次及后续观察的不确定性。
- [Runtime #382](https://github.com/TrillionniumFoundation/hepta-runtime/pull/382)：原生异步路径、观察绑定、严格源码历史关系及原任务失败诊断；新 head 仍需完整资格。
- [Runtime #381](https://github.com/TrillionniumFoundation/hepta-runtime/pull/381)：原始大 artifact 的只读完整回收。
- [Runtime #383](https://github.com/TrillionniumFoundation/hepta-runtime/pull/383)：URI authority 与含 @ 的路径正确分离。

原始超时、UNKNOWN、取消拒绝、负优化结果和前置环境失败均保留。新的代码、不同运行、其他分支上的 PASS 不会改变这些原记录的结果。

## 16:35 EST 新增原件

| 文件 | 内容与资格范围 |
| --- | --- |
| [runtime55ad-complete-ci.json](runtime55ad-complete-ci.json) | #384 精确 head/实际 merge 两套完整 Rust 门与原全日志身份 |
| [runtime55ad-root-ci-readback.json](runtime55ad-root-ci-readback.json) | 根独立 Git 对象、原 jobs 全步骤与日志验证 |
| [runtime9e-complete-rust-ci.json](runtime9e-complete-rust-ci.json) | 9e push/head/实际 merge 三套完整 Rust 门；不替代原生业务 |
| [runtime7ae-complete-source-original.json](runtime7ae-complete-source-original.json) | 194 项原来源控制、正常 materialize、真实两套 root identity 与完整回收 |
| [runtime7ae-publication-and-ci.json](runtime7ae-publication-and-ci.json) | #385 真实发布、来源门、historical58 preparation 与 common 失败的不同范围 |
| [collection-sha-verify-ab-original.json](collection-sha-verify-ab-original.json) | 已有安装器同包 verify 原 A/B，约43.2%单次wall减少；不是新完整安装资格 |
| [collection-sha-normal-author-original.json](collection-sha-normal-author-original.json) | 原正常来源作者全过程与五个生成变化 |
| [collection-sha-source-controls-original.json](collection-sha-source-controls-original.json) | 原11项来源控制PASS、全部8700路径前后相同 |
| [collection-sha-source-manifest.json](collection-sha-source-manifest.json) | 五个完整 before/after SHA、Git blob与原资格域 |
| [collection-sha-root-byte-review.json](collection-sha-root-byte-review.json) | 根逐范围正逆、作者AST逆与contract双pin审查 |
| [collection-sha-publication.json](collection-sha-publication.json) | #1180 实际新F/parent/tree/branch身份 |
| [directory-copy-component-original.json](directory-copy-component-original.json) | 原预算旧/新都PASS、相同输出；约2.07%且未复现旧CI kill |
| [directory-copy-component-review.json](directory-copy-component-review.json) | 独立只读f28/边界/预算审查，整线扩展停止 |
| [cold-cost-review.md](cold-cost-review.md) | 原60计划、30日志、调度/归档/摘要路径及已有负优化的成本边界 |
| [cold-cost-static-derived.json](cold-cost-static-derived.json) | 全60计划静态opcode与原保留前缀的完整派生数据 |
| [f31d-original-master-timing-decoded.json](f31d-original-master-timing-decoded.json) | F31d既有成功master收据按exact source布局解码；不是CPU profile |
| [d67-original-master-timing-decoded.json](d67-original-master-timing-decoded.json) | D67既有成功master收据完整身份、计划与归档校核 |
| [archive-getter-original-report.json](archive-getter-original-report.json) | 同一baseline旧getter内联波动结果；不重复宣称稳定加速 |
| [agent-proof-native-failure-and-review-stop.json](agent-proof-native-failure-and-review-stop.json) | b4a7第一个native anchor失败、来源模型解释与平台审查冻结范围 |

## 18:28 EST 新增原件与范围

| 文件 | 内容与边界 |
| --- | --- |
| [source8b-cold-root-readback.json](source8b-cold-root-readback.json) | F8b独立完整60阶段cold与原权威终态；仅compiler cold |
| [source8b-cold-original-evidence.tar.gz](source8b-cold-original-evidence.tar.gz) | 14份原报告、owner、master与读取记录无损保存 |
| [source8b-master-timing-comparison.md](source8b-master-timing-comparison.md) | 三份实际master时间边界、重叠与不能归因于SHA改动的原因 |
| [source8b-master-timing-comparison.json](source8b-master-timing-comparison.json) | 时序比较的完整机读数据 |
| [source8b-master-timing-readonly.py](source8b-master-timing-readonly.py) | 只读原收据比较脚本；不执行产品 |
| [delivery8b-publication.json](delivery8b-publication.json) | 正常四文件D8b提交的真实parent/tree/完整回读 |
| [delivery8b-normal-construction-peer.json](delivery8b-normal-construction-peer.json) | 原正常构造产物与全文件域的独立比对 |
| [delivery8b-original-formal-cold-failure.json](delivery8b-original-formal-cold-failure.json) | 原构造PASS而后cold内部180秒失败，完整owner解码 |
| [runtime7ae-complete-rust-ci.json](runtime7ae-complete-rust-ci.json) | 三份原Rust整终态2706/2664与所有后续门 |
| [runtime7ae-historical-native-terminal.json](runtime7ae-historical-native-terminal.json) | 原historical_public58整workflow/23jobs成功；最终原小收据读回未完成 |
| [runtime7ae-final-reader-publication.json](runtime7ae-final-reader-publication.json) | 只读固定4GB原归档和14小收据的实际reader发布；不重执行产品 |
| [runtime7ae-final-reader-original-size-refusal.json](runtime7ae-final-reader-original-size-refusal.json) | 原reader核过完整ZIP后按16MiB成员界拒绝；保留失败，不冒充报告读回完成 |
| [runtime7ae-final-original-artifact-metadata.json](runtime7ae-final-original-artifact-metadata.json) | 固定原最终4GB归档metadata、完整摘要和原工作流身份 |
| [runtime6ed-publication.json](runtime6ed-publication.json) | 6ed发布时的身份；后续来源资格另列 |
| [runtime6ed-complete-source.json](runtime6ed-complete-source.json) | 213来源控制、完整正常物化、两身份与末次全源/ECHILD |
| [runtime6ed-source-root-readback.json](runtime6ed-source-root-readback.json) | 根独立权威终态、全小原件及原域核对 |
| [runtime6ed-source-original-evidence.tar.gz](runtime6ed-source-original-evidence.tar.gz) | 16份完整来源报告、stderr、stdout与原身份无损包 |
| [runtime6ed-source-original-evidence-index.json](runtime6ed-source-original-evidence-index.json) | 来源包逐成员完整SHA与字节数 |
| [runtime6ed-common-cold-trace-scope.json](runtime6ed-common-cold-trace-scope.json) | 完整compiler cold PASS与外trace HOLD的不同边界 |
| [runtime6ed-six-original-fault-associations.json](runtime6ed-six-original-fault-associations.json) | 六opaque exec的原PID、CLI计划和fault owner直接关联 |
| [runtime6ed-common-original-evidence.tar.gz](runtime6ed-common-original-evidence.tar.gz) | 完整原trace、cold/master/owner及全来源读回报告 |
| [runtime6ed-common-original-evidence-index.json](runtime6ed-common-original-evidence-index.json) | 上述原件无损包逐成员SHA与大小 |
| [runtime9e-installed-original-scope.json](runtime9e-installed-original-scope.json) | 原cold、双路线安装重建、19角色与首次MCP UNKNOWN |
| [runtime9e-seven-original-diagnostics-readback.json](runtime9e-seven-original-diagnostics-readback.json) | 原50全同、7追加诊断全SHA/CRC及独立服务exit65时序 |
| [runtime9e-launch-source-reconstruction.json](runtime9e-launch-source-reconstruction.json) | 89-byte原launch的严格来源派生重建；不是新读取或终态见证 |
| [cold-observer-call-cost.md](cold-observer-call-cost.md) | 原配对call/owner成本；不误当全wall或CPU |
| [cold-top17-source-provenance.md](cold-top17-source-provenance.md) | 17条compiler调用的来源与查找候选，保留8188/8192边界 |

## 20:00 EST 新增原件与范围

| 文件 | 内容与边界 |
| --- | --- |
| [core-rejection-normal-template-author-original.json](core-rejection-normal-template-author-original.json) | Core完整模板双生成的原作者报告；SOURCE_AUTHOR范围 |
| [core-rejection-normal-template-prepare-original.json](core-rejection-normal-template-prepare-original.json) | 当前1910源正常prepare原报告；不授予cold |
| [selfhost-literal-stage1-author-original.json](selfhost-literal-stage1-author-original.json) | 8188→8055实际双生成；未授予性能 |
| [selfhost-literal-stage1-pairs-original.json](selfhost-literal-stage1-pairs-original.json) | 133处原值/使用/类型差异的完整读回 |
| [selfhost-literal-stage1-prepare-failure-original.json](selfhost-literal-stage1-prepare-failure-original.json) | 原c711正常prepare失败，NDU当前源不匹配 |
| [selfhost-literal-stage1-prepare-failure-readback.json](selfhost-literal-stage1-prepare-failure-readback.json) | 原失败层级与未到达阶段 |
| [ndu-source-contract-closure-readonly.json](ndu-source-contract-closure-readonly.json) | NDU旧资格与当前来源profile的精确消费者闭包 |
| [runtime6ed-complete-original-rust-ci.json](runtime6ed-complete-original-rust-ci.json) | 6ed自己的push/head/实际merge完整Rust门 |
| [runtime6ed-installed-original-cold-timeout.json](runtime6ed-installed-original-cold-timeout.json) | 原安装首次默认cold180超时及完整回收 |
| [runtime6ed-installed-original-small-evidence.json](runtime6ed-installed-original-small-evidence.json) | 原安装10份完整核心原件与独立SHA/CRC |
| [observer-v3-original-artifact-readback.json](observer-v3-original-artifact-readback.json) | 独立20控制原ZIP及25成员完整读回 |
| [observer-v3-original-artifact-members.json](observer-v3-original-artifact-members.json) | 25份原成员无损字节；不执行成员 |
| [runtime7ae-final14-full-readback-original.json](runtime7ae-final14-full-readback-original.json) | 14份原大报告完整重组与SHA/CRC |
| [runtime7ae-final14-reader-original.json](runtime7ae-final14-reader-original.json) | 固定reader原产物与逐块域 |
| [runtime7ae-final14-layout-original.json](runtime7ae-final14-layout-original.json) | 完整14原报告结构读回，显示省略显式标注 |
| [core-rejection-source-publication-and-ci.json](core-rejection-source-publication-and-ci.json) | d10b失败、649b真实followup与分项CI |
| [observer-v3-source-controls-ci.json](observer-v3-source-controls-ci.json) | 5365真实发布与原17+3控制，private tracer仍未资格 |
| [observer-v3-trigger-review.json](observer-v3-trigger-review.json) | 412源workflow与默认14workflow事件核查 |
