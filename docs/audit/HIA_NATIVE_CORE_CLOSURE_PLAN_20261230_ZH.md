# HIA 后端/Core 自闭环：最短可执行路径（独立静态审查）

## 结论和证据范围

本计划基于 Hepta `0fa2a55377e7f13007f7b8eb22090e75788197ba` 的生产源码，未执行测试、native、benchmark、CI 或部署，未修改 root。当前工作树中的异常测试类合并不改变本计划引用的生产函数。所有“下一步验收”都是待完成工作，不是新 PASS。

**最短路线是把已有独立 HIA 编译器接成完整、明确的编译产品，再逐项补齐范围差异。没有必要先重写整个 Python 对象运行时或迁移 Runtime 的 138 个 handler。**

必须区分三个已知事实：

1. **原生编译内核已经存在。** `examples/hia_bootstrap/selfhost.hepta:1–2` 是真正的 v9 HIA 编译器源；入口 `f0(readbuf, mutbuf, mutbuf) -> u32`。其源作者 `tools/generate_hia_selfhost.py` 中的 `compile / parse_function / instruction / operation / check_graph / check_calls / relocation / fix_all / elf_finish` 对应实际 HIA 解析、语义检查、布局、发码与 ELF 逻辑；不是运行时转交 Python 执行用户程序。已完成的精确 6d M3 原生自举证据独立保留，本计划不把它转移给 0fa2。
2. **默认 direct 路线与独立 selfhost 路线不同。** `hepta/hia_core_api.py:346–412` 默认仍为 `backend="native"`；独立 `selfhost` 明确选择固定编译器，支持受限 primitive v8/v9 scalar ELF object。其产物编译器本身可以 syscall-only 运行；普通 Python API 仍负责公开接纳、固定源身份、进程和文件发布。见 `hepta/hia_program_selfhost.py:1–6,483–593` 与 `tools/build_hia_core_json_cli.py:1–6,30–45`。
3. **七方法 Emitter 已迁移控制，但没有摆脱宿主对象。** `hepta/hia_core_emitter_native.py:52–75` 的七个入口均调用 HIA mode：`__init__, ordered_blocks, label, function_symbol, wrapper, emit_function, render`。其对象操作回到 `hepta/hia_core_lowering_native.py:239–343`。七方法通过不等于完整 Python 对象运行时已被 HIA 替代，也不等于整个 Core 默认路线原生化。

## 18 类宿主原语到底是什么

`LoweringSession._primitive` 的 18 个 opcode 是：

| opcode | 仍在 Python 中实际完成的操作 |
| --- | --- |
| 1 | HIA 指定名称的 global/builtin 查找 |
| 2–3 | getattr / setattr |
| 4–5 | 下标读取 / 写入 |
| 6 | 实际 callable 调用，保留参数与关键字绑定 |
| 7 | list / tuple / set / dict 构造 |
| 8–9 | iter / next，包括 StopIteration |
| 10 | bool/truth observation |
| 11–13 | 二元及原地运算、一元运算、比较/成员关系 |
| 14 | 固定长度解包 |
| 15 | slice 构造 |
| 16 | list.append |
| 17 | VALUE_REGISTERS 导入 |
| 18 | 抛出实际异常对象 |

Emitter 另有四个机械适配器：`_call_keywords`、`_unpack_four`、`member_importer`、`_project_items`，见 `hepta/hia_core_emitter_native.py:10–36`。这些调用保留原 Python 外部对象的副作用、异常、惰性迭代及部分写入顺序。

这份清单指出可迁移的数据/对象工作，而不是 18 个 OS syscall。不能只把函数名改成 “native”、移走参考方法或改登记数字就说依赖消失。若要保留任意 Python 外部对象和 subclass 语义，必须继续保留兼容边界或实现其完整行为；不能在迁移时把它们静默收窄成普通字典。**独立编译器的显式字节/arena ABI 可以绕开这个兼容域，因而应当是第一条完成路线。**

## 四项关键工作

### 1. 把普通编译入口接到原生的字节输入、Core 接纳与编译契约

**当前宿主依赖。** `hia_program.verify_program` 仍经过 `_decode`、`_bounded_detached_snapshot`、`_structure`、`VerifiedProgram` 物化；`build_program_selfhost:511–532` 在 Python 中复核、读取 exports、重建 wire。它随后调用真正的 HIA 编译器，不能据此前置适配把原生编译器说成不存在。

