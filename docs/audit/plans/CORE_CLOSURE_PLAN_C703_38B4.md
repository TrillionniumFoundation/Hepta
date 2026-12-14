# HIA 整套 core 闭环计划

保留明确入口、来源依赖和退出条件。当前状态以本节和机器进度记录为准；各 CORE 项的历史记录不转移为新源码的资格。已有通过的门仅在来源改变或具体未决风险要求时重做。

观察：2026-12-14 14:56:44 EST / 2026-12-14 19:56:44 UTC。主线已重新回读为 Hepta 167e21a8、Runtime afa46b43。以下是新的实际状态，完整产品闭环仍未完成。

| 工作 | 已取得的实际结果 | 当前阻塞或下一门 |
| --- | --- | --- |
| NDU 正常入口 | 显式 current-composition profile 的原 10 项控制全部通过，无跳过；保留 1,913 原生来源和旧默认选择。正常 prepare 原 11 次调用全部返回零 | 原外层检查因漏列两份实际开发输出而 FAIL；原失败仍保留，没有改写为成功 |
| NDU 实际产物冻结 | 独立只读 custody 两次读取全部 11,227 文件，确认 20 份 authority 相关输出与 3 份开发输出，共 23 份实际变化；原收据与源码未改变。实际产物已冻结为 25f28a4e，703,562,568 字节，全树由根独立复核 | 下一步属于 25f 的 construct/export/cold/post。原源码物化因 Git alternate 层级过深失败，后继只整理实际对象目录；没有重跑 prepare，也没有借用开发构造资格 |
| Extended 原生容量 | 共享叶检查后，input/response/verify response 分别为 101/1,463/5,799、88/1,357/5,662、107/1,524/6,218（函数/块/操作），均落在原 128/1,536/8,192 限额内。原 15 项和 279 对新增 VM 比较通过，Native 配置产物字节保持相同 | 容量与 VM 等价性通过还不是机器码验收；verify response 仅余 12 块，继续保持原上限 |
| Extended 遗漏生成入口 | 完整 73 份比较确认 20 份陈旧输出；SDK 原来只有 render，正常写入口现已补齐。20 个正式作者全部成功，随后原 2 项完整一致性门、正常 hosted contract 写入与检查通过，63.005 秒 | 24 份实际产物冻结为 eae66990，11,219 文件、704,143,996 字节；5,300 来源 hosted 契约和 1,913 native authority 是不同域，不混用资格 |
| Extended 下一真实入口 | 全 24 产物原包与公有字节由负责 agent 核对，根独立回读完整提交、树及原报告。原 144/39 门未无故重跑 | 使用 eae 的原 cold 入口和同一 B3 构建三个 schema 原生产物；原 180+3 秒及两 worker 配置保持 |
| ordinary 源码门 | A17-r2 的 117 源码项、368 组件调用仍只属于原 b456 来源。B11 的 18 项检查在 900 秒超时；仅移动两项独立测试后的 B12 也在 900 秒超时，分别观察到 16 和 14 项完成，源码均未变化 | 两次均为真实 FAIL。原 1,830+3 秒 ordinary 整入口尚未执行；没有延长预算或把部分通过合并成整门通过 |
| ordinary 成本修复 | 原 B12 的 55 秒剖析样本记录约 896 万次 compare、56 万次 vars、365 次 open；完整原件已保存。正在实现一次比较调用内的不可变内建字段表示共享，每次仍读取 MRO、完整字段与次序 | 初版补丁新增的 6 次初始化反射读取还需先检查原始操作身份，避免改变替换反射时的首次异常。此补丁仍未取得新源码门或性能资格 |
| Runtime 当前合并 | 9eec79c9 已合入 afa46 的 243 份无冲突增量并解决 8 个共同修改文件，保留 Worker/C703 检查，补入错误验证标记拒绝与原始执行镜像保存。保留单场景 60,000 ms；全 9,737 文件、406,403,321 字节及新写入文件回读通过 | 草稿 PR #470 已创建，4 个原始 CI workflow 均已排队。合并来源自身的测试待取得；229 项 REA 仍 OPEN |
| Android 有限真机范围 | 已发布的 11 程序、868 调用、22 份完整执行前后代码字节及 22 次实际 r-xp 映射结果保持原来源资格 | 不扩张为完整 ABI、JNI/App、手机编译宿主、GPU/NPU 或所有设备通用 |

