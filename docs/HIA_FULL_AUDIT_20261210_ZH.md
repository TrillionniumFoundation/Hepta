# HIA 整仓架构、原生闭环与 Agent 接入审计

审计日期：2026-12-10。结论绑定下列具体源码与实测，不能把一个分支、设备或有限 profile 的通过结果移用给另一版本。本文同时说明已执行的修复和仍未完成的产品门禁；不是整个语言或硬件的安全证明。

## 1. 核心结论

| 问题 | 审计结论 |
| --- | --- |
| HIA 是否为独立语言 | 是。它有独立的汇编语法、Core schema、操作语义、类型与资源规则，能够不经 C、Rust 或 LLVM 输出机器码。但它属于带类型的抽象汇编，不是每条源指令对应一条 CPU 指令的传统汇编。 |
| 是否有直接机器码后端 | 有。主干直接生成 x86-64 指令和 ELF object；默认实现仍由 Python 承载。单独的自举路径由 HIA 编译器执行。共享库链接与字节生成要分别计入依赖。 |
| 能否用 HIA 写自己的后端 | 已有真实、可修改并重新自举的有界编译器；当前主干冷链和另一个分支的手机自举都已实际重跑。整个语言、所有后端、安装、持久服务和 runtime 尚未统一闭环。 |
| Agent 是否必须预训练 HIA | 不需要。现有 MCP 已提供 11 个工具及语法/profile 发现。关键是让模型发现实际接口，再通过检查器、实测和精确身份绑定约束候选。 |
| 优化能否由 Agent 决策 | 可以。源级变换、机器计划和实验调度可以由 Agent 提出；确定性 lowering、ABI、编码、链接和独立检查仍需明确实现。 |
| NDU 能否优化宏观行为 | 有合理用途，也有现成的有界建议器。但目前没有证明它在完整真实任务成本上优于强普通控制器。 |
| 能否绝对安全且全面超过 Rust | 不能作此结论。可以在明确假设和受支持性质上给出比一般 Rust 类型检查更强的证明；不能把有限模型、哈希或测试视为无条件安全。 |
| 能否全局快于 Rust/C++ | 没有这样的证据，也不是可普遍保证的目标。已有强对照实验包含明显失败结果，不能只报告胜出的内核。 |
| 一套代码是否覆盖所有设备 | 共享 Core 和按目标生成产物可行；当前接受范围未覆盖所有设备。Linux x86、Android ARM64、Apple ABI、Windows 和 GPU/NPU 必须分开验收。 |

## 2. 本次审计的版本与证据

