# HIA 架构与原生闭环审计 — 2026-12-25

## 结论与范围

HIA 已是具有独立语法、类型、显式控制流、effects 和资源约束的类型化抽象汇编语言，拥有直接编码机器指令与对象文件的实际后端。有限范围的真实自举已经实现；完整语言、工具链、普通 Agent 服务和整个 Runtime 的全 HIA 原生闭环尚未完成。形式化成果和独立最终字节验证是真实实现，但没有证明全语言或任意环境的绝对安全。当前实测不支持“全面超过 Rust/C++”。

| 冻结基线 | 提交 | 完整树条目 | 文件 |
| --- | --- | ---: | ---: |
| Hepta | 62649f3b05e84ef1309837de52958ca6df8fb923 | 4,828 | 4,456 |
| hepta-runtime | 4e0225bf4d426743ee800189d326e4d68fed0a59 | 12,722 | 11,318 |

两个 recursive tree 均未截断，已取得完整 main 工作树；另完整枚举 1,581 个 Hepta 与 853 个 Runtime branch refs。审计采用全树盘点、核心实现审查、源码验证、精确提交的 CI 原始结果、现网 MCP 观察和真实设备实验，不表示逐行审查每个历史文件或执行每条历史分支。

审计期间 Hepta main 先前进到 `5cd9c401f21c4ed6a9c0c25333540657f6eb02ad`，其owned leases和NDU root-coin完整16路径增量已正常合入本次修复 `ae04d583c8aa36278f2cdf9d8ad4b6d2b5798e23`。随后main前进到 `4c1b7b8775acbbf4d68b36a42a313bb3a362e7a3`，新增owner-bound episode draws、Q48 READ-bias constructor和非创建式observe/recovery；已取得3次提交的完整18路径差异，本次继续正常集成并处理源码契约与门禁冲突。其后main又前进到`efc25976cddc127aca6ec763aea404a723adc7e1`：两次提交仅新增Q48 max-margin和F32位级补丁的27个示例路径，没有修改已有后端或workflow文件。本次按正常继承关系继续纳入这些新增原件。以下测量严格绑定各自提交，不转记为后续集成版本的执行结果。Runtime main在复查时仍为上表提交。

核心证据：[parser](../hepta/hia_agent_assembly.py)、[x86 encoder](../hepta/hia_machine_x64.py)、[direct lowering](../hepta/hia_program_native.py)、[selfhost consumer](../hepta/hia_program_selfhost.py)、[machine plans](../hepta/hia_machine_plan.py)、[optimization checker](../hepta/hia_optimization.py)、[Safe Core](../hepta/hia_safe_core.py)、[loaded observer](../hepta/hia_safe_core_loaded.py)，以及 Runtime source pair、server/provider、Worker、platform adapters、native registration 和 CI 调用路径。

## 1. 独立语言与直接机器码

parser 实际解析函数、类型、effects、returned loans、SSA blocks、operations 和 terminators，再调用完整 Core admission。assembly v2 简写确定展开为已有 Core，语义不随 Agent 临时上下文隐式改变。

x86 后端直接构造 REX、ModRM/SIB、立即数、relative branches 和 relocations，写出 ELF，没有把指令生成交给 LLVM、Rust、C++ 或另一个 assembler。shared 路径仍可能调用 GNU ld / C linker driver 链接已有对象；对象生成与系统链接是不同步骤。

默认 hia CLI 仍为 Python-hosted。宿主实现不否定语言独立性，但说明宿主职责尚未全部退出。准确定位是带类型、资源和可验证机器计划的抽象汇编。

## 2. 自举的真实范围

| 冻结 main 源 | 函数 / 上限 | blocks / 上限 | operations / 上限 |
| --- | ---: | ---: | ---: |
| classic selfhost | 126 / 128 | 1,520 / 1,536 | 8,057 / 8,192 |
| keyword semantic compiler | 126 / 128 | 1,509 / 1,536 | 7,615 / 8,192 |

两份源均为 primitive Core v9。54/54 opcode 名称并集不等于所有类型、资源、返回形状和目标组合的覆盖率。cold gate 要求 B1=B2=B3，以及修改后 M1≠M2、M2=M3、M3≠B3；successor loader 执行真实机器码，拒绝继承 compiler authoring modules。

