# 当前 scalar multiobject → 原生编译器的实际缺口与最小切片

## 结论与固定来源

现有工程已经具备完整 primitive workspace 的名字解析、物化、资源语义准入，以及有限的真实跨对象借用调用。尚未连通的关键是：**把当前完整 Core 的准入结果与逐对象真实函数分割绑定起来，并让所有对象使用同一套包含递归预算的当前调用 ABI**。这不是添加一个 mem/mutbuf 类型标签即可完成的工作，也不需要重新设计另一套通用资源检查器。

本报告只读固定产品源码 `1c4823c96d1223ced35020124fc4467e92bdf9c5`，tree `d62ba5cbf0c34b6c2cd15e7ce6b7713ca0d4b2df`。选取 35 个实际文件，共 1,207,195 B，逐项对原正常生成完整来源图核 bytes/SHA256/Git blob；本轮只读副本在分析前后的内容与物理身份全部一致，不将副本物理戳当作原正常构建的物理身份。唯一执行内容为独立 Python 标准库的字节、AST、词法数据分析；没有 import 项目，没有运行生成器、Core checker、HIA、VM、机器码、安装或工作流。

原 53 项来源门及唯一 normal 61/11 门由 Native 线保管，本报告不替代其原结果。前一份三路径 v6–v8→v6–v9 声明修正仍是独立候选，未改此冻结源码。

## 1. 当前代码已经做了什么

| 路线 | 实际实现与接受域 | 本轮能作出的结论 |
| --- | --- | --- |
| 完整 primitive workspace | `hia_core_module_graph_native.encode_workspace/link_workspace` 接受统一 primitive 版本，native graph 负责名字、导入可见性和依赖；真实函数被完整复制、调用目标被绑定，再由原 whole-Core verifier 检查全部调用和资源。 | 内部跨模块调用并不被限制为纯标量；完整语义准入已有，不应说“没有资源模块解析”。 |
| 完整 native workspace 编译 | `generate_hia_core_workspace_pipeline.template` 按 workspace→admission→frontend→compiler 运行；`--core-json` 也只能在完整 admission 成功后返回实际 linked Core。 | 有可复用的真实准入字节边界；此路线仍一次编译完整单体程序，并不自动产生资源多对象。 |
| scalar 五 owner | workspace→完整 admission→projector→module object→linker。实际 projector 固定 v8、纯标量、单块、无资源/返回借用，入口无参数。 | scalar 多对象存在，但接受域不能覆盖当前 selfhost。 |
| borrowed v1/v2/v3 | `_link_borrowed_internal_core` 构造不带 scalar exports 的完整内部 Core，原 verifier 恰调用一次；v1 读取、v2 写入，v3 增加 1–3 个拓扑前向块。 | 已有真实单 mutbuf 跨对象调用、字节读写与有限 CFG；“borrow 不支持”也不准确。 |
| typed/resource workspace | `link_resource_workspace_json` 依次执行六个来源绑定的 HIA owner、完整 nominal lowering、最终 primitive admission，返回准确 Core bytes。 | 现有代码明确标为 development、unpublished，host byte orchestration=true，single executable/fresh cold/production=false。没有把物化能力说成完整 native 多对象产品。 |
| 当前 selfhost borrowed export | `hia_selfhost_borrowed_policy` 可从一次完整编译中选择多个真实借用参数并构造独立接口。 | 它利用当前编译器真实函数表，但不是逐对象 external imports/linking 的实现。 |

35 项精确来源见 `SOURCE_INPUTS.json`。核心对应源码：

