# 第17次审计更新：原15阶段通过、单原生协调器跑通、正式发布接线继续推进

本次接续[第16次](AUDIT-UPDATE-v16.zh-CN.md)。**S6原15阶段的失败已由第三次实际通过闭合；新增单原生coordinator完成51项组件控制和main(42)=42的功能链。** 正式发布侧新增HIA清单生成器及三产物发布DAG，已经过原生编译和对应组件控制。匹配来源的完整cold、安装后重建、v6 Worker和外部MCP仍未全部完成，不能把组件通过记成完整产品通过。

[当前完整判断](CURRENT-ANSWER.zh-CN.md)继续逐项回答语言独立性、自举、Agent/NDU、形式化保证、性能和跨平台问题。[逐项状态](BLOCKERS.json)含127项历史、组件及扩展目标记录，**不是127个当前未闭合blocker**。当前有限交付链保留三个主要阻塞项；主审已核本次选定主原件及相互绑定关系，范围见[独立主结果复核](ROOT-PRIMARY-REVIEW-v17.json)。

## 一、S6原15阶段已实际闭合

| 项目 | 实际结果 |
| --- | --- |
| 来源 | S6 4eb0ef02608b1c0bb5fb8069da6ed39d317eb8d2；树4713bf94d2d44a323e34d446aff605441c85f210 |
| 唯一作业 | 1a25ba73c73-e37d-23cbd |
| 请求摘要 | 2fdff953d8000ce7e38fa4f20adc900bfdb0f9a5002d131016bae360093de755 |
| 执行 | 15/15阶段通过；715.1500189569779秒，原1200秒聚合预算 |
| 收尾 | 15阶段及两次terminal，共17个严格owner；全部ECHILD，零kill、零remaining、零error |
| 完整来源 | 9375文件、604665602字节；before/after清单完整相等 |
| 原构造门限 | 180秒构造、3秒收尾、360秒外层保持 |
| 第4阶段 | 344不同方法：105显式旧F5兼容、190保留当前、18新当前、31 Runtime当前；不能全算新增覆盖 |
| 第11阶段 | 原构造实际58.091106秒通过 |
| 产品资格 | 此结果属于S6来源派生；没有因此取得最终合流来源cold或Worker资格 |

[完整原结果](backend-S6-native15-v3/terminal/RESULT.json)、[权威终态](backend-S6-native15-v3/terminal/OPERATOR-TERMINAL.json)及[13项交付清单](backend-S6-native15-v3/terminal/delivery-manifest.json)保留原字节。包含64位request fingerprint的launch receipt也以原JSON字节保存，没有通过JavaScript浮点数解析后重写。[原launch receipt](backend-S6-native15-v3/terminal/operator-launch-receipt.json)

前两次失败仍然是真实失败。第一轮阶段00主程序exit0，但4个脱离后代由owner强制收束，阶段正确拒绝，后14阶段未执行。第二轮已改为前台维护，阶段00实际通过却用掉829.410秒，后续整轮触及原1200秒；344项方法完成不代表剩余流程完成，source-after最终封存当时也未执行。[第二次完整失败检查点](backend-S6-native15-foreground-v2/failure-originals.tar.xz)

第三轮在**独立的数据准备阶段**完整物化原流程所需旧Git对象并预先完成前台repack。6863对象、两个提交/树关系和原七个构造根均完整核对，准备48.744/900秒通过。正式产品仍执行原phase00 fetch，维护保持启用，且原十五脚本、deadline及严格owner不变；此次phase00为5.946秒。这是有证据的准备和进程生命周期修复，不是把上次失败改成通过。[完整准备协议](backend-S6-native15-v3/preparation-protocol-checkpoint-v1.tar.xz)

通过后真实生成并私有冻结F6：63556a782010db777c3eca52e8484701366f7348，树ea319e286ff3cd5c87820136606ae92d5346ce2f，唯一父S6。完整文件数和总字节数保持9375/604665602，13交付成员中的4个路径变化，含两个同长度二进制和两个manifest。主审核过raw commit的Git对象散列、父提交和树身份；同raw提交的隔离分支公开发布仍未完成。[冻结结果](backend-F6/private-freeze-v1/COMMIT-RESULT.json)；[raw commit](backend-F6/private-freeze-v1/COMMIT.raw)

