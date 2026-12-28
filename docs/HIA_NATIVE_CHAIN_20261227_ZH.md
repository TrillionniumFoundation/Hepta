# HIA 独立性、自举和跨平台验收

**研发判断**　HIA 已经是一门独立的类型化抽象汇编语言。它有自己的文本、可执行 Core 语义、验证器和直接机器码路径。Agent 可以利用上下文决定怎样改写程序和选择机器计划。实验已覆盖受限编译器固定点、封闭子集的原生生产链、在线 MCP 发射与两种架构的程序执行。通用后端全流程自举、任意代码的绝对安全、全负载领先和局域网设备全覆盖仍不成立。

## 本次增量复核

[四个 Git 树的清单](evidence/hia-dual-tree-20261227/counts.json)固定两个仓库的主线与研究提交，统计截至表中的提交，不包含这份清单自身。对每一个跟踪路径读取实际 blob，核对对象类型、长度、Git 身份、文件模式和内容摘要。按 Git 原顺序计算全清单 SHA-256，重复两次结果相同。未跟踪的设备记录、其他分支或历史提交没有计入。人工核读聚焦于语言、发射、安装、验证与运行路径，全量清点无法代替逐行语义审查。

| 仓库 | 主线 | 受审研究提交 | 研究树文件 | 增加 / 改动 / 删除 |
| --- | --- | --- | ---: | ---: |
| Hepta | e8e4620 | [cba1e12](https://github.com/TrillionniumFoundation/Hepta/tree/cba1e123ab76e15b305c2c491bb4d95ba59254a8) | 5,541 | 1026 / 49 / 0 |
| hepta-runtime | ba4ff92 | [7daf753](https://github.com/TrillionniumFoundation/hepta-runtime/tree/7daf7537daf43a665a7b8adf385149bbddc22c8c) | 11,699 | 32 / 6 / 0 |

两仓四个提交均可本地读取时，在 Hepta 根目录用下列命令重算。Python 需要 3.10 或更高版本。

```sh
set -eu
D=docs/evidence/hia-dual-tree-20261227
python3 -I -S -B "$D/inventory.py" . ../hepta-runtime | cmp - "$D/counts.json"
```

### 当前判断

1. **具备独立语言和直接机器码路径。** HIA 有自己的汇编文本、类型、规范 Core、VM、拒绝规则和机器码发射器。部分路径仍调用宿主目标文件工具、链接器或运行库。Agent 可以在上下文中做优化选择，汇编器不需要内置大模型。智能性来自整套工具交互。仅把 Agent 接在最后几个字节上，会失去算法、数据布局、调用方和资源约束的信息。
2. **能编写并重建受限后端，整套通用工具仍有外部依赖。** [五组件](../experiments/hia_worker_public_f0/byte_syntax/README.md)把作者稿展开、前端、Core 准入、JSON 前端和发射合到一次调用。[六组件](../experiments/hia_worker_public_f0/byte_pack/README.md)又能直接发射两代打包器和 archive5，连续三轮逐字节一致。工具源的准入范围、初始种子、文件与进程传输层及部分辅助工具仍限制完整自举。
3. **冷构建通过与已部署版本要分别记账。** [显式 v3 版](../experiments/hia_worker_chain_replay/worker_eb7e696/README.md)完成 M0 到 M3、三处中断恢复、原生 Core、JSON 和真实 Worker。两次重放报告相同，分别独立复算公开标量入口的 5,424 个结果。[冻结基线版](../experiments/hia_worker_chain_replay/worker_ad61c55/README.md)重新冷构建用时 126.701 秒，11 个外层、5,157 个内层检查全部通过。独立再跑安装、中断恢复、原生 Core 和 JSON，73 个 Worker 进程完成了 71 次调用，双重放报告一致。
4. **Agent 可以先发现再决定如何验证。** [发现客户端](../experiments/hia_agent_v9_discovery/README.md)根据两次描述、两页清单、七页工具目录和一页指令定义区分「能读 v9」与「能用 v3 验证指定的 v9 ELF」。在线安装支持前者。隔离研究版本两项均支持。两者使用相同的工具目录和 54 项指令定义。当前连接只暴露 11 项工具，缺少槽位查询。
5. **普通远程生命周期和专用发布各有独立条件。** [普通私有 SSH](../experiments/hia_remote_lifecycle/README.md)已经做到评估、采用、重启、租约、回滚。[专用构建](HIA_PAIR8_WORKER_REVIEW.md)能用 Worker 原始回执复核，已绑定普通基线。未批准更改线上执行、采用和发布策略。
6. **只能证明写清楚的性质。** 代码生成器、求解器、机器语义、ABI、装载器和环境各有假设。对某个全输入域的返回值、终止和内存边界可给出比单纯类型检查更具体的保证。Rust 的所有权、借用、线程安全和生态属于其他维度。两套体系都不能给任意程序的绝对安全背书。
7. **真实负载已出现明确收益，也存在相反结果。** 在一部 ARM64 手机，两轮完整词法解析相对匹配的 C++ 用时约少 8.3%，相对 Rust 加 LLVM 适配用时约少 12.8% 和 13.2%。x86-64 的独立短程序留出集，改进后仍慢于相同策略的 Rust 和 C++。没有覆盖所有负载的全局最优保证。
8. **跨架构可行，全局域网覆盖尚缺条件。** 同一份受限程序可按平台构建。CPU 指令集、ABI、链接、系统权限与签名安装都要逐项满足。Android 原生进程、macOS 实机执行和 iOS SDK 链接是不同的证据等级。

### 自举、语法和机器字节

- [原生可逆改写](../experiments/hia_worker_public_f0/byte_evolve/README.md)用 HIA 在同一汇编器源上应用和撤回 f17。经过中间版本的结果与直接到达末版的结果相同。[有限 SSA 策略](../experiments/hia_worker_public_f0/byte_policy/README.md)允许 Agent 提交 2 到 10 行受类型检查的条件。[调度器](../experiments/hia_worker_public_f0/byte_guardian/README.md)用 HIA 决定输入和调用顺序，C 仍负责文件描述符和进程传输。
- [短位移策略](../experiments/hia_worker_public_f0/byte_address/README.md)核对了 133,056 处地址编码。[合并后的单次调用](../experiments/hia_worker_public_f0/byte_syntax/README.md)支持显式 `@store8`，按作者原顺序产生写入。相同五组件源码的三代产物为 1,870,310、1,814,682、1,772,101 字节。28 个用户程序从 53,236 缩到 47,409 字节。两批 1,404 次平衡计时中，重建自身分别少用 2.58% 和多用 0.08%，用户程序生成均略慢。字节数下降不能当作速度证据。
- [六组件打包](../experiments/hia_worker_public_f0/byte_pack/README.md)加入大输入打包通路。五组件与六组件分别连续三轮重建为 1,772,101 和 1,807,291 字节。每个布局 347 项，82 项按预期拒绝。裸打包器只检查结构和长度，完整流程在调用它之前核验整包摘要。该轮 archive6、adapter 和 editor 还要由当代单独的后端产生。
- [机器码独立解码](../experiments/hia_worker_public_f0/byte_machine/README.md)核对 28 个程序、41 个用户函数和 7,168 个程序输入对。[跨端复验](../experiments/hia_worker_public_f0/byte_arm64/README.md)对同一组程序在 Android ARM64 和 x86-64 各执行两轮，得到 28,672 个匹配结果。ARM 路径为这组纯计算图单独做了 v8 验证，不能外推为完整 v9 跨端支持。[HIA 重定位](../experiments/hia_worker_public_f0/byte_arm64/native/README.md)覆盖 118 处 BL 和 116 项拒绝。
- [四台 Linux 主机](../experiments/hia_pair_select8/generation_replay/LINUX_REPLICAS.md)在较早的 13b28c2 上取得一致产物。报告保留了此前资源或清理失败的运行。可复现产物和连续无人值守成功率是两项不同的指标。

### 专用编码器的验收顺序

1. 对每个源程序与目标策略先绑定完整 Core、入口、上下文，再验证行为。[安装版矩阵](../experiments/hia_remote_lifecycle/pair8/installed-worker-matrix.json)包含 144 个组合，104 个在打包前出现反例，40 个通过，其中 12 个是完全相同的程序。
2. 从真实发射的对象和最终 ELF 重建静态证明义务。保留[默认、显式 v3 和专用构建的独立记录](../experiments/hia_remote_lifecycle/pair8/NATIVE_SSH.md)。显式 v3 的两轮真实私有 SSH 各完成 20 项检查，分别核对 2,021 份文件。五份查询逐一匹配另一端。普通机码为 267 字节，默认 v1 返回不支持。八字节 Pair8 入口另有独立构建、回执与约束。
3. 冻结普通实现、候选、成本和 ABI，避免用不相干的基线替代。新增 [Runtime 资格入口](https://github.com/TrillionniumFoundation/hepta-runtime/blob/7daf7537daf43a665a7b8adf385149bbddc22c8c/docs/HIA_PAIR8_WORKER_PUBLICATION.md)要求原始回执和再次核验。首轮 52 条记录中一条 `hia_read` 的启动确认为 `launch_unknown`。请求、终态、退出码和响应均能核对，但验收仍停在第六项，未授予资格。
4. 在执行端核对真正装载的字节、权限、调用者和生存期。[独立本地映射试验](../experiments/hia_remote_lifecycle/pair8/native/README.md)在 40 组双镜像上比较执行前后的完整可执行页，做了两次复跑。不能用这个测试进程代替生产执行者。正式服务仍需把同一次调用、实际装载、采用授权、后续调用和撤回绑定。

### 较早版本的对照

本报告接续[固定版本整仓审计](HIA_AUDIT_20261227_ZH.md)。在线程序和原始对象见 [531c2b6](https://github.com/TrillionniumFoundation/Hepta/tree/531c2b60fc06982d411f9a73d584140950ef49e1)。下表区分提交、安装与程序身份。研究分支没有替换主线或用户设备上的默认实现。

| 证据 | 适用范围 |
| --- | --- |
| [原始清单](HIA_AUDIT_20261227_ZH.md) | 主线 e8e4620 的 4,515 个跟踪文件、集成基线 4262e7e 的 4,532 个文件。清点文件、复跑关键构建和定向核读，未逐行审完每份历史实验。 |
| [后续代码树](https://github.com/TrillionniumFoundation/Hepta/tree/3b80fe54b40bfe546a98045f6d72f0372ae6197b) | Git 递归清单含 4,646 个文件，未截断。此后增补了证据修正、AArch64 静态写出器、等价检查和在线实验。 |
| [自举验收](../experiments/hia_worker_chain_replay/README.md) | 固定 e34644b 的 2,098 份支持源。三次冷构建、一次安装链和一次对象模式 Worker 验收。 |
| [Runtime 配对](https://github.com/TrillionniumFoundation/hepta-runtime/blob/e8a14ab4177824005ae380c371920adf2b4c7f27/docs/HIA_OFFLINE_STDIO_CHECK.md) | 研究配置配对 e34644b。三组正确配对通过，六组错误配对被拒绝。生产激活仍关闭。 |
| [连接中的 MCP](../experiments/hia_pair_select8/live_mcp/README.md) | 按实际安装摘要核对请求、工件和运行结果。无法从工具名称推定部署版本与研究提交相同。 |

## 1. 语言、汇编器与智能优化各自承担什么

一份[可运行的最小源](../benchmarks/hia_checked_plan/minimum.hepta)如下。v2 复用函数入口参数，v9 标记 Core 语义版本。二者可以独立演进。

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

HIA 定义值、类型、基本块、效果、借用和陷阱。指令可以降低成多条物理指令。VM 提供独立语义观测。后端仍需要决定寄存器、栈帧、指令编码、ABI、符号和重定位。Agent 可提出这些选择，确定性汇编器负责验证合法性、生成字节或报告拒绝原因。固定输入和计划的可复算性使 Agent 决策可以被独立复核。

实际在线测得的三个 v9 程序均由直接后端生成 x86-64 ET_REL。发射对象没有使用外部汇编器、LLVM 代码生成或链接器。生成共享库时使用 GNU ld。另有[受限静态链](../experiments/hia_pair_select8/COLD_STATIC.md)由 HIA 直接写两个 ELF 对象、解析重定位并链接成 Linux ET_EXEC。该路径无需系统链接器。

## 2. 自己编写后端已经到哪一步

| 层级 | 已核验 | 仍然缺少 |
| --- | --- | --- |
| 编译器自举 | 三次冷构建分别耗时 177.620、168.347、161.971 秒。每次完成 11 项外层、5,157 项内层检查与 38 个原生阶段。原源 B1=B2=B3，改源后第二、三代重新收敛并与原版不同。 | 最慢一次距 180 秒上限约 2.38 秒。尚无跨主机稳定时限保证。 |
| 安装与恢复 | 三次代际转换完成 175 次原生调用。三个中断试验均未发布半成品。M3 Worker 的 19 项检查通过，73 个受管进程退出并清理。 | M3 只交付对象。共享库、评估、采用、回滚和槽位状态需要分别验收。 |
| 自身对象 | [静态对照](../experiments/hia_worker_chain_replay/OBJECT_ZH.md)核实对象内连续 628,030 字节与 B3 对应代码一致。 | 对象没有导出公共 f0。不能用相同字节代替对该对象的实际加载、执行与下一代重建。 |
| HIA 原生小链路 | [五组件](../experiments/hia_pair_select8/NATIVE_FRONT.md)处理 12 个程序的 36 份输入。x86-64 原生前端、选择器、编码和对象写出接通。受限静态程序有 192 个执行案例。 | 固定算子和文件布局之外仍需通用指令选择、调用、资源、诊断、各平台文件与装载支持。宿主仍承担监督、参考验证和部分封装。 |

[修复版 8476a26 的安装与执行复验](../experiments/hia_worker_chain_replay/worker_8476/README.md)已通过三次中断恢复、3 个原生 Core 用例、5 个 JSON 用例和全部 19 项对象 Worker 检查。来自 M3、第三代独立可执行编译器和动态库入口的三份 629,272 字节重建件均与原件一致。经独立验证的重建件在 8 个公开标量入口上累计执行 5,424 次，与 VM 一致。编译器另有两种显式输出格式。独立构建的 `selfhost_elf` 产物只导出 f0，链接后能重建平坦镜像、编译器对象、独立可执行程序和标量对象。`selfhost_exec` 编译器在空 PATH 下经内核运行，三代字节一致。Worker 交付的原件保持对象模式，不能将独立编译器入口的执行结论移用到它上面。

[公开入口的独立 Worker](../experiments/hia_worker_public_f0/README.md)在 83d2284 上完成。它接受固定编译器源和指定的 M3 选择器。四次请求得到相同的 628,688 字节对象，唯一公开入口为 f0。独立资格程序链接了该 Worker 交付的对象，三代后继对象逐字节一致。单请求工具没有执行调用者代码的权限，普通 MCP 的 `hia_emit` 尚未提供此选择。更新后的 93bea8c 又完成[独立冷重建](../experiments/hia_pair_select8/generation_replay/cold-lex.json)。

**一处已确认的证据错误**　历史静态报告在请求 0000 处复用了循环变量，将最后一个无效链接帧的摘要记成前端 JSON 摘要。原报告保留。[修正](https://github.com/TrillionniumFoundation/Hepta/commit/58384b796770f416a4a1396b670d8f02a10c47bb)要求 12 条源、前端输出、Core、机器码的联合清单完全一致。[独立复验](../experiments/hia_pair_select8/vm-frontend-inventory.json)用 Core VM 重建 12 条前端输出及错误帧，在第二台 Linux 主机两次重建并实际运行全部 192 个固定镜像，结果逐项一致。[新 B3 与 M3 重放](../experiments/hia_pair_select8/generation_replay/README.md)在 41176ad 的新冷构建下通过。12 条前端绑定全部吻合，192 个静态镜像未变化。安装版 M3 编译并消费了九个组件，每轮执行 192 个 Linux x86 程序和 192 个 ARM64 仿真程序。

[专用编码器命令](https://github.com/TrillionniumFoundation/Hepta/commit/83d22844fffdc0e9b6ce58c4301088f15716b1e1)已接到 `tools.hia_core_reference`。`build-pair8` 从 Core 构建目标文件和共享库，`recheck-pair8` 复核提交的两种实际产物。范围限于匹配的 8 位选择函数，并保留宿主与 GNU 链接器依赖。该版本通过 [159.927 秒的全新冷启动](../experiments/hia_pair_select8/generation_replay/cold-pair.json)，[两轮各 27 个 Worker 进程](../experiments/hia_pair_select8/return_positions/worker-pair.json)结果一致。这些测试不足以批准线上发布。

### 新源码的实际安装和公开编译器入口

[93bea8c](../experiments/hia_worker_chain_replay/worker_93bea8c/README.md) 完成从 M0 到安装版 M3、原生 Core 和 JSON 的组合。三次中断后恢复，核对 534 份文件。重放两次产生相同报告。测试时将 Git 的工作树检查限定为单线程，保留原有的源文件和工作树一致性检查。此前一次因子线程资源上限在 lstat 处失败。

[db96470](../experiments/hia_pair_select8/generation_replay/cold-cli.json) 的 CLI 新增显式引导入口 `emit-public-f0` 与 `recheck-public-f0`。五次独立冷资格见[清单](../experiments/hia_pair_select8/generation_replay/README.md)。本版固定点复验 118.709 秒，正式入口、源码清单和自举相关的 52 个测试在 CPython 3.14.4 下通过，标准错误输出 SHA-256 为 `77d70ac8f7361b953675153017f6cf44087bdfe326acb8a9c04038e834af4812`。本地 3.12 环境通过 51 项，余下一项在修改前同样未通过。安装和冷资格分别绑定各自提交。

## 3. Agent 从哪里进入

保留 hepta-runtime 作为工具接入层。Agent 应在生成机器字节前就能查询语义与上下文，并在发射后读取真实产物。按以下步骤执行。

1. 通过 `hia_describe` 与 `hia_read` 发现语言、目标、计划、验证要求及诊断。核对页面和摘要。历史在线服务的目录列出 12 项，当时实际连接只暴露 11 项，缺 `hia_slot_status`。发现索引指向 v8，完整定义列出 v9，实际 v9 导入通过。客户端显式导入格式仍比服务清单窄。
2. 用 `hia_artifact` 保留程序、工作负载、目标和成本政策。通过 `hia_context` 固定编译配置、目标平台、预算和基线。已观察到 120 秒上下文到期拒绝，后续试验重新建立上下文并获取新回执。上下文不授予执行权。
3. 用 `hia_inspect` 读代码和降低结果，用 `hia_candidate` 提交可追溯改写。Agent 负责提出算法和机器计划，不能将自己的解释作为验证回执。让 `hia_verify` 独立返回准入、行为、编码和精化状态。
4. 用 `hia_emit` 生成对象或最终交付物，重新验证实际字节，再由 `hia_evaluate` 在冻结工作负载上对照。只有需要的证明、成本及收益同时达标才允许采用。在线试验没有操作任何真实槽位。

[离线 Rust/Worker 回归](https://github.com/TrillionniumFoundation/hepta-runtime/blob/e8a14ab4177824005ae380c371920adf2b4c7f27/docs/HIA_OFFLINE_STDIO_CHECK.md)有 131 份匹配报告和 1,048 次拒绝。u8 固定样例对全部 256 个输入做 VM 和原生对照，共享库 17,816 → 13,720 字节。20% 阈值时采用后回滚，25% 时保留原版。阈值在观察大小后选择，用于检查决策分支。没有据此估算模型自主搜索的净收益。

**实际 Rust MCP 与 SSH 生命周期**　[独立 Linux 主机验收](../experiments/hia_remote_lifecycle/README.md)使用 8476a26 和 Runtime e8a14ab。私有 OpenSSH 回环中，v2 覆盖了包括 `hia_slot_status` 的 12 种工具。两次验收分别通过 14 项和 42 项，原始日志各有 81 和 350 条 HIA 响应。两组都验证了原操作、重启、回滚、租约存续及释放。原生槽位、安装冷 B3、自举对象、共享库和标量叶函数均有单独检查。两种显式自举执行模式的共享库大小都保持 13,168 字节。这里没有修改原先在线服务的版本或能力。

[新一轮 Provider 离线验收](https://github.com/TrillionniumFoundation/hepta-runtime/blob/0ee6f53bf529442cde47f74f83c714ec0ddc2673/docs/HIA_OFFLINE_STDIO_CHECK.md)包含 237 份实际报告和 1,896 个无效对照。消费 `hia_read` 的原始 Core，在本地构建并复核专用对象和最终镜像，重放 5 个 SMT 查询。该路径尚未将专用发射器纳入普通 Worker 的部署策略。

## 4. 形式化验证的能力边界

把验收命题写成「在指定 Core、目标 ABI、机器与环境假设下，具有给定摘要的实际字节满足属性 P」。这样可以对返回值、栈、分支和异常路径分别证明可检查的性质。无法从中推出所有程序绝对安全，或者整门语言在所有安全维度上超过 Rust。与 Rust 比较时需要列明是安全子集、unsafe、外部调用、运行时、机器码精化还是具体功能正确性。

- [跨架构 Lean 证明](../experiments/hia_pair_select8/arm64/ProofScope.md)把 12 组算子的输入扩到任意寄存器取值，证明所建模的指令执行至 RET 入口时结果一致。它依赖指令模型和字节绑定。
- [静态整文件证明](../experiments/hia_pair_select8/STATIC_PROOF.md)覆盖 192 个 x86-64 程序，分 24 组。每组检查输入域可满足，并要求六个反例搜索均不可满足。168 次查询中有 42 个不同输入。包括栈上返回地址、调用位置、参数、完整返回值和 Linux 退出请求。加载、系统调用与求解器正确性仍为假设。
- [在线实测](../experiments/hia_pair_select8/live_mcp/observation.json)中，基线 `select(x != y, x, y)` 与直接返回 x 数学等价。现有检查器保留了返回变量名，结构比较先返回 unknown。保留原返回变量名、计算 `bit.or(x,x)` 的独立对照经 Z3 4.15.4 证明。该回执不能转给直接返回版本。三个对象的编码检查均通过，独立原生精化均为 unsupported。
- [后续检查器修复](../experiments/hia_pair_select8/return_positions/README.md)让 v8/v9 纯标量返回值按位置证明，直接返回已获独立 UNSAT 结果。每版 196 对与 22 项额外控制通过，另有 49 项仓库既有测试通过。在线安装的原结论保留。检查器和 Worker 身份已经改变，先前 e34644b 冷证据不适用于新源码。
- [隔离 Worker](../experiments/hia_pair_select8/return_positions/worker.json) 实际清单与 516 项预期相符。两轮各启动 27 个逐请求进程，直接返回 x 得到 proved，返回 y 得到 refuted。少行为等价回执时评估被拒绝。使用完整证明时 8 组输入共 32 个结果正确，两个共享库同为 13,720 字节，故无采用。仍需对接相同版本的 Rust Provider。
- [有界程序形状的独立检查](../experiments/hia_pair_select8/order_classes/README.md)先限制为完整匹配的纯 u32 模板，再按小于、等于、大于划分所有输入。14 个程序共有 50 组等价有序对与 146 组可重放反例。覆盖前述直接返回对，但没有扩张在线授权。

仍需逐项处理并发、未建模的外部调用、数据依赖时序、设备副作用、资源上限、加载器与硬件。原生机器码也要复核。只验证源程序无法排除降低、重定位或装载出错。任何未证明的强制属性都应阻止相应级别的发布。

**有限域证明更正**　旧实现从单返回值原生接口选择入口，可能遗漏 Core 允许的多返回值函数。实测 v8/v9 对两个公开函数只枚举其中一个就错误发证，消费端也接受了旧回执。请用[修复版 8476a26](https://github.com/TrillionniumFoundation/Hepta/commit/8476a26e6890ff57d5525af0154adc89d94c57b6)重新验证涉及多个入口或 unit 参数的旧有限域证明。修复版从 Core 读取全部入口，逐项核数。结构验算中的抽象调用结果或不可达循环状态不能单独构成真实反例，v8/v9 纯标量需要 VM 复现才能报告 refuted。新版本已通过[独立冷构建](../experiments/hia_pair_select8/generation_replay/cold-fixed.json)与[隔离 Worker 重放](../experiments/hia_pair_select8/return_positions/worker-coverage.json)。

## 5. 全局优化与真实性能

**没有全面超越 Rust 或 C++ 的证据。** 当前计划描述可表达受限的块布局、寄存器映射、立即数编码及部分无分支选择。在线选择的规范路径报告自动优化关闭。完整的全程序搜索还需要调用图、别名与效果、数据布局、向量化、特定处理器成本模型和真实工作负载反馈。随着目标变化，最合适的机器码也可能变化。

**计时更正**　旧版计时器在种子切换时关闭文件描述符，动态加载器可能按同名路径复用先前的库。独立负例已经重现并拦截这一情况。旧结果在 34f246f 撤回，下表全部来自新的 v3 重跑。每进程保留 27 个不同的文件及全部库句柄，计时前后按符号、映射权限、设备号、inode、偏移和完整代码段核对。15 批共 840 次交叉替换全部被拒绝。

以下只比较同一个 u32 条件选择函数。三个在线对象在第二台 Linux x86-64 主机上与两个 HIA 专用对象、三种编译器输出按同一 GNU ld 选项重新链接。单核固定亲和性，五个进程，每个进程三个输入种子、每个种子 24 轮平衡顺序。报告进程中位数的中位数。时间包含间接调用、读数组和累加开销。[测量方法与全部原始记录](../experiments/hia_pair_select8/live_mcp/README.md)可独立复算。

| 路径 | .text 字节 | ns/次 | 进程中位数范围 |
| --- | ---: | ---: | ---: |
| 在线 HIA 基线 | 267 | 2.66983 | 2.39641–4.02942 |
| 在线 HIA 直接返回 | 180 | 2.40631 | 2.20017–3.50390 |
| 在线 HIA 同名对照 | 212 | 2.41430 | 2.19728–3.58412 |
| HIA 专用比较选择 | 8 | 1.30188 | 1.19790–1.55561 |
| HIA 专用参数返回 | 3 | 1.31421 | 1.20087–1.55650 |
| G++ 15.2 | 7 | 1.33126 | 1.19801–1.55849 |
| Clang++ 21.1.8 | 3 | 1.31011 | 1.20187–1.55693 |
| Rust 1.100.0 | 3 | 1.33854 | 1.19577–1.55602 |

最短 HIA 路径与 Rust、Clang 的指令字节相同。G++ 保留了发行版默认的 ENDBR64。重复测量区间重叠，微小名次差异不支持普遍速度结论。三份在线对象大小分别为 1,048、960、992 字节。服务生成的三个共享库均为 13,720 字节，故两次在线决策均为 unchanged。这是为何必须先明确优化目标，再比较收益。

### 仓库源码的词法负载

[实测基线](../experiments/hia_token_corpus/README.md)固定 8476a26 全部 411 个 HIA 源文件。四种实现逐文件结果一致。409 份可计时文件共 50,108,838 字节，计 16,664,569 个 token。另两份 v2 输入在自举词法阶段拒绝了 `block …(*)`，已单独留档。6 个新进程各跑 6 种顺序。36 组中，原 HIA 的耗时全部更长。配对比值中位数是 Rust 的 12.47 倍、G++ 的 16.71 倍。局部的三字节返回指令不能预示解析工作负载的性能。比较只覆盖计数，没有包含语义检查或完整编译。

[上下文优化复验](../experiments/hia_token_optimized/README.md)把原实现、两份 HIA 改写及显式机器计划放在同一二进制内比较。重新实测原实现 1,050.55 毫秒，最佳 HIA 候选 242.50 毫秒，配对提速 4.36 倍。其配对耗时仍为 Rust 的 2.81 倍、G++ 的 3.64 倍。另做了 86,374 个控制输入与 6 个 ABI 边界，23 个局部 Core 块共 171 项公式检查。这些结果适用于固定的原始词法规则与同一组输入，没有整程序等价或独立语料的保证。

[第三轮实验](../experiments/hia_token_followup/README.md)加入新的算术程序和 JSON 字节，分别测量 HIA 源码与寄存器分配的贡献。相对上一轮字循环，三类输入上分别提速 1.075、2.405 和 1.496 倍。仅调整寄存器的收益在 0.4% 至 1.9% 之间。新版本在原仓语料上的耗时仍是 Rust 的 2.710 倍、G++ 的 3.637 倍。在新算术输入上最接近 Rust，耗时比为 1.032。29 个局部块的 224 项条件完成复核，不能推及整个词法器。

### 真实语料与同策略对照

[只读缓冲区寄存器方案](../experiments/hia_read_leaf/README.md)和[两个连续字的方案](../experiments/hia_read_leaf_next/README.md)把词法器从逐字节改写推进到每次处理 16 字节。后一版在快速循环的回边路径有 96 条指令和零个栈操作数，函数预留栈从 1,392 增至 2,464 字节。两组共检查 1,198 份输入，计时子集见下表。每个进程使用六个平衡区组，总共六个进程。比值按区组和进程配对后汇总，不能直接相除表内跨进程时间。

| 输入 | 计时文件与字节 | HIA 每遍中位时间 | HIA / Rust SSE2 耗时 | HIA / C++ SSE2 耗时 |
| --- | ---: | ---: | ---: | ---: |
| Hepta | 411 / 50,109,325 | 36.486 ms | 1.0321 | 1.0480 |
| Runtime | 239 / 34,398,623 | 20.260 ms | 1.0020 | 1.0039 |

对照组采用相同宽度的策略后，两组配对耗时中位数都略高于 Rust、C++。Runtime 语料已经用于多轮比较，不能当作新盲测。对数据布局、编译全流程和应用吞吐没有相同证据。优化搜索由 Agent 提案，建议严格分开探索语料、冻结后的未见语料、语义准入、独立计时与生产采用。记录失败的方案和模型、验证、重编译成本。即使候选略快，节省的运行时间不足以覆盖这些成本时仍应保留基线。

### 后续实测和反例

| 路径 | 结果 | 能说明什么 |
| --- | --- | --- |
| [x86-64 新版循环](../experiments/hia_read_leaf_tuned/README.md) | 快路径从 96 条指令缩至 73 条，Hepta 输入的 HIA 与 Rust、C++ 耗时比分别为 0.9507、0.9589。生成成本增加约 12.63%。 | 固定输入上的局部优化有效。 |
| [108 份新程序](../experiments/hia_read_leaf_holdout/README.md) | 2,592 个测量值中按组汇总，慢约 6% 至 28%。 | 原有语料上的改进不能直接迁移到短输入。 |
| [长度分流](../experiments/hia_read_leaf_length/README.md) | 29 份留出程序上比旧 HIA 快约 23.5%，仍慢于同策略的 Rust 和 C++ 约 5.07% 和 2.95%。 | Agent 改写有收益，强对照也能采用同一策略。 |
| [手机计数](../experiments/hia_read_arm_table/README.md) | 同一张表、同宽 NEON，两轮 HIA 约 35 毫秒，C++ 约 42.6，Rust 对照约 43.6。 | 仅计 token 数量。 |
| [手机完整词法](../experiments/hia_lex_arm/README.md) | 411 份文件输出全部 16,664,705 条记录，HIA 106.00/106.03 毫秒，C++ 115.55/115.65，Rust 对照 121.57/122.20。 | 49 个大文件触发重试，分块及位置修正计入时间。 |
| [另 74 份源码](../experiments/hia_lex_arm_new/README.md) | 399,563 条记录，HIA 3.196/3.211 毫秒，C++ 3.344/3.342，Rust 对照 3.591/3.587。 | 全部是新增且内容不同的文件。短输入上领先幅度缩小，72 个预热块中 1 个慢于 C++。 |

手机项目共用一台 USB 连接的 API 36 ARM64 设备。上述手机 Rust 对照使用 Rust 前端和 LLVM IR 适配，未测原生 Android rustc 工具链。计时不含部署和解压。对编译器整体吞吐、能耗、其他芯片和真实应用仍缺证据。

## 6. 跨平台与局域网

| 目标 | 本轮证据 | 尚待验收 |
| --- | --- | --- |
| Linux x86-64 | 直接对象、共享库、静态程序、原生前端、安装和私有 SSH 生命周期。 | 更多语言特性、通用链接、整套工具自举与跨机生产配置。 |
| Linux AArch64 | [HIA 静态写出器](../experiments/hia_pair_select8/arm64/LINUX256.md)生成 192 个不同的 256 字节 ELF，Clang 交叉核对，QEMU 两轮。 | 通用 Linux ARM 实机、通用链接和服务恢复。 |
| macOS ARM64 | [真机](../experiments/hia_pair_select8/arm64/APPLE_HARDWARE.md)系统链接器重链 12 份固定对象，两轮各 789,504 次调用。另有[SSH 原件同一性](../experiments/hia_remote_lifecycle/target_identity/README.md)。 | 更多处理器、调用与资源 ABI、服务升级与撤回。 |
| Android ARM64 与 x86-64 | [选择器和 JNI](../experiments/hia_pair_select8/arm64/android/README.md)含双架构临时程序和 ARM64 的 ART/JNI。另有[同批 M3 文件](../experiments/hia_pair_select8/generation_replay/android/README.md)，两个目标各 192 个静态文件，各跑两轮共 768 次进程退出。ARM64 为 USB 连接的 API 36 设备，未证实 API 37 的 x86-64 目标为实体手机。 | 应用签名安装、权限、后台限制、断网、升级和撤回。没有安装 APK。 |
| iOS ARM64 | [设备和模拟器 SDK](../experiments/hia_pair_select8/arm64/ios_acceptance/README.md)各检查 13 个链接后函数体，分别得到 40 组相等与 104 组带见证的不等。 | 缺可用模拟器运行时和 iPhone 运行验收。产物未签名。 |
| Windows 与其他架构 | 原审计收录历史分支。 | 同版本 ABI、目标文件、装载、真机运行与回归。 |

一份便携源可以为各目标生成不同二进制。局域网可达、认证远程调用、同一源码的原生执行和签名应用互相独立。可用客户端查询目标能力，由已授权节点执行受限工作，或者按平台分发经过签名的预构建程序。本轮没有证明局域网内任意设备均兼容。

## 7. 语法取舍和研发顺序

保留规范 v1、面向作者的 v2 和独立版本化的 Core。优先改善实际暴露的格式、能力查询、示例、源位置和自动修复建议。[有序字节写入实验](../experiments/hia_store8_authoring/README.md)在三个编码器上将普通 v2 的 9,513 字节缩至 7,311 字节，52 次写入顺序和规范 Core 一致。保留部分写入后陷阱的语义。该写法仍为实验，不宜在缺少诊断与原生解析验收前直接替换公共语法。

[v2 词法兼容性复验](../experiments/hia_token_corpus/results/star.json)保持原有 v1 解析和类型边界，在自举字节词法器中新增星号标点 170。固定输入 411 份全部可计数，另两份分别为 64 和 72 个 token，原来 409 份结果不变。26 项字节接口和组件测试通过，包含短缓冲区和非法后缀不能产生部分输出。三个原生测试入口使用了已失效的 `shared` 名称，已改为加载器现有的 `seed-shared`。不提供开发编译器覆盖时，汇编、v2、Core 和渲染相关的 58 项测试全部通过。本次变更没有使有限常量编译器具备通用解析能力。

[HIA 原生展开与解析复核](../experiments/hia_store8_authoring/native/README.md)覆盖 37 份正例、49 份拒绝和 3 个语义负例。三个真实编码器展开后 52 个写入保持原顺序和规范 Core。推荐先在作者工具中显式启用 `@store8`，输出可审查的 v2 和源位置。保留旧语法、稳定诊断码与规范化结果，待两套解析器的错误范围、资源上限和受支持目标都一致，再决定公开语法版本。

| 优先级 | 工作与当前状态 | 下一道可独立复核的条件 |
| --- | --- | --- |
| P0 | 直接机器码已存在，部分子集已做翻译验证。 | 将实际发射字节的检查扩到循环、跨函数调用、内存、陷阱和平台 ABI，拒绝未证明的发布主张。 |
| P0 | 固定 Core 三轮冷启动、M0 到 M3 与原生 Core、JSON 安装已在受测版本通过。 | 新增生产代码后对新提交重新冷启动、检查改源收敛和三处中断恢复，避免借用旧回执。 |
| P0 | Rust MCP 到 SSH Worker 私有生命周期已通过。 | 保留缺失启动确认的失败记录和终态，再从同一已部署配置重复跨主机传输、中断、重试、状态查询和回滚，区分现网与隔离目录。 |
| P0 | 专用发射器已接显式打包与 Worker 复核，普通发布仍受限。 | 把专用构建、装载前后的可执行区和执行所有者绑定到同一采用策略，并核对跨请求、重启和失效拒绝。 |
| P0 | 限定六组件和两代打包器已经重建。 | 让组合编译器直接重发所有辅助工具，减少对宿主进程传输的依赖。扩大可修改源码、诊断、对象格式与自举覆盖，独立核对种子和下一代行为。 |
| P1 | 手机完整词法在两批真实源码上领先，x86-64 有落后结果。 | 冻结未用过的语料，加入端到端解析、编译、调用和访存。记录时延、吞吐、能耗、栈和优化总成本。 |
| P1 | Android、macOS 有实际执行，iOS 有未签名构建。 | 获得可用运行目标，逐平台验证签名、安装、实际输入、断网恢复和撤回。 |

各行的通过范围以链接中的提交和证据为准。研究分支未合并到主线，未开启生产策略或向用户设备发布。