当前机器进度见 [PROGRESS.json](../evidence/root-composition-review-20261214-38b4-v9/PROGRESS.json)，原始记录见 [证据索引](../evidence/root-composition-review-20261214-38b4-v9/README.md)。[上一完整快照](https://github.com/TrillionniumFoundation/Hepta/commit/0c18407618b6b2e09c8e9a4a1d398f0bb4bfb323)保留所有历史结果。当前源码：[NDU 25f28a4e](https://github.com/TrillionniumFoundation/Hepta/commit/25f28a4ee46cb2c2f0c8f0f374f9da37ffe8c18c)、[Extended eae66990](https://github.com/TrillionniumFoundation/Hepta/commit/eae6699064633be4f39da395cc762d0239600a5e)、[Runtime 9eec79c9](https://github.com/TrillionniumFoundation/hepta-runtime/commit/9eec79c9c10f901fac0d67604ba4f536d49e4c37)，[Runtime PR #470](https://github.com/TrillionniumFoundation/hepta-runtime/pull/470)。

19:49 UTC 后，远端开发机 MCP 的状态、输出、文件读取和 host_list 均返回内部错误。ROG 已启动作业 1a27613c1a9-10ced-1ac97 的最后可靠状态为正在拉取新源码，后续终态未取得；其身份保留，没有重放。Git 与仓库 CI 通道继续使用。没有创建按小时续研任务，也没有把排队、状态不可见或计划写成成功。

## CORE-01 · A · 完成 ordinary native prepare 的真实整入口

A17-r2 原 117 源码项、368 组件调用与 17 检查已在 b456 来源通过，2,209 capture、1,889 native 来源和 13 资产仍明确绑定。B11 原 18 项门 900 秒超时；B12 仅移出两个独立拒绝测试、保留全部 117 方法正文后，原 900 秒门仍超时。两次失败和源码前后不变检查都保留，原 1,830+3 秒 ordinary 整入口尚未执行。

55 秒诊断样本定位重复比较与内建字段反射成本。生产补丁正在审阅：每次 matcher 内共享不可变字段表示，每次仍读 MRO、完整 items 和原次序。根指出新增六次初始化反射必须先限于真正原始操作身份。具体问题与必要控制通过后冻结新来源，再运行原门；不缓存验证结果，不提高预算。最终组合的 1,913 来源还须真实建立与原 1,889 来源资产的关系，不能仅替换计数。

**入口/证据：** [tools/hia_native_final_proof_consumer_prepare.py](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/tools/hia_native_final_proof_consumer_prepare.py) — prepare(root, write=False); main() 默认不带 --write 或 --suite；[docs/HIA_CURRENT_PUBLICATION_ROOT_ORDINARY.md](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/docs/HIA_CURRENT_PUBLICATION_ROOT_ORDINARY.md) — Entry points and acceptance；保留旧 f787 / AI job1a26870cb1b-10ced-c0f7 的1830秒timeout。

**依赖：** 无前置资格依赖；实现可独立并行。

**最小动作：** 在最终选定的冻结来源上取得完整 ordinary prepare(write=False) 原结果；不要把旧borrowed/component reader或历史source-relation控制当替代。

**退出条件：**

- 原1830秒总预算内完整入口正常终态，当前实际来源/物理capture与所有中间及终态产物逐项绑定。
- 若正常作者需要生成文件，先生成并冻结新的精确来源，再取得其自己的后续资格；旧timeout保留。
- 不以增加预算、将当前物理bytes替换成历史buffer、序列化一个成功selection record来关闭。

## CORE-02 · A · 取得最终同源 native-only cold 与 post-bootstrap 整链

旧 c703、9ed、81635 的有限 cold/post、安装和重建结果仍属于各自来源。NDU 开发构造 2e364aa1 已有 13 控制、205 组件调用、固定点和两轮八产品一致性，未转为正常整产品资格。

显式 current-composition profile 的 10 项控制通过。正常 prepare 原 11 调用成功，外层漏列两份真实开发输出而失败；独立只读 custody 确认 20 份 authority 相关输出与 3 份开发输出，全 11,227 来源及原收据不变，实际源码冻结为 25f28a4e。外层原 FAIL 保留，prepare 未重放。下一步属于 25f 的 construct/export/full cold/post；Git alternate 层级故障仅通过新私有目录中的实际对象列表解决。

Extended 共享 schema 的 15 控制、279 对新增 VM 比较通过。20 个遗漏正常作者和 SDK 写入口已补齐，原 2 完整一致性门及 hosted contract 写/检查通过；24 份实际产物冻结为 eae66990。下一步原 cold 与同一 B3 的三项 schema 原生消费。5,300 来源 hosted 域与 1,913 native authority 分别验收，最终合源另需真实依赖和收据。

**入口/证据：** [docs/HIA_NATIVE_SELFHOST_METADATA.json](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/docs/HIA_NATIVE_SELFHOST_METADATA.json) — /required_replay; /native_cold_qualification; /native_source_bootstrap; /native_delivery_status/final_native_only_cold_install_rebuild_and_interface_gates_required；[tools/hia_native_encoder_profile.py](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/tools/hia_native_encoder_profile.py) — --current-contract（只证明当前contract，不代表cold）；[examples/hia_bootstrap/cold_source_bootstrap_entry.hepta](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/examples/hia_bootstrap/cold_source_bootstrap_entry.hepta) — hia-source-bootstrap。

**依赖：** 可与 CORE-01 并行；使用自己的完整匹配来源及实际 cold/post 回执。9ed 已独立完成；来源依赖不要求重复执行。

**最小动作：** 依required_replay调用 hia-cold-build、hia-cold，再由同一次真实cold产物进入 hia-source-bootstrap；使用完整当前authority及实际B3。

**退出条件：**

- 所选来源全部 cold input 实际 bytes 与契约匹配（c703为1884，9ed enum域为1887，当前81635统一域为1888）；同来源B1==B2==B3，M1!=M2、M2==M3、M3!=B3。
- 原180秒+3秒cleanup；19 families两编译器、B0前独立reference、无继承target镜像、无ancestor身份、lossless archive及owner清理全部原门满足。
- post-bootstrap收据绑定本次cold、当前来源与qualification/base/B3.flat，不借ce6、7e或其他head资格。

## CORE-03 · A · ordinary install → 已安装自身重建 → 完整包回读

HIASET01 collection owner/install/finalizer、hia-release-build、ordinary native wheel构建与安装资格器均已有实现；组件pack/install通过不能代替普通入口。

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

c50bb173已经实现有限HIA原生持久lease/退役状态机与journal，16实际控制通过；ce8a38df的固定私有helper有9项控制、50次子进程及16项journal回归。原c703元数据的durable_recovery_journal=false属于旧来源。当前81635冷编译器生成的同策略另通过16项native与9项helper门。052的真实Worker有限生命周期通过；9b5原cgroup捕获成功后exec EACCES，原lease保留。Python终态消费者26项组件门通过，b110两项已编译Rust控制通过。6446的c703/all原140项中139通过/1条旧源码断言失败，其他三模式未执行；0a18新增精确旧目录观察，原c703/all为142通过，default/all为151通过/1条无效fixture失败，另两模式未运行。测试 fixture 后继 9224 的四种原模式已全部通过：152/142/152/142，共 588 次模式内执行，并非 588 个互不重复测试。新观察路径不授予旧owner新的准入或lease转换权限；整套Worker持久生命周期与installed-release GC仍未闭合。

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

本次新进展：nullable 各 6 项和固定配方各 7 项通过；e352 原 144 作者、160 调用全部完成，34 个实际生成物加一处旧测试调用修复冻结为 d6138426。原 39 项无跳过通过，完整来源前后相同；根全量回读 407 原件、34 生成物及全树，已推独立分支。容量问题仍明确存在于三个 schema：input 124 函数/1,540 块，response 140/1,780，verify response 150/1,697；原生上限为 128/1,536。当前通过共享 string const/enum/required/fixed-length 等叶检查缩减生成代码，保留完整 schema 行为、原限制、顺序及拒绝条件。下一门是实际原生编译和正常 schema/Worker 消费，不把 hosted assembly 或 preseed 当替代。

当前代码已有 modules/imports/visibility、typed workspace v2–v6、nominal record/enum、loans、CFG、递归、ELF 与 static/shared linker。旧 metadata 的 general_core_checker/general_object_linking=not_implemented 及 general_linker_complete=false 描述的是声明的完整范围，不能据此否认已有实现。

**根审计已核实的具体缺口：** v6 workspace JSON/type-policy 外层仅接 record；底层 composite.v4 已有 enum.make/tag/match，使用 u32 tag 加各 variant 全部 payload slots 的明确扁平布局。当前将独立 v7 接入非泛型跨模块 enum，旧 v2–v6 不变。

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