**可直接复用的原生入口。**

- `examples/hia_bootstrap/core_json_frontend.hepta` 与 `core_json_cli_packer.hepta`；`tools/build_hia_core_json_cli.py` 交付的 executable 自己从 stdin 解析、检查、编译。
- `hepta/hia_core_admission_native.py:32–54` 的 `NativeCoreAdmission.admit`，及 `selected_core_structure:115–140`：声明、指令、调用和完整 primitive resource flow 已有 HIA owner。
- `hepta/hia_module_core_json_intake.py` 的 `ModuleCoreJsonOwner.admit_core / raw_scope` 与 `ModuleRawCoreArtifactIntake.finish`，通过三次 decoder、一次 canonicalizer、一次 Core admission 保留同次调用链；已有 M3 JSON consumer 使用它。

**具体交付。** 为普通编译入口定义一个封闭、版本化的原生 bytes-in/object-out 契约，明确原始 wire、规范化 bytes、导出列表、错误、预算、输出和源身份绑定。先覆盖现有 v8/v9 域，显式拒绝不支持输入；将要求 Python 重建语义对象的主路径逐步替换成原生 arena/record 传递。保留独立复核器可以运行在宿主上：它是独立验证边界，不应再次成为主编译器中的隐藏语义变换。

**原 gate 和必须新增的完成条件。**

- 保留 `tests/test_hia_core_admission_native.py`、`tests/test_hia_program_selfhost.py` 的原输入/错误/超时/发布拒绝。
- 保留 `experiments/hia_compiler_modules_v9_generations/run_json_core_controls.py` 与 `run_json_core_worker_qualification.py`，以及原 14 阶段 `tools/qualify_hia_m3_chain.py`。
- 新增“普通入口也禁止宿主 payload parser、宿主 declaration/body policy 和语义性 wire 重写”的真实 consumer 观察；逐项比对原第一错误、完整输出、源身份与同请求 owner。
- **剩余缺口：** M3 原生 payload intake 的局部通过不等于普通 API/默认 Worker 已迁移；metadata/RPC JSON、Python 外部值物化、composites、VerifiedProgram custody 仍有明确宿主边界。见 `docs/HIA_M3_NATIVE_JSON_CORE_COMPOSITION.md:90–106`。

### 2. 对齐后端功能，再移除选定路线对 Python Code/容器/callback 的依赖

**当前宿主依赖。** `hia_program_native._Emitter.__init__:665–674` 构造 Python `Code`、symbol/export/frame 列表和索引；`_Emitter.render:733–769` 最终调用 `Code.finalize`、`write_elf_object`。`_emit_program_machine_with_encoding:862–903` 仍通过 Python 的 VerifiedProgram、machine-plan validation、对象及 frame witness 组合返回值。七方法和独立 `_Function` 的 HIA 控制并没有移走前述 18 类对象原语。

**已有原生实现，不应从零重写。**

- `hia_program_native._emit_program_machine_scoped:795–807` 已组合 encoding、Function、Emitter、byte-wrapper、machine-object 五类显式 scope。
- `hia_machine_state_native`、`hia_machine_encoding_native`、`hia_machine_object_native`、`hia_byte_wrapper_native` 有实际 HIA owner；其中若仍经过对象桥，控制迁移和纯原生数据结构替换要分别记账。
- 独立 `selfhost.hepta` 已用有界读写缓冲完成编译和 ELF emission，避开通用 Python 对象 ABI。

**具体交付。** 先做精确支持矩阵：当前默认 direct 的各 schema/opcode、machine plan、借用导出、object/shared 与独立 selfhost 可接受域逐项比对。在独立原生后端上按差异补齐能力，并采用私有 code buffer、符号/重定位表和 typed handles；Python compatibility API 保持单独明确的边界。已验证 Agent machine plan 必须按显式计划进入所选后端，不能被默默忽略；现有 `build_program_selfhost:487–489` 会拒绝 machine plan 和 foreign exports，不能把它直接改名成默认后端就宣称等价。

**原 gate 和必须新增的完成条件。**

