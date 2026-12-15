# 原始记录与独立根侧核验 v12

观察：2026-12-15T00:21:51Z（用户时区 America/New_York）。上一快照为 `281d782a6e05ea80d2b52e836f810bf388188040`。

本目录保管实际原件和根侧核验，原件未作 JSON 重排。原报告中的高精度整数保留其原始十进制字节。主报告的 12 个既有大整数也已逐字保留。

## 本轮实际修改

十个模块补执行来源登记，ARM 夹具正确选择实际 contract 并接住原 CLI 的 SystemExit(2)，保留全部拒绝与发布断言。35 项标量、7 项身份和后继 15 项 ARM 各自精确来源已通过。94cb discovery 夹具冻结原 C703 方法作为独立参考；只对函数名、缩进与包导入作测试适配，其逆变换逐字恢复原 1,992 字节方法。原六个 discovery 方法仍待本轮执行终态。

统一作者生成已实际完成，0879 是 28ec 的20个真实生成差量；根侧已对两棵整树和全部差量重算。1242 的实际 construct/export 已通过，完整 cold/post 尚未通过。Runtime PR #470 已合并，但合并后独立 cold180 失败仍记录为失败。ordinary 原1830入口超时。新增独立安装输入 profile 的8项控制通过，完整隔离安装自重建尚未执行。

## 回读范围

原 ARM v1 Actions ZIP 为完整原包，根侧逐版本读出全部二进制、重算全 SHA-256/Git blob，并保管同名 ZIP；v2 保管完整官方日志、原 RESULT、独立完整成员清单和 stderr。v2完整ZIP在原Actions artifact，根侧已通过远端 reader 完整核验，未在本目录复制大包。native1242 和 Extended 的完整原件由各执行者保管；根侧公开本次直接读得的完整原报告/日志及整树复算，不声称又执行了它们的资格门。各历史 FAIL/UNKNOWN/SKIP 原样保留，未授权生产激活。

## 文件索引

`INDEX.json` 列出本批新增/更新文档与证据的完整长度、SHA-256和Git blob。索引不自包含，避免循环摘要。

