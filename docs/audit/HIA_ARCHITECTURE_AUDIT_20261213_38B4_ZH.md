# Hepta / HIA 全仓架构审计与闭环进度

检查点：V20。原始执行时间保留UTC，用户时区为America/New_York。最新状态以“当前实际结果”和机器记录为准。

## 核心结论

**HIA 已有独立低层语言、自有直接机器码后端和真实的有限自举。整套 core、普通交付、Worker 持久生命周期和全部目标平台尚未完成统一闭环。** Agent 可以成为优化决策的主体；形式化验证可以提供明确模型下的强保证；当前证据不能支持无条件绝对安全、全场景严格超过 Rust/C++ 或所有局域网设备通用。

**源码归属：** aa912完整cold的原超时保留；866源门32项及窄优化原生门的完整原件和实际成本已经核对。authority兼容修复37a199ad的45项、组合来源5b9134的52项源码控制均已实际通过。组合来源正常61/11准备及生成来源da664的构造/导出已通过；完整cold/post和整套原生资格仍待完成。原安装重建退出65保留。Runtime PR473完整原门通过后已合并main 7a32775a。

| 用户问题 | 审计判断 |
| --- | --- |
| HIA 是不是独立语言？ | 是：有自有语法、类型、SSA、控制流、资源和效果规则，具有自有机器码生产路径。更准确的定位是带类型和资源约束的低层抽象汇编。 |
| 是否必须经过 C/Rust/LLVM 才能变成机器码？ | 已审直接后端不需要这条转译链；部分交付仍使用外部链接器，另有 HIA 原生 ELF 链接器。各路径须分别说明。 |
| 能否用 HIA 实现自身后端？ | 有限范围已经实际做到，并取得编译器固定点和修改源码后的因果控制。整个语言、作者工具、安装、Worker、恢复和退役仍有缺口。 |
| 是否适合通过 MCP/tools 让新 Agent 学习和使用？ | 适合，而且已有 11 个 HIA 工具及真实新上下文实验。MCP 是接入协议；完整 CLI/结构化 API 也能承担接入。 |
| 是否可以由上下文 Agent 完成优化？ | 可以把算法、布局、候选、显式机器计划和停止决策交给 Agent。语义检查、布局、ABI、编码、重定位和最终产物验证仍需确定性实现。 |
| NDU 能否优化 Agent 宏观行为？ | 原则上能；现有有限供应成本排序还没有证明这类收益。必须让策略影响搜索和预算决策，并比较完整任务成本。 |
| verifier 是否能保证绝对安全并全面超过 Rust？ | 不能给出无条件保证。可对特定组件和性质提供超出普通类型检查的证明，但当前没有全语言、检查器和系统栈的完整健全性证明。 |
| 汇编器是否已经能全局优化并全面超过 Rust/C++？ | 没有这项证据，也不存在对所有程序都严格更快的语言级保证。现有 leaf 微基准接近基线，未确认优势。 |
| 一套代码能否支持局域网所有设备和手机？ | 同一可移植 Core 可面向不同目标生成不同产物；已有有限 Mac/Android 真机证据。完整平台矩阵、手机应用、GPU/NPU 和全部部署路径仍未闭合。 |

## 当前实际结果

检查点 V20。用户时区为 America/New_York；原始执行记录保留自身 UTC 时间。已核主线为 Hepta 9821f0f6、Runtime 7a32775a。下面各项绑定不同的固定来源，不能合并为同一产品的完整资格。**整个 HIA 原生产品仍未闭环。**

