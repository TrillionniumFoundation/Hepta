# Exact F：原 393 项来源门禁的独立完整数据复核

## 结论

精确发布提交 `e7b6c509119027c7d52e5535572a7960104dd9ae`、树 `df55170832314540cc111454fdc7a3efc2bee802` 的原 `.github/workflows/hia-original393-current-test-custody.yml` 四个 run 块全部通过。原 **47 selectors、393 方法、900 秒内层预算**保持不变；完整 stderr 中实际出现 **393 个唯一方法，393 ok，0 skip、0 error、0 failure**。

两个原前置来源控制块分别 **8/8** 与 **41/41**。在本次工作流三个测试日志之间再次去重后，共 **442 个唯一方法全部通过**。442 是 8 + 41 + 393，不表示 393 的原门禁被换成别的分母。

本复核只读取已经完成的输出，不重新运行测试、HIA、Lean 或产品，也没有读取正在修改的 live source。此前 S2 的 Python 3.14.4 结果没有继承到本次 F。

## 实际执行身份与预算

| 项目 | 实测 |
|---|---|
| 源提交 | `e7b6c509119027c7d52e5535572a7960104dd9ae` |
| 源 tree | `df55170832314540cc111454fdc7a3efc2bee802` |
| 唯一父提交 | `ad8605ddc82c1737cb5e50345b03552411056ad0` |
| operator host / job | `rog` / `1a255d3c2aa-e37d-1c6eb` |
| 权威终态 | succeeded，exit 0，无 timeout，完整且持久化输出 |
| Python | 实际 **3.14.10**；原 workflow 要求 **3.14.10** |
| 工作流总预算 / 实际 | **1200 秒 / 107.79591724200873 秒** |
| 原 393 子门禁预算 / 实际 | **900 秒 / 56.60592289298074 秒** |
| unittest 自报时长 | **56.099 秒** |
| 最终进程归属 | 每块和最终结束均观察到 ECHILD；无剩余直接子进程 |

这是 operator 上执行原工作流的证据，`github_actions_execution=false`，GitHub run ID 和 attempt 为 null。没有把该 job 表述为 GitHub Actions run。

## 全文件读取，不使用截断片段

原内部 `result.json` 实际为 **13020344 字节**，完整读取并严格解析；拒绝重复 JSON key 和非有限数值。每次读取检查 regular single-link 文件以及读前、读后的 descriptor identity，原文件保持不变。

| 原证据 | 字节数 | SHA256 |
|---|---:|---|
| 外层 `RESULT.json` | 18964 | `cbc67146c9959d16bc2e3a64e3e03d0ab9b90a05da10ff5a60ea114cdea152a9` |
| `tmp/hia-original393-current-test-view/result.json` | 13020344 | `e14ea1421fc33bc306bc4aa304a7fe5845aad8a50b37ccfedfa1ddf0d4377338` |
| 同目录完整 `tests.stderr` | 83436 | `1e63fdff2a02d85bb11f4cefa8a8d69049ebacee0ac2898076c079a4793ff72f` |
| `INPUTS-before.json` | 2755565 | `dc842ccc5dda6797b504c3289f531d28e1390f6d52f57a7d342a5040333baf7d` |
| `INPUTS-after.json` | 2755565 | `dc842ccc5dda6797b504c3289f531d28e1390f6d52f57a7d342a5040333baf7d` |
| 8 项控制块完整 stdout | 1937 | `02fcd8a4a7b4146249261eb0a51b9bf7b9bc7d6655a9f934a2df4727ee6c2fdc` |
| 41 项控制块完整 stdout | 9138 | `5f8b177ff0777087d49b996b7d75ccf6c1ec58d9ddbb0f38b600301f24211eec` |
| 独立 `verifier-independent-review-v1/DATA_REVIEW.json` | 138949 | `7729d4e965fc6136b4f8a4d22c0273511eafa3c7c2288db2a71aca2022749741` |

