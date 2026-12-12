# HIA 全仓架构、原生后端、自举、验证与跨平台审计

审计日期：**2026-12-10（America/New_York）**。观察与运行的 UTC 时间保留在原始证据中。

## 1. 结论

**HIA 是具有独立语义、类型化 Core、汇编文本、验证器和直接机器码后端的语言实现；它也有真实的、有明确边界的原生自举。它尚未完成整个语言、后端、Worker、持久化状态、安装和所有目标设备的统一自闭环。**

将优化策略放在 Agent、上下文和 NDU 层，将代码生成保持为可审计的确定性转换，是可行的架构方向。当前实现已经具备相当多基础设施，不能描述成只有语法包装；也不能从这些组件推导出“绝对安全”“普遍快于 Rust/C++”“所有设备已经共用一个发布版本”。

| 用户问题 | 审计判断 |
| --- | --- |
| 独立智能化汇编语言？ | 是独立的类型化抽象汇编/Core；“智能化”来自上下文、Agent 和显式规划接口，并不是机器指令天然具有智能 |
| 直接汇编成机器码？ | Linux x86-64 主线确实直接编码指令、构造 ELF；共享库链接仍调用 GNU ld |
| 能否自行实现整个 backend/core？ | 有限编译器子集已实际自举；整个产品及全部 Core 能力未闭合 |
| 是否需要 MCP/tools？ | 需要稳定发现与交互契约，而且十一工具接口已经存在，本轮实际完成 hosted 编译、证明、执行链 |
| 能否取消编译器优化？ | 可以取消隐式的盈利性搜索；类型检查、指令选择、寄存器/栈布局、ABI 和重定位仍是转换器职责 |
| NDU 能否优化宏观行为？ | 可以作为 Agent 外层策略；现有实现是有限候选/标量价值模型，独立增益未成立 |
| verifier 保证绝对安全并全面超 Rust？ | 不能这样承诺；受支持模型内的具体程序可以获得 Rust 默认检查不自动提供的功能正确性保证 |
| 当前汇编器能否全局优化、普遍超过 Rust/C++？ | 没有证据；现有明确对照中有 HIA 慢于 C++、NDU 慢于普通选择器的结果 |
| 一份代码兼容包括手机的全部 LAN 设备？ | 共享可移植 Core 的方向可行，已存在真实多平台组件；统一源码、工具链、安装与恢复矩阵未完成 |

主线、开发分支、已安装服务和历史实验分别记录。不同源码上的成功收据不能拼接成一个“全量完成”结论。

## 2. 审计范围和来源身份

| 对象 | Commit | Tree / 说明 |
| --- | --- | --- |
| Hepta main | 421c2ca28c664cedc14fe3b840bedaa29f9d47c8 | e87aa4d35be4c1f717f0d456f72157618256535d |
| 采用的 public Core API 修复 | 7b6a04be83d244dab9987259cc1d0cf942844175 | 7b32cda2020d4dea554f76d8db4716132259f247；原有四文件提交，直接继承 |
| hepta-runtime main | 4cecfc3a5d3e1ab227b663751a3057ee30cdd10a | 73e56ba03ae07beddd8191ade74631d2c731c52f |
| 新 runtime 目录完整性修复 | 7f89155adb92a87af0d1c24627cdc51f0a4f47f7 | b3fc6c0e60c076f715f76e1fcd34f4c630327696；PR #441 |
| 原生 Worker argv 候选 | 1021fec22af909a20d45a5305176b4bbbbb671ee | 本轮 Context 源码修复的原始基线 |
| 较新的 retirement 集成候选 | 804a7b3e9596085d98e78e2fea4a2865d0267175 | 747c356ab009a7af94f4436071036b020dd9e2d9；独立分支 |

Hepta 主线清点 2,888 个受 Git 跟踪的文件、79,479,857 bytes。其中 181 个 .hepta 文件约 515,780 行，188 个生产 Python 模块约 54,807 行；大量 HIA 是生成源码，行数不能作为完成百分比。全量 Python AST 解析通过。三处看似缺失的内部 _module 导入实际是被替换名字的 CPython 模板，没有据此虚报依赖丢失。

