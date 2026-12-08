# Exact F：原 formal 工作流的完整执行与独立读核

## 结论与精确身份

**原 formal 验证域通过。** 本次绑定已发布 Hepta 提交 `e7b6c509119027c7d52e5535572a7960104dd9ae`，树 `df55170832314540cc111454fdc7a3efc2bee802`，唯一父提交 `ad8605ddc82c1737cb5e50345b03552411056ad0`。这是一次在配置 operator 主机 `ai395` 上真实执行的原验证工作流；它不是 GitHub Actions run。

原 15 分钟总预算保持为 **900 秒**，实际总耗时 **218.88991682697088 秒**，包括完整源码初始捕获、七个执行阶段、子进程收束以及最终源码封口。权威任务 `1a255d69e65-e37d-1c71e` 已终态 `succeeded`，退出码 0，无 timeout，日志完整并持久化。请求摘要为 `28703570eb365d8416a51d866a08412f0d3239ee08c7416708f0afeff1c5b03d`。

本次总计 **100 个唯一 unittest 方法，100 通过，0 skip、0 failure、0 error、0 expected failure、0 unexpected success**。另外执行了原五个 owner CLI、一次新的原生 cold replay，以及用此次 cold 编译器生成的 decoder/CNF helpers。各类计数属于不同域，不合并成一个夸大的“总测试数”。

**此项通过没有覆盖另一项已失败的 current-caller 工作流。** 后者仍是独立 blocker，不能以 formal 的绿色结果替代。当前摘要只审阅 formal 的实际输出；其他工作流的失败在总审计报告中保留。

## 工作流及环境适配

来源是精确 F 的 `.github/workflows/hia-formal.yml`，4542 字节，SHA256 `e406274bec5b869f0fd17ab0e008eb9e1697e1e5e35f9d442a845d0b575b7439`，Git blob `004b9e48954a828868c46359715eebf6c7446f38`。验证阶段 1–6 的原脚本逐字保留；原完整计划和已执行计划均留存。

安装前置步骤做了明确的 operator 适配：

- **没有执行 `sudo apt-get update` 或 `sudo apt-get install`。** 对已存在的 binutils、strace、zstd 做了可用性和身份检查。
- 保留原固定版本 pip 安装命令，在现有隔离环境中以离线方式满足依赖：Python 实际版本 **3.14.4**，原工作流版本要求 **3.14**；setuptools 78.1.1、wheel 0.46.3、z3-solver 4.15.4.0、jsonschema 4.26.0。
- 使用原 installer 已支持的 `--archive` 接口，在本次私有输出目录实际安装 Lean 4.19.0。官方归档 **343842845 字节**，SHA256 `6fe3ce97a58f44e2b3567d455b994eacec5bfe9ae7774f2a573444480ba813fe`；安装清单 **809 个文件**，Lean 二进制 SHA256 `92c3d35b5bfaa5e0fea413a775d504cf46cd95e1345df61c2274f76779e7e023`。
- GitHub run ID 和 run attempt 均为 null；原始 h launch JSON 作为原字符串保存，未将 operator job 冒充 GitHub run。

因此，本结论是“原完整 formal 验证域在明示前置适配下执行通过”，不声称原 GitHub apt 安装步骤也实际运行。

## 测试分母

| 原模块 | 实际唯一方法 | 通过 | skip / error / failure |
|---|---:|---:|---:|
| `tests.test_hia_scalar_proof_identity` | 6 | 6 | 0 |
| `tests.test_hia_formal_inventory` | 7 | 7 | 0 |
| `tests.test_hia_safe_core` | 32 | 32 | 0 |
| `tests.test_hia_safe_core_artifact` | 31 | 31 | 0 |
| `tests.test_hia_safe_core_snapshot` | 6 | 6 | 0 |
| `tests.test_hia_safe_core_loader_contract` | 3 | 3 | 0 |
| `tests.test_hia_safe_core_unsigned_casts` | 6 | 6 | 0 |
| `tests.test_hia_safe_core_cmovne` | 4 | 4 | 0 |
| `tests.test_hia_safe_core_loaded` | 5 | 5 | 0 |
| **合计** | **100** | **100** | **0** |

上述 100 个完整方法 ID 保存在配套 JSON。计数来自完整 stderr 逐条读取，核对了 `Ran 6` 与 `Ran 94`，没有以输出首块或截断文本替代完整日志。

