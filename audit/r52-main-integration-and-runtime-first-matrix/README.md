# R52：主干合并与固定 Core/Runtime 组合的首次结果

本目录保存实际提交、完整原件和未结束状态。新候选 Core `ae8eec6f88bc1adce0f956c34593437206fa7100` 的首次 Cloud143 运行是 `53277014169`；本目录保留它的首次排队快照，后续仍沿同一原运行推进。新 Core/Runtime 整套发布资格尚未取得。

## 已完成的实际合并

双亲合并 `fcc0d859c77d15e91659aade167aee2d026e58aa` 合入实际 source map 子提交 `3d38a84b182ff83cc84b3385e6878b2311c7984a` 与 Core main `cc5541adf0df073aec3aee7b365f927320466792`。MAIN_SOURCE_MERGE_CARRIER.json 保留21份修改文件的完整前后字节、可逆区间、7,511条最终文件身份及待生成基线。

合并同时保留 source map 修复，接入 JSON 原文位置接口、模块声明、计数调用证明组织与 native terminal selection digest 严格校验。八份完整接口源码的审查显示现有 Runtime provider 已生成九个 expected 字段；实际新组合仍须完成自己的验证。

第一份 recipe 的 RUN.py 误指向旧分支，发布前已被识别并阻断。BLOCKED_RECIPE.json 与 BLOCKED_ENTRY_RECORD.json 保留原候选和事实；没有从它发布 seed 或执行项目生成。修复只改一行 RUN.BRANCH，另外八份 recipe 字节不变。原四项元数据检查结果保留，新第五项核对全部实际入口的分支、父提交、树、标记和 guard。五项检查在原180秒及3秒清理预算下用时3.944181秒，不涉及项目、native或形式化执行。

root 对实际六个修改 blob、四棵 tree、seed commit 和分支进行了全文回读。FIRST_SEED_PUBLICATION_RECEIPT.json、FIRST_SEED_COMMIT.json、FIRST_SEED_REF.json 保存真实发布结果。原143条生成命令和144/28/24/69项源码控制范围保持，另接入11项 JSON source position 源码测试。

## 已结束的首次原运行

| 固定对象 | 原运行 | 实际结果 | 适用范围 |
| --- | --- | --- | --- |
| 37c99 → 3d38 | 53272372392 | 生成与源码控制成功，whole 432.766秒/2040秒 | 该实际子提交源码；41 CLI native与22 source map native在此仅发现 |
| Core43 | 53263057690 | source79、compiler13、native146阶段成功；CLI69项57.137秒、无跳过 | Core43自身；完整原件见 CORE43_COMPLETE_ORIGINALS.json |
| b5ef/Core43 common | 53271436414，job164973186544 | 23阶段成功，包含原冷启动、语言与真实MCP/SSH生命周期 | 固定这对提交，不能授予整个产品矩阵资格 |
| b5ef/Core43 Mac no-default | 同run，job164973186698 | cancelled，API steps与logs_url为空 | 本次原页面确认hosted runner多次未接取，另有两条macOS arm64容量提示 |

SOURCE_MAP_ORIGINALS.json 内嵌39份完整原件，source-map-full-originals/ 引用实际原始证据tree。ROOT_EVIDENCE_REVIEW.py 只读校验九个完整对象和52个内嵌对象的字节、SHA-256、Git blob身份，以及Core43全部job/step终态、common固定source pair；没有重跑项目门禁。

RUNTIME_MATRIX_AND_CUSTODY.json 保存实际两条原run、完整job快照、已保存v0原包的完整校验和日志身份。RUNTIME_SUCCESSOR_UNBOUND.json 只是一份以b5ef为真实父提交的完整模板，child/tree/M/seed/branch均为空，ready=false。后继Runtime必须绑定ae8实际生成子提交。

Core43 JSON positions ZIP共26,631,405字节、1,097成员，已核CRC/SHA/Git并首次保存Library v0，返回属性与全文件SHA已核验。新的1,848,614,447字节native ZIP首次下载返回UNKNOWN且无文件引用；原结果完整保留，没有重试或宣称已保存。

Core194 source79与compiler13成功，六个形式化原件见R51；本次native观察68/145，继续原任务。八份source/compiler ZIP的完整保全交接也在本目录。

## 尚未闭合

ae8首次生成与后继同版本组合、Runtime剩余Rust/产品/Mac阶段仍待真实结果。随后取得的原job记录显示audited ARM和audited aggregate已成功；Mac all另行取消、0步骤，其独立原因继续读取，Mac aggregate为failure。H4021保持UNKNOWN；物理Mac R2/H4010原尾部缺1,534字节；sealed Worker、Android真机、客户端capability schema同步仍开放。没有修改procfd、AppArmor、namespace或安全策略，也没有从有限profile结果推定通用语言安全、全部后端字节证明或NDU净收益。

本次提交仅新增审计目录，保留全部54个既有审计条目及全部生产tree条目。原件复制提交自身使用CI跳过标记，以免审计分支的历史代码再次占用运行资源；所有实际产品提交的原资格检查照常执行。具体身份、取消原因、UNKNOWN和未结束状态见MANIFEST.json。