审阅覆盖语言/汇编、Core 校验、机器码/ELF、selfhost、Agent 契约与服务、状态与执行边界、NDU、形式化目录、目标平台、安装/发布文档、最新候选的 CI 和来源闭包。验证采用精确源码快照、普通功能测试、已有证明重放、来源比较及真实 hosted 工具调用。文件清点和测试通过不是对每一行的语义证明，也不是已穷尽所有历史分支。

之前的 CURRENT.md 仍以 v75、旧 main 和旧 PR 为当前状态；本次更新索引，保留[原文的不可变 Git 版本](https://github.com/TrillionniumFoundation/Hepta/blob/421c2ca28c664cedc14fe3b840bedaa29f9d47c8/docs/CURRENT.md)，不改写旧失败。

## 3. HIA 的独立性与直接机器码后端

### 3.1 为什么可以称为独立语言

[汇编前端](../hepta/hia_agent_assembly.py)将文本映射到 HIA 自身的类型化 Core。Core 定义 SSA 值、基本块、控制流、整数运算、显式 effects、owner/loan、借用结束和资源操作；它的准入规则和执行语义不等于 C/Rust 的语法糖。

[原生后端](../hepta/hia_program_native.py)、[x86 编码器](../hepta/hia_machine_x64.py)与[ELF writer](../hepta/hia_machine_elf.py)构成实际转换链。后端直接产生 opcode、REX/ModRM、fixup、符号与对象字节，不先生成 C/Rust，也不依赖 LLVM 或外部汇编器来生成主线目标的指令。

Python 实现一个前端或编码器，并不使被实现的语言不独立。反过来，独立性也不等于整个实现已经用该语言重写。

### 3.2 “汇编器”的准确含义

HIA 更接近带类型、资源和控制流约束的抽象汇编。一个 HIA 操作可以展开成多条硬件指令。当前转换器还要决定寄存器/栈位置、调用约定、检查分支、指令编码、对象结构和重定位。因此即使产品称它“汇编器”，这些工作仍具有编译器后端的性质。

主线默认路径给大量定义分配栈槽；显式 machine plan 支持有限的寄存器、布局、立即数和选择规则。直接输出机器码不意味着已经生成最短或最快的指令序列。

对象生成与最终链接也要区分。直接 ELF object 不需要 GNU as；shared 输出仍由明确记录身份的 GNU ld 完成，libc、loader 和宿主 ABI 仍是依赖。[本轮已安装收据](evidence/hia-architecture-audit-20261210/installed-mcp-smoke.json)实际记录 direct_machine_code=true、external_assembler=false、LLVM=false、self_hosted=false、external_linker=true。最后一个 self_hosted=false 只描述该已安装 hosted 路线，不否认另一个原生自举路线的存在。

## 4. 自举已经完成到哪一层

### 4.1 已经实际成立的闭环

v92p 的 HIA 编译器包含 scanner/parser、语义准入、控制流、x86-64 emitter 和相关输出逻辑。真实原生 predecessor 消费 HIA 编译器源码并产生 successor，后继阶段不调用 Python parser/emitter 来替代编译。可信的 B0 seed、构建控制器、链接/加载环境仍明确记录。

本轮分别在干净的精确源码运行两个 cold campaign：

| 项目 | 基线 421c2ca | API 修复 7b6a04b |
| --- | ---: | ---: |
| 实际时间 | 150.896072693 s | 131.735710780 s |
| 原始限制 | 180 s + 3 s cleanup | 同左，未改 |
| Outer checks | 11/11 | 11/11 |
| Nested checks | 5,049/5,049 | 5,049/5,049 |
| 完整 phases | 38/38 | 38/38 |
| 原始 compiler | B1=B2=B3 | B1=B2=B3 |
| 修改源码 witness | M1≠M2=M3≠B3 | M1≠M2=M3≠B3 |
| 清理 | 确认完成 | 确认完成 |

修改源码后的不同固定点很重要：它证明后继编译器响应了真实源码变化，而不是只复制固定二进制。不过固定点本身不是对所有输入正确性的证明，也不能消除种子、模型或硬件的信任。

### 4.2 仍不能宣称整套 core 闭合

需要分别验收以下层次：

| 层次 | 当前判断 |
| --- | --- |
| HIA 编译器可以编译自身的受支持源码 | 已有精确源码证据 |
| 完整 Core 的全部模块、复合类型、调用/递归与外部符号能力由同一自举编译器覆盖 | 未完成 |
| 所有普通 CLI/API 默认都路由到已验收原生实现 | 未完成；默认直接后端仍 hosted |
| Worker 全部工具、证明、持久化状态、预算、恢复与安装生命周期全原生 | 未完成 |
| 不同目标平台同一源码发布与自身重建 | 未完成 |

主线编译器使用 **125/128 functions、1,470/1,536 blocks、8,136/8,192 instructions**，仅剩 3、66、56 的余量。通用模块化、完整复合类型、多结果/调用形态、一般非尾递归/互递归、外部重定位、跨目标后端及完整服务等，不能靠增加几个样例或提高容量上限直接宣告完成。

HIA 编写控制流也不代表所有底层操作都已经摆脱外语运行时：部分转换桥仍调用 Python 对象属性、容器与算术操作。应按实际 producer、语义 owner、effect owner 分别清点。

### 4.3 本轮采用的具体 API 修复

原有 7b6a04b 提交把已存在的 selfhost 路线接到公开 build_core API：

- 显式选择 selfhost，并要求 manifest 和 SHA256 两个操作方 pin。
- 保留 native 默认行为。
- selfhost 只接受当前支持的 object profile；禁止额外 linker 选项和不受支持的组合。
- 原生失败不回退到 Python emitter。

本轮独立运行 41 项 API/安装测试，覆盖真实对象、独立 C caller、安装后的 API/CLI 一致性和不回退边界；随后完成上表 matching-source cold。这里直接继承原提交，没有重写一个语义相同、来源不清的新补丁。

静态审查还发现统一跨平台错误诊断未完善：selfhost 模块先导入 Unix 的 fcntl，再到目标检查。在缺少该模块的平台，可能先得到 ImportError。当前 Linux x86-64 验收不受此结论否定，但后续 target discovery/refusal 应在加载专用平台实现之前完成。[API 说明](HIA_PROGRAM_SELFHOST_BUILD.md)和[支持契约](HIA_SELFHOST_CORE_SUPPORT.json)继续保留范围。

## 5. Agent 接入：已有 MCP，不需要从零另造接口

### 5.1 已有十一工具

runtime 已有 hia_describe、hia_read、hia_artifact、hia_context、hia_inspect、hia_candidate、hia_verify、hia_emit、hia_evaluate、hia_adopt、hia_rollback。语言、示例、target、backend、validation 和 plan profile 通过 discovery 获取，参数和结果有稳定 schema。

因此“不知道 HIA 的 Agent”应先发现当前语言版本与目标能力，读取最小示例，再以结构化诊断迭代。MCP 是对外协议，tools 是调用表面；机器码后端是 emit 阶段的实现边界。把 Agent 入口设计为裸机器码写入，会失去上下文、候选隔离、证明和目标一致性；应保留现有完整闭环。

[hepta-runtime 接入说明](https://github.com/TrillionniumFoundation/hepta-runtime/blob/7f89155adb92a87af0d1c24627cdc51f0a4f47f7/docs/HIA_AGENT_NATIVE_MCP.md)记录实际 hosted worker、profile pin、request identity 和完整分页要求。

### 5.2 本轮真正调用的链路

本轮对已配置 x230 上的安装实际执行：

1. 发现 manifest，读取 backend、target 和官方 identity 示例。
2. 捕获源码、objective、workload 与 cost policy。
3. 建立隔离 context、导入候选、完成 Core admission。
4. 直接生成 ELF shared image；生成对象和最终 image 均有独立 hash。
5. 执行 encoding_check 与受支持的 supplied-ELF lowering_refinement，收据均为 proved。
6. 以同一 artifact 作为 baseline/candidate 做普通功能 smoke；两次 native identity(23) 都返回 23，完整结束，outcome=unchanged。

这不是性能实验，没有 adoption。首个 60 秒 context 在交互延迟后超时，失败保留；另一个具有独立 identity 的 600 秒 context 完成了链路。没有给已经过期的原 context 续期或把失败改成成功。

构建收据记录文本 148 bytes、最终 shared image 13,712 bytes、identity frame 80 bytes。这是该 canonical route 的实际结果，进一步说明“直接后端”不能自动等同于“最小机器码”。

辅助 lowering 详细 evidence 的一次读取保持 unknown。遵循原身份观察，没有换 key 重做证明；普通过程查询也未发现该任务目录。已经完成的验证/构建/测量收据与这个未完成的明细读取分别保留，完整 proof-custody 获取仍不能虚报完成。

### 5.3 runtime 目录完整性修复

离线 catalog checker 原先在检查 tools/list 时丢弃 envelope，可能把尚有 nextCursor 的第一页当成完整十一工具目录。本轮修复要求先收齐所有页，拒绝仍包含 nextCursor 的 capture，包括空字符串 cursor 和不符合可选字符串 schema 的 null。

11/11 测试通过；冻结的 contract 字节未改，SHA256 为 fd0da77cf514d03d3fbc116e2da6752c53d72a5cfc50d900ff5c3371d6b0cec8。修复已经发布为 [runtime PR #441](https://github.com/TrillionniumFoundation/hepta-runtime/pull/441)。这是 discovery 完整性修复，不是全原生部署。

[MCP 的正式 tools 规范](https://modelcontextprotocol.io/specification/latest/server/tools)与[2025-11-25 schema](https://raw.githubusercontent.com/modelcontextprotocol/modelcontextprotocol/main/schema/2025-11-25/schema.json)支持分页语义；不能把“看到了期望的十一项”当作“完整列表恰好只有十一项”。

## 6. Agent/context-native 优化与 NDU

### 6.1 建议维持的职责

适合 HIA 的设计是：Agent 根据业务、输入分布、目标 CPU、能耗/延迟目标提出 Core 变换和显式 machine plan；确定性后端实现已声明规则；独立验证器检查具体产物；真实测量决定是否采用。

~~~mermaid
flowchart TD
  A["任务、设备与预算"] --> B["Agent 与 NDU 策略"]
  B --> C["HIA Core 与显式计划"]
  C --> D["直接机器码后端"]
  C --> V["独立验证器"]
  D --> V
  V --> M["真实工作负载测量"]
  M --> B
  M --> R["采纳、保留或回滚"]
~~~

隐式 optimizer 可以保持关闭，但不能取消必需的 lowering。Agent 选择寄存器、布局或向量化方案后，仍须有可检查的规则证明它满足 ABI、资源和语义要求。上下文丰富有助于算法与系统层面的改变，却不会自动证明其正确或最快。

### 6.2 NDU 的实际实现

[宏观策略文档](HIA_AGENT_MACRO_POLICY.md)及 hia_agent_macro_policy 将 NDU 作为调用方 sidecar，对有限的发现、提议、验证、生成、评估、采纳、回滚、保持、停止等动作计划提供建议。它选择 supplied plan 的首个动作，不会自动执行，也没有接进 hia_emit 作为隐藏 optimizer。

[现有 native value](HIA_NDU_NATIVE_VALUE.md)是明确的标量 Q32 价值边界，近似写作 immediate + round(discount × continuation / 2^32)。它不等于已经训练出通用世界模型、一般 FBSDE 求解器或全局最优代码搜索器。预测质量和候选池由调用方负责。

同一有限标量候选集上的普通 exact argmin 是必须保留的强基线。如果两者使用完全相同的已知成本，选中同一最小值本来就应预期出现；给普通计算套上 NDU 名称不创造额外信息。

### 6.3 已有反向证据必须保留

[64 组同候选池实验](HIA_NDU_SCALAR_CONTROL_RESULTS_20261108.md)全部选中同一 candidate，NDU 全部更慢：

| 指标 | Ordinary | NDU |
| --- | ---: | ---: |
| 选择调用中位数 | 0.0507015 ms | 11.865674 ms |
| 64 次总耗时 | 4.460608 ms | 938.923222 ms |

[真实 provider 的八任务实验](HIA_NDU_STRONG_CONTROL_20261107.md)中，Fixed/Greedy/Ordinary/NDU 分别完成 2/7/6/7 个正确任务，总分母各为 8。没有任何 arm 全部正确完成，因此原结论仍是 HOLD，不能用失败最多的低耗时对照计算“已证明收益”。

NDU 值得继续研究的方向是宏观减少低价值模型调用、选择在哪个目标设备编译/测试、决定证明深度与停止时机、利用工作负载反馈规划算法/内存布局。验收必须比较同 Agent、同任务、同原始预算、同成功要求的 Fixed、Greedy、强 Ordinary 与 NDU，所有失败和成本入账。

实际收益应以统一单位计算：未来执行次数 × 每次节约，减去模型、搜索、构建、验证、部署和监控的增量成本。时间、能耗和金钱需单独核算或明确换算权重；未知 token/价格/未来调用量保留 unknown，不能填零。

## 7. 形式化证明、安全与 Rust 的关系

### 7.1 当前已经具备的保证

Core verifier 实际检查 SSA/CFG、类型、owner 的创建/移动/释放、借用来源、loan 生命周期、分支合并与 effect 条件。独立 SafeCore/x86/ELF 路径消费实际 object/final bytes，使用独立 decoder 和语义模型检查结果、异常、受模型限制的内存行为、保存寄存器与终止。

本轮在精确 421c2ca 上重放了七个 Lean 抽象模型的 **114 项 kernel checks**，并运行 143 项 verifier gate 和 24 项 Agent machine/binding/snapshot gate，零跳过。结构/composite/inventory 的 47 项结果保留了命令与当时观察，没有凭空补造不存在的独立 raw log。各组有交集，不能合计为互不重叠的测试总数。

两次环境失败也保留：一次 fresh consumer 清理 PYTHONPATH 后找不到仅安装在 target 目录的 Z3；一次隔离 venv 缺 jsonschema。补齐环境后，原测试通过；没有为了通过而更改产品规则。

### 7.2 范围仍然很窄

底层 SafeCore 的典型范围是一个无环函数、至多 16 blocks/64 operations、有限 unsigned/bool 类型、至多 6 个 ABI words、一个受限 borrowed range、16 KiB modeled stack 与 64 KiB text。Agent 暴露的 actual-ELF profile 更窄：scalar-only，不开放 borrowed/foreign entry。

当前收据不能覆盖一般内部调用、递归、分配、并发、完整 ISA、所有 ELF/ABI 情况、任意 FFI、设备驱动或整个 OS。114 个定理也不是生产 Python checker 的整体 soundness proof。使用标准 Lean axioms 不等于有 sorry，但有 Lean 模型不等于已经证明整个模型到真实 CPU 的对应关系。

加载绑定检查真实入口、RX mapping 与实际加载字节的前后相等，有助于缩小“证明文件”和“执行文件”之间的差距；它仍依赖顺序、正常宿主和调用环境的前提，不是未来任意时刻都不可能改变的保证。

### 7.3 不能给出“绝对安全”的结论

需要明确性质、输入域、环境假设和可信计算基。例如：

| 层次 | 可以检查的性质 | 不能自动推出 |
| --- | --- | --- |
| Core admission | 类型/资源规则接受这些字节 | checker 实现对所有程序都 sound |
| 模型证明 | 指定语义和前提下的定理 | 模型涵盖全部硬件、系统和攻击面 |
| Translation validation | 当前 Core 与当前实际机器码的限定 refinement | 所有未来产物、所有优化和目标均正确 |
| Loaded-byte binding | 当前实际加载字节匹配所证明产物 | 宿主、DMA、并发、后续外部变化都可信 |
| 功能测试 | 已枚举 workload 的实际输出正确 | 所有输入上的普遍正确性或性能最优 |

Rust 默认安全类型系统不自动证明算法输出正确、一定终止或不死锁。对特定 HIA 程序证明功能正确性，可以在该性质上增加保证；这不足以比较两个完整语言和生态的总体安全程度。[Rust 关于未定义行为](https://doc.rust-lang.org/reference/behavior-considered-undefined.html)和[允许但不属于 unsafe 的行为](https://doc.rust-lang.org/reference/behavior-not-considered-unsafe.html)明确区分这些问题。

独立验证最终机器码，可以把 emitter/optimizer 从部分语义可信边界中移出，但验证模型、checker、solver/kernel、调用方、loader、OS 和硬件仍在相应边界内。甚至成熟的 [CompCert](https://compcert.org/man/manual001.html) 与 [seL4](https://www.sel4.systems/Verification/assumptions.html) 也明确区分证明范围和环境假设。工程目标应改写为“对列明性质、指定 profile 的产物提供可复验保证”，不能写成无限定的绝对安全。

## 8. 汇编器优化能力和 Rust/C++ 性能

当前 machine plan 支持一些可检查的 block/function order、alignment、scratch register、short immediate、select/CMOV 和有限寄存器方案。这是一个合理起点，但不等于完整的跨过程优化、别名分析、自动向量化、循环变换、PGO、LTO、内存布局优化和目标微架构调度系统。

[已有同 ABI affine benchmark](evidence/hia-audit-20261206/affine-abi-benchmark/README.zh-CN.md)使用 wrapping-u8 的 (3x+1) mod 256、全部 256 个输入的正确性检查、31 个随机顺序 rounds，每个两百万次同 C function-pointer caller 调用。历史精确源码是 b01c3587；这是有限实验，主机并非独占，不是本轮重跑。

| 实现 | 每调用中位数 | 相对 C++ paired ratio |
| --- | ---: | ---: |
| C++ GCC 14.2，-O3 -flto | 2.470451 ns | 1 |
| HIA canonical add | 4.7722865 ns | 2.0360 |
| HIA canonical multiply | 4.8347095 ns | 2.0598 |
| HIA v3 register plan | 4.5484945 ns | 1.9756 |
| HIA v4 leaf plan | 4.655794 ns | 1.9495 |

没有对应 Rust 数值，不能填补成 Rust 排名。这个例子说明当前 HIA 性能落后，不能证明所有程序都慢；同理，未来赢一个 kernel 也不能证明普遍超过 Rust/C++。

性能方向应从真实成本开始：减少不必要的栈搬运、精化 scalar ABI、显式 inlining/常量特化、SIMD、批处理、内存布局和跨调用边界优化。每一种新增 machine plan 都要配实际产物验证与同 workload 测量。已知业务分布可允许专门化版本及回退，不能把缩小语义范围的结果冒充一般等价优化。

## 9. 跨平台与 LAN 设备

“一份业务 Core、多目标编译与平台适配”可以成立；不同 ISA/ABI/对象格式通常需要不同二进制。LAN RPC 让另一台机器远程执行，不等于调用方设备已经能本地执行 HIA。

| 平台/路线 | 已核对的真实证据 | 仍缺什么 |
| --- | --- | --- |
| Linux x86-64 main | direct ELF、bounded selfhost、本轮 exact cold | 完整 whole-native service 与完整语言 |
| Android AArch64 raw compiler | 公开报告有 34 场景、354 正向调用、25 traps、2 controls；目标 HIA compiler 输出真实对象 | 这是独立 4 MiB profile，不等于 APK/MCP/common release |
| Android AArch64 target/compact selfbootstrap | 分支记录 B1=B2=B3、packer P1=P0、修改 codegen witness；974,184-byte 完整 compiler 在原 1 MiB 输出界限内；120-process component 绑定 2fbbbdd | 本轮读取公开源码/文档/hash，未独立解析该批完整私有物理报告；原 common cold/native observer、安装分发仍未验收 |
| Linux ARM64 | 原 Actions run 47636312293 已 success；34 场景/354 positives/25 traps/2 controls | run 消费已生成对象，没有重建目标 compiler；不是命名物理板或安装资格 |
| macOS arm64 | M5 上直接 Mach-O；36 SHA word calls、57 ABI probes、11 scalar types；真实 RX sections 核对 | hosted Python emitter；非 Apple selfhost，有限 scalar ABI，非完整 release |
| Android APK/LAN | 72 native word calls、41 LAN exchanges、真实 force-stop/new-process receipt 恢复；重复请求零 native reexecution | 路线含 Mac hosted A64 emitter；不能与 raw compiler 实验拼接。后台、OS 重启、不同 image 采纳/回滚未验收 |
| iOS | unsigned AOT UIKit artifact；后续 Mac loopback protocol/restart 实验 | 无物理 iPhone 签名、安装、启动和 LAN 执行证据 |
| RISC-V | main 的 LLVM research target 与历史 QEMU 记录 | 不是 direct HIA emitter/selfhost/current physical release |
| Windows | host capture 代码 | 未建立 direct PE/COFF、Windows ABI 和安装目标资格 |

来源：

- [Android raw finite](https://github.com/TrillionniumFoundation/Hepta/blob/84c6a71892b8c2329f1d46f7961daafa56210752/docs/evidence/hia-aarch64-android-finite-20261206/README.md)
- [A64 target selfbootstrap](https://github.com/TrillionniumFoundation/Hepta/blob/ccb0fe60854599a6d1a34f3fdc096fd7709d6198/docs/HIA_AARCH64_TARGET_SELFBOOTSTRAP.md)、[compact profile](https://github.com/TrillionniumFoundation/Hepta/blob/ccb0fe60854599a6d1a34f3fdc096fd7709d6198/docs/HIA_AARCH64_COMPACT_PROFILE.md)、[component source identity](https://github.com/TrillionniumFoundation/Hepta/blob/ccb0fe60854599a6d1a34f3fdc096fd7709d6198/docs/HIA_AARCH64_WIDE_MOVE_PROOF.md)
- [Linux ARM 原始运行](https://github.com/TrillionniumFoundation/Hepta/actions/runs/47636312293)
- [Mac actual direct Mach-O](https://github.com/TrillionniumFoundation/Hepta/blob/031e665b072e6885830efa578c3214feca184282/docs/evidence/hia-darwin-exact-public-a4bc-20261206/README.md)
- [Android APK/LAN](https://github.com/TrillionniumFoundation/Hepta/blob/b3c98d16e19a5a213b21bdb78d9cad30e05d83f0/docs/evidence/hia-android-exact-public-f643-20261206/README.md)
- [iOS loopback 的准确范围](https://github.com/TrillionniumFoundation/Hepta/blob/0aef82c4fb5874d72829b49f68a990a3840d8b54/docs/evidence/hia-ios-lan-public-89a4-20261206/README.md)
- [RISC-V 说明](HIA_RISCV64_LP64D.md)

十个相关源码/证据提交与本轮 main 的 GitHub compare 均为 diverged，相应 direct A64/Mach-O/compact 文件也不在本轮 main；所以不是简单的“主线已经有，只是历史不同”。较旧审计中的“A64 compiler 放不进一 MiB”需要按 compact profile 更新，不能继续作为完全未解决的问题。

手机 CPU 的 AArch64 支持也不自动提供 GPU/NPU kernel、调度、内存传输、模型格式和设备 runtime 支持。平台验收必须区分 CPU 编译、加速器执行和 LAN 控制三个目标。

## 10. 最新集成候选的具体 blocker

对 804a7b3e 的六个失败工作流读取了实际首个失败和保留 artifact。结论是来源闭包、生成器、consumer 和历史映射未同步，不能归为一般 runner 波动。

| 工作流 | 首发证据 | 尚需工作 |
| --- | --- | --- |
| Native package source custody | CLI support source changed；cli_control.hepta 未进入 successor relation | 完整当前输入 successor，保持旧 pin |
| Core-only native | installation_manifest 读取已删除 release_stage_worker_compat.hiastd | 迁移 hosted resource consumer |
| Native record components | source_file_digests 读取已删除 companion manifest table | 迁移 record source closure |
| Verified kernels | release source contract differs | 用 admitted producer 生成匹配当前闭包的新 contract |
| Formal/final machine bytes | cold-build exit 65，distribution exit 74；约 10.36 s，非超时 | 新来源闭包冻结后定位并通过原构建/qualification；不能唯一归因到某一源码常量 |
| Complete current callers | complete audit manifest endpoint differs | 补齐当前 manifest successor 链 |

当前 authority 是 1,878 paths，retained contract 加自身是 1,934；**58 个被引用的退休文件在 exact Git tree 中确实不存在，另有 2 个新 authority 输入未纳入 retained map**。三个 consumer 分别仍依赖旧资源列表/contract。简单还原所有旧文件会违背 retirement，单纯修改旧 hash 又会破坏来源关系；应完成语义 consumer 迁移并保留历史证据。

另有七个生成漂移：五个 agent schema HIA 与当前 catalog 不一致，两个 composite errors generator 会删除已经存在的 loaded-source 登记尾部。两个 generator 的独立修复已通过 8 项限定验证，两个真实生成入口的 9 个输出逐字节保持原样；schema 必须在当前 catalog/source domain 冻结后完整生成，不能只替换常量。

已有 native Worker Context 的 224/240 字节头错配也已得到普通正向源码证据：producer 是 8 + (24 roles + 5 base fields) × 8 = 240，生成 consumer 的两处 offset 仍是 224。修复两处真实读取边界并加 producer/consumer 和 generator 一致性测试，在原 1021fec 基线上三项通过。叠加到 804a7b3e 后，三项选择中仅 generator 一致性实际执行并通过，另两项在 class setup 被缺失的 release_stage_worker_compat.hiastd 阻断，尚未进入 consumer；准确结果为一个 executed pass、一个 class setup error、零 failure/skip。没有执行之前中断的 native 诊断，没有变更旧 qualification、安装 pin 或 production 标记；实际 worker 必须重新生成并单独验收。组合补丁已发布为 [draft PR #1241](https://github.com/TrillionniumFoundation/Hepta/pull/1241)，状态仍为 HOLD_RETIRED_RESOURCE_INITIALIZATION。

同一 804a7b3e 的 Direct AArch64 reference CI 成功，只能保留其本身的范围。Runtime draft PR #440 的 hosted joint integration 成功，同样不能替代 whole-native Context 之后尚未到达的 candidate/verify/emit/evaluate 链。

## 11. 后续工作包与关闭标准

这些是依赖顺序，不是按小时空转的续研任务。可以并行推进的源生成、形式化和目标组件分别工作，最终在冻结源码上合流。

| 优先级 | 工作包 | 关闭标准 |
| --- | --- | --- |
| P0 | 公开状态和证据来源统一 | main/candidate/installed/历史分支清楚；精确源码收据与失败都可定位；本轮已更新索引与审计 |
| P0 | public API selfhost 入口 | 41-test API/安装 + 精确 7b matching cold；本轮已完成，集成遵循 PR gates |
| P0 | MCP 完整发现 | 拒绝 partial cursor captures，完整契约一致；11-test 本轮通过并发布 #441 |
| P0 | Context/header 与生成器一致性 | 普通 producer/consumer 成功，generator 不改变正确受跟踪产物；随后重建 native images，旧 source receipt 不转移 |
| P0 | retirement 来源闭包 | current authority、资源 consumer、source manifest、package manifest 和 contract 同一语义闭包；旧 relation 保留 |
| P0 | CLI/current-caller successor | 真实新输入与完整 predecessor 双向关系通过，原 immutable endpoints 不改 |
| P0 | whole native Worker/runtime | 同一源码 cold + 全部原保留测试 + 安装后十一工具 + journal/unknown/restart/rollback/lease 生命周期通过；旧 owner 才可退休 |
| P1 | 编译器 core 能力与容量 | 模块化、自身源码增长和所需复合/调用能力在原义务下可编译；真实 changed-source fixed point，不靠扩大数字宣称功能齐全 |
| P1 | 多目标共同源码 | x86 Linux、A64 Linux/Android、Darwin 与需要的 Windows/iOS target 共用语义 Core；每个 ABI/object/runtime 都有独立 conformance |
| P1 | 手机交付 | 精确 APK/compiler/runtime pair，在真实手机完成安装、断线、进程与 OS 重启、更新/回滚；签名权限按系统正规要求 |
| P1 | proof 扩面 | 先固定小 target/profile，补 checker 与 ISA/ABI model 对应、调用/循环/内存性质；unknown/timeout 不计证明 |
| P2 | 真实性能优势 | 多个代表性实际工作负载，与 Rust/C++ 同语义同 ABI 同 target 比较；发布完整分母、失败、能耗/延迟和编译/验证摊销 |
| P2 | NDU 增量价值 | 同任务同 Agent 同预算，全 arm 正确完成且成本完整，超过强 Ordinary；无收益也作为有效结果保留 |

最先应完成的是“同一源码的全原生工具链产品闭环”，随后才有稳定基础讨论跨目标和优化收益。绝对安全与无条件性能支配不应作为可以打勾的工程验收项；应转成明确、可证明、可测量的性质。

## 12. 本次证据与声明限制

[本次证据目录](evidence/hia-architecture-audit-20261210/README.md)收录 native/public API 的轻量原始报告、verifier 原始证明/失败日志、跨平台精确来源矩阵、whole-tree 清点与真实 hosted MCP 收据。六个 CI 的原始日志、来源闭包差异、generator 验证和组合 HOLD 另保存在 [native repair evidence](https://github.com/TrillionniumFoundation/Hepta/blob/5c9fe50935c13108d7bde78a8bc9e3408f3b8600/docs/evidence/hia-native-source-repairs-20261210/README.md)。较大的 nested 原始报告有完整长度/hash 和独立归档索引；轻量目录不会把未包含的大文件伪装成已公开的完整重放材料。

本轮不把测试数相加夸大覆盖率，不把本轮文档提交当作已经执行过的代码提交，不把有限证明改称全语言证明，不把已有安装强行归属到未知 Git SHA，也不把尚未完成的原生或设备运行写为成功。具体修复的发布和 PR 终态以各自 GitHub 收据为准。