本次云端两次完整 cold 均在原 180 秒预算到期：32/38 families 完成，无已记录 exception，清理正常。两次都实际生成上述固定点，但完整 gate 均为 FAIL。第二次只改用 tmpfs 输出，没有放宽预算，也未解决超时；其他主机的结果必须单独记录。

随后在 AMD Ryzen AI MAX+395 的 Linux x86-64 实机上，以相同冻结 main、原脚本和原 180+3 秒预算运行：cold 11/11、nested qualification 5,157/5,157 全部通过。冷回放实际 67.239538885 秒，包含前后源检查的总调用 67.999631698 秒；清理完成、源前后干净，2,065 个 source-only 导出文件身份一致。正常三代 SHA-256 均为 b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96；自身修改后第二、三代均为 3a4d38c179862df59622fe05f3a0ace6ed10be037e8a61798ea67b835d11fb83，形成新的固定点。

[实机冷回放摘要](evidence/hia-system-audit-20261225/cold_linux_x86_64.json)保留全部范围声明与原件身份。其 profile 是 selfhost-core-linux-x86_64-v95-core-json-v9-word-memory64-owned-buffer-exec。successor compilation 使用 HIA parser、validator、x86 generator 和 ELF writer；完整资格链仍包含 B0 seed、Python 独立参考、GNU ld、动态加载器、libc 和单独 allocator witness 的 host C compiler。原报告明确 whole_HIA_language_self_hosted=false、compiler_correctness_formally_proved=false。该实机 PASS 不覆盖或抹去两次云端超时。

独立完整 language coverage 在冻结 main 上通过：1,330/1,330 checks，157.167 秒；B3/M3 各 170 个正例程序、286 个事务式拒绝、206 个真实 trap 观测，报告另有 1,183 个独立 scalar witnesses。这个有限 profile 的 PASS 不替代完整 cold 门槛。

普通 selfhost consumer 仍先做 hosted admission，再运行 pinned HIA compiler、检查 ELF imports/exports，由 Python 管理文件、预算和 publication。完整 nominal/module/resource 组合、一般链接、多目标、持久服务和安装仍需分别闭合。

