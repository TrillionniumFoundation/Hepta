# Hepta / HIA 全仓审计与执行记录

审计开始：2026-12-30；本次更新：2026-12-31（America/New_York）。初始源码基准：Hepta `809f3523b585a33f2229db941de052cce9b35be8`；hepta-runtime `41091c355af0eb91dc3d9eff1bc72ef3944e4ac2`。下方历史记录保留其原提交、失败和当时状态；最新状态以本节为准。

## 当前源码与验收版本

| 项目 | 精确版本与状态 |
| --- | --- |
| 当前已完成完整 Core CI 的基准 | Hepta [`4959d90065628ef211531e7272e74d4f980d11b3`](https://github.com/TrillionniumFoundation/Hepta/commit/4959d90065628ef211531e7272e74d4f980d11b3)：包含 `_identity` 修复及原 CI 选择器遗漏修复；原 source 61/61、native 132/132 步骤 success |
| 最近完成的原 M3 开发链 | 精确 `4959d900`：原 14 阶段、173 个原 45/3 秒 Worker owner 通过；6,341 个 tracked 文件和原构建身份前后保持一致 |
| 当前 Runtime 验收配对 | Runtime [`ee6104c5008e589a57405c9857360b9ac10e8391`](https://github.com/TrillionniumFoundation/hepta-runtime/commit/ee6104c5008e589a57405c9857360b9ac10e8391) 精确绑定 Hepta `4959d900`；原 source-pair、完整 Rust 构建和原 JSON MCP/SSH 开发阶段均通过 |
| 最近完成的原 Rust MCP/SSH 开发阶段 | 新 `ee6104c5 / 4959d900`：独立执行原 30/30 检查，实算 155 条 ToolClient 记录、33 个唯一 retained owner；最终两个 inventory 共 122 个不重复终态 |
| 新配对 CI 最新终态 | `ee6104 / 4959` 四路线、两条 product 路线和 generic CI success；audited-native 原任务 cancelled，汇总 failure，98/123 不能写成整轮 PASS |
| 本次新增 HIA 单元 | 已发布 [`028773c4`](https://github.com/TrillionniumFoundation/Hepta/commit/028773c4bfa2cd9adba0a954570dd51f4513ac48) 的永久 CLI 独立通过 938 样例、1,884 次实际原生入口及全部七组；完整记录为 1,929 项观察，不混同入口数 |
| 最新实体平台观察 | `4959d900` Mac ARM64 原 11 程序/868 案例通过；Android 同版本原轮严格失败后，以经核实的私有 ext4 临时目录执行一次新原资格，完整 11/868 通过，旧失败保留 |
| 新 Hepta 集成发现与修复 | `028773c4` source CI 拒绝过期 MCP author 契约，native CI 拒绝过期 language inventory；两处分别修复，原 56 项 source controls 通过，原检查器与拒绝规则不变，新完整 CI 另行取得 |
| 已安装服务 | 仓库提交没有切换默认生产 Worker；实际安装态与开发资格分别核对 |

两个仓库各自的最新 main 不能直接解释为已经端到端验证的组合。Runtime 配对继续锁定 `4959d900`；新增诊断组件的源码、原生组件资格、后续整仓 CI 和生产安装分别验收。包含新组件的 Hepta 提交不会自动取得旧 source-pair 或整轮资格。

### 本次实际闭合：最新基准、自举与 HIA 诊断单元

原 Hepta Core run `52951211764` 在 2026-12-31 13:10:10 UTC 完成 success。native 原 job 的 132 个步骤及 source 原 job 的 61 个步骤全部成功；source controls 为 896 tests，native 日志包含 92 个 unittest group、合计 2,100 次测试执行，后者不是去重测试数。原日志和 API 已完整保全，见 [4959 原 Core CI](HIA_CORE_4959_ORIGINAL_CI_SUCCESS_20261231.json)。

同一精确源码的原 M3 driver 也完成原 14 阶段。普通、Core、JSON 路径的 49、51、73 个 Worker owner 全部在原 45 秒执行和 3 秒清理限额内完成；三个预设中断发布仍按原条件 HOLD。新默认 Worker 身份来自该源码的实际发现，为 `a3745b9c1d5814fe0b4511d46a3390560c9a42a7e7fb98d1fcdd8d510240a7cc`。原 357,422,287-byte 大包逐成员核验；归档不替代原物理 custody。见 [4959 原 M3](HIA_M3_4959_ORIGINAL_20261231.json)。

Runtime `ee6104c5` 保留并发主干 `0ee15de1` 的 Colab 固定 kernel 更新，随后只发布精确 source-pair 和审计/覆盖范围文档。原 source-pair checker 分别在完整、干净、非 promisor 的 Hepta 检出中通过；执行原件分别记录。第一次远程启动响应不明后，通过原相同幂等键与相同参数确认新接纳，不能把最初的未知响应改写为成功。checker 使用 Runtime 的十文件依赖包，不等于完整 Runtime 构建或 MCP 资格。见 [Runtime 新配对及原 checker 结果](https://github.com/TrillionniumFoundation/hepta-runtime/blob/ee6104c5008e589a57405c9857360b9ac10e8391/docs/audit/20261231-hia-source-pair-4959d900.json)。

新 HIA 诊断组件保留旧函数形状策略的错误状态和首错顺序，在实际拒绝分支写出闭合 reason、函数/块/定义位置、相关值和消息参数。宿主消费 320-byte 结果记录，只校验和呈现这些字段，不再次解析提交的 JSON 来推断错误。实现、明确 API、输入边界、调用者职责和剩余闭环见 [组件说明](../HIA_CORE_ADMISSION_RESULT_FUNCTION_SHAPE_V1.md)。

这次组件实测是 `4959d900` 的完整 6,341 文件加四个冻结新文件。source/VM 的 10 项测试通过、零跳过；原 seed→B1→B2 的后两代逐字一致，生成 269,603-byte 新原生镜像。938 个固定样例分别经过 direct image 和 explicit selection，再加 8 次协议/身份控制的实际入口，共 **1,884 次 native entry**，七个有限子进程组均在原限额内完成并确认 ECHILD。包含全部语义 reason、特性组合、多故障首错以及 8 MiB、262,144 nodes、depth 64、4,096 blocks 的边界。全部输入、加载字节、源码与构建输入的物理身份前后相同。见 [实际原生结果](HIA_FUNCTION_SHAPE_RESULT_NATIVE_20261231.json) 和 [独立源码/VM 复核](HIA_FUNCTION_SHAPE_RESULT_SOURCE_REVIEW_20261231.json)。

该组件只接纳函数声明形状。未知 opcode 或错误 export 仍须由完整 Core 检查拒绝；声明成功没有 execute/adopt 权限，也没有把整个 verifier、自举工具、宿主对象回调或默认 Worker 宣称完成。

已发布 `028773c4` 的永久 CLI 随后在新的完整、干净、非 promisor 检出中独立执行通过：6,356 个 tracked 文件共 214,213,755 bytes，准备、夹具、原生前后四份物理源码快照逐项相同。B1/B2 与新诊断镜像分别保持前述逐字结果。938 个样例经过两条实际入口得到 1,876 项功能观察，协议/来源组另有 53 项观察而只进入原生镜像 8 次，因此总数为 **1,884 native entries / 1,929 observations**。七组均正常退出，原 20 秒组限额、10 秒 CPU 和 3 秒清理不变。原完整包的 102 个成员已经逐项核验；该资格不覆盖安装 wheel 的原生消费、其他平台、全 Core 或整仓 CI。见 [永久入口独立原生资格](HIA_FUNCTION_SHAPE_RESULT_028773_PERMANENT_NATIVE_20261231.json)。

本次实际集成也补齐 wheel/sdist 的显式 HIA 源资源、安装态 source-binding consumer、原生成检查、两项 source test class 选择、独立原生资格命令，以及成功/失败时的完整产物保全。资源与源码契约的原 27 项 source tests 通过，零跳过；另一个 15 项集成尝试在执行器断线时失去终态，原日志保留为 UNKNOWN。Core-only 全树扫描通过 499 个 HIA 源和 2,624 个 Python 源，运行后重新计算全部源摘要仍一致。support contract 包含 2,206 个成员，重新生成与检查通过。三工具改造保留原 14 个函数 AST，并明确固定协议组 53 个观察/8 次实际入口和总计 1,884 次入口。详见 [集成范围与执行记录](HIA_FUNCTION_SHAPE_RESULT_INTEGRATION_20261231.json)；原生永久入口的新结果如上，实际安装包消费者继续按其原门禁验收。

`028773c4` 的原 Core source CI 在 step 46 正确拒绝了过期的 MCP author 源码契约：唯一过期成员是新增资源后的 `hepta/hia_agent_contract.py`，其 31,520-byte 当前源未同步进入内层契约。当前修复只更新该成员的实际长度/摘要，再更新依赖它的 selfhost 契约；220 个 author 成员、64 个角色、62 个唯一 HIA 源与原检查器全部不变。原 20 项来源/拒绝测试已通过，完整 author replay 也以 `CURRENT_AUTHORS_REPRODUCED` 结束：62 个 canonical HIA 源和一个 HTTP 补充源逐字一致、Core round-trip 全部通过、原来源和私有副本完整复核。文档同时明确先生成 author 契约、再生成 selfhost 契约的依赖顺序，避免只更新外层而保留过期内层。该源码验收没有进入任何生成目标；原失败继续保留，新提交 CI 独立取得。见 [契约修复及原完整重建](HIA_MCP_AUTHOR_CONTRACT_REPAIR_20261231.json)。

同一 `028773c4` 原 native CI 的 step 45 又在实际 language qualification 前拒绝了过期的覆盖清单。逐字段比较表明只有 `source.semantic_support_sha256` 过期，opcode、特性、样例与边界列表均未变化。此前 `6b1be293` 只关闭 author 层，不能据此宣称覆盖清单也已同步。本次按 author 契约、language inventory、selfhost 来源契约的顺序重新生成；language 的语义投影明确排除 `source_identity`，没有哈希循环。外层 2,206 个成员集合不变，只更新清单和说明文档两个摘要。原语言、契约与 author 三组 **56 tests / 45.803 秒 / OK，零跳过**；生产代码、检查器和预算均未修改。这项修复关闭上述过期数据，不把旧失败重标为通过，也不构成新完整 native CI 结果。见 [覆盖清单依赖修复](HIA_LANGUAGE_INVENTORY_REPAIR_20261231.json)。

### 新精确配对的原 Rust MCP/SSH 开发阶段

新 `ee6104c5 / 4959d900` 的完整 locked/all-features 构建实际通过，550,710,672-byte 可执行文件 SHA-256 为 `8dc1cb4926038f075f7d41eb8ce0e930b320ae2d4c86eadd4bff049303983d7d`。原开发阶段在同一真实 Rust stdio MCP、私有 SSH 和已安装 Python HIA Worker 上单次完成 30/30 检查，原任务 exit 0，完整 durable 终态，无超时。新报告独立实算 155 条 ToolClient 记录（140 completed、15 expected rejected），35 条 retained 观察对应 33 个唯一 owner 与 30 个唯一 request SHA；两个最终 inventory 为 90 与 32 项、无交集，全部正常终止。

三条 transport 均 exit 0、请求响应 ID 对应；第三条保留原 `[WARN] response error`，不能描述为全部 stderr 为空。12 项本地 owner 控制保持原 45/3 秒：一次安装 exit 0、11 项预期拒绝 exit 2，均完成清理和 ECHILD。Runtime 11,716 文件、Hepta 6,341 文件、实际 executable 与原 M3 输入身份前后一致。原 Worker 120 秒、RPC 180 秒和 context/native 预算均保留，582.014 秒是此次资格时间而非性能对照。见 [新原 MCP 开发阶段](HIA_RUNTIME_EE6104_4959_MCP_DEVELOPMENT_20261231.json)。

### 仍保留的失败与下一条实际修复

旧 `89d / 6d` audited-native 原任务 cancelled。已完整核验其 178,908,005-byte artifact；合法中间报告仍为 STARTED，98 项已完成检查为 true。journal 有 823 个 HIA intent、822 个 response，最后一个 `hia_context` 没有 response，也没有可确认的最终 owner。Mac/Android 后续案例、typed MCP、slot 和最终源身份/清理尚有原义务。原取消发生在约 60 分钟附近，但具体触发原因未由日志独立证明。见 [取消产物逐项复核](https://github.com/TrillionniumFoundation/hepta-runtime/blob/ee6104c5008e589a57405c9857360b9ac10e8391/docs/audit/20261231-hia-audited-native-89d-cancellation.json)。

新实体 Mac `4959d900` 已完成原 11 程序、868 案例、实际加载字节和整数 ABI/RX 检查，原 180 秒上限不变；11 个对象与旧合格版本相同。原件保全范围和逐项摘要见 [Mac 4959](HIA_MACOS_4959_PHYSICAL_20261231.json)。这不改变另一条 cancelled Mac GitHub job 的状态。

新实体 Android `4959d900` 原轮严格失败：设备命令返回 0、stderr 为空，但原捕获 stdout 只有 212,992 bytes，在第 695 号 case 的半行截断；11 个 before mapping 和 11 个 before text 存在，全部 after 记录缺失。原 gate 正确拒绝，整个 qualifier exit 1，设备清理 CONFIRMED；没有因 adb exit 0 而接受不完整分母。该失败与后续新资格按各自原件保留，见 [Android 原失败](HIA_ANDROID_4959_ORIGINAL_FAILURE_20261231.json)。

后续只读调查发现系统 `/tmp` 的当前用户配额余量为 376,832 bytes；该观察晚于旧失败，因此旧瞬时写入 errno 仍未知。新的单次原资格预先选择私有 ext4 临时目录，并完成 4 MiB 写入、fsync 和读回容量检查；全局配额、系统临时目录、源码和原 gate 均未改。新结果完整得到 868 case、22 mapping、22 text，270,286-byte stdout 无截断，11 个程序的实际加载字节、整数 ABI、前后 RX/nonwrite 映射以及 6,341-file 源码身份全部满足原门禁，设备清理确认。整个 240 秒、45 秒预留、20 秒 native command、10 秒 CPU 和 3 秒单命令清理限额不变。它关闭本次存储前提修正后的有限 Android scalar 验收，不证明旧失败的瞬时 errno，也不构成完整 Android 应用、JNI、FP/SIMD 或全 ABI 的资格。见 [Android 新原资格及原失败并列记录](HIA_ANDROID_4959_STORAGE_QUALIFICATION_20261231.json)。

新 `ee6104 / 4959` 的四路线 CI 全部 success，JSON 路线原 29 项检查通过；两条 product 路线也 success，其中 scalar-call 为 12 项、complete-pipeline 最终 consumer 为 9 项，准备阶段 6 项包含在这 9 项内。独立 audited-native 路线却在真实 MCP/SSH step 21 被取消，汇总原 job failure。其 178,917,093-byte 完整 artifact 已核 SHA 并保存；中间报告仍为 STARTED，98/123 已记录检查为 true，2,107 行 journal 有 830 intents 和 829 responses，最后是 Mac proof 场景的 `hia_emit` sequence 19 未应答。最终 owner、源码复核和清理继续未知；取消靠近原 60 分钟边界，日志没有独立给出具体触发原因。见 [新原 CI 终态与完整原件指向](HIA_RUNTIME_EE6104_CI_TERMINALS_20261231.json)。

当前对固定 immutable schema 的重复深拷贝候选执行真实差分与预声明微基准，要求完整验证分支、首错顺序、current/retained/C703 catalog 和物理身份检查不变。该候选的结果必须独立取得，不能把局部微基准或私有 30 项资格替换尚未完成的原 audited gate。

新 `ee6104 / 4959` 的 generic run `52969890003` 随后完整 success：exact-head 原 30 个步骤全部成功，all-features 为 3,013 passed / 46 skipped，no-default 为 2,968 passed / 34 skipped；45 次 Python unittest invocation 中 44 次 OK、一次 OK(skipped=1)。push 场景的 prospective-merge 为 skipped，不作通过计。原完整日志逐字保全；这项结果不关闭独立 cancelled 的 audited-native gate。见 [原 generic CI 完整终态](HIA_RUNTIME_EE6104_GENERIC_CI_20261231.json)。Runtime 并发主干随后新增 `22e35749` 的五个 Colab scoped-deployment 文件，未改本轮 Rust/schema/Cargo 与配对输入；本轮仍保留该并发工作，`ee6104` 的原结果不重标为新提交的资格。

审计期间 Runtime 主干推进至 `2bfd1fcc39d8a58b34117bfff0be40978bba4353`；该段增加 15 个研究文件，未改本轮修复的 Rust、配置和构建输入，发布时保留这些变更。

本轮代码已直接发布到两仓 main：Hepta 首批修复 [`7f1074ed48cc3b7b574b9eddf1eb2d3daa2c53ee`](https://github.com/TrillionniumFoundation/Hepta/commit/7f1074ed48cc3b7b574b9eddf1eb2d3daa2c53ee)、后续平台源身份修复 [`0f6d37fe78e9947a436e5eb510207173fd17bf57`](https://github.com/TrillionniumFoundation/Hepta/commit/0f6d37fe78e9947a436e5eb510207173fd17bf57)，以及 Runtime [`f1f6dc47c69861dfed9fa179cc11b73c6a663c3d`](https://github.com/TrillionniumFoundation/hepta-runtime/commit/f1f6dc47c69861dfed9fa179cc11b73c6a663c3d)。自举、Emitter 和三平台同源对照绑定 Hepta `7f1074ed` 与 tree `8a4ebb58d026bdb9dbae12e22b064f96abcdbe7b`；`0f6d37fe` 的源身份修复另有 62 项回归和一次精确提交的实体 Mac consumer 验收，不把前者重标成后者。这些仓库提交也不是当前安装服务已升级的声明。

初始源码清单覆盖 Hepta 6,283 个 tracked files 和 Runtime 11,678 个 tracked files；Hepta 首批修复后为 6,291 个 tracked files。实质复核集中在语言、后端、自举、Agent/Worker、形式化与最终字节验证、平台、现行 CI 及对等性能实验；这不是对每个实验数据行完成逐行证明的声明。

## 1. 总体判断

后续已发布 JSON 描述层修复 [`bc2d9beef63b957dff2ad3ebc0f4997cb814fb85`](https://github.com/TrillionniumFoundation/Hepta/commit/bc2d9beef63b957dff2ad3ebc0f4997cb814fb85)，以及 Runtime 精确配对 [`2c23c7f0e7d4025c74fd4e06e79724c695d49fdc`](https://github.com/TrillionniumFoundation/hepta-runtime/commit/2c23c7f0e7d4025c74fd4e06e79724c695d49fdc)。新 Hepta 提交在真正完整、非 promisor 检出中通过原 14 阶段 M3 开发链；173 个实际 Worker 进程全部在原 45 秒资格与 3 秒清理门槛内完成。原 source-pair checker 对新配对也已通过。该配对的原四模式 CI 后续得到三路 success、JSON MCP 路线 cancelled 的终态；开发链通过不代替它，详见下节。

HIA 是具有独立语义、类型、控制流、效果和资源规则的抽象汇编语言，已有真正直接机器码后端，并且能在明确范围内用 HIA 编写和自举后端。当前整语言、整套工具和 Runtime 还没有完全自闭环。Agent 驱动上下文优化的架构已经有实际接口和验证链；绝对安全、所有程序全面快于 Rust/C++、完整覆盖所有设备均未成立。

### bc2 / 2c 精确配对的验收结果

原 Runtime `2c23c7f0` generic CI 和 Hepta `bc2d9bee` Core-only CI 后续也已完整 success。Runtime exact-head job 原 30/30 步骤成功；两项 nextest 分别记录 all-features 3,013 passed / 46 skipped、no-default 2,968 passed / 34 skipped，45 次 Python unittest invocation 中 44 次 OK、一次 OK(skipped=1)，不把它们相加为独立测试总数或称为全无跳过。prospective-merge 在 push 场景中 skipped。Hepta 原 source 为 61/61、native 为 132/132 步骤成功；native 内 92 次 Python invocation 均 OK、22 个 Rust result group 均 ok，原 cold 11/11 及两组 Emitter caller 均 PASS。原始日志已各完整获取一次并保全；这些终态关闭相应旧精确提交的 gate，不转移到新 `6dceb06a / 89d4996c`，也不覆盖另一项已取消的 JSON MCP。见 [原 CI 完整终态](HIA_ORIGINAL_CI_TERMINAL_2C23_BC2_20261230.json)。

Runtime `2c23c7f0` / Hepta `bc2d9bee` 的 audited-candidate 原 native 路线、完整编译管线路线及汇总 job 已全部 success。原 native MCP/SSH 生命周期 123 项检查通过；完整管线 MCP 准备检查为 6 项，加入同源 HIA linker 的最终对象 consumer 为 9 项，前 6 项包含在后 9 项内，不能相加为 15。两路线各自执行原 cold 11/11 与 selfhost language 1,330/1,330。这里仍是有界 profile：JSON/journal 使用 Python，未部署生产，也不等于整个 Worker 已原生替代。见 [精确配对原 audited CI](HIA_RUNTIME_CURRENT_AUDITED_CI_20261230.json)。

同一配对的 explicit-product 两路线也全部 success；scalar-call 原 MCP 为 12 项，完整管线 MCP 为 6 项、独立对象 consumer 为 9 项。原日志已逐字保存并核摘要；此处两套成功路线的 artifact 仅核了 GitHub 元数据，不能写成完整大包已下载验证。见 [原 product CI](HIA_RUNTIME_PRODUCT_CI_20261230.json)。

另一项 current-module 四路线 CI 的 generation、generation_core 和 module_core 已 success；三组件 JSON 路线仍为 HOLD。其 step 51 已在原 CI 中完成 73 个 Worker 进程和 19 项检查，逐个核验原 45 秒资格与 3 秒清理门槛。此前失败的完整对象 encoding 请求在本次 35.209150 秒观察到退出 0，清理 0.001788 秒；这闭合了该精确提交在此步骤上的原超时问题。

后续 step 53 的实际 Rust MCP/SSH 在 job 结束时被取消。原 151,254,133-byte artifact 已完整下载核验 SHA-256 并保全。合法中间报告为 STARTED，22 项已完成检查为 true，28 份已保留 owner 均已正常终止；word 与完整对象生成、encoding、controller restart 和 fresh-worker replay 已完成。逐条 journal 有 147 个 intent、146 个 response，最后第 147 个 `hia_read` 无响应；最终清理、最后 owner 状态和结束后的源身份仍未确认。job 60 分钟上限与取消时点相符，但原日志不能独立确定实际触发原因。step 57 仍失败，不能把前三路或另一工作流的成功合并成该路线 PASS。见 [四路线原终态](HIA_RUNTIME_FOUR_LANE_CI_20261230.json) 与 [完整取消产物核验](HIA_RUNTIME_JSON_CANCELLED_20261230.json)。

原 journal 中 102 次 `hia_read` 的总观测耗时约 785.764 秒；该计时包含两侧源码库存检查与实际 MCP 调用，不能直接当作 Python CPU 或机器码运行时间。当前继续定位 Worker 初始化、重复源码捕获与 SSH 所有权监督成本，保持全部原请求、上下文和清理门槛。

Hepta `0f6d37fe` 的 Core-only source 与 native job 后续均已完整 success（61 和 132 个步骤）；`bc2d9bee` 的 formal/final-machine-bytes 六个 job 全部 success，三个 Linux 平台 job success。`bc2d9bee` Mac CI 后续为 cancelled；其实际执行与取消原因尚未据此成立。独立物理 Mac/Android 资格仍按各自精确版本保留。下文包含此前按时间保留的历史快照。

### 重复捕获修复与原始成本定位

捕获修复已发布为 Hepta [`6dceb06af486c69b7703d46ae6c75bce6792ef5f`](https://github.com/TrillionniumFoundation/Hepta/commit/6dceb06af486c69b7703d46ae6c75bce6792ef5f)，新 Runtime 配对为 [`89d4996c01cbdeabc8ba0b9fc84b53517b792712`](https://github.com/TrillionniumFoundation/hepta-runtime/commit/89d4996c01cbdeabc8ba0b9fc84b53517b792712)。默认 Worker 摘要经实际新源码发现，已由 `3fc5deb0` 变为 `5a66d873`；backend 与 12-tool catalog 不变。原 source-pair checker 在完整、干净、非 promisor 的 6,330-file 新 Hepta 检出中通过，使用的是原 Runtime checker 十文件依赖包和候选 pair；它不冒充一次完整 Runtime 构建。新精确配对的原四路线 CI 已触发，原生/MCP 资格仍独立取得。

继续合入的 generation 捕获修复，只复用同次基础捕获已返回的不可变快照；新增文件仍真实读取，末尾所有文件完整字节和 metadata 的重新读取比较保留。真实 1,198 文件的两版 source-map 及有序物理快照完全相同，读取由 4,792 次降为 3,594 次。新增 13 项回归在旧函数上有 5 项失败，候选及原边界 38 项通过；集成后五个原模块共 133 项全部通过，无跳过。后两组重叠，不能相加。原契约仍有 2,198 个相同成员，只更新生产函数和测试的两项摘要。详见 [修复与复现](HIA_GENERATION_CAPTURE_REPAIR_20261230.md)。

这次只是减少一遍重复捕获，尚未测得整个请求的净收益，也没有把旧精确提交的原生/MCP 资格转移给新代码。原 `bc2` 单次只读安装发现 cProfile 记录 47,570 次完整 `_read`；JSON Producer 构造累计占 70.8065%，包含嵌套读取，不能把累计时间相加。可消除的初始 generator 为 3,594 次、0.138731395 秒；必须保留的末尾复核为 3,594 次、0.130207959 秒。这是原 instrumented run 的 caller 成本，不是补丁加速量；正确摘要明确更正首次私有摘要中倒置的 caller 标签，原 profile 保持不变。见 [原始发现剖析](HIA_JSON_DISCOVERY_PROFILE_20261230.json)。

原取消 MCP 的协议与 journal 又按完整参数逐项对齐：前两段 121 个逻辑调用全部对应；第一命名空间 62 个新读取页中位耗时 9.800731 秒，27 个同参数重放中位 1.996661 秒，后者回复逐字等同。新命名空间再次请求仍约 9.7–9.9 秒。这些是含客户端源码检查和传输的墙钟观察；未保留的第三段完整 protocol、最后 owner 和最终清理继续列为未知，不据此重构。见 [读取与 RPC 成本](HIA_RUNTIME_JSON_READ_COST_20261230.json)。

reader 候选的额外静态映射也已完成：81 个函数全部定位，290 个 E8、82 个目标和 288 个源码调用顺序对应；调用重定位按目标归一化后，仅 f14 机器函数体不同，其余 80 个相同。f14 栈帧由 6,224 降为 5,808 字节，排除了“候选栈帧更大”这一解释，但静态指令数不能解释已观察到的 8/8 轮负性能。该候选继续保留为拒绝采用的研究结果。见 [完整静态映射](HIA_RECORDS_READER_STATIC_MAPPING_20261230.json)。

### 完整读取剖析与取消位置更正

对旧精确 `bc2` 安装又完成一次新状态诊断：先用原 stock `hia_describe` 初始化一个全新状态，再仅对该状态新发布的 manifest 执行一次 cProfile 包装的 `hia_read`。两次 owner 均保持原 45 秒执行/3 秒清理，正常退出并确认 ECHILD，无残留；6,305-file 源身份及旧安装原件前后相同。本次完整读回 29,356 bytes，artifact SHA 匹配且无后续 cursor。它使用独立诊断 launcher，不是原 MCP/SSH 资格；未重放旧请求，也没有执行生成程序。

这次 profile 的 `_hia_read` 本体累计 0.001014500 秒；Producer 构造 2.285370160 秒，四次 `installation_manifest` 共 1.850043258 秒，`_profiles` 为 0.529207315 秒（包含一次 0.419307478 秒的 Producer description）。实际顶层 description 为五次、selection check 为十三次、完整 `_read` 为 82,109 次。scope generator 累计时间包括进入、构造与退出，不能全部算作退出；各累计范围相互嵌套，也不能相加。此观察进一步说明小资源读取的主要成本在接纳与身份检查，而不是本次 artifact 取数。cProfile、源码预读缓存、主机和 Python 版本不同，不能把这些绝对时间替换原 CI 的延迟，或称为候选收益。见 [完整新状态读取剖析](HIA_JSON_FRESH_READ_PROFILE_20261230.json)。

原取消 CI 的追加逐项核对更正了中断位置：sequence 143 已完整读完 39,642-byte encoding evidence；144 完整读完 14,662-byte Core evidence；145、146 分别读完 12,092-byte candidate 和原 source。四次完整 SHA 均相等、next_cursor 均为 null。147 的未响应请求精确对应 sequence 136 发布的 import diagnostics，位置为原 `native_json_observations()` 的 diagnostics 读取。后面仍需 admission evidence、三组件绑定、七项 fresh-context 拒绝控制、管理员字段注入拒绝、完整源身份与 owner/SSH 清理，不能称为只差一页。原 60 分钟 job 在 MCP 开始前已使用 2,243 秒，名义剩余 1,357 秒；记录与这一上限相符，实际取消触发原因仍未从现有日志独立确定。见 [追加更正与原剩余动作](HIA_JSON_MCP_PHASE_CORRECTION_20261230.json)。旧记录和未知 owner 状态均保留。

### 新捕获修复的原 M3 资格与元数据计算优化

精确 Hepta `6dceb06af486c69b7703d46ae6c75bce6792ef5f` 的新完整检出已通过原 14 阶段 M3 开发资格链。原 driver 未改，完整 Git fsck 通过；执行前后全部 6,330 个 tracked 文件的字节、Git owner execute 位和物理身份均匹配。普通、Core、JSON 三条路径分别有 49、51、73 个实际 Worker owner，共 173 个，全部在原 45 秒资格与 3 秒清理门槛内完成并确认 ECHILD、leader 回收、无残留子进程。三个预设中断发布仍按原规则 HOLD；cold 原 180 秒上限保留。完整原件归档 356,946,554 bytes，SHA-256 `cb1c2d4aab77842bc14b4a7f272f84d883eb8fd9ab3810f237d9ad3055cd7e22`，14,319 个成员逐项核验并持久保全。见 [新精确 M3 原始观察](HIA_M3_6DCEB06A_OBSERVATION_20261230.json)。

这项新资格关闭了捕获修复的本地 M3 开发 gate。随后该精确配对的独立 Rust MCP/SSH 阶段也完成，见下节；两者均不能代替当前四路线 CI、默认原生 Worker 或全语言自举。Worker 正例产出完整编译器对象，但没有执行其入口 `f0`；cold 自举的实际执行有独立记录。新 Runtime `89d4996c` 继续精确绑定这一个 `6dceb06a` 源版本，资格结果不随之后的主干变化漂移。

### 89d / 6d 的原 Rust MCP/SSH 开发阶段完成

在新的完整、无 filter/promisor/alternates 的 Runtime 检出中，原 locked/all-features Rust 构建成功，实际 executable 为 550,710,384 bytes，SHA-256 `a5d67c9fc4f53ff2b274e60df9161f2e847cffcddf3f802fbb0bb8b1c78d18b3`。原 source-pair checker 连同实际默认 Worker 发现通过，之后原 JSON MCP/SSH 观察器在独立 `private-local-ssh-v1` 开发环境单次完成，**原 30/30 检查全部通过**。原持久任务为 succeeded / exit 0，输出完整、终态确认，没有 timeout。

原报告有 **155 条 ToolClient 记录：140 completed、15 expected rejected**。35 条 retained owner 观察对应 **33 个唯一 owner ID、30 个唯一 request SHA-256**；两个 controller-restart 复用观察没有被算作新进程。原终态 inventory 90 项与 fresh final 32 项无交集，并集 122 项全部正常终止并确认清理；该数字只描述两个实际观察集合。三个 transport 会话均退出 0，请求与响应 ID 对应。12 个本地发现/拒绝 owner 保留原 45 秒执行、3 秒清理：1 个安装发现 exit 0，11 个负向控制按预期 exit 2 / QUALIFICATION_FAILED，全部无超时和残留。

原 Worker 120 秒、RPC 180 秒、context 600,000 毫秒和 native 10,000 毫秒不变。两组七项拒绝实际使用的 context 分别耗时 97.349764706 / 103.227080340 秒，未续期。本次没有触发外层中断或强杀，driver 回收、私有 SSH 清理和临时凭据删除均确认；实际 v4 仍保留一次 SIGINT 后等待、强杀转 HOLD 的后备分支，不能描述为没有该分支。观察器耗时 559.040718362 秒只是本次资格记录，不作为补丁前后性能对照。

执行前后 Runtime 的 11,706 个 tracked files、Hepta 的 6,330 个 tracked files，以及原 sealed M3 的 7,408 个条目均保持字节与物理身份一致；六项 M3 原输入的实际 custody 未被同字节副本替代。原完整报告为 31,374,729 bytes，SHA-256 `4bcc0b8ce1d8d46b0c0947f485fe6869d78f58b617af9e9b17452065d81cd4e6`。含实际 executable 的完整原件包与排除 executable、加入控制记录的小包分别保全。小包 15,145,931 bytes，SHA-256 `79457c97ff5e59fc39242829bd1b717aada98b8e53a9f0dbb806a771280ea00c`，共有 5,384 个 tar 条目、5,204 个普通文件；归档解包不恢复原物理 custody。

独立审查直接读取原报告、owner、终态、transport 和 source snapshots，并重新哈希实际 executable，31 项证据一致性核对全部通过；这 31 项不能增加或替代原 30 项资格检查。完整公开记录见 [MCP 开发阶段](HIA_RUNTIME_89D_6D_MCP_DEVELOPMENT_20261230.json) 与 [独立只读复核](HIA_RUNTIME_89D_6D_MCP_INDEPENDENT_REVIEW_20261230.json)。本结果仅绑定 `89d / 6d`，不重标旧取消 CI，不冒充 60 分钟 GitHub whole-job 或 CI interruption-selection adapter，不继承给 helper 后续提交，也不构成生产部署。

### 保持元数据语义的 helper 优化

原完整新状态读取 profile 中，`_identity` 被调用 410,545 次。随后集成的修复只把同序八字段的 generator/getattr 构造改为直接元组，并明确保留 PEP 479 对 `StopIteration` 的 RuntimeError 转换、原异常 cause/context 以及首错后的停止访问。裸元组候选的异常变化先被发现并拒绝，相关失败保留。除 `_identity` 外模块 AST 不变，`_read` 原文不变，没有减少物理读取、改变权限、增加跨请求缓存或放宽期限。

候选的五项差分测试覆盖真实与构造 stat 对象、145 个异常观察和成功返回对象身份；原实现和候选各自 15 项实际文件拒绝控制通过，两侧均为 345 次 `_read`、1,705 次 `_identity`。集成后的五个原模块加两项永久异常回归，共 **135 tests / 23.122 秒 / OK，零跳过**。2,198 个源码契约成员集合完全保留，仅本次生产与测试两个成员摘要变化；该次 `0fa2a553` 集成的契约 SHA-256 为 `b00d37d3a0fafe77efd137e41278b3f178a6ff6f91144d59663520800b1182a4`。

预声明的本地微基准保留全部八个 AB/BA 配对、16 批和 320 万次 helper 调用。原/候选 CPU 中位数分别为 1,270.65003 和 269.7985225 ns/调用，配对候选/原比值中位数 0.261105188，8/8 配对更低，但单组比值范围为 0.115590740–0.620806453。该结果仅对应共享容器 CPython 3.12.16 的纯 helper 计算，不能外推 CPython 3.14.4 的整个 Worker、CI 时间或生产净收益。此次 helper 新补丁尚无独立原生/MCP 资格，前述 `6dceb06a` PASS 不迁移给它。完整计划、全部原始计时行和集成记录见 [元数据 helper 修复](HIA_IDENTITY_HELPER_REPAIR_20261230.json)。

### 原 CI 的新增终态与异常回归接入

2026-12-31 10:06:01–02 UTC 的原 API 快照确认，Hepta `6dceb06a` 的 source job `163894959149` 已 success，61/61 步骤全部完成。原日志的 45 次 unittest invocation 均为 OK，其中原 source/reference controls 为 894 tests / 978.636 秒；另一个原步骤完整执行了此次新增的 13 项 `GenerationSourceCaptureTests`，全部通过。它们来自原 CPython 3.14.10 GitHub job，不合并为去重测试总数。该快照中 6d native、Runtime 89d generic 与四路线仍在执行，没有提前记为通过。见 [捕获修复的原 source CI](HIA_SOURCE_CAPTURE_CI_20261230.json)。

2026-12-31 10:43:33–34 UTC 的新快照确认，Runtime `89d / 6d` 原四路线 workflow `52938665721` 已整体 success，四个 job 全部成功。JSON job `163899074546` 的原普通 Worker 为 19 项检查、73 个进程；实际 Rust MCP/SSH 原阶段 **29/29 检查全部 true**，步骤 51、53、57、58 全部 success，原 outcome 为 qualified=true。这是该精确配对原 GitHub whole-job 的新完成证据，独立于前述私有开发环境 30 项阶段；两个计数不能互换，也不追溯更改旧 `2c / bc2` 取消结果。

同一新快照中 explicit-product 两路都已 success，audited complete-pipeline job 已 success；audited native、generic exact-head 与 Hepta native 仍在执行。新七份终态日志已逐字获取一次、核摘要并保全；各矩阵 skipped 步骤和 push 场景 skipped prospective-merge 均未记为已执行检查。JSON artifact 的 152,307,593-byte 目录元数据已取得，但这份观察没有下载或独立核验该大包，不把 upstream digest 冒充下载后的本地核验。见 [新四路线与产品 CI 原终态](HIA_RUNTIME_89D_CI_TERMINAL_20261230.json)。

随后发现 `0fa2a553` 两项异常回归的 CI 接入遗漏：原 workflow 显式选择 `SelfhostBuildSourceTests`，当时新建的 `SelfhostIdentityExceptionTests` 不在这个选择器内。原 unittest loader 实读只选到 9 项，确实没有两项新回归。现把这两项方法并入原已选类，保留全部 11 项方法 AST 和其余测试模块 AST；原 workflow 的字节、选择器与门槛不变，正式 `_identity` 代码也不变。

随后实际用原 `tools/run_hia_unittest_gate.py` 和原选择器运行，**11 tests / 0.361 秒 / OK，零跳过**，原 9 项与新增 2 项全部被执行。完整源码契约仍为相同的 2,198 个成员，仅测试文件这一项摘要更新，契约 SHA-256 为 `3f7b347a2e5cd627c8d400f594eaa7790cf9753459a4de145d57854bfa585f81`。这关闭了“本地跑过但原 CI 未选择”的接入缺口；原 135 项日志保留其当时的源码和类名，二者不能相加为独立测试总数，也不把这次本地原选择器执行称为新 GitHub/M3/MCP 通过。见 [异常回归接入证据](HIA_IDENTITY_CI_SELECTION_REPAIR_20261230.json)。

## 2. 独立语言与直接后端

HIA Core 描述闭合的带类型 SSA、块参数、控制流、调用签名、效果、所有权与借用。汇编文本经解析和完整 Core 检查后进入机器码后端。Python 宿主不意味着把用户 HIA 程序翻译成 Python 执行。独立性由语言语义和执行路径确定，不由编译器自身是否已经全部用 HIA 编写确定。

已有 canonical `hia-asm.v1`、确定性便利语法 `hia-asm.v2`，以及 primitive Core v9 的 64 位 word memory、明确大小端操作。主要实现见 `hepta/hia_agent_assembly.py`、`hepta/hia_program.py`、`hepta/hia_program_native.py` 和 `docs/HIA_LANGUAGE_REGISTRY.md`。

主要直接对象输出不经 LLVM/C/Rust 再编译，也不用外部 assembler 重新编码指令。shared library 仍使用明确的 linker、加载器与 ABI。本轮真实 MCP `emit` 报告 `codegen_backend=hia-direct`、`external_assembler_used=false`、`llvm_codegen_used=false`、`linker_used=true`。直接编码不等于消除全部工具链与系统信任。

基准 Core-only 扫描通过全部 497 个 `.hepta` 源，另扫描 2,613 个 Python 源和 330 个 `hepta` 包模块。计数刻画依赖面，不能换算成语言完成度百分比。

## 3. 自举实测与闭环边界

本轮在完整、非 promisor 的干净基准检出中执行既有冷启动，保持原 180 秒外层预算：

- 工作区首次运行在 181.401 秒 TIMEOUT。主要三代产物已形成，但完整外层资格未完成，该次保留为失败。
- 实际 Linux x86_64 主机、Python 3.14.4 和已观察 GNU ld 上，同一基准得到 `COLD_SELFHOST_REPLAY_PASS`：外层 11/11、嵌套 5,157/5,157 检查通过，外层耗时 64.097253330 秒。
- `B1 == B2 == B3`，共同摘要前缀 `b795b6c7`。
- 修改 HIA 编译器源码后，`M1 != M2`、`M2 == M3`、`M3 != B3`；M1 前缀 `9dd1c61d`，M2/M3 前缀 `3a4d38c1`。
- 没有增加超时、删除检查或把部分阶段改称完成。完整身份见 [HIA_BACKEND_AUDIT_20261230.json](HIA_BACKEND_AUDIT_20261230.json)。

这证明已有后端实际编译自身，并能对源码修改形成新固定点；不等于编译器形式化正确性。`whole_HIA_language_self_hosted=false` 和 `compiler_correctness_formally_proved=false` 仍是真实状态。

classic 单映像受 128 函数、1,536 块、8,192 操作等边界约束；模块化路径已能把更大编译器拆成多个真实组件。这里是单映像/模块限制，不是全语言总上限。应继续模块化闭环。

本轮修复的 Native Core Emitter 将 7 个控制方法迁到实际 HIA continuation，仍使用 18 类宿主对象原语、Code 对象和 ELF 包装。它与 468,872-byte 自宿主 HIA 编译器是不同路径：后者在明确 v8/v9 范围内由 HIA 解析、检查和发码，后续独立 CLI 可无 Python 执行。不能把前者描述成整个 Core 完全无 Python。

整套工具链还需覆盖前端、verifier、模块/链接、协议、Agent 控制、存储、安装、Worker 生命周期及 Runtime 默认路由。当前 Runtime 138 个声明 handler 中，39 个已登记原生路由（38 direct owners、1 packed owner），99 个尚未登记，公开合格默认路由计数为 0。 Runtime 的原 current coverage checker 又实际读取了当前源与冻结登记集合：普通模式 exit 0，要求完整登记的模式按原条件 exit 2，两个 JSON 观察逐字相同。冻结 migration/catalog 仍是 136/39/97；当前源码新增的 `hia_slot_status`、`process_retire_unobserved` 使全声明变为 138/39/99。原 README 的“current”分母与过时 target commit 已定位，文档修复只澄清这些集合，保留生成块和所有旧资格字段。部分未登记项已有候选源码与测试，不能说完全没写，也不能仅改登记数字宣布完成。

标准 provider 仍运行选定 `python_executable -m hepta.hia_agent_worker`。若干 M3/原生对象 profile 仍为 compile-only，明确拒绝 evaluate/adopt/rollback/slot。组件存在与默认生产调用链完全原生需要分别验证。

## 4. Agent 接入与上下文优化

源 catalog 已声明 describe、artifact、read、context、inspect、candidate、verify、emit、evaluate、adopt、rollback、slot_status 共 12 个工具。Agent 应先发现精确语言、目标、profile 和证明域；不必依靠训练记忆猜测 HIA。

建议继续现有接口，保持以下关系：

```mermaid
flowchart TD
    A["Agent：目标、工作负载、候选方案"] --> B["可移植 Core 与显式机器计划"]
    B --> C["确定性检查、降低与直接编码"]
    C --> D["独立行为与最终机器字节验证"]
    D --> E["测量结果与完整成本"]
    E --> F{"达到接纳条件？"}
    F -->|是| G["绑定版本采用；保留回滚与在途调用"]
    F -->|否| A
```

改变算法的候选应重新检查完整 Core，并验证所需的返回、trap、效果与资源关系。保持 Core 的优化则通过显式 machine plan 选择布局、寄存器、立即数或帧；后端验证计划并确定性编码，再独立验证实际产物。上下文目标不能改变原本算术、权限或 ABI 语义。

已有 machine plan v1–v5 覆盖部分布局、块顺序、对齐、选择指令、受限寄存器分配和栈槽压缩；它还不是通用自动内联、向量化或全程序优化器。Agent 可替代启发式优化搜索，但语义检查与最终字节验证仍必须保留。

动态优化还需满足摊销条件：预计执行次数乘以每次成本降低，必须覆盖模型调用、构建、验证、测量和部署成本。缓存键应绑定源码、CPU、OS/ABI、profile、工作负载和证明身份。失败或更慢候选同样计入成本；未知模型外部成本记录为 unknown，不能填零。无需每次函数调用都重新请求模型。

### 本轮实际 MCP 调用

安装中的 operator-pinned 服务实际完成 `describe → artifact/context → candidate → verify(Core) → emit → verify(final ELF) → evaluate`。canonical v1 的 u8 identity 函数对 23、0、255 三个输入的原生返回全部正确，进程完整结束并确认终止。

生成 shared ELF 为 13,712 bytes，SHA-256 为 `9e71f66e16e4f1648d33a992a86fb4f881681d709022ec23fc1659bdcaee79f3`。Core admission、encoding check、独立 Safe Core 最终字节 lowering refinement 分别在其明确范围内 proved；假设与未证明义务见 [HIA_LIVE_MCP_OBSERVATION_20261230.json](HIA_LIVE_MCP_OBSERVATION_20261230.json)。

基线和候选有意使用同一产物，结果 unchanged，未 adopt；该实验验证管线和行为，不证明速度优势，也未切换生产槽位。

本会话 callable schema 仍只有 11 个 HIA 工具，缺 hia_slot_status，candidate enum 只暴露 v1/core-json。补查实际已部署 native tools/list 后确认服务返回 12 个 HIA 工具，含 slot_status、全部五种 candidate 格式、explicit_scalar_leaf 和 observation_key；现有严格导出验证器通过。Worker catalog 的七页、451,950 bytes 与当前源码逐字一致。又通过原生 MCP 发起一次全新审计名称的只读 slot_status，原始 Worker succeeded/exit 0，返回 present=false、generation/epoch 为 0、无 active artifact/context、无在途 lease；没有 adopt、rollback 或创建槽位。

四个已检查运行中的 tunnel profile 都指向同一已观察 native listener，没有配置 stdio facade；但当前 app 到具体入口的绑定、控制面转发的完整 tools/list 尚未采集。因此已确定的是 native catalog 与当前会话曝光不一致，具体下游组件仍为 UNDETERMINED，不能断言一定是客户端缓存。当前管理工具没有 catalog 刷新入口；没有修改权限、重启服务、改 source pair 或添加工具别名。客户端版本配对仍为 HOLD，见 [HIA_TOOL_PROJECTION_OBSERVATION_20261230.json](HIA_TOOL_PROJECTION_OBSERVATION_20261230.json)。这些观察也不把当前 catalog 相同推断成已部署二进制就是最新源码提交。

随后还实际提交了显式 v5 机器计划：将 identity 的 value 置于 r8，使用受检的栈槽省略和明确布局选择。Core 保持不变，机器文本从 148 bytes 降到 134 bytes，函数帧从 80 bytes 降到 64 bytes；最终 shared ELF 都为 13,712 bytes。因此预先声明的 artifact_bytes 目标结果仍为 unchanged，未采用，不能把局部缩小写成整体提速或净收益。计划保持检查与独立最终 ELF refinement 都在各自范围内 proved，三组实际输入均正确。

第一次评价引用其他上下文的旧基线，服务以 E_HIA_RECEIPT_BINDING 拒绝。随后在当前上下文重新生成 canonical 基线（字节与旧基线相同），才完成合法配对评价；原拒绝记录保留。完整计划、产物摘要、证明范围与评价见 [HIA_AGENT_PLAN_OBSERVATION_20261230.json](HIA_AGENT_PLAN_OBSERVATION_20261230.json)。

### 原 Runtime MCP/SSH CI 终态

原 Runtime `f1f6dc47` / Hepta `e8e4620c` 的 audited-candidate CI 已完成两个独立 runner 路线及汇总门槛，三个 job 均 success。native 路线原报告 123 项检查全部通过，包含实际 stdio MCP、loopback OpenSSH、native image、采用/回滚/在途 lease 和重启重放。complete-pipeline 路线又分别通过 6 项 MCP 检查和 9 项独立对象消费者检查，实际 MCP 对象由同源 HIA 静态链接器处理并得到三组原生结果。两份完整 artifact 的大小、SHA-256、选定成员 CRC/摘要、源提交和原日志已核验并持久保存，见 [HIA_RUNTIME_AUDITED_CI_OBSERVATION_20261230.json](HIA_RUNTIME_AUDITED_CI_OBSERVATION_20261230.json)。

两个路线中按 matrix 排除的步骤仍记录 skipped，由第三个 job 验收两条原路线共同成功。该资格保留明确边界：Worker JSON/journal 仍由 Python 承担；complete-pipeline 对象执行由独立、显式的 fixture consumer 授权，原报告不声明该完整路径的 machine refinement；没有部署生产，也没有把旧 `f1/e8` 成功转移给新 `2c23/bc2`，或覆盖另一项原三组件 JSON 45 秒超时。ARM64 跨目标对象及证明不替代物理 Mac/Android CPU 的独立执行资格。

## 5. 形式化安全及与 Rust 的比较

详细实现、精确 CI 和本轮 102 项严格 gate 见 [HIA_VERIFIER_AUDIT_20261230.md](HIA_VERIFIER_AUDIT_20261230.md)。需要分别建立 Core 接纳、优化行为关系、最终机器字节实现、实际加载执行四项保证，不能用其中一个代替其余。

已有 Lean 模型证明、有限域 SMT 行为验证、独立 x86/ELF 语义及部分 Linux 实际加载字节绑定。最终字节 verifier 另行建模给定机器输入，并用篡改、错误优化、伪造 receipt 和 loader 条件作负向控制；它比仅重跑同一 emitter 比较哈希提供更独立的证据。

但 `whole_language_soundness_proved=false` 仍是真实状态。Safe Core 有块数、操作数、ABI 参数、借用区间、机器文本等界限；当前 Agent 最终 ELF 域更窄。Python 模型、Z3、ISA 模型、调用方、加载器及硬件前提仍属于信任基础。

Core 优化验证保持第一个具体 trap code；现有 native ABI 的机器证明观察返回/非返回 abort 及调用者内存效果，不保持全部细分 trap code。要求跨后端完整诊断一致时，需要版本化 trap ABI 并同步实际调用者、后端与证明。

对明确规格，HIA 可证明普通 Rust 借用检查并不直接证明的具体性质，例如所有已接纳输入的函数返回规格、精确内存效果或受限域终止。这不等于 HIA 整体已比 Rust 安全。比较需要对齐 unsafe/FFI、并发、目标及系统环境。RustBelt、CompCert、seL4 都明确各自证明范围与外部假设，配套 verifier 报告列有一手来源。

证明正确性也不自动保证最优速度；只有证明相应检查在给定语义和调用前提下冗余，才能安全删除它们。

## 6. 性能：对等实验并未支持全面领先

直接 emitter 与显式 machine plan 提供可观察、可修改的优化接口，不推出所有程序都严格快于 Rust/C++。简单程序可以由不同系统生成同样的最优指令。

[保留的 matched reader 实验](../../experiments/hia_records_matched/README.md) 使用相同新算法、语义和工作流；Rust/C++ 保留 O3、native CPU tuning、LTO 与静态链接。

| 对比 | 首轮 | 复测 |
| --- | ---: | ---: |
| 新 reader 相对旧 HIA 工作流转换耗时降低 | 34.30% | 36.05% |
| 新 HIA 工作流相对 Rust 耗时增加 | 16.27% | 11.78% |
| 新 HIA 工作流相对 C++ 耗时增加 | 21.57% | 18.20% |

以上为每轮 24 passes 的 paired wall ratio 中位数，不能与 marginal median 混算。原记录保留 132,480 次子调用与 17,856 次 workspace conversion；主差距集中在 reader CPU，部分 packer/writer 优势没有消除完整流程差距。这是具体 Linux x86_64 历史实验，本轮未伪称重新运行全部测量，也不能外推所有程序和设备。

优化应优先处理实际 reader 热段、访存、寄存器和调用开销，用独立验证保护支持域内的改写；在相同算法、安全语义和强基线下报告延迟、吞吐、大小、内存、能耗与摊销，保留失败及更慢样本。

### 本轮实际 reader 候选：功能通过，性能未通过

针对保留的 matched reader，实际构造了一个只合并 `opcode_end / f14` 中三组同前缀 probe 的候选。原历史 compiler 和 reader 均先按冻结源码重建到原 SHA；其余 80 个 Core 函数及顶层字段保持完全相同，两个程序均通过原 verifier 与 assembly round trip。全部 20,051 个原输入、40,102 次原生调用通过，四组历史 transcript、三个实际大文件的七个 reader 请求及完整输出逐字相同。

预先固定的八轮 AB/BA 配对保留全部 112 条计时记录，没有追加样本或删除不利结果。候选 ELF 缩小 546 bytes、Core 减少 20 个操作和两个块，但八轮 CPU 和 wall time 均增加：每轮七请求 CPU 差值中位数 +484 µs，配对相对增量中位数 +3.788%；wall 差值中位数 +470,483 ns。独立复核重算了全部原控制流和计时 CSV。该候选不进入生产优化；这不是重新执行完整 62-source、多语言 benchmark，也没有闭合 Rust/C++ CPU 差距。

新增 [hia_records_probe](../../experiments/hia_records_probe/README.md) 保留候选、固定方案、完整 CSV、源码与原始证据身份，以及可单独执行的复现入口。可移植包装经过语法、22 个原阶段函数 AST 一致性和离线 CSV 检查，尚未作为另一次 native 资格执行；实际原 runner 和原记录独立保全。负结果的机器级原因仍未建立，静态指令更少不能代替动态测量。

## 7. 跨平台和手机

| 路线 | 已有能力 | 当前边界 |
| --- | --- | --- |
| Linux x86_64 hosted direct | primitive Core v1–v9、直接对象/shared 输出 | Python 宿主、目标 ABI 和验证域限制 |
| Linux x86_64 selfhost | HIA 编译器、v8/v9 有界路径及模块组件 | 工具链整体仍含 hosted orchestration |
| Linux AArch64 direct | 直接对象路线及声明的 v1–v9 支持 | 不等于 Mac/Android ABI 或完整产品 |
| macOS ARM64 hosted scalar | Mach-O scalar producer、实际平台 observer | 公开范围为受限 v8 scalar |
| Android ARM64 hosted scalar | ELF scalar producer、设备 observer 和映射检查 | 受限 scalar；不等于 JNI/APK、App 操作或 NPU |
| Windows | 尚无同等级合格默认路线 | PE/COFF、Win64 ABI、loader 和测试闭环需完成 |
| iOS | 本轮未取得同等级实际执行与交付资格 | 不能从 macOS ARM64 的 Mach-O 标量结果推导 iOS SDK、加载、权限与应用交付已完成 |

Mac/Android 公开 scalar profile 限单函数、单块、0–6 个 u8/u32/u64 参数、一个返回、至多 64 个支持操作和无通用 effects。更广 ARM64 原生组件研究已存在，但不能当成公开路线全部合格。

一套源码应指共同 Core/模块语义加明确 target profile 和平台能力适配；不是同一机器二进制跨 x86、ARM、ELF、Mach-O、PE。手机 CPU 能执行 HIA 不代表已经实现 Hexagon NPU/GPU、Android 生命周期、权限、App 操作或 foundation model。

本轮已在连接实际 Android 16 ARM64 设备的开发主机复现源身份 blocker：检查器错误要求所有 tracked 文件为 mode 100644，而仓库有合法 100755 脚本。修复按 Git owner execute 位生成模式，保留完整清单、字节、符号链接和最终 tree 检查。新增七项独立 Git oracle 回归，严格 Android 源 gate 共 20 项通过。最终物理设备结果见配套执行记录；源 gate 本身不代表手机资格已通过。

物理 Mac 上又分别执行了原基准与最终 `7f1074ed` 的原有资格器：两轮均为 11 个程序、868 个用例 PASS，fixture map 一致，最终 11 个标量对象与基准字节完全相同。最终轮源码前后保持 6,291 个 tracked files、相同提交和 tree，工作树干净；对象、最终 Mach-O 与实际加载的函数文本相符，指定整数 ABI 和完整函数范围的 RX、不可写映射检查通过。原 180 秒上限未改变。4.102819 秒和 12.879451 秒是两轮资格流程的耗时，不是性能比较。见 [Mac 基准观察](HIA_MACOS_BASELINE_OBSERVATION_20261230.json) 与 [Mac 最终观察](HIA_MACOS_FINAL_OBSERVATION_20261230.json)。这些事实不扩张 scalar profile，也不证明全部 ARM64 ISA、FP/SIMD、整 ABI 或完整发布闭环。

Linux x86_64 同源 scalar 原 CI job 亦已 success：11 程序、868 用例，原 qualifier 与 native observer 都 exit 0，完整 Git 源身份在运行前后相同。原 artifact 的 22 个 fixtures 逐项重算匹配，canonical fixture map 摘要 `7daf9dff3dfe8728d45de51a3f2c89cf018c959606ebf46096a909ea25071e16` 与 Mac、Android 完全一致。原 180 秒上限保留；2.910171 秒是资格流程耗时。原 artifact、52 个文件及完整 job log 已持久保全，见 [HIA_LINUX_FINAL_OBSERVATION_20261230.json](HIA_LINUX_FINAL_OBSERVATION_20261230.json)。这完成三平台同源 scalar 功能交叉核对，不代表通用跨平台应用、完整发布或性能领先。

## 8. 语法升级方向

保持语义稳定，优先完成组合、发现与诊断：

- v1 保持 canonical interchange，v2 便利语法确定性展开并保留 source map。
- 模块 import/export、命名空间、签名、effects、返回借用、ABI 的 schema、检查器、原生前端和示例同步升级。
- owner/borrow/move/drop 展开与错误应可检查，避免模糊自动推断隐藏未完成的生命周期。
- Core 与 machine plan 分离；目标对齐、寄存器、布局、ABI 由目标 profile 管理。
- loop invariant、函数规格、结构化 trap 等新语法必须同时有真实验证语义和消费者 gate。
- 发布精确版本、可运行示例、拒绝示例、支持矩阵和安装身份，供 Agent 先发现再调用。

## 9. 本轮工程修复与后续验收

### 三组件 JSON Worker 超时与描述层修复

Runtime `f1f6dc47` 配对 Hepta `e8e4620c` 的原 CI 失败已从完整 artifact 核实：`generation_core_json-worker/worker-037` 在完整当前 v9 编译器对象的 `hia_verify / encoding_check` 超过原 45 秒资格门槛，owner 记录 `QUALIFICATION_TIMEOUT`、returncode -9；原 3 秒清理门槛内已完成 ECHILD 和 leader 回收，没有残留子进程或清理错误。进程留下的 629,272-byte 对象与前一个成功 emit 的对象相同，但整个验证请求没有完成。第 57 步是在保留第 51 步的失败，不是另一项独立故障。完整 archive 的大小、SHA-256、原 owner、请求、日志和各阶段记录均已保全。

源码定位到 JSON `description()` 通过嵌套 `identity()` 重复进行三轮子选择检查。现改为在完整 JSON 入口、出口检查之间组装分离的 module/Core/JSON 身份字段，并要求原始 Core、module 子选择对象身份一致。公开 `identity()` 的检查路线、base selection 检查、源码与包内容、原文件身份、元数据封印和实际 owner 检查继续保留；没有跨请求缓存，也没有修改 45/3 秒限额。

新增 5 项测试在原实现上产生 11 个有效失败断言，修复后全部通过；完整检出中的三个原相关模块共 78 tests / 10.205 秒 / OK。独立审查通过。完整 source contract 重新生成并核验，原 2,198 个成员完全保留，只变更本次生产与测试文件的两个摘要。修复已发布到 Hepta [`bc2d9beef63b957dff2ad3ebc0f4997cb814fb85`](https://github.com/TrillionniumFoundation/Hepta/commit/bc2d9beef63b957dff2ad3ebc0f4997cb814fb85)；源码回归、随后通过的原 45/3 秒开发资格及新配对 CI 分别记录，不提前改写原 CI 失败。见 [HIA_JSON_DESCRIPTION_REPAIR_20261230.json](HIA_JSON_DESCRIPTION_REPAIR_20261230.json)。

### 修复后的开发资格与精确 source-pair

在完整、干净、非 promisor 的 `bc2d9bee` 检出上，原 14 阶段 M3 开发链已实际得到 `LOCAL_M3_DEVELOPMENT_CHAIN_PASS`。源码前后均为 tree `a6d3670d17b02ac176bd4a8715d98108ca2563a1`、6,305 个 tracked files，完整 source contract 的 2,198 个成员通过检查。冷启动保留原 180 秒上限；M0、三代生成、M3/Core/JSON 安装、独立控制和三个实际安装 Worker 路径均完成。三个预设中断阶段仍按原条件产生 HOLD，不能把它们描述为全部子进程 exit 0。

三条 Worker 路径分别执行 49、51、73 个受 owner 监督的实际进程，共 173 个；全部原 owner 检查通过，45 秒资格预算和 3 秒清理预算未变。其中完整编译器对象的 JSON `hia_verify / encoding_check` 请求在 14.519977 秒观察到退出 0，清理约 0.002822 秒，leader 已回收、ECHILD 已确认、无残留子进程及清理错误。这里闭合的是精确 `bc2d9bee` 的本地开发资格。旧 CI 超时与新旧本地流程耗时属于不同运行条件下的观察，不构成受控 benchmark，也不证明提速归因或净优化收益。

Worker 正例保留全部 126 个函数、1,520 个块和 8,057 个操作，并产出 629,272-byte 完整编译器对象；但该路径没有导出编译器入口 `f0`，记录中的 `native_target_executions=0`，不能写成 Worker 已经原生执行了整个编译器。冷启动自举有其独立证据。这一开发 driver 仍未执行 Rust MCP 或产品 SSH 协议，没有切换默认生产服务，也未证明整个语言自宿主或编译器语义正确。见 [HIA_M3_JSON_REPAIR_OBSERVATION_20261230.json](HIA_M3_JSON_REPAIR_OBSERVATION_20261230.json)。

完整原件已保存在新的私有持久目录：归档 321,246,453 bytes，包含 13,215 个普通文件，各成员字节及原身份摘要已经核对。归档保全不等于重建当时的文件持有关系和进程状态，也不算重新执行资格。原归档、清单、完整交叉核对记录和公开摘要的摘要链见 [HIA_M3_JSON_REPAIR_RETENTION_20261230.json](HIA_M3_JSON_REPAIR_RETENTION_20261230.json)。

Runtime [`2c23c7f0e7d4025c74fd4e06e79724c695d49fdc`](https://github.com/TrillionniumFoundation/hepta-runtime/commit/2c23c7f0e7d4025c74fd4e06e79724c695d49fdc) 与 Hepta `bc2d9bee` 的原 source-pair checker 也已在完整 Hepta 检出上实际通过，结果为 `ORIGINAL_SOURCE_PAIR_CHECK_PASS`：源码版本和字节检查通过，前后源码身份相同，catalog 及 12 项工具绑定一致。Runtime 端只提供了 10 个检查依赖文件的片段，不能把它称为 Runtime 全仓检出、完整构建或 native/MCP 资格；记录明确 `native_or_mcp_qualified=false`、`production_activated=false`。见 [HIA_SOURCE_PAIR_BC2_OBSERVATION_20261230.json](HIA_SOURCE_PAIR_BC2_OBSERVATION_20261230.json)。新精确配对的原四 lane CI 继续作为独立验收，开发 PASS 和 source-pair PASS 均不能替代它的终态。

### 历史资格与后续 CI 快照

截至记录内的 2026-12-31 06:24:48–49 UTC 快照，`7f1074ed` 的 formal/final-machine-bytes、selected-proof、cross-host preflight 和 Core-only source 已 success；native job 已完成前 66 个步骤且无失败，整组仍运行。其 native-platform 三个 Linux job success，但整个 workflow 最终 failure：Mac job cancelled，原 REST 记录 runner_id=0、steps=[]；公开 annotation 明确 hosted runner 多次未能取得并出现内部服务错误，没有执行仓库 checkout、编译或测试。实体 Mac 资格单独保留，不改写这次 CI 终态。

同一历史快照中，`0f6d37fe` 的 formal/final-machine-bytes、selected-proof、cross-host preflight 和三个 Linux 平台 job 均已 success；Core-only 仍运行，Mac CI 仍 queued。本轮已在实体 Mac 单独完成同一代码提交的原 consumer 资格，详见下文。Runtime `f1f6dc47` 的 explicit-product integration 与 documentary provenance 已 success，Runtime CI cancelled；current-module 四模式中的 generation、generation_core、module_core 已 success，generation_core_json 在第 51 步三组件 ordinary Worker 验证及第 57 步结果保留检查 failure，另一项 audited-candidate integration 当时仍运行。这个 JSON 模式失败促成了上面的代码修复与新本地开发资格；原失败仍保留，三个已通过模式没有被合并成整组成功。历史状态按精确提交记录，见 [HIA_CI_OBSERVATION_20261230.json](HIA_CI_OBSERVATION_20261230.json)。

随后的 07:20:27–28 UTC 独立快照中，`7f1074ed` 和 `0f6d37fe` 的原 source job 均已 success，原 source controls 组分别为 894 tests / 566.921 秒和 894 tests / 957.931 秒；native job 分别完成 119/131 和 99/131 个步骤，仍未终态。`0f6d37fe` Mac CI 已变为 cancelled、runner_id=0、steps=[]；其具体取消原因未从旧 `7f1074ed` 的 annotation 推断。新 `bc2d9bee` 的 selected-proof 和 cross-host 整个 run 已 success，Linux x64 scalar 和 Linux AArch64 native job 已 success，Core、formal 和平台的剩余作业仍运行或排队。这个快照未观察到所查七个 Hepta run 的代码失败，但未完成的 workflow 没有记为通过。各 run/job 的精确提交、更新时间和原日志摘要见 [HIA_CI_LATEST_OBSERVATION_20261230.json](HIA_CI_LATEST_OBSERVATION_20261230.json)。

在更新的 07:48:04–05 UTC 原始 API 与日志快照中，首批修复 `7f1074ed` 的 Core-only run `52906608324` 已完整 success：native 132/132、source 61/61 个工作流步骤成功，均为原 attempt 1。native 的 92 组 unittest 终态均 OK，不把可能重叠的组相加为独立测试总数。最新 `bc2d9bee` 的 source job 也已 success，原 894 项 source controls 为 860.937 秒 / OK；其 native 仍运行。`0f6d37fe` native 也仍运行。各成功只绑定自己的原始提交；原完整日志、摘要和未完成状态见 [HIA_CORE_NATIVE_CI_TERMINAL_20261230.json](HIA_CORE_NATIVE_CI_TERMINAL_20261230.json)。

旧 Runtime `f1f6dc47` 配对 Hepta `e8e4620c` 的另一项 audited-candidate workflow 后续已得到 `BOTH_ORIGINAL_AUDITED_ROUTES_PASS`：原 native route、complete-pipeline route 及要求两路完成的汇总 job 均 success。native route 的 123 项检查通过；complete-pipeline 的独立对象 consumer 实际执行了生成对象。原路线各自有条件跳过的步骤仍按原样保留。这里有实际 stdio MCP 经隔离 loopback OpenSSH 的集成证据，但 Worker JSON/journal 仍为 hosted Python，未部署生产服务，也不推导物理 ARM64 执行或净性能收益。这些结果只绑定旧 `f1f6dc47/e8e4620c`，既不覆盖原四 lane JSON 超时，也不重标为新 `2c23c7f0/bc2d9bee` CI。见 [HIA_RUNTIME_AUDITED_CI_OBSERVATION_20261230.json](HIA_RUNTIME_AUDITED_CI_OBSERVATION_20261230.json)。

精确 `7f1074ed` 的 GitHub 原 source job 已整体 success。其第 55 步完整执行原 151-selector heredoc，894 tests / 566.921 秒 / OK，完整非空且无 skip/xfail；命令 echo 与原 workflow 字节一致，使用原 Python 3.14.10、jsonschema 4.26.0。没有拼接分组结果，也没有在外部开发主机重复整组。本地 Python 3.12.16 的不完整尝试和精确 pin 拒绝保留为失败记录，不改成通过。见 [HIA_SOURCE_GATE_OBSERVATION_20261230.json](HIA_SOURCE_GATE_OBSERVATION_20261230.json)。

精确 `7f1074ed` 的完整 M3 开发链已得到 `LOCAL_M3_DEVELOPMENT_CHAIN_PASS`：冷启动 63.312553 秒、11/11 外层及 5,157/5,157 嵌套检查通过，M0、三代生成、M3/Core/JSON 安装、三个预设中断控制、两组独立控制和三个实际安装 Worker 工具路径全部完成。14 个阶段子进程合计 821.807236 秒。这是隔离开发安装；Rust MCP/SSH Worker 产品协议和默认生产路由不在该 driver 的资格范围。操作通道经 SSH 启动，不等于测试了产品的 SSH 协议。

首轮 cold 通过后 M0 拒绝了 SSH umask 0002 产生的 0664 输入。原 HOLD 和 cold PASS 保留，仅移除本任务副本的 group/world write 并以进程 umask 0077 重跑。源码、Git executable 位和原门槛/限额未改。M3 环境为 CPython 3.14.4、jsonschema 4.19.2；caller 隔离环境为 CI 固定的 jsonschema 4.26.0、Z3 4.15.4.0。见 [HIA_M3_FINAL_OBSERVATION_20261230.json](HIA_M3_FINAL_OBSERVATION_20261230.json)。

同源 cold 驱动的 Emitter 与 Emitter+Function 组合各完成 122 项严格测试（11 组件、56 原机器调用、55 原 Core 调用），分别耗时 45.602763 和 71.535262 秒，均 PASS。旧宿主控制入口被禁止进入，retained_owner_entries 为空，七个 Emitter 模式均有真实 native 返回；组合轮另观察到实际 Function native steps。源码、ABI、镜像稳定且清理完成。每轮另加的 180 秒 audit owner 与 3 秒清理上限不是 CI 自带外层限额。见 [HIA_EMITTER_CALLERS_FINAL_OBSERVATION_20261230.json](HIA_EMITTER_CALLERS_FINAL_OBSERVATION_20261230.json)。

Android 实际设备资格也已通过：11 程序、868 用例、一次设备原生调用、2.054989 秒，设备目录清理 CONFIRMED。原 240 秒整轮预算和其中 45 秒清理预留未变。独立复核重新解析 11 对象、最终 ELF 和 912 行原执行记录，确认返回值、指定整数 ABI、完整函数范围加载字节以及执行前后 RX/private/nonwritable 映射一致，没有新增设备调用。见 [HIA_ANDROID_FINAL_OBSERVATION_20261230.json](HIA_ANDROID_FINAL_OBSERVATION_20261230.json)。

又发布了 [`0f6d37fe78e9947a436e5eb510207173fd17bf57`](https://github.com/TrillionniumFoundation/Hepta/commit/0f6d37fe78e9947a436e5eb510207173fd17bf57)，修复通用平台 wrapper 与 retained scalar consumer 同类 Git 模式错误：按任意 execute 位判断会误拒合法 nonexecutable 条目，也会误接纳 owner execute 已撤销、仅 group/other execute 残留的漂移。两处均改为 owner execute 位；四项新增测试使用真实 Git tree writer。原实现产生 4 个失败和 4 个错误子例，修复后三个原模块 62 tests 全部通过，RED/GREEN 测试源码字节相同，source contract 只更新三项源摘要。原生后端未改；此前精确 `7f1074ed` 资格不重标成此新提交。见 [HIA_PLATFORM_SOURCE_MODE_REPAIR_20261230.json](HIA_PLATFORM_SOURCE_MODE_REPAIR_20261230.json)。

为闭合受模式修复影响的实际 Mac consumer，在新的完整、干净、非 promisor 检出中，对精确 `0f6d37fe` 单独执行一次原 Mac wrapper，结果 11 程序、868 用例 PASS。源码前后均为 6,292 个 tracked files、tree `62d5776bed210bd1c25f226a4ae35ed3a643c032`；对象、最终 Mach-O、实际加载文本、指定整数 ABI 与执行前后 RX/不可写映射检查通过。所有 11 个标量对象与 `7f1074ed` 实际轮逐字节相同，fixture map 同样一致。原 180 秒外层与 wrapper 限额、10/30/20 秒分阶段限额未改；7.928423 秒仅为资格流程耗时。完整原件直接保存到新的持久目录。原 wrapper 未传 `--source-tree`，retained-object helper 的 `expected_tree` 分支仍由独立 Git oracle 回归覆盖，不把本次写成执行了另一种模式。见 [HIA_MACOS_MODEFIX_OBSERVATION_20261230.json](HIA_MACOS_MODEFIX_OBSERVATION_20261230.json)。

本轮安装态只读配置确认 registered contract 为 default，native_helpers 已选择，selfhost_compiler、selfhost_delivery、selfhost_execution 和 worker_release 均未选择。它与 live discovery 的 hosted-python 一致；两仓提交没有切换生产服务。

首批执行三类修复：Emitter 保留新增 emit_function hook 和完整七方法 AST，增加 continuation 片并更新真实原生产物摘要/打包清单；Android 全树身份按 Git 模式计算并增加独立 oracle 回归；Runtime 在请求预检与成功回报绑定两处一致识别两类 workspace import，并修正说明中已过时的硬编码 source-pair。Runtime 新回归先在原实现复现两项错误，现行 catalog、retained contract、compile-only 和执行权限限制保留。

| 顺序 | 工作 | 闭合标准 |
| --- | --- | --- |
| P0 | 新精确提交的源、原生和平台 gate | 输入/产物/工具身份、失败控制和清理结果齐备；取消、未运行不算通过 |
| P0 | Runtime/Hepta/客户端投影配对 | 同一 catalog 的承诺接口实际可调用，旧版本拒绝明确，恢复路径可用 |
| P0 | 原生默认 Worker 生命周期 | 编译、验证、评价、采用、在途调用、回收、回滚、重启恢复均通过真实默认路线 |
| P0 | verifier 扩域与模型连接 | 完整 Core 接纳到模型的对应，循环/资源/调用义务，最终字节与实际加载绑定 |
| P1 | 扩展公共跨目标 Core、模块、effects 与 ABI | 保留已通过的三平台 scalar 11/868 结果；扩大程序与 ABI 覆盖后在各实际目标重新验收，Windows/iOS 的执行与交付资格单独建立 |
| P1 | 工作负载性能 | 同算法、同安全语义、强 Rust/C++ 基线、多设备重复和完整优化成本 |
| P1 | 整套 HIA 迁移 | 每项宿主依赖均有可替代原生实现、真实调用资格和恢复，再移除旧依赖 |

### Core 自闭环的具体关键路径

已逐函数梳理的 [HIA 原生 Core 闭合计划](HIA_NATIVE_CORE_CLOSURE_PLAN_20261230_ZH.md) 给出四项可执行工作及原 gate：先统一普通编译入口的原生 bytes-in/object-out 接纳契约；再补齐独立 selfhost 与默认 direct 的功能差异，消除所选原生 ABI 中的 Python 对象回调；随后贯通模块接口、effects、返回借用和 source-map；最后让 Agent 通过独立 compiler-service consumer 实际运行新生成编译器编译下一代。各项都有现存 HIA owner、具体宿主依赖和真实 consumer 完成条件。

该路径利用已经存在的独立 HIA 编译器。Runtime 全部 138 个 handler 的迁移不是编译 Core 这条关键路径的前置条件；七个 Emitter 控制方法也不能替代消除 18 类 Python 对象原语的证据。compiler-service 路线须保持普通 borrowed-f0 导出拒绝，不自动扩大 execute/adopt 权限，并保留源码物理身份、进程期限、完整收尾和失败不发布。此计划是基于 `0fa2a553` 生产代码的静态审查，尚未实现的项没有标记为 PASS。

绝对环境安全和所有程序严格更快不能用有限 gate 证明完成。应完成具体且足够强的语义、安全、性能和平台目标，并逐项提供可复核证据。整个原目标尚未标为闭合，也没有用定时续研替代实际执行。
