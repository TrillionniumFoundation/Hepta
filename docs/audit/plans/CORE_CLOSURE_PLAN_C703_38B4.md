# HIA 整套 core 闭环计划

保留明确入口、来源依赖和退出条件。当前状态以本节和机器进度记录为准；各 CORE 项的历史记录不转移为新源码的资格。已有通过的门仅在来源改变或具体未决风险要求时重做。

观察：2026-12-14 18:09:22 EST / 2026-12-14 23:09:22 UTC。主线重新回读仍为 Hepta 167e21a8、Runtime afa46b43。下列各项绑定自己的来源，尚未构成统一整套产品资格。

| 工作 | 已取得的实际结果 | 当前阻塞或下一门 |
| --- | --- | --- |
| NDU 正常 prepare | 原 11 调用全部返回零，实际 23 份变化冻结为 25f28a4e；原外层遗漏两份开发输出的 FAIL 保留 | 25f 后继 construct 在 s6 真实失败，不能进入 cold/post |
| NDU 配方修复 | 06036791 的 8 项原 source-length 控制在独立 Actions 完整通过、零 skip，原 180+3+3 预算不变；11,227 文件及 1,913 项 native authority 前后相同 | 只关闭源码控制门。原同盘迁移在不可读进程检查处失败，零文件移动；六份原 preseed 输入已完整保全，正在核独立 Actions 观察器，随后执行原正常生成和构建 |
| Extended 同源 cold | eae66990 在原 180+3 秒、两 worker 条件下通过 11/11，实际 99.463 秒；B1=B2=B3，均为 650,214 字节；全 11,219 来源前后相同 | 属于 eae 原来源；外部 fixture 后继和其他候选不继承该 whole-tree cold |
| Extended 原生 schema | 同一 B3 生成三份机器映像，保持原 128/1536/8192 限额；152 个实际原生案例的返回及三缓冲区完整 hash 匹配保留 VM 记录 | 原 2 PASS / 1 FAIL 门保留，后继仅修明确 profile 的 fixture；尚无全输入、整套 Worker 或完整 ISA 等价证明 |
| ordinary 完整来源门 | v15 81124ed4 的 21 个反射控制和后继完整 26 项均实际通过。26 项用时 871.311 秒、零 skip；原 900+3 owner、两项 check、七项终态谓词及全源/Git 物理检查均通过 | 原 1b0f2 的 H 回执仍 UNKNOWN；独立同一 invocation 日志确认 ENOSPC、约 850.474 秒 exit 1，原单项 ERROR 的完整异常仍缺失。不能把原失败改成成功 |
| ordinary 整入口 | 实际 26 项结果已经绑定原 1,830+3 秒入口；六个 helper、十五项终态谓词和五份供应输入保留 | 首次绑定入口在运行 owner 前拒绝：模板的 1fa producer 与冻结原 manifest 的 b456 producer 不一致。已核同原报告的 2,209 份捕获输入并纠正固定绑定，后继 1b5b8 实际运行中，尚无终态 |
| Runtime Typed 错误修复 | 35a9 使用私有错误类型保留 Typed 范围拒绝与 catalog 优先级；70d 仅修三处旧测试常量断言，绑定实际 C703 catalog。旧 6998/35a9 失败均保留 | 修复不授予 Typed machine-proof 或执行权限 |
| Runtime 实际集成 | 当前 70d 的 common 与 audited 两条 native workflow 均 PASS，分别通过 15 与 117 项实际 MCP/SSH/原生生命周期检查；各自还通过 11 cold、1,242 language、108 源码及两组三项 Typed 控制 | 对应 Hepta 208aaa49 / dafd797f；不是 060/eae/v15 统一来源的资格。Ubuntu 的 ARM 目标生产与证明也不等于手机或 Mac 真机执行 |
| Runtime 完整 CI | 当前提交本身完整通过：all-features 2,841 PASS / 46 skip；no-default 2,796 PASS / 34 skip；两种编译、Clippy、release 及实际二进制恢复/ZIP/背压门全部 PASS。四 helper 模式 154/144/154/144 通过，共 596 次模式内执行 | 合并预览树与当前提交相同，但其原独立 CI 尚在第二套完整测试中，仍待终态。596 不是独立测试数量；REA 更大范围 229 项仍 OPEN；生产未激活 |
| Android 有限真机范围 | 原 11 程序、868 调用、22 份完整文本及 22 次实际 r-xp 映射结果保持原来源资格 | 全 ABI、JNI/App、手机编译宿主、GPU/NPU、Windows/iOS 和完整同源发布仍未闭合 |

