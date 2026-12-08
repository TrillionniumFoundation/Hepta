# S 来源投影依赖闭包：全部八个公开选项的只读审查

**审查发现，S 的来源 stage 没有覆盖若干原 reader 的完整依赖，并且把“准备依赖”混入了“用户显式选择的投影范围”。** 首个缺 reader 已在原派生门禁中真实报错；其余缺口按精确源码逐分支列出，交由独立后继修复和实测。本报告没有改源码、运行新的测试或执行产品二进制。

审查身份为 [S `2bb265f9f7833fe0b541e20337a75ad8a6c8a7c5`](https://github.com/TrillionniumFoundation/Hepta/commit/2bb265f9f7833fe0b541e20337a75ad8a6c8a7c5)，tree `245c8d19029b2c7631643b84d19455e15cf80803`。后继 S2 的修改与通过结果需要另外绑定身份，不能覆盖这份 S 审查。

## 检查范围

核对了 [`tools/hia_current_source_generation.py: original_source_view`](https://github.com/TrillionniumFoundation/Hepta/blob/2bb265f9f7833fe0b541e20337a75ad8a6c8a7c5/tools/hia_current_source_generation.py#L2466) 的 **八个公开布尔选项**、每个分支实际进入的 reader/fixture/完整来源组，以及 [`tools/hia_merge_source_history.py: _prepare`](https://github.com/TrillionniumFoundation/Hepta/blob/2bb265f9f7833fe0b541e20337a75ad8a6c8a7c5/tools/hia_merge_source_history.py#L280) 的 stage 声明。

限定全仓调用点搜索遍历 4,195 个 Python 普通单链接文件，共 56,360,913 B、79 个匹配；结果页全部读取。搜索终态 coverage/traversal complete，无 unreadable、symlink/hardlink skip 或命中上限。这个覆盖声明只针对所选 Python 文件，不是所有类型文件或所有运行时路径的证明。

基本 stage 的静态展开来源包括：固定 behavior 的 472 个 stage_files、carrier 28 项、discovery approved 10 项、63 条 merged predecessor 关系及其 unchanged readers，再加 `_prepare` 明确依赖。集合有重叠，不能把这些数字相加当测试数；JSON 中记录的静态展开路径数也不表示执行资格。

## 逐选项映射

| 入口或选项 | 实际来源依赖 | 审查结论 |
|---|---|---|
| 默认共同路径 | Caller View：reader + v1/v2 fixture；Journal：完整两源、自己的 reader/fixture、原三源 Caller View、cold 两个 authority | 与 flags 分开检查；请求触发这些来源族时，必须在 stage 内可读。 |
| project_registration | registration SELF/SOURCE；原 current-generation 基础 reader | S 基础 stage 已具备这两个直接成员；原显式 SOURCE 要求保留。 |
| project_store_sources | 四个 Store/Journal 源、retained Store relation 与三个 authority；按请求再进入 unified、component、scoped、proof、matrix 等完整组 | 最小四源也缺自己的关系/authority；不能让依赖 stage 中未请求的组自动激活。 |
| project_qualifier_caller | 原 43 源 + additive 全13源及reader/fixture + Caller View/Journal/cold + qualifier fixture/proof reader/entry reader | 原失败已证实；静态比对识别 21 个额外必要路径。 |
| project_caller_entries | tests/hia_caller_original_preparation.py 和请求命中的原 entry 模块 | entry reader 是隐式必要成员，S 基础 stage 未包含。 |
| project_artifact_inventory | Artifact REQUIRED9 + cold.DEPENDENCIES4 | 九个显式成员之外，还需要 cold 两个固定 fixture。 |
| project_delivery_source9 | 原153文件 + SELF/FIXTURE/ENGINE + proof caller history | 153文件关系不包含新增 proof reader；25,975→24,953字节旧端点必须由它认证。 |
| project_native_cold_ci | 原 cold-driver/FileCapture、current-test、install-test 三个声明组 | 保留 required≤names 拒绝；原393完整source inventory满足要求，缺输入不应由stage补成合法请求。 |
| project_bootstrap_matrix | 原完整矩阵、matrix/pair两个fixture、deadline reader；当前matrix reader仍由明确后继关系绑定 | S已显式补入关键reader/两fixture；正常D数据端点不走新deadline fixture分支。 |

同名 JSON 保存各组的完整相对路径清单、声明文件的 Git/SHA 身份及精确代码位置。共同 reader 在所有常规投影之前按实际请求源触发，因此仅按“某个 flag 独有文件”补列表会漏掉间接依赖。

## 原 43 文件 qualifier 请求的确证缺口

原失败来自 [`CallerQualifierProjectionTests.setUpClass`](https://github.com/TrillionniumFoundation/Hepta/blob/2bb265f9f7833fe0b541e20337a75ad8a6c8a7c5/tests/test_hia_caller_qualifier_source_gate.py#L124)，实际参数是 `project_qualifier_caller=True`。完整日志和终态绑定见 `native-S-derivation-failure-public-v1.json/.md`：291 个方法已执行，但该类初始化错误使四个原方法未启动，原门禁失败。

[`additive_caller_gate_predecessors`](https://github.com/TrillionniumFoundation/Hepta/blob/2bb265f9f7833fe0b541e20337a75ad8a6c8a7c5/tools/hia_current_source_generation.py#L782) 明确要求：只要所选文件需要 additive 关系，就检查 **全部十三个来源文件**。[`hia_additive_caller_gate_history.prepare`](https://github.com/TrillionniumFoundation/Hepta/blob/2bb265f9f7833fe0b541e20337a75ad8a6c8a7c5/tools/hia_additive_caller_gate_history.py#L114) 同时绑定自身、固定 fixture、完整十三源及全字节 inverse/forward 回放。因此修复必须覆盖 `SELF + FIXTURE + SOURCES13)，不能只补最先抛错的 reader。

相对 S 的基本 stage 加原 43 请求文件，静态核对得到下列 **21 个额外必要路径**。它们全部实际存在于 S 的完整仓库；缺失发生在私有 stage 的物化范围：

- `tests/fixtures/hia_additive_caller_gate_sources_v1.json`
- `tests/fixtures/hia_caller_view_source_history_v1.json`
- `tests/fixtures/hia_caller_view_source_history_v2.json`
- `tests/fixtures/hia_journal_caller_source_history_v1.json`
- `tests/fixtures/hia_native_cold_caller_integration_20261127.json`
- `tests/fixtures/hia_native_cold_caller_relations_20261127.json`
- `tests/fixtures/hia_original_qualifier_source_domain_v1.json`
- `tests/hia_caller_original_preparation.py`
- `tools/hia_additive_caller_gate_history.py`
- `tools/hia_agent_proof_source_history.py`
- `tools/hia_caller_view_source_history.py`
- `tools/hia_journal_caller_source_history.py`
- `tools/qualify_hia_agent_journal_callers.py`
- `tools/qualify_hia_service_artifact_callers.py`
- `tools/qualify_hia_service_discovery_callers.py`
- `tools/qualify_hia_service_inspection_callers.py`
- `tools/qualify_hia_service_lease_callers.py`
- `tools/qualify_hia_service_read_callers.py`
- `tools/qualify_hia_service_slot_callers.py`
- `tools/qualify_hia_store_file_capture_callers.py`
- `tools/qualify_hia_store_transaction_callers.py`

其中 additive 部分是 reader、fixture 和八个未随请求带入的 qualifier 文件。此前口头更新漏写了 `service_read`，本逐路径清单为准确口径。其余成员来自 Caller View、Journal、cold、qualifier fixture、proof source reader 和原 class-entry reader。

[`hia_journal_caller_source_history.prepare`](https://github.com/TrillionniumFoundation/Hepta/blob/2bb265f9f7833fe0b541e20337a75ad8a6c8a7c5/tools/hia_journal_caller_source_history.py#L160) 会捕获完整两源 Journal 组，然后捕获原 Caller View 的三源组及其两个 fixture。[`proof_caller_source_predecessor`](https://github.com/TrillionniumFoundation/Hepta/blob/2bb265f9f7833fe0b541e20337a75ad8a6c8a7c5/tools/hia_current_source_generation.py#L622) 会读取自己的执行来源；[`cold.prepare`](https://github.com/TrillionniumFoundation/Hepta/blob/2bb265f9f7833fe0b541e20337a75ad8a6c8a7c5/tools/hia_native_cold_caller_history.py#L404) 还要求完整四项 cold 依赖。这些都是正常执行路径，不能通过忽略来源检查来避免缺文件。

## 请求集合与依赖集合必须分开

S 的 [merged wrapper 第487行](https://github.com/TrillionniumFoundation/Hepta/blob/2bb265f9f7833fe0b541e20337a75ad8a6c8a7c5/tools/hia_merge_source_history.py#L487) 使用：

```python
complete_names = sorted(set(names) | set(state.projected))
```

这改变了原 reader 接收的显式请求集合，有两个后果：

1. 调用者遗漏原 mandatory 成员时，stage 自动包含的同名支持文件可能把缺项补回，绕过原 `required <= names` 拒绝。
2. stage 里只是为了恢复数据而保存的文件，可能被误当作请求，从而激活原本没请求的 unified/scoped 等完整组。最小 Store 四源请求因此可能走到其它不完整组。

这是本只读审查从实际控制流推导出的独立问题。实现负责人随后报告，私有 S2 probe 已观察到两种 42 成员请求被自动补成合法 43 域；其新旧日志与最终修复仍需各自保存和绑定，不能把该消息视为本审查新执行了测试。

正确的修复方向是让 stage 包含 reader 所需的全部支持数据，同时让内部投影按**原请求 names**决定语义。不得通过把所有可选组无限加入 stage、放宽完整组判断或回退读取原物理根来掩盖问题。

## 保留原控制，补真实 current 对照

原 `tests.test_hia_caller_qualifier_source_gate` 共九个方法，其中四个属于失败的 projection 类。该类的固定断言针对保留的 Source2/D 数据域；当公开 API 开始正确返回 S 的真实 captures 后，不能为了迎合旧断言而把公开结果伪装成 D。

可接受的适配方式是通过已经认证的 `retained_source_root` 构造该历史测试的比较 fixture，原方法正文、固定 pin、43 域和所有断言不变；另用实际 S 的公开入口检验当前 captures、完整十三源、终态 byte/mode 与未选择但被依赖的文件。这两种证据必须标明不同范围。

应保留的原控制至少包括：

- `tests.test_hia_merge_source_history`：原十八个方法。
- `tests.test_hia_caller_qualifier_source_gate`：原九个方法。
- `Retained393StoreSourceTests`：**原八个方法**，最小请求为 `hia_agent_store.py`、`agent_journal.hepta`、`hia_execution_budget_native.py`、`hia_store_lifecycle_selection.py`。
- `RetainedProofCallerCompositionTests` 五个、`RetainedReleaseInstallerCompositionTests` 三个、`DeliveryProofCallerCompositionTests` 三个原方法。
- 原 `original393`：393 个方法、900 秒原限额、完整源码输入域，不能由一个稀疏视图测试替代。

## 另一个尚未执行的组合风险

[`original_source_view` 的 Source9/Artifact 互斥判断](https://github.com/TrillionniumFoundation/Hepta/blob/2bb265f9f7833fe0b541e20337a75ad8a6c8a7c5/tools/hia_current_source_generation.py#L2504) 没有列入 `project_bootstrap_matrix`。同时设定其中一个 early-return 域和 matrix flag 时，控制流会提前返回，使 matrix 分支未执行。

本次 79 个实际调用点没有发现这个组合，也没有为它启动新测试。因此它记录为静态组合风险，不冒充已执行漏洞或当前 CI 失败。后续若定义该组合，应明确拒绝不兼容的选择或实现受控组合，不能默默忽略一个已请求的域。

## 结论的边界

本报告覆盖公开八个入口分支和这里明确列出的来源依赖。它没有执行任意动态输入组合，也没有证明所有产品 import 的闭包，更没有新增机器码语义证明。所有 fixed pin、完整 inverse/forward 回放、实际文件 mode/symlink/缺失检查、callback 后的无回调终态重读都必须保留。

S 的原始失败记录保持有效；后继修复通过后，仍必须使用精确新身份重新跑完整原门禁。最终 F 的 formal、fresh cold 和发行物资格继续独立办理。