| 工作 | 已取得的实际结果 | 当前阻塞与下一步 |
| --- | --- | --- |
| 当前1,913来源的普通入口 | 原27项、修正二进制源码清单绑定后的原28项，均实际通过且零跳过；完整来源和物理记录前后保持 | 五个当前供应输入仍为0/5合格，13个标准资产仍需新的完整cold/post产出，普通整入口继续开放 |
| 较大来源aa912的完整冷自举 | 原构造/导出通过；完整cold在内部原180秒限制失败，B0—B3、M1—M3存在 | 分析原始60个计划和记录，在原180+3秒、2 workers与全部覆盖条件下减少实际工作 |
| 第一版记录合并优化 | 47次原生构造和10次消费者/拒绝对照通过，完整原件已保留 | 8,192节点样本中driver 499.04→868.62 ms、归档器386.84→539.99 ms，发生性能回退；不升为默认合格方案 |
| 收窄后的记录合并 | 原生v3的47次构造、10次消费者/拒绝控制通过，完整原件已公开；同一runner的8,192节点样本中driver 248.560→233.973 ms、归档器200.459→182.505 ms，逻辑字节完全一致 | 物理字节1,165,633→1,027,392，块20,480→16,384，回引用4,590保持；这是单次组件配对，完整cold和稳定性能优势仍需实际验证 |
| 当前普通作者与新候选 | 正常authority的两种完整序列化兼容修复37a：原45项实际通过、零skip；与父PID修复组合的5b：原52项实际通过、零skip，完整原件公开 | root逐字读回结果及全部方法日志，1,913路径值和顺序不变；源码控制通过尚不构成组合原生或安装资格 |
| 当前发布清单 | 当前构建计划与发布列表48个名称一致；旧binder的51计数已由显式1913/48 profile分开处理。4路径变化经root全文审查，旧1884/1889入口保持 | 候选bab28原14项控制实际通过、零跳过；root全读12原件并核全11,249来源物理与字节保持，不执行canonical产品main，完整发布仍待验收 |
| 新原生准备与构造/导出 | 原61次preseed、11步prepare通过，仅正常生成3文件，冻结da664。唯一构造/导出也实际通过：7阶段、4,751节点、48产物、1,913来源/350,591,078字节；原生owner59.714975014秒 | root全读两个原ZIP的346和2,036成员，核全11,247源码字节/mode/Git及构造的1,948物理capture。唯一完整cold/post运行49550659308按原180+3秒和2 workers启动，结果待原件确认；普通整入口仍开放 |
| 安装后独立重建 | 原install、verify、128字节源码校验通过，安装后重建退出65保留；独立原PID事实门已实际观测child PID2、parent PID1，24字节原流经root解码核对；修复保留父死亡信号、竞态和自身PID约束 | PID事实支持源码问题判断，但没有追溯证明原退出65的具体阶段。额外安装fixture被平台安全审查在执行前中止，未重试；整套安装重建仍开放，继续正常产品构建链 |
| Runtime配对PR473 | 已合并main7a；合并后CI和audited实际通过。cold内部109.822秒/外部110.617秒，5,149冷检查、1,242语言检查、117 MCP检查通过；root全读4个原ZIP的5,970成员 | 仅配对58062c；whole_worker_native=false，未激活生产；当前1,913产品和新owner补丁须独立验收 |
| Runtime原owner恢复 | 只读源码、6文件真实格式化及正常REA映射完成；原29项检查/0skip通过，仅ledger更新，其余9,763源码物理/字节保持，固定来源85d462 | 唯一四模式Rust49536057541均实际成功，165/165/155/155共640次选定检查通过；筛选跳过数保留，原45分钟/单线程/零重试不变。完整原件由执行方读验，root独立复核继续；真实安装Worker恢复仍开放 |
| 形式化对应链 | 原7模型114定理范围保持；命名SSA一般翻译18+8定理、两个实际导出各28项绑定、正式profile11项控制实际通过，37原件/32公开blob经root全读 | 模型桥第三轮89定理已通过并经root独立核验，首两轮失败保留。解析/导出/ISA/ABI/装载与完整并发精化继续开放 |
| ARM / 手机 | 原Linux hosted AArch6434场景/354调用通过，历史Android868调用和22条RX观察保留。37路径静态审查明确既有工具、安装profile与产物范围 | 尚无自动LAN到手机原生Worker整链。c703/5fa与默认ecba目录不能混配；ARM object、Typed executable和实际目标执行分别验收 |

第一版记录优化的上述时延是有限单次配对，支持“该样本发生回退”，不是统计稳定的通用性能结论。其逻辑字节保持相同，块数20,480→12,288，但物理字节1,165,633→1,196,873、回引用4,590→1,270；这说明只优化块数这一指标可能反而增加总体成本。该优化是本次工程分析提出，没有NDU自动选择的记录。

