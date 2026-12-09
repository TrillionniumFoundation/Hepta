# AUTHOR v1 写集失败与 v2 最小修正依据

原作业保持 **FAILED / exit 1**。两条外层命令退出 0、原 61 次 preseed、14 次作者调用与 54 项控制完成，并不能覆盖终态源域失败。只读诊断单独完成，两次完整源码观察相同；它只保存证据，不把原失败改成通过。

## 138 项实际写入的来源

| 原声明/实际调用 | 路径数 | 核验关系 |
|---|---:|---|
| 三个完整 Worker protocol 的生成循环 | 82 | 原固定协议名称、17 个 STAGES、manifest/owner/entry 输出声明；原 `--check` 全字节比对 |
| Worker 原 15 模块序列中的其他输出 | 25 | 生成及检查原始 stdout 命名输出一致，额外 TSV 绑定固定 TABLE 和相同 SHA |
| 三个 phase 及完整 catalog/metadata | 8 | 原 `source_outputs` 明确声明，原 `--check` 比较所有输出，包括三个 JSON |
| 两次 construction / bootstrap 生成 | 13 | 原 main 保留全部两次生成和完整 byte equality |
| Release recipe 与 read adapters | 6 | 原 `publish` 与 `--check` 完整比对 |
| main 直接写出的 source list、两个 gate、native Support | 4 | 固定输出声明、两个 gate 检查、native producer stdout 和完整源映射 |

以上合计 138 个路径，与实际 26 个内容变化加 112 个内容相同的物理重写严格一致。该对应表是可审计的来源说明；v2 的允许集合不由实际改动名单生成。

## 两条允许内容变化的新路径

### docs/HIA_WORKER_MANIFEST_CURRENT_RECORDS.json

Protocol 02 manifest_spec is the literal HIA_WORKER_MANIFEST_CURRENT_RECORDS path. generated_files returns the complete canonical spec with its policy and table; original generator writes it and original --check compares its entire bytes.

实际生成内容：`319146` bytes，SHA-256 `4725ce4b1f72e9357741b2b6c4ce19f3b9a31517d6cacb9527a045438ae7af1a`。

### examples/hia_bootstrap/cold_report_admit.hepta

Original main renders gate_text once and writes both fixed roles cold_report_admit and source_release_cold_admit. Both original actual --check calls completed, and original wrapper verified entire alias bytes equal.

实际生成内容：`366533` bytes，SHA-256 `deceb65923158b21a80732d3e17d4488d4fb0de870da26fe9e0289440dadffb8`。

## 五条仅允许物理重写的路径

下列文件仍须与原始输入逐字节、完整 SHA、文件模式一致。它们只获得 inode/mtime/ctime 等物理状态可变化的例外；任何内容变化仍然拒绝。

- `docs/HIA_ARTIFACT_PAGE_MANIFEST_RECORDS.json`：Original Worker module explicitly invokes the legacy-scheduler-64k-v1 Page profile, then the current profile. The legacy profile maps MODEL_PATH to this file, writes complete canonical spec, and --check compares the full bytes. Current source kept the original legacy body. 原始及实际 SHA-256 均为 `aa9aebbe74bb945d9899d121ddd4674f19b48e1725e0798e786a3053e53f6da3`。
- `docs/HIA_CORE_COMPANION_WORKER_MANIFEST_RECORDS.json`：Original MODULES includes generate_hia_core_companion_worker_manifest. Its fixed MODEL_PATH is written by main alongside source and table, or fully byte-compared by --check. Both raw Worker streams report the unchanged exact SHA. 原始及实际 SHA-256 均为 `74445dff7ce545d99eee4c65ceaa26780e6ebb1362a0a94cca68d3fe66a310b1`。
- `examples/hia_bootstrap/cold_plans/base.json`：source_outputs has the fixed base/reference-names/reference-core composers and unconditionally emits each plan.describe JSON. generate writes all outputs when check=False; check=True compares every complete JSON and plan byte value. Actual original check reported changed=[]; complete observed bytes equal original. 原始及实际 SHA-256 均为 `44cec034ff46358d4eae4418922f6796c9f28b0673bbd30d25a178f1d96aca2f`。
- `examples/hia_bootstrap/cold_plans/reference-core.json`：source_outputs has the fixed base/reference-names/reference-core composers and unconditionally emits each plan.describe JSON. generate writes all outputs when check=False; check=True compares every complete JSON and plan byte value. Actual original check reported changed=[]; complete observed bytes equal original. 原始及实际 SHA-256 均为 `1eeebac1a4d01ae02fe6dc789dd131537fde6b2d7b3f6bf2ffd41986333b0f41`。
- `examples/hia_bootstrap/cold_plans/reference-names.json`：source_outputs has the fixed base/reference-names/reference-core composers and unconditionally emits each plan.describe JSON. generate writes all outputs when check=False; check=True compares every complete JSON and plan byte value. Actual original check reported changed=[]; complete observed bytes equal original. 原始及实际 SHA-256 均为 `177450355115da44a26f18ebc5a6ac9d4d0a6173d54758e43aa0715c3ab69a91`。

## v2 不变的约束

原 1926 条 native authority 和两条 build-plan 内容写集保持不变，只增加上面两条已声明内容输出；物理写集再增加五条仅允许相同内容重写的路径。其余所有文件的完整内容及物理身份继续核验；原私有 Git 的小文件、全部对象、七个 bootstrap roots、固定协议输入仍完整封存。

使用新的 v2 目录从原 9445 文件静态输入重新 PREPARE、重新 HOST，再执行原完整 61 次 preseed 与 14 次作者调用。保留 1200 秒共享预算、各原内层 30/120 秒、3 秒清理、54 项控制、所有原安全/容量约束。旧失败目录不作为新的干净输入。

完整逐项前后 SHA、原作者源码 SHA、具体函数、原始 request/receipt/stdout 绑定和 138 项对应表在 WRITE-PROVENANCE.json；本报告不表示 cold、native18、完整 release 或 Worker 已合格。
