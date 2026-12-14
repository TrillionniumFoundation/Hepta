# HIA 整套 core 闭环计划

保留明确入口、来源依赖和退出条件。当前状态以本节和机器进度记录为准；各 CORE 项的历史记录不转移为新源码的资格。已有通过的门仅在来源改变或具体未决风险要求时重做。

观察：2026-12-14 08:36 EST / 13:36 UTC。最近一次主线回读为 Hepta 167e21a8、Runtime 199cd498。每个结果均绑定自己的源码与实际执行，没有转移历史资格。

| 工作 | 已取得的实际结果 | 尚需完成 |
| --- | --- | --- |
| 直接后端容量 | acac 原作者生成 8,226 操作，超过原上限 34；098aade8 在不改上限的情况下生成 127 函数、1,526 block、8,185 操作，余量 1/10/7 | 容量结果不等于当前完整 native/cold 资格 |
| 写入语义 | 2,744 对 put 和 702 对 emit 控制比较完整缓冲区、已写前缀和首个 fault；eeb959a4 的 6 项持久回归全通过。独立 Z3 的 11 项模型义务均 UNSAT，原成功终态已回读 | 证明有明确 Core 模型、互斥缓冲区和充足预算假设；新旧步数不同，未证明任意小预算中断或机器码转换 |
| 双关键词 profile | bc19d49d 合并容量修复、旧 v1 的 98 词和当前 v2 的 106 词；保留完整 38 文件历史参考闭包，补齐 native sdist 的 12 个遗漏项，原生源码清单为 1,913 项 | 最终来源还须执行两域消费者、冷自举和交付 |
| 原 144 作者链 | bc19 实际运行 57.061 秒，前 85 步通过；第 49 步真实生成两套 3+3 HIA，三个新文件由正常作者产生并封存。第 86 步 cli_format 因缺少 BUILD_TARGET_HELP 导出失败，无超时 | 82a 候选修复帮助文本接口和两域默认断言；另确认第 131 步旧 AST 投影不接受当前 CLI，正在修复精确投影及输入闭包；coverage、当前 contract、cold 尚未运行 |
| 新产物归属 | v4 仅接纳已登记于三份清单、初态不存在的三个新文件；原 144 顺序、180 秒单步、2,700 秒总预算、HEAD/index 和未知文件拒绝保留。8 项归属控制全通过 | 这是验收基础设施控制，不是 HIA 原生执行资格 |
| 独立扩展来源 | 25ed285b 是 bc19 的独立四文件配置后继；11,216 文件、702,723,244 字节与公开 Git、模式和唯一文件链接一致，工作树干净 | 共享第 86 步实际失败和第 131 步静态确定缺口，未重复运行；旧 1,134 文件 hosted 声明只是初始声明，必须正常生成新 contract |
| 普通准备入口 | A13 的 99 项源码控制、自身 368 原生调用、2,209 captures、17 检查通过。D50 测试状态污染失败保留；修复恢复逻辑后的 b008 在原 900+3 秒门超时，84 项完成 | A15 的 113 项为完整旧 111 项加两项新控制；原冻结 PTY 结果未知。新独立物化已完成实际 clone/fetch/checkout，94.902 秒在审计脚本的标准产物前缀断言失败，正在核对原精确清单，未启动 113 项或 ordinary 1,830+3 秒门 |
| Runtime 组合源码 | fe623988 的 9,004 文件前后相同；自身 fmt、29 项 REA、104 项集成测试通过，69.625 秒。373 份 Rust 输入和 2,721 份相关源码索引实际字节已核对 | 229 项 REA 对应能力仍 OPEN、该映射 0 项获资格；39 个新增路由均未获公开入口资格。没有真实 Worker 升级或切换安装 |
| Runtime 新组件 | 199cd498 的 109 个新增文件已完整读取并重算 Git/SHA，8,930 旧文件未变。三个 source-map HIA 组件共 1,238 原生调用、1,222 完整 native/VM 比较；另 16 大边界用原生与原 Rust 比较，四个原进程成功终态独立回读 | JSON、indexed sections、完整报告、MCP 路由及默认 runtime 替换未接通。使用明确开发编译器，未取得当前编译器冷自举 |
| 新 Hepta 主线 | 167e21a8 的 15 项修改包含历史输入固定和 read_type 纯式缩短；移植须按当前词号推导偏移，不能抄主线常数或覆盖双 profile | 修正历史 witness 来源；最终合成来源正常生成。主线自己的 formal 已通过，Core 在最后观察时仍运行；未重启原 CI |
| Rust 与平台 | 92241bbc 四种原模式全部完成，152/142/152/142 次模式内执行；有限 Mac/Android、ARM 函数字节证据保留 | 588 是执行总和。完整 Worker 持久生命周期、全装载映像证明、全设备和普遍性能优势未因此成立 |

