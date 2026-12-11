# HIA 44DE 审计证据索引

本目录支持 [架构审计](../../HIA_ARCHITECTURE_AUDIT_20261210_44DE.md) 和 [CURRENT](../../CURRENT.md)。它同时保留成功、失败、精确执行来源及资格边界。summary 不替代完整报告，来源回读不替代执行，历史 fixture 结果不授予当前 native/cold/安装资格。

## 来源与阅读顺序

| 范围 | 精确来源 |
| --- | --- |
| 主线路线 source/cold/CI | fb52a84da2fab2687c1d08077c4a95dc72610e77 |
| 前一主线路线 nested cold/source 失败 | cc6e6ebab43d2d0e35168796b510810991b51bde |
| v96 实际 producer | 589b7f63c4d0942660a85b42ebb1c3e651b4519b |
| 实际 producer 合同与原九阶段 | fb103650cfcb1a131266e952bd45a3c9b9e51729 |
| 原生 cold | 087faccc398b22099931d97a962811ef41e7bc04 |
| 完整发行失败、较早来源控制 | 32475b7568ed9fb270b6217c0452709f30091aaf |
| 公开源码 29+6 重验 | 6727d9d655e8465c165568669fd1ea4976cdf773 |
| 最新 Runtime 配对 | Runtime 5d8057df9d1afd66d30c8d3cee835c138d2f511f + Hepta fb52a84 |
| 三平台有限组件 | a4bc3058714120355fa18611cf9f041c92edc416 |
| 历史基准发布 / 执行 | ea0ef6d3b1d8bbea6ad4da8228837b0ef3def280 / 7eaedf009edb171847f859cd57a4a247e9fd2661 |

各表源码不同，不应把同名函数、共同 tree 或历史 PASS 自动转换成另一源码的执行结果。测试组存在交集，不累加成不重叠的覆盖总数。

## 全树清点与源码回读

- [source-inventory.json](source-inventory.json)：fb52 的 2,929 个跟踪文件、扩展名分布及 1,185 个 Python 语法解析结果。不能据此计算整个系统完成百分比。
- [v96-source-readback.json](v96-source-readback.json)：公开 6727d9 的编译器、limits、support/language contract、multi-result、returned-loan、native controller 和文档的完整长度/SHA256/Git blob。read_only=true，不授予新的执行资格。
- [native-6727-source-inventory-summary.json](native-6727-source-inventory-summary.json)、[完整清单 gzip](native-6727-source-inventory.json.gz)：固定 6727d9d 的 10,311 个跟踪条目，全部 4,662 个 Python Git blob、62,509,026 bytes 的身份与 AST 解析。Python 3.12.16 下零语法错误；这不是逐行语义或原生执行资格。gzip 370,656 bytes / SHA 3abd86762d473a0a4a9a550601062b60c93ee9dec47597f2545bdf7dd311ec60，完整展开 1,146,828 bytes / SHA f9cfa24e930564287c6d7e6cea4886d29b733e764d6a209cbd3e5ebabb4fe8ff。

## 主线路线冷启动与 CI

| 文件 | 性质与用途 |
| --- | --- |
| [main-cc6e6e-qualification.json.gz](main-cc6e6e-qualification.json.gz) | 恢复的完整 nested qualification，gzip 2,730,645 bytes，原 5,049 checks / 38 phases / 927 sources |
| [main-cc6e6e-qualification-summary.json](main-cc6e6e-qualification-summary.json) | 上述完整报告的轻量范围索引 |
| [main-cc6e6e-source-ci-original-failure.log](main-cc6e6e-source-ci-original-failure.log) | 原 548 success + 1 个 jsonschema ImportError，失败不覆盖 |
| [main-fb52-cold.json](main-fb52-cold.json) | 110,042-byte 原始 cold 报告，SHA d93b45aa0d3aa5d6164df5765b03e022b05ac0eb6fb145264534b1e9c3f0ce8c |
| [main-fb52-cold-process.json](main-fb52-cold-process.json)、[stdout](main-fb52-cold.stdout.log) | 外部执行身份、时间和原始摘要输出 |
| [main-fb52-source-ci.log](main-fb52-source-ci.log) | 固定 jsonschema==4.26.0 后原 source gate；554/554，另有 7/9/46 分组 |
| [main-fb52-pr-native-ci.log](main-fb52-pr-native-ci.log) | 原 PR native job 149754395859 完整成功日志，481,299 bytes |
| [main-fb52-push-native-ci.log](main-fb52-push-native-ci.log) | 原 push native job 149754366664 完整成功日志，481,333 bytes / SHA ec52e0b5b39464bab266ef07402600a0ef3eb3769f6d841f808af092f4295d07 |
| [main-1245-merge-receipt.json](main-1245-merge-receipt.json) | 全部 12 个 check-runs 成功、实际合并 b9c63fce、父提交与 tree 对应；不授予独立 v96 发行资格 |

