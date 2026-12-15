# HIA 整套 core 闭环计划

检查点V16。以下为当前结果与执行顺序；原CORE退出条件完整保留。组件结果绑定各自来源，不转移为整套产品资格。

## 当前实际结果

检查点 V16。原始记录按 UTC 保留，用户时区为 America/New_York。已核主线为 Hepta `9821f0f6`、Runtime `7616e33b`。Hepta 新主线仅改文档；Runtime PR471 已通过原始验收并合入主线。**整个 HIA 原生产品仍未闭环。**

| 工作 | 实际结果 | 剩余问题 |
| --- | --- | --- |
| 原生构造/导出 | aa912 原始构造7阶段、48产品、4,751节点通过；导出1,913文件/350,589,660字节，2,037原成员完整读回 | 完整cold、普通发布、安装后重建须分别通过 |
| 完整原生cold | 原49483320956失败：内部owner在180.001852552秒返回timeout，清理0.038111029秒；外层360秒观察器未超时，源码前后相同。B0—B3、M1—M3文件存在，目录有34 journals、31 archives | 完整链未通过；3阶段无archive，26阶段未开始。分析原记录，在原180+3秒、2 workers及完整覆盖下削减真实工作 |
| 普通1,913入口 | 固定实际五输入、物理回调及私有构造器视图已实现并与aa912/AArch64组合；原25项为24 PASS/1 ERROR，误读source_identity.files已修复 | b548的原26门排队。a489别名修复新增1项六文件切片检查通过；原完整27门49489975645排队，不能预记通过。实际五supplier、13资产及新368-component C6仍需闭合 |
| AArch64 | 57f的51项源控、34项对象准备、原ARM两项CI均通过；原生34场景包含354次完整u64正向调用及27个预期拒绝。140命令、280原始流、904原文件独立核对 | Linux hosted ARM VM有限执行；physical_device_execution与hardware_attestation仍false，无全后端refinement或全平台产品资格 |
| Runtime PR471 | 原audited成功：cold170.493000955秒，11外层/38阶段/5,049内层，语言1,242、typed installed3、typed Agent3、实际MCP/SSH/native owner117；两组Rust通过，10/10原检查成功，已合并7616 | Python宿主、Worker JSON/journal等职责仍存在；旧配对不覆盖更大的1,913来源，也不代替合并后自动CI |
| 主线I/O组合 | 58062c保留f9功能，正常contract已实际生成，53项来源检查通过、零skip | 原cold49484996190排队；通过后才继续匹配Runtime配对，并保留新主线文档 |
| 安装后重建 | 旧1,889输入pin/mode全部核对；原install/verify成功，rebuild在嵌套namespace前置失败。观察器修复保留1,830+3和内部1,800秒隔离 | 61片原件只有31片公开；远程宿主报错，UNKNOWN请求未重发。289/373成员完整；84项缺失/不完整，已知源码仅匹配4项，不能用新机器码替换旧原件 |
| 默认CI及整体 | aa912对应正常contract、生成、语言inventory和git diff步骤通过；9条默认workflow最终8 FAIL/1 PASS | 发布根关系、普通入口、包/CLI/注册、完整Worker、形式化证明、NDU净收益及全设备交付仍OPEN |

