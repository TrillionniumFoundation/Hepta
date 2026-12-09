# 第16次审计更新：有限 Core 范围纠正、三条源码发布与实际剩余失败

本次更新接续[第15次](AUDIT-UPDATE-v15.zh-CN.md)。[当前判断](CURRENT-ANSWER.zh-CN.md)已按本次证据重写有限Core、自举和Runtime部分；旧当前判断、状态表和索引完整保留在history/v15。这里记录实际完成的工作、真实失败和下一项依赖，不把源码发布、数据准备或静态复核当作整套产品通过。

## 一、先纠正有限 Core 的范围判断

对41份固定公开源码/规范及3份v6 overlay正文的完整复核，确认现有selfhost.hepta包含有限assembly解析、类型/资源/控制流检查、x86-64编码、fixup和ELF对象写入。原生primitive Core admission、完整原生nominal程序和受限原生链接器也有实际实现。支持表中的general_core_checker/general_object_linking未实现标记面向更一般的输入域，不能用来否认已有有限实现。[完整逐阶段审计](finite-core/FINITE-CORE-CLOSURE.zh-CN.md)

当前普通PEP 517 wheel选择native command/Worker；reference import API及Python emitter的保留，不等于默认产品仍由它们编译目标程序。此前“整套Core必须先补齐枚举、泛型、任意递归/资源组合”的表述也过宽；这些能力只有被明确纳入产品合同才成为对应blocker。有限Core产品闭环、任意语言扩展、单ELF和全输入证明分别记录。

该独立范围报告冻结在v6源码正式发布前，其“overlay尚非公开提交”和“父级全归档复核待完成”是当时的真实状态。报告原件保持原样；本次以独立发布记录与下面的实际复核更新当前事实，没有改写已冻结正文来制造新pin。[输入与函数证据清单](finite-core/AUDIT-INPUTS.json)

## 二、v6 chain 开发源码已发布，362组件与机器码E2E全件复核完成

| 身份 | 精确值 |
| --- | --- |
| 仓库/提交 | Hepta / 5be2d4a900361ede2589b77ce13b9c21c0f354d2 |
| 树 | 542f38c0e18eb2deddb3bb774bad2fd3f5d92e89 |
| 唯一父提交 | a5669cc24b26e524a57a8487032cb6b14850d03f |
| 完整逻辑来源 | 9386文件、607641566字节 |
| 改动 | 14个新增文件；9372个父文件保留 |
| 公开分支 | codex/hia-typed-workspace-v2-20261208-96e358 |

实际Git raw commit已通过git cat-file取得；1538字节、SHA-256 eef2d49cbd0b89c9d6c35147a4a4e7b8ba52e0b728ce898469784facaaedc52c，Git commit对象散列与公开提交一致，不是从API猜测header重造。[实际raw commit](typed-chain-v6/source/COMMIT.raw)；[公开commit返回](typed-chain-v6/source/COMMIT-API.original.json)

原生组件实际执行58.4609374069/900秒、362不同方法、零跳过。旧319保持自己的原owner，新43属于v6；34新向量的分层结果是7接受、18精确nominal拒绝、5类型拒绝和4 framing拒绝。30次type、25次function-policy/nominal调用与60份wire framing对照是不同口径；不能把60份wire说成60次语义执行。原17次编译20秒、nominal30秒和9个严格owner保留。[原结果](typed-chain-v6/native362/RESULT.json)；[完整方法复核](typed-chain-v6/native362/METHODS-AND-SUMMARY-REVIEW.json)

独立完整归档读取作业1a25b37b77a-e37d-23537实际1.862440112/180秒通过，核定2307成员、2305原件、98360278展开字节，完整132份选定源、149个构建产物、17份完整1 MiB输出缓冲、原方法流、原始诊断和全来源图/Git关系。归档4795256字节，SHA-256 4decc9f4b6c798104a3edd028f423b1eb5e884af681e44e92bd9e3607b78be37。[完整复核结果](typed-chain-v6/full362/CHAIN362-ACTUAL-ROOT-RESULT-v1.json)

