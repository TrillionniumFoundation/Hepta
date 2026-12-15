# HIA 全仓架构审计、实证与后续工程门槛

审计日期：2026-12-14（America/New_York）。本报告区分固定源码事实、实际执行、历史观测以及尚未实现的建议；后续成功不覆盖原失败。

## 1. 结论

**HIA 已有独立语言语义、直接机器码后端和真实的有界自举编译器。整套产品的 HIA 原生闭环、绝对安全、所有程序上超越 Rust/C++、全部手机与电脑完整交付，都尚未成立。**

固定起点为 Hepta `167e21a84ee86a46d62b0c9ec600eb25cfb42e14`（tree `7d5482be3f88d3e6d92f9a803940d1022ff9b937`）与 hepta-runtime `70ff5927b1605cef632ea5c15c2bd6847a2d4886`（tree `4b1f8793faf5daca5f786f6c40ea04c86e903064`）。

第一批修复已推送：[f9d700967b7e2fdfe20e27c9a84b4d13892f623d](https://github.com/TrillionniumFoundation/Hepta/commit/f9d700967b7e2fdfe20e27c9a84b4d13892f623d)，tree `b8c630898aeee00372450b132e963ef8bf6bb450`，[PR #1309](https://github.com/TrillionniumFoundation/Hepta/pull/1309)。最终资格结果见配套结果清单。

**新精确组合 `Hf9d7009 + R70ff592` 的原完整联合工作流已成功，原始归档经两条独立检查链复核一致。** 该结果关闭其声明的 GitHub 托管 Linux x86-64、实际 stdio MCP/SSH 与所选 native 生命周期资格；它不表示已经部署，也不扩大到 Typed 目标执行或 ARM 手机运行。第 10.3 节保留精确运行与原产物证据。

第二阶段已实现显式 keyword 完整 bundle producer、安装资源和独立 MCP 场景。8b 与 b32 的原 push 各有 keyword/consumer 阶段成功，但各自整体 source 门仍失败；`Hb32 + Rcd828b` 的原精确配对因 cold 超时而 HOLD，新 keyword MCP 尚未执行。后继 `e71c27c` 只修复旧资源断言与对应 source identity，25 项源级控制通过，不能继承先前 native 资格。第 13 节分别保留这些来源与结果。

| 用户问题 | 实际结论 |
| --- | --- |
| 是否独立的智能化汇编语言 | 是独立的 typed Core / 抽象汇编语言；智能化主要在显式 Agent 工具与优化协议，不能据此推定编译器具有自主学习能力 |
| 是否直接生成机器码 | x86-64 与 AArch64 有自有编码器；object emission 不依赖 LLVM、外部汇编器或 C 转译；shared/link 路径仍有真实 linker/loader 依赖 |
| 是否能用 HIA 实现自身 | 已有真实 bounded selfhost 和修改源码后的因果固定点；全语言、全部后端、worker、持久化和平台交付仍有外部实现 |
| 是否需要 Runtime MCP/tools | 需要完整而可发现的接口；目前已存在 11 个 HIA MCP 工具，应补齐现有链路 |
| 是否可让 Agent 主导优化 | 可以；须将候选搜索、可复核的 lowering/encoding、验证、测量与采用分开，并计入全部成本 |
| NDU 是否有用 | 可用于有限计划和宏观资源/搜索决策；真实任务增量净收益及通用 Agent 学习能力仍未建立 |
| 是否绝对安全、超越 Rust | 可对明确性质和假设提供更强的局部机器检查保证；不是所有程序、硬件、OS、FFI、并发与侧信道的绝对保证 |
| 是否全面超越 Rust/C++ | 没有此证据；现有最优微基准接近匹配对照，canonical 路径较慢 |
| 是否跨平台 | 已有四类目标的不同范围对象生产；完整运行时、应用接口、安装恢复与设备资格不因此自动成立 |

## 2. 审计范围与方法

起点 Hepta 共 3,339 个 tracked files，202 个 `.hepta` 文件，`hepta/` 下 241 个生产 Python 模块；runtime 共 9,750 个 tracked files。文件计数用于完整清点，不是迁移完成百分比。此次覆盖整仓目录、生成关系、源码合同、核心语言/后端/自举、Agent/Runtime、形式化模型、平台范围、测试与原 CI；关键结论由源码阅读、正向执行和独立复核交叉确认。没有把全部文件清点描述为逐行证明。

主要源码入口：[`hia_schema.py`](https://github.com/TrillionniumFoundation/Hepta/blob/167e21a84ee86a46d62b0c9ec600eb25cfb42e14/hepta/hia_schema.py)、[`hia_program.py`](https://github.com/TrillionniumFoundation/Hepta/blob/167e21a84ee86a46d62b0c9ec600eb25cfb42e14/hepta/hia_program.py)、[`hia_agent_assembly.py`](https://github.com/TrillionniumFoundation/Hepta/blob/167e21a84ee86a46d62b0c9ec600eb25cfb42e14/hepta/hia_agent_assembly.py)、[`hia_core_api.py`](https://github.com/TrillionniumFoundation/Hepta/blob/f9d700967b7e2fdfe20e27c9a84b4d13892f623d/hepta/hia_core_api.py)。

**详细技术文档已经存在。主要问题是不同历史版本、有限profile与整体验收分散，不能按文档数量推定完成度。** 本轮更新CURRENT的固定源入口，保留旧快照并修复README入口所需的章节导航，避免旧容量和旧资格混入当前判断。

| 文档主题 | 主要入口 |
| --- | --- |
| 文本汇编与Core语义入口 | [HIA_AGENT_ASSEMBLY.md](../HIA_AGENT_ASSEMBLY.md)及上述schema/verifier源码 |
| 自举设计与精确支持范围 | [HIA_SELF_HOSTING_CORE.md](../HIA_SELF_HOSTING_CORE.md)、[HIA_SELFHOST_CORE_SUPPORT.json](../HIA_SELFHOST_CORE_SUPPORT.json) |
| 语言资格库存 | [HIA_SELFHOST_LANGUAGE_COVERAGE.json](../HIA_SELFHOST_LANGUAGE_COVERAGE.json) |
| Agent/runtime版本协议 | [HIA_AGENT_NATIVE_RUNTIME_CONTRACT.md](../HIA_AGENT_NATIVE_RUNTIME_CONTRACT.md) |
| Typed模块路径的实际边界 | [HIA_AGENT_TYPED_WORKSPACE_ELF_V1.md](../HIA_AGENT_TYPED_WORKSPACE_ELF_V1.md) |
| 形式化范围与可信假设 | [formal/README.md](../../formal/README.md)、[HIA_SAFE_CORE_MACHINE_VALIDATION.md](../HIA_SAFE_CORE_MACHINE_VALIDATION.md) |

## 3. 语言独立性与直接机器码

HIA 有自己的程序 schema、类型、函数、SSA/CFG、显式整数语义、ownership/loan/capability/effect 规则，以及 `hia-asm.v1` 文本入口。Core 是语义对象，JSON 和 assembly 是其不同表示。执行并不需要先将程序解释为另一门高级语言。

HIA 操作不与物理 CPU 指令一一对应：资源、buffer、调用及检查语义可能展开成多条机器指令。因此“具备显式资源语义的抽象汇编”更准确。寄存器、布局、指令编码、重定位和 ABI 都仍需实现；是否做隐式优化，与这些必要转换是两个问题。

[`hia_machine_x64.py`](https://github.com/TrillionniumFoundation/Hepta/blob/167e21a84ee86a46d62b0c9ec600eb25cfb42e14/hepta/hia_machine_x64.py) 与 [`hia_machine_aarch64_direct.py`](https://github.com/TrillionniumFoundation/Hepta/blob/167e21a84ee86a46d62b0c9ec600eb25cfb42e14/hepta/hia_machine_aarch64_direct.py) 实际构造指令 bytes/words，容器生产器写 ELF/Mach-O。默认 `native` 的主要 emitter 仍是 Python hosted，实现语言不改变“直接输出机器码”的事实，却决定它还不是全 HIA 后端。

研究用 LLVM/interpreter route 不能混同为默认 direct emitter 的暗中 fallback。反过来，object 生产不调用外部汇编器，也不能推出 linker、OS loader 或硬件不在可信边界内。

## 4. 自举：已成立的证据与剩余边界

### 4.1 本轮固定 167e21a 的实际正向实验

从不可变 worktree 运行 B0→B1→B2→B3，随后修改 wrapper reservation 并运行 M1→M2→M3：

- B1 = B2 = B3，大小均为 **677,119 bytes**。
- 三者 SHA-256 均为 `42a041509bf4c692912e24ff21ed8fb2ad8cf6051ab38de39b9f67369193b28d`。
- M1 ≠ M2 = M3，且 M3 ≠ B3；修改编译器源确实影响后代产物。
- 后代加载路径没有加载 Python HIA compiler modules。
- 3,339 个 tracked source files 前后不变。
- 正向链约 **13.791 秒**；这不是完整 cold qualification 的耗时或替代品。

字节固定点证明可自我再生产，修改源码的后代变化证明源码确实参与计算；二者仍不能单独证明编译正确性。一致的实现错误也可能随代际保留。缩小种子可信基需要可审查的B0、独立最终字节检查，以及明确的语义保持/实现对应关系，不能只检查三代hash相同。

Python AST generator 是开发期 authoring 工具，生成受版本控制的 `.hepta` 源；真正后代编译器消费这些源码 bytes。不能将 generator 的存在误判为假自举，也不能据自举成功删除它仍承担的开发工作。[生成入口](https://github.com/TrillionniumFoundation/Hepta/blob/167e21a84ee86a46d62b0c9ec600eb25cfb42e14/tools/generate_hia_selfhost.py)。

### 4.2 已接近硬容量

重新解析固定 167e21a 的实际源得到：

| 编译器源 | 函数 | Blocks | Operations | 8,192 上限余量 |
| --- | ---: | ---: | ---: | ---: |
| classic `selfhost.hepta` | 125 / 128 | 1,475 / 1,536 | **8,190 / 8,192** | **2** |
| keyword core | 125 / 128 | 1,466 / 1,536 | **7,791 / 8,192** | **401** |

旧文档的 8,136 / 余56 属于旧 commit，不能用于当前容量决策。keyword 路径减轻 operation 压力，但没有移除函数数上限。下一步应让真实模块/多 image 边界获得完整资格；简单提高上限会改变资源合同，不能沿用原 profile 证明。

**已有模块化构件应直接复用。** 固定 Hf9 的 keyword table 为 8 functions / 13 blocks / 1,639 operations，bundle packer 为 10 / 49 / 760，配合 125 / 1,466 / 7,791 的 semantic component，形成需要初始化的完整 bundle。当前 Core-JSON builder 和 v1 compiler manifest 仍选择 classic cold B3，并固定绑定 classic 的四项源身份；keyword bundle 尚未作为新的 compiler family 接入这条公开 producer 链。首个工程切片是新增显式 provenance admission 和版本化 manifest，让 frontend、packer、安装后的 consumer 与 Agent producer 真正消费完整 keyword bundle。只更改文件名或把单独 semantic image 填进旧 manifest 不成立。[既有模块合同](https://github.com/TrillionniumFoundation/Hepta/blob/f9d700967b7e2fdfe20e27c9a84b4d13892f623d/docs/HIA_SELFHOST_KEYWORD_MODULES_V1.md)、[Core-JSON builder](https://github.com/TrillionniumFoundation/Hepta/blob/f9d700967b7e2fdfe20e27c9a84b4d13892f623d/tools/build_hia_core_json_cli.py)、[当前 manifest consumer](https://github.com/TrillionniumFoundation/Hepta/blob/f9d700967b7e2fdfe20e27c9a84b4d13892f623d/hepta/hia_program_selfhost.py)。该切片能使用已有 401 操作余量，但不能解决下一阶段的 128-function ceiling。

现有 HIA Core module graph 已处理模块名、alias、export/privacy、依赖顺序与 import/local-call resolution，envelope 支持最多 1,024 modules / 1,024 definitions。普通路径的 linked Core 仍由 Python framing/materialization 后交给后端，因此 graph 容量不能直接作为 compiler 容量；Typed scalar 模块后端也不能直接承接整个 compiler 的 readbuf/mutbuf、CFG 和资源语义。[graph 合同](https://github.com/TrillionniumFoundation/Hepta/blob/f9d700967b7e2fdfe20e27c9a84b4d13892f623d/docs/HIA_CORE_MODULE_GRAPH.md)、[实际 bridge](https://github.com/TrillionniumFoundation/Hepta/blob/f9d700967b7e2fdfe20e27c9a84b4d13892f623d/hepta/hia_core_module_graph_native.py)。

本轮另外扫描了两个编译器全部基本块，并以独立文本扫描交叉核对：classic/keyword 分别有3448/3253个纯整数常量，同块相同 type/value 的可删除重复均为 **0**。现有 authoring generator 的 `Builder.c()` 已缓存同块常量，`Builder.op()` 也对限定的 total scalar operations 做局部 CSE。这是开发期生成器的确定性优化，不能泛称当前所有优化都来自 Agent，也不能推成公开汇编器已有全局最优优化。没有为零收益变换制作虚假候选或重跑资格。[固定生成器](https://github.com/TrillionniumFoundation/Hepta/blob/f9d700967b7e2fdfe20e27c9a84b4d13892f623d/tools/generate_hia_selfhost.py)、[完整容量扫描](evidence/fd4273-20261214/local-const-capacity.json)。

### 4.3 完整闭环的验收对象是实际 owner

| 层 | 已有实现 | 未闭合的整体保证 |
| --- | --- | --- |
| 编译器核心 | HIA parser/checker/emitter 与后代固定点 | 全语言、所有 profile 和所有目标原生自举 |
| CLI/control | HIA control、formatter 及若干真实 native helper | 默认公开路径仍有 Python admission、I/O 与 producer effects |
| Worker/Agent | HIA stdio 与多项有限 helper | 默认 worker、protocol/custody/recovery 尚非全部由 HIA 拥有 |
| 存储与生命周期 | 具体 journal/slot/lease/release 构件 | 实际 SQLite transactions 等外部 owner 尚不能退休 |
| Runtime/设备 | Rust MCP/SSH、设备传输、平台进程/loader | 整套 runtime、平台安装、升级、恢复、应用权限闭环 |

只有 replacement 被原调用方实际选中，完整失败/恢复路径经过验证，才能退休旧 owner。`.hepta` 文件增长或 helper 单测通过不等于整层迁移完成。[当前所有权说明](https://github.com/TrillionniumFoundation/Hepta/blob/167e21a84ee86a46d62b0c9ec600eb25cfb42e14/README.md)。

## 5. Agent、MCP 与 contextual optimization

runtime 已注册 11 个 HIA 工具：`hia_describe`、`hia_artifact`、`hia_read`、`hia_context`、`hia_inspect`、`hia_candidate`、`hia_verify`、`hia_emit`、`hia_evaluate`、`hia_adopt`、`hia_rollback`。源码存在真实 schema 校验、job ownership 和 unknown outcome 处理，不是只有工具名称。[MCP server](https://github.com/TrillionniumFoundation/hepta-runtime/blob/70ff5927b1605cef632ea5c15c2bd6847a2d4886/src/mcp/server.rs)、[contract](https://github.com/TrillionniumFoundation/hepta-runtime/blob/70ff5927b1605cef632ea5c15c2bd6847a2d4886/src/mcp/hia_contract.rs)、[provider](https://github.com/TrillionniumFoundation/hepta-runtime/blob/70ff5927b1605cef632ea5c15c2bd6847a2d4886/src/mcp/hia_provider.rs)。

新语言冷启动应通过可分页 grammar/examples、真实 profile、可定位诊断、候选 identity、明确成本与事实回执来解决。合理入口是 `candidate → verify → emit → independent check → measure → explicit adopt/rollback`，backend 是其中的受控生产环节。

**关键缺口：typed workspace 的更一般模块路径仍停留在 core admission 范围；evaluate/adopt/rollback/slot invocation 未因此开放，behavior equivalence、encoding check、canonical refinement 也不能从窄 scalar profile 借用。** 窄 leaf lifecycle 已实现，不等于 typed 模块全链路完成。[Agent service](https://github.com/TrillionniumFoundation/Hepta/blob/167e21a84ee86a46d62b0c9ec600eb25cfb42e14/hepta/hia_agent_service.py)。

固定源码的 [linker 生成器](https://github.com/TrillionniumFoundation/Hepta/blob/8b09f6f660ab873e0d328ea959ea8253532b605b/tools/generate_hia_elf_linker.py)将 Typed 零参数 scalar entry 的返回值传给 `sys_exit`，生成 Linux x86-64 `ET_EXEC`。[Linux wait 手册](https://man7.org/linux/man-pages/man2/wait.2.html)说明父进程正常退出状态只有低 8 位，因此这个退出码不能核验完整 `u16/u32/u64`，该产物也不能直接交给现有 `ctypes.CDLL` shared consumer。

**完整宽度观测已有可复用基础。** [`FULL_WIDTH_OBSERVER` / `run_full_u64()`](https://github.com/TrillionniumFoundation/Hepta/blob/8b09f6f660ab873e0d328ea959ea8253532b605b/tests/test_hia_scalar_modules_native.py)已检查刚生成的 ELF、原 module object、固定 linker stub 和未变的公开 wrapper，以现有 RX loader 映射原字节，用 `ctypes.c_uint64` 调零参 wrapper，并在受原 owner 管理的独立 child 中保留完整结果、原 stdout、image/object/loader SHA 和清理回执。源码已有高位、回绕、16 个不同 `u64` 参数跨模块的检查。这是 test-only、pure-scalar RX/empty-RW 布局下的有限观测，不是通用 loader、生产执行许可或独立机器码 refinement。[模块合同](https://github.com/TrillionniumFoundation/Hepta/blob/8b09f6f660ab873e0d328ea959ea8253532b605b/docs/HIA_TYPED_SCALAR_MODULES_V1.md)。

下一片应将上述入口和原字节约束连接到 Typed retained-build consumer、不可变执行 subject、真实 workload 与最终字节验证，再接 evaluate、lease/adopt/rollback 和 Runtime 协议。若选 stdout 字节方案，现有 [`native_filter_packer`](https://github.com/TrillionniumFoundation/Hepta/blob/8b09f6f660ab873e0d328ea959ea8253532b605b/tools/generate_hia_native_filter.py)和 HIA `put/get/write` 已能承载完整字节；尚缺零参 scalar 与三 buffer ABI 的适配。无需从零重造 I/O 部件，也不能靠取消 compile-only 拒绝条件补齐生产链。

本轮实际配置中的 `hia_describe` 返回 implemented bounded profiles，且 `cold_start_learning_or_net_benefit_proved=false`。live catalog SHA 为 `61325aadc2fa6740c84037227c9410f5e299267d908cfbbd0be6b05eedfbfbf8`；两个固定仓库的默认 catalog 原 bytes 一致（330,970 bytes），SHA 为 `ecbaecaa9cf622ce7a0c3513a8da9861998176f55c9c45a6bb82b7ff9c22cf29`。读取路径已确认采用原文件 bytes 哈希，故确实不是同一 catalog；仅凭差异不能推断 live 更旧或更新。本轮没有部署或替换配置中的服务。

让 Agent 决定搜索策略、布局、算法、fusion/vectorization 或目标 plan 是可行方向。应固定 canonical lowering 与 encoder，开放明确版本的显式 plan，对最终 artifact 检查与测量。透明、可重现、小可信基比“没有编译器”更可操作。

本轮还做了一次新会话的探索性公开CLI试用：Agent从help、capabilities、catalog与公开assembly文档编写 `(17*x+23) mod 2^32`，共12次CLI调用，assembly初稿即通过，四个明确目标的对象均首次生成。原始命令、输入、对象和错误记录已封存；没有执行或链接这些对象。期间多读了一份公开 first-use 方法文档，超出最严格的语言入门输入限制；因此它不是纯净盲测，也不证明模型预训练知识隔离、一般可学习性或完整MCP生命周期。后续另做了第 14 节限定公开输入、无对话继承的试验，两次观察分别保留。[试用摘要](evidence/fd4273-20261214/fresh-agent-summary.json)、[完整原始材料](evidence/fd4273-20261214/fresh-agent-f9d7009.tar.xz)。

## 6. NDU：宏观行为优化的定位

实际 bridge 调用 `codex_hepta_ndu::evaluate_candidates_with_policy`；宏观 advice 排序输入的有限计划和成本，不自动执行。该接口仍明确 `learned_macro_dynamics=false`、`recursive_utility_evaluated=false`、`net_benefit_established=false`；macro sidecar 未注册为 MCP tool。[实现](https://github.com/TrillionniumFoundation/Hepta/blob/167e21a84ee86a46d62b0c9ec600eb25cfb42e14/hepta/hia_ndu_optimizer.py)、[本轮 policy](https://github.com/TrillionniumFoundation/Hepta/blob/f9d700967b7e2fdfe20e27c9a84b4d13892f623d/hepta/hia_agent_macro_policy.py)。

仓库同时存在 recursive utility、finite continuation、dynamic cache、finite beam policy evolution 等研究 profile，不能把整个 NDU 项目概括为静态排序器。但这些有限模型/经验 policy 实验，也不是已经学会 LLM Agent 通用宏观动力学或证明 FBSDE 训练收益。

适合先做的宏观控制包括：继续搜索还是停止、将计算分配给哪个设备、安排独立任务、哪些候选值得昂贵证明、何时测量/采用/回滚。比较须冻结任务集合与同一 Agent、同预算、工具、模型与机器，至少保留强普通 argmin/DP/beam 等对应基线。

可兑现收益要求：`实际复用次数 × 每次运行节省 > 模型 + 搜索 + 编译 + 证明 + 测量 + 部署 + 回滚成本`。

未知成本不是零，失败和取消不是可删除样本，预测复用不能冒充已发生收益。当前不能以 NDU 名称或局部拟合结果关闭净收益 blocker。

本轮修复了真实预算缺口：排名时可行的 continuation，在 controller 消耗时间后可能不再可行。现在用最终已测时间重检原选择，必要时撤回，同时保留 ranking、native response 与全部 sunk costs。ordinary replay 复算原 state、排名时点、selection 与最终预算，campaign 外层继续核对事件及成本；native replay 另重建 request、复核 selection，并绑定内部 ledger、receipt、next state 与 outer event。真实 legacy 记录保持旧范围。最终采样不是硬实时保证，后续序列化/调度 owner 仍须检查自己的 deadline。[回放实现](https://github.com/TrillionniumFoundation/Hepta/blob/f9d700967b7e2fdfe20e27c9a84b4d13892f623d/tools/qualify_hia_macro_campaign.py)。

## 7. 形式化、安全性与 Rust 的比较

### 7.1 本轮真正执行的证明与检查

以下运行严格属于 **167e21a** 的不可变源码，不能重新标记为 f9d7009 的完整资格。Lean 为锁定的 **4.19.0**，Z3 distribution/engine 为 **4.15.4.0 / 4.15.4**；本地 Python 为 3.12.16，与 CI Python 3.14 环境不同。
配套[verification summary](evidence/fd4273-20261214/verification-summary.json)绑定原报告、产物与环境；原 MANIFEST 的 **305/305** 文件重新核对了大小和 SHA-256。[原始验证归档](evidence/fd4273-20261214/baseline-verification.tar.xz)另保留清单自身，共306个文件；[正向自举原始归档](evidence/fd4273-20261214/baseline-bootstrap.tar.xz)保留47个文件。

| 实际检查 | 结果 | 计数与证明边界 |
| --- | --- | --- |
| Lean formal inventory | 7 个模型文件、**114** 个定理声明，实际 kernel 检查通过 | 抽象模型；不是整个 Python checker、后端或硬件的实现对应定理 |
| Register safety qualification | 14 项定理检查、3 项数学负控制、272 个 VM case，通过 | 复用了 inventory 定理并增加选定程序事实；不能相加成 128 个独立仓库定理 |
| 选定正向 unittest | **18/18**，无失败、错误或跳过 | 包括 Core 变换、调用/循环有限域、x86 机器字节与 ARM 对象路径；不是全仓测试总数 |
| 单独保留的 x86 Safe Core | 实际 object + final ELF 的 5 项义务通过 | 一项调用前提 SAT，四项违反条件 UNSAT；此单独产物未执行 |
| ARM64 supplied objects | **22** 份：11 样例 × macOS Mach-O / Android ELF | 每份 5 项义务；来自上述 18 项中的一项测试，不能再算 22 个独立 unittest |
| 历史 HIA 产物当前复核 | **6/6** 对象重发射字节一致，原最终 ELF 通过独立 checker | 没有新性能计时，也没有本轮执行这些历史产物 |

114 个声明分别来自 SelectedCore 1、RegisterSafety 7、CapabilityRenaming 31、CapabilityLifecycle 22、CapabilityBorrow 32、InitializationPrefix 16、NduBudgetErasure 5。
这些模型覆盖寄存器定义与总执行、有限 capability 图和 trace、初始化前缀、有限确定性预算搜索等；其模型到生产实现的完整对应关系仍需另证。[formal 范围](https://github.com/TrillionniumFoundation/Hepta/blob/167e21a84ee86a46d62b0c9ec600eb25cfb42e14/formal/README.md)、[实际 kernel gate](https://github.com/TrillionniumFoundation/Hepta/blob/167e21a84ee86a46d62b0c9ec600eb25cfb42e14/tools/qualify_hia_formal_inventory.py)。

### 7.2 已有 verifier 的强项与边界

通用 scalar equivalence 对 primitive v1–v7 的合格函数检查所有类型合法输入的返回值和第一项规定 trap；还有独立的有限 direct-call closure、受限循环展开及 totality 检查。
循环检查会证明输入无法抵达展开截断点，再验证变换等价；totality 则单独证明正常返回，不能由“与自己等价”推出。[源级 equivalence](https://github.com/TrillionniumFoundation/Hepta/blob/167e21a84ee86a46d62b0c9ec600eb25cfb42e14/hepta/hia_translation_validation.py)、[bounded unroll](https://github.com/TrillionniumFoundation/Hepta/blob/167e21a84ee86a46d62b0c9ec600eb25cfb42e14/hepta/hia_bounded_unroll.py)、[totality](https://github.com/TrillionniumFoundation/Hepta/blob/167e21a84ee86a46d62b0c9ec600eb25cfb42e14/hepta/hia_scalar_totality.py)。

x86 Safe Core 的消费者读取实际供应对象及最终 ELF，通过独立解析、指令解码和符号机器模型检查访存、栈/寄存器、终止及结果；它并非只重新发射同一对象再比较。[独立 final-byte checker](https://github.com/TrillionniumFoundation/Hepta/blob/167e21a84ee86a46d62b0c9ec600eb25cfb42e14/hepta/hia_safe_core.py)。
ARM64 的相应范围目前是有限 supplied object；未覆盖最终链接映像、真实加载、完整 ABI/ISA、FP/SIMD 或目标设备执行。[ARM64 checker](https://github.com/TrillionniumFoundation/Hepta/blob/167e21a84ee86a46d62b0c9ec600eb25cfb42e14/hepta/hia_arm64_object_validation.py)。

`unknown`、超时、unsupported 或缺少固定 solver 都不是证明；v8 能解析及通过 Core admission，也不能自动继承 v1–v7 的全部变换证明。
现有结果已列出 subject/property/profile/assumptions/checker/unproved obligations，并区分执行授权；继续添加泛泛“已证明”字段没有实质收益，应扩展对应语义和证明链。[现有 proof contract](https://github.com/TrillionniumFoundation/Hepta/blob/167e21a84ee86a46d62b0c9ec600eb25cfb42e14/hepta/hia_scalar_proof_contract.py)。

### 7.3 能否绝对安全并超越 Rust

可以对指定函数的功能规格给出普通类型检查未提供的全输入证明；据此不能给整门语言、所有库及实际部署排出统一安全高下。Rust 也可结合独立证明工具；Rust 官方要求 `unsafe` 实现仍不得导致 UB，且 FFI 中的 UB 会影响整个程序。[Rust Reference](https://doc.rust-lang.org/stable/reference/behavior-considered-undefined.html)。

成熟项目同样明确证明对象：[CompCert](https://compcert.org/man/manual001.html) 的核心 semantic-preservation theorem 连接经过 elaboration 的 C AST 与汇编 AST，时间和内存消耗不在其可观察行为保证内；[seL4](https://www.sel4.systems/Verification/assumptions.html) 列出硬件、启动、底层汇编、DMA 与侧信道等假设。去掉一个优化编译器不会去掉物理执行的全部前提。
[Alive2 官方说明](https://github.com/AliveToolkit/alive2/blob/master/README.md) 也明确限制跨过程变换。工具成熟度与 proof profile 的明确限制可以同时成立。

HIA 应追求“精确规格 + 独立最终字节检查 + 尽量小且可证明的 checker + 加载时绑定实际产物”。parser、规范化、lowering、encoder、solver、loader 与硬件的职责必须逐项连接；局部证明不能越过尚未证明的连接。
证明完成后的运行开销可以很低，但证明是否需要运行时检查、FFI 防护或额外布局约束取决于所选契约；不能预先承诺所有程序同时零开销、完全安全及全局最快。

## 8. 性能：原实验显示了什么

### 8.1 固定原采样，保留统计口径

原采样为 **2026-12-11、c9f3ca809e96df6832f797cce9139e970fd787dc**，不是本轮 f9d7009 的新基准。
机器为 AMD RYZEN AI MAX+ 395，固定逻辑 CPU 31；GCC 15.2.0、Rust 1.100.0。同一个间接函数指针循环计算 `(3*x+1) mod 256`，每组先穷举检查 256 个输入；31 轮每轮各组预热 20 万次、计时 200 万次，共 248 条原始行。[原实验与参数](https://github.com/TrillionniumFoundation/Hepta/blob/167e21a84ee86a46d62b0c9ec600eb25cfb42e14/docs/evidence/hia-audit-20261211/leaf-affine/README.md)、[原始数据](https://github.com/TrillionniumFoundation/Hepta/blob/167e21a84ee86a46d62b0c9ec600eb25cfb42e14/docs/evidence/hia-audit-20261211/leaf-affine/measurements.csv)。

| 变体 | 中位 ns/call | 配对耗时比 / GCC | 配对耗时比 / Rust |
| --- | ---: | ---: | ---: |
| HIA add canonical | 3.014719 | 2.011323 | 2.010845 |
| HIA mul canonical | 2.838344 | 1.870396 | 1.871291 |
| HIA mul explicit v3 | 2.833010 | 1.862161 | 1.866497 |
| HIA mul explicit v4 | 2.828406 | 1.860467 | 1.862146 |
| HIA leaf v1 | 1.519878 | 1.000292 | 1.003102 |
| HIA leaf v2 | 1.521360 | 0.999805 | 1.004103 |
| Rust O3/LTO | 1.519232 | 0.998339 | 1.000000 |
| GCC C++ O3/LTO | 1.522163 | 1.000000 | 1.001663 |

比率越小表示耗时越少；比率是每轮配对后取中位数，不能拿两列独立中位数相除替代。leaf v1/v2 对 GCC 的 95% 区间分别为 `[0.997733,1.002618]`、`[0.997541,1.003987]`；对 Rust 也都跨 1。
因此，这个小函数的 leaf 路径已接近对照，尚无可靠领先证据；四个 non-leaf 变体约为对照耗时的 1.86–2.01 倍。leaf v2 将文本 47 bytes 缩至 38 bytes，没有由本次测量建立速度增益。

CPU 频率和共租没有完全控制；调用边界可能占微内核成本较大比例。HIA 还提供完整 RAX 零扩展，而 C/Rust 窄 ABI 只要求低字节结果；独立 sealed-image 检查与 timed driver 不在同一映射中。
AI、搜索、编译、证明、传输和部署成本未计入 ns/call。原报告中“当时非默认/MCP producer”的描述也不能外推成当前 producer 状态。

### 8.2 本轮复核不改变原实验日期

在 167e21a 的 checker 下，6 个原 HIA 对象全部逐字节重现，原最终 ELF 的五项 SMT 义务全部通过。原 191 个 Python 源文件有 170 个不变、21 个变化、0 个缺失；baseline 又新增 50 个 `.py`。
这只连接六个指定产物与当前检查器，不能将旧测量重新标为 167e21a、f9d7009 或所有新增代码的性能资格。

汇编器或 Agent 可以在有限候选和明确定义的目标中寻找更好机器码；没有一般机制能保证每个程序、每种硬件和每项指标都严格优于成熟 C++/Rust 输出。下一阶段应预先冻结代表性任务、对照参数、正确性规格与统计判定，再测完整优化成本。

## 9. 跨平台：五个 backend 不等于全部设备交付

以下是 f9d7009 公开 `build_core` / CLI 的实际 selector。`target` 不会自动选择另一个 backend，CLI 的 `--kind` 仍只接受 object；每个对象也仍须满足该 producer 的有限语义域。[统一 discovery 与 dispatcher](https://github.com/TrillionniumFoundation/Hepta/blob/f9d700967b7e2fdfe20e27c9a84b4d13892f623d/hepta/hia_core_api.py)。

| backend | target / 格式 | 已支持输入与输出 | 仍需单独完成 |
| --- | --- | --- | --- |
| `native` | Linux x86-64 / ELF64 | primitive v1–v8、composite v1–v4；API object/shared，直接编码 | shared 依赖外部 linker；完整程序证明与部署范围另定 |
| `selfhost` | Linux x86-64 / ELF64 | 固定 manifest/pin；有界 primitive v8、标量导出；object | Linux x86-64 LP64 编译宿主；不是全语言、全服务自举 |
| `aarch64-direct` | Linux AArch64 / ELF64 | primitive v1–v8 当前 scalar/CFG/byte-resource 域；object | 显式拒绝 composite/native helpers；目标链接、加载与设备资格 |
| `macos-arm64-scalar-object-hosted` | `arm64-apple-macos13` / Mach-O64 | primitive v8；一函数一块；u8/u32/u64 const、wrapping add/sub/mul | 最多 6 参数、64 操作、1 结果；不是完整 macOS 应用交付 |
| `android-arm64-scalar-object-hosted` | `aarch64-linux-android` / ELF64 | 同上有限 scalar 域，hosted object | bionic/JNI、应用生命周期、安装与手机实测 |

本轮常规 CLI 与 native continuation 已用同一合法 Core 的 JSON/assembly 输入产生四目标实际对象，检查了 ELF/Mach-O machine 字段；这些观察不等于在 ARM 设备执行。
一套源代码可以选择各目标共同支持的子集，再分别构建产物；必须明确各目标的 ABI、数据布局、系统接口和可用效果。本次证据没有建立 iOS、Windows、GPU/NPU 或所有手机型号的完整交付。

仓库此前已保留特定旧源码的 Mac/Android 窄标量真机调用记录，不能据此说历史上从未运行过 ARM 产物；这些记录也不能直接改写为本轮新源码的设备资格。本轮没有重新执行手机或 Mac 真机矩阵。历史来源及边界保留在 [CURRENT 的日期化记录](../CURRENT.md)。

Android ABI 还规定栈/寄存器、对象格式及平台保留项，例如arm64的x18保留；支持AArch64编码并不自动完成Android应用交付。[Android官方ABI文档](https://developer.android.com/ndk/guides/abis)。

局域网支持还需要设备能力发现、身份与权限、任务/产物版本、可靠传输、进程与取消所有权、失败恢复和升级策略。这些是 runtime/部署协议的职责，不能由 ISA encoder 单独完成。[固定 runtime provider](https://github.com/TrillionniumFoundation/hepta-runtime/blob/70ff5927b1605cef632ea5c15c2bd6847a2d4886/src/mcp/hia_provider.rs)。
建议以 Linux x86-64 + 一台 Linux AArch64 + 一台 Android 真机建立首个可复核矩阵，再扩展 macOS；每项保留对应源码、对象、最终映像、实际加载和失败恢复证据。

本轮后续只读设备发现记录为 `2026-12-15 05:55:02 UTC`：`h.host_list` 与 `h.effective_config` 均返回 MCP `-32603 request timed out`，未取得 host aliases 或有效能力清单。设备在线状态因此仍为 `UNKNOWN`，不能推出手机或主机离线；没有修改设备配置、重试请求或增加真机执行资格。[原请求结果](evidence/fd4273-keyword-20261215/device-discovery-timeout.json)。

## 10. 原 CI 失败、本轮修复与测试状态

### 10.1 保留每一次运行自己的结论

| 固定源码或运行 | 本节撰写时点的原结果 | 不可外推之处 |
| --- | --- | --- |
| H167 Core / formal | [Core 49284797537](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49284797537)、[formal 49284797471](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49284797471) 成功 | 不自动认证后来改动 |
| R70ff 完整 Rust | [49418260637](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49418260637) 成功 | Rust 测试成功不等于联合 HIA qualification 成功 |
| R70ff + Hdafd audited integration | [49418260662 / job 152111513861](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49418260662/job/152111513861)：cold 180.216 秒超时，完整清理，integration HOLD | 原固定组合是 `dafd797f…`，不能改写为 H167 或 Hf9 的失败 |
| 本轮 Hf9 第一次本地完整 cold | 180.524 秒，6/11 outer、8/38 已封存阶段；`QUALIFICATION_TIMEOUT`，清理约 0.0923 秒且完整，3,340 个 tracked files 不变 | 初始局部自举和短测试通过不能覆盖该失败 |
| Hf9 GitHub formal/NDU | [push formal 49453459692](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49453459692)、[PR formal 49453605031](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49453605031)、[PR NDU 49453605021](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49453605021) 成功 | 各 job 的范围仍独立 |
| Hf9 GitHub Core | [push 49453459560](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49453459560)、[PR 49453605056](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49453605056) 均在 attempt 1 正式完成 success；各 native 92/92 步骤、source 27/27 步骤成功，无失败/跳过 | 步骤数不是独立测试或形式化定理总数；仍保留已声明产品边界 |
| 第一批审计文档 main `a860309` | [原 Core 49466254633](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49466254633) attempt 1 正式完成 success；native job `152275316333` 的 92 步、source job `152275316747` 的 27 步成功 | 仅对应固定 `a860309959ca8a37475ec9b239ac566687b0a826`；不认证后来的 keyword 改动 |

旧 runtime audited 归档中，35/38 阶段已封存 PASS，第 36 个 worker 本体已完成，B1/B2/B3 与 M1/M2/M3 产物存在；这仍不是完整联合资格完成。原 ZIP 与阶段时序已保留，不删除超时或把未封存结果补算成成功。
Hf9 第二次本地cold先预编译uv安装的Python标准库，解释器和655个stdlib源码哈希保持；因workspace可用空间下降，输出另放独立/tmp文件系统。该次同样在原180秒门超时：总观测180.991秒、6/38阶段封存、6/11外层checks，cleanup完整且约0.0607秒。两次3340个tracked文件均不变。loader的单独import微基准改善，但整轮reference和native区间耗时反而增大；磁盘与主机负载也不同，不能宣称单变量因果收益。[两次原始摘要及环境比较](evidence/fd4273-20261214/cold-environment-comparison.json)。后继GitHub步骤或整轮成功保留其独立环境和身份，不覆盖这两次失败。

### 10.2 本轮已落地的具体修复

| 修复 | 原问题与当前行为 | 验证边界 |
| --- | --- | --- |
| 最终预算复核及回放 | 排名后消耗的时间可使建议过期；现在撤回原 continuation，并保留全部成本；ordinary/native 回放保留各自真实语义 | 完整宏观三模块 **85 tests / 1.928 秒，0 skip**；不宣称执行真实 NDU 或证明收益 |
| 公共 backend discovery | 新增源于实际 producer 的五 backend 描述，明确 target/kind/pins/grammar | 与实际 dispatcher 独立静态核对；不是平台运行资格 |
| JSON/assembly CLI 输入 | common intake 与 native continuation 共用一次语法选择，保留原字节和 Unicode header 空白语义，不失败后猜测另一 parser | backend/API/CLI/ARM 相关 **47 tests / 10.467 秒，0 skip**；四目标 JSON/assembly 对象对照 |
| 合同与门禁登记 | 新测试加入原有测试库存，来源合同按真实变更重新生成 | 没有通过删除测试、放宽语义或延长 deadline 形成“通过” |

另在受支持 CPython 3.12.14 下观察了 native continuation 的 8 个实际对象及 20 个参数组合；当前主机 3.12.16 不符合该 native CLI 固定 profile 时仍按原规则拒绝，没有伪装版本。
两个独立复核发现均已闭合：native final observation 必须进入 replay，且新 continuation 不能缺字段冒充 legacy；CLI header 分隔符必须与原 assembler 的 Unicode 词法一致。[本轮补丁](https://github.com/TrillionniumFoundation/Hepta/commit/f9d700967b7e2fdfe20e27c9a84b4d13892f623d)。
这些本地组数、最初 18 项选择性测试、114 项模型定理和各 CI job 有不同分母，不能相加成“全仓验证总通过数”。

两条原 Core 运行分别于 **2026-12-14 23:39:36**（push）和 **23:42:27 America/New_York**（PR）终态成功。push 实际 checkout 为 Hf9；PR 实际 checkout 为 GitHub merge commit `bc8fa51798d2eb1bf174c84308ce1af5d11b1c5a`，其 tree 同为 `b8c630898aeee00372450b132e963ef8bf6bb450`，而不是假定 PR 执行的是分支 head 本身。push 原 native CLI 日志记录 **24 tests / 14.726 秒，0 skip**，其中 21 个 native controls 与 3 个 source controls；实际 installed wheel、native-selected Agent entry、四目标 hosted 输入与 ARM-selected refusal 均通过。完整原 Core 成功包括其 installed、worker、journal、lease、release/recovery 等保留门禁，不能据此扩大为所有 owner 已原生化。

[完整原运行摘要](evidence/fd4273-20261214/original-core-ci-summary.json)与[原 API/四份 job 日志归档](evidence/fd4273-20261214/original-core-ci-records.tar.xz)保留了每一步 outcome 和原始身份。PR 的同一 CLI 组为 24 tests / 15.359 秒。两条 cold stdout 都是 11/11 PASS；其日志区间约 135.559/134.792 秒，不能代替内部 owner 的精确单调时钟耗时。两份约 1.043 GB 的 Core native artifact 未在本轮整包下载，原 metadata digest 与 upload log 一致不等于本地整包重算。第 10.3 节的另一份联合原 artifact 则已经完整下载、校验并独立复核；两种证据范围分开保留。

### 10.3 新精确源码组合：原完整联合工作流 PASS

[Run 49455054684，attempt 1](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49455054684) 于 **2026-12-14 23:05:44 America/New_York** 完成，`conclusion=success`。编排源码为 `162231c1dda26c5dddf2c0e52f658c06494f83d4`，被测源码分别为 Hepta `f9d700967b7e2fdfe20e27c9a84b4d13892f623d` 与 Runtime `70ff5927b1605cef632ea5c15c2bd6847a2d4886`，三身份分开记录。

| 原工作流阶段 | 实际原结果 |
| --- | --- |
| source_controls | 108 tests 通过 |
| build | 固定 Runtime 的 locked build 成功 |
| cold | **11/11** 外层、**5,149/5,149** 内层、**38/38** 阶段通过；**104.889077973 秒**，保留原 **180+3 秒**预算 |
| language | **1,242/1,242**；原记录含 276 positive、548 rejection、412 trap，分别为两套 compiler 的合计 |
| typed_installed / typed_agent | 各 **3 tests** 通过；二者与 typed_selection 合计三个独立阶段 |
| typed_selection | 原 graph/object/linker manifests、images、readbacks 和最终 ELF 绑定一致；仍为 compile-only |
| integration | **117/117**；runner 内真实 stdio MCP 与 loopback OpenSSH；27 transport sessions、935 对 HIA 请求/响应，其中 904 completed、31 为场景预期的 rejected；清理无错误 |

原 cold owner 在原 deadline 前以 0 退出，清理用时 0.005989956 秒且完整。cold 与 language 两套 B1/B2/B3/M1/M2/M3 的 image、输入、完整输出、request、receipt 和前代消费关系均按原字节核对；B1=B2=B3、M2=M3 成立。额外 10 项 language assertions 明确不产生新 native 执行，没有重复计数。

原 artifact `16841777743` 大小 **151,112,441 bytes**，5,930 个成员无重复名字；下载 ZIP 的 SHA-256 与 GitHub 登记 digest 一致：`ed789ae0249f93df65522439a34ddf4d494a2ffe518f075b8eccf3a17b4d443d`。**1,143 个 source export 文件共 40,836,415 bytes**，每份 SHA-256 与原 manifest 一致，计算出的 Git blob SHA 与固定 Hf9 的完整 GitHub tree 一致；执行前后源码 commit/tree 相同。

Typed 三份原 manifest/image、27 份 readback、10 份 build 原文件与 4096-byte 最终 ELF 重算一致；原 owner 已完成，replay 保持原 response/owner。此事实不授权 Typed 目标执行、独立机器码证明或完整 adopt/rollback。Runtime 二进制 digest 在 build 记录与实际测试报告中一致，但 ZIP 未保留其可执行文件原字节，故本次不声称对该二进制做了离线哈希重算或形成可安装发布包。

`typed_installed` 是原工作流阶段名称。其 selected worker 实际来自精确源码 checkout，原证据明确 `installed_wheel_tested=false`；不得把这个阶段名称解释成已完成 wheel 安装或生产设备发布验收。

完整摘要与核验记录：[配对结果](evidence/fd4273-20261214/newpair-qualification-summary.json)、[三身份/native/Typed 原产物复核](evidence/fd4273-20261214/newpair-artifact-verification.json)、[独立 cold/language 复核](evidence/fd4273-20261214/pair-49455054684-cold-language-readback.json)、[源码与 GitHub tree 绑定](evidence/fd4273-20261214/newpair-source-export-github-binding.json)。这次成功不覆盖旧 Hdafd/R70ff audited 失败，也不覆盖两次本地 180 秒超时。

## 11. 语法是否需要升级

现有 `hia-asm.v1` 足以表达独立、可检查的 Core；语法升级应提高人和 Agent 的成功率，同时保持确定 elaboration、版本身份和原证据可重放。建议采用兼容增量，而不是以全面改写语法替代后端与闭环工作。
下表是建议，除第 10 节已实现的输入修复外，不记为本轮完成项。

| 建议 | 明确验收条件 |
| --- | --- |
| 稳定 Core、改进人类文本层 | 新语法确定地展开为版本明确的 Core；旧文本继续可读；render/parse 往返保留语义与身份约定 |
| 优先模块、命名空间与显式接口 | 能承载编译器真实模块拆分；导出、依赖、ABI 与递归边界可检查，不依靠隐式全局猜测 |
| 保持整数、trap、effect 和借用语义显式 | wrapping/checked/cast、资源效果、生命周期和目标相关宽度可从代码与 catalog 确认 |
| 改善源位置和局部诊断 | 诊断能定位原文本及对应 Core 对象；Agent 修改后可判断实际影响，不只收到整包拒绝 |
| 提供小而完整的 profile 示例 | discovery 返回该安装真正支持的 grammar、目标、示例及拒绝范围；例子能走完真实验证/构建路径 |
| 对宏与 Agent rewrite 规定展开契约 | 展开结果进入同一 Core verifier，绑定来源与版本；自然语言意图不替代可检查程序 |
| 用编辑与冷启动任务衡量语法收益 | 记录首次有效提交率、修复轮次、token/时间、错误定位与可读性；与原语法做同任务比较 |

不要把硬件调度、设备权限或模型自由度藏进含糊默认值；对速度敏感的布局和指令选择继续使用显式、版本化 machine plan，避免表面语法简化破坏重现性。

## 12. 按优先级推进的可验收 blocker

“所有 blocker 闭合”必须有具体完成条件。绝对物理安全和所有程序/硬件上严格快于 Rust/C++ 不能作为一次测试或一个版本能够兑现的通用承诺；应改为声明性质、平台和工作负载的可检查合同。

| 优先级 | 当前 blocker | 闭合条件 |
| --- | --- | --- |
| P0 | 已资格源码与 live 发布的一致性 | 新 Hf9/R70ff 原联合门禁已通过；实际部署仍须绑定对应源码、catalog、二进制与安装验证，保留所有失败与未知尝试 |
| P0 | 新 keyword 来源的完整原门与实际 MCP 资格 | 固定最终 H/R，通过原完整 source、180+3 秒 cold/keyword、123 项实际 MCP/SSH 与 owner/consumer/replay；保留 b32/W2 原失败，不继承局部阶段成功 |
| P0 | selfhost 容量接近硬上限 | 真实模块/多 image 方案通过原语义和容量库存、三代固定点、修改源码因果链及完整 cold；不靠更换计数或无证提高上限 |
| P1 | Typed workspace 通用闭环断点 | 先声明受支持模块域，再完成实际 Core→机器产物验证、加载、测量、adopt/rollback 与失败恢复；同一候选 identity 贯穿全链 |
| P1 | 整套 Core/runtime 的原生 owner 迁移 | 按 owner 替换 parser/checker/编码、协议、持久化与恢复；真实调用方切换；原实现禁用后全部保留场景通过，明确剩余外部 TCB |
| P1 | 实现与数学模型的对应关系 | 为关键 checker/decoder/编码及调用边界建立可组合 refinement 或独立可信检查，覆盖声明的所有操作；超时/unsupported 不得批准 |
| P1 | ARM 与手机交付 | 各目标真机完成最终链接、加载绑定、ABI/系统接口、安装升级、权限与取消恢复；对象头正确和模拟器通过不能单独代替 |
| P1 | 性能优势的代表性证据 | 固定任务和编译选项，覆盖计算/内存/调用/向量化及多设备，保留原始统计与完整优化成本；只对预先声明的范围报告优势 |
| P1 | NDU 宏观净收益 | 同 Agent/模型/任务/机器/预算对照强普通控制器，保留失败与全部成本，用独立任务评价和实际复用证明增量收益 |
| P2 | 新 Agent 冷启动与语法体验 | 未预先掌握 HIA 的 Agent 仅凭已发布 discovery/example 完成真实任务；固定成功率、修复成本及语义保持标准 |

适合继续并行的是：已资格源码的实际安装验收、模块容量、自包含 Typed 生命周期、目标真机矩阵、独立 checker 对应性、代表性性能/NDU 研究。各线必须在自己的原始约束和证据身份内收口，不能以另一线的局部成功代替。
已经闭合的本轮具体输入/预算/replay 缺陷，与尚未闭合的全语言、全 owner、全平台和一般性能目标应分别列账；连续工作时长也不能替代这些验收条件。

### 12.1 已有代码上的下一轮实施落点

以下切片从固定 Hf9/R70ff 的缺口继续推进。A1/A2 已形成第 13 节的新候选和局部原始实证；b32 的原精确配对因 cold 超时而 HOLD，后继 e71 的完整资格仍待取得，不能回填为 Hf9 的原资格。B 仍为后续工作。

| 顺序 | 实际主要落点 | 必须形成的可观察结果 |
| --- | --- | --- |
| A1 | [候选 8b09 的 keyword 编译器准入器](https://github.com/TrillionniumFoundation/Hepta/blob/8b09f6f660ab873e0d328ea959ea8253532b605b/tools/hia_keyword_compiler_admission.py)、两个 Core-JSON builder | 已实现原 cold/keyword owner、完整 B1–B3 与 bundle 准入；新最终来源须通过原完整配对 |
| A2 | `hepta/hia_program_selfhost.py`、`hepta/hia_compiler_producer.py`、安装资源 | 已实现显式 v2 family、完整 bundle provenance 与实际 consumer；原 v1 保持；新 MCP 场景待原配对收口 |
| B1 | `tests/test_hia_scalar_modules_native.py` 的 full-u64 observer、现有 RX loader / process owner | 复用已有全宽观测，明确生产 consumer 接受的 entry/原字节/布局；test-only 观测不冒充独立 refinement |
| B2 | `hepta/hia_typed_workspace_agent.py`、`hepta/hia_typed_workspace_producer.py` | 不可变执行 subject 绑定所有 objects、最终 bytes、entry、workload 和 checker；新增显式选择 |
| B3 | `hepta/hia_agent_service.py` 与 Typed 专用 final-byte checker | 连接真实 baseline、workload、objective、ABI 和独立验证；保留原 pure-u8 shared 证明范围 |
| B4 | `hepta/hia_agent_runner.py`、`hepta/hia_agent_selfhost_execution.py` | 消费被独立验证的同一 bytes，记录完整结果、成本、deadline、owner/cleanup 与原 receipt；回放不重新执行 |
| B5 | `hepta/hia_agent_store.py`、Runtime `src/mcp/hia_provider.rs` | 在执行资格成立后接通 CAS/lease/adopt/rollback；两侧协议同步，旧 lease/新 lease/未来回滚语义均保留 |

A 的准入、产物与已安装 consumer 必须用同一新源码重新资格；B 的依赖顺序为明确复用现有结果观测边界、最终字节验证与 subject、真实 consumer、evaluate、lease/adopt/rollback、Runtime 精确配对。当前 pure-u8 shared 的证明和 loader 不能直接覆盖 Typed ET_EXEC。旧 profile 的拒绝、预算与完整性检查应保持；源合同和生成库存也须按依赖顺序一起更新。

## 13. 第二阶段：keyword 完整 bundle 接入与新精确配对

本节记录第 4.2 节基线缺口的后续实现。以下来源互相独立；第 10.3 节 `Hf9/R70ff` 的成功、初始 167 的证明、旧性能采样和本节 8b 的局部阶段结果，都不转记为新 `Hb32/Rcd828b` 的资格。

### 13.1 已实现的接入及明确保留的边界

[Hepta PR #1311](https://github.com/TrillionniumFoundation/Hepta/pull/1311) 的实现候选 `8b09f6f660ab873e0d328ea959ea8253532b605b` 新增显式 `hepta.hia.program-selfhost-compiler.v2` / `compiler_family=keyword-modules-v1`。builder 实读同源 cold、原 keyword qualification/owner、B1–B3 原输入、完整输出、receipt、frame 和三组件，核对完整初始化 bundle 后，实际用该 bundle 编译 frontend 与 packer。consumer 校验对应版本、原字节和完整 provenance；classic v1 保持原四项源绑定，keyword 三份 HIA 源同时加入安装资源。[准入实现](https://github.com/TrillionniumFoundation/Hepta/blob/8b09f6f660ab873e0d328ea959ea8253532b605b/tools/hia_keyword_compiler_admission.py)、[builder](https://github.com/TrillionniumFoundation/Hepta/blob/8b09f6f660ab873e0d328ea959ea8253532b605b/tools/build_hia_core_json_cli.py)、[consumer](https://github.com/TrillionniumFoundation/Hepta/blob/8b09f6f660ab873e0d328ea959ea8253532b605b/hepta/hia_program_selfhost.py)。

operator pin 和 provenance 是身份准入，不是 consumer 独立重放全部 qualification 或机器码正确性证明。不得以裸 semantic image 代替完整 bundle，也不得把这个显式 producer 的实现说成全部 Python owner 已退休。[范围合同](https://github.com/TrillionniumFoundation/Hepta/blob/8b09f6f660ab873e0d328ea959ea8253532b605b/docs/HIA_KEYWORD_COMPILER_PRODUCER_V2.md)、[1,146 项同源与 R2 独立复核](evidence/fd4273-keyword-20261215/keyword-a8b-r2-independent-review.json)。

[Runtime PR #472](https://github.com/TrillionniumFoundation/hepta-runtime/pull/472) 固定 `cd828b0139bff7be183b8f614de28362eb5059b7`，在原 classic/shared/leaf/ARM/Typed 场景之外增加独立 keyword MCP session：安装真实 v2 worker，执行 import→verify→emit→encoding，保留原 owner/request/raw stdout，与公开 CLI 对象逐字节对照，经 C consumer 检查全部 256 个 `u8` 输入，再重启并回放原 completed 请求。回放必须保持原 response 和 owner，不重新执行原 emit；失败和 UNKNOWN 仍走原 cleanup。[场景源码](https://github.com/TrillionniumFoundation/hepta-runtime/blob/cd828b0139bff7be183b8f614de28362eb5059b7/tests/hia_native_helper_mcp_integration.py)。116 项 source-only 控制通过仅支持该接线的源级检查；真实新场景的资格由下述原 run 决定。

### 13.2 原 8b 运行：阶段成功与失败分别保留

| 原来源及阶段 | 原观测 | 可支持的结论 |
| --- | --- | --- |
| [8b push run 49468512765](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49468512765) cold | 122.314913728 秒；outer 11/11、nested 5,149；PASS | 该次原 cold 的有限资格；不替代 source/language gate |
| 同一 push 的 keyword qualification | 116.555514444 秒；nested 5,163/5,163、outer 5/5；原 180+3 秒预算内完成且 cleanup 完整 | 原完整 keyword bundle qualification PASS |
| 同一 push 的 v2 producer native 控制 | 5 项，5.348 秒，5/5；`PASS_NATIVE_KEYWORD_COMPILER_CONSUMER` | 该来源的 builder/consumer/安装资源等有限场景通过；没有 Runtime 新场景资格或生产部署 |
| 8b push/PR source，push language | 生成库存不一致，FAIL | 整体候选不能标全绿；原失败保留 |
| [8b PR run 49468624135](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49468624135) cold | 180.174684750 秒；38 phase 中完成 32；TIMEOUT/FAIL；原 owner cleanup 完整 | 超时是失败，清理完成单独记账；不拿 push 成功覆盖 |
| 本地 session 13067 | 开发态 source contract；controller 取消，exit 130；无原 owner terminal receipt | `CANCELLED`、cleanup `UNKNOWN`，不计为最终 8b 或 b32 的 native 资格 |

上述 5,149、5,163 和 5 项分别属于原 cold、keyword qualification、consumer 测试层级，不能相加成独立语言性质。push 与 PR cold 的 1,147 份导出身份相同，其中 1,146 是合同成员，另 1 份为合同自身；原 wall time 不同，但没有据此识别出某个硬件、调度或重复计算热点。三个原 ZIP 及原 owner/phase/readback 已保留，失败没有重试后覆盖。[原 push 阶段](evidence/fd4273-keyword-20261215/keyword-8b-push-readback.json)、[原 PR cold](evidence/fd4273-keyword-20261215/keyword-8b-pr-cold-readback.json)、[同源时间对照](evidence/fd4273-keyword-20261215/keyword-8b-cold-timing-comparison.json)、[原记录归档清单](evidence/fd4273-keyword-20261215/keyword-8b-original-readbacks-manifest.json)、[取消尝试的原记录](evidence/fd4273-keyword-20261215/keyword-a-local-cancelled-13067-archive.json)。

### 13.3 库存修复只更新两个生成字段

8b 的 support 声明已增加 `native_keyword_compiler_producer`，但 language coverage 仍保留旧语义投影摘要。后继 [`b32f8a1f90cee77c64b9caca076d99540c957d69`](https://github.com/TrillionniumFoundation/Hepta/commit/b32f8a1f90cee77c64b9caca076d99540c957d69) 相比 8b 仅更新两行：coverage 的 `source.semantic_support_sha256` 为 `74e4098634676b38cd28a00541a96c998acfdfcdb2b7d2239814f61bd12a8a19`；support 的 coverage 原字节摘要为 `cd857e9c0dd29010ca40f11af2ccf79ad3a76f4836831602764ffd347d6bd232`。[精确 diff](https://github.com/TrillionniumFoundation/Hepta/compare/8b09f6f660ab873e0d328ea959ea8253532b605b...b32f8a1f90cee77c64b9caca076d99540c957d69)。

原生成器先写 inventory，再写 contract；inventory 的语义投影排除 `source_identity`，故没有摘要循环。成员仍为 1,146，语义、预算、flags、实现字节和资格 claims 均未改变。原生成幂等及 contract 检查通过，20 项 source 控制以 24.764 秒通过（外层记录 25.174381520 秒）。这些是修复后的源级结果；改变过的来源身份仍须重新资格，不能继承 8b 的 native PASS。[两处字段独立复核](evidence/fd4273-keyword-20261215/keyword-inventory-metadata-repair-review.json)、[原 source 记录](evidence/fd4273-keyword-20261215/keyword-inventory-repair-source-controls.json)、[完整测试日志](evidence/fd4273-keyword-20261215/keyword-inventory-repair-source-controls.log)。

随后 [b32 原 push Core 49471749223](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49471749223) 的生成库存门通过，但 source job `152293558123` 的 673 项测试有 1 项失败：旧安装资源断言仍要求 `COMPILER_BUILD_FILES` 只有 Core-JSON packer，而已实现的包装还包含 keyword table、core、bundle packer。原记录为 `Ran 673 tests in 431.087s; FAILED (failures=1)`。先前 20 项局部控制通过不能替代这次全 source 门，也不能将 b32 标成完整候选通过。原 PR source 也因同一断言失败：673 项、891.619 秒、1 failure；两份 formal 和 NDU 原运行则成功，所有原终态分别保留。[完整终态清单](evidence/fd4273-keyword-20261215/keyword-b32-ci-terminal-summary.json)。

同一 b32 push 的原 keyword 阶段独立成功：outer 5/5、nested 5,163/5,163，nested wall 156.383644231 秒；owner 在原 180+3 秒门内正常返回，cleanup 完整，观测 0.007660181 秒。5 项 native consumer 观察保留原输入，实际 v2 manifest 绑定 b32 source contract，完整 B3 bundle 为 749,843 字节、SHA-256 `0247bbbe900861a3289cc4670dd8da43fad783941a6d4bc5320bbd235cebd0c7`。这是原 keyword/consumer 阶段成功，不是 Runtime 新 MCP 场景或整轮 Core 成功。[原 b32 阶段读回](evidence/fd4273-keyword-20261215/keyword-b32-original-positive-readback.json)。

[b32 原 PR Core 49471758664](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49471758664) 的 cold 另为 180.197487270 秒超时：32/38 已封存阶段，原 owner cleanup 完整，观测 0.050034453 秒。push 的阶段成功不覆盖这次 PR 失败。原 PR ZIP 与下节 W2 ZIP 均完整留存。[原失败归档回执](evidence/fd4273-keyword-20261215/keyword-b32-w2-original-failure-archives.json)。

同一 b32 push 的原 native job `152293557649` 后续也正式失败：`Native applications and actual Core memory controls` 的 292 项测试以 361.539 秒完成，其中唯一失败仍是上述 `installed_resources.py:128` 旧资源单项断言。此前原 language、自举执行及 leaf 阶段成功，但 step 20 以后的 native 门没有继续取得资格。e71 对该断言的修复同时覆盖这两个原失败位置，不能把后继修复追认为 b32 全门成功。[原始 job 日志与来源记录](evidence/fd4273-keyword-20261215/keyword-b32-original-logs.tar.xz)。

### 13.4 新精确配对的原终态：cold 超时，integration HOLD

| 角色 | 固定 commit | tree |
| --- | --- | --- |
| Hepta 实际源码 H | `b32f8a1f90cee77c64b9caca076d99540c957d69` | `70686b9781897c19a05ca4617e63111f2b674a88` |
| Runtime 实际源码 R | `cd828b0139bff7be183b8f614de28362eb5059b7` | `ce97d05b32852441b47e19a042129228bce62c82` |
| 独立编排 W | `aa6a1e9ebb54de9a92b3dc1ad1c1ee6810e17507` | `8198a23c612259298c14e5fa6b8665a13694abc3` |

W 以 H 为 parent，仅新增 [`.github/workflows/hia-keyword-runtime-exact-pair.yml`](https://github.com/TrillionniumFoundation/Hepta/blob/aa6a1e9ebb54de9a92b3dc1ad1c1ee6810e17507/.github/workflows/hia-keyword-runtime-exact-pair.yml)。独立静态比对确认原 17 步均保留，runner、actions/依赖认证、Typed 参数与原期限不放宽；新门禁要求原 117 项和新增 6 项合计 123 个 check 均为 true，并读回原 v2 manifest、完整 bundle、原 owner/replay 和 cleanup，最终全部阶段成功才允许 PASS。[独立 workflow 复核](evidence/fd4273-keyword-20261215/keyword-w2-static-review-summary.json)。

**[原 run 49471813877](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49471813877)、attempt 1 已正式结束为 failure，阶段报告为 HOLD。** cold 原 wall 为 180.173686671 秒，outer 6/11；owner `QUALIFICATION_TIMEOUT`、returncode −9，180 秒资格与 3 秒清理门未改变。cleanup 完整，观测 0.045517439 秒，leader 已回收、ECHILD 已确认、无残留直接子进程或清理错误。原 phase-index/完整封存为 33/38；另有 3 份 worker PASS 报告但未完成封存，合计 36 份 worker 报告。它们不能补算成完整 38 阶段或总资格成功。

独立只读复核原 ZIP 的 4,518 项且无重名，1,147 份导出共 40,915,549 字节全部匹配固定 b32 Git blob 与报告，其中 1,146 是 source contract 成员、另 1 份为合同自身；它们与 b32 PR cold 的源清单相同。原 B1/B2/B3、M1/M2/M3 的输入、完整 1 MiB 输出、生成 image、前代 image、request/receipt 与 runner 摘要绑定全部匹配。六代原字节存在与总 qualification 超时可以同时成立，不能把前者代替后者。

独立 language 阶段 1,242/1,242 通过，wall 106.145372751 秒；它声明的 compiler 全正确性、有限样例覆盖所有输入及全语言自举三项强结论均为 false。keyword qualification、三项 Typed gate 和 keyword scene readback 均 skipped。integration 原错误明确是 `admit_cold_compiler` 拒绝未完成的 cold，`checks={}`、`transport_sessions=[]`、`cleanup_errors=[]`；本次没有启动新 keyword MCP 会话，也没有该场景的实际 owner、consumer 或 completed replay 资格。

原 ZIP 为 70,035,459 字节，SHA-256 `4fc07cdecc55b837255f1141bfe3aaa34b663b4e560f2de3b8bdbe1effb2b7da`。这些原始记录支持“前置资格失败导致新场景未执行”，不支持将失败归因于 keyword MCP 实现本身；也没有仅凭 wall time 建立硬件或重复计算热点的单一因果解释。[完整独立原件读回](evidence/fd4273-keyword-20261215/keyword-w2-original-artifact-readback.json)。

### 13.5 资源闭集断言后继：源级修复完成，完整资格另计

后继 [`e71c27caf97847c8b0442f8edc25177c8ba455e8`](https://github.com/TrillionniumFoundation/Hepta/commit/e71c27caf97847c8b0442f8edc25177c8ba455e8)，tree `d5b373dc82c551bfe5702a096c99fd3a616869c1`，parent 为 b32，仅修改安装资源测试的精确有序四项断言及 source contract 中该测试文件的摘要。其余资源角色、集合互斥、sdist/RESOURCES 和 classic v1 绑定均保持；没有修改编译实现、native 程序、flags 或预算。[固定 diff](https://github.com/TrillionniumFoundation/Hepta/compare/b32f8a1f90cee77c64b9caca076d99540c957d69...e71c27caf97847c8b0442f8edc25177c8ba455e8)。

原 inventory 重新生成保持相同摘要，contract 检查及再次生成幂等通过；原 25 项 source 控制为 21.363 秒、0 skip、PASS。新 contract 为 `4ccfeb7769d95d1911ddc6cd4b6f84e88dc066a547a484c39ad6366a1d667990`，成员仍为 1,146。远端 commit/tree/parent 与两文件 diff 已独立核对；这些结果只关闭旧断言与实际包装不一致的问题，不把 8b/b32 的原阶段成功或 W2 原失败重新标成 e71 的运行结果。[独立收口复核](evidence/fd4273-keyword-20261215/keyword-a3-resource-repair-review.json)。

128-function 等 compiler 容量上限、Typed 生产生命周期、完整 native ownership、全设备交付、一般性能与绝对安全目标仍然开放；新源码完整原门和实际 MCP 场景还须各自取得可复核证据。

本节 CI 状态只对应记录时点。后续完整运行、源码合并、实际部署及最终 PASS/HOLD 状态以[配套结果清单](HIA_ARCHITECTURE_AUDIT_20261214_FD4273_RESULTS.json)为准；任何后继成功都不重标记167e21a的初始证明、c9f3ca8的原性能实验或先前超时失败。

## 十四、补充：不继承对话历史的公开 CLI 首次使用试验

为弥补第 4 节探索性试用的输入边界，本轮另启动 `fork_turns=none` 的独立 Agent。它只获得公开 CLI 路径、四个目标与数学任务，允许阅读由 help/discovery 明确指出的公开文档，禁止读取实现、测试、审计、方法文档及其他 Agent 工作。它实际使用 help、capabilities、v8 opcode catalog，以及 capabilities 明确指向的 selfhost support contract；没有读取例子文件。这是遵守程序性知识边界的观察，不是操作系统隔离，也无法排除模型既有预训练知识。

固定来源为 Hepta `b32f8a1f90cee77c64b9caca076d99540c957d69`。root 在试验前逐文件核对 Git blob，事后核对 3,376 个 Git 文件原字节均未变化。父进程导入 owner 时产生的一份 Python cache 另行记录，并与对应固定源文件的独立编译代码对象相符。工具使用受限到 20 次调用，每次单独保留原 stdout/stderr、请求和 process-owner receipt，30 秒执行、3 秒清理；不与 cold qualification 的 180+3 门混算。

任务是编写一个 `mix(x: u32) -> u32`，满足 `y = (29*x + 0x9e3779b9) mod 2^32`。Agent 用 15 次公开 CLI 调用完成：8 次发现/help、3 次验证（两次格式错误后成功）、4 次对象生成。两份错误稿和原诊断保留：第一次 block 应使用 `id/ops/params/term`，第二次 instruction 应使用 `args/attrs/op/out`。所有 15 个原 owner 均确认清理完成。参与者报告中两组并行发现调用（2/3、4/5）的叙述序号与记录分配顺序不同，完整读回采用原 owner 的顺序，没有改写原报告。

| 同一 Core 的目标 | 明确 backend | 原对象字节数 | 本轮实际执行范围 |
| --- | --- | ---: | --- |
| Linux x86-64 | `native` | 1,024 | root 后续用独立 C 调用者链接原对象并执行 |
| Linux AArch64 | `aarch64-direct` | 1,088 | 对象生成及 ELF64/AArch64 头部读回；未执行 |
| macOS arm64 | `macos-arm64-scalar-object-hosted` | 518 | 对象生成及 Mach-O64/arm64 头部读回；未执行 |
| Android arm64 | `android-arm64-scalar-object-hosted` | 856 | 对象生成及 ELF64/AArch64 头部读回；未执行 |

公开 verifier 与四个 build 的规范化 Core 摘要均为 `0da330ce20148834c6c7c9c47dd89112df911727f0b607e70d2a98ebf3ddc000`。最终源文件原字节摘要另为 `bcb59864c81fa85eb513b8259ba8d3bbe7328a69f1bcb4228a6ab52426f8c31e`。不能把规范化摘要与原文件摘要混为一项。四个对象的实际字节数、SHA-256 与各自原 build receipt 一致；不同 ABI 产出不同对象。

root 的后续 Linux x86-64 观察独立于参与者的 15 次调用：GCC 只用于编译数学 oracle 的 C 调用者并链接原 HIA 对象，没有替代 HIA 生成函数。原对象通过 12 个边界值及 4,096 个确定性 xorshift 输入，共 4,108 次结果比较，原调用者退出 0，编译/执行 owner 均正常结束且清理完整。该观察不是穷举全部 2^32 输入、机器码等价性证明或性能试验。ARM 对象没有执行；此入口是固定 checkout 的 hosted CLI，不是 installed native CLI、keyword 自举 producer 或真实 MCP 会话。

这次观察支持“一名不继承本轮历史的 Agent 能从公开入口获得足够信息，写出小型便携 Core 并生成四种明确目标对象”的有限结论。两次错误暴露的是这条发现路径未直接提供完整 Core JSON 外层结构；不能据此声称仓库没有例子。已有 README、assembly 文档及 MCP 资源的可发现性应复用并改进，而不必先重写整套语法。

[原参与者报告](evidence/fd4273-keyword-20261215/fresh-agent-b32-participant-report.json)、[独立读回与原生跟进](evidence/fd4273-keyword-20261215/fresh-agent-b32-readback.json)、[153 项原始材料包](evidence/fd4273-keyword-20261215/fresh-agent-b32-original-evidence.tar.xz)、[材料清单](evidence/fd4273-keyword-20261215/fresh-agent-b32-original-evidence-manifest.json)。归档 SHA-256 为 `79f084e44e1b54df401e098afbb9cb05b56b9eac0c2fccb1fbb67a739d31c952`，256,300 字节；包含原命令、错误稿、最终源、四对象、完整 owner 记录及独立 C 调用者。完整固定仓库由 Git 重现，逐文件原清单在包内。

上述首次使用材料另经独立只读复核：153 个原成员、3,376 份固定源、15 份 owner/request 及四对象摘要一致；原 C 调用者的静态反汇编也保留实际 `mix` 调用和失败分支。没有重复运行参与者程序或资格测试。[独立复核](evidence/fd4273-keyword-20261215/fresh-agent-b32-independent-review.json)。

### 补充回归记录：Runtime R2 的原 audited 工作流

[Runtime 原 audited run 49470489469](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49470489469)，attempt 1，已成功。实际检出的 Hepta 是工作流原固定 `dafd797f12c3175241d5977166a243db51b2cea7`，Runtime 为 `cd828b0139bff7be183b8f614de28362eb5059b7`；artifact 名字中的 `fea32c50…` 是 PR merge preview，不是此次 Runtime checkout 身份。

原八个阶段全部成功：cold outer 11/11、nested 5,049/5,049、178.670945847 秒，在原 180+3 门内完成，cleanup 完整；language 1,242/1,242；原 MCP/native integration 117/117、2,581.144321424 秒、27 个 transport sessions、cleanup errors 为空。这个旧固定来源的 nested 数为 5,049，不能套用 f9 的 5,149。完整 ZIP 原字节 SHA-256 与 API 一致，1,135 份导出共 40,211,860 字节逐一匹配原 source manifest 和固定 Git blob。

这支持 R2 在原 audited 场景中的回归结果；该次没有请求新 `selfhost_keyword_object`，不能替代 b32/e71 新 keyword 精确配对的 123-check 门，也不重标记旧 Runtime 70ff 的历史失败。原报告明确是实际 stdio MCP 经 runner 内 loopback OpenSSH，未部署用户设备，worker JSON/journal 仍 hosted。Runtime binary 摘要被记录，但其二进制原字节不在本次离线复核范围。完整 Rust exact-head/prospective CI 的结果仍须另计。[原件读回](evidence/fd4273-keyword-20261215/runtime-r2-audited-original-readback.json)、[原件归档回执](evidence/fd4273-keyword-20261215/runtime-r2-and-b32-cold-original-archives.json)。
