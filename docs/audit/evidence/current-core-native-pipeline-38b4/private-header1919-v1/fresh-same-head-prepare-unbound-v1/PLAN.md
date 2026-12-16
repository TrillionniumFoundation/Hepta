# 1919 正常构造前置：固定包子来源的 fresh61 与正常11

本稿没有激活运行。`HEAD`、`TREE`、`SOURCE_COUNT`、`SOURCE_BYTES` 及 workflow 的源码 ref 仍未绑定，启动前拒绝。最终输入须为 Platform 对实际 `33ef0d377ebc55139013836de906d718ae2c94f9` 运行 package writer/check/8 controls 后，保存全部三个真实产物的公开子提交。

## 必要性和唯一顺序

1. 固定实际 package 三输出子提交，完整核对 tree/mode/bytes，保持原 1919 HIA authority 和普通 127 域。
2. 在该提交自己的完整物理 checkout，以现有 `tools.hia_native_cold_preseed` 进行 61 个原生调用，得到新的七根、六产品及真实 `helper_source_head`。这是此 HEAD 的前置生产，不修改或重标旧 1900/1917/1918/188b 的记录。
3. 在同一 HEAD，用现有 `tools.hia_private_header_core_pipeline_native_prepare` 进行原 11 步。`base_commit` 必须等于该 HEAD，两个 changed lists 必须为空，最终整树及 Git 状态也必须保持。
4. 完整读取这次 61+11 的全部原件后，绑定原 `tools.hia_native_cold_construct` 与 `tools.hia_native_cold_export`。构造 7 阶段，导出 mode 0/1；构造及导出必须使用同一 preparation 和同一 HEAD。
5. full-cold 是独立后续。本稿不触发 cold、不部署、不初始化安装目录、不调用已拒绝的 installed 诊断。

`tools/hia_native_cold_preseed.py`（Git `90079799b03378fd17cbe6b9264490a6a816c438`）实际读取 Git HEAD，承诺在 owner derivation 的 `helper_source_head`。`tools/export_hia_native_cold_bootstrap.py::check_owner_derivation`（Git `939b372fb9b390467940e8960c4a8bae0a2832ef`）检查该字段等于 `Source.head`。原构造观察器 `3b47f1d86e4d491bf186dd8686a2ebfe110cc8a2` 还完整固定实际 normal 的 before/after tree 及零变化。

产品 `hia_native_cold_construct.py` 自身从实际 source/plan 读 authority/安装清单，不硬编码 1914；它不构成跳过上述完整 provenance 检查的许可。本稿保留最终普通链的严格 same-HEAD 要求。

## 来源与机械差分

基础是已实际完成 1919 生成性 normal 的观察器 `f7c4f03ba5056505bbec27d8136223263d42031d`。原 15 个保留函数逐字不变，包括 capture 的完整物理清单与三个精确同字节 writer 协议。删除的是旧 1900 原件的恢复逻辑；替换为原 fresh observer `59a684fa86d4f326e3806629464c4270a5bca14c` 的以下四个完整函数，全部逐字复制：`download_bound_zip`、`project_original_roots`、`validate_fresh_preseed`、`run_fresh_preseed`。

原 fresh61 调用前后检查块只因新版 capture 已持有首次物理表，将二次 capture 的 `original=True` 改为 `False`；全源 bytes/模式和独立完整 physical snapshot 仍必须前后完全相等。旧 1919 normal 的 finally（5219 B）及原 exit（连同 finally 共 5276 B）分别保持；它们之间只增加一个更严格的整树零变化检查。完整有序差分可逆回原 49035 B。没有删去基础观察器的 source-control gate；该基础本来只运行正常11，不声明历史72控制或任何旧 native 资格。

原 7 根固定运输件及 2059 B receipt 保持，只有七个 locator 路径换为新输出目录，并完整逆回原 receipt。原61个有序调用、16个HIA输入、6个产品、7个历史根和两项真实根派生全部复核；`helper_source_head` 必须等于新实际 HEAD。

## 不变预算和运行边界

- fresh61 与正常11各沿用原 1347 B 所有者：600 秒、TERM 3 秒、KILL 3 秒；两份原代码均全文核同。
- 每个 preseed 原生调用30秒；正常模块各120秒；native contract producer30秒。
- 原 Linux x86_64 / CPython3.12.12、固定依赖、单 CPU affinity、nice10、30分钟 workflow/25分钟 step 不变。
- workflow 只读权限，固定 actions pins，独立 source/audit/output，always 上传完整原件并含隐藏文件。
- 任何首次失败/部分产物都保留；不自动重启。源码/实际输入改变、UNKNOWN 或清理不完整均不能得到 PASS。

## 真实构造与导出命令

下列 `FINAL_HEAD`、`SOURCE`、`FRESH_PRESEED`、`PREPARATION`、`BUILD`、`EXPORT` 均由固定运行的实际目录及公开输入身份确定，不能用旧报告替换。

```text
python -B -m tools.hia_native_cold_preseed --source SOURCE --output FRESH_PRESEED --root-receipt ROOT_LOCATORS
python -B -m tools.hia_private_header_core_pipeline_native_prepare --source SOURCE --base FINAL_HEAD --preseed FRESH_PRESEED --output PREPARATION --ndu-profile current-base-ndu-v1 --source-phase-profile current-source-length-frame-v1 --qualification-factory-profile current-word-factory-v1 --reference-vm-profile current-guarded-word-v1 --core-components-profile current-budgeted-core-components-v1 --core-pipeline-profile current-core-native-pipeline-v1 --private-header-profile private-header-core-native-pipeline-v1
python -B -m tools.hia_native_cold_construct --source SOURCE --head FINAL_HEAD --preparation PREPARATION --preseed FRESH_PRESEED --output BUILD
python -B -m tools.hia_native_cold_export --source SOURCE --build BUILD --preparation PREPARATION --output EXPORT
```

构造维持原 packer30秒、内部180+3、构造 observer360、外层480；导出两个 mode 各60、外层180。当前实际 `33ef` 的 build-plan Git `4318f3aa91f02a205c825fcdf9eccae7b52e24f9` 为7阶段/5049节点/77 publication/53个 flags1安装资产/最大40 imports。这些须在最终子来源再次按完整 bytes 核对，不能借用旧1900的4955/50。三个 current-budgeted-Core raw-flat 已是该计划的实际发布项；它们不等于128 normal `COMPONENT_PRODUCTION` 或通过 full-cold 的证明。

新 128 正常 `COMPONENT_PRODUCTION` 仍只能由自己的普通生产链生成。已有 audit experiment schema 不作为正常输入。本前置及构造结果也不自动授予 whole-cold、Worker、安装、部署、全语言自举或编译器正确性资格。