E2E v1整轮失败：观察器使用CDLL符号查找判断自身exports，而依赖库也参与该查找。v2仅把这一断言改成同一原始ELF自身动态定义集合，保留main-only、exact calloc/free、封印、全部原来源及预算。两次共享对象完全相同：13072字节、SHA-256 3ea50f6922c349904a08293a9a4f448814960059e50e794dc70b2dc316b7826e。v1执行到main语句不等于v1整轮通过。[第一轮失败](typed-chain-v6/e2e-v1/RESULT.json)

v2实际8.006951789/300秒通过，main(42)=42；已消费chain owner使用和活跃read loan期间drop owner均在目标编译前精确拒绝。独立完整读取作业1a25b42a9e8-e37d-23581实际0.473628759/180秒通过，核定505成员、503原件、91917638展开字节，含166份选定源、完整三次编译缓冲、两轮失败/成功和两精确拒绝。归档4595760字节，SHA-256 00969cb52ac49bcef19bddf57c1b2c19238d21e3cd8265f095ef3ed19b3572ab。[实际执行](typed-chain-v6/e2e-v2/EXECUTION-RESULT.json)；[全归档复核](typed-chain-v6/e2e-full/CHAIN-E2E-ACTUAL-ROOT-RESULT-v1.json)

上述两份大归档仍有原远端持久locator，主审确已逐成员完整读过；本次索引附上完整reader、结果、权威终态和关键原件，不宣称把未传入本次Git树的整份归档上传到了Git，也不把全归档复核说成全部608 MB来源正文或整个venv重新读取。

## 三、S6来源修复已公开，AI完整物化通过，原15首轮失败已定位范围

S6提交4eb0ef02608b1c0bb5fb8069da6ed39d317eb8d2，树4713bf94d2d44a323e34d446aff605441c85f210，唯一父提交F5：18fe607db5f0c0b0b1ff950c7115e5d15e282095。完整9375文件、604665602字节；109变化包含51新增、58修改、零删除。S6含typed-v3/Agent33与新的来源历史接线，不含v4–v6的全部扩展。[公开来源](S6-native1918/source/COMMIT-API.original.json)

当前123组件实际136.312502/900秒通过，其中105项使用显式F5完整兼容视图、18项使用当前视图；另一次完整114关系历史检查实际146.150548/900秒通过，33当前加25显式旧版兼容。两次结果各自保留，不把跨视图重复方法算成无条件新增覆盖。[123原件](S6-native1918/current123/RESULT.original.json)；[58原件](S6-native1918/history114/RESULT.original.json)

主审已独立读取完整S6源码/Git封存归档：109份变更后正文、57份被替换父blob、全来源图、raw commit/tree/index/stage与11次Git日志均核定。该归档154成员、153原件、41850222展开字节；3820356压缩字节，SHA-256 c7a0244a6cc5d9fa6962bc74ca59dfa19e12b3cce47f5fbac4ad770a173f13ec。未声称重读所有未变更604 MB源码正文。[独立复核](S6-native1918/source/ROOT-COMPLETE-REVIEW-v1.json)

第一次发布实际失败：push在90.041秒退出128，连接被重置；随后的原远端readback成功，确认仍是F5，因此并非未知是否发布。第二次只改输出位置、输入身份与请求key，原全部helper/函数不变，实际55.7424秒内完成同一raw提交发布与读回。两次完整原结果、stdout/stderr与权威终态均保留。[第一次失败](S6-native1918/publication-v1/RESULT.json)；[第二次发布成功](S6-native1918/publication-v2/RESULT.json)

AI完整物化实际16.8809706/900秒通过：9375完整文件、全部604665602字节、9158个已知父对象全散列，提交/树/父关系、独立新index及Python3.12.14/jsonschema4.26.0相符。无旧工作区或promisor/alternates捷径，也没有运行新的产品。[完整准备结果](S6-native1918/AI-materialization/RESULT.json)

