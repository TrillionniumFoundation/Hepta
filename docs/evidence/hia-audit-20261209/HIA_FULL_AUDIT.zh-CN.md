# Hepta / HIA 整仓审计、修复与剩余验收

日期：2026-12-09。各历史执行快照保留原观察时间；后续增加18:56:08 UTC的runtime独立发布、19:08:08 UTC的Hepta561源码发布、新561原生cold回执，以及19:27:25 UTC读回的runtime413真实CI终态。源码发布、各次执行与CI资格分别绑定各自身份。本文固定源码身份，分别评价main、活跃原生候选、此次修复和在线服务；未完成、失败和历史记录均不当作当前通过。

## 一、结论

**HIA 已经具备独立语言和直接机器码后端的实质实现。它适合被描述为面向 Agent 的、带类型和资源语义的抽象汇编语言。现有证据不足以把它称为“整套后端和 runtime 已完全由 HIA 自我闭环、全语言绝对安全、全面快于 Rust/C++、同一套 HIA 源码在所有局域网手机和电脑上完成原生交付”的完成产品。**

这两个判断可以同时成立。独立语言不以“是否完全自举”作为成立条件；一个工具链用 Python 写过参考实现，也不会因此令语言本身变成 Python 的别名。判断直接后端，应查看实际生成 opcode、寄存器编码、分支、重定位和对象文件的路径，以及能否在拒绝 LLVM 路径时运行。判断自我闭环，则要追踪整个构建和交付图、实际执行产物与所有剩余宿主依赖。

本轮通过两个PR连续发布多次可复核修复。以下两条概述此前46d9／53阶段；457、561、413及组合源码2cf的执行状态与后续独立发布见下方检查点：