F6的两次公开传输未完成：原ROG推送在180秒时限后复查远端仍为S6；本地恢复完整导入同一thin pack并核对raw commit/tree后，因现有Git环境缺写入凭据而拒绝，远端仍为S6。两次失败、原命令流和完整来源末核均保留。此快照仍将F6记为私有冻结，未把传输失败改写成产品失败或发布成功。[原传输失败](backend-F6/publication-failure-v1/RESULT.json)；[本地恢复结果](backend-F6/local-publication-failure-v1/RESULT.json)

## 二、一个原生协调器完成工作区语义入口

开发版coordinator保留六个HIA语义image与完整原生nominal程序，其实际ELF为7615015字节，SHA-256为66867d0e45da8f85de398b10445699757da6667d643b0ca79532206e6d9c9c67。新容器单独声明容量，原每个HIA编译器/语义owner的1 MiB限制并未放宽。机械Linux适配层属于明确的TCB，不宣称其已由HIA或Lean端到端证明。

实际51方法组件第二轮48.737684/900秒通过，51不同方法、零跳过，包含旧34份工作区向量及17项新控制。按真正发生的操作区分：

| 操作口径 | 数量 |
| --- | ---: |
| 实际coordinator进程调用 | 39 |
| 实际原生packer拒绝 | 4 |
| 布局、nominal契约、来源、晚期变更等执行前控制 | 8 |
| 原HIA输入编译 | 7 |
| 旧362方法在此轮重跑 | 0 |

[完整结果](typed-native-coordinator/native51-v2/RESULT.json)、[51观察记录](typed-native-coordinator/native51-v2/COORDINATOR-NATIVE-TESTS.json)和[完整方法流](typed-native-coordinator/native51-v2/02-native-coordinator-cases.stderr)可分别核对，不能把这些口径相加成新的语义覆盖数量。

两个进程控制有真实故障触发：fd限额导致已fork后pidfd_open失败，原生适配层输出HIATERR1/stage5/errno-24并收束nominal；另一项实际暂停nominal子进程，由其原30秒绝对deadline输出errno-110。前者仅在子进程将已封印的可执行fd放到3，父进程原fd3身份与flags前后相同；后者约30.125秒完成，没有借外层35秒超时完成通过。[fd失败原结果](typed-native-coordinator/native51-v2/case-observations/test_control_16_postfork_pidfd_failure_reaps_nominal/RESULT.json)；[deadline原结果](typed-native-coordinator/native51-v2/case-observations/test_control_17_actual_nominal_absolute_deadline/RESULT.json)

第一轮50/51通过、1项夹具fd假设失败仍保留。第二轮没有替换失败为成功，也没有改变coordinator程序、测试方法集合或原限额；修复的是CPython子进程fd保留顺序所要求的夹具布局。[两轮与固定E2E输入检查点](typed-native-coordinator/protocol-v2/COORDINATOR51-v2-SMALL-CHECKPOINT.tar.xz)

## 三、单协调器后的机器码链实际返回42

唯一作业1a25bb6f378-e37d-23dba，摘要9cc770c71608e1f897e9d6efcc827f288e2bab0cf9f06f3daa872c648a364fad，8.324098541866988/300秒通过。原始typed JSON经过**一个原生coordinator**生成Core，之后使用已有原生frontend/B3/linker，再实际调用main(42)，结果为42。[主原件](typed-native-coordinator/e2e-v1/RESULT.json)；[实际调用](typed-native-coordinator/e2e-v1/EXECUTION-RESULT.json)

两份负例在目标程序编译前拒绝：已消费chain owner继续使用，以及活跃read loan期间移动/释放/返回owner。原始HIATERR1携带的nominal诊断与预期完全匹配，未创建目标object或library。[精确拒绝结果](typed-native-coordinator/e2e-v1/pipeline/CHAIN-REFUSAL-RESULT.json)

