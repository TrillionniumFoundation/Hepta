# HIA 全仓审计结论与闭环路线

日期：2026-12-31（America/New_York）。本文件给出面向决策的结论；逐次执行、原失败、完整来源清单和日志索引见[仓库审计记录](https://github.com/TrillionniumFoundation/Hepta/blob/4fd4ea8cb57663b5e5b43c10bc6ed4767c3fcb05/docs/audit/HIA_FULL_AUDIT_20261230_ZH.md)。每项资格仅绑定其精确提交。

当前 Hepta `main` 已快进到 [`9a26894ff9da20a9da97e616205b28c9f58c65ad`](https://github.com/TrillionniumFoundation/Hepta/commit/9a26894ff9da20a9da97e616205b28c9f58c65ad)。新增实际结果包括：精确 `4a23f7da` 的 backend-support 672 次原生入口；精确 `9a26894f` 的 Core value 74 次原生入口；同一 9a 的新 cold、M0、installed Worker 和完整 compiler-object 六调用链全部通过。整套 HIA Core、默认部署与全原生 MCP 仍有实质 blocker。

Runtime schema 原 `09ec4719` CI 已成功；保留并发 Colab 改动的双亲集成提交 [`e8ae5b5f`](https://github.com/TrillionniumFoundation/hepta-runtime/commit/e8ae5b5fd2dbf8ced7c7a443581cf4556198efed) 的精确头 Rust CI 已开始执行，尚无整组成功终态，Runtime main 尚未推进。每项资格只绑定其精确来源，不继承其他提交的通过。

本轮保留所有原失败和 UNKNOWN。临时盘 baseline 在 seed 与 G1 四模块完成后遭遇实际配额错误；新开发盘已经完成真实 12 GiB 分配及分段写入、同步、读回。独立新物理位置的 baseline/recursive 已完成284次原生调用及最终来源核对，不重写旧记录。
## 一、直接回答

| 问题 | 结论 |
| --- | --- |
| HIA 是独立语言吗？ | 是。有独立语法、Core 语义、类型、控制流、效果和资源规则。更准确的定位是“由 Agent 使用的有类型抽象汇编语言”。智能体参与编写和搜索，语言本身仍按确定规则解释。 |
| 有直接机器码后端吗？ | 有。所选路径直接编码目标指令和对象文件，不必转换成 C/Rust 或经 LLVM 生成指令。链接、装载、ABI 和不同引导阶段仍需分别检查。 |
| 能用 HIA 写自己的后端吗？ | 已有有界编译器和多项前端、后端、链接及诊断组件的 HIA 实现、实际自举和执行。整套 Core、工具链和 Runtime 尚未完全闭环。 |
| 应以 MCP/tools 提供给 Agent 吗？ | 是，已有真实工具和生命周期。Agent 应先发现当前安装的语法、支持集、目标和验证器。服务有 12 个 HIA 工具，本会话客户端只暴露 11 个，缺口仍开。 |
| Agent 能完成上下文优化吗？ | 可以采用这一架构。Agent 搜索候选，确定性编码器生成，独立 verifier 判定合法性；上下文不能偷偷改变语言语义。 |
| 可以绝对安全、全面超过 Rust 吗？ | 无条件“绝对安全”不成立。特定程序的功能正确性、内存界限等可以比普通借用检查提供更强保证；当前没有整语言和整机器码链的证明。 |
| 可以所有程序全面快于 Rust/C++ 吗？ | 不能保证，当前实测也不支持。必须按工作负载、目标设备和完整成本决定是否采用；已有较慢候选被实际拒绝。 |
| 一份代码可以覆盖所有设备和手机吗？ | 可朝“可移植 Core + 分目标机器码/ABI”发展，目前仅在明确 profile 上取得跨平台资格。Windows、iOS、完整 Android 应用和 NPU/GPU 不能由现有 scalar 结果推得。 |
| 要升级语法吗？ | 要完善一致性和能力发现；已有确定性 v2 便利语法，宜保留 canonical v1。原生 Core、完整模块和验证链比再造不兼容语法更紧迫。 |

依据：[语言和目标注册表](https://github.com/TrillionniumFoundation/Hepta/blob/4fd4ea8cb57663b5e5b43c10bc6ed4767c3fcb05/docs/HIA_LANGUAGE_REGISTRY.md)、[汇编语法](https://github.com/TrillionniumFoundation/Hepta/blob/4fd4ea8cb57663b5e5b43c10bc6ed4767c3fcb05/docs/HIA_AGENT_ASSEMBLY.md)、[原生 Core 闭环计划](https://github.com/TrillionniumFoundation/Hepta/blob/4fd4ea8cb57663b5e5b43c10bc6ed4767c3fcb05/docs/audit/HIA_NATIVE_CORE_CLOSURE_PLAN_20261230_ZH.md)。

## 二、独立汇编语言和自举的实际含义

HIA 的 canonical 文本能表达类型、SSA 值、基本块、显式分支、调用、effects 和资源转移，Core 检查器定义接纳条件，后端生成机器码。下列现行语法已在本轮经 `assemble_program` 接纳为 `VerifiedProgram`：

```text
hia-asm.v1 hepta.hia.program.v8 sum_core
fn sum(a:u32,b:u32) -> (u32) effects() entry(entry)
block entry(a:u32,b:u32)
  answer:u32 = int.add.wrap(a,b)
  ret(answer)
end
```

`int.add.wrap` 指定明确溢出语义。参数和值不预先等于 CPU 物理寄存器；后端仍须完成 lowering、寄存器/栈布局、编码和重定位。“直接机器码”不意味着每条 HIA 指令与一条 CPU 指令一一对应，也不意味着所有可信实现依赖已经消失。

应区分两条实际路线。独立 selfhost 编译器在它支持的范围内，能由 HIA 编译器执行下一代的翻译；当前普通 Worker/direct 路线则仍有 Python 控制和对象桥接。前者已经成立，不能用后者的宿主依赖否定它；前者的固定点也不能用来证明后者已经退休。语言独立性、编译器自举、完整 Core 自举、安装态运行时替代，是四个不同的验收问题。

当前 Core 的操作码集合与单次模块的容量上限也要分开。原 classic 编译 profile 的 8,192 是包含 terminator 的操作数量上限，不是 8,192 个独立关键字。实际 opcode 注册表为 54 项。完整 MCP output schema 是 186 函数、2,404 块、9,457 个非终结操作（计 terminator 为 11,861）；input schema 是 71 函数、962 块、8,347 个非终结操作（计 terminator 为 9,309）。原 SCC 分区器已实际处理全部 62 源，生成 248 个四分区模块，全部函数体及 SCC 保持，无遗漏或重复；该 source-only 审计 native 0。剩余工作是贯穿真实分区、原生编译、ABI bridge、打包与服务执行，不能再把“缺分区器”列为现状。见[当前 MCP author 契约说明](https://github.com/TrillionniumFoundation/Hepta/blob/4fd4ea8cb57663b5e5b43c10bc6ed4767c3fcb05/docs/HIA_MCP_CURRENT_AUTHORS_V1.md)。

实际 selfhost 已执行：原 B1/B2/B3 的 628,108-byte 镜像逐字相同，修改源码后的 M2/M3 也有独立固定点与执行观察。`4959d900` 原 M3 链完成 14 阶段、173 个原 45 秒执行/3 秒清理的 Worker owner。这些是实际自举证据；固定点仍不证明编译器对全部输入正确。

整套闭环有四条实质路径：

1. 原生 bytes → JSON/canonical Core → 完整 primitive/composite/module 接纳和诊断。函数形状已有新原生组件；它不能代替指令体和全程序规则。
2. 后端对象所有权。七项 Emitter 控制方法已迁移，但仍有 18 项 Python 对象原语和四个适配器；这些不是简单 OS 调用，需用实际 owned bytes/arena/明确 ABI 替代，并保持错误语义。
3. 通用模块。imports/exports、命名空间、签名、effects、返回借用来源、ABI 和 source map 必须在实际组合中闭合。`imports=[]` 的包装器不是通用模块系统。
4. 实际 successor consumer。精确 9a 的专用 operator 路线已执行完整编译器对象 → G1 → G2 → bytesum 消费者及三个输入，六调用通过。普通 MCP borrowed `f0` 仍按原规则拒绝；该受限接口的通过不扩大 execute/evaluate/adopt 权限。完整默认 MCP 生命周期需要自己的安装态验收。

Python 引导种子、GNU ld 边界、现行 Python Worker、Rust 控制服务和形式化工具有不同职责。只有实际部署入口脱离某项依赖，才可关闭对应 blocker；删除旧文件不会产生自举证明。

## 三、Agent、MCP 和机器码后端

Agent 冷启动需要可发现的语法版本、实际输入格式、opcode/类型/effects 文档、目标/ABI 矩阵、限制、工具 JSON schema、结构化错误、可运行小例子和精确安装身份。MCP 提供这些材料与操作，不要求模型先训练过 HIA。

仓库的真实工具目录已经覆盖这一流程：

| 阶段 | 已有工具 | 关键职责 |
| --- | --- | --- |
| 学习与输入 | `hia_describe`、`hia_artifact`、`hia_read` | 读取实际语言/后端定义，保留不可变输入，分页读取完整材料 |
| 上下文与改写 | `hia_context`、`hia_inspect`、`hia_candidate` | 绑定目标、负载、预算及精确 base，在隔离候选上改写 |
| 检查与编码 | `hia_verify`、`hia_emit` | 区分 Core 接纳、行为等价和机器码 refinement，输出选定 producer 的机器码 |
| 衡量与版本切换 | `hia_evaluate`、`hia_adopt`、`hia_rollback`、`hia_slot_status` | 保留完整测量和失败，检查 generation/epoch、在途使用和状态兼容 |

这是[现行 12-tool catalog](https://github.com/TrillionniumFoundation/Hepta/blob/4fd4ea8cb57663b5e5b43c10bc6ed4767c3fcb05/docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json)的职责映射，不是新增的工具名称建议。这里的 adopt/rollback 不等于撤销已经完成的外部 I/O。

建议维持实际已有的链：发现能力 → 捕获上下文与目标 → 创建候选 → Core 接纳 → 机器码生成 → 最终字节验证 → 实测 → 采用/回滚。Agent 可以提出 Core 改写和目标专属 machine plan，两者均需检查。

```mermaid
flowchart TD
    A["Agent：上下文与成本目标"] --> B["HIA / Core 候选"]
    A --> P["目标专属 machine plan"]
    B --> C["Core 接纳与语义关系"]
    C --> E["确定性直接编码器"]
    P --> E
    E --> V["最终机器码与 ABI 验证"]
    V --> T["受控执行与实测"]
    T --> D["采用或回滚"]
    C --> R["拒绝与结构化诊断"]
    V --> R
    R --> A
    T --> A
```

现有 machine-plan v1–v5 有有界布局能力，包括经验证的标量寄存器分配及冗余栈槽删除；并非已经拥有任意全程序内联、向量化、并行化或跨模块优化。上下文可以帮助搜索，但候选必须绑定它；本轮已观察到错误上下文被 `E_HIA_RECEIPT_BINDING` 拒绝。

源码还表明，当前实现不能描述为“全部优化已经由 Agent 完成”。`tools/generate_hia_selfhost.py` 的默认 `document(compact=True)` 会先做 `compact_authoring_cfg`，再做 `fold_authoring_constants`；它们整理的是编译器自身生成的 Core，包括参数转发块、未使用的标量边参数、字面量 wrapping 运算和转换。`total_scalar_functions` 允许有界、无环、纯标量 author 函数的提前求值，并不是通用内联器。原生 `load_var` 还会复用刚写入的 RAX 值，或直接生成已知常量的立即数装载。这些是现存的确定性作者转换和局部编码规则，不能与 Agent 对用户程序的上下文搜索混为一谈。[当前源码](https://github.com/TrillionniumFoundation/Hepta/blob/7fb3fdd15bf2be1ec02fd1c1851a3bbfeb505894/tools/generate_hia_selfhost.py)

因此，可以将优化决策交给 contextual Agent，同时让汇编器保留确定性翻译、目标约束和编码职责。已有转换规则应逐项版本化、公开前提并验证最终字节，而不是为了“AI native”的名称移除可靠规则。直接机器码后端是这个接口的一部分；Agent 仍应通过完整候选、验证、测量和采用协议接入。若上下文中的输入范围、硬件特性或状态假设发生变化，就必须重新检查适用条件，不能沿用另一上下文的通过结果。

真实 Rust stdio MCP、私有 SSH 与已安装 HIA Worker 在精确 `ee6104 / 4959` 配对上通过原 30 项开发检查，记录含 155 条 ToolClient、33 个唯一 retained owner、122 个最终不重复终态。三条 transport 均 exit 0；原 warning 和预期拒绝保留。

客户端存在独立缺口：服务器 12-tool catalog 与本会话 11-tool 投影不一致，缺 `hia_slot_status`，候选格式投影也较窄。只读核对未找到可调用的 catalog refresh 接口，原因仍未知。修改服务源码或伪造同名工具不能证明当前客户端已恢复。

## 四、形式化安全的边界

| 层次 | 需要检查的关系 | 当前范围 |
| --- | --- | --- |
| Core 接纳 | 类型、CFG、effects、owner/borrow/move/drop 与接口 | 已有实现和测试；原生诊断逐单元迁移，尚非完整默认闭环 |
| 优化正确性 | 声明输入、状态、可观察效果下的等价 | 有有限标量/资源关系 profile，不覆盖任意循环、递归和模块改写 |
| 最终机器码 | 实际字节对 Core 的 refinement，ABI/栈/寄存器/内存关系 | 有独立字节检查和 selected Lean/SMT 路径，必须保留范围 |
| 实际执行 | 加载字节、调用 ABI、映射、输入与清理 | 若干平台 profile 有实际观察，不能推广到任意设备或调用方 |

对错误规格的正确证明仍可能证明错误目标。独立实现能降低共同错误风险，但不自动成为形式化正确性证明。工具、模型、引导链、ABI、装载器、内核、硬件和外部输入均有假设。摘要和固定点是身份/一致性证据，不是语义证明。

selected SafeCore 对无环 CFG、块、操作、参数、借用、文本和栈都有明确界限；selected Lean 路径更窄。诊断镜像的 938 个样例同样不能替代全输入机器码 refinement。

具体地，现有 selected SafeCore 是无环 CFG、至多 16 块、64 操作、6 个 ABI word、1 个借用、64 KiB text 与 16 KiB stack 的有界范围；selected scalar-call 路线另有最多 4 个非递归函数的限制。所查 selected Lean 入口的单块 u32 常量及 wrapping add/sub 证明，不自动覆盖其他操作和资源模型。这些具体限制应进入 Agent 的能力发现和拒绝信息。

完整的验收义务应串起来：原程序满足所声明的规格；Agent 改写保持约定的返回值、内存变化、错误及外部效果；最终机器字节实现该 Core；加载器实际执行的字节就是已检查字节；目标 ABI、调用方、内核和硬件满足明示假设。仅有前两项无法排除编码器错误，仅有最后字节身份也不能证明其语义正确。能够静态消除的检查可在证明后消除，尚无法证明的边界仍需拒绝或运行时检查。

比普通 Rust 借用检查更强的特定保证是合理目标，例如数学后置条件、终止性、资源界限或完整 I/O 轨迹不变。Rust 也可结合 Verus 证明额外性质，不能以“Rust 只有 borrow checker”作为全面胜出的基线。无法静态证明的性质，需要拒绝程序、限制支持范围或保留必要运行时检查。

方法论参考：[CompCert 语义保持](https://compcert.org/man/manual001.html)、[seL4 验证假设](https://www.sel4.systems/Verification/assumptions.html)、[Rust 未定义行为边界](https://doc.rust-lang.org/reference/behavior-considered-undefined.html)、[Verus](https://verus-lang.github.io/verus/guide/overview.html)。外部工具的证明不迁移为 HIA 的证明。

## 五、性能证据

直接机器码输出提供精确控制机会，不自动产生最优代码。相同算法生成相同最优指令时可以打平；“每个程序都严格优于 Rust/C++”不是可诚实承诺的通用目标。应声明负载、设备、指标、前提和回归阈值。

已有 reader 对等实验中，HIA 新版相对旧版耗时下降约 34.30%/36.05%，但对应两组强优化基线仍比 Rust 慢约 16.27%/11.78%，比 C++ 慢约 21.57%/18.20%。这些数字仅代表原实验。

f14 prefix 候选通过 20,051 个输入、40,102 次原生调用，少 546 bytes、20 个操作、两个块，其余 80 个机器函数相同；固定八对测量却全部变慢，CPU 约增加 3.7877%、wall 约增加 3.521%，因此拒绝采用。代码更小和操作更少不足以推出更快。

本轮来源捕获、Python 元数据及 Runtime schema 借用优化属于控制路径成本。schema 候选两套固定八对 CPU 比值约 0.33049/0.31476，是纯校验器局部收益，不是整个 MCP 或生成机器码的收益。

后续评测须保留强优化/LTO 基线、相同算法与输入、实际 CPU、全部 warmup/样本、预声明顺序、尾延迟及代码/内存成本。Agent 搜索、证明、构建、测量、发布和回滚也属于动态优化成本。

## 六、跨平台和手机

| 平台 | 已有实际范围 | 尚欠缺的代表性范围 |
| --- | --- | --- |
| Linux x86-64 | 直接机器码、多版本 Core、有界自举；`4959` 原完整 Core CI/M3 成功 | 全 Core 无宿主对象依赖、完整证明、生产默认原生链 |
| Linux AArch64 | 直接对象后端及 v1–v9 能力/验证路线 | 安装态和 ABI/profile 独立资格，不继承 x86 固定点 |
| macOS ARM64 | `4959` 实体原 11 程序/868 案例，加载字节、整数 ABI、RX 一致 | 有限 scalar 外的完整应用 ABI、FFI、系统接口 |
| Android ARM64 | 同版本新单次原资格完整 11/868，旧失败另留 | JNI/APK、FP/SIMD、完整应用 ABI、GPU/NPU |
| Windows | 本轮没有合格的通用支持结论 | PE/COFF、Win64 ABI、加载、异常和系统接口 |
| iOS | 本轮未取得资格 | 目标工具链/ABI、发布与执行限制、运行时 |

Mac/Android 当前公共 scalar 范围为单函数、单基本块、0–6 个 u8/u32/u64 参数、一个结果、最多 64 操作，无通用 effects。868 案例是该范围的证据，不能扩写成手机全部功能可用。可移植 Core 要分别生成目标二进制；Android CPU 支持不等于 Hexagon NPU 支持。

“局域网内可调用某设备”“同一 Core 能在目标 CPU 执行”“同一个完整应用可在该 OS 安装运行”也需分别验收。网络可达不补齐 JNI、权限、后台生命周期、驱动和 NPU/GPU 的缺失。合理的统一入口应发现每台设备的 ISA/OS/ABI 和能力，选择同一 Core 的目标产物，再通过相应运行时执行。

Android 原失败虽 adb exit 0，stdout 却在半行截断，gate 正确拒绝。后续观察发现系统临时目录当前用户配额接近耗尽；新资格在私有 ext4 目录先验写入/fsync/读回容量，源码和原预算不变，最终完整通过。旧瞬时 errno 未保留，不能把后续配额观察写成当时根因的证明。

## 七、语法方向

保留 canonical v1，继续确定性 v2：注释、entry 参数复制、带类型常量和短调用。所有便利写法应保留原文本与 canonical Core 来源关系。不要根据自由文本上下文猜测溢出、移动、释放、effects 或 ABI。

优先统一模块接口、命名空间、imports/exports、签名、effects、返回借用来源、ABI 和 source map。owner/borrow/move/drop 可有友好写法，但须展开为明确操作。物理寄存器、对齐和调用约定保留在目标专属 machine plan，保护 Core 可移植性。

Agent 易用性的关键是精确 capability manifest、完整 schema、支持矩阵、小例子和结构化错误。语义升级应有可检查的迁移关系，“模型大概懂了”不能替代接纳检查。

## 八、后续 blocker 与完成条件

| 优先级 | 工作 | 可复核完成条件 |
| --- | --- | --- |
| P0 | 完整原生 Core 接纳与诊断 | primitive/composite/module 实际消费；首错/位置一致；原生样例与剩余证明范围明确 |
| P0 | 18 项对象原语和四适配器 | 实际 HIA owned bytes/arena ABI 替代，保持资源/错误语义和调用依赖观察 |
| P0 | 原生编译器与完整 MCP 组合 | 完整 compiler-object 六调用、G3 的 284 次、word64/slot-packer 的 20 次已通过；完整 62 源和最终 35 次打包正在执行，之后验收独立准入、服务和 Worker 生命周期 |
| P0 | 最新 audited-native | 原完整 123 项、最终来源和 owner 清理成功；旧取消/未知保留 |
| P0 | 客户端工具投影 | 实际客户端和服务 schema/版本一致，包含 slot status 和实际格式 |
| P1 | 完整跨平台 profile | 每个 ISA/OS/ABI 独立构建、加载、行为验收；手机系统接口单列 |
| P1 | 扩大证明语义 | 明确新 opcode/CFG/资源/调用范围与最终字节关系，写清假设 |
| P1 | 全程序优化 | 对等强基线、完整成本、真实设备；达标采用，不达标保留并拒绝 |
| P2 | 表面语法/SDK | 确定性展开、模块契约、迁移来源及 Agent 冷启动实例可复现 |

“绝对安全”和“所有程序严格快于 Rust/C++”不能作为可以诚实盖章的工程条目。能闭合的是确定语义、支持集、目标设备及指标下的具体义务。文档数量、任务运行时长和计划性自动任务不能代替完成证据。

## 九、最新执行状态

### 已发布且实际执行的结果

| 精确来源 | 实际结果 | 资格边界 |
| --- | --- | --- |
| 7fb3fdd1 程序结构 | 1,131 输入、2,274 原生入口、2,368 观察、17 组 | 程序结构组件 |
| 4a23f7da backend-support | 328 输入、672 原生入口、740 观察、10 组，含六个大型边界 | 原 Emitter prefix，非18类对象原语全部退休 |
| 9a26894f Core value | 32 固定输入经 direct/selection，加协议控制，共74入口、115观察、3组 | 三类原有值错误；其他错误仍UNPROJECTED |
| 9a26894f compiler-object | 34 source controls、新11/11 cold、38次M0、15项Worker检查/49进程观察、六调用均通过 | 受限operator profile，非默认MCP全部闭环 |
| 9a26894f 集成源 | 27文件、102项source tests、格式归一后另7项、220 source/64 role/62输出/12 tool author重放 | 指定检查通过，非全部GitHub CI |
| Runtime 09ec4719 | 原CI成功；两配置分别3016、2971 tests，原skip保留 | schema helper局部优化 |

9a完整源码为6,406文件、215,853,199 bytes；tree为fd95168f8d9979f8351ce9b220301357ecd8e237。本地和GitHub的27个blob、tree、parent、原提交均已回读，strict fsck通过。检出历史是shallow，不称完整Git历史。五个新Python文件仅做结尾空行/尾空白归一，完整AST含字符串及type comments独立相同，原字节保留。

**backend-support 修复及原生资格。** 原整数decoder对合法metadata:1.0及const.attrs.value:1.0出现真实错拒。仅替换原full-JSON的atom/decode_json，另外31函数AST不变；原284 gzip逐字保留，追加44反例。修复后HIA为33函数、652块、3500 ops+terminators，原生镜像202835 bytes；672调用通过。原20秒wall/10秒CPU/3秒cleanup、256MiB AS、8MiB stack均未扩大，原失败另留。

**Core value 原生资格。** HIA保留原whole-Core算法和首错顺序，为undefined/nonlocal/consumed三类记录位置；81函数、1477块、7574 ops+terminators。B0/B1/B2/component四构建阶段通过，B1=B2；实际镜像533019 bytes。三个原owner均exit0、stderr0、ECHILD；完整错误元组、RX非写映射、入口地址/ABI、实际加载字节与完整源码身份前后一致。74次入口是有限资格，不是全Core证明。

**compiler-object 的真实缺陷与修复。** 原e660先发现Python3.12误引3.14的rpds扩展；独立环境修好后Worker通过，CLI却在六调用前拒绝原receipt。原因是持久owner JSON与返回封装相差supervisor_returncode/receipt_sha256两个派生字段。修复严格核字段并集、整数零和原receipt完整摘要，拒绝持久记录伪造返回专属字段；原argv/env、期限、输出和清理检查保留。

新9a重新执行cold、M0、Worker和六调用，不继承旧资格。完整编译器126函数/1520块/8057操作，原对象SHA256为f84ed62f275337a0aad8d69a4216116efb6791147b468d9f04f69d2f11f344f6。G1=G2为b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96。消费者三个输入结果5381、262725122、3862580485与独立计算及完整输出一致。另一个只读owner核对4 M0+49 Worker+6 consumer=59份原记录；不冒充cold嵌套owner普查。完整源码、解释器、依赖前后相同。

### 完整 MCP 和剩余源码资格

原build.py实际成功状态是CURRENT_MCP_THREE_NATIVE_ELFS_ASSEMBLED_UNEXECUTED。62源每源10次编译+25次bridge，共2170次；三个最终ELF另需35次打包，总计2205次，不含前驱。必须保留的固定backing至少5548MiB（5.41796875GiB），另有248个frontend arena、输入、镜像、lineage和日志。后续准入绑定原inode和完整字节，不能删大缓冲或以解压副本替换同一物理资格。

新的只读容量核算复用了原62份workspace和facts，逐一核对当前9a的62源以及7个分区/序列化/arena实现与原e660相同，没有重分区或运行native。62源consumer backing精确为2,949,500,400 bytes；连同bridge和最终35次package的有界产物大小，全部mutable backing为6,427,172,020–6,825,551,540 bytes（约5.986–6.357GiB）。这不含输入、来源映射、镜像副本、产物、日志、前驱和归档，不能当整个输出目录的严格上界。现场外盘可用40,722,731,008 bytes；全构建保留双并发，使用外盘独立TMPDIR和输出，原native预算不变。外层24小时只是全部62源原构建的保活上限，不是40小时工作的替代，也不构成任何通过结果。

tmpfs原baseline明确失败：seed4次和G1四角色各10次，共44次有完整PASS；G2-graph首个request之后发生EDQUOT，owner/report/chain记录为空。G2完整调用数和原清理终态不能补猜。完整source/deps/cold前后相等，recursive未启动；随后确认原相关进程不存在，历史缺失保留。

新开发盘实际分配12GiB extent，在开始/中点/尾部各写入、fsync、读回1MiB，挂载选项不改，原准备owner exit0。新位置baseline124次和recursive160次全部通过，29个原阶段合计284次调用；外层owner exit0、stdout完整、stderr0，完整source/deps/cold前后相等。内层20/10/3与原输入不变。原baseline耗时74.468秒、recursive262.453秒，均为资格观察，非性能对比。

同一9a原始G3上，完整word64 object和slot-packer各10次原生编译均已通过，外层owner exit0、输出完整持久，合计20次；源码、依赖和cold原件前后一致。word64 report SHA256为9de273aa6dac1eadc92a768c07356dd609452b884275c9d16e7a7e5150d6f202，slot-packer为883f3da21357cedeb083ef979e10d776930ca65f7f4ab8f34fe945aed0da396e；原汇总17649 bytes/d52223a586829551504572cb109a20cc2b8728a341b9c41f5108a4d0ca479495。两阶段约579.35/564.38秒包含大量原lineage准入和物理对账，不能作为生成代码运行速度。完整62源原构建已以两个独立driver并发首次启动，原owner为1a2cddcaa39-13a23-5a9e，仍待自身成功终态。它覆盖所有62源和2205次计划调用；不从已成功前驱继承全产品资格。

历史readmit/discovery仍固定f94386a产品。新的current-source四文件v2通过20项source-only检查；7轮transport用的是测试替身，native和服务执行均为0。独立审查发现新discovery未绑定其自身执行代码，readmit自身来源也须从前置捕获贯穿到后置复核，已形成v3修复和4项新漂移负控；24个不同测试方法通过直接unittest及原仓库gate两入口，两个入口分别24/24、0 fail/error/skip。该批仍为source-only，native/VM均0，原结果SHA256为42e8fbd1401f41689991e9a51bf70998355e281458346a4bb1cfbae88f1687ac。固定9a产品来源与新qualifier自身来源分别记录，原p.admit_package全量准入继续强制执行。历史discovery即使通过，也只覆盖初始化、ping、目录和三个本地只读方法，不含Worker编译/执行生命周期。

owned scalar wrapper已有6项VM smoke和10项source controls，122输入oracle在新位置重建后与原174855-byte gzip逐字一致。首次125个私有entry/return加1个公开生命周期已实际通过：109个raw案例、4个短buffer、6个真实caller各emit与原compile重发射共12次；原owner exit0，140.825秒，1134个私有依赖源逐字与物理身份前后一致。完整结果172584 bytes，SHA256 9c1b7ab706ad6bfe00756a76e1689404a81b2f0b8651f4c6b73b4f4a1b211233。该批native 0，13个大型native案例仍待独立资格，18+4宿主原语尚未退休；旧SSD容量HOLD和无可信终态记录保留。

Core flow候选为82函数/1480块/7624 ops+terminators，原算法去注记后AST一致，398765-byte HIA与87-input fixture按原SHA恢复。首轮计划177VM的owner丢失可信终态：现存43对prior/candidate状态和完整错误元组相同；第44输入写出中途截断，ERROR traceback未留，具体errno/source-after/cleanup未知。原supervisor/child已不存活，整组仍UNKNOWN。后续完整新资格必须独立记录全部87输入，不能仅接43之后。

之后的独立源码工作已逐项映射45个BODY拒绝点，并给六个call-interface诊断增加确定的错误投影。新source-only生成实际为82函数、1482块、7646操作，仍低于原限制（余54块、546操作）；完整HIA为399893 bytes，SHA256 6d8892dbbf4c44acb4c69490095989b684d72841ca1f942499664f6d5762ff98，尚未经VM/native资格。资源前驱顺序疑点的四块见证只取得纯Python实际拒绝：E_HIA_LOAN，位置f/right/terminator；HIA行为仍是静态预测，不把它写成已证实的原生错误。旧57f1/58b2仍UNKNOWN，没有另换身份补写其结果。

旧指令契约full-v3仍UNKNOWN，231次定向VM不冒充全3806矩阵。早期92项混合gate中91PASS/1FAIL的原cold180秒timeout也保留，原-9及三秒cleanup/ECHILD不改；其原实际native调用数未知。Core integer-only wire的四个小数/指数格式E_HIA_FORMAT回归已进入4a23/9a，与Agent full-JSON域分别保持。

Runtime e8ae集成保留main全部11个并发Colab文件。format、两配置check/clippy已过，整组Rust CI仍执行中；Cloud Compute Offline Tests成功，main尚未推进。Hepta9a整组Core/formal/platform CI尚无成功终态。已发布源码和关键原生记录保存在GitHub/Library，离线期间新材料保全于ROG/V8；恢复副本不重建旧进程或inode。

## 可复核材料

- [HIA_CURRENT_G3_9A26894F_NATIVE_OBSERVATION.json](HIA_CURRENT_G3_9A26894F_NATIVE_OBSERVATION.json)：9a基线与递归三代的284次原生调用。
- [HIA_CURRENT_WORD64_SLOT_9A26894F_NATIVE_OBSERVATION.json](HIA_CURRENT_WORD64_SLOT_9A26894F_NATIVE_OBSERVATION.json)：同一来源word64与slot-packer的20次原生编译。
- [HIA_CURRENT_MCP_READMISSION_SOURCE_V3.json](HIA_CURRENT_MCP_READMISSION_SOURCE_V3.json)：新独立入口的24项source controls、两次实际gate与仍待的真实服务资格。
- [HIA_CURRENT_MCP_READMISSION.md](../HIA_CURRENT_MCP_READMISSION.md)：实际参数、两套来源身份、完整准入和有限discovery的使用范围。
- [9a集成提交](https://github.com/TrillionniumFoundation/Hepta/commit/9a26894ff9da20a9da97e616205b28c9f58c65ad)：已经发布的Core value、compiler-object owner修复、CI入口和原来源契约。

各项原始输入、输出、进程终态、失败及来源清单另行保全。归档保存可复核字节，不能重建当时的原文件身份、内存映射或进程状态。新来源、平台或部署入口需其对应的实际验收。
