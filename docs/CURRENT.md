# HIA 全仓审计：当前结论与实际推进

**HIA 已是有独立语法和语义的语言，有直接机器码后端，也有实际运行的限定自举链。整套Core自托管、无条件绝对安全、普遍快于Rust/C++、覆盖全部LAN设备，仍未成立。当前整体状态为OPEN。**

R56生成与初始MCP配对的产品基线为[Hepta 4e49ae94](https://github.com/TrillionniumFoundation/Hepta/commit/4e49ae94601dfc000218a929ac12c354da412134)与[Runtime 58f0](https://github.com/TrillionniumFoundation/hepta-runtime/commit/58f0e7ea4d31ad597673e1b90171cbc63fb2eb5b)。Hepta已发布CI141实际生成的SUPPORT；其父af5cb只去掉一次重复来源检查，紧随其后的两次即时完整重验仍保留。Runtime产品代码不变，上一轮真实MCP载体[22394a1d](https://github.com/TrillionniumFoundation/hepta-runtime/commit/22394a1d4bdf3ac32e3f47680a59a5e589fc8803)仅更新58f0的一份工作流。它们没有据此合并main或迁移安装服务。[Hepta发布](audit/evidence/v38/r56-hepta4e49-generated-publication.json)、[配对发布](audit/evidence/v38/r56-current-pair-publication.json)

Hepta完整树为37eeaa22e95e9f102e22d9834288b02e57d21861，3,454文件／94,330,875 B；MCP载体22394的树为78b4cb7f2e9aa18d4b943b91992c39ec267441a8，9,758文件／408,905,692 B。完整Git叶身份已核，源码深读、实际测试、原件读取和数学证明仍分别记录，清单覆盖不等于每一行都已证明。[配对来源与边界](audit/evidence/v38/r56-current-pair-admission.json)

入口：[详细审计](audit/HIA_ARCHITECTURE_DECISIONS_V38_ZH.md)、[职责矩阵](HIA_RESPONSIBILITY_MATRIX_A6095_ZH.md)、[Agent启动](HIA_AGENT_STARTUP_A6095_ZH.md)、[自托管边界](HIA_SELFHOST_FRONTIER_A6095_ZH.md)、[优化与性能](HIA_OPTIMIZATION_AND_PERFORMANCE_A6095_ZH.md)、[平台与设备](HIA_PLATFORM_MATRIX_A6095_ZH.md)、[证据索引](audit/evidence/v38/index.json)。

## 一、用户问题的明确判断

| 问题 | 当前判断 | 决定性边界 |
|---|---|---|
| HIA 是否独立语言？ | 是。显式hia-asm.v1、结构化Core、类型、effects、ownership、CFG等构成自己的语法与规则。 | 实现程序当前含Python，不使输入语言变成Python；JSON只是表示。语言独立与编译器自托管分别验收。 |
| 是否直接翻译为机器码？ | 有。direct x86-64路线自行选择和编码指令并写ELF对象，不经过LLVM或外部assembler。 | 链接、装载、运行库、内核及硬件仍有职责。类型、ABI、寄存器映射、编码及重定位义务仍存在。 |
| 能否用HIA写自身整套Core？ | 已有多个HIA原生组件、有限编译器固定点及实际公开对象构建；完整Core仍未闭合。 | Python输入桥、composite/nominal路线、完整current compiler覆盖、默认API与worker/service/SQLite不能由有限B1=B2=B3推成已退役。 |
| MCP/tools能否帮助Agent学习并使用？ | 可以。仓库实现11项工具，新complete-pipeline source-object接线已有代码及Source8实测。 | Agent先发现实际schema、语法、示例和限制。CI148部分MCP场景已完成但总作业取消；安装服务另验，日志摘要与Source控制不扩展执行权限。 |
| 优化能否由上下文AI主导？ | 算法、数据布局、候选搜索与选择可以由Agent主导。 | 后端仍要确定性实现所选计划，独立检查ABI、编码、值位置及冲突。Agent自己的判断不能替代证据。 |
| NDU能否优化宏观行为？ | 候选次序、复用、验证深度、测量与停止策略都可作为优化对象。 | 控制逻辑已存在，不等于真实Agent净收益已测得；模型、失败搜索、证明、构建和运行都要计入成本。 |
| verifier能否给绝对安全并全面超过Rust？ | 不作绝对承诺。明确规格和假设下，可证明具体功能、资源或机器性质。 | checker、宿主、FFI、loader、内核与硬件仍是可信基础；公平比较应包括Rust及其证明工具，而非只比较语言名称。 |
| 现在是否全局优化并普遍快于Rust/C++？ | 没有此证据。默认direct仍有栈槽路线，另有受检显式计划、有限变换与LLVM研究路线。 | 需要同算法、语义、检查、ABI、硬件与强优化基线。直接机器码、一次少检查或较小文件都不保证运行更快。 |
| 一套代码是否覆盖LAN和手机？ | 支持域交集内的同一Core可分别构建不同ISA/ABI的对象。 | 同源码不等于同binary或同OS/API，也不等于Runtime、GPU/NPU已可用；逐设备加载与执行须有自己的原件。 |

实现和合同定位见[职责矩阵](HIA_RESPONSIBILITY_MATRIX_A6095_ZH.md)及[优化源码核读](HIA_OPTIMIZATION_AND_PERFORMANCE_A6095_ZH.md)。

## 二、R56实际结果与正在运行的门

| 对象 | 实际结果 | 资格边界 |
|---|---|---|
| CI140分页Source2 R3 | 原2个方法通过，零skip；20名字／15正文完整，253个loaded模块和1,531份工具文件接合 | 六份固定源码的mock-edge Source控制；不是Native、真实MCP或分页性能测量 |
| CI141正式生成＋Agent Source8 | 十条命令exit0；两轮五产物及最终图一致；8/8、零skip；命令104.807741527秒，原120秒上限不变 | 发布同一实际最终图为4e49；该专项结果不替代另行CI143完整Source，也不宣布Native、MCP或安装已通过 |
| CI142，7e741自己的Native | 67组、1,646次ok观察／1,523个唯一ID、零skip/failure/error；cold11/11、公开Native1通过 | 整个run仍因旧Source CI134失败；不能把Native job成功改成整个run成功或转授4e49 |
| Runtime 58f0的已有派生与Source44 | 两轮family输出一致，44/44、零skip；REA ledger不变 | 原raw真实性未重验，qualified_tools仍0；不替代真实MCP |
| CI143，4e49普通完整Source，载体dc38b13a | **PASS：17组、1,059个唯一ID，零重复／skip／failure／error** | 聚合808、公开Source9及Agent8均在原选择器内实际完成；不新增Formal/Native或MCP资格 |
| CI144／CI145，Runtime22394的c703合同矩阵 | **两个模式各179个选中ID：178 PASS／1 FAIL，零选中skip** | 第一默认catalog SHA断言仍是旧预期值；修复已随85be发布，待新矩阵终态 |
| CI146／CI147，同一Runtime的default合同矩阵 | **两个模式各193个选中ID：191 PASS／2 FAIL，零选中skip** | 另有retained-schema旧外层断言失败；85be显式检查新外层并保留全部旧嵌套断言，尚无复验结果 |
| CI149，旧Runtime22394普通Rust | **2,885选中项：2,883 PASS／2 FAIL** | 20个binary、316.261秒；同两类陈旧测试断言，46个外部skip及后续未执行gate不计通过 |
| CI148，4e49／Runtime22394真实MCP | **CANCELLED：第三个compiler-owned场景未完成** | 151个unittest全ok、前两份MCP摘要18／41项全真；不是全作业PASS，artifact正文未读 |
| 新Runtime85be54b0后继 | 已实际发布，六项新门已观测QUEUED，尚无终态 | 两测试修复＋MCP总额度45→60分钟；原操作预算不变，不继承旧结果 |

CI140保留原六份源码、两个ID、字节和时间上限。修复把外部工具的同FD完整读取与更严格的产品sealed-input读取分开，记录实际权限、硬链接和前后身份；它不是把外部工具变成不可变可信基。实际1,531文件／62,170,939 B、253个loaded模块及206个存在的cache均已接合，未知加载来源仍拒绝。CI132原8,192文件上限失败、CI139复读HOLD及其缺失的具体失败路径／属性都保留。[Root](audit/evidence/v38/r56-ci140-source2-r3-root-review.json)、[完整记录](audit/evidence/v38/r56-ci140-source2-r3-capsule.json)

CI141收齐68名字／34正文、3,828,449 B；unittest自身103.943秒，外层该命令104.807741527秒，两者不混称。SUPPORT仅更新bridge源码身份，catalog、schema、journal、coverage原字节保持。af5cb没有缓存来源结果，也没有删测试或延长预算；两次即时完整来源检查仍在，多个故障同时发生时的错误先后和瞬态观察窗口不声称完全等价。这个结果关闭本次专项门，不证明稳定时延、唯一超时根因或普遍提速。[Root](audit/evidence/v38/r56-ci141-generation-source8-root-review.json)、[完整记录](audit/evidence/v38/r56-ci141-generation-source8-capsule.json)、[修复独审](audit/evidence/v38/r56-source8-fresh-check-fix-peer-review.json)

CI143实际checkout为4e49／tree37ee，32个作业元数据步骤全部成功；28个配置步骤中26份实际run正文逐字接合原24份脚本与两份身份守卫。聚合808方法、公开Source9和Agent8全部完成；Agent8本次88.486秒，原120秒上限不变。89个生成组件、315项wire检查及语言清单输出分别记录，不加到1,059个unittest ID中。前后commit／tree／工作流及tracked diff均一致。该完整Source结果确实覆盖CI134四个修复方法所在的原门，不借用专项Source成功；仍不是新Native、Formal或真实MCP结果。[CI143 Root](audit/evidence/v38/r56-ci143-4e49-full-source-root-review.json)

CI142实际checkout是7e741；首份reservation使用了未经核实的fallback身份，该字段无效，原件与显式更正共同保留。95个job步骤成功，原工作流87个脚本逐项接合。1,646是Native作业内测试观察数，包含Source及控制类，不能解释为1,646次独立机器执行。公开Native1确实经过同源cold、原builder、完整manifest和新API，核对象、符号、收据与完整capture；生成对象未执行，machine_semantics_proved、Agent_MCP_integrated、installed_worker_qualified均为false。两个artifact只读到上传日志元数据，没有取得其正文或重新验证大包内的冷报告、镜像和对象。[Root](audit/evidence/v38/r56-ci142-7e741-native-root-review.json)、[独审](audit/evidence/v38/r56-ci142-7e741-native-peer-review.json)、[身份更正](audit/evidence/v38/r56-ci142-reservation-correction.json)

CI144／CI145属于Runtime22394的独立HIA contract矩阵run49598217798。c703-native-v1的all与no-default两个模式各实际选中179个唯一ID（两者为同一组ID），各178 PASS、1 FAIL、零选中skip；2,738／2,681是nextest筛选排除，不能记为已选中测试跳过。唯一失败均为`hia_build_contract_exact_catalog_and_descriptions_are_fixed_at_build_time`，停在第719行的第一个默认catalog SHA断言。该方法无论选中哪个profile，都会同时核两份catalog；实际默认catalog SHA为270ff722…c371f846，测试仍固定旧597fcaee…3e34b83，C703的5fa3f5dd…9913ca68保持正确。[CI144原流](audit/evidence/v38/r56-ci144-c703-all-original.log)、[CI145原流](audit/evidence/v38/r56-ci145-c703-no-default-original.log)、[Root复核](audit/evidence/v38/r56-ci144-145-catalog-pin-root-review.json)

随后取得的CI146／CI147分别为同一run的default/no-default与default/all：各193个选中唯一ID、191 PASS／2 FAIL、零选中skip；摘要分别21.971／22.821秒。除同一哈希断言外，default-only方法`hia_retained_ecba_old_schema_remains_the_exact_nested_default_branch`在第319行期待compiler_owned_source_profile，但实际外层已是complete_pipeline_source_profile。全四项共744次观察、738 PASS／6 FAIL，跨模式只有193个唯一ID；失败复述行不重复计数。这个新失败必须单独保留，不能以单行哈希修复宣布矩阵已关闭。[CI146原流](audit/evidence/v38/r56-ci146-default-no-default-original.log)、[CI147原流](audit/evidence/v38/r56-ci147-default-all-original.log)、[四项独立复核](audit/evidence/v38/r56-ci144-147-contract-matrix-addendum.json)、[default矩阵Root核对](audit/evidence/v38/r56-ci146-147-default-root-review.json)

新后继在原单行哈希修复上补入retained测试的明确新外层：先要求allOf恰好一项及complete_pipeline_source_profile条件，再沿else执行原compiler、resource与ECBA完整相等断言。全部11项inputSchema、按这三层明确条件取得的旧outputSchema，均由完整catalog独立比较一致；生产代码、catalog和旧拒绝控制不变。两个测试路径未进入已读family／REA来源登记，本片没有额外派生更新义务。原单行稿在未发布时被替代；两文件合并修复已完成静态审阅，仍须正式矩阵验证。[原单行稿](audit/evidence/v38/r56-runtime-catalog-test-pin-fix-bundle.json)、[最终三路径候选](audit/evidence/v38/r56-runtime-three-loop-closure-bundle.json)、[最终独审](audit/evidence/v38/r56-runtime-three-loop-closure-peer-review.json)

旧Runtime22394的普通Rust作业随后在CI149失败：首个all-features组于20个binary选中2,885项，2,883 PASS／2 FAIL，316.261秒；仍是同一默认SHA与retained外层断言，没有新增失败类型。另有46项runner报告的skip位于该2,885项之外，后续依赖步骤未执行，不能记为普通CI通过。新85be的普通Rust、四项合同矩阵与MCP共六个job已观测为QUEUED，尚无任何新终态。[CI149 Root原件复核](audit/evidence/v38/r56-ci149-old-runtime-rust-root-review.json)、[85be初始排队状态](audit/evidence/v38/r56-runtime85be-initial-queued-status.json)

CI148是独立MCP run49598217749／job152733948080的真实终态为取消，第三个compiler-owned场景没有完成报告。原45分钟总额度与日志时间戳一致，因此“总额度耗尽”是当前解释；已读API只报告cancelled，未单独提供取消原因。此前151个唯一unittest ID全部ok；Typed Agent三项98.565秒、Resource Agent三项108.177秒。两份完整MCP stdout摘要分别18／41项全真，第一份包含新complete-pipeline对象／原件接合、执行与机器证明拒绝、三owner重启重放；cold11／language1,242分列，不加到151个测试数。日志支持已完成部分，不支持全MCP作业PASS；176,918,768 B artifact正文未下载，不能声称全部对象、收据和镜像已独立重读。[CI148原流](audit/evidence/v38/r56-ci148-mcp-cancelled-original.log)、[Root复核](audit/evidence/v38/r56-ci148-mcp-cancelled-root-review.json)

三路径后继[Runtime85be54b0](https://github.com/TrillionniumFoundation/hepta-runtime/commit/85be54b00fbe151c7bae272e3cd63dda5ca372c2)已发布在独立分支，唯一父22394，tree db32af99df1eacc42f024395ee3a3e954136ddd1、9,758叶全部核对。它包含两份测试修正，以及MCP工作流两行说明和总作业额度45→60分钟；原脚本、cold180秒、两worker及所有操作／证明／capture预算逐字保持。原前两段MCP组时间戳约为644.423／866.387秒，第三段开始约379.322秒后遇到总作业取消；这不是第三段完整耗时或死锁证据。新额度是明确的作业安排变化，不是编译提速或成功保证。新分支不取消旧Rust运行，也未重复手动dispatch；当前只确认发布，新的Rust、四项矩阵与MCP终态仍待。[准入](audit/evidence/v38/r56-runtime-three-loop-closure-admission.json)、[发布](audit/evidence/v38/r56-runtime-three-loop-closure-publication.json)

早期QUEUED／RUNNING回执保留当时记录，随后CI143成功、CI144–147矩阵失败及CI148取消分别写入；三个run不互相代签。

### R55及更早失败继续保留

CI138的Source8于120.050728秒超时：前五方法ok，第六进入未完，最后两项未进入；缺source-after-tests但source-final完整。十条生成命令成功，只发布实际SUPPORT为2eed，没有把该轮Source改记通过。CI139在工具复读合同处HOLD、child未发起、0测试。R56后继的成功不消除这两次原结果。[CI138](audit/evidence/v38/ci138-generation-source8-root-review.json)、[CI139](audit/evidence/v38/ci139-page64-tool-contract-root-review.json)

CI134涉及四个旧fixture/schema方法：两个绕过构造器的fixture漏设complete_pipeline_source，另两个仍按旧schema层级检查。014725只补None并显式检查新外层、进入原else；全部拒绝断言和生产guard保留。该修复已在当前来源链中，CI143已实际通过完整Source原门；这不改写CI134原失败。7e741的Formal154、e8b Native CI131和7e741 Native CI142各自成立，不消除CI134。[原失败](audit/evidence/v38/ci134-7e741-source-root-review.json)、[修复](audit/evidence/v38/ci134-test-fixture-repair-root-review.json)

## 三、Agent、NDU与性能的实际下一步

完整pipeline source-object profile要求管理员固定profile、source root、manifest及SHA、cold报告及SHA；Agent不能借请求中的路径选择编译器或扩大权限。11工具输入不变，当前真实MCP门检查发现、context、candidate、Core验证、emit、完整readback和重启重放。编译过程可运行获准的固定原生编译器；生成对象仍不获执行、evaluate、adopt或rollback权限。现有安装服务的只读发现不能替代这次源码的安装收据。[配对合同](audit/evidence/v38/r56-current-pair-admission.json)、[Agent指南](HIA_AGENT_STARTUP_A6095_ZH.md)

旧CI123默认／Typed／Resource的有限成功及后续取消保留；407次完整read合计1,088.327秒属于原件传输成本。CI140证明64KiB分页的两个控制通过，不证明比16KiB快四倍。旧adc CI128两组Rust的2,879／2,834次PASS、46／34skip，以及Python952次观察含1skip，仍只属于该来源。[CI128](audit/evidence/v38/ci128-adc-rust-root-review.json)

高性能与强安全可以共同推进：Agent提出算法、数据布局、融合、专门化及受检机器计划；确定性后端完成映射，独立checker拒绝不满足合同的候选；在正确性成立后才按完整成本决定采纳。默认栈槽、编译保管与证明成本、最终程序运行成本须分开测量。对同语义强Rust/C++基线，既报告收益，也报告无收益或失败，不能把一次Source通过当机器码性能结论。

## 四、同一Core的设备进度

| 设备／层次 | 已有证据 | R56边界与下一步 |
|---|---|---|
| desktop Linux x64 | 固定799a的1,024B对象经C链接和8输入调用通过；247B HIA文本与两处重定位接到16,344B PIE | 有限整数ABI，不覆盖当前分支全输入、全Core或服务迁移 |
| Mac ARM64 | 同源524B对象经一次链接和一次8输入调用；144B输出与oracle一致 | 独审闭合52名字／41正文及原传输；33,736B PIE稳定、172B HIA文本接合；不扩大为全输入、当前分支或GPU资格 |
| Android ARM64 | 同源864B对象与既有设备身份观察保留；本轮desktop准备的260源／12工具核验通过 | ai395的R1／R2准备均在写控制文件时报errno122；未开始case时钟、链接、ADB或目标，没有Android运行PASS |
| AI MAX／pocket4／ROG | 前两者有固定CPU/OS及部分节点观察；ROG固定读取失败 | 不猜部署成功；分别需要可达性、安装与实际设备结果 |
| GPU／NPU／App API | 外部平台有独立驱动和运行库要求 | CPU对象、节点或手机型号不证明HIA已有对应后端；JNI、Windows ABI、加速器另验 |

Android R1在原临时目录、R2改用另一tmpfs后，都在ai395的数据准备写入android_case.py时报errno122（EDQUOT）。两次desktop准备成功，均未进入120秒case时钟、链接、ADB或目标；它们是明确的准备失败，不是ABI失败或UNKNOWN。R1／R2私有wire分别为1,303,940／1,320,978 B；本版所据Root回执记录本地保存，耐久归档须另接后继回执，不推定完成。空闲总量和W_OK不能证明每UID配额充足。R3实际第一次desktop状态观察遇到SSH255，随后只恢复同一个原job，取得outer0、完整420 B stdout及124,408 B准备结果；Root已接合全部260源。控制器没有恢复派发后续阶段，仍为HOLD：relay、120秒case时钟、链接、ADB与目标均未开始。恢复成功的准备结果不改写R1／R2，也不构成Android执行资格。后继保存回执已确认R2／R3共七份私有原件、2,109,217 B完成保存与完整字节读回；本版核对的是公开保存回执及原pin，不重新展开私有原件，也不扩大执行资格。[七份原件保存回执](audit/evidence/v38/r56-android-r2-r3-private-preservation-receipt.json)[R3实际Root复核](audit/evidence/v38/r56-android-r3-actual-root-review.json)[R1 Root](audit/evidence/v38/r56-android-r1-preparation-root-review.json)、[R2 Root](audit/evidence/v38/r56-android-r2-preparation-root-review.json)、[desktop准备](audit/evidence/v38/r56-android-r1-desktop-preparation.json)

既有ARM对象checker可检查所支持的ET_REL。固定799a原公开CLI／261份源／五个SMT义务的载体已静态审阅，保持同一15,000 ms owner总期限，solver尚未执行；实际依赖READY身份仍需绑定。现有linked validator只接受受限静态ET_EXEC，拒绝动态解释器、导入和相关元数据；Android拟用的ET_DYN／PIE不在其域内。不能跳过拒绝或仅比对172B文本就宣称完整链接证明。[对象证明载体边界](audit/evidence/v38/r56-arm64-object-proof-controller-peer.json)Mac有限C ABI原件已独审；签名结构、文件段标志不等于签名密码学验证或实测页权限。Mac61.843秒和desktop15.849秒均含编排／链接／读回，不是函数benchmark。[Mac独审](audit/evidence/v38/r56-mac-r2-peer-review.json)、[平台矩阵](HIA_PLATFORM_MATRIX_A6095_ZH.md)

## 五、后续关闭条件

| 顺序 | 下一交付与准确关闭条件 |
|---|---|
| 1. 当前来源普通门 | 4e49完整Source的CI143已通过；Runtime修复catalog测试固定pin与retained分支预期，保留CI144–147原失败及全部旧合同断言，再由正式矩阵验收。CI148取消保留，由85be另取矩阵与MCP真实结果；当前Native／Formal按自身来源验收，原操作预算保持。 |
| 2. Agent真实交付 | 完成85be的第三场景及全作业，将CI148已有日志摘要与实际对象／收据接合；再按同一安装身份核发现、拒绝、回读与重放。部署迁移另验，compile-only对象不获得执行或采纳权限。 |
| 3. 完整Core自托管 | 在明确域中补齐composite/nominal lowering、完整current compiler覆盖与公共payload链；把有限固定点、编译器语义、宿主服务和默认入口分别验收。 |
| 4. 从性质到机器 | 保留既有selected x86 Core／certificate／Lean／SMT／实际字节接合；对更广域和ARM动态链接单列缺口与可信基础，不把已有固定实例算作通用证明。 |
| 5. 可核性能收益 | 固定算法、整数语义、检查、ABI、硬件和强优化基线；计入模型、失败搜索、验证、构建、测量及运行全部成本，报告无收益例。 |
| 6. LAN与手机 | 先关闭Android准备失败，再按同Core／各ISA/ABI取得真实链接、装载与有限调用证据；当前源码安装、App API、GPU/NPU分别验收。 |

main另行静态审阅先核Hepta8b635141，随后实际读取已到[Hepta de567cf3](https://github.com/TrillionniumFoundation/Hepta/commit/de567cf3f21b6f80865ee087923d3c24c76a362c)；[Runtime ba5360fc](https://github.com/TrillionniumFoundation/hepta-runtime/commit/ba5360fc033b82541e4d291b244910eedd581dc0)保持。新PR1313的named-binding期待旧exporter后缀和恰好四个mapping字段，4e49输出则已有certificate尾部与ssa_certificate字段；即使路径无冲突，直接合入也会拒绝，新增profile的来源闭包也须补齐。正确下一步是保留两侧真实数据和旧证明边界、显式接合接口并验收；不能删除证书扩展、任意忽略尾部或把main声明转签为当前结果。两仓仍未合并，[独审](audit/evidence/v38/r56-main-freshness-static-review.json)不授予新的Lean、Source、Native、MCP或设备资格。

原失败、取消、UNKNOWN、未读artifact与缺件继续保留。这里没有承诺所有blocker已闭合，也没有声称40小时连续运行完成；下一结论由准确源码与实际原终态决定。
