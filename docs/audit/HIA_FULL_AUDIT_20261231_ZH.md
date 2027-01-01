# HIA 整仓审计与当前阻塞项

审计批次：2026-12-31（America/New_York；原始 CI 时间保留 UTC）。整仓审计起点为 Hepta `1865c091` 与 hepta-runtime `e8ae5b5f`；本轮后续源码修复已推进至 Hepta `bfab4f1a`，远端 Runtime 在收尾时进一步推进至 `9524d53c`，该三路径增量已完成全文及完整树库存复核；新读回的运行资格仍绑定原 `ac0031e9` 与 Hepta `1419c776`，分别保留。源码实现、实际执行、形式化结论和安装交付分别记账，每项结果绑定其真实提交。

本轮源码修复记录在 [`deeb579c`](https://github.com/TrillionniumFoundation/Hepta/commit/deeb579ca145bc07593f423b6d51eadf2fd4b5cb)，代码树为 `3eae6d122abc871b2f91f39d65ad9eb6cca4e278`。它包含本轮实际验证的 28 个路径；本报告及公开证据属于其文档子提交。新增源码门的结果与基线原 CI 分别保留，没有把 1865 的完整 native/形式化/平台结果改标为新提交通过。

后续针对完整 CI 实际失败的 **9 路径修复**已非强制快进发布至 [`bfab4f1a`](https://github.com/TrillionniumFoundation/Hepta/commit/bfab4f1a168e96a8ad3c1333811eb326eb27fe51)，实际源码树为 `165754ede99b6863eb9d846cdc7fe2ef55b9fc3c`。独立新执行的 14 条原命令及 28 个唯一源码方法全部通过；此前两次失败继续保留。新 push 的原 compiler-object-service 已成功，完整原日志确认 34 源码方法、11 项冷启动、38 次模块原生调用、安装态 Worker 15 检查/49 进程，以及后续六次目标调用；完整 source 任务现已 SUCCESS，961,432 B 原日志已独立核对：56 次 unittest 均 OK，3,536 次方法执行、3,532 个去重方法 ID；native 任务仍在运行。新增 NEXT22 候选尚未取得执行资格。

此前 9a 阶段的详细执行历史保留在[同名报告的固定旧版](https://github.com/TrillionniumFoundation/Hepta/blob/1865c09114f039395a7e6f9060cb10e9e8dfb91a/docs/audit/HIA_FULL_AUDIT_20261231_ZH.md)。本版更新当前结论，旧失败、UNKNOWN 和各次独立执行结果继续按原来源保留。

## 1. 对原目标的直接判断

| 问题 | 当前判断 |
| --- | --- |
| HIA 是不是独立语言？ | **是。** 它有独立语法、Core、类型、SSA、控制流、effects 和资源规则；更准确地说，是面向 Agent 的有类型抽象汇编。 |
| 能否直接生成机器码？ | **能，已有真实实现和原生执行。** 所选直接后端自行编码指令/对象，不要求先生成 C/Rust 或经 LLVM 生成指令；链接、装载、ABI 和部分宿主依赖仍分别存在。 |
| 能否写自身后端并完全闭环？ | **有界自举已成立，整套 Core/Worker/Runtime 的宿主退出尚未完成。** 固定点、修改源码后的后继链、若干原生组件都是真实结果；开发源码作者、完整准入、默认服务和发行链仍需逐项闭合。 |
| Agent 是否应通过 Runtime 的 MCP/tools 使用？ | **应该，而且已有这一接口。** 仍有服务目录与当前客户端投影不一致、所选 producer 未启用等实际接入问题。 |
| 优化能否由 Agent 根据上下文完成？ | **可以让 Agent 提案，由确定性后端实现、独立检查器验收。** 当前已有 machine-plan 和等价检查；上下文判断不代替语义证明或执行授权。 |
| 能否保证绝对安全并全面快于 Rust/C++？ | **不能作无条件保证。** 特定功能/资源性质可以证明得比普通借用检查更强；全实现链未证明，已有对等性能实验也包含更慢结果。 |
| 能否一套代码覆盖 LAN 全部设备含手机？ | **可朝共享 Core、按目标构建推进；目前尚不具备完整覆盖。** CPU、OS/ABI、链接格式、权限、生命周期、驱动与 GPU/NPU 都要分别实现和验收。 |
| 语法要不要升级？ | **要渐进完善，不宜推翻 canonical Core。** v2 易写语法、模块接口、返回借用和源映射已有实现，应优先完成一致性与实际工具交付。 |

不能用“全部 blocker 已闭合”描述当前状态。绝对安全和对所有程序严格领先 Rust/C++ 也不是可以靠增加测试数量关闭的普通任务。

## 2. 当前源码身份与审计覆盖

| 对象 | 精确身份 | 已核范围 |
| --- | --- | --- |
| 修复前 Hepta 审计基线 | `1865c09114f039395a7e6f9060cb10e9e8dfb91a`；tree `c17f14c0c20ffe31a05d8e7677a875edb2adb210` | 完整路径树、关键实现与当前独立源码副本 |
| 本轮先前实际合入版本 | `2c9b23acfc4d25293797acc22221b1cf0e3e443c`；tree `e53d9139dc7886e9ebc45c99602843c882d52886` | 原源码门与冻结 Wrapper 资格后非强制快进 main；4 提交、32 路径 |
| Runtime 原审计版本 | `e8ae5b5fd2dbf8ced7c7a443581cf4556198efed` | 原自身 CI 与 release/恢复门；这些资格不转授后继 |
| Runtime 原 CI 固定版本 | `ac0031e993b8d5c4c739bf0e9ade89b723af48b9`；tree `f65001648a5066763bd8700113e0f6aad70e1f57` | 12,519 文件/495,397,444 B；本文新成功证据绑定此版本及 Hepta1419，Rust 三任务后来取消，Worker 原失败保持 |
| 收尾观察的 Runtime main | `9524d53c1e885dc73cfe247a4ec5753f4298582a`；tree `d8d9e67f2ea5b0edf8883a4a7e7b406a5533118c` | 相对 ac 为5提交、3修改、零增删；12,519文件/495,403,504 B、1,520树完整重建；本轮未执行此新版本测试 |
| NEXT22 实际独立基线 | `1fe82d439c037ae4895b3fe317e331fb77c6462e`；tree `709cb2862f7a3049d9fd7287c99c6e4074f450bf` | 7,445 文件/300,556,682 B，555 Git 树及全 blob/模式/fsck；该准备没有运行项目 |
| 本轮 Core-call 源码修复 | 1865 上 28 路径；15 条原命令、36 个唯一源码方法通过 | 只授予受限源码接入资格；VM/native 与安装消费仍分别开放 |

1865 合并了 `04e653d3` 与 2c9。完整递归树未截断：**7,399 文件、298,542,085 B**；独立重建 **566 个 Git 树对象**，根树一致。相对 2c9，完整差异为 **1,195 路径：960 新增、235 修改、零删除**。GitHub compare 返回的前 300 路径不代表全量差异。

上述 1865 独立源码副本的全文件字节、Git blob、模式、clean 与 strict fsck 结果已核对；原捐赠副本前后不变。该副本保留 `shallow=true`，所以这里确认当前源码树，不声称完整提交历史或新的原生资格。刷新器静态登记 **100 个 Core 作者、119 条有序生成/维护命令**；这些是源码维护计数，不是退休宿主依赖数、自举覆盖率或测试数。

本轮覆盖整仓库存和增量路径，并重点审查语言、Core 首错/诊断、Emitter、ABI/加载、借用、模块、MCP/Controller、安装、优化与证明。**不声称每一行源码均已形式化证明，也不把未完成的资格视为已发现语义错误。** [修复前基线][head]；[已合格 2c9][base]；[Runtime][runtime]。

## 3. 本轮实际完成与保留结果

### 3.1 精确 2c9 的源码、原生组件与 CI

原 159 个 selector 展开为 **951 个方法**，零失败、错误、跳过；Python 3.14.10 和 3.12.16 各通过 171 个 focused 方法。两个方法集合实际交集为 48，所以是 **1,074 unique、1,293 次兼容执行**，不能把重复执行计成新的覆盖。原生成流程五份输出两版逐字一致，最终 HEAD clean。

原冻结 Wrapper 完成 B0/B1/B2/component 四阶段，B1=B2。十组、287 个组件入口、371 个观察、13 个大型案例全部通过；原 20 秒 wall、10 秒 CPU、3 秒 cleanup 等限制保持。B1/B2 为 628,108 B，component 为 245,238 B；目标对象调用数为零。287 是组件入口，不是目标对象 ABI 输入数，也不是 8 MiB 扩展执行。

完整 [Core-only CI][core-ci] 的 source、compiler_object_service、native 三任务均 SUCCESS，native 的 137 步全部成功。976,580 B 原生日志已完整读回；日志内完成记录包括 function-shape 1,884 次、program-structure 2,274 次、backend-support 672 次、Core-value 74 次和冻结 Wrapper 287 入口。这些不同组件计数不能相加为独立程序覆盖或全语言证明。对应约 1.52 GB 总原生归档尚未完整下载独立对账；完整日志审阅不等于总归档的每个成员已再次核验。

新的 GitHub 组合源码原包 **4,686,492 B、319 成员**已完整独立核对，逐项对账实际方法 ID、48 条原命令与 96 条输出流。6,432 路径物理记录未变；七项声明的生成输出字节/Git blob/模式相同，仅 mtime/ctime 因原样重写改变。较早 ROG 原包只部分取回的事实保持，后来的完整 CI 包是另一次执行。

### 3.2 新 Core-call 源码接入

在精确 2c9 的独立副本上，**20 条固定命令全部 exit 0**；原 12 个源码方法加 5 个已有资源方法，在 Python 3.14.10/3.12.16 各通过一次，共 **17 unique、34 次兼容执行**，零失败/错误/跳过。VM 入口、native 入口、native loader 与项目 subprocess 尝试均为零。

八份输出在两版 Python 下逐字一致，五份原样、三份更新。完整原归档 **2,781,444 B、186 成员**已独立逐项核对；归档后来源不变，最终为 `SOURCE_INTEGRATION_PASS`。40.715 秒是源码生成/检查耗时，不是生成代码性能。

这项历史资格绑定 **13 新路径、5 元数据修改、3 派生产物**，共 21 路径。当前 1865 已改动原元数据和诊断布局，因此本轮保留当前主干内容，重新完成适配。修复旧 call 作者继承新 value-result wrapper 时缺少 retained table/trailer 常量展开的问题；完整 Core 原算法、首错顺序、原容量与 `OBSERVED_CASES_SHA256=None` 均保持。

新的 Phase A 只执行一次原作者并做宿主 assembly/容量检查，实际产物 **400,145 B、82 函数、1,482 块、7,653 操作（含 terminator）**，仍低于原 128 函数/1,536 块/8,192 操作限制。真实新 SHA 为 `ec837bcb0d0c697638e0bd537228d7a6803cd810d2919e8609ded90901b2d177`。依据真实输出，仅更新两处 HIA hash 和一处 shape literal；没有扩大限制或改 oracle。

随后 Phase B 的 **9 条原生成/检查命令＋5 条源码门**全部 exit 0；**36 unique、36 次执行**，失败、错误、跳过均为零，实际 Python 为 **3.14.4**。两阶段合计 **15 条命令**，HIA VM/native loader/native entry/项目子进程尝试均为零。10 项输出中，四份 registry/说明/schema 原样，HIA 保留 A 的实际产物，另外五份来源权威、release inventory、coverage、author、support 输出由原作者更新。

最终源码组合为 **28 路径：13 新增、15 修改**，共 **7,412 文件、300,085,962 B**；原 100 作者/119 命令历史按原顺序完整保留，增加 call 作者后为 **101 作者/120 命令**。本轮没有运行完整 120 步 refresh。三个文件中的六处描述同步纠正为既有 **v1–v9/54 opcode**，未改变编译器 HIA 源文件自身 schema。

A 原包 2,163,189 B/67 成员，B 原包 3,009,763 B/166 成员均在原 owner 内完整校验并取得独立 COMPLETION。A 后续又经独立只读核对全部 67 成员/13,375,221 B payload，B 核对全部 166 成员/18,246,211 B payload、14 个 owner/child/intent、28 份原流和 36 条实际 verbose ID。两份完整原包均已单独保存，不能将较小的 API 补充包称为完整原包；该复核未再重哈希全部 7,412 live 源文件；B 的 26.885 秒是源码流程时间，不是生成代码性能。两个阶段各自保留 `complete_integration_plan:false`；这里报告的是本次 15 条固定源码命令完成，不能改写成完整工具链、VM 或原生资格。[本轮实际源码接入摘要](HIA_1865_CORE_CALL_SOURCE_INTEGRATION_20261231.public.json)。

独立维护覆盖审计继续检查固定 b2 的全部 3,068 份 Python/workflow 源及显式 MCP 62＋HTTP 写入闭包，又确认 **22 个默认作者、27 份仍在消费的 HIA 产物未进入统一刷新写入链**。其中两份是已安装 scalar leaf，19 个为现役兼容构建作者，另一个为 source-envelope；21 个作者有当前 CI 选中的完整生成字节比较。全部 27 路径已在 native authority 中，但“被纳入来源清单”不等于“原作者会被调用”。这是确定的维护覆盖缺口，尚未观测这 27 份输出的新字节过期或执行失败。完整清单见[源码作者覆盖审计](HIA_B2_DERIVED_AUTHOR_COVERAGE_20261231.public.json)，六文件修正版及可执行计划现已独立静审完成；实际 candidate PREP 状态 UNKNOWN，50 条源码门未派发，详见第 3.6 节。

最初准备曾因旧 seed 缺 2c9 对象、一次原 180 秒 Git 获取超时失败，当时测试未启动。该失败保留；后续使用现有精确源码准备，没有重放未知 VM owner。

### 3.3 Runtime 与当前主干新增记录

[Runtime e8 CI][runtime-ci] 两配置分别为 **3,016 通过/46 跳过、2,971 通过/34 跳过**；release、取消恢复、ZIP 互操作、stderr 背压等门成功。并发 Colab 修改保留。它不自动证明新 Hepta 安装组合、手机交付或生产切换。

1865 的 [模块 MCP 原 CI][module-ci] 已成功，原日志包含 2 项 catalog 作者源码控制、11 项冷启动、8 项 typed-agent 控制及 1 项真实 service 重启重放；cross-host 角色检查也有成功记录。它没有运行另一个六方法 ModuleSelfhostNativeTests 类，不能替代全服务生命周期。

当前 checked-shift 协调器的 39 项 source/VM 控制，以及模块 selfhost 的 26 项源码控制，在原 CI 日志内有成功记录；该次后续完整任务曾取消。之后 [新 main compiler-object-service][current-compiler-ci]和 [新 module MCP][current-module-ci]成功，46,391 B 与 60,264 B 原日志及全部 job steps 已独立核对。新 compiler job 实际包含 34 源码方法、cold 11/11、三代相同与修改源码后的固定点、38 次模块构建 native calls、安装 Worker 15 检查/49 进程和后续六次固定消费者目标调用。Worker 阶段 generated_object_invocations=0，与后续六调用分别记账；该显式 development producer 的 release/default/whole_worker 仍 false。新 module run 再次完成 2+11+8+1 的原检查，源码/提交/index 后置一致。两个大型原包目前仅核对元数据，未完成完整成员对账。

1865 的 [Linux ARM64 direct][current-arm64-ci]与 [Linux x64 scalar][current-x64-ci]也已返回 SUCCESS，完整原日志和两个原包现已独立对账。ARM64 887 成员、x64 52 成员的全 SHA/CRC 与前后文件身份一致；确认新 1865 自己的 48 场景/933 案例、232 命令/464 输出/879 产物 pin，以及 x64 的 11 程序/868 真实输出。两个 runner 的完整 7,399 路径来源清单相同；这次读包没有再与一个新 checkout 的全部文件逐字重哈希。新读包没有导入或运行项目/VM/native，原 CI 的执行与本轮独立读取分开。随后同一平台 run 的 Mac ARM64 与 Linux ARM64 scalar 两 job 也全部 SUCCESS。新增 30,015 B / 25,214 B 完整原日志的 PASS、精确提交和实际 Python 3.14.11 已读回，均消费同一原 fixture artifact。两份新结果包目前只有原上传元数据，尚未独立展开检查每个 ABI tuple/loaded bytes；不能借旧 2c9 的完整原包复核替代。[当前新增平台日志](HIA_1865_MAC_ARM_SCALAR_LOGS_20261231.public.json)。该 1865 完整 Core run 后续为 **FAILURE**：source 的 2,024 项中两项失败；native 在 Emitter 步的 13 项中一项源码断言失败，该步七项真实 native 测试通过，后续 72 项资格步骤跳过。两份完整原日志已读回；失败为旧 continuation 生成头与重复 Emitter AST 变换，不是已证实的 timeout/OOM。compiler-object-service 自身成功保持原范围。当前 formal 六任务已完成，见第 6 节。

修复后代码及文档提交 `6c170c6d` 的新 CI 也必须单独记账：模块 MCP、四平台、cross-host、selected-proof 和 formal runs 已 SUCCESS；完整 Core run 的 compiler-object-service 成功，source 在 2,026 项中有三项失败；native 随后也在 Emitter 步的 13 项中一项源码断言失败，该步七项 native 方法通过、后续 73 步跳过，整条 Core run 最终为 FAILURE。544,776 B 原生日志已完整读回。第三项失败是新增 Core-call 作者后，历史安装命令投影多计一个作者（101≠100）。完整 945,933 B source 日志已读回；本轮新候选明确覆盖这三处问题，并保持原历史计数断言。`b2abd9ab` 只修正报告表格，没有代码变动，提交使用 `[skip ci]`，不冒充新代码 CI 通过。

### 3.4 Runtime 远端并发更新的补充审计

Runtime 从原审计版本 e8 前进 216 个提交至 [`106c4a8f`](https://github.com/TrillionniumFoundation/hepta-runtime/commit/106c4a8f63918bafd2018ba2ae5af1f9f1931956)。完整树库存从 **11,731 文件/458,198,758 B** 增至 **12,519 文件/495,417,133 B**。31 个不同顶层子树的完整递归列表分别重建 1,451 和 1,520 个 Git 树对象，两个根树吻合。完整差异为 **788 新增、183 修改、零删除，共 971 路径**；GitHub compare 的前 300 项不能表示全量。补查覆盖全部路径/模式/blob/大小和重点内容，没有逐字重新读取全部 495 MB。

106c 的三项实际失败已全文读取原始日志：current-registration 原门执行 20 项，19 通过、一项当前来源数 3,841 与断言 3,826 不符；scalar 产品路径拒绝过期祖先 anchor；Ubuntu 24.04 sealed Worker 在 exec 前返回 errno 13。最后一项保留的内核窗口为 `NO_UNIQUE_MATCH`，匹配事件为零，实际加载策略仅部分可读，不能据此判定是某个具体安全策略或内核选项所致。

随后并发提交 [`ac0031e9`](https://github.com/TrillionniumFoundation/hepta-runtime/commit/ac0031e993b8d5c4c739bf0e9ade89b723af48b9) 只修改原测试与产品祖先记录。两个文件已全文核对，完整树重新构造为 `f65001648a5066763bd8700113e0f6aad70e1f57`，**12,519 文件/495,397,444 B**。计数修正有完整来源依据：493→508 的新增审阅域包含 14 个新 live path 和一个已存在的 predecessor 文件的新版本；后者另保留旧原件，使 framework 33→34，因此当前绑定为 **3,321 + 486 + 34 = 3,841**。完整前驱 binding/map 已逐字逆还原，3,321 原断言、八个核心作者函数及原拒绝控制不变。祖先胶囊的 96 个原始 commit 全部核对长度、SHA 和 Git 对象身份，显式父链通向要求的祖先，anchor 为 ac 的真实直接父 106c；原 decoder 与预算不变。该修复来自并发主干，本审计没有再提交重复修改。

H18 原证据包的 32 成员/31 payload 已完整核对 CRC、字节和 SHA。原注册 20 方法的完整成功 stderr 与 owner 已核；scalar 70 门有 exit 0/ECHILD 原 owner 记录，但该包缺完整 stderr，未独立逐行确认其 70 个结果。原 combined-v2 因 ancestry 组缺 PyYAML 而保持 FAIL；补齐独立环境依赖后，另一 owner 的原 ancestry 三方法和完整 stderr 通过。这些不是一轮 93 项成功，也不构成 clean ac 全 12,519 文件的物理来源资格。初次补查时新 ac 原 CI 尚在排队/运行；后来的成功与取消终态分列在第3.8节。[新增域及原控制独立审阅](HIA_Runtime_106C_AC0031_Source_Domain_And_Original_Controls_20261231.public.json)。

同一 106c 的 complete-pipeline、显式 system-manager Worker 与 Ubuntu 22.04 same-keeper Worker 有各自 SUCCESS API 状态；本段未全文读取这三份成功日志，不能取代 Ubuntu 24.04 或 scalar 的原失败。Runtime 源码配对仍选择 **Hepta `1419c776`**、460,430 B catalog、hosted direct Worker，`production_activated=false`，尚未取得与本轮新 Hepta 主干的同版本配对资格。当前 Rust 144 个声明、HIA 冻结目标 136 个声明、39 条 source-registered 路由分别计数；注册不能当作生产替代。[完整并发补查](HIA_RUNTIME_CONCURRENT_SOURCE_REVIEW_20261231.public.json)。

### 3.5 当前 CI 源码修复的实测状态

本轮针对三项真实 CI 失败准备了独立源码修复：Emitter 的六方法历史 AST 只做一次既定变换，continuation 原作者根据五份当前 ABI 重建源文件，并登记进统一作者/CI 链；历史维护命令仍按原版本投影，保留完整有序哈希。候选登记为 **102 个 Core 作者、121 条维护命令**，原 120 条命令的参数与相对顺序不变。

实际第二次源码执行已完成前 13 条命令，28 个源方法中 27 通过、一项失败：最后的 native-authority 历史序列还未排除新增 continuation 作者，得 114 而原断言要求 113。该失败完整保全；后续最小修正仅为该历史投影排除新增作者，原 113/114 与完整历史哈希不变。随后在新的独立副本中实际执行同一 14 条命令：**14/14 exit 0，28 unique/28 次执行，零失败、错误、跳过**，实际 Python 3.14.4。四项禁止操作计数均为零，原进程退出 0，输出完整且持久化，正式 COMPLETION 为 `SOURCE_INTEGRATION_PASS`。原 RESULT 自身的 pending-retention 状态保留，由后继 RETENTION/COMPLETION 建立最终完成；不会重写原记录。28 个实际 verbose 方法 ID、完整原两流及新生成文件已独立读回核对。

实际生成的 continuation 源为 135,406 B，包含当前九单元 Emitter ABI 的请求头；历史原生镜像固定值保持原样。源码重建、宿主 assembly 检查和现役原生消费者资格分别记录，不能从源文件变更推定旧消费者已经取得新镜像资格。

本轮最终为 **7 个手写输入变更＋2 份实际派生产物，共 9 路径**，源组合为 7,428 文件/300,313,402 B。完整原包为 3,314,877 B/168 成员，另由独立审计代理完整核对 167 条 payload manifest、19,436,770 B 解包内容；14 步源码变化、24 输入、10 产物、9 个发布路径及原始 owner/child/两流/后置完成记录逐项相符。[独立完整归档复核](HIA_Core_CI_V3_Independent_Archive_Review_20261231.public.json)。14 条固定源码命令的完成不表示完整 121 步 refresh 已执行，原 `complete_integration_plan:false` 保持。[实际源码结果](HIA_B2_CORE_CI_SOURCE_REPAIR_20261231.public.json)；[逐路径 manifest](evidence/core-source-repair-b2/QUALIFIED_SOURCE_MANIFEST.json)；[原 CI 终态与发布](HIA_6C170_Core_Final_And_BFAB_Publication_20261231.public.json)。

精确 bfab 的新 compiler-object-service 原任务已 SUCCESS，46,395 B 原日志完整核对：34 个源码方法、11 项 cold 检查，B1=B2=B3 与修改后 M1≠M2=M3，38 次模块原生调用，以及安装态 Worker 15 项检查/49 个进程通过；后续另有六次目标调用。Worker 记录明确 Rust MCP 和 SSH 未执行，generated_object_invocations=0，不能将后六调用算进该 Worker 阶段，也不能当作默认整套服务已原生。[当前 compiler service 原日志观察](HIA_BFAB_Current_Compiler_Service_20261231.public.json)。原 source 任务现已 SUCCESS，完整原日志实际使用 CPython 3.14.10；56 次 unittest 均为 OK，实际 3,536 次方法执行、3,532 个去重方法 ID；native 仍在运行，NEXT22 候选没有继承其资格。主综合步骤实际是 220 个 selector、2,030 个方法，不能沿用早期 159-selector 的分母。三个原 CI 失败点及独立 authority 历史序列失败点均有真实 `ok` 行。最后一项全工作树 `git diff --exit-code` 在 step66，早于主综合及末尾隔离测试，不能说测试完成后又做了整树物理重验。[完整 source 原日志核对](HIA_BFAB_Original_Core_Source_CI_Log_Readback_20261231.public.json)。

### 3.6 NEXT22 当前消费源码作者候选

本轮另补齐已确认的 **22 默认作者/27 消费产物**维护缺口。六文件候选保留 CORE102、原 121 条命令全部参数与相对顺序，新增独立 current-source 域，完整维护序列为 143 条。原 writer 与四个原字节比较方法不改。共享旧夹具最初会被新作者域检查提前拒绝，遮住三个原依赖错误；V2 只在夹具补三行作者循环，原三个方法、错误断言及全部 80 个方法的 AST 不变。

已冻结的实际源码计划为 **50 条命令、48 个唯一方法、84 个固定输入、36 个可写输出**；两个 same-byte 约束保持。root 和独立审计代理分别全文核对六文件补丁、所有 pins、每步 argv/写入域/方法身份及控制文件。原 180 秒 wall、90 秒 CPU、nice15、3 秒 cleanup、四类禁止入口守卫、`OBSERVED_CASES_SHA256=None` 和原失败保存规则保持；外层 nice0 避免重复调整。静态批准不授予实际生成、完整 143 步维护、VM、native 或安装资格。[独立静态与派发审阅](HIA_NEXT22_V2_Independent_Source_and_Dispatch_Review_20261231.public.json)。

实际准备已完成三个独立阶段：通过正常 Git 通道取得真实 1fe 对象；无 fetch/no-hardlink 的私有副本完整核对 7,445 文件/300,556,682 B、555 树对象及 strict fsck；再完成 84 项输入绑定。实际 Python 为 3.14.4，192 项依赖文件/2,616,488 B 前后一致。六个候选的预期文件树为 `759342bd65a4a7386f7f78b2ecb68211c7854495`、7,445 文件/300,584,994 B，此数是静态重建值。

**新的 candidate PREP 原请求返回 MCP timeout，一次完全相同 key/参数的幂等对账也 timeout，未获得权威 owner ID 或完成记录。** 库存分页因原时间预算拒绝，预期完成文件读取未成功；这些都不能证明准备没有执行。故保持 PREP UNKNOWN，**50 条源码命令尚未派发，六文件功能候选尚未合入主干**。后续须先找回原准备身份并确认完整终态，再推进本批已审方案；没有更换 key、通道、预算，或把不确定结果改成通过。候选补丁和原计划保留供审阅与恢复。[原准备状态与回执身份](HIA_NEXT22_Preparation_Status_20261231.public.json)；[六文件候选补丁](evidence/next22-source-1fe/CANDIDATE.patch)；[冻结源码计划](evidence/next22-source-1fe/PLAN.json)。

### 3.7 精确 bfab 的新平台原件核对

原平台 run `53108945918` 的三个 Linux job 均已成功，三份完整原日志已取回；它们各自绑定 bfab/tree `165754ed`、7,428 个 tracked 文件和同一源码清单哈希。源码重验是原 driver 在自己的运行环境中做的；本次独立读包不冒充重新下载全部源码并在另一个 checkout 逐字复算。

AArch64 direct 原 ZIP `18390077418` 的 887 成员/9,165,334 B 内容已全部核 CRC、大小和 SHA。原 terminal、report、879 项产物清单、3 条外层命令、232 条内层命令和 464 份内层输出完整相合；原返回码均为零、内层 stderr 为空。原执行为 **48 个 ELF 场景、933 条 trace-case 观察、34+4 编码对照**，原 base 的 60 命令/6 场景/467 观察保持；v9 的 186 owned、240 borrowed、40 bounds 输入与实际输出对应。933 含一项调用者计算的缓冲区校验，不能称为 933 次原生入口。全部 48 对象的 59 项 backend 来源绑定与原源码清单一致；self_hosted、backend_refinement、whole_language、installed_release、physical_device 资格仍为 false。[三个原日志与 A64 逐项核对](HIA_BFAB_Platform_Original_Evidence_Review.public.json)。

同一 bfab 下的 Linux x64 与 Linux A64 scalar 原 ZIP 也已完整核对：各 52 成员、11 对象、868 个实际返回，与第三份共享 fixture 的 22 文件逐字相同。实际 `fixture.inc` 的目标/参数/案例顺序、原 stdout 的连续编号与每项 expected 一一相合；两份 22,458 B 返回流逐字相同，所以是 **868 个共享案例、1,736 次平台观察**。22 个 ELF 对象的架构、符号、重定位和 `.text` 已独立解析，A64/x64 指令字节总数分别 3,684/3,183。每平台的 21 产物加 summary、15 份前后稳定图、3+3 原命令及两流已核，原返回码均零。根审阅者另行直接读取两份原流并复算全部 expected 对账。

这里有必须保留的 ABI 边界：Linux 的实际 caller 走普通 C 分支；寄存器哨兵、SP 与 mapping 观察位于 Darwin 条件分支，Linux 链接未加入 `observer.S`，最终 ELF 没有 `observe_leaf`。因此本次支持有限参数/返回值观察，不能宣称 Linux 已取得 Darwin 的寄存器 tuple、loaded text 或 RX 映射资格。A64 的每个对象有 59 项 backend 来源绑定并与原 7,428 源清单对应，x64 构建记录没有同名对象级字段；两者的完整原源码前后清单仍都已核对相同。[两 Linux scalar 与共享 fixture 原件复核](HIA_BFAB_Linux_Scalar_A64_X64_Original_Readback_20261231.public.json)。

### 3.8 Runtime 原成功配对与收尾并发更新

已完整读取并保全 ac 的 complete-pipeline 与 common 原日志及各自最终 artifact：实际 pair 是 **Runtime ac0031e＋Hepta1419c776**。complete-pipeline 七轮 unittest 共419次方法执行，cold11/11与原固定点通过；源编译MCP六检查和独立对象消费者九检查成立。两阶段六个原 candidate/verify/emit owner 均退出0、重启后身份和终态保持；独立消费者的三个4KiB fixture ELF实际返回37/47/65，与原Core VM参考对应。源MCP阶段本身仍是object-only。7,224成员完整原包中的142份retained owner exit/见证/两流均已核，这些包含辅助任务，不能称为142个全Worker原生用例。

common原178次方法执行、cold11/11、language1330/1330及15项MCP检查通过。十一工具流程、同key/restart原身份、lease跨rollback保留并在release后拒绝均有原件；Typed分支72 calls与27 raw readbacks完整对应，但该分支仅编译/链接，五类证明/执行/采用请求明确拒绝。原9,714成员最终包已完整核对；预期wrong-pin原worker退出2及39 B stderr原样保留。两路线使用真实stdio MCP与隔离loopback OpenSSH，Worker JSON/journal仍是hosted Python；不能据此取得用户LAN多机部署、whole_worker_native或生产启用资格。[complete/common原日志及产物复核](HIA_Runtime_AC_Original_Success_Evidence_Review_20261231.public.json)。

另两条Ubuntu22原job绑定同一ac/1419 pair：ARM producer原157次方法与common原178次方法执行，实际Python3.14.11。ARM产出22对象，为同11程序/868-case输入域分别生成macOS和Android对象，原target_native_calls=0；Mac消费者未在这项审阅中执行或查询。common的39普通＋72 typed逻辑调用与6 sessions/432逐ID对应RPC分别记账；原2,823冷启动导出文件139,538,232 B均已独立重哈希。该路线仍不提供目标机器执行、完整native Worker或新主干发行资格。[Ubuntu22两原job与三份原包复核](HIA_Runtime_AC_Ubuntu22_Hepta1419_Two_Original_CI_Jobs_20261231.public.json)。

随后 ac 的 scalar-call 原 job164462951299 也成功。239,498 B 完整原日志实际是Ubuntu24.04.5/Python3.14.10：51+134+53+109+70共417次方法执行、11项cold，以及实际stdout的12项scalar检查均通过；包含十二工具目录、两条MCP build/proof/evaluate/adopt链、原任务/重启和lease拒绝。**此项仅授予日志级读回**：原scalar artifact尚未独立展开，不能宣称本次已经逐一重核其RX字节、所有者原两流或全部5+45-query实物。[scalar原完整日志审阅](HIA_Runtime_AC_Scalar_Call_Original_Job_164462951299_20261231.public.json)。

原106c的Ubuntu24 sealed Worker/same-keeper errno13属于另一workflow与入口。上述新路线的独立对象消费者使用held-parent sealed-memfd执行，不能消除原 `/proc/self/fd/20` 的失败，也没有确定其唯一内核或权限原因。原主Rust CI三job后来均为CANCELLED、四项skipped：三条lane的注册门各20项OK，3,841/508当前域与3,321历史前驱正例实际通过；format及两feature的check/Clippy已完成。取消发生在首个nextest命令的编译输出阶段，没有测试启动记录、逐项执行数或完成摘要。原日志只写“The operation was canceled.”，未说明原因，故不归因于新push、超时、OOM或测试失败。[三条原Rust取消日志](HIA_Runtime_AC0031_Original_Cancelled_Rust_CI_20261231.public.json)。

Runtime并发主干随后成为9524d53c。相对ac的五提交在完整最终树中恰好是三个文件修改：Colab bootstrap将脚本路径规范化成sys.argv[0]并保留其余参数，相应新增三个源码测试；产品祖先记录改绑真实四亲merge45502e80。98个raw commit的原始字节、SHA256和Git对象身份，以及97条显式父边全部核对，旧96记录逐字保留，anchor等于9524真实直接父。完整12,519路径树和三份新blob重建1,520个树对象得到根d8d9e67f，与GitHub根及34项顶层列表相合。该补查没有运行新作者、Colab任务或测试，ac成功不转授9524；source-pair仍选择Hepta1419，代码/限制的其余blob保持。[9524完整增量与祖先复核](HIA_Runtime_9524_Concurrent_Source_Review_20261231.public.json)。

Core bfab的native在收尾当次只读API仍执行至原step73；bfab Mac平台job和Runtime的Mac消费者仍queued，另两条Ubuntu22 native profile尚执行。这些状态不填成PASS，也不是取消或重新派发的指令。

## 4. 独立语言、直接后端与自举的准确含义

HIA 的 Core 值具有类型和 SSA 身份，控制流通过显式块参数与边传参表达，资源以 owner/loan 规则管理。下面的 canonical 文本属于已接纳语法：

```text
hia-asm.v1 hepta.hia.program.v8 sum_core
fn sum(a:u32,b:u32) -> (u32) effects() entry(entry)
block entry(a:u32,b:u32)
  answer:u32 = int.add.wrap(a,b)
  ret(answer)
end
```

`int.add.wrap` 明确规定溢出语义，Core 值不是物理寄存器。独立语言不要求每条语句恰好对应一条硬件指令，也不要求启动工具从第一天起完全由自身实现。当前 **54 个 opcode** 的源定义与 2c9 相同；classic profile 的 **8,192 是含 terminator 的操作总量上限，不是指令种类数**。[指令注册][opcodes]；[语法][assembly]。

直接机器码路线已经真实存在：后端自行完成选定 ISA 编码、对象布局和重定位，不必须先输出 C/Rust 或调用 LLVM 做指令生成。它仍承担 lowering、寄存器/栈布局、ABI、符号和重定位等编译职责；shared 产物还可能使用外部 linker。仓库也有另行选择的 LLVM 路线，所以“有直接后端”和“所有入口都不依赖编译工具链”是不同命题。

当前 primitive 类型包括 i/u8、16、32、64、固定 64 位 isize/usize、bool/unit，owner 为 buffer/chain，借用为 readbuf/mutbuf，effects 为 alloc/read/write/trap。尚无覆盖完整浮点、vector、atomic 的一级语言契约；独立 NEON/SIMD 实验和生成源不能自动补齐它们。

### 4.1 已有自举成绩

精确固定 Core 已有 **B1=B2=B3**；修改源码后也有 **M1≠M2=M3**，后继编译器真实包含 126 函数、1,520 块、8,057 操作。新的 [compiler object service CI][compiler-ci] 还记录模块安装 38 次原生调用、安装态 Worker 15 项检查/49 进程，以及受限 operator 的三次编译器加三个消费者调用。这支持有界自举和指定消费链，不是任意源码都正确的定理。

历史精确 9a 的 full62 已独立核对：62 个唯一源、64 角色，620 consumer + 1,550 bridge + 35 packer，共 **2,205 次原生调用、159 个执行单元**。SCC 分区保留全部函数体，生成 248 个分区模块；不能再把分区器列为尚未实现。但最终三个 MCP ELF 仍是 `ASSEMBLED_UNEXECUTED`，后续 current readmission/Controller 未确认业务终态也不能由 full62 补写。

### 4.2 尚未闭合的层次

**运行时自举、开发源码自举、完整工具链自举、安装态替代需要分别验收。** 当前统一刷新器仍以 Python 作者生成 HIA；审计基线为 100 作者/119 命令，Core-call 接入后为 101/120，continuation 修复后为 102/121，仍是源码维护链。生成的 HIA 能构建后继，不表示开发者修改整个 Core 已无需 Python 作者、宿主对象或发布工具。

当前已经实现 Core 接纳算法、函数体检查、结构化诊断、模块 imports/exports、签名/effects/返回借用与 source map。这些能力不应再列成“完全没有”。真正缺的是把相应实际路径全部交给匹配的 HIA 原生实现，取得同一源码下的组合行为、首错、位置与资源关系资格，再由新的安装态 Worker 实际消费。

普通 `backend=selfhost` 模块路径仍调用 **`verify_program → as_dict → json.dumps`**，然后把一次解析/接纳后的完整 Core 交给固定 HIA compiler。它明确支持有限 Linux x86-64 object 域，默认后端仍是 native。新的 `backend=current-module` 另有五个显式 producer profile；JSON profile 接入五阶段原生 intake，但选择和资格仍是显式契约，未取代默认 Worker。[模块 selfhost][module-selfhost]；[current-module][current-module]。

本轮已按精确 bfab 重新核对 39 份相关原件，列出 18 primitive＋4 adapter、八条实际路线：generic `LoweringSession.observe → _primitive` 仍由 Python 执行对象效果，原生 continuation 最后也回到 `session.observe()`；四个 Emitter adapter 经 GLOBAL/CALL 实现。此桥的退休计数仍为零，属于实际宿主依赖。另一方面，普通显式 selfhost 和 current-module 的有限编译路线确实绕过 `_Emitter` 与这套回调，保留的是各自解码/物化/验证、ABI、进程、custody 和发布职责。Byte-wrapper 与 ELF writer 另有宿主适配，因此 18＋4 既不是所有 selfhost 都会经过的统一集合，也不是全产品剩余依赖总数。当前七方法 Emitter、完整 module/package Core 续接和五种 producer 均已有实现；匹配来源的组合资格需要单独核对。[逐项宿主职责和路线](HIA_BFAB_Host_Object_Responsibilities.public.md)；[39 原件与完整矩阵](HIA_BFAB_Host_Object_Responsibility_Matrix.public.json)。

后续实现应围绕原生 Core 数据结构、owned bytes/arena 和明确 ABI，扩大现有绕开对象桥的直接 selfhost 路线覆盖；在公开 Core 语义、首错、位置、资源及模块接口等价成立后逐项退出兼容对象桥。编译器内部的宿主回调影响构建/服务闭环，并不表示生成的目标代码由 Python 解释执行；目标代码性能须另行实测。

新 release 路径已有三份 primary HIA metadata、五角色 scalar workspace recipe，以及六操作 HIADCTL1 进程控制 ABI；**该 ABI 是 Linux 进程入口，不是 SysV 函数调用 ABI**。这些源码仍需同版本 Core/Runtime 的 installation → Worker → package verification → upgrade → recovery 完整结果。[发行元数据][release-metadata]；[交付 ABI][delivery-abi]。

## 5. Agent 接口与上下文优化

新语言不要求 Agent 预训练时已记住全部语法。需要让它通过实际工具发现语法、类型/opcode、目标 profile、可用能力、完整例子和结构化错误，再以固定输入创建候选。适合保留已有流程：

**发现与读取 → 固定上下文 → 提出 Core/plan → 接纳与等价检查 → 编码及最终字节验证 → 实测 → 条件采用/回滚。**

| 阶段 | 既有工具 |
| --- | --- |
| 发现与读取 | hia_describe、hia_artifact、hia_read |
| 上下文与候选 | hia_context、hia_inspect、hia_candidate |
| 检查与编码 | hia_verify、hia_emit |
| 衡量与状态切换 | hia_evaluate、hia_adopt、hia_rollback、hia_slot_status |

最终整合前再次调用 `hia_describe(manifest)` 已正常完成，返回的 manifest/catalog 身份与此前全文核对的原件相同。已完整读取的服务 manifest 是 17,930 B，catalog 是 451,950 B：服务登记 **12 工具**，当前客户端工具声明仍为 **11 工具，缺 hia_slot_status**。候选 import.format 服务声明五种：hia-asm.v1、hia-asm.v2、core-json、core-workspace-json.v1、module-workspace-json.v1；客户端仅声明 hia-asm.v1 与 core-json。两仓固定源码的普通目录/声明/投影均已核为12工具/5格式；producer:null不会删减发现schema，但实际workspace操作仍要求显式Typed producer。当前客户端的工具名、candidate说明、import两值和patch两值与历史retained61325契约对应字段相同；这定位到旧契约线索，尚不能区分旧服务前端、connector投影或客户端缓存。没有完整外部tools/list及绑定部署身份，不应改动已正确的源码去缩减目录。本会话没有可用的该外部查询或schema刷新接口。[源码与客户端投影复核](HIA_Runtime_AC0031_Hepta_1FE82_Client_Projection_Readonly_20261231.public.json)。

两种 workspace 还需要特选 producer；本次安装 manifest 实值 **producer:null、worker_owner:hosted-python**，whole_worker_self_hosted、native_assembly_core_selected、native_stdio_frontend_selected、whole_native_delivery_qualified 均 false。选定 selfhost 编译/交付/执行也未开启。服务有 hia-direct 不等于整个 Worker 已原生，更不等于本轮新身份已部署。

### 5.1 Agent 可以控制什么

现有 machine-plan v1–v5 已提供块/函数布局、立即数形式、受限标量寄存器选择、CMOV、leaf r8/r9 和寄存器值的栈槽删除。后端检查 Core 身份、活跃区间、寄存器冲突、调用约定、frame 布局及最终对象绑定，再确定性编码；它不会在这条显式 plan 路线上替 Agent 搜索收益。[机器计划][machine-plans]。

因此直接后端是 Agent 的重要接入点，接入面应是 **Core、显式 machine plan 和目标能力**，而不是允许上下文任意改写未检查机器字节。语义依据仍是规范化 Core，机器计划不能悄悄改变 ordered effects、trap、ownership 或公开 ABI。未选 plan 时保留 canonical 生成行为。

当前 v8/v9 标量 CFG 优化器使用独立 bit-vector 编码，检查声明位宽、first trap、边传参和全部无环调用体。资源配置在同一接口/CFG/有序资源与调用骨架下检查标量重写、returned-loan formal-origin 和 v9 字访问。循环依靠结构对应，资源递归依靠有限执行前缀组合；这些关系没有授予任意资源操作重排或终止性结论。[标量配置][scalar-optimization]；[资源关系][resource-optimization]。

现有 author CFG 压缩、常量折叠、局部编码选择依然存在。用户目标可以实现为“收益探索由 Agent 负责、确定性后端只实现已验证选择”，但不能描述为当前全部优化都无需编译转换。

这些 v1–v5 物理选择属于 x86-64 机器计划；Linux AArch64 另有独立的 v1 layout plan，目前只控制函数/块次序和对齐，尚不做寄存器或指令选择，且仅在对象 API 接入。Mac/Android 的公共有限 scalar 路线则拒绝 machine plan，共用 lowerer 为参数和结果分配栈槽并写回。因此不能把 x86 的计划能力自动移作全平台 Agent 优化；每个目标都要声明并验收自己的计划域。[目标计划域](HIA_Current_Portability_Admission_Matrix_20261231.public.json)。

### 5.2 动态采用还需要什么

有限后台优化协调器已有候选冻结、原始 baseline 等价检查、成本门、generation/selection-epoch 条件切换和取消机制。不过它仍是 hosted Python 的有限纯标量配置，实际发布路线使用 LLVM。调用方计时仍是受信宿主观测，不是独立性能证明；不代表纯 HIA、无编译器的全局动态优化闭环。[后台协调器][background-optimization]。

每次 specialization 必须绑定其前提、设备能力、输入范围和当前版本；前提失效应回到已验收路径。性能判断应包含搜索、证明、编译、装载、分发和回收成本。替换代码不会自动迁移任意存活对象、栈帧或并发状态，回滚代码也不能撤销已经发生的外部 I/O。

当前客户端的 11 工具和两种 import 格式已再次核对。现有插件管理接口没有 schema 刷新操作；没有改变权限或连接。[实际能力读回](HIA_Live_Agent_Capabilities_20261231.public.json)。

当前 Rust MCP→原持久进程 owner/SSH→单请求 Hepta Worker 的实现已经存在；`hia_agent_worker` 本身是一次请求的 stdio envelope，MCP negotiation、授权、持久身份、cancel 与终态核查仍由 Runtime 负责。五种 current-module producer 也有现成封闭选择和 4 条 CI lane，不能再称整条调用链尚未实现。真正需要补齐的是当前源码配对、实际安装选择和每条原路径的完整执行收据。Runtime ac 与收尾9524的 pair 仍固定 Hepta1419；Hepta 的 `hia-runtime-exact-pair.yml` 另固定历史 f9d700/70ff592，所在 workflow HEAD 只是 orchestrator 身份。

原 full62→三个 native MCP ELF→Controller→私有 discovery 则是另一条产品候选，不能与普通 Rust/Worker 路径合并记账。原 readmission 与 Controller UNKNOWN 保持；现有七轮 discovery 即使通过，也只验证 negotiation/restart 和三个本地空状态只读工具，并明确要求 connect=0、Worker tools=false。job-bridge、远端 Worker 与部署/恢复还需独立闭合。[当前传输、安装和 Controller 转换矩阵](HIA_Runtime_Worker_Controller_Transition_Review_20261231.public.json)。

## 6. 形式化安全：哪些结论成立

需要连接四层关系：

| 层次 | 应证明或验证的内容 |
| --- | --- |
| Core 接纳 | 类型、CFG、effects、owner/borrow/move/drop、接口及返回借用 |
| 优化等价 | 声明输入域内的值、状态、首错和外部效果关系 |
| 机器码 refinement | 最终字节实现对应 Core，含指令、栈、寄存器、内存、ABI |
| 实际执行 | 加载和调用的就是已检查字节，调用方与环境满足前提 |

### 6.1 已有实证和证明

精确 2c9 的 [formal 六任务][formal-ci]和 [selected-proof][selected-ci]均 SUCCESS，固定 Lean 4.19.0 实际重放九个抽象模型的 126 条定理、selected heap 的 201 条定理。named translation 两个正例各 28 条，SSA/model bridge 两个正例各 96 条；集合有包含/重叠，不相加成覆盖率。原正例 exit 0，错误目标和语义变异负例按预期失败，正向公理依赖符合原限定。完整 selected/formal/heap 原包分别核对 96/3,992/11 件原件。

其中某些选定 u32 定理量化完整输入域；两个 u32 参数对应 **2^64 输入对的逻辑量化**，不是跑了 2^64 次测试。更宽的 Core、SSA、borrow、heap 模型也真实存在，不应把全部证明误说成只有一个单块加法。

当前 1865 另增一个 5,296 B 的 recursive-prefix Lean 模型和 11 条定理，其余 Lean blob 不变。全树为 36 个 Lean 文件/34 个不同 blob、十个顶层模型/137 条模型源码定理声明。此次 [1865 formal 六任务][current-formal-ci]现已全部 SUCCESS；六份完整原日志共 356,036 B 已审阅，主 formal 日志真实输出 `kernel_checked_abstract_models` 与 137 条定理。精确源码中的资格器将新 prefix 模型纳入闭合清单，成功要求固定 Lean 4.19.0 实际返回 0、完整公理检查，以及 capability-kind 和两个 prefix 语义变异按预期被拒绝。因此新模型已经有匹配 1865 的原 CI kernel 执行证据，不再只是源码声明；原包内逐份 positive/mutant 文件尚未另行下载核验。

后续对精确 **bfab** 的新 formal/selected-proof 两次原 CI 又完成独立补查，均为 attempt1/SUCCESS：formal 六任务加 selected 一任务的完整原日志共 **8,158,401 B**，七处 checkout 与 bfab/tree165754 及 Python3.14.11 对应。当前主 formal 任务确实输出 **十个模型、137 条 kernel-checked 声明**；selected 原日志内嵌的 472 个连续 frame 重建 5,788,145 B envelope，96 份原件/4,328,849 B 均逐项 SHA/字节核对，六个过程与完整多行公理输出一致。named 两个正例各28条，bridge 两个正例各96条，对应错误目标及原两项语义变异均按预期拒绝；这些集合不相加成整语言覆盖。三个 prefix/capability 负例由精确原 qualifier 的成功门强制执行，但大型 formal artifact 中的各份原负例 stdout 未另行下载重哈希。该原流程含1,112个有限 native observations，独立读者本次没有运行项目/Lean/VM/native。[bfab新形式化与原证明复核](HIA_BFAB_Fresh_Formal_And_Selected_Proof_Review_20261231.public.json)。

该 prefix 模型在匹配 step relation 前提下证明有限事件前缀、首 trap、call-depth 和 continuation 性质。它不证明任意递归终止、无限行为等价、Python/SMT 编码器 soundness 或全语言/ISA 实现正确性。selected heap 的 201 条定理属于另一清单，不能叠加成整语言覆盖率。[新增模型][prefix-model]；[当前 formal 原日志审阅](HIA_1865_FORMAL_CORE_CI_20261231.public.json)。

### 6.2 当前独立机器验证的边界

所选 SafeCore 有无环 CFG、16 块、64 操作、6 ABI word、64 KiB text、16 KiB stack 等有限域；单个借用和 scalar-call 另有专门配置，后者为二至四个非递归直线函数。当前又有 borrowed-word64-call、checked-shift 等显式选择，各自必须满足完整义务。

checked-shift 的配置只覆盖一个 unsigned/bool v8/v9 函数、无环 CFG、至少一个 checked shift。它先检查完整 typed count，再独立解释硬件 CL mask，要求五项最终产物义务。它排除 calls、资源、signed shifts、loops、SIMD；默认 machine validation 仍是 none，所选优化构建必须 fresh verified，prefix_verified 不足。[checked-shift 范围][checked-shifts]。

HIA checked-shift 协调器的 39 项源码/VM 测试使用 synthetic child replies；native execution、最终 receipt consumer、installed route 仍未资格。不能用该测试数宣称已取得完整原生证明链。[协调器][shift-coordinator]。

### 6.3 不能省略的语义区别

严格 Core 等价要求相同 first-trap code；某些原生模型观察的是返回值或不返回的 abort。两个程序可能只在 trap code 上不同，因此满足同一 abort 机器行为，却不满足严格 Core 等价。现有优化构建要求先有 fresh Core 检查，再满足所选机器模型，不能用两张机器结果代替 Core 等价。

同一个后端复发射得到相同字节，证明的是确定性与绑定关系；独立解释最终字节并检查 ISA/ABI 语义是另一件事。hash、固定点、RX 映射和 loaded bytes 也分别解决来源/一致性/内存权限问题，不能单独证明程序语义。

本轮又按精确 bfab 功能源、7c26 审计文本逐条复核上述生产者/检查器/消费者边界，19 份固定原件的 blob 全部吻合。在明确审阅的路径中未证实缺少必需证明却被接纳的功能性错误：fresh `require_verified` 先于全部优化构建；显式 checked-shift 核当前字节及五义务；changed-Core 的 checked execution 强制 baseline 等价；evaluate 还逐 workload 比较首 trap。低层 loaded binder 明确仅做字节/映射观察，组合入口才重新验证语义；39 项 synthetic 控制也没有声称原生完成。因此没有为制造缺陷而修改默认 `none` 或低层 observer。该静审未运行求解器/VM/native，也不证明全系统没有缺陷。[强制检查边界独立复核](HIA_BFAB_Formal_Machine_Loaded_Boundary_Static_Review_20261231.public.json)。

### 6.4 对“绝对安全”和“超越 Rust”的判断

形式化证明始终关于**明确规格和前提**。规格本身可能不符合用户意图，检查器与模型可能有实现缺口，外部 FFI、OS、硬件和调用方也有假设。删掉 LLVM 并不删掉 HIA parser、checker、encoder、linker、loader 的可信性责任。

可以逐项追求更强的保证，例如在给定输入域内证明后置条件、溢出行为、借用来源、无越界、资源界限和 ABI 保持；这可以强于普通 Rust 借用检查对这些特定性质的保证。Rust 也能结合 Verus 等形式化工具，因此不能由“有 verifier”推成全面优于 Rust。CompCert 的验证范围与 seL4 的执行假设也说明，可信边界必须明确。[CompCert][compcert]；[seL4][sel4]；[Verus][verus]。

静态证明能消除某些运行时检查，但遇到动态 FFI、输入范围或环境条件时仍可能需要 guards。性能和安全要以具体性质、输入域和实测开销共同验收。

## 7. 性能与全局优化

**全程序信息驱动的优化可以实现；保证所有工作负载全面快于 Rust/C++ 不成立。** 同一硬件上的两条路线可以生成相同的最优机器码，此时不存在严格领先。直接发射指令不自动带来更好的布局、向量化、cache 行为或调用成本。

| 实验 | 实际结果 | 适用范围 |
| --- | --- | --- |
| matched-reader | 两 trial 各 24 passes；完整 workspace wall 比旧 HIA 减少 34.30%/36.05%，但比相同新算法 Rust 长 16.27%/11.78%，比 C++ 长 21.57%/18.20% | 历史固定源码/算法/设备；不是新 1865 性能或单独 reader CPU |
| f14 prefix 候选 | 20,051 输入、40,102 native 控制通过；少 546 B、20 操作、两块，八对计时却全部变慢，CPU 约 +3.7877%、wall 约 +3.521%；拒绝采用 | 正确和更小不等于更快 |
| Android JNI 扫描 | HIA NEON 比 HIA scalar 快 75.5–78.9%，比匹配 C++ NEON 慢 2.2–3.4%；2,304 次计时、384 配对 round 中 24 个领先 | 不含编译/加载/JNI 入口/I/O/验证成本；没有 Rust Android 性能资格 |

[matched-reader 原记录][reader]；[f14 原记录][reader-probe]；[Android 对照][android-perf]。

新 release parity assessor 要求完整训练/holdout cohort、C/C++/Rust 三基线、预定 1.1 中位数/1.2 尾部比值门槛，拒绝重叠轴和裁剪样本，并保留 broad Rust parity=false。它的 synthetic timing tests 是检查计分规则，**不是实际性能样本**。

性能目标应按 workload 定义：同算法、同输入、同目标 ISA、强优化/LTO 基线、完整样本和 cold/warm 成本；分别报告延迟、吞吐、尾部、代码大小、内存和 Agent 搜索/证明/构建/切换总成本。保持已被拒绝的慢候选，不能通过删掉不利样本制造“全面超越”。

## 8. 跨平台、局域网与手机

合理目标是**共享具有明确定义的 Core，按 ISA/OS/ABI 生成不同产物**。LAN 发现与传输不能替代目标代码生成、系统接口和应用生命周期；统一二进制并不能直接运行于全部设备。

| 平台 | 已有实际范围 | 仍开放的范围 |
| --- | --- | --- |
| Linux x86-64 | 直接编码、有界自举、多个 Core 组件、冻结 Wrapper、选定 proof/loaded bytes；bfab 的 868 scalar 返回已核原包 | 整套 Core/Worker/Runtime 宿主退出、默认服务及完整发行链 |
| Linux ARM64 | 直接对象；bfab 的 48 场景/933 输出观察、38 编码对照与另一路 868 scalar 返回均已核原包；当前有模块 object 目标 | 全模块 shared、完整后端/自举与安装消费 |
| macOS ARM64 | 1865 原 scalar CI 成功且完整日志已核；2c9 的 11 标量程序/868 输入、ABI、加载/RX 原包保持原身份 | 广泛 effects、模块调用、通用 FFI/应用 |
| Android ARM64 | 历史 11/868 标量、受限文本启动、实际安装执行及 test-only APK | 当前版本全 Core→ARM64 自举、自主 Worker、生产后台服务、GPU/NPU |
| Windows | 独立分支 Win64 scalar COFF/ABI/unwind 资格 | 该分支成果不能算入当前 main；完整 Core、自举、PE/发行及 MCP |
| iOS | SDK 链接及 18 函数代码字节比对 | 签名、安装、真实设备执行与完整运行时 |

2c9 的 [Linux ARM64 direct job][arm64-ci]成功：933 案例包括 467 原案例、186 owned word、240 borrowed word、40 个预期越界 trap。完整原包已独立核对 232 条命令、464 条输出流和 879 项产物哈希。runner 实际 Python 为 3.14.11；HIA 对象直接发射，Clang 仍用于参考/观察器，linker 仍参与链接。这是 ARM64 runner 的功能资格，不是手机安装。

[Linux x64][x64-scalar-ci]、[Mac ARM64][mac-ci]和 [Linux ARM64 scalar][arm-scalar-ci]使用相同 11 程序、868 输入、22 fixture，不能计成 2,604 个不同输入。Mac 与 ARM64 两原包各 52 成员均已独立核对。

Mac 另有 868 次实际返回和 868 次整数 ABI 观察，覆盖 x0、x18、x19–x29 与 SP 对齐/恢复；11 函数共 2,360 B Mach-O 指令字节与链接、加载前后观察一致。22 项映射为 RX 非 W、SM_COW/VM_INHERIT_COPY，不推成 Linux private 映射或物理页独占。这些路线仍使用 hosted 对象生产者、C 观察器和链接器。

该 Mac/Android 标量配置是单函数单基本块、0–6 个 u8/u32/u64 参数、一个结果、最多 64 操作、无通用 effects。当前模块 API 支持 Linux x86-64 object/shared 与 Linux ARM64 object；ARM64 shared、Mac/Android 模块输出在入图前明确拒绝。[模块接口][module-interfaces]。

历史 Android 受限 awk/shell 文本启动真实发射 ARM64 ELF，首镜像及三代后继同为 327,680 B；另一驻留 126 函数编译器虽运行于 ARM64，仍保留 x86-64 输出目标。test-only APK 已真实加载 18 个 HIA 扫描函数，覆盖 Activity、bound Service、组件销毁后调用、状态持久性和卸载清理，两个进程共 1,872 观察。这些成果成立，但不等于当前版本手机生产闭环。[文本启动][android-bootstrap]；[APK 生命周期][android-lifecycle]。

Win64 独立分支 [CI][win-ci]曾通过 38 函数、1,942 输入、各 1,942 次编译器 ABI/独立寄存器调用、152 个 unwind 上下文和 18 个观察器负控；只适用原 profile。iOS 未取得设备执行，不能与 SDK 字节比较混为一谈。

CPU 兼容也不提供 GPU/NPU 执行能力。要覆盖局域网设备，应先发现 ISA、OS/ABI、feature 和可用 runtime，再选择对应产物；Android 的 JNI、权限、后台生命周期和硬件委托接口需要独立实现与验收。

当前源码的跨平台共同输入域也已逐项核对：Mac 与 Android 共用 `hia_arm64_scalar._checked_scalar` 和同一 A64 lowerer，要求 primitive Core v8、一个普通公开函数、一个基本块、0–6 个 `u8/u32/u64` 参数、一个结果、无 effects、最多 64 条操作（另有 ret），操作仅 `const` 与 wrapping 加减乘，并拒绝启动保留符号。它可作为 Linux x64、Linux ARM64、Mac ARM64、Android ARM64 的共同 leaf-function 对象构建子集；这是源码域交集判断，不是新运行或全平台证明。Mac 输出 Mach-O64，Android 输出 ELF64，当前完整模块接口仍只接纳两种 Linux target，ARM64 仅 object。

公共 Core build API 将 backend 与 target 分别核对；提供 ARM target 不会自动把 `native` 后端切成 ARM，CLI 的默认 target 仍为 x86-64。更宽的 Linux AArch64 direct 路线在普通 route inventory 中尚无 MCP producer；Mac/Android 的有限对象路线另有管理员显式选择的 Agent adapter，其存在不扩大输入域或授权目标执行。故 LAN 调度必须先确认具体 backend/profile、目标 ABI、产物类型和实际安装能力，不能只按 CPU 架构选取任意 HIA 程序。[当前公共入口与共同输入域复核](HIA_Current_Portability_Admission_Matrix_20261231.public.json)。

## 9. 语法升级应优先解决什么

**继续升级易写性与可发现性，同时保留 canonical Core 的确定性。** 当前 v2 已提供注释、entry 参数复制、类型常量与短调用，并确定性归一化到 v1；当前 native compiler 仍以 canonical v1 为直接文本入口。

| 当前已有能力 | 真实范围 |
| --- | --- |
| 文本归一化来源 | 按完整 Core 结构路径联结原文/canonical map，检查 exact Core bytes；处理 UTF-8、CRLF、Unicode 位置 |
| 模块接口 | 参数/结果/effects、返回借用 formal-origin、一次解析的依赖图和整图 Core 接纳 |
| 对象指令来源 | x86 实际发射 byte cursor、rel32、ELF section，绑定 Core/plan/object；loan.end 可明确 no_code |
| 诊断值与分页 | Core JSON 原生源位置、保留结构化拒绝、限定分页 |
| 发现与例子 | 语法、opcode、目标矩阵、profile、tool schema |

完整 hosted provenance graph 也已实现：primitive/composite Core、asm v1/v2 的 definition/use、call、loan 和展开关系来自实际 parser/elaborator，并在 fresh admission 后生成。sidecar 验证会重新接纳；此普通入口拒绝不兼容的 native owner。另有同一次 live v4 intake 的原 arena/VerifiedProgram 映射，不重放 raw 输入、不新增 owner；closed composite→单次 module link→实际 ET_REL 的映射也已有实现，但仍不覆盖全部机器字节、解析后重定位或 loaded 地址。这些是已读实现，不因此授予未运行的新测试 PASS。

对象 map 查询仍通过复发射并比较 supplied object 校验绑定，不是独立 ISA refinement；object offset 不自动变成 shared 或实际加载地址。当前模块图还依赖明确的 Linux x86 host owner；普通 Typed MCP 的有限配置与更宽的 SDK 模块接口分别成立。[语法与 map][assembly]；[模块接口][module-interfaces]。

后续顺序应是：先稳定完整诊断和实际客户端 schema 投影；再把借用、move/drop、overflow、effects 的易写形式确定性展开为显式 Core；随后按真实数值/并发需求增加浮点、vector、atomic 的语义与后端。物理寄存器、对齐和目标 ABI 放在 machine plan，不能由自然语言上下文猜定。

冷启动验收应让只拿到实际工具和语言资源的 Agent 完成发现、构造、拒绝修复、编码和有限执行。已有脚本式冷启动/重放检查很有价值，但不证明模型已掌握全部语言或搜索收益覆盖成本。

## 10. 下一步工作与完成标准

| 优先级 | 工作 | 当前状态及完成标准 |
| --- | --- | --- |
| P0 | 当前 Core-call 源码接入 | **已完成本轮受限源码范围。** 1865 上 28 路径修复已发布；A1+B14 条原命令、36 个唯一源码方法通过，实际 Python 3.14.4。完整 VM/native 行为与安装消费仍单独开放 |
| P0 | 完整 Core CI | 9路径修复与14命令/28方法已通过；bfab原compiler-object-service与source完整成功日志已核，source56组/3536方法执行/3532去重ID；native仍运行，旧1865/6c失败保持 |
| P0 | 维护作者覆盖 | 六文件候选与50命令/48方法计划已完成双路静审；candidate PREP UNKNOWN、源码门未派发。先恢复原任务身份，再实际生成并核对27产物与完整来源 |
| P0 | 完整原生 Core 消费 | 已有完整语义算法与多个原生组件；沿已有直接 selfhost 路线逐项移除宿主 raw-input/验证/对象职责，保留首错、位置、资源和调用关系，取得匹配源码的执行结果 |
| P0 | 源码与自举权威 | 区分 Python 作者生成、HIA 源码权威和执行自举；可重建冷启动入口实际覆盖全链 |
| P0 | Runtime 新主干 CI | ac/1419的明确MCP/消费者/common/Ubuntu22原路线已有完整证据，scalar另有完整日志；主Rust三job取消，未取得完整CI通过。最新9524三路径/祖先增量已静审，需新版本实际验收；旧Ubuntu24 errno13保持 |
| P0 | 安装态与 Controller | 按新 Hepta/Runtime 身份完成原 stdio、stateful、工具、schema、安装/拒绝和 discovery；最终 MCP ELF 必须取得真实业务终态 |
| P0 | 客户端投影 | 实际客户端与服务的 12 工具/5 import 格式一致，且 producer 能力匹配；当前缺 slot_status 与三格式声明仍开放 |
| P0 | 原生检查协调器 | checked-shift 源/VM 控制已通过；实际 native、receipt consumer 和 installed route 仍需各自资格 |
| P1 | 完整发行链 | 同版本 installation、Worker、package verification、upgrade、recovery；不以 metadata 或冷启动结果代替 |
| P1 | 平台交付 | 每个 ISA/OS/ABI 的对象、链接、FFI、权限、生命周期、恢复与设备实测分别完成；GPU/NPU 独立后端 |
| P1 | 语义证明链 | 规格→Core→优化→最终指令/ABI→加载字节，明确性质和可信假设；有限模型不冒充整链 |
| P1 | 优化收益 | 强基线、完整样本、真实任务、搜索/证明/编译/切换全成本；拒绝慢候选 |
| P1 | 语法与模块 | 保留 canonical 兼容性、确定性展开、诊断/source map，补齐已有接口的安装消费与新类型语义 |

执行顺序应按依赖关系推进：先把精确功能提交的 source/native 原 CI 与配对来源收齐，同时恢复 NEXT22 原准备任务身份；再让完整 raw-input、Core 接纳、诊断和对象生产实际走原生 HIA 路线，并在独立组合门中保持原语义。Runtime 线并行完成正确 schema 投影、明确 producer 的安装与原 owner/SSH 生命周期。最终机器证明、每个目标 ABI/装载及端到端性能分别验收；前一阶段的源码计数或固定点不替后一阶段签字。当前静审没有发现可据以修改正式语义门的具体误接纳，因而这一轮补查以精确职责矩阵和原执行核验为产物，不通过降低验收条件制造闭环。

源码工作继续按实际差异推进。“源码已实现”和“实际执行/形式化/设备交付已验收”分别记录，不能为关闭清单而放宽边界、改分母、删除失败或借旧提交的通过记录。

## 11. 保留的失败、未知与执行限制

原 Core-call V3 参考 VM 最终 exit 137，缺少全轮 RESULT/COMPLETION/RETENTION。前三组 96 项返回完整，第四组再有两项完整返回，因此确认返回下限为 **98**；第 99 个 entry intent 不能当成已经尝试或返回。17 组/481 输入/489 VM/540 观察/544 decoder 是原计划，不是完成量。137 本身不证明 OOM，协议 51 拒绝及整轮资格未完成，未知 owner 没有换 key 重放。

另一个 source-only CI 在前置 git fsck 的原 120 秒限制失败，owners 为空、源码子测试未启动。它与后来的新 source integration PASS 是不同执行，二者都保留。

监督器 V4 仅有静态草稿和抽取 stdlib helper 的七项隔离测试；没有运行其 prepare、监督器、VM 或 native。这不是旧 137 原因的确认，也没有重放原任务。

新增 8 MiB 真实 native/目标 ABI 扩展曾被自动审批以网络安全风险理由拒绝，已停止；原冻结 287 资格仍保持原范围。未改用其他目标或工具恢复被拒绝执行。

本轮后续纯源码修复第一次执行明确 exit 1：外层 launch 重复设置 nice=15，而原 child 本身执行增量 `os.nice(15)` 并要求最终为 15，因此在目标作者之前拒绝。首 child 结果与禁止计数尚未初始化，不能填成通过或零次；后续 13 项没有 dispatch，7,428 路径源码前后相同。原失败和两流完整保留；只将下一次独立执行的外层 nice 恢复为原成功 B 的 0，内层守卫、预算、14 条命令和全部输入不变。

原 full62 最终 ELF 未消费、后续 readmission/Controller UNKNOWN、旧源码 SIGKILL/HOLD 和归档部分传输均保留。未知不是成功，也不是确定未执行；新成功不覆盖旧失败。

本轮没有创建“两项每小时”续研自动化。当前工作持续按具体源码与验收推进；本报告不承诺会话结束后仍有一个可保证连续推理 40 小时的执行器。

## 12. 关键证据身份与存储范围

本轮新增原件与只读复核已按实际来源保全，以下为原始日志或私有归档的精确身份；详细文件索引及 Library 保存回执另存于交付回执。

| 新原件 | 字节数 | SHA256 |
| --- | ---: | --- |
| bfab source完整原日志 | 961,432 | `c335c61c4f8002352b2e9f891634dd0fd3dad86ee2ff7bf27a5d09401f867e7c` |
| bfab三Linux原ZIP与scalar逐项复核保全包 | 4,561,053 | `aafeaa2a0c184ef63e9991185a84dcd2daa128a49c26adce887f719bddbf010e` |
| Runtime ac complete/common原日志与两最终包 | 270,882,368 | `9dc899602ef1abcfcd27941c80d44ce501997cec25cfdc3db3aaa8aac148554b` |
| Runtime ac Ubuntu22原日志与三原包 | 166,202,877 | `4684935fff50925ae31b8b768ddce7a3da7e452274fde4fef128fa8935922120` |
| Runtime ac三Rust取消原日志保全包 | 201,062 | `49c7306bf5aa606fdbd3a3c3007bab95ceff22fb0f48390b2132393bb1cfff04` |
| Runtime ac scalar原日志保全包 | 118,968 | `7c9f1cdefd6a74293c0d3403f84743ec9dad33df15f2fe32ece84ae0ac80d40a` |
| Runtime9524静态增量原件保全包 | 436,918 | `3fbbd89e787e78b56a24f6477f573a625ccb81a1f0b219363e437a54c4557f04` |

早期固定来源的原件继续保留：

| 记录 | 字节数 | SHA256 |
| --- | ---: | --- |
| 2c9 完整 Core native 原日志 | 976,580 | `1b3d4d66df707928d133e148385065fbc6e2c3d319c7d6adf04fa2f0c0eae388` |
| 2c9 Core-call 源码资格完整原包 | 2,781,444 | `96063b0bbb595ba8148d4429305f98abc0b5cd66d729244da55536e5408df93c` |
| 2c9 Core-call 源码资格 COMPLETION | 1,113 | `8aa47a22db7fdeb1a1050e7ccf7c823063aa5b21ccffd9969740bc45ece516e4` |
| 2c9 四 CI 原包独立摘要 | 14,154 | `a1b926dab113b4a1fe2e5ff1a7181e31e621dcccfbc33dcf894b1d0249242131` |
| Mac/Linux ARM64 scalar 独立摘要 | 10,778 | `8d4d4b49840e02c44dee06b42214f04f53032962d8213052f09a71c439fa4351` |
| 1865 增量源码与原 CI 审计摘要 | 40,227 | `49fc4f7023be8952512ed462afb675b2c4b91e3231859f93213e3ef12713413b` |
| 1865 Core-call Phase A 原包 | 2,163,189 | `81c41e2e46e5147db9a989137fffc1c8073f717fcffba467a1559a90da1ac07c` |
| 1865 Core-call Phase B 原包 | 3,009,763 | `658a501c2797493a69a73da3ec1c44ee9419c129949bf1a7a0fdb60b0a5d86ec` |
| 1865 Core-call Phase B COMPLETION | 1,139 | `36fccc302f2502cbe963b98767251046f09db47ad6e9fd6adedd64258ae3e546` |

本仓保留可直接读取的公开摘要：[2c9 Core-call 源码接入](HIA_2C9_CORE_CALL_SOURCE_INTEGRATION_20261231.public.json)、[2c9 四份 CI 原包核对](HIA_2C9_CI_ARTIFACTS_RECONCILIATION_20261231.public.json)、[2c9 Mac/ARM64 标量核对](HIA_2C9_MAC_ARM_SCALAR_RECONCILIATION_20261231.public.json)、[1865 Linux 两平台核对](HIA_1865_LINUX_PLATFORM_RECONCILIATION_20261231.public.json)、[1865 compiler/module 原 CI 日志审阅](HIA_1865_COMPILER_MODULE_CI_20261231.public.json)。

这些摘要用于定位与核对原件，不以哈希证明程序语义。早先 Library 的完整 formal/selected/compiler 包和原 VM 中断包已有保存回执。新增原包在原执行主机保全，私有文件的位置和后续保存状态以独立交付回执为准；公开报告不包含私有主机路径或认证信息。归档副本不重建原 inode、进程或映射。文档提交也不自动继承代码运行资格。

本轮源码的[逐路径 manifest](evidence/core-call-source-1865/QUALIFIED_SOURCE_MANIFEST.json)、[冻结控制与 A/B 计划说明](evidence/core-call-source-1865/README.md)和[独立实际结果核对](HIA_1865_CORE_CALL_SOURCE_INTEGRATION_20261231.public.json)同时保留。

[head]: https://github.com/TrillionniumFoundation/Hepta/commit/1865c09114f039395a7e6f9060cb10e9e8dfb91a
[base]: https://github.com/TrillionniumFoundation/Hepta/commit/2c9b23acfc4d25293797acc22221b1cf0e3e443c
[runtime]: https://github.com/TrillionniumFoundation/hepta-runtime/commit/e8ae5b5fd2dbf8ced7c7a443581cf4556198efed
[runtime-ci]: https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/53012888889
[opcodes]: https://github.com/TrillionniumFoundation/Hepta/blob/1865c09114f039395a7e6f9060cb10e9e8dfb91a/hepta/hia_opcodes.py
[assembly]: https://github.com/TrillionniumFoundation/Hepta/blob/1865c09114f039395a7e6f9060cb10e9e8dfb91a/docs/HIA_AGENT_ASSEMBLY.md
[compiler-ci]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/53080653180/job/164369360903
[formal-ci]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/53077657739
[selected-ci]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/53080653188
[reader]: https://github.com/TrillionniumFoundation/Hepta/blob/83f8b04d36a14875a027b8694a0ee1e03d01a175/experiments/hia_records_matched/README.md
[reader-probe]: https://github.com/TrillionniumFoundation/Hepta/blob/2c9b23acfc4d25293797acc22221b1cf0e3e443c/experiments/hia_records_probe/evidence.json
[android-perf]: https://github.com/TrillionniumFoundation/Hepta/blob/83f8b04d36a14875a027b8694a0ee1e03d01a175/benchmarks/hia_source_scan_android/README.md
[arm64-ci]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/53080653227/job/164369361193
[x64-scalar-ci]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/53080653227/job/164369361015
[mac-ci]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/53080653227/job/164385863635
[arm-scalar-ci]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/53080653227/job/164385863602
[android-bootstrap]: https://github.com/TrillionniumFoundation/Hepta/blob/83f8b04d36a14875a027b8694a0ee1e03d01a175/experiments/hia_a64_awk/README.md
[android-lifecycle]: https://github.com/TrillionniumFoundation/Hepta/blob/83f8b04d36a14875a027b8694a0ee1e03d01a175/experiments/hia_android_lifecycle/README.md
[win-ci]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/53047074265
[module-selfhost]: https://github.com/TrillionniumFoundation/Hepta/blob/1865c09114f039395a7e6f9060cb10e9e8dfb91a/docs/HIA_MODULE_SELFHOST_CONTINUATION.md
[current-module]: https://github.com/TrillionniumFoundation/Hepta/blob/1865c09114f039395a7e6f9060cb10e9e8dfb91a/docs/HIA_CURRENT_MODULE_BUILD.md
[release-metadata]: https://github.com/TrillionniumFoundation/Hepta/blob/1865c09114f039395a7e6f9060cb10e9e8dfb91a/docs/HIA_NATIVE_RELEASE_METADATA.md
[delivery-abi]: https://github.com/TrillionniumFoundation/Hepta/blob/1865c09114f039395a7e6f9060cb10e9e8dfb91a/docs/HIA_ARTIFACT_DELIVERY_ABI_V1.md
[machine-plans]: https://github.com/TrillionniumFoundation/Hepta/blob/1865c09114f039395a7e6f9060cb10e9e8dfb91a/docs/HIA_AGENT_MACHINE_PLANS.md
[scalar-optimization]: https://github.com/TrillionniumFoundation/Hepta/blob/1865c09114f039395a7e6f9060cb10e9e8dfb91a/docs/HIA_SCALAR_CFG_OPTIMIZATION_V8_V9.md
[resource-optimization]: https://github.com/TrillionniumFoundation/Hepta/blob/1865c09114f039395a7e6f9060cb10e9e8dfb91a/docs/HIA_V89_COMPOSITIONAL_OPTIMIZATION.md
[background-optimization]: https://github.com/TrillionniumFoundation/Hepta/blob/1865c09114f039395a7e6f9060cb10e9e8dfb91a/docs/HIA_BACKGROUND_OPTIMIZER.md
[checked-shifts]: https://github.com/TrillionniumFoundation/Hepta/blob/1865c09114f039395a7e6f9060cb10e9e8dfb91a/docs/HIA_SAFE_CORE_CHECKED_SHIFTS.md
[shift-coordinator]: https://github.com/TrillionniumFoundation/Hepta/blob/1865c09114f039395a7e6f9060cb10e9e8dfb91a/docs/HIA_NATIVE_CHECKED_SHIFT_PROOF_COORDINATOR.md
[module-interfaces]: https://github.com/TrillionniumFoundation/Hepta/blob/1865c09114f039395a7e6f9060cb10e9e8dfb91a/docs/HIA_MODULE_INTERFACES.md
[core-ci]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/53077657702
[module-ci]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/53088387453
[prefix-model]: https://github.com/TrillionniumFoundation/Hepta/blob/1865c09114f039395a7e6f9060cb10e9e8dfb91a/formal/HiaScalarRecursivePrefix.lean
[compcert]: https://compcert.org/man/manual001.html
[sel4]: https://sel4.systems/Verification/assumptions.html
[verus]: https://verus-lang.github.io/verus/guide/overview.html
[current-compiler-ci]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/53090391285/job/164400334842
[current-module-ci]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/53090391256/job/164400333962
[current-arm64-ci]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/53090391271/job/164400333999
[current-x64-ci]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/53090391271/job/164400334314
[current-formal-ci]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/53090391261
