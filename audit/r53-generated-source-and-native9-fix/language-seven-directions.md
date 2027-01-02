# HIA 七方向与 v8/v9 证明闭合表

## 结论与身份

七个方向均已有可以追到具体实现和原测试的源码入口。当前证据闭合了同一源码生成链及列明的源测试范围；它没有把所有 target、native owner、部署客户端和全语言证明合成一个资格。

- 核查实际生成对象：2b7ea66096e3e4d1405b768fcff187a2959d3696，tree 548f9bd949ae7271d53fa5ab41c0381e42513145，7,511文件 / 303,865,034 B。完整 rows 与实际 Git 递归树逐项相等，独立重建同一树。
- 来源：fcc0 合并了真实 3d38 与 main cc5541；ae8 是其六叶生成入口修正；2b7 对 ae8 仅有四份实际作者输出。源码语义检查绑定本行的实际字节，先前头的 native 资格不迁移。
- 排除九份明确 automation 后：7,502 项目文件 / 303,637,042 B，project tree 9aad5e07370644c8bcd25c62ffba5106f88a84b3。
- 确认了一个具体未闭合代码点：direct builder 的 late withdrawal 只比较 dev/ino。独立最小候选已改为与 current-module / AArch64 同样的九字段；root已创建实际 source commit 3bb407c9c2f12f5ba7fb60af5e763fde2d7c491c，完整新 native 回归仍待后继CI。

## 实际原始证据

首次 Cloud143 run 53277014169 / job 164990734793 的原件载体为 Hepta 6531f3d94054ca2703de18ef2f02d672f0985e62（1,348,759 B，SHA256 5564cac85442ac64c8420e09f4d06f8b1360262d9db24f689380547c92eae6d8）。本读者核了全部47嵌入原文的 bytes/SHA/Git，实际143固定命令逐序相等且返回0，并重读以下完整原发现和执行流；没有重跑项目。

| 原组 | 自然方法数 | 原单命令预算 | 实际外层命令时长 | 结果范围 |
|---|---:|---:|---:|---|
| related | 144 | 180 s | 29.974 s | 开始顺序与自然发现相同、原返回0、最终完整 OK |
| cli-source | 28 | 180 s | 33.186 s | 开始顺序与自然发现相同、原返回0、最终完整 OK |
| proof-source | 24 | 180 s | 106.485 s | 开始顺序与自然发现相同、原返回0、最终完整 OK |
| source-map-source | 69 | 180 s | 10.185 s | 开始顺序与自然发现相同、原返回0、最终完整 OK |
| json-spans-source | 11 | 180 s | 0.966 s | 开始顺序与自然发现相同、原返回0、最终完整 OK |

143是固定作者命令/阶段数；REFRESH_REPORT另报102个core authors、315个重放输出、2,935个原作者域源文件。这些量都不是完整源码树文件数。CLI41、module-source-map22、JSON spans3个native方法在这次维护只做自然发现，不能列作执行通过。相关144中有原负控的嵌套日志，外层完整序列和最终144 OK保持。

## 闭合表

