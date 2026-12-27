# HIA 技术审计与验收记录 · 2026-12-27

**结论**　HIA 已经有独立语法、可执行语义、直接机器码后端和能编译自身的固定子集。最准确的定位是「可由 Agent 操作的类型化抽象汇编语言」。目前可把优化决策交给 Agent，同时保留确定性的汇编和独立验证。全产品自举、任意程序安全、全负载性能领先和全设备执行均没有成立。

## 1. 审计范围与复核方法

| 对象 | 固定版本 | 本次检查 |
| --- | --- | --- |
| Hepta 主线基线 | [e8e4620](https://github.com/TrillionniumFoundation/Hepta/tree/e8e4620c38ddad64a57a8fc54aed027fb85b82b7) | 4,515 个跟踪文件。基线 make check 通过，399 份 .hepta 源通过汇编与验证。复跑固定 Core 自举和冷启动。 |
| Hepta 集成版本 | [4262e7e](https://github.com/TrillionniumFoundation/Hepta/tree/4262e7e32b65c38889aa794d315cad3c97d943ec) | 4,532 个文件。Linux 验收前后清单一致。涵盖 312 个包内 Python 文件、718 个工具目录文件、832 个测试目录文件、51 个形式化目录文件。 |
| hepta-runtime | [主线 ba4ff92](https://github.com/TrillionniumFoundation/hepta-runtime/tree/ba4ff924efcf02d166394bf6da010631de2f4eac) → [393f262](https://github.com/TrillionniumFoundation/hepta-runtime/commit/393f262654282038af82ab8b970031952123f713) | 交叉验证工具目录、生产导入逻辑、Rust 服务路由与 HIA 重写登记表。 |

集成代码通过 make source。汇编源检查覆盖 402 份 .hepta，Python 源扫描覆盖 1,906 份文件，自举支持契约绑定 2,083 份源。不同统计集合有交集。文件清单覆盖指定版本，人工核读聚焦语言、后端、验证器、运行时、平台、测试和 CI 路径。没有逐行审完每份历史实验，也没有把所有历史分支或全部测试算成已验收。分支上的旧设备记录只能证明其原始版本。

[可复算摘要和失败项](evidence/hia-4262e7e-20261227/summary.json)与下文原始计时都绑定被测版本。报告提交与后续提交需单独区分。没有把本地通过计作远端 CI 通过。

## 2. HIA 独立到哪一层

以[完整可运行输入](../benchmarks/hia_checked_plan/minimum.hepta)为例，函数同时写明参数、结果、效果和控制流。

```text
hia-asm.v2 hepta.hia.program.v9 selectcost
exports(calculate)
fn calculate(x:u32,y:u32) -> (u32) effects() entry(start)
block start(*)
  lt:bool = compare.lt(x,y)
  result:u32 = select(lt,x,y)
  ret(result)
end
```

- **语言独立性成立。** [前端](../hepta/hia_agent_assembly.py)把文本映射为带类型、控制流和效果的 Core。值遵循 SSA，内存操作带显式权限、所有权和借用约束。Core VM 可提供与原生发射独立的结果对照。一个操作可能对应多条物理指令。
- **直接机器码成立。** [x86-64 后端](../hepta/hia_program_native.py)生成指令字节、符号、重定位和 ELF 对象。此对象路径不必经 C、LLVM 或系统汇编器。通常的共享库构建仍用 GNU ld。工具链中用于对照或平台验证的 Clang、Rust、C++ 不能据此推定为该对象路径的必经层。
- **智能决策位于 Agent 和上下文。** 固定源、目标和计划可由确定性后端重放。Agent 可以换算法、重排控制流、改寄存器和编码选择，必须说明语义基线、目标机和工作负载。汇编器仍需检查依赖、活跃区间、栈对齐、调用约定与重定位，并生成合法机器码。
- **工具链仍有宿主。** [后端入口](../hepta/hia_core_api.py)区分 hosted、自举和各平台生产器。语言独立性不能推出 Python、Rust、链接器、装载器和操作系统依赖已经消失。

## 3. 自举实测与尚未闭合的部分

[汇编器自身的 HIA 源](../examples/hia_bootstrap/selfhost.hepta)包含扫描、解析、语义检查、控制流、x86-64 编码与重定位。当前自举面是 Linux x86-64 上规范 v1 文本的有限 Core v8/v9 子集。Python 与链接器负责初始 B0。后续用真实前代编译器生成下一代。

| 检查 | 结果 | 解释 |
| --- | --- | --- |
| 基线独立资格 | 5,157/5,157，38/38 阶段，内部计时 296.55 秒 | B1、B2、B3 每份 628,108 字节，逐字节相同。改动包装栈帧从 64 到 80 字节后，M1 与 M2 不同，M2 与 M3 相同且区别于原版。 |
| 集成版独立资格 | 5,157/5,157，38/38 阶段，内部计时 267.81 秒 | 新建 B0，原版和修改版两条链分别复现基线六个镜像的全部字节。独立资格没有原始冷验收的 180 秒限制。 |
| 从修改版还原 | [可执行恢复测试](HIA_SELFHOST_EXEC_RECOVERY.md)通过 | 空 PATH 下由 M3 重新编译原源，R2、R3 复原 E1。再用独立二进制过滤程序验证空输入、含零字节输入、1 MiB 上限和越限拒绝。 |
| 显式压缩自身 | 静态 ELF 628,650 → 589,312 字节，减少 6.26% | 跳过空分支、合并相同返回尾部。块 1,520 → 1,315，操作 8,057 → 7,883。仍占 126/128 个函数槽。压缩版 C1=C2=C3 且可再生原版。尚无全输入等价或提速结论。 |
| 集成版原始冷验收 | **失败**。180 秒到期，外层 6/11，完成 4/38 个阶段 | 源清单未变，进程树清理完成，缺失完整内层报告。外层缺项不可解释为五个独立语义错误。禁止把超时运行的中间镜像作为合格种子。 |

固定点证明可再生性。验证编译器本身还需独立参考、差分、负对照与语义证明。完整自举的实际验收需要新环境用固定源完成冷启动，安装模块编译器并用 M0 至 M3 重建完整前端、JSON/Core、模块图和后端，换代后继续处理普通请求，重启后可复原。每一步都要记录仍由宿主负责的部分。当前不具备移除旧入口的条件。

## 4. 把 Agent 接进后端

**建议复用现有 12 个 MCP 工具。** 在有管理员选定的 hia_worker 时，先读有效配置和工具目录。用新的 observation_key 观察当前安装，重试同一次观察才复用旧键。校验实际源、生产器、目标、可用契约与预算。普通脚本也可用相同语义的本地 API。默认配置不应获得原生执行权。

| 步骤 | 接口 | 应保存的信息 |
| --- | --- | --- |
| 发现与读取 | hia_describe、hia_read、hia_artifact | 安装身份、版本、语法、示例、可用目标、错误码和有界输入 |
| 固定任务 | hia_context、hia_inspect | 原始 Core、硬件、输入分布、最坏资源限制、验收指标、当前槽位 |
| 生成与验证 | hia_candidate、hia_verify | 完整候选或显式计划、支持域、等价证明或具体反例 |
| 发射与测量 | hia_emit、hia_evaluate | 精确对象、链接结果、装载观察、与原基线相同的工作负载、全部开销 |
| 条件更新 | hia_adopt、hia_rollback、hia_slot_status | 预期代次与 epoch、已采用产物、回滚后读回结果 |

Agent 可以分两层工作。第一层提出跨过程变换并证明候选 Core 与原 Core 等价。第二层提交绑定候选哈希的[显式机器计划](HIA_AGENT_MACHINE_PLANS.md)，选择函数与块布局、受约束的值寄存器、立即数、分支或条件移动、对齐和紧凑栈帧。禁止仅凭模型的自评采用，禁止把模型输出的任意机器码作为可信输入。没有可靠收益就保留基线。上下文漂移应触发独立复测。

### 本次接通的部分

1. [Hepta 65d4533](https://github.com/TrillionniumFoundation/Hepta/commit/65d4533f353d689d02dcb10f00ec839f9f61a047)把显式 machine_plan 引入 build_optimized_core_direct。先冻结计划并核对候选，再做原程序等价和最终字节验证。传计划时要求 shared 和 safe-core。调用者事后修改、错误 Core、缺失计划绑定、验证未知等均有拒绝测试。未传计划保留旧行为。
2. [Runtime 393f262](https://github.com/TrillionniumFoundation/hepta-runtime/commit/393f262654282038af82ab8b970031952123f713)与 Hepta 同步所选 Typed 工作区的两种合法格式 core-workspace-json.v1 和 module-workspace-json.v1。仅实际选择该生产器时开放，未扩大默认或 ARM 路径。Rust 的 210 项契约与生产器测试、12 项路由与服务测试通过。没有做全量 Rust 发布认证。
3. [Hepta 4262e7e](https://github.com/TrillionniumFoundation/Hepta/commit/4262e7e32b65c38889aa794d315cad3c97d943ec)增加[用 HIA 写的指令编码器](../examples/hia_bootstrap/pair_select.hepta)。B3 生成 3,395 字节静态 ELF。对两个 u32 的六种比较、两个返回方向，共 12 种合法请求，各输出 32 字节无栈帧代码。Core VM 遍历全部 65,536 个双字节输入，拒绝其余 65,524 个。对 12 种合法形状另做最终 ELF 独立证明与原生调用，包括参数高位未指定的情形。宿主仍负责识别 Core 形状、封装对象、调 GNU ld 并验证。此路径单独试验，普通 MCP 不会自动选择它。

### 目录、Worker 和传输分开验收

- 两仓工具目录逐字节一致，451,950 字节。真实 Rust stdio 进程启用 Worker 时发现 126 个工具，其中 12 个 HIA。关闭 Worker 时剩余 114 个，HIA 为 0。缺少 request_key 的 hia_slot_status 返回 -32602，没有创建任务。
- 进程内 v2 回放和独立 Worker 回放各执行 42 次调用，分别覆盖 12 工具及全部 256 个 u8 输入。采用使 (generation, epoch) 从 (0,0) 到 (1,1)，旧请求返回 E_HIA_GENERATION_STALE，回滚读回 (0,2) 且恢复基线。独立 Worker 每次调用都重新启动进程。其度量是产物大小，17,816 → 13,720 字节。这两项是脚本回放，不能据此声称陌生模型已能独立写好 HIA。
- 原始配对 4262e7e / 393f262 的正式源检查拒绝了旧固定值 e8e4620。目录一致无法替代安装身份。真实 Rust MCP 经 SSH 到 Worker 的完整验收仍要求同源冷启动通过和可用的用户 systemd 总线。Typed 原生工作区测试也在启动时要求同源通过凭据，本次未获凭据，不能算通过。
- 全 Runtime 的 HIA 重写登记另有 138 个生产声明，39 个已登记，99 个未登记。登记数既不能当作原生实现覆盖率，也不能用来推断 12 个 HIA 工具不可用。源码导出型[完整流水线](HIA_COMPLETE_PIPELINE_SOURCE_OBJECT_V1.md)、安装版 Worker、实际部署和跨机器恢复各有独立验收。

## 5. 安全边界

[检查后发布](HIA_CHECKED_RELEASE.md)需要同时回答三件事。候选能否通过 Core 类型、所有权、内存和效果检查？对允许的全部输入，候选和真正的基线是否等价？实际发布的对象和最终 ELF 能否独立精化该语义？条件性机器计划保持、同一后端重发射一致、样本相同都不足以单独回答第三问。装载后还要绑定入口、密封文件和实际 RX 字节，在执行前后观察。缺失、超时、未知、过期或不匹配应拒绝。

本次用 Lean 4.19.0 复核 9 个抽象模型的 126 个定理，含公理依赖检查及故意改变模型的负对照。独立的最终字节检查使用受限 x86-64 语义和 SMT。本次把合法的“小于”指令换成“大于”，求解器找到了行为反例，未发布错误库。

**不承诺绝对安全。** 抽象模型尚未精化整个 Python 检查器、解析器、ISA、ABI 和 ELF 实现。规格可能写错，FFI、并发、拒绝服务、时序泄露、内核、硬件与装载期间的干扰需单独建模。前后两个观察点也无法证明中间每一时刻。特定函数对原始规格的全输入等价和最终机器码约束，可以覆盖普通 Rust 类型检查不会给出的性质。比较应列明同一威胁模型及受信依赖，不能推导整个语言优于 Rust。

下一步应缩小可信计算基。让候选生成器只交付可核验产物，独立小内核复核证书并明确拒绝未建模指令。再把源位置、Core、对象偏移、链接地址和装载 PC 串联，保留可重放的错误定位和回滚证据。

## 6. 同一函数为何需要上下文

[基准程序](../tools/measure_hia_checked_plan.py)比较完全相同的 u32 最小值。Linux x86-64，Xeon Platinum 8573C 共享环境，绑逻辑 CPU 7。每次新构建，输入固定种子 19311，每轮 65,536 对输入重复 16 次，20 轮平衡轮转。三次构建的五种二进制分别逐次相同。统一 C 驱动通过相同的间接 ABI 调用函数，包含驱动及调用开销。HIA 三条路径均在测量前后核对实际装载字节。C++ 为 g++ 14.2 -O3，Rust 为 rustc 1.90.0 -Copt-level=3。两个参照程序独立编译，未对参照产物做形式化证明。

单位为每次调用的纳秒，越小越好。每格前值为合并 60 轮后的中位数，括号为三次各取中位数后再取中位数。

| 实现 | 每对已排序 | 随机混合 | HIA 指令区字节 |
| --- | ---: | ---: | ---: |
| HIA 默认 | 6.332 (5.991) | 12.907 (11.694) | 267 |
| HIA 显式 v5 计划 | 8.128 (7.200) | 7.972 (7.597) | 218 |
| HIA 自编译专用编码器 | 2.078 (1.719) | 2.152 (1.775) | 32 |
| C++ | 1.807 (1.660) | 1.892 (1.792) | — |
| Rust | 1.910 (1.644) | 1.818 (1.835) | — |

原始结果见[第一轮](evidence/hia-4262e7e-20261227/run-1.json)、[第二轮](evidence/hia-4262e7e-20261227/run-2.json)、[第三轮](evidence/hia-4262e7e-20261227/run-3.json)。这些是同机同种子的重复测量，不能视为 60 次独立硬件实验。

- 显式条件移动计划在混合数据上有利，在有序数据上反而更慢。专用编码器在两类输入上都改善 HIA 默认实现。混合数据中专用代码与 Rust、C++ 的名次随汇总方法变化。没有全面胜出的证据。
- 三次专用构建和检查耗时 7.18–9.32 秒，包含重建 B0 到 B3。显式计划耗时 0.377–0.419 秒。不能把冷成本算成每次调用的固定开销，也不能在低复用任务里忽略它。以混合数据合并中位数和构建中位数作粗算，专用版相对显式计划多花约 7.66 秒，每次节约约 5.82 纳秒，约 13 亿次才摊平。未计 Agent 搜索成本。
- 建议把候选发现和采用分开。训练负载上搜索，在冻结的保留负载上估计净收益和回归上界。目标机不同、分布变化或回归超限就保留基线或回滚。对同一语义，两套工具链能生成相同指令，此时无法靠汇编器保证严格更快。全程序最优还受缓存、调用边界、调度和目标微架构影响。

## 7. 一份源码能落到哪些设备

| 目标 | 当前能力 | 还缺什么 |
| --- | --- | --- |
| Linux x86-64 | 默认直接 ELF 对象和共享库，主后端声明 Core v1–v9、54 种操作。集成版原生验证 11 个程序、868 次调用全对。 | 自举和证明分别只覆盖有限子集，完整冷启动仍未通过。 |
| Linux AArch64 | 直接 ELF 对象，主后端声明 Core v1–v8、50 种操作，可显式调整布局。 | 等同 x86 的自举、指令选择和最终加载验证。 |
| macOS 13 ARM64 | 受限标量 Mach-O 对象。 | 本次版本的签名、加载与真机验收。 |
| Android ARM64 | 受限标量 ELF 对象。 | 同版本 NDK、Bionic、JNI、APK、真机生命周期与回滚。 |
| iOS 16 ARM64 | 本次新增[内存 Mach-O 对象 API](../hepta/hia_ios_arm64_scalar.py)，核对设备平台、符号和代码节。 | SDK、签名、安装和设备执行。没有打开通用 CLI、MCP 或设备动态执行。 |
| Windows 和其他 CPU | 历史分支有 [COFF 实验](https://github.com/TrillionniumFoundation/Hepta/blob/19ed8819241ff6e05eb1310ff340df4f7ba20d0c/experiments/hia_terminal_windows/README.md)。 | 当前主线产品路径及同版本 ABI、系统适配、装载和端到端验证。 |

本次用 11 份公共子集输入发射 55 个对象。三个窄域 ARM64 目标的指令区一致，容器和平台声明不同。独立 LLVM 反汇编检查 11 个 iOS 对象的 590 条指令，未见 x18/w18。公共子集限单函数、单基本块、最多 6 个参数及 64 个操作，类型 u8/u32/u64，仅常量和回绕加、减、乘。五个目标出对象不代表在五台机器上运行过。Linux x86-64 本机显式使用受限环境的 procfs 观察，未替代默认平台验收。

[主线 Linux 双架构记录](https://github.com/TrillionniumFoundation/Hepta/actions/runs/51887720115)与历史[多设备记录](https://github.com/TrillionniumFoundation/Hepta/blob/5092808c4c81cc2bd26c0e238c2035cbcbd9bb5a/docs/evidence/hia-physical-platform-20261224/README.md)、[Android JNI](https://github.com/TrillionniumFoundation/Hepta/blob/324b2138d56e2bd7b60824ae84838744bdcab508/experiments/hia_android_lifecycle/README.md)、[iOS 未签名应用](https://github.com/TrillionniumFoundation/Hepta/blob/0aef82c4fb5874d72829b49f68a990a3840d8b54/docs/evidence/hia-ios-lan-public-89a4-20261206/README.md)分别归属其原提交。Linux 双架构通过时，该次 macOS 作业取消，没有 macOS 通过结果。

**局域网应分成两种交付。** 要求每台设备本地计算时，维护一份可移植 Core，按 ISA、OS、ABI 和允许能力分别提前构建、签名并随应用交付，设备只执行已授权版本。只要求手机能使用功能时，可以由授权节点运行 Worker，手机经受认证的 RPC 提交结构化请求。后者需要独立检验设备身份、权限、断网恢复、版本协商和撤回，不能算作手机原生自举。本轮没有在用户局域网部署或修改设备。

## 8. 语法与下一步

保留[规范 v1 和显式 v2](HIA_AGENT_ASSEMBLY.md)。v2 已有注释、入口参数复用、类型化常量和简写调用。现有前端可产生原始文本至 Core 的精确源映射。新版优先补充可查询的目标能力、互斥约束和可修复的结构化诊断。只有在规范化前后 Core 字节相等或另有行为证明时才引入语法糖。溢出选择、效果、资源所有权、借用来源与释放保持显式。机器计划作为独立的、带目标和 Core 身份的工件，避免把某台 CPU 的选择固化到公共源码。

| 顺序 | 可判定的完成条件 |
| --- | --- |
| P0 自举 | 同一完整候选在原有 180 秒和两个工人限制内，源导出冷验收 11/11，内层全部阶段与检查通过。记录所有外部依赖。 |
| P0 安装与接入 | 同版本 Runtime 源配对和安装身份一致，模块编译器重建成功，真实 Rust MCP 经 SSH 到 Worker 完成发现、改写、验证、采用、旧代拒绝、重启和回滚。 |
| P0 证明 | 将专用编码器按明确能力接入受检生产器，完整证明必须重新绑定原始 Core、对象、最终字节与装载结果。未知时保留旧产物。 |
| P1 语言与优化 | 让未获示例答案的 Agent 从工具发现开始完成新任务。记录首次通过率、修复次数、总代价和未见负载收益，加入循环、内存、调用、向量化和真实应用对照。 |
| P1 平台 | 双架构 Linux 和签名移动端对同一公共 Core 进行真机差分。分别验收 ABI、系统接口、生命周期、离线和回滚，公布支持矩阵。 |

在以上条件逐项满足之前，保留原生产入口与回滚能力。绝对安全、任意程序全局最优、所有未知设备兼容无法作为有限测试的通过项。

## 9. 复跑入口

检出指定提交 4262e7e 并保持工作树干净。以下命令在仓库根目录运行，使用 Linux x86-64、支持可执行临时目录的主机、带 Z3 4.15.4.0 及项目依赖的 Python 环境、GNU 工具链和 Rust 1.90.0。Lean 复核另需锁定的 Lean 4.19.0。每次选择新的外部输出目录。逻辑 CPU 7 需在允许的 CPU 集合中。建议逐条运行，冷验收失败时保留其退出码和报告。

```sh
out=$(mktemp -d)
make source
python -I -S -B tools/qualify_hia_selfhost.py --output "$out/full.json"
python -B tools/replay_hia_selfhost_cold.py --output "$out/cold.json"
python -B tools/run_hia_unittest_gate.py tests.test_hia_checked_plan tests.test_hia_pair_select_encoder tests.test_hia_pair_select_proof tests.test_hia_safe_core_artifact tests.test_hia_safe_core_loaded tests.test_hia_agent_checked_release tests.test_hia_aarch64_main
python -B tools/run_hia_unittest_gate.py tests.test_hia_selfhost_exec_roundtrip tests.test_hia_arm64_scalar.IOSArm64ScalarSourceTests tests.test_hia_language_registry tests.test_hia_typed_workspace_agent.TypedWorkspaceAgentSourceTests
python -B tools/qualify_hia_formal_inventory.py --lean "$(command -v lean)" --expected-head "$(git rev-parse HEAD)" --output-directory "$out/formal"
python -B tools/hia_agent_native_qualification.py --source-format hia-asm.v2 --campaign-id audit-4262e7e --output "$out/agent.json"
for i in 1 2 3
do
    taskset -c 7 python -B tools/measure_hia_checked_plan.py --output "$out/run-$i.json"
done
```

机读摘要保留原始执行报告的摘要值、两种聚合结果和失败状态。原始基准 JSON 中专用编码器的 target_executed=false 表示构建和证明阶段没有执行目标。随后由基准驱动单独装载调用并核对 RX。含机器本地路径、进程信息或 Worker 标识的原始回执不随文发布。远端部署和用户设备均未更改。

## 10. 后续补丁的独立记录

本节记录基于上述源码的后续改动。前九节和三轮计时仍归属 4262e7e。新补丁在[单独的 iOS 对象验证入口](HIA_DIRECT_IOS_ARM64_SCALAR.md)复核给定的设备 Mach-O。普通双目标工具继续拒绝 iOS。故意把返回 1 的有效对象交给要求返回 0 的 Core，独立检查器报告反例。

[可复跑的离线检查](HIA_ARM64_SCALAR_CROSS_CHECK.md)在此补丁的源文件上重新构建 33 个对象，每个对象检验五个求解条件，再交叉链接并独立反汇编。两个阶段各核对 1,770 条指令，常规参数和窄参数高位填 1 共 5,208 次模型比较相符，两个 Apple 平台误链接都被拒绝。[原始摘要](evidence/hia-4262e7e-20261227/arm64-cross-followup.json)记录各对象、指令区与链接结果的摘要值。未签名，未调用 ARM 设备。

本补丁也减少了源码遍历时的路径构造、不可变标量的快照排队、无源映射时的定位开销，以及一次性装载子进程的非必需导入。原有进程隔离、结构与字节预算、工作负载和冷验收时限保持不变。不得从分项测试推定完整冷验收通过。