scalar identity 六项包括正常正例、Core admission 源漂移、decoder/selection/inventory 注释漂移与组合证明来源不一致。原八模块 94 项保留了快照 FIFO/短读/文件增长控制、独立 consumer 与 producer 隔离、错误最终机器码反例、native helper 缺失拒绝、加载映射和私有 COW 修改等原有控制。这里列举范围用于说明分母，未用一个子集代替原门禁。

## 五个 owner CLI 的实际结果

| Owner | 实际范围 | 原负控与有限执行 |
|---|---|---|
| formal inventory | 7 个模型、114 条定理，逐一检查正例的公理依赖 | 1 项 capability kind 变异由 Lean 拒绝 |
| selected formal | 2 条定理；选定两参数 u32 直线程序的数学语义 | 2 项 Core 变异拒绝；可选 native 分支本次未执行 |
| register safety | 14 条定理；定义明确的寄存器读取、总执行、逻辑寄存器增长及指定 dead literal 重写 | 3 项变异拒绝；272 个 VM 对照的值全部一致 |
| initialization prefix | 16 条定理；数学内存上的连续初始化前缀 | 3 项错误起点、步长与提前退出声明拒绝 |
| safe-core loaded | 3 个实际装载案例，精确当前映射字节与 sealed file 字节在调用前后相同 | scalar_add 64 次、guarded_update 262 次、read_byte 65 次，共 391 次有限 native 调用 |

七个抽象模型是 `HiaSelectedCore`、`HiaRegisterSafety`、`HiaCapabilityRenaming`、`HiaCapabilityLifecycle`、`HiaCapabilityBorrow`、`HiaInitializationPrefix`、`HiaNduBudgetErasure`。所有正例均不含 `sorryAx`；报告中的允许公理并集是 `propext`、`Quot.sound`、`Classical.choice`。故意破坏的反例中出现证明失败或 `sorryAx` 不是通过的正例。

**114、2、14、16 有重叠，不能相加。** selected/register 的全 u32 输入结论针对被导入的独立数学语义；这些全输入定理也不能用 272 或 391 次有限执行来替代。

loaded owner 的三例都完成了各自声明 profile 内的验证。报告明确：`scalar_add`、`read_byte` 的假设涉及 native HIA word projection/CNF checker；`guarded_update` 仍说明其独立 Python 模型和 Z3 信任。三个案例的 32 项 checker 源文件身份按 `hepta/` 包相对路径全部匹配 F；另四项 native source/image 身份匹配本次新构建的 decoder/CNF manifest。

映射取证本身声明 `semantic_validation_performed=false` 和 `native_function_invoked=false`：它负责观测实际映射。语义验证与 391 次调用分别在同一 owner 的其他阶段完成，不能把映射取证对象单独说成完成语义证明或执行授权。

## 新鲜 cold 与原生 helpers

本次原始 `tools/replay_hia_native_cold.py` 实际重新运行，输出 `NATIVE_COLD_SELFHOST_REPLAY_PASS`。**60 个唯一阶段全部退出 0、封存完成、子进程收束完成，阶段节点全部保留；19 个 family 的 original/modified 两个 compiler 分支均通过。** 十四项 cold 检查均为 true，包括新 HOME/TMP、不继承目标或后继镜像、全部独立 reference 在 B0 前完成，以及无损阶段归档检查。

原内层预算仍是 **180 秒 + 3 秒 cleanup**；内层 qualification 实际 **85.035538742 秒**，cleanup **0.019614374 秒**，cold 报告整体 **98.901409407 秒**。整个“cold 加两个 helper 构建”工作流阶段实际 **173.2958950730972 秒**，这些计时层次不能混为同一个预算。

三个正常 generation 的 SHA256 都为 `0cd520f5960a879313d4f93c760b00db5ca73988d41b30b1cc4ee8c66014dad2`。它与此前 D 的编译器字节相同，并不表示复用了旧资格：本次运行和报告是在精确 F 上新产生的。cold、decoder build、CNF build 各自 **1911 项来源哈希**全部与本次完整 F 清单匹配。

两个 helper 均由此次 cold 的 compiler 重新生成，build report 直接绑定新 cold 报告 SHA256 `5a897dbd89b5714b553d1d3a97f2a2da6bf6eff6b7172f378b90d180cde8994d`，`fresh_native_exec=true`、禁止的 compiler 模块列表为空、未复用 successor process：

| Helper | 机器码字节数 | 镜像 SHA256 |
|---|---:|---|
| x64 decoder | 598123 | `a1ddb092f21bf50cdd91a1edb21db16f9a3b602d37091f3e96186422119db2a3` |
| CNF | 736246 | `c08b868f02f1a8d679c06942bb720815328eb7bf12f835c927f081712f7f984a` |

