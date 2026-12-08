# 当前形式化验证的实证范围与开放条件

审计日期：2026-12-08。本文整理已完成的 F 验证和当前 S3 契约，不是新的形式化执行。

### 3.1 已经实际验证的是什么

截至本次增补，最新已经完整执行并独立读核的正式 formal 身份仍是 **F e7b6c509119027c7d52e5535572a7960104dd9ae**。其原 900 秒 formal 域在 218.88991682697088 秒内完成：实际 Lean 4.19.0 kernel 重放七个模型、检查 114 条 inventory theorem 的公理依赖，并执行原变异负控；另有 **100 个唯一 unittest 方法全部通过、零跳过**，以及本次新跑的 cold 和由该次 cold 生成的 native decoder/CNF。安装前置适配已经明示：没有运行 apt，使用原 installer 支持的 --archive 接口和锁定官方归档，实际 Python 3.14.4 对应工作流要求 3.14。[F formal 完整说明](formal-exact-F-public-v1.md)、[全部声明和绑定](formal-exact-F-public-v1.json)。

七个模型是 HiaSelectedCore、HiaRegisterSafety、HiaCapabilityRenaming、HiaCapabilityLifecycle、HiaCapabilityBorrow、HiaInitializationPrefix、HiaNduBudgetErasure。正例未含 sorryAx，实际允许公理并集为 propext、Quot.sound、Classical.choice；不能把“已检查公理依赖”写成“没有任何公理、工具链或 host 信任前提”。

| 已执行 owner | 实际证明或验证对象 | 实际保留的边界 |
| --- | --- | --- |
| Inventory | 七个抽象模型、114 条 theorem；capability kind 变异由 kernel 拒绝 | 明确没有证明整个语言、ISA/ELF/ABI 实现对应或生产 checker 的健全性 |
| Selected formal | 两条定理；导入的两参数 u32 直线程序对全部输入满足其独立数学语义；两项变异拒绝 | Python exporter→实际 HIA 的对应是重执行与哈希绑定，未由 Lean 证明；内存、借用、循环、FFI、并发不在这一定理中；可选 native 分支本次未执行 |
| Register safety | 14 条定理；所选寄存器数学机的定义良好读取、总执行、逻辑寄存器增长与指定 dead-literal 重写；三项变异拒绝、272 个 VM 对照一致 | 不证明堆/进程内存上限、后端机器码、资源生命周期、并发或取消；删操作还会改变 tick 计数，因此没有预算停止行为等价的全称结论 |
| Initialization prefix | 16 条定理；Nat 地址数学内存上的连续初始化前缀；错误起点/步长/提前退出声明拒绝 | 实际 CFG 调度、allocation identity、无提前读取/逃逸、完成出口支配仍需另证；分配失败、NULL、释放、有限机器整数和 native 边界不是这组定理的内容 |
| Loaded SafeCore | 三个实际映射案例；调用前后精确映射字节与 sealed file 字节一致；64+262+65＝391 次有限 native 调用 | 只有声明 profile 内的模型义务完成；实际调用不是全输入结论的证明来源，也不证明完整 x86 硬件语义 |

114、2、14、16 的 theorem 域有重叠，不能相加；100 个 unittest、272 个 VM 对照、391 次 native 调用也分别属于不同计数域。HiaNduBudgetErasure 模型的通过没有建立真实 agent 任务的质量、成本或净收益。loaded 的 scalar_add/read_byte 记录了 HIA word projection 与 native CNF checker 前提，guarded_update 仍保留其独立 Python Core/x86/ELF 模型和 Z3 前提，应按每份实际 checker record 报告。

### 3.2 当前 SafeCore 的强保证是有明确条件的全输入模型验证