该轮保留三次原20秒编译、nominal30秒/外层35秒、实际机器调用20秒、整体300秒。四阶段及5个外层owner全部正常收尾，9395文件/607837952字节源码、环境、既有产物、support与pipeline前后身份相同。宿主不再串行调度七个语义阶段；仍存在对最终编译/链接的字节编排和ELF检查，allocator、loader及OS适配层仍在信任边界内。[机器码构造原件](typed-native-coordinator/e2e-v1/pipeline/PIPELINE-RESULT.json)

这里保存的是coordinator外部的原始stdin/stdout/stderr和进程记录；没有伪称取得内部nominal stdin或七份独立阶段receipt。该开发结果来源为5be2加9文件，不等于正式Worker专用自注册后继或最终发布源已经通过。

## 四、正式三产物发布已写成HIA流程，完整交付验证仍在后面

新增HIA清单生成器106787字节，31函数、116块、2239操作；由明确固定的原生B3生成117678字节机器码，26项实际调用通过。8正例覆盖两种canonical JSON输出、最小/最大容器及十进制边界；18负例覆盖帧格式、容量、身份别名、截断/尾随及不足输出/workspace。测试使用独立JSON结构oracle，所用元数据是合成控制，不是实际cold资格。[完整26控制检查点](typed-native-coordinator/release-author-v2/RELEASE-AUTHOR-CHECKPOINT-v2.tar.xz)

发布DAG为60304字节、444节点、349 handle，使用已有native DAG操作：

1. 捕获38项原生来源，包含六个语义owner、完整nominal来源、packer、适配层、两个来源清单与自身最终recipe。
2. 通过本次cold编译器双编译11份HIA输入并比较完整字节，导入同一次发布的完整nominal产物。
3. 原生HIA packer生成ELF，再由独立DAG字节操作重建完整ELF并比较，不只检查header。
4. 原生HIA formatter生成nominal与product两份canonical清单，绑定本次B3、cold报告、来源authority、contract和实际产物。
5. 再次捕获全部来源后，发布hia-typed-workspace、hia-typed-workspace-nominal.json和hia-typed-workspace.json。

原35阶段全部行、152产物顺序均保留；新阶段36使目录成为30份DAG/155产物。四份发布/安装owner与DAG源码已由原B3在原1 MiB/20秒条件下真实编译成功。140项原生capture/import计划控制通过，包括本次cold报告的专用capability优先于同名普通产物、错误fd、超长view、错误参数和未来名字拒绝。此组件使用合成fd编号，只检查原生程序提出的操作计划，不执行这些计划的系统调用。[四个原生编译结果](typed-native-coordinator/release-author-v3/release-owner-native-compilation-v1/RESULT.json)；[140项原生计划控制](typed-native-coordinator/release-author-v3/release-registration-native-controls-v1/RESULT.json)

来源authority目前1926路径，cold输入1925路径。修复了新依赖检查暴露的自引用问题：生成的Support contract必须在发布authority中，但不能成为生成自身的cold输入。其他来源没有被豁免；四项控制覆盖缺失authority、缺失普通cold输入、自引用拒绝及正确同步。[目录闭包](typed-native-coordinator/release-author-v3/RELEASE-CATALOG-CLOSURE-v1.json)

本地早先未完成的sparse checkout曾留下一个0字节nominal源。独立核对25个nominal路径后，已从S6精确Git blob恢复；该空源未被任何原生产品使用，完整重新生成的recipe与原60304字节相同。生成器现在提早拒绝空的必需来源。原恢复错误记录保留。[完整恢复记录](typed-native-coordinator/release-author-v3/SPARSE-SOURCE-RECOVERY-v1.json)

这些变化及实际编译缓冲、控制结果、源码完整保存在[发布作者v3检查点](typed-native-coordinator/release-author-v3/RELEASE-AUTHOR-CHECKPOINT-v3.tar.xz)。最终合流来源的Support contract仍需由原生producer重新生成；完整发布DAG、matching cold、安装后重建和Worker未被该检查点授予资格。