原 build 的 `production_activated=false`、`all_input_equivalence_proved=false` 和 `whole_stack_rewritten_in_hia=false` 保留，未将组件构建扩张为整个运行时已通过资格。

## 来源封口及进程归属

完整 **9323 文件、600118544 字节**的前后清单逐字相同，清单各 **2755565 字节**，SHA256 `dc842ccc5dda6797b504c3289f531d28e1390f6d52f57a7d342a5040333baf7d`。源码内容、mode、Git HEAD、tree、index 均保持不变。

每个阶段和最终结束都观察到内核 `ECHILD`；没有杀死仍存活的后代。cold 阶段收回了一个已经退出且退出码为 0 的 adopted child。封口基于独立 subreaper 所拥有的后代与有界 cleanup；不声称建立了对特权进程或 PID namespace 的隔离沙箱。

## 证明边界

`complete=true` 表示声明的 Safe Core profile 内义务完成。三个 loaded case 同时原样列出五项未证明、假设或未授予义务：

1. 完整 x86 硬件语义与独立 checker 的一致性。
2. 整个 HIA 语言的 refinement。
3. 外来指针的来源与存活，由同步调用者提供合格分配及栈。
4. 并发、信号、硬件故障、时序和侧信道。
5. 加载、运行、采用代码的授权；数学 receipt 本身不授予这些权限。

Lean kernel、标准库、host、已选 checker 和求解器仍是信任基础。抽象 borrow/capability 定理不等于所有实际 HIA 代码或所有设备的内存与并发安全证明。本次结果不能支持“绝对安全”“全面超越 Rust 安全性”或“编译器/ISA 已无任何可信黑盒”的断言，也不是跨平台或性能资格。

## 完整原始报告索引

下列路径以本次 formal 证据根为相对路径；原文件未修改。独立读核完整解析了 28 个 JSON 文件并核对完整测试 stderr，不把 64 KiB 首块当作完整报告。

| 报告 | 相对路径 | 字节数 | SHA256 |
|---|---|---:|---|
| 整体 formal 结果 | `campaign/RESULT.json` | 12680 | `0c63e9586df1966697aa704ce82bf9f53e98a88d1a1149036d05d76ba013bd79` |
| 完整执行计划 | `campaign/PLAN.json` | 6691 | `2bb1eb89f024b60ca160cff983dcb63135d335ad473b67602cb711f1d1fcf9cf` |
| inventory | `campaign/tmp/hia-formal-inventory/report.json` | 46120 | `fd25ccbcf233f9dce09016cd25950ee7da738460579096a4a6927e965482f882` |
| selected | `campaign/tmp/hia-selected_formal/qualification.json` | 5627 | `1e0ea40bd64d1b4739e3ab08f3023e197aaa0a050b6d8f3aada61d84b881eb34` |
| register | `campaign/tmp/hia-register_safety/qualification.json` | 69852 | `719e47424b7fd8730e2967d71c65c5d872eb4daf6dd821db82f8327e46b0cd90` |
| initialization | `campaign/tmp/hia-initialization_prefix/qualification.json` | 13002 | `be6f53aa025b8e2235a0a5758dc0d85d60adedee6b3d716c267496cc91bc029a` |
| actual loaded machine | `campaign/tmp/hia-safe-core-loaded/report.json` | 94918 | `3a55958df8f8074d54cf48f15c164cfc9be7de3603189d23436cc3efad35735a` |
| fresh native cold | `campaign/tmp/hia-formal-cold.json` | 263543 | `5a897dbd89b5714b553d1d3a97f2a2da6bf6eff6b7172f378b90d180cde8994d` |
| decoder build | `campaign/tmp/formal-native-decoder/build.json` | 248116 | `deadd672300ddd4c51adb0ea9bc271b9da5b3a50f632ddadafb98e223ac51ffb` |
| cnf build | `campaign/tmp/formal-native-cnf/build.json` | 248027 | `874e02a0e9d78657d526f90f0d11172f1919b5200b163d0f1fd93e9c37ade8d1` |

另有 `data-review-v1/FULL_REPORT_CHECKS.v3.json`（35068 字节，SHA256 `720a63ca11b9814d10038886346c644f648954941db26e0b7e561a0d8eae6a3f`）和 `data-review-v1/LOADED_IDENTITY_BINDING.json`（4861 字节，SHA256 `37e3113b54da6a6adad956d5505a524ceeccc1e8bee73c8c9d98b2468cb176c7`）。前者同时保留原身份字段的结构，后者明确其 32 个包相对源路径与 4 个 helper 身份的解释及全部匹配结果。
