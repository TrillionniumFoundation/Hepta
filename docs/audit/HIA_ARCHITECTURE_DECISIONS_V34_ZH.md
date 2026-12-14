# HIA 整仓架构审计与持续实现 V34

证据冻结：2026-12-14 04:09:04 UTC。此时间记录实际执行证据；后续增量另行验收。

**HIA 已经是一门拥有独立语法、类型、效果与资源语义的抽象汇编语言，并已有实际直接机器码路径。整套后端、安装服务和运行时完全由 HIA 自行实现的闭环尚未完成。** 本轮已经把正式验收通过的 Hepta `dafd797` 与 Runtime `441ff80` 提升到各自 main；后续资源模块修复 `612ec36` 已推送工作分支，并通过新的本地冷启动与原生验证。完整 Core 和 Agent 资源工作区正在继续实现，不能把这些不同阶段合并称为全量闭合。

本报告与[主审证据索引](evidence/v34/root-verification.json)、[V33](HIA_IMPLEMENTATION_PROGRESS_V33_ZH.md)、[V32](HIA_ARCHITECTURE_DECISIONS_V32_ZH.md)共同保留版本和失败历史。正文中“通过”均限定到列明的提交、方法、目标和输入；计数不是代码重写百分比。

## 一、对九项原问题的直接回答

| 问题 | 审计结论 | 实际边界 |
|---|---|---|
| HIA 是不是独立的智能化汇编语言？ | 可以确认为独立的类型化抽象汇编语言；智能优化来自 Agent 工作流。 | 语法与 Core 独立，不意味着现有 Python/Rust 实现依赖已消失。 |
| 汇编器能否直接翻译成机器码？ | 有限目标和 profile 已经实际成立。 | x86_64 对象、链接、装载链及 ARM64/Mach-O、ARM64/ELF 有实测；支持范围须逐目标声明。 |
| 能否用 HIA 写自己的整套后端 Core？ | 部分自举与原生职责成立，整套闭环仍开放。 | 原 f121 十函数资源闭包已实际运行；原 f0 的 125 函数整体正在进入新的原生验证。 |
| 是否应通过 Runtime/MCP 给 Agent 使用？ | 应提供可发现、带版本与来源约束的工具契约，现有 Runtime 已实现这一方向。 | 11 个实际工具和正式 MCP 40 项检查成立；新资源工作区还在补安装及联调资格。 |
| 是否可以完全由 contextual AI 负责优化？ | 可以由 Agent 负责候选改写、算法和上下文选择；仍需确定的语义实现、编码及 ABI 规则。 | Agent 提出的代码须经过独立检查与测量，不能由模型自行宣告正确或更快。 |
| NDU 能否宏观优化代码？ | 可以作为开发行为和计算预算的控制目标；目前没有真实模型收益证据。 | 已有选择器对照与离线合同；本轮实际模型调用仍为 0。 |
| Verifier 能否保证绝对安全、全面超越 Rust？ | 只能证明明确模型、假设和实现关系下的具体性质。 | 现有 114 个抽象证明、152 项 Formal 测试不等于整实现到机器码的精化证明。 |
| 汇编器能否全局优化并保证机器码超过 Rust/C++？ | 当前没有这样的能力证据或普遍保证。 | 有限 MachinePlan 和三个内核的混合表现不能推出全程序最优。 |
| 一套代码是否覆盖局域网所有设备和手机？ | 同一 Core 跨若干目标已有有限实证；完整系统和应用覆盖尚未成立。 | Mac、Android 曾用相同 22 份输入各运行 11 个程序、868 用例；Windows、完整移动端服务、App、GPU/NPU 等仍须各自验收。 |

## 二、目前实际交付到哪里