393 个方法 ID 按原执行顺序，以 UTF-8 每行一个 ID、末尾 LF 编码，其 SHA256 为 `0d372e45d901ee5f9e76048533a6f78a4484b67b728a48842a20dd6382d3aae0`。完整序列及各来源检查明细保存在独立数据复核文件；配套公开 JSON 包含全部原 selectors、46 个模块的完整 current/original pins 和模块分母。

## 原 393 项模块分母

| 原测试模块 | 唯一方法 | 通过 |
|---|---:|---:|
| `tests.test_hia_artifact_caller_source_history` | 10 | 10 |
| `tests.test_hia_caller_diagnostics_admission` | 3 | 3 |
| `tests.test_hia_caller_terminal_admission` | 2 | 2 |
| `tests.test_hia_caller_terminal_readback` | 2 | 2 |
| `tests.test_hia_cold_caller_selection_history` | 10 | 10 |
| `tests.test_hia_cold_compiler` | 10 | 10 |
| `tests.test_hia_cold_native_transport` | 8 | 8 |
| `tests.test_hia_cold_native_transport_controls` | 1 | 1 |
| `tests.test_hia_component_cold_readback` | 10 | 10 |
| `tests.test_hia_component_input_custody` | 15 | 15 |
| `tests.test_hia_cost_artifact_caller_admission` | 3 | 3 |
| `tests.test_hia_current_caller_source_history` | 7 | 7 |
| `tests.test_hia_current_component_authoring_history` | 5 | 5 |
| `tests.test_hia_current_store_broad_cold` | 20 | 20 |
| `tests.test_hia_current_store_source_history` | 11 | 11 |
| `tests.test_hia_current_terminal_admission_history` | 7 | 7 |
| `tests.test_hia_evaluation_caller_admission` | 3 | 3 |
| `tests.test_hia_evaluation_caller_capture_history` | 8 | 8 |
| `tests.test_hia_evaluation_cold_source_history` | 13 | 13 |
| `tests.test_hia_evaluation_window_history` | 14 | 14 |
| `tests.test_hia_history_fixture_custody` | 11 | 11 |
| `tests.test_hia_installed_evaluation_source_history` | 11 | 11 |
| `tests.test_hia_integrated_caller_history` | 10 | 10 |
| `tests.test_hia_integrated_caller_source_admission` | 8 | 8 |
| `tests.test_hia_native_cold_caller_integration` | 3 | 3 |
| `tests.test_hia_native_cold_caller_physical_history` | 17 | 17 |
| `tests.test_hia_native_cold_caller_sources` | 7 | 7 |
| `tests.test_hia_native_cold_ci` | 12 | 12 |
| `tests.test_hia_native_cold_composition_history` | 9 | 9 |
| `tests.test_hia_native_cold_custody_readers` | 8 | 8 |
| `tests.test_hia_native_cold_original_fixture` | 6 | 6 |
| `tests.test_hia_native_result_caller_history` | 9 | 9 |
| `tests.test_hia_release_contract` | 13 | 13 |
| `tests.test_hia_scoped_caller_admission_history` | 15 | 15 |
| `tests.test_hia_scoped_caller_source_history` | 8 | 8 |
| `tests.test_hia_scoped_evaluation_cold_admission` | 11 | 11 |
| `tests.test_hia_scoped_store_diagnostic_history` | 7 | 7 |
| `tests.test_hia_service_bootstrap_caller_admission` | 3 | 3 |
| `tests.test_hia_slot_cold_selection_history` | 9 | 9 |
| `tests.test_hia_slot_integration_component_history` | 8 | 8 |
| `tests.test_hia_store_file_capture_native_readback` | 10 | 10 |
| `tests.test_hia_store_native_delivery` | 3 | 3 |
| `tests.test_hia_store_source_history` | 16 | 16 |
| `tests.test_hia_transport_history_views` | 9 | 9 |
| `tests.test_hia_transport_native_cold_source_admission` | 6 | 6 |
| `tests.test_hia_worker_install_owner_generation` | 2 | 2 |
| **合计** | **393** | **393** |