- [scalar pipeline](https://github.com/TrillionniumFoundation/Hepta/blob/1c4823c96d1223ced35020124fc4467e92bdf9c5/tools/generate_hia_scalar_workspace_pipeline.py)
- [scalar projector](https://github.com/TrillionniumFoundation/Hepta/blob/1c4823c96d1223ced35020124fc4467e92bdf9c5/tools/generate_hia_scalar_workspace_projector.py)
- [complete borrowed Core](https://github.com/TrillionniumFoundation/Hepta/blob/1c4823c96d1223ced35020124fc4467e92bdf9c5/hepta/hia_borrowed_modules.py)
- [borrowed CFG profile](https://github.com/TrillionniumFoundation/Hepta/blob/1c4823c96d1223ced35020124fc4467e92bdf9c5/hepta/hia_borrowed_cfg_modules.py)
- [resource JSON chain](https://github.com/TrillionniumFoundation/Hepta/blob/1c4823c96d1223ced35020124fc4467e92bdf9c5/hepta/hia_resource_workspace_json_native.py)

## 2. 不能复用旧资格的具体原因

### 接受域

`_finite_borrowed_source` 和 `_finite_borrowed_cfg_source` 要求第一参数是唯一 mutbuf，其余均为 u64，返回单个 u64，effects mask 14，无 return_loans。v3 每个块仍只有一个 descriptor 来源；调用和边都必须传递该来源，目标块必须在声明顺序中向前。它检查完整 admitted functions 列表后才逐模块选取，不能通过换一个 source pin 让其它函数进入。

当前 selfhost 是 v9；实际 `f0(readbuf,mutbuf,mutbuf)->u32`，81 个函数具有多个 readbuf/mutbuf 参数，存在 v9 的 `buffer.load.u64.le` / `buffer.store.u64.le`，大量循环与一个实际函数调用自环。旧 v8、单借用、前向 CFG 边界都真实冲突。

此处不存在名为 `mem` 的当前函数参数类型。当前作者里的 `mem(o:mutbuf,w:mutbuf,...)` 是机器指令编码辅助函数；不能把它当作已经实现的通用跨对象内存权限类型。buffer/chain 所有权、returned loans 也是另一层语义，不能靠两个机器字的 descriptor 证明其生命周期。

### ABI

`tools/hia_scalar_module_support.py` 开头明确保留旧 two-argument internal slot ABI，并声明它独立于当前 compiler 的 recursive-budget ABI。旧 `function_start` 保存参数/结果接口；旧 `check_calls` 对函数依赖进行 acyclic 检查。

当前 `generate_hia_selfhost.instruction` 的 call 分支、`function_start`、`copy_argument` 则共同维护：

- 每个资源参数的完整两个逻辑字；
- 每帧剩余调用深度与栈字节预算；
- 调用前后的实际类型、效果、资源/借用关系；
- 精确自尾调用的并行参数转移与原结果位置。

当前限制为 depth=256、private stack=6 MiB。旧有限模块对象不能与当前 general compiler 对象仅凭符号同名混链；调用者、被调函数、入口和 linker/descriptor 必须显式同 ABI 版本。旧 HBR1 linker 的固定 signature/entry extent 也不能原样声称识别新的多资源当前 ABI。

来源：[retained module support](https://github.com/TrillionniumFoundation/Hepta/blob/1c4823c96d1223ced35020124fc4467e92bdf9c5/tools/hia_scalar_module_support.py)、[current compiler author](https://github.com/TrillionniumFoundation/Hepta/blob/1c4823c96d1223ced35020124fc4467e92bdf9c5/tools/generate_hia_selfhost.py)、[borrowed linker](https://github.com/TrillionniumFoundation/Hepta/blob/1c4823c96d1223ced35020124fc4467e92bdf9c5/tools/generate_hia_borrowed_module_linker.py)。

### 容量

原 `hia_selfhost_limits.py` 的 128 functions、1536 blocks、8192 instructions、262144 Core nodes、12000 relocations 不应被提升来掩盖这个接合问题。当前真实 selfhost 全文 477,114 B，Git `939ff2b759465793faab3d48725ef51a84fb9028`，SHA256 `07ee6df7b1ff1ede23ba23434d1324f0de29dec461b6a24ec7bafc530decf37f`。

本次独立词法计数为：

| 项 | 原限制 | 当前文本计数 | 差额 |
| --- | ---: | ---: | ---: |
| 函数 | 128 | 127 | 1 |
| 基本块 | 1536 | 1526 | 10 |
| 值/资源操作行 | 8192 | 8183 | 9 |

这是文本库存对照，**不是新执行的 semantic/codegen 成功证明**。逐对象 route 另要求 local definitions + actual imported declarations <=128，每个对象与最终 ELF 又有各自字节上限，不能将 workspace graph 的较大输入域误当为每个 compiler 的上限已提高。新作者/控制器宜独立成域，不应随手向已近满的单体 compiler 加一个通用分发器。

来源：[limits](https://github.com/TrillionniumFoundation/Hepta/blob/1c4823c96d1223ced35020124fc4467e92bdf9c5/tools/hia_selfhost_limits.py)、[current selfhost](https://github.com/TrillionniumFoundation/Hepta/blob/1c4823c96d1223ced35020124fc4467e92bdf9c5/examples/hia_bootstrap/selfhost.hepta)。

## 3. 最小可实施切片

建议保持旧 scalar/borrowed v1–v3 的完整代码和拒绝域，用显式新 profile。首轮只生成静态设计/来源关系，不在此报告中执行这些切片。

### A：当前 v9 单借用读取

选择实际当前 `f15 → f37` 的完整依赖闭包，2 函数、2 块、18 操作，无 CFG 后向边、无调用环。必须使用当前完整函数字节；旧工具 `hia_compiler_borrowed_workspace.py` 使用 466,227 B 的 afe63724 历史 fixture，明确不是当前编译器资格。

当前 f37 已是 v9 的 word load，所以旧有限 byte-load 实现并不相同。此切片需要：

1. 从真实完整已准入 Core 取得准确 root 与所有实际依赖，保留完整 schema、效果、类型和解析目标。
2. 为当前 v9 word load 复用当前 compiler 的语义和边界规则，保持独立接受域，不改旧 fixture 或把旧函数换标签。
3. 选择明确的当前预算 ABI；如第一阶段仍验证仅旧 ABI 的字节语义，应明确它不能连接 general compiler，不把该阶段作为最终 ABI 解决。
4. 逐对象实际定义和 actual imports 一一对应；只证明此闭包，不宣称其余125函数已编译。

完整函数正文 pin 已在 `ANALYSIS.json`。f15 为638 B/Git `df56487fc036900b63409e9d23e0becf0fbd4117`，f37 为189 B/Git `40bfa0ff06e2dfc0e6a8eac275fd16b60fa59e1f`。

### B：两个独立 mutbuf 与前向 CFG

选择当前 `f25 → {f38,f39}`，完整闭包3函数、7块、69操作，无调用环、无 CFG 后向边。f25 自身有5块，两个 mutbuf 参数；因此它恰好区分旧“一个来源、最多3块”与所需“两个来源、前向5块”。

它比 f76 更适合第二切片：f76 表面只有1块，但完整真实闭包有11函数/36块/210操作，并进入 f45 自递归。不能只复制 f76 表面函数而将真实依赖替成 stub。

这一切片需要保留两个来源、它们的 read/write 作用、跨块槽转移，以及实际使用的 compare.gt（旧 v3 只含 compare.eq）；暂不引入拥有型 buffer/chain、returned loans、任意循环或通用多返回。原 complete Core 的 root/alias/loan 检查必须保留。后续用 current f112→f39 的 readbuf+mutbuf/实际循环作为第三域；不能把其9块/55操作与第二域混成一个“已通过”声明。

f25 为1029 B/Git `d7452ccf51578f11656c92728786d61204ac6336`，f38为1006 B/Git `63a7b80b5da5524e165924d9f34b85e2222e26ee`，f39为1050 B/Git `27dd0b7cc716229c1cecc617f0bee158bf34e7a4`。这些是函数片段内容 pin，不冒充仓库独立 tracked 文件。

### C：最终整个编译器

只有在 A/B 的当前 ABI 与全来源关系成立后，才逐项扩到一般 CFG、实际循环、f45 调用环/尾调用、多个 descriptor 和整个 f0 三缓冲区入口。现有源码的完整 general compiler 已有这些语义；目标应是复用它们的检查/发射规则并增加外部重定位，而不是把它们重新手写成一套宽松 module checker。

当目标是完整编译器时，所有127个实际定义必须恰分配一次，每个调用都绑定同一完整 graph 里的实际定义，外部 declarations 完全来自这些定义。两函数切片的依赖闭包与整个程序的全定义覆盖是不同资格，必须分别记录。

## 4. 如何减少重复检查，同时保持跨对象 soundness

现有 scalar carrier 在完整 admission 后清零工作区，又让 projector 从原始 raw workspace decode、检查、layout、encode facts、graph resolve、link names。完整 admission 的结果图并没有直接作为 projector 输入保留。这是静态发现的重复路径，没有测量其运行时间或收益。

最窄新接线点是 `generate_hia_scalar_workspace_projector.project/module_packet` 与 carrier admission→projector 边；但应新增明确版本的 admitted-workspace handoff，而不是删除其中一段检查：

- 保留完整原始 workspace bytes、准确 linked Core bytes、native graph 的完整函数/模块/调用映射及角色来源身份；不能只带一个“已准入”布尔值或 profile 字符串。
- semantic admission 仍对全 Core 执行，覆盖 caller/callee 类型、effects、所有权消费、借用别名、returned loans。它应当成为唯一通用资源语义权威。
- 新 projector 只消费这份不可变化的同一输入及映射，输出真实函数正文和来自真实 target 的完整 import signature；证明/逐项检查 projection 覆盖、无重复、无遗漏、无目标漂移。
- object owner 仍独立检查 transport framing、上限、完整签名、具体发射规则；linker 仍检查所有实际对象、namespace/ABI、一致定义、重定位及输出布局。它们不是多余的通用资源 verifier，不能先删除。
- 对第一阶段只借用、无资源返回的 profile，signature 可明确禁止所有权和 returned loans；将来扩展后必须纳入真实 interface，而不是仅比较参数字节个数。
- 若 handoff 只用宿主对象或 JSON 包装，则仍属于 host-mediated build；要声称 native-only，必须让实际 HIA transport/owner 完整承载并校验该对应关系。

现有 `generate_hia_core_admission.call_instruction` 是应保留的实际语义检查入口：参数实际/形式类型匹配、read/write 权限检查、可变别名 root 冲突、结果精确类型、effects、owner 消费和 returned-loan 来源均在其中。复用它比另写一个多对象资源检查器更合适。

本轮没有证明这个新 handoff，也没有修改 source owner 或放行任何新增输入。建议下一步先写**纯数据的全覆盖投影合同与跨对象 signature 对应检查**，用真实当前函数闭包作来源控制；随后再由独立授权正常工程流程实现/验证发射与 ABI。

## 5. 验证状态与保存

`analyze_sources.py` 11,160 B/Git `08f84240ffd623c6b12a573adde912d723db8a29`，使用固定35源和原全图。实际一次分析 rc0，inner176,921,980 ns；outer283,503,755 ns；原20秒只读数据上限；35项前后全部相等。输出包括全部127函数的完整文本 pin、所有实际调用边/CFG边、6个闭包、限制和源码锚点。

更早包装器误选不存在的 /usr/local/bin/python3，子分析程序没有启动；该观察器首错保存在 `failed-observer-launch-001.json`。后继使用实际正在运行的 Python 路径。它不属于产品失败，未重跑任何产品测试。

本轮结论只到 SOURCE_DATA_ANALYSIS_PASS。没有新 native/whole-compiler/installed/ISA/loaded-code 安全或性能资格。