随后原15流程唯一作业1a25b4bb5bb-e37d-235ed实际运行，原1200秒聚合/1440秒外层限额未变。第一阶段00-inputs的leader exit0，完整stdout显示正确源码身份与7个原construction roots，但阶段结束时仍有4个后代被严格owner以SIGKILL收束，因此原断言拒绝。该阶段422.491119秒，整轮432.595454秒；后14阶段未执行。原9375完整来源before/after相等，阶段及两次terminal owner最终都得到ECHILD，但不能说“无kill通过”。新F6仍未生成。[首轮完整失败](S6-native1918/native15-v1-failure/RESULT.json)；[阶段收束](S6-native1918/native15-v1-failure/00-inputs-result.json)；[权威终态](S6-native1918/native15-v1-failure/OPERATOR-AUTHORITY.original.json)

后续只读诊断观察到该repo的gc.pid写有2994121，恰为被清理后代之一，实际Git2.53.0。实现者正在核对准确维护策略并设计前台生命周期修复；本快照不把尚未执行的修复算作通过，也不把一次配置查询的regex错误当作“选项未配置”的证据。

## 四、Runtime源码历史后继已发布，102源码方法通过，发行tuple继续HOLD

| 身份 | 精确值 |
| --- | --- |
| 提交 | 90431713506d19b98409f6874b7ae09941a08b3d |
| 树 | 42e27626efd63a2395a7c410c3427e4b9d649ee3 |
| 唯一父提交 | 73d66a1dfc2d38d0a865e1f40544bdaa9ab9f5c1 |
| 全Git树 | 30998文件；14修改、22新增 |
| 公开分支 | codex/hia-runtime-typed-v3-20261208-96e358 |

新helper用完整旧main正文与完整旧目录进行显式历史关系验证，当前目录/server/deploy/tests四件tuple保持精确身份。原prepare reader接受路径不换；元数据快拒绝只能拒绝，正例仍进入原完整字节reader。原70测试的68个方法正文不变，两方法及必要fixture显式适配；新增17个控制覆盖整四件来源、symlink/hardlink/mode/inode、来源域及终态拒绝。[独立源码复核](runtime-history-successor/v5/PEER-STATIC-REVIEW-v1.json)

v5完整实际执行162.594360664/300秒，70 prepare、15当前registry、17 history，共102唯一方法、零跳过；3个严格owner无kill且完整收束，3768份选定来源前后字节/物理图一致。v3缺少12份fixture的失败、v4在300秒内超时的失败和其“migration target source pair incomplete”诊断保留；修复完整来源后才得到v5通过。历史15个兼容方法另有旧视图实际执行，不能与当前方法随意相加。[102原结果](runtime-history-successor/v5/RESULT.json)；[完整失败与修复检查点](runtime-history-successor/checkpoint/FULL-SOURCE-V3-V5-CHECKPOINT-v2.tar.xz)

新源码基于公开73，保留该版本两份发行声明原字节；没有把私有767的S5/F5 tuple换进来，也没有写入未存在的F6。目录与发行tuple当前HOLD是明确的拒绝状态，待真实新后端产物生成后再更新。30998是完整Git条目核对，不是全部1.22 GB源码正文读回；102源码方法也不是Rust/native/Worker/MCP资格。[发布读回](runtime-history-successor/source36/PUBLICATION-READBACK.json)

最初尝试用update_ref创建尚不存在的分支，API明确返回422；随后用create_branch创建同一已核commit并读回成功。这个API使用错误保留，不当作未知发布，也不生成另一份假后继。

## 五、Rust fresh失败继续保留，warm数据准备真实通过

第四次fresh作业1a25ae78951-e37d-230a1使用jobs1、4 GiB、原1800+300秒。首个all-features编译/列举1757.461秒加42.531秒前置耗尽1800秒，0/38实际方法执行。失败取证使总耗时达到1838.319秒；这不是把原产品预算延长到1838。原source和目录前后完整相等，17个owner记录闭合，但编译超时清理了3个后代。[完整结果](runtime-mcp-typed-v3/rust19x2/v4/RESULT.original.json)