- [Hepta PR #1234](https://github.com/TrillionniumFoundation/Hepta/pull/1234)：此前46d9阶段覆盖发布竞态、通用 word-memory 作者误拒绝、AST 表示兼容、历史来源关系和形式证明文档；随后重新构造当前前端收据并再生完整 v96 语言覆盖清单。随后修复准入读取竞态、分开当前图与历史原测试域，并完成四处source staging与三处contract/authority读取边界修复。这一阶段提交为 `46d9db1595287208c15515e67ac7bb103acf47b8`；最终组合134项原断言零skip通过。
- [hepta-runtime PR #437](https://github.com/TrillionniumFoundation/hepta-runtime/pull/437)：此前53阶段在前五处读入修复后发布 `53ce7d73e4e849aea6eeb96d7d0591f6213d626f`，保留远端39e新增的两套编译器campaign，恢复239个控制输入并修复main relation/compose/prepare读入链。8460个源码文件逐Git blob、mode及SHA256独立核验，2617名字的完整绑定域不变。首轮234项通过后最后进程退出120；独立重跑16项通过，不能称单轮全部通过。后续registry/provider读入及稀疏规则已保存为独立4352检查点；与413的组合源码2cf诊断结果及独立25f32发布另列，均不继承旧结果。

固定7479保留一组完整cold与匹配107项SafeCore严格门同源通过的历史证据；同一源码的完整24项CLI门则23PASS/1FAIL，普通发行返回65、未产出wheel。后续实际发布561已经取得自己的完整新cold通过回执，安装仍在进行，匹配107尚未在561重放。两组身份和范围分别记录，不转授旧资格。[完整冷启动及安装失败摘要](CURRENT_NATIVE_INSTALL_7479.json)；[匹配证明门摘要](MATCHING_SAFECORE_7479.json)。

本轮还实际完成固定7479的同机HIA／Rust／C++基准，并独立复算全部248条观测。该u8算术任务的HIA耗时为C++的4.74–8.39倍、Rust的5.13–8.47倍，未表现出优势；这不是全语言排名。[完整方法、结果及原始数据](current-native-affine-7479/README.zh-CN.md)。

没有创建每小时续研任务。报告也不声称已经工作满 40 小时或所有 blocker 已关闭。

### 新检查点：后台完整依赖已发布，修正稀疏门仍失败

这一阶段的Hepta修复头为 `457ee5a698558c54891f8e1d9b4ff59f75e41f74`，树 `476536ed6d15b898df02c4b0e3d72d3d6296bb04`，直接 parent 为46d9。17个变动文件、全部9570个未变Git条目已独立核对；共9587文件。五处业务/机械源修复、四张完整图、独立绑定/原测试隔离和准备入口已固定。原binding/profile和旧资格未改写。[精确发布与源码清单](background-dependency-review/SOURCE_CANDIDATE.json)；[独立最终复核](background-dependency-review/FINAL_INDEPENDENT_REVIEW.json)。

后台完整构造有两组分别限定的真实原生记录：984次组件调用，以及1047次调用支持的14图历史基线/当前推导/当前严格重放。每轮保留14224节点与4786比较门；只四图的45个有类型身份字面量变化，其余十图逐字不变。根代理另独立读取487个输入、66079582字节并核对完整回执关系；没有把这称为HIASTD原生owner、whole release或安装通过。[完整图独立核验](CURRENT_BACKGROUND_DAG_INDEPENDENT_REVIEW.json)；[实际发布的原始压缩记录](https://github.com/TrillionniumFoundation/Hepta/tree/457ee5a698558c54891f8e1d9b4ff59f75e41f74/docs/evidence/hia-audit-20261209/background-dependency)。

第一次17文件候选虽然通过原8＋新12门，独审仍发现旧loader被二次按路径打开，可被FIFO阻塞，因此该候选没有发布。最终新调用链用21份已捕获不可变bytes执行硬pin旧函数的完整guard，随后继续FD复核。相同1090字节worker在旧版3.0054秒超时，新版0.40085秒明确拒绝；新原8＋14门零skip通过，另有7个独立adapter控制。本段记录发布当时的组件/源码资格；后续正常七root准备已通过，完整cold及安装仍见下方最新检查点。该阶段显式MANIFEST／固定stage支持未覆盖新依赖，后续由独立完整包后继561修复；旧pin与历史fixture保留。[捕获视图复核](background-dependency-review/CAPTURED_LOADER_REVIEW.json)。

runtime 已测的b00源码及264项单轮零skip门完整固定为独立检查点 `4352aa6435b095c43e964ab1b41de39988b01a85`，保留最初ENOSPC失败和两次源码采集记录。发布前原修复分支并发前进到 `413d0984dd5e3cf40909c264a728d69780668d04`，增加六个独立rebuilt-7d campaign来源，完整域为2623；它未被覆盖。后续已冻结严格组合源码2cf并分别取得269项通过与追加13方法失败记录，264项旧结果不转授。[b00检查点与原件](https://github.com/TrillionniumFoundation/hepta-runtime/tree/4352aa6435b095c43e964ab1b41de39988b01a85/docs/evidence/hia-audit-20261209/runtime-reader-followup)。

随后固定b00在原desktop完成了一次修正稀疏形状的真实300秒重放，结果为**FAIL**：3071项实际选中、5537项skip-worktree，2617个绑定输入齐全；本地Git检出和形状核验均计入预算，先行网络/源码采集另列。前五套57项通过，prepare第64项通过后，第65项完整正向投影在300.007620秒被TERM，后三原命令未开始。原结果与26份完整原件均已独审；另一个门后的3071文件只读复核在180秒超时，没有完整源码终态声明。这不是GitHub实际run，也不是整个网络获取都计时的Actions job。[完整失败摘要](CURRENT_RUNTIME_CORRECTED_SPARSE_300S.json)；[原结果和所有日志](runtime-corrected-sparse-b00/READBACK.json)。

### 18:37执行快照：正常准备通过，完整包后继当时仍在验收

固定457的正常七root准备已实际通过：原61次原生调用全部退出0、stderr为空；15个准备步骤全部在各自原120秒或30秒上限内结束并完成清理。总过程138.095899404秒，其中preseed 7.674858322秒、prepare 120.413777944秒；61次原生调用合计5.552494991秒。原1911来源、60phase及479890节点保留，两次正常配方再生逐字一致。唯一生成源码为374467字节的 `HIA_SELFHOST_CORE_SUPPORT.json`，SHA256 `9b123427af5dc64fb6dcd59839729434da5c64bdd8bc048cbbdfccf6ed2b781a`，原1910身份名字不变，只有六个来源摘要更新。**这是正常准备成功；尚未构成新源码的cold或完整安装资格。**[原prepare](normal-preparation457/PREPARE_REPORT.json)；[原preseed](normal-preparation457/PRESEED_REPORT.json)；[根独立复核](normal-preparation457/ROOT_REPORT_REVIEW.json)。

该次执行的400份完整原件共47408774字节均已保全，并逐成员独立读回核对名称、mode、长度及SHA256。压缩包6745707字节，SHA256 `f338ad1395084563f3eb2e1d12a72e485dbe3ef5dc1504782daf078526109b0f`。较早一次保全任务失去启动终态，只完成原身份future fence；其历史effects仍为unknown。[完整清单](normal-preparation457/PRIVATE_ARCHIVE_MANIFEST.json)；[400原件独审](normal-preparation457/PRIVATE_ARCHIVE_REVIEW.json)。

整包前置记录两个范围明确的问题。第一，固定457的3735条显式MANIFEST include及固定stage所用支持清单没有登记六项输入；其中 `tests/test_hia_native_release_dependency_binding.py` 会按setuptools默认测试文件规则自动收录。此处尚未实际生成并检查sdist归档，因此不能把这六项都断言为最终归档缺失；R23限定于显式清单／固定stage支持覆盖。第二，原27项NDU/调用方检查在真实457上26PASS/1FAIL、零error/skip；失败的trace检查仍要求旧48886字节builder，而当前正确源码已为51201字节。旧builder来源已按真实50353及5f3 Git全文确认，完整九段forward/inverse可复算。该快照时正在增加独立完整包后继和物理历史fixture；后继561及新执行结果见下节，旧profile、原27正文与失败日志保持。中途fixture漏收工具/自动包输入属于本轮修复工装问题，不另算产品漏洞；完整38项的最终同源PASS在该18:37快照尚未取得；后续final03和实际561的新结果分别记录。[六项显式清单遗漏](package-preflight457/MISSING_MANIFEST_INCLUDES.json)；[原27结果](package-preflight457/ORIGINAL27_REPORT.json)；[完整原日志](package-preflight457/ORIGINAL27.log)；[trace真实来源](package-preflight457/TRACE_SOURCE_PROVENANCE.json)。

A64入口另有一组新的9项纯契约检查实际通过、零skip、零禁止执行事件。新测试15556字节、SHA256 `7906394b78099c3aca55d1bb1c7bae0b7651dc946078a03ee89d9d2a5086252c`；CI仅增加65字节模块行，原命令与原类保持。合法x64/A64结合真实存在的输出父目录，分别到达预期的seal前哨点；unknown target/host/profile及来源身份拒绝边界单独检查。verifier和ELF布局使用明示mock，所有payload是ASCII占位符；没有编译或执行机器码，因而没有取得A64手机资格。它与先前离线时的另一个本地9项候选分开记录。[结果](selfhost-target-contract-new/RESULT.json)；[根独审](selfhost-target-contract-new/ROOT_INDEPENDENT_REVIEW.json)。

截至执行观察时，runtime组合源码固定为本地 `2cfad8b211eb9bb37ddc8ddc7a49db1a6a64e0ed`，树 `a7fbc66b790b09ebe3b70fde7b68df93f7b9f26d`，直接parent为实际413。全部8614个源码、325723864字节及13项变动已逐Git核对；8601项原条目、2623绑定域和六个并发campaign来源保留。独审完整重放current→413→53，以及单独投影到2609、2594的来源关系。七套完整检查共269项通过；另13项旧方法直接用于当前tuple后仍为10方法OK、2失败方法、1错误方法，日志合计五条failure records。九条命令都有终态，整体仍为**FAIL**。每命令900秒是诊断上限，不能替代原300秒整门。[完整源码独审](runtime2cf-review/COMPLETE_SOURCE_TREE.json)；[完整来源关系](runtime2cf-review/FULL_SOURCE_RELATIONS.json)；[全部既有回执复核](runtime2cf-review/EXISTING_RECEIPTS_REVIEW.json)；[原九命令结果](runtime2cf-review/raw/ASSERTION_GATES.json)。

环境中断后，原95549进程已无法获取终态，继续记unknown。持久Git对象和日志完好，重新恢复的8614份物理源码已全部核验；恢复操作没有生成新的测试PASS。另拟定的严格禁止全部ctypes.dlopen的历史13方法门，在静态审查中发现原标准库首次初始化会调用PyDLL(None)，故停在 `NOT_RUN_STATIC_GUARD_INCOMPATIBILITY`，执行方法数0；这是该额外守卫的限制，不能推出原13方法会失败或native qualifier main已经运行。[恢复回执](runtime2cf-review/SOURCE_RECOVERY_FULL.json)；[严格新门未执行的准确范围](runtime2cf-review/NEW_RETAINED13_STATIC_NOT_RUN.json)。

普通发行的stage29 UNPACK通过HIA源码、ABI与host custody构造；独立matching-cold的69组件门则读取 `tools/hia_core_unpack_transaction.S`。该1094字节.S被包策略列为development-only，仍不在1911原生授权域。两者不能混为同一资格，普通安装通过也不关闭R22。[固定457完整来源与路径](CURRENT_UNPACK_PROFILE_BOUNDARY.json)。

GitHub CI也按实际来源分开：runtime413有一个PR run（exact-head与prospective-merge两job）和一个push run；两run在18:37:17 UTC仍in_progress。prospective merge `4221b287e2a1e3887b8fbd740954a1b0789bbf1b`与413树相同，但身份不同。顶层CI并不执行嵌套 `hia/.github/workflows` 的300秒archive recipe。该执行观察时正在准备独立checkpoint；下方另列18:56:08的源码／证据发布，不把它当作更新后的CI终态。[完整CI范围](CURRENT_CI_SCOPE_REVIEW.json)；[18:37实际观察](CURRENT_CI_OBSERVATION_183717.json)。

### 后续发布记录：18:56:08 UTC，仅源码与证据发布

在上述执行快照之后，runtime独立检查点已发布为 `25f32efe9a51e53d4a1782f7165bddaaab00d635`，tree `5c2dabc3d2b314cfe36de1ba0f888fb63919aa20`，实际parent仍为 `413d0984dd5e3cf40909c264a728d69780668d04`。它保存固定source 2cf的13项修改、8601项未改源码和2623绑定域，并加入91份域外公开证据，共8705个条目。API对76个新blob、三个tree批次及独立checkpoint ref完成核对；同时读回原repair ref仍为413。根独审重算parent/source/v1/v2及分批树，读取全部91份公开payload；其范围不冒称再次读取全部8614个源payload。[实际发布与双ref读回](RUNTIME_413_READER_CHECKPOINT_PUBLICATION.json)；[完整publication独审](runtime2cf-review/PUBLICATION_V2_INDEPENDENT_REVIEW.json)。

发布位于 `audit/hia-runtime-413-reader-checkpoint-20261209-698def`，没有移动原PR修复分支。该分支不匹配固定顶层Runtime CI的push过滤；这不是对其他所有workflow触发情况的声明，也不是新的CI通过回执。R19／R21的组合源码状态现为已独立发布；七套269PASS、当前tuple旧13FAIL、aggregate FAIL、原b00 300秒FAIL、95549 unknown及新严格13门NOT_RUN均保持不变。没有转授native、whole product或安装资格。

本报告发布前的初审快照也完整留存，初审指出的旧阶段措辞、表格空行、私有路径投影和公开证据链接已在本版修正；初审内的原哈希仍对应修订前文件，不重写为本版哈希。[原初审意见](CHECKPOINT_PREPARATION457_INITIAL_READONLY_REVIEW.json)；[投影与修订记录](CHECKPOINT_PREPARATION457_EVIDENCE_PROJECTION.json)。

### 最新561检查点：完整包修复已发布，新HEAD cold通过，安装继续

Hepta实际修复HEAD已于19:08:08 UTC发布为 `561de993e1355ba6c104da7d10b0dd5ff6cd3b2d`，树 `1dcb327f5d5f586dceaab795b71502dba7560672`，唯一parent为457。此次仅13份生产／控制来源变动：7修改、6新增，父版本9580条原条目不变，合计9593个文件、610745191字节。根审完整读取全部9593份来源并绑定Git blob、mode、长度及SHA256，独立重算完整树；API对13个新blob、树、parent、CAS及ref读回核对。证据另放报告分支，没有为归档证据移动被验收的561。[实际发布](package-support561/PUBLICATION.json)；[完整来源和回执根复核](package-support561/ROOT_COMPLETE_SOURCE_RECEIPT_REVIEW.json)；[完整清单压缩件](package-support561/ALL_SOURCE_FILES.json.gz)。

新增完整package support profile保留原3735显式MANIFEST条目并增加12条，保留原5477历史fixture及5489当前物理捕获。七处完整来源关系加trace第八处均经正反变换和全文端点核验；原27方法正文、旧profile及1911原生授权／1910身份名字／476构造源／408和495 wheel资源域未收缩。生成core support只接纳正常457准备产生的六处摘要变化。**R23和R24的具体来源修复已发布，并有完整原检查通过；这些源码修复不替代whole installation。**[完整独审](package-support561/FINAL_INDEPENDENT_REVIEW.json)；[来源关系复核](package-support561/DATA_REVIEW.json)。

final03源码门在真实457检出＋固定13输入上执行，当前11＋完整历史27＋新A64契约9全部通过，零failure/error/skip/xfail/unexpected success，外层14.683684465秒；随后冻结本地eb83，其树与561一致。它不是发布后HEAD测试。第一次fixture缺项和第二次umask0077造成的原mode负控失败均保留；final03在新子进程选择0022，原测试未改。独立前置实验记录0077创建0600后chmod0600不改变mode，0022创建0644后chmod0600会改变；已删除的失败测试文件未追溯stat。author05原启动历史仍unknown，只完成原身份future fence。[final03原结果](package-support561/final03/final03-outer-report.json)；[全部执行身份](package-support561/final03/execution-identities.json)；[完整历史27原日志](package-support561/final03/original27.stderr)。

另一个新作业从**实际561**检出并核验9593文件，重新完成38＋9源码门（外层分别8.481245732及0.185230063秒），原12＋10＋11来源前置也分别通过。它使用operator Python3.14.4，未冒称workflow要求的GitHub Python3.12.14环境。[新HEAD完整外层原快照](current-native561/DRIVER_RUNNING_SNAPSHOT.json)；[新当前11](current-native561/source-controls/current-package-controls.json)；[新完整历史27](current-native561/source-controls/original-package27.json)；[原11来源门完整报告](current-native561/source-controls/actual561-binding-qualifier-report.json)。

该同一作业的完整新cold为 `NATIVE_COLD_SELFHOST_REPLAY_PASS`：60阶段全部封存，479890节点保留，14检查和19族original/modified全部通过；B1＝B2＝B3摘要均为 `cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03`。原nested180秒内耗时95.327909689秒，原cleanup3秒内耗时0.020208466秒，replay整体124.983207174秒；外层196.278760657秒还包括source admission和读取，不能省略或说成整个外层满足180秒。原1911授权域保持。根完整复核cold JSON的阶段／节点／结果／摘要，并逐一确认1911个cold来源摘要与9593文件的当前完整清单相符；该次复核未再次读取每个phase archive body。[完整原cold](current-native561/COLD.json)；[外层及限制摘要](current-native561/COLD_SUMMARY.json)；[根复核范围](current-native561/ROOT_COLD_REPORT_REVIEW.json)。

外层driver在223.8631109秒开始原24项CLI／两种真实安装；所留快照仍为running，没有该命令退出码，`passed=false`表示整个作业尚未取得成功终态。预收费445.41070194秒包括原依赖437.977705663秒和新基底检出7.432996277秒，原整门21600秒预算保留。安装、匹配107、Worker/MCP/freshAgent及R22独立69组件门仍不能从cold直接转成通过。[原authoritative running状态](current-native561/AUTHORITATIVE_RUNNING_STATUS.json)。

自动来源审计的完整24494字节版本绑定了setuptools78.1.1五份官方规则源；固定stage5477与静态sdist Git模型5763的差集并不是新产品漏洞。实际pyproject只声明`hepta`包；347个顶层Python模块、两个显式package-data Python文件和18项package-data已纳入静态审计，289个默认自动测试输入并未冒充原历史fixture。未执行sdist，环境file-finder、旧egg-info及所有允许的setuptools版本仍有明确边界。[完整规则与域](package-support561/automatic-domains/REVIEW.json)；[官方规则来源](package-support561/automatic-domains/RULE_SOURCES.json)。

### 后续CI终态：runtime413顶层Rust CI已成功

19:27:25 UTC读回GitHub：runtime实际413的PR run `48350140261` 于19:12:33 UTC completed/success；exact-head job `148468090189`和prospective-merge job `148468089736`全部步骤成功，分别于19:12:32和18:57:52结束。push run `48350117734`也已于18:51:25 completed/success。保留此前18:37仍in_progress的原观察，不改写旧快照。新观察时Hepta561的九个push run仍queued，未有Hepta当前CI通过结论。[完整GitHub终态原件](CURRENT_CI_TERMINAL_RUNTIME413_OBSERVATION.json)。

此成功范围为实际413顶层Rust CI；prospective merge仍是与413树相同、身份不同的4221。它未执行嵌套的300秒Python archive recipe，也不覆盖独立25f32／2cf的13项追加方法失败或其原生交付。Q10仅记录已验证的413 CI子范围，Q11的原300秒FAIL以及其他FAIL／unknown／NOT_RUN继续开放。

## 二、审计覆盖、版本与证据标准

| 对象 | 固定 commit | 本轮作用 |
|---|---|---|
| 首次取样 Hepta main | `56a6b17d4a01da4b11ebba547575e9b7981a9600` | 2884 个 tracked files；原源码门、直接后端、参考证明、两次冷启动 |
| 首次取样 runtime main | `69b34953bc4fd3bedc2170374a993df08c2fad69` | 5349 个 tracked files；实际 Rust MCP 入口及配置边界 |
| Hepta 活跃候选 | `7dffa867f8fa6cea68ecc1eafb373196850c0468` | 9501 个 tracked files；当前 native、A64、形式模型、构建/交付图 |
| runtime 活跃候选 | `6723b0868ae3c8d0a684786b97cc38301e4274c0` | 8021 个 tracked files；当前 native source、注册与公共构建 |
| 后续实际观察 Hepta main | `cab4183f64d60ae2517fcd57e267d195678bca8a` | 新proof-admission inventory合并；未继承旧main测试资格 |
| 后续实际观察 runtime main | `4cecfc3a5d3e1ab227b663751a3057ee30cdd10a` | 新JSON contract admission合并；与continuation区分 |
| 已发布完整后台依赖后继 | `457ee5a698558c54891f8e1d9b4ff59f75e41f74` | exact17-source变更；原8＋新14；后续正常准备通过 |
| 已发布完整包来源后继 | `561de993e1355ba6c104da7d10b0dd5ff6cd3b2d` | parent457；13变动、9593总文件；实际新HEAD源码门和cold通过，整安装仍在进行 |
| runtime b00独立检查点 | `4352aa6435b095c43e964ab1b41de39988b01a85` | 264项完整本地门通过；随后原desktop修正稀疏300秒FAIL |
| runtime组合来源／证据独立检查点 | `25f32efe9a51e53d4a1782f7165bddaaab00d635` | 18:56:08仅发布；parent413/source2cf；aggregate FAIL及原300秒FAIL保留 |
| runtime并发compiler后继 | `413d0984dd5e3cf40909c264a728d69780668d04` | 2623域；六个新campaign输入；组合和新native门未资格化 |
| 已发布 Hepta 第一组修复 | `47515971edf65799448d74604673f65190e43803` | tree `27e5617a651f3353cb30e3ad677ad7a74cbe4e69`；9516个文件 |
| 已发布 Hepta 元数据修复 | `5f3b526cc095e6ca6b31d81b1afeced6d9f06360` | tree `56d2fbf2df051ebed6a675c0009d7ed5f4ba1fcd`；9522个文件；真实Git全树/权限/单链接核验通过 |
| 已发布 Hepta 输入及来源门修复 | `7479a34c3d33eb8dca133400d8fe962d68ebf4d5` | tree `bb393fd4fa83a61a3da7af123c30ab76043ff833`；9536文件；直接parent5f3；17-file delta与实际发布后原预检通过 |
| 已发布 Hepta source staging/contract修复 | `46d9db1595287208c15515e67ac7bb103acf47b8` | tree `ca1e7dbc184c29e435a33a3614defe8e0f7d4ec0`；9581文件；直接parent7479；51项差异逐blob/mode与已测树一致 |
| 已发布 runtime 第一组修复 | `29a186c1758d30e110c8a0c5693eade7b770e207` | tree `a59c93ae87e5de67ec80b1e365b016ebab96fe0f`；8033 个文件 |
| runtime 恢复原控制输入的 source tree | `017523f003465f1bc11d2b35bc7c69d7fe89a39b` | 8033 原文件内容/权限全部不变，新增145个 |
| runtime 第二组修复已发布 | `a8ebc6347bd58747e3c46fe83c5da9da58ce3ec8` | 加24份取证文件后的tree `39bc3cc69da998646aac9ad29126aace5ba5cddc`；共8202文件 |
| runtime 第五读入器修复已发布 | `a7b23862c0ba25b399dc89c9a03e70f127215eba` | tree `834a606fc915f087e9bd265275bfc8da626f3fde`；7个原source文件变化、14份域外证据，共8216文件 |
| runtime main读入链及双campaign整合已发布 | `53ce7d73e4e849aea6eeb96d7d0591f6213d626f` | parent39e；tree `70dee76a39d52469c3248f64c9eddeaefdc8a4d0`；8460源码＋148域外证据，共8608文件；2617绑定域 |

覆盖方式是整仓文件/Git/声明域清点，加关键实现、调用路径、来源链、原测试和真实执行的重点审计；不是宣称逐行证明所有历史分支。另清点了 984 个 Hepta 分支和 1336 个 runtime 分支，用于发现正在开发的实现并查找原输入，未把这些分支全部合并或逐行审计。

必须分清六类证据：

1. 存在源文件，说明有实现材料。
2. source registry 登记，说明某个构建域包含它。
3. 源码控制通过，说明这些具体控制未发现错误。
4. 固定源码实际构建和执行通过，才资格化对应目标的具体产物。
5. 留存历史回执，只证明其绑定的历史输入和执行范围。
6. 形式证明，证明明确模型、假设和属性内的命题，不自动扩大到运行中的系统。

在2026-12-09 15:57:24 UTC的实际查询中，Hepta46d9没有pull_request run，但有九个push run处于queued；runtime53的pull_request及push各有一个Runtime CI，均queued。历史39e的Runtime CI48317061443已经success，不能转移给新53。旧a7的cancelled等历史状态保留。下文300秒archive_controls来自嵌套的hia/.github/workflows/hia-runtime-native.yml，并不是本仓顶层GitHub job；此前两次计时采用完整checkout，准确范围是“原十条命令＋原300秒预算”，不是exact sparse checkout复现。[当前CI观察](CURRENT_CI_OBSERVATION.json)；[稀疏规则与范围更正](https://github.com/TrillionniumFoundation/hepta-runtime/blob/53ce7d73e4e849aea6eeb96d7d0591f6213d626f/docs/evidence/hia-audit-20261209/runtime-source-convergence/QUALIFICATION_SCOPE_CORRECTIONS.md)。

## 三、HIA 是否独立，是否直接产生机器码

### 3.1 独立语言成立

HIA 有版本化 `hia-asm.v1` 语法、独立 typed Core、函数/基本块/显式控制转移、整数和借用 buffer、资源所有权与 effect 规则。汇编文本要先成为完整 Core，并通过 Core admission；不能只靠语法正确就接纳。它不像传统 x86 汇编逐条贴近某一台 CPU：一条带检查的 HIA 操作可能展开成多条机器指令。[汇编语法和作者边界](https://github.com/TrillionniumFoundation/Hepta/blob/47515971edf65799448d74604673f65190e43803/docs/HIA_AGENT_ASSEMBLY.md)

“智能化”对应 Agent 的发现、设计候选、选择显式机器计划、测量和反馈能力，不是 CPU 执行机器码时仍依赖模型。语言语义和确定性发码路径必须能脱离一次模型对话独立复现，否则机器码身份、证明和回滚均无法稳定绑定。

### 3.2 直接后端真实存在

main 直接 x86-64 路径实际生成 opcode、REX、ModRM/SIB、跳转和 ELF 内容。本轮直接后端 57/57 测试通过，包含实际 GCC/ld 调用边界、直接机器指令验证，以及 fresh subprocess 禁止 LLVM 的控制。这里调用外部链接器时，作用是链接目标文件；不能因此误写成 HIA 必须先翻译成 C/Rust/LLVM IR 才发码。

较新候选还有直接 AArch64 指令编码、ELF64 ET_REL、AAPCS64 和 CALL26 重定位，以及 HIA 编写的 A64 编译器/packer。旧结论“只有 x64，没有 ARM 后端/自举”已经过时。[直接 AArch64 参考路径](https://github.com/TrillionniumFoundation/Hepta/blob/7dffa867f8fa6cea68ecc1eafb373196850c0468/docs/HIA_DIRECT_AARCH64_REFERENCE.md)

### 3.3 “不用编译器优化”不等于没有翻译器

可以让 Agent 独占算法、布局、寄存器和指令形式的优化选择；汇编器只检查并执行显式计划。现有 machine-plan v2/v3/v4 已按这个方向实现：

- v2：函数/基本块排列、对齐、明确的立即数形式、固定 scratch register 交换。
- v3：真实 SSA scalar 到五个 callee-saved register 的赋值，独立重新计算活跃区间和干涉；可选 scalar CMOV。
- v4：满足全函数 leaf/opcode 限制后使用 r8/r9，并保持原 v3 行为。

这些选择会改变实际机器码，但 backend 不做盈利性搜索。当前仍预留旧 scalar stack slots，并不等同于已实现 frame compaction。该系统依然要执行 parsing、验证、ABI lowering、编码、重定位和链接；它们是确定性翻译工作，名称叫 assembler 还是 compiler 都不能免除正确性责任。[显式机器计划](https://github.com/TrillionniumFoundation/Hepta/blob/47515971edf65799448d74604673f65190e43803/docs/HIA_AGENT_MACHINE_PLANS.md)

## 四、是否已经能够用 HIA 写完自身整套后端/core

### 4.1 有实际的有界自举，不能把它否定为“只是解释执行”

本轮 main 冷启动在本地与独立 desktop 均实际完成 B1/B2/B3 和 M1/M2/M3 的六次编译调用。B1=B2=B3 的镜像为 673413 字节，SHA256：

`bfd603dd2b40974d2083b567b4295fb3975938da8435dd636514fc197c485de0`

M1 与 M2 不同，M2=M3；两台机器得到相同对应镜像。这是固定输入、有限 profile 下的真实固定点与源码变化见证。不能把六次编译完成冒充整个冷验收完成：两次完整 owner 最终均超时失败。

独立 desktop 的六次原生编译合计约 6.45 秒，主要时间消耗在前置参考计算、验证和归档。完整 owner 在 182.7595 秒结束，仅形成 6/38 个完整 phase receipt；本地另一次为 180.3046 秒失败。失败日志与清理回执均保留，没有增加原 180+3 秒预算。

此前修复提交 `5f3b526cc095e6ca6b31d81b1afeced6d9f06360` 取得的实际证据：原v96完整native cold回执为`NATIVE_COLD_SELFHOST_REPLAY_PASS`，60/60阶段封存、exit0且完成清理，14/14检查通过，19类程序的original与modified两套均通过。原qualification180秒和cleanup3秒保持；该cold回执记录nested96.667100795秒、cleanup0.019344095秒、wall116.679607897秒。外层native coordinator连同另有预算的bootstrap共190.305323208秒，不能把它省略成“全部构建只花116秒”。

实际B1=B2=B3均为646696字节，SHA256 `cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03`；M1为`89625c9a2f2157c24a6b9ce22321242b35cb21ecad0717dd8e539dd467e3f736`，M2=M3为`d502d1e0f5f913f53c202e74ce936c2139349bd3310ff912a07a836a57bfcc55`。原独立`compiler_from_cold_report`及`read_cold_build_inputs`接纳了实际产物和1911项来源，前后真实Git HEAD/tree/clean一致。observer的实际exec trace也通过，完整trace为11554958字节。[同目录精确冷启动回执摘要](CURRENT_NATIVE_COLD_5F3.json)

这一结果关闭了该固定源码、该Linux x86-64 profile的完整冷启动门，479890个已观测节点全部保留。匹配同一5f3及B3的原107项严格门随后也零skip通过，范围见7.1。后续7479已经取得自己的完整新cold与匹配107回执；它的全安装实际失败，fresh Agent尚未资格化。46d9及后续457ee均不能继承7479原生资格；实际561后续取得独立cold，107和整安装仍未由该cold资格化。

### 4.2 “没有 Python 产品输入”与“HIA 写完全部核心”不同

较新 v96 native 产品域的 1910 个输入中，1448 个是 `.hepta`，181 个是 `.S`，产品域内没有 `.py`。这是实质性的 native 进展。

但这 181 个汇编源共 1871833 字节；其中有实质性控制/数据流，例如超过六万字节的 `hia_core_edit_build_object.S`。不能把它们全部称为几行 syscall stubs。仓库中的参考 Python、构建作者、测试和历史留存也须按用途区分，不能单纯数后缀就宣告完全自举或完全依赖 Python。

当前 compiler profile 仍有明确容量限制，例如 128 functions、8192 instructions、1536 blocks、每函数256 blocks、source/output 1 MiB、16 parameters、6 results 等。有限自举不证明任意 HIA 程序、所有模块和 runtime 的自举闭环。

源码合同继续明确保留 whole-language self-hosted、compiler correctness、native execution sandbox 等强声明为 false。这些限制应作为工程计划的输入，不能通过改 true 或重写历史 receipt 关闭。

### 4.3 完成闭环的实际验收

一个可执行的闭环目标应要求：固定 source commit → 最小明确 seed → 构造 B1/B2/B3 → 相同实际机器码与语义变更负控 → 全部产品成员从同一 source 构建 → 干净环境安装 → CLI/Worker/MCP 实际运行 → 最终加载字节核对 → 独立重建一致。

本轮 `47515971` 的完整真实源码已经取得；fresh cold 在前端来源预检中拒绝旧 selfhost pin，尚未进入原生执行阶段。按原流程重构元数据后已发布 `5f3b526c`，其真实源码、原预检和独立主机的完整cold均已通过。进一步安装前置门发现旧source-compiler测试绑定与当前u64 successor输入域不一致，已用原严格正逆变换保留两个完整scope并整合发布7479。7479的独立完整cold已通过，随后原24项CLI实际23PASS/1FAIL，未取得wheel/install/Agent成功回执。随后46d9、457及561都保留这一历史失败。561取得自己的cold回执后正在完成新安装，原main结果、别的机器上的旧成功和单个组件结果均不能替代。[原生冷启动入口与来源边界](https://github.com/TrillionniumFoundation/Hepta/blob/47515971edf65799448d74604673f65190e43803/docs/HIA_COLD_SOURCE_BOOTSTRAP_ENTRY.md)

## 五、Agent 应如何使用新语言，MCP 是否必要

### 5.1 应当提供可发现契约；仓库已经有真实的 11 个工具

runtime main 的实际 MCP tools 是：

`hia_describe`、`hia_artifact`、`hia_read`、`hia_context`、`hia_inspect`、`hia_candidate`、`hia_verify`、`hia_emit`、`hia_evaluate`、`hia_adopt`、`hia_rollback`。

它们覆盖语法/目录发现、保留输入、冻结上下文、构造候选、验证、发码、测量、采用和回滚。新语言不需要先训练进模型参数才能使用；Agent 可以在首次任务中读取固定版本语法、opcode catalog、类型/资源规则、目标约束、少量可执行例子和结构化诊断。MCP 是方便的标准入口，不是唯一可能的通信协议。

main 的 provider 实际启动管理员固定配置中的 Python Worker，并绑定 worker/backend/catalog 摘要；模型参数不能任意选择 executable/host。较新 runtime 的 native source registry 已登记 38/136 routes，全部11个 HIA tools 都在其中，但98条尚未登记，逐route公开资格和整产品替换标记仍为false。[MCP provider](https://github.com/TrillionniumFoundation/hepta-runtime/blob/29a186c1758d30e110c8a0c5693eade7b770e207/src/mcp/hia_provider.rs)；[native source registry](https://github.com/TrillionniumFoundation/hepta-runtime/blob/29a186c1758d30e110c8a0c5693eade7b770e207/hia/native/runtime_mcp_sources.json)

### 5.2 建议继续沿用现有安全边界

Agent 提交 Core 和显式机器计划；确定性 backend 接纳并生成代码；独立 verifier 对实际最终字节检查；真实 workload 衡量全部成本；只有满足采用规则和 generation/epoch CAS 才切换。模型可以提出更激进优化，不能靠自然语言自称“证明通过”获得执行权限。

上下文应包含目标 ISA/ABI/CPU features、数据形状、允许误差、输入分布、资源上界、设备/网络/能耗条件和原成本预算。未知模型或未来复用成本应保持未知，不能填零令候选显得合算。

“直接机器码后端是 agent 接入位置”可以落实为经检查的候选/plan/emit 接口；不应意味着 Agent 跳过 verifier，直接任意写进程执行页。该接口不要求解释执行，也使优化选择可追溯；具体性能仍受可证明profile、ABI和保留检查约束。

### 5.3 在线服务与代码库不能混为一谈

本轮在线 discovery 返回的仍是旧 v8 目录与旧 worker/backend 身份，不能据此宣称最新 native 候选已经部署。一条相同 `hia_read` 返回旧失败任务：当时 Python 启动 ENOENT、exit127；今天同一路径已有实际可执行文件。当前观察器又无法从那条旧记录取得完整 durable stream witness，因此保持 unknown/refusal。

这说明“缓存发现可读”“现行源码有实现”“当前任务能重新执行”是三件事。此次没有清理旧 journal、重新发起未知副作用或激活未资格化 native bundle。需要独立的部署身份和 fresh consumer 验收。

## 六、NDU 能否从宏观优化 Agent 行为

可以，且宏观决策比重复一个已知的单标量最小值选择更有可能产生实际收益。适合的动作包括：更换算法/数据布局、批处理、选择执行设备、缓存与常驻、何时编译/证明、何时继续搜索、何时停止或保留 canonical fallback。

main 的 ranking 还经过固定 Rust bridge；较新候选已经把 ranking/响应策略的实质部分迁入 HIA native owner。这个所有权变化是真实的，但不自动证明 NDU 优于强普通策略。当前文档明确将旧advise_macro/advise_ordinary sidecars与provider campaigns视为退休的研究路线；native ranking owner和成本ledger不表示完整宏观controller已成为原生安装入口。

历史相同 scalar selector 实验中，64/64 pairs 选择相同候选，NDU 64/64 都更慢；ordinary complete-call median 约 0.0507015ms，NDU 约 11.865674ms。它限定于记录中的 `55fe9e39` 历史 source/单机/profile，不是当前 HIA port 的测速，也不证明宏观规划没有价值。它排除了“换上 NDU 名字就必然产生信息或收益”的说法。[固定 main 中留存的 scalar 强对照结果](https://github.com/TrillionniumFoundation/Hepta/blob/56a6b17d4a01da4b11ebba547575e9b7981a9600/docs/HIA_NDU_SCALAR_CONTROL_RESULTS_20261108.md)

下一项有意义的实验应固定同一候选池、forecast、任务目标、预算和 tie rule，在真实 prepare/keep/evict/abstain 多步任务中比较强 ordinary controller 与 NDU。计入 model/token、校准、搜索失败、证明、构建、部署、回滚、维护和实际未来使用次数。预注册何时判定获益、无差异或劣化，保留完整负结果。[宏观成本契约](https://github.com/TrillionniumFoundation/Hepta/blob/47515971edf65799448d74604673f65190e43803/docs/HIA_AGENT_MACRO_POLICY.md)

补充的只读审计核了固定7479的29份真实Git源码，并由根代理逐字节独立核对。当前 `require_net_benefit=true` 在hosted与native采用入口都以 `E_HIA_COST_INCOMPLETE` 拒绝；完整模型/发现/采用/未来使用账目未闭合。现有ledger确实保留失败、取消、unknown和重复计费拒绝，不能说它把未知成本一律当零。

原multistep每个arm分别生成候选和校准，因此可以研究整个策略的端到端结果，不能直接隔离“NDU排序本身”的增益；后者需要同池同信息的配对输入。最终导出、导入前工作、历史bridge构造和美元费用还有明确未计范围；`expected_calls`与运行时预测不是已实现使用量。当前Journal在operation之后落event，未在该层先持久写started；这是静态发现的崩溃恢复证据缺口，本次没有声称发生真实账目丢失。详细八项边界及闭合条件见[成本、采用、回滚审计](NDU_MACRO_COST_AUDIT.zh-CN.md)及[独立29-source核验](NDU_MACRO_COST_INDEPENDENT_REVIEW.json)。

## 七、形式证明、安全性与性能之间的真实关系

### 7.1 项目有真实 verifier，作用范围必须按属性陈述

Safe Core 独立消费 supplied Core、object 和 final ELF，重新解码机器指令，不只是比较 producer 自己生成的哈希。主要义务是调用契约非空，以及不存在内存逃逸、ABI破坏、无终结结果、Core与最终机器码在返回/abort/调用者内存上的差异。

当前 v1–v6 共同边界包括一个 primitive function、一个 scalar result、至多16无环blocks/64operations、至多一个borrowed buffer、至多六个ABI words、Linux x86-64 SysV/ELF。新版本扩展了 unsigned/signed arithmetic 与 casts；一般 call、loop、allocator、concurrency 和所有平台不在这套完整证明内。[机器码验证范围](https://github.com/TrillionniumFoundation/Hepta/blob/47515971edf65799448d74604673f65190e43803/docs/HIA_SAFE_CORE_MACHINE_VALIDATION.md)

固定5f3已用接纳的当前cold/B3实际构造匹配native decoder和CNF helper。官方Z3 4.15.4.0 wheel完成38块逐fd捕获、整包SHA一致和隔离安装/import后，原七模块107项strict runner全部PASS、零skip，测试用时55.230秒，外层57.537871727秒；源码HEAD/tree/clean和cold/helper/manifest pins前后一致。此前7d的92PASS/15skip严格FAIL保留；缺失helper的15项此次实际执行。107项包含hosted reference和身份控制，不能统称为107个原生形式证明，更不授予verifier/solver实现、全语言或整安装正确性。[固定5f3摘要](MATCHING_SAFECORE_5F3.json)；[完整107项日志](MATCHING_SAFECORE_5F3.strict107.log)

固定7479随后独立通过同一完整107项：新cold/B3、实际新构造decoder/CNF及九项输入pins匹配，原七模块全部执行，零skip；测试92.845秒、collector111.234352024秒，源码前后clean。Python为3.14.4，Z3为4.15.4.0。这保留了5f3与7479的各自证据，不将任一结果转移给46d9。[固定7479摘要](MATCHING_SAFECORE_7479.json)；[完整107项原日志](MATCHING_SAFECORE_7479.strict107.log)

### 7.2 本轮真的执行了 Lean 内核检查

固定 Lean 4.19.0 对七个模型、114个定理完成实际 kernel replay；修改 capability kind 的负控被内核拒绝，原公理允许列表保留。这闭合了“只是列了 theorem 名字、没有实际内核重放”的证据缺口。

但这些是抽象模型。执行中的 HIA verifier、native CNF solver、Core-to-formula、ISA/ELF/ABI model、loader 与被证明模型之间的实现对应关系还没有完整证明。当前 native UNSAT verdict 仍在可信基础中；SAT witness 的回放并不能替代 UNSAT 证书。

可行下一步是让搜索器输出 CNF 不可满足证书，由小而独立的 checker 核验；再证明 Core→公式→CNF 与实际ISA/最终加载字节的对应关系。Lean 已有 LRAT checker 的 soundness 定理可供设计参考，但简单使用某个编译执行的检查器并不消除其自身实现信任。[Lean 证明验证](https://lean-lang.org/doc/reference/latest/ValidatingProofs/)；[Lean LRAT checker](https://lean-lang.org/doc/api/Std/Tactic/BVDecide/LRAT/Checker.html)

### 7.3 能够在特定属性上超过 Rust，不能承诺无条件绝对安全

Rust safe code 不保证功能正确、无死锁、无资源泄漏或永远终止。若 HIA 对某个明确函数证明了功能正确性、资源界、整数行为和最终机器码对应关系，它能提供超出普通 Rust 类型系统的具体保证。比较应写出性质与适用域，不能只贴“更安全”标签。[Rust 对安全代码允许行为的说明](https://doc.rust-lang.org/reference/behavior-not-considered-unsafe.html)

HIA 仍依赖准确规格、可信硬件/OS边界、调用者满足前置条件、外部指针有效性、正确 loader 等假设。形式证明可以证明一份错误规格被正确实现；模型外的系统错误也不会凭空消失。成熟的形式验证系统同样明确列出硬件和环境假设。[seL4 验证假设](https://www.sel4.systems/Verification/assumptions.html)

“规避编译器黑盒”的可实现方向是减少对复杂优化器的信任，并对它的最终输出独立验证。把复杂决策移给 Agent 后，Agent 本身也属于不受信任的 producer；正因为不信它，才需要可独立检查的证明和测量。改名为汇编器不会取消发码器可能有 bug 的事实。

### 7.4 离线证明可以与高速执行兼容，但汇编不保证最快

证明成本可以发生在构建/采用阶段，成功后机器码执行无需解释器。因此对可证明消除的检查，可以实现低运行开销。若属性还无法静态证明，就必须保留检查、限制程序或拒绝；不能同时删除检查和声称同样安全。

现有机器计划没有实现通用全局优化器。Agent 可以根据真实 workload 生成并选择更佳算法和计划，但所有程序、设备、输入都全面超过优化后的 C++/Rust，是不成立的普遍承诺。两个系统生成相同机器码时不会出现语言名称造成的速度差。

仓库保留的历史 affine(u8) 实验在 GCC14.2 `-O3 -flto`、31paired rounds 下，四种 HIA 版本耗时约为 C++ 的1.95–2.06倍；C++是短LEA+RET，HIA包含公共ABI适配和内部调用。它是实际反例，限定旧source，不是当前版本排名；没有同项 Rust 数字。[固定main中留存的affine ABI基准与原source](https://github.com/TrillionniumFoundation/Hepta/blob/56a6b17d4a01da4b11ebba547575e9b7981a9600/docs/evidence/hia-audit-20261206/affine-abi-benchmark/README.zh-CN.md)

本轮实际使用固定7479及其通过原cold准入的B3构造四个原生产物：scalar add/mul的ELF object，以及buffer add/mul的flat code。然后在同一Xeon E5-2673 v3、固定CPU47上，与GCC13.3及Rust1.95的O3/LTO版本交错测量。工作负载是`u8 → (3*x+1) mod 256`，穷尽256个u8输入并检查buffer边界哨兵。只比较相同ABI，buffer域要求有效且不重叠的输入/输出。[完整协议、实际源码和产物身份](current-native-affine-7479/README.zh-CN.md)

| 当前HIA变体 | 中位ns/call | 每轮配对耗时/C++的中位数 | 每轮配对耗时/Rust的中位数 |
|---|---:|---:|---:|
| scalar add | 16.0724025 | 8.3864569 | 8.4722321 |
| scalar mul | 13.5736855 | 7.1019443 | 7.1681095 |
| buffer add | 18.7406545 | 5.4420119 | 5.9235478 |
| buffer mul | 16.2865880 | 4.7412735 | 5.1334503 |

31轮每变体每轮200万次依赖调用，预热20万次；保留248条原观测，无离群值删除。根代理独立复算shuffle顺序、有限u8状态环终值、中位数及16个配对bootstrap区间，全部一致。完整75成员归档与61成员measurement清单逐字核验，真实二进制和反汇编均已保全。[原始CSV](current-native-affine-7479/measurement.csv)；[独立复算](current-native-affine-7479/independent-review.json)

这些数字没有证明性能优势。反汇编显示当前HIA scalar入口有80字节包装栈帧、参数数组及内部调用，而该任务的C++/Rust入口只有几条指令。CPU未独占，频率和共租负载未控制；ns/call不包含构建、验证、模型、搜索、传输、部署成本。本实验未执行v2–v4机器计划、未测NDU，也没有独立最终机器码证明，不能归结为整个语言的速度本质。

后续显式机器计划位于`emit_program_machine`组合入口，B3 source-only `compile_stage`本身没有machine_plan参数。正在按匹配7479的实际原生HIA owners构造可验证计划候选；它仍有宿主对象桥/链接边界，不能冒称B3已直接接收机器计划。原69-owner构造在第五个builder正确拒绝未被cold authority声明的`tools/hia_core_unpack_transaction.S`，保持FAIL；另行命名的保留host-unpack的68-image实验不关闭这道原门。[authority缺口](CURRENT_UNPACK_AUTHORITY_BLOCKER.json)

单独保留host UNPACK的显式计划尝试随后实际exit1（AssertionError），日志虽记录了10个产物身份，但完整campaign未通过，最终机器证明和新计时都未执行。随后该子任务又收到平台内容风险拦截，当前停止这条路径，不重试或改写绕过；只读NDU成本审查继续。平台拦截和原生job的断言失败是两件不同的事。[完整终态及未完成边界](CURRENT_NATIVE_PLAN_ATTEMPT_FAILED.json)

## 八、跨平台与局域网全部设备

| 目标 | 代码或执行证据 | 尚未完成的当前资格 |
|---|---|---|
| Linux x86-64 | 直接发码、有限自举；固定5f3与7479各自完整cold/匹配107严格门PASS；7479全安装FAIL | 新46d9同源资格、修复实际发行构造、install/freshAgent及最终加载证明 |
| Linux AArch64 | 直接A64/ELF/AAPCS64、34场景、仿真与原调用控制 | 全产品目标observer、安装、验证、MCP |
| Android ARM64 | 历史真实手机compactcompiler/packer自举与Core执行 | 当前同源全cold180+3、compactCoreJSON、installedMCP |
| macOS ARM64 | native Mach-O admission 留存实机证据，本轮独立核验archive | fullcold、安装和整套nativedelivery |
| Windows / iOS | 本轮未见对应完整现行交付和实机验收链 | ABI、对象格式、宿主接口、加载权限、签名和部署验收 |
| GPU / NPU | 另需设备API、驱动、内存/异步模型 | 不能从CPU后端存在推导为支持所有加速器 |

Android 历史 compact profile 的 compiler 是974184bytes，wrapped executable975696bytes，记录33次物理bootstrap、12负控、另16次encoder mutation/restoration，以及34个场景的354positivecalls/25traps/2negatives。该证据必须保留历史source身份；本轮没有重新执行那组手机campaign。[A64 compact profile](https://github.com/TrillionniumFoundation/Hepta/blob/7dffa867f8fa6cea68ecc1eafb373196850c0468/docs/HIA_AARCH64_COMPACT_PROFILE.md)

Darwin 留存核验本轮4/4通过，核对6198buffercases与7CLI结果，保留首次SDK失败。执行核验的宿主是Linux；不能称为本轮Mac实机通过。此前对三个配置host的只读hardware_snapshot调用均超时，也不能据此推断它们的架构、认定手机缺失或给予平台资格。

**一份 HIA 源码跨平台是合理目标；一份 x86 机器码无条件运行在所有 ARM 手机上不是。** 要定义共同可移植Core和每目标lowering/ABI/capability profile，在目标上构建不同机器码。局域网负责发现和通信，不能替代目标的执行权限、系统服务和生命周期。

iOS 对可执行代码的签名和动态可执行内存有平台限制；Android 官方也要求慎用动态代码加载，并说明某些远程加载形式与GooglePlay政策冲突。这些是部署架构约束，不能靠直接输出机器码跳过。[Apple代码签名](https://support.apple.com/guide/security/app-code-signing-process-sec7c917bf14/web)；[Apple运行时安全](https://support.apple.com/en-sg/guide/security/sec15bfe098e/web)；[Android动态代码加载](https://developer.android.com/privacy-and-security/risks/dynamic-code-loading)

现实交付应允许部分设备仅作为授权RPC客户端，或运行预签名/AOT内核；真正本地动态生成执行则仅在目标平台明确允许的环境进行。必须让用户知道在哪个设备实际计算，不能把远端代执行称为该手机原生支持。

## 九、本轮已经修复的具体阻塞

### 9.1 Hepta wheel 发布竞态

原发布逻辑可覆盖既有结果，且存在symlink/部分写入暴露风险。新增真实文件系统负控中，前五项在旧代码3失败、2通过。修复使用同文件系统私有staging、fsync、非覆盖hard-link发布，以及绑定descriptor的O_NOFOLLOW/O_NONBLOCK内容/inode复核。九项原新增控制全部通过，另四项独立复核通过。

失败清理会核inode后unlink；这不是原子“仅删除同inode”的系统调用，也不是抵挡任意同uid攻击者的sandbox。报告不作这种超额承诺。

### 9.2 word-memory 作者及 AST 兼容

通用word-memory作者原来误要求discovery专用六helper全存在，导致合法A64准备报错。现在只有六个专用helper的完整AST全部匹配时，才整组选择其专用inline实现；其他情况将该专用helper选择表置空，使用普通generic调用。generic源码可以只有部分helper或使用不同AST，并不因此被拒绝；严格默认路线不变。另固定Python3.12/3.13+的AST空列表表示差异，保持原AST/table pins和已发布HIA字节。65项原discovery/history及21项原A64控制通过；后者含1964returningcalls和317expectedtraps。

### 9.3 来源关系与证明文档

四条current→historical关系原来陈旧。修复保留原16项完整域、其余12行及原Git源字节，并修正依赖的迁移/wheel历史读取。独立复核通过，未靠重新标记旧资格迁移到新源码。形式README同时补上native HIA solver/projection与Python/Z3 reference两条实际可信边界。

### 9.4 runtime 四个读入器 FIFO 竞态

原代码lstat后重新按路径read_bytes，真实替换成无writer FIFO后会阻塞，读后检查永远到不了。四条路径均复现超过3秒外部期限。修复改用不跟随symlink、非阻塞descriptor capture，读前后比较dev/ino/mode/nlink/size/mtime/ctime，按原size+1限制读取并始终关闭fd。新6controls通过；独立12项迟到替换/同inode改写负控全部拒绝且无fd泄漏。

### 9.5 runtime source producer 静默丢失28项

原manifest登记2609个sources，正常producer却只再生2581个。核对28个遗漏项与原Git/manifest后补全live relation，保留全部原2609并加入3个修复输入，共2612；未改producer逻辑，只更新真实map身份。原verify_current和外部作者8项均通过。

### 9.6 原验收缺失145个输入

进一步恢复了原prepare、migration固定输入、workflow投影、catalog/control、native graph、SSH与fixtures。总新增16196886bytes；原8033文件的Gitblob和mode逐项不变。125个native/control实物另作独立完整复核。

其中106项绑定可取得的原b93来源；固定migration/SSH/fixture按原硬pins恢复；3wrapper由原producer完整再派生；两项缺少独立2004原来源的reader/control明确标为新的45donor authority。没有把取不到的2004整树身份写成已证明。

最终同一source tree原95current tests、70prepare tests、6capture tests的断言全部通过并退出0。继承的archive_controls工作流规定整job300秒，包含checkout及70项之外的多组控制；本机这70项单独耗时422.637秒，已经超过整job预算。该recipe使用Ubuntu24.04系统Python，位于hia/.github/workflows下，并不是当前顶层激活的GitHub job。缺失输入已修复，整个原recipe及原时限仍待验收，另一个Python3.14profile不能混算。prepare/registry/migration/README按原producer对修复后source tuple再生，原逆变换、false资格标记和原生产门槛保留。它关闭缺失控制输入的阻塞，不替代原公共imagegraph整图构建、完整cold和安装执行。

恢复的逐文件来源、终态日志和独立审查见[已发布 metadata restoration](https://github.com/TrillionniumFoundation/hepta-runtime/blob/a8ebc6347bd58747e3c46fe83c5da9da58ce3ec8/docs/evidence/hia-audit-20261209/metadata-restoration/README.md)。

### 9.7 第五个公共源码 producer 的 FIFO 竞态

进一步沿原调用图找到 `hia/scripts/hia_native_public_source.py:checked()` 的独立读入边界。两个独立负控都复现了 stat→按路径read_bytes 时被替换成FIFO而阻塞。已发布的 `a7b23862` 改为O_NOFOLLOW/O_NONBLOCK/O_CLOEXEC的descriptor读取，绑定原dev/ino/mode/uid/nlink/size/mtime/ctime，按原size+1读取并始终关闭fd。此owner原先允许稳定hardlink，修复保留这一语义；不能把其他四条reader的单链接策略硬套进来。

完整2612项source binding、旧28项补链、原四条修复与全部历史逆变换保留。7个既有source文件随原producer再生，新增14份域外证据。最终13capture、95current、70prepare共178项断言通过；70项仍耗时389.945秒，未满足继承整job300秒预算。[第五读入边界修复](https://github.com/TrillionniumFoundation/hepta-runtime/commit/a7b23862c0ba25b399dc89c9a03e70f127215eba)

### 9.8 语言覆盖清单与活跃契约不一致

原覆盖清单仍写v95，而当前源码支持契约为v96-borrowed-u64-flat。原始完整性测试在475上失败；使用原producer完整再生后，仅profile、三个来源摘要与两个契约字段共6处变化，原case集合和所有false资格声明不变。32项原严格源码/descriptor/release-contract控制通过、零skip。该清单不属于1911项native authority或1910项native release contract，没有缩小其中任一域。

### 9.9 当前前端收据引用旧selfhost源码

475上的fresh cold实际以exit1结束于原预检，错误为frontend清单仍绑定旧selfhost；原180秒native阶段尚未开始。这份失败、stderr和witness完整保留。

修复先运行原author的80项真实输入和5项HIA输出，再用原七个固定seed执行原constructor两轮，每轮55次原生调用，原30秒单调用限制不变。两轮都实际编译当前selfhost，583856字节产物摘要均为`a6856bf889f225a8a106eda90dfa5b4dd6be2996a8572d532b7cafec82a65ab5`。最终两个frontend ELF与已发布的两个ELF逐字节相同，bootstrap和全部可执行文件未变。重新生成的manifest及sources.hiasxm绑定当前源码；原producer删除了只描述旧manifest的publication projection，未伪造新构造来源。

独立复核检查原报告、80inputs/5outputs、七原roots、八bootstrap产品、14source pins及110次调用的实际root/前序产物来源。新提交5f3的原`_frontend_inputs`和`_capture_native_sources`准入通过，1911个authority成员、1924个物理捕获文件。5f3随后已单独通过完整冷启动，具体见4.1。该组件manifest中的两项whole-pipeline资格声明仍保持false，不用组件收据代替新cold回执或全安装资格。[重构、原负控与独立复核](https://github.com/TrillionniumFoundation/Hepta/blob/5f3b526cc095e6ca6b31d81b1afeced6d9f06360/docs/evidence/hia-audit-20261209/metadata-repair/README.md)

### 9.10 已发布的 Python 准入输入边界修复

继续沿原真实调用链复现了三个入口的FIFO阻塞：receipt完成fingerprint后重新按路径read_bytes、wheel完成fingerprint后由ZipFile重新打开路径、以及prepared metadata直接读取FIFO。新增14项控制在真实未改5f3上为6PASS、5FAIL、3外部期限错误，三处阻塞各由一秒安全计时器终止；没有把它们当作当前native syscall实现的缺陷。

隔离候选使用先核regular类型与完整stamp的非阻塞descriptor；fingerprint只读原stat extent加一，receipt声明先过caller maximum，首次和终态hash均受声明extent限制。ZipFile使用已经接纳的fd；prepared metadata保留原有稳定symlink行为，同时限定固定长度并核fd/path前后身份。稳定hardlink和owner语义不变。最终同一候选63项严格控制通过、零skip，另4项独立晚写/换inode/read异常/坏ZIP清理控制通过。修复已与安装来源门整合发布7479；组合85 strict controls通过、零skip，实际发布后的原1911authority/1924capture预检也通过。5f3 cold资格不转移到7479。相邻source snapshot、source-contract和private trace-log不在此组修复范围。[已发布范围和独立复核](https://github.com/TrillionniumFoundation/Hepta/blob/7479a34c3d33eb8dca133400d8fe962d68ebf4d5/docs/evidence/hia-audit-20261209/native-admission-capture/README.md)

### 9.11 已发布的当前图与原历史测试域分离

原23项安装前置门的6FAIL/5ERROR保留；其原因是将当前u64 successor传给固定旧输入域的11项测试。修复以五个正常author及原严格successor验证当前五张完整生产图，再通过六个明确inverse/forward关系在物理私有fixture重建旧输入，原封不动执行完整12159字节的原11-method文件，最后重验全部164个物理输入并再次正向生成当前图。旧profile、旧pin、production graph、测试body和时限均未改。十项新拒绝控制、原12项fixture及R13相关控制组成85PASS；独立实际重放也PASS。7479随后独立执行原完整安装门并实际失败，详见9.13。[完整双域回执与独立复核](https://github.com/TrillionniumFoundation/Hepta/blob/7479a34c3d33eb8dca133400d8fe962d68ebf4d5/docs/evidence/hia-audit-20261209/current-source-binding/README.md)

### 9.12 来源链上的后续实际读取缺口

runtime在9a候选的main relation入口复现regular stat之后换FIFO的阻塞，外部观察3.00748秒后终止。对实际prepare、compose及其生成reader的整组修复，冻结候选已通过22capture＋14main source＋95current＋70prepare＋16transport，共217项原断言；另六个真实FIFO切点和完整13文件来源tuple独审通过。其旧绑定域为2612。远端新增39之后，已保留原7d/fc5e campaign和2609→2594前驱关系，重建完整2617域并发布53；217旧scope没有转移，新的234＋独立16控制分别记录。1139个tracked Python路径上的266个静态匹配仅用于查调用链，不是266个漏洞。

Hepta的四处source staging与三处contract/authority读取修复已经发布46d9。原staging十一项为2PASS/5FAIL/4外部阻塞错误；原contract十七项中5方法完全通过、8方法失败、4方法出错（subtests合计17失败记录、5计时错误）。修复使用已接纳regular fd、原extent加一和终态fd/path身份。两个JSON reader保留稳定symlink/hardlink；native成员保留拒绝symlink、允许hardlink。authority原1MiB限制提前到读之前，恰好1MiB仍被接受；contract不新增任意全局cap。四个Python文件均不属于1911 native authority，原HIA策略、旧pins和源码域未改。

最终组合134项原断言全部PASS、零skip，13.520650577秒；另3个staging独立物理切点与5个contract独立方法通过。最初稀疏检出缺少原输入和source marker造成的准备失败也完整保留，补齐原Git字节后才得到最终134结果。[已发布修复、完整原失败与独立复核](https://github.com/TrillionniumFoundation/Hepta/blob/46d9db1595287208c15515e67ac7bb103acf47b8/docs/evidence/hia-audit-20261209/source-staging-and-contract-capture/README.md)

runtime registry的独立读取入口也复现FIFO阻塞，已有离树FD修复及纯解析优化原型。原49次物理读取的顺序、字节、完整registration及原预算/递归/坏指令/可变JSON控制保持；仅复用已捕获不可变指令字符串的regex Match，fullmatch调用由1362435降至20563。局部诊断包含观察器成本，不能转述为机器码快于Rust，也未关闭原300秒整组门。R19已形成独立11文件候选并通过8项新增实际控制，尚未并入已发布53；构建层成本诊断不是原300秒验收。

### 9.13 当前完整发行构造的真实中断

7479的完整24项CLI全部执行，23PASS/1FAIL、零error/skip，885.567秒。默认omitted构造在原native owner的ordinary-release阶段返回65，597.016584159秒，timeout flag为0；外层owner返回74并确认清理。首个wheel未形成，第二个false-selector构造未启动。冷启动通过和测试方法数完整不等于这两项安装已完成。[原阶段回执与预算摘要](CURRENT_NATIVE_INSTALL_7479.json)；[完整24项日志的显式路径投影](CURRENT_NATIVE_INSTALL_7479.strict24.log)

完整320项工作目录与原stage表对齐后，断点落在proof之后、background_core之前。对29张原构造图的3045项可静态确定源码比较，发现background_core四处、background_rank八处仍锁定旧NDU错误源码及packer；另外2985项编译产物比较仍需实际执行，未被静态扫描宣布通过。原B3编译的原release_dag/release_owner比较节点实际复现current222909字节对retained222318字节的exit65；old/old与current/current组件正控通过，原图和策略未改。

591字节入口变化来自固定9dcc8256提交：新增显式u64 error_size入口，原f0及所有后文逐字不变，packer相应移除旧41字节前缀。独立读取原Git前后全文确认了这条关系。真实原生组件复现phase202仍要求FEEDBACK等于0、新入口却返回72字节长度的错误，原9项控制完整保留。正常原作者仅改为FEEDBACK等于n，并保留1..4096边界及长度一致性，候选15项实际控制通过。另发现机械桥的mov eax,eax会截断高32位；原HIA packer生成的新桥已在14项旧/新实际对照中保留完整u64及错误哨兵。五文件候选及其正常作者再生经过独立复核；这些是组件证据，不是整安装通过。仓内没有可直接复用的完整当前background作者，因此新增构造器必须受固定完整图、全部未受影响断言和可逆来源关系约束，不能冒称已有作者或仅更换旧hash。[已保全来源关系和原生负控摘要](CURRENT_NATIVE_BACKGROUND_SOURCE_FAILURE.json)


### 9.14 runtime整合及新发现的独立边界

已发布53直接接在实际39e上：239个控制输入增加、15项修改，8206个原父文件的blob和mode完全相同。根逐一核对全部8460个源码的SHA256，独立provider审查重建原2609/2594完整binding，并拒绝六个同size第三源码和旧composition identity。首轮234PASS＋独立16PASS的范围分别留存，原首轮exit120原因尚未建立。旧9a/R16的217项不向新树转移。[已发布证据](https://github.com/TrillionniumFoundation/hepta-runtime/blob/53ce7d73e4e849aea6eeb96d7d0591f6213d626f/docs/evidence/hia-audit-20261209/runtime-source-convergence/README.md)

R21的原provider physical函数仍会在lstat后FIFO替换时阻塞：实际0.5秒后由测试外部TERM，已reap为-15，并非产品自己拒绝。离树最小修复增加非阻塞FD、原extent+1、fd/path终态与finally关闭，保留原7字段及允许策略；三个稳定正控、真实FIFO及八个迟到变造控制通过，尚待与R19正常组合。[原阻塞观察](CURRENT_RUNTIME_PROVIDER_FIFO.json)

原继承workflow五处同样的稀疏块漏掉三个已绑定docs文件。根用Git的cone及non-cone规则独立复现2614/2617，加入docs的只读实验为2617/2617。离树候选五块各只加docs，原projection45条变换不改、追加count=5精确splice，八个完整原HistoricalInputControls通过；不缩减绑定域、不更改命令/时限，也不激活嵌套workflow。[独立规则核验](CURRENT_RUNTIME_SPARSE_PROJECTION.json)

## 十、测试结果与仍然开放的门槛

| 检查 | 实际结果 | 不能由此推出 |
|---|---|---|
| main原sourcegate | 538PASS/1FAIL/0skip，共539；失败仅固定CLI的Python版本不符 | main完整门通过 |
| main直接后端 | 57/57PASS | 全语言正确性 |
| 合并Hepta修复严格门 | 42/42PASS，无skip | 当前完整冷启动/安装通过 |
| 原discovery/history | 65/65PASS | 全仓作者均已形式证明 |
| 原A64controls | 21/21PASS | 本轮真实手机验收 |
| main SafeCore | 67/67PASS | 任意HIA/任意ISA绝对安全 |
| 旧7d SafeCore严格门 | 92PASS、15skip；严格exit1，历史失败保留 | 旧运行已通过 |
| 固定5f3匹配SafeCore严格门 | 原107/107PASS、零skip；55.230s；原cold及实际decoder/CNF同源 | verifier/solver实现或全语言安全已形式证明 |
| v3–v5 unsigned补充 | 44/44PASS | 缺失nativehelper可豁免 |
| Lean模型 | 7models/114theorems真实内核通过，changed-kind负控拒绝 | 实现/ISA/全语言对应关系已证明 |
| runtime四条sourcecapture修复 | 6/6PASS及12项独立负控 | 恶意OS/文件系统sandbox |
| runtime第五owner修复 | 13capture＋95current＋70prepare断言PASS，共178；prepare389.945s | 继承整job300s通过 |
| runtime原external authors | 8/8PASS | 原公共imagegraph/currentinstall通过 |
| runtime145项补链后current/prepare | 95/95与70/70断言PASS；prepare422.637s超过继承整job300s预算 | 完整预算通过或整runtime已替换 |
| runtime继承整组recipe | a8因缺suite于4.489s FAIL；恢复239输入的4b候选又于原300.01023s总预算FAIL，后3命令未执行 | 早退或续跑拼接成整jobPASS |
| runtime性能修复候选 | 原70项175.842s PASS；15capture＋95current＋70prepare共180项断言PASS；9a全checkout原命令预算重放300.0527371s FAIL | 单组通过即整300s通过 |
| runtime transport fixture候选 | 完整16项原方法PASS，原production reader/pins未改 | 该项可代替未跑完的整组尾部 |
| runtime旧4b尾部独立诊断 | prepare另一次800s诊断超时；prepare_transport16项中6setup ERROR；SSH build6/stage7 PASS | 239静态闭包等于全部动态testbody闭合 |
| 当前语言清单修复 | 32/32原严格控制PASS，无skip | 全语言自举资格 |
| 当前前端元数据修复 | 原流程两轮110次原生调用通过；真实5f3全域预检通过 | 组件收据自动授予全安装资格 |
| 真实5f3完整native cold | 原180+3预算保持，60/60阶段、14/14检查、19类original/modified均PASS；独立原API接纳 | 全语言HIA-only、全安装、完整机器证明或所有设备通过 |
| 已发布7479输入/来源门修复 | 85 strict PASS、零skip；当前5图/完整原11方法单独PASS；原1911/1924预检PASS | 5f3原生资格转移或全部Python IO闭合 |
| 已发布46d9 staging/contract修复 | 134项组合原断言PASS、零skip；3＋5独立物理方法通过；原失败保留 | 原生cold/安装资格继承 |
| 真实7479完整native cold | 60阶段、14检查、19类original/modified PASS；nested84.629832242s | 全安装和freshAgent通过 |
| 固定7479匹配SafeCore严格门 | 原107/107PASS，零skip，92.845s | verifier/solver实现证明或新46d9资格 |
| 真实7479完整CLI及安装 | 原24项23PASS/1FAIL；ordinary-release65，非timeout；未产出wheel | 24项方法都执行即安装成功 |
| 固定7479当前同机性能 | 248条观测复算PASS；HIA耗时4.74–8.47倍于匹配ABI基线 | 全语言排名、v2–v4/NDU收益或最终字节证明 |
| 已发布53的main链整合 | 首轮234PASS后exit120；独立16PASS；六实际FIFO拒绝；完整源码及inverse独审PASS | 一次完整runner PASS、全300秒门或native资格 |
| runtime main读取链冻结候选 | 217项原断言及6个FIFO切点PASS；13文件tuple独审通过 | 新39合并树或整300s已通过 |
| 475完整cold尝试 | FAIL于前端来源预检，原native阶段未开始 | 原生180秒超时或原生执行失败 |
| Darwin留存核验 | 4/4PASS | 当前Mac上整产品执行 |
| main本地/desktop完整cold | 两次FAIL/QUALIFICATION_TIMEOUT | 六次编译成功即可代表整个门通过 |
| GitHub Actions后续观察 | runtime413 PR/push在18:37:17 UTC均in_progress；exact-head与merge身份分开 | CI已通过或嵌套300秒recipe已执行 |
| final03完整包来源门 | 实际457＋13后冻结eb83；当前11＋历史27＋A64契约9 PASS，原失败保留 | 该次执行就在发布后561 HEAD上或完成原生安装 |
| 实际561完整来源前置 | 新HEAD／9593源验证，重新38＋9及原12＋10＋11通过 | 继承旧PASS、A64实际执行或当前107证明门通过 |
| 实际561新cold | 原180＋3限制内95.327909689＋0.020208466秒；60phase／14check／19族通过 | 外层196.278760657秒在180内、原24CLI或两种安装已有成功终态 |
| runtime413顶层真实CI | PR两job全步骤success，push也success；19:27:25读回 | 独立25f32／2cf、原300秒archive gate、native或whole product通过 |
| 固定457正常七root准备 | 61原生调用及15准备步骤通过，清理完整；仅生成core support来源身份 | 新cold、整安装、R22独立69组件门通过 |
| 固定457原27包/调用方前置 | 26PASS/1FAIL/0error/0skip，trace固定旧builder | 包继承关系已修复或最终38通过 |
| 新A64纯契约候选 | 9PASS/0skip，ASCII及明示mock；CI精确65字节增量 | A64机器码执行或真实手机资格 |
| runtime2cf组合诊断 | 七套269PASS；追加13旧方法仍FAIL，整体FAIL；各命令900秒 | 原300秒门、一次全部断言PASS或native资格 |
| 新历史13严格守卫计划 | 静态停止，NOT_RUN，执行0方法 | 旧95549终态已知或原13方法必失败 |

这些测试的作用域不同，不能简单加总成“全仓N项全部通过”。初始失败、依赖问题、skip和最后修复重跑各自保留。

## 十一、后续工作顺序与关闭条件

### P0：同一源码的实际交付闭环

已分别保留475原预检FAIL、5f3完整cold/107 PASS以及7479新cold/107 PASS和整安装FAIL。7479的9536个物理文件、mode、单链接及clean均完成独立核验；原cold构造连同单独bootstrap为169.565922205秒，cold内部84.629832242秒、报告wall99.759967936秒、cleanup0.021440887秒，原180+3、60phase、2phase workers/1archive worker不变。

其24项原CLI门最终23PASS/1FAIL，第一omitted默认构造在ordinary-release返回65，尚无wheel，后续false-selector安装未运行。原21600秒总账完整保留：依赖437.977705663秒、初始base clone4.705853922秒、已正式取消的仅fetch任务567.326秒、新独立base5.646456170秒各计一次，总预扣1015.656015755秒；本轮driver1076.872242742秒，完整收费2092.528259097秒，失败并非预算用尽。真实operator Python3.14.4为原CLI明确允许profile，不冒充GitHub3.12.14任务。

background源/ABI缺口已在457发布并完成正常准备，完整包后继561也已发布并通过新的同源cold。当前继续同一561上的原24项CLI和default/false两种真实安装，再按原有范围核验已安装Worker/MCP、freshAgent与独立107证明门。组件正控、旧cold或source registry均不能代替这些门。
runtime继承archive_controls的完整10命令重放在真实a8上4.489秒失败：checkout约4.436秒后，首个archive suite源文件缺失。已从真实donor恢复239个原依赖共6470022字节，原a7的8216文件312044914字节逐Gitblob/mode前后相同；九suite实际import及52件batch读取通过。随后原十条命令在4b完整checkout上按原预算于300.01023秒超时：前五suite共57项PASS，prepare从总62.497秒开始、237.510秒后被原总预算终止，后三命令未启动。独立追加诊断仍不能补成整jobPASS；其中prepare_transport的6个fixture/source tuple setup ERROR已在9a候选修复：仅把fixture三份Rust输入改从已有hardpinned历史fixture producer取得，完整16项原方法通过；原production reader和历史pins不改。

最小性能修复仅提前拒绝原本必失败的mode、size、missing元数据，所有成功路径的原descriptor读取顺序、重复读取和pins保持，并通过等价性及迟到变造控制。新source-only候选fcbcd3d1的70项本地耗时175.842秒，15capture＋95current＋70prepare共180项断言通过；原2046变造控制未删未缓存。同一9a完整checkout上的原命令预算重放仍于300.0527371秒FAIL：checkout4.512秒，前五组57PASS，prepare在总71.705秒开始、228.311秒后终止，后三命令未启动。原2046方法开始前已耗269.078秒，完整successor physical projection单项95.676秒，3GiB归档控制51.832秒；不能只归因最后一个方法。独立profile不增加原门预算，也不能把本地速度、旧57项或尾部续跑拼接授予资格。

原current公共构建也必须单独跑当前完整图：当前配方含166个direct HIA输入、220个physical members和388个runtime images，不能拿schema文字325、旧124份public资格或顶层45分钟integration来替代。legacy source/B3及各tuple必须按原配方匹配；继承archive_controls300秒、公共构建15分钟、单阶段180+3和其他原adapter/hosted预算分别保留。

Hepta安装前置23项原门也已保留真实FAIL：12项fixture控制通过，旧source-compiler绑定测试被直接用于新u64 successor域。修复候选同时验证五正常author经原严格successor正向生成当前五张生产图，并只对六个有精确逆变换的输入完整恢复历史字节，在物理fixture内原封不动执行11项原方法，再正向回放和终态复核。两种scope必须各自完整通过，旧图、旧pin和原测试body不改。新10项变造控制及原12项fixture控制已通过，独立实际重放也通过，已整合发布7479。原完整安装门在新固定源码上重新执行，没有用5f3旧cold代替。

runtime具名来源及fixture修复已在53发布，完整保留2617域、原7d/fc5e选择、53＋9原case域及300秒预算。R19／R21与五处docs稀疏修复随后保存为4352独立检查点；与实际413的组合源码2cf也已在18:56:08 UTC发布为25f32独立检查点，原repair ref仍为413。组合诊断保留七套269PASS、追加旧13方法FAIL及aggregate FAIL，900秒逐命令诊断不替代原300秒门。此前4b／9a完整checkout的两次300秒失败和b00修正稀疏300秒FAIL全部保留；历史217项、234＋独立16和264项结果均不向新tuple转授。Q11及同源完整native／安装验收仍开放。

关闭条件是所有必需阶段同源、无skip、实际加载字节绑定、完整失败/清理记录和独立freshconsumer通过；docs true、组件receipt或source tests不是关闭条件。

### P1：把“整套HIA core”拆成明确构建域

对剩余181个.S成员逐项说明最小ABI/OS原语与可迁入HIA逻辑，迁移实质控制流，并验证编译器、packer/linker、verifier、artifact/persistence、job owner和工具frontends的整个可达图。每次迁移都比较真实产物/语义和原负控。

关闭条件是声明的产品域确实由对应HIA源码闭环构建，所有保留宿主原语明确列入可信基础；不能用“零.py”替代该检查。

### P2：缩小验证可信基础并扩大可证明程序

优先补UNSAT独立证书checker和Core→公式→CNF→ISA/ELF/loader对应关系；再分别扩一般call/loop/资源/并发与A64。各profile有独立能力声明、拒绝边界和反例，不把unknown转换为verified。

关闭条件是具体实现和具体性质的可检查证明；“绝对安全”必须改成可评估规格、前置条件、目标和环境假设，才有工程上诚实的验收标准。

### P3：性能与NDU真实净收益

先做当前机器码的ABI、寄存器、frame和显式融合优化；保留canonical fallback。对Rust/C++建立等语义、同优化强度、同硬件基线；NDU宏观实验固定相同信息和预算，计入全成本。

关闭条件是预先定义工作负载上的可复现收益及置信区间、无语义回退、所有失败尝试成本入账；不存在全程序普遍最快的合理门槛。

### P4：逐目标交付与局域网能力协商

每目标完成observer、loader/签名/安装、ABI/系统接口、verifier和真实设备矩阵。先Linuxx64与Linux/AndroidA64，再Darwin、Windows及允许的iOS交付形式。能力协商必须明确目标支持何种Core/profile、哪些操作只能远端执行。

关闭条件是每个公开支持的目标都有当前源码和真实设备回执；一个手机型号或macOS admission组件不能代表所有设备。

---

完整raw cold取证包另存为 `main-local-cold-complete.tar.gz`，SHA256 `4bc8890f3566b64b8e0d861a2fdfc3d31a6a8f1aead2cdda4a1dae58b28bc5ca`，4693项归档成员均逐内容/权限/链接核验。它保留的是本轮本地main完整失败取证，不冒充当前native候选成功。

## 本轮平台与Agent接入的进一步核验

33份固定Git源码的完整字节已独立核验。新main cab4183的CLI公开目标仍只有Linux x64；修复头的A64必须显式selfhost＋object，并以Linux x64 sealed compiler宿主、精确manifest和SHA选择。MCP的目标profile仍是单一Linux x64，通用runtime的Mac控制端、LAN可达性和get_info协议能力不构成手机或Mac原生交付资格。已审入口有明确未知target/profile拒绝，没有发现静默回退的可证实路径。

Mac GUI activation在旧main已存在，4cec只更新pin/文档；它管理固定Linux worker配置，不是新Mac发码器，也没有完整loaded-config identity生产者的当前激活资格。main和continuation各有匹配的不同catalog，不能跨版本混配。A64原测试把合法target和不存在目录放在同一assertRaises内，不能区分拒绝原因；新增9项纯契约/mock门和CI登记随后完成独审、整合发布561，并在实际新HEAD重新9PASS；它不授机器码或设备资格。[平台矩阵与精确来源](PLATFORM_PROFILE_AUDIT.zh-CN.md)。