cc6 gzip 的 SHA256 为 a2ed009f266d78befa504fb92634f0340b2c4409af04b2304baa55ef067c4cb1。fb52 cold 保留 11 outer、5049 nested、38 phases 与原 180+3 s；不同主机上的耗时不可解释为代码加速。

native PR 日志 SHA256 为 3015a96303d84f0a098aa6bfef28d95a9c519836ef1e79cc90cec3da096df603。实际 checkout 是预合并 8d6e7d656a31c52aa6ef5ab52dae878c156c7314，其 tree 与 fb52 同为 b9f5b525552d7f12d35ff976a89112ad4448e88f。公开 artifact 16492704835 为 720,195,405 bytes；这个完整 ZIP 没有因为列在索引中就被声称已全部收入本轻量目录。[原 native job](https://github.com/TrillionniumFoundation/Hepta/actions/runs/48717155447/job/149754395859)

[2026-12-11T06:47:25Z CI 状态快照](ci-snapshot-20261211-0647.json) 保存两仓精确 head 的 check-runs、三项尚未完成 job 的步骤及 PR 状态。查询时 Hepta push native 正在第 64 步；Runtime exact Rust 正在无远程文件系统测试，prospective Rust 正在 release build。该快照中的 pending/in_progress 不属于成功终态。

后续 Hepta push native 已成功；#1245 只在全部 check-runs 成功后合并为 b9c63fce45f2b85f7770c0c517dc485aee9fbab1，tree 与 fb52 和已测预合并相同。旧 06:47 快照保持原样，成功依据由新增原始日志与合并收据提供。

审计文档提交 8a0914 的 PR source job 149821195567 在文档脚本引用检查失败：[完整原日志 gzip](audit-8a0914-document-reference-ci.log.gz)。检查器把外部链接、以及明确标注完整来源提交的历史证据中的路径，都按 main 本地脚本检查，因此误报跨分支源码。报告改为引用同一固定原生提交的 controller 发布声明；检查器同时修正了来源域：外部 URL 不作本地命令，docs/evidence 下具有完整 Source 提交头的审查按具名历史观察处理，其余当前本地引用、删除语言边界和旧 CLI 禁用检查保持执行。原始审查文件完全未改，新增三项控制覆盖相邻本地命令、来源头/目录范围和旧 CLI 仍被拒绝。真实 support_contract 生产器仅重算两个开发源码身份，926 个声明路径及其他合同字段不变。这个失败属于后续审计文档检查，不能覆盖或反向否定已完成的 #1245 原修复验证；当前提交仍等待自身完整 CI。

## 原生构建与冷启动

- [native-fb103-derivation-summary.json](native-fb103-derivation-summary.json) 和 [native-fb103-stages.stdout.log](native-fb103-stages.stdout.log)：原九阶段派生、真实 producer 输出与十三项交付成员的来源/长度/hash/退出状态。九阶段约 427.382 s，原构造 360 s、native 180+3 s 未改；这些记录不授予 installed Worker 资格。
- [native-cold-087fac.json](native-cold-087fac.json)：**完整原始 259,213-byte cold 报告**，SHA256 **bf18d9caaeb887e1009b660d029348d65c6ee3e7a67719a67813ac39db48eca7**。
- [native-087fac-cold-summary.json](native-087fac-cold-summary.json)：保留 60 个 phase rows、19 families、14 checks 与完整报告身份的摘要，明确 summary_is_not_complete_report=true。
- [native-087fac-cold-process.json](native-087fac-cold-process.json)、[原始 stdout](native-087fac-cold.stdout.log)：固定 087fac 的外部执行身份、原预算、实际退出状态与 184.539503364 s 总时间。

087fac 结果是 NATIVE_COLD_SELFHOST_REPLAY_PASS：60/60 phases、479890/479890 retained nodes、1878 source members、native-only toolchain、清理与 original/modified families 均通过。B1=B2=B3 为 cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03，M1 为 89625c9a2f2157c24a6b9ce22321242b35cb21ecad0717dd8e539dd467e3f736，M2=M3 为 d502d1e0f5f913f53c202e74ce936c2139349bd3310ff912a07a836a57bfcc55。

内层 104.460719212 s，cleanup 0.019658946 s，cold wall 119.931224189 s，public adapter + bootstrap 总外部时间约 184.539503364 s。最后一个总时间不是对原 180 s 内层期限的放宽。

## 完整默认发行的失败

[原结果](native-default-32475b-first-result.json)、[终态](native-default-32475b-first-terminal.json)、[process stdout](native-default-32475b-first-process.stdout.log)、[process stderr](native-default-32475b-first-process.stderr.log) 和 [qualifier stderr](native-default-32475b-first-qualifier.stderr.log) 保存固定 32475b 的原入口失败。

[完整原 native-owner build 记录](native-default-32475b-first-native-owner-build.json) 为 3,948 bytes / SHA cba648910ff6ea485232b982b68db2ea21d2c23d73d5cd7da3895afd49e2e491，内层 exit 74、697.389504785 s、非 timeout。后续原 work 路径不可用，此完整文件来自此前完整工具回读并按原身份恢复；缺失 receipt 的原始字节没有制造补齐。完整来源说明还保存在 [stage20 公开证据](https://github.com/TrillionniumFoundation/Hepta/tree/a8c77836931c0c40820513c074677f539fbeff44/docs/evidence/hia-proof-consumer-source-20261210-44de)。

完整原 qualifier 使用 build-default，未提供外部编译器/冷报告，原 cold budget 未改，运行前后 source clean；退出 1、外部 884.2301086857915 s，非 timeout。此前显式 Git materialization 后的 package author、phase author、current contract 都成功，不能用这三项 PASS 替代完整发行 FAIL。

后续源码诊断定位 stage20 background_rank 的旧 16,146,940-byte proof/compiler 输入与 stage18 实际 16,474,620-byte 当前产物缺少 successor 关系。后续还确认 stage24 两个 runtime catalog、stage27 NDU 的旧 constructor 消费关系。旧 catalog 可以构造成功，不代表其加载身份正确；没有内部节点动态 trace 时，也不把静态必然拒绝边说成动态观测到的第一个失败节点。修复/重跑状态由主报告后续追加，原失败保留。

## 30 个 release DAG 与 NDU 来源独立检查

[proof-consumer-review/REVIEW.md](proof-consumer-review/REVIEW.md) 给出 stage20/24/27 的完整迁移范围；[独立 reader](proof-consumer-review/review_live_proof_consumers.py)、[完整结果](proof-consumer-review/live-proof-consumers.json)、[Root 数据流](proof-consumer-review/root-catalog-dataflow.json)、[实际 depot record 解码](proof-consumer-review/depot-catalog-decoded.json) 和 [MANIFEST.json](proof-consumer-review/MANIFEST.json) 保留来源与复核方法。

该批共 12 文件、148594 bytes，manifest SHA256 为 8e7e5a98bafef0f7a6f1c51630888aaf3b25dde64bed9730bff23d63af87cd7a。固定公开 6727d9d，解析 30 个完整 DAG；同时回读 NDU rank contract 的 89 个源码 Git 对象、22,413,942 bytes，89/89 摘要一致。reader 覆盖直接 import 的 length/SHA equality、inline SHA assertion 与直接 publication digest，不能扩张为全部间接路径或新 native 执行资格。原源码未修改，这也不是尚在开发中的 successor 最终 patch 复核。

## 来源控制与公开 6727d9 重验

| 文件 | 范围 |
| --- | --- |
| [integration-32475b-controls-result.json](integration-32475b-controls-result.json) | 原完整控制执行顺序和退出状态；all_processes_passed=false |
| [integration-32475b-controls-complete.tar.xz](integration-32475b-controls-complete.tar.xz) | 恢复的完整旧观察归档，含原 29 中 1 fail 的原始材料 |
| [retained-6727-public-source-identity.json](retained-6727-public-source-identity.json) | 新 fresh checkout 的公开 head/tree、clean 状态、Python/固定依赖 |
| [retained-6727-public-source-controls-result.json](retained-6727-public-source-controls-result.json) | 原 29 与现有 6 的完整执行结果、29 个方法身份、来源前后和资格 flags |
| [retained-6727-public-source-controls-complete.tar.xz](retained-6727-public-source-controls-complete.tar.xz) | 新公开源码完整原始回归归档 |
| [retained-6727-publication.json](retained-6727-publication.json) | 新公开来源与归档的发布/回收绑定 |

旧 32475b 的 current contract、38 source、77 package、39 bridge-generation、162 source-predecessor 成功；其 package author 缺 promised blob 与原 29 中 1 fail 保持失败。之后的显式 object materialization 和 exporter/workflow successor 修复不回写这些旧结果。

新公开 6727d9 的 tree 为 28a27036ad34cc40577b51fa37a986d781c162cf，原 29/29 和现有 6/6 都通过，源码终态 clean。原测试方法、期望、分母、240/900 s 没变。物理 current exporter 与完整 d80a189 historical exporter 分别绑定；原 producer/author 来源按已发布 workflow 显式取回，在禁 lazy-fetch 下复读。

新归档为 **421,476 bytes**，SHA256 **15a6e6d15b14345bf6c565436dd9c018a11378a9a4d7f13308bcc6d87ddf9eea**，包含清单列出的 **31 个文件及清单自身**。原 29 控制总观察 30.624212 s；6 项进程 6.115881 s、unittest 5.838 s。所有 native/cold/whole-product 资格仍为 false，因为这组是来源回归。

## Runtime 最新真实配对

[runtime-5d8057-hepta-fb52-ci.log](runtime-5d8057-hepta-fb52-ci.log) 是最新 PR 配对的完整原始日志，121,664 bytes，SHA256 13f567b9ffbd4633c5713253649a40f72c1eb8a6a6cae9c1ea0ed210f2b0203d。

| 事件 | Run / Job | Artifact / SHA256 |
| --- | --- | --- |
| push | [48719971492 / 149763710440](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/48719971492/job/149763710440) | 16490294401 / ef6917a11f839ca180ea5087f2a0d1b00e9b539f0a0c4e6c346502dc46a534cc |
| PR | [48719976593 / 149763725343](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/48719976593/job/149763725343) | 16490938082 / c97713a0e9440081aad9ec1f8c1d0a21794f16f2dbac9ddfe5aee502d9912ed7 |

两次实际 checkout Runtime 5d8057 和 Hepta fb52，23 source、11 cold、10 language assertions/1242 checks、10 integration checks 全部通过，十一工具 loop、lease/rollback/release 与 restart/原 operation replay 均有实际记录。PR artifact 名中的 prospective merge 不替代 workflow 明确记录的 source-head checkout。

先前 209075 + cc6 的成功属于历史配对，不转移到新来源。当前成功也不授予 v96 全原生 Worker 或生产部署。Runtime exact/prospective Rust jobs 均已 SUCCESS；全部 11 个 check-runs 成功后，#443 转为 ready 并实际合并为 cf704302a7375f9c8f137ba0db39c3fbacf6a436，tree 与 exact source/被测预合并相同。

[runtime-443-merge-receipt.json](runtime-443-merge-receipt.json) 保存全部检查、合并与原始测试摘要。两项 job 各自完成默认配置 2727 passed / 46 skipped、无远程文件系统配置 2682 passed / 34 skipped，不能把跳过项记为通过，也不能将有重叠的两组累加为独立覆盖。

| 完整日志 | 压缩 bytes / SHA256 | 原始 bytes / SHA256 |
| --- | --- | --- |
| [exact](runtime-5d8057-rust-exact.log.gz) | 252359 / c0b390560dbc3c96d4d6715004936694aef6fbcc743572137c03e67a51026fe2 | 1309282 / feecfecb324950cde5eb58c9197b48531c3b30ecdd2cc455678e05e1a7b32ad0 |
| [prospective](runtime-5d8057-rust-prospective.log.gz) | 248628 / 5df3f33a68b9b8711abc136085f6c3398504133027d3f9134445dfc0348e8c4d | 1291666 / 16d5a515d74e50a7f5eb454c9bf813d68e7fab0f9bb76e0853f377843bb4effd |

## 基准算术复核

四份恢复材料如下：

- [public-benchmark-complete-manifest.json](public-benchmark-complete-manifest.json)：完整公开输入文件身份与 manifest 对应。
- [public-benchmark-arithmetic.py](public-benchmark-arithmetic.py)：独立只读 reader。
- [public-benchmark-arithmetic.json](public-benchmark-arithmetic.json)：完整复核结果、配对、算术、scope 与 limitations。
- [public-benchmark-arithmetic.log](public-benchmark-arithmetic.log)：reader 的原始运行日志。

发布共有九文件：八项 manifest-listed 内容加 manifest 自身。V7/V8 合计 4081 cells、85701 samples；全部 ns/call 与 median/max 通过精确分数计算。16 个几何均值使用 60 位 Decimal 复算，与公开 binary64 值至多相差 1 ULP。这是舍入差异，不是失败，不能写成几何均值逐位一致。

556 个固定配对只来自 V8 的 139 场景×4参考。全部胜/负/平和损失示例见主报告；本轮没有物理重跑这些历史测量。2919 batch groups 的字段一致不等于完整输入字节身份；ISA declaration 一致不等于独立重放完整 ISA checker。发布 commit ea0ef6d，执行 commit 7eaedf0，主机不独占，不能推出普遍 Rust/C++ 优势或 NDU 因果收益。

## 三平台有限组件

[platform/SUMMARY.json](platform/SUMMARY.json)、[platform/README.md](platform/README.md)、[platform/BINDINGS.json](platform/BINDINGS.json) 与 [platform/PUBLIC_MANIFEST.json](platform/PUBLIC_MANIFEST.json) 绑定同一 470-byte Core、三目标对象/最终程序、实际 stdout/stderr、四份明确 public projection 及规范化完整源包。

该公开目录共 29 个文件、589634 bytes。PUBLIC_MANIFEST.json 的 SHA256 为 **2613ae088052a07d4d3e06ac53e59390e5607059fb4a8446589c26301398dfed**。源包 [used-source-a4bc.tar.gz](platform/source/used-source-a4bc.tar.gz) 含核对过的 72 个源文件，身份见 [source/IDENTITY.json](platform/source/IDENTITY.json)。

同一 Core SHA84cf5013dceb8e562e9fa6518cd57fb6bf02805f8631e74975019c94e0c1cba9 在 M5/macOS、pocket4/Linux 与 XT2551-3/Android16 上各完成全部 256 个 u8 输入。Mac 有实际 RX payload 绑定；Linux/Android 不声称 live-image/descendant-forest 证明。Android HIA ELF object 直接生成，Clang/LLD 只承担 C caller/runtime 与链接。

公开 projection 移除私有 LAN 地址、ADB serial 等 metadata，明确保留原报告长度/SHA和变更说明；结果、预算、分母、产物 hash 未改。原 Mac archive 因 owner/container metadata 没有原样公开，但每个成员 bytes/mode/Git blob 已核对，原 archive SHA 保存在 IDENTITY。原始报告和 setup 失败/unknown transport 历史在独立原始记录中保留，没有宣称这 29 文件包括所有 transport envelope。

scope 明确限制为同一个 u8 函数的有限多目标存在性。full language、common installation、selfhosting、all LAN devices、phone independent LAN MCP、human-readable frontend replay、absolute safety 与 performance comparison 均不授予。

## 当前 LAN 主机与 ISA 的只读观察

[lan-platform-observation.json](lan-platform-observation.json) 保存 ai395、desktop、rog 的平台/CPU 公开投影及 desktop 的实际 CPU flags。完整原硬件快照含私有 metadata，公开文件明确只保留所列字段；配置 host alias 也不被当作彼此独立的物理设备。

Desktop 的 [只读脚本](desktop-isa-snapshot.py)、[原始 stdout](desktop-isa-snapshot.stdout.log) 和 [进程终态](desktop-isa-snapshot-terminal.json) 显示 Xeon E5-2673 v3 的内核公布 AVX2，所列 AVX512F/DQ/CD/BW/VL 均为 false。此次没有执行 HIA 产物、没有授予 conformance 或安装资格；它说明 pocket4 的 x86-64-v4 基准计划不能自动覆盖所有 x86-64 主机，必须有共同基础 ISA 或能力准入及 dispatch。

## 恢复、复验与发布规则

执行环境曾重置，部分 /tmp 文件丢失。公开 Git、远端原始运行、GitHub 日志及可恢复归档按原身份回收。旧本地 29/6 原始文件没有伪造，而是在相同公开 tree 的 6727d9 上重新执行原命令；新的 run 与旧结果分别标识。

归档应按 manifest 核对完整成员、长度与 SHA256，再读取结果。运行新验证前应使用精确 source、原固定依赖、正常 umask、显式完整 Git 对象、独立输出目录和原预算；不能合成 current_sources、覆盖旧 pin、删除失败或把 unknown 计为 PASS。

本 README 的文件表是阅读索引。[FILES.json](FILES.json) 按路径列出本目录除清单自身以外所有文件的长度、SHA256 与 Git blob 身份；它定义该版本具体收录的完整文件集合。本目录不授予生产激活，不宣称所有 blocker 已关闭。

源码域修复的原11项 Core-only 控制与新增3项一起完成 **14/14 PASS**：unittest 27.403 s，外部27.512603364 s，180 s界限；[原stderr](document-source-domain/source-controls.stderr)、[过程记录](document-source-domain/source-controls.process.json)。这只验证当前开发检查器，不替代 native 构造或整包安装。
