# HIA 主线语言、工具链与 Agent 闭环审计

日期：2026-12-14，America/New_York。具体来源、验证结果与开放项见 [结构化记录](HIA_LANGUAGE_REVIEW_20261214.json)。

## 结论

HIA 已有独立语法、类型和资源规则、直接机器码后端，以及真实的限定编译器自举。准确定位是**带类型的抽象汇编语言**。当前证据不支持整套 Core／服务已经完全 HIA 自闭环、绝对安全、性能全面超过 Rust/C++ 或完整应用已经兼容所有桌面与手机。

| 用户目标 | 当前结论 | 边界 |
| --- | --- | --- |
| 独立语言、直接机器码 | 已有真实实现 | 一条 HIA 操作不一定对应一条 CPU 指令 |
| HIA 编写自己的编译器 | 限定子集已成立 | 全语言 checker、全部后端、Worker 和持久化仍有宿主部分 |
| Agent 发现并使用 HIA | 已有十一工具和版本化资源 | 配置、目标、证明与执行 profile 必须匹配 |
| 上下文 AI 优化 | 有显式 Core／machine-plan 入口 | 提案不构成正确性或性能证明 |
| NDU 改善宏观行为 | 有有限计划建议器 | 尚未建立扣除全部成本后的真实任务净收益 |
| 比普通类型检查更强的指定性质 | 有可行且部分实现的路径 | 不是整语言安全排序，更不是绝对安全 |
| 一套源程序跨局域网设备 | 共同子集已有历史证据 | 完整 ABI、OS、应用生命周期、GPU/NPU 未闭合 |

## 1. 范围与版本身份

| 仓库 | 固定 main 提交 | Git tree |
| --- | --- | --- |
| Hepta | `167e21a84ee86a46d62b0c9ec600eb25cfb42e14` | `7d5482be3f88d3e6d92f9a803940d1022ff9b937` |
| hepta-runtime | `70ff5927b1605cef632ea5c15c2bd6847a2d4886` | `4b1f8793faf5daca5f786f6c40ea04c86e903064` |

Hepta 全树有 3,339 个跟踪文件，包括 202 个 `.hepta`、1,344 个 Python、49 个 Rust、8 个 Lean 文件；生产包有 241 个 Python 模块。全量 Python AST 解析无语法失败。Runtime 全树有 9,750 个文件。清单包括测试、生成器、历史证据和研究资料，不能据此计算重写百分比。

本轮采用全树清单、关键生产调用链深读、契约／配置核对、针对性运行、原始 CI 核查和历史数据复算；不声称逐行形式化证明全仓，也没有运行全部设备上的全部测试。

另行看到的本地 Hepta `da8e79b`／Runtime `1a5782c` R2 开发线并非上述 main。其 v2-preview、v9 bridge、8,576 操作上限、12 工具和 typed ELF 实验 checker 不计入主线交付。源码实现、历史执行、当前部署和 release qualification 必须分别标识。

## 2. 语言独立性与直接机器码

实际链路：`hia_agent_assembly.py` 解析显式 `hia-asm.v1`，`hia_program.py` 检查 Primitive Core v1–v8／composite 的类型、SSA/CFG、效果、所有权和借用，`hia_program_native.py` 执行 lowering，`hia_machine_x64.py` 编码指令，`hia_machine_elf.py` 写出 ELF。

这不是把 HIA 转成 C/Rust 源码。部分实现采用 Python，不影响源语言的独立性，但也不能由此宣称全量自举。HIA 的 checked arithmetic、buffer、call、return 需要 ABI 布置、检查、fixup 和 trap；即使没有盈利性优化搜索，也仍有需要验证的翻译过程。

普通 x64 object 路径不需要 LLVM、外部汇编器或 C/Rust 编译器。shared 路径可以调用 GNU ld/C linker driver。仓库保留显式 `hia_program_llvm.py` 研究／参考路线，公共 Agent 默认后端没有因此启用隐式 LLVM fallback。

## 3. 自举与实际容量

`examples/hia_bootstrap/selfhost.hepta` 包含 scanner、parser、有限语义／控制流检查、x64 emitter 和 relocation writer。完整自身源码是普通编译输入：宿主 seed 产生 B0，真实 native 编译器产生 B1/B2/B3；修改源码后另行检查 M1/M2/M3。

这不是命中源码哈希后返回预置机器码。不过，固定点只证明再现性和源码变化的因果关系，不能单独证明编译器无错，也不能排除 seed 与后继共同继承的错误。

本轮重新解析主线源码：

