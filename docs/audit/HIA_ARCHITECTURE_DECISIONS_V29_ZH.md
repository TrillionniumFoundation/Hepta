# HIA 续审与实际修复验收（V29）

快照：**2026-12-13T19:39:05Z**。本页接续 [V28 架构审计](HIA_ARCHITECTURE_DECISIONS_V28_ZH.md)，保留其历史冻结时间，不改写旧失败。下面的运行结果分别绑定自己的源码、解释器、目标和方法。

**新增实测结论：Runtime 21df 的五项 Rust 编译检查全部通过；Hepta 8db 经本地重新生成后，12 个相关 Source 测试全部通过，包括此前两个 2000000 步预算失败用例。整套产品、全部 Native、真实 MCP 安装配对及所有设备的目标仍未闭合。**

## 一、这轮实际改了什么

| 改动 | 目的与边界 | 当前结果 |
| --- | --- | --- |
| JSON preflight 固定八字节 get/put 展开 | 保持小端、完整 u64、原返回值、越界及部分写入语义；不提高原 VM 步数上限 | 本地两轮共 54 条生成命令成功；原两个 2M 失败方法现在通过 |
| 七处安装复制夹具补 SCALAR_LEAF_BUILD_FILES | 补齐当前明确资源角色；没有取消原 13 类角色要求或原负例 | 已进入 8db；三方法的定向复验正在准备，其中一个方法在原 dbeb 运行中产生七条失败子例记录 |
| 两处 ARM64 composition 目录输入摘要更新 | 对齐 11 个工具各自的完整 inputSchema，保留显式版本和所有输入身份要求 | 已进入 8db；须与上项一起实际复验 |
| 编译器 helper 工作区的 block.name→id、ret.args→values | 对齐真实 Core 格式；Source 回归保留三函数正例及错误字段拒绝 | 新 Source 测试已实际通过；四个原 Native 方法仍须 fresh cold 后执行 |
| Runtime Typed 结果判定移入 match guard | 修复 Clippy collapsible_match；保留三条件、顺序和原拒绝分支 | 格式、两组 check、两组 Clippy 全部实际通过 |

