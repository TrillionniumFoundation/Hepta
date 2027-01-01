# bfab 固定功能源码：18 个宿主对象 primitive 与 4 个 Emitter adapter 的当前职责

## 结论

历史“18+4”仍准确描述显式 HIA Core-lowering / Emitter 桥的对象运行时边界：HIA 拥有控制策略，18 种对象效果和四个机械 adapter 仍在宿主执行。这是实际实现依赖，不会因补足测试就自动退休。

但它不能作为所有 selfhost 编译路径的统一剩余计数。普通显式 selfhost 和 current-module 的受限编译路线实际绕过 `_Emitter` 与这套回调，直接调用选定的原生编译器；它们仍保留不同的解码、验证、ABI、对象物化、进程与发布职责。Byte-wrapper 和 ELF writer 又各有额外宿主 adapter，故18+4也不是全产品宿主依赖总数。

本轮未发现上述职责分配中的新增必修源码缺陷。需要修正的是报告分类：已有有限实现、默认选择策略、匹配来源的执行资格，以及通用宿主对象运行时退休，应分别记录。明确保留的 hosted boundary 不能称作选中 native 后的异常 fallback。

## 固定依据与审查边界

- 功能来源固定为 `bfab4f1a168e96a8ad3c1333811eb326eb27fe51`。本审直接按该commit读取GitHub全文，没有使用可能并发修改的共享工作树。
- 完整取得并绑定 39 个相关文件的Git blob、字节数、SHA256；审读相关调用、条件、对象协议与声明。完整pin表在配套结构化矩阵中。
- 本轮没有导入项目、运行测试/生成器/VM/native，没有远端进程调用、ref修改或UNKNOWN任务恢复。源码存在、source_available和workflow存在均不授予执行资格。
- 既有容量/ABI只作为当前源码边界陈述；未提出新容量方案或恢复已停止扩展。

## 一、22行实际职责表

下列18行统一落到 `LoweringSession.observe → _primitive`。HIA决定请求及顺序，Python实现对象效果；不声称每个输入执行全部18种。

| 编号 / primitive | 当前实际宿主工作 | 原调用用途 | 实现行 |
|---|---|---|---|
| 1 / `GLOBAL` | owner.global_value(name)：namespace／builtins／显式helper | _words、_normalize、Code及四adapter取名 | 241–243 |
| 2 / `ATTR` | getattr(object, name) | parent.c、self.slots、c.load/c.call等属性和方法 | 244–246 |
| 3 / `SET_ATTR` | setattr(object, name, value) | Function/Emitter属性、cursor/serial/frame | 247–250 |
| 4 / `ITEM` | object[key] | fn、blocks、params、slots、types、indices | 251–253 |
| 5 / `SET_ITEM` | object[key] = value | slots/types/blocks等Python容器写入 | 254–257 |
| 6 / `CALL` | 实际Python callable；≤4位置参数及一个可选关键字 | Code/容器/builtins/拒绝函数/adapter；callee自身可再进入HIA kernel | 258–269 |
| 7 / `PACK` | 构造list/tuple/set/dict | 参数元组、空容器、符号字典、推导结果 | 270–289 |
| 8 / `ITER` | iter(object) | functions/blocks/ops/params/range的迭代器 | 292–294 |
| 9 / `NEXT` | next(iterator)，StopIteration转协议终止标记 | HIA决定循环，宿主实现每次对象迭代效果 | 295–301 |
| 10 / `TRUTH` | bool(object) | 条件与短路的对象真值 | 302–304 |
| 11 / `BINARY` | operator普通及原地算术/位运算 | cursor/frame/offset、字符串与集合运算 | 305–307 |
| 12 / `UNARY` | operator.pos/neg/invert | 负偏移、取反 | 308–310 |
| 13 / `COMPARE` | 相等、顺序、成员关系 | opcode/type/schema/profile/索引；不把identity另虚构为第19种opcode | 311–313 |
| 14 / `UNPACK` | Python精确1至3目标解包 | name/type、lo/hi、text/relocations及异常顺序 | 314–328 |
| 15 / `SLICE` | Python slice(low, high, step) | 切片对象，后续仍由ITEM取值 | 329–331 |
| 16 / `APPEND` | list.append(object, item) | 作者生成的list comprehension逐项追加；普通append也可由ATTR/CALL调用 | 332–335 |
| 17 / `IMPORT` | 固定导入hia_machine_plan.VALUE_REGISTERS | _Function.__init__的原import | 336–340 |
| 18 / `RAISE` | raise实际宿主异常对象 | 原拒绝/异常；observe调用前消费请求、失败关闭不重放 | 341–343 |

