# 整套 Core 闭环：精确 c703 的最短执行清单

审查对象固定为 `c70309069c56a222cd08d1cea93c6a50d159deb7`（tree `8bd22ba053564a0d85b8f9915cd90c53462cf924`），不是对正在变化的分支或当前 CI 作状态推断。原版本先列建议验收条件；本次补充下表中的原始执行记录复核与当前修复状态。未满足的退出条件继续保留。

**已闭合的历史问题不再列入：** authority/cold/contract 为 **1885/1884/1884**，authority 多出的 support contract 是刻意分域；漏 `cold_sha256_alias_prefix.hepta` 和旧 Worker pin 已在 c703 修复。主线/7e、旧 ce6 和旧组件回执不自动赋予 c703 完整交付资格。

分类：**A**＝实现已有、缺同源整链证据；**B**＝尚未闭合的实现或职责；**C**＝外部目标环境。Linux 交付按实际来源依赖推进：**01/02 可并行，03 消费匹配的 02，04 消费 03**；随后闭合 **05→06**。作者和完整语言范围 **07/08** 可并行实施；目标后端就绪后再做 **09**。任何改动产生新来源，后续资格都绑定新来源。

**避免重复运行：** 02 是来源依赖，不必成为额外的一次执行。若 03 的首次普通构建已完整执行同源 cold/post 链，应直接保管并消费该原嵌套回执；第二次 public 调用只沿原有 `--reuse-cold-for-false` 机制复用，不能伪造或改标冷报告。

## 原件复核后的当前状态

### 新进度（2026-12-13 14:35 EST / 19:35 UTC）

当前仍未完成全系统闭环。新结果各自绑定来源，不能拼成一条已通过的整套验收。

| 工作 | 本轮实际结果 | 未完成范围 |
| --- | --- | --- |
| 1888 原生链 9edc26e5 | post、release、安装、校验、安装源码重建五阶段成功，1967.525秒；首次与重建包335935663字节及205字节回执完全同，10992全源未变 | 默认双配置与完整Worker/MCP仍未通过该新来源验收 |
| 枚举消费者 7e59285f | 原外层成功终态已确认；root全解194成员/4434279字节，独立ELF/加载字节/5120完整RAX公式及13拒绝例复核通过 | 有限v7与x86范围；根未重新执行native |
| 构造逻辑 A7 785af4c7 | 30源码控制、368实际native、2154 captures和15检查全通过，152.955秒；1830+3/120秒预算及物理读取检查保持 | B4组合待原900秒源码门及1830秒普通入口；B3旧超时保留 |
| Runtime 45ce | release成功；独立保管及依赖核对通过；实际协议预检中native正常，参考程序exit2拒绝controller参数，完整1146启动0 | 正在d022完整controller链上做最小c703新来源，须单独构建/预检/协议验收 |
| Runtime69d原件 | root全读237成员/156993655字节及141309143字节报告；112断言、十x86进程/1030观测/4120完整RAX/50有界证明记录相符；八ARM原终态和40查询相符 | ARM该组目标执行false；所选包无x86原查询文本；45ce官方CI49151425348另行观察 |