| 组件 | 函数 | 基本块 | 操作 | 操作上限 | 余量 |
| --- | ---: | ---: | ---: | ---: | ---: |
| classic selfhost | 125 | 1,475 | 8,190 | 8,192 | **2** |
| keyword semantic component | 125 | 1,466 | 7,791 | 8,192 | 401 |

函数上限 128、基本块上限 1,536 未改变。profile 为 `selfhost-core-linux-x86_64-v93-owned-buffer-exec`。旧 CURRENT 中 8,136／56 的数值属于旧源码。keyword 方案把表初始化、语义编译器和 packer 分为三个 HIA image，可以缓解单 image 容量，但仍是显式候选，函数上限也仍存在。

已有 HIA native ELF linker、source-bundle builder 和 bounded typed modules；模块范围仍排除部分 capability、borrow、effectful call、递归、循环依赖、signed 和多返回值组合。因此“已有模块／linker”不足以推出任意完整后端的模块化闭环。

完整目标需逐项覆盖 parser、checker、各 target lowerer、encoder、linker、CLI、Agent 协议、持久化、恢复和发布。公共 admission、manifest 选择、文件／进程 custody、Python Worker、SQLite、Rust MCP/SSH 仍承担真实工作。宿主 seed 可以作为明示 bootstrap TCB 保留；日常重建与运行是否依赖它，必须单独验收。

## 4. Agent 接入和上下文优化

主线 Hepta 与 Runtime catalog 字节一致，SHA256 为 `ecbaecaa9cf622ce7a0c3513a8da9861998176f55c9c45a6bb82b7ff9c22cf29`。工具为 `hia_describe`、`hia_artifact`、`hia_read`、`hia_context`、`hia_inspect`、`hia_candidate`、`hia_verify`、`hia_emit`、`hia_evaluate`、`hia_adopt`、`hia_rollback`。未配置 worker 时不广告这些工具。

Agent 应先读 manifest、schema、opcode、示例、目标和 proof scope，再提出 Core 与显式 machine plan。Core checker 检查语言规则，plan checker 检查寄存器／布局，确定性后端产生字节，独立 verifier 检查实际字节，设备测量决定收益，预算／journal／slot／lease 决定采用和恢复。

模型不必预训练过 HIA，但需要准确、紧凑、可发现的规范和机器可读诊断。已有一次历史 fresh-context 小任务成功记录；它不证明任何模型、任务和平台都能可靠学会。

machine-plan v2–v4 已支持显式 block/function order、有限 scalar register assignment、immediate、alignment 和 branch/cmov。后端不搜索收益最好的计划。默认 lowerer 仍大量使用 canonical stack slots，不能把 AI native 当成已有成熟全局寄存器分配、SIMD、循环优化或不再需要 lowering 的证据。

广义 source-to-source optimization 与 admission 的范围也不同：`hia_routes.py` 明确保留部分 v1–v7 优化验证边界，不能把能接受 v8 Core 等同于任何 v8 改写都已获得等价性证明。

## 5. NDU 的合理位置

当前 caller-side macro planner 接收最多 16 个调用方计划、每计划最多 16 个动作，只返回建议。它不是 `hia_emit` 内部的隐式优化器，也不是默认自主运行的 MCP NDU 控制器。结果不授予执行权限，未证明 learned macro dynamics、recursive utility 或经济净收益。

NDU 适合决定先分析哪里、尝试哪些算法／布局、分配多少验证和测量预算、何时复用产物、在哪台设备执行、何时停止或回退。它引起的语义修改仍需相同 checker。

若完整候选成本表已知，普通精确 argmin 已给出同表最小值；NDU 的价值空间在未知成本、部分观测、搜索开销、跨任务复用和信息获取，不能声称击败同表的精确最小值。

下一轮应冻结任务集、模型、工具、预算、停止规则和普通控制，记录成功率、总延迟、tokens、搜索／编译／证明／传输／恢复开销和下游收益。现有 comparison assessor 因原始输入证据未被完整认证仍给出 HOLD。调用成功、synthetic savings 或选出不同计划都不等于真实宏观净收益。

## 6. 形式化安全与 Rust 比较

现有三层证据是 Core admission、7 个 Lean 抽象模型的 114 theorem 清单，以及有限 profile 的 supplied-byte translation validation。admission predicate、测试和 receipt hash 都不是 checker implementation soundness 定理。

x64 Safe Core 的典型范围是一函数、最多 16 块／64 操作、无环 CFG、最多一个 borrowed range。检查包括 caller contract、内存边界、部分 SysV ABI、有限模型终止，以及 Core 与实际最终机器码的 return／abort／caller memory 效果。ARM64 object proof 更窄，主要是一块 unsigned scalar 与对象字节，不覆盖全部链接、加载、权限和应用。

