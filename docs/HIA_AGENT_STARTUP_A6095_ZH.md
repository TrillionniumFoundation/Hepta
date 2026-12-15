# HIA Agent 启动与发现指南（固定来源）

## R55 当前进展

当前工作分支为[Hepta2eed1e50](https://github.com/TrillionniumFoundation/Hepta/commit/2eed1e50bf0659c698e9b0e0c48ed14e70aab5f1)／[Runtime58f0](https://github.com/TrillionniumFoundation/hepta-runtime/commit/58f0e7ea4d31ad597673e1b90171cbc63fb2eb5b)。CI129 Agent Source8曾在原120秒内8/8通过，e8b公开Native1及cold11/11通过，7e741 Formal154通过；CI134四个旧fixture/schema方法已最小修复。CI138两轮正式生成完成，但当前Source8再度120秒超时，原失败保留。Runtime正式family与44项Source已通过；分页Source2冻结已降为实际1,531文件，随后工具复读合同HOLD、0测试。当前配对MCP仍待。[完整当前状态](CURRENT.md)

以下b602与R53/R54段落保留各自固定源码及封存时点；它们不是当前全部能力或资格的声明。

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

## 5. 主线新增的 build_profiles

主线 `a860309959ca8a37475ec9b239ac566687b0a826`、合流 `4d3e67afd390eef77a48da6e2dd1428a1def8e0a` 与实际派生后继 `b6020051d146601d8ba2a270f9d0f76c0331ec47` 的 `hia capabilities` 新增 `build.profiles`；Python 入口是 `hepta.hia_core_api.build_profiles()`，**1f8 没有此新增 API**。

五项为 native、selfhost、aarch64-direct、macos-arm64-scalar-object-hosted、android-arm64-scalar-object-hosted。读取各项的 schema、target、`cli_arguments` 与 required options；native 默认，target 不会自动选择 backend；selfhost 必须另有实际 manifest/hash。CLI 的这些描述选择 object 输出，不能据此声称已在设备运行或已证明 backend refinement。它是 hosted CLI/API 的发现信息，不是新增 MCP 权限。另一个已构建组件的 `hia-native capabilities` 报告其编译时选定的 flat/elf/exec 配置；该程序的单命令 stdin/stdout 协议也不等于 MCP，不能混接到上述服务。[实现与真实对象示例][profiles]

新独立 `hepta.hia_core_api.build_core_pipeline_object` 已冻结为a246515候选，限primitive-v8单模块Core、Linux x86-64 ELF object-only，要求独立operator manifest SHA、实际源码根及从公开入口开始的同一至多20秒期限。当前快照尚未发布分支或执行Source14/Native1。它不是第六个 `build_profiles()` 选择；原 `build_core()`、五个CLI backend、Agent/MCP和安装版入口均未因此扩展。Agent不能在 `hia_emit` 中自行提交manifest路径来取得这个source-export选择。[候选完整合同与源码](audit/evidence/v38/complete-source-candidate-bundle.json)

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

## 当前验收依据

历史 [adfc 共同 MCP 作业](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49478581576) 包含 143 个已完成测试 ID 与独立场景终态；实际错误由同次完整 report 的[投影](audit/evidence/v38/ci107-actual-error-projection.json)与[Root 正文核对](audit/evidence/v38/ci107-actual-report-root-review.json)说明。历史 [adfc Rust](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49478581509) 全部实际步骤成功。

已发布的三路径修复有[精确来源回执](audit/evidence/v38/runtime-a4b8-publication.json)、[Source9 原件与数据回归](audit/evidence/v38/runtime-path-source9-public-capsule.json)及[独立审阅](audit/evidence/v38/runtime-path-source9-peer-review.json)。新 [b602/a4b8 common](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49497863004) 的 CI114 原件确认 cold 的 `QUALIFICATION_TIMEOUT` 与完整清理；默认 MCP 因资格不完整停止，后续 workspace 场景没有执行。[a4b8 Rust](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49497863122) 是另一实际成功作业，30项实际步骤均成功；它关闭该Runtime来源的Rust门，不改变共同cold与MCP结果。新的只读安装发现仅支持资源与合同已回读，不是这些场景的运行。本文是接入说明，不是当前仓库已部署或任意设备执行授权。

## R55 Agent验收更新

完整pipeline source-object profile已实现，11工具及输入schema保持；服务器配置决定支持域，当前只生成未执行对象。Runtime family双轮生成及44项Source通过；64KiB reader的两控制尚被工具准备阻断，旧Source4和旧MCP有限结果不能转授新配对。Agent可由实际schema、示例和错误反馈在上下文中学习HIA；独立checker与来源绑定始终保留。[Source44](audit/evidence/v38/source44-r55-root-review.json)、[CI139](audit/evidence/v38/ci139-page64-tool-contract-root-review.json)