| 对象 | 固定版本 / 观察 |
| --- | --- |
| Hepta 主干基线 | `421c2ca28c664cedc14fe3b840bedaa29f9d47c8`；tree `e87aa4d35be4c1f717f0d456f72157618256535d` |
| 原生重写候选 | `hia-native-finalization-20261209` 的 `4bc562c3cea636eb44160bc6ba2e401bd86b7954`；tree `0d475f2463b7b3746b7a57cea7c00ef2a600adf0` |
| hepta-runtime 主干基线 | `4cecfc3a5d3e1ab227b663751a3057ee30cdd10a` |
| 本轮 Hepta 修复 | [PR #1238](https://github.com/TrillionniumFoundation/Hepta/pull/1238)，审计分支 `audit/hia-full-20261210-6e0` |
| 本轮 runtime 修复 | [PR #440](https://github.com/TrillionniumFoundation/hepta-runtime/pull/440)，审计分支 `audit/hia-capture-proof-20261210-6e0` |
| 本轮原生 Worker 入口修复 | [PR #1239](https://github.com/TrillionniumFoundation/Hepta/pull/1239)，基于独立的 `4bc562c` 候选线；未冒充主干或完整 Worker 资格 |
| 在线 MCP | 通过实际 `hia_describe`、源码提交、编译、最终 ELF 检查和原生评测观察；它的安装身份与最新源码独立，不能默认已经部署上述修复 |

主干基线有 2,888 个受跟踪文件。源码门禁实际返回 181 个 `.hepta` 文件、188 个 package Python 模块、1,166 个 Python 源文件，并明确保留 `whole_native_delivery_qualified=false`。这些是所有权和范围清点，不是逐行形式化验证的数量。旧 `CURRENT.md` 的 v75-v77、历史文件数和单一草稿 PR 不能继续充当当前进度依据，已替换为按版本区分的[当前状态](CURRENT.md)。

审计覆盖语言/类型/资源模型、直接编码、Core API、自举、语义证明、最终机器码验证、Agent 服务、runtime transport、NDU、发布/安装和目标平台；关键链路执行了真实正向与反向验证。未将文档中的目标、存在的 CI 工作流或旧记录自动算成当前通过。

## 3. 独立汇编语言与自举究竟成立到哪一层

### 3.1 语言独立性已经成立

主干的 [hia_agent_assembly.py](../hepta/hia_agent_assembly.py) 解析 `hia-asm.v1`；[HIA_AGENT_ASSEMBLY.md](HIA_AGENT_ASSEMBLY.md) 给出实际语法。例如：

```text
hia-asm.v1 hepta.hia.program.v8 sum_core
fn sum(a:u32,b:u32) -> (u32) effects() entry(entry)
block entry(a:u32,b:u32)
  answer:u32 = int.add.wrap(a,b)
  ret(answer)
end
```

这里的类型、block 参数、显式 effects、资源所有权和返回 loan 契约属于 HIA 本身。它不是必须翻译成 Rust/C 的包装语言。主干 [hia_program_native.py](../hepta/hia_program_native.py)、[hia_machine_x64.py](../hepta/hia_machine_x64.py) 和 [hia_machine_elf.py](../hepta/hia_machine_elf.py) 能直接构造指令与对象文件。

同时，`buffer` 操作、SSA/block 参数和内部调用并非裸 CPU opcode。把这些操作变成寄存器、栈、地址检查、调用约定和机器字节仍然是 lowering。叫它汇编器或后端不会消除这部分实现，也不会自动消除实现错误。语言独立、后端直接生成机器码、实现是否完全由 HIA 编写，是三个不同判断。

### 3.2 真实自举已存在，但不是整套产品闭环

本轮对主干原始源码独立重跑冷自举，在原有 180 秒工作预算与 3 秒清理预算内完成，耗时 158.260247616 秒：11 个外层检查全部通过，原始 38 个阶段合计 5,049 个嵌套检查通过。

原编译器满足 `B1 = B2 = B3`，镜像均为 673,413 字节，SHA-256 为 `bfd603dd2b40974d2083b567b4295fb3975938da8435dd636514fc197c485de0`。修改源码后的后继镜像满足 `M1 != M2 = M3 != B3`。这证明修改 HIA 编译器源码能够改变实际后继机器码，并形成稳定后继；不能把结果解释为只有固定 blob 的演示。

完成本轮代码及 journal 修复后，又对精确远端 `0ca52f59a568e778648b719f9c53d925b3bc1b3b`（与本地 `3ce4602` 同树 `bc045f0ea0d843e986b89eec6e8edf0563a4e08b`）独立重新冷构建，148.885543865 秒通过原 180+3 秒门禁，11 项外层、38 个阶段、5,049 项内部检查全通过，进程在截止前结束并完成 ECHILD 清理。另逐项复核 2,891 个导出 Git blob、925 项冷源码清单、38 个原始阶段归档和六个 B/M 镜像摘要。外层报告 SHA 为 `5f5e65e634ed6e50ea6f3d1148c19b0bce792c0aa74453ea2250c07aba506dc1`；[最终冻结源码摘要](evidence/hia-full-audit-20261210/cold-final-0ca52.json) 保留全部身份与范围。后续仅增补本审计文档和证据，不把文档提交冒充又一次运行。

起始 B0 仍包含受信任的宿主编译/编码与链接环节；测试控制器、参考解释器、证明工具和部分服务仍由其他语言承载。字节一致本身不能证明编译器语义正确，也不能排除共同错误或恶意种子。当前合同仍明确不声称 whole-language self-hosting 或 complete compiler correctness。

主干编译器的有界空间也接近容量：125/128 个函数、1,470/1,536 个 block、8,136/8,192 条指令。只剩 3 个函数和 56 条指令，继续把整个 core 塞入单一程序不是合理的长期设计。需要固定模块接口、跨模块调用与资源约定、目标链接和分模块自举；每次扩展都要重新验证原源码与修改源码的后继行为，不能只增大常量或刷新摘要。

### 3.3 本轮已闭合的公共 API 断点

原 `build_core` 拒绝 `backend="selfhost"`，造成“有原生编译器，但公共 core 入口不能选”的断点。已加入显式 manifest 与 SHA-256 选择：

```python
build_core(
    primitive_core_v8,
    "/absolute/output/program.o",
    backend="selfhost",
    manifest="/absolute/compiler-manifest.json",
    manifest_sha256=reviewed_manifest_sha256,
    timeout_seconds=30,
)
```

它保留原生适配器的输入、目标、object-only、容量、截止时间和拒绝边界；两项 pin 缺失、外部 linker 参数、编译失败等不会触发宿主后端 fallback。真实安装 wheel 测试禁止导入宿主编码器和作者工具、使用空 PATH，仍生成与已有原生 CLI 一致的 ELF。该修复没有自动切换 AgentService 的默认编译器。

加入有界调用证明和原生 journal 目录绑定修复后，Core API、标量证明、Safe Core、自举入口与 journal 的最终整合测试为 178 项、60.044 秒，零跳过/失败/错误。它显式选择已经冷重建的 B3 与开发 journal manifest，不冒充修改后整个源码的重新冷资格。第一次未指定编译器的运行被 setup 正确拒绝，随后补齐显式输入；没有放宽测试或预算。

上述整合回归与前述最终源码 148.89 秒冷自举是两项分别完成的检查；不会把重叠测试相加，也不会把开发组件选择当作完整安装路径的验收。

## 4. Agent、MCP 与 contextual AI 优化

### 4.1 MCP 接入已经存在

现有 11 个工具覆盖 describe、artifact、read、context、inspect、candidate、verify、emit、evaluate、adopt、rollback。Agent 可以先读取实际语法、操作语义、profile、预算和不支持范围，再提交文本或 Core JSON。模型没有在预训练中见过 HIA，不妨碍这种按需发现和受限试错。

本轮实际在线链路完成了源码/工作负载/目标提交、上下文冻结、候选接纳、直接共享 ELF 生成、编码检查、独立最终机器码 refinement，以及边界输入的原生执行评测。在线 worker 仍显示 Python 承载、Linux x86-64 / SysV、`self_hosted=false`。主干 runtime 的最新身份字段也不能直接套用给这个已安装服务。

因此下一步不是再建立一套平行工具命名，而是把已存在的工具链统一到固定原生实现和安装身份，并保留拒绝、未知结果、幂等、恢复和回滚的实际语义。让模型输出一个机器码 blob、或让工具打印成功 JSON，都不足以完成此接入。

### 4.2 可把搜索和优化决策放在可信核心之外

建议的职责划分是：Agent 负责算法、内联、布局、专门化、向量化和机器计划的候选搜索；确定性后端负责按明确规则 lowering 与编码；独立检查器比较变换前后语义，并尽可能检查最终机器码；评测器记录真实执行成本；部署入口只采纳身份和范围都匹配的结果。

当前已有 function/block order、受限寄存器分配、立即数、条件移动、对齐等显式 machine plan。其存在说明 Agent 可以参与低层决策，不说明已有成熟的全程序优化器。默认栈槽布局仍有优化空间。把优化器从编译器内部移到 Agent，也只是移动搜索责任；别名分析、ABI、溢出/trap 顺序、并发内存模型和正确性证明不会自行消失。

### 4.3 本轮发现并修复的 Agent 证明与捕获问题

Core v8 是 Agent 默认 schema，但原来的通用标量证明只接纳 v1-v7。除了相同程序或很小的穷举域外，合法的宽整数优化容易返回 `unknown`。已加入显式 `hia.scalar-acyclic-bitvector-traps.v2`：限定纯标量、无调用、无环、无资源/loan，检查全部模块函数并绑定精确 Z3 与检查器身份。旧 v1 默认边界未扩大，实际 Agent verification/emission 消费这份限定结果。

另一个实际断点是合法 v8 调用与内联：原件和候选都能验证并生成对象，但 Agent 的行为证明无法承接独立 call checker。已加入显式 `hia.scalar-acyclic-direct-calls-bitvector-first-traps.v2`，对每个公开标量入口的真实调用闭包进行独立比较，允许正确内联后删除不可公开访问的 helper。每个闭包仍最多 16 个函数、32 个 block、512 个操作、每侧 32 次符号调用展开，禁止递归、资源、loan 和 foreign effects；不承诺不可达私有函数行为、VM ticks 或 native refinement。生成和 required-claim 消费时重新计算证明，合法缓存观察不会被包装成新证明。另有显式 v2 totality API；等价保留一个 trap 与所有输入正常返回是两种性质。

该次单项联合门禁为 157 项、46.871 秒，通过了真实 u64 内联共享 ELF 生成与执行，以及错误 callee/内联、trap 顺序、遗漏导出/闭包、伪造范围/solver、旧资源检查路径和 foreign-buffer context 隔离的回归。最终 178 项整合门禁见上一节，重叠集合不相加计算覆盖量。这些均是当前源码范围的回归资格，未宣称完整 native runtime 部署。

继续核对派生 HIA 源时还发现，扩展 catalog 后，主干 journal 的四个内嵌 SHA-256 常量没有同步：真实 native stage 9 拒绝当前目录，普通安装入口同样报 catalog identity mismatch。已用主干自己的生成器更新这四个常量并再生 support；没有修改目录、profile 或拒绝保护。当前原始字节被接受，新增换行、前导空格、等价 JSON 重排及单字节变化均拒绝。真实安装 wheel 中禁用作者工具和旧参考 owner 后的普通请求、SQL 前漂移拒绝、重启/replay 也通过。候选分支的相同问题针对其自己的目录另行修复，不能混用两个目录的摘要。

runtime 原版还会接纳成功 capture 中与请求文本不一致的 SHA 或字节长度，或与 path 请求的 digest/上界不一致的结果。新反向测试先在原版失败，修复后验证 UTF-8 原始字节、准确长度、可选 digest 和上界，保留 rejected 与 unknown 的原操作语义。两个初始失败有原始日志；修复后的 41 项 HIA Rust 子集、额外端点/replay 测试和 9 项 Python catalog 检查已通过。完整 runtime 门禁另按冻结的最终源码记录，不能拿局部通过替代。

## 5. NDU 的作用与未证实的收益

[HIA_AGENT_MACRO_POLICY.md](HIA_AGENT_MACRO_POLICY.md) 与实际 discovery 一致：当前 NDU 是调用方的有界建议器。它可以建议 propose、verify、emit、evaluate、adopt、rollback、keep_existing、stop 等宏观步骤；不直接获得执行/采纳权限，不是已注册的自主 MCP 优化工具，也不生成整个源程序。

它使用调用方提供的完整计划成本与不确定性，现成的普通基线已经会对同一有限候选集做精确选择，并在并列时保留 incumbent。因此 NDU 算出了一个最小值，不能单独证明它比普通 planner 更好。动态学习模型、递归效用和真实经济收益仍未建立。

仓库还保留了[三轮 provider study](../tools/qualify_hia_macro_multistep.py)，每个 cell 最多三次 provider turn/候选。它比较已经质量合格的同一 proposal pool，并明确将 learned search dynamics 排除在结论外，P1 与经济收益仍为 HOLD。根据此目标函数作架构推论：若候选集和已给成本完全相同，普通穷举 argmin 已达到该集合的最小值；NDU 的增益需要来自更好的候选生成、预测或反馈，不能来自给同一排序换一个名称。

宏观优化可以节省无效模型调用、过早构建、重复证明、收益很低的搜索及昂贵的部署回滚。其收益必须包含所有阶段：模型/token、发现、失败搜索、构建、证明、测量、采纳、未来实际使用和控制器自身成本。未知成本不能填零，未发生的预计调用不能算已实现收益。

在同一任务、模型和预算下，比较固定计划、贪心、强普通控制器、NDU 四组，保留所有失败和取消任务。若“已经有一个好结果，继续搜索不划算”，停止本身可以是正确策略；但停止优化并不证明原始任务已经交付。

## 6. 形式化验证能保证什么

### 6.1 仓库有实质性机制

[Safe Core](HIA_SAFE_CORE_MACHINE_VALIDATION.md) 的 supplied-ELF consumer 能在不调用生产编码器的情况下，独立解析最终 ELF、解码受支持的 x86-64 指令并做符号执行。检查包括实际映射、重定位/PLT/GOT、调用与返回状态、脏高位参数、内存效果，以及 Core 到最终机器码的关系。它不是仅比较同一编码器重跑后的字节哈希。

默认 profile 限制单函数、最多 16 个 block/64 个操作、无环、无内部调用，支持有限无符号标量和最多一个借用范围；另有显式扩展 profile，不能默认把其范围混入旧 profile。Agent 暴露的 scalar projection 更窄。成功需要 caller contract 非空，以及内存、ABI、终结和 refinement 查询满足规定结果；`unknown`、超时、未支持字节或不完整路径不能当作通过。

机器级 Safe Core 将 trap 观察为不返回的 abort，并保留此前的调用方内存效果，不承诺保留不同 HIA trap code。前面的 scalar/call v2 的 first-trap code 等价属于 Core 级性质，不能自动传递为更强的机器级异常承诺。

仓库的七个 Lean 文件还证明了若干有限或抽象的资源、初始化、寄存器等性质。但当前没有从全部 HIA 语言、每个实际后端到真实 CPU/OS/runtime 的统一机器检查证明。

### 6.2 不能宣称绝对安全

证明的含义是：在明确语义、环境和假设下，目标性质成立。当前还需要相信独立模型和解码器的正确性、所固定的 solver、ABI/loader 假设、合法调用方分配和借用、OS 与硬件。并发、信号、硬件故障、侧信道、驱动和任意 FFI 都不能凭一个局部 proof receipt 自动覆盖。

这与成熟形式化系统的做法一致：[seL4 明确列出证明假设](https://www.sel4.systems/Verification/assumptions.html)；[CompCert 明确说明证明与工具链的边界](https://compcert.org/man/manual001.html)。移除 LLVM 不会自动消除可信计算基础，自己的汇编器、链接器、检查器同样需要验证。

“超过 Rust”应具体化成性质，例如某函数对所有允许输入满足业务规格、给定内存范围不越界、一定终止或某资源上界。Rust 类型/借用系统并不普遍保证业务逻辑、无死锁或无泄漏，见 [Rust Reference](https://doc.rust-lang.org/reference/behavior-not-considered-unsafe.html)。在这些明确目标上，HIA 可以争取更强的静态保证；当前证据不支持全语言、所有 FFI 和所有运行环境全面更安全的排名。

静态证明本身可以不增加生成程序的执行成本，但若某项性质仍需动态边界检查、隔离、运行时调度或防侧信道措施，就必须计入成本。极致性能与无限安全承诺不能同时作为未经限定的口号。

## 7. 性能与跨平台

### 7.1 没有普遍超越 C++/Rust 的证据

直接写机器码可以避免某些中间层，也允许专门化；这不自动优于成熟编译器。LLVM 的 [向量化文档](https://llvm.org/docs/Vectorizers.html) 展示了成本模型、别名/运行时条件、向量化与展开等实际决策。Agent 仍需解决这些问题并用测量验证结果。

本轮另外在最终 `0ca52f5` 源码上实际重放有限 affine ABI 基准，只替换原运行器的源码位置和固定提交，不改变样本数、驱动、优化参数或测量方式。对 `(3*x+1) mod 256`，五个实际加载产物均先通过全部 256 个输入；随后同一 CPU 上每轮打乱顺序、31 轮、每种产物每轮 200 万次相同间接调用。结果如下：

| 产物 | 中位耗时 ns/call | 相对 C++ 的逐轮比值中位数 | 配对 bootstrap 95% 区间 |
| --- | ---: | ---: | --- |
| HIA 连续加法，canonical | 4.503 | 2.192 | 2.155–2.221 |
| HIA 乘加，canonical | 4.694 | 2.312 | 2.212–2.386 |
| HIA 乘加，显式 v3 寄存器计划 | 5.381 | 2.602 | 2.576–2.685 |
| HIA 乘加，显式 v4 leaf 计划 | 5.525 | 2.684 | 2.660–2.735 |
| C++，GCC 14.2 `-O3 -flto` | 2.043 | 1.000 | 1.000–1.000 |

因此，在这个当前版本的具体内核上，所测 HIA 产物仍慢于强 C++ 对照，显式寄存器计划也未带来收益。反汇编可见 C++ 是 LEA 加 RET；当前 HIA 公开入口仍有参数规范化、栈和内部调用适配。该环境没有 Rust 编译器，未编造 Rust 数值；CPU 绑核但主机不独占，区间只描述这组样本，不是跨硬件排名。完整方法、155 行原始计时和边界见[本轮性能证据](evidence/hia-full-audit-20261210/affine-current.md)。

这四对已测量 HIA object/final ELF 随后通过独立 Safe Core 验证，禁止导入生产编码器且未重新发码。对精确 Core/object/final 身份、检查器源码和 20 份 SMT 文件又做了严格读回校验；四份报告均完整通过，caller contract 查询 SAT、四项违反性质查询 UNSAT。这说明本次性能对照没有靠放弃既定验证范围换速度；仍不等于完整语言/ISA 安全证明。

仓库保留的 [2026-12-06 affine ABI 强对照](evidence/hia-audit-20261206/affine-abi-benchmark/README.zh-CN.md)，使用相同间接调用方式和独立正确性输入；几种 HIA 产物约为 C++ 对照耗时的 1.95-2.06 倍。这是特定版本与微基准的失败结果，不代表所有 HIA 程序都慢，也不能假装当前修改已改变该结果。另一个[历史 98-observation/1,260-case campaign](../experiments/hia_optimizer_eval/next_20261028/benchmark-results.md) 的完整强基线门禁也失败，full-lifecycle 比值约为 HIA/Rust 1.204、HIA/C++ 1.069；该历史路径包含 LLVM，不能改称最新直接后端测量。

下一性能门禁应固定目标 CPU、相同算法/输入/ABI/正确性语义，采用合理的优化参数与多轮统计，报告生成/证明/部署成本和未来调用摊销，保留所有失败 workload。目标是在哪些真实程序上、用多少总成本获得可证明收益，不是承诺对全部程序和全部硬件严格更快。

### 7.2 Android 已有本轮真实设备证据

对精确 `4bc562c` 树，新建隔离源码与输出，在实际 Android ARM64 设备运行：

| 项目 | 结果 |
| --- | --- |
| 编译器/packer 原生后继 | 通过；31 次原生调用，报告 SHA `9cac661ed24dff401c87f0a98fae9f3a8091c05c644c38534405d7a22709c6b4` |
| 实际代码生成变更 | 通过；改变栈帧指令后后继产物改变并稳定，恢复源码后恢复；同机构建完整 Core JSON 前端并编译/执行样例 |
| Core JSON 反向控制 | 无效 JSON、错误 schema、错误输出 profile、未知 opcode 均退出 2，无伪成功输出 |
| 独立 ABI | 2,048 次调用通过；精确 SP、16-byte 对齐、x18、x19-x29、d8-d15、返回值、输出和 canary 均检查；两项破坏控制被拒绝 |

codegen 报告 SHA 为 `abb20c6abca940d5c170d6df2642921604e5ef30b4643fa5f79f5b523c997f0c`，ABI 报告 SHA 为 `8d69f25521d47a9b1493bf05cfcb799d9149bec869b499d1657a036fb92812a0`。独立 ABI 调用方使用 Clang 汇编，HIA 目标产物没有被该 oracle 改写。报告继续保留 `full_cold_qualified=false`、`MCP_qualified=false`。

因此“手机完全不能执行 HIA”不正确；“手机上的整套 runtime/所有 App/GPU/NPU 已完成”同样不正确。这里证实的是 CPU 上的有限原生编译和调用链。

### 7.3 一份源码需要多个被验证的目标

| 平台 | 目前可以支持的判断 | 还缺什么 |
| --- | --- | --- |
| Linux x86-64 | 主干直接 ELF、有限自举、Safe Core 和已有 MCP | 完整原生默认服务、持久状态、恢复和统一发布 |
| Linux AArch64 | 候选分支有直接 A64/ELF emitter 和目标资格工具 | 普通支持路径、同版安装/服务和持续目标测试 |
| Android ARM64 | 本轮实际手机自举、codegen、JSON、ABI 通过 | 应用打包、权限、Android 服务生命周期、恢复和完整语言范围 |
| macOS / iOS | CPU 同为 ARM64 不代表平台 ABI/产物相同 | Mach-O、Apple 调用约定、链接/loader、签名与执行政策、目标实测 |
| Windows | 不能由 Linux ELF 成功推导 | PE/COFF、Win64 ABI、运行时、安装与恢复 |
| GPU / NPU | CPU 编码不构成加速器后端 | 独立设备 ISA/SDK/runtime、调度、内存一致性和真实执行证据 |

Android 的 [ABI 文档](https://developer.android.com/ndk/guides/abis) 将指令集、调用约定和二进制格式共同作为 ABI；Apple 也明确说明自己的 ARM64 ABI 差异，见 [Apple ARM64 指南](https://developer.apple.com/documentation/xcode/writing-arm64-code-for-apple-platforms)。跨局域网调用另一台 Linux 主机，证明的是远程能力，不是本机原生兼容。

## 8. 下一步按可执行门禁推进

| 顺序 | 工作 | 完成条件 |
| --- | --- | --- |
| P0 | 原生 Worker 身份和请求入口 | 保留原 controller、预算和身份检查；真实请求、拒绝、幂等、unknown/restart/recovery 均通过，不能只修首个退出码 |
| P0 | runtime 结果绑定与 catalog 对齐 | 具体修复全门禁通过；实际选定安装的 worker/backend/helper/catalog/source pins 一致；旧部署不自动升级为新资格 |
| 已修复，待统一安装 | v8 有界调用与内联证明 | 每个公开导出与其完整可达调用闭包均证明；已通过反例、trap、未知结果、漏导出和伪造 receipt 回归，部署仍绑定新安装身份 |
| P1 | 统一原生发布 | 在同一固定源码上重跑冷链、release、install、verify、installed-source rebuild 和 Worker/runtime 的真实调用方 |
| P1 | 模块化与容量 | 固定模块/ABI/所有权/链接契约，再验证扩展容量与修改源码后继；不靠删除测试或改预算取得通过 |
| P1 | 扩大可信验证范围 | 扩展真实语义、调用、内存与 ISA/ABI 模型，并保留独立 consumer；先完成性质再扩大宣传范围 |
| P1 | 多设备 | 每种 OS/ABI 和实际设备分别过对象、执行、安装、恢复门禁，复用相同 portable Core 测试语料 |
| P2 | 优化和 NDU 收益 | 同模型同预算四组真实任务对照，强 C++/Rust 对照，含失败与全成本，达到预先固定的收益门槛 |

旧实现只能在替代路径通过其真实调用方、恢复和回滚门禁后退役。源码数量、进程 exit 0、生成了安装包或旧测试通过都不构成删除整套旧实现的条件。当前 `whole_native_delivery_qualified`、`old_stack_can_be_removed`、`production_activated` 不能被整体改成 true。
