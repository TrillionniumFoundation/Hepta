# HIA 全仓架构与闭环审计（2026-12-11）

## 结论与范围

HIA 已有独立的语法、类型、控制流、资源及效果语义，也有直接生成 x86-64 机器码与 ELF 对象的自有后端。它更准确地属于带类型和资源约束的低层抽象汇编，而非每条语句对应一条物理指令的传统汇编。Python 承担部分实现不会使语言失去独立性；存在大量 .hepta 源码也不能证明全部工具链已完成 HIA 自举。

限定 profile 的自举编译器可以真实重建自身。主线的整个 worker、协议、状态与持久化仍不是全 HIA 闭环。本轮已把实际 HIA 自举编译器接入 Agent 的对象文件生产路径，保留 whole_worker_self_hosted:false。

当前不成立的主张：整个 HIA 的绝对安全、所有程序性能超过 Rust/C++、同一份源码已能在全部电脑和手机完整运行、所有 native 分支的成果已经形成一个共同合格发布。

审计采用整仓受控文件清单、关键执行链源码复核、来源与发布契约、完整 CI 步骤、真实冷启动、独立最终字节验证及匹配性能测试。不宣称逐行审完每个历史分支。观察到超过一千个 Hepta 远端分支；不同分支的成功结果不能拼成一个不存在的完整版本。

## 精确版本、已完成合入及共同候选

