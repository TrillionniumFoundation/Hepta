# HIA 全仓架构审计与阻塞记录（2026-12-09）

## 结论与交付状态

HIA 已具备独立语言、直接机器码生成和有实际执行证据的有界原生自举。最新原生分支远超过一个 Python 包装器或演示汇编器。本轮实际完成了该分支的七阶段原生冷构造，并独立核验来源、安装文件和执行收据。

但“整门语言及整个产品完全自举”“全部平台完整交付”“任意程序绝对安全”“普遍快于 Rust/C++”“一份机器码适配局域网所有设备”均不能由现有证据推出。项目自身的当前支持契约也明确保留未资格化项。具体模型、来源、目标、输入域、机器产物和安装链必须分别验收。

本轮完成四类缺陷的代码修复：主线 macro 安装身份、通用 SHA checked-word author、跨 Python 版本的 AST 身份、三份开发模板的语言后缀。主线修复已经发布 [PR #1232](https://github.com/TrillionniumFoundation/Hepta/pull/1232)。另外三个修复有本地提交和定向测试，尚未发布远端。源码包修复仍在整合，最后完整相关测试为 45 项中的 44 项通过、1 项旧 manifest 比较错误。

执行环境随后从 reconnecting 变为 offline，接口报告 exec-server transport disconnected / recovery timed out。完整原生 cold 和修复后的全树检查未取得终态。本文把它们记为 UNKNOWN；没有把中止改写为 PASS、timeout 或 OOM。下文分别标明当前执行、历史证据复核、源码存在与尚未完成。

## 1. 审计范围与固定来源

| 仓库与来源 | 完整 commit | 跟踪文件 | 跟踪字节 | .hepta | Python | Rust |
|---|---|---:|---:|---:|---:|---:|
| Hepta main | 56a6b17d4a01da4b11ebba547575e9b7981a9600 | 2,884 | 79,417,230 | 181 | 1,179 | 48 |
| Hepta native | 7dffa867f8fa6cea68ecc1eafb373196850c0468 | 9,501 | 607,307,113 | 1,752 | 4,300 | 53 |
| hepta-runtime main | 69b34953bc4fd3bedc2170374a993df08c2fad69 | 5,349 | 162,799,472 | 0 | 594 | 561 |
| hepta-runtime native | 6723b0868ae3c8d0a684786b97cc38301e4274c0 | 8,021 | 295,256,282 | 511 | 1,510 | 617 |

native 分支分别为 codex/hia-native-closure-20261209-feca16 和 codex/hia-native-postfork-closure-20261209-feca16；报告发布前通过 GitHub ref 重新确认仍指向上述 SHA。

范围包括两个仓库的完整 Git 文件清点，以及语言、机器码后端、自举构造、来源身份、打包与安装、MCP/Worker、NDU、形式化检查和跨平台关键链的深入审阅与定向实跑。大量文件为历史 evidence、生成源和开发工具。文件清点不等同于逐行证明所有文件，也不等同于跑完全部仓库测试；本报告不作这两项声明。测试组有重叠，不累加成“总覆盖率”。

## 2. HIA 是什么语言

### 2.1 独立性成立，准确类别是带类型的抽象汇编

HIA 有独立 hia-asm.v1 文本语法、Core 数据模型、解析、验证、SSA/控制流、所有权/借用及资源语义。x86-64 路线直接构造指令、重定位和 ELF，不需要先把用户程序交给 C、Rust 或 LLVM 编译。因此“不是一门语言，只是调用其他编译器的包装器”不符合当前实现。

它也不是每条源指令恰好对应一条硬件指令的传统 ISA 汇编。buffer、checked arithmetic、chain、借用、多返回值和控制流会展开为具体指令与 ABI 行为。称其为抽象汇编或智能汇编可以成立；其中“智能化”主要描述 Agent 使用和优化工作流，不是形式语义自动正确的保证。

核查入口：

- [x86-64 程序 lowering 与 ELF 路线](https://github.com/TrillionniumFoundation/Hepta/blob/7dffa867f8fa6cea68ecc1eafb373196850c0468/hepta/hia_program_native.py)
- [x86-64 指令编码](https://github.com/TrillionniumFoundation/Hepta/blob/7dffa867f8fa6cea68ecc1eafb373196850c0468/hepta/hia_machine_x64.py)
- [AArch64 直接程序后端](https://github.com/TrillionniumFoundation/Hepta/blob/7dffa867f8fa6cea68ecc1eafb373196850c0468/hepta/hia_program_aarch64_direct.py)
- [AArch64 直接机器编码](https://github.com/TrillionniumFoundation/Hepta/blob/7dffa867f8fa6cea68ecc1eafb373196850c0468/hepta/hia_machine_aarch64_direct.py)
- [AArch64 ELF 写出](https://github.com/TrillionniumFoundation/Hepta/blob/7dffa867f8fa6cea68ecc1eafb373196850c0468/hepta/hia_machine_aarch64_elf.py)

### 2.2 不能把其他路线混为一谈

x86-64 直接发码、AArch64 直接发码、AArch64 LLVM execution/reference 和 RISC-V LLVM object 路线同时存在。AArch64 直接后端接受 primitive Core v1–v9；另一个 hia_program_aarch64.py 调用 LLVM/Clang/lld。后一条路线的存在不能否定前者，也不能把前者的独立性推广给所有目标。

shared 发布已有 native / verified linker 选择，同时保留显式 hosted fallback。是否调用外部 linker 必须按所选路线回答。

解析、类型检查、lowering、寄存器安排、ABI、编码、重定位与链接仍有实现正确性问题。把执行这些步骤的程序命名为“汇编器”，不会消除它们的语义责任。

### 2.3 三个 .hia 文件实际是开发 DSL

本轮发现的 admission.hia、construction.hia、policy.hia 是 Python AST 语法开发模板，由开发作者生成真正的 .hepta。修复将其保持字节不变地更名为 .author.py，并更新精确引用；没有把 Python 模板冒充规范 HIA，也没有声称这项命名迁移完成了作者自举。

## 3. 能否自行实现整个 backend/core

### 3.1 已有真实而深入的自举

最新树中已有 HIA 编写的 scanner、parser、checker、emitter、linker/packer、source builder、发布和多种服务组件。有原编译器固定点，也有修改实际 encoder 后的 successor 自举证据。这不是仅把固定输出字节嵌入演示程序。

必须区分五个层次：

1. 一份限定 profile 的编译器源能编译自己。
2. 修改真实编译逻辑后，successor 还能编译自己并执行。
3. 产品所需的 Worker、MCP、构建、发布、持久化等全部实现来自声明的当前来源。
4. 同一来源通过 cold、安装、installed rebuild、接口、adopt/rollback 和旧依赖退役门禁。
5. 每一个目标平台分别完成第四层。

前两层已有很强证据，第三层已有大量真实实现；第四、第五层尚未共同闭合。

### 3.2 main 与 native 不能混判

main 的支持 profile 为 v92p-native-closed-output-before-exec；native 的支持契约为 v96-borrowed-u64-flat，语言覆盖文件仍标 v95-bounded-recursion。最新实现接受 v8/v9 输入，内部返回值最多六个，并有有界普通及相互递归。不能沿用旧主线“非尾递归不支持”的结论描述最新分支。

当前 profile 仍明确有 1 MiB source/output/workspace、128 functions、1,536 blocks、8,192 instructions、每函数 2,048 SSA names、16 parameters/arguments 等限制。有界递归为最多 256 live frames、6,291,456 字节 private frame 总预算。它们是可验收的有界产品条件，不是任意 HIA 程序已全自举。

[当前支持契约](https://github.com/TrillionniumFoundation/Hepta/blob/7dffa867f8fa6cea68ecc1eafb373196850c0468/docs/HIA_SELFHOST_CORE_SUPPORT.json) 明确保留：

- compiler_correctness_formally_proved = false
- native_execution_is_security_sandboxed = false
- support_declaration_is_execution_evidence = false
- whole_HIA_language_self_hosted = false
- whole_native_qualified = false
- production_activation_claimed = false

### 3.3 本轮最新原生七阶段构造实跑

固定来源 7dffa867，逐个验证 bootstrap manifest 的八个可执行文件。实际调用 hia-cold-build，环境 PATH 为空、LANG/LC_ALL 为 C。外部 Python 只负责启动和保存观察；构造本身通过原生入口执行。

原来放在 /workspace 内的 output 立即返回 65。其 output admission 要求祖先不含 .git，而 /workspace/.git 存在。保留原失败后，改用私有的非 Git /tmp 输出目录，同一源码与二进制完成构造。没有删除 Git 元数据或绕过权限。

| 实际观察 | 结果 |
|---|---:|
| 入口退出码 | 0 |
| stdout | 128 字节 HIATBOK1 收据 |
| stderr | 0 字节 |
| 外部调用时间 | 158.058943077 s |
| 原生 owner 执行时间 | 118.647627777 s |
| owner 清理时间 | 0.001222231 s |
| 内部时间预算 | 原 180 s + 3 s |
| 来源文件 | 1,911 |
| 安装文件 | 51 |
| 成功阶段 / plan nodes | 7 / 5,394 |

阶段 nodes 为 1,187 / 1,198 / 1,305 / 939 / 307 / 307 / 151。独立 readback 核验所有 source SHA、installed bytes/mode/uid、七份收据及完整 journal、owner cleanup、source/toolchain manifests、重建入口与原 ELF 完整一致。

关键 SHA256：

- 入口 hia-cold-build：caff3dda1bf80154584b94adba6c2c57ffe9d86023d0c92cb4d860adef10c424
- public receipt：998cc7515bf8d11aa825bda633d3030eee6e0852972beec8b226f49886d1636e
- source manifest：43567be2b3c560284e3a915f7043a927f326e524c7a0535242a6cb0b62de458c
- toolchain manifest：f97db1a76ba81d2855e580b5501ea08ae8e627cb846f178f8fa7bbc93b98d451
- 新 hia-cold：18f96a2ea630c837d439e33d7ab647012e01622416efd5249a6cf5a748728523

ptrace 在当前环境被拒绝，因此 syscall/exec trace 未取得，不能宣称原 trace harness 全过。该成功是 public entry 与完整 receipt/readback 的成功。

随后立即启动原 60-phase cold；最后观察为 35.531 秒时 reference phases 运行，已有两个 .hiaqar。环境离线后未取得退出码或 final-cold.json，状态 UNKNOWN。source-bootstrap、ordinary release、installation、installed rebuild 尚未启动，不能用七阶段构造替代它们。

另一次旧 main 的完整 cold 有确定失败：原 180+3 预算下 180.494 s timeout，完成 10/38 phases。B1=B2=B3 与 M2=M3 的局部固定点成立，但完整 cold 仍是 FAIL；它也不能代表最新 60-phase 分支的结果。

## 4. Agent、MCP 与 contextual AI native

结合 hepta-runtime 提供可发现的工具接口是正确方向，而且仓库已经实现大量内容。当前连接器实际暴露十一项：describe、artifact、read、context、inspect、candidate、verify、emit、evaluate、adopt、rollback。native MCP 服务源码另包含 request_history、request_archive、usage_stats 三项扩展。

这三层必须分别核对：源码能力、已安装 catalog、实际正在运行的服务能力。连接器的十一项列表不能证明新服务的十四项已全部部署。

Agent 不需要在模型预训练阶段认识 HIA；它需要从与安装版本绑定的 schema、指令目录、能力矩阵、错误格式和最小示例学会当前 profile。建议的使用闭环是：

- describe/context：获取实际 installation、backend、catalog、helper 与 target pins。
- candidate：产生有明确语义、前置条件和计划的 HIA 候选。
- verify/emit：验证候选，并把证明绑定到实际机器产物。
- evaluate：在同一环境和预算下做正确性与性能观察。
- adopt/rollback：只采用合格产物，保留来源、代价、原始结果和回退能力。

直接后端是发码边界；Agent 的接入面应是这些有结构、有身份的操作，不应只有“交一串字节并执行”的接口。

允许 Agent 负责跨函数布局、内联决策、向量化候选、数据布局和算法选择，后端保持确定性，是成立的架构。但确定性 lowerer、编码器、ABI 和 verifier 仍必需。更准确的目标是“不依赖未经验证的隐式优化”，而不是“没有任何编译职责”。

本轮 live describe 返回 completed catalog，但随后读取其 artifact 得到 HIA_OBSERVATION_UNAVAILABLE。追查关联的是 2026-11-25 的旧任务，exit 127、旧 venv/bin/python 不存在；当前 observer 因旧 terminal 缺 durable stream witness 而返回 unknown。x230 当前 SSH 也不可达/未认证。因此该 describe 可能来自缓存，不能当成本轮健康 Worker 的证明；没有据此伪造新的成功请求。

[当前十一项目录](https://github.com/TrillionniumFoundation/Hepta/blob/7dffa867f8fa6cea68ecc1eafb373196850c0468/docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json)；[native MCP 服务边界](https://github.com/TrillionniumFoundation/Hepta/blob/7dffa867f8fa6cea68ecc1eafb373196850c0468/docs/HIA_NATIVE_MCP_SERVICE.md)。

## 5. NDU 能否宏观优化代码

可以将 NDU 用于选择下一步搜索、需要补充的信息、候选排序、实验预算、停止时机、跨任务复用与采用决策。宏观决策影响最终选择的代码，但不会自动保证代码语义或测得净收益。

应比较的目标是实际部署期节省，扣除 Agent、搜索、构造、证明、实验、回滚等成本。在相同信息、相同目标、相同预算与完成条件下，与 Fixed、Greedy、普通工具 Agent 和强静态策略比较。失败/未完成的任务不能被“已做完的部分节省”洗成收益。

已审阅档案给出的结论：

- persistent ranking 相比 prepared subprocess 有吞吐改进，但相同 24 组中普通排序全部更快。它证明了相对一个高开销包装器的改进，没有证明 NDU 净胜。
- 32-arm real-provider strong-control 中：Fixed 2/8、Greedy 7/8、Ordinary 6/8、NDU 7/8；没有全部完成，ndu_saving_ns 为 null，结论 HOLD。
- policy evolution 文件承认，若同信息的标量 DP 已精确最优，NDU 不能凭命名再超越这个最优解。
- native evaluator/ranker 的存在与构造身份，不能替代当前版本的完整经济收益实验。

下一项应是固定任务集合、统一完成门槛、held-out 输入、预算与价格记录的预注册比较，并把不完成率、错误率、p95 延迟和净成本同时纳入。不能以模型调用数少或某个包装阶段快单独作为宏观优化成功。

[Persistent ranking](https://github.com/TrillionniumFoundation/Hepta/blob/7dffa867f8fa6cea68ecc1eafb373196850c0468/docs/HIA_NDU_PERSISTENT_RANKING.md)；[Policy evolution](https://github.com/TrillionniumFoundation/Hepta/blob/7dffa867f8fa6cea68ecc1eafb373196850c0468/docs/HIA_NDU_POLICY_EVOLUTION.md)；[Strong control](https://github.com/TrillionniumFoundation/Hepta/blob/7dffa867f8fa6cea68ecc1eafb373196850c0468/docs/HIA_NDU_STRONG_CONTROL_20261107.md)。

## 6. verifier、安全性与 Rust 的比较

### 6.1 已有真实验证，不能贬低成只有 hash

当前实现包含独立机器指令/ELF 检查、Z3 位向量义务、subject/scope/solver input 身份，以及最终或实际 loaded RX 字节的绑定。最新分支有 signed multiply/divide/remainder/shift 等扩展；不能只按旧 unsigned subset 评价。

本轮固定 Lean 4.19.0，实际内核检查七个模型、114 个定理，并运行负向变异。另有 selected formal、register safety、initialization prefix qualifiers。最新语义与形式化库存测试 68 项全部通过；scope/loaded/input/solver custody 65 项中 59 通过、6 因指定 native decoder image 缺失而跳过。

这些是实质性成果，但当前等级仍为 kernel_checked_abstract_models。七个模型的正确性不自动等于整个 parser/checker/emitter/loader 与全部 ISA 的端到端 soundness。Hash 能证明对象身份相同，不能单独证明对象正确。

### 6.2 “绝对安全”不是现有结果，也不是合适的全域承诺

必须写明证明的性质、前提、输入域和可信基础。当前检查不覆盖任意循环、多函数/任意 owned memory、全并发与所有 ISA 的完整 refinement；系统还涉及实际 CPU、OS、loader、FFI、汇编适配层与初始信任种子。

可实现的目标是：对明确 profile 的最终机器码，证明内存边界、初始化、所有权/借用、资源限制、特定功能后置条件等。证明实际 loaded bytes 可降低对优化器和 linker 的依赖，但不会让整个机器及部署过程没有假设。

CompCert 的官方语义保持定理明确说明其源和目标表示边界；seL4 也公开 hardware、boot、assembly、DMA 等假设。应采用同等透明的证据边界，而不是宣传“绝对安全”。

### 6.3 可以在特定性质上强于 Rust，不能宣布整体超越

Rust 类型系统不是任意业务规格证明。若 HIA 对某个函数证明了功能后置条件、数值范围或资源上界，这些具体性质可以超过仅由 Rust 类型检查提供的保证。但要比较两者的 FFI/unsafe 边界、并发覆盖、库和工具成熟度、实际目标与运行方式，不能由少量 kernel 证明推导整个 HIA 产品更安全。

静态证明不必产生运行时开销；已证明冗余的检查可以移除。不过入口校验、资源预算、分配、隔离及实际降级路径仍可能有成本。应分别报告证明时间与运行时成本。

参考：[CompCert 边界](https://compcert.org/man/manual001.html)、[seL4 假设](https://sel4.systems/Verification/assumptions.html)、[Rust 中并非 unsafe 的行为](https://doc.rust-lang.org/reference/behavior-not-considered-unsafe.html)、[本仓库实际 final-loaded qualifier](https://github.com/TrillionniumFoundation/Hepta/blob/7dffa867f8fa6cea68ecc1eafb373196850c0468/tools/qualify_hia_safe_core_loaded.py)。

## 7. 性能：特定内核能赢，汇编器没有普遍全局最优保证

直接机器码减少中间依赖，不自动带来好寄存器分配、指令调度、向量化、缓存布局或全程序算法。当前普通 direct lowering 仍有大量栈槽；专门 AVX2/AVX-512 kernel 的优势不能代表所有程序。

### 7.1 已独立重算的 Rust 比较档案

历史来源 e9de97cee2a44cfbe044b245f2cf344c2cc3ef47，Ryzen AI MAX+395、CPU 15 affinity、shared host。原始压缩 JSON 的 671 cases × 21 样本共 14,091 samples 被重算，median 和比值一致。

- AVX-512：69 行中 42 行 HIA 更快、27 行更慢；行比值中位数约 0.92649，最差约 1.66795。
- AVX2：40 行更快、29 行更慢；行比值中位数约 0.86605，最差约 2.24892。

| 档案例子 | HIA ns/call | Rust ns/call | HIA/Rust |
|---|---:|---:|---:|
| sum 4096 | 12.93 | 67.4021 | 0.19183 |
| sum 65536 | 290.15 | 1139.131 | 0.25471 |
| copy 65536 | 578.6 | 768.85 | 0.75255 |
| sum 1 | 1.6708 | 1.00171 | 1.66795 |
| copy 4096 | 20.516 | 17.585 | 1.16668 |

档案 Rust 为 opt-level=3、target-cpu=native、panic=abort，但没有 LTO/PGO；实现不是所有场景中最好的手写 SIMD。地址布局等仍有限制。不能把逐行 median 的中位数解释为任意应用整体加速比。更新的 layout-v7 协议存在，但未发现完整结果。

### 7.2 同样存在优化 C++ 明显更快的反例

历史来源 b01c3587d94d6d5383b11e138d0761c114bfb9bc 的 affine ABI 实验，对所有 256 个 u8 输入验证语义。155 条 CSV、31 rounds、5 routes 已重新计算。GCC 14.2 使用 O3、LTO 等明确参数。

C++ median 为 2.47045 ns/call；四条 HIA 路线为 4.54849–4.83471 ns/call，paired median ratio 约 1.94954–2.05978。它是该历史任务的真实反例，不是最新全部后端的排行榜。

下一项性能工作必须固定同算法、同安全语义、目标、ABI、输入、缓存和代码布局；使用 Clang/GCC/Rust 的强优化、LTO/PGO 及合理手写 SIMD 对照；报告所有输入、尾部、代码大小、构造/证明成本和原始样本。不能承诺每个任务都胜过可生成同样 ISA 的 C++/Rust。

[比较方法与档案](https://github.com/TrillionniumFoundation/Hepta/blob/7dffa867f8fa6cea68ecc1eafb373196850c0468/docs/HIA_RUST_COMPARISON.md)；[C++ affine 原始证据目录](https://github.com/TrillionniumFoundation/Hepta/blob/7dffa867f8fa6cea68ecc1eafb373196850c0468/docs/evidence/hia-audit-20261206/affine-abi-benchmark/)；[GCC 优化选项](https://gcc.gnu.org/onlinedocs/gcc/Optimize-Options.html)。

## 8. 跨平台与手机

| 目标 | 已有证据 | 未闭合边界 |
|---|---|---|
| Linux x86-64 | 直接后端、有界自举、native 产品链；本轮七阶段构造成功 | 当前完整 cold、安装、installed rebuild 与接口联合验收 |
| AArch64 / Android | 直接 A64 后端、compact HIA compiler、历史实体 Android 自举与 encoder mutation | 当前共同 cold、完整 Core-JSON 交付、安装与 runtime/MCP 整链 |
| Darwin arm64 | HIA Mach-O/packer/admission 等；历史实体 Mac construction-receipt admission | 完整 60-phase Darwin cold、安装、任意 descendant adoption；不能外推 iOS |
| RISC-V | RV64GC/LP64D LLVM object 路线，较早有限 QEMU 记录 | 直接 native emitter、自举 compiler、当前完整发行 |
| Windows | 部分 process/path/Job Object/native helper 实现 | PE/COFF、MS ABI、完整后端/自举/安装/Worker 产品证明 |
| 手机 GPU/NPU | CPU A64 支持不能证明这些设备后端 | 各自 ISA/API、驱动和权限等独立工作 |

AArch64 compact 的历史物理证据不是空白：33 次 bootstrap、16 次真实 encoder mutation/restoration、34 Core scenarios、354 positive calls、25 trap processes、2 negative controls。固定历史 compiler 974,184 字节，处于 1 MiB 边界内。本轮实际执行的是 A64 emulator 和 retained evidence readback，不是再次操作实体手机。

Darwin 历史 admission campaign 6,198 calls，10 accepted、6,188 refused；本轮四项 reader 控制通过，不能改称最新 Mac 交付已通过。

默认 native wheel builder 仍有 Linux x86-64 限制，cold observer 与共同安装链也有目标限制。因此目前不能宣布“一套源码已经兼容局域网所有设备”。

应区分：

- 同一可移植 HIA Core 源码，经各目标后端生成多个产物；
- 同一机器码二进制；
- 同一网络服务协议；
- 同一设备能力，包括文件、UI、GPU/NPU、系统 API。

可追求的是第一、第三项配合明确平台适配层；不同 ISA 不共享同一机器码，LAN 连通也不等于 ABI 或部署权限兼容。Android 还涉及 Bionic/JNI、可用 API、保留寄存器、ELF/page alignment、4/16 KiB 页与应用权限。Mac arm64 和 Android arm64 使用相同 ISA，并不拥有相同 OS ABI。

[Compact profile](https://github.com/TrillionniumFoundation/Hepta/blob/7dffa867f8fa6cea68ecc1eafb373196850c0468/docs/HIA_AARCH64_COMPACT_PROFILE.md)、[RISC-V 范围](https://github.com/TrillionniumFoundation/Hepta/blob/7dffa867f8fa6cea68ecc1eafb373196850c0468/docs/HIA_RISCV64_LP64D.md)、[Android ABI](https://developer.android.com/ndk/guides/abis)、[Android 页大小](https://developer.android.com/guide/practices/page-sizes)。

## 9. 本轮修复与验证账本

| 项目 | 原始缺陷 / 处理 | 最后确认状态 |
|---|---|---|
| F1 macro 安装身份 | discovery 保留 native_helpers_sha256，macro state 却只接受三字段；修复可选非零 hash 的保存及传播，仍拒绝未知/缺失/非法字段 | 主线 128 项通过；远端 e1479f2c01b63ce61f9300b2823e619ebfb28043；PR #1232 open，CI queued |
| F2 generic checked-word author | 通用 SHA 被强迫提供 discovery 专用六 helper；仅完整 family 进入逐 AST 强检验，其他来源保留通用语义 | 本地 da0f69b82556e6889f812d274d399b7992a04789；generic 10 通过、原 A64 35 最终全部通过 |
| F3 Python AST 可复现性 | 3.12 保留空 AST 字段、3.13 默认省略，导致相同源失配 bounded identity | 本地 ab4453056e8feac70cecb14569d4427d47ddac5f；真实两解释器与语义篡改等 5 项通过；完整 suite 曾 exit137 中止，未计 PASS |
| F4 开发 DSL 后缀 | 三份 Python 模板误标 .hia，阻断完整 core-only 检查 | 本地 997662f362d3652096d5161fbc4323931c13e1f5；18 项通过；旧 fixture 和 12 个 package test 方法保持原样；全树检查终态 UNKNOWN |
| F5 sdist 与来源身份整合 | 真实 archive 漏 docs/HIA_DIRECT_AARCH64_REFERENCE.md；还需登记新 fixture 与重命名 | 本地未提交 successor 整合 44/45 通过；原 NDU 测试仍直接使用旧 manifest relation，修法已审阅但离线前未应用；真实修复后 sdist 未完成 |

F3 保留全部关键原身份，没有换 hash 接受不同产物：

- source_program 原文 SHA256：406363704df28f7bef20da55723ba384f3f2df89cc805a2e2b7e4ea7489f0adc
- bounded AST：fb882ab9abab50780fd72e6b93624ca76b6194375f2b8132eb7e8e6218689d6f
- table：3741f6f3a6cd0ff41d01d9417813bc86130c43af100b9d8361554d78ee1a02aa
- 保留产物：340,439 B，75a61016a151b6a80fd558c06da182e1d25652220b9d38cb6fe8fcf5c3935dcc
- 原 3.12 fallback：346,369 B，d53bef79aa56ab15b4d3cec339a1b684785590eec1b6fd1f0f8a0763fd345a65

新增 source successors 验证当前作者至精确历史作者的完整字节逆变换和正向重放。它们是来源关系，不是将历史执行资格转给当前程序。

### 其他已完成验证

| 来源 / 范围 | 结果与限制 |
|---|---|
| main core-only | PASS；181 HIA 源，whole_native_delivery_qualified 仍 false |
| main source contract | PASS；920 source files |
| main backend/register/selfhost source | 69 PASS |
| main safety | 70 PASS、0 skip |
| latest scope/loaded/input/solver custody | 65 项：59 PASS、6 skip |
| latest signed/mul/div/shift/final artifact + formal inventory | 68 PASS |
| latest native source contract | PASS；1910 native source files，v96 |
| Lean | 7 模型、114 定理及负向变异通过；仅抽象模型等级 |
| macro 主线修复 | 128 PASS |
| runtime source-custody integration | 23 PASS |
| latest NDU source/inventory（整合改动前） | 23 PASS |
| Darwin retained hardware evidence readback | 4 PASS；不是新物理 Mac 执行 |
| latest native construction | PASS；7 stages / 5394 nodes，完整独立 readback |
| latest 60-phase cold | UNKNOWN：环境离线 |
| 修复后的 full-tree core-only | UNKNOWN：环境离线 |

原始失败也保留：主线 cold 的确定 timeout；A64 emulator 并发运行时 wall bound 失败，后续在不改原 2 秒/指令上限下原 35 项完整通过；打包初次 missing-doc；中间整合曾因 native-authority doc pin 不一致而拒绝；AST fullsuite exit137。Exit137 不足以独立证明 OOM。

F1 已独立发布在 main。曾尝试将该 hosted/reference 兼容性修复带入 native 工作树，其文档身份影响 native contract；该 cherry-pick 后已整体 revert，避免把两条发布路线混成同一资格声明。native 候选不含 F1，主线 PR 不受影响。

## 10. 下一步按验收结果推进

### P0：恢复并封存当前候选

1. 先读取已启动的 run-004 终态与 final-cold.json；不要覆盖原 run，也不要把失联时间算入成功执行。
2. 应用 F5 的最小整合修法：旧 append-19 等式对精确 predecessor 检验；当前 manifest 独立检验三 rename、九 support additions、完整集合与唯一性。原 source_predecessor 必须继续拒绝未知端点。
3. 新 fixture 记录测试文件的完整前后端点及双向 replay，保留原 19 helper 断言。重新执行 45 项相关组、真实 sdist/materialization、完整 source-successor、全物理树门禁。
4. 固定无并发编辑的 candidate，检查 Git tree 与已测 tree 一致，再发布 F2/F3/F4/F5。当前这些本地提交尚未上传，不能用摘要重造后宣称等于已测试的源码。

### P1：完成 Linux x86-64 共同交付门禁

固定同一 commit、同一 source authority、同一 bootstrap roots。按原 60 phases、原 case counts、180+3 与 cleanup 条件验收；然后运行 source-bootstrap、ordinary release、默认 wheel/install、installed rebuild、Worker/MCP、adopt/rollback 和旧引用退役。任何缺失、skip 或 unknown 都应阻止 whole_native_qualified 翻转。

main 和 native 分支的差异应形成可评审集成路径，不能用 main 的绿灯替代 native 的发布资格。source contract、native product、installed service、MCP discovery 和回执必须属于同一代安装。

### P2：实际 Agent 闭环

恢复目标 Worker 的有效配置与可达性后，使用 fresh request，不使用历史 cached describe 代替存活检查。完成 describe → context → candidate → verify → emit → evaluate → adopt → rollback，保留实际 installation/helper/catalog pins、实际机器码、证明、成本、失败及重试语义。每一步都以 durable terminal witness 判定结果。

### P3：扩大可证明 profile

先列出未覆盖 opcode、控制流、owned memory、函数调用和并发矩阵；优先完成常用整数、分支、调用、bounds、初始化和借用的机器码 refinement。再接复杂内存与多目标。将模型证明、checker 实现、编码器与最终 loaded artifact 的关系明确分层。证明失败、solver unknown 或目标未覆盖时，不可降级为“通过”。

### P4：跨平台统一合同

先让 AArch64 Linux/Android 与 Darwin 分别完成共同 cold、安装、重建与接口合同，再拓展 Windows/RISC-V。按 ISA + OS + ABI + CPU features + page size + deployment permissions 建能力矩阵。每台设备从同一 Core 源选择对应已验证产物，并提供明确不支持诊断。手机 GPU/NPU 和系统 UI 操作是独立后端/适配项目。

### P5：性能和 NDU 的可重复胜利

完成强 C++/Rust 基线与完整输入域的当前版本测试；同时计入 Agent/证明/构造/实验开销。NDU 在相同信息和完成率下对普通策略取得可重复净收益后，才能关闭“宏观优化有效”的 blocker。若只有特定 kernel 胜出，应发布准确的 kernel/target 范围。

## 11. 不能通过工程补丁宣布关闭的目标

“任意代码绝对安全”“所有硬件通用一个二进制”“所有任务全面快于 Rust/C++”不能作为无边界的完成标准。应改成可证伪、可复现的合同：声明语言 profile 与平台集合，对实际输出证明明确性质，在公开任务集与强基线下量化收益，整套安装链保持身份一致。

本轮没有创建任何小时续研或定时任务，也没有完成四十小时持续运行。执行环境离线后的期间不算有效构建或测试时间。报告的作用是保全已经确认的成果、未完成项及恢复后的精确接续位置，不能替代剩余验收。