当前 S3 的 SafeCore 契约仍明确区分“独立模型下的所有输入”与“完整硬件 ISA/全语言的 kernel 证明”。该文档在 D 与 F 的 Git blob 同为 6f56e3c6d37bd5c275815588ba67e54aa8987bd2，完整 23,055 字节 / SHA256 36f6ab58a7e71ee479d42c943a76f39a6a1d6df66c1d7d573e5940f390eace03；v5 相对 F 的 15 个路径变更未修改此文档。故以下是当前源码契约的已核内容，而非从旧 hosted 实现推测当前 native 能力。[S3 SafeCore 契约](https://github.com/TrillionniumFoundation/Hepta/blob/e8be82adc12824b0193fb544a5d74f2df086263f/docs/HIA_SAFE_CORE_MACHINE_VALIDATION.md)。

原生 subject、ELF、instruction、machine-observation、obligation、proof-scope 和 CNF owners 已存在。supplied-artifact 路径消费实际 Core、object 和最终 ELF 字节，语义验证不要求 producer 正确，也不调用 emitter/linker 来替换缺失证据。每次接纳保留非空调用者状态 SAT，以及内存越界、ABI/栈破坏、终态不完整、Core 与最终映像返回/abort/调用者字节不一致这四类违例的 UNSAT 义务。超范围、未知指令、solver unknown、超时或证据不完整均应拒绝；随机测试不能把未知结果升级为证明成功。

但 profile 的范围仍是：

| 维度 | 已声明边界 |
| --- | --- |
| Core / CFG | 一函数、一标量返回，至多 16 块和 64 操作；无环，无内部函数调用或递归 |
| 资源 | 至多一个 readbuf/mutbuf；无 owner 创建、分配、转移、返回 loan 或并发 |
| ABI / OS | SysV AMD64、至多六个展开参数字；限定 Linux x86-64 shared ELF loader 形状 |
| 栈 / 映像 | 假设调用者提供 16 KiB 可用栈；至多 64 KiB text |
| 有界检查 | 原路径、步数、borrowed extent 与符号检查期限均有明确上限，超出即拒绝 |
| 版本 | raw validator v1–v6 逐版扩展整数语义，v6 含 signed；没有自动拓宽旧版本 |
| Agent 入口 | 仍是 scalar-supplied-elf.x86_64.v1：unsigned、单函数、无环、shared ELF、空 foreign manifest；raw borrowed-range/v6 能力不等于已在该公开入口开放 |

这里的“所有输入”量化的是模型允许的输入与调用者前提。它不表示所有 HIA 程序、任意外部调用者、任意机器或所有环境。现有 canonical whole-Core lowering 请求仍不受支持，machine-plan 证明也保留原 producer 假设。文档同时明确 source hashes、重新发射相同字节和安装 identity 的作用是绑定身份；它们本身不是语义正确性证明。

### 3.3 仍未闭合的条件，以及应如何记录关闭标准

| 开放条件 | 当前实证缺口 | 合理的后续关闭标准；不能替代的证据 |
| --- | --- | --- |
| 全 Core / 全语言 | 当前定理和 SafeCore 都只接纳明确子集；完整 selfhost compiler、一般循环、多函数、owned resources 和 general ELF 仍在 profile 外 | 逐项明确新增操作、控制流与资源语义；为实际 checker、模型导出、lowering 和最终映像建立对应及正负控。超出已证明域继续拒绝；有限 examples 和 selfhost 固定点不能替代全域对应 |
| Checker / ISA 实现对应 | HIA Core/x86/ELF 模型、canonical verifier、native solver 及部分 reference 路径仍受信任；ISA 完整对应和生产 checker soundness 字段为 false | 将已选 decoder、状态关系、求解义务与可由 kernel 检查的 ISA 定义连接，并检查实际 checker/证明证书的实现对应；源码可见和直接发机器码本身不能完成这项证明 |
| FFI、pointer provenance 与 liveness | borrowed range 的整数边界检查不能证明物理映射、分配来源或对象仍活着；初始化、与活动栈不重叠及 mutbuf 独占由同步 caller 提供 | 在明确 ABI 边界建立可验证的分配/存活/借用协议，覆盖调用前后与失败路径。否则必须保留 caller assumption，不能改称任意外来指针安全或一般 FFI 已证明 |
| 并发、信号与取消 | 当前核心观察是顺序 return/abort/byte 模型；抽象 capability/borrow 定理不等于实际多线程调度或并发内存协议健全 | 明确共享状态、原子性、内存顺序、生命周期和可见结果；对实际并发/取消/信号边界建立对应。顺序单测和子进程 ECHILD 证明的是其各自范围，不是无数据竞争或所有并发安全 |
| Loader、host 与 hardware | 实际 loader 映射被检查字节、abort 解析、可用栈和 CPU 执行语义仍有前提；恶意 interposition、硬件故障、栈耗尽、时序/侧信道未覆盖 | 写明威胁模型和允许前提；若要承诺相应性质，必须给出对应模型、实现机制与验证。不能因移除优化编译器便声称 OS、loader、solver、kernel 和硬件都不再可信 |
| 跨 ISA / ABI / OS | 本次机器码义务是限定 x86-64/Linux/SysV 域，手机/AArch64 的已有有限组件结果属于另一个范围 | 为每个目标提供匹配的机器语义、ABI、加载和实际产物资格。LAN 连通或一套 Core 能被传送，不能代替接收设备执行与安全证据 |
| 新版本资格 | 已通过的完整 formal 身份是旧 F；S3 与未来 F2 各有新的精确来源和产物 | 对实际发布 F2 运行原 fresh cold、decoder/CNF、五 owner、scalar identity 与全部原测试，并保持原预算、分母、拒绝和源封口；不能借旧 F、同字节 B3 或来源清单通过回填 |
| 无限定“绝对安全” | 源码及实测均列出未证明义务与调用者/环境前提；错误规格也可能被正确实现 | 将每个承诺写成“在明确规格、模型、输入和环境前提下的性质”，逐项验收。该限定不会使原无条件目标变为已实现；任何有限测试 PASS、114 条定理计数或直接机器码能力都不足以关闭无条件绝对安全声明 |

loaded 原报告明确保留五项未证明/假设/未授予义务：complete_x86_hardware_refinement、whole_HIA_language_refinement、foreign_pointer_provenance_and_liveness、concurrency_signals_faults_and_side_channels、execution_authorization。最后一项表示数学 receipt 不授予加载、运行或采用代码的权限，不应靠追加数学定理改成默认执行授权。

因此，现有结果支持对**明确接纳 profile 和精确产物**作有条件、可审查的安全与语义声明。它没有提供“全面超越 Rust 安全性”的同范围比较证据，也没有使整个编译/验证/硬件信任链消失。“在所选模型内对所有输入等价”具有实际价值，应按它的准确范围保留；“对所有程序和环境绝对安全”仍不能作为通过结论。