完整新增原件：[1888发布重建](https://github.com/TrillionniumFoundation/Hepta/tree/b1ef2b41c69e1f284205a07ce51e1d9a721efabb/docs/audit/evidence/core08-enum-1888-9edc26e5-7e59285f/post-release-continuation)、[协议两次失败](https://github.com/TrillionniumFoundation/Hepta/tree/71a2f499ba0df363592fd5eb77d0d9055e5a5cb6/docs/audit/evidence/protocol-c703-source-reference-45ce-38b4)、[Runtime官方原件](https://github.com/TrillionniumFoundation/hepta-runtime/tree/a94c88c438e4dacea9fd80e36d0eb168f50e40e1/docs/audit/evidence/runtime69d-official-audited-20261213)。

根审计复核源代码、完整原输出、失败记录与机器可读进度见 [root-review-20261213-1935-38b4](../evidence/root-review-20261213-1935-38b4/README.md)。根未重新读整个335MB包，完整包字节比较由原执行owner完成。两次协议失败均保留：第一次是根观察器混淆源码摘要与ELF摘要、未启动两端；第二次才是实际CLI不支持。新的source reference不能忽略controller参数或迁移旧绿色结果。


以下保留18:36 UTC历史基线，当前以新增进度为准。


更新观察：2026-12-13 13:36 EST / 18:36 UTC。c703 原134文件ZIP及精确publication derivation报告已公开；根审计完整重读公开ZIP的134成员CRC、size和SHA。下列6e42后继和Runtime官方门不改标c703历史资格。

**入口校正：** 前版误将保留的 `hia_native_final_release_prepare` 内层作为当前普通入口。两个正式caller实际使用 `hia_native_final_proof_consumer_prepare`，其公开prepare/main选择37路径、50关系reader。历史内层失败保留，不作为当前正式入口失败；停止为旧内层造新wrapper。以下CORE-01已改为真实当前入口。

| 项目 | 已确认事实 | 剩余动作 |
| --- | --- | --- |
| CORE-01 | A5 0da10e04 原368次native、三图各两次/CAS与15检查PASS，144.664秒，2154 captures、10986完整源及物理身份同；20源码控制通过 | B3原source-command仍900秒超时，普通CLI未启动；60秒profile定位跨scope重复作者生成，保留每次检查与1830+3整门 |
| CORE-02 | c703 原19 families、60阶段 cold 与 post 通过；B/M固定点及源变更控制有效 | 精确原件直接复用，不能为表格重复执行 |
| CORE-03 | 精确6e42两默认配置完整PASS；每组native/reference为1/0，完成安装后自重建、实际pip与七CLI；公开ZIP210成员和10976完整前后源清单已由root复核 | 该默认交付阻塞已闭合；大包本体未由root重新整包读取，原c703失败与whole-delivery=false保留 |
| CORE-04 | c703续接39语义/36新业务、11路由PASS；273原件及39 jobs/677 RPC/36原deadline已完整关联；4c4e预检11控制及实际不匹配拒绝通过 | 原1146/1040 FAIL保留；45ce显式契约四组定向Rust检查通过，release构建中，新固定binary/full protocol尚未通过 |
| CORE-05 | ffe986离线整入口24.853秒PASS；root完整375原件160.3MB、SQLite十表122行、28请求摘要/86工件引用/分页和三次lease语义已复核 | 仍需native Worker/selector实际衔接、真实中断恢复和持久retirement；hosted策略与未决fixture保留 |
| CORE-08 | 9edc26e5新1888来源cold完整PASS：60相位、19类双编译器、479890nodes、B/M固定点；7e592正常nominal+原7消费者内层PASS | 外层状态待AI SSH恢复对账；新1888 post、普通发布/安装后重建、双默认分发及公共v7入口仍待独立门 |
| CORE-06/07/09 | 本次有限门不扩大其资格 | 保留持久retirement、作者工具与全部目标平台各自退出条件 |

c703 source-generation preparation的11调用与CORE-01的14图ordinary prepare是不同入口。精确c703较窄范围的通过不因cfa不同入口失败而失效，也不自动赋予cfa或修复后继资格。根审计完整读取原chain/build/default失败报告和独立复核；记录定位与摘要见主审计JSON的 `larger_native_integration.retained_c703_original_qualification_review`。原链仍明确whole-native-delivery、whole-stack-HIA、production均为false。

## CORE-01 · A · 完成 ordinary native prepare 的真实整入口

当前37-path/50-relation publication-policy reader、完整HIA source authors和ordinary prepare入口已存在；独立来源关系/组件检查不等于完整prepare成功。

**入口/证据：** [tools/hia_native_final_proof_consumer_prepare.py](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/tools/hia_native_final_proof_consumer_prepare.py) — prepare(root, write=False); main() 默认不带 --write 或 --suite；[docs/HIA_CURRENT_PUBLICATION_ROOT_ORDINARY.md](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/docs/HIA_CURRENT_PUBLICATION_ROOT_ORDINARY.md) — Entry points and acceptance；保留旧 f787 / AI job1a26870cb1b-10ced-c0f7 的1830秒timeout。

**依赖：** 无前置资格依赖；实现可独立并行。

**最小动作：** 在最终选定的冻结来源上取得完整 ordinary prepare(write=False) 原结果；不要把旧borrowed/component reader或历史source-relation控制当替代。

**退出条件：**

- 原1830秒总预算内完整入口正常终态，当前实际来源/物理capture与所有中间及终态产物逐项绑定。
- 若正常作者需要生成文件，先生成并冻结新的精确来源，再取得其自己的后续资格；旧timeout保留。
- 不以增加预算、将当前物理bytes替换成历史buffer、序列化一个成功selection record来关闭。

## CORE-02 · A · 取得最终同源 native-only cold 与 post-bootstrap 整链

HIA冷构建、冷调度器、原/修改编译器链和source-bootstrap入口已存在。c703清单1885/1884/1884已闭合，不再把eb32漏项或旧Worker pin当缺陷。

**入口/证据：** [docs/HIA_NATIVE_SELFHOST_METADATA.json](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/docs/HIA_NATIVE_SELFHOST_METADATA.json) — /required_replay; /native_cold_qualification; /native_source_bootstrap; /native_delivery_status/final_native_only_cold_install_rebuild_and_interface_gates_required；[tools/hia_native_encoder_profile.py](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/tools/hia_native_encoder_profile.py) — --current-contract（只证明当前contract，不代表cold）；[examples/hia_bootstrap/cold_source_bootstrap_entry.hepta](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/examples/hia_bootstrap/cold_source_bootstrap_entry.hepta) — hia-source-bootstrap。

**依赖：** CORE-01。

**最小动作：** 依required_replay调用 hia-cold-build、hia-cold，再由同一次真实cold产物进入 hia-source-bootstrap；使用完整当前authority及实际B3。

**退出条件：**

- 所选来源全部 cold input 实际 bytes 与契约匹配（c703 为1884，新 enum 域为1887）；同来源B1==B2==B3，M1!=M2、M2==M3、M3!=B3。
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

generation retention、at-most-once release、inode/fd身份、未知效果fencing和bounded pending容量已有；持久恢复journal与installed-release GC仍被明确列为未实现。

**入口/证据：** [docs/HIA_NATIVE_SELFHOST_METADATA.json](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/docs/HIA_NATIVE_SELFHOST_METADATA.json) — /native_retirement_state/durable_recovery_journal=false；/native_retirement_state/installed_release_garbage_collection=false；/native_generation_retention/retained_hosted_boundaries；[examples/hia_bootstrap/retirement_state.hepta](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/examples/hia_bootstrap/retirement_state.hepta) — 单次effect/identity release状态owner；[hepta/hia_native_retirement.py](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/hepta/hia_native_retirement.py) — 实际loader/fd/path custody与retry_cleanup边界；[tools/qualify_hia_native_retirement_catalog.py](https://github.com/TrillionniumFoundation/Hepta/blob/c70309069c56a222cd08d1cea93c6a50d159deb7/tools/qualify_hia_native_retirement_catalog.py) — PASS_RETAINED_CONTROLS_CURRENT_CONSUMER_PENDING；非whole release证明。

**依赖：** CORE-04、CORE-05。

**最小动作：** 将重启后仍必要的retirement权威与已安装release目录生命周期接入明确持久协议；保持进程内未知close/dlclose不可按旧数值重试。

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

**最小动作：** 真实 nominal→primitive→native compiler→object/shared linker→独立 C consumer，验证跨模块构造与 match；拒绝未知/重复 variant、borrow payload、私有类型暴露、未使用环和旧版本/错误返回。保留128 types、16 payload fields/enum、2048总fields、32variants、512flat、8MiB JSON等原有界限。三个新HIA作者的roundtrip已完成，机器执行仍在进行。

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