| 文件 | 字节 | Git blob |
| --- | ---: | --- |
| [originals/runtime70d-prospective-merge.log](originals/runtime70d-prospective-merge.log) | 1336172 | `d6f9e623222a02af09ef33e0b64ef1c2db3c3a0f` |
| [originals/runtime70ff-native-failure.log](originals/runtime70ff-native-failure.log) | 149406 | `7f3d0c5d449c3ed02e2e432182877464c9e4413f` |
| [originals/runtime70ff-cold.json](originals/runtime70ff-cold.json) | 135589 | `484a10c6c38515f8e872c11ac57d987775bff404` |
| [originals/runtime70ff-owner.json](originals/runtime70ff-owner.json) | 2614 | `b0eb2aa53fc63353f838f37f30eeff0aab76e023` |
| [originals/runtime70ff-phase-index.json](originals/runtime70ff-phase-index.json) | 19063 | `43437ea9f4635ffa38c016625731cfd816f503c8` |
| [originals/native060-normal-prepare-result.json](originals/native060-normal-prepare-result.json) | 44460 | `a1959cc6e4ce372d8b53fd6547b7dbd33b9c910f` |
| [originals/native060-normal-prepare-inner.json](originals/native060-normal-prepare-inner.json) | 39863 | `fa721a1e8d6a266c87a3f6f7bfe6e3f9211b5935` |
| [originals/native060-normal-prepare-readback.json](originals/native060-normal-prepare-readback.json) | 3293 | `37e3f1357c7669611ea70d8bdd7acf98442fb981` |
| [originals/native1242-construct-export-v2.log](originals/native1242-construct-export-v2.log) | 39652 | `a4cf6da2e08304f4ca7da2978ffca8f212a0623f` |
| [originals/unified28ec-generation-result.json](originals/unified28ec-generation-result.json) | 253132 | `b5716d2ee6ab4fafcda993b0b5eb72fccf7a784f` |
| [originals/unified28ec-generation-readback.json](originals/unified28ec-generation-readback.json) | 126719 | `11d35b131bcc7f359f1215a6794be6fe9e4e74b9` |
| [originals/unified28ec-generation-v2.log](originals/unified28ec-generation-v2.log) | 165062 | `a6efd68397a87caba6a0c720137183e78a356a2d` |
| [originals/binding-repair-v1.log](originals/binding-repair-v1.log) | 40680 | `3d887e7c0f7457f10ff66c0b1764e6868b39282e` |
| [originals/binding-arm-fixture-v2.log](originals/binding-arm-fixture-v2.log) | 38133 | `5a2773b6d73a0629a81c679651ea6c64f3950d02` |
| [originals/core03-smoke-result.json](originals/core03-smoke-result.json) | 3617 | `d488e0533f22033acb6e86d896c0ceb7f58fb3b4` |
| [originals/ordinary1830-timeout-result.json](originals/ordinary1830-timeout-result.json) | 9637 | `4ea1b69f8d86e53e0f45c2c96f1aea4cf72100a9` |
| [originals/ordinary1830-timeout-owner.json](originals/ordinary1830-timeout-owner.json) | 1492 | `5ca5ec6ce72ea2f51d2a5868b7d841416ff9c45f` |
| [originals/core03-installed-input-inventory.json](originals/core03-installed-input-inventory.json) | 8989 | `6c41c0cc44c666699122fc3ea175ce47eb780683` |
| [originals/binding-v1-RESULT.json](originals/binding-v1-RESULT.json) | 4099 | `914802d29fc80a9c58dc821585ee8320a82d7146` |
| [originals/binding-v1-ARTIFACT_READBACK.json](originals/binding-v1-ARTIFACT_READBACK.json) | 3155 | `f3d525cb1ab3584e572744d12050b72f495714ca` |
| [originals/binding-v1-scalar.stderr](originals/binding-v1-scalar.stderr) | 7217 | `fe97cb2c2d140be6e9180cd4c14f24b49dc618b8` |
| [originals/binding-v1-identity.stderr](originals/binding-v1-identity.stderr) | 1640 | `6edf17e51be638526e2c5b83fb1cb34098905a27` |
| [originals/binding-v1-arm.stderr](originals/binding-v1-arm.stderr) | 5855 | `b113a3d35000ec0e51ad34323b3c37aa14903583` |
| [originals/binding-v2-RESULT.json](originals/binding-v2-RESULT.json) | 2420 | `4501697a6342c5c3a36cedfb87db33bf0d9ef528` |
| [originals/binding-v2-ARTIFACT_READBACK.json](originals/binding-v2-ARTIFACT_READBACK.json) | 1846 | `98fe4304ac4a542cf218285196b9922604e5b9a4` |
| [originals/binding-v2-stderr](originals/binding-v2-stderr) | 3042 | `05a455b29563e314f47e811ab090c24d9e7125f9` |
| [root/MODULE_BINDING_REPAIR.json](root/MODULE_BINDING_REPAIR.json) | 2470 | `bc10bc5eddc8ef9be9c1c9a32c0cc964ec2699ae` |
| [root/NATIVE_1242_TREE_REVIEW.json](root/NATIVE_1242_TREE_REVIEW.json) | 1756 | `08736a1fd68183e7af2ab2034c61033e2fe03e2b` |
| [PROGRESS.json](PROGRESS.json) | 27523 | `48ecce1324b3d87e3534d4f69f977f140cf59a69` |
| [root/UNIFIED_GENERATED_TREE_REVIEW.json](root/UNIFIED_GENERATED_TREE_REVIEW.json) | 3582 | `869fcb1b35616ae7aeb194fc0616d7ab81bb8350` |
| [root/DISCOVERY_REFERENCE_INVERSE.json](root/DISCOVERY_REFERENCE_INVERSE.json) | 548 | `145c5c5e31dea753090c59e50f48feb6f06ed593` |
| [originals/binding-v1-actions-original.zip](originals/binding-v1-actions-original.zip) | 1977865 | `03bed42e66a82ad9a4437f55d08a7de72c0cdf3b` |