当前可复核来源：[27/28项及供应输入](https://github.com/TrillionniumFoundation/Hepta/tree/4208fd1eb11363f771abbb631c14f4d90ee14de2/docs/audit/evidence/current1913-source-27-28-and-supplier-map-38b4)、[原生记录优化原件](https://github.com/TrillionniumFoundation/Hepta/tree/b95c60c518c5d21294d9888577554aee29e420ff/docs/audit/evidence/native-cold-small-record-coalescing-38b4)、[安装后真实失败原件](https://github.com/TrillionniumFoundation/Hepta/tree/d035a6622cca5a3747721b37d93e9ebfe5a66256/docs/audit/evidence/core03-installed-native-inputs-actions-38b4-v3/original)、[Runtime audited原件](https://github.com/TrillionniumFoundation/Hepta/tree/fc50dfd28943e43f0dba961e0169b2f3224e01b9/docs/audit/evidence/runtime-pair-58062c-pr473-38b4/audited)。

原始运行：[安装重建失败](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49507872047)、[窄优化原生门](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49509401850)、[32项源门](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49510551679)、[Runtime audited成功](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49495039081)、[两组Rust](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49495038761)、[PR473](https://github.com/TrillionniumFoundation/hepta-runtime/pull/473)。

收窄版的两条单次成本之和，在上述8,192节点样本中减少约7.25%；161节点边界样本同样通过。payload与word记录的物理成本和回引用完全保持，改动集中在短参数记录。该结果来自实际原生消费者和完整原件核对，不是全程序基准，也没有NDU自动选择该优化的因果记录。

新增固定来源：[窄优化v3原件](https://github.com/TrillionniumFoundation/Hepta/tree/94967acbec8e928eed4c39b09c8f0a4ae4b8dc06/docs/audit/evidence/native-cold-small-record-coalescing-38b4/component-v3)、[32项原件](https://github.com/TrillionniumFoundation/Hepta/tree/e46ed431a65257c815eb0406a4021a3883221557/docs/audit/evidence/current1913-short-arguments-source32-originals-38b4/v1)、[authority修复](https://github.com/TrillionniumFoundation/Hepta/commit/37a199ad68948ed996592e737a69dcf61f225937)、[父PID修复及正常作者原件](https://github.com/TrillionniumFoundation/Hepta/tree/e1b1495d9ba451bd5ad06f682494af96b189b3e5/docs/audit/evidence/release-entry-visible-parent-38b4/source-v1)、[Runtime原CI与合并原件](https://github.com/TrillionniumFoundation/Hepta/tree/173ad974a17a8036650253abe6e8da1d62160aac/docs/audit/evidence/runtime-pair-58062c-pr473-38b4/rust-and-merge)。

当前机器记录在[PROGRESS.json](evidence/root-composition-review-38b4-v20/PROGRESS.json)。V19及之前的失败、完整字节和较窄资格保留在历史提交；新的PASS只关闭其实际对应条件。

本检查点新增原件：[45项源码控制](https://github.com/TrillionniumFoundation/Hepta/tree/b372c731fe1fcd7160d132c64d9d9a380f8852a5/docs/audit/evidence/current1913-authority-serialization-source45-originals-38b4/v1/)、[52项组合源码控制](https://github.com/TrillionniumFoundation/Hepta/tree/4dda661203faecffb27911e9336d824ef5e682d3/docs/audit/evidence/current1913-authority-entry-source52-originals-38b4/v1/)、[原隔离PID事实](https://github.com/TrillionniumFoundation/Hepta/tree/e524d1ba1a7f74adcaaf4fe673c94f889490803b/docs/audit/evidence/release-entry-visible-parent-38b4/pid-facts-v1/)、[Runtime只读恢复源码](https://github.com/TrillionniumFoundation/hepta-runtime/commit/17957fc4063b2755449f5ae236a8949521d19cda)、[形式化对应链审查](https://github.com/TrillionniumFoundation/Hepta/tree/0a44b3d67249f6ebda1b335e9bb53ea163e5ab9f/docs/audit/evidence/formal-chain-readonly-38b4/v1/)。正常准备的[唯一运行](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49527365936)已取得完整原始PASS。


本次完整原件：[61/11普通准备](https://github.com/TrillionniumFoundation/Hepta/tree/922f6b9eb2b6a8d57a7897d06e06f7f081d0226e/docs/audit/evidence/current1913-fresh-preseed-normal-actions-38b4/v1/)、[实际生成来源da664](https://github.com/TrillionniumFoundation/Hepta/commit/da664843dc2673e731a3d3cc0086ca8d3741c4e8)、[构造/导出原运行](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49538392332)、[root原件核验](evidence/root-composition-review-38b4-v20/ROOT_CONSTRUCT_ORIGINALS.json)、[1913/48候选](https://github.com/TrillionniumFoundation/Hepta/commit/bab28aedddc95de6a0154c9b77734ba2591d23e2)、[Runtime合并后原件](https://github.com/TrillionniumFoundation/hepta-runtime/tree/9648897db6cc13eea60068591b91e5683f70a9f9/docs/audit/evidence/runtime-postmerge-7a32775-originals-38b4/v1/)、[正常REA映射](https://github.com/TrillionniumFoundation/hepta-runtime/tree/8475f10bdf7a494599f0eb2112f078b59e2b5d8c/docs/audit/evidence/runtime-original-lease-observation-38b4/normalization-v1/)、[正式数学profile](https://github.com/TrillionniumFoundation/Hepta/tree/de93c206acbcd28dff9c80f6d3d367a9f97e5f0e/docs/audit/evidence/selected-core-named-ssa-38b4/formal-profile-v1/)。

临时环境更换后，已从固定Git恢复审计和源码，核对原运行身份后继续；没有重跑已完成的产品门。**九项完整core退出条件保持原文，当前仍全部OPEN；组件条件按各自精确来源记录。**

## 一、独立语言与直接机器码后端

HIA 的独立性来自自己的语法、语义和执行映射。它具有 SSA 值、类型、控制流、资源与效果规则；指令可以表达比单条物理指令更抽象的操作。称为“智能化汇编语言”可以表达产品方向，工程说明应同时给出这些确切含义。

在已审 x86-64 直接路径中，HIA/Core 经检查后由自有编码器产生机器指令和 ELF 对象，不先转译到 C/Rust 再交给 LLVM。部分共享库交付调用 GNU ld；仓库另有 HIA 编写的静态和共享 ELF 链接组件。外部链接与直接机器码生成并不矛盾，但必须计入各自依赖和验证范围。

新增 scalar leaf 路径把显式机器计划交给 HIA 编写、由自举编译器构建的生产器，执行寄存器活跃性、计划政策、指令编码和对象生成。其源包含 21 个函数、243 个块、1,029 个操作。它限定纯 u8、单参数单结果、单块及显式 r8/r9/rdx 分配；不能当作所有 HIA 程序的通用寄存器分配器。[实际 HIA 源和接口](https://github.com/TrillionniumFoundation/Hepta/blob/1a55c26233c0585b39e415d06e4ab65b79831916/docs/HIA_AGENT_SELFHOST_SCALAR_LEAF_V1.md)。

“智能化”主要属于 Agent 的上下文推理、显式变换和反馈策略。处理器执行的仍是目标 ISA 机器码。仓库中保留 Python/Rust 作者、参考和验收工具，不会自行否定语言独立；同样，native 输入域没有 Python，也不会自行证明全仓所有职责已迁入 HIA。

## 二、自举与整套 core 闭环

需要分别验收三个问题：

| 层次 | 实际要求 | 当前范围 |
| --- | --- | --- |
| 编译器自举 | 从指定当前源产生后继，实际执行，并对源码变化作出对应变化 | 已有有限 cold 固定点、修改源见证和真实程序结果 |
| 后端实现归属 | 计划检查、编码、对象和必要链接职责由指定 HIA 实现承担 | 多条 x86/ARM 组件及实际消费者已有证据，范围受 profile 限制 |
| 全产品闭环 | 作者、普通构建、安装、自重建、Worker/MCP、持久状态、升级、恢复和退役整链完成 | 尚未整体闭合 |

B1=B2=B3 支持重复构建；修改源的 M1/M2/M3 支持源码因果关系。两者都不证明所有输入的编译正确性，也不能排除同源继承错误。多样化双重编译可以另外增强源码与二进制对应性，本轮没有实现 DDC。[DDC 原作者资料](https://dwheeler.com/trusting-trust/)。

经典 ac8 profile 的编译器曾有 125 函数、1,470 块、8,136 操作，接近 128/1,536/8,192 上限。关键词模块把语义编译器降到 7,737 操作，没有提高上限；相关机器映像反而增加 2,457 字节，因此不能把这项容量修复当成加速。较大原生分支已有 v96 等不同 profile，不能把经典上限当成所有实现的统一能力表。

较大分支实际具有以下能力，但“有源码或组件”与“完整当前产品验收”仍需区分：

| 能力 | 已实现的具体路径 | 尚不能推广的范围 |
| --- | --- | --- |
| 模块与复合类型 | 原生名称、别名、可见性、调用、依赖及有限 nominal/资源组合；本轮 v7 新增跨模块 enum | 泛型、任意资源 ABI、完整包系统、所有组合 |
| 对象和链接 | 多对象 ELF、strong/common/weak、BSS、COMMON、有限重定位、对象到共享库 | TLS、COMDAT、所有目标格式及通用动态链接 |
| ABI/FFI | 明确 SysV AMD64 标量和专用 buffer/u64 入口、部分 libc 导入 | 任意外部库、调用约定和资源签名 |
| 调用与资源 | 直接调用、循环、有限递归、owner、嵌套借用、CFG 能力连接、边界及字节序操作 | 一般终止、完整并发/异常/所有资源组合的健全性 |
| SIMD 与浮点 | 指定字节循环的 SSE2/AVX2/AVX512 候选及有限 binary64 转换 | 通用浮点/vector 类型、任意向量化和全程序优化 |
| 构建和服务 | 原生 bootstrap、source-build、release、wheel、CLI、Worker/MCP、Job/audit 路径 | 当前全部普通入口、完整服务生命周期、全部平台共同资格 |

来源包括[语言覆盖](https://github.com/TrillionniumFoundation/Hepta/blob/9edc26e5e1af676d639a956b95bd8268ebc9b9cd/docs/HIA_SELFHOST_LANGUAGE_COVERAGE.json)、[自举元数据](https://github.com/TrillionniumFoundation/Hepta/blob/9edc26e5e1af676d639a956b95bd8268ebc9b9cd/docs/HIA_NATIVE_SELFHOST_METADATA.json)、[ELF 链接范围](https://github.com/TrillionniumFoundation/Hepta/blob/9edc26e5e1af676d639a956b95bd8268ebc9b9cd/docs/HIA_NATIVE_ELF_LINKER.md)。

早期 8c7 接入曾因 stdin 文件与字段不一致阻断，原失败仍可追溯。合并前 Runtime 70d80af9 与固定 Hepta 208aaa49 的 common CI 已实际完成 MCP、SSH Worker、原生 lease、重启精确重放及旧操作观察。完整产品仍需统一当前较大来源，并完成普通交付、完整选择迁移、持久 retirement、已安装 release 回收和平台矩阵；这次固定组合成功不直接转移给所有候选来源。

若目标明确包括“作者工具也全 HIA”，Python AST/Builder 的生成和再生成职责必须迁移或由已验证的 HIA 作者入口取代。删除 generator、删除参考实现或将资格字段写成 true 都不能完成这项迁移。独立测试工具可以继续以别的语言存在；它们是否属于用户要求删除的产品范围，应以真实执行和维护依赖判定，不能只按扩展名统计。

**独立安装审计的当前状态：** 对旧81635e24包及1,889文件source manifest的回读曾发现，373个包成员只提供17个完整源码文件。新增显式 `installed-native-inputs-v1` 通过原HIA exporter复制并核完整来源，再用实际release-set安装。其后真实隔离门已经执行：install、verify及128字节源码校验成功，安装后重建退出65。独立PID事实门在原隔离中观察到子进程PID2、父进程PID1；修复仅调整合法父PID下界，保留父死亡信号、再次核对父PID和自身PID约束。额外原生安装fixture被平台安全审查在执行前中止，未重试。原1,800秒内部/1,830+3秒外部门及完整来源要求保持；当前整套安装重建和1,913来源资格仍未取得。宿主运输与观察代码仍为Python。

本轮还直接核实了普通release-entry作者：Python负责策略AST构造和固定变换，并调用GNU as、objcopy、nm、objdump生成机械syscall适配。候选的正常作者再生实际通过，不改变这些宿主依赖。因而当前直接HIA运行时后端真实存在，而“整个作者与构建治理已经全HIA”仍不成立。

## 三、Agent 接入与 hepta-runtime

现有 11 个工具已经构成新 Agent 的学习和使用入口：

| 工具 | 职责 |
| --- | --- |
| hia_describe、hia_read | 发现语言、目标、能力、文法和已签发工件 |
| hia_artifact、hia_context | 保存不可变输入，建立原始上下文与预算 |
| hia_inspect、hia_candidate | 检查 Core，按精确基线提交候选 |
| hia_verify、hia_emit | 验证明确性质，使用选定生产器输出机器码 |
| hia_evaluate、hia_adopt、hia_rollback | 测量、按代次采用和回滚 |

[实际工具目录](https://github.com/TrillionniumFoundation/Hepta/blob/9edc26e5e1af676d639a956b95bd8268ebc9b9cd/docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json)与[MCP tools 规范](https://modelcontextprotocol.io/specification/2025-11-25/server/tools)说明了接口边界。Runtime 目前承担 MCP/进程桥接；HIA 原生 MCP 服务也已有实现候选。语言并不永久依赖 Rust Runtime，替代服务则必须通过完整协议、业务、持久化和恢复验收。

合理架构如下：

```mermaid
flowchart TD
  C["任务规格与设备能力"] --> A["Agent 提交 Core 和显式计划"]
  N["NDU 搜索与预算策略"] --> A
  A --> V["检查行为与资源约束"]
  V --> E["确定性后端：ISA、ABI、编码"]
  E --> B["最终产物与装载主体核对"]
  B --> R["原生运行、测量、代际采用"]
  R --> N
  R --> A
```

Agent 接入点覆盖完整工具链。仅给一个“输出机器码”工具，无法提供文法学习、行为验证、工作负载、成本、代次和失败恢复。发现资源需要准确公布版本、目标 ISA/ABI、支持范围、限制、最小可运行例子和结构化错误；生产器、验证器和执行者必须绑定同一主体。

已有一次独立新上下文实验：不预先提供 HIA 文法和程序，Agent 通过工具完成 ((x XOR 90)+17) mod 256，记录为 743 秒、53 次工具调用、一个候选、零重置。独立消费者检查全部 256 输入、五个证明义务及 1,024 次完整 RAX。它支持一个任务上的可学性，不证明所有 Agent 都能普遍掌握，也没有完整模型费用数据。[原实验](https://github.com/TrillionniumFoundation/Hepta/tree/4eb5d1242f49745f5bceb2134e2db5f189952478/docs/audit/evidence/fresh-agent-890-677)。

本会话对现有共享安装的只读 discovery 已确认可用；旧相同请求仍观察旧失败 owner，新明确请求得到自己的成功终态。共享安装仍是旧 profile，没有把新候选说成已经生产部署。[当前发现检查](evidence/current-hia-discovery-20261213/README.md)。

## 四、contextual AI native 优化

可以把优化的盈利性和搜索决策交给 Agent：算法替换、数据布局、循环调整、融合、向量化、寄存器分配、候选族和停止策略都可以作为显式提交。后端依据公开契约检查计划并编码，独立 verifier 检查最终产物，测量决定是否采用。

确定性降级、ABI、布局、重定位和指令编码仍然必要。称这些程序为“汇编器”不会自动消除转换风险。当前 A64 compact 路径也有公开的 MOVZ/MOVN 和寻址选择规则；它们是局部代码生成规则，并非每次都由 Agent 指定。如果要求所有局部选择也显式化，需要继续扩展 machine-plan 接口和检查器。[实际 compact profile](https://github.com/TrillionniumFoundation/Hepta/blob/9edc26e5e1af676d639a956b95bd8268ebc9b9cd/docs/HIA_AARCH64_COMPACT_PROFILE.md)。

当前 Python 作者管线还实际执行 `strip_redundant_store_masks`、`fold_authoring_literals`、`fold_single_use_authoring_casts` 和 `compact_authoring_cfg`。因此“目前所有优化都已完全由 contextual Agent 执行”与源码不符。可以让 Agent 主导需要搜索和成本判断的选择，同时公开、固定或显式化这些确定性变换；每次变换都需有明确的语义责任。[本轮实际作者源码](https://github.com/TrillionniumFoundation/Hepta/blob/098aade8bc17e7a953576919fcf088e0116ed3a0/tools/generate_hia_selfhost.py)。

完整正确性链必须覆盖三个不同关系：

1. 机器码实现提交的 Core。
2. 优化后的 Core 保留原程序需要的行为。
3. 原程序规格表达真实任务要求。

证明第一项不能推出后两项。I/O、并发、浮点和设备状态必须在相应模型中处理。源码公开和可复现构建有助于审计；LLVM 本身也开源，HIA 的优势应来自更明确的决策、验证与信任边界，而不是将所有其他工具链统称为不可审计黑盒。

## 五、NDU 宏观优化：当前设计限制与有效验收

NDU 有机会改进“优化哪个热点、搜索哪类方案、给多少预算、何时停止、何时复用已经绑定的证据、如何调度设备”。这类改进可能降低 Agent 任务总成本，也可能找到更快的代码；两种收益应分别记录。

当前实际宏观控制器接收最多 16 个调用方提供的计划。普通控制 ordinary_plan_selection 已枚举相同可行集合，按“剩余预测成本＋不确定度”取最小值，保留 incumbent 优先处理平局。[实际源码](https://github.com/TrillionniumFoundation/Hepta/blob/9edc26e5e1af676d639a956b95bd8268ebc9b9cd/hepta/hia_agent_macro_policy.py)。

对相同集合 S 和相同标量目标 c，普通控制选出 p*=argmin c(p)，任何从同一 S 选出的方案 p 都满足 c(p)≥c(p*)。这是有限已知目标上的结论，不证明成本预测准确，也不证明普通控制在未知搜索空间最优。它说明：单靠对这个已经完全披露的候选池再次排序，不能建立新的规划优势。不同实现的排序开销可以测量，但它与学习宏观搜索策略不同。

HIA 原生 evaluator、rank、full-cost 算术、账本和 evaluation 控制确实存在。原生化可以改变执行开销，却不会自动产生 learned macro dynamics、递归效用学习、可信外部观测或经济收益。现有代码仍保留相应 false/HOLD 边界。[原生 evaluator](https://github.com/TrillionniumFoundation/Hepta/blob/9edc26e5e1af676d639a956b95bd8268ebc9b9cd/hepta/hia_ndu_evaluator_native.py)、[发现与职责](https://github.com/TrillionniumFoundation/Hepta/blob/9edc26e5e1af676d639a956b95bd8268ebc9b9cd/hepta/hia_agent_macro_discovery.py)。

历史 64 对同池实验全部选相同候选，当时普通控制约 4.46 ms、旧 native bridge 约 938.92 ms；这是固定旧实现和共享宿主上的报告，不是本轮新 HIA evaluator 的性能测量。另一个四组八任务 provider campaign 的正确任务数为 Fixed/Greedy/Ordinary/NDU=2/7/6/7，完整比较仍 HOLD。不能把失败较早的便宜对照算成完成收益，也不能不断重复实验直至出现有利数字。历史原件的读取边界保留在完整审计 JSON。

下一步的有效实验必须让策略作用于搜索/预算/停止选择；冻结代表性任务、相同 Agent 身份、信息、原预算、成功标准和训练/保留集；保留全部失败、未决和原 provider usage。评价完整任务成功率和总成本，同时测量最终代码的真实执行收益。若 N 次使用带来的收益不能覆盖搜索、模型、证明、构建、测量、采用与失败/回滚的一次性成本，就没有该使用期的净收益。时间、能耗和费用必须使用预先声明的统一口径，未知值不能填零。

本轮调整工具调用顺序、将只读证据导出移到业务生命周期之后，确实恢复了原预算内的采用/回滚。它是此次审计设计的调度修复，没有 NDU 自动选择该策略的记录；不能计为 NDU 已证明的宏观收益或机器码加速。

## 六、形式化 verifier 与安全性

**可追求明确假设下的强保证；不能承诺脱离假设的绝对安全。**

当前有限机器验证的五类义务包括调用前提可满足、建模内存访问安全、ABI 状态保持、有限程序终止，以及返回/中止行为符合 Core。典型结果为一项 SAT 加四项反例查询 UNSAT；前提 SAT 用于排除不可满足假设造成的空证明。

ARM 对象 checker 的当前窄范围为单函数、单块、最多六个 u8/u32/u64 参数、单结果、最多 64 个 const/add.wrap/sub.wrap/mul.wrap。它依赖私有且有效的 576 字节栈范围、对齐 SP 和有效 LR，并明确 final_image_checked=false、loaded_image_checked=false。这份对象结论不能扩为最终映像和装载器证明。x86 的一些路径已有最终/实际装载字节检查，应按各自 profile 记录，不能相互替代。[ARM 对象格式与 checker](https://github.com/TrillionniumFoundation/Hepta/blob/7e9761f656f1ebb271f60927faa6514afbc70fcd/hepta/hia_arm64_object_validation.py)。

可信边界仍包括形式模型、检查器实现、求解器、调用者内存/生命周期前提、OS 和硬件。114 个 Lean kernel-checked 抽象定理没有自动证明 Python decoder、实际 emitter、全部链接装载和约 8,000 操作自举编译器都满足端到端精化。有限执行预算也不是一般终止证明；原生执行和 sealed memfd 本身不是完整沙箱。

| 比较维度 | 合理结论 |
| --- | --- |
| 内存/资源安全 | Rust 的类型借用约束与 HIA 的资源 checker 都有范围和外部责任；HIA 当前尚无全实现健全性证明。 |
| 指定功能正确性 | 某个 HIA 组件可取得超出普通 Rust 类型检查的功能证明，但只对明确规格和假设成立。 |
| 最终机器字节 | 独立产物检查能减少对代码生产器的信任；它把相应信任转移到模型和 checker。 |
| 全系统安全 | 还涉及依赖、并发、权限、部署、硬件和未建模行为，不能由一个对象证明推出。 |

公平比较应允许 Rust 使用 [Verus](https://verus-lang.github.io/verus/guide/) 或 [Kani](https://model-checking.github.io/kani/)。[CompCert](https://compcert.org/man/manual001.html)说明机器检验编译正确性的路线；[seL4 的证明假设](https://sel4.systems/Verification/assumptions.html)说明强验证仍有系统和硬件边界。

适合 HIA 的下一步是 proof-carrying code/translation validation：Agent 和后端提交候选，独立检查器确认语义关系与最终实际执行主体，执行前准入只接受覆盖所需性质的证据。已经静态证明的性质可以避免重复动态检查；未证明性质和动态环境前提仍须处理。[PCC 原始项目](https://www.cs.cmu.edu/~fox/pcc.html)。

要进一步缩小风险，需要实际 decoder/语义模型对应、checker 健全性、Core 变换关系、链接/装载组合，以及精确规定的并发和外部效果模型。这些是实质研究与工程工作，不能用更多 PASS 数量替代。

最新形式化对应链审查覆盖49个完整源码文件：现有7个Lean模型的114项定理与历史原内核记录对应，但这不自动证明当前Python导出器、字节解码器、求解器及装载器。有限SafeCore路径确实独立检查调用条件非空、内存范围、ABI、终止和Core/机器执行结果，并绑定最终ELF及实际RX字节；其有效范围与每一步假设需要分别陈述。新增实现直接定义命名SSA源语义和位置寄存器转换。Lean 4.19实际内核已经通过一般定理 `accepted_program_total_and_refines` 与 `compile_correct`：对于任意被转换器接受的程序、任意两个u32输入，源程序和寄存器程序均终止并返回同一个值。范围为两个不同参数名、1至128条顺序const/add.wrap/sub.wrap指令和已定义返回名；变量不得重定义或前向引用。同次验证检查18项新定理、8项原依赖，含4步非空程序及6类拒绝。完整内核输入25,638字节由root逐字重构，26项公理输出独立核对，仅含 `propext`、`Quot.sound`，没有 `sorryAx` 或 `native_decide`。原001因环境更换保持未知，002真实失败完整保留，003实际退出0。该结果闭合了这个Lean转换器的语义保持与总性；实际JSON解析、Python导出、机器编码和装载对应仍须逐段补齐。见[新证明原始核对](evidence/root-composition-review-38b4-v19/ROOT_NAMED_SSA_KERNEL.json)。

在上述一般定理之后，两个实际raw JSON源与生产导出结果已经分别绑定到Lean命名AST及精确寄存器产物，每个实例28项定理实际通过，派生的错误返回寄存器对照被拒绝。正式profile1c2b只增加6路径、保留旧固定x+y门；11项数据控制零跳过，39个产品源文件、45个外层输入和781个工具链文件前后保持。root全读37原件并核32个公开blob。这覆盖两个真实导出实例的全部u32输入与Lean转换器一般语义；任意Python/JSON解析器仍需证明。见[实际绑定](https://github.com/TrillionniumFoundation/Hepta/tree/d73e5b209db8d194ae094eed6cd7206c9a6f503f/docs/audit/evidence/selected-core-named-ssa-38b4/binding-v1/)。

两个独立SSA模型之间的数学桥源码已实现：覆盖函数环境与列表环境对所有有限源码的语义对应，以及现有checker接受时与精确寄存器程序的对应。固定输入保留58个原定理、新增31个定理；首两轮真实语法/证明失败完整保留，经窄修后第三轮在4.721640747秒正常退出。root重建完整81,342字节输入、逐字核15原件、独立解析89项依赖，并完整读取781工具链文件，核其物理身份与原观察摘要相同。八项主桥义务与31项定理声明保持，主桥仅依赖标准propext/Quot.sound。这证明现有checker接受蕴含精确编译对应，未证明反向生成完备性。机器编码、ABI与装载对应继续推进。

## 七、能否超过 Rust/C++ 的性能

特定算法、布局和热点可以超过特定 Rust/C++ 实现。对已经产生相同最优指令序列的程序，语言名称无法再提供严格优势，因此“所有程序和设备都更快”不适合作为可关闭的工程门。

历史固定调用协议的测量如下，不能改标为当前候选的新性能资格：

| 路径 | 中位时间/调用 | 观察 |
| --- | ---: | --- |
| canonical add | 约 3.015 ns | 耗时约为基线的 2.01 倍 |
| canonical mul | 约 2.838 ns | 耗时约为基线的 1.87 倍 |
| 显式 leaf v1 | 约 1.520 ns | 接近基线，未确认优势 |
| 显式 leaf v2 | 约 1.521 ns | 接近基线，未确认优势 |

该实验固定在 c9f3ca80，使用 GCC 15.2 -O3/LTO、rustc 1.100 优化/LTO，31 配对轮、每轮每变体 200 万调用。leaf 对两个基线的 95% 比值区间均包含 1。HIA 还检查完整 RAX 零扩展，C/Rust 的窄 u8 ABI 未要求相同高位保证，下一轮需统一这一点。[原微基准](https://github.com/TrillionniumFoundation/Hepta/tree/25c565627d74893583af8048899df6dd1330dd0a/docs/evidence/hia-audit-20261211/leaf-affine)。

宿主未独占、频率未受控；这个外部函数调用实验没有覆盖整程序内存、SIMD、并发、I/O、模型搜索、证明和部署成本。文件更小也不等于运行更快。本轮部分业务的 artifact_bytes 是 13,168→13,168，另一次是 17,168→13,072；它们均不构成 NDU 因果收益或通用性能优势。

下一阶段应按实际目标、ABI、正确性、工作负载和固定基线比较，保留编译器版本及优化标志、预热与顺序、失败样本、置信区间和端到端成本。禁止把局部胜出扩写成全语言优势。

## 八、跨平台与手机

“一份源码”应定义为可移植 Core 加目标相关适配，在每台设备选择 ISA、ABI、对象格式和系统接口，生成适合它的产物。局域网负责发现、传输和协作；远程调用能力与本机原生执行能力需要分别验收。

| 目标 | 已有证据 | 未关闭范围 |
| --- | --- | --- |
| Linux x86-64 | 直接机器码、有限自举、发布重建、MCP 业务及多个真实生命周期 | 当前统一来源的普通整门、完整产品闭环和生产升级 |
| macOS ARM64 | 有限对象与真实执行；对象 checker；另有 Darwin 自举/Mach-O 组件记录 | 当前同源整套 cold、普通安装、全 ABI/语言和 Worker/MCP |
| Android ARM64 | 有限 Core 实机执行；部分编译器/packer 自举记录 | 当前整套运行时、应用/JNI、权限、后台服务与手机交付 |
| Linux AArch64 | 较宽直接对象路径、QEMU及本轮hosted ARM原生34场景/354正向调用 | 物理设备身份、同源完整安装/自举及发布资格 |
| Windows | 有部分宿主 helper 路径 | PE/COFF、Win64 ABI、装载、异常、系统接口及整链 |
| iOS | 本报告没有绑定的整套交付资格 | iOS 应用封装、签名、运行限制与真实设备验收 |
| GPU / Hexagon NPU | CPU 对象资格无法覆盖 | 设备图/指令表示、驱动或 SDK、调度、执行和验证 |

共同来源 7e 的旧 Mac/Android 验收各有 868 次调用，检查了 X0、x18、x19–x29、SP、对象、链接函数与 live bytes；当时只有 Mac 观察了实际 RX 映射。本次 3c398da6 验收器在保持原 7e 生产对象不变的前提下，重新完成 Android 的 868 次实际调用，并增加 11 函数执行前后共 22 条 /proc/self/maps 观察，确认对应全长落在 r-xp 映射内，实际文件偏移与 ELF 相符。41 个新增证据文件及完整原件已[公开回读](https://github.com/TrillionniumFoundation/Hepta/blob/593c4d6aebbe1e6785fea8f398f2e1546c3aa705/docs/audit/evidence/android-loaded-rx-3c398-20261214-38b4/README_ZH.md)。这些离散观察不证明全时段权限不变，也不等于应用/JNI、手机宿主自举或整套 release。历史更早三平台 2,604 次调用属于其他来源，不能与本次合并成同源资格。

Android 的 ARM64 ABI 和平台保留寄存器需要专门适配；macOS 对象消费也不能代表 iOS 安装成功。[Android 官方 ABI](https://developer.android.com/ndk/guides/abis)。手机 CPU 本机编译/执行、手机 Agent 操作应用、GPU/NPU 模型推理是三条不同交付链，不能由一个有限整数函数实验同时宣布完成。

## 九、下一步实施与退出条件

完整计划见[core闭环计划](plans/CORE_CLOSURE_PLAN_C703_38B4.md)。目前按实际依赖并行推进源码、自举、安装和Runtime验收。已经完成的原门只在来源变化或出现具体未决风险时重做。

| 顺序 | 工作 | 可验收的结束条件 |
| --- | --- | --- |
| P0 | 完成当前窄优化及普通准备 | 45项、52项、原61/11准备及da664构造/导出已完成；继续1913/48 profile的完整发布和同源自举 |
| P0 | 较大来源完整冷自举 | 新来源完成construct/export、原180+3秒/2 workers的全cold与修改源码固定点，再完成同源post；5供应输入与13资产均来自该实际链 |
| P0 | 安装后独立重建 | 父PID候选和实际PID2/PPID1事实已核；原退出65保留。正常产品安装→校验→自身重建→完整包回读仍须完成；被拦截的额外fixture不重试 |
| P0 | Runtime普通接入 | PR473完整原配对已通过并合并；继续较大1,913产品自己的CLI/Worker/MCP与默认入口，只读observe源码、真实格式化及原映射29项已完成；四模式原结果已全部成功，继续完整原件复核和真实持久恢复链 |
| P1 | Worker迁移与回收 | 持久选择驱动实际启动；旧lease保持原代，新请求用新代；原owner/deadline/UNKNOWN和回滚条件跨重启一致；所有引用解除后才按实际身份回收 |
| P1 | 作者、模块与后端闭环 | HIA作者驱动真实语义修改、自身再生和再构建；明确哪些Python作者/构建治理尚未移交；按支持契约补齐完整Core与目标后端 |
| P1 | 形式化闭环 | 规格→Core变换→机器计划→最终映像→装载字节逐段连通；建立实际checker健全性及模型对应，公开系统、FFI、并发和硬件假设 |
| P1 | 指定设备交付 | 对Linux x86-64、Linux AArch64、macOS ARM64、Android ARM64分别完成同源构建、普通安装、实际业务、升级与回滚；Windows/iOS/GPU/NPU分别验收 |
| P2 | NDU宏观净收益 | 策略实际控制搜索/预算/停止；固定同Agent、信息、任务与总预算，保留集评价成功率、模型/验证成本和最终程序收益；完整保留失败和回退 |

“绝对安全”“所有程序严格更快”“任意设备无条件兼容”不能由有限工程验收证明。对应可执行的目标是明确语义、系统假设、目标平台、任务与性能阈值，并获得完整证据。当前不以小时任务替代工作，也不预记尚未执行的结果。

## 十、审计覆盖与记录规则

本轮覆盖两仓的源码树、主要语言/后端/证明/Agent/Store/构建与交付入口、关联分支、实际运行和官方 CI。已核对的9ed较大原生来源有10,992个跟踪文件；81635、cf63和A11生产来源有11,025个，B7消费者有11,027个；Runtime0a18有5,438个，均分别保留实际来源清单；root 取得未截断的完整 Git 路径/blob/mode 树，并对关键实现及相关原件做完整读取和独立复核。多次实际门还保存全仓源码前后清单。**这些不等于逐行人工审完所有历史分支、逐个重新下载全仓所有大文件或完成全仓形式化证明。**

完整 SHA/Git 清单证明来源与变化范围；测试证明所列输入和条件下的结果；形式证明只覆盖其模型、主体和假设。原始失败、未知终态、未执行项目和原 skip 均保留。编写验证器、读取证据、原生执行、官方 CI 和生产部署分别记录。

先前完整叙述可在[d76c227e 历史检查点](https://github.com/TrillionniumFoundation/Hepta/blob/d76c227ee22ac93795daebf8e3a303ade6502738/docs/audit/HIA_ARCHITECTURE_AUDIT_20261213_38B4_ZH.md)查看；当前机器记录保留来源、原作业、公开证据、失败与剩余条件。本文没有创建每小时续研任务，也没有把排程或未观察的持续运行计作完成。
