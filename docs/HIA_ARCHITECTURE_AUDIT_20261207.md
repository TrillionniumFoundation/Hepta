# HIA 架构、证据与阻塞项审计 — 2026-12-07

这是一份持续修复期间的源码绑定审计记录。实现、测试通过、发行安装、真实服务激活和跨设备资格是不同事实；下表没有把其中一项替代另一项。后续执行结果应追加实际提交与原始证据，不能倒填本快照。

## 1. 结论

| 问题 | 本次审计结论 |
| --- | --- |
| HIA 是独立语言吗？ | 是。它有独立汇编语法、结构化 Core、类型、控制流、效果与所有权规则。准确定位是面向 agent 的有类型抽象汇编，不是仅仅为 C/Rust 换一层语法。 |
| 直接生成机器码吗？ | Linux x86-64 路线确实自行编码指令与 ELF，不以 LLVM、C/Rust 转译或外部 assembler 代替该 codegen。共享库发布、宿主适配和 OS 仍有独立依赖。 |
| 能自举吗？ | 固定 Core compiler 的真实自举已经成立。整套当前默认发行、安装后重建、MCP、所有语言特性和所有 target 同时闭合，尚不能由这个结果推出。 |
| 陌生 agent 需要 MCP/tools 吗？ | 这是合适的接入设计，而且已有 11 个真实工具。完整发现 schema、精确示例和可恢复的资源读取仍是实际阻塞，不是“模型预训练没见过 HIA”就无法接入。 |
| 所有优化都由 AI 决策吗？ | 可以把策略选择交给 agent，但当前代码还包含确定性寄存器/编码选择；较新 kernel 路线也有 auto scalar/SIMD/checked 选择。不能描述为整个现状已经完全只有 AI 优化。 |
| NDU 能优化宏观行为吗？ | 可以提出这个设计；现有宏观 adviser 和有限实验没有证明它相对最强普通控制具有端到端净收益。 |
| verifier 保证绝对安全、整体超越 Rust 吗？ | 不能。已经有实质性的独立机器码验证，但 profile、证明对象和可信假设有限；全语言、checker、ISA、外部指针、并发、侧信道和物理系统没有完整证明。 |
| 汇编器可以保证全局性能超过 Rust/C++ 吗？ | 不能。有限内核有明显收益，也保留了真实损失；汇编器的存在和直接发码不提供普遍最优性。 |
| 同一套源码兼容局域网所有手机/PC 吗？ | 可以建设可移植 Core 加 per-target/per-OS 适配。已有 Android 和 Mac 实机组件证据；同一源码的共同发行、iPhone 真机和所有平台资格尚未成立。 |

## 2. 审计范围与提交身份

起始 Hepta main 为 `8766ad36c5ef20ed292fa996316de0b7e9d995ca`，完整递归树 2,827 条目、2,581 文件。起始 runtime main 为 `0d6496483b0119bc8a55ee08779ac4e4d4ec0366`，5,889 条目、5,306 文件。分别枚举了 974 和 1,329 个远端分支，按 compiler、native product、verifier、MCP、性能与移动端关联进入相应固定提交。

这些数字描述全树清点，不等于逐行人工审过全部历史分支。深度源码检查与实际执行以文中固定提交、完整 gate 和保留报告为准。

