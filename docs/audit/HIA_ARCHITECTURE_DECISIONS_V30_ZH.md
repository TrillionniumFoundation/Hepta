# HIA 架构审计与修复验收（V30）

快照：**2026-12-13T21:49:43Z**。本页接续 [V29](HIA_ARCHITECTURE_DECISIONS_V29_ZH.md) 和 [V28 完整架构论证](HIA_ARCHITECTURE_DECISIONS_V28_ZH.md)。旧版本、失败和未知状态均保留原身份，不把历史结果转签到新提交。

**HIA 已具备独立的类型化抽象汇编语义、有限的直接机器码路径和实际自举证据。整套语言、后端、作者工具、服务、证明链和所有设备尚未全部由 HIA 自行承担，也未完成统一资格验收。原生性能、形式化安全和跨平台能力须按明确范围逐项判断。**

本轮已推送生成源码、Runtime 目录契约、Typed MCP 接线和官方环境报告修复。当前产品是 Hepta [e63949f](https://github.com/TrillionniumFoundation/Hepta/commit/e63949fb5030ad5f916a6626dc0ed84a0c02c94c) 与 Runtime [16c5425](https://github.com/TrillionniumFoundation/hepta-runtime/commit/16c5425a6af35bd9ea9462f8cf1cc6ca1bfa7f3b)。Hepta 最新 Source/Native/Formal 仍在队列，Runtime 最新真实集成已运行至 MCP/SSH 生命周期；尚未合并 main，也未移除现有主机实现。当前相对实际 main，Hepta ahead 7/behind 0，Runtime ahead 9/behind 0。

## 一、逐项回答原问题

| 问题 | 当前结论 | 工程含义 |
| --- | --- | --- |
| HIA 是否独立？ | 已有独立语义与实现；类型化抽象汇编是较准确的定位 | 独立性取决于语法、类型、状态和操作语义。工具仍使用 Python/Rust，并不自动否定语言独立性 |
| 是否直接产生机器码？ | 有实际的有限直接编码、目标对象和原生执行路径 | 仍需确定性 lowering、寄存器/栈布局、ABI、对象封装与装载检查；不能推广为所有程序、类型和平台已覆盖 |
| 能否自行写后端 Core？ | 方向可行，已有自举及原生 graph/object/linker；整套闭环未完成 | 每项必要职责仍需实现和替代验收。B1=B2=B3 不能单独证明作者工具、服务和种子信任链全部闭合 |
| Agent 是否需要 MCP/tools？ | 应提供发现、契约、候选、验证与产物接口；仓库已有 11 个 HIA 工具 | Agent 接入点是稳定协议与能力说明，直接机器码后端是其后的执行组件 |
| 优化能否由 contextual AI 决定？ | 高层策略、算法和布局可由 Agent 选择；最终翻译与检查仍须确定 | 不采用传统优化器的自动决策，也不能省去类型、控制流、ABI、指令约束和布局处理 |
| NDU 能否优化宏观行为？ | 可以作为搜索、预算、顺序、缓存和停止策略；尚无全面净收益证据 | 须测真实模型调用、总任务成本和最终代码收益；调度次数或零模型调用实验不等于 AI 优化成功 |
| verifier 能否保证绝对安全？ | 不能作无条件保证；可以在明确模型与假设下证明性质 | 必须连接真实输入、已验证语义、最终字节和实际装载对象，列明 checker、ISA、ABI、OS、硬件和外部接口假设 |
| 能否安全性超过 Rust？ | 某些额外证明性质可以强于仅靠 Rust 类型系统得到的保证；不能据此宣布整体更安全 | 逐项比较内存、并发、算术、功能正确性、资源和信息流性质，同时说明双方工具链及 unsafe/FFI 假设 |
| 能否全局优化并普遍快于 C++/Rust？ | 可以搜索更优候选或检查 Agent 给出的 MachinePlan；没有普遍优势证明 | 特定内核或算法可能胜出。需同语义、同目标、明确配置的基准；直接输出机器码不是性能证据 |
| 一套源码能否覆盖 LAN 与手机？ | 可移植 Core 加各目标后端是合理路线；当前证据有限 | ISA、ABI、链接、装载、系统服务与设备接口须分别实现和实测；完整应用、GPU/NPU、全部设备尚未闭合 |

上述判断依据实际实现、运行和未闭合边界，而不是扩展名或测试数量。[V28](HIA_ARCHITECTURE_DECISIONS_V28_ZH.md) 保留完整清单、既有 MachinePlan 能力、历史基准与证明范围。协议职责可对照 [MCP 官方架构](https://modelcontextprotocol.io/docs/learn/architecture)，后端职责可对照 [LLVM Code Generator 文档](https://llvm.org/docs/CodeGenerator.html)。



## 二、已落到远端的产品变化

### Hepta：生成源码已发布，官方环境差异已修复

[2e3f9d7](https://github.com/TrillionniumFoundation/Hepta/commit/2e3f9d730f1e8d270bf10b1ec245923d70a756d1) 发布了 8db 作者修复的完整派生视图：3303 个文件、87596262 B，tree `ec82086c8755c3485daa8ecf8198307e4e88acf1`。30 个生成文件正文均已完整读回；本地两轮 54 条生成命令输出一致，22 个路径改变、8 个不变。原 2,000,000 步 VM 预算和断言未改。

随后发现官方 Source 工作流使用 Python 3.14.10 / jsonschema 4.26.0，本地生成环境是 Python 3.14.4 / jsonschema 4.19.2。原工作流先重新生成 Agent 契约报告，再运行 `git diff --exit-code`，所以 2e3 的版本字段会导致该门禁失败。

[e63949f](https://github.com/TrillionniumFoundation/Hepta/commit/e63949fb5030ad5f916a6626dc0ed84a0c02c94c) 精确修复两个生成文件，tree `e11a01fbe6948b48c511daf82e1ead369976da70`，仍是 3303 文件／87596262 B：

- `HIA_AGENT_NATIVE_CONTRACT_SCHEMA_CHECK.json` 的唯一 JSON 差异是 `jsonschema_version` 从 4.19.2 改为 4.26.0。
- `HIA_SELFHOST_CORE_SUPPORT.json` 的唯一 JSON 差异是上述报告的依赖 SHA。该文件由已取得的完整本地正文进行单个摘要替换，结果精确匹配官方 8db inventory；不冒称已经取得官方原 artifact 内该文件的正文。
- 其余 3301 个文件逐字节不变。没有隐藏环境版本、改变生成器或放宽原检查。

**e639 的源码身份已经变化。旧 2e3 的 cold、worker、安装身份和 native 报告不能仅因编译器字节相同而转签。** 新官方工作流正在形成自己的证据；下面仍按实际被测提交列结果。

### Runtime：目录契约和真实 Typed MCP 路径已接线

Runtime 的实际提交顺序为：

| 提交 | 实际变化 |
| --- | --- |
| [4bc0f4e](https://github.com/TrillionniumFoundation/hepta-runtime/commit/4bc0f4e2e06e4372abb40f26530fe15b20509ee7) | 更新 8 个目录与契约数据文件；5365 文件／163509743 B |
| [fb92617](https://github.com/TrillionniumFoundation/hepta-runtime/commit/fb9261758a2a78a267ec7db876d25369cf4c8616) | 两个原生集成工作流的 Hepta 选择更新到 2e3 |
| [b2d236e](https://github.com/TrillionniumFoundation/hepta-runtime/commit/b2d236e18b50d0850a54434e89f62febacab1af4) | 两个工作流增加 Typed 原生夹具、固定选择与全部 7 个 CLI 字段 |
| [3d81039](https://github.com/TrillionniumFoundation/hepta-runtime/commit/3d810399a5114e420ff3ee230dd1d131f36643e1) | 补上当前产品审阅分支的精确 push 规则，使实际 push 产生审计工作流 run |
| [16c5425](https://github.com/TrillionniumFoundation/hepta-runtime/commit/16c5425a6af35bd9ea9462f8cf1cc6ca1bfa7f3b) | 两个工作流均选择当前 Hepta e639，其余行为不变；tree `16e8041212b436306e5ca96c670888e7347cc729`，5365 文件／163524086 B |

接线读取实际 Agent graph/object/linker 三个 manifest，在原有来源约束下检查稳定文件、大小、SHA 并保留原始选择记录。只有两组 Native3 与选择步骤均成功时才传入全部 7 个字段；部分选择继续拒绝。原集成步骤的条件、真实 hosted/临时 SSH 要求、五个旧结果条件、冷启动 180+3 秒、安装包 120 秒、worker 和编译器 20 秒等约束均保留。没有伪造本地 hosted 环境。

新 aggregate PASS 同时要求三个新增步骤成功。既有诊断即使新增准备失败仍可运行，但不能据此获得新的整体 PASS。工作流没有凭空新增一个整类 180 秒 owner：该较强范围只属于下面独立 Native6 的实际监督任务。创建过的另一个触发分支未产生 run，这一事实已保留；真正的触发修复是 3d81039 的精确规则。

## 三、实际执行结果与不能转签的边界

| 任务与实际源码 | 已观察结果 | 证据范围 |
| --- | --- | --- |
| Runtime 21df 原官方编译门禁 | fmt、check all/no-default、Clippy all/no-default 共 5 项通过 | 编译门禁；原 V29 证据，不等于 Rust 测试或 MCP |
| Runtime 4bc0 官方 Rust 选择集 | **53 provider + 16 contract + 2 router = 71 PASS**，原 run 49158655642 / job 151222094981，整体 1194 秒 | 三条原 cargo 调用、原 3000+3 总预算；不是完整 Rust suite |
| Runtime 4bc0 官方目录与 Source | **11 catalog + 58 Source = 69 PASS**，离线 freezer 精确相等，run 49162663671 / job 151234955499 | 原 120+3 总预算；`actual_native_catalog_verified=false`，没有 MCP 或原生执行资格 |
| Hepta 8db 本地生成视图 | Source12 全通过，9.565 秒；原两项 2M VM 失败已在原预算内通过 | 本地 Python 3.14.4/jsonschema 4.19.2；未测新 tick 总数 |
| 同一生成视图的补充 Source | 原三个方法全部通过，1.832 秒 | 一项角色清单覆盖原 7 个失败子例，另两项 ARM 目录输入检查 |
| Hepta 本地 fresh cold | **11/11 PASS**，154.343 秒；B1=B2=B3，M1≠M2=M3 | 原 180+3、ECHILD 清理；不等于全套后端自持有或种子可信证明 |
| Hepta 同字节视图 Native4 | **4/4 PASS**，原生部分 3.661 秒，总 5.097 秒 | 实际 HEAD 仍是 8db，生成内容等同后来 2e3；不是在 2e3 HEAD 执行，更不是 e639 |
| Hepta clean 2e3 Source | **643 加载 = 643 唯一 ID = 643 执行并通过**，0 skip/failure/error，测试 318.058 秒、命令 318.786 秒 | 本地独立完整 Source 选择集；不是官方整条工作流或 e639 结果 |
| Hepta clean 2e3 Native6 | 安装包 Native3 **3/3 PASS / 6.473 秒**；Agent Native3 **3/3 PASS / 33.743 秒**；总 49.933 秒 | 真实安装包与 graph/object/linker 原生执行；未执行最终产出的 ELF，未测试 Runtime stdio/SSH MCP |

### 主审实际读到了什么

**Rust71：** 主审取得一次原 Actions job 日志，并从原 artifact 取回完整 210061 B summary、三份测试结果与三份命令记录。固定读取程序核验完整 ZIP SHA，七个选中成员分别验证 CRC、长度、SHA 和 Git blob。主审再完整读回 256911 B 汇总正文，逐一比对 71 个实际 ID 与预先固定选择集、源码前后身份、原命令、退出状态和工具链身份。原 libtest stdout/stderr 的独立文件正文未逐件读回；不能把报告中的引用写成这些正文已阅读。工具版本记录的文件名随观测阶段不同，比较的是原版本输出与执行文件身份，不要求整份工具 JSON 字节相同。[原件读回](evidence/v30/runtime-4bc0-71-original-readback.json)

**目录与 Source69：** 主审完整读回 106636 B 原 summary、三份命令记录、两份原 unittest stderr 及 330064 B 原离线冻结契约，合成读回 493353 B。逐项核对 11+58 个实际 ID、原 10/10/60 秒命令与 120+3 总预算、完整源码和控制器前后身份、Python/Git 身份及原退出/清理状态。原监督任务用时 5.015 秒；两组 unittest 分别为 0.390/0.929 秒。完整 ZIP SHA 与七个选中成员 CRC/SHA 已核，未宣称整个 ZIP 全成员 CRC 或真实 native catalog 通过。[原件读回](evidence/v30/runtime-4bc0-69-original-readback.json)

**Source643：** 主审完整取得 127040 B 原 stderr、85263 B 加载 ID 清单、509 B 原测试结果以及 259170 B 脱敏完整监督结果。实际 stderr 的 643 条成功记录与加载清单顺序、基数均一致，原源码全图、index 和工具前后无变化。独立任务是 1200+3 秒 owner，未修改产品 cold 的 180 秒预算；清理证据只支持 leader 与 process group，不宣称 ECHILD 或已证明 detached descendants 不存在。[复核](evidence/v30/source643-review.json) · [原 stderr](evidence/v30/source643-original.stderr)

**Native6：** 主审完整读回 24 份小原件束与 509382 B 脱敏完整结果，核对两组原 3 个测试 ID、两个 180+3 owner 对原请求 SHA 的关联、四次全源码/index 快照以及工具/cold/B3 不变。24 份中 20 份是原始字节，4 份只做固定前缀脱敏，原哈希与公开投影哈希分别保留。3088 份夹具／153223092 B 已由固定主机程序完整哈希，主审没有逐个下载其全部正文。目标 ELF 未执行、真实 MCP 未运行、Rust computed profile 未验收。[复核](evidence/v30/native6-review.json) · [24 份原件与公开投影](evidence/v30/native6-small-originals.json)

**Native4 与 cold：** 主审完整读回公开结果并使用无损整数解析，避免把完整 u64 原生返回值舍入。12 份公开小文件中 9 份等同原字节、3 份脱敏；关联的是 owner 内的原请求摘要，不能用脱敏后摘要替代。cold 的 33548613 B nested 报告由固定主机程序完整读取并核验，主审没有把全部 nested 正文运入自己的解释器。[Native4 复核](evidence/v30/local-native4-review.json) · [完整公开结果](evidence/v30/local-native4-result-redacted.json) · [cold 公开报告](evidence/v30/local-cold-report-redacted.json)

早先 Source UNKNOWN、Native4 UNKNOWN、零测试的已知 HOLD、Native6 系统 Git 多链接预检错误，以及三次 Mac 源码运输失败均保留。UNKNOWN 退役仅阻止同一原任务将来启动或继续发布，不会证明历史进程已经消失，也不会撤销未知副作用。之后的独立实验不改写这些记录。


## 四、跨平台：已取得产物，目标执行仍须另验

本轮从 Host048 原 Actions 载体恢复了中央目录及五份原 API 记录，主审完整核验六份原字节、148 个分块、4046 个唯一成员与目录边界。此阶段只证明目录身份，未解压对象正文。

随后独立读取同一个、完整 SHA 已核验的原 ZIP：17 份关键原件共 270630 B 已读回；collection 列出的全部 232 件／2139293 B 也已逐件核验 CRC、SHA 与 Git blob，包括 22 个对象文件正文。11 个对象的头符合 ELF64 AArch64 relocatable，另 11 个符合 Mach-O ARM64 object。原 macOS/Android 两批分别在 148.085/145.004 秒退出，原 180+3 和外层 210 秒保持。独立子任务完成 80 项 owner/期限关系与 930 项 manifest、receipt、六个 owner 及对象链检查。

**这些对象由 Linux producer 产生，target_native_calls=0、solver=0。对象文件头、构建成功和载体运输均不等于在手机或 Mac 上执行通过。** 连续历史 custody 与 packet 独立证明仍未成立。主审另已完整解码 22 个对象共 16463 B，独立复算长度、SHA/Git 与格式头并核对公开索引；仍没有逐个取回 232 份私有正文，未重新运行子任务全部 930 项关系检查。公开脱敏验收及对象束保留原哈希与阅读深度差异，也不宣称 4046 个 ZIP 成员全部验证 CRC。[材料验收](evidence/v30/host048-material-review.json)

当前 Mac 的直接源码运输发生三次已知终态失败：一次 Git fetch 超时，一次有完整期限的 archive staging 超时，一次独立运输任务的 socket read 超时。三次均 **0 个 native case**。这些失败不能证明 ARM64 生成器错误，也不能记成原生通过。桌面端已实际完成 e639 全部 3303 个源码文件的逐件核验与完整 ZIP 回读：33340557 B，SHA256 `09c480d5eb2220e3e6159647af6067ee0ca356c2d44e6abc9105bf08d2e1e8c5`。该任务用时 58.158 秒，未执行产品代码。Mac 接收目录与同机标记已创建，文件运输仍在推进；完成 Mac 侧全源核验后才执行原 scalar qualifier，没有提高原编译器或观察器预算。

现有 Mac qualifier 的范围是 11 个程序、868 个有限样例、u8/u32/u64 scalar 与指定 ABI/寄存器约束。它使用直接 AArch64 编码与 Mach-O 对象，再由 clang 链接观察程序。即使全部通过，也不会自动覆盖浮点、SIMD、完整系统 ABI、应用服务、GPU/NPU、整套自举或 MCP。历史 6×868 与另一次 3×868 是不同活动，不能合并为本轮已测设备数。Android 的 ISA 相同也不消除 ABI、Bionic、JNI、装载及权限差异；参见 [Android 官方 ABI 文档](https://developer.android.com/ndk/guides/abis)。

## 五、后端闭环、安全与性能的精确判断

### 自举不是整套实现已经自持有

当前 B1=B2=B3 与变异对照说明一个有限构建闭环能稳定重现，并能区分被测试的变化。整个 compiler 的操作、CFG、函数调用、内存管理、错误行为、目标对象/链接、作者工具、安装和服务仍需分别实现与验收。现有 Python/Rust 路径仍承担必要职责，不能先删除再把缺口称为已经迁移。

目前真实 borrowed helper 链覆盖 f15→f37 等有限只读路径。下一项实际实现针对编译器 f36 的八字节写入：新增明确版本的可变 borrowed profile，补齐 `buffer.store`、u64→u8 cast 和 checked shift 所需行为，同时保留旧 v1 的拒绝范围与 ABI。f36 是 f121 所调用的辅助函数，完成 f36 不等于 f121 控制流或整个编译器闭合。

新 profile 必须检查真实目标源码、可写权限、长度与别名假设，并执行完整 u64、偏移溢出、每字节边界、只读拒绝与跨模块写后读回测试。短缓冲区中，原语义可能在首次越界前已经写入部分前缀；不能把这种行为包装为原子写入，也不能用只测正常输入掩盖错误路径。有关实现正在进行，尚未记为通过。

### Agent 优化与确定性后端各负其责

Agent 可以根据上下文改变算法、数据布局、函数结构、指令选择方案和资源配置；NDU 可以决定搜索顺序、模型预算、候选复用和停止条件。这些是可能的优化入口，不能由“AI native”这个名称自动获得收益。

最终后端仍需把被选方案按照确定规则映射到寄存器、栈、分支位移、调用约定、目标格式与最终字节。已有 MachinePlan 的有限布局/寄存器/溢出检查可承接显式方案，但当前不是能证明全局最优的自动分配器。关键验收是同一输入能解释、重放并核验同一机器产物。

NDU 旧实验含零模型调用、相同候选的情况，调度开销也有明显差异；它没有证明真实 Agent 端到端净收益。下一实验应固定任务和正确性条件，将模型调用、tokens、总时间、搜索失败、最终代码性能和复用次数同时记入成本。只看最终几条机器指令或调度次数会漏掉主要代价。


### 形式化证明应接到实际字节与装载行为

形式化系统可以证明“满足前提的程序具有指定性质”。要支持可用的安全主张，应列明：

1. 证明的是哪份规范，以及规范是否描述了实际需求。
2. 输入 Core、IR、MachinePlan、最终对象/机器码和执行对象之间的关系。
3. checker、证明内核、后端编码、链接与装载哪些已被证明，哪些仍属信任基础。
4. 外部指针、FFI、并发、系统调用、ISA/ABI、OS 和硬件的假设。
5. 失败、超时、资源耗尽和未建模行为如何拒绝，是否保留原始证据。

当前有限模型和原件绑定未完成整套实现精化。摘要绑定能阻止替换文件，不能证明文件语义正确；UNSAT 观察也不能自动代替由独立 checker 验证的证明证书。RX 内存不是完整沙箱。仓库中的形式化数量、测试数量或自举一致性均不能推出“绝对安全”。

减少后端复杂度、明确编码规则并增加独立最终字节检查，有助于缩小信任基础；“自己实现汇编器”本身仍会引入实现错误。可参考 [CompCert 的验证范围](https://compcert.org/) 与 [Lean 对证明验证和信任基础的说明](https://lean-lang.org/doc/reference/latest/ValidatingProofs/)。比较 Rust 时应同时说明 [Rust 的未定义行为与 unsafe 边界](https://doc.rust-lang.org/reference/behavior-considered-undefined.html)。HIA 若证明功能正确性或特定信息流性质，可在这些具体性质上提供额外保证；目前不应对整体安全性作排名。

### 原生编码不自动得到最高性能

直接机器码消除了某些中间路径，却不保证算法、访存、调度、向量化、寄存器分配或跨函数布局已经优于成熟工具链。旧三个内核的 31 轮实验结果是混合的：有内核对两者均有优势，有内核只对一个比较对象有优势，也有路径未胜出或因 canonical 化变慢。它们不支持“所有 HIA 程序都超过 Rust/C++”。

后续性能验收应使用相同语义、同一目标硬件、清晰的编译参数与实际工作量，给出分布和误差；包含优化搜索成本，并保留没有胜出的候选。新 helper 原生通过只说明相应行为正确，不是新的性能基准。

## 六、正在推进的闭合顺序与验收条件

| 工作 | 正在执行的具体动作 | 可关闭条件 |
| --- | --- | --- |
| 当前源码门禁 | 追踪 e639 的 Source、Native、Formal，以及 Runtime16c 的真实集成原任务 | 同一提交的原日志、原件、退出状态、清理与固定源码身份吻合；不接受旧报告转签 |
| 编译器可变 helper | 实现 f36 所需显式新 profile，由独立审阅核对类型、写权限、别名和部分写后 trap | 正常、拒绝、边界及跨模块原生结果均符合原语义，旧 v1 测试保持 |
| 更大后端 Core | 在已通过 helper 上扩大真实函数与控制流、调用、缓冲区管理和错误路径 | 每项替换有实际 HIA 实现、完整依赖图和差分/原生验收；不以示例函数替代整个职责 |
| 当前跨平台执行 | 固定 e639 全源码运输，再运行原 Mac qualifier；独立解决手机身份与执行采集 | 同源码、真实设备 ABI、实际机器码装载和原生结果一致；设备探测与对象生产不算执行通过 |
| Agent/NDU | 保持 11 工具完整契约，连接实际 Typed 三角色；随后测上下文优化成本 | 真实 hosted stdio/SSH/worker 会话成立；宏观优化在正确性不退化的条件下有可重复净收益 |
| 最终字节证明与安全 | 扩展已明确的语义/目标证明，缩小并列出信任基础 | 具体性质与执行字节相连，证书可独立检查；不使用无条件安全措辞 |
| 最终合并与清理 | 当前产品在审阅分支持续提交，保留 main 兼容路径 | 必要门禁与替代验收完成后才合并；旧职责被真实替代后才移除 |

审计范围包括完整 Git 文件清单与身份、关键后端/工具/证明/跨平台实现阅读、原测试和运行证据。没有声称 3303 个文件的每一行均经人工式阅读，也没有把扩展名、行数或通过测试数换算成“全量重写完成百分比”。旧 REA 台账 229 OPEN／0 qualified／NOT_REVERIFIED 不会被少数新通过结果自动清零。

本轮未创建小时续研任务，也未声称已连续执行 40 小时或所有 blocker 已关闭。实际新增源码、原生行为与验收结果持续进入对应提交和固定快照；未完成项以可执行的验收条件继续推进。