当前机器进度见 [PROGRESS.json](../evidence/root-composition-review-20261214-38b4-v11/PROGRESS.json)，原始记录见 [证据索引](../evidence/root-composition-review-20261214-38b4-v11/README.md)。[上一完整快照](https://github.com/TrillionniumFoundation/Hepta/commit/6533be79f9e2cfd5ea18d270a0d6cb7f09ac877e)保留此前结果。当前候选：[NDU 06036791](https://github.com/TrillionniumFoundation/Hepta/commit/06036791342031bb2bc0b408b6a64eb19ef942b9)、[Extended eae66990](https://github.com/TrillionniumFoundation/Hepta/commit/eae6699064633be4f39da395cc762d0239600a5e)、[ordinary v15](https://github.com/TrillionniumFoundation/Hepta/commit/81124ed4a8fd45ffe5a7b20c38617cb8d802e707)、[Runtime 70d80af9](https://github.com/TrillionniumFoundation/hepta-runtime/commit/70d80af96e214f80b422fd0421c141b4382997b6)，[Runtime PR #470](https://github.com/TrillionniumFoundation/hepta-runtime/pull/470)。

本地执行环境返回 502；当前结果来自持续可用的远端 Git、CI 和独立原作业。会话内状态已从公开提交恢复，没有重复原作业。容量回收仅处理已经完整保留副本的自身重复产物或确认无依赖的旧工作负载。没有建立每小时续研任务，没有把排队、部分通过、计划或缺失终态记成成功。

## CORE-01 · A · 完成 ordinary native prepare 的真实整入口

v15 来源 81124ed4 已完成全 11,027 文件物化、21 项反射控制和完整 26 项源码控制。后继 26 项为 871.311 秒、零 skip，原 900+3 owner、两个 check、七项谓词及全源/Git 前后检查都通过。原 1b0f2 的缺失 H 回执仍为 UNKNOWN，独立 journal 的 ENOSPC/exit 1 与无法恢复的单项异常分别记录；502.820 秒的单方法诊断 PASS 也没有替代完整门。

原 1,830+3 普通入口已绑定真实 26 项结果，但首次入口在 owner 启动前发现旧模板的 producer 身份与冻结 manifest 不一致而拒绝。已核同真实 b456 原报告及全部 2,209 份 source_inputs，后继 1b5b8 已越过全部前置并按原预算实际运行；十五项终态谓词、六个 helper、供应输入、原预算及所有先前失败保留。只有实际整入口通过才关闭 CORE-01。

v13/v14 微样本没有改善，v15 约 4.4% 的微样本变化不构成普通入口或 HIA 程序端到端加速结论。

**入口/证据：** [tools/hia_native_final_proof_consumer_prepare.py](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/tools/hia_native_final_proof_consumer_prepare.py) — prepare(root, write=False); main() 默认不带 --write 或 --suite；[docs/HIA_CURRENT_PUBLICATION_ROOT_ORDINARY.md](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/docs/HIA_CURRENT_PUBLICATION_ROOT_ORDINARY.md) — Entry points and acceptance；保留旧 f787 / AI job1a26870cb1b-10ced-c0f7 的1830秒timeout。

**依赖：** 无前置资格依赖；实现可独立并行。

**最小动作：** 在最终选定的冻结来源上取得完整 ordinary prepare(write=False) 原结果；不要把旧borrowed/component reader或历史source-relation控制当替代。

**退出条件：**

- 原1830秒总预算内完整入口正常终态，当前实际来源/物理capture与所有中间及终态产物逐项绑定。
- 若正常作者需要生成文件，先生成并冻结新的精确来源，再取得其自己的后续资格；旧timeout保留。
- 不以增加预算、将当前物理bytes替换成历史buffer、序列化一个成功selection record来关闭。

## CORE-02 · A · 取得最终同源 native-only cold 与 post-bootstrap 整链

25f28a4e 的原 construct 实际失败：s0–s5 成功，s6 descriptorcomposeimage 返回 2，两个阶段配方节点数比正常产物少四。显式 source-length 修复已冻结为 06036791，新增 8 控制尚未执行。原正常 prepare 的 11 次调用结果、外层输出记账 FAIL 和实际 23 份变化都保留。

Extended eae66990 已完成原 180+3 秒、两 worker 冷构建，11/11 通过，B1=B2=B3 为 650,214 字节；同一 B3 构建三份 schema 映像。外部 fixture 修正限定 profile 后，152 个原生案例与保留 VM 的返回和三缓冲区 hash 匹配。此为有限同源/schema 资格，完整 core、Worker 和安装链尚待实际验收。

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