proof contract 明示依赖 Python checker、decoder、ISA/loader 模型、Z3、外部指针有效性、OS 与硬件等假设，未证明完整 checker、ISA、并发、side channels 或所有 HIA 程序。

可交付命题应是：在明确 profile、规格和前提下，被 checker 接受的实际机器码满足指定性质。这可以强于只做普通 Rust 类型／借用检查所证明的功能性质，但不能推出整个 HIA 比整个 Rust 更安全。Rust unsafe/FFI 有边界，Verus 等工具还能证明附加规格；公平比较需固定同一性质、前提、信任基础和执行对象。

静态证明本身可以不增加运行开销；尚不能证明可消除的动态检查与系统边界仍需保留。去掉传统优化器可减少部分可信代码，不会自动消除 assembler、verifier、linker、loader 或硬件风险。下一步应证明小型生产 checker 的 soundness，并连接 exact Core/object/final/loaded bytes，再逐步扩展循环、调用、借用组合和并发。

## 7. 性能证据

本轮复算历史 `c9f3ca8` 的 248 行原始 CSV：31 轮 × 8 臂，每臂 2,000,000 次调用，同轮结果一致。

| 路径 | median ns/call | 相对 GCC 的配对中位比 |
| --- | ---: | ---: |
| HIA canonical add | 3.0147195 | 2.011323 |
| HIA canonical mul | 2.8383445 | 1.870396 |
| HIA leaf v1 | 1.5198780 | 1.000292 |
| HIA leaf v2 | 1.5213605 | 0.999805 |
| Rust O3/LTO | 1.5192320 | 0.998339 |
| GCC O3/LTO | 1.5221625 | 1.000000 |

这是极小的 `u8 affine(x)=(3*x+1) mod 256` ABI workload。叶路径接近对照，canonical 更慢，配对区间跨过 1；频率和 co-tenancy 未完全控制。它不是本轮当前源码的新 benchmark，也未计入 AI 搜索等完整成本。

“所有程序严格超过 C++/Rust”不是合理普遍目标：对照可以调用同一最优机器码，至少存在打平情形。实际验收应固定设备、任务、输入、编译参数、语义和统计方法，比较吞吐、尾延迟、内存、能耗、代码体积和完整优化成本。

## 8. 跨平台

| 平台 | 主线实现 | 边界 |
| --- | --- | --- |
| Linux x86-64 | direct machine/ELF、限定 HIA selfhost 与 execution lifecycle | 全服务、持久化和全部语义仍有宿主 owner |
| Linux AArch64 | primitive v1–v8 直接对象后端 | Python-hosted、object-only，不是 ARM-hosted 全量自举 |
| macOS arm64 | direct Mach-O scalar object，可显式选作 Agent producer | 窄 unsigned scalar，非默认，无完整应用生命周期 |
| Android arm64 | direct ELF scalar object，可显式选作 Agent producer | Bionic/JNI、权限、App lifecycle、GPU/NPU 未闭合 |
| Windows | 有 COFF／进程辅助代码 | 未建立完整 HIA Windows 直接后端发行 |
| RISC-V | 显式 LLVM RV64GC/LP64D 研究路线 | 不属于自主直接后端与默认 Agent 交付 |

部分 HIA-owned ARM64 编码／包装组件运行在 x64 上生成 ARM 对象，不等于 ARM 自举。历史 `89028d51` 对 Linux x64、Mac arm64、Android arm64 各记录 11 个相同 Core 程序、868 次调用，仅属于该历史源和窄子集。

局域网互联只解决通信。一套 Core 生成多份目标机器码可行，完整应用还需要 OS/runtime adapter、ABI、安装和恢复验证；不能承诺同一原生二进制跨所有 ISA/OS。

## 9. 本轮修复与验证

实际修改四组问题：

1. 普通 CLI 按显式 HIA header 接受汇编文本，与文档及已有 parser 一致；不按后缀猜测，不以解析失败触发回退。
2. selfhost builder 与 Agent receipt checker 一致保留显式 exports 顺序；隐式默认仍排序。独立 review 发现并修复了只改 builder 时的上层不一致。
3. manifest 不再给 delivery-only profile 宣告 slot/lease consumer；实际 execution profile 的权限不变。
4. JSON 对象键经过完整词法检查且不含转义时直接取内部文本，避免再次通用解码；转义键、重复键、Unicode 和资源检查保持原约定。

最终统一源码的 **72 项整合回归全部通过、零 skip**，包含真实 native 对象和 Agent 发射、重启后的 retained receipt／encoding。1,139 个被检查的源／契约文件在运行前后哈希一致。编译器通过明确 development fixture 使用，不冒充完整 cold qualification。

