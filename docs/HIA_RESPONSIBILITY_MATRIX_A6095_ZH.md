# HIA：语言独立性、自托管与跨平台职责矩阵

## R55 当前进展

当前工作分支为[Hepta2eed1e50](https://github.com/TrillionniumFoundation/Hepta/commit/2eed1e50bf0659c698e9b0e0c48ed14e70aab5f1)／[Runtime58f0](https://github.com/TrillionniumFoundation/hepta-runtime/commit/58f0e7ea4d31ad597673e1b90171cbc63fb2eb5b)。CI129 Agent Source8曾在原120秒内8/8通过，e8b公开Native1及cold11/11通过，7e741 Formal154通过；CI134四个旧fixture/schema方法已最小修复。CI138两轮正式生成完成，但当前Source8再度120秒超时，原失败保留。Runtime正式family与44项Source已通过；分页Source2冻结已降为实际1,531文件，随后工具复读合同HOLD、0测试。当前配对MCP仍待。[完整当前状态](CURRENT.md)

以下b602与R53/R54段落保留各自固定源码及封存时点；它们不是当前全部能力或资格的声明。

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

## 实际结果更新

[4d3 Formal 作业](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49481691356)确认 154 个唯一测试通过，包括新增六查询正例及字节负例。同次 58 件原件已由 Root 与独立审阅者完整核对，将实际 Core、mapping、certificate、Lean 输入及结果、六项正例查询与五项负例查询接到最终 ELF。负例第五项 SAT 后拒绝，第六项未执行，权限与可信基础边界保留。[独立原件复核](audit/evidence/v38/ci108-selected-peer-review.md)

该提交 Source 与 Native 曾被过期 SUPPORT 前置拒绝。正式两轮生成实际通过，后继 [b602](https://github.com/TrillionniumFoundation/Hepta/commit/b6020051d146601d8ba2a270f9d0f76c0331ec47)只发布生成的 SUPPORT，1,206 源身份逐项接合；后继仍须取得自身三门。固定 f0、完整 Core、自举固定点和 Runtime 宿主分别属于表内各项职责，未合并为一种资格。

## R53：边界修复与公开接线

R2将既有workspace pipeline的有界读入、固定FD、原进程清理、同一绝对期限及独占发布/最终回读补齐；专项Source9通过。该修复是宿主操作系统边界的改进，不改变HIA算法，也不能计为又一部分HIA语言已自托管。[R2复核](audit/evidence/v38/pipeline-r2-root-review.json)

显式公开 producer 正另行接入：primitive-v8单模块Core、source-export、独立manifest SHA、Linux x64对象输出，原五profile维持原合同。此条入口的Source、实际Native构建、安装版和MCP接线分别记录；当前不得从新函数名称推断已完成整套Core或默认Agent迁移。

现有安装服务的实际只读发现已经返回语言/目标/后端合同，但其catalog、worker、backend尚未与本次审计来源join；[真实读取投影](audit/evidence/v38/installed-mcp-and-lan-readonly-observation.json)不构成当前代码的部署收据。

R54：公开API/child I/O的Source14通过，CI119实际生成已发布86b，86b Formal154通过；该版组合Source失败的进程导入冲突已在37fa修正。CI122两轮产物逐字一致，但Agent Source8原120秒超时，前5项ok不能授予整组资格。37fa/Runtime948397的接线、正式派生、源码测试、实际Native、真实MCP与安装迁移分别验收；上述结果没有关闭完整Core、默认路线和多平台职责缺口。[最新状态](CURRENT.md)、[CI121](audit/evidence/v38/ci121-86b-source-root-review.json)、[CI122](audit/evidence/v38/ci122-source8-root-review.json)
## R55 职责更新

公开pipeline已有API、Agent、Rust provider与限定Source8/Native1实测。014725仅修复旧测试，2eed仅发布正式SUPPORT；生产拒绝守卫未放宽。Runtime58f0只发布官方family。语言独立、有限编译器自托管、默认产品链、宿主支撑与每平台执行仍分别验收。[当前总表](CURRENT.md)、[CI134修复](audit/evidence/v38/ci134-test-fixture-repair-root-review.json)