| 身份 | 具体提交 / 作用 |
| --- | --- |
| 已合入 main 的修复 | PR #1192；merge `1c258ac5d5ca70f8170e1b74908ce1ec36f6c8db` |
| 本轮完整原 native workflow 的固定实现 | PR #1230 初始冻结 `809b04af236c87807db6ed648e3c0b0d21baadfe`；tree `d9df7b99f9f0a742fd903debca0611012192cd64`；原 run steps 3–65 全部通过 |
| 与并发 main 的当前集成 | 被测 `921858b7e283c4f100e1af73617698c403e43854`；已通过 PR #1230 合入 main `56a6b17d4a01da4b11ebba547575e9b7981a9600`；两者完整 tree 均为 `778e0199818c6f9421915c46213d00106afdad7f` |
| 较新原生产品分支 | `7694a7785a3187bf636c94af7381bad027acc297`；绑定 source `f66983d12272b84e296554135e2b40dc64bba64c` |
| runtime native 审计基准 | `1bd43bd11129bcecc7f1e8e7c62a470b39793877` |
| 本轮 runtime 源码关系与完整输出域修复 | PR #431；当前 `fb09d5f28a52f3625028aae36dca7c5e85e84a4c`；tree `0ce807eccba6e7eb9bbb3d657bca3d548b8f4c1a` |
| AArch64 目标机自举新增组件 | `e743173d51447766ff8ef018d68831db54bd7086`；tree `03498b8b12146429cbfa38f609f6446aad8af795`；独立 host4 分支，不冒充 main 或整套安装资格 |
| 另一条真实 F3/D3 派生线 | PR #1229 的 F3 `7cff537ca2e51d5edd6716646143cc59e76a9ba3` / D3 `722f4f7bf3f444dff24f45f4c063e77f0e71d1ab`；runtime PR #430 R3 `2b17ec425485317b3ee3174d2cf3720232022925` |

最后一行已经有实际源码派生记录；旧文档的“F3 尚未产生”已过时。它不是上面较新 aggregate 的相同 source generation，也不能借来授予另一个运行时的安装资格。

## 3. 独立语言与直接后端

`hepta/hia_agent_assembly.py` 实现 `hia-asm.v1`，`hia_program.py` 实现 Core admission。`hia_machine_x64.py` 直接产生 REX、ModRM/SIB 和指令 bytes；`hia_machine_elf.py` 写对象文件；`hia_program_native.py` 执行受约束 lowering 和发布。这些内容足以支持“独立语言且存在直接机器码后端”。

抽象汇编指令不必逐条等于物理 CPU 指令。结构化块、SSA、类型/borrow、ABI、寄存器分配、relocation、对象布局仍需要确定性翻译。把工具命名为 assembler 不会让这些语义义务消失。共享库链接器、loader、libc、系统调用和硬件仍在完整系统的信任边界内。

源码中保留 Python seed、独立解释器和 C/Rust oracle，并不否定语言独立性；反过来，也不能把这些源文件存在自动当作“已安装 native 包运行时依赖 Python”。必须查看实际默认包、entrypoint、worker 及其加载记录。

## 4. 自举已经做到哪一层

本轮原 main 的 cold replay 实际通过：135.446345443 秒，11/11 外层检查，38/38 阶段，5,049/5,049 内部检查。集成 `809b04af` 在本地再次实际通过：142.751529044 秒；在独立 Linux 主机又实际通过：81.607514461 秒。两次均保留原 180 秒工作与 3 秒清理上限，独立主机的完整 33,638,976-byte 内层报告也已读回并核对 SHA256。

连续 B1/B2/B3 全部字节相同；修改源的 M1 与 M2 不同，M2=M3，且与原 B3 不同。原 B 系列为 673,413 bytes，SHA256 `bfd603dd2b40974d2083b567b4295fb3975938da8435dd636514fc197c485de0`。这验证了真实源码变化传播与自编译固定点，不是复制预置产物。

主线 compiler 源码包含扫描、解析、语义/CFG 检查、x86 编码和 relocation；successor 翻译运行 HIA image，Python 不承担 successor 的 parser/codegen。B0 seed、加载/验收 host 和独立 oracle 仍须按各自角色列出。

但报告仍明确 `whole_HIA_language_self_hosted=false`、`compiler_correctness_formally_proved=false`。主线 ordinary selfhost 是有限 primitive Core v8，不能简单称为“只支持标量程序”：其真实支持包括有类型 CFG 与循环、只读/可变借用、借用结束与转移、owned buffer、链表所有权、直接调用和直接自尾递归。内部调用最多三个结果；主要标量限制在普通公开导出 ABI，最多 16 个非 unit 标量参数和一个标量/unit 结果。固定上限为 128 functions、1,536 blocks、8,192 instructions，源码/输出/workspace 各 1 MiB。任意递归、任意资源组合、通用模块和所有 target 不由这份普通 compiler 资格涵盖；独立 native composite elaboration 的 nominal/constructor/outer 122 项实测另列。