其他验证：既有 JSON preflight native 模块 15 项通过；Safe Core 正例 7 项通过，五条保存的 SMT 查询独立重放为 `sat, unsat, unsat, unsat, unsat`。形式化 inventory 7 项、ARM 对象相关 36 项通过；未在本机运行 Lean kernel 或 ARM 真机。部分集合重叠，不累加宣传为独立测试总数。

原 main 在本机 CPython 3.12.16 的 cold **180.599 秒超时**，38 阶段封存 6 个。修改后 candidate cold **180.852 秒超时**，封存 32 个、6 个未完成。两次源码与导出保持不变，清理完整；均为 FAIL。运行条件未配对控制，阶段数变化不能直接当作受控加速估计。

已观察到 B1=B2=B3，修改链 M1≠M2=M3；文件存在不替代未完成的资格检查。主要耗时在 reference／qualification，六代 native 编译约 10.23 秒。signed reference 的完整 payload 哈希一致，未启用 profiler 的单次新观察为 18.736 秒，原观察为 26.570 秒；不能把全部差异归因于一处优化。

本机完整 native CLI source gate 的三项中两项通过，一项因 CPython 3.12.16 不在明确资格名单而拒绝。没有扩充名单或 mock 版本。原 Runtime [run 49418260662](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49418260662) 配对 Hepta `dafd797f`，cold 完成 36/38 phase 后超时；MCP integration 在 cold admission 处 HOLD，没有 transport session，不能归因为已经观察到的 MCP 通信／lease 错误。

本轮尝试读取已配置 runtime 的 effective config、host list 和 HIA manifest，均返回 MCP internal error；因此没有取得当前部署身份，也未做生产激活。仓库实现证据与在线部署状态保持分开。

### 首次推送后的官方 CI 观察

