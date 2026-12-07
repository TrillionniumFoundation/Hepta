# HIA 整仓架构、交付闭环与剩余阻塞审计

审计日期：2026-12-06（America/New_York）。本文区分源码实现、历史执行证据、本次实际验证和仍未完成的验收。完整递归清点不等于对全部历史分支逐行完成形式化认证。

## 结论

HIA 是有独立语法、类型、显式控制流、资源语义和直接机器码后端的 typed abstract assembly。它并非 C/Rust/LLVM 的语言包装。HIA 编写的自举编译器、原生 Core JSON 编译入口、直接 x86-64 后端、显式 HIA lowering/emitter/ELF owner，以及更晚分支的 AArch64 编译器都实际存在。

“HIA 能写自己的编译器核心”有实现和执行证据；“统一发布的完整 core、runtime、MCP、所有目标平台已经自行闭环”尚未成立。Agent 提出上下文相关优化、确定性汇编器发码、独立 verifier 检查实际产物、测量后条件采纳的架构成立。当前证据不支持绝对安全、整体超越 Rust、安全与性能均无条件领先，或兼容所有局域网设备。

本次已提交修复：[Hepta #1228](https://github.com/TrillionniumFoundation/Hepta/pull/1228)、[hepta-runtime #430](https://github.com/TrillionniumFoundation/hepta-runtime/pull/430)，并提交真正源冻结的准备工具：[Hepta #1229](https://github.com/TrillionniumFoundation/Hepta/pull/1229)。这些 PR 的代码、测试、CI 和完整产品 qualification 状态分别讨论。

## 1. 冻结范围

| 仓库或候选 | 精确身份 | 范围 |
| --- | --- | --- |
| Hepta main | 8766ad36c5ef20ed292fa996316de0b7e9d995ca | 完整递归树 2,581 文件、72,278,222 bytes |
| hepta-runtime main | 0d6496483b0119bc8a55ee08779ac4e4d4ec0366 | 完整递归树 5,306 文件、161,991,437 bytes |
| 当前 native Hepta 候选 | 5fdc95fb83b8fc1283cc5c66c2e0acec1780dc52 | 含 journal 与十四个 release DAG 修复；不能与 main 混同 |
| 当前 runtime pair-v4 | f6023ff67bd51e90ca48ea3858498f3c0adf6cf2 | 当前源码/发行包 tuple 存在真实身份错误 |
| 本次 source-freeze 准备提交 | 53c7fda79bd13306bf6a5c72b2a9257ee1609c94 | 以 5fd 为父；尚非生成并验收的 F3/D3 |

main tree 分别为 9970524c338769e3934cdb3e4795c7c234cf5683 和 d6b9a47719781b41a9660420ba44b2311b9ef63f。首次 remote snapshot 分别观察到 972 与 1,327 个分支；没有把它们都算成逐行审完。[清点摘要](evidence/hia-audit-20261206/repository-inventory.json)按目录和后缀记录范围。

深审覆盖 grammar/schema、Core verifier、direct emission、ABI/ELF、selfhost seed/successor、原生 owner 组合、实际机器码装载身份、形式化模型、独立 consumer、工具 schema/分页/幂等/生命周期、源码与发行包身份、原有 CI 失败、NDU 实验和主要设备分支。旧版本通过不授予新版本通过；accepted、queued、unknown 都不等于完成。

## 2. 独立语言与直接机器码

下列实现共同支持独立语言判断：

- [hia_agent_assembly.py](../hepta/hia_agent_assembly.py)：hia-asm.v1 汇编表面语法和结构化 Core。
- [hia_schema.py](../hepta/hia_schema.py)：primitive v1–v8、composite v1–v4 等版本合同。
- [hia_program.py](../hepta/hia_program.py)：显式 CFG/SSA、类型、效果、ownership 和 borrow 检查。
- [hia_machine_x64.py](../hepta/hia_machine_x64.py)：REX、opcode、ModRM/SIB、位移与 fixup 的实际字节构造。
- [hia_program_native.py](../hepta/hia_program_native.py)：Core → machine image → ELF object 的直接实现。

直接 object 路径无需先生成 C/Rust，也无需 LLVM codegen 或外部 assembler。共享库输出仍可能将已经生成的 object 交给 cc/ld 链接；链接和源程序编译不是同一工作。不能把“无外部代码生成”扩大成“无外部依赖”。

HIA 抽象指令并非与每条 CPU 指令一一对应。lowering、物理寄存器/栈位置、ABI、分支位移和对象格式仍要确定性翻译。称它“汇编器”合理，但更名不会消除正确性义务。

可落实的要求是：agent 决定优化，汇编器执行明示规则和经检查的 machine plan，独立 consumer 检查实际 machine bytes。当前 receipt 明确 implicit_profitability_optimizer_used=false。“智能化”体现于 agent 使用上下文、诊断、证明和测量的工作流，不是模型天然知道语言，也不是机器码自动获得安全授权。

## 3. 自举与完整 core 的边界

[自举源码 selfhost.hepta](../examples/hia_bootstrap/selfhost.hepta)在审计基线为 466,227 bytes、125 functions、1,470 blocks、8,136 instructions。cold 协议先由宿主构造 B0，B0/B1/B2 依次编译源码产出 B1/B2/B3，要求 B1=B2=B3 全字节一致；修改 codegen 后要求 M1≠M2、M2=M3、M3≠B3。修改版排除了简单复制旧产物的伪自举，但固定点不等于语义正确性证明。

| 层次 | 真实已有内容 | 边界 |
| --- | --- | --- |
| 自举编译器核心 | HIA frontend/checker、x86 encoder、相对 relocation、ELF 输出与固定点协议 | 有限 profile；没有全输入编译正确性 theorem |
| main general-Core 显式 owner | function lowering、emitter、byte wrapper、ELF writer 已有显式 HIA continuation 集成 | 对象 handle、迭代、operator/builtins、call/struct 等 observation bridge 仍 CPython hosted；默认与选中路径不同 |
| standalone/native 路线 | build_hia_core_json_cli.py 可构建运行时不需 Python/ld 的 Core JSON filter；发展分支有 native distribution、worker/store、MCP | main 默认 CLI/安装仍 hosted；各路线尚无共同 source/release/runtime/设备的完整验收 |

普通 hia build --backend selfhost 是真实入口：canonical Core JSON 交给被显式 pin 的原生 HIA 编译器，直接产出 ELF object，不使用 Python emitter、外部 code generator 或静默 fallback。public Core admission、manifest/source custody、进程管理和 publication 仍 hosted。详见[普通 selfhost 合同](HIA_PROGRAM_SELFHOST_BUILD.md)。

该入口要求 primitive Core v8，最多 128 functions、1,536 total blocks、8,192 instructions、1–128 scalar exports，每 export 最多 16 参数、1 个 scalar result。nominal/composite、非尾递归/相互递归、任意 machine plan、foreign-buffer public exports 和其他 target 不由这条入口接纳。语言能表达，不等于每条后端入口都支持。

当前 native runtime 候选仍明确 general_runtime_136_handlers_replaced=false、whole_worker_qualified=false、production_activated=false。关闭完整 core blocker 要列出公共语义面、逐项替换宿主 owner，并保留原输入输出、错误、取消、恢复和 caller gate；不能只数 .hepta 文件或生成代码行数。

语言自举本身不要求重写操作系统，也不自动要求把 hepta-runtime 的全部通用主机工具改成 HIA。应分别验收“语言 core/汇编器/后端能从可检查根生成自身”和“整个主机服务全栈改写”。后者的 136-handler 状态不能单独用于否认前者；必要边界是哪些宿主依赖仍决定语言语义，哪些只是明示的系统调用/文件/进程适配，以及共同发行能否完整重放。不能人为增加与目标无关的迁移工作，再把它当作自举永远无法完成的理由。

## 4. MCP、陌生 agent 与 contextual AI-native 优化

hepta-runtime 作为稳定工具入口有必要且已有实现。审计的两个 main catalog SHA 相同：6ec74dddbffeef5270c5eebb0638c87a8f7a540f8f38b8703ef8e471af582393。

原有十一工具是 hia_describe、hia_artifact、hia_read、hia_context、hia_inspect、hia_candidate、hia_verify、hia_emit、hia_evaluate、hia_adopt、hia_rollback。当前 native runtime 另有三个审计工具，不能混算语言工具。

陌生 agent 应获得版本化 grammar、schema、opcode/effect/ownership、target/ABI、资源上限、示例和可读诊断，以 source-bound artifact references 传上下文。不能混用不同语言、checker、code generator 和证明版本。

责任分配应为：

1. Agent 根据真实任务、workload、硬件和预算提出算法/Core/显式 plan。
2. 工具层绑定 request、source、context、candidate、target、budget，保留幂等日志。
3. 汇编器作确定性 lowering/encoding。
4. 独立 consumer 检查适用 profile 的 Core、实际 object/final image 和 loaded mapping。
5. Evaluate 同时记录正确性、性能、模型/构建/证明成本与失败。
6. Adopt 使用 generation/epoch 条件发布，保持 lease、回滚和 unknown effect 的原身份。

direct backend 是执行与验证边界；agent 接入面应是类型化工具合同。绕过 Core/plan/verification 的任意机器码不因 AI-native 而安全。

本会话真实只读 MCP manifest/read 曾成功，描述含 grammar、profiles、成本 schema 和 cold-start workflow，明确 cold_start_learning_or_net_benefit_proved=false。后续 observation 出现 publication-invalid、HIA_OBSERVATION_UNAVAILABLE 和 SSH255；没有把这些算完整 MCP 健康通过，也没有制造新请求身份掩盖未知状态。

## 5. NDU 的宏观作用与现有负面证据

NDU 可以研究实验选择、预算分配、停止、保留、采纳、回滚：少做低价值尝试，把预算投到更可能改善算法或设备适配的候选。它不替代代码语义和安全授权。

应考察的净收益为未来真实业务节省，减去模型调用、搜索、证明、构建、基准、部署、失败与恢复成本；必须冻结时间跨度、请求量、工作负载和目标设备。

现有实验尚不支持稳定收益：

- [macro campaign](HIA_AGENT_MACRO_CAMPAIGN_RESULTS_20261107.md)两轮各 32 个 task arms，是未调用 provider 的确定性 fixture；相对最佳 ordinary 一次不利约 111.83 ms，另一次有利约 91.89 ms。
- [scalar control](HIA_NDU_SCALAR_CONTROL_RESULTS_20261108.md) 64 matched pairs 全选同一 candidate，NDU 全部更慢；ordinary median 0.0507015 ms，native NDU median 11.865674 ms。
- [strong control](HIA_NDU_STRONG_CONTROL_20261107.md)的实际 provider campaign 为 8 任务 × 4 策略，Fixed/Greedy/Ordinary/NDU 正确完成分别 2/8、7/8、6/8、7/8；没有全完成，completed_comparison.ndu_saving_ns=null。

HiaNduBudgetErasure.lean 的有限模型也不是一般 agent 经济最优性定理。下一步需强 ordinary/search baseline、相同成功要求与预算、真实 provider 成本、失败计入和独立重复；不能预设 NDU 默认启用就会更好。

## 6. 形式化安全、Rust 与原生性能

### 本次实际验证

固定 Lean 4.19.0 内核重放了审计基线七个数学模型的 114 个源码 theorem。成功证明的逐 theorem axiom 只有 propext、Quot.sound、Classical.choice，没有 sorryAx；这些标准逻辑公理仍是证明基础。三组官方 selected/register/initialization qualifier 分别包含 2/3/3 项负控，均按预期拒绝。被拒负控日志中的 sorryAx 不能算作成功证明的依赖。

六组 SafeCore/mapping unittest 共 63 项：61 pass、2 因无 Clang skip。另以 direct backend + GNU ld 实际复现 fd 数字复用、ld.so 旧映射缓存拒绝与新映射 7−2=5；这个诊断不冒充两项跳过的集成测试。

原始成功报告 SHA 为 69cb25b304732a8f0ef3fc875e5a1af06ec0414ad43e27a4b6b6f8cdf1f1ef8d，kernel observation SHA 为 ae0122c99b2635f349bb28ee20631d05bb34cbcfb4dc1aebd79a8224419f636f。当前提交保留[本次执行摘要与原报告身份](evidence/hia-audit-20261206/observed-validation.json)，以及从持久归档恢复且哈希一致的[实际 Lean/SafeCore 原始证据](evidence/hia-audit-20261206/formal/README.md)。未持久化的 runtime development 原始日志在环境重置后未恢复，执行摘要明确区分这些缺失项，不冒充原始日志。

### 独立 consumer 的真实能力

[SafeCore](../hepta/hia_safe_core.py)、[x64 decoder](../hepta/hia_safe_core_x64.py)、[ELF consumer](../hepta/hia_safe_core_elf.py)建模实际 final bytes，不仅比生成器自报 hash。Z3 查询允许输入中是否存在内存越界、ABI 破坏、无终态或 Core/machine 返回值、abort、caller-byte effects 不等价的反例，同时要求前提非空。

当前 Linux x86-64 profile 为单 primitive function、无环 CFG、最多 16 blocks/64 ops、unsigned/bool、最多一个 borrowed range、SysV 六个 ABI words、64 KiB text、16 KiB modeled stack。abort 比较不是保留每一种 HIA trap code。实际入口拒绝带 machine plan 的 image，canonical image 证明不能自动授予任意 plan。

独立 Python 模型/实现、public Core verifier、Z3、allocator/loader、外部 pointer 的 liveness/初始化/独占等 caller 合同，仍有可信或环境假设。全 ISA refinement、生产 checker soundness、whole-language soundness、sidechannels 尚未证明。

### “超越 Rust”必须指定性质

HIA 可以争取“所有允许输入都满足指定业务后置条件，并在实际机器码保持 ABI 与内存效果”这样的强性质。普通 Rust 类型检查不证明任意业务后置条件，unsafe/FFI 也有作者约定；但窄 profile 的证明不能推导整体语言、并发、生态、平台与部署安全性全面超过 Rust。

下一条证明链应是 source/Core semantics → 生产 verifier soundness → 显式优化语义保持 → actual object/final image → loaded bytes → runtime/FFI/OS/硬件假设。循环需不变量或证书，资源/异常/取消/并发需模型；未覆盖项应拒绝或标未证明。

离线证明可以不增加每次执行的指令；可静态证明的 bounds/lifetime 检查可能被消去，不能静态证明的性质仍需动态检查或更窄前提。形式化与原生性能可兼得，但绝对安全和任意程序极致性能不是现有保证。

直接发码不会消除 encoder、relocation、linker、loader、checker 或硬件风险。[CompCert](https://compcert.org/man/manual001.html)说明的是其语义内的翻译正确性；[seL4](https://www.sel4.systems/Verification/assumptions.html)公开低层代码、硬件等假设；[Rust Reference](https://doc.rust-lang.org/reference/behavior-considered-undefined.html)明确 unsafe 正确性责任。HIA 应同样明确边界。

## 7. assembler 全局优化及 Rust/C++ 性能

当前后端落实 caller 检查过的有限 block/function order、alignment、scratch/value registers、部分编码选择，未执行隐式全局盈利性优化。没有覆盖充分 workload 的公平 suite 证明总体超过 Rust/C++。

Agent 可利用数据分布、固定输入约束、跨函数算法和设备特征提出专用版本；若最终执行相同指令，语言名称不会额外产生速度。specialization 必须证明其前提并绑定实际环境。

验收至少要同语义/算法与输入分布、相同 target/CPU feature、强 C++/Rust 编译选项及适用 LTO/PGO/vectorization、固定 source/binary、warmup/样本/方差、吞吐/尾延迟/内存/能耗，以及模型/搜索/构建/证明总成本。不能比较未优化 C、错误结果、不同精度或跳过安全条件的程序。

可关闭的目标是“在定义的业务和设备上，对强 baseline 有可重放收益”，不是所有程序总更快。

## 8. 跨平台、手机和 LAN

| 平台/路径 | 已有证据 | 仍未闭合 |
| --- | --- | --- |
| Linux x86-64 main | direct ELF、有限 selfhost、native/SafeCore 实测 | 完整当前产品 cold/source/release/runtime |
| Android ARM64 native HIA compiler | 真机运行 HIA 构建 A64 compiler，34 Core JSON 对象字节与独立 HIA 对象一致、4 compiler 负控；显式 4 MiB profile | 不能称旧 1 MiB bound 已通过；共同发行/完整 MCP |
| Android native 产物 | 34 场景、354 正调用、25 BRK traps、2 负控，绑定实际 source/object/image | 所有 Android、后台/重启、统一发布 |
| Linux ARM64 | run 47636312293 已成功；本次下载 artifact 并只读核对 106 commands、34 scenarios、354 positives、25 traps、2 negatives | 不是本次重跑 ARM，也未在该 ARM host 重新构建 compiler；CI 不等于实体板产品 |
| macOS ARM64 | Apple M5 上 hosted direct Mach-O 业务/ABI/RX mapping 有实机记录 | HIA-native Mach-O 冷自举和完整设备 qualification |
| Apple HIA-native Mach-O writer | HIA writer 实现和开发记录存在 | 未封存输出曾因 executor reset 丢失；无该路线 Mac/iOS 完整执行资格 |
| Android APK + LAN | 另一固定分支有三模块 workspace、APK/LAN、断线恢复、force-stop 后 receipt 不重执行 | 不等于上述 native-phone compiler 的同一发布；后台/重启/采纳回滚 |
| iOS | unsigned AOT/UIKit app 构造 | 签名、安装、真机、LAN、生命周期 |
| RISC-V | LLVM object/emulator 研究路线 | direct native 自举与设备端到端 |
| Windows | 本次未找到完成的 direct COFF/PE/ABI/loader 验收 | 后端、runtime 和安装/调用验收 |

公开入口：[Android native 证据 84c6a718](https://github.com/TrillionniumFoundation/Hepta/blob/84c6a71892b8c2329f1d46f7961daafa56210752/docs/evidence/hia-aarch64-android-finite-20261206/README.md)，[Linux 原执行/readback ef25e30a](https://github.com/TrillionniumFoundation/Hepta/blob/ef25e30aa5ac86329804ece762384a460569d744/docs/evidence/hia-aarch64-linux-original-run-47636312293/README.md)，[Linux Actions run](https://github.com/TrillionniumFoundation/Hepta/actions/runs/47636312293)。

Linux workflow 665e9989、执行 source f1defcc1、prepared-object source 78c613d6 是不同身份。macOS 证据 031e665b072e6885830efa578c3214feca184282 对应 source a4bc3058714120355fa18611cf9f041c92edc416；Android APK/LAN 证据 b3c98d16e19a5a213b21bdb78d9cad30e05d83f0 对应 source f643bd588ef7bb3ef1b1385f4b4cc9bc59df9c1c。没有将不同路线的成功拼成共同 qualification。

“一套源码”应指 portable Core/业务语义 + per-target machine/ABI emitter + per-OS runtime/FFI/权限/网络适配；不是同一机器码文件。LAN 连通不保证相同动态代码或后台政策。先冻结共同 source/contract/workload 与目标设备矩阵，再逐目标验收。

## 9. 本次实际修改和验证

| 修改 | 原问题 | 处理 |
| --- | --- | --- |
| Direct build deadline | 极短预算耗尽后仍可能发布成功 object | re-emission、publication 前、readback 后检查原 deadline；只撤回本次持有 link |
| Native/reference runner | 验证、snapshot、wire 准备未计入原 budget | 准备开始计时；超时不 launch；Popen 后仅剩余时间；迟到结果拒绝并确认原 process group |
| MCP transport | 分页/cursor/重复工具无整体界；accepted 可刷新 wait；阻塞写可越过预算，short write 可误报成功 | 单绝对 deadline 贯穿初始化、完整帧短写循环与响应；非阻塞写；partial failure 封住原通道；128 pages/4096 tools/4 MiB discovery；保留原 accepted identity |
| Native runtime catalog | 子集检查可漏额外 route、重复项和 schema drift | 精确 14 unique routes、11 HIA 完整定义及 source identity，另 3 audit routes |
| Source digest cache | 同源码每次 wire selection 重复 SHA 成本 | 每次完整读源；immutable bytes 完整比较；最多 3 项、每项≤1 MiB；大源继续原 hash 路径 |
| formal README | 引用了当前不存在的历史 Lean 文件/旧 harness | 重写为实际七模型、真实命令和可信边界 |
| CI 次序 | 约 97 分钟后才看到已知 wire 失败 | 原完整 91 callers 原样提前到 cold 后，保留所有步骤与门槛 |

实际观察：

- 47 项 backend/deadline/loader/source regression 通过。
- 82 项 agent/transport/lifecycle/proof/campaign regression 通过；与前者有重叠，不能相加为独立数量。
- 原始完整 91 selected-wire callers 通过，241.933 秒、77,944 ordinary native wire、11,716,698 continuation returns，全部 11 HIA 工具进入选中 owner；参考 encoder 禁入，源码/manifest/image 稳定，无 skip/exclusion/expected failure。
- 该 91 项 scope 为 DEVELOPMENT_SELECTED_CALLERS_NOT_COLD_QUALIFICATION；之后 cache 增加单项 1 MiB 内存约束，另跑 5 项真实 native cache/source tests（0.373 秒），原 timeout+workflow+runner+transport 共 27 项（11.598 秒）全通过。前一次 91 项不是后续快照的完整重跑。
- runtime catalog 6 项通过；source-freeze custody 7 项通过，后者 fixture 不宣称 native 执行。
- 后续独立复核又发现并修复 source-freeze 的 Git 字节/模式绑定缺口：原七项与两个新增负控合跑 9/9 通过，1.731 秒，修复前两项均错误接受。修复已在 C4 bdcf0030dfd29593ec417e5fb4c33071b8756330 提交，原始 before/after 日志在 PR1229。
- MCP 写入后续修复的原九项与六项新控制合跑 15/15，通过 1.815 秒；独立真实 accepted→EPIPE、过期 buffered response、late-select 零字节写入检查通过；根工作区再跑 transport + workflow 共 28 项通过 4.294 秒。源码合同仍为 918 条，最终 SHA-256 为 4dc362d5a6627f21e052b84e135377406ac604b901a5193bea00f52ba20093ee。此次新增回归有已封存的[真实写入证据](evidence/hia-audit-20261206/transport-write/transport-write-15tests.json)和[独立复核](evidence/hia-audit-20261206/transport-independent/REVIEW.json)。
- 正式最终 matching-source cold CI 仍需新提交的实际执行结果。

deadline 修复拒绝迟到发布、启动和成功结果，不对宿主内部验证/编码作硬抢占；kill/reap 清理可能超出执行预算，未确认不会伪报终止。3 MiB 仅是 cache 持有源内容上限，不是进程总内存上限。

本地环境在最终封存阶段离线并重置。所有待提交的执行代码、测试、workflow 与生成 contract 均从保留文本/远端源码恢复，并与离线前记录的 SHA-256 逐字节核对一致；形式化原始证据从持久归档恢复，文档从已保存结论重建，没有声称重新运行测试。runtime development 原始日志尚未恢复，其状态在执行摘要中明示。

## 10. 当前 source/distribution 根因与实际推进

runtime f6023ff 将 source 4079ba8c753b9399a0112e3b8f05856f770f69bc 与 distribution 5fdc95fb 写入 tuple。5fd 实际是普通源修复提交，其 bootstrap manifest 仍原样绑定 893c6376fc8300421b533219a138785eaed84c9c；相对 4079 有 24 个非 delivery 路径变化，而真正 D 只允许指定十三个交付路径。

因此 joint run 47653541874 在“bootstrap does not bind exact F and target”拒绝是正确行为；后续 cold/build/language/MCP 跳过。44 项 source/bootstrap 负控通过不能授予实际包通过。

历史合法 F2=893c6376、D2=e108c77b530e675364b7f11319d86b83ade7bfec 有 17 步/560.71 秒记录，但缺之后 journal 和 release DAG 修复，不能回退冒充当前完成。

正确顺序：

1. 保留最新源码修复，运行原 native contract producer。
2. 严格核验实际 preparation-products，冻结真实生成的 F3。
3. 从精确 F3 完整生成 D3，核验十三个 delivery 成员和父提交。
4. 更新共同 runtime tuple，重新运行原 bootstrap/cold/release/installed/MCP gates。

[PR1229](https://github.com/TrillionniumFoundation/Hepta/pull/1229)的工具已匹配原 workflow push 条件，精确 53c7fda 触发[source-derivation run 47729141671](https://github.com/TrillionniumFoundation/Hepta/actions/runs/47729141671)。已观察状态为 queued、job steps=null、artifacts=[]，没有实际 F3 产品。工具的完整 1,910 源域、Git blob、native producer 输入输出与 protected repairs 检查还接受独立复核；新发现必须保留到实际闭合。

后续 C4 bdcf0030 修复了上述独立复核发现的真实缺口：Git clean 可被 assume-unchanged/core.filemode 隐藏变化，现每次实际 base 读取都重新计算 Git blob 并检查模式。C4 的原 workflow run 为 47731620826；截至本轮后续观察仍 queued。隔离本地实际执行通过精确 Git/source identity、七个原始根与完整 1,910 输入捕获，但原 tracing 步骤因 PTRACE_TRACEME/PTRACE_ATTACH 不获许可而停止，always capture 记录 not_started/complete=false；没有运行 native producer，更没有 F3。完整 45-file 原始记录已封存为[本地 C4 hold](evidence/hia-audit-20261206/current-source-preparation/local-c4-trace-hold.tar.gz)，SHA-256 dfb93ba635dd4a532b429dd9627350378cac0c0ab4ce5f53501ba154a90f4a78。未修改系统权限或绕过 trace gate。

同一会话已授权的另一 Linux 主机通过原样 strace 和公开 GitHub 精确 C4 单头可达性，已开始独立受限 checkout；这只是继续实际执行的前置条件，不授予 source preparation、发行或完整 runtime 通过。后续实际产物应按精确 source 和原 gate 单独接纳。

禁止用 restamp manifest、放松 exact-F/target、忽略 D 源域变化、借旧 cold report、放宽五秒门槛或删调用测试取得“完成”。详见[云端保留的溯源证据](evidence/hia-audit-20261206/source-lineage-review.json)。

## 11. 下一步验收清单

| 优先级 | 仍未关闭 | 关闭标准 |
| --- | --- | --- |
| P0 | F/D/runtime/source catalog 错配 | 真正生成冻结的 F3/D3/R；源域与交付域合法；完整当前候选 acceptance |
| P0 | 最终修复 matching-source cold | 新 SHA 原 workflow 全部完成，无 skip/旧报告替代；原 91 callers 与所有 owner gates |
| P0 | 长期 MCP/observation 恢复 | 同一安装候选、原 request identity 的 durable launch/observe/断线/重启/取消/回滚/lease |
| P1 | 全 core/产品宿主依赖 | 公开语义逐项 HIA owner 与原 caller 验收；列清 OS/allocator/FFI 假设；普通安装走验收过的原生路径 |
| P1 | 证明桥接 | profile 的 source/Core/actual machine/loaded byte correspondence；反例与 mutation 负控；plan 独立验证 |
| P1 | 多平台共同发布 | 同 source/contract/workload 各 target 分别构建、安装、执行；ABI/runtime/LAN/lifecycle；无静默 fallback |
| P2 | NDU 净收益 | 预注册任务预算、强对照、真实费用、失败计入、独立重复与置信区间 |
| P2 | 对强 Rust/C++ 的性能优势 | 同语义/硬件/限制，固定版本 flags 与 binary，统计和总成本可重放；限于证据支持范围 |

所有硬件绝对安全、任意程序最快、所有现在和未来设备兼容不是有限验收项。应逐步扩大可证明 profile 和支持平台，不应把无限目标在文字上勾选完成。

本次没有创建周期续研任务，也不声称已经连续执行二十小时或全部 blocker 已闭合。实际提交、实际回归、可追踪证据和正确的源码派生才是进展；排队与计划不算已完成执行。