| 方向 | 实际入口 | 本轮证据与已有原门 | 仍缺的关系或明确边界 |
|---|---|---|---|
| 1．统一能力描述 | hia_language_registry.language_registry / opcode_schema_projection / mcp_schema_projection；generate_hia_language_registry.outputs 生成 registry JSON、语法说明、MCP 投影与 CURRENT 能力块；generate_hia_catalog 从同一 opcode 投影生成目录。 | ae8 原143作者命令完成；相关144自然控制实际通过。当前测试源码包含每版 opcode、MCP 保留字段、scope drift、detached discovery 和实际 Agent describe 的对照。CLI28源控也实际通过。 | 已观测部署接口仍有 server12/client11 与 import5/client2 差异；该 live catalog 的历史 source_scope 不等于当前2b7二进制身份。需要对真实部署和客户端做独立同身份接线，不能用 registry 文件或本轮生成推断已经部署。 |
| 2．保留 canonical Core | hia_program.verify_program / _decode 重新准入不可变原字节；hia_agent_assembly._admit_assembly_document / canonicalize_assembly；hia_module_interface._adapt_typed / _link_adapted_workspace 最终进入同一 Core 准入。 | ae8 的69 source-map控制实际覆盖全部primitive版本、composite展开、同字面跨函数/边的独立ID、v1/v2同Core和metadata不改Core；24 proof控制绑定实际原/候选Core。已有 assembly 测试还检查真实Core/VM与format roundtrip，本次没有重跑这些整模块。 | 此为 source admission/canonicalization 合同，不是所有 frontend、解释器、LLVM、direct、native image 之间的普遍精化证明。新head完整native/Core原门仍需自身实际结果。 |
| 3．完整 source map | hia_complete_source_map._SemanticIndex / _join_direct / _join_composite / verify_source_with_map；hia_composite_origin._ElaborationOriginCapture.declaration / at；module map 的 id_fields 重映射和 interface-refusal ContextVar；hia_json_source_spans 与三个 explicit original-text SDK API。 | ae8实际69 source＝43 complete-map＋26 module-source；另外11 JSON source逐自然ID全部OK。原37/3d38的五叶早期declaration/return-loan捕获及固定signature顺序已保留于fcc0和2b7。module-native22、JSON-native3在本次仅发现。 | source graph与object/text offset、loaded image地址是不同关系。完整source mapper是明确hosted路线；selected native owner不偷偷fallback。dict没有原文本坐标；未观察task协议拒绝不伪造span。22+3实际native编译/ABI/owner资格仍待对应新head原门。 |
| 4．统一模块接口 | hia_module_interface.describe_module_interface / validate_module_interface / _checked_signature / adapt_workspace_interfaces / _link_adapted_workspace / build_module_workspace；SDK link/build/package-lock；module-source-map CLI 与明确的 compile-only Typed MCP route。 | 当前源码含returned-loan body、effect mismatch、native visibility、target-before-side-effect、真实cross-module object/shared和拒绝不发布的完整原测试。ae8 69中26 module-source实际通过；module native22只发现，不把旧head成功迁移到当前。 | 跨module nominal链接和任意target不因接口record自动开放；Typed MCP是显式有限scalar compile-only域，不是泛资源/全语言native编译器。独立graph/compiler manifests、package/installation身份和native调用必须在实际同一组合闭合。 |
| 5．有限语法便利 | hia_agent_assembly._without_comment / _parse_assembly_document / assembly_language_profile / render_assembly / canonicalize_assembly。 | ae8 complete-map assembly方法实际通过typed literal/callee字段、entry formal origins、quoted comments/CRLF/转义、v1/v2同Core和原refusal。原assembly_v2模块还有真实direct执行方法，当前这里只读其声明和来源，没有把它算成本轮native PASS。 | 便利写法不是新语义或自动修复所有权泄漏；没有自动推导effects、借用结束/drop或默认迁移版本。独立native frontend/renderer仍受显式选择与原owner前后身份检查。 |
| 6．分离机器计划 | hia_machine_plan.validate_plan / register_assignment_witness / compact_frame_witness；hia_machine_plan_aarch64.validate_plan / _register_assignment_witness / validate_lowering_contract；compile_program_aarch64_direct。 | 原机器计划测试含同Core、真实alignment/ABI、reserved寄存器/别名/边置换拒绝；ARM现19方法含actual frame/edge修改、证据重绑和selected native拒绝。历史8d39的39 encodings/12 scenarios/232 calls属于其自身范围，本轮未重新执行，不能给2b7迁移。 | checked allocation/frame witness不是全后端精化或性能证明；无automatic allocation/spilling。ARM v2普通hosted SDK/CLI已接，但native CLI/selected-native owner/MCP emit显式未支持。需要各新head/target自身的编码、ABI与独立有限机器关系资格。 |
| 7．明确版本迁移 | hia_core_upgrade.upgrade_core_to_v6 / upgrade_core_to_v7 / import_legacy_composite_v2 / upgrade_core_v8_to_v9 / verify_migration_behavior / _verify_v8_to_v9_relation / migrate_program；SDK migrate_core 和 hosted CLI/MCP entry。 | 当前完整原test_hia_core_upgrade.py有51个方法声明，包含真实signed overflow/first-trap/owned resources/loan callee/solver漂移/错误adapter与SDK/CLI/MCP绑定。它们不属于本次Cloud新增五组，未在此审计重跑或宣称51 PASS；原同head正式CI仍需真实消费。 | primitive有限模型之外的nominal expansion、其他版本对、任意资源重写、termination/VM tick/backend关系保持unknown或未声明。默认5000ms、64函数、4096操作、1024义务、2MiB query不扩大。selected native migration owner尚未实现，显式拒绝而非hosted回退。 |
| 8．v8/v9优化证明与后端关系 | hia_optimization._optimization_core_profile / verify_optimization / build_optimized_direct；hia_optimization_models.resource_model / word_model_obligations；hia_agent_service._verification；独立final-image safe-core模型由显式machine_validation选择。 | ae8 24 proof-source实际通过，覆盖完整retained scalar/function/block/segment/query/observed inventory和F3 actual resource_delta before/after绑定。当前direct module原43方法存在真实Core proof、emit、ctypes、有限machine模型等原门；新candidate加第44方法，完整门尚未运行。本次仅真实文件生命周期8方法/16场景对照通过。 | 结构proof不自动获得LLVM/所有direct后端精化；default machine_validation=none没有独立机器证明。显式safe-core/scalar-calls/word64/checked-shifts均有闭域、实际object/final image绑定，不能把unknown改proved。Agent Context/retained receipt不能添加隐含语义或自授证明。确认的direct尾回撤native9遗漏已提交3fc1b606隔离候选，已由root在独立3bb source commit合入，官方作者和新head完整native资格仍待执行。 |