Hepta 作者源码是 [8db8023](https://github.com/TrillionniumFoundation/Hepta/commit/8db8023332d1ad4fc3b1af75aceadcd3afc71905)，唯一父 6e09099，完整树 e2a41f39647779a26fe9a32fb14b69111a8c5e43，共 3303 文件、87540591 字节。它含已审作者修改，但仓库中的派生文件仍须本次官方生成后发布。

Runtime 源码是 [21df9ec](https://github.com/TrillionniumFoundation/hepta-runtime/commit/21df9ece5d33ae2267cb434e9152b456469d463d)，唯一父 fee4c1b，完整树 3b6997a3245c131c225c65b838c0a9f8e7fcee99，共 5365 文件、163313363 字节。实际 main 388d668 到该提交是 ahead 4、behind 0；尚未合入 main。8db 已作为 c604 控制器的祖先在远端可达；Hepta 产品审阅分支仍指 dbeb，尚未接纳未更新的派生输出。Runtime 产品审阅分支现指 21df，独立控制器也已推远端。

文件数量仅用于固定读取范围。当前 Hepta 源图有 195 个 .hepta 文件，也有 Python、Rust、C、测试、日志和文档；这不是 HIA 重写完成率。

## 二、实际通过的检查

### 2.1 Runtime：五项编译检查

[原 run 49151107426](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49151107426)，job 151197955565，控制器 d20778e261c133fce5f7392ee0e6167ed4f65c8e，固定检出上述 21df 源码。原日志有唯一结果、终态和外层记录；结果原字节的摘要与终态匹配，外层退出 0，10 个实际步骤全部成功。

| 检查 | 原结果 |
| --- | --- |
| cargo fmt --all -- --check | EXIT_ZERO |
| cargo check --locked --all-targets --all-features | EXIT_ZERO |
| cargo check --locked --all-targets --no-default-features | EXIT_ZERO |
| cargo clippy --locked --all-targets --all-features -- -D warnings | EXIT_ZERO |
| cargo clippy --locked --all-targets --no-default-features -- -D warnings | EXIT_ZERO |

外层记录 391 秒；原 8400＋3 秒、150 分钟 job 上限保持。方法还要求源码、控制器和工具的后置身份匹配。旧 fee4c 的失败仍保留：当时前三项成功、clippy-all 返回 101、最后一项没有执行；新结果关闭的是该候选上的已观察编译阻断。

这是 **compile-only** 结果。Cargo 构建脚本和过程宏可能执行，但没有因此获得 Rust 单测、MCP 调用或部署资格。完整 summary、各命令原 JSON 和 artifact ZIP 正文尚未独立读取，不能声称这些正文已经验收。[原观察与读取深度](evidence/v29/runtime-compile-pass.json) · [完整原日志](evidence/v29/runtime-compile-original.log)

下一项 Rust 验收已定位为 71 个已有单测：provider 53、contract 16、两个 Router metadata/schema 测试。这里只记录已确定选择范围，未把待运行项写成通过。

### 2.2 Hepta：本地 12 个 Source 方法

实际环境是 Linux x86-64 主机上的 Python 3.14.4、jsonschema 4.19.2。使用新建隔离目录、venv 和固定源码；没有伪装 GHA、修改 3.14.10 守卫或覆盖现有部署。

实际观测：

- 首次 checkout 与 8db 的完整 3303 文件源图匹配。
- 27 条官方生成命令执行两轮，54 条均返回 0，两轮全部输出字节一致。
- 30 个指定派生路径中，22 个变化、8 个不变，没有新增或删除路径。
- 12 个原 Source 方法全部通过，0 error、0 failure、0 skip，9.565456118 秒；整个工作约 56.969 秒。
- 原任务终态 succeeded、exit 0，输出 complete/durable，完整 stdout 18108 字节，外层 stderr 0，无截断。中间两次 SSH 观察失败没有导致重启任务。

局部生成视图为 ec82086c8755c3485daa8ecf8198307e4e88acf1，共 3303 文件、87596262 字节。完整后 map 的 SHA256 为 a4d37865b549a33447d3df021ba647c15babf61dbb5ca08907201a7a72e6cf6e。该视图尚未发布成新的产品提交，且没有运输全部 30 个生成文件正文。

两个曾失败的方法分别是 scalar helper frontend 的 partial import 拒绝，以及 packet 的 independent VM full frame／partial import 拒绝。本次使用原 **2000000** 步限制及原断言通过，未使用先前的 4000000 步诊断。没有测量新的实际 tick 总数，因此先前的条件性 tick 估算仍不能当成测量值。

另外五个 helper Source 方法保留完整 u64 frame、效果签名、原编译器函数及 Core 字段检查；packet 的五个方法也全部实际执行。原 helper legacy VM 的 50000000 限制与这两个 2M 限制分别记录。

这项结果只属于上述本地环境和源图，不能自动改写官方 3.14.10/GitHub 的结果，更不是 cold、Native 或原 dbeb 完整 Source 运行的 643 个测试的通过。[完整脱敏回执](evidence/v29/hepta-local-source12.json) · [原 stdout](evidence/v29/hepta-local-source12.stdout) · [原 unittest stderr](evidence/v29/hepta-local-source12-tests.stderr)

## 三、必须保留的原失败和排队项

dbeb 原 Source 实际执行 643 个测试，692.568 秒，9 条 failure 记录、2 个 error。九条 failure 是同一个角色清单方法的七个子例，加两个目录摘要方法，不能称为九个不同方法。

dbeb 原 Native 在第 56 步“Native real compiler helper objects and declared-effect interfaces”失败。该组四方法中三个通过，一个在真实 compiler caller/callee 构建时遇到 E_HIA_FORMAT：block 必须恰好包含 id、ops、params、term。原日志只直接观察到 block.name 问题；ret.args 是另行静态发现的后续格式问题。已修源码不能替代四方法的真实后继 Native 结果。[原 Native 失败](evidence/v29/hepta-dbeb-native-failure.json)

dbeb 自身 Formal152 已成功，旧结果不被上述失败抹去，也不自动覆盖新源图。152 个通过、114 个抽象模型、有限 Linux native 及 ARM64 非执行检查仍按 V28 的精确范围解释。

| 路径 | 本快照的实际状态 |
| --- | --- |
| 新 8db 官方 metadata：49149800658 / 151193847243 | queued；尚无新的官方生成正文或结果 |
| 旧 6e metadata：49146032377 / 151181795260 | success；原 13 步通过、两轮生成、156 定义仅加载 |
| 同 run 的旧 6e publisher：151196852687 | queued；30 源正文和完整原 summary 尚待读回 |
| Host048 原 ZIP 目录读取：49152450532 / 151202221345 | queued；没有读取目录，也没有新增对象验收 |

旧 6e metadata 的原 owner 完成且清理通过，launcher 48.948783234 秒，保留原 180＋3 边界。恢复了 215 件原 inline 文件、205779 字节；完整 summary 133720 字节超过原单件 128KiB 界，因此等待独立 publisher 后完整读取。不能通过重序列化 JSON、截断或放宽原界代替原 summary。

这些独立控制器不会给 Source、Native、MCP、整套安全或跨平台能力授予资格。Host 目录任务固定读取旧 048 产物，目录检查本身也不解压成员或验证 payload CRC。

## 四、在线 MCP 为什么仍未验收

真实 hia_describe 返回 HIA_OBSERVATION_UNAVAILABLE。追踪的是原任务，后来状态显示一份 **2026-11-09** 的 exit 127 / ENOENT 记录；当前解释器文件已确认存在，所以“解释器现在缺失”不是本轮成立的结论。

较晚这份状态缺少 output_complete。当前 Runtime 的终态判定首先要求它等于 true，因此这里首先失败；output_durable 也缺失，但短路已发生。不能拿零字节 EOF 或 terminal_publication_confirmed=true 两个片段补成完整、持久的退出证明。

源码分析还确认：describe 的只读请求身份含完整 worker profile 的摘要。相同路径、相同 pins 的就地修复或同配置重启，仍复用同一身份；当前没有 caller 可用的 refresh/nonce/admin-profile 热重载接口。真正新部署要经正常配置与初始化加载实际新安装路径或 pins，然后形成新请求身份。

本轮没有确认认证／幂等实现错误，没有放宽认证，没有通过改变分页制造新尝试，也没有改写旧任务。源码版本 388d／21df 的相关逻辑相同，但尚未把 live 服务绑定到其中之一。恢复路径是实际新安装配对及合法部署身份，不是把旧 incomplete receipt 改成成功。[源码与身份分析](evidence/v29/runtime-live-discovery-analysis.json)

## 五、语言、优化、安全与设备的结论

### 5.1 HIA 是独立语言，但完整自持有尚未完成

HIA 有独立的类型、整数语义、控制流、资源约束和直接机器码路径。准确的定位是面向 agent 的类型化抽象汇编。Python/Rust 编写了部分实现，并不否定语言独立性；但这也不等于整个后端、作者工具、worker、MCP 服务已由 HIA 自己实现。

有限 Linux x64 原生入口的六条命令，以及 B1=B2=B3 的有限固定点，已经有原证据。整套自举仍须覆盖缺失的 Core／模块／ABI、规范作者源、安装与恢复；不能以 .hepta 文件数或单个固定点替代。具体范围及原证据见 [V28 第二节](HIA_ARCHITECTURE_DECISIONS_V28_ZH.md)。

### 5.2 agent 可以负责优化决策，确定性翻译仍需要保留

新 agent 应经 MCP 的 describe、定义、示例、目标 profile 与约束了解语言，再形成候选、验证、生成、测量和有条件采用。当前已有 11 工具接口；当前待关闭的是实际同源 worker/backend/runtime 配对。

即使 agent 决定指令选择、布局和资源安排，最终仍需确定地完成降级、寄存器／栈安排、ABI、目标文件及装载。已有 MachinePlan 能检查某些显式计划；它不是“已经拥有全程序最优寄存器分配器”的证据。不能把外部编译器黑盒换成不验收的 agent 黑盒。

NDU 可以管理搜索次序、候选预算和停止条件。此前 64 个选择器案例没有真实模型调用，不能证明 agent 宏观优化的净收益。下一次评测须把模型、工具、生成、验证、测量成本都计入，并将这些成本与部署后真实节省相比较。

### 5.3 形式化可以加强具体保证，不能许诺绝对安全

每个保证必须绑定源码与实际执行字节、性质、ISA/ABI、外部调用假设和可信计算基。证明 Core 性质，不自动证明降级、寄存器分配、机器码、装载器或操作系统；内容摘要只提供身份绑定，不提供语义等价证明。

对明确的内存、效果、协议或功能性质，HIA 可以追求比单独使用 Rust 类型系统更强的证明。但当前没有整个实现的精化证明，也不能声称已全面超越 Rust。公平比较还应允许 Rust 使用形式化工具。详细边界及 Lean／SMT 原证据仍见 V28。

### 5.4 全局优化和性能要靠实际比较

能做全局搜索不意味着得到全局最优。Agent 提出的 plan 仍须验证，并在相同算法、输入、CPU、目标特性、构建选项和测量条件下与优化后的 Rust/C++ 比较。现有几个 kernel 有胜有负，不能推出普遍更快。两份完全相同的机器码也不存在语言带来的固有速度差。

### 5.5 一套可移植源码，必须分别形成各平台产物

CPU ISA、ABI、操作系统及服务接口决定交付边界。Linux x86-64、macOS ARM64、Android ARM64 需要各自对象格式和接口；Android 还要明确 Bionic、应用沙箱、JNI／进程启动等边界。CPU 后端不自动提供 GPU/NPU kernel 或驱动适配。

本轮实际硬件读取获得 Linux x86-64 的 AI MAX、desktop、pocket4，以及 ARM64 的 mac/main。mac/main 两别名报告相同主机名与 Apple M5，不能把别名数当设备数。ROG 与 x230 的本轮硬件快照读取失败；这不是“不支持这些机器”的证明。

手机清点请求未取得可认证的设备数据，device count／ABI 仍未知；不能写成零设备、成功连接或手机执行通过。[手机探针边界](evidence/v29/android-observation.json) 这些主机和硬件观察均不是新 HIA 机器码的设备执行资格。

## 六、接下来的实际验收顺序

1. **完成修复源码的实际执行。** 先对本地同一生成视图复验三个原失败 Source 方法，执行 fresh cold 原 11 项检查及原四个 helper Native 方法。保留 180＋3、20 秒编译、2 秒 full-u64 子进程等原边界，遇到新失败就保留并修复。
2. **发布完整官方生成源码。** 新 8db metadata／publisher 完成后，读取全部 30 源正文和完整原 summary，重建整树，再提交并推送产品源码；随后运行该源码自己的完整 Source、Formal、Native 门。
3. **关闭 Runtime 功能和配对验收。** 运行已确定的 71 个已有 Rust 单测及必要的 Python integration 来源检查，然后完成同源安装、真实 MCP 的 discover／candidate／verify／emit、拒绝、重启及原任务观察。
4. **推进真正的 HIA 自持有。** 为每个仍由 Python/Rust 持有的必要职责列出等价接口、替代 HIA 实现和 fresh-stage 验收，逐项替换。旧实现只有在替代入口和恢复链均被实际验收后才能移除。
5. **逐目标完成平台验收。** 先核原平台对象及生产回执，再对新源码分别执行 Linux、Mac、Android 的实际装载、oracle、ABI 与清理检查。失败的主机观察和未知手机状态不能用历史 campaign 填补。
6. **补完证明和性能闭环。** 优先证明最终机器字节与已验证语义之间的关系，再用有真实模型调用的 NDU 预算实验和严格对照基准评价优化净收益。

本页是持续工作中的可审阅增量，不是全目标完成声明；没有把等待任务包装成已通过，也没有建立每小时续研自动任务。完整架构论证、既有 MachinePlan 能力、历史基准和证明范围保留在 V28。
