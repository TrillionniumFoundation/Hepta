# HIA 架构判断与持续实现 V35

本版接续 [V34 固定文档](https://github.com/TrillionniumFoundation/Hepta/blob/d66d2a99e1ff1567329af62b3f042e2c1a0ac99b/docs/audit/HIA_ARCHITECTURE_DECISIONS_V34_ZH.md)。文中提交、原件和审阅回执均使用固定身份；排队及运行状态只表示本版所据的最后一次观察，不表示实时状态或持续后台运行。后续结果必须另行绑定实际提交和原件。

**HIA 已有独立的类型化抽象汇编语义和有限目标的直接机器码路径，完整自举、全部宿主职责替代和任意目标上的端到端安全仍未闭合。** 本版新增的实质进度是：`612ec36`与`7e19cbd`正式Native通过，7e19的Source907及Formal152通过；完整f0所需v2已在`9d87be7`登记，但其Native在关键词阶段失败。Runtime `fe65d81`配对7e19的独立MCP已PASS，同时原Rust CI在fmt门FAIL。实际Hepta工作分支已合流到`96c2c027`；这些旧提交结果不转签新head、Runtime5ea30后继或完整f0 v2。[7e19 Source 主审](evidence/v35/hepta-7e19-source-root-review.json)、[7e19 Formal 主审](evidence/v35/hepta-7e19-formal-root-review.json)、[9d87 发布主审](evidence/v35/resource-v2-registration-root-review.json)、[Runtime 最终主审](evidence/v35/runtime-fe65-published-root-review.json)

**主分支当前性更正：** Root 在 **2026-12-14 05:43:34 UTC** 只读观察到，Hepta main 已由外部工作推进到 [1f42d962952a9ab76ac9d09be453d074e587b7fb](https://github.com/TrillionniumFoundation/Hepta/commit/1f42d962952a9ab76ac9d09be453d074e587b7fb)，Runtime main 推进到 [8da8ca25a59c186c155d9456ae17bd3836e53dd5](https://github.com/TrillionniumFoundation/hepta-runtime/commit/8da8ca25a59c186c155d9456ae17bd3836e53dd5)。本任务已验收的 `dafd797/441ff80` 因而是历史基线，不再称为当前 main。Hepta工作分支已实际合流到`96c2c027`（parents `9d87+1f42`）；Runtime工作分支已发布`5ea30beb`，parents `[fe65,8da]`，与实际Hepta96c2构成当前工作pair。合流资格须逐提交取得，不能迁移旧CI结果。整体目标保持 **OPEN**。

## 一、对九项架构问题的直接回答

| 问题 | 当前可以成立的结论 | 不能据此推出的结论 |
|---|---|---|
| HIA 是否为独立的智能化汇编语言？ | HIA 有独立语法、Core、类型、效果和资源语义；Agent 可以围绕它提出和选择优化候选。 | 语言独立不等于所有 Python/Rust 宿主实现已经被替代，也不等于模型自身构成可信语义。 |
| 汇编器能否直接生成机器码？ | 已有受限 x86_64 对象、链接和装载链，以及 ARM64/Mach-O、ARM64/ELF 的有限实机证据。 | 不能把已支持的 profile 扩写为任意 HIA 程序、任意 ABI 或任意系统均已支持。 |
| 能否用 HIA 实现自己的整套后端 Core？ | 已实现部分自举职责，原 f121 十函数资源闭包有实际运行证据；完整 f0 的125函数输入与新 v2 源码已经登记。 | 完整 f0 的对象、链接和实际执行尚未通过；旧 B0 方法的五次编译返回不是完整自举闭环。 |
| Agent 是否应通过 Runtime/MCP 使用 HIA？ | 已验收历史配对的11工具和 MCP40 已通过；新资源工作区采用独立、默认关闭、固定四 owner 的编译 profile。 | 新 profile 不接收 live pointer 或任意资源槽，不因此开放资源目标执行、evaluate、adopt 或 rollback。 |
| 能否完全由 contextual AI 负责优化？ | 可以让 Agent 做算法、布局、跨模块和预算选择，并交给确定的检查与测量链验证。 | 模型建议不自动具有语义正确性、权限或性能优势；必要的 lowering、ABI、发码和验收规则仍须存在。 |
| NDU 是否能宏观优化代码？ | 可以把“改哪里、测什么、何时停止”作为明确的受约束控制问题；已有选择器和离线合同。 | 本轮实际模型调用仍为0，没有真实模型净收益或持续学习已完成的证据。 |
| Verifier 能否保证绝对安全并全面超越 Rust？ | 可以在已声明假设和模型中证明具体性质；正式 Formal152与7个Lean模型源码内114项定理已有通过证据。 | 不能推出完整实现到机器码、OS、硬件的无条件安全，也不能把抽象证明数当实现覆盖率。 |
| 能否全局优化并保证比 Rust/C++ 更快？ | 可以针对固定工作负载做公平对照，保留有效的机器计划或 Agent 候选。 | 有限内核结果不能证明全局最优，也不能保证任意程序、设备和成本口径都胜出。 |
| 一套源码能否覆盖所有局域网设备和手机？ | 共享 Core、按目标 ISA/ABI 生成程序是合理方向；已有 Linux、Mac、Android 的有限证据。 | 网络可达不等于目标 ABI、系统库、App、GPU/NPU 或完整移动端服务已经适配。 |

这些判断继承 V34 的语言、形式化、平台和性能边界；本版只在下面列明的新证据范围内更新状态。[V34 九问题及历史证据](https://github.com/TrillionniumFoundation/Hepta/blob/d66d2a99e1ff1567329af62b3f042e2c1a0ac99b/docs/audit/HIA_ARCHITECTURE_DECISIONS_V34_ZH.md)

## 二、实际提交、通过范围和未完成门

| 对象 | 固定提交与树 | 已有证据及边界 |
|---|---|---|
| Hepta 已验收历史基线 | [dafd797f12c3175241d5977166a243db51b2cea7](https://github.com/TrillionniumFoundation/Hepta/commit/dafd797f12c3175241d5977166a243db51b2cea7)，tree `37ab1fd742e3c487c79fc9bca0ef92bc1bb7fcf4` | 正式 Source842、Formal152；Native64组、1622次观察、1499个唯一测试 ID 通过。不代表后来 main 增量已验收。 |
| Runtime 已验收历史基线 | [441ff80ccefccd3f9178aa6ab12ce8c977d7a49e](https://github.com/TrillionniumFoundation/hepta-runtime/commit/441ff80ccefccd3f9178aa6ab12ce8c977d7a49e)，tree `d8831a5f0774c7d29ecaa2385ed00a29b73e08cd` | 正式76个唯一 Source/语言/Installed/Agent ID、cold11、语言1242及 MCP40/11工具通过。其两行配对更新不等于重新运行完整 Rust suite。 |
| 原资源测试修复 | [612ec3677301b0f5a25154a0bd00b667d6ef48e9](https://github.com/TrillionniumFoundation/Hepta/commit/612ec3677301b0f5a25154a0bd00b667d6ef48e9)，tree `418377f6f8be9053d89cee8f91cfc4a664ad0b1b` | 同源本地fresh cold11、Native5及正式Native均通过；正式65组/1627次观察/1504唯一ID/123次重复，93steps全成功。不转签后继v2。 |
| Agent 资源工作区 Hepta 版本 | [7e19cbd7431c13acb8c9ffdf77be6f5676914674](https://github.com/TrillionniumFoundation/Hepta/commit/7e19cbd7431c13acb8c9ffdf77be6f5676914674)，tree `e761f0aa94acca76ff3112c7520847dd65bcdedc`，sole parent `612ec36` | 3364文件、90,483,201字节；正式 Source907/14组、Formal152通过。Native已终态PASS：66组/1630次观察/1507唯一ID/123次重复全OK；Runtime fe65与本提交的独立资源MCP也通过，不转签新pair。 |
| 已登记 v2 与诊断后继 | [9d87be7625333676c0329cc8d88abfb2f1f0b236](https://github.com/TrillionniumFoundation/Hepta/commit/9d87be7625333676c0329cc8d88abfb2f1f0b236)，tree `ea390edf74822af3ada980a661a5ee21261d3f26`，sole parent `7e19cbd` | 3377文件、91,437,554字节；来源与生成元数据已核，正式Source14组/925唯一ID通过。Source42属于前一候选树，最终文档/支持清单后继另有 Source9。Native原关键词bundle在180秒期限后FAIL，nested checks为null；Formal仅有终态PASS观察，原日志存储回执尚缺。完整f0、新v2安装及MCP未验收。 |
| 当前Hepta合流候选 | [96c2c0279c2390e3c3d67d52ac36b7d648a289d6](https://github.com/TrillionniumFoundation/Hepta/commit/96c2c0279c2390e3c3d67d52ac36b7d648a289d6)，tree `839cfc87b7d5bbc8f28bfb975df7167ac28e6626`，parents `9d87be7+1f42d96` | 保留登记/诊断与ARM proof增量；新作业queued。ARM Source5仅结构化terminal观察及support两轮hash，不称完整原件已回收。 |
| Runtime 资源 profile 候选 | [fe65d8144e8ef7a49246126a3e5ec871de5af8b8](https://github.com/TrillionniumFoundation/hepta-runtime/commit/fe65d8144e8ef7a49246126a3e5ec871de5af8b8)，tree `db3ce7aaabd8eedb01a6f07b9746cf55be101c18`，sole parent `441ff80` | 5365文件、163,850,464字节；13路径/43 hunks，固定配对 `7e19cbd`。本地 Source71、Catalog11及官方投影检查通过；独立Audited MCP已PASS；原Rust CI在Python前置62项（含Catalog11）通过后fmt FAIL，后续Rust步骤skipped。 |
| Runtime实际最小后继 | [5ea30bebfed30c1f6c59813ea67bae03a77eb837](https://github.com/TrillionniumFoundation/hepta-runtime/commit/5ea30bebfed30c1f6c59813ea67bae03a77eb837)，tree `4d3741fc6c65e4b4e9bad0bc39b292029daf78bf`，parents `fe65d81+8da8ca2` | 4路径/8hunks，仅原fmt六处及两workflow改配96c2；5365文件/163,850,448字节。官方family/REA两轮稳定且正文等fe65，无metadata变更、无新资格。 |

历史基线的资格与当时快进记录见 [V34 主审](https://github.com/TrillionniumFoundation/Hepta/blob/d66d2a99e1ff1567329af62b3f042e2c1a0ac99b/docs/audit/evidence/v34/root-verification.json)、[Hepta Native 原审](https://github.com/TrillionniumFoundation/Hepta/blob/d66d2a99e1ff1567329af62b3f042e2c1a0ac99b/docs/audit/evidence/v34/hepta-dafd-native-root-review.json)和 [Runtime441 原审](https://github.com/TrillionniumFoundation/Hepta/blob/d66d2a99e1ff1567329af62b3f042e2c1a0ac99b/docs/audit/evidence/v34/runtime441-root-review.json)。本版没有把工作分支提升为 main 或部署身份，也没有把新主干的标题当作资格证据。

| 原作业范围 | 固定运行身份 | 本版最后已知状态 |
|---|---|---|
| 7e19 Source | run `49212658079`，job `151395765218` | completed / success；14组共907个唯一 ID，全部 ok。 |
| 7e19 Formal | run `49212658081`，job `151395764828` | completed / success；152个唯一 ID，7个Lean模型源码内114项定理经内核检查。 |
| Runtime fe65 Rust | run `49217787045`，job `151412151859` | completed / failure；Python前置62项（含Catalog11）通过，fmt门FAIL；后续编译、clippy、nextest、release在此job全skipped。 |
| Runtime fe65 MCP | run `49217770889`，job `151412104353` | completed / success；Python5组/90唯一ID全OK；Typed和Resource末态各40项全true，Resource3/70.405秒。完整artifact未逐件读取。 |
| 9d87 Core / Native | run `49219754228`，Source job `151418436947`、Native job `151418436527` | Source completed / success，14组/925唯一ID全OK；Native completed / failure，第12步关键词bundle原180秒期限后FAIL；仅68项前置PASS（4+60+4），nested checks为null，cleanup/source custody为true。首因未知。 |
| 9d87 Formal | run `49219754310`，job `151418436532` | 已观察terminal PASS；原日志请求尚无存储回执，本版不填写新测试计数。 |
| 612ec正式Native | run `49204873741`，job `151370689335` | completed / success；65组/1627观察/1504唯一/123重复，93steps全成功。 |
| 7e19正式Native | job `151395765459` | completed / success；66组/1630观察/1507唯一/123重复，全部OK。 |

7e19 Source 的最大一组为724项，其余13组合计183项；这14组的907项只证明该提交的 Source 门。其原 source gate 也明确 `whole_native_delivery_qualified=false`。Formal的152项属于四组，原状态为`kernel_checked_abstract_models`；`theorem_count:114`是7个Lean模型源码内的114项定理，不是114个模型文件。[Source 原日志](evidence/v35/hepta-7e19-source-original.log)、[Source 主审](evidence/v35/hepta-7e19-source-root-review.json)、[Formal 原日志](evidence/v35/hepta-7e19-formal-original.log)、[Formal 主审](evidence/v35/hepta-7e19-formal-root-review.json)

本版作者读取固定 Git 文档、索引和审阅回执；原 Actions 取证由 Root 归口，没有重新请求原日志、触发作业或写入 ref。

## 三、独立语言、汇编器与 Agent 的职责

语言独立性应由语法、语义、操作、类型、控制流和程序身份来判断。一个语言的初始实现用 Python 编写，并不会使它失去语言身份；同样，存在 `.hepta` 文件或把某个程序称为自举编译器，也不会自动证明全部宿主职责已被替换。当前 HIA 有独立 Core、SSA、效果与显式资源约束，因此“独立的抽象汇编语言”是成立的描述。“整套 HIA 原生系统已经完成”则超出了证据。

直接机器码后端应能从已准入的 HIA 表示确定地产生目标字节，处理指令选择、寄存器与栈、调用约定、符号、重定位以及对象格式。在部分路径直接发出机器码成立时，这些职责依然存在。传统后端也明确分离指令选择、寄存器分配、调度和发码等职责；这解释了为何把组件称为 assembler 并不能免除后端正确性要求。[LLVM 官方后端说明](https://llvm.org/docs/CodeGenerator.html)

适合 HIA 的 Agent 接入位置是有来源和能力约束的后端工具边界：Agent 获取语言说明与可用操作，提交可复现候选，读取诊断、证明与机器计划，再请求允许范围内的构建和评测。最终对象、实际加载字节和测量结果必须能回连到同一候选。这样可以把算法选择、数据布局、跨模块改写和工作负载特化交给上下文驱动的 Agent，同时保持编码与验收确定。

是否去掉传统优化器是一个工程选择。当前可以先保留简单可检查的 lowering，把复杂搜索放在 Agent 外层；但不应在没有对照结果时先假设所有编译优化都无用。若 Agent 的候选依赖不成立、证明失败或实测退化，应当拒绝或回滚该候选，而不是修改验收阈值。

## 四、自举闭环与 v2 来源注册

### 4.1 原 f121 十函数闭包与两层拒绝语义

原闭包保留十个函数正文、双资源顺序、循环、bool 条件和完整 mask14 效果。`c626` 的原 Native 用例中存在错误的层次预期：要求“表示前端”拒绝本应由后续准入/对象策略拒绝的输入。正式作业在该断言失败后尚有 28 个后续步骤跳过，不能称为整体 Native 通过。[原失败日志](https://github.com/TrillionniumFoundation/Hepta/blob/d66d2a99e1ff1567329af62b3f042e2c1a0ac99b/docs/audit/evidence/v34/hepta-c626-native-original.log)、[原失败主审](https://github.com/TrillionniumFoundation/Hepta/blob/d66d2a99e1ff1567329af62b3f042e2c1a0ac99b/docs/audit/evidence/v34/hepta-c626-native-root-review.json)

`612ec36` 只更改测试与相应支持清单两条路径，没有改生产发码、生成的 HIA 或预算。重复 effect 的控制改为先保留原表示包，再独立验证 Core 的 `E_HIA_EFFECT` 拒绝和实际对象前端拒绝，并检查输出哨兵不变。旧 v3 控制保留完整原十函数包和 round-trip 身份，再由旧对象 profile 明确拒绝。其余入口参数三项、描述符七个字及旧自边控制继续保留。

此前完成的实际验收使用 `612ec36` 的完整源文件，未复用旧 cold：cold 11 项全过，Native 原 5 个方法全过，原 stderr 为 9.569 秒。28 个目标 owner 的原请求 SHA 均已关联，结果为 19 次正常完成、4 次预期 SIGILL、5 次入口前拒绝；23 份 parent 记录中的 26 个区域 canary 均成立。这里不推导任意部分写入都具有原子性，也不声称执行了循环拒绝的目标。[完整主审](https://github.com/TrillionniumFoundation/Hepta/blob/d66d2a99e1ff1567329af62b3f042e2c1a0ac99b/docs/audit/evidence/v34/resource-612ec-native-root-review.json)、[原 stderr](https://github.com/TrillionniumFoundation/Hepta/blob/d66d2a99e1ff1567329af62b3f042e2c1a0ac99b/docs/audit/evidence/v34/resource-612ec-native.stderr)

三个 B 代均为 673413 字节且 SHA256 相同；变异链保持 `M1 != M2 == M3`。主审逐一检查了完整 3358 条 Git 文件内容，并把 cold 的 1160 个来源 SHA 与之对应。131 份公开记录中有 97 份为原字节、34 份为明确的私有路径投影；两者没有混称。约 33.6 MB 的嵌套资格正文、三个 B 二进制正文和全部 518 个 fixture 正文没有由主审全部下载，本报告不声称已经逐字审完这些内容。

正式`612ec36`原Native现也已通过：65个unittest分组、1627次观察、1504个唯一ID、123次重复观察，全部93个steps成功；cold11与语言1242分别成立。计数不等于唯一机器执行次数，也不给后来v2、完整f0、当前main或Runtime转签。[正式原日志](evidence/v35/hepta-612-native-original.log)、[正式主审](evidence/v35/hepta-612-native-root-review.json)。

### 4.2 完整 f0 的原规模没有改变，B0 方法失败也没有被覆盖

完整自举 Core 的原始输入仍为466227字节、125个可达函数、1470个块、8136条操作和1849个调用。入口为 `readbuf, mutbuf, mutbuf -> u32`。f110带bool参数，内部比较可产生bool中间值，但f110返回u64；125个函数中仅f0返回u32，其余124个返回u64。五处`fill_range`和f45的严格直接尾调用保持原样。此前三份 v2 HIA 产物为400506、200157和129646字节，两轮一致、Source16通过；这些是生成及 Source 证据，不能代替完整 f0 机器程序实际运行。[V34 v2 原审](https://github.com/TrillionniumFoundation/Hepta/blob/d66d2a99e1ff1567329af62b3f042e2c1a0ac99b/docs/audit/evidence/v34/resource-v2-source16-root-review.json)

后续恢复的 B0 方法原件给出了更具体的失败边界：五次编译调用已经返回，随后方法把 `pathlib.Path` 传入要求显式文本路径的原选择接口，触发 `native helper path must be explicit text without control characters`。失败发生在新 image selection 之前。**新 v2 image 实际执行数为0，完整 f0 对象/链接/执行资格均为0。** 这不是观察到的目标程序超时或编译器语义失败，也不是五份编译结果已经执行。[B0 原件主审](evidence/v35/resource-v2-b0-method-failure-root-review.json)

四处路径 wrapper 的精确修法仅被审阅，尚未执行。旧实验方法还缺少真实公共 builder 的三次 `current_sources` 比较；改路径类型不会补齐来源资格。旧实验路线已停止作为下一资格入口。后续应走已登记的真正公共 builder，保留初始来源快照及原三次比较，不能用旧 B0/cold 结果给新 v2 转签。

新的公共入口静态审查逐项核对了完整125个原函数 span、f110的bool参数与内部比较值（返回u64）、五处填充和 f45 尾调用，没有确认新的静态代码阻断，但尚未产生新的 Native 结果。下一方法必须分别给出三种结论：四个 byte owner 及完整 f0 对象/链接的构建结果仍标记 `UNEXECUTED`；由完整 f0 编译一个固定小输入的实际结果；由完整 f0 编译466227字节完整原输入的实际结果。小输入通过不替代完整自编译。[公共入口前置静态审阅](evidence/v35/resource-v2-f0-prerequisite-peer.json)

完整输入的三个 payload 依次是 R466227、W582349、W1048576 字节，合计2MiB；资源顺序、每区1MiB、原目标2秒保持。每个实际加载的 image 仍受1MiB界限，linker 的8MiB输出能力不扩大 loader 界限。旧 cold image 的673413字节仅提示容量压力，不能预言新 v2 的输出；实际输出长度、字节和2秒内完成状态仍为 UNKNOWN。128函数、1536块、8192操作的产品容量没有提高。


公开完整f0方法现已冻结到96c2：方法63,702字节，两项独立审阅发现的证据缺陷已修复，最终写文件及stdout flush均受同一期限约束，原编译完整1 MiB输出缓冲区同时绑定文件、receipt和stdout摘要。当前版本实际只执行了10项定向Source控制，全部通过；旧9d87方法20项结果不转签。方法及plan的执行开关仍为false，完整f0构建、两项目标执行均未开始。当前工具身份仍是已观测本地Python3.14.4，GitHub的3.14.10必须另取真实解释器身份并复核后才能运行，不能只改版本号或自动接受任意新摘要。[方法索引](evidence/v35/resource-v2-public-method-index.json)、[独立复核](evidence/v35/resource-v2-public-method-peer.json)、[实际Source10原stderr](evidence/v35/resource-v2-method/source10.stderr)、[完整方法说明](evidence/v35/resource-v2-method/RESOURCE_V2_PUBLIC_METHOD.md)。

### 4.3 9d87 完成的是登记、元数据和有边界的 Source 检查

`9d87be7` 相对实际父提交 `7e19cbd` 是24路径/47 hunks：13条 v2 路径、6条登记路径、3条未来失败证据保全路径及2份官方生成元数据。13条 v2 路径中，最终修正的是文档状态；其余12份实现保持冻结正文。源清单中的1178行均已与完整树逐项关联，加支持合同自身后为1179；Core admission 仍是原40项，其组成正文未变。生成器登记从86变89、Source selectors 从137变139、资源从188变192，这些都是库存或选择器计数，不能写成测试、Native 或自举完成百分比。[最终发布主审](evidence/v35/resource-v2-registration-root-review.json)

原 Source42 在候选树 `86d02e990398bd1bac0ce7933324182780a7fff2` 实际运行，42个唯一方法、69.195秒、OK。最后只改变 `docs/HIA_RESOURCE_MODULE_KERNEL_V2.md` 和其在 `docs/HIA_SELFHOST_CORE_SUPPORT.json` 的依赖摘要；官方元数据两轮及检查成立，coverage 正文未变。最终树另跑原资源/合同 Source9，9个唯一方法、0.508秒、OK。这9项是重复已有选择器的后继验证，**不能和42相加成51个独立新测试，也不能把42的原运行身份改写成最终树**。[最终小索引](evidence/v35/resource-v2-registration-index.json)、[两路径文档修正独审](evidence/v35/resource-v2-document-identity-peer.json)

登记状态仍为`SOURCE-REGISTERED`，但原Native门现已在第12步关键词bundle的180秒期限后FAIL；只有68项前置PASS，nested checks为null，cleanup/source custody为true，首因仍未知。完整f0对象/链接、三资源目标、新v2安装及MCP仍无通过原件。实际96c2合流不覆盖这次失败，须按自己的源和门取得结果。[9d87原Native失败日志](evidence/v35/hepta-9d87-native-original.log)

## 五、Runtime/MCP 的新资源编译路径

MCP 提供工具发现、schema 和调用边界，适合作为新语言的可发现接口；协议本身不证明编译器、安装包或候选正确。已验收的 `dafd797/441ff80` 配对具备11工具、MCP40及既有 Typed 编译路径。新资源 profile 的接口、源码、安装产物与原生构建需要自己的固定配对。[Runtime441 原资格](https://github.com/TrillionniumFoundation/Hepta/blob/d66d2a99e1ff1567329af62b3f042e2c1a0ac99b/docs/audit/evidence/v34/runtime441-root-review.json)

### 5.1 7e19 与 fe65 接合了什么

Hepta `7e19cbd` 已把服务、bridge、catalog、来源清单、资源打包和三项新安装/Agent Native 控制接起来。V34 记录的 Core 闭包缺项已补为40；这是 `hia_resource_module_native.py` 的实际入门依赖补全，不是新增40个原生功能。此前单一 retained `read_build` 的 journal AST 守卫已按两个明确 owner 和各自分支位置接合，保留完整形状与唯一性，而没有把任意 native 字段加入白名单。正式Source907和静态独审分别支持其列明的源码范围；现原Native也已PASS，66组/1630观察/1507唯一ID/123重复全OK，不能转签后继。[7e19 Source 主审](evidence/v35/hepta-7e19-source-root-review.json)、[前一检查点及旧失败](https://github.com/TrillionniumFoundation/Hepta/blob/d66d2a99e1ff1567329af62b3f042e2c1a0ac99b/docs/audit/evidence/v34/resource-agent-root-source-checkpoint.json)

Runtime `fe65d81` 增加 `hepta.hia.agent.resource-workspace-elf.v1`，通过9个 operator 私有字段固定 graph、object、linker、frontend 四个 owner。字段必须完整匹配，默认关闭，与既有选择互斥；原11工具的调用方输入 schema、旧 Typed 选择和调用保留。新 profile 是编译工作区到 ELF 的服务，尚不接收目标程序的 live pointer、资源槽或所有权授权，也不开放资源目标 evaluate/adopt/rollback。[Runtime 最终主审](evidence/v35/runtime-fe65-published-root-review.json)、[独立13路径审阅](evidence/v35/runtime-fe65-independent-peer.json)

需要完整保留的构建原件数量为 `4*M+6`：每模块4份、整体6份，现有64模块界对应262份。Runtime 保持单文件8MiB、总读回64MiB、原45分钟作业和60000ms调用 context。新的固定 profile 拒绝检查安排在完整构建原件回读前，但所有原读回、replay、owner、清理与 source-after 关联仍须完成；普通预算拒绝不能冒充预期 profile 拒绝。两模块样例的14份原件也不能缩成只看摘要。[最终行为与预算核对](evidence/v35/runtime-fe65-published-root-review.json)

### 5.2 哪些结果已经实际发生

冻结 Runtime 作者视图上的本地 Source 为71/71、1.103秒，保留原60项并增加11项；catalog 为11/11、0.642秒。这些是本地 Python3.12.16 Source 结果，不是新 Rust 或真实资源 MCP。官方 family 与 REA 方法已用固定源码和固定快照完成两轮稳定的 source projection；原441的五字段不一致失败保留，原上游引用真实性仍明确为 `NOT_REVERIFIED`，不能把重新生成投影称为上游原件重新认证。[Source、catalog 与投影主审](evidence/v35/runtime-fe65-published-root-review.json)

全仓561份 Rust 文本已按路径、mode、Git 身份与实际 fe65 完整树对应，未发现声明之外的显式 profile literal 初始化遗漏；这不是 macro expansion 或 cargo 编译结果。正式Rust原job已在fmt门FAIL；其Python前置62项（含Catalog11）通过，但后续编译、clippy、nextest、release在此job均skipped。独立Audited MCP原job已PASS，两条事实须分开记录。本版没有把新 Rust 测试定义数、静态搜索或候选发布当成实际通过。[Rust 文本库存](evidence/v35/runtime-rust-source-inventory.json) [原fmt失败日志](evidence/v35/runtime-fe65-ci-original.log)、[独立MCP原日志](evidence/v35/runtime-fe65-mcp-original.log)。

独立MCP原日志记录Python5组、90个唯一ID（71+10+3+3+3）全OK，其中Source71为0.789秒，资源安装/Agent原3项为70.405秒。两份末态JSON分别是Typed40项和Resource40项全true，不相加成80个独立检查。Resource四项是实际MCP/SSH编译、机器证明及执行路由拒绝、原module/Core/ELF字节关联和重启replay保留原owner。这是编译profile的实际结果，不开放资源目标执行或采用；完整report及artifact正文尚未逐件验收。

当前 fe65 的 Hepta 固定值是 **7e19，不是9d87，也不是刚推进的外部 main**。后续若更换依赖，必须重新核 catalog、真实安装、四份 owner manifest、worker 内容及所需正式生成物，不能只替换提交标签再沿用本版结果。原历史安装服务的 manifest 读取与运行字节观察只说明当时服务身份，本轮候选发布不等于部署新服务。[历史安装发现主审](https://github.com/TrillionniumFoundation/Hepta/blob/d66d2a99e1ff1567329af62b3f042e2c1a0ac99b/docs/audit/evidence/v34/live-hia-discovery-root-review.json)

配对实际96c2的最小Runtime后继现已发布为[5ea30bebfed30c1f6c59813ea67bae03a77eb837](https://github.com/TrillionniumFoundation/hepta-runtime/commit/5ea30bebfed30c1f6c59813ea67bae03a77eb837)，tree `4d3741fc6c65e4b4e9bad0bc39b292029daf78bf`，parents `[fe65,8da]`。仅4路径/8hunks：原fmt两文件六处格式变化和两workflow的精确Hepta pin。最终源上的官方family/REA两轮均PASS，正文等fe65，无metadata变化；上游原引用仍为`NOT_REVERIFIED`。实际commit/ref已核，新CI及该pair资格待验，原fe65两项不同结论保留。[后继Root主审](evidence/v35/runtime-5ea30-root-review.json)

## 六、NDU 适合优化哪些宏观行为

NDU 可以针对 Agent 的动作序列选择“下一步做什么”：重写哪个模块、为哪个候选分配测试预算、何时继续搜索、保留哪个已验证版本、何时停止无收益的改写。目标应把任务质量、延迟、成本、失败风险和验证成本放入同一明确的评价问题，同时把语义等价、权限、来源和资源限制作为硬约束。

这样的设计可能改善代码开发效率，或在固定工作负载上找到更好的机器程序，但“选择器表现较好”和“模型实际发现更好的程序”必须分别测量。已有 64 个配对选择器场景、128 项选择器检查和 64 次有限原生对照；它们不能充当真实模型优化收益。公共 completion 合同的 18 项检查为离线检查，没有发送 HTTP 模型请求、使用 key 或产生模型调用。

V34 记录的 CLI 0.144.1 隔离能力缺项属于历史拒绝，不能当作当前主机唯一版本；它仍保留为旧 pilot 的 HOLD 依据。新版本中即使存在同名 flag，也要确认对应行为和管理配置的实际语义，不能把请求关闭某能力当成它已经关闭。当前没有新的、满足原隔离合同的模型运行证据。

公共 completion 是独立、显式配置、默认离线的路径；18项离线检查只验证配置、请求和 accounting 边界，不代表真实 HTTP 调用成功。ChatGPT 登录不等于独立 API key，也不能替代精确模型 revision 和必要配置。下一次实际实验须先冻结可用提供方、实际模型、调用和 token/成本上限、配对基线与失败处理，再记录真实 usage。当前实际模型调用数仍为0；不得虚构 token、模型回复或模型收益。[V34 NDU 与离线合同范围](https://github.com/TrillionniumFoundation/Hepta/blob/d66d2a99e1ff1567329af62b3f042e2c1a0ac99b/docs/audit/HIA_ARCHITECTURE_DECISIONS_V34_ZH.md)

## 七、形式化安全需要证明实现与运行字节的关系

可证明的陈述应当形如：在明确的前置条件、环境模型和可信基础下，某程序满足指定性质。性质可以包括内存范围、资源权限、效果、算术约束、状态机不变量、非干扰或算法结果；这类应用性质可以超出 Rust 类型检查器直接承诺的范围。Rust 本身也将 unsafe 的正确性和未定义行为边界列为需要程序遵守的条件。[Rust 官方 UB 说明](https://doc.rust-lang.org/reference/behavior-considered-undefined.html)

7e19 的正式 Formal152 项和7个Lean模型源码内114项经内核检查的定理说明相应模型命题成立，部分 Core 也有实际加载控制；尚未建立全部解析器、准入器、lowering、编码、链接、装载和目标机器的完整精化关系。证明模型正确、模型对应实现、实现对应最终实际执行字节，是三个不同的要求。该结果没有给9d87或新外部main转签；7个模型源码的确切清单见[固定formal说明](https://github.com/TrillionniumFoundation/Hepta/blob/7e19cbd7431c13acb8c9ffdf77be6f5676914674/formal/README.md)。[7e19 Formal 主审](evidence/v35/hepta-7e19-formal-root-review.json)Lean 的证明检查也以形式命题和内核规则为基础，不会自动证明未建模的系统。[Lean 官方命题说明](https://lean-lang.org/doc/reference/latest/The-Type-System/Propositions/)

可信基础还包括验证器本身、种子、操作系统、硬件、驱动和 FFI。即使已验证的编译器也明确界定自己的语义保持范围和外部假设；因此应借鉴这种明确边界的做法。[CompCert 官方说明](https://compcert.org/man/manual001.html)

要兼顾安全和性能，优先在静态阶段证明并消去可以消去的检查；对无法静态建立的运行期条件保留实际检查。不能为了声称“汇编级极致性能”删除尚未证明多余的边界控制。独立可检查的转换证书、最终对象校验与加载字节身份，可减少黑盒信任，但不能推出无条件的绝对安全。

## 八、性能与跨平台的实际结论

本版没有新增设备实测；下列平台结果保持原提交、原程序和原方法的范围，不转签9d87、fe65或后来主干。

当前有限 MachinePlan v1—v4、三个内核和 31 轮历史测量存在不同方向的结果，没有全局最优搜索器或普遍优于 Rust/C++ 的证明。下一轮对照必须使用同一语义、输入分布、硬件、编译器版本和选项，区分编译/验证时间、启动成本、稳态耗时、峰值内存和必要时的能耗。针对固定任务胜出是有价值的结果，但不能泛化成任意程序优势。[此前性能范围](https://github.com/TrillionniumFoundation/Hepta/blob/d66d2a99e1ff1567329af62b3f042e2c1a0ac99b/docs/audit/HIA_ARCHITECTURE_DECISIONS_V32_ZH.md)

| 目标 | 已有实际证据 | 尚未涵盖 |
|---|---|---|
| Linux x86_64 | 正式原生对象/链接/装载链，新增 f121 双资源执行 | 整套 HIA 替代所有宿主服务与任意程序精化 |
| Mac ARM64 | e639 同源 22 输入，11 程序/868 用例；22 loaded-text 与 22 RX map 观察 | 完整 ARM64 自举、全部浮点/SIMD、系统级功能 |
| Android ARM64 | e639 同源 22 输入，11 程序/868 用例；对象到可执行到 loaded-text 字节关联 | runtime RX map 未观察，仅有静态 ELF 权限；完整 Bionic/JNI、App、GPU/NPU |
| Windows 及其他组合 | 本轮未建立对应实机资格 | 各自 ISA、ABI、对象格式、系统接口和装载器 |

Mac/Android 的现有实测仍使用宿主 Python ARM64 发码与外部观察工具，不是整套 ARM64 HIA 自举完成。Android 的 ABI、调用约定和系统库边界需要按目标实现；局域网传输能力不会自动消除这些差异。[Android 官方 ABI 文档](https://developer.android.com/ndk/guides/abis)

“一套代码”合理的目标是共享语义明确的 Core，并为每个目标生成对应 ISA/ABI 的程序。跨设备二进制通用、操作所有手机 App、使用每个厂商 NPU 是另外的集成工作，须通过对应设备和服务验证。

## 九、原失败、证据保全与读取边界

### 9.1 b384 的首因仍未知，新增诊断只改善后续观察

旧 b384 的 campaign 在完整 u8 工作负载未完成时抛出原 `QualificationFailure`。该 artifact 的身份和未过期状态曾被核实，但实际下载未得到正文；旧 evaluation、ledger 和 owner 具体失败内容没有恢复，因此首因仍为 **UNKNOWN**。后来 dafd 上对应测试两次成功，不能据此把旧失败解释成计时偶然、断言错误或已经解决的运行原因。[V34 原失败范围](https://github.com/TrillionniumFoundation/Hepta/blob/d66d2a99e1ff1567329af62b3f042e2c1a0ac99b/docs/audit/HIA_ARCHITECTURE_DECISIONS_V34_ZH.md)

9d87 合入的未来证据保全在失败时复制已经接收到的、闭合公共形状的 evaluation 和精确匹配的最后一次 ToolClient request/candidate 引用，自动失败链不再发新工具或目标请求。成功链不新增读取；原异常对象、类型和消息保持；普通诊断错误不替换原失败，控制信号不吞掉。独立 Source17/17、0.030秒是在 Python3.12.16 下验证这些行为，保留原15项并增加2项，不是新的 Native campaign，也不能再与组合 Source42 叠加为独立总数。[诊断 Root 审阅](evidence/v35/campaign-diagnostic-retention-root-review.json)、[独立 peer](evidence/v35/campaign-diagnostic-retention-peer.json)

新记录是对已接收值的规范 JSON 快照，不冒充原 RPC 线上字节。原显式有界读取接口的单件、总量和实际 UTF-8 序列化限额继续保留；缺件、身份不一致、UTF-8 失败或只读到前缀不能伪造完整 body 或零字节原件。保全改动不能逆向补造已消失的 b384 证据，也不能称为首因修复。

### 9.2 原件读到哪里，就只声称到哪里

| 证据范围 | 已确认的读取与身份 | 明确保留的限制 |
|---|---|---|
| 7e19 Source/Formal | Root 完整取回并封存两份原日志，分别核907与152个唯一 ID；本版读取固定主审与身份。 | 这两项不替代独立Native原结果，也不代表全部artifact已验收。 |
| 9d87 Source42 前态 | 60份公开记录中45份为原 UTF-8、15份为明确的私有路径投影。 | Root 未独立取得这些投影背后的全部私有原文；42项仍绑定86d02前态。 |
| 9d87 最终 Source9 | 20份公开记录中18份原文、2份明确投影；9项实际 OK。 | 未执行新的 cold、f0、安装或 MCP。 |
| 612 原本地 cold/Native5 | V34 保留131份记录的97原件/34投影、3358源身份和 owner 关联。 | 主审未逐字读完所有嵌套大报告、B 二进制和518份 fixture 正文。 |
| Runtime fe65 | 完整13路径、5365文件图、本地Source71/Catalog11及官方投影已核；独立MCP原日志有90唯一ID与Typed/Resource各40项全true。 | 原Rust fmt FAIL，后续Rust步骤skipped；完整MCP artifact未逐件读取，上游原引用NOT_REVERIFIED。 |
| 612正式Native | Root完整封存原日志，65组/1627观察/1504唯一/123重复、93steps成功。 | 不转签v2；原本地大附件的读取限制仍按单独记录保留。 |
| 96c2的ARM Source5 | 仅结构化terminal观察及support两轮hash。 | raw方法、commands、stderr尚未回收，不称完整原件链；新作业queued。 |
| 旧 B0 方法 | 原失败和五次编译观察已从封存原件恢复。 | 新 image 执行0；原私有 transport/部分正文有读取限度，路径修法未运行。 |
| 历史 Runtime441 | 完整正式原日志支持原配对资格。 | 可选 artifact 完整 ZIP 读取未通过，不能称全部 ZIP 成员已审。 |

Source42/Source9 的读取分层见 [9d87 Root 回执](evidence/v35/resource-v2-registration-root-review.json)；B0 边界见 [原失败回执](evidence/v35/resource-v2-b0-method-failure-root-review.json)；其余原历史读取边界保留在 V34。源码、计划、方法、reader、合成控制、元数据生成和实际目标执行各是不同层次，不能以其中一层的成功替换另一层。

## 十、下一阶段的实际顺序与完成判据

首要任务仍是维护精确来源。Hepta `1f42d96` 的两处ARM proof源码及support摘要已与9d87合成实际96c2，parents `[9d87,1f42]`。Runtime `8da8ca2` 相对441只改REA五字段；现实际5ea30保留fe65源码，仅补原fmt六处及两配对pin，并由原官方方法确认family/REA无需修改，parents `[fe65,8da]`。新工作pair为96c2/5ea30，CI待验。原fe65的fmt FAIL与独立MCP PASS保留在原身份，不改写成合流提交的结果。

| 优先项 | 下一项具体工作 | 可验收结果 |
|---|---|---|
| 合流后的固定配对 | 保留实际96c2/5ea30及其两父关系，观察该pair自己的正式门；ARM proof、资源profile和原诊断均保留。 | 完整source/安装/catalog及原件回连到实际提交；官方family/REA稳定，未手写生成摘要，旧资格不转签。 |
| 收齐既有原作业 | 保留612/7e19通过、9d87关键词失败、fe65格式失败与独立MCP通过；收齐尚缺的Formal及artifact原件，失败按原源诊断。 | 每一正式门都有本提交的原结果；排队和定义不算通过，不为了新分支丢弃旧失败。 |
| 完整 f0 公共路径 | 在实际已登记版本上做同源 fresh cold和四 byte owner 构建，经原公共 builder 产生完整125函数对象/链接。 | 原正文、参数顺序、mask14、容量与来源三次比较保持；构建结果明确 UNEXECUTED。 |
| 完整 f0 实际行为 | 用相同完整 f0 分别编译固定小输入和466227字节完整输入，逐件绑定原输出、owner、清理和来源。 | 两种目标结论分开；原2秒、1MiB加载和2MiB payload界不变，实际结果不靠旧B1或小输入代替。 |
| Resource Agent 安装与 Runtime | 保留已通过的7e19/fe65原结果，在96c2/5ea30固定pair上取得自己的真实installed worker、四owner、九字段配置与资源MCP结果。 | 11工具/旧Typed保持；真实四 owner/安装/catalog/全部原件/replay一致，仍只授予声明的编译能力。 |
| 完全 HIA 闭环 | 按解析、准入、lowering、对象、链接、文件、安装和服务逐职责替代宿主路径。 | 去掉被替代的宿主实现后，仍可由声明种子完成构建、安装和服务；不能仅按函数或测试数量宣布完成。 |
| NDU 真模型实验 | 先确认独立配置与凭据可用性，再冻结确切模型 revision、固定公共输入、预算和配对基线。 | 真实调用、usage、候选、正确性和净收益可审；离线响应不当作模型成功，不更改隔离或账户保护。 |
| 形式化、性能与平台 | 将模型性质映射到实际实现/机器码，并在固定目标做公平性能及系统集成验证。 | 每一性质、工作负载、ISA/ABI和设备独立声明结果与可信基础；不作无条件普遍保证。 |
| 发布与清理 | 在来源和正式资格成立后，由实际发布流程推进合格增量，清理已有真实替代的冗余。 | ref、安装和部署身份分别核对；保留必要失败及来源证据，完成分支收敛而不删未替代职责。 |

这是一份按现有证据制定的后续验收顺序，不是已经完成的结果，也不是自动后台任务承诺。整套 Core 自举、所有设备和 App、绝对安全、普遍快于 Rust/C++、真实模型收益及全部分支收敛仍未关闭；没有把“40小时”要求写成已经完成的事实。

## 十一、固定证据入口

本版原日志、审阅和方法均作为实际文件随同提交保存，完整目录见[证据索引](evidence/v35/index.json)，逐项身份与本版变更范围见[本版主审](evidence/v35/root-verification.json)。每个文件列明原仓库、字节数、SHA256与Git blob身份；历史文件继续固定在V34文档提交。本版状态更新截至2026-12-14 06:39:01 UTC的作业观察，之后完成的动作另按其固定回执记载；排队状态不是实时查询。

| 证据 | 固定入口 | 用途 |
|---|---|---|
| V34 文档基线 | [d66d2a9 / V34](https://github.com/TrillionniumFoundation/Hepta/blob/d66d2a99e1ff1567329af62b3f042e2c1a0ac99b/docs/audit/HIA_ARCHITECTURE_DECISIONS_V34_ZH.md) | 保留九项架构判断、历史通过和读取边界。 |
| 7e19 Source 原日志与主审 | [原文](evidence/v35/hepta-7e19-source-original.log) / [主审](evidence/v35/hepta-7e19-source-root-review.json) | 907唯一 ID、14组；限定 Source。 |
| 7e19 Formal 原日志与主审 | [原文](evidence/v35/hepta-7e19-formal-original.log) / [主审](evidence/v35/hepta-7e19-formal-root-review.json) | 152项、7个Lean模型源码内114项定理；不当作完整精化。 |
| 612正式Native | [原日志](evidence/v35/hepta-612-native-original.log) / [主审](evidence/v35/hepta-612-native-root-review.json) | 65组、1504唯一ID，不转签v2。 |
| 7e19 Native | [原日志](evidence/v35/hepta-7e19-native-original.log) | 66组、1630观察、1507唯一ID、123重复，全OK。 |
| 9d87 Source | [原日志](evidence/v35/hepta-9d87-source-original.log) / [主审](evidence/v35/hepta-9d87-source-root-review.json) | 14组、925唯一ID通过；不抵消独立Native失败。 |
| 9d87 Native失败 | [原日志](evidence/v35/hepta-9d87-native-original.log) | 关键词bundle原180秒期限后FAIL；首因未定位。 |
| 9d87 最终来源 | [实际提交](https://github.com/TrillionniumFoundation/Hepta/commit/9d87be7625333676c0329cc8d88abfb2f1f0b236) / [小索引](evidence/v35/resource-v2-registration-index.json) / [Root主审](evidence/v35/resource-v2-registration-root-review.json) | 最终24路径、3377文件、登记/Source范围。 |
| 最后两文件修正 | [独立窄审](evidence/v35/resource-v2-document-identity-peer.json) | 文档状态与单一依赖摘要；不把 Source42 转签为最终树。 |
| B0 原失败 | [主审](evidence/v35/resource-v2-b0-method-failure-root-review.json) | 五编译观察、Path/str拒绝、新执行0。 |
| v2 公共入口静态前置 | [独立审阅](evidence/v35/resource-v2-f0-prerequisite-peer.json) | 完整125原 span、初始及三次来源核验、三类后续结论。 |
| 未来失败保全 | [Root审阅](evidence/v35/campaign-diagnostic-retention-root-review.json) / [独立peer](evidence/v35/campaign-diagnostic-retention-peer.json) | 只保全已收到的数据，旧b384首因仍未知。 |
| Runtime fe65 | [实际提交](https://github.com/TrillionniumFoundation/hepta-runtime/commit/fe65d8144e8ef7a49246126a3e5ec871de5af8b8) / [Root主审](evidence/v35/runtime-fe65-published-root-review.json) / [独立peer](evidence/v35/runtime-fe65-independent-peer.json) | 固定7e19配对、13路径；原fmt失败与独立MCP通过分别保留。 |
| fe65原正式结果 | [fmt失败原文](evidence/v35/runtime-fe65-ci-original.log) / [独立MCP原文](evidence/v35/runtime-fe65-mcp-original.log) | Rust步骤skipped与MCP90唯一ID、两份40检查分别声明。 |
| 当前工作pair | [Hepta96c2](https://github.com/TrillionniumFoundation/Hepta/commit/96c2c0279c2390e3c3d67d52ac36b7d648a289d6) / [Runtime5ea30](https://github.com/TrillionniumFoundation/hepta-runtime/commit/5ea30bebfed30c1f6c59813ea67bae03a77eb837) / [Runtime后继主审](evidence/v35/runtime-5ea30-root-review.json) | 两仓实际合流；4路径8hunks及官方投影已核，新CI待。 |
| 新 main 的只读身份观察 | [Hepta1f42d96](https://github.com/TrillionniumFoundation/Hepta/commit/1f42d962952a9ab76ac9d09be453d074e587b7fb) / [Runtime8da8ca2](https://github.com/TrillionniumFoundation/hepta-runtime/commit/8da8ca25a59c186c155d9456ae17bd3836e53dd5) | 05:43:34 UTC 的 ref 身份；不以此认定未验收增量合格。 |

既有完整报告仍保留：[V34](https://github.com/TrillionniumFoundation/Hepta/blob/d66d2a99e1ff1567329af62b3f042e2c1a0ac99b/docs/audit/HIA_ARCHITECTURE_DECISIONS_V34_ZH.md)、[V33](https://github.com/TrillionniumFoundation/Hepta/blob/d66d2a99e1ff1567329af62b3f042e2c1a0ac99b/docs/audit/HIA_IMPLEMENTATION_PROGRESS_V33_ZH.md)、[V32](https://github.com/TrillionniumFoundation/Hepta/blob/d66d2a99e1ff1567329af62b3f042e2c1a0ac99b/docs/audit/HIA_ARCHITECTURE_DECISIONS_V32_ZH.md)。