该失败collector已实际36.02389/180秒成功，封存56成员、55原件、54291218展开字节；5253184压缩字节，SHA-256 fbe5be27a401606f5c7eeb3aa367562391df3cb48d25131b912d8eea0be812ab。包不含Cargo target或工具ELF全部正文；完整包仍在Desktop，传回遇到SSH中断时按同一版本和offset继续读取，未伪称已全部本地读回。v1/v2的OOM和v3启动证据遗失状态仍保留。

独立warm数据准备作业1a25b46cd8a-e37d-235b6真实879.798540964/900秒通过。它完整核定30976文件/1222403170字节来源，原缓存2871文件/3202097663字节及两份新独立inode副本；所有完整图before/after相等，两次terminal owner无kill/ECHILD。这个缓存是本次新观察，不能反向认证它在旧超时发生当时的完整状态。[原数据结果](runtime-mcp-typed-v3/warm-preparation-v2/actual/RESULT.original.json)；[权威终态](runtime-mcp-typed-v3/warm-preparation-v2/actual/AUTHORITATIVE-TERMINAL.original.json)

warm产品owner仍保留原24个顶层helper、16个嵌套函数及完全相同19×2循环，原jobs1/4 GiB/1800+300秒不变。新baseline绑定实际data结果、raw初次launch与同job成功终态，原缓存终态必须完整不变。唯一warm产品请求最初返回launch_unknown，job为1a25b600053-e37d-237aa；只核定同一身份，不另发重复start。该请求尚未被本快照记为Rust通过；未来warm通过也不能覆盖fresh失败。[冻结warm检查点](runtime-mcp-typed-v3/warm-preparation-v2/warm-owner-and-preparation-checkpoint-v2.tar.xz)

## 六、原生组合入口与外部MCP继续实现，不借用静态资格

原生typed coordinator正在把六个HIA语义image与完整nominal程序串接起来。适配层只负责OS调用、封印、deadline和进程收束；它是新增TCB，不会声称已经形式证明或由HIA拥有所有语义。约6 MB的完整nominal不能被塞进旧4 image容器，因此新组合格式显式独立，同时不提高各HIA编译器的128/1536/8192/1 MiB限制。

原complete nominal manifest只有其实际25份源及完整ELF/B3身份，没有11个独立semantic-image字段；复用时按照它真实存在的合同验证，若有更强字段则完整校验，不给旧manifest补造不存在的pin，不将复用产物说成新cold产物。当前只是新源码与机械作者结果，尚无新coordinator产品执行PASS。

外部MCP静态检查点430468字节，包含34成员、完整参考源码/客户端、293816字节Worker协议及独立peer；stdio/HTTP、资源分页和错误封装的实际执行仍待匹配后端/Worker。工具发现声明、组件控制、外部MCP调用及生产激活分别验收，不互相代替。[外部协议全件](runtime-mcp-typed-v3/external-transport-v2/external-mcp-plan-and-full-references-v2.tar.xz)

## 七、证据持续保存与恢复边界

本次环境重置未使公开源码或远端持久作业消失。四份大检查点先公开在独立恢复提交03c6b6c9356aa6f5c106a618c90f06e099731e75，便于准确恢复Runtime源码控制、warm协议及外部MCP；该资产提交不更新原canonical判断、不授产品资格。

恢复初次使用apply_patch时，无终结LF的原件被追加LF，包含raw commit及若干JSON/空流；原Git blob和缓存原文没有改变。该错误被独立读回发现，旧载体保留。随后改用JSON传输精确字符串再write_bytes，104份文件全部通过字节数、SHA-256和Git blob核对，raw commit的Git对象SHA1也相符。新inode属于新恢复，不冒充旧物理来源。[纠错记录](LOCAL-RECOVERY-LF-CORRECTION.json)；[完整精确恢复结果](LOCAL-EXACT-RECOVERY-RESULT.json)

各自状态继续区分：实现存在、静态检查、数据准备、实际组件、完整来源、产品资格、数学证明和发布/激活。原116项状态条目含历史失败、已关闭项和不可无条件成立的命题，不是116个仍开放的工程blocker。本次状态表补充有限范围分类；all_blockers_closed仍为false，没有小时续研任务，也没有虚报40小时连续工作已经完成。
