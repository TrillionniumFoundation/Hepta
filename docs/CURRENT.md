# HIA 全仓审计：当前结论与实际推进

**HIA 已是一门具有独立语法和语义的语言，也已有直接生成机器码的后端；整套 Core 自托管、全语言绝对安全、普遍快于 Rust/C++、全部设备统一交付，仍未成立。** 当前整体状态为 **OPEN**。本页汇总当前判断；每项结果绑定自己的源码、工具、输入和设备。

当前工作分支已发布 [Hepta 37fa0fe6](https://github.com/TrillionniumFoundation/Hepta/commit/37fa0fe677434cc74b20d0b403621db8934e24cd)：承接b370的Agent source-pipeline接线，加入4份正式生成的实际产物与组合Source进程隔离修复，所有既有Source selector保留。Runtime provider已发布 [94839711](https://github.com/TrillionniumFoundation/hepta-runtime/commit/948397110b75ed2773b050bfc11ee6a764e3e3c4)，两文件完成实际格式化和独立静态审阅。37fa自身生成/Source/Native、新Runtime catalog/family/REA派生、Rust和真实新profile MCP仍需取得结果；两次已发生的Source失败均保留。以上是工作分支源码，不是main合并或安装服务迁移收据。[当前发布](audit/evidence/v38/hepta-source-isolation-generated-publication.json)

本次最新完整来源图为Hepta 3,454文件、Runtime 9,758文件；已逐项核对提交、树、文件身份与改动范围，并深入核读语言、后端、Core准入、自举、Agent/MCP、NDU、验证器、平台与实际CI。完整文件清单覆盖不表示每个历史文件都已同等深度逐行证明；不编造全仓完成百分比。

阅读入口：[详细审计及历史证据](audit/HIA_ARCHITECTURE_DECISIONS_V38_ZH.md)、[职责矩阵](HIA_RESPONSIBILITY_MATRIX_A6095_ZH.md)、[Agent 启动指南](HIA_AGENT_STARTUP_A6095_ZH.md)、[自托管缺口](HIA_SELFHOST_FRONTIER_A6095_ZH.md)、[优化与性能](HIA_OPTIMIZATION_AND_PERFORMANCE_A6095_ZH.md)、[平台与手机](HIA_PLATFORM_MATRIX_A6095_ZH.md)、[证据索引](audit/evidence/v38/index.json)。

## 一、用户问题的明确判断

| 问题 | 当前判断 | 决定性边界 |
|---|---|---|
| HIA 是否独立语言？ | 是。显式 `hia-asm.v1`、结构化 Core、类型、effects、ownership、CFG 等构成自己的语法与规则。 | 实现程序当前含 Python，不使输入语言变成 Python；JSON 只是表示。语言独立与编译器自托管分别验收。 |
| 是否直接翻译为机器码？ | 有。direct x86-64 路线自行选择和编码指令并写 ELF 对象，不经过 LLVM 或外部 assembler。 | 链接、装载、运行库、内核及硬件仍有职责。类型/ABI/寄存器/重定位的正确性义务仍存在。 |
| 能否用 HIA 写自身整套 Core？ | 已有多个 HIA 原生组件及有限编译器固定点；完整公开编译链尚未闭合。 | Python 输入桥、部分 composite/nominal 路线、默认 API、worker/service/SQLite 等不能从有限 B1=B2=B3 推成已退役。 |
| 是否需要 MCP/tools 让 Agent 学会？ | 需要稳定的可发现合同；仓库已实现 11 项 HIA MCP 工具。 | 先发现 schema、语法、示例、目标、限制，再形成候选及实际收据。新API与Agent/provider接线已形成源码；Source、Rust、真实MCP与安装服务迁移仍分别验收。 |
| 优化能否完全由上下文 AI 主导？ | 搜索与选择可以由 Agent 主导；后端仍须确定性实现所选程序和计划。 | ABI、编码、分配和独立检查不是可删除的“优化黑盒”。Agent 也不能用自己的声明替代验证。 |
| NDU 能否优化宏观行为？ | 可以把候选次序、验证深度、复用、测量与停止策略作为优化对象。 | 既有宏观控制测试支持控制逻辑，尚未证明真实 Agent 的完整成本或净收益。 |
| verifier 能否给绝对安全并全面超过 Rust？ | 不应作绝对承诺。可以证明明确前提下的具体功能、资源或机器性质。 | 现有模型、checker、宿主、FFI、loader、硬件与权限仍在可信基础内；比较须包括 Rust 的证明工具与同等假设。 |
| 现在是否全局优化并普遍快于 Rust/C++？ | 没有此证据。默认 direct 仍有栈槽路线；另有显式计划及有限变换和研究路线。 | 需要同算法、语义、检查、ABI、硬件和强优化基线的实测；直接机器码本身不保证更快。 |
| 一套代码是否覆盖 LAN 和手机？ | 五个公开 profile 提供不同范围的对象生成；源码交集内可以分别面向多目标构建。 | 同源码不等于同 binary，也不等于目标加载、执行、App API 或 GPU/NPU 可用。Mac/Android 当前公共 scalar 路线有限。 |

源码与合同逐项定位见[职责矩阵](HIA_RESPONSIBILITY_MATRIX_A6095_ZH.md)及[优化源码核读](HIA_OPTIMIZATION_AND_PERFORMANCE_A6095_ZH.md)。

## 二、这轮实际结果与修复

### R54：公开入口 Source14 与正式生成已有实际结果

公开Core pipeline与child I/O的Source14首轮为13通过、1失败；首因是测试在冻结源码身份后才迟延导入ELF writer依赖。修正只移动同一个测试对象的构造时点，生产守卫保持。第二轮14/14通过，零skip/error/failure；14项原方法、86份冻结源文件和73个实际加载模块均接合，前后工具、控制与来源不变。这是Source控制，真实Native1另验。[R1原件](audit/evidence/v38/complete-source14-r1-capsule.json)、[R2原件](audit/evidence/v38/complete-source14-r2-capsule.json)、[Root](audit/evidence/v38/complete-source14-r2-root-review.json)

CI119在799固定来源上实际完成两轮原五条生成命令，10条全部exit0；64个名字、31份完整去重正文、3,626,750 B原字节保留。两轮完整来源图及五个输出相同，只更新SUPPORT：13项source identity变化，1,209个源身份逐项接合。Root与独立审阅均读原件，结果发布为86b。这个生成门没有运行Source、cold、Native或MCP。[原日志](audit/evidence/v38/ci119-generation-original.log.txt)、[Root](audit/evidence/v38/ci119-generation-root-review.json)、[独审连接](audit/evidence/v38/ci119-generation-root-peer-join.json)

新接线的CI122已完成两轮、共10条正式生成命令，全部exit0；5份产物在两轮与最终回读中逐字一致，原11项工具顺序、名称及全部输入schema保持。随后Source8在原120秒期限超时：前5方法ok，第6进入后没有终态，最后2项未进入；不能由最后打印位置判为死锁，也不能把结果中的source_tests=0解释为未运行任何测试。原清理50.21毫秒并回收leader；独立source-final完整，专门的source-after-tests记录缺失照实保留。4份实际变更产物已进入37fa；保持原120秒和完整8项的观察载体已发布Runtime7acbb，增加分段耗时和调用栈，实际结果待取得。[原日志](audit/evidence/v38/ci122-source8-original.log.txt)、[Root完整接合](audit/evidence/v38/ci122-source8-root-review.json)、[实际部分stderr](audit/evidence/v38/ci122-source8.stderr.txt)

86b自己的CI120 Formal已取得完整日志：4组7+114+21+12，共154个唯一方法全ok、零skip，15个步骤成功。114项抽象模型、register_safety的14定理/272VM、初始化16定理和loaded3用例分别记录；1,363文件的artifact目前仅核日志元数据，没有读其机器或证明正文。[Formal Root](audit/evidence/v38/ci120-86b-formal-root-review.json)、[独审](audit/evidence/v38/ci120-86b-formal-peer-review.json)

86b自己的组合Source在CI121失败：15组共1,051个唯一方法，1,046个ok；5个方法产生13条错误记录（3条直接错误、10条subtest错误），主组817项用时848.046秒。首因已由源码和原日志接合：loadTestsFromNames预先导入公共completion测试，正常的tools.provider_adapter namespace package没有具体__file__，与完整pipeline的封闭来源要求冲突。37fa将公开Source9和Agent Source8分别移入原gate的独立进程，所有Source selector及整个Native job保持；生产守卫和测试正文未改。修复自己的实际结果仍待取得。[失败原日志](audit/evidence/v38/ci121-86b-source-original.log.txt)、[Root计数](audit/evidence/v38/ci121-86b-source-root-review.json)、[因果与修复](audit/evidence/v38/ci121-source-isolation-review.json)

### b602 自身三门已有日志依据，共同 cold 失败保留

Hepta b602 自身 Source 的 **1,027 个唯一测试通过，零 skip**；Formal 的 **154 个唯一测试通过，零 skip**。CI118自身Native原日志也已完整核读：95个步骤成功，67组1,638次PASS观察、1,515个唯一打印ID，零skip/error；cold日志11/11及B1=B2=B3成立。Native与keyword的大artifact目前仅有日志元数据，正文未下载，不能称所有产物独立验收。[Native日志](audit/evidence/v38/ci118-b602-native-original.log.txt)、[Root计数](audit/evidence/v38/ci118-b602-native-root-review.json)、[独审连接](audit/evidence/v38/ci118-b602-native-root-peer-join.json)Source 中 87 项宏观控制包含原 53 项，不能再把 53 加入总数。[Source 原日志](audit/evidence/v38/ci115-b602-source-original.log.txt)、[Root](audit/evidence/v38/ci115-b602-source-root-review.json)、[独立复核](audit/evidence/v38/ci115-b602-source-peer-review.json)

Runtime a4b8 配对 b602 的 CI114 中，Source128、Runtime 构建及 language 1,242/1,242 已通过，但原 cold owner 在 **180.186452785 秒超时**，完整清理已观察。cold 总资格停在 6/11；默认 MCP 因缺少完整 cold 资格返回 HOLD，后续 Typed、Resource、四个 v2 owner 和 compiler-source 场景跳过。因此 path 修复在这个新场景中尚未执行，不能标成修复成功，也不能归罪为它执行失败。[原日志](audit/evidence/v38/ci114-a4b8-original.log.txt)、[完整原件束](audit/evidence/v38/ci114-actual-originals-capsule.json)、[Root](audit/evidence/v38/ci114-a4b8-root-review.json)、[独立复核](audit/evidence/v38/ci114-actual-peer-review.json)

同次实际六个 generation 输出都返回；B1=B2=B3 完整字节相同。38 个验证阶段中，36 份已返回报告的 4,962 项布尔检查全真，阶段索引则只有 33 份完成封存，不能混成 38 阶段全过。最终资格文件没有产生，不能把“缺少文件而未成立的四个条件”写成四个已证实实现错误。**180 秒、两个 worker、原完整 oracle 和 fresh execution 条件保留。**

### Runtime a4b8 自身 Rust 已取得新结果

CI117 的30个实际步骤全部成功，含fmt/check/clippy、两种feature模式的nextest及release控制。Rust为2,879＋2,834＝5,713次PASS观察，按binary/ID去重为2,881个；两组另有46/34个skip。Python为952次观察，951 PASS/1 skip；742个打印ID中29个是同方法别名，规范化具名ID为713，另210个dot观察不能推断总unique。HIA catalog15和REA ledger29项控制已通过，REA对照仍229 OPEN、0 qualified。三个artifact目前只读日志元数据；本作业成功不替代CI114共同cold失败。[新Rust原日志](audit/evidence/v38/ci117-a4b8-rust-original.log.txt)、[Root与计数](audit/evidence/v38/ci117-a4b8-rust-root-review.json)、[原ID逐项独审连接](audit/evidence/v38/ci117-a4b8-root-peer-join.json)

### Runtime adc915／Hepta86 的共同门：局部通过，整体取消

CI123对Runtime adc915／Hepta86的联合门已取得取消终态与完整原日志：冷启动11/11及B1=B2=B3、语言覆盖1,242项、默认＋Typed MCP的15项报告检查、Resource MCP的41项报告检查分别打印PASS；5组147个具名Source/控制测试均ok，四个v2 owner准备也完成。固定f0 compile-only场景随后被取消，整项仍为CANCELLED，不能转授新37fa／948资格。完整169,184,756 B artifact已经下载并核SHA；其中固定编译器报告为STARTED，保留三操作、重放及后续原件分页，仍缺最终成功与收尾验收。下一步定位原件读取成本，原45分钟及cold180＋3预算保持。[原日志](audit/evidence/v38/ci123-adc86-common-original.log.txt)、[Root日志范围复核](audit/evidence/v38/ci123-adc86-common-root-review.json)

### pipeline 的公开入口基础已经修复

[5be8 源码](https://github.com/TrillionniumFoundation/Hepta/commit/5be8e3072c78153abc8f4177ad27455a3e435e57)修复 `compile_pipeline` 的操作系统边界：有界同 FD 读取 manifest/镜像/输入、密封镜像、完整有界 stdout/stderr、原 leader 清理、从入口到发布回读的同一绝对期限、独占 staging 与失败时撤回本次产物。原 HIA 四阶段算法和旧 Native 方法保持。

专项 Source9 实际通过，使用 60 文件的冻结闭包；它是 Source/mock 验证，并非 Native 或全 Core 自托管。20 秒既有期限保持，最终关闭出错也不能遗留成功产物。[修复 Root](audit/evidence/v38/pipeline-r2-root-review.json)、[独立审阅](audit/evidence/v38/pipeline-r2-static-peer.json)、[Source9 原件](audit/evidence/v38/pipeline-r2-source9-capsule.json)、[发布](audit/evidence/v38/pipeline-r2-source-publication.json)

CI116 使用同一正式方法实际执行两轮、每轮五条原生成命令，十条全部 exit0，Python 3.14.10／jsonschema 4.26.0。64 个命名记录完整保留；两轮完整来源图与五产物相同。只改变 SUPPORT 中两份 R2 源文件的 SHA，另四产物逐字不变。生成资格不替代 Source、Native、MCP 或实机运行。[生成原日志](audit/evidence/v38/ci116-r2-generation-original.log.txt)、[Root](audit/evidence/v38/ci116-r2-generation-root-review.json)

公开 `build_core_pipeline_object` 已随799、86b进入当前工作分支：primitive-v8单个闭合模块Core、独立manifest SHA、实际source-export根、从入口起同一至多20秒期限、精确ELF符号及完整原进程capture。原五个build profile保持原合同。Source14已实际通过；86b自己的Formal已经154个唯一测试通过，组合Source已失败并发布隔离修复，Native仍待自身终态；新增Native1结果不能从b602旧门借用。[公开入口源码](https://github.com/TrillionniumFoundation/Hepta/blob/86b6350b3905692156ce584a7f29eea680316765/hepta/hia_core_api.py)

### 三处复制优化保留完整检查

三处改动分别消除 observer 对完整 workspace 的额外 Python owning slice、普通 bytes 拼帧中的中间复制、归档 manifest 的重复 canonical 编码。完整 wire、17 个 uint64 字段、独立 ZIP 回放、原文件新鲜读取和最终容器验证都保留。

workspace-view 单独 Source8 已实际通过；frame/archive 完成独立静态审阅；四路径组合的完整 observer Source9 加归档 Source15 已一次实际通过，共24项、零skip，物化六个源文件并核实实际导入。原件表明处理了约 3.23 GB 的累计 workspace 字节，这只是数据量，**没有换算成提速百分比，也没有宣布 cold 已修好**。[Source8](audit/evidence/v38/observer-view-source8-root-review.json)、[frame/archive peer](audit/evidence/v38/frame-archive-static-peer.json)、[组合Source24原件](audit/evidence/v38/combined-copy-source24-capsule.json)、[组合Root](audit/evidence/v38/combined-copy-source24-root-review.json)、[已发布376dcc](audit/evidence/v38/combined-copy-publication.json)

Runtime主线另更新为 `7a32775a…`，相对7616仅两路径变化：历史共同流程把Hepta固定来源改为58062，文档补充该来源的cold记录。四处子进程I/O调用改动确实不在376中，已纳入上述候选；但另一份来源的142.935秒cold不能签当前候选，也不能用较旧的窄流程覆盖当前完整场景。[主线两路径原文核对](audit/evidence/v38/runtime-main7a-source-pin-review.json)

## 三、Agent 接入与真实设备观察

新选择 `hepta.hia.agent.complete-pipeline-source-object.v1` 已在Hepta作者分支接通，Rust provider也已形成实现。6项配置由管理员给定：profile、source root、manifest及SHA、cold report及SHA；11项调用输入保持。它连接Core准入、验证、pipeline对象生成、原件留存与重启后重放，并要求请求、上下文、候选、验证记录及来源一致。当前范围为生成未执行对象；Source8、Rust、同源真实MCP及安装服务迁移仍待各自结果。[接线审阅](audit/evidence/v38/mcp-pipeline-integration-peer-review.json)

现有安装服务的 `h_hia_describe` 与服务器签发引用的 `h_hia_read` 已实际成功读回 manifest、backend、compiler、target。它声明 Linux x86-64／SysV AMD64、primitive v1–v8 direct 对象、非自托管、不使用 LLVM/外部 assembler/隐式 profitability optimizer。安装版 catalog/worker/backend 三份身份已记录，**尚未与审计源码对齐**；这次只读发现没有新增 candidate、verify、emit、evaluate 或 adopt 结果。[只读公共投影](audit/evidence/v38/installed-mcp-and-lan-readonly-observation.json)

| 设备 | 本轮实际观察 | 尚缺的关键证据 |
|---|---|---|
| AI MAX／ai395 | Linux x86_64，Ryzen AI MAX+395 | 当前 HIA 版本的对象、链接、loaded bytes、权限和运行收据 |
| 台式机／desktop | Linux x86_64，Xeon E5-2673 v3；固定799来源三对象及后续C链接/8输入调用通过 | 已有有限整数ABI原件；完整当前版本、全输入、Runtime安装和别台设备仍须各自验收 |
| pocket4 | Linux x86_64，Ryzen AI 9 HX370 | 同上；Android 容器/App 任务另属其系统环境 |
| Mac | Darwin arm64，Apple M5，32 GiB | 当前有限 Mach-O 路线的 linker/SDK、装载及 ABI 运行验证 |
| ROG | 固定硬件读取失败 | 可达性、实际 OS/ISA、安装与执行全部仍待确认 |
| AI MAX 所连 Motorola | XT2551-3，Android 16/API 36，arm64-v8a，QTI SM8750 | 当前 Android 对象、Bionic/JNI/宿主、加载和执行；NPU 另验 |

手机数据来自原 USB 设备列表与按实际 serial 选定的八项 `getprop`，两次任务均 exit0、完整输出、空 stderr；公开证据省略 serial 与私有地址。本次没有启动 App、安装 HIA、改权限或运行新 HIA 目标。[手机只读补充](audit/evidence/v38/attached-android-readonly-observation.json)

ai395/pocket4 的 `/dev/accel/accel0` 可见不等于 HIA 已能用 NPU。五个 CPU build profiles 也没有提供 Windows PE/COFF＋Win64 或通用手机加速器后端。详见[平台矩阵](HIA_PLATFORM_MATRIX_A6095_ZH.md)。

### 同一 Core 的 LAN 验证：三种对象与桌面八输入ABI已验收

固定260份源文件的三目标生成首轮中，Linux后端实际返回1,024 B的ELF64可重定位对象，定义 `calculate`、引用 `abort`；Root独立解析了完整对象的header、sections和symbols。脚本当时错误要求所有目标均无外部引用，因而整个阶段exit1，Mac/Android子阶段没有进入。修正只把Linux允许引用改为精确 `{abort}`，两种ARM目标仍要求空引用；原对象、首因、源码和工具前后读数保留。[R1完整原件](audit/evidence/v38/lan-desktop-r1-capsule.json)、[独立对象解析与首因](audit/evidence/v38/lan-desktop-r1-root-review.json)

后继R2复用已核验的固定源码，在独立的小控制目录中实际完成三个目标：Linux x64 ELF 1,024 B、macOS ARM64 Mach-O 524 B、Android ARM64 ELF 864 B，三个子进程及原outer均exit0。Root与独立审阅分别核对完整二进制、59个逻辑记录/31份正文、8份260文件来源快照、83个已加载模块，以及控制/Python前后身份；两个ARM对象的172 B文本相同，格式与符号约定不同。Linux精确保留abort导入，两ARM无未定义符号。原R1 HOLD及旧复制准备UNKNOWN保留，未知任务没有重启。桌面后续C阶段已完成一次链接和一次8输入调用：完整144 B stdout与Root独立BigInt oracle一致，stderr空，原outer与目标均exit0；16,344 B PIE前后逐字一致。Root另读全部45名字/34正文及9份原transport响应，并将247 B HIA文本接合到最终PIE：239字节不变，两处共8字节PLT32重定位逐项算符号地址。260源文件、16项工具、4份前后快照与4个加载模块身份一致，原同一120秒case实际15.849秒，含编排与回读，不作性能成绩。该有限桌面ABI结果不覆盖Mac/Android执行、JNI/App或全部输入安全。[C完整原件](audit/evidence/v38/lan-desktop-c-capsule.json)、[C Root复核](audit/evidence/v38/lan-desktop-c-root-review.json)[R2完整原件](audit/evidence/v38/lan-desktop-r2-capsule.json)、[Root](audit/evidence/v38/lan-desktop-r2-root-review.json)、[独审](audit/evidence/v38/lan-desktop-r2-peer-review.json)、[C阶段准入](audit/evidence/v38/lan-desktop-c-root-admission.json)

Android实际toybox timeout --help返回125及完整帮助文本，仅确认接口存在，未验证目标期限强制执行。[手机帮助原观察](audit/evidence/v38/lan-phone-timeout-help-public-projection.json)

## 四、下一步按依赖关闭

| 顺序 | 交付与关闭条件 |
|---|---|
| 1. 同源资格 | 验证37fa隔离修复，定位Source8原120秒超时；以同一源码完成正式生成及Source/Native，再配对Runtime完成目录/family/REA、Rust和全部MCP场景。保留已有失败及缺件。 |
| 2. 公开 pipeline | 固定 current compiler 和独立 manifest 身份；真实 Core → workspace → 完整 HIA pipeline → 对象，检查 exports/imports、完整输入/产物/收据、总期限、拒绝与失败清理。Source14已通过，真实Native1及完整cold须取得自己的结果。 |
| 3. 产品接入 | 完成已实现新profile在真实stdio MCP上的discover→context→candidate→verify→emit→readback/replay，保留实际cold/source/manifest身份、权限和请求归属；再取得安装服务迁移收据。 |
| 4. 全 Core 自托管 | 列出所有语法/Core/复合与 nominal 形式的覆盖矩阵；关闭宿主 payload 依赖，取得当前编译器自己的完整冷固定点、不同种子/独立验证及实际产品调用链证据。 |
| 5. 安全证明 | 扩大具体性质和机器语义范围，证明检查器/证书边界并列明 TCB；对 Rust＋其证明工具使用同等假设，保留 unknown/unsupported。 |
| 6. NDU 与性能 | 固定同语义强 C++/Rust 基线，记录完整模型交互、费用和失败搜索成本；测 steady-state、tail latency、构建/验证成本、代码/栈及无收益案例。 |
| 7. LAN 与手机 | 对同一允许的源码交集分别构建各 ISA/ABI 对象，再逐设备验链接、装载、权限、调用与 Runtime 集成；CPU、系统 App API、GPU/NPU 各自验收。 |

总成本包含模型推理、候选生成、证明、构建、测量、失败重试和实际执行。未知成本保持未知；一次更快的函数或一次通过的模型查询不能代替整体净收益或系统安全。

历史失败、未读原件和未完成资格继续保留。本页不声称全部 blocker 已关闭，也不声称已经完成 40 小时连续运行。