| 范围 | 精确身份 | 当前证据 |
|---|---|---|
| Hepta main | [dafd797f12c3175241d5977166a243db51b2cea7](https://github.com/TrillionniumFoundation/Hepta/commit/dafd797f12c3175241d5977166a243db51b2cea7)，tree `37ab1fd742e3c487c79fc9bca0ef92bc1bb7fcf4` | 正式 Source 842、Formal 152；正式 Native 64 组、1622 次观察、1499 个唯一测试 ID，全部通过。 |
| Runtime main | [441ff80ccefccd3f9178aa6ab12ce8c977d7a49e](https://github.com/TrillionniumFoundation/hepta-runtime/commit/441ff80ccefccd3f9178aa6ab12ce8c977d7a49e)，tree `d8831a5f0774c7d29ecaa2385ed00a29b73e08cd` | 正式 Source/语言/Installed/Agent 共 76 个唯一 ID；MCP 40 项全部 true；11 工具。该增量仅更新两行 Hepta 固定提交，不声称重新跑完整 Rust suite。 |
| 资源模块原提交 | [c626bd21d037464e068f6fd951f8473d046fe927](https://github.com/TrillionniumFoundation/Hepta/commit/c626bd21d037464e068f6fd951f8473d046fe927) | 正式 Source 892、Formal 152 通过；正式 Native 第 62 步失败。原失败保留。 |
| 资源模块修复 | [612ec3677301b0f5a25154a0bd00b667d6ef48e9](https://github.com/TrillionniumFoundation/Hepta/commit/612ec3677301b0f5a25154a0bd00b667d6ef48e9)，tree `418377f6f8be9053d89cee8f91cfc4a664ad0b1b` | 本地 fresh cold 11/11、原 Native 5/5；完整 3358 源文件身份核验。官方三个作业在最后查询时仍 queued，尚未提升 main。 |
| 完整 Core v2 候选 | tree `0bef69a3d48b20c13923d162d3befe125ee7373e`，3371 文件 | 13 条新增路径、三份 HIA 产物两轮一致、Source 16/16；仍未完成 Native、cold、installed 和公共 profile 注册。 |
| Agent 资源工作区候选 | 已核验检查点 tree `6c79ff24e44f9fbe6ada4a0abcbac08bad5c4fd3` | 本地 Source 21/21，journal 四组正反控制成立；三项新安装/Agent Native 测试在此检查点仅已编写。后续接线与库存修复正在推进。 |

两个 main 的快进在 2026-12-14 02:46:20 UTC 完成，采用预期旧 SHA 和非强制更新，随后回读验证；本报告冻结时再次查询两个 main 均保持上述身份。[快进记录](evidence/v34/main-fast-forward.json)、[Hepta 原 Native 日志](evidence/v34/hepta-dafd-native-original.log)、[Hepta 主审](evidence/v34/hepta-dafd-native-root-review.json)、[Runtime 原日志](evidence/v34/runtime441-original.log)、[Runtime 主审](evidence/v34/runtime441-root-review.json)分别给出原始依据。

Runtime 的可选 artifact 完整下载未获得资格：三次有界只读路径分别受到配额、访问或成员界限阻塞。这里依据完整正式原日志作结论，不把未成功读取的 ZIP 当作已验收。

## 三、独立语言、汇编器与 Agent 的职责

语言独立性应由语法、语义、操作、类型、控制流和程序身份来判断。一个语言的初始实现用 Python 编写，并不会使它失去语言身份；同样，存在 `.hepta` 文件或把某个程序称为自举编译器，也不会自动证明全部宿主职责已被替换。当前 HIA 有独立 Core、SSA、效果与显式资源约束，因此“独立的抽象汇编语言”是成立的描述。“整套 HIA 原生系统已经完成”则超出了证据。

直接机器码后端应能从已准入的 HIA 表示确定地产生目标字节，处理指令选择、寄存器与栈、调用约定、符号、重定位以及对象格式。在部分路径直接发出机器码成立时，这些职责依然存在。传统后端也明确分离指令选择、寄存器分配、调度和发码等职责；这解释了为何把组件称为 assembler 并不能免除后端正确性要求。[LLVM 官方后端说明](https://llvm.org/docs/CodeGenerator.html)

适合 HIA 的 Agent 接入位置是有来源和能力约束的后端工具边界：Agent 获取语言说明与可用操作，提交可复现候选，读取诊断、证明与机器计划，再请求允许范围内的构建和评测。最终对象、实际加载字节和测量结果必须能回连到同一候选。这样可以把算法选择、数据布局、跨模块改写和工作负载特化交给上下文驱动的 Agent，同时保持编码与验收确定。

是否去掉传统优化器是一个工程选择。当前可以先保留简单可检查的 lowering，把复杂搜索放在 Agent 外层；但不应在没有对照结果时先假设所有编译优化都无用。若 Agent 的候选依赖不成立、证明失败或实测退化，应当拒绝或回滚该候选，而不是修改验收阈值。

## 四、自举闭环：本轮关闭了哪些缺口

### 4.1 原 f121 十函数闭包与两层拒绝语义

原闭包保留十个函数正文、双资源顺序、循环、bool 条件和完整 mask14 效果。`c626` 的原 Native 用例中存在错误的层次预期：要求“表示前端”拒绝本应由后续准入/对象策略拒绝的输入。正式作业在该断言失败后尚有 28 个后续步骤跳过，不能称为整体 Native 通过。[原失败日志](evidence/v34/hepta-c626-native-original.log)、[原失败主审](evidence/v34/hepta-c626-native-root-review.json)

`612ec36` 只更改测试与相应支持清单两条路径，没有改生产发码、生成的 HIA 或预算。重复 effect 的控制改为先保留原表示包，再独立验证 Core 的 `E_HIA_EFFECT` 拒绝和实际对象前端拒绝，并检查输出哨兵不变。旧 v3 控制保留完整原十函数包和 round-trip 身份，再由旧对象 profile 明确拒绝。其余入口参数三项、描述符七个字及旧自边控制继续保留。

新的实际验收使用 `612ec36` 的完整源文件，未复用旧 cold：cold 11 项全过，Native 原 5 个方法全过，原 stderr 为 9.569 秒。28 个目标 owner 的原请求 SHA 均已关联，结果为 19 次正常完成、4 次预期 SIGILL、5 次入口前拒绝；23 份 parent 记录中的 26 个区域 canary 均成立。这里不推导任意部分写入都具有原子性，也不声称执行了循环拒绝的目标。[完整主审](evidence/v34/resource-612ec-native-root-review.json)、[原 stderr](evidence/v34/resource-612ec-native.stderr)

三个 B 代均为 673413 字节且 SHA256 相同；变异链保持 `M1 != M2 == M3`。主审逐一检查了完整 3358 条 Git 文件内容，并把 cold 的 1160 个来源 SHA 与之对应。131 份公开记录中有 97 份为原字节、34 份为明确的私有路径投影；两者没有混称。约 33.6 MB 的嵌套资格正文、三个 B 二进制正文和全部 518 个 fixture 正文没有由主审全部下载，本报告不声称已经逐字审完这些内容。

### 4.2 完整 f0 的规模与新后端

完整自举 Core 的原始输入为 466227 字节，包含 125 个可达函数、1470 个块、8136 条操作和 1849 个调用。它的入口为 `readbuf, mutbuf, mutbuf -> u32`，还含内部 bool 结果、五处 `fill_range` 与 f45 的严格直接尾调用。十函数 f121 的成功只覆盖了其中一部分。

新 v2 使用独立的包、对象、链接和 ABI 标识，显式加入三资源顺序、u32 返回及内部 bool 规则，外部 public bool 仍拒绝；u32 结果槽的高 32 位必须为零。尾调用暂存状态在每个模块和普通块前复位。函数、块、操作容量仍为 128/1536/8192，没有因新程序接近上限而增加。

三份实际生成的 HIA 产物分别为对象生成器 400506 字节、前端 200157 字节、链接器 129646 字节，双轮生成完全一致。Source 16 项实际通过，主审严格重放 13 新路径/13 hunks，并独立重算整个 3371 文件树；原 3358 条 Git 来源全部保持。79 份公开原件/投影和 62 条命令输出身份也已核验。[v2 主审](evidence/v34/resource-v2-source16-root-review.json)、[原 Source stderr](evidence/v34/resource-v2-source16.stderr)

第一次方法执行把 Markdown 也送进 Python AST，确实失败且没有执行 Source 或 Native；修复只改变 AST 文件选择与驱动身份，原失败仍保留。[R1 失败](evidence/v34/resource-v2-method-r1-failure.json)、[方法修复审阅](evidence/v34/resource-v2-r2-method-root-review.json)。第二次实际任务的原 h start/status 原始响应在工具热更新后丢失，固定任务目录的实际产物已恢复；重新查找原 job 的有界只读接口又报 inventory 界限。此 transport 关联仍明确标 pending，没有重新启动原任务，也没有编造 job 身份。

下一步实际 Native 必须保持三块资源不重叠、每区域 1 MiB、总计 2 MiB、目标 2 秒。完整原输入加 1 MiB 工作区后只剩 582349 字节输出空间；旧 cold image 为 673413 字节，超出这部分空间 91064 字节。这只是容量压力的比较，不能预言新 v2 的实际输出大小。小输入和完整原输入必须分开报告，前者成功不能代替后者。

## 五、Runtime/MCP：让 Agent 能使用新语言

MCP 提供工具发现、schema 和调用边界，正适合作为新语言的可发现接口，但协议本身不证明编译器或候选正确。[MCP 官方架构](https://modelcontextprotocol.io/docs/learn/architecture)

正式 Runtime 已验证 11 个工具和 40 项 MCP 控制。新资源工作区候选通过 9 个 operator 字段固定图、前端、对象、链接四个 owner；默认关闭，并与其他执行配置互斥。调用方原有 11 工具的输入 schema 和权限保留，新增结果按显式 profile 分支解释。该路径目前只用于编译，不接收 live pointer、slots 或任意资源输入，也不开放 evaluate/adopt/rollback。

候选保留每模块四份原件加六份整体原件，即 `4*M+6`；现有界限为 64 模块、262 文件和 64 MiB。已核验的 Source 21 项覆盖绑定、服务分支、候选回读和拒绝。journal AST 检查此前只认识单一路径，需要精确接入第二个 owner；修复保持原 Native 正文，并用四组正反控制检查分支位置。[Agent Source 主审](evidence/v34/resource-agent-source21-root-review.json)、[原 stderr](evidence/v34/resource-agent-source21.stderr)

这个检查点同时暴露 Core import 闭包库存从 39 变成 40，缺的是 `hia_resource_module_native.py`。该原失败没有隐藏；后续已开始修复清单、生成元数据和 CI 接线。实际安装包来源、worker 来源、三项新 Native、Runtime 九字段传输以及成对 catalog 的一致性仍需逐项通过，才能公开启用资源 profile。

本轮还重新只读检查了现有已安装服务。最初发现失败属于历史发布记录；新的独立 manifest 请求实际完成，7048 字节全文的 SHA256 为 `d05cf5c78bed8da1cb9486f307097e4a2303780dd76da1c7ee44bafbee08969c`。现行 worker 聚合身份与旧 installation.json 的记录不同，已记录该差异；单凭 release 的 Git HEAD 不能说明运行字节就是新 main。本轮未部署或替换服务。[实际发现主审](evidence/v34/live-hia-discovery-root-review.json)

## 六、NDU 适合优化哪些宏观行为

NDU 可以针对 Agent 的动作序列选择“下一步做什么”：重写哪个模块、为哪个候选分配测试预算、何时继续搜索、保留哪个已验证版本、何时停止无收益的改写。目标应把任务质量、延迟、成本、失败风险和验证成本放入同一明确的评价问题，同时把语义等价、权限、来源和资源限制作为硬约束。

这样的设计可能改善代码开发效率，或在固定工作负载上找到更好的机器程序，但“选择器表现较好”和“模型实际发现更好的程序”必须分别测量。已有 64 个配对选择器场景、128 项选择器检查和 64 次有限原生对照；它们不能充当真实模型优化收益。公共 completion 合同的 18 项检查为离线检查，没有发送 HTTP 模型请求、使用 key 或产生模型调用。

当前 CLI 0.144.1 缺少原方案要求的 49 项隔离能力中的 19 项，包括 `skip_host_skill_discovery`。ChatGPT 登录也不等于可直接使用的独立 API key。下一次实际实验需要一个语义可核对的提供方路径、固定模型、预算和配对基线；当前实际模型调用数仍为 0。不能用放松隔离条件或编造外部凭据消除这个阻塞。

## 七、形式化安全需要证明实现与运行字节的关系

可证明的陈述应当形如：在明确的前置条件、环境模型和可信基础下，某程序满足指定性质。性质可以包括内存范围、资源权限、效果、算术约束、状态机不变量、非干扰或算法结果；这类应用性质可以超出 Rust 类型检查器直接承诺的范围。Rust 本身也将 unsafe 的正确性和未定义行为边界列为需要程序遵守的条件。[Rust 官方 UB 说明](https://doc.rust-lang.org/reference/behavior-considered-undefined.html)

目前 Formal 152 项和 114 个 Lean 抽象证明说明相应模型命题成立，部分 Core 也有实际加载控制；尚未建立全部解析器、准入器、lowering、编码、链接、装载和目标机器的完整精化关系。证明模型正确、模型对应实现、实现对应最终实际执行字节，是三个不同的要求。Lean 的证明检查也以形式命题和内核规则为基础，不会自动证明未建模的系统。[Lean 官方命题说明](https://lean-lang.org/doc/reference/latest/The-Type-System/Propositions/)

可信基础还包括验证器本身、种子、操作系统、硬件、驱动和 FFI。即使已验证的编译器也明确界定自己的语义保持范围和外部假设；因此应借鉴这种明确边界的做法。[CompCert 官方说明](https://compcert.org/man/manual001.html)

要兼顾安全和性能，优先在静态阶段证明并消去可以消去的检查；对无法静态建立的运行期条件保留实际检查。不能为了声称“汇编级极致性能”删除尚未证明多余的边界控制。独立可检查的转换证书、最终对象校验与加载字节身份，可减少黑盒信任，但不能推出无条件的绝对安全。

## 八、性能与跨平台的实际结论

当前有限 MachinePlan v1—v4、三个内核和 31 轮历史测量存在不同方向的结果，没有全局最优搜索器或普遍优于 Rust/C++ 的证明。下一轮对照必须使用同一语义、输入分布、硬件、编译器版本和选项，区分编译/验证时间、启动成本、稳态耗时、峰值内存和必要时的能耗。针对固定任务胜出是有价值的结果，但不能泛化成任意程序优势。[此前性能范围](HIA_ARCHITECTURE_DECISIONS_V32_ZH.md)

| 目标 | 已有实际证据 | 尚未涵盖 |
|---|---|---|
| Linux x86_64 | 正式原生对象/链接/装载链，新增 f121 双资源执行 | 整套 HIA 替代所有宿主服务与任意程序精化 |
| Mac ARM64 | e639 同源 22 输入，11 程序/868 用例；22 loaded-text 与 22 RX map 观察 | 完整 ARM64 自举、全部浮点/SIMD、系统级功能 |
| Android ARM64 | e639 同源 22 输入，11 程序/868 用例；对象到可执行到 loaded-text 字节关联 | runtime RX map 未观察，仅有静态 ELF 权限；完整 Bionic/JNI、App、GPU/NPU |
| Windows 及其他组合 | 本轮未建立对应实机资格 | 各自 ISA、ABI、对象格式、系统接口和装载器 |

Mac/Android 的现有实测仍使用宿主 Python ARM64 发码与外部观察工具，不是整套 ARM64 HIA 自举完成。Android 的 ABI、调用约定和系统库边界需要按目标实现；局域网传输能力不会自动消除这些差异。[Android 官方 ABI 文档](https://developer.android.com/ndk/guides/abis)

“一套代码”合理的目标是共享语义明确的 Core，并为每个目标生成对应 ISA/ABI 的程序。跨设备二进制通用、操作所有手机 App、使用每个厂商 NPU 是另外的集成工作，须通过对应设备和服务验证。

## 九、正在执行的后续工作与完成判据

| 工作 | 下一实际动作 | 完成判据 |
|---|---|---|
| 612 官方验收 | 跟进原 Source/Formal/Native 作业；终态后只读取各原日志一次 | 三项正式门禁通过、完整原件身份可核对，再按预期 SHA 快进 main |
| 原 f0 完整后端 | 实际编译三 v2 HIA owner、生成原 125 函数对象，分别运行小输入和完整原输入 | 原正文、类型、资源顺序和全部限制保持；实际返回、写入、拒绝与清理可核对 |
| v2 来源资格 | 为真实新组件补准确来源与 profile 注册，重新建立对应 cold/安装资格 | 不继承旧 cold 对新源码的资格，不绕过 current_sources 检查 |
| Agent 资源工作区 | 完成 Core 库存、生成清单、CI 接线、安装 Native 与 Runtime 成对集成 | 实际安装 worker 与调用参数、catalog、owner 原件一致；旧默认 11 工具/MCP40 保持 |
| 完全 HIA 闭环 | 按解析、准入、物化、构建、文件、安装、服务逐职责替换 Python/Rust 路径 | 去掉被替代的宿主实现后仍能从声明种子构建、安装和服务 |
| NDU | 接入满足原隔离语义的实际模型路径并冻结对照预算 | 真实模型调用、候选、证明和配对收益能够独立核验 |
| 安全精化 | 将模型定理绑定到实际 Core、后端转换、对象和加载字节 | 对列明性质给出可检查的端到端关系与可信基础 |
| 跨平台与性能 | 用同一原始程序开展目标机资格和公平基准 | 每个 ISA/ABI/系统组合有自己的证据；报告成功与失败范围 |
| 最终整理 | 合格增量进入 main 后核对替代职责与分支历史 | 只删除已有真实替代的旧实现和可再生冗余，保留必要证据，完成分支收敛 |

此前 `b384` 的 campaign 工作负载失败根因仍未确定；`dafd` 后来的对应两项成功不构成对旧失败原因的解释。完整自闭环、所有设备应用、绝对安全、普遍性能超越和全部分支收敛均未关闭。本轮正在持续实现，没有以定时续研任务代替执行，也不把用户要求的 40 小时当成已经完成的事实。
