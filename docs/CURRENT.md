# 当前 HIA 审计与持续实现

**整体仍为 OPEN。** HIA 已有独立语言语义、自有直接机器码路径、有限自举和实际 Agent 接口证据。本轮已使固定完整历史编译器输入通过原两秒执行门；完整语言后端自托管、全部宿主退役、全语言实现证明、普遍优于 Rust／C++、所有设备交付尚未成立。

完整判断、实现职责、历史失败与下一步计划见 [HIA 架构、机器码、自举与 Agent 接入审计](audit/HIA_ARCHITECTURE_DECISIONS_V38_ZH.md)，原件见 [证据索引](audit/evidence/v38/index.json)。

## 最新已发布结果

| 提交 | 实际结果及边界 |
|---|---|
| [Hepta 2f338f92](https://github.com/TrillionniumFoundation/Hepta/commit/2f338f92064e5b67f2d3b77f15ab4469ab4a67b1) | checked-data 请求内复用及正式 SUPPORT 已发布；3,394 文件／92,332,666 B，tree 9c9c34ea。专项 Source15 和 13 阶段通过；本提交自己的 Source961、Formal152、普通 Native 全部有成功原日志及独立复核。 |
| [Runtime c55baf08](https://github.com/TrillionniumFoundation/hepta-runtime/commit/c55baf083b249e72be402f553631cf936ef85004) | 以 f08 为唯一父，八个固定资格文件绑定实际 2f；CI81 的两个固定输入在原两秒界内实际通过。完整历史输入 466,227 B → 673,413 B；请求到退出 1.961436555 秒，余 38.563445 毫秒，清理／ECHILD 成立。范围仅为已记录的两输入、固定编译器及一次执行。 |
| [Hepta e3675e4e](https://github.com/TrillionniumFoundation/Hepta/commit/e3675e4e1ccec0ae3f62fc48c29591ec7affe21a) | CI82 实际 Lean 失败的最小修订已发布：三个文件、四个 hunk，只修改三个证明步骤及两份 fragment pin。14 项命题、固定 SSA／certificate、准备函数、全部预算与验收不变；CI83 已在此固定源码上通过正例及四个负例，范围见下。 |
| [Runtime f07fba87](https://github.com/TrillionniumFoundation/hepta-runtime/commit/f07fba875708bd3ce34a3e413c1ec8673be0864e) | 原 reflection 载体已实际执行 CI82；准备与固定 Lean 安装成功，正例 rc1、四负例未启动、kernel_checked=false。45 个完整选定正文及错误保留，这段旧失败继续保留；后继 CI83 的通过另列。 |
| [Runtime 80a404c0](https://github.com/TrillionniumFoundation/hepta-runtime/commit/80a404c0f6d35d37f384e5125c7423ab13de7923) | 以 059391 为唯一父，9,601 文件／404,072,351 B。Source40 的 40 唯一方法／0.812 秒全过，两轮正式来源投影相同，仅 REA ledger 三条源身份及汇总变化；229 资格行仍 OPEN、0 qualified，raw NOT_REVERIFIED。本提交自己的 Rust 尚在途；最新 main 合流源码 8cad 已发布待验证，固定配对 MCP 未完成。 |
| [Runtime f08b4459](https://github.com/TrillionniumFoundation/hepta-runtime/commit/f08b445998eb23c53b8ae6155ff2ab9d399dd772) | 自身 CI74 Rust 成功：nextest 2,790／2,745 次通过、共 2,792 唯一 (binary,id)，46／34 skip 分列。CI75 恢复的旧完整输入两秒超时继续成立，不能由新 c55 结果改写。 |
| [Runtime 18b95b70](https://github.com/TrillionniumFoundation/hepta-runtime/commit/18b95b708ade760f57eff4ead97bef813530969b) | CI83 固定 Lean 检查实际成功：正例 22 项、四负例各 23 项，14 项新固定 SSA 定理；64 完整选定正文／584,851 B。未执行目标机器码，不构成整个后端证明。 |
| [Hepta c505e854](https://github.com/TrillionniumFoundation/Hepta/commit/c505e8547f4049a052cf1e60757fc5aaf18c2f89) | 已发布 2f＋208 两父源码作者稿；3,401 文件／92,440,516 B，12 路径含七个原 ARM 文件。SUPPORT 明确 STALE，待固定源码官方生成和自身测试；common 配对仍 HOLD。 |

## 原两秒门已关闭的精确范围

CI81 保持原 2／20／180+3 秒限制、三次 Core 准入、125 个原函数、完整 wire 比对、同 fresh B3 的双 oracle 和三块各 1 MiB／合计 3 MiB 资源限制。Source12 的 12 项离线控制全过，随后两个实际 Native 入口各执行一次。

| 输入 | 输入／输出 | 请求到退出观察 | 原两秒余量 | 清理 |
|---|---|---:|---:|---|
| small-bytesum | 1,116 B／1,636 B | 1.545860669 s | 454.139331 ms | 6.125471 ms，ECHILD |
| 原 AFE full-selfhost | 466,227 B／673,413 B | 1.961436555 s | 38.563445 ms | 6.195149 ms，ECHILD |

Root 和独立 peer 全文核对 37 个小原件／95,430 B、57 个名称，原请求、owner、adapter stdout、parent 与最终结果一致；110 项独立字节／身份／结果检查通过。两 owner 均返回 0，parent 的产物 pin 与固定 oracle 相等，原输入与 canary 不变。[Root 复核](audit/evidence/v38/ci81-2f-owned-root-review.json)、[独立 peer](audit/evidence/v38/ci81-2f-owned-peer.json)、[小原件包](audit/evidence/v38/ci81-2f-owned-capsule.json)

这是完整请求计时，不是 native 函数 CPU 时间。完整输入的较短 child 计时 1.915594844 秒不能代替 1.961436555 秒的完整 owner 窗口。三个大 cold／compile／build 报告仅有 pin，原 binary、共享缓冲区及整个 ZIP 未在本轮独立读回。活跃 469,038 B 源与历史 466,227 B fixture 仍独立。单次通过不证明稳定延迟、全输入等价、通用 Agent 编译入口、全部安装／MCP、三代 v2 bootstrap 或整个宿主退役。

## 正式测试的计数和证明边界

2f 自身普通 Native 的 CI80 为 **66 组、1,630 次通过观察、1,507 个唯一方法 ID**，123 次重复观察没有重复计入覆盖率。cold 11/11、language 1,242/1,242、keyword 5,163 分列；它们不是同一组可相加的方法。Source15 中两个 CompositeExecutionTests 不在普通 Source961／Native 的实际 ID 集中，专项 Source15 自己已通过，不猜测其覆盖归属。[CI80 Root](audit/evidence/v38/ci80-2f-native-root-review.json)、[CI80 peer](audit/evidence/v38/ci80-2f-native-peer.json)

正式 Formal152 仍对应 **7 个 Lean 抽象模型、114 项既有定理**。首次 CI82 的正例 rc1、七项新增声明依赖 sorryAx、四负例未启动，历史保留。修订 e3675e4e 随后的 **CI83 已实际通过**：正例 22 项声明全过且无 sorryAx，四负例各 23 项，原 22 项依赖逐项相同，仅新增错误接受断言在 431:2 被拒绝。新增 14 项定理覆盖一个固定四操作程序，其中语义结论对任意两个 BitVec32 输入成立；旧 114 项未在 CI83 重跑。Root 的 52 项原件关联与独立同行的 70 项检查均通过。[Root](audit/evidence/v38/ci83-reflection-r2-root-review.json)、[独立 peer](audit/evidence/v38/ci83-reflection-r2-peer.json)、[旧失败](audit/evidence/v38/ci82-reflection-root-review.json)

新证明目标是固定四操作、两个 u32 参数的命名 SSA 到寄存器映射。CI83 全程 30.371110078 秒，64 份选定完整正文已核；正例观察到的基础公理只有 propext、Quot.sound。其余 89 个路径仅有 pin，完整工具链归档未独立重读；general_descendant_ECHILD 为 null。它还不涵盖通用 checker soundness、实际 Python exporter、最终 ISA 字节、链接／装载、FFI／OS／并发。

## 主线合流与 Agent 配对

已核的 Hepta main 基线为 167e21a8，Runtime main 为 [70ff5927](https://github.com/TrillionniumFoundation/hepta-runtime/commit/70ff5927b1605cef632ea5c15c2bd6847a2d4886)。对应 Runtime 两父合流源码现已发布 [8cad1765](https://github.com/TrillionniumFoundation/hepta-runtime/commit/8cad176519fa1a9ba9cfac8d799f6999fd985025)：9,758 文件／408,476,708 B，25 路径／125 hunks。Root 核全部变更正文、完整树和 ref，独立同行核过九个不同正文交点；原 Worker／C703／Typed、Resource／compiler、固定旧 owner 观察合同及 main server 均保留。自身格式化、正式来源投影和 Rust／MCP 尚未执行。[独立审阅](audit/evidence/v38/runtime-main70ff-merge-peer.json)、[发布核验](audit/evidence/v38/runtime-main70ff-merge-publication.json)

该 main 的实际 Hepta 208aaa 配对 catalog 为 330,970 B，2f／80a 为 522,325 B，不能混配；旧 208 也缺 installed resource workspace 测试。现在已发布 c505 源码合流，保留 2f 的实现与新 catalog，再纳入 208 的 ARM 静态函数工作。Root 核过全部 3,401 叶路径、11 文本路径／12 hunks 和原 binary；正式 SUPPORT 尚未生成、自身测试未运行，因此 common 继续 HOLD，逐字 catalog 相等门保持。[完整差异](audit/evidence/v38/hepta-common-source-merge-differences.json)、[源码发布](audit/evidence/v38/hepta-common-source-merge-publication.json)

Source40 仅绑定原 059391／80a：33 个逻辑原件、24 个完整唯一正文、7,872,917 B，经三个子阶段成功得到四份相同最终图。普通 mapping 检查返回 0；严格 parity 仍返回 3，229 资格行未增加，raw NOT_REVERIFIED。原 artifact ZIP 未独立验收。[Source40 Root](audit/evidence/v38/source40-complete-root-review.json)、[独立 peer](audit/evidence/v38/source40-independent-peer.json)

## 仍有效的历史失败与成本观察

d835 的旧小输入两秒超时、f08／f633 的旧完整输入两秒超时、7db／c660 的 cold180 失败分别保留。CI75 恢复旧捕获只有有限正文，13 份独立 owner/request/parent 等当时未输出；CI81 是新源码的新执行，不能补造旧原件。[CI75 范围](audit/evidence/v38/ci75-original-recovery-root-review.json)、[旧 cold 失败](audit/evidence/v38/ci64-c660-native-root-review.json)

首次 JSON 编码对照为 349.924866→340.134509 ms，但完整 child 1.156632007→1.182663235 s。这次旧观察没有证明净提速，不能与 CI81 的不同方法直接排成性能曲线。[完整成本复核](audit/evidence/v38/bounded-json-cost-r2-root-review.json)

## 正在关闭的阻塞

| 工作 | 当前事实与验收条件 |
|---|---|
| selected SSA 到机器语义的下一段 | e3675e4e 的 CI83 固定程序证明已通过；后续仍须连接一般 exporter、实际编码、链接及装载，而非扩大此次证明范围。 |
| Runtime 主线与旧 owner 合同 | 8cad 源码合流已推送，九交点独审完成；先实际 rustfmt，再正式生成来源文件，取得自身 Source／Rust，最后以逐字一致 catalog 配对 MCP。 |
| 完整后端闭环 | 逐一替代尚由 Python／Rust 承担的前端、类型／效果检查、ABI、机器编码、对象／链接、服务、安装和故障处理；固定输入成功不能代替全部职责的真实验收。 |
| Verifier 实现证明 | 从固定 SSA 子集逐段连接寄存器、实际编码、链接、装载与系统假设；保留 proof kernel 和运行环境的可信边界，不能承诺绝对安全。 |
| NDU 与性能 | 在相同语义、硬件、预算和保留任务上比较无 NDU／固定／贪心策略；包含搜索、证明、编译、测试成本，证明端到端净收益。 |
| 全设备能力 | Linux x86-64、macOS ARM64、Android ARM64、Windows 及手机 GPU／NPU 各自验收；历史 CPU 子集结果不等于全部 App／系统接口可用。 |

原日志台账为 **83 个不同作业、84 次请求**。CI71 仅有一次明确记录的重试，两次均 Transport closed、没有原日志正文；后续 capture 恢复没有改写这段历史。当前本地 executor 仍离线，旧本地 Source12 终态 UNKNOWN、本地 Source15 未启动；已执行结果来自各自明确的托管 CI。没有把尚未发生的连续 40 小时执行或全部 blocker 闭合写成完成。