- `tools/qualify_hia_core_emitter_callers.py --cold-report ... --with-core-lowering --evidence ...` 的原完整三组：11 component、56 machine、55 Core，总 122；不得只用 development-group 代表完整资格。脚本实际禁止旧 Emitter/Function/helper 并观察 HIA step，见 204–240、386–448 行。
- 保留 `tools/qualify_hia_core_lowering_callers.py`、`qualify_hia_machine_state_callers.py`、`qualify_hia_machine_object_callers.py`、`qualify_hia_byte_wrapper_callers.py` 的对应原整组。
- 新增真正固定 bytes/arena consumer 的“宿主对象原语调用数为零”证据；原机器码、relocation、ABI、metadata、边界错误和实际执行必须对照。不能把禁止参考方法误认为禁止 Python primitives，也不能把函数更短当性能改善。
- **剩余缺口：** 已选控制 owner 与整个默认产品的 HIA 数据/对象所有权不同；独立 selfhost 也尚未覆盖普通 direct 的全部公开选择。

### 3. 把模块契约、结构化 Core 和来源信息贯通到同一原生后端

**当前宿主依赖。**

- `hia_module_interface._adapt_typed:316–339`、`_link_module_workspace_with_projection:342–396` 用 Python 做 typed interface framing、target/签名/effects/return-loan 对照和投影。
- `hia_module_interface._build_linked_module:414–436` 最后仍调用普通 direct emitter，而不是独立 selfhost compiler。
- `hia_program.verify_program:1002–1008` 对 composite 调用 `elaborate_program`。已有 constructor/type/function/outer 原生 owner；但 `hia_program_composite._Elaborator.lower:1266–1272` 明确拒绝“选定原生 outer + structural origin capture”，说明不能把主机来源映射功能直接算进原生全覆盖。

**已有原生入口。**

- `hia_core_module_graph_native` 的名字、导入可见性、冲突和依赖顺序实际由 HIA 处理，不是待移植的 Python resolver。
- `hia_core_workspace_json_native.NativeCoreWorkspaceJson.run / link_workspace:28–65` 已在 HIA 中做 workspace JSON、graph facts、名称策略、call substitution 和 linked JSON。
- 四阶段源码：`core_workspace_json.hepta`、`core_admission.hepta`、`core_json_frontend.hepta`、`selfhost.hepta`，由 `core_workspace_pipeline_packer.hepta` 组合；见 `tools/build_hia_core_workspace_pipeline.py:25–30`。

**具体交付。** 先把现有 primitive typed modules 的真实接口检查接到原生字节管线，并让其结果送入独立 compiler；再按公开注册版本扩展 composite 与 origin。以同一次 graph observation 为准，保留未使用 import、返回借用参数位置、目标与输入哈希；不可重新 resolve 一次后把两次结果拼成一张 receipt。普通 `_frame_core` 现在只封装一个 closed primitive-v8 module 且 imports=[]（`hia_complete_pipeline_source:143–186`），它不是一般 workspace 能力的完成证明。

**原 gate 和必须新增的完成条件。**

- `tests/test_hia_module_interface.py`、`test_hia_core_module_graph_native.py`、`test_hia_core_workspace_json_native.py`、`test_hia_core_workspace_pipeline.py`。
- `tests/test_hia_complete_pipeline_source.py` 的 Source controls 与真实 `CompletePipelineNativeTests` 分开；前者明确不能替代 native build。
- `tests/test_hia_composite_origins_native.py`、`test_hia_composite_module_source_map.py` 及原 composite suites，保持来源和第一拒绝一致。
- 新增用户多模块、独立变更/重编译、跨模块 effects/loans、错误来源、不同接口声明的真实原生对照。保留现有上限，新增域必须有自己的合同；不能移除上限后称为通用编译器。
- **剩余缺口：** 单 closed module source export、完整编译器作为 Core subject、通用用户 workspace 三者不能互相替代。

### 4. 为“Agent 交付下一代编译器”建立真实 consumer，而不是只交付编译器对象

**已有自举不能抹掉。** `qualify_hia_m3_chain.py:115–170` 实际连接 cold、M0、175 次 generation 调用、M3/Core/JSON 安装和三个 Worker observer。原生 M3 构造已经执行过编译器；不能因为 Worker 路线没执行 emitted f0，就说整个项目从未自举。

