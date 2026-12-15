# HIA Agent 启动与发现指南（固定来源）

## R57 当前已核结果

已完成的真实 MCP 验收绑定 [Hepta 4e49ae94](https://github.com/TrillionniumFoundation/Hepta/commit/4e49ae94601dfc000218a929ac12c354da412134) 与 [Runtime 85be54b0](https://github.com/TrillionniumFoundation/hepta-runtime/commit/85be54b00fbe151c7bae272e3cd63dda5ca372c2)。CI157 的 151 个选中单元测试全部通过、零跳过；三个场景各自的 18／41／15 项断言全真，实际调用 11 项 HIA 工具。冷启动 11 项及语言覆盖 1,242 项分别通过；两个有限自举执行方案各覆盖全部 256 个 u8 输入。Worker 的 JSON／日志层仍使用 Python，compiler-owned 完整 f0 与 complete-pipeline source 场景仍是编译对象边界。三份大报告的完整正文和所选原件已核，不把归档全部 8,272 个成员声称为已独立完成语义审计。[真实 MCP 原件复核](audit/evidence/v38/r57-ci157-real-mcp-root-review.json)

Runtime 的四项 HIA 合同矩阵全部通过：两个 default 模式各 193 项、两个 c703 模式各 179 项，共 744 次观察、193 个不同测试 ID，零选中失败／跳过。该提交普通 Rust CI159 也已成功结束：all-features／no-default-features 分别 2,885／2,840 次通过，去重为 2,887 个 binary/test ID；分别报告 46／34 次跳过。34 组 Python 共 952 次观察，951 通过、1 跳过，其中 742 个可逐名核对。23 段实际 shell 命令与冻结工作流逐字相等。三个原始 artifact、43 个完整成员核对了取消与同 owner 恢复、stderr 背压回复及有限 ZIP 结构检查。[矩阵](audit/evidence/v38/r57-runtime85be-contract-matrix.json)、[CI159](audit/evidence/v38/r57-ci159-runtime-root-review.json)、[artifact 复核](audit/evidence/v38/r57-ci159-artifact-root-review.json)

[Hepta 70bcd773](https://github.com/TrillionniumFoundation/Hepta/commit/70bcd773ce063419eee533abfd3532efb2356e19) 自身完整 Source 已在 CI158 通过：17 组、1,059 个不同测试 ID、零跳过。CI154 的 selected 证明链也已通过：Source29、证据检查7，以及九次 Lean 检查中预期的五接受／四拒绝。独立复核重建了实际 Lean 输入、真实 Core／SSA 绑定及全部九次检查。它证明限定程序在明确模型中的性质，不扩展为整个 Python 实现或物理 ISA 的正确性。该提交自己的 Native CI156 在原 180 秒 keyword 总限额内超时，失败保留。原归档已定位相邻重复源码扫描；四路径修复候选 7f5566b1 已双审，保持全部 38 阶段、两 worker、固定点、前后来源验证和原限额。正式生成载体 b50c4b10 的十条官方命令全部成功，两轮及最终的五份派生正文逐字相同；随后 Source8 因测试夹具漏接原 PROFILES 常量报 10 项 NameError，原失败及缺少 after-tests 映射的证据 HOLD 保留。夹具修复 [f5b629c1](https://github.com/TrillionniumFoundation/hepta-runtime/commit/f5b629c1077c1ebcb0f78c92f352ee8d3205151f) 已双审并发布，仅恢复受原源码 AST 约束的常量绑定和相关身份；产品源码、八方法、两轮生成及限额均不变，等待新提交自己的结果。[首次失败](audit/evidence/v38/r57-ci162-generation-failure-root-review.json)、[夹具后继](audit/evidence/v38/r57-native-scan-r2-publication.json)[Source](audit/evidence/v38/r57-ci158-source-root-review.json)、[证明 Root](audit/evidence/v38/r57-ci154-selected-proof-root-review.json)、[证明独审](audit/evidence/v38/r57-ci154-selected-proof-peer.json)

与 main 的接口冲突已实现为 [bd5874cc](https://github.com/TrillionniumFoundation/Hepta/commit/bd5874ccb94fd4419ce6555224d269672c9d0ac2)：以 de567cf3 为唯一父，13 个路径改变，3,415 个原叶及全部 1,142 项 SUPPORT authority 保持；来源闭包和新的五字段输出均已接合。新提交自己的 Formal CI160 已通过 152 个不同测试、零跳过，八段命令与该提交的工作流逐字相等；selected CI161 的 Source29、证据7及九次 Lean 中五接受／四预期拒绝也已通过，96 份完整原件与 3,428 叶完整 Git 树已核。Source／Native 仍须各自终态，旧提交结果不转授。[自身 Formal](audit/evidence/v38/r57-ci160-main-formal-root-review.json)、[自身 selected](audit/evidence/v38/r57-ci161-main-selected-root-review.json)[移植复核](audit/evidence/v38/r57-selected-main-port-root-review.json)、[发布](audit/evidence/v38/r57-selected-main-port-publication.json)

Android R4 的浮点 timeout 被 API 拒绝，历史链接和目标执行次数仍为零。R5 对请求剩余 timeout 取整数下界，12 项 Source 控制和独审后，唯一一次实际运行的五阶段均成功。两个准备阶段先于原 120 秒验收时钟；链接／部署／执行在不重置时钟的 57.535 秒内验收，8 个实际 C ABI 返回值匹配。结束后的原件回读错误及 EVIDENCE_HOLD_AFTER_FINITE_OBSERVATION 保留；独立保存恢复已完成，3,327,172 B 完整状态从保存端逐字回读相同。Root 的 1,672 项数据核对及独审核到全部 89 份阶段原件、13 次内部捕获和 7,192 B 最终文件与手机前后完整回读相同；恢复没有重跑链接、ADB 或目标。[R4](audit/evidence/v38/r57-android-r4-hold-root-review.json)、[R5 修复](audit/evidence/v38/r57-android-r5-source-root-review.json)、[R5 原件与恢复 Root](audit/evidence/v38/r57-android-r5-actual-root-review.json)、[独审](audit/evidence/v38/r57-android-r5-actual-peer.json)

ARM64 固定对象的实际五项证明已通过并经 Root 独立复核：一项 SAT 非空性、四项 UNSAT，完整 172 B／43 指令与原 864 B ET_REL 对象绑定，owner／worker／outer 均为 0，13 份 owner 原件齐全。实际捕获 2.3021994028240442 秒。它只覆盖原 Python／Z3 模型中的固定对象；R5 的最终 PIE 中完整函数仍为相同 172 B，八处实际 C 调用和动态重定位不覆盖函数均由独立 ELF 解析核实；这项文件绑定尚不等于 PIE／ET_DYN 装载内存、C 调用方或整个进程的语义证明。[实际对象证明](audit/evidence/v38/r57-arm64-actual-root-review.json)

整套 Core／Worker 自托管和逐设备交付仍有具体缺口。高性能以明确工作负载、设备和全部成本下的净收益验收；无条件绝对安全、对所有程序普遍超过 Rust／C++ 不作为可保证关闭的工程结论。

下文的 b602、R53 至 R56 段落是各自封存时点的源码与证据记录；其中“当前”“待”不能覆盖本节的新终态。历史失败和原预算保留。

**R54时点入口记录：** Hepta的显式source-pipeline接线已由b370进入[37fa](https://github.com/TrillionniumFoundation/Hepta/commit/37fa0fe677434cc74b20d0b403621db8934e24cd)，[Runtime948397](https://github.com/TrillionniumFoundation/hepta-runtime/commit/948397110b75ed2773b050bfc11ee6a764e3e3c4)已发布对应provider。实际新目录已生成，11项调用输入保持；Runtime嵌入目录与family/REA仍须同步。Source8原120秒超时未取得整体资格，真实stdio MCP仍待验收。这一profile需要独立、固定来源的worker进程：普通namespace package也可能因无具体文件来源被严格拒绝；组合Source已作进程隔离，生产守卫保留。[入口合同](https://github.com/TrillionniumFoundation/Hepta/blob/37fa0fe677434cc74b20d0b403621db8934e24cd/docs/HIA_COMPLETE_PIPELINE_AGENT_SOURCE_V1.md)、[Runtime审阅](audit/evidence/v38/mcp-runtime-integration-peer-review.json)、[最新状态](CURRENT.md)

**旧配对的实际MCP结果：** Runtime adc915／Hepta86 的CI123已记录默认＋Typed的15项检查和Resource的41项检查PASS，以及cold11/11和语言覆盖1,242项；固定f0 compile-only阶段随后被取消，整体未通过。这些原始结果只覆盖该配对，不覆盖上面的新profile。[实际原日志](audit/evidence/v38/ci123-adc86-common-original.log.txt)、[复核边界](audit/evidence/v38/ci123-adc86-common-root-review.json)

以下既有示例的历史操作来源固定为 Hepta [b6020051](https://github.com/TrillionniumFoundation/Hepta/commit/b6020051d146601d8ba2a270f9d0f76c0331ec47) 与 Runtime [a4b8afc5](https://github.com/TrillionniumFoundation/hepta-runtime/commit/a4b8afc537fa7eaa1789d4469a9053d887819711)。b602 自身 Formal 154 个唯一测试、Source 1027 个唯一测试已通过；各门只覆盖各自实际来源与范围。CI114 的 b602/a4b8 共同门已失败：原 180 秒 cold 资格超时，默认 MCP 因 cold 不完整返回 HOLD，后续 Typed／Resource／四 v2 owner／compiler-source 场景均未运行。不能把这个结果写成 path 修复已执行或失败。前一 1f8/adfc 配对默认／Typed／Resource 场景通过，compiler-source 当时因 1,161,321 字符 workspace 超过 utf8 接口 65,536 字符限制而在派发前拒绝。a4b8 改用已有 path 接口，Source9 与原 workspace 完整字节数据回归通过；它们不是新 MCP 结果。a4b8 自身 Rust 的 CI117 已实际成功：两组 nextest 共5,713次通过观察、2,881个唯一(binary,id)；46/34个skip摘要照原件保留。Python为951次通过、1次skip；全局唯一数因dot-only组未打印ID而未知。b602 Native的CI118原日志已核：1,638次PASS观察/1,515唯一ID；不向后继新入口转授。[CI117原件复核](audit/evidence/v38/ci117-a4b8-rust-root-review.json)、[独审连接](audit/evidence/v38/ci117-a4b8-root-peer-join.json)

## 1. 先接入管理员配置的 MCP 服务

真正的 MCP 入口是 Runtime；`hepta.hia_agent_worker` 是其内部单请求 worker，不能直接作为 MCP 服务。管理员须先配置 `hia_worker` 的 host、Python、安装工作目录、私有状态目录、允许的 artifact roots，以及实际安装返回的 worker/backend/catalog 三项 SHA256；各 producer 的 manifest/hash 也由管理员选择。目录或示例中的 manifest 名称不是已有文件，更不是调用者可提供的权限。配置缺失时工具可见也不等于可用。安装身份须由同一安装、同一选择参数的 worker 安装清单模式取得，再与 Runtime 嵌入目录的完整字节核同；不能复制另一环境的 hash 作为准入。管理员负责准备原生组件和目录授权，Agent 日常请求无需也不应选择可执行文件、host 或存储根。源码中的实际启动 argv 如下：[启动与配置实现][runtime]

```sh
# 三个变量分别指向已部署的 Runtime、获准工作区和管理员配置文件。
"$RUNTIME_BIN" mcp --path "$WORKSPACE" --runtime-config "$RUNTIME_CONFIG"
```

让 MCP 客户端完成 `initialize`、`notifications/initialized`，再分页读取 `tools/list`。现有客户端请求协议版本为 `2025-03-26`，实际以协商结果为准；HIA 应用返回另有 `contract_version=hepta.hia.agent-native.v1`，不可与语言版本混为一谈。读取 MCP 返回中的结构化 HIA envelope，检查领域 status；仅传输成功、收到 JSON 或取得 artifact 引用，都不能当作验证与执行成功。[传输实现][transport]

## 2. 从工具回复学习语言与当前能力

初始化后可发：

```json
{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}
{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"hia_describe","arguments":{"section":"manifest"}}}
{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"hia_describe","arguments":{"section":"examples"}}}
```

保存 `catalog_sha256` 和服务器签发的完整 manifest 引用，用 `hia_read` 读取；不要把 manifest 当成用户本机路径。继续读取 manifest 内的 `tool_catalog`、`schema_registry`、`assembly_grammar`、`core_language`、`examples`、`verification_examples`。HIA 原件分页读到 `next_cursor=null`，拼回完整字节并核 SHA256。MCP `tools/list` 使用驼峰 `nextCursor`，回复省略该字段才结束；显式 null 不是该客户端的结束条件。两种分页的下一页请求字段都叫 `cursor`；其值分别原样取自 MCP 上一页的 `nextCursor` 和 HIA 上一页的 `next_cursor`，`hia_read` 同时保留原 catalog 与完整 artifact 引用。artifact 引用保留 `id/sha256/uri`，profile 引用保留 `id/sha256`。[发现实现][service]

`hia_describe.section` 只取 `manifest/language/backend/examples/diagnostics/plans`；可显式指定 `language_schema`。通过 `profile_manifests` 阅读 compiler、target、backend、lowering、validation 的真实内容，确认语言 schema、操作码、目标、输出种类和证明范围。语言注册表认识某个版本，不代表当前 backend 接受它；profile 字符串也不能代替签发引用。

本轮已在现有安装服务实际完成 `h_hia_describe` 和按服务器引用读取 manifest/backend/compiler/target；这里的 `h_hia_*` 是连接器工具名，本文经 `tools/call` 使用的 `hia_*` 是原 MCP 工具名。实际 catalog/worker/backend SHA256 分别为 `61325aadc2fa6740c84037227c9410f5e299267d908cfbbd0be6b05eedfbfbf8`、`7f767953145e722f4cf62cbb4e3617fa2f9b388f3940ad926b5bb9a7309ae642`、`929d12c5e99c8df5cc8c138aad7e9d527560b31dd8953126beec0a2920f0febe`。读回 target 为 Linux x86-64／SysV AMD64，backend 声明 primitive v1–v8 object、非自举及未证明通用 refinement；compiler 不使用外部 assembler、LLVM 或隐式 profitability optimizer。该安装未与本轮 b602／5be8／a4b8 的完整来源闭合；这是发现协议可读的观察，没有新增 candidate、verify、emit、evaluate 或 adopt 结果，也不能把本段 hash 复制到另一安装的配置中。[安装版与设备只读投影][readonly]

HIA 家族实际有下面 11 项；其他 Runtime 工具不计入此表。除 describe 外都需要 `catalog_sha256`；标 ★ 的工具还必须有 `request_key`。表列其余必填键，完整嵌套结构以发现到的 inputSchema 为准。[原始目录][catalog]

| 工具 | 其余必填键 |
|---|---|
| `hia_describe` | `section` |
| `hia_artifact` ★ | `artifact_profile, source` |
| `hia_read` | `artifact` |
| `hia_context` ★ | `compiler_profile, target_profile, baseline_program, workload, objective, budget` |
| `hia_inspect` | `context, program, view` |
| `hia_candidate` ★ | `context, change` |
| `hia_verify` ★ | `context, candidate, base_program, validation_profile, subject, claims` |
| `hia_emit` ★ | `context, candidate, backend_profile, output_kind, codegen, verification_receipts` |
| `hia_evaluate` ★ | `context, baseline_artifact, candidate_artifact, build_receipt, verification_receipts` |
| `hia_adopt` ★ | `context, target_slot, expected_current, candidate_artifact, evaluation_receipt, verification_receipts` |
| `hia_rollback` ★ | `context, target_slot, expected_current, retained_generation, reason` |

## 3. 最小示例与完整循环

先用服务返回的 `examples.core` 或 `examples.assembly`。默认直接 backend 的最小例子是 `identity(value:u8) -> u8`、输入 23 返回 23；不要拿它替换 workspace／固定 f0 profile 要求的输入。

小文本可用 `hia_artifact(source={"kind":"utf8","text":…})` 保存程序、workload、objective、cost policy；其 `text` 字段最多 65,536 个字符，并须符合实际 artifact profile 的字节限制。较大原件使用已有的 `kind="path"` 接口时，必须位于管理员允许的读取根内，携带原路径、`expected_sha256` 和明确的 `max_bytes`；schema 的上限是 8 MiB，实际 profile 或操作预算可能更小。这里的路径是服务可解析的受准入路径，不能把 Agent 本地文件名当作服务器已有文件。完整 workspace 不应强塞入小文本通道，也不能分片后改写其原始身份。冻结 `hia_context` 后，使用服务器实际返回的 source artifact 引用导入：

```python
# source_ref 是 hia_artifact 返回的实际完整引用对象。
change = {"kind": "import", "format": "core-json", "source": source_ref}
```

上例构造 `change`；source 必须来自实际返回，不能直接塞 Core 字典。assembly 用 `hia-asm.v1`，workspace 用 `core-workspace-json.v1`。首次无基线可传 `baseline_program=null`；比较优化时再冻结包含实际 baseline、完整 workload、目标与预算的新 context。

默认完整脚本见 `scripted_loop`：发现 → 保存／inspect → candidate → Core／行为验证 → emit → encoding 验证 → evaluate → 带 generation/epoch 条件 adopt → rollback，并保留 receipts。这是既有示例流程，不代表任意目标或真实 Agent 净收益已验收。复用演示时保留全部 workload、条件采纳和原始收据，不能只摘录一次成功的 emit。示例使用的预算是演示配置，实际任务应在 context 建立前确定；不能靠重建 context 或换 key 续领已消耗的额度。[Session 与演示][demo]

`accepted` 不是完成；未知、超时或断线时保存原 host/job/key，以同工具、同参数、同 key 观察原操作。已确认拒绝后修改输入才换新 key。绝不能把未知结果换 key 当新执行。

## 4. 按当前 profile 使用

- **默认直接 backend**：具备上述完整循环；采纳仍需实际验证、测量与条件更新成功。
- **Typed／Resource workspace**：管理员分别选择三／四 owner；仅 compile-only。保存原 workspace，baseline 为 null，只验 `core_admission`，canonical emit 为未执行 ELF；evaluate/adopt/rollback、live buffers 和目标执行均拒绝。
- **compiler-source**：管理员另选固定源码导出、四个 v2 owner 及十项选择字段；仅接受原固定 f0 完整 workspace。candidate/verify/emit 已接线，保留十二份原件；v2 `UNEXECUTED` build 与独立 policy/provenance 分开。它不接受任意程序，不继承 Resource v1 或安装路线资格；历史 1f8/adfc 配对实际四 owner 准备通过，随后新增 MCP 场景返回 HOLD；完整 report 已确认首因是 workspace 超过文本接口字符上限。a4b8 使用已有管理员根中的 path 捕获完整字节，保留 SHA 与精确读取上限；Source9 和原 workspace 纯数据回归已通过。b602/a4b8 新实际配对的原 cold 门超时，compiler-source 场景随后跳过，尚未产生新的 MCP 验收结果；当前不授予该场景资格。这里 compile-only 限制的是生成目标的执行和采纳；编译过程仍可能调用被严格绑定的原生 owner，不能因此把它描述为完全无原生执行的只读调用。[固定 f0 合同][compiler]

- **complete-pipeline source-object**：这是独立显式producer，不是旧compiler-owned固定f0的别名。管理员固定profile、source root、manifest及SHA、cold报告及SHA；原11工具入参不增加caller选择权。请求只接受该profile的primitive-v8单模块Core，保留真实Core准入、同context非空证明收据、来源和原件新鲜重验。emit返回未执行对象；encoding claim、evaluate、adopt、rollback等越界行为仍按profile拒绝。CI141 Source8通过；4e49／Runtime22394的CI148第一份MCP摘要已报告该profile对象与三owner重放检查通过，但总作业在后续compiler-owned场景取消；artifact正文未读，安装资格另验。[CI148](audit/evidence/v38/r56-ci148-mcp-cancelled-root-review.json)[当前合同](https://github.com/TrillionniumFoundation/Hepta/blob/4e49ae94601dfc000218a929ac12c354da412134/docs/HIA_COMPLETE_PIPELINE_AGENT_SOURCE_V1.md)、[原门准入](audit/evidence/v38/r56-current-pair-admission.json)

## 5. 主线新增的 build_profiles

主线 `a860309959ca8a37475ec9b239ac566687b0a826`、合流 `4d3e67afd390eef77a48da6e2dd1428a1def8e0a` 与实际派生后继 `b6020051d146601d8ba2a270f9d0f76c0331ec47` 的 `hia capabilities` 新增 `build.profiles`；Python 入口是 `hepta.hia_core_api.build_profiles()`，**1f8 没有此新增 API**。

五项为 native、selfhost、aarch64-direct、macos-arm64-scalar-object-hosted、android-arm64-scalar-object-hosted。读取各项的 schema、target、`cli_arguments` 与 required options；native 默认，target 不会自动选择 backend；selfhost 必须另有实际 manifest/hash。CLI 的这些描述选择 object 输出，不能据此声称已在设备运行或已证明 backend refinement。它是 hosted CLI/API 的发现信息，不是新增 MCP 权限。另一个已构建组件的 `hia-native capabilities` 报告其编译时选定的 flat/elf/exec 配置；该程序的单命令 stdin/stdout 协议也不等于 MCP，不能混接到上述服务。[实现与真实对象示例][profiles]

独立公开 `hepta.hia_core_api.build_core_pipeline_object` 已发布并保留primitive-v8单模块Core、Linux x86-64 ELF object-only、独立operator manifest SHA、实际源码根及从公开入口开始的同一至多20秒期限。a246的Source14原13/14失败保留，修正后799的14/14通过；7e741的CI142公开Native1已真实构建并验证对象与完整capture。它不是第六个 `build_profiles()` 选择，原 `build_core()` 与五个CLI backend默认行为保持。后续独立Agent/provider接线已实现，但当前真实MCP仍须自己的终态；安装服务未因API存在自动迁移。Agent不能在 `hia_emit` 中自行提交manifest路径取得source-export选择。[原Source14](audit/evidence/v38/complete-source14-r2-root-review.json)、[真实Native1](audit/evidence/v38/r56-ci142-7e741-native-peer-review.json)

## 6. Agent、NDU 与验证器各做什么

Agent 可通过上述资源、合法例子和明确错误反馈学习 HIA，再提出候选和是否采纳。初次任务可只交付目标、公开目录和合法调用入口，要求它先说明所选语言及 backend 的限制，再保留输入、提交候选并核验证据。现有历史 b32 已有一例新对话参与者的公开 hosted CLI 试用：15 次命令中 8 次发现、3 次 verify、4 次 build，两次格式错误及修正保留；同一 u32 Core 生成 Linux x64、Linux ARM、Mac ARM、Android ARM 四个对象。控制者另行执行的 C caller 通过 4,108 个有限输入，不在参与者的 15 次命令内。它支持一次学习与修正的观察；无继承对话和限制阅读属程序性设置，缺完整模型交互、token/费用与 OS 隔离证明，也未执行三个 ARM 对象。不能据此授予新配对 MCP、全 Core 或一般化学习资格。[历史原件复核](audit/evidence/v38/main9821-fresh-agent-peer.md) 若要比较学习效率，下一次应保留会话来源、原模型交互与用量。NDU 的 `plans`／`macro_policy` 资源描述调用方宏观建议：比较继续验证、测量、停止或保留现状的完整剩余成本；它不是第十二个工具，也不隐式优化或授予执行权。失败、拒绝、未知尝试照样计费，未知模型成本保留 null，继续 next_state 不续预算。[宏观合同][macro]

验证器分别检查 Core 准入、行为等价、限定机器精化和编码；`proved` 只对应实际 subject、claim 与范围。Runtime 保留权限和原操作身份，adopt 检查原证据及当前 generation。可学习入口、脚本成功、一次 NDU 排序，都不能替代新 Agent 实验、线上收益或完整成本证据。

[readonly]: audit/evidence/v38/installed-mcp-and-lan-readonly-observation.json
[runtime]: https://github.com/TrillionniumFoundation/hepta-runtime/blob/a4b8afc537fa7eaa1789d4469a9053d887819711/tests/hia_native_helper_mcp_integration.py
[transport]: https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/tools/hia_agent_native_transport.py
[service]: https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/hepta/hia_agent_service.py
[catalog]: https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json
[demo]: https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/tools/hia_agent_native_qualification.py
[compiler]: https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/docs/HIA_AGENT_COMPILER_OWNED_RWW_V1.md
[profiles]: https://github.com/TrillionniumFoundation/Hepta/blob/4d3e67afd390eef77a48da6e2dd1428a1def8e0a/tests/test_hia_build_profiles.py
[macro]: https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/hepta/hia_agent_macro_discovery.py

## 历史验收依据（固定来源）

历史 [adfc 共同 MCP 作业](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49478581576) 包含 143 个已完成测试 ID 与独立场景终态；实际错误由同次完整 report 的[投影](audit/evidence/v38/ci107-actual-error-projection.json)与[Root 正文核对](audit/evidence/v38/ci107-actual-report-root-review.json)说明。历史 [adfc Rust](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49478581509) 全部实际步骤成功。

已发布的三路径修复有[精确来源回执](audit/evidence/v38/runtime-a4b8-publication.json)、[Source9 原件与数据回归](audit/evidence/v38/runtime-path-source9-public-capsule.json)及[独立审阅](audit/evidence/v38/runtime-path-source9-peer-review.json)。新 [b602/a4b8 common](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49497863004) 的 CI114 原件确认 cold 的 `QUALIFICATION_TIMEOUT` 与完整清理；默认 MCP 因资格不完整停止，后续 workspace 场景没有执行。[a4b8 Rust](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49497863122) 是另一实际成功作业，30项实际步骤均成功；它关闭该Runtime来源的Rust门，不改变共同cold与MCP结果。新的只读安装发现仅支持资源与合同已回读，不是这些场景的运行。本文是接入说明，不是当前仓库已部署或任意设备执行授权。

## R55 Agent验收更新（历史时点）

完整pipeline source-object profile已实现，11工具及输入schema保持；服务器配置决定支持域，当前只生成未执行对象。Runtime family双轮生成及44项Source通过；64KiB reader的两控制尚被工具准备阻断，旧Source4和旧MCP有限结果不能转授新配对。Agent可由实际schema、示例和错误反馈在上下文中学习HIA；独立checker与来源绑定始终保留。[Source44](audit/evidence/v38/source44-r55-root-review.json)、[CI139](audit/evidence/v38/ci139-page64-tool-contract-root-review.json)

## R56：Agent现在可依据什么行动

本轮产品基线为4e49／58f0；旧真实MCP载体22394只改同源工作流，不改变服务代码。已发布的85be后继在其上修正两份契约测试和MCP总额度，当前验收以该后继为准。CI141的8项Source控制已在原120秒内通过，CI140的2项分页控制也通过；两者分别验证固定Source边界，不等于新安装服务或真实stdio已经成功。[Source8](audit/evidence/v38/r56-ci141-generation-source8-root-review.json)、[Source2](audit/evidence/v38/r56-ci140-source2-r3-root-review.json)

| Agent应确认的事实 | 接受依据 | 暂不能做的推断 |
|---|---|---|
| 当前服务器提供什么 | 实际tools/list、catalog、profile与服务器签发的引用 | 文档示例hash、旧安装或另一工作分支不是当前权限 |
| 能否导入这份Core | 当前profile的schema、真实Core准入及实际拒绝反馈 | primitive-v8支持不能扩为composite／nominal／任意工作区 |
| 是否成功生成对象 | 同次candidate、同context证明、build receipt、完整对象字节与source/cold/manifest接合 | 传输exit0、某个引用存在或旧Source成功不是构建成功 |
| 是否能运行或采纳 | 该profile明确授予的操作与实际独立资格 | compile-only不授权执行对象、evaluate、adopt或rollback |
| 能否复用前次结果 | 当前来源、完整原件、寿命与重放条件再次通过 | 缓存一个“检查通过”布尔值或旧receipt不能替代当前准入 |

4e49的[完整Source](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49598210186/job/152733920820)已由CI143实际通过：17组、1,059个唯一ID，零skip，公开Source9与Agent8都在其内。[本次真实MCP](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49598217749/job/152733948080)已在CI148取消；前两份MCP摘要18／41项通过，第三场景未完成，没有全作业PASS。[CI148](audit/evidence/v38/r56-ci148-mcp-cancelled-root-review.json)[CI143复核](audit/evidence/v38/r56-ci143-4e49-full-source-root-review.json) 旧7e741 Native1证明公开API确实能调用固定编译链产生未执行对象，却不替代此处服务器协议、重启重放或安装结果。[配对发布](audit/evidence/v38/r56-current-pair-publication.json)、[CI142边界](audit/evidence/v38/r56-ci142-7e741-native-root-review.json)

“让Agent在上下文中学会HIA”的可执行起点是实际发现资源、一个允许域内的合法例子和明确反馈，再让它保留候选与原收据；不必先让模型预训练掌握所有语法。要证明学习效率或NDU收益，则还须完整模型交互、token／费用、失败尝试、验证／构建和运行成本。当前没有普遍优于Rust/C++、所有设备可运行或Agent宿主已经退役的结论。

## R57 真实工具发现与调用结果

实际 CI157 服务目录共有 124 个工具，其中 HIA 的 11 个为 hia_describe、hia_artifact、hia_read、hia_context、hia_inspect、hia_candidate、hia_verify、hia_emit、hia_evaluate、hia_adopt、hia_rollback；本轮全部进入真实 MCP 调用记录。传输为 stdio MCP，经本机 OpenSSH Worker，所有 LAN 安装仍需分别验收。

85be 的 MCP server 源码声明 ProtocolVersion::V_2026_07_28，并保留旧版本响应路径。CI159 的原始回复实际协商为 2025-03-26（两种 stderr 背压场景）与 2025-11-25（取消与同 owner 恢复）。源码中的最新版本声明、这些实际协商和所有客户端互操作是不同覆盖范围；启动应使用本次实际服务回复的 schema、profile 与限制。[协议源码](audit/evidence/v38/r57-protocol-ndu-review.json)、[CI159 原回复复核](audit/evidence/v38/r57-ci159-artifact-root-review.json)、[官方工具规范](https://modelcontextprotocol.io/specification/2026-07-28/server/tools)

Agent 可以从工具返回的规范和例子在上下文中使用新语言。本轮验收的是调用协议与限定执行链，fresh_model_learning_test=false；没有由此证明新模型已学会高质量优化。compiler-owned source／resource／typed 的对象编译场景按各自权限行动，工具名称本身不扩大执行范围。新增 hia_slot_status 尚不在本轮实际 11 项目录中。

NDU 可为额外诊断、候选搜索和证明安排成本，但不能跳过必需的准入、来源、资源所有权、证明或执行限额。发布和回滚只能针对当前 profile 实际支持并已授权的操作。