完整记录见[机器进度](../evidence/root-composition-review-20261214-38b4-v5/PROGRESS.json)和[原始结果索引](../evidence/root-composition-review-20261214-38b4-v5/README.md)。[容量修复与原件](https://github.com/TrillionniumFoundation/Hepta/commit/f7405b71940422e1d9381b6f9d5e880d7fc6ed42)、[双 profile 源码](https://github.com/TrillionniumFoundation/Hepta/commit/bc19d49d3c33043bedc08051df97a399eed6d9bf)、[独立扩展源码](https://github.com/TrillionniumFoundation/Hepta/commit/25ed285b2ebc491fbe17e76a59013e06816f5a72)及[Runtime 自身验收原件](https://github.com/TrillionniumFoundation/hepta-runtime/commit/2e9e5b627689c7921be5593bb9949c7708a301c5)均已公开并回读。

当前正常生成推进到第 86 步的接口缺口，并静态确定第 131 步的能力投影缺口。下一阶段完成共同源码修复、两域原 144 作者链与正常契约、同源 cold/post、ordinary 安装后自身重建，再接实际 Worker 生命周期和目标平台。失败与 UNKNOWN 原样保留，不加预算、不跳过检查、不重复已知失败。没有创建按小时续研任务，也没有把未来持续时长算成已经完成的工作。

## CORE-01 · A · 完成 ordinary native prepare 的真实整入口

A13 的 99 项源码控制与自身 368 原生调用保留限定通过。B10 原 103 项门及 b008 原 111 项门分别在 900+3 秒内未完成，后者有 84 项通过；D50 测试清理污染共享状态的失败也保留。A15 117710 已审阅，113 项为旧 111 项加两项新控制，全部源与物理读取保留。原 freeze PTY 结果未知，不按耗时推定退出；完全独立可写目录的新物化必须取得自己的真实结果，才能单次启动原 113 项和之后的 ordinary 原 1,830+3 秒门。

**入口/证据：** [tools/hia_native_final_proof_consumer_prepare.py](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/tools/hia_native_final_proof_consumer_prepare.py) — prepare(root, write=False); main() 默认不带 --write 或 --suite；[docs/HIA_CURRENT_PUBLICATION_ROOT_ORDINARY.md](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/docs/HIA_CURRENT_PUBLICATION_ROOT_ORDINARY.md) — Entry points and acceptance；保留旧 f787 / AI job1a26870cb1b-10ced-c0f7 的1830秒timeout。

**依赖：** 无前置资格依赖；实现可独立并行。

**最小动作：** 在最终选定的冻结来源上取得完整 ordinary prepare(write=False) 原结果；不要把旧borrowed/component reader或历史source-relation控制当替代。

**退出条件：**

- 原1830秒总预算内完整入口正常终态，当前实际来源/物理capture与所有中间及终态产物逐项绑定。
- 若正常作者需要生成文件，先生成并冻结新的精确来源，再取得其自己的后续资格；旧timeout保留。
- 不以增加预算、将当前物理bytes替换成历史buffer、序列化一个成功selection record来关闭。

## CORE-02 · A · 取得最终同源 native-only cold 与 post-bootstrap 整链

HIA冷构建、冷调度器、原/修改编译器链和source-bootstrap入口已存在。c703清单1885/1884/1884已闭合。当前81635的1889 authority/1888 cold也已完成完整60相位冷链、post、发布/安装/重建；根读回原报告及正常终态。不重复已合格的冻结来源。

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

c703整套native profile/ABI/syscall是Linux x86-64；本轮其他来源的ARM11程序/868观测只证明对应有限对象。它们不构成c703完整release跨设备资格。

**入口/证据：** [docs/HIA_NATIVE_SELFHOST_METADATA.json](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/docs/HIA_NATIVE_SELFHOST_METADATA.json) — /target={system:Linux,isa:x86-64,triple:x86_64-unknown-linux-gnu}；各installer/source-build/selection target；[docs/HIA_DEFAULT_NATIVE_RELEASE.md](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/docs/HIA_DEFAULT_NATIVE_RELEASE.md) — 保留portable分布合同、Linux x86-64 native wheel与CPython ABI边界。

**依赖：** CORE-03、CORE-04、CORE-08。

**最小动作：** 先固定确切OS/ISA/ABI矩阵；在后端实现满足该行后，取得相应Linux/Android/macOS等真实环境的签名、loader、编译/链接与进程能力，并执行同来源ordinary交付/消费者入口。

**退出条件：**

- 每个声称支持的目标都有本次源→目标对象/可执行包→真实载入bytes→原ABI/语义/持久化/清理的独立回执。
- 手机OS的签名、可执行内存、后台生命周期与网络权限按实际支持边界验收；若纳入iOS等额外目标，所需环境须另行提供，不能用Android代替。
- 同一源程序经不同ISA后端生成对应产物；不宣称一份机器码兼容所有设备，未列入矩阵的设备不算已闭合。

## 资格范围

复用已经完成且来源未变的原门；这里不要求重跑本轮已通过的7e/平台/Runtime测试。现有证据缺的是另外的完整来源/职责，不能把“再跑同一个组件”当进展。有限profile的安全证明、编译器整体正确性、OS/硬件可信边界是不同主张；自举固定点与有限测试不证明绝对安全或普遍超越C++/Rust的性能。
