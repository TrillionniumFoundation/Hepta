# HIA 全仓架构审计与阻塞记录（2026-12-09）

## 结论与交付状态

HIA 已具备独立语言、直接机器码生成和有实际执行证据的有界原生自举。本轮在 ROG 上完成固定 7dffa867 来源的七阶段构造、完整 60 阶段 cold 及全部原始读回检查，随后 source-bootstrap 也通过。60 阶段包含 479,890 个 qualification nodes；原生内部用时 85.892540770 秒，保留原 180+3 秒预算。普通发行随后在 711.952494342 秒后退出 65，未触发超时；安装和安装后重建未开始。该失败正在定位，整套产品交付仍未通过。

“整门语言及整个产品完全自举”“全部平台完整交付”“任意程序绝对安全”“普遍快于 Rust/C++”“一套源码已经覆盖局域网全部设备”仍没有完整证据。具体语言范围、来源、目标、输入域、机器产物和安装链必须分别验收。

本轮修复了六类实际缺陷。主线 macro 安装身份修复已发布 [PR #1232](https://github.com/TrillionniumFoundation/Hepta/pull/1232)；通用 checked-word author、跨 Python 版本 AST 身份、开发模板后缀、实际源码包缺件及来源关系，以及独立复核新增的物理来源校验缺口，均已发布 [PR #1235](https://github.com/TrillionniumFoundation/Hepta/pull/1235)。后者当前远端 commit 为 843301d133e26a05b30f956afa8e4a2d432f9114，Git tree 46a4caf6aad6a84939c1f7abfd5d77f35786d832，与本地 9d9ec3a569ea9846f750c2812d31b453f3002f68 完全相同。两个 PR 均未合并；修复 PR 在实际安装测试完成前保持 draft。

第一版集成树 f7097344 已通过 46 项 package/current-caller/NDU 控制、完整 71 项 discovery source-successor 历史回归、11 项真实源码包与解包生成测试，以及原始全物理树 core-only 门禁。全树门禁检查 1,752 份 HIA 和 4,237 份 Python 源；检查前后候选均干净、tree 未变。原生 source contract 也通过，保持 1,910 项来源与 v96 契约不变。后续物理来源修复只改两个 Python 文件；当前 46a4caf6 树的原组加新负控共 53 项全部通过；实际 reference-wheel 安装测试遇到第二次环境中断，旧会话不能恢复，终态仍为 UNKNOWN。新的隔离目录已启动原始门禁，使用同一干净候选和原测试字节，结果另行记录。前一树的完整运行不默默转成后一树的新运行结果。

执行环境曾两次中断，现已恢复。旧本地 60-phase cold 的终态没有取回，且该次 /tmp 输出已丢失，仍记 UNKNOWN；新的 ROG 执行有独立 run 身份和真实终态，不覆盖旧记录。构造前在新私有目录逐个核对全部 1,919 项输入：1,911 项声明来源加八个 bootstrap assets。随后实际运行并取得 native 构造、完整 cold 和 source-bootstrap 的成功证据。报告保存原始 final-cold.json、完整 cold-admission 读回记录、构造和执行记录；完整 phase journals、archives 和二进制仍在远端原 run 目录，本报告不是整个原生 qualification bundle。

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

### 3.3 本轮较早本地构造及中断记录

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

ptrace 在当时的本地环境被拒绝，因此 syscall/exec trace 未取得，不能宣称原 trace harness 全过。该成功是 public entry 与完整 receipt/readback 的成功。

随后立即启动原 60-phase cold；最后观察为 35.531 秒时 reference phases 运行，已有两个 .hiaqar。环境离线后未取得退出码或 final-cold.json，状态 UNKNOWN。source-bootstrap、ordinary release、installation、installed rebuild 尚未启动，不能用七阶段构造替代它们。

另一次旧 main 的完整 cold 有确定失败：原 180+3 预算下 180.494 s timeout，完成 10/38 phases。B1=B2=B3 与 M2=M3 的局部固定点成立，但完整 cold 仍是 FAIL；它也不能代表最新 60-phase 分支的结果。

### 3.4 ROG 新 run：完整 60 阶段 cold 已通过

新 run 为 rog:/var/tmp/hia-audit-57ec64-native7d-run001，来源固定为 7dffa867f8fa6cea68ecc1eafb373196850c0468，tree 130667e9d57b92df699d141ce003bfbfa786fa96。已有缓存只用来减少传输，复制后逐个重算 Git blob 与 SHA-256；全部 1,919 个输入、完整 native source contract、bootstrap 八个 executable 和入口嵌入 pins 均核对成功。没有借用旧 run 的资格。

| 实际执行与读回 | 结果 |
|---|---|
| 新七阶段 hia-cold-build | PASS，exit 0；外部 56.472664175 s，原生 owner 40.158960929 s，cleanup 0.017662844 s |
| 构造完整 readback | 1,911 sources、51 installed members、7 stages、5,394 nodes；关键产物字节与本轮早先本地构造完全相同 |
| 构造真实 exec trace | 1 execve、987 execveat；声明的 native descendants only |
| 新 hia-cold 公共入口 | exit 0；外部 111.302363673 s；stdout 为完整 263,544 字节 final-cold.json |
| 完整 cold 原始读回 | PASS；60 phases、479,890 nodes、全部原 case counts、source/generation/observer、journals 和 lossless phase archives 检查 |
| cold 原生预算与内部时间 | 原 180 s + 3 s；85.892540770 s；未修改预算、case 数或断言 |
| cold 真实 exec trace | 1 execve、50,312 execveat；12,845,390 字节 trace |
| 之后的 source-bootstrap | PASS，exit 0；30.379650902 s、128 字节 receipt、九个产物完整读回 |
| ordinary release | FAIL：入口 exit 65，711.952494342 s，stdout/stderr 均零字节；原 1,800 秒预算未触发超时 |
| install / verify / installed rebuild | NOT_STARTED：原始 run 在发行非零退出时拒绝继续 |

原始 final-cold.json SHA-256 为 ca2b3ae374a0e46d5f43ba7f0cb25c5a60e0bb707b12c82ee26b256db1b33bca；完整 cold-admission.json 为 9f9c7bd87201ed4cc1051b3dc5a7405ddb09646b534706e16e0ed5df99ef51ab。新 B1/B2/B3 均为 646,696 字节、cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03；M2/M3 亦一致。固定点只是完整 cold 的其中一部分，不能代替该阶段全量检查。

读回与后续调用复用冻结的原 hia_native_cold_chain.py 中完整 run、cold 与 post 连续代码块，保留 4+31+38 个原断言。唯一 tail 适配是把原 bootstrap 参数路径替换为本次已核验的 bootstrap 路径，并检查逆变换后 AST 与原块完全一致；外部 observer 的输入负控已通过。本路线没有执行原脚本整个 main，也没有伪造其 preparation/report.json、build/qualification.json 和 export/qualification.json 三份记录。这三份缺项明确保留为 MISSING_NOT_EXECUTED_BY_THIS_ROUTE；因此这里证明的是当前公共 native 入口及完整原 cold/post 读回合同，不是宣称原整个 Python harness 已执行成功。

cold-admission 先单独 fsync 保存，后续发行失败不抹掉已经取得的 cold PASS。ordinary release 保持原 1,800 秒 native 预算及 cleanup 条件；实际运行 711.952494342 秒后入口退出 65，stdout/stderr 均零字节。外部 durable job 以 exit 1 保存原始断言失败，明确不是 timeout；失败根因尚在检查，不能从返回码单独推断是 OOM、来源拒绝或任何具体子阶段。whole_native_delivery_qualified、production_activated 与 whole_stack_rewritten_in_hia 仍为 false。当前固定 7d 原生域的成功，也不自动成为修复候选 46a4、默认 PEP517 wheel、已安装 Worker/MCP 或其他目标平台的成功。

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

### 4.1 HIA 工具族与整个 Runtime 原生替换是两个范围

固定 hepta-runtime@6723b086 的 hia/native/runtime_mcp_sources.json 和实际 public_nine_build.py 一致记录：原 136 条目录路由中，38 条已登记进当前原生源码图，98 条尚未登记；implemented_tools_is_source_registration_only 为 true。current_product_qualified、whole_runtime_replaced、production_activated 和 old_stack_removal_qualified 均保持 false。

因此，十一项 HIA 工具全部具备接口，不等于整个 Runtime 的原 136 条行为已迁移并验收。现有 native graph 有实质性的 HIA worker、目录、文件、服务和进程组件，但注册数量本身也不代表对应公开调用的完整语义、权限、取消、恢复、SSH 和并发门禁都通过。下一步 Runtime 工作需要按原路由与系统 owner 建逐项行为等价及公开入口验收，保留旧实现直到其替代品完成实际验收。

[当前原生 source binding](https://github.com/TrillionniumFoundation/hepta-runtime/blob/6723b0868ae3c8d0a684786b97cc38301e4274c0/hia/native/runtime_mcp_sources.json)、[实际构造器的路由声明](https://github.com/TrillionniumFoundation/hepta-runtime/blob/6723b0868ae3c8d0a684786b97cc38301e4274c0/hia/scripts/public_nine_build.py)、[当前原生 MCP 构造入口](https://github.com/TrillionniumFoundation/hepta-runtime/blob/6723b0868ae3c8d0a684786b97cc38301e4274c0/hia/scripts/hia_native_runtime_mcp_build.py)。

### 4.2 显式 Agent 优化仍有明确的验证边界

底层 machine_plan.py 提供 v1–v4 的有限选择：block/function 排列、r10/r11 scratch 对换、精确 immediate 编码、有限对齐、经生存期检查的标量寄存器分配与 branch/CMOV。v4 只在完整 leaf opcode 白名单内允许 r8/r9。它检查 Agent 的明确分配和选项，不做收益搜索，也不接受任意机器字节。实际工具允许哪个版本，仍以安装实例的 catalog/profile 为准。

现有 plan preservation 明确依赖 canonical lowering 和 encoder 正确；Safe Core 的独立最终机器码路径会拒绝带 machine_plan_sha256 的产物，要求另设证明范围。因此，“Agent 给出计划、规则检查通过”不能直接升级为“优化后任意最终机器码已独立证明”。完整架构可以让 Agent 搜索算法、布局、内联或向量化候选，但每种改写仍需对应的语义与最终产物证明，当前这些能力并非全部已经闭合。

[显式计划及条件性保证](https://github.com/TrillionniumFoundation/Hepta/blob/7dffa867f8fa6cea68ecc1eafb373196850c0468/hepta/hia_machine_plan.py)、[Safe Core 计划边界](https://github.com/TrillionniumFoundation/Hepta/blob/7dffa867f8fa6cea68ecc1eafb373196850c0468/hepta/hia_safe_core.py)。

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

### 6.1 现有证明必须按执行路径区分

当前实现包含机器指令/ELF 检查、位向量义务、subject/scope/solver input 身份，以及最终或实际 loaded RX 字节的绑定。最新分支包含 signed multiply/divide/remainder/shift 等扩展。下面几种范围并不相同，不能把其中一个的限制说成整个 verifier 的限制。

| 路径 | 当前明确范围 | 不能由其推出的结论 |
|---|---|---|
| supplied final ELF 的 Safe Core v1–v6，Linux x86-64 SysV | 一个 primitive function，16 blocks、64 operations、一个 borrowed range、六个 ABI 参数字；检查实际产物或 loaded bytes | 任意多函数、任意循环、完整语言都已证明 |
| native scalar Core / HIABVP01 | acyclic primitive Core；128 blocks、2,048 operations、32 parameters、16 returns；native word DAG/CNF 搜索与 SAT 反例 replay | Core 到最终 ISA、ABI/FFI/loader 的完整 refinement |
| native direct-call Core proof | 16 functions、32 blocks、512 operations、32 expansions、32 inputs、16 returns；原 1–10,000 ms 预算 | 任意递归、任意 call graph 或最终机器码证明 |
| 专用 SIMD final-machine loop profiles | sum_u8、all_zero_u8、copy_u8 的封闭 SSE2/AVX2/AVX-512 控制流；向量和 tail bounds、copy effects、SysV，以及对 u64 count 的归纳义务；copy 可有两个 borrowed ranges | 任意程序循环和任意向量指令均已覆盖 |

Safe Core 的 64-operation 限制在调用 native decoder 前仍由 _profile 执行；v6 增加有符号语义，并未取消该限制。另一方面，专用 SIMD 的实际循环归纳和 native call proof 确实存在，不能说 HIA 完全没有循环或多函数证明。

本轮固定 Lean 4.19.0，实际内核检查七个模型、114 个定理，并运行负向变异；另有 selected formal、register safety、initialization prefix qualifiers。最新语义与形式化库存测试 68 项通过；scope/loaded/input/solver custody 65 项中 59 通过、6 因指定 native decoder image 缺失而跳过。当前等级仍为 kernel_checked_abstract_models，不是整个实现的端到端 soundness。

### 6.2 仍信任求解器，缺少独立 UNSAT 证明证书检查

沿上述实际路径检查，尚未找到独立 LRAT/DRAT/Alethe 等 UNSAT 证明证书校验器。SAT 一侧有 word witness、clauses 和 Core VM replay；UNSAT 一侧消费 Z3 或 native HIA CNF solver 的判断。源码明确把 Core verifier、ELF binding、word projection 和 native CNF solver 列入可信假设。图、公式、模型、收据与 deadline 的 hash 和边界检查证明身份与过程条件，并不等于检查了 UNSAT 推导。

因此需要补的不是再增加几个“返回 unsat”的测试，而是分层完成以下义务：实际机器字节及 ISA/ABI 语义被正确解码；语义被正确投影成验证条件与 word/CNF 公式；求解器生成可独立检查的证书；小型检查内核的接受条件有机器证明；证明对象与实际加载对象保持绑定。独立证书只能直接证明对应公式，不会自动证明公式与机器程序等价。

[Safe Core 边界和可信假设](https://github.com/TrillionniumFoundation/Hepta/blob/7dffa867f8fa6cea68ecc1eafb373196850c0468/hepta/hia_safe_core.py)、[native scalar proof graph](https://github.com/TrillionniumFoundation/Hepta/blob/7dffa867f8fa6cea68ecc1eafb373196850c0468/docs/HIA_NATIVE_SCALAR_PROOF_GRAPH.md)、[native general CNF](https://github.com/TrillionniumFoundation/Hepta/blob/7dffa867f8fa6cea68ecc1eafb373196850c0468/docs/HIA_GENERAL_CNF_NATIVE.md)、[direct-call proof](https://github.com/TrillionniumFoundation/Hepta/blob/7dffa867f8fa6cea68ecc1eafb373196850c0468/docs/native-call-proof-owner.md)、[SIMD final-machine checker](https://github.com/TrillionniumFoundation/Hepta/blob/7dffa867f8fa6cea68ecc1eafb373196850c0468/hepta/hia_verified_simd_check.py)。

### 6.3 “绝对安全”不是现有结果，也不是合适的全域承诺

必须写明证明性质、前提、输入域和可信基础。当前没有完整覆盖任意 owned memory、全并发、指针 provenance、liveness、timing/side channels 和全部 ISA refinement；还依赖有效调用者栈、仍存活且满足独占要求的分配、loader/abort binding、OS、CPU 与启动信任种子。

可实现的目标是：对明确 profile 的最终机器码，证明内存边界、初始化、所有权/借用、资源限制和指定功能后置条件。证明实际 loaded bytes 可减少对优化器和 linker 的信任，但不会消除整个部署系统的假设。

CompCert 的官方语义保持定理明确界定源和目标表示；seL4 也公开 hardware、boot、assembly、DMA 等假设。HIA 应同样公布实际边界。

### 6.4 可以在特定性质上强于 Rust，不能宣布整体超越

Rust 类型系统不是任意业务规格证明。HIA 对指定函数证明的功能后置条件、数值范围或资源上界，可以超过仅由 Rust 类型检查提供的保证。整体比较仍必须计入 FFI/unsafe、并发、库与工具成熟度、实际平台，以及验证器自身正确性。

静态证明可以没有运行时成本，已证明冗余的检查也可以消除。但入口校验、资源预算、分配、隔离和降级路径仍可能有成本。应分别报告证明时间与运行时成本。

参考：[CompCert 边界](https://compcert.org/man/manual001.html)、[seL4 假设](https://sel4.systems/Verification/assumptions.html)、[Rust 中并非 unsafe 的行为](https://doc.rust-lang.org/reference/behavior-not-considered-unsafe.html)、[实际 final-loaded qualifier](https://github.com/TrillionniumFoundation/Hepta/blob/7dffa867f8fa6cea68ecc1eafb373196850c0468/tools/qualify_hia_safe_core_loaded.py)。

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
| Linux x86-64 | 直接后端、有界自举；本轮七阶段构造、完整 60-phase cold、source-bootstrap 已通过 | 普通发行、安装、installed rebuild、默认 wheel 与 Worker/MCP 联合验收 |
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

| 项目 | 原始缺陷与修复 | 当前确认状态 |
|---|---|---|
| F1 macro 安装身份 | discovery 保留 native_helpers_sha256，macro state 却只接受三字段；修复可选非零 hash 的保存及传播，仍拒绝未知、缺失和非法字段 | main 128 项通过；远端 e1479f2c01b63ce61f9300b2823e619ebfb28043；PR #1232 open、未合并，CI 最后为 queued |
| F2 generic checked-word author | 通用 SHA 被强迫提供 discovery 专用六 helper；仅完整 family 进入专用逐 AST 检验，其他来源保留通用语义 | generic 10 与原 A64 35 项通过；已进入 PR #1235 |
| F3 Python AST 可复现性 | 3.12 保留空 AST 字段、3.13 默认省略，导致同源失配 bounded identity | 保持原 bounded AST 与生成产物；实际两解释器和语义篡改拒绝、完整原 71 项，在 component 和最终集成树分别通过；已进入 PR #1235 |
| F4 开发 DSL 后缀 | 三份 Python 模板误标 .hia，阻断完整 core-only 检查 | 原字节更名 .author.py；18 项控制通过；最终集成树原全树 gate 通过；已进入 PR #1235 |
| F5 sdist 与来源身份整合 | 真实 archive 漏 docs/HIA_DIRECT_AARCH64_REFERENCE.md，且需登记新 fixture 与重命名 | 九个 support additions 和三 rename 的精确双向关系已提交；46 项 package/current-caller/NDU 通过，真实 archive/materialization 11 项通过；已进入 PR #1235 |
| F6 current package inventory 的物理来源 | 旧 _Capture 只比较 take 回调返回值，可把缓存字节冒充缺失、变更或替换了 inode/mode 的当前输入 | 最外层改用已有独立物理 Capture，并绑定执行 helper；旧实现上六个负控子例真实错误接受，修复后 14 项专组与最终 53 项相关组通过；已发布，实际安装路径待终态 |

F3 保留全部关键原身份，没有换 hash 接受不同产物：

- source_program 原文 SHA256：406363704df28f7bef20da55723ba384f3f2df89cc805a2e2b7e4ea7489f0adc
- bounded AST：fb882ab9abab50780fd72e6b93624ca76b6194375f2b8132eb7e8e6218689d6f
- table：3741f6f3a6cd0ff41d01d9417813bc86130c43af100b9d8361554d78ee1a02aa
- 保留产物：340,439 B，75a61016a151b6a80fd558c06da182e1d25652220b9d38cb6fe8fcf5c3935dcc
- 原 3.12 fallback：346,369 B，d53bef79aa56ab15b4d3cec339a1b684785590eec1b6fd1f0f8a0763fd345a65

新增 source successors 验证当前作者至精确历史作者的完整字节逆变换和正向重放，未修改旧 fixture 或生成 .hepta。打包兼容层把精确 predecessor 只交给要求旧域的旧 reader，同时实际 capture、current_manifest 和新增集合仍使用当前物理 bytes。原 NDU 的 19-helper 断言保留；新增 fixture 保留原测试完整字节和双向 replay。这些来源关系不转移历史 cold 或交付资格。

F6 保留旧 history._Capture 与全部历史投影，仅加强 current_package_inventory 的最外层。强 Capture 独立读取当前文件并绑定 inode/mode/uid/size/time 等 witness，检查回调返回值与物理字节一致，并在全部回调结束后重新核对实际输入；同时检查正在执行的 Capture helper 与物理源码一致。相对 root 先规范为实际绝对 root。原 baseline 408、sources 104、images 5、complete 495 不变，旧 fixture、manifest 与原 NDU 19-helper 断言不变。这是来源检查的加固，不是防任意恶意 Python 进程或系统管理员的安全沙箱。

已发布的独立 component checkpoint：

- discovery F2/F3：31e25eb3335e1f9567006c449a4f0a0a67e42b86，tree 3c47c6d37adb43fefe26f0bf6143565fb3aebef5，与本地 ab4453056e8feac70cecb14569d4427d47ddac5f 完全同树。
- suffix F4：d7a2b181ac1ff75052d9da856941624565b25467，tree d8f07aa1f073cc01dbddbb267f7a23c619678ffa，与本地 997662f362d3652096d5161fbc4323931c13e1f5 完全同树。
- F2/F3/F4/F5 第一版：PR #1235 的 431ff4bf60ebf0e3f1e903ac9547fd979ec4dac0，tree f709734454cb2d722536d5f54062e0a1aa00fa03。
- 当前追加 F6：PR #1235 的 843301d133e26a05b30f956afa8e4a2d432f9114，tree 46a4caf6aad6a84939c1f7abfd5d77f35786d832，与本地 9d9ec3a569ea9846f750c2812d31b453f3002f68 同树。

### 实际验证及证据

| 来源与范围 | 结果与限制 |
|---|---|
| main core-only / source contract | PASS；181 HIA 源 / 920 source files |
| main backend/register/selfhost source | 69 PASS |
| main safety | 70 PASS、0 skip |
| frozen native scope/loaded/input/solver custody | 65 项：59 PASS、6 skip |
| frozen native signed/mul/div/shift/final artifact + formal inventory | 68 PASS |
| 集成候选 native source contract | PASS；1,910 native source files，v96，原契约不变 |
| Lean | 7 模型、114 定理及负向变异通过；仅抽象模型等级 |
| macro main 修复 | 128 PASS |
| runtime source-custody integration | 23 PASS |
| native NDU source/inventory，整合前 | 23 PASS |
| Darwin retained hardware evidence readback | 4 PASS；不是新实体 Mac 执行 |
| 第一版 f709 package/current-caller/NDU | 46 PASS，11.375 s |
| 当前 46a4 package/current-caller/NDU 与 F6 新负控 | 53 PASS，13.479 s；原先可重现的六个负向子例现在均拒绝 |
| 当前 46a4 实际 reference-wheel 安装 | 旧 session 38201 UNKNOWN；新隔离原始门禁 session 49828 RUNNING；不能代表默认 native wheel |
| 第一版 f709 完整 discovery source-successor | 71 PASS、0 skip，unittest 53.886 s；包含原 source19、历史 v8/v9 与真实 Python 3.12/3.13 |
| 第一版 f709 实际 A64 sdist / declared sources | 11 PASS，225.466 s；生成真实 archive，解包后生成，含缺失、变更、路径拒绝 |
| 第一版 f709 全物理树 core-only | PASS，347.902625 s；1,752 .hepta、4,237 Python checked、349 package Python；不翻转 whole_native_delivery_qualified |
| frozen native 七阶段构造 | PASS；7 stages / 5,394 nodes，独立 readback |
| frozen native 旧本地 60-phase cold | UNKNOWN：原执行环境重启，终态与 /tmp 产物未恢复 |
| frozen native 新 ROG 七阶段构造 | PASS；exit 0、完整来源/产物/journal 读回和真实 exec trace |
| frozen native 新 ROG 完整 60-phase cold | PASS；60 phases / 479,890 nodes，原预算、原 case counts、完整读回和实际 exec trace |
| frozen native 新 ROG source-bootstrap | PASS；exit 0、九个产物完整读回 |
| frozen native 新 ROG 普通发行 | FAIL：原生入口 exit 65，711.952494342 s，未 timeout；安装和重建未开始 |

全树 gate 文件 SHA256 为 eea7801639360049a86edbcae462a8ff2c74f29d011a4395da89774e8eb62040；成功 TERMINAL.json 为 1125aac46e17ec5e46aec9611dcd3af07ec99e20d604fed7e817207325234856；71 项完整日志为 c14cbf71e3bb4308feb9ec00e213773ebb7777a0de8807d0e575aa407a4f5608。各测试组可能重叠，不相加成覆盖率。

原始失败继续保留：main cold 的确定 timeout；A64 emulator 并发时 wall bound 失败，后在不改原 2 秒/指令限制下原 35 项全过；打包初次 missing-doc 与 native-authority doc pin 拒绝；AST component 曾 exit137；集成 71 项第一次 exit120、仅留下 4,096 字节截断日志，同期另一个写入观察到 ENOSPC。恢复可用空间后，同一干净候选和原测试全部通过。Exit137 不能单独证明 OOM；exit120 与 ENOSPC 同期也不冒称取得了缺失的 Python traceback。

F6 扩展检查中另直接执行了 raw tests.test_hia_current_caller_source_history：七个方法中四个失败、涉及九个负控子例；在未修改的 8d8963 基线得到完全相同结果。该历史域在 tools/qualify_hia_current_source_generation.py 的原 47-selector / 393-test 投影视图中有独立入口，本轮尚未重跑整个 900 秒 gate。保留两个直接运行的失败日志，不把它们写成 F6 导致的回归，也不声称历史完整 gate 已通过。

F6 原安装测试 session 38201 的恢复查询为 Unknown process id，测试主 log 为零字节，没有终态报告、wheel log 或 install log。已完成 sdist 的独立备份为 78,507,067 字节，SHA-256 59f2d4048852f2ac8054f9497a1646bead6725c5790f02ad5c6d7b959c7adb3c；这只能证明所观察的源码包产物。只读分析显示原 tar 核对顺序覆盖 3,744 个文件，有 541 次成员 offset 回退，估算 gzip 重复解码约 187.19 GiB。该值是读取顺序估算，未计缓冲与 read-ahead，不是实际流量、计时或测试通过结果；原测试字节和断言均未修改。

F1 独立发布在 main。曾尝试带入 native 工作树，但其 hosted/reference 文档身份影响 native contract，已整体 revert；native 候选不含 F1。原 native authority 和生成 HIA bytes 均未重写。

本报告相邻 evidence 目录保存恢复的 construction 记录、集成测试完整日志、终态元数据与原截断日志。它是已取得证据的保存，不是完整原生 qualification bundle。

## 10. 下一步按验收结果推进

### P0：六项代码修复已发布，继续实际安装验收

F1 位于 PR #1232；F2/F3/F4/F5/F6 位于 PR #1235。当前 F6 树的 53 项相关测试已通过，真实 reference-wheel 安装旧执行终态 UNKNOWN；原始门禁在新的隔离目录继续，终态另行保存。精确 Git tree、源码关系、负控以及前一树的真实源码包和全树门禁分别记录。接下来处理评审与实际 CI 结果；queued 不能写成通过。这些修复关闭对应源码与打包缺陷，不关闭整个 native 产品或全平台资格。

### P1：继续 Linux x86-64 共同交付门禁

旧 run-004 的终态已无法恢复，保留 UNKNOWN。新的 ROG 验收使用独立目录、固定 7dffa867 来源和同一 bootstrap roots。公共 cold-build 的完整输入域为 1,911 项声明来源加八个 bootstrap executable assets；压缩、传输和逐文件核对该 1,919 文件域，不删任何门禁输入。它不冒充在远端重跑了 9,501 文件整仓审计。完整仓库清点另有固定 Git blob 清单。

新构造、原 60 phases / case counts / 180+3 秒和 source-bootstrap 已实际通过。ordinary release 的 exit 65 是当前确定 blocker；保全失败输入、原 trace 和阶段产物，定位并修复后按原预算复验，再继续安装与 installed rebuild。随后仍须分别完成默认 wheel/install、Worker/MCP、adopt/rollback 和旧引用退役。任何缺失、skip 或 unknown 均阻止 whole_native_qualified 翻转。不得用局部固定点或七阶段构造代替整链。

main、native product、source package、installed service、MCP discovery 和 receipts 必须形成可追溯的同代安装路径。已发布集成候选的树与冻结 native 验收来源分别标识；不能默默互相转移资格。

### P2：实际 Agent 闭环

在有效目标 Worker 上发 fresh request，完成 describe → context → candidate → verify → emit → evaluate → adopt → rollback。保存 installation/helper/catalog pins、实际机器码、证明、成本、失败和重试语义。每一步以 durable terminal witness 判定；历史 cached describe 不代替存活检查。当前 x230 的可达性与旧 Python 路径问题仍未修复，不能按源码能力写成生产服务健康。

### P3：收缩可信基础，再扩展证明范围

优先给实际 native CNF 路径接入独立 UNSAT 证书及可证明的小型检查内核，同时证明 semantic projection 与 word-to-CNF 的关系。以实际 final artifact、ISA/ABI/loader 绑定建立完整定理链。随后按常用 opcode、分支、调用、bounds、初始化、借用、owned memory 与并发逐步扩展范围。模型证明、checker 实现和实际加载对象必须分别有证据；solver unknown、证书缺失或范围不支持必须拒绝。

### P4：跨平台统一合同

先让 AArch64 Linux/Android 与 Darwin 分别通过共同 cold、安装、重建与接口合同，再拓展 Windows/RISC-V。以 ISA、OS、ABI、CPU features、page size 和 deployment permissions 建能力矩阵；同一可移植 Core 源选择对应已验证产物，不支持的能力应明确拒绝。iOS、手机 GPU/NPU 和系统 UI 操作仍是独立后端或适配项目。

### P5：性能和 NDU 的可重复收益

固定当前代码和原始样本，完成强 C++/Rust 基线及完整输入域比较；同时计入 Agent、证明、构造和实验成本。NDU 需要在相同信息、完成条件和预算下，对普通策略取得可重复净收益。只有特定 kernel 胜出，就发布该 kernel/target 的范围，不承诺普遍优势。

## 11. 不能通过工程补丁宣布关闭的目标

“任意代码绝对安全”“所有硬件通用一个二进制”“所有任务全面快于 Rust/C++”不能作为无边界的完成标准。应改成可证伪、可复现的合同：声明语言 profile 与平台集合，对实际输出证明明确性质，在公开任务集与强基线下量化收益，整套安装链保持身份一致。

本轮没有创建或启用小时续研、定时任务，也没有声称已经连续完成四十小时。环境离线和传输等待不计为成功构建或测试。实际工作在恢复后继续，代码、测试与剩余验收分别留下可核对结果。