Opcode定义：[tools/hia_core_lowering_ir.py](https://github.com/TrillionniumFoundation/Hepta/blob/bfab4f1a168e96a8ad3c1333811eb326eb27fe51/tools/hia_core_lowering_ir.py)：13–18；实际分派：[hepta/hia_core_lowering_native.py](https://github.com/TrillionniumFoundation/Hepta/blob/bfab4f1a168e96a8ad3c1333811eb326eb27fe51/hepta/hia_core_lowering_native.py)：215–344。代表原调用：[hepta/hia_program_native.py](https://github.com/TrillionniumFoundation/Hepta/blob/bfab4f1a168e96a8ad3c1333811eb326eb27fe51/hepta/hia_program_native.py)：223–259、271–338、670–775。`observe`先消费pending再做对象效果，失败关闭不重放；异常与部分写入保留不等于没有发生native entry。

| 编号 / Emitter adapter | 当前实际宿主工作 | 原策略用途 | 实现行 |
|---|---|---|---|
| A1 / `_hia_emitter_call_keywords` | target(**mapping) | __init__的Code(**code_options(machine_plan)) | 10–11, 26–28 |
| A2 / `_hia_emitter_unpack_four` | 完整四目标解包后返回tuple | __init__的Code及三组容器赋值，先解包后写目标 | 14–16, 29–30 |
| A3 / `_hia_emitter_import_member` | member_importer(namespace,module,member)() | code_options/foreign emit_wrapper相对导入，保留CPython import行为 | 31–34 |
| A4 / `_hia_emitter_project_items` | (item[key] for item in iterable)宿主懒生成器 | render中types.extend的逐项投影、部分写入/异常顺序 | 19–20, 35–36 |

四adapter实现：[hepta/hia_core_emitter_native.py](https://github.com/TrillionniumFoundation/Hepta/blob/bfab4f1a168e96a8ad3c1333811eb326eb27fe51/hepta/hia_core_emitter_native.py)；作者映射：[tools/hia_core_emitter_ir.py](https://github.com/TrillionniumFoundation/Hepta/blob/bfab4f1a168e96a8ad3c1333811eb326eb27fe51/tools/hia_core_emitter_ir.py)：16–69；策略：[tools/hia_core_emitter_policy.py](https://github.com/TrillionniumFoundation/Hepta/blob/bfab4f1a168e96a8ad3c1333811eb326eb27fe51/tools/hia_core_emitter_policy.py)。它们经原GLOBAL/CALL进入，不是四个额外packet opcode。导入使用 [hepta/hia_host_import.py](https://github.com/TrillionniumFoundation/Hepta/blob/bfab4f1a168e96a8ad3c1333811eb326eb27fe51/hepta/hia_host_import.py) 的真实CPython import模板；历史importlib绕开hook的问题不能再误报成当前代码。

## 二、当前caller路线与默认选择

| 路线 | 真实入口及已存在的原生工作 | 仍由宿主承担 | 默认/显式范围 |
|---|---|---|---|
| 普通direct后端 / 未选producer的Worker | build_core → verify_core/verify_program → build_program_machine；Agent._compile无producer → emit_program_machine → compile_program_machine；输出机器码不代表编译器全原生；默认Python _Function/_Emitter/Code，可以另显式选择组件。 | Core读入/快照/验证、默认lowering/Emitter对象工作、对象检查、文件/链接/发布、Worker服务。未选bridge时不走packet dispatcher，但相应工作仍hosted。 | API默认backend=native；Worker无compiler manifest时producer=None。 |
| 显式HIA Core lowering / Emitter | _Function.__new__ / _Emitter.__new__ → selected owner → invoke → LoweringSession.step/observe/_primitive；HIA选择分支、operand handle、primitive顺序和continuation；当前Emitter七方法含emit_function。 | 全部18种对象primitive；Emitter另用四adapter。仅选Emitter时_Function仍可能是原Python实现；须另选Core lowering才移动其控制策略。Code/容器/异常/iterator仍宿主对象。 | ContextVar或两个HEPTA_HIA_CORE_*_MANIFEST；缺选择返回None，选中错误拒绝不fallback。 |
| 显式continuation / in-process scheduler | Continuation*继承NativeCore*；native event → session.request → session.observe()；已有HIA调度、unit handoff及continuation实现。 | 同一18-op object bridge和相关adapter；进程内版本仍有Python事件/对象运输循环。 | 显式admitted bundle，不是默认全栈替换。 |
| 显式owned scalar wrapper | bind_selected_wrappers → _BoundBatch.invoke → selected.batch；原wrapper位置逐行消费；canonical scalar entry wrapper有界owned-byte batch。 | Function lowering、其余Emitter、ELF，以及bytearray/relocation/symbol/export追加和row exception。 | 仅普通私有_Emitter/Code；拒generic lowering、plan、foreign export、source map等；不自动选择。 |
| 普通显式selfhost编译器 | build_core(backend=selfhost) / SelfhostProducer.build → build_program_selfhost → 原sealed compiler executable；受支持primitive Core / scalar-export object profile中，表示、codegen、ELF绕过_Emitter与18+4回调链。 | verify_program调用、as_dict、export ABI筛选、JSON wire、manifest/source/ELF检查、deadline/进程/发布；验证策略可由独立scope选择HIA。 | 显式manifest+pin；独立API为primitive v8/v9，普通Agent SelfhostProducer限v8；对象生成不等于目标执行。 |
| current-module五个显式profile | Worker闭表 / build_current_module → ModuleV9*Producer → SelfhostProducer；native-Core另绑原owner，native-JSON另绑private raw intake；classic、generational及三种Core/JSON组合均有具体producer；编译阶段绕过Emitter bridge。 | 普通两类原Core checker；Core组合保留解码/快照/normalization/custody；JSON组合仍保留整数物化、结构限额、RPC metadata、scratch/process/publication/journal。 | 封闭五项；source_available不等于default/installed/target probe/release/execution/whole-worker资格。 |
| module workspace / locked package selfhost continuation | 完整graph/interface/package准入 → _build_linked_module_selfhost → _build_program_selfhost_until(checked,expected_core_sha256)；真实完整已接纳Core续接；不投影仅exports、不adapter内联、不重试direct emitter。 | 图/接口/锁/文件身份、Core admission、scalar ABI、compiler custody、原deadline与发布。 | 默认native；显式分支仅原Linux x86-64 primitive v8/v9 object；不授目标执行/MCP选择。 |
| raw-Core / selected whole primitive admission | Agent._program / candidate core-json / public native-JSON current-module → _admit_raw_core_artifact → verify_program → selected_core_structure；明确选择时Core _entry接纳完整primitive；private JSON三decode/一canonicalize/一Core admission为同次调用链。 | 未选是hosted decode/checker；选中仍有字典物化、结构限额、canonical/VerifiedProgram custody；RPC/envelope/public dict不随raw-only profile自动native化。 | 独立显式Core/JSON composition，selected refusal不回退旧policy；与Emitter18+4不是同一职责层。 |

### 逐路线具体依据

1. **普通direct后端 / 未选producer的Worker**：[hia_core_api.py](https://github.com/TrillionniumFoundation/Hepta/blob/bfab4f1a168e96a8ad3c1333811eb326eb27fe51/hepta/hia_core_api.py)（457–537）；[hia_program_native.py](https://github.com/TrillionniumFoundation/Hepta/blob/bfab4f1a168e96a8ad3c1333811eb326eb27fe51/hepta/hia_program_native.py)（800–824,870–914）；[hia_agent_service.py](https://github.com/TrillionniumFoundation/Hepta/blob/bfab4f1a168e96a8ad3c1333811eb326eb27fe51/hepta/hia_agent_service.py)（2532–2575）。
2. **显式HIA Core lowering / Emitter**：[hia_program_native.py](https://github.com/TrillionniumFoundation/Hepta/blob/bfab4f1a168e96a8ad3c1333811eb326eb27fe51/hepta/hia_program_native.py)（211–221,662–668）；[hia_core_lowering_native.py](https://github.com/TrillionniumFoundation/Hepta/blob/bfab4f1a168e96a8ad3c1333811eb326eb27fe51/hepta/hia_core_lowering_native.py)（215–353,413–494）；[hia_core_emitter_native.py](https://github.com/TrillionniumFoundation/Hepta/blob/bfab4f1a168e96a8ad3c1333811eb326eb27fe51/hepta/hia_core_emitter_native.py)（23–80）；[hia_core_emitter_selection.py](https://github.com/TrillionniumFoundation/Hepta/blob/bfab4f1a168e96a8ad3c1333811eb326eb27fe51/hepta/hia_core_emitter_selection.py)（130–203）。
3. **显式continuation / in-process scheduler**：[hia_native_continuation_selection.py](https://github.com/TrillionniumFoundation/Hepta/blob/bfab4f1a168e96a8ad3c1333811eb326eb27fe51/hepta/hia_native_continuation_selection.py)（16–38）；[hia_native_continuation_inprocess.py](https://github.com/TrillionniumFoundation/Hepta/blob/bfab4f1a168e96a8ad3c1333811eb326eb27fe51/hepta/hia_native_continuation_inprocess.py)（110–154）。
4. **显式owned scalar wrapper**：[hia_owned_scalar_wrapper_selection.py](https://github.com/TrillionniumFoundation/Hepta/blob/bfab4f1a168e96a8ad3c1333811eb326eb27fe51/hepta/hia_owned_scalar_wrapper_selection.py)（29–58,100–181）；[hia_program_native.py](https://github.com/TrillionniumFoundation/Hepta/blob/bfab4f1a168e96a8ad3c1333811eb326eb27fe51/hepta/hia_program_native.py)（886–894）。
5. **普通显式selfhost编译器**：[hia_program_selfhost.py](https://github.com/TrillionniumFoundation/Hepta/blob/bfab4f1a168e96a8ad3c1333811eb326eb27fe51/hepta/hia_program_selfhost.py)（529–620）；[hia_compiler_producer.py](https://github.com/TrillionniumFoundation/Hepta/blob/bfab4f1a168e96a8ad3c1333811eb326eb27fe51/hepta/hia_compiler_producer.py)（31–45,96–108,162–185）。
6. **current-module五个显式profile**：[hia_current_module_sources.py](https://github.com/TrillionniumFoundation/Hepta/blob/bfab4f1a168e96a8ad3c1333811eb326eb27fe51/hepta/hia_current_module_sources.py)（54–82,128–151,175–188）；[hia_current_module_build.py](https://github.com/TrillionniumFoundation/Hepta/blob/bfab4f1a168e96a8ad3c1333811eb326eb27fe51/hepta/hia_current_module_build.py)（75–102,105–181）；[hia_module_compiler_v9_core_producer.py](https://github.com/TrillionniumFoundation/Hepta/blob/bfab4f1a168e96a8ad3c1333811eb326eb27fe51/hepta/hia_module_compiler_v9_core_producer.py)（298–309,574–640）；[hia_module_compiler_v9_generation_json_producer.py](https://github.com/TrillionniumFoundation/Hepta/blob/bfab4f1a168e96a8ad3c1333811eb326eb27fe51/hepta/hia_module_compiler_v9_generation_json_producer.py)（54–74,306–383）。
7. **module workspace / locked package selfhost continuation**：[hia_module_interface.py](https://github.com/TrillionniumFoundation/Hepta/blob/bfab4f1a168e96a8ad3c1333811eb326eb27fe51/hepta/hia_module_interface.py)（596–707）；[hia_module_package.py](https://github.com/TrillionniumFoundation/Hepta/blob/bfab4f1a168e96a8ad3c1333811eb326eb27fe51/hepta/hia_module_package.py)（328–356）；[HIA_MODULE_SELFHOST_CONTINUATION.md](https://github.com/TrillionniumFoundation/Hepta/blob/bfab4f1a168e96a8ad3c1333811eb326eb27fe51/docs/HIA_MODULE_SELFHOST_CONTINUATION.md)（Interface;Bounded ABI;Validation boundary）。
8. **raw-Core / selected whole primitive admission**：[hia_agent_service.py](https://github.com/TrillionniumFoundation/Hepta/blob/bfab4f1a168e96a8ad3c1333811eb326eb27fe51/hepta/hia_agent_service.py)（56–104,1417–1428,1899–1901）；[hia_program.py](https://github.com/TrillionniumFoundation/Hepta/blob/bfab4f1a168e96a8ad3c1333811eb326eb27fe51/hepta/hia_program.py)（378–437,1045–1082）；[hia_core_admission_native.py](https://github.com/TrillionniumFoundation/Hepta/blob/bfab4f1a168e96a8ad3c1333811eb326eb27fe51/hepta/hia_core_admission_native.py)（33–61,126–151）；[hia_module_core_json_intake.py](https://github.com/TrillionniumFoundation/Hepta/blob/bfab4f1a168e96a8ad3c1333811eb326eb27fe51/hepta/hia_module_core_json_intake.py)（24–31,147–242）。

尤其不能混同三个名称：`backend="native"`是直接目标代码后端；selected HIA Emitter是控制策略owner；`backend="selfhost"`使用另一受限原生编译器。仅选Emitter也不会自动选择Core Function lowering。`NativeCoreEmitter.emit_function`仍解析独立的 `_Function`；配对选择须另行成立。

## 三、18+4以外的宿主责任

| 职责 | 当前实现与边界 | 局部PASS不能替代的事实 |
|---|---|---|
| 对象句柄与生命周期 | LoweringSession保存Python values、identity→handle、literal对象和私有frame。 | HIA控制覆盖/continuation成功不等于对象运行时退休。 |
| Byte-wrapper适配 | NativeByteWrapper有多成员import和捕获闭包，继承18操作。见 [hepta/hia_byte_wrapper_native.py](https://github.com/TrillionniumFoundation/Hepta/blob/bfab4f1a168e96a8ad3c1333811eb326eb27fe51/hepta/hia_byte_wrapper_native.py)：10–33。 | Emitter四adapter不是这个额外集合的完整计数。 |
| ELF writer适配 | bytes.fromhex、可变参数call、八目标unpack、callback、Python generator；排序/regex/对象仍hosted。见 [hepta/hia_machine_object_native.py](https://github.com/TrillionniumFoundation/Hepta/blob/bfab4f1a168e96a8ad3c1333811eb326eb27fe51/hepta/hia_machine_object_native.py)：1–60。 | ELF策略进入HIA不代表这些效果已原生拥有。 |
| 原始输入与detached Core | _decode、VerifiedProgram.as_dict、selected Core之后的字典物化、composite/legacy分流。对应kernel可以显式选HIA。见 [hepta/hia_program.py](https://github.com/TrillionniumFoundation/Hepta/blob/bfab4f1a168e96a8ad3c1333811eb326eb27fe51/hepta/hia_program.py)：378–489、1045–1082。 | 一个JSON/Core image映射或旧receipt不等于同次完整准入。 |
| Module/package/ABI | 完整图/接口/returned-loan关系、锁和文件读取、scalar export筛选、目标限制。selfhost续接传完整Core。 | export-only子集、mock source gate不能替代真实整条调用。 |
| Worker/运行/交付 | Python envelope/service、scratch/进程监督、manifest/source/loaded身份、ELF inventory、原子发布和journal。 | compiler已执行、object已生成均不等于目标object执行或whole Worker自举。 |

## 四、实现缺口、选择策略、资格缺口分别记录

| 项目 | 当前准确分类 | 报告/ledger口径 |
|---|---|---|
| 通用18 primitive +4 adapter退休 | 实际仍依赖宿主对象实现；不是只补测试的问题。 | HOST_OBJECT_RETIREMENT未闭合，明确只指该generic bridge；不推断所有selfhost调用都有这22种效果。 |
| 默认hosted路线 | 有意保留的默认实现；显式owner/producer不自动激活。 | 不称偷偷fallback；已审selected错误路径拒绝而非重试旧policy。 |
| 当前七方法Emitter | 七模式代码/加载/绑定存在；旧六模式110/112方法开发记录不能继承给successor。 | 实现存在与当前来源native/cold/caller资格分别记。见 [docs/HIA_CORE_EMITTER_NATIVE.md](https://github.com/TrillionniumFoundation/Hepta/blob/bfab4f1a168e96a8ad3c1333811eb326eb27fe51/docs/HIA_CORE_EMITTER_NATIVE.md)。 |
| Module/package selfhost continuation | 完整Core续接已实现；文档SourceTests的graph/compiler为mock。 | 缺匹配来源端到端证据时记录资格待定，不写尚无续接实现。见 [docs/HIA_MODULE_SELFHOST_CONTINUATION.md](https://github.com/TrillionniumFoundation/Hepta/blob/bfab4f1a168e96a8ad3c1333811eb326eb27fe51/docs/HIA_MODULE_SELFHOST_CONTINUATION.md)。 |
| Current-module五profile | 具体producer和原workflow存在；本审未核匹配bfab/Runtime ac的逐profile实际终态。 | 不授予PASS，也不能据此断言未实现或从未运行。 |
| Owned scalar wrappers | 已有有限owned-byte替代；其余emit/metadata仍hosted。 | 历史2c9的287入口/371观察/13large不移作bfab全Core或target object资格；当前退休计数仍0。 |
| 全Core/whole Worker自举 | primitive compiler、组件控制、raw admission和hosted服务属于不同层次。 | 不将任一局部PASS、pin、codegen标志或旧Python方法被禁用合成whole-language/whole-Worker自举或证明。 |

补充：[tools/hia_selfhost_contract.py](https://github.com/TrillionniumFoundation/Hepta/blob/bfab4f1a168e96a8ad3c1333811eb326eb27fe51/tools/hia_selfhost_contract.py)：3274、3393仍保留相关退休计数0；[docs/HIA_CORE_BACKEND_SUPPORT_RESULT_V1.md](https://github.com/TrillionniumFoundation/Hepta/blob/bfab4f1a168e96a8ad3c1333811eb326eb27fe51/docs/HIA_CORE_BACKEND_SUPPORT_RESULT_V1.md)明确support扫描不是完整Emitter或对象ABI退休。源码尺寸上限不是全容量执行证据；本审没有恢复已停止的容量/target-ABI任务。

## 五、可直接引用的修订结论

> 在固定bfab功能源码中，显式HIA Core-lowering/Emitter已经承担其控制策略，但仍通过18种宿主对象primitive和四个Emitter机械adapter完成Python对象效果；原生continuation调度没有移除这些效果。普通显式selfhost与current-module的有限编译路线绕过这套Emitter回调，使用选定原生编译器，同时保留各自的Core读入/物化/验证、ABI筛选、custody、进程与发布职责。Byte-wrapper和ELF writer还存在另行统计的宿主adapter。因此18+4应记为具体generic bridge的未退休职责，而非全部编译路线的统一剩余计数。当前未识别新的必修源码缺陷；有限实现、默认选择策略、未核匹配来源的执行资格和通用宿主运行时退休应分别记录。

本审不提出新的项目执行、资格器或容量计划，也未修改源码、预算、选择器、原资格或停止状态。最小改动是更新审计文字/分类字段，而非为减少计数改变既有语义。