首次修复已推送为 `132648a7f44d5acc77a978b6ed29154b17c9b925`，对应 [draft PR #1310](https://github.com/TrillionniumFoundation/Hepta/pull/1310)。原主线 `167e21a` 的 [Core run 49284797537](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49284797537) 与 [formal run 49284797471](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49284797471) 已完整成功，不能把本机一次超时写成主线没有任何成功资格记录。

首个候选的 push source job 已全部成功，其中主要 source/reference 单元测试组为 662 项；[formal run 49453932211](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49453932211) 也已成功，实际执行了 114 条抽象模型定理的 Lean kernel replay、原有 mutation gates、限定最终字节／ARM 对象验证及 loaded-byte binding。它不扩大这些模型、验证器和测试的原有证明范围。

同一首个候选 tree `2e09feed66a00a5da0cbdd24323fbfff78afa61e` 的 [push run 49453932164](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49453932164) 冷启动步骤通过；[PR 原 run 49454013596](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49454013596) 的冷启动则在 **180.163 秒**失败。PR 实际 merge checkout 与 head 的 tree 相同，其 1,139 项源码／契约哈希也与本机 candidate 完全一致。官方 CPython 是 **3.14.10**，因此这次不是本机 patch-version 未在资格名单的问题。

原 artifact 进一步显示：**38 个 phase 子进程均返回 0，38 份 phase 报告均 PASS，报告内 5,068/5,068 项检查为真；但只完成 37/38 个 phase 的证据封存，最终 aggregate 不存在。**最后的 `explicit-traps-modified` 在相对 qualification 开始 179.8916 秒退出，距离 owner 开始清理仅约 **43.93 毫秒**；其 600 个原始文件仍在，尚无封存完成标记。相邻同类阶段退出后的封存耗时约 271.9 毫秒。证据可定位到最后 phase 执行后、封存／汇总完成前这一段，不能声称已知终止瞬间的具体指令。

因此该 PR 原运行仍是 FAIL。phase 检查计数不替代完整资格，push 的成功步骤也不抹去 PR 失败。原始 ZIP SHA256 为 `bf18e53b4d1fda9448bcea2aebdd806e6c6f38d4b5cfbe0abc43f79e0ae141a6`；完整诊断和阶段时序保存在结构化记录中。后续优化应减少实际重复工作并建立时间余量，保留原门限、用例、worker 数、source binding 和证据封存要求。

### 后续修复与统一源码复测

后续又完成两处有界优化：assembly attributes 每次仍先做原 2,048 nodes／16 depth 严格预检，仅在两个 native selector 均未选择、没有 Core binding、UTF-8 输入不超过 16 KiB 时省略第二次较宽预算的重复扫描；所有 native owner、较大输入及原有错误 cause 链保留原路径。reference fixture 复制独立的指令／输出容器，一次生成重命名参数，任意嵌套属性仍完整深复制。独立复核未发现语义、错误顺序、owner 路由或新增可变别名阻塞项。后者依赖当前 parser 的封闭输出形状，今后增加可变字段需重新审查。

统一冻结源码下 **99/99 项回归通过，0 skip**，unittest 耗时 111.841 秒，外层 wall 112.565 秒；1,139 项源码／契约哈希前后完全一致。它包括初始整合范围、七项属性等价／owner 测试，以及完整 fixture 与 signed/scalar-casts 参考检查。两份完整 reference payload 仍匹配原既定 SHA。契约 SHA256 为 `3bc872d98bd27afa1dc760b2267a6bebb8066fa81116bc0c5264080d8f62e8a0`。这里使用明确 development compiler fixture，不能代替严格 cold admission。

随后新的本机原预算 cold **仍为 FAIL**：outer elapsed **181.939 秒**，owner 为 `QUALIFICATION_TIMEOUT`，仅封存 **9/38** 个阶段；源码／导出未改变，清理完整，耗时约 279.2 毫秒。该轮期间观察到 workspace 磁盘余量下降，并把旧轮证据原样移到临时空间以释放容量；没有形成受控配对实验。阶段数变化既不能证明提速，也不足以单独判定代码性能回退或断言是宿主争用。资格超时仍然开放，后续需看固定源码在官方受支持环境中的完整结果。

## 10. 下一步与语法升级

| 优先级 | 工作 | 完成条件 |
| --- | --- | --- |
| P0 | 当前共同源码发布资格 | 原 source/native/formal、真实 MCP/SSH、安装恢复在一个固定 source pair 完整通过 |
| P0 | 自举容量模块化 | 全语义、首错顺序与资源规则不变；普通 CLI／Agent 使用同一合格模块编译器 |
| P1 | 后端所需模块语义 | effects、borrows、返回 loan、多返回值和跨模块 ABI 有独立检查与实际调用 |
| P1 | 关闭宿主 owner | replacement 通过原 caller、持久化、恢复、回滚后才退役旧 owner |
| P1 | checker soundness | 小型生产 checker 定理绑定实际 final/loaded bytes，明示外部前提 |
| P1 | Agent 冷启动／修复任务集 | 多任务、多目标、固定预算成功率、成本和失败分类可复算 |
| P2 | NDU 净收益 | 同预算普通控制、完整成本账和真实下游任务支持可重复收益 |
| P2 | 完整平台发行 | 各 ISA/OS 独立通过编译、链接、加载、调用、安装、恢复；GPU/NPU 单列 |

语法应分层升级：Core 语义稳定；有版本标识的 authoring 层增加可逆简写、source span、模块导入、明确 target/effect 声明。每项简写降低到同一个 Core，并有 roundtrip、诊断和真实产物等价测试。当前 `v:u32 = const() {"value":7}` 可研究简写，但不能让糖衣隐藏整数溢出、借用生命周期、capability、目标特性或 ABI。

## 主要依据

生产实现：`hepta/hia_agent_assembly.py`、`hia_program.py`、`hia_program_native.py`、`hia_machine_x64.py`、`hia_program_selfhost.py`、`hia_compiler_producer.py`、`hia_agent_service.py`、`hia_agent_macro_policy.py`、`hia_routes.py`、`hia_safe_core.py`、`hia_arm64_object_validation.py`。

契约：`docs/HIA_SELFHOST_CORE_SUPPORT.json`、`HIA_SELFHOST_KEYWORD_MODULES_V1.md`、`HIA_NATIVE_SOURCE_BUILD.md`、`HIA_AGENT_MACHINE_PLANS.md`、`HIA_SAFE_CORE_MACHINE_VALIDATION.md`、`HIA_ARM64_SUPPLIED_OBJECT_VALIDATION.md`、`formal/README.md`。

历史原始数据：`docs/evidence/hia-audit-20261211/leaf-affine/measurements.csv`，源 `c9f3ca809e96df6832f797cce9139e970fd787dc`；`docs/audit/evidence/final-89028d51/PLATFORM_SUMMARY.json`，源 `89028d51093ad1f2aa4010bda62d7ae2c4285cb6`。

外部 primary sources：[CompCert 语义保持范围](https://compcert.org/man/manual001.html)、[Rust Reference 的 UB 边界](https://doc.rust-lang.org/reference/behavior-considered-undefined.html)、[Verus 的规格与内存安全](https://verus-lang.github.io/verus/guide/memory-safety.html)。