47 个选择器映射到 46 个模块，是因为同一模块可以按不同测试类选入。复核同时确认了 selector 集合、顺序、实际 argv 与方法 ID 的覆盖关系。原选择器 owner `tools/qualify_hia_current_source_generation.py` 的 Git blob 仍为 `bbf7250d1cca9dd662303114848cf3df444d9837`。

## 当前来源与历史测试视图的区别

本次完整 F 源有 **9323 个唯一文件、600118544 字节**。前后 manifests 逐字相同，全部 byte hash、mode、Git HEAD/tree/index 保持一致。内部 original393 的完整物理 capture 与实际 after capture 也有相同的 9323 项，逐项对应独立的完整 F manifest。

同时，393 门禁按原协议建立了历史测试视图。这份视图有 9323 个文件、599875697 字节；它不能被描述成当前物理工作树。复核确认：

- 全部 **46 个 physical test module pins**与完整 F manifest 相同。
- 全部 **46 个 original test module pins**与完整 materialized historical map 相同，原 qualifier 报告 `all_original_test_modules_byte_identical=true`。
- 六个 current physical 测试模块确实与其被执行的 original 历史版本不同，相关完整来源关系得到记录，未抹掉这一差别。
- 嵌套来源记录中 68 个完整 inverse/forward 标记为 true，10 个终态重读标记为 true；current product/whole stack、物理 capture 改写和原方法修改的声明均保持 false。

本次独立复核比对的是完整保存的模块 pins、历史物化 map、current capture 和原始测试日志；没有另行导入或执行历史或当前源文件。

| 具有历史投影的物理模块 | F physical：字节 / SHA256 | 原执行视图：字节 / SHA256 |
|---|---|---|
| `tests/test_hia_caller_terminal_admission.py` | 25651 / `b1659db0fde6e9b2f311131bcd2a498b30e6092f2bd33e296dd4cdb0d64fd9bc` | 25358 / `b0ce7bfa05dfd2dab3b56680b6905bc2474c364d6130d258dbd7cf862ea5c14d` |
| `tests/test_hia_caller_terminal_readback.py` | 24760 / `10036266fdaf1ffaf86f3f2bde39f92086e6035cebe133ebe000eec26934f533` | 24469 / `c5ae2494c8f2573a9a1fd5d34d34e02445e75398477f904c6e2b7a6ecfb4aa5b` |
| `tests/test_hia_cold_compiler.py` | 9891 / `9c76304d2ccaaf68a112a663046098ad0ec1032b5a9e831dc3b82d39abf342ba` | 9725 / `4534eb389b79e6983a04f5a0ac3f64f8aa062a8fd308ee9f8751e353906d2596` |
| `tests/test_hia_native_cold_caller_physical_history.py` | 19766 / `69626339298dbe55c35b19ecf8474f3418e354b38b6f28e0665be60f0b5f35c1` | 19481 / `dd94005be07817479bbe75a53a0b1127078210c13257f29d27e6e2fe34355461` |
| `tests/test_hia_native_cold_ci.py` | 16296 / `5861cf4272985e830bad2bf946aedc506eb082860f000b47386d01bfc215071a` | 16027 / `8e714013a25b171f762af7740566f0d77ace3617c6987aa84f57ca942be6449a` |
| `tests/test_hia_service_bootstrap_caller_admission.py` | 11756 / `dcc0969d4d462f6b5a117caf6e14b384c6854bdb831b105c8b7d47abf2d99813` | 11759 / `bb1d072561fcad07c6736a529560d4103e81ef7f5e8d2e1c85feac990336e3d8` |

## 保留的资格边界

本结果属于 **EXPLICIT_RETAINED_393_SOURCE_CONTROL_DOMAIN**。原报告中的 `physical_current_source_qualified=false`、`current_product_execution_qualified=false`、`whole_native_stack_qualified=false` 原样保留。它证明完整原来源控制域在精确 F 上按协议重放通过，不能把历史测试视图的执行扩张为整个当前原生产品或全部设备的执行资格。

同一 F 的另一项 current-caller 工作流已失败；这份 393 PASS 没有消除或覆盖该失败。新的修复必须以新的精确身份独立重验。