已合入的共同 Hepta 源码为 [1775befa43cdb540e5083e4201cb906ad9ad28e8](https://github.com/TrillionniumFoundation/Hepta/pull/1269)，tree `bbbeb7a46971a24c865aeb847f33d11d6dce9456`。它继承 89028d51 的 leaf/immediate、HIA selfhost scalar shared、MCP 选择、Linux A64 与 Mac/Android 标量路径，并修复真实原生 CLI 后端/目标分派。1775 已通过自己的匹配源码 cold、原生 CLI、完整官方 push 及 PR Core、formal、NDU 检查，并由 #1269 合入 main，合并提交 `3a418e4cd05aab4fd255be9631b013bb2244eb31`。根审查者独立核对合并树与实际 PR 检查树完全一致。此前后端、三端和新 Agent 试验实际运行于冻结的 89028d51/tree `305d8545846ddbabdd9d759a038f41f1becb44ff`，其 3114 个受控文件在每组执行前后保持不变。这些观察保留原始源码身份，不能改标为 1775 全树重跑。精确清单包含 181 个 .hepta 文件和 201 个 hepta/ 生产 Python 模块；整个仓库的 1214 个 .py 也包括测试和工具。166 个 .hepta 位于 examples，但目录名称不决定其是否参与实际生产构建。以上均不是迁移完成率。

配套 [runtime #449](https://github.com/TrillionniumFoundation/hepta-runtime/pull/449) 的合格源码为 `b927111f0c2086d5c7a2ac2ff8b10b9d35732b1f`、tree `74b69169476bc46bcfff00640363e1a89c72c734`，两条联合门禁固定 Hepta 1775。原完整 CI [48870000397](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/48870000397) 已于 2026-12-11 22:00:24 UTC 完成 success，精确提交与实际预合并提交的全部 30/26 步成功。每条均运行 all-feature 2736 passed / 46 skipped、no-default 2691 passed / 34 skipped，以及原 release 构建、真实 JavaScript MCP 取消/恢复和背压检查；已有 skip 如实保留。common、audited、helper、hygiene 也全部成功。#449 已合入 main 为 `7f0d5f16ed0a44fd111e906aad73dbc7cf90ec0d`，根审查者核对其 tree 与 b927 和实际预合并 `802c5cc82f84cbdeeeaf1f4a7bfe2e7545363a73` 完全相同。[完整检查、原始日志 hash 与 artifact 记录](https://github.com/TrillionniumFoundation/hepta-runtime/blob/2d84698b51b5204a5db6e778e50c47d5f832e64c/docs/audit/2026-12-11-hia-b927-1775/full-ci.json)。

审计文档与保留证据由 [Hepta #1266](https://github.com/TrillionniumFoundation/Hepta/pull/1266) 合入 `3e96c3fd3fcce24c4a090012788d77ec8d42d34f`、tree `461e409b75200ff5fca28c94da662a0be1b6c497`；相对合格 main 3a418 仅有 53 个 docs/audit 与 docs/CURRENT 路径变化，无 compiler/sourceauthority、生产代码、workflow 或构建清单变更。该文档提交没有被冒称为旧 3114 文件全仓执行的源码身份。

677/890 的历史联合成功仍属于旧源码；677 原完整 run 48862502240 后被取消，不算完整成功。b927/1775 已取得自己的联合及完整资格。229 个 REA OPEN 属于另一套上游兼容清单，没有被改写为 HIA 已闭合。

**以下是已经合入的第一阶段历史；共同候选的完整 CI 与最终合入状态见末节。本机专项、模拟器及旧版本成功不替代共同版本资格。**

| 仓库 | 审计起点 | 已合入提交 | 已验证源树 |
| --- | --- | --- | --- |
| Hepta | b9c63fce45f2b85f7770c0c517dc485aee9fbab1 | 620f4f878adbb73327687b1d3c8511eb203bb721 | f5366c5e3e08edb91c5a73d9aff4f81e56b9d4c2 |
| hepta-runtime | cf704302a7375f9c8f137ba0db39c3fbacf6a436 | c00bc4d29a1d70e0ebeca0c276a2f1929b451681 | 85012dcc54c000f8659dfad3786eaeba38319082 |

Hepta 合并树与审查、CI 对象 d03dc0f22e3e32e91c664d377e284c5fb68640ba 完全相同；runtime 合并树与已验证的 8f4939d789af000971f9e2bb47bc7e5dd98483ec 相同。

Hepta 此树有 2,933 个受控文件、181 个 .hepta 文件。189 个 hepta/ 生产 Python 模块均经 AST 解析，无语法错误。runtime 起点有 5,359 个文件、561 个 Rust 文件。数量不是完成率。

已合并 [Hepta #1256](https://github.com/TrillionniumFoundation/Hepta/pull/1256) 与 [runtime #445](https://github.com/TrillionniumFoundation/hepta-runtime/pull/445)，包含前置 #1255/#444 的改进。Hepta 六次精确 head CI 全通过，native 作业 72 步和 source 作业 17 步无失败、无跳过步骤；runtime 七次 CI 全通过，包含精确 head、拟合并状态及联合门禁。步骤是否跳过与测试内部的平台 skip 是不同口径。

证据：[Hepta Core 48787853987](https://github.com/TrillionniumFoundation/Hepta/actions/runs/48787853987)、[formal 48787854005](https://github.com/TrillionniumFoundation/Hepta/actions/runs/48787854005)、[runtime CI 48806872483](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/48806872483)、[联合门禁 48806872396](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/48806872396)。结构化记录在同目录 JSON。

## 1. 独立语言与直接机器码后端

实际链路是 HIA/Core → 语义与资源检查 → canonical lowering 或显式机器计划 → x86-64 编码 → ELF 对象 → 必要时链接和装载。

关键源码：[hia_program_native.py](https://github.com/TrillionniumFoundation/Hepta/blob/1775befa43cdb540e5083e4201cb906ad9ad28e8/hepta/hia_program_native.py)、[hia_machine_x64.py](https://github.com/TrillionniumFoundation/Hepta/blob/1775befa43cdb540e5083e4201cb906ad9ad28e8/hepta/hia_machine_x64.py)、[hia_machine_elf.py](https://github.com/TrillionniumFoundation/Hepta/blob/1775befa43cdb540e5083e4201cb906ad9ad28e8/hepta/hia_machine_elf.py)、[hia_machine_plan.py](https://github.com/TrillionniumFoundation/Hepta/blob/1775befa43cdb540e5083e4201cb906ad9ad28e8/hepta/hia_machine_plan.py)。语言入口见 [HIA_AGENT_ASSEMBLY.md](https://github.com/TrillionniumFoundation/Hepta/blob/1775befa43cdb540e5083e4201cb906ad9ad28e8/docs/HIA_AGENT_ASSEMBLY.md) 与 [HIA_PROGRAM.md](https://github.com/TrillionniumFoundation/Hepta/blob/1775befa43cdb540e5083e4201cb906ad9ad28e8/docs/HIA_PROGRAM.md)。

对象路径无需先翻译为 C、Rust 或 LLVM IR，能由自有编码器直接产生机器字节。shared 输出可以另用 GNU ld/链接驱动；直接后端不等于没有链接器。链接后的布局、重定位和实际装载映像仍需验证。

SSA、块参数、借用、所有权和效果是高于硬件指令的抽象。一条操作展开为多条指令是合理设计，但必须公开其语义和 lowering，不能仅以“汇编器”名称省略代码生成正确性责任。

## 2. 自举与整套闭环

[hia_program_selfhost.py](https://github.com/TrillionniumFoundation/Hepta/blob/1775befa43cdb540e5083e4201cb906ad9ad28e8/hepta/hia_program_selfhost.py) 会运行固定身份的 HIA 编译器并使用实际 ELF 输出。仓库已有 selfhost、Core JSON frontend、机器编码、机器状态、Core lowering/emitter、对象构造等 HIA 源码与构建资源。

本轮在 ROG 对命名分支 hia-native-final-integration 的精确提交 3a14d407e174ac7e337b8325e851679f673673b4 重跑：

| 项目 | 实际观察 |
| --- | --- |
| 源码契约 | 通过 |
| cold 状态 | NATIVE_COLD_SELFHOST_REPLAY_PASS |
| profile | selfhost-core-linux-x86_64-v95-bounded-recursion |
| 外部命令时间 | 146.49 秒 |
| 原始额度 | 资格 180 秒、清理 3 秒，未放宽 |
| 原始三代 | B1 = B2 = B3 |
| 修改后三代 | M1 != M2 = M3，修改产物与原始产物不同 |
| source manifest / phases | 1,905 个成员 / 60 阶段 |
| 资格族 | 19 族，两组编译器均覆盖 |

cold v2 报告内部 wall_elapsed_ns 为 94,282,728,869；外部时间包含命令整体工作，二者口径不同。完整报告 SHA256 为 f274b0dd43f5888f773209bb50c06cece8dc1dab32f1fe21e2ae651168a13cde。

同一精确提交的历史默认安装、source/native 大门禁仍有失败和后续未执行。新通过的 cold gate 不能替代安装与业务资格。该命名分支也不是最新所有 native 候选的集合。

闭环应分别验收：编译器自行重建；完整后端所有者与原调用者；服务、journal、持久化和恢复；共同版本的真实安装、设备执行、升级与回退。当前只在限定层次有成功证据。

selfhost 契约仍有明确规模界限：128 函数、1,536 总块、8,192 指令、256 块/函数、16 参数和 1 MiB 资源区。扩大范围应推进模块化及独立编译，不能仅增加上限或删掉失败门禁。

### 整套闭环的具体剩余职责

1775 的正式契约 profile 为 `selfhost-core-linux-x86_64-v92p-native-closed-output-before-exec`。契约本身明确 `compiler_correctness_formally_proved:false`、`whole_HIA_language_self_hosted:false`，且支持声明不是执行证据。不能把另外 v95 分支的能力直接写进这一主线。

| 执行链 | 已有 HIA 负责的部分 | 仍保留的宿主职责 |
| --- | --- | --- |
| Core / composite 检查与 lowering | 多个来源绑定的类型、函数、构造器、任务和模块内核，可显式选择 | 输入快照、对象物化、部分公共验证入口、缓存、分配、安装及默认选择 |
| Agent journal / budget / slot | 请求身份、冲突/重放/unknown 决策、成本算术、阶段确认与状态转换 | 实际 SQLite 语句和持久化、连接/文件身份、进程执行与确认终止 |
| 资源释放与退役 | 单次 effect/observation claim、身份核对与至多一次 release 决策 | 真正 loader/foreign handle/syscall、跨代转移、时间戳/锁；此 retirement owner 的 durable recovery 和 installed-release GC 仍为 false |
| 程序发射和调用 | 真实 HIA 编译器输出有限对象，显式 shared 可独立验证后发布 | 公开 admission/协议、链接及装载环境、文件 custody；shared evaluate/adopt 仍未开放 |
| 最终字节证明 | 具体 Core 到最终字节的五项有限义务 | Python Core/x86/ELF/checker、Z3 与 OS/硬件假设；不是 HIA 编译器自身的完整机器证明 |

因此下一步应按这些实际职责逐项替换，并在原调用者和失败/恢复条件下验收，不能先删除 Python/Rust 文件再宣布闭环。完整、逐字段的声明清单见 [1775 负责范围与宿主边界](HIA_DECLARED_CLOSURE_BOUNDARIES_1775_38B4.json)；这里的分类是审计整理，不是把声明当作运行资格。

另须区分 runtime 的两种清单：真正的 HIA family contract 是 11 个工具；REA 6.8.0 compatibility ledger 属于另一套上游接口映射。报告提到其 229 个 OPEN 仅用于说明此次正常重生没有改写原状态，**不是 HIA 自举还剩 229 项的完成率统计**。

## 3. Agent 接入与 contextual 优化

runtime 已有 11 个工具：hia_describe、hia_artifact、hia_read、hia_context、hia_inspect、hia_candidate、hia_verify、hia_emit、hia_evaluate、hia_adopt、hia_rollback。

新合入的 producer 使用管理员固定的 manifest + SHA256，绑定可执行文件、源文件、cold report 和请求身份；Agent 不可通过参数随意选择编译器路径。重放保留原请求所有权，完成重放不重复编译。源码复核确认原始期限贯穿准备、编译、检查与发布，未删减原有调用者或替换对照。

第一阶段合入的默认 selfhost Agent object profile（新 shared 选择保持该默认）：

| 属性 | 边界 |
| --- | --- |
| 输入 | 显式 primitive Core v8 |
| 输出 | Linux x86-64 canonical ELF object |
| 导出 | ≤16 非 unit 标量参数，零或一个标量/unit 结果 |
| Python 编码器后备 | 无 |
| shared、evaluate、adopt | 默认 object profile 不支持；新显式 shared 选择见下文 |
| 自选机器计划、foreign buffer | 此 profile 不支持 |
| 整个 worker 自举 | false |
| 重生成相同对象即独立正确性证明 | 否 |

实现见 [hia_compiler_producer.py](https://github.com/TrillionniumFoundation/Hepta/blob/1775befa43cdb540e5083e4201cb906ad9ad28e8/hepta/hia_compiler_producer.py)。实际联合门禁使用同源 cold B3、MCP/SSH 发射、公开 CLI 对象逐字节比较，再由单独标识的 C consumer 链接并执行全部 256 个 u8 identity 输入。consumer 链接不能计入“对象产生无需链接器”的阶段。

共同候选新增管理员显式选择的 `selfhost-scalar-shared-v1`：primitive v8、一个 u8 参数及结果、一个直线块、至多 64 操作、无导入及借用。实际 HIA 编译器产生 object，GNU ld 产生 shared，独立检查器读取实际 object/final 字节完成五项有限义务后才发布。后续 `hia_verify(lowering_refinement)` 对同一产物重新求解并保留新查询。该选择未开放 evaluate/adopt，构建回执明确 `native_execution_observed:false`；独立 consumer 执行证据另行记录。它既不是宽标量 shared，也不是 leaf producer。

该 profile 是管理员配置，不是 Agent 的一次 tool 参数。原 object 默认继续省略新字段；改变 delivery 会改变 profile/request 身份。source manifest、catalog、实际 Rust router 描述及 fixed argv 必须同时一致。

Agent 应从版本化发现资源学习当前语法、目标、ABI、例子、错误及证明边界；冻结上下文和预算后，提交源码/补丁及显式计划，再验证、发射、独立检查真实字节、测量与采用。MCP schema 能传递知识，不证明模型必然学会。本轮已经完成一个独立新上下文 Agent 的真实发现、首次写码、发射、证明及下游执行试验，详见末节；它只关闭这一个有限用例，不构成一般学习能力定理。

算法、布局、融合、切块、内联、向量化及寄存器选择可放到 Agent 层；后端仍负责合法指令、ABI、重定位与确定性输出。可信边界应让 Agent 提出候选，让独立检查器判断具体性质。

建议区分三个接口层：可移植 Core 表达算法；显式机器计划表达目标寄存器、调度与布局；确定性汇编器按已验证计划编码。Agent 接触机器后端意味着拥有可发现、可验证的发射接口，不意味着越过语义、ABI 和预算检查执行任意 bytes。MCP 是调用协议，本地工具/API 同样可以承载这些能力。

建议收敛到以下职责关系；这不是所有节点已完成 HIA 自举的声明：

```mermaid
flowchart TD
  D["MCP：语法、目标与证明范围"] --> A["Agent：源码与显式计划"]
  N["NDU：宏观动作与预算建议"] -.-> A
  A --> C["Core 类型、资源与效果检查"]
  C --> P["确定性代码生成"]
  P --> O["对象及最终机器码"]
  O --> V["独立最终字节验证"]
  V --> L["授权消费者：装载绑定与运行"]
  L -->|"实际结果与完整成本"| N
  C -->|"诊断"| A
  V -->|"拒绝或未证明"| A
```

“优化完全由 Agent 完成”与“汇编器自动全局优化”是两种责任分配。若保持前者，后端不做隐式盈利性优化，Agent 提出全程序变换，以独立等价检查和目标机测量筛选。若后端仍做寄存器分配、指令选择或布局优化，必须公开其规则及验证范围；命名为汇编器不会减少代码生成责任。

## 4. NDU 优化宏观行为

[hia_agent_macro_discovery.py](https://github.com/TrillionniumFoundation/Hepta/blob/1775befa43cdb540e5083e4201cb906ad9ad28e8/hepta/hia_agent_macro_discovery.py) 与 [HIA_AGENT_MACRO_POLICY.md](https://github.com/TrillionniumFoundation/Hepta/blob/1775befa43cdb540e5083e4201cb906ad9ad28e8/docs/HIA_AGENT_MACRO_POLICY.md) 表明当前 NDU 是显式调用者侧建议：mcp_tool_registered、implicit_compiler_optimization、learned_macro_dynamics 和 recursive_utility_evaluated 均为 false。缺少 native bridge 时返回 BLOCKED，不以普通规划器冒充 NDU。

可建议的动作包含发现、提案、验证、发射、测量、采用、使用、回退和停止。实际工具仍拥有证明、预算、权限及状态检查。一次成功建议不等于代码性能或业务收益改善。

建议优化总成本：

T_total = T_model + T_search + T_verify + T_emit + T_measure + T_adopt + N × T_runtime。

只有 N × (T_baseline − T_candidate) 大于额外优化成本时，更快的代码才可能收回成本。失败尝试、回退、数据搬运和上下文重建也应计入。N 是实际或明确标记的预测使用次数，不能将预测提前记为收益。

预期调用次数与实际调用次数分开记录。比较 fixed、greedy、普通规划器与 NDU 时，应保持同一 Agent、同样初始预算、同任务、完整候选信息与全部失败成本，并验证实际下游使用。普通精确 argmin 选择相同且更便宜时，应保留这个结果。通过删减普通对照或把未知成本写成零不能证明 NDU 有益。

历史 [NDU strong control](https://github.com/TrillionniumFoundation/Hepta/blob/1775befa43cdb540e5083e4201cb906ad9ad28e8/docs/HIA_NDU_STRONG_CONTROL_20261107.md) 已采用枚举全部已披露有限计划的普通对照，并保留 incumbent 在成本相等时获胜。旧 16 个 NDU 决策都与该规则一致，但每个状态只有一个候选。后来的真实 provider campaign 中，Fixed/Greedy/Ordinary/NDU 分别只交付 2/7/6/7 个正确任务（各计划 8 个）；所有组均未完整交付。尽管原始耗时不同，`economic_benefit_established` 仍为 false，结论为 HOLD。这些是历史证据，不是当前共同源码的新测量。

## 5. Verifier、安全性及 Rust 比较

当前 [hia_safe_core.py](https://github.com/TrillionniumFoundation/Hepta/blob/1775befa43cdb540e5083e4201cb906ad9ad28e8/hepta/hia_safe_core.py) 的独立模型检查最终链接机器字节，覆盖全部允许输入的 return/abort、调用者内存效果、内存界限与 SysV 寄存器/栈保存。检查的是具体最终产物，不只是源代码哈希。

主线范围是无符号、无环、单 borrowed range 的小 profile：1 函数、≤16 块、≤64 操作、6 ABI 参数字、1 借用区间，以及明确的栈、机器路径和文本界限。v2 添加 u16 等有限范围，不能推广为所有 HIA 程序。

源码明确以下主张为 false：

- machine_checked_isa_refinement_proved；
- python_checker_soundness_proved；
- foreign_pointer_provenance_or_liveness_proved；
- whole_language_soundness_proved；
- timing_or_side_channels_proved。

可信假设仍含调用者提供有效存活分配和栈、独立 Core/x86/ELF 模型、固定 Z3、装载器、系统和硬件行为。现有 Lean 文件证明其明确模型中的定理，并不自动证明全部 Python、Z3、ELF 装载器或完整 CPU ISA。

一个小程序若通过全部输入功能正确性与最终机器 refinement 检查，可以得到比通常 Rust 类型检查更多的功能语义保证。这不等于整个 HIA 的内存、并发、FFI、库、设备和异常恢复整体优于 Rust。比较必须说明程序范围、性质、假设和最终执行对象。

Rust 也能叠加形式化工具，不能把 HIA 的专门证明与 Rust 的普通类型检查混为整个语言的公平比较。[Verus](https://verus-lang.github.io/verus/guide/) 面向 Rust 系统代码的功能正确性证明，同时公开不证明自身 verifier 和 Rust/LLVM 编译器的范围；[Kani](https://model-checking.github.io/kani/) 通过模型检查验证安全性和用户性质，并保留资源耗尽及语言特性限制。应比较同一性质、相同输入范围、相同环境假设和最终执行对象。

合理路线是公开形式语义；保持 Agent 为不可信提案者；独立解析及验证最终产物；绑定源码、实际字节、目标、检查器与假设；装载后绑定实际内存映像；逐步证明检查器实现与模型的对应关系。超时、unknown、超出 profile 均不得标成已证明。

证明工程可依次收敛为：冻结一个明确的 Core/ISA/内存模型；证明独立 decoder、语义模型及检查器实现的对应关系；将调用和模块间 ABI 作为组合证明的契约；对可验证的 solver 结果保留独立可检查证书；最后扩展并发、异常、FFI 和设备边界。这里的目标是缩小并明确可信基，不是声称能删除所有可信假设。仅证明一个抽象 Lean 模型，或从相同编译器重复生成相同字节，都没有完成检查器实现健全性的证明。

“绝对安全”不能成为无范围的验收口号。形式化证明总有规格与前提；错误需求、未建模并发/中断、硬件故障和侧信道不会因有 verifier 自动消失。seL4 公开其硬件、启动等假设，CompCert 也证明明确的语义保持范围，而非全部外围环境。

参考：[seL4 assumptions](https://sel4.systems/Verification/assumptions.html)、[CompCert manual](https://compcert.org/man/manual001.html)、[Rust undefined behavior](https://doc.rust-lang.org/stable/reference/behavior-considered-undefined.html)。

## 6. 性能结论与本轮候选

目前 canonical 后端采用保守栈槽和包装调用约定；v3/v4 只提供限定的显式选择。它不是具备成熟跨模块、自动向量化与完整寄存器分配的通用全局优化器。直接产生机器码不会自动快于 C++/Rust。

本轮已停止重复开发尚未验证的 v5 广义叶函数原型，保留其证据但不发布，转向已有独立验证的 pure-u8 leaf 路线。该路线可去掉包装、栈帧和 spill，范围仍是窄小标量程序。不能从一个 affine kernel 推出所有程序均更快。

合入前必须满足相同功能/ABI、全部允许输入与实际全返回寄存器检查、独立最终对象/装载字节验证、相同 CPU/编译选项、配对测量、原始样本和完整 C/Rust 对照。证明、模型调用、搜索与编译成本应单独披露。

本轮检查发现 #1263 的 push Core CI 通过，但 pull-request Core CI 失败；只选绿色记录会掩盖问题。#1259/#1262 的当前精确 head 全套 CI 通过，仍须核对共同源版本和整合结果。后续实测与修复记录追加在本报告同一文件。

## 7. 跨平台：一份源码与不同目标产物

源语义与目标实现应分离。同一份可移植源码可以针对多个目标生成不同二进制；不能把一份 x86-64 ELF 当成 Apple Mach-O、Android A64 或 Windows PE。

| 设备 | 必须验证的环节 | 当前判断 |
| --- | --- | --- |
| Linux x86-64 电脑 | SysV、ELF、Linux 接口、装载和证明 | 主线主要路径 |
| Linux AArch64 | A64 编码、AAPCS64、ELF、系统接口、最终机器模型 | 共同候选的 hosted v1–v8 路径；467 个 QEMU 用例及 34 条 Clang 编码对照，非 HIA 自举 A64 后端 |
| Apple Silicon Mac | A64、Darwin ABI、Mach-O、SDK/链接、真实执行 | 同一 89028d51 源码、11 个标量程序、868 次真机调用通过；仍为 hosted 窄 profile |
| Android 手机 | arm64-v8a、Android ABI、Bionic/NDK/JNI 或明确入口、生命周期及真机 | 同一 89028d51 的 11 个程序在 Razr 真机 868 次调用通过；整套运行时及 App 生命周期未闭合 |
| Windows | Win64/ARM64 ABI、PE/COFF、系统/装载接口 | 不能从 Linux x64 成功推导 |
| GPU/NPU | 设备代码与对应 runtime/SDK | 与 CPU A64 后端分开完成 |

本轮 Android #1261 曾出现专项/native 成功而完整 source 门禁失败：两个生产模块被错误列入显式 bootstrap 清单。共同候选保留原检查，修正来源分类；生产模块仍由自动 production closure 完整散列，未从 source authority 移除。89028d51 的 source CI 已通过。

三端使用同一 3114 个完整源码文件、22 份固定 fixture、11 个程序，各执行 868 次，共 2604 次原生调用。每次原执行只运行一次；独立复核只重算结果和散列。Linux 本组未额外观察整数 ABI、装载字节及映射权限；Mac 三项均观察，权限为 RX；Android 观察整数 ABI 和装载字节，未观察映射权限。三者均未证明完整 ABI、FP/SIMD、系统调用、HIA-owned A64 或跨平台 MCP。详见 [逐平台公开摘要](evidence/final-89028d51/PLATFORM_SUMMARY.json)。

公开 hosted API 可显式选择 `aarch64-direct`、`macos-arm64-scalar-object-hosted` 或 `android-arm64-scalar-object-hosted`。既有 Agent target profile 及 selfhost x64 producer 不能因这些独立 API 存在就视为支持全部目标。

QEMU 运行是有价值的 ISA/ABI 证据，不等于物理手机验收。Clang 编码对照说明被测指令与参考一致，不证明整个语言、系统调用或生产运行时。手机 GPU/NPU 也不会因为 CPU 是 AArch64 就自动获得支持。

参考：[Android NDK ABI](https://developer.android.com/ndk/guides/abis)。

## 8. 当前生产部署与新主线分开判断

历史 hia_describe 请求返回 publication_invalid 并引用过去失败的任务。今天从真实配置的解释器和源码目录执行新的只读 --installation-manifest，worker/backend/catalog 三项身份与配置匹配；源码树和已安装 runtime 二进制身份也匹配。

因此不能把历史 exit 127 误报为今天仍缺少解释器。现有生产元组仍是旧版本，不能据此声称新主线 selfhost producer 已经部署。本轮未更改生产配置，未覆盖历史失败/未知任务的原所有权。

生产升级应先建立版本化安装候选，保留 source/backend/catalog/producer 一致的 pins、真实请求、完整业务与恢复、回退证据，再做明确切换。消除旧失败记录不构成升级验证。

## 9. 下一步与关闭标准

| 优先级 | 工作 | 关闭标准 |
| --- | --- | --- |
| P0 | 一个共同的原生发布版本 | 同一源码通过 cold、全部原调用者、实际 pip/CLI 安装、worker、持久化及恢复 |
| P0 | 自举 Agent 产物链 | object/shared、独立最终字节、真实执行，再扩展 evaluate/adopt/rollback |
| P0 | 来源清单与发布分类 | production/bootstrap/调用者集合准确；不以更新 hash 隐藏未完成迁移 |
| P1 | 可验证低开销后端 | 先证明 leaf，再扩展 CFG、循环、SIMD、多函数，完整匹配对照验证净收益 |
| P1 | 跨平台统一接口 | 共同源码与 target profile，Linux A64/Mac/Android 各有实际执行与目标验证 |
| P1 | 证明范围及可信基 | 扩展调用、循环、内存、并发的具体性质并验证 checker 健全性 |
| P1 | 扩展已完成的单任务 Agent 验收 | 覆盖诊断修复、多个任务/目标与实际生命周期；保留失败和完整成本，未知费用不计为零 |
| P2 | NDU 宏观收益 | 同 Agent/预算/任务、强普通对照及真实下游运行，累计成本或成功率改善 |
| P2 | GPU/NPU 与完整设备运行时 | 单独设计、编译、安装、调度及真机验收 |

所有 blocker 的关闭必须对应这些可检查标准。native 目录名、测试数量、分散分支各自通过或编译器能编译自身，都不能替代整个产品闭环。

本报告不把形式化证明中不可消除的公开假设伪装成可用“多跑测试”关闭的缺陷，也不把当前尚未完成的工程任务写成已解决。

## 本轮后续整合记录

本节与同目录 JSON 持续按精确提交和实际结果更新，保留一份最终报告。通过资格的整合和文档修复按真实合并提交记录；独立后继保留各自资格状态。

### 已合入叶函数基础（本轮）

[Hepta #1259](https://github.com/TrillionniumFoundation/Hepta/pull/1259) 已经 source review、精确 head CI 和本轮独立测试复核后合入，提交 52e770dcd62d4a8a85a773c561aa103598d387ed。新增的是明确、可独立验证的 pure-u8 leaf 路线，不是隐式全局优化器。后续 immediate 与 selfhost shared 两个 sibling 候选在共同版本整合和完整资格验证中。

### 新的匹配性能证据与容量复核

ROG 的 AMD Ryzen AI MAX+ 395 上，固定 CPU 31；GCC 15.2.0 -O3/-flto 与 Rust 1.100.0 opt-level=3/fat LTO 使用同一个 C u8 调用 ABI。31 轮，每轮每路线 200 万调用；先检查全部 256 个输入。六个 HIA 映像都新鲜执行有限模型中的最终 ELF 证明，并各做 1024 次 sealed/full-RAX 观察。

| 路线 | 中位 ns/调用 | 配对时间比 / C++ | 配对时间比 / Rust |
| --- | ---: | ---: | ---: |
| canonical add | 3.0147 | 2.0113 | 2.0108 |
| canonical mul | 2.8383 | 1.8704 | 1.8713 |
| 显式 v4 | 2.8284 | 1.8605 | 1.8621 |
| leaf v1 | 1.5199 | 1.00029 | 1.00310 |
| leaf v2 | 1.5214 | 0.99981 | 1.00410 |
| C++ | 1.5222 | 1.0000 | 1.00166 |
| Rust | 1.5192 | 0.99834 | 1.0000 |

时间比是逐轮配对比值的中位数，不是两个总体中位数相除。leaf v1/C++ 的 bootstrap 95% 区间为 [0.99773, 1.00262]，leaf v1/Rust 为 [0.99864, 1.00501]；leaf v2 对两者的区间同样跨过 1。该小函数测得相近，未证明普遍超越 C++/Rust，也不是预先定义等效界限的正式等效性检验。

CPU 固定但没有独占，频率及其他任务未控制；间接调用开销占比高。上述 ns 不包含模型、搜索、证明和部署成本。C/Rust 的窄 ABI 不要求完整 RAX 规范化，HIA 额外保证及观察了该性质。原始精确源码为 c9f3ca809e96df6832f797cce9139e970fd787dc。

必须区分这三条产物路线：

| 路线 | 构建时所有者 | Agent/优化边界 |
| --- | --- | --- |
| 既有 direct canonical/v1–v4 | Python 托管的直接编码器，可选 HIA helpers | 既有 MCP 有对应有限机器计划与生命周期 |
| 本轮 HIA selfhost producer | 实际 HIA 编译器，Python/Rust 协调 | 默认 v8 canonical object；共同候选另有显式纯 u8 shared 选择，仍无 leaf 计划 |
| 新 pure-u8 leaf | Python 托管的独立显式 producer | 独立 API；不是 MCP 默认或 HIA selfhost producer |

所有路线的最终对象都可以是原生机器码，但这不代表构建时整个后端都已经由 HIA 承担。把低开销 leaf 移入 HIA 自举编译器并通过公开工具选择，仍是明确工作项。

重新装配当前未改的 selfhost.hepta（466,227 字节，SHA256 388b182e42675f11435867dd99520e9452a4ff48e23c0766a3952b662acc7627）得到 125/128 函数、1470/1536 块、8136/8192 操作，剩余 56 操作。下一步优先模块化及独立编译，保留既有资源契约。

### 独立 selfhost shared API 的真实执行记录

精确源码 5b1b200fed0dfeea2a7aa6d666f31cbfafbfc255 上，使用本轮同源冷启动 B3 与新生成的 compiler manifest：9/9 程序完成真实编译、GNU 链接、45 项独立 SMT 义务和 9216 次完整 RAX/装载字节观察，全部通过；2942 个受控文件前后清单一致，所有者 exit 0 且清理完成。命令实际约 2.032 秒，原始 180+3 秒额度未改。这只验证该 standalone pure-u8 API，不转移到另一提交、宽 profile、MCP 或生产部署。

公开摘要：[HIA_SELFHOST_SHARED_ACTUAL_20261211_38B4.json](HIA_SELFHOST_SHARED_ACTUAL_20261211_38B4.json)。容量双重见证：[HIA_SELFHOST_CAPACITY_20261211_38B4.json](HIA_SELFHOST_CAPACITY_20261211_38B4.json)。

[匹配性能可复核证据](https://github.com/TrillionniumFoundation/Hepta/tree/25c565627d74893583af8048899df6dd1330dd0a/docs/evidence/hia-audit-20261211/leaf-affine) 保留样本、命令、独立证明查询及产物 hex。公开文件明确是移除私有路径后的衍生件，原 capture 身份另行记录；它们不是未经改动的原始回执。121 个性能证据文件没有进入 compiler/bootstrap source authority。

原 #1263 超时记录中，B1=B2=B3 及修改后收敛产物实际上已经生成；之后整套资格阶段触及 180 秒且缺少最终成功报告。准确结论是完整资格未完成，而不是编译器没有生成 B3。


### 最终共同 Hepta 树的新鲜后端资格

精确源码 `89028d51093ad1f2aa4010bda62d7ae2c4285cb6`（tree `305d8545846ddbabdd9d759a038f41f1becb44ff`）在原始 180 秒资格 + 3 秒清理界限内完成 source-only 冷启动：11/11，内部 5049/5049，约 77.196 秒。B1=B2=B3 的 SHA256 为 `bfd603dd2b40974d2083b567b4295fb3975938da8435dd636514fc197c485de0`；修改后的 M2=M3 且与原始产物不同。完整 3114 文件清单前后相同。

同一次新鲜 B3 生成新 compiler manifest，随后完成 9/9 selfhost shared 程序、45 项原始 SMT 义务、9216 次完整 RAX/装载字节观察。原生编码/leaf 回归 132/132、shared/object/CLI/wheel 回归 31/31，均零跳过。968 个 source authority 成员加契约文件形成 969 成员 cold export；121 个性能证据文件没有进入 authority。

证据：[最终后端摘要](evidence/final-89028d51/PUBLIC_SUMMARY.json)、[容量见证](evidence/final-89028d51/PUBLIC_SELFHOST_CAPACITY.json)、[132 项测试原始日志的公开路径替换版](evidence/final-89028d51/primitive-leaf-tests.public.log)、[31 项日志的公开路径替换版](evidence/final-89028d51/shared-public-build-tests.public.log)。公开摘要清楚标记路径替换，原始 capture 身份另行保留；这些公开件不是新的 proof receipt。该项未重用旧 cold，也没有重新测量或重标记 c9f3 的性能数据。

### 原失败与真实修复

- runtime catalog 使用条件 schema 的 `else`，旧 Rust validator 不支持，导致 catalog 初始化失败。新增正确的 if/then/else 选择与两分支递归词汇检查；缺少 if 时不施加 then/else。保留未知关键词拒绝及原 object 默认，独立复核未发现该范围的阻断。
- runtime `01735f0e` 的完整本机 all-features suite 为 2735 成功 / 1 失败，另有 46 平台跳过；原 helper CI 的 49 项为 48 成功 / 1 失败。实际 Rust router 的 hia_emit 描述仍为 object-only，与新 catalog 不一致。两条真实 MCP/SSH 联合门禁也在该 catalog 检查处停止，尚未进入 worker 场景。修复 `934682cb` 只同步这一注册说明，保留原断言和完整失败。早先 47 项专项未包含 router 集成检查，不能称整套通过。
- Hepta #1268 的旧 cold CI 保留 `QUALIFICATION_TIMEOUT`：原 180+3 秒，returncode -9，6/11，清理完成；未放宽额度。最终 890 的 GitHub 对应 cold 步骤与本机全新 cold 均成功，890 的后续原 CLI 失败继续保留，1775 通过完整修复门禁后合入。
- #1264 曾因 sdist 漏发 shared guide 失败，已补入 MANIFEST.in 并保留原安装资源检查；#1261 的来源分类修复如上。修复没有删除原断言或用合成数据替换实际执行。

### 最终整合状态

Hepta 的共同源码已通过完整原始 CI，并由 #1269 合入 `3a418e4c…`，合并树与测试树相同。Runtime b927 的共同/审计/helper 及精确提交完整 Rust 检查已成功；合并预览的完整流程仍在执行。容量模块 c391 保留本地 names 失败与官方 180 秒超时，后继正在修复。shared 执行闭环已另开实施，尚未取得资格。所有旧失败和原 source pins 保留。生产配置未改；整个 worker 全 HIA 自举、完整 A64 selfhost/ISA 证明、GPU/NPU、通用性能领先和 NDU 净收益仍未由本轮有限结果证明。

### 容量模块候选 c391：已发布，匹配资格进行中

原始只读清单发现 `f33/keyword` 使用 584 条指令、49 个块，只有 `f30/next_token` 调用；原 compiler 为 125 函数 / 1470 块 / 8136 操作，距 128 / 1536 / 8192 上限只剩 3 / 66 / 56。本轮已经把方案实现并推送为独立 [PR #1274](https://github.com/TrillionniumFoundation/Hepta/pull/1274)，精确提交 `c39158c1c50959d364aba2b7dc41b9ac8b8f6035`、tree `78304618db4c5a196317a383796377d0becc4914`，基于 1775，尚未替换默认 producer。

三个真实 HIA 映像分别承担关键词表初始化、语义编译及打包。固定原生入口检查三个 buffer 的长度、地址加法及非重叠后，只清除工作区前 1 MiB，先调用 initializer，再调用 semantic；中间不清除表。查表逐项比较长度和四个完整 u64，不用哈希碰撞或源码指纹代替语义。98 个关键词及 token 300–397 保留。

新 semantic 的实际静态计数是 **125 函数 / 1457 块 / 7749 操作**，净释放 **13 个块、387 条操作**，剩余 3 / 79 / 443；initializer 为 8 / 13 / 1639，三格式 packer 为 10 / 49 / 760。没有提高原资源上限，也没有解除 128 函数上限。多一次表初始化与查找有成本，不能把容量减少当作性能提升。

独立审查发现并修复两个实际 ABI 差异：新入口最初拒绝大于 1 MiB 的合法工作区；最初又把源码上限检查放到工作区检查之前，改变多个长度同时非法时的首个返回状态。冻结的 c391 已采用工作区小于下限才拒绝，并保持“工作区不足 → 源码过长 → 输出过长”顺序。开发期真实对照覆盖七种非法组合、旧新各一次，以及两次较大工作区和 64 字节 tail 哨兵；最终资格仍需在冻结源码上重新取得。

新的 build/qualification 入口要求匹配当前 source manifest 的完整 cold 报告；分别固定三个组件及 bundle 的来源和字节。flat、ELF object、Linux syscall executable 三种包装使用同一组合，ET_EXEC 的完整固定前缀和实际组件体逐代绑定。结构校验只证明初始化协议与范围，**不能认证任意被篡改的合法结构表**；完整入口依赖固定 initializer 与私有、无外部并发修改的工作区。裸 semantic 映像不是完整编译器。

c391 原尝试保留 17 个旧测试族，另适配 ELF/CLI；实际失败随后揭示 names 也包含单体 own-source 假设。后继必须保留 16 个可直接复用的族，并对 names、ELF、CLI 做完整组件感知适配，仍覆盖原 19 族。资格必须取得 B1/B2/B3、修改后三代的因果性、原错误/容量/输入输出约束及 180+3 秒的进程所有权限制。**目前仍是独立候选：默认 classic cold、Core JSON manifest、Agent/MCP producer 均未切换，完整模块资格与官方 CI 不能记为已经通过。**

冻结 c391 的原 cold 已通过：11/11 外层、5049/5049 内部，78.141595 秒，3127 个受控文件前后完全相同，报告 SHA256 `aa3b86fcada386d53117d66a00f43d116275895d804de1db1ee86c60e68b031d`。随后第一次完整模块资格真实失败，原始 180+3 秒限制未改且清理完整；5125 项内部检查中 10 项失败，分别是 names 测试族原始/修改组的 alpha/module R1/R2 八项，以及两个族状态。内部报告 SHA256 `4e99f736edeb6491b4a65eced04840e115ba292c3e3a0f2b79c22298aa1c0ae8`，外层报告 `75b0b2e3115fd9d23be6df483c8138d60616d997fc42b033b7ccf4d501cfde9d`。根因已定位：旧 names helper 硬读单体 selfhost.hepta，phase 没有使用传入的 semantic source，所以 R1/R2 重建旧单体却与新 bundle 比较；此前通过的 alpha ELF 路径也只覆盖旧单体。必须补上组件感知的真实改名与重组链，不能仅替换期待哈希。原失败完整保留。

[冻结候选设计与公开入口](https://github.com/TrillionniumFoundation/Hepta/blob/c39158c1c50959d364aba2b7dc41b9ac8b8f6035/docs/HIA_SELFHOST_KEYWORD_MODULES_V1.md)。原始只读 [方案](evidence/selfhost-capacity-89028d51/PROPOSAL.md)、[预算](evidence/selfhost-capacity-89028d51/proposal.json) 和 [125 函数调用清单](evidence/selfhost-capacity-89028d51/function-index.json) 保留为实施前证据。


官方 c391 PR Core 48878522660 还出现独立的 180 秒超时，source 21 个步骤成功，native 在新模块资格步骤失败并完整清理。专用 artifact `16571706058`（44,570,687 字节，SHA256 `22feb240adefdf5629b53d082e16c54f1ea8ab22e50ab4619d9bd03225f351c0`）保留 28 个已结束的 family 进程报告；截止时 multi 两组仍执行，剩余族及后续 ELF/CLI 未完成。六代实际编译回执合计约 9.3 秒，不能把全部超时归因于自举发射。源码和原始时序显示新候选同步封存占用测试槽位、ELF/CLI 又在队列后串行执行；旧主线已有一个归档线程、最多两个待封存阶段以及两名测试 worker 的有界方案。后继优先恢复该调度与完整归档约束，原 180+3 秒和测试库存保持。过程退出不等于该族通过；names 的原失败仍独立保留。详见 [官方超时及阶段证据](evidence/selfhost-capacity-c391/ORIGINAL_CI_TIMEOUT.json)。

### 已合入的安装清单说明修复

[runtime #447](https://github.com/TrillionniumFoundation/hepta-runtime/pull/447) 的原始完整 exact/prospective CI [48848026607](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/48848026607) 均成功后，已合入 `5953493e7da60a2b1a8c3a0675162a4766a01fce`。该变更只修正文档：worker pin 覆盖生产模块、完整发现资源和列举的 native/build/package 资源，不能只用 catalog 加两份简介文档重建。

### 配套 677 / 890 的真实联合观察

runtime `6774115f` 对 Hepta `89028d51` 的 [common](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/48862502257)、[audited](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/48862502129) 及 [49 项两配置 helper](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/48862502264) 均通过。原 object 实际 MCP/公开 CLI 字节相同并经独立 C consumer 执行 256 个输入；新 shared 场景保留独立最终字节证明、查询和实际 object/final 捕获，但没有调用其 shared 函数。该联合成功不能替代 Hepta 完整 CLI 作业，后者发现的平台 route 缺陷后来由 1775 的完整原门禁重新验证并合入。677 的完整 Rust 运行后来被取消；它的历史联合成功不替代新 b927 的完整资格。

### 原生 CLI 修复候选 1775 的匹配资格

890 的 exact push 和 PR 完整 Core native 作业均在原生 15 动作 CLI 检查失败。问题包括帮助/choices、HIA continuation 仅区分 native/selfhost，以及 foreign build 没有传递 target。原始失败记录保留；1775 是另外的修复提交。

1775 同步了实际 HIA 控制与格式源码、明确平台分派，并传递 kind/target。原 20 项 CLI 测试全保留，加入 3 项实际对象架构、冲突目标和 selected-native 拒绝检查。匹配源码 cold 为 11/11、嵌套 5049/5049，80.755 秒，保留原 180+3 秒；原 CLI gate 为 23 项、0 skip、8.879 秒。3114 个文件执行前后不变。source authority 仍为 968 个成员，只有 8 项 hash 改变，另有正常重生的契约文件；后端、selfhost 编译器、Core API 和 Agent 服务代码未改。

这组本地 CLI 使用 CPython 3.14.4；官方完整 CI 已在自身 3.14.10 环境通过 push 及原 PR 门禁，见末节真实合入记录。实际发射的 ELF/Mach-O machine 字段已检查，但不是新的 ARM 真机调用。所有 hosted ARM 后端在 selected native manifest 环境下继续拒绝。公开证据：[1775 摘要](evidence/cli-platform-sync-1775befa/PUBLIC_SUMMARY.json)、[8 项来源差量](evidence/cli-platform-sync-1775befa/PUBLIC_SOURCE_AUTHORITY_DIFF.json)、[本地环境](evidence/cli-platform-sync-1775befa/PUBLIC_ENVIRONMENT.json)、[CLI 原始日志](evidence/cli-platform-sync-1775befa/cli-native-tests.public.log)。

### 独立新上下文 Agent：一次实际闭环

本轮启动全新会话上下文的 Agent，只提供目标函数 `((x XOR 90) + 17) mod 256`、固定 facade 入口和 30 分钟/60 调用预算，没有提供 HIA 语法或程序模板。它通过实际 Runtime 的 tools/list 与公开资源学习语法，第一次候选即通过，完成 HIA 自举发射、GNU 链接和独立 supplied-byte 证明。实际为 53 次 facade 调用、743 秒、1 个候选，无预算重置。根代理从保留记录独立复核到 1 次列表、26 accepted 和同身份的 26 completed；每次参数原样转发。

该试验冻结 Hepta 89028d51 与 Runtime 6774115f。MCP 保留 Core 637 字节、对象 888 字节、共享 ELF 13176 字节。实际 compiler provenance 区分原编译器 B3 `bfd603…` 与包含 Core JSON 前端、打包器的可执行 bundle `f7cb758…`；回执记录编译器以 sealed memfd 执行，未调用 Python emitter、LLVM 或外部汇编器。

Agent 自己未执行函数。根代理随后另行读取这三个确切产物，不重编译、不重链接；重新求解五项最终字节义务，以独立数学 oracle 检查全部 256 个 Core 输入，并对四组参数高位组合执行 1024 次完整 RAX 调用。sealed 文件字节及实际 RX 映射前后相同，3114 个源码文件前后相同，库与描述符关闭。该消费者约 0.630 秒，原 120 秒额度未改。

试验保留了一个不完整分页 JSON 的本地解析错误，以及至少 4 次 transport read 错误；后者精确总数未知，不能伪装为零或精确统计。只重读原任务字节范围，没有重启业务身份。模型 token、费用与完整外部成本未知。这里的新上下文不是模型先验知识/权重或完整工具能力隔离的证明；单个纯 u8 程序也不能证明所有 Agent 都能学会整门语言。

公开材料：[完整试验说明与复核入口](evidence/fresh-agent-890-677/README.md)、[结构化结果](evidence/fresh-agent-890-677/PUBLIC_TRIAL.json)、[实际消费者结果](evidence/fresh-agent-890-677/consumer/summary.json)、[全部调用观察](evidence/fresh-agent-890-677/consumer/observations.jsonl)。这关闭 B09 的一个有限实证用例；一般学习基准、shared evaluate/adopt、NDU 收益及生产切换仍各自开放。

### b927 / 1775 的新配对联合资格

新冻结配对已取得自己的 [common 48870000355](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/48870000355)、[audited 48870000515](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/48870000515) 与 [helper 48870000448](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/48870000448) 成功。两组 cold 分别约 97.782 和 141.409 秒，均为 11/11，保留原 180+3 秒。共同/审计 checks 分别 10/10、18/18；源码前后明确等于 b927/tree74b691 与 1775/treebbbeb7，cleanup 错误为空。

原 object 对照仍经真实 MCP/CLI 字节比较和 256 个输入执行；新 shared 场景的 33 次工具调用保留实际对象/最终映像、五个原始 SMT 查询及拒绝 evaluate/adopt 的边界。该 shared 场景没有调用生成函数，与另一份 677/890 新 Agent 的实际消费者观察分开。原 helper 在两种 feature 模式均为 49 项成功。公开原始材料索引见 [runtime 配对资格](https://github.com/TrillionniumFoundation/hepta-runtime/blob/e1020f804aae1dabd903df4cc73b01c59b40895d/docs/audit/2026-12-11-hia-b927-1775/qualification.json)。

b927 完整 Rust exact/prospective 作业 [48870000397](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/48870000397) 此时仍在运行。旧 677 完整作业 48862502240 已取消，没有取得整套全绿资格。1775 的较早 exact push 已在官方 CPython 3.14.10 通过原 CLI step42；其完整后续和正式 PR 作业继续单独跟踪。


### Hepta 主候选的完整资格与真实合入

#1269 已合入 main，合并提交 `3a418e4cd05aab4fd255be9631b013bb2244eb31`、tree `bbbeb7a46971a24c865aeb847f33d11d6dce9456`。原 PR Core run 48867908078 的 source 20/20 步骤、native 72/72 步骤全部成功；formal 48867907936、NDU 48867907994 及两个 exact push Core 记录均成功。实际 PR checkout `2f8dab797577e980680954c3d36754f639705b4d` 的树、1775 head 的树与最终 main 合并树一致。原生日志 493434 字节，SHA256 `00ccb07a5d3f62128eb39dfa573309d04efa027a1cbb50d97c177ff9af992c21`，46 组 unittest 汇总没有跳过或错误；这仍是有限程序和执行路径的工程资格，不能提升成整个语言健全性证明。

原始 890 CLI 失败没有删除；其修复由完整原始门禁重新验证。容量 #1274 是另一个候选，其 c391 模块资格失败及后续修复不计入本次成功。[完整官方检查摘要](evidence/cli-platform-sync-1775befa/PUBLIC_OFFICIAL_PR_CI.json)。


### 配套 Runtime 的完整资格与合入

b927 的原完整 run [48870000397](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/48870000397) 最终成功。精确 job 150283760611 和实际预合并 job 150283759370 的源码树均为 `74b69169476bc46bcfff00640363e1a89c72c734`。原始资源限制与测试断言未放宽，根审查者独立核对最终 run/jobs、全部步骤结论、六项 workflow 结果及 Git 对象，合入后再次核对远端树。

完整日志、身份行、原始测试计数和五套产物的 digest 已保留在[公共 full-ci 快照](https://github.com/TrillionniumFoundation/hepta-runtime/blob/2d84698b51b5204a5db6e778e50c47d5f832e64c/docs/audit/2026-12-11-hia-b927-1775/full-ci.json)。两条 release 背压记录的 image SHA256 同为 `ce4fbd45382636dd14f2dc2fe3c7e63dc15d488cd4f27d33a8a6633fbd813dd5`，源树 clean、执行前后不变。该 release 文件没有与较早 joint/debug image 混为同一个文件。

此次合入的 shared delivery profile 仍明确拒绝 evaluate/adopt。新增执行闭环另有源码、身份、原调用者和失败恢复验收，不能由这次成功代替。

### 正在实施：窄 selfhost shared 的 Agent 执行闭环

基于已合入 Hepta 3a418e4c 和冻结 runtime b927，已从完整只读方案转入独立候选实施。建议的管理员选择为 `selfhost-scalar-shared-execution-v1`；当前公开 `selfhost-scalar-shared-v1` 的构建/证明含义与默认拒绝执行继续保留。这是尚未取得资格的新实现，不是已合入能力。

源码审查发现 Hepta service、runner、后续 lease 和 Rust provider 都需要协调修改。baseline 与 candidate 必须分别保存完整 Core/object/final/proof subject；原受限 child 内重新验证、密封并绑定整段实际 RX 字节、观察完整 RAX，再做运行后的映像核对。evaluate、adopt 和未来 invoke_lease 必须走同一条执行路线，沿用原预算、CAS、generation/epoch、旧 lease、rollback 和 journal 事务。证明及装载成本计入原剩余额度；mutation owner 仍由 tool + request_key 定义，不能用新 profile 产生第二份执行机会。Rust 当前也明确拒绝 shared 的执行成功结果，单改 Hepta 会导致外层协议与已发生效果不一致。

完整实施前资料：[设计与逐文件改动面](evidence/selfhost-scalar-execution-plan-1775/PROPOSAL.md)、[结构化源码索引](evidence/selfhost-scalar-execution-plan-1775/proposal.json)。后继需取得同源 Hepta/runtime 的真实 MCP 评测、采用、租约、回退及错误/恢复控制；B09 的独立消费者观察不能代替这些生命周期资格。