## 各方向的精确合同

### 1．统一能力描述

入口把已实现 frontend/compiler/backend/proof/machine-plan 层分开；assembly 输入格式与 MCP schema、module 声明与实际 Typed producer 必须相等，漂移拒绝。描述不会选择 producer，也不给执行或证明权限。

源码来源：[hepta/hia_language_registry.py](https://github.com/TrillionniumFoundation/Hepta/blob/2b7ea66096e3e4d1405b768fcff187a2959d3696/hepta/hia_language_registry.py)；[tools/generate_hia_language_registry.py](https://github.com/TrillionniumFoundation/Hepta/blob/2b7ea66096e3e4d1405b768fcff187a2959d3696/tools/generate_hia_language_registry.py)；[tools/generate_hia_catalog.py](https://github.com/TrillionniumFoundation/Hepta/blob/2b7ea66096e3e4d1405b768fcff187a2959d3696/tools/generate_hia_catalog.py)；[tests/test_hia_language_registry.py](https://github.com/TrillionniumFoundation/Hepta/blob/2b7ea66096e3e4d1405b768fcff187a2959d3696/tests/test_hia_language_registry.py)。

### 2．保留 canonical Core

同一显式版本/格式生成唯一 canonical wire；不能把所有行为等价程序或不同 Core 版本都称同一 normal form。mutable 输入先有界脱离；伪造 VerifiedProgram 仍重读；nominal 展开后再独立验证 primitive Core；schema歧义须显式 legacy profile。

源码来源：[hepta/hia_program.py](https://github.com/TrillionniumFoundation/Hepta/blob/2b7ea66096e3e4d1405b768fcff187a2959d3696/hepta/hia_program.py)；[hepta/hia_schema.py](https://github.com/TrillionniumFoundation/Hepta/blob/2b7ea66096e3e4d1405b768fcff187a2959d3696/hepta/hia_schema.py)；[hepta/hia_agent_assembly.py](https://github.com/TrillionniumFoundation/Hepta/blob/2b7ea66096e3e4d1405b768fcff187a2959d3696/hepta/hia_agent_assembly.py)；[hepta/hia_module_interface.py](https://github.com/TrillionniumFoundation/Hepta/blob/2b7ea66096e3e4d1405b768fcff187a2959d3696/hepta/hia_module_interface.py)；[tests/test_hia_agent_assembly.py](https://github.com/TrillionniumFoundation/Hepta/blob/2b7ea66096e3e4d1405b768fcff187a2959d3696/tests/test_hia_agent_assembly.py)。

### 3．完整 source map

function/block/value/operand/edge/call及返回借用位置来自实际原UTF8和结构路径；ID含source/Core身份；零基UTF8 byte span、一基codepoint列；CRLF、转义key和同名occurrence分开。缺失/未观察的来源保留unavailable/partial，不能猜位置；None loan不伪造formal-origin。

源码来源：[hepta/hia_complete_source_map.py](https://github.com/TrillionniumFoundation/Hepta/blob/2b7ea66096e3e4d1405b768fcff187a2959d3696/hepta/hia_complete_source_map.py)；[hepta/hia_composite_origin.py](https://github.com/TrillionniumFoundation/Hepta/blob/2b7ea66096e3e4d1405b768fcff187a2959d3696/hepta/hia_composite_origin.py)；[hepta/hia_module_source_map.py](https://github.com/TrillionniumFoundation/Hepta/blob/2b7ea66096e3e4d1405b768fcff187a2959d3696/hepta/hia_module_source_map.py)；[hepta/hia_core_json_source_map.py](https://github.com/TrillionniumFoundation/Hepta/blob/2b7ea66096e3e4d1405b768fcff187a2959d3696/hepta/hia_core_json_source_map.py)；[hepta/hia_json_source_spans.py](https://github.com/TrillionniumFoundation/Hepta/blob/2b7ea66096e3e4d1405b768fcff187a2959d3696/hepta/hia_json_source_spans.py)；[hepta/hia_core_api.py](https://github.com/TrillionniumFoundation/Hepta/blob/2b7ea66096e3e4d1405b768fcff187a2959d3696/hepta/hia_core_api.py)。

### 4．统一模块接口

显式import/export/namespace/params/results/effects/returned-loan formal index/target；真实一次native graph解析后，provider bodies和整个linked Core再检查，记录匹配不能绕过实际call类型/effect。错误字段顺序params→results→effects→return_loans固定，位置附加可选，plain异常保持。

源码来源：[hepta/hia_module_interface.py](https://github.com/TrillionniumFoundation/Hepta/blob/2b7ea66096e3e4d1405b768fcff187a2959d3696/hepta/hia_module_interface.py)；[hepta/hia_typed_workspace_producer.py](https://github.com/TrillionniumFoundation/Hepta/blob/2b7ea66096e3e4d1405b768fcff187a2959d3696/hepta/hia_typed_workspace_producer.py)；[hepta/hia_module_source_map.py](https://github.com/TrillionniumFoundation/Hepta/blob/2b7ea66096e3e4d1405b768fcff187a2959d3696/hepta/hia_module_source_map.py)；[hepta/hia_core_api.py](https://github.com/TrillionniumFoundation/Hepta/blob/2b7ea66096e3e4d1405b768fcff187a2959d3696/hepta/hia_core_api.py)；[tests/test_hia_module_interface.py](https://github.com/TrillionniumFoundation/Hepta/blob/2b7ea66096e3e4d1405b768fcff187a2959d3696/tests/test_hia_module_interface.py)。

### 5．有限语法便利

asm.v2 仅增加引号外注释、显式entry(*)参数展开、typed const/call简称；effects/返回借用/overflow mode/资源释放保持显式，缺失或错误字段仍由原checker拒绝。formatter重解析后必须与同一canonical Core相等，不根据上下文猜schema或语义。

源码来源：[hepta/hia_agent_assembly.py](https://github.com/TrillionniumFoundation/Hepta/blob/2b7ea66096e3e4d1405b768fcff187a2959d3696/hepta/hia_agent_assembly.py)；[tests/test_hia_assembly_v2.py](https://github.com/TrillionniumFoundation/Hepta/blob/2b7ea66096e3e4d1405b768fcff187a2959d3696/tests/test_hia_assembly_v2.py)；[tests/test_hia_agent_assembly.py](https://github.com/TrillionniumFoundation/Hepta/blob/2b7ea66096e3e4d1405b768fcff187a2959d3696/tests/test_hia_agent_assembly.py)。

### 6．分离机器计划

plan独立绑定canonical Core SHA，不能提供任意机器字节或修改effect。x86 v1–v5有限layout/scratch/immediate/寄存器/slot选择；callee-saved rbx/r12–r15，r8/r9仅严格leaf白名单。ARM v2显式x19–x23，闭块inclusive lifetimes、完整edge staging、原frame与callee-save区域及encoder permission逐项核对。

源码来源：[hepta/hia_machine_plan.py](https://github.com/TrillionniumFoundation/Hepta/blob/2b7ea66096e3e4d1405b768fcff187a2959d3696/hepta/hia_machine_plan.py)；[hepta/hia_machine_plan_aarch64.py](https://github.com/TrillionniumFoundation/Hepta/blob/2b7ea66096e3e4d1405b768fcff187a2959d3696/hepta/hia_machine_plan_aarch64.py)；[hepta/hia_program_aarch64_direct.py](https://github.com/TrillionniumFoundation/Hepta/blob/2b7ea66096e3e4d1405b768fcff187a2959d3696/hepta/hia_program_aarch64_direct.py)；[tests/test_hia_machine_plan.py](https://github.com/TrillionniumFoundation/Hepta/blob/2b7ea66096e3e4d1405b768fcff187a2959d3696/tests/test_hia_machine_plan.py)；[tests/test_hia_aarch64_register_plan.py](https://github.com/TrillionniumFoundation/Hepta/blob/2b7ea66096e3e4d1405b768fcff187a2959d3696/tests/test_hia_aarch64_register_plan.py)。

### 7．明确版本迁移

adapter/目标schema/legacy选择明确，原source和target都重准入。v8→v9独立读取真实版本、比较共享opcode合同与feature差量、完整CFG/资源/returned-loan关系，不把输入临时改头给同schema优化器；新增v9 word-memory不能从v8继承。行为关系可明确unknown/timeout，adapter成功不等于已证等价。

源码来源：[hepta/hia_core_upgrade.py](https://github.com/TrillionniumFoundation/Hepta/blob/2b7ea66096e3e4d1405b768fcff187a2959d3696/hepta/hia_core_upgrade.py)；[hepta/hia_core_api.py](https://github.com/TrillionniumFoundation/Hepta/blob/2b7ea66096e3e4d1405b768fcff187a2959d3696/hepta/hia_core_api.py)；[tests/test_hia_core_upgrade.py](https://github.com/TrillionniumFoundation/Hepta/blob/2b7ea66096e3e4d1405b768fcff187a2959d3696/tests/test_hia_core_upgrade.py)。

### 8．v8/v9优化证明与后端关系

三封闭结构profile分开：v1–v7 scalar-effects、v8/v9 scalar-CFG、v8/v9 scalar-resource。完整actual Core再准入，fresh pinned Z3、每个scalar段/first-trap/all-callee义务和source/solver收口；checked/wrap/div/shift/cast及word bounds/endian/failing-store规则明确。资源/call barriers按原顺序耦合，不证明任意effect/ownership重写；循环只给finite-prefix/step关系，不给termination。

源码来源：[hepta/hia_optimization.py](https://github.com/TrillionniumFoundation/Hepta/blob/2b7ea66096e3e4d1405b768fcff187a2959d3696/hepta/hia_optimization.py)；[hepta/hia_optimization_models.py](https://github.com/TrillionniumFoundation/Hepta/blob/2b7ea66096e3e4d1405b768fcff187a2959d3696/hepta/hia_optimization_models.py)；[hepta/hia_agent_service.py](https://github.com/TrillionniumFoundation/Hepta/blob/2b7ea66096e3e4d1405b768fcff187a2959d3696/hepta/hia_agent_service.py)；[hepta/hia_optimization_contract.py](https://github.com/TrillionniumFoundation/Hepta/blob/2b7ea66096e3e4d1405b768fcff187a2959d3696/hepta/hia_optimization_contract.py)；[tests/test_hia_optimization_scalar_cfg.py](https://github.com/TrillionniumFoundation/Hepta/blob/2b7ea66096e3e4d1405b768fcff187a2959d3696/tests/test_hia_optimization_scalar_cfg.py)。

## v8/v9 与机器结果需要分开的四层

1. 原 source / candidate 都经实际 Core 准入；schema、签名、effects、所有权和 returned-loan 不能靠 retained receipt 或 Agent 上下文补齐。
2. 结构优化只在所选闭合 profile 内生成并证明完整义务。checked 与 wrap 不混同；div/rem、signed overflow、shift/cast、first-trap次序、完整word bounds与失败store都属于显式模型。
3. 资源/调用关系保持原协议；有限 CFG/recursive prefix 关系不是 termination、VM tick、cost 或任意effect重写证明。v8→v9迁移另外比较真实版本合同；新增word-memory能力不能只换头取得。
4. 实际 target/encoder/object/final image 以及独立 machine_validation 是后续关系。默认 none 没有独立机器证明；有限safe-core模型也不能扩大为全部 LLVM/direct 后端。注册表、报告和Agent Context均不提供执行权限。

## 确认的 direct 尾回撤遗漏与修补状态

2b7的 hepta/hia_optimization.py 前像为 Git917466f830404108de0bd8feb03731d7efc2a679（74,192 B）。stage清理和保留FD真实关闭后，dev/ino-only回撤会删除已在原inode上被外部修改的结果。现有module与ARM路径已比较 dev、ino、mode、uid、gid、nlink、size、mtime_ns、ctime_ns，本候选复用同一字段和point-in-time合同；没有声称原子compare-and-unlink。

- 最小源码候选：Hepta3fc1b6064718635560dd76e4d750fe96fbe38ff1，3,068,451 B / SHA256 6a2dbb5d10acc81b9d84aa2a1b910d51ea110bd0540c34151f3bf5142b5d0dd7。
- 生产after：098310f3a92883ca2b9b05fe8a1e7322a79c5615；新增原模块测试after：56bc5580e029999dc1394691e5fd59ccb8da1976。43旧方法AST保持；新增1方法后完整静态域44＝13 source＋31 native。
- 原180/+3本地数据控制：旧8方法/16场景5ERROR；后继8/16全部PASS，whole2.900s、两owner/ECHILD与全部输入/loaded-runtime/regular-mapping书挡闭合。实际inode_reused全false；没有伪造stat或保证分配器复用。
- R1 whole-stat/atime断言失败保留为964702fb53a8cd4e0545dee30345c64523108cbc；仅改控制断言为原native9的R2完整原件为22a7b95afb28216abd8e57f810cbf6337528b689。生产一span在两轮完全相同。
- 数据控制只执行完整原source callbacks、真实文件/FD/cleanup，没有导入Core、解SMT、编译、加载机器码、调用native executor或旧H。新方法的真实完整build/SMT/emission和全部44方法仍必须由新头原native门承担。

## 运行时接口仍需独立对齐

Root实际读取的 live tool_catalog（7页、451,950 B、SHA256 e2f7a2377812edd8fe500e27da70aa702ca5be16fe9510f7feb405b6e5ec84a9）包含server12工具，client11工具缺hia_slot_status；server import五格式，client schema仍只两格式。compiler.owner=hosted-python、producer=null、whole_worker_self_hosted=false。core_schemas列v1–v9，不能因language_catalog显示v8就断言不支持v9。

这些是root的实际部署观察，尚未把live server二进制绑定当前2b7。catalog.source_scope中的Hepta542b8ae6 / direct1cb9dafc / Runtime02c39087是声明来源，不能冒充当前部署commit证明。生成registry/schema和原作者内400 wire checks也明确不等于runtime_tools_registered、runtime_integration_tested、direct_native_execution_tested。

## 原 CI 与审计限制

Core194的原run53270176626仍独立保留：本次只读时source79/79与compiler13/13 SUCCESS，native164968718102完成104/145、在原step105继续，无失败步骤。它不授予2b7或新修补资格。此前已保存的194 formal、MCP和platform原件不重复下载/保存；f835、bc2d、43f三个大型首次UNKNOWN下载不重试。

本表是源码与已存在原件审读；没有新增完整语言/后端资格。所有剩余unknown、unsupported、native仅发现、同头未执行与部署身份缺口都保留。两次纯metadata读取器曾把report的natural_ids文件pin误当ID数组，已改为核该原文件pin和实际discovery全文；原项目和原件均未修改。