较新 native 分支的默认 PEP 517/wheel、native dispatcher、Worker、release collection 与 MCP 路线明显超过 main。历史 P3 还保留了特定 source 上的 60 cold phases、479,882 nodes、288-member 安装后逐字重建和 39 次十一工具 campaign。那份记录有自己的 source 和 exclusions；它不自动证明后来 aggregate HEAD、live 注册、canonical activation 或整套 runtime 替换。

对固定 `7694a778` 的原 default gate，本轮另外完整只读核验了已有实际终态：默认与显式关闭参考构建的两次 native build 均通过，376 个 installed members、369 个 command members，native 成员完全相同，无 hosted runtime 文件，两个安装各自的 7 个 CLI 检查通过。`reference_build_called=false`，source unchanged。原报告仍明确 `whole_native_delivery_qualified=false`、`worker_business_qualified=false`；这份已有执行的独立读回，不是本轮重建，也不是后来 MCP 发现补丁的安装资格。

自举固定点也不能单独排除恶意 bootstrap seed。降低这类风险需要独立语义检查、可复现构建和多样化 double compiling 等相互独立的信任路线，不能只比较同一翻译链反复产生的哈希。

参考：[当前 native 接口与验收](https://github.com/TrillionniumFoundation/Hepta/blob/7694a7785a3187bf636c94af7381bad027acc297/docs/CURRENT.md)、[主线自举契约](https://github.com/TrillionniumFoundation/Hepta/blob/809b04af236c87807db6ed648e3c0b0d21baadfe/docs/HIA_SELF_HOSTING_CORE.md)、[DDC 原始研究](https://www.acsac.org/2005/abstracts/47.html)。

## 5. Agent 接入与优化权责

已有工具为 `hia_describe / artifact / read / context / inspect / candidate / verify / emit / evaluate / adopt / rollback`。main runtime 通过 Rust MCP owner/schema/授权检查，驱动固定的 Python worker；native 分支有独立 HIA MCP owner。worker stdio 本身不能自动等同于完整 MCP 协议。

建议的职责分配是：agent 提出算法、数据布局和显式机器计划；后端确定性实现合法计划；独立 verifier 检查语义和实际机器 bytes；真实 target 测量性能；证据满足条件后再采纳，并保留回滚、在途引用与原请求身份。后端是 agent 的受控操作接口，agent 不应直接获得任意机器码无验证执行权限。

本轮开了一个没有仓库上下文的 agent，只允许使用真实已安装 HIA 工具。54 次调用、355.599 秒，17 件完整 artifact 的 SHA256 匹配，固定 256 个输入的 workload 和 context 已建立。它没有完成 candidate、equivalence、emit 或 execution：assembly grammar 和 Core 第三页被旧原请求卡住，公开 `hia_verify` 类型显示为 `unknown & unknown & unknown`，发现资源没有完整输入 schema。

后续只读恢复从六个原请求中取回一个完整成功报告，确认一个 2026-11-22 的 failed127 原终态，四个原 job 仍不可观察。历史失败的 Python 路径现在存在，不能误称今天仍缺失。旧 failed127 receipt 没有当前要求的完整 output witness；当前 native 源码已有相应 exec-failure 修复，独立 5 模式×2版本重放已验证正常/短写与写错/fsync错的区别。

`describe/read` 以 profile 和参数确定固定请求身份，当前接口没有 refresh/epoch。已有 unknown 不能通过换 key、改页大小或删记录伪装成恢复；发布真实新版 pinned profile 会建立新代际，但不终结旧 unknown。

PR #1230 已集成 reference 服务的完整 catalog 和 schema-checked verification examples。原生迁移已实现同一完整资源，新增资源 ID 22/23、保留旧 ID 与 ABI；发现 workspace 实际为 73,145 bytes，原 73,728-byte 上限不变。真实 native before/after 还重现并修复了旧 bootstrap-only 调用的六个 KeyError，保留旧六类发现结果，同时拒绝不完整的新资源对。源码历史的四个整文件正反关系已独立对照固定 Git preimage 全字节复核；完整新代际 producer/cold/安装与陌生 agent 重试仍需各自终态，不能把 reference service 的成功当成 native 安装升级。

## 6. NDU 宏观收益的真实边界

现有 `hia_agent_macro_policy.advise_macro` 是有限计划的建议器，可建议 discover、propose、verify、emit、evaluate、adopt、rollback、keep 或 stop。它没有自动获得工具调用与生产采纳权限，也不直接生成 HIA。

NDU 可以影响搜索预算、验证顺序、目标选择、停止时机和收益摊销；这些影响可能间接改善最终代码和研发成本。但必须比较完整实际 task 成功率、最强普通控制、失败尝试和所有成本，不能用一个 kernel 的加速证明宏观 agent 净收益。

保留的 64-pair scalar control 中选择相同，NDU 耗时更高；宏观 fixture 的收益符号还出现翻转，真实 provider campaign 也没有完整成功覆盖与完整成本。当前结论是未证明净收益。

以统一时间单位表达，一个可检验的门槛是：未来固定调用次数 × 每次节省，必须超过模型、搜索、证明、构建、部署和恢复成本之和。未知成本保留 unknown，不能按零计。性能、模型费用和能耗若合并，需要明确转换权重，不能直接混加。

## 7. 形式化安全与 Rust 比较

这不是只有 schema 或 hash 的“verifier”。仓库实际有 Core 的 CFG/类型/ownership 检查、SMT equivalence、独立 x86 解码、对象/final ELF 符号执行与 refinement。原生独立 consumer 测试禁止导入 producer，避免通过“再发一遍相同码”冒充独立验证。

当前 Safe Core 的代表性边界是 unsigned、acyclic、single-borrow：至多 16 blocks、64 operations、一个借用范围、有限 ABI/代码/栈尺寸，不能推广到任意 loop、递归、外部指针、并发或全 ISA。Agent 暴露的 machine refinement 路线还更窄。

本轮固定 `809b04af` 的 94 项 verifier tests 与 7 项 FIFO/sealed-byte regressions 全通过，零 skip。实际 same-inode 改写控制从旧执行路径的 11→99，修复后维持执行 11。Linux kernel seal 回读为 15，写入被 EPERM 拒绝；这不是只测拒绝分支。该旧提交尚未包含完整 executable-page readback。

后续 main 的实际 RX byte binding 已完整纳入 `921858b7`。它将独立 final-ELF 检查绑定到 sealed fd、准确入口、device/inode/file-offset、连续 r-xp 段以及 `/proc/self/mem` 读回的全部可执行段字节；观察后再次检查映射。五个真实控制包括同 inode 私有 COW 改码、同文件错误入口、另一 sealed 文件、未封存 fd 和内存证据缺失。新固定提交上的三例先完成 fresh SMT 语义验证，再加载并执行 scalar-add 64 次、guarded-update 262 次、read-byte 65 次，共 391 次，前后 RX bytes 一致且资源关闭。它证明的是受限模型下的检查与顺序观察，不是恶意内核防御、未来永久不变或整个 ISA 的正确性。

七个 retained Lean 模型覆盖 selected Core、register safety、capability renaming/lifecycle/borrow、initialization prefix 和 NDU budget erasure。本轮已通过原 installer 的完整 archive SHA256 与 executable SHA256 检查，实际执行锁定的 Lean 4.19.0：原 selected-Core、register-safety、initialization-prefix 三条 qualification 均通过，六个原错误变体均拒绝；另外逐字编译当前三个 capability module 并检查全部 85 个通用 theorem 的 axiom inventory，以及当前 NDU model 的 5 个 theorem，均通过且仅依赖允许的 Lean 标准公理。没有借用历史 1,100-witness campaign，也没有把这些模型扩大成整个实现、checker 或 ISA 的 soundness。

并发 main 引入完整 formal inventory 后，`fedf693e` 与 `921858b7` 又分别在各自 clean exact checkout 实际检查全部七模型、114 个 theorem 及公理依赖，原三条 mutation runner 全通过。这些集合有重叠，不累加为新增证明数量。

合理目标是“在列明的 profile 和信任假设下，对所有合法输入证明明确性质，并绑定到真实执行 bytes”。Rust 的常规类型系统不证明任意业务规格；HIA 若完成某程序的功能规格和最终码 refinement，在该性质上可以提供更多证据。Rust 也可附加 Verus 等形式化验证，安全性不能按语言名称排一个总榜。

直接发码减少了某些后端依赖，但 verifier、solver、spec、object decoder、loader、FFI 和硬件仍是可信基。CompCert 和 seL4 同样列出工具/模型/硬件假设。绝对物理安全、所有 side channel、错误规格以及恶意 host 并未因此消失。

参考：[Safe Core contract](https://github.com/TrillionniumFoundation/Hepta/blob/809b04af236c87807db6ed648e3c0b0d21baadfe/docs/HIA_SAFE_CORE_MACHINE_VALIDATION.md)、[Rust UB contract](https://doc.rust-lang.org/reference/behavior-considered-undefined.html)、[Verus](https://verus-lang.github.io/verus/guide/)、[CompCert verification scope](https://compcert.org/man/manual001.html)、[seL4 assumptions](https://sel4.systems/Verification/assumptions.html)。

## 8. 真实性能：有收益，也有反例

独立读回 PR #1223 的全部公开样本：4,081 cells、85,701 samples、556 primary pairs、16 组几何均值和胜负数全部重新计算，吻合。证据提交为 `ea0ef6d3b1d8bbea6ad4da8228837b0ef3def280`，实际执行 source 为 `7eaedf009edb171847f859cd57a4a247e9fd2661`。这是新做的独立算术复核，不是本轮重新采样，也没有把私有 ELF/实际 ISA 记录变成独立验证。

下表是 HIA median time / reference median time，低于 1 表示 HIA 用时较短；不是“语言速度分数”。

| 模式 | 场景数 | Rust | GCC C++ | Clang C++ |
| --- | ---: | ---: | ---: | ---: |
| 标量乘加 | 1 | 1.192241 | 1.000232 | 0.999847 |
| Byte sum | 23 | 0.519266 | 0.165591 | 0.517748 |
| All-zero | 23 | 0.908077 | 0.668782 | 0.703983 |
| Disjoint copy | 92 | 0.820024 | 0.803835 | 0.842717 |

标量 HIA 比 Rust 中位用时高约 19.2%；HIA 对 Clang 的 sum 有 6/23 失利、zero 有 5/23、copy 有 10/92。接近 1 的数值不是显著性证明。另一套旧 GCC14 标量 ABI 实验中 HIA 也有更明显损失；不同主机/ABI/编译器的数字不能混成一张排名。

全局优化需要调用图、别名、数据布局、向量化、ABI、缓存和真实目标代价。agent 可以搜索这些选择，assembler 可以实现和验证显式计划，但不能承诺任意程序严格快过 Rust/C++：它们也能生成相同机器指令，简单函数甚至已在相同硬件下限。应以完整业务 workload、相同 CPU/ISA 上限、相同语义/输入/地址、预先冻结的比较和保留损失验收。

[完整公开性能样本](https://github.com/TrillionniumFoundation/Hepta/tree/ea0ef6d3b1d8bbea6ad4da8228837b0ef3def280/evidence/hia-kernel-compare-public-7eaedf-v2)。

## 9. 跨平台与手机

| 路线 | 已有实际证据 | 不能据此宣称 |
| --- | --- | --- |
| Linux x86-64 main | 直接机器码、有限 compiler 自举、本轮 cold / 91 callers | 全语言/全当前产品已经闭合 |
| A64 host4 固定 `684d70d0` / 证据 `84c6a718` | 真实 Android native HIA compiler 生成 34 个 Core object；同一实体设备 354 个正向调用、25 个 trap、2 个负控；46 条命令真实终态和完整字节前后读回 | 原 1 MiB profile、完整共同 cold/安装、所有 Android、GNU/Linux 开发板 |
| 新目标机自举组件 `e743173d` | 公开 fixed commit/tree 的手机复验通过：B1→B3、P1 自编译、改源 M1→M3、恢复源码、新程序、10 个原生负控；31 次实际 native 调用、361 条命令、91 个完整文件，30.584 秒；源码前后 clean 且一致 | 该改源见证为追加已发码函数，尚不等于原 x86 的编码器行为突变；整个 native MCP 产品、全语言、完整 A64 cold 或其他 ARM OS 资格仍独立 |
| Android public f643bd58 | 实体 XT2551-3/SDK36；72 native word calls、10 native children、41 LAN connections、实际进程重启后同 ID 不重执行、完整 40,472-byte payload readback | 所有 Android、OS reboot、后台生命周期、替代 image 采纳/回滚、共同 cold producer |
| Mac public a4bc3058 | Apple M5 实机；36 SHA words、57 ABI probes、131 relocations、完整 RX mapping 前后读回 | 全 Apple ABI、arm64e、原生 Apple compiler cold、iPhone 执行 |
| iOS public 89a4e379 | Mac loopback 组件、54 controls、42 reaped fixtures、unsigned UIKit AOT App | 实体 iPhone 安装、启动、LAN 恢复 |

本轮 Mac 设备清点能看到一台已配对的实体 iPhone 12 Pro，但完整设备连接查询在原 10 秒 deadline 内超时，签名工具报告 0 个有效 code-signing identities。已请求设备端补齐签名和可用连接，同时继续其余工程工作；没有修改设备安全设置或伪造真机结果。

同一源码应表示共享业务 Core 与一个明确 portable profile，再分别生成 x86-64 ELF、Android AArch64、Apple Mach-O 和各 OS 包。LAN 解决连接，不解决 ISA、ABI、loader、权限、签名和后台限制。让手机作为中心 HIA 服务的客户端也是另一种架构，不能写成机器码已经在手机本地运行。

## 10. 本轮已经实际推进的修复

1. **PR #1192 已合入 main。** 独立检查完整差分、已成功的原 CI 和 prospective merge tree 相等，保留原 five-second 门槛与 91 callers；没有放宽失败条件。
2. **PR #1230 已合入 main。** 集成 deadline/discovery 与 sealed-byte 修复；verifier 的 writerless FIFO 可阻塞问题改为 nonblocking open、读取前 file-type/size 检查、bounded reads、完整 fd cleanup。四份 caller inventory 从 54 补到真实 55，保留原四个 deadline 与一个 substitution 回归，严格 reference guard 不变。并发 main 的 source-location、C11、formal inventory 与实际 loaded-byte 校验完整保留。合并后独立读回的整个 Git tree 与被测 921858b 完全相等，未把仍 queued 的 GitHub Actions 当成通过。
3. **PR #431 修复完整 runtime source custody 与四文件作者输出域。** 第一层修复后原 materialize 实际暴露 reference-131 的六个 Rust 文件漂移和 catalog 组合覆盖错误，第二层用固定 preimage、完整双向关系与冲突拒绝规则修复。完整 materialize、原六步 retained/current/reference gates 和 native preparation 全通过。随后的原 158/332 构建图又暴露 author 实际四输出而 consumer 只接纳两项；第三层认证原 profile，并逐文件保留完整模式、链接数、字节与 HIA 角色检查。原 19 service/74 prepare/16 transport/15 registry/46 CI controls、1,964-input reader 及 22 个真实作者输出实验通过。固定公开 `fb09d5f2` 再跑新的 runtime-bound cold/pack 后，完整 158 direct / 332 image 图实际通过，原 all-current-graph 阶段 282.398 秒；完整业务和生产激活资格继续单列。
4. **实际环境问题单列保留。** 原 Python3.12.16 不在某测试的 admitted profile；改用受支持版本重跑。磁盘 ENOSPC、sandbox ptrace 拒绝、缺 pip、独立 CPython build 缺 fcntl 常量分别保留真实失败，不称产品通过。同一冻结 `809b04af` 的原 native workflow run steps 3–65 已按原序全部通过：63/63，完整 language coverage、267 applications/Core-memory、24 continuation、11 scheduler、全部原 combined callers、122 nominal/constructor/outer 与后续 release/install/recovery。完整 259-member script/log/receipt archive 已两次独立核对，原限制未放宽。
5. **原始证据保全。** 已完成源码副本逐成员核验后压缩，保留失败日志、source manifests 与原终态；没有删除 failed attempts 来提高通过率。

## 11. 当前资格与继续闭合的顺序

固定 `809b04af` 的全 source controls 为 **539/539 PASS**；全部原 generator、Core-only、919-source contract 与语言 inventory 再生成后 Git clean；cold **11/11 / 38 phases / 5,049/5,049 PASS**；matching-cold JSON-wire **91/91 PASS，257.029 秒**；verifier **94/94** 与独立安全回归 **7/7 PASS**。不同集合可能重叠，不能相加宣传总测试数。独立 Linux 主机的 cold 为 81.607514461 秒，91 callers 为 122.535 秒，83,974 ordinary wire calls，全部 11 tools 进入 selected native wire，禁止的 retained-owner/host-encoder entries 为空。其原 native workflow 63 个执行步骤已全部通过，阶段用时合计 2,801.039 秒。

`fedf693e` 单独通过历史 178-input GCC/Clang author corpus、92 个 author/machine controls、114 个 Lean theorem 与新 70.673067195-second cold；第一次集成的历史 corpus 拒绝保留。`921858b7` 再加入实际 loaded-byte binding，原合同重新生成到 920 个成员，97/97 author/machine/snapshot/loaded controls、exact-head formal、原 mutation runners、三类 loaded-memory 案例及新 72.028337512-second cold 均通过，source clean。其完整 113-member 记录与 33,545,077-byte cold inner report 均逐成员读回校验。旧 63-step 完整 workflow 不重标为对新 head 的执行；两个新 head 的增量验证与自己的完整 cold 分别记录。

runtime 当前 `fb09d5f2` 已完成新的完整原 158/332 构建图；registry 仍为 **35/136 registered、101 unregistered**，production replacement 为 0。这里的未迁移表示 Rust 功能未由当前 HIA frontend 替换，不是对应功能在 Rust runtime 中不存在；也不否定 HIA 语言本身或有限自举。

| 优先级 | 需要闭合的具体对象 | 接受条件 |
| --- | --- | --- |
| 已闭合的固定范围 | `809b04af` 完整原 native workflow；`921858b7` 新 head formal/loaded/cold | 已有实际终态与完整原始记录；保持每项执行的源码身份，不扩大为全语言或全产品资格 |
| 已闭合的固定范围 | runtime reference-131/materialize/preparation/四输出域及 `fb09d5f2` 完整图 | 全域/正反关系/原控制与完整 158/332 实际通过；业务、安装和生产激活仍单列 |
| P0 | 原生 MCP 完整发现与新代际服务 | 发布完整 catalog/examples；实际陌生 agent 仅凭工具完成导入、证明、负控、发码、独立验证、测量；旧 unknown 独立保留 |
| P1 | 当前 source/distribution/runtime 共同安装 | 单一真实 F/D/R tuple；原派生、完整 cold、安装后执行、重建、同 ID 恢复、迁移/回滚和旧引用终止证据 |
| P1 | 形式化覆盖扩展 | 明确 checker/ISA/FFI 可信假设，逐 profile 增加 loop/call/memory/target 证明；未支持输入明确拒绝 |
| P1 | 性能验收 | 完整业务与强 C++/Rust 对照、实际 ISA/ELF 校验、保留所有损失；不以有限赢例宣称全局最优 |
| P1 | NDU 宏观净收益 | 多任务与 held-out seeds、最强普通控制、全部成本和失败尝试完整；同一任务成功门槛下比较 |
| P2 | 共同跨设备资格 | 同一 portable Core/共同 source 发行，在明确 Linux/Android/macOS/iOS 设备矩阵逐项构建、安装、调用、断线恢复与生命周期验证 |

这些工作应由实际源码、实测与可重放证据推进。增加定时续研任务、仅更新状态文件或把未证明字段改成 true，都不能关闭这些阻塞。

## 12. 本记录的可重放证据

[证据说明](evidence/hia-audit-20261207/README.md)列出本轮报告、原始日志与 scope。[执行摘要](evidence/hia-audit-20261207/execution-summary.json)固定 implementation commit；[文件清单](evidence/hia-audit-20261207/MANIFEST.json)固定每份公开记录的字节数与 SHA256；完整公开记录保存在同目录 `observations.tar.gz`。私有主机与原作业记录另行完整保存，不发布到仓库。证据保存与摘要不会改变 production qualification flags。