原始运行：[构造/导出](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49472858864)、[完整cold失败](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49483320956)、[AArch64两项CI](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49476282240)、[Runtime audited](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49467933533)、[Runtime两组Rust](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49467934077)、[已合并PR471](https://github.com/TrillionniumFoundation/hepta-runtime/pull/471)。

完整证据：[AArch64原ZIP、报告及数据读取器](https://github.com/TrillionniumFoundation/Hepta/tree/ab3e0525aab19a8bb205663d1ad4c1770bd886f3/docs/audit/evidence/aarch64-profile-v2-native-original-38b4)、[aa912构造/导出成员核对](https://github.com/TrillionniumFoundation/Hepta/tree/2617070f5a52528e969efc893cb8011657e5d898/docs/audit/evidence/native-aa912-construct-export-actions-38b4)、[cold原失败资料](https://github.com/TrillionniumFoundation/Hepta/tree/394f4d49706d90bcf2130eff4d716d2693f67585/docs/audit/evidence/native-aa912-full-cold-post-actions-38b4/readback)、[Runtime原Rust/合并资料](https://github.com/TrillionniumFoundation/hepta-runtime/tree/42c936f0b6000c87bf7f121ccd90e7941b9654d9/docs/audit/evidence/runtime-pr471-rust-and-merge-38b4)。

当前机器记录：[PROGRESS.json](evidence/root-composition-review-38b4-v16/PROGRESS.json)。完整Git清单、重点人工审查和真实运行相互核对；文件数不是完成百分比，也没有声称逐行人工阅读所有历史版本。原FAIL、HOLD、UNKNOWN、SKIP及未执行阶段保留。

没有创建每小时续研任务。当前本地执行面离线，远端Git与已有CI可用，继续推进原件分析、源码修复和原始验收；没有宣称已持续40小时或全部完成。


## 接下来执行的闭环路径

| 项目 | 工作与完成条件 |
| --- | --- |
| CORE-01 普通入口 | 完成当前五supplier、13资产、新C6及物理回调，当前源控和原1,830+3入口真实通过 |
| CORE-02 原生cold | 解码原失败的节点、收尾/归档与资源时间，保持60阶段、479,890计划节点、2 workers及180+3；优化真实工作并验收同源cold/post-bootstrap |
| CORE-03 安装后重建 | 恢复确切原输入；仅暴露安装内容，在原隔离边界完成自身重建并核完整产物；旧1,889与当前1,913分别验收 |
| CORE-04 Runtime | 跟进唯一58062c原cold，取得当前主线匹配Runtime结果，再推进完整Worker生命周期，保留f9已实现功能 |
| CORE-05/06 升级退役 | 验证持久选择、失败回滚、重启重放、活动任务与旧release回收，证据来自安装后实际消费者 |
| CORE-07 作者边界 | 用HIA实现替换实际作者/生成/再生产品依赖，以因果重建验收；独立测试工具与产品执行归属分别记录 |
| CORE-08 后端验证 | 扩大Q2、模块、ABI和对象范围，连接Core语义、编码器、链接及最终加载字节，再做相同义务的性能对照 |
| CORE-09 平台 | 按明确ISA/OS/ABI矩阵生成不同产物并实机调用；Linux ARM、Android和Mac组件不代替Windows/iOS、手机App、GPU/NPU |
| NDU / 性能 / 证明 | 同任务同预算比较宏观策略，计入模型、失败候选、证明、编译与部署成本；证明绑定性质与可信基础，性能绑定基准与置信区间 |

每次变更冻结来源、保留旧失败、执行必要门并推送。已通过且来源未变的门，只因具体未决风险重做。原整套退出条件保留，完整产品仍OPEN。

## CORE-01 · A · 完成 ordinary native prepare 的真实整入口

v15 81124ed4 的 21 项反射和完整 26 项来源门均 PASS；26 项 871.311 秒、零 skip，原 900+3 预算、两项 check、七项谓词及全源物理检查通过。实际 1b5b8 普通入口已取得失败终态：原 1,830+3 秒内未完成，外层 1,832.984 秒、return -9，清理完整/ECHILD，源码、五份供应输入及 13 项资产保持原样。此前 producer 绑定 preflight 失败、原 1b0f2 UNKNOWN/ENOSPC 与缺失异常原样保留。CORE-01 仍 OPEN；不得用增大时间窗或单项结果代替该入口。

v13/v14 微样本没有改善，v15 约 4.4% 的微样本变化不构成普通入口或 HIA 程序端到端加速结论。

**入口/证据：** [tools/hia_native_final_proof_consumer_prepare.py](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/tools/hia_native_final_proof_consumer_prepare.py) — prepare(root, write=False); main() 默认不带 --write 或 --suite；[docs/HIA_CURRENT_PUBLICATION_ROOT_ORDINARY.md](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/docs/HIA_CURRENT_PUBLICATION_ROOT_ORDINARY.md) — Entry points and acceptance；保留旧 f787 / AI job1a26870cb1b-10ced-c0f7 的1830秒timeout。

**依赖：** 无前置资格依赖；实现可独立并行。

**最小动作：** 在最终选定的冻结来源上取得完整 ordinary prepare(write=False) 原结果；不要把旧borrowed/component reader或历史source-relation控制当替代。

**退出条件：**

- 原1830秒总预算内完整入口正常终态，当前实际来源/物理capture与所有中间及终态产物逐项绑定。
- 若正常作者需要生成文件，先生成并冻结新的精确来源，再取得其自己的后续资格；旧timeout保留。
- 不以增加预算、将当前物理bytes替换成历史buffer、序列化一个成功selection record来关闭。

## CORE-02 · A · 取得最终同源 native-only cold 与 post-bootstrap 整链

c75b466e为85fe正常作者真实生成后的冻结来源。构造7阶段/47产品及1913完整来源导出已通过。原full-cold随后在67.350秒返回1：reference-exports的19310条记录均完成，base index27要求独立B0退出0，原128字节receipt为exit2。实际810624字节packet中resource26被旧v1 factory拒绝；word profile对同一9709条指令的纯数据准入通过，尚待显式来源修复和真实验收。后五阶段未执行。旧1242的1834/2638失败原样保留，统一来源dd537的65＋7和v7/NDU/cold-observer的8/14/23项保留各自资格。

Extended eae66990 保留原 180+3 秒两 worker cold 11/11 PASS 及同一 B3 的三份 schema/152 个实际原生案例结果。该组件资格不能覆盖统一源码、完整安装或 Worker。

**入口/证据：** [docs/HIA_NATIVE_SELFHOST_METADATA.json](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/docs/HIA_NATIVE_SELFHOST_METADATA.json) — /required_replay; /native_cold_qualification; /native_source_bootstrap; /native_delivery_status/final_native_only_cold_install_rebuild_and_interface_gates_required；[tools/hia_native_encoder_profile.py](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/tools/hia_native_encoder_profile.py) — --current-contract（只证明当前contract，不代表cold）；[examples/hia_bootstrap/cold_source_bootstrap_entry.hepta](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/examples/hia_bootstrap/cold_source_bootstrap_entry.hepta) — hia-source-bootstrap。

**依赖：** 可与 CORE-01 并行；使用自己的完整匹配来源及实际 cold/post 回执。9ed 已独立完成；来源依赖不要求重复执行。

**最小动作：** 依required_replay调用 hia-cold-build、hia-cold，再由同一次真实cold产物进入 hia-source-bootstrap；使用完整当前authority及实际B3。

**退出条件：**

- 所选来源全部 cold input 实际 bytes 与契约匹配（c703为1884，9ed enum域为1887，81635旧统一域为1889，当前1242/0879域为1913）；同来源B1==B2==B3，M1!=M2、M2==M3、M3!=B3。
- 原180秒+3秒cleanup；19 families两编译器、B0前独立reference、无继承target镜像、无ancestor身份、lossless archive及owner清理全部原门满足。
- post-bootstrap收据绑定本次cold、当前来源与qualification/base/B3.flat，不借ce6、7e或其他head资格。

## CORE-03 · A · ordinary install → 已安装自身重建 → 完整包回读

**本轮独立安装审计：** 旧81635e24实际373成员包仅含17个完整源码文件，缺1872个，原重建仍从安装目录外取得源码和控制输入。新增opt-in installed-native-inputs-v1已通过8项实际小型控制与完整输入准入。原完整1c21e现有终态：install/verify通过，rebuild在嵌套namespace创建失败，尚未开始HIA exporter。输入与产品未变，清理完成/ECHILD。仅修外层七参数rebuild的已拥有路径映射已审，产品46058字节实现与1830＋3预算不改；后继小物化请求UNKNOWN，未重发。旧capsule仅31/61片公开，剩余30对象分别404，需恢复完整保管链后实际验收。当前1913来源和普通默认交付仍独立开放。

当前退出条件仍包含原默认 ordinary 分发入口；新增 opt-in 独立安装 profile 的通过也不能自动关闭默认入口和当前同源交付。

**入口/证据：** [tools/qualify_hia_native_default_distribution.py](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/tools/qualify_hia_native_default_distribution.py) — --source ABS --output NEW --build-default --reuse-cold-for-false；[.github/workflows/hia-native-default-install.yml](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/.github/workflows/hia-native-default-install.yml) — omitted 与 explicit-false 两次 public default调用、每次7个原CLI case；[docs/HIA_NATIVE_RELEASE_OWNER.md](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/docs/HIA_NATIVE_RELEASE_OWNER.md) — hia-release-owner / installed hia-release-build；[docs/HIA_NATIVE_RELEASE_COLLECTION.md](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/docs/HIA_NATIVE_RELEASE_COLLECTION.md) — whole-source release；ordinary/install/rebuild原1800秒。

**依赖：** CORE-02。

**最小动作：** 由同源cold构建实际ordinary包，在checkout外真实安装，再仅用安装出的源码/工具执行规定自身重建与package verify/repack。若首次普通构建内部已完成CORE-02，则直接保留其原嵌套cold/post回执作为共同依据，不额外重跑同源cold。

**退出条件：**

- omitted及explicit-false两public调用均实际构建native，不调用reference builder；每次原7 CLI case与成员完整性检查通过。
- 安装RECORD、source attestation、完整collection各volume/member及实际ELF全部绑定；无额外或缺失成员、cwd/其他checkout/宿主payload回退。
- 安装后重建通过原1800秒门并对完整产物/收据回读，生产者、cold和当前来源均明确；保留development/portable分支原行为。

## CORE-04 · A · 安装后的普通 CLI、Worker 与实际 Runtime/MCP 接口整合

Worker owner/config binder/controller及多条HIA native服务路径已存在；独立 hia-agent-mcp-connection 明确只是初始化/发现/ping，不能作为业务效果闭环。

**入口/证据：** [docs/HIA_NATIVE_RELEASE_OWNER.md](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/docs/HIA_NATIVE_RELEASE_OWNER.md) — hia-worker-install / hia-worker-install-owner / hia-controller-install；[tools/qualify_hia_worker_install_entry.py](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/tools/qualify_hia_worker_install_entry.py) — 完整ordinary Worker installation入口；[docs/HIA_DEFAULT_NATIVE_RELEASE.md](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/docs/HIA_DEFAULT_NATIVE_RELEASE.md) — 38 unchanged caller methods、默认与administrator bundle优先级；[docs/HIA_NATIVE_RUNTIME_RELEASE.md](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/docs/HIA_NATIVE_RUNTIME_RELEASE.md) — actual agent及unchanged136-tool boundary；[docs/HIA_NATIVE_SELFHOST_METADATA.json](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/docs/HIA_NATIVE_SELFHOST_METADATA.json) — /agent_mcp_stdio_connection/advertised_tool_effects=false；/native_worker_helper_bundle/ordinary_worker_service_and_SQLite_replaced=false。

**依赖：** CORE-03。

**最小动作：** 在独立安装和明确配对Runtime中沿原普通CLI/Worker业务入口完成完整调用者清单、实际持久化/重启与MCP动作链；不能仅执行list-tools或本轮主线11个HIA工具子集。

**退出条件：**

- 完整catalog/input schema、installation/worker/backend、来源和实际执行image身份逐项一致；宣称default的调用不能依赖隐含selector。
- 原38 full-cost callers零skip/xfail/遗漏；完整Worker/Runtime原接口边界和真实Store/restart/lease/rollback链通过。
- mutation owner、原deadline/cost/UNKNOWN fencing及administrator whole-bundle precedence不变；每个结果保留实际调用者原件。

**接口范围说明：** 136 是历史接口清单（11 个 HIA + 125 个其他接口），不能改写成执行了 136 个业务场景；较新原生协议的完整 catalog 另有自己的版本和数量。语言独立不以重写或触发无关应用工具为前提。整套产品若声明保持原接口，则需要完整 schema/角色比较和对应生命周期验收；本轮 HIA 业务链、协议 framing、38 项 full-cost caller 控制各自保留范围，不能互相替代。

## CORE-05 · B · 把已有release选择器接成可恢复的实际Worker迁移链

native status/activate/rollback、精确sequence/current-release前提和lost-receipt只读观察已有；尚不能把这些组件当成live Worker迁移或ordinary默认切换。

**入口/证据：** [docs/HIA_NATIVE_SELFHOST_METADATA.json](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/docs/HIA_NATIVE_SELFHOST_METADATA.json) — /immutable_release_installation/activation_worker_migration_and_retirement_implemented=false；/native_release_selection/live_worker_migrated=false；/native_release_selection/default_cli_cutover=false；[examples/hia_bootstrap/release_selection_policy.hepta](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/examples/hia_bootstrap/release_selection_policy.hepta) — status / activate / rollback；[tools/hia_release_selection_syscalls.S](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/tools/hia_release_selection_syscalls.S) — flock、descriptor-relative rename、fsync/readback。

**依赖：** CORE-03、CORE-04。

**最小动作：** 补齐安装版本、选择记录、请求owner、旧/新Worker及持有lease之间的实际迁移和重启衔接；新增职责须有独立HIA owner，保留已实现selector原规则。

**退出条件：**

- 隔离安装中正常activate/rollback及每个真实中断/丢收据后status/restart均指向同一原请求与准确sequence，拒绝旧前提。
- 旧lease只完成其已绑定generation，新请求选择新版本；未知效果保持fenced且不能以新request key重放。
- 恢复链实际执行并保留原件后才能声明该链完成；源码检查或写字段不能代表生产已激活。

## CORE-06 · B · 完成持久retirement及已安装release回收，而非仅进程内计数

有限 HIA 原生持久 lease/retirement 与固定 helper 已有历史组件证据。6998 的四种原 helper 模式实跑 153/153/143/143，共 592 次模式内执行；旧失败和 nextest filter 排除范围保留。当前 70d 的四模式仍运行。

当前 Runtime 70d 与固定 Hepta 208aaa 的 common 集成已通过 lease 在 rollback 后保持、旧操作观察、精确重启重放及错 pin 保留原 job 等 15 项检查。当前大来源统一产品、完整 Worker 迁移、持久退役和 installed-release GC 仍未闭合。

**入口/证据：** [docs/HIA_NATIVE_SELFHOST_METADATA.json](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/docs/HIA_NATIVE_SELFHOST_METADATA.json) — /native_retirement_state/durable_recovery_journal=false；/native_retirement_state/installed_release_garbage_collection=false；/native_generation_retention/retained_hosted_boundaries；[examples/hia_bootstrap/retirement_state.hepta](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/examples/hia_bootstrap/retirement_state.hepta) — 单次effect/identity release状态owner；[hepta/hia_native_retirement.py](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/hepta/hia_native_retirement.py) — 实际loader/fd/path custody与retry_cleanup边界；[tools/qualify_hia_native_retirement_catalog.py](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/tools/qualify_hia_native_retirement_catalog.py) — PASS_RETAINED_CONTROLS_CURRENT_CONSUMER_PENDING；非whole release证明。

**依赖：** CORE-04、CORE-05。

**当前源码：** [HIA ledger](https://github.com/TrillionniumFoundation/Hepta/blob/c50bb173fc085b4591b9135aaa7b5134aebf1f61/examples/hia_bootstrap/installed_release_ledger.hepta)、[固定helper合同](https://github.com/TrillionniumFoundation/Hepta/blob/ce8a38df1f242d2edd655f60a881c7651f010faf/docs/HIA_INSTALLED_RELEASE_LEDGER_HELPER_V1.md)。

**最小动作：** 完成原FrozenOwner持久化→唯一helper绑定→原JobRecord→唯一Worker提交；ACK丢失与重启只观察原ID，不换profile/body/job。随后连接被认证终态、选择/回滚引用与真实资源身份。helper当前不释放lease、不自动recover、不删除安装；进程内未知close/dlclose不能按旧数值重试。

**退出条件：**

- 最终lease关闭之前旧release不能回收；成功发布不被旧cleanup失败逆转；所有pending/未知均持续占原容量。
- 真实close/重用/缺失/替换/重启/cleanup失败控制保留，只有已认证持有身份允许删除；完整owned release/identity完成和目录实际absent分别观察。
- 在outer临时目录清理之前取终态；普通默认与目标平台门通过后才考虑退休原_reference_arm/_reference_decision，独立oracle仍保留。

## CORE-07 · B · 明确并闭合作者工具及构建治理自身的HIA作者边界

已有HIA source authors、native source-build及source derivation，不能称作者功能全无；但契约仍明确authoring/build custody为hosted，完整自我编辑/持久化未被替换。宿主开发脚本的存在本身不否定语言独立。

**入口/证据：** [docs/HIA_NATIVE_SELFHOST_METADATA.json](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/docs/HIA_NATIVE_SELFHOST_METADATA.json) — /immutable_release_installation/authoring_and_build_custody_are_hosted=true；/native_assembly_source_build/authoring_bootstrap_and_build_custody_are_hosted=true；/native_release_selection/authoring_and_build_custody_are_hosted=true；/agent_stdio_application/host_build_and_custody_driver=true；[tools/hia_mcp_native_authoring_profile.py](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/tools/hia_mcp_native_authoring_profile.py) — Python AST profile transforms；[tools/hia_native_final_source_derivation.py](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/tools/hia_native_final_source_derivation.py) — capture_products / main；显式保留历史/current source域；[docs/HIA_NATIVE_RELEASE_COLLECTION.md](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/docs/HIA_NATIVE_RELEASE_COLLECTION.md) — 普通collection/owner生成作者命令与normal preparation。

**依赖：** CORE-02、CORE-03。

**最小动作：** 先列出被目标定义要求自举的author/recipe/manifest/source-authority语义责任；把仍hosted的必要责任逐项交给HIA作者，宿主只保留声明的stage0/机械I/O/独立观察器。

**退出条件：**

- 用一次明确的真实语义修改驱动自身compiler/packer/recipe/authority再生，产物必须由HIA作者实际执行生成，而不是重放冻结字节或把Python producer重命名。
- 新作者源码自行编译并完成自己的修改固定点和同源构建/安装链；生成资源和原件逐字节绑定。
- 保留stage0/OS/ABI等TCB和域限制；只有实际移交的职责可改hosted声明，不要求无关开发工具全部改写才承认语言独立。

## CORE-08 · B · 核实并补齐通用 Core、模块入口与后端交付缺口

三个 schema 的容量问题已通过共享叶检查解决，并保持原 128 函数、1,536 块、8,192 操作上限。正常遗漏写入口与 20 个正式作者输出已补齐，24 份实际变化形成 eae66990；原完整一致性门通过，原始失败保持。

实际 native cold 与三个 schema 机器映像已完成，152 个新增原生案例匹配保留 VM 记录；原错误 profile 测试前提通过明确 Extended/C703 格式分支修正。范围仍为有限 schema/输入，不证明整个语言、所有输入或最终 Worker 的完整行为。模块 enum 等历史组件资格各自保留来源，最终组合另行验收。

当前代码已有 modules/imports/visibility、typed workspace v2–v6、nominal record/enum、loans、CFG、递归、ELF 与 static/shared linker；旧完整范围未实现标签不能否认这些有限实现。

**入口/证据：** [workspace type policy](https://github.com/TrillionniumFoundation/Hepta/blob/6e42e5e6d5115216a312f74f8f747f6b95556630/tools/generate_hia_chain_workspace.py)、[workspace JSON framer](https://github.com/TrillionniumFoundation/Hepta/blob/6e42e5e6d5115216a312f74f8f747f6b95556630/tools/generate_hia_chain_workspace_json.py)、[nominal composite](https://github.com/TrillionniumFoundation/Hepta/blob/6e42e5e6d5115216a312f74f8f747f6b95556630/hepta/hia_program_composite.py)。三份完整基准源码已读取并核 Git blob。

**依赖：** 可独立实现；新 HIA 作者加入实际 native authority 后须建立显式来源 successor，不能手改冻结 1885 profile 或借旧 whole-source cold。

**最小动作：** 真实 nominal→primitive→native compiler→object/shared linker→独立 C consumer，验证跨模块构造与 match；拒绝未知/重复 variant、borrow payload、私有类型暴露、未使用环和旧版本/错误返回。保留128 types、16 payload fields/enum、2048总fields、32variants、512flat、8MiB JSON等原有界限。三个新HIA作者已进入9ed真实1888 cold/post链；7e59285f的7个实际方法、5程序、5120完整RAX与13类拒绝已完成原终态和根回读，正常13产品/10native七阶段生产也已完成。下一项是统一后继来源的默认双配置及完整Worker验收。

**退出条件：**

- 每片有封闭版本、正向实际产物、原拒绝/ABI/借用/生命周期控制和最终bytes验证，旧profile行为不变。
- 每个目标所需能力根据当前源码和实际调用验证，不能仅凭目录名、文档旧标签或放大容量常量判断闭合。
- 覆盖目标声明的完整Core表面、作者链和交付边界后，才能收窄whole-language=false；有限回放或固定点不能自动推出whole compiler correctness或所有输入安全。

## CORE-09 · C · 为确定的目标矩阵提供真实可交付宿主与消费者

c703 整套 native profile 的宿主和系统调用仍为 Linux x86-64。新增 Android 3c398da6 验收器使用原 7e 生产对象，完成 11 程序、868 调用、22 份完整文本快照和 22 次实际 r-xp 映射观察，校验全长、文件偏移、整数寄存器和清理；完整证据位于 593c4d6a。首次 /tmp 配额失败在任何手机调用前发生，后继仅使用自身 ext4 TMPDIR；原失败、全部预算和原件均保留。

这项工作闭合 Android 有限机器码验收中“未实测载入权限”的缺口。它没有闭合整套 Android 应用、JNI、Worker、后台服务、手机编译宿主、GPU/NPU 或 iOS/Windows 等其他平台，也没有证明权限连续不变或所有 ABI 行为。

**入口/证据：** [docs/HIA_NATIVE_SELFHOST_METADATA.json](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/docs/HIA_NATIVE_SELFHOST_METADATA.json) — /target={system:Linux,isa:x86-64,triple:x86_64-unknown-linux-gnu}；各installer/source-build/selection target；[docs/HIA_DEFAULT_NATIVE_RELEASE.md](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/docs/HIA_DEFAULT_NATIVE_RELEASE.md) — 保留portable分布合同、Linux x86-64 native wheel与CPython ABI边界。

**依赖：** CORE-03、CORE-04、CORE-08。

**最小动作：** 先固定确切OS/ISA/ABI矩阵；在后端实现满足该行后，取得相应Linux/Android/macOS等真实环境的签名、loader、编译/链接与进程能力，并执行同来源ordinary交付/消费者入口。

**退出条件：**

- 每个声称支持的目标都有本次源→目标对象/可执行包→真实载入bytes→原ABI/语义/持久化/清理的独立回执。
- 手机OS的签名、可执行内存、后台生命周期与网络权限按实际支持边界验收；若纳入iOS等额外目标，所需环境须另行提供，不能用Android代替。
- 同一源程序经不同ISA后端生成对应产物；不宣称一份机器码兼容所有设备，未列入矩阵的设备不算已闭合。

## 资格范围

复用已经完成且来源未变的原门；这里不要求重跑本轮已通过的7e/平台/Runtime测试。现有证据缺的是另外的完整来源/职责，不能把“再跑同一个组件”当进展。有限profile的安全证明、编译器整体正确性、OS/硬件可信边界是不同主张；自举固定点与有限测试不证明绝对安全或普遍超越C++/Rust的性能。
