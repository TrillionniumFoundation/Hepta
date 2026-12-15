# HIA：语言独立性、自托管与跨平台职责矩阵

## R57 当前已核结果

已完成的真实 MCP 验收绑定 [Hepta 4e49ae94](https://github.com/TrillionniumFoundation/Hepta/commit/4e49ae94601dfc000218a929ac12c354da412134) 与 [Runtime 85be54b0](https://github.com/TrillionniumFoundation/hepta-runtime/commit/85be54b00fbe151c7bae272e3cd63dda5ca372c2)。CI157 的 151 个选中单元测试全部通过、零跳过；三个场景各自的 18／41／15 项断言全真，实际调用 11 项 HIA 工具。冷启动 11 项及语言覆盖 1,242 项分别通过；两个有限自举执行方案各覆盖全部 256 个 u8 输入。Worker 的 JSON／日志层仍使用 Python，compiler-owned 完整 f0 与 complete-pipeline source 场景仍是编译对象边界。三份大报告的完整正文和所选原件已核，不把归档全部 8,272 个成员声称为已独立完成语义审计。[真实 MCP 原件复核](audit/evidence/v38/r57-ci157-real-mcp-root-review.json)

Runtime 的四项 HIA 合同矩阵全部通过：两个 default 模式各 193 项、两个 c703 模式各 179 项，共 744 次观察、193 个不同测试 ID，零选中失败／跳过。该提交普通 Rust CI159 也已成功结束：all-features／no-default-features 分别 2,885／2,840 次通过，去重为 2,887 个 binary/test ID；分别报告 46／34 次跳过。34 组 Python 共 952 次观察，951 通过、1 跳过，其中 742 个可逐名核对。23 段实际 shell 命令与冻结工作流逐字相等。三个原始 artifact、43 个完整成员核对了取消与同 owner 恢复、stderr 背压回复及有限 ZIP 结构检查。[矩阵](audit/evidence/v38/r57-runtime85be-contract-matrix.json)、[CI159](audit/evidence/v38/r57-ci159-runtime-root-review.json)、[artifact 复核](audit/evidence/v38/r57-ci159-artifact-root-review.json)

[Hepta 70bcd773](https://github.com/TrillionniumFoundation/Hepta/commit/70bcd773ce063419eee533abfd3532efb2356e19) 自身完整 Source 已在 CI158 通过：17 组、1,059 个不同测试 ID、零跳过。CI154 的 selected 证明链也已通过：Source29、证据检查7，以及九次 Lean 检查中预期的五接受／四拒绝。独立复核重建了实际 Lean 输入、真实 Core／SSA 绑定及全部九次检查。它证明限定程序在明确模型中的性质，不扩展为整个 Python 实现或物理 ISA 的正确性。该提交自己的 Native CI156 在原 180 秒 keyword 总限额内超时，失败保留。原归档已定位相邻重复源码扫描；四路径修复候选 7f5566b1 已双审，保持全部 38 阶段、两 worker、固定点、前后来源验证和原限额。正式生成载体 b50c4b10 的十条官方命令全部成功，两轮及最终的五份派生正文逐字相同；随后 Source8 因测试夹具漏接原 PROFILES 常量报 10 项 NameError，原失败及缺少 after-tests 映射的证据 HOLD 保留。夹具修复 [f5b629c1](https://github.com/TrillionniumFoundation/hepta-runtime/commit/f5b629c1077c1ebcb0f78c92f352ee8d3205151f) 已双审并发布，仅恢复受原源码 AST 约束的常量绑定和相关身份；产品源码、八方法、两轮生成及限额均不变，等待新提交自己的结果。[首次失败](audit/evidence/v38/r57-ci162-generation-failure-root-review.json)、[夹具后继](audit/evidence/v38/r57-native-scan-r2-publication.json)[Source](audit/evidence/v38/r57-ci158-source-root-review.json)、[证明 Root](audit/evidence/v38/r57-ci154-selected-proof-root-review.json)、[证明独审](audit/evidence/v38/r57-ci154-selected-proof-peer.json)

与 main 的接口冲突已实现为 [bd5874cc](https://github.com/TrillionniumFoundation/Hepta/commit/bd5874ccb94fd4419ce6555224d269672c9d0ac2)：以 de567cf3 为唯一父，13 个路径改变，3,415 个原叶及全部 1,142 项 SUPPORT authority 保持；来源闭包和新的五字段输出均已接合。新提交自己的 Formal CI160 已通过 152 个不同测试、零跳过，八段命令与该提交的工作流逐字相等；selected CI161 的 Source29、证据7及九次 Lean 中五接受／四预期拒绝也已通过，96 份完整原件与 3,428 叶完整 Git 树已核。Source／Native 仍须各自终态，旧提交结果不转授。[自身 Formal](audit/evidence/v38/r57-ci160-main-formal-root-review.json)、[自身 selected](audit/evidence/v38/r57-ci161-main-selected-root-review.json)[移植复核](audit/evidence/v38/r57-selected-main-port-root-review.json)、[发布](audit/evidence/v38/r57-selected-main-port-publication.json)

Android R4 的浮点 timeout 被 API 拒绝，历史链接和目标执行次数仍为零。R5 对请求剩余 timeout 取整数下界，12 项 Source 控制和独审后，唯一一次实际运行的五阶段均成功。两个准备阶段先于原 120 秒验收时钟；链接／部署／执行在不重置时钟的 57.535 秒内验收，8 个实际 C ABI 返回值匹配。结束后的原件回读错误及 EVIDENCE_HOLD_AFTER_FINITE_OBSERVATION 保留；独立保存恢复已完成，3,327,172 B 完整状态从保存端逐字回读相同。Root 的 1,672 项数据核对及独审核到全部 89 份阶段原件、13 次内部捕获和 7,192 B 最终文件与手机前后完整回读相同；恢复没有重跑链接、ADB 或目标。[R4](audit/evidence/v38/r57-android-r4-hold-root-review.json)、[R5 修复](audit/evidence/v38/r57-android-r5-source-root-review.json)、[R5 原件与恢复 Root](audit/evidence/v38/r57-android-r5-actual-root-review.json)、[独审](audit/evidence/v38/r57-android-r5-actual-peer.json)

ARM64 固定对象的实际五项证明已通过并经 Root 独立复核：一项 SAT 非空性、四项 UNSAT，完整 172 B／43 指令与原 864 B ET_REL 对象绑定，owner／worker／outer 均为 0，13 份 owner 原件齐全。实际捕获 2.3021994028240442 秒。它只覆盖原 Python／Z3 模型中的固定对象；R5 的最终 PIE 中完整函数仍为相同 172 B，八处实际 C 调用和动态重定位不覆盖函数均由独立 ELF 解析核实；这项文件绑定尚不等于 PIE／ET_DYN 装载内存、C 调用方或整个进程的语义证明。[实际对象证明](audit/evidence/v38/r57-arm64-actual-root-review.json)

整套 Core／Worker 自托管和逐设备交付仍有具体缺口。高性能以明确工作负载、设备和全部成本下的净收益验收；无条件绝对安全、对所有程序普遍超过 Rust／C++ 不作为可保证关闭的工程结论。

下文的 b602、R53 至 R56 段落是各自封存时点的源码与证据记录；其中“当前”“待”不能覆盖本节的新终态。历史失败和原预算保留。

**HIA 有自己的显式语法、Core 数据模型、类型及 effects/ownership 规则；实现这些规则的程序使用 Python、Rust 或 HIA，不改变输入语言的身份。** `.hepta` 是文件后缀，`hia-asm.v1` 是显式汇编语法；JSON Core 是结构化输入表示。两者都不能与“宿主实现语言”混为一谈。

下表保留 Hepta `1f8f4cc5…` 到 `4d3e67af…` 的逐项职责来源；其正式派生版本为 `b6020051…`。后继 `5be8e307…` 只修改 pipeline 保管工具和专项测试，该轮Runtime修复为 `a4b8afc5…`。b602 自身 Source 1,027 个唯一测试及 Formal154 已通过；同源 common CI114 则在原180秒 cold预算内未完成，后续MCP场景跳过。Source、Formal、Native、共同MCP、安装身份分别验收。CI116已实际正式生成R2对应SUPPORT，十条命令通过、两轮完整结果一致；其结果不授予完整Core或新Native资格。最新推进及原件见 [CURRENT](CURRENT.md)。

| 职责 | `1f8` 的实际实现与范围 | `4d3` 变化及尚缺边界 | 不可变源码 |
|---|---|---|---|
| **1. 输入语法与表示** | Python 前端解析 `hia-asm.v1` 的显式 primitive v6/v7/v8，交给同一 Core 准入；类型、effects、CFG、整数模式均须写明。JSON Core 不是 Python 程序。 | CLI 新增按声明头一次选择 assembly/JSON，失败不换语法重试；没有因此把全部语法前端改为 HIA。 | [hia_agent_assembly.py][assembly]；[新 cli.py][cli] |
| **2. 类型、effects、资源与 SSA 准入** | `verify_program` 保留全程序/CFG 检查；可显式选择原 HIA admission 等组件，宿主仍负责解码、来源/owner 选择和结果封装。 | 此准入正文保持；原 HIA 组件不能自动代表所有版本、所有组合路径和宿主桥已整体退役。 | [hia_program.py][program]；[core_admission.hepta][admission] |
| **3. Composite → primitive Core lowering** | Python elaborator 展开结构类型、枚举、协作式任务等；存在显式选取的 HIA composite 组件。生成的 primitive 程序仍重新进入完整准入。 | 没有取消第二次检查；尚不能将若干原生 lowering 组件等同于全部 composite/Core 编译链自托管。 | [hia_program_composite.py][composite]；[composite_function_admit.hepta][comp_hia] |
| **4. 指令选择、寄存器与 ABI 映射** | 直接 x86 后端默认分配栈槽，也支持独立检查的 `value_registers` 计划；负责调用约定、保存寄存器、边参数搬运和分支回填。另有显式 HIA lowering 选择路径。 | 核心生产者保持。即使 Agent 提供优化计划，这些确定性映射、冲突检查及 ABI 正确性责任仍由后端承担。 | [hia_program_native.py][native]；[hia_core_lowering_selection.py][lowering] |
| **5. 机器指令编码** | `Code` 与 ELF writer 可直接产生 x86-64 对象，不经过 LLVM 或外部汇编器；另有 HIA machine-encoding 组件。 | “没有外部汇编器进程”不消除编码、位宽、跳转偏移、重定位等工作，也不构成全后端正确性证明。 | [hia_machine_x64.py][x64]；[machine_encoding.hepta][encoding] |
| **6. 对象、链接、装载与运行** | 对象可直接写出；直接 x86 的 shared 路线调用 `ld`/C linker driver。另有受限 HIA 静态链接器。系统 loader、libc、内核和硬件仍是运行环境。 | 产物收据明确区分 emitted 与 executed，并保留可信环境假设。生成 ELF、链接 ELF、装载运行分别需要证据，不能互相替代。 | [hia_machine_elf.py][elf]；[hia_program_native.py][native]；[elf_static_linker.hepta][static_link] |
| **7. 有限编译器固定点** | HIA 的 `selfhost.hepta` 和冷启动资格程序检查指定源/边界下的代际结果；既有原件的 `B1=B2=B3` 只证明那次绑定源与编译链的字节固定点。 | 这两个源文件保持。固定点不覆盖全部 Core 输入、所有 opcode/ABI 或完整冷门的其余检查，也不证明 Python/Rust 构建与保管组件已移除。 | [selfhost.hepta][selfhost]；[qualify_hia_selfhost.py][cold] |
| **8. 固定 f0 的 compiler-owned 路径** | 固定历史 AFE fixture 的原 125 函数闭包；与活跃编译器源分开。3 个有界 buffer、完整 workspace/provenance、独立 Core 准入及 owned adapter 仍参与。 | helper/adapter 保持；小输入、完整历史输入、当前活跃源及不同 oracle 必须分别验收。固定 f0 的编译/执行结果不能转成整套 Core 自托管结论。 | [历史 fixture][fixture]；[hia_compiler_resource_workspace_v2.py][workspace]；[hia_compiler_owned_adapter.py][adapter] |
| **9. Agent Runtime 与权限** | Rust Runtime 管 MCP、安装/权限与 durable owner 的请求/重放/终态关联；Python service/worker 调用已选 HIA 领域实现。compiler-owned source 路线只授予固定编译与未执行产物。 | `4d3` 不把发现字段变成 Runtime 自动选择。编译时运行原生 owner，不等于授予生成目标执行、evaluate/adopt/rollback；语言独立也不等于 Agent 宿主退役。 | [Rust hia_provider.rs][provider]；[hia_agent_service.py][service]；[hia_agent_worker.py][worker] |
| **10. 五个公开 build profile** | 已有五个 backend selector：`native`、`selfhost` 均针对 Linux x86-64；`aarch64-direct` 针对 Linux AArch64；另有 macOS ARM64、Android AArch64 的 hosted scalar-object 路线。 | 新 `build_profiles()` 统一发现实际参数与限制，未新增五套完备平台。后两者限 primitive v8、单块函数、u8/u32/u64 wrapping 标量等；同一 Core 只有落在各后端交集内才能谈源码复用，仍须分别验 ABI/对象/设备执行。 | [原 hia_core_api.py][core_old]；[新 hia_core_api.py][core_new]；[新 hia_routes.py][routes] |
| **11. 独立验证与可信基础** | selected Formal 将固定 Core、SSA/register mapping 和实际 Lean 证据关联；Safe Core 使用限定 Python/Z3 模型，验证范围有明确边界。 | 新增 selected certificate 到实际 final ELF 解码模型的第六 SMT 义务及字节负控。4d3 同源 Formal 的正例完成六项查询；字节负例在原第五项 SAT 后拒绝，第六项未执行。同次58件原件已由 Root 与独立审阅者逐项接合。此结果仍限于固定程序、mapping及机器模型，不能宣称完整 ISA refinement、所有输入／平台的绝对安全或无需可信检查器。 | [qualify_hia_selected_formal.py][selected]；[新 hia_selected_machine_validation.py][machine_check]；[新 hia_safe_core.py][safe] |

**性能边界：** `1f8` 的 [compact reference JSON 修复][compact] 只在两个输出点使用紧凑完整编码；已做语义等价 Source 控制，尚无可归因于该修复的实测性能收益。直接机器码也不自动表示全局更快：应在相同程序语义、目标和预算下，分别比较冷构建、完整验证/owner/归档成本及生成程序运行成本。既有 180 秒与双 worker 边界不因此放宽。

**验收边界：** 全 Core 自托管、Agent 无 Python 交付和多个目标平台的执行资格是不同目标。已有固定点、固定 f0、某个平台对象或有限证明，都不能代替其余目标；`4d3` 新发现描述中 `native_execution_qualified`、`backend_refinement_proved`、`whole_native_delivery_qualified` 也仍明确为 `false`。

[assembly]: https://github.com/TrillionniumFoundation/Hepta/blob/1f8f4cc5d6eff42dd951c3b09eee404b0c23f13b/hepta/hia_agent_assembly.py
[cli]: https://github.com/TrillionniumFoundation/Hepta/blob/4d3e67afd390eef77a48da6e2dd1428a1def8e0a/hepta/cli.py
[program]: https://github.com/TrillionniumFoundation/Hepta/blob/1f8f4cc5d6eff42dd951c3b09eee404b0c23f13b/hepta/hia_program.py
[admission]: https://github.com/TrillionniumFoundation/Hepta/blob/1f8f4cc5d6eff42dd951c3b09eee404b0c23f13b/examples/hia_bootstrap/core_admission.hepta
[composite]: https://github.com/TrillionniumFoundation/Hepta/blob/1f8f4cc5d6eff42dd951c3b09eee404b0c23f13b/hepta/hia_program_composite.py
[comp_hia]: https://github.com/TrillionniumFoundation/Hepta/blob/1f8f4cc5d6eff42dd951c3b09eee404b0c23f13b/examples/hia_bootstrap/composite_function_admit.hepta
[native]: https://github.com/TrillionniumFoundation/Hepta/blob/1f8f4cc5d6eff42dd951c3b09eee404b0c23f13b/hepta/hia_program_native.py
[lowering]: https://github.com/TrillionniumFoundation/Hepta/blob/1f8f4cc5d6eff42dd951c3b09eee404b0c23f13b/hepta/hia_core_lowering_selection.py
[x64]: https://github.com/TrillionniumFoundation/Hepta/blob/1f8f4cc5d6eff42dd951c3b09eee404b0c23f13b/hepta/hia_machine_x64.py
[encoding]: https://github.com/TrillionniumFoundation/Hepta/blob/1f8f4cc5d6eff42dd951c3b09eee404b0c23f13b/examples/hia_bootstrap/machine_encoding.hepta
[elf]: https://github.com/TrillionniumFoundation/Hepta/blob/1f8f4cc5d6eff42dd951c3b09eee404b0c23f13b/hepta/hia_machine_elf.py
[static_link]: https://github.com/TrillionniumFoundation/Hepta/blob/1f8f4cc5d6eff42dd951c3b09eee404b0c23f13b/examples/hia_bootstrap/elf_static_linker.hepta
[selfhost]: https://github.com/TrillionniumFoundation/Hepta/blob/1f8f4cc5d6eff42dd951c3b09eee404b0c23f13b/examples/hia_bootstrap/selfhost.hepta
[cold]: https://github.com/TrillionniumFoundation/Hepta/blob/1f8f4cc5d6eff42dd951c3b09eee404b0c23f13b/tools/qualify_hia_selfhost.py
[fixture]: https://github.com/TrillionniumFoundation/Hepta/blob/1f8f4cc5d6eff42dd951c3b09eee404b0c23f13b/tests/fixtures/hia_selfhost_original_afe63724.hepta
[workspace]: https://github.com/TrillionniumFoundation/Hepta/blob/1f8f4cc5d6eff42dd951c3b09eee404b0c23f13b/tools/hia_compiler_resource_workspace_v2.py
[adapter]: https://github.com/TrillionniumFoundation/Hepta/blob/1f8f4cc5d6eff42dd951c3b09eee404b0c23f13b/tests/hia_compiler_owned_adapter.py
[provider]: https://github.com/TrillionniumFoundation/hepta-runtime/blob/adfc83befbde4598ca7b1fef492f8ac7b7470304/src/mcp/hia_provider.rs
[service]: https://github.com/TrillionniumFoundation/Hepta/blob/1f8f4cc5d6eff42dd951c3b09eee404b0c23f13b/hepta/hia_agent_service.py
[worker]: https://github.com/TrillionniumFoundation/Hepta/blob/1f8f4cc5d6eff42dd951c3b09eee404b0c23f13b/hepta/hia_agent_worker.py
[core_old]: https://github.com/TrillionniumFoundation/Hepta/blob/1f8f4cc5d6eff42dd951c3b09eee404b0c23f13b/hepta/hia_core_api.py
[core_new]: https://github.com/TrillionniumFoundation/Hepta/blob/4d3e67afd390eef77a48da6e2dd1428a1def8e0a/hepta/hia_core_api.py
[routes]: https://github.com/TrillionniumFoundation/Hepta/blob/4d3e67afd390eef77a48da6e2dd1428a1def8e0a/hepta/hia_routes.py
[selected]: https://github.com/TrillionniumFoundation/Hepta/blob/1f8f4cc5d6eff42dd951c3b09eee404b0c23f13b/tools/qualify_hia_selected_formal.py
[machine_check]: https://github.com/TrillionniumFoundation/Hepta/blob/4d3e67afd390eef77a48da6e2dd1428a1def8e0a/tools/hia_selected_machine_validation.py
[safe]: https://github.com/TrillionniumFoundation/Hepta/blob/4d3e67afd390eef77a48da6e2dd1428a1def8e0a/hepta/hia_safe_core.py
[compact]: https://github.com/TrillionniumFoundation/Hepta/blob/1f8f4cc5d6eff42dd951c3b09eee404b0c23f13b/tools/hia_selfhost_references.py

## 4d3／b602实际结果更新（历史时点）

[4d3 Formal 作业](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49481691356)确认 154 个唯一测试通过，包括新增六查询正例及字节负例。同次 58 件原件已由 Root 与独立审阅者完整核对，将实际 Core、mapping、certificate、Lean 输入及结果、六项正例查询与五项负例查询接到最终 ELF。负例第五项 SAT 后拒绝，第六项未执行，权限与可信基础边界保留。[独立原件复核](audit/evidence/v38/ci108-selected-peer-review.md)

该提交 Source 与 Native 曾被过期 SUPPORT 前置拒绝。正式两轮生成实际通过，后继 [b602](https://github.com/TrillionniumFoundation/Hepta/commit/b6020051d146601d8ba2a270f9d0f76c0331ec47)只发布生成的 SUPPORT，1,206 源身份逐项接合；后继仍须取得自身三门。固定 f0、完整 Core、自举固定点和 Runtime 宿主分别属于表内各项职责，未合并为一种资格。

## R53：边界修复与公开接线

R2将既有workspace pipeline的有界读入、固定FD、原进程清理、同一绝对期限及独占发布/最终回读补齐；专项Source9通过。该修复是宿主操作系统边界的改进，不改变HIA算法，也不能计为又一部分HIA语言已自托管。[R2复核](audit/evidence/v38/pipeline-r2-root-review.json)

显式公开 producer 正另行接入：primitive-v8单模块Core、source-export、独立manifest SHA、Linux x64对象输出，原五profile维持原合同。此条入口的Source、实际Native构建、安装版和MCP接线分别记录；当前不得从新函数名称推断已完成整套Core或默认Agent迁移。

现有安装服务的实际只读发现已经返回语言/目标/后端合同，但其catalog、worker、backend尚未与本次审计来源join；[真实读取投影](audit/evidence/v38/installed-mcp-and-lan-readonly-observation.json)不构成当前代码的部署收据。

R54：公开API/child I/O的Source14通过，CI119实际生成已发布86b，86b Formal154通过；该版组合Source失败的进程导入冲突已在37fa修正。CI122两轮产物逐字一致，但Agent Source8原120秒超时，前5项ok不能授予整组资格。37fa/Runtime948397的接线、正式派生、源码测试、实际Native、真实MCP与安装迁移分别验收；上述结果没有关闭完整Core、默认路线和多平台职责缺口。[最新状态](CURRENT.md)、[CI121](audit/evidence/v38/ci121-86b-source-root-review.json)、[CI122](audit/evidence/v38/ci122-source8-root-review.json)
## R55 职责更新（历史时点）

公开pipeline已有API、Agent、Rust provider与限定Source8/Native1实测。014725仅修复旧测试，2eed仅发布正式SUPPORT；生产拒绝守卫未放宽。Runtime58f0只发布官方family。语言独立、有限编译器自托管、默认产品链、宿主支撑与每平台执行仍分别验收。[当前总表](CURRENT.md)、[CI134修复](audit/evidence/v38/ci134-test-fixture-repair-root-review.json)

## R56：实现、实际验收与证明各自承担什么

R56产品基线是4e49／58f0，旧MCP载体22394仅改工作流，当前已发布的验收后继为85be；另行静态审阅的main已到de567cf3／ba536，跨文件接口冲突未合并。CI141两轮官方生成与Source8、CI143完整普通Source均已真实通过；真实MCP已在CI148取消，部分场景通过不覆盖取消，结论不互相转授。[CI148](audit/evidence/v38/r56-ci148-mcp-cancelled-root-review.json)[CI143](audit/evidence/v38/r56-ci143-4e49-full-source-root-review.json) 以下责任不因一个门成功而相互取消。[当前来源](audit/evidence/v38/r56-current-pair-admission.json)、[实际生成](audit/evidence/v38/r56-ci141-generation-source8-root-review.json)

| 责任层 | 本版可采用的证据 | 仍不能由它签发的结论 |
|---|---|---|
| 来源、输入与接口保管 | CI140 Source2的原2IDs通过；CI141 Source8的原8IDs通过，六份分页输入、实际工具／loaded身份及当前Agent来源分别核对 | Source控制不是真实MCP、目标执行或不可变宿主证明 |
| 普通Source整合 | CI143在4e49上完成17组1,059个唯一ID，包含聚合808和独立Source9／Agent8；89组件生成与315项wire检查分列 | Source、合约和生成检查不等于Native、形式化证明或真实远端执行 |
| 编译链实际执行 | 7e741的CI142 Native1完成fresh cold、原builder和公开API对象构建；cold11/11也有该作业的实际日志 | 生成对象未执行；旧Native不授予当前4e49、安装worker或全Core资格 |
| 当前协议与重放 | 4e49／22394的前两份MCP摘要18／41项通过，包含新profile对象与重放检查 | CI148整作业取消，第三compiler-owned未完成；artifact未读，部分结果不能代填全作业或安装资格 |
| 运行环境与设备 | 固定799a的desktop／Mac C ABI八输入有完整原件；Android本轮准备失败 | 设备例子不证明全输入／所有平台，也不替代GPU/NPU、App API或当前安装 |
| 性能决策 | Agent可提出候选，确定性lowering实施所选计划，NDU可计入控制与证明成本 | 一次Source通过、少一次读取、较小对象或有限ABI成功都不是净性能优势 |

### 形式化段的准确连接

已完成的CI108保留同次58件selected原文：实际Core、mapping、证书数据、三次Lean调用、对象／最终ELF、正例六查询以及负例五查询。正例是第1项SAT与后5项UNSAT；负例第5项SAT形成反例并拒绝，第6项未执行，不能写成负例也通过六项证明。Lean与Python/Z3使用明确的模型和可信基础，机器检查器没有把Lean内核结果作为已消费的授权令牌；`Lean_kernel_result_consumed=false`的边界保持。既有抽象114项、register_safety的14项／272VM、初始化16项和生产selected桥各自记录，不相加为“全语言已证明”。[CI108完整接合](audit/evidence/v38/ci108-selected-peer-review.md)

这条selected x86链已超出只写抽象定理的阶段，连接到了实际编译和最终字节；它仍是所选实例与受限机器模型，不是整Python exporter、所有Core、完整ISA、loader或硬件的精化证明。CI142的Native日志也不能补成其大artifact中全部证明原文已重读。后续更广的编译正确性应明确扩展真实certificate判定、lowering和最终byte解码的关系，而不是把更多测试数当定理数。[CI142原件范围](audit/evidence/v38/r56-ci142-7e741-native-peer-review.json)

固定ARM对象载体已静态接合原公开CLI、261份源、15,000 ms总owner期限及五个原查询，当前还没有solver原终态。对象checker只适用于受限ET_REL；现有linked validator要求静态ET_EXEC，不能为Android动态ET_DYN／PIE签发证明。完整动态链接、加载和相关证明仍待，Python／A64模型及solver可信基础明确保留。[载体独审](audit/evidence/v38/r56-arm64-object-proof-controller-peer.json) Mac的固定C ABI八输入提供不同层次的运行证据，不消除该缺口。[Android准备边界](audit/evidence/v38/r56-android-r1-preparation-root-review.json)、[Mac原件独审](audit/evidence/v38/r56-mac-r2-peer-review.json)

当前最有价值的顺序是先接合正在运行的同源产品门，再扩大Core和机器证明域，并在语义成立后测完整性能成本。语言独立、编译器自托管、宿主支撑退役、证明覆盖与跨平台部署各有自己的关闭条件。

## R57 形式化连接与实际分工

70bc 的 selected 扩展已将固定 Core／SSA、命名输入绑定及模型桥接到真实 Lean 输入。CI154 九次实际检查取得预期五接受／四拒绝，Source29 和证据7 同时通过；Root 与独立审阅者重建并核对了九份输入及全部返回。正例不依赖 sorryAx；负例在预期绑定处失败。named／bridge 的 28／96 项 axiom 报告分别保留，不相加为通用定理数量。[Root](audit/evidence/v38/r57-ci154-selected-proof-root-review.json)、[独审](audit/evidence/v38/r57-ci154-selected-proof-peer.json)

该连接在规定的 u32 模运算程序和抽象模型中，对两个 32 位输入的全部 2^64 种组合表达性质；Python exporter／checker 的全部实现和物理 ISA 未自动成为 Lean 定理。bd587 已将接口与来源闭包移植到 de567 main；其自身 Formal152 与 selected 的 36 项测试、九次 Lean 检查已通过，Source／Native 另验。

原固定 ARM64 ET_REL 的一 SAT／四 UNSAT 已取得同次完整报告和终态；完整对象函数与模型指令接合。Android R5 八输入实机结果是有限设备执行观察，完整原件和独立保存恢复均已核实；原 HOLD 仍保留。两层结合提高当前固定程序的证据完整性，仍未证明 PIE／动态装载、完整 ABI、App 或整个进程。[ARM Root](audit/evidence/v38/r57-arm64-actual-root-review.json)

Agent 负责候选规划，确定后端负责可重复映射，独立 verifier 负责所声明的性质，Runtime 负责来源、限额、调用和回滚。特定明确定义的证明可覆盖 Rust 类型检查之外的功能性质；安全比较仍须明确程序与假设，也应考虑 Rust 加 Verus 等形式化工具，不能将“更强性质”写为无条件“全面更安全”。