独立复核另外发现宿主Python包的数据来源闭包缺口：旧setup资源并集384项，缺少生产coordinator所读取38项来源中的11项，也未包含新的两份v6说明/例子。原生command wheel包含三项新产物，并不表示宿主绑定包已经具有这些来源文件。已开始补齐显式_data资源清单并保留旧条目；最终须验证安装包中的真实路径，不能把Python文件混进原生authority来掩盖缺口。[安装来源闭包复核](typed-native-coordinator/release-author-v3/INSTALLED-SOURCE-CLOSURE-v1.json)；[原生发布与wheel路径复核](typed-native-coordinator/release-author-v3/PEER-STATIC-REVIEW-v1.json)

## 五、Runtime的数据和产品失败分别保留，v6接线继续

旧warm数据准备通过并不等于后来的产品通过。历史启动UNKNOWN由实际原子输出围栏阻止可能的迟到旧进程进入Cargo，状态保留UNKNOWN_FENCED。后续warm-v3确实启动，自己的4 GiB cgroup发生OOM，权威终态cancelled/-9、0/38方法；源完整末核未完成，不能说源码前后已全封存。[完整原件检查点](runtime-mcp-typed-v3/warm-8g-preparation-v1/CHECKPOINT.tar.xz)

8 GiB资源后继在数据准备阶段有两次失败，尚无8 GiB Rust产品启动。第一次触及900秒复制期限；第二次仍触及900秒，并在60秒失败证据窗口结束。第二次source-before已耗466.1528秒，原缓存2871文件/3202097663字节完整读取完成，两个副本及全部末核未完成。所有逐文件fsync保留，旧失败副本未被重用；CoW能力探测真实返回errno95。[第二次数据失败原件](runtime-mcp-typed-v3/batched-preparation-v2-failure/RESULT.original.json)；[权威终态](runtime-mcp-typed-v3/batched-preparation-v2-failure/AUTHORITATIVE-TERMINAL.original.json)

下一数据准备profile按已观察的完整I/O任务量固定，不机械重复已无法完成的900秒尝试。完整原来源/缓存读回、独立inode、物理身份及末核继续保留；Rust产品原19×2方法与1800+300秒条件保持。数据准备变更、warm功能资格和fresh独立构建资格分开记录。

Agent侧同时实现显式workspace-v6 wrapper、完整原v3 base与新增产品的五项外部SHA绑定、专用fork-aware生产runner和v6 admission分派。原v3六个helper的1 MiB边界、原目录表和已通过来源不被重解释。新增语言索引通过artifact分页提供guide、例子与实际能力，不把大说明塞进已接近72 KiB的原生目录workspace。

外部MCP客户端的27项wire观察控制覆盖协议处理，但实际stdio/HTTP、对应Worker和最终Runtime发行tuple还未全部执行通过。现有9043171源码102项通过保留其来源范围，不被扩展成新v6整链资格。[复制与外部wire作者检查点](runtime-mcp-typed-v3/batched-copy-external-wire-v1/CHECKPOINT.tar.xz)

## 六、继续执行的顺序与结论边界

当前按依赖继续：先固定完整F6与v6/发布/Worker合流来源，按最终实际来源并集原生重生契约和相应构造计划（当前1926/1925仅为已写发布增量的目录数）；再执行匹配cold、完整三产物发布、安装后重建；随后在同一tuple验收Worker与外部MCP，并完成Runtime剩余实际功能门禁。

“HIA已经是独立语言、有限Core已有HIA实现与有界自举”有源码和执行依据。“全部新增能力已经形成一致的可安装自闭环产品”还未完成。全局胜过Rust/C++、所有设备本地通吃、绝对安全均未得到证明，也不能由这些组件次数推出。[完整问题回答及既有性能/形式化/平台实证](CURRENT-ANSWER.zh-CN.md)

没有创建或恢复按小时续研任务，没有把要求的连续40小时虚报为已完成时长。此前被自动审批拒绝的新性能/ABI研究没有改名继续；本次main42只证明既定接口上的功能，不是性能研究。