首次发布的实际修复提交 [`881a51b76d7fcfcc4895d6e841f9abf7f8e190bc`](https://github.com/TrillionniumFoundation/Hepta/commit/881a51b76d7fcfcc4895d6e841f9abf7f8e190bc) 又在独立、干净的 Linux x86-64 工作树上通过原脚本：cold 11/11、nested 5,157/5,157、38/38 phases，17个独立参考进程；原180+3秒预算不变，cold 85.843039949秒，总调用86.850039932秒。2,067个source-only导出文件身份稳定，清理完成，正常与修改后的编译器固定点均与基线一致。cold原件SHA-256为`b07702b8744597a6ed6650e9bcd5692876fed0ba79e69039935e1be756d77aed`，完整nested原件为`dd3c3b8a4045179b448adad30e105c7e456f3269f5a8d418276eae6a9de6c447`。这是修复提交的有限自举范围验证，仍不等于全产品资格。

集成提交 `ae04d583c8aa36278f2cdf9d8ad4b6d2b5798e23` 也在另一干净的AI MAX+395工作树上通过同一原始cold gate：11/11、nested 5,157/5,157、38/38 phase families。原180+3秒预算保持，cold用时86.575827903秒，含源检查的总调用87.0636846秒。2,069项source contract对应2,070项source-only导出，源前后身份一致、清理完成；正常三代和自身修改后的固定点均与基线相同。原durable job为`1a2adc02235-d253-27675`；cold原件SHA-256为`689365cd8ffebab754d254441f03a911ffbfe48ed0a1aeb4f97825a6b8e605e0`，完整nested原件为`b3aa8244adeb903412117b5e695eb8d6d46b2979b7d306d854d4259320cb8afd`。13份原始文件与归档清单已逐项独立校验。该结果只属于ae04，不授予后续4c1集成树资格。

原nested报告固定文字仍写着“fixed canonical HIA v8 subset”；实际profile是上文v95 Core-JSON-v9，编译器源为primitive Core v9，契约接受有限v8/v9输入，实际使用64位buffer操作。保留原报告，按profile、源和执行产物解释范围，不将过时文字改写成一次新资格。

本次将 keyword producer 文档中错误的 7,791 operations / 401 空余改为引用 CURRENT 自动生成容量表；实际当前值为 7,615 / 577。

### 新 main 的发布清单集成

`5cd9c40`继承的owned slot lease实现已由现有安装身份机制自动覆盖，不需要增加另一套摘要规则。实际集成时，旧support JSON因源码变化被正确拒绝；owned lease测试与指南此前也未进入显式非package source closure。此次保留其现有实现，补齐source contract、MANIFEST和对应source-only support清单，并把已有6项回归加入原native CI严格入口。重生后的源合约含2,069文件。

6项owned回归、5项资源源码检查，以及1项既有caller-mutation原生回归全部通过、无skip；CI新增步骤又以原严格命令通过相同6项回归。owned套件包含一个真实HIA编译、评测、采用、调用、重放、释放和重启流程，其余crash/concurrency控制使用真实journal与进程事件、模拟user-kernel结果。实际sdist→wheel→隔离安装验证201项运行资源、14项source-only支持文件及安装身份一致。上述步骤只操作隔离测试状态，不是现网发布。

### 后续main的source closure与冻结输入

`4c1b7b8`新增episode模块自动进入package源码身份；本次补齐其测试、两份指南和严格CI入口的显式source-only交付。原Core-only门禁真实拒绝了5个仍被示例driver/protocol使用的`.hia`与`.core.json`输入。已有Q48和root-coin记录绑定这些精确名称及内容，改名会改变原实验输入和引用关系。

本次保留5份原件，通过`HIA_FROZEN_QUALIFICATION_SOURCES.json`声明固定4c1来源、精确路径、长度和SHA-256，仍逐份运行原HIA assembly/Core语义验证。缺声明、缺文件、篡改、改路径、额外合法旧后缀成员、错来源、重复字段和符号路径均须拒绝。清单与原件纳入source contract；结果单列冻结输入，并保持`frozen_qualification_replayed=false`。这是精确原件的分类与交付修复，现有drivers仍实际消费它们；新增及修改的普通源码使用`.hepta`。源码检查不重跑或提高历史native、数值及策略资格。

`efc2597`新增的三个冻结输入也由对应driver按精确名称读取，并在协议中绑定长度和内容：`patch_f32.hia`、`maxmargin_q53.hia`及其`reference/affine159.hia`。固定清单随此增量更新为efc来源树上的8个精确输入；三个新增文件分别为8,720、13,575和21,493字节。其历史协议还绑定4c1的324份compiler Python源，包括修复前的owned模块；这些协议和结果保持原件身份，本次源码验证不把历史33/40次owned调用转记为新版本运行。新source-pair仍须完成自己的门禁。

### 恢复清理的固定计划入口

进一步审查发现，4c1新增的`close_existing(..., expected_acquisitions=None)`会进入原`close()`的可选参数分支，跳过固定清理计划的核对。隔离真实SQLite与既有FixtureService已复现：传入None后owner从open变为closed，active lease从1变为0，实际调用release一次；对照的空dict则在任何状态变化前正确拒绝。复现没有执行native kernel或接触现网状态。

恢复入口单独严格要求dict，并在效果发生前拒绝缺失或不合类型的计划。原`owner.close()`的可选参数行为继续保留。回归检查数据库、owner、lease与release计数，覆盖无计划拒绝、空计划拒绝、正确计划与旧接口兼容。此修复明确修改上游owned模块；4c1增量中的另外17份原件及efc新增的27份原件保持原样；owned模块是明确记录的修复，不列入字节不变的上游文件。

## 3. Agent/MCP 与实际安装

Runtime main 已有 describe、read、artifact、context、candidate、inspect、verify、emit、evaluate、adopt、rollback、slot_status 共12个HIA工具。Agent 应先读实际安装的 manifest，冻结 workload/目标/预算，提出明确 Core 修改和 machine plan，经独立检查、直接生成、最终字节与实际加载验证、真实成本测量后再带 generation/epoch 采用和回滚。上下文选择候选，不改变语言语义；assembler 仍实现 instruction selection、register/stack/ABI、relocation 和 object emission。

[本次现网记录](evidence/hia-system-audit-20261225/live_discovery.json)返回 Core v1–v8、Linux x86-64、SysV AMD64、self_hosted=false，catalog 为61325aadc2fa6740c84037227c9410f5e299267d908cfbbd0be6b05eedfbfbf8。本会话连接暴露11个HIA工具，未暴露slot_status；这是连接可见能力，不推断服务内部handler不存在。七个配置别名均通过SSH检查，别名数不等于独立设备数。

Runtime main 的Core pin 17a779bd…、Core main 62649f3…、候选a330067…和live installation hashes必须分别处理。仓库v9与live v8的差异是部署阻塞，不能仅改manifest声称已升级。

### 普通 MCP 路径的实际执行

本次进一步在上述旧现网安装上完成普通 MCP→SSH Worker→直接机器码→原生子进程执行。Agent给出的纯u8基线为`(x+2)+3`，候选为`x+5`，均按模256计算。两份对象在同一evaluation context内验证、发射并链接；输入`0, 7, 250, 255`的实际返回均为`5, 12, 255, 4`。两个native child分别4/4完成、exit0、termination_confirmed=true，全部8项原生观察mismatch=false。Core admission、安装中有限完整u8域的behavior equivalence以及候选encoding check均通过。

该encoding check使用同一实现重发射与链接比对，不是独立机器码语义证明。此处的目标是artifact_bytes，两份共享库均为13,712字节，outcome=unchanged；单轮、无warmup的检查不提供速度比较。最终receipt明确adopted=false、net_optimization_benefit_proved=false，没有修改任何已有slot、安装或服务。[公开执行摘要](evidence/hia-system-audit-20261225/live_mcp_execution.json)保留输入、实际结果、安装身份、原件SHA与范围。

正确流程必须在同一evaluation context下产生baseline和candidate的验证及build artifacts，再校验候选的实际native artifact并评测。原记录保留了connector传输超时、baseline来自bootstrap context导致的`E_HIA_RECEIPT_BINDING`，以及旧context超过原600秒整流程时限后的`E_HIA_BUDGET`。超时emit按安装声明的durable binding契约，用原方法、完全相同参数和request key取回原任务终态，没有另起同效果请求。最终成功使用新的隔离context，预算仍为600秒整流程和5秒native，程序及workload不变。

此次还将该配方补入普通execution-enabled默认发现与现有Runtime contract指南，明确bootstrap仅保留Core、两份shared artifacts须在同一evaluation context重新验证和发射。其他source-only、Typed、ARM和selfhost delivery分支、权限、handler、receipt检查均保持原样，历史live catalog不改写。8项既有发现、真实native lifecycle与source-only/Typed边界回归全部通过、无skip；修改后重新验证源合约及实际sdist/wheel隔离安装身份一致。该发现改进尚需随正式source pair发布到现网。

独立复核逐字节重组22份原Worker stdout，检查原request digest、终态和adapter response；measurements与evaluation receipt原件SHA分别为`7ce91e1e8d75066b05aa9138169da2988ee97cb4f0f0f0ea5d917188855ea25a`、`cb9927929d60e9e98345f4a99834310b06d2a656630cb92b6e71ae9502eff2f6`。完整cost ledger共749,612字节、12页，原件SHA为`cac6673b35c528cb85deed8b98a6b8e3f372607cd23ef40ca70bc2bc0a3b25e5`；原账本的external_costs_complete、full_search_cost_complete仍为false，取回完整文件不构成完整成本证明。这完成了一个已安装有限目标的普通执行路径验证，未使新仓库source pair获得部署、adoption、恢复或跨平台资格。

### 已发布的source-pair继承分支

Runtime草案[PR #735](https://github.com/TrillionniumFoundation/hepta-runtime/pull/735)的提交`e202aeb81cd063f4497316f892a7b7f2f9c6fd21`正常继承PR #731的cc9，以9个文件把对应source pair更新到Core ae04、Worker `04d3f3a2fc4a75f791ca0a00cb00e82f284d83e2845d7e57cc87488113fca598`、SUPPORT `01e99198e7729eb03424235f26ec33f05a0b67341f280a6750fcffe55abb5ab8`。12项源码检查和146项相关单元测试通过，实际默认发现tuple及生成器一致；9个postimage、完整tree、唯一父提交与原件包均独立复核。一次`-I`直接脚本导入在测试收集前失败，随后用原CI的unittest discovery命令运行，原前置失败保留。

这是e202/ae04的源码配对结果：`production_activated=false`，没有执行现网安装或授予完整Rust/Core native/新平台资格。后续efc集成需生成自己的source pair和结果；e202证据保留原身份。PR #735独立于采用Core a330067的PR #729，不能混用两条开发线的Worker与qualification记录。

已有machine plan可以显式选择block/function布局、部分instruction forms、受限SSA寄存器映射和alignment；backend校验并实现这些选择，不进行盈利性搜索。它不是任意寄存器/裸字节接口，也不能从“选择有效”推出“更快”。[结构优化验证](HIA_V89_COMPOSITIONAL_OPTIMIZATION.md)已经支持保持完整接口、CFG及资源/call骨架的scalar重写：部分profile允许循环以及递归的有限执行前缀关系。这与任意CFG变换、终止证明、全后端语义保持和全程序全局最优是不同能力，不能将当前工作描述为只有常量折叠，也不能声称通用全局优化已经闭合。

## 4. 安全与验证

精确main的[formal run](https://github.com/TrillionniumFoundation/Hepta/actions/runs/51566820902)成功，[原始job](https://github.com/TrillionniumFoundation/Hepta/actions/runs/51566820902/job/159375402916)包含kernel replay、final-byte负控和多个有限profile。Safe Core的supplied-artifact入口validate_safe_core_artifact独立解释Core/object/final ELF，不调用emitter；build_safe_core仍调用producer，validate_safe_core_image仍包含重发射确认，不能将所有入口等同于独立artifact验证。独立验证中，caller非空查询须SAT，内存、SysV、终止、return/abort/memory一致性违反查询须UNSAT；UNKNOWN、timeout、缺solver、身份变化均拒绝。

普通profile限单函数、16 blocks、64 operations、至多一个borrowed range；scalar-call另限2–4无环函数。checker、Z3、loader、FFI、调用方有效内存、硬件和顺序执行仍在假设内，全语言、任意递归/并发和侧信道未获证明。

本次新增u32 source calls的fresh proof→sealed file→实际入口→完整live RX bytes接口。11个新控制与相邻回归共44项通过；加入source inventory和现有u32 normalization测试后，集成门禁54/54通过（5.804秒、零跳过）。新测试包含80次实际调用、溢出/高位、UNKNOWN、错误入口/descriptor等负控。旧u8/default边界不变，不自动激活Worker；新文档、测试已纳入发布manifest、formal workflow和selfhost source closure；5项安装资源source checks全部通过。

[Rust Reference](https://doc.rust-lang.org/reference/behavior-considered-undefined.html)同样区分safe/unsafe与FFI责任。有限HIA功能/最终字节证明可强于普通类型级内存安全，但不推出全语言全面超过Rust。直接后端也须证明语义保持，可参照[CompCert边界](https://compcert.org/man/manual001.html)。

## 5. 当前 main 的性能实测

硬件AMD Ryzen AI MAX+395，Rust1.99.1/LLVM23.1.1，GCC15.2.0。复用原leaf-affine harness，只改expected HEAD到冻结main；O3、LTO、基线x86-64 target、31轮交错、每轮每变体200万调用和warmup不变。u8语义为(3*x+1) mod256，计时前穷举256输入；六种HIA输出均重做独立最终字节证明和sealed/live观察。独立复核248行结果、8种median及309个源文件前后不变。

| 输出 | median ns/call | 配对耗时/C++ | 配对耗时/Rust |
| --- | ---: | ---: | ---: |
| HIA canonical add | 2.905652 | 2.012804 | 2.012087 |
| HIA canonical multiply | 2.703642 | 1.872809 | 1.869744 |
| HIA explicit plan v3 | 2.696737 | 1.868409 | 1.869065 |
| HIA explicit plan v4 | 2.687437 | 1.862403 | 1.861779 |
| HIA scalar leaf v1 | 1.443121 | 1.000142 | 0.999355 |
| HIA scalar leaf v2 | 1.444391 | 1.000767 | 1.000027 |
| Rust O3+LTO | 1.443861 | 1.000232 | 1.000000 |
| C++ O3+LTO | 1.443526 | 1.000000 | 0.999768 |

比值越小越快。leaf结果和置信区间表示本例基本持平；通用输出明显更慢。leaf是显式独立producer API，不是默认MCP自动选择的实现。本例不能排名所有程序，但否定当前已有“全面超越”的证据。

[公开数值](evidence/hia-system-audit-20261225/performance.json)、[248行原CSV](evidence/hia-system-audit-20261225/measurements.csv)保留。完整原包405,356字节、60个顶层manifest文件均回读校验，SHA256为ca61a991a442f7c7125a4d2ce057f139149a76ce1b93cbaa054a2d3e622809c2。

本例仅scalar ABI microbenchmark，CPU共用、频率未锁定，不计搜索/构建/证明/部署成本；HIA额外检查完整RAX，C/Rust narrow ABI只要求低位结果。NDU应比较预期调用数N乘单次节省Δt与所有一次性成本及风险，未知成本不能当零。

## 6. 跨平台与手机

| 平台 | 已有进展 | 未闭合 |
| --- | --- | --- |
| Portable Core | 独立语义和资源契约 | 完整nominal/resource及目标差异契约 |
| Linux x86-64 | 直接ELF、装载/调用、自举、普通Worker | 完整native服务与当前产品资格 |
| Linux ARM64 | 精确main直接ELF/resource/ABI CI lane成功 | 完整普通Agent/Runtime组合及目标域 |
| macOS ARM64 | 本轮Apple M5实机scalar通过11程序/868cases；Mach-O链接/装载 | 当前完整Rust/MCP/Worker；取消的CI不算通过 |
| Android ARM64 | 本轮Android 16实机scalar通过11程序/868cases；ELF/PIE与ADB adapter | 资源ABI、服务/应用交付、后台生命周期 |
| Windows | Runtime Platform仅Linux/Macos | PE/COFF、Win64 ABI、loader、系统效果与实机验证 |
| iOS / iPhone | 低层Mach-O writer有iOS metadata | 公开scalar target与CLI拒绝arm64-apple-ios16；应用交付、平台准入及实机资格未建立 |

合理目标是一套portable source为不同target生成不同机器码；同一x86 ELF不会直接通用于ARM、Mach-O、PE及Android sandbox。能连接设备或生成对象，不等于完整原生交付。

[本轮Android原生验证](evidence/hia-system-audit-20261225/android_arm64.json)在Motorola XT2551-3、Android 16/API36、arm64-v8a上完成。使用冻结main的4,456个tracked files，前后identity不变；原240秒预算内外保持，实际1.917443302秒，11个程序、868cases、24个C mapping parser controls（含正负控）全部通过。一次请求、一次设备原生调用，实际x0/x18/x19–x29/SP及完整HIA函数RX private/nonwritable映射和字节在调用前后符合预期，设备临时产物清理确认。对象producer仍hosted Python；此次不是完整backend自举、JNI/Bionic应用交付、FP/SIMD ABI或全release资格，也不是性能benchmark。

[本轮macOS原生验证](evidence/hia-system-audit-20261225/macos_arm64.json)在Apple M5 / Darwin ARM64上，以同一4,456文件完整source identity和同一fixture bundle完成11个程序、868cases。原180秒预算内用时3.772658625秒，实际x0/x18/x19–x29/SP、Mach-O对象到linked image再到完整live function bytes在调用前后符合预期。Mach VM观察包含read/execute/nonwritable、basic_shared=false和VM_INHERIT_COPY；这不等同Linux proc-maps private，不证明物理页独占或整个ABI。初始GitHub取源超时单独记为网络失败，随后复用现有LAN SSH取得并校验精确源。平台执行仍使用hosted Python object producer，没有因此取得完整MCP/Worker或安装恢复资格。

精确main的[平台run](https://github.com/TrillionniumFoundation/Hepta/actions/runs/51566820759)整体为failure：全部4个job中3个Linux成功、Mac取消且无执行步骤；没有可归因的代码failure step。日志不可用，取消细因未知。本轮Mac实机结果单独记录，不改写该CI历史状态。

Runtime [PR729](https://github.com/TrillionniumFoundation/hepta-runtime/pull/729)的8dadd4d…/Core a330067…仍为draft，正文记录Core native步骤86失败。部分Ubuntu lanes成功，整体仍含queued/in_progress/cancelled/skipped。有限macOS scalar mode和Android static adapter不能推出全语言平台支持。新增设备实验须按对应source/profile单独记录。

## 7. Runtime本次修复

已发布 [PR #731](https://github.com/TrillionniumFoundation/hepta-runtime/pull/731)，提交 [cc9ce55](https://github.com/TrillionniumFoundation/hepta-runtime/commit/cc9ce55ad9d98589e64bc322c84516c7957658b7)，正常继承冻结Runtime main。这是可审查的修复分支，不表示已部署或完整release获得资格。

**公开观测身份导致CI失败。** main的Rust job在3010 tests通过后，check-mapping因stdout identity mismatch失败，hygiene同样失败。五份已脱敏observation改变路径字符串，却仍按原stdout摘要校验。

新增显式public projection：保留七个原摘要，公开表示使用独立摘要，声明原stdout/job/脱敏关系/当前环境未重验。原schema和operation qualification consumer不放宽。普通映射恢复通过；严格parity仍exit3，229 OPEN/0 QUALIFIED。

**当前声明遗漏。** 这里统计整个Runtime MCP server声明，不限于12个hia_工具。历史136/39/97是frozen registration输入，当前server.rs实际138/39/99，hia_slot_status和process_retire_unobserved均未source registered。修复保留全部历史字段，新增当前源码投影，默认门禁拒绝缺失、漂移和伪造资格。39是source registration，不是生产替代资格；strict source-complete仍exit2。

本地83项相关Python tests通过：33 ledger、16 coverage、7 CI contract、4 source pair、23 catalog。历史compact registry通过，独立审查重跑严格拒绝门槛。本次未修改Rust行为代码，也未凭源级测试宣称完整release通过。

### 精确cc9的完整本机Runtime门禁

同一`cc9ce55ad9d98589e64bc322c84516c7957658b7`已经在现有Linux x86-64主机完成原Runtime CI的20个非安装run块，保留原顺序、命令和Rust/Cargo 1.95.0、nextest 0.9.137。23个run块中的另3个安装前置单独记录；这不是GitHub Ubuntu24.04 runner结果。

all-features为3,010通过/46跳过，no-default-features为2,965通过/34跳过，均零失败；两种feature集合重叠，不相加为不同测试数。fmt、两种check/clippy、mapping/control-plane、release构建与原release检查也全部通过。22份源码边界记录各绑定11,318个tracked files；从原准备起点到原durable终态为5,347.678956082秒，包含前两次环境失败和既有安装缓存清理，仍在9,000秒预算内。

独立复核159份原件加归档清单、47项绑定、原命令/日志与release字节身份。原包SHA-256为`4d3ac3e7f6bba25e32d15e451450f75dc2920633bf950118c02d3c412a80c805`，独审SHA-256为`d062b5dc1e6cdf3ef00aa650f9167f96d25e6e7feee22e8071cca1d2399f2f36`。release验证限于JS静态分析worker取消/回收/同owner恢复、parser/syscall-denial与ZIP结构，以及stderr满时仍返回audit-refusal错误响应。它不证明JS执行、签名验证、一般成功dispatch或whole-release资格，也不替代后续Core/source-pair/现网部署门禁。[PR #731](https://github.com/TrillionniumFoundation/hepta-runtime/pull/731)已同步上述终态。

## 8. 下一步与验收出口

| 优先级 | 工作 | 完成条件 |
| --- | --- | --- |
| P0 | 统一release source pair | 保留main独有提交正常集成，冻结Core/Runtime/Worker/catalog tuple |
| P0 | cold/native owners | 冻结main、881a51b及ae04d583的Linux x86-64实机cold已通过；后续efc集成树须用自己的完整原native门禁和cold结果，保留云端时限差异 |
| P0 | CI及MCP/Worker | 旧现网有限MCP执行已实测；统一source pair仍须通过原门禁、默认/显式profile、重启、未知结果和回滚 |
| P0 | 安装发现同步 | live身份对应声明tuple，v9/12 tools可发现，旧请求可恢复 |
| P1 | 完整native ownership | 99未注册及已注册未qualified路线逐项验证行为/effects/存储/进程职责 |
| P1 | 分平台交付 | ABI、最终链接、加载、执行、安装、升级、回滚和真实设备验证 |
| P1 | 证明域扩展 | borrowed calls、循环/递归、nominal/module/resource组合及实现对应 |
| P1 | 性能/NDU | 多workload、多设备、同语义强基线、完整成本与holdout |
| P2 | 语法增量 | canonical Core稳定；统一imports/exports、签名/effects/returned loans、target ABI、source maps、版本协商 |

a330067相对冻结main领先106个提交、落后4个提交，形成分叉；9bf9b57 import是另一开发线。多分支单项成功不组成一个已测产品；集成后重验同一个source pair，不能用候选树覆盖main制造统一状态。

语法升级优先可发现、确定展开、可诊断、可追踪。owner/borrow/move/drop可有有限便利语法，但展开为明确Core/effects。寄存器、栈、alignment、ABI和instruction forms放在独立machine plan；上下文选择候选，不改变语义。

本次完成实际审计、源码验证、现网观察、当前main性能对照与修复。完整产品、现网升级、跨平台及其余owners仍按上述出口验收，局部通过不表示所有blocker闭合。