**现有产品缺口。** `docs/HIA_M3_NATIVE_JSON_CORE_COMPOSITION.md:99–106` 与 `experiments/hia_compiler_modules_v9_worker/README.md:61–80` 明确：完整 126-function compiler 作为 Worker 输入，产出并重发码 object；其 resource-bearing f0 仍被公共 scalar export 规则拒绝，生成对象的目标执行次数为零。八个 scalar export 不能证明用户拿到的新 compiler entry 已被执行。

**具体交付。** 设计独立的、管理员显式选择的 compiler-service ABI，复用已有 syscall-only JSON CLI 或已检查的 classic/slot bridge，把原始输入、输出缓冲、工作区、错码、deadline、身份固定下来；由已验收编译器产生 successor，再由独立 owner 在隔离状态中实际运行 successor 编译下一代。保留普通 Core 对 borrowed f0 export 的拒绝，不开放任意指针，也不把 compile-only 工具自动升级成 execute/adopt 权限。验证完成后才讨论默认入口/安装切换。

**原 gate 和必须新增的完成条件。**

- 原 `tools/qualify_hia_m3_chain.py` 全 14 阶段、fresh matching-source cold、B1/B2/B3 和修改源 M1/M2/M3；所有原 180/3、stage 与 Worker owner 门槛保留。
- 原 `experiments/hia_compiler_modules_v9_worker/run_mcp_qualification.py` 对精确 Runtime/Hepta source pair 运行；旧 source-only、M3 或本地 Worker PASS 不能顶替该结果。
- 新增 compiler consumer 的实际入口调用、完整输入/输出/loaded bytes/ABI、successor 再生成、失败不发布、在途取消、重启后身份和 rollback；沿用真实单次 owner，不能靠重放日志或哈希相同制造“又执行了一次”。
- **剩余缺口：** 这项是 Agent 编译器交付与生命周期闭环，范围大于编译内核。Runtime 的 138 个 handler 不在这条编译关键路径上；只有所用进程、artifact、source-pair、MCP/SSH 及安装 consumer 必须落实。

## 哪些宿主责任必须保留，哪些可以迁移

| 责任 | 分类与处理 |
| --- | --- |
| JSON/结构化 Core 语义变换、类型/effects/loans、布局、名称/接口解析、编码和 relocation | 编译算法；能够由 HIA 实现，必须绑定实际被使用的 owner，而不只是有源码 |
| Python dict/list/tuple、foreign callable、迭代器、异常对象、Code 可变状态 | 可迁移的数据模型；优先为独立原生路线定义显式 bounded ABI，旧 Python 扩展语义单独保留 |
| `_read`、目录身份、seals、`_run` 的 deadline/pipe draining/ECHILD、发布与撤回 | OS/安全边界；可换实现语言，但不能删除真实观测与收尾。位置：`hia_program_selfhost.py:114–188,361–481,536–573` |
| mmap/内存权限、进程、文件、Linux syscall、架构 calling convention | 原生程序仍必需的系统/ABI依赖；HIA-native 不等于无 OS |
| 生成程序的 `calloc/free` imports | 已声明的运行库 ABI，见 `hia_program_selfhost.py:59`；若要去 libc，应另做分配器资格，不能把“编译器用 HIA 发码”与“每个应用完全无运行库”混为一谈 |
| 独立 verifier、最终字节检查器、可信 seed 和管理员 manifest pin | 必须明确的信任边界；seed/pin 不是正确性定理，迁移源码也不会自动消除这些假设 |

## 推荐推进顺序和每次合入的产物

1. 先完成工作 1 的显式原生编译契约和工作 2 的差异表，选择已有独立 selfhost 的真实可达域，不改默认入口。
2. 工作 2 按差异逐项扩展；工作 3 先完成 primitive typed modules 的单次原生贯通，再做 composite/origin。每次交付 HIA 源、固定 ABI、实际 consumer、原拒绝域和新正例。
3. 在精确冻结源上完成工作 4 的 compiler successor consumer；保留旧失败和各 source pair 的资格归属。
4. 最后才接受“默认编译路线已闭合”或更强的“完整产品已原生化”声明。默认启用需要完整匹配源验收及真实安装/restart/rollback，不是静态改 selector 或 registry。

以上顺序是基于现有实现作出的工程判断，不是完成时间或性能预测。每个原 gate 能证明的是它明确的语义/ABI/所有权/输入域；没有一个测试总数能推出绝对安全、编译器全正确或普遍领先 Rust/C++。
