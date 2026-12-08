# F4：通用 Core 检查器与全语言自举的首项语义扩展

## 结论与审查范围

**建议首先实现“跨模块 nominal record 的类型导入、可见性与身份保持”，作为一个新版本 typed workspace 的有限垂直切片。** 这会使目前正确拒绝的程序成为有明确语义、可检查、可经原生后端执行的程序。它不是提高函数、指令或结果数量上限，也不需要声称整门语言已经自举。

本次只读审查绑定公开 F4 `017242f1b0464149237165772a1d83fb01fbe3ca`，tree `d363c81b38d4b4ad4eb09f8cc648956382b67df1`，唯一 parent S4 `17cd3de53a8da933cbe3425a3e5e11c2469c747e`。完整源清单为 9,324 文件、600,290,683 字节；原清单 SHA-256 为 `12c930a6aa6b6b246d0db49e246b5c68491218a5565352bcb88af7b57e45ab5d`。本目录读取的每份原文都逐一对该清单核对长度、SHA-256 和 Git blob。没有导入产品模块、执行 HIA/Lean、跑测试或性能实验，也没有修改产品源码。以下验收集合是下一步建议，不是已通过的结果；F4 后继 formal 门禁仍为 HOLD。

## 1. 已实现的能力不能抹掉

| 层次 | F4 实际实现 | 它没有自动证明的范围 |
| --- | --- | --- |
| primitive Core 准入 | `NativeCoreAdmission` 对选定的完整 primitive Core 做原生准入，`selected_core_structure` 处理准入结果；普通入口也有明确的默认原生选择。 | 不是“只有 opcode 名单，没有 checker”；但不等于所有语言表示与所有后端签名都已覆盖。 |
| 模块函数解析 | `NativeCoreModuleGraph` 的 HIA policy 拥有名字、可见性、import/call 目标和依赖次序。内部跨模块调用已有资源及返回 loan 的原控制。 | 没有跨模块 nominal 类型符号表、类型 import/export 或类型身份合并规则。 |
| 完整 primitive workspace 原生流水线 | `compile_pipeline` / `build_hia_core_workspace_pipeline.build` 已连接原生 workspace JSON、完整 primitive admission、Core frontend、原生 selfhost compiler。运行时无需 host payload JSON materializer 或语义 checker。 | 仍只接纳其 primitive workspace/profile，产出受限 ELF object；host build/文件/安装 custody 与整个发行资格另计。 |
| nominal 单模块 | `lower_nominal` 已有 source-bound、sealed 的完整原生 nominal 进程；类型、constructor、函数、helpers、outer owners 都已有原生实现。selfhost 公共入口可接其规范 Core。 | 不存在“只要把单模块 nominal 直接拼进 workspace 就完成多模块”的许可；跨模块类型身份和公开导出仍须实现。 |

直接依据：[primitive admission](https://github.com/TrillionniumFoundation/Hepta/blob/017242f1b0464149237165772a1d83fb01fbe3ca/hepta/hia_core_admission_native.py)、[原生四段流水线与 manifest](https://github.com/TrillionniumFoundation/Hepta/blob/017242f1b0464149237165772a1d83fb01fbe3ca/tools/build_hia_core_workspace_pipeline.py#L70-L113)、[实际执行与封口](https://github.com/TrillionniumFoundation/Hepta/blob/017242f1b0464149237165772a1d83fb01fbe3ca/tools/compile_hia_core_workspace.py#L93-L150)、[完整 nominal 入口](https://github.com/TrillionniumFoundation/Hepta/blob/017242f1b0464149237165772a1d83fb01fbe3ca/hepta/hia_nominal_program_native.py#L378-L456)。

`general_core_checker` 仍列为 `not_implemented`，同时同一合同又列出这些已实现的原生应用。因此应把 ledger 解释成“更广的语言/签名/组合范围尚未闭合”，不能缩写成“没有原生 Core checker”或“没有模块图”。`whole_HIA_language_self_hosted=false`、`compiler_correctness_formally_proved=false` 也应继续保留。[声明的未覆盖项](https://github.com/TrillionniumFoundation/Hepta/blob/017242f1b0464149237165772a1d83fb01fbe3ca/docs/HIA_SELFHOST_CORE_SUPPORT.json#L3073-L3121)

## 2. 确认的 missing implementation

### 2.1 workspace 没有 nominal 类型的表示和绑定语义

旧 host fact bridge 的 `encode_workspace` 严格要求 core 只有 `schema/module/functions` 三字段，schema 只从 `PRIMITIVE_SCHEMAS` 选，错误文字明确为 `nominal type linking remains OPEN`。import facts 只有函数 alias/module/symbol，call facts 只记录 `attrs.function`；没有类型声明、类型引用或类型可见性的事实表。[`encode_workspace`:73–118](https://github.com/TrillionniumFoundation/Hepta/blob/017242f1b0464149237165772a1d83fb01fbe3ca/hepta/hia_core_module_graph_native.py#L73-L118)

这不是旧 host bridge 的孤立遗漏。当前原生 workspace JSON 的 HIA authoring body `check_module` 同样只承认 `K_schema | K_module | K_functions`。其原 pipeline 控制 `test_semantic_policy_and_feature_refusals_keep_empty_stdout` 把附加 `types=[]` 明确列入 nominal 拒绝案例，要求 exit 2 且 stdout/stderr 都空。[原生 grammar](https://github.com/TrillionniumFoundation/Hepta/blob/017242f1b0464149237165772a1d83fb01fbe3ca/tools/generate_hia_core_workspace_json.py#L71-L85)、[原拒绝控制](https://github.com/TrillionniumFoundation/Hepta/blob/017242f1b0464149237165772a1d83fb01fbe3ca/tests/test_hia_core_workspace_pipeline.py#L779-L800)

因此该拒绝是 **workspace v1 已声明的正确行为**。扩展应使用新版本 grammar/receipt，不删除或反转 v1 的原负控。

### 2.2 类型相同不能由展平布局相同代替

单模块 nominal resolver 已区分名义类型和泛型应用：native identity 是同一活跃 session 内 HIA 发出的 ID，adapter 的 `_NativeTypeIdentity` 含 session nonce，来自另一个 session 的类型不能冒充。已有测试专门保留相同展平布局、不同 nominal identity 的区别。[native identity](https://github.com/TrillionniumFoundation/Hepta/blob/017242f1b0464149237165772a1d83fb01fbe3ca/hepta/hia_composite_types_native.py#L113-L145)、[同布局控制](https://github.com/TrillionniumFoundation/Hepta/blob/017242f1b0464149237165772a1d83fb01fbe3ca/tests/test_hia_composite_types_native.py#L354-L375)

现有 nominal lowering 在展平之前核对 call 的实际类型和被调用函数签名，之后才展开参数/结果；primitive verifier 无法从两条相同的 `u32,u32` 布局恢复原名义类型差别。[call 检查与 lowering](https://github.com/TrillionniumFoundation/Hepta/blob/017242f1b0464149237165772a1d83fb01fbe3ca/hepta/hia_program_composite.py#L1073-L1095)

所以缺的是一层明确的跨模块身份规则：同一公开类型的两个别名应等同，两个模块各自声明的同名同布局 record 应不同；隐私、未解析引用、重复别名和未使用非法声明仍要被拒绝。先分别降低各模块、再只按 primitive signature 链接，会丢失这项语义。

### 2.3 不能把两个既有导出规则直接拼在一起

模块链接规则只把入口模块的公开目标变成外部 scalar exports；其他模块的 exports 是模块间可见性，内部函数会重命名。单模块 nominal `_reference_lower` 则自动选出所有符合 scalar 签名的函数作为 exports。[workspace 导出规则](https://github.com/TrillionniumFoundation/Hepta/blob/017242f1b0464149237165772a1d83fb01fbe3ca/hepta/hia_core_module_graph_native.py#L141-L203)、[nominal outer 的原规则](https://github.com/TrillionniumFoundation/Hepta/blob/017242f1b0464149237165772a1d83fb01fbe3ca/hepta/hia_program_composite.py#L1216-L1229)

新 typed workspace 必须携带并落实原 HIA module policy 决定的 entry-only public set；不能因为某私有函数恰好是 scalar 就发布它。需要一个有来源绑定的原生导出投影或新 outer 协议，随后完整 primitive admission 和 ELF 符号检查仍必须执行。

## 3. 哪些是 bounds，哪些是别的缺口

| 项目 | 分类 | 处理原则 |
| --- | --- | --- |
| 128 functions、1536 blocks、8192 instructions、1 MiB compiler image/output/workspace | 既有有限 profile 的容量约束 | 本项保持原值；新增语义组件可独立编译，不能偷偷塞进接近容量的 compiler 后提高上限。 |
| 内部最多 6 results、16 params、公开至多一个 scalar result | 一部分是容量，一部分是公开接口支持范围 | 增加结果槽并不能实现跨模块类型身份；公开 ABI 更改是另一个项目。 |
| workspace 不接 `types`、没有类型 imports/exports | 明确没有实现的表示与语义 | 是本建议要增加的垂直切片。 |
| 任意 foreign symbols/relocations、resource-bearing public signatures、更多目标架构 | 尚未覆盖的后端/链接/平台语义 | `build_program_selfhost` 直接拒绝非既有 target/kind、machine_plan 和 foreign_buffer_exports；本项不声称解决。 |
| 每个 opcode 在所有类型/签名/输出格式上的组合 | 不能用名称库存代替的覆盖问题 | `54` 是各输出格式 profile 的 opcode 名字并集，不是全部合法签名组合的实现或证明。 |
| 全实现正确性与全语言安全 | 形式化/可信边界 | 原模型、有限运行、源哈希和新扩展都不能直接关闭它。 |

依据：[54 名字库存的原限定](https://github.com/TrillionniumFoundation/Hepta/blob/017242f1b0464149237165772a1d83fb01fbe3ca/docs/HIA_SELFHOST_LANGUAGE_COVERAGE.json#L3001-L3003)、[selfhost 实际拒绝与公开签名](https://github.com/TrillionniumFoundation/Hepta/blob/017242f1b0464149237165772a1d83fb01fbe3ca/hepta/hia_program_selfhost.py#L411-L447)。

## 4. 建议的第一项实现

新增一个**明确版本化的 typed workspace**，第一片只支持非泛型、非递归、字段为原有标量的 record。record 可作为跨模块内部函数参数/结果；展平后的调用仍必须满足原 16 参数/6 结果等界限，外部入口仍只用原 scalar ABI。空 record、同布局不同名 record 也须保持身份区别。泛型、enum/task、partial record、含 owner/loan 字段的跨模块类型、模块循环、任意 FFI 不随这片默认开启。

新 grammar 应分别声明类型 import/export 和函数 import/export，避免让旧三字段 import 被悄悄重新解释。具体 schema 名称与字段是待规范的设计，不是 F4 已存在的 API。

实现顺序建议：

1. **类型符号与可见性 policy。** 在独立 HIA owner 中处理完整模块/声明目录，采用精确名字字节的 `(module, declaration)` 身份；导入别名只引用同一声明，不新建类型身份。表内 hash 只能过滤，最终必须比较完整身份。先核未使用声明和所有导入，再发布任何链接结果。
2. **不捕获名字的统一 nominal 文档。** 由 HIA 发出一一对应的声明/函数重命名和类型引用映射，把多个模块送入同一 nominal session；不能直接复用不同 session 的 native ID。host 如暂时负责字节容器物化，只能消费 HIA 决定的映射，不能成为第二个 resolver。类型出现的位置必须完整覆盖函数参数/返回、block 参数、instruction outputs 和 record 操作的类型引用。
3. **原 lowering 加模块导出约束。** 复用现有完整 nominal owner 检查和降低；在丢失 nominal identity 前完成签名一致性。原生地应用 entry-only public set，再经完整 primitive checker、既有 frontend/compiler 和 ELF 定义/未定义符号 inventory。`hia_program_selfhost._verify_selfhost_input` 已要求 nominal 原文/规范 Core 对应和 selection 一致，可复用这项约束。
4. **单独交付再接整体 native workspace。** 当前 primitive pipeline 是固定四图像与既有 bundle profile；不能假设新增完整 nominal 进程可以无成本塞入相同 bundle。第一片可以使用原有 source-bound nominal 程序与原生 compiler 的明确组合入口，但要报告仍存在的 host orchestration/custody。若要晋级为完全原生 typed-workspace executable，须另做实际 packer/执行/安装资格，不能继承旧四图像 receipt。

推荐的最小行为例子：库模块声明 `Point { x:u32, y:u32 }` 并提供内部函数；入口模块显式导入同一个 `Point` 和函数，构造并传递 record，最后只向外返回 `u32`。另一个模块独立声明同布局的 `Point`，将它传给前一个库函数必须拒绝。若两个 import alias 均指向同一个原始 `Point`，它们应相容。整个案例不需要新机器指令，也不依赖提高任何旧上限。

## 5. 自举层、源合同和证明假设

| 层次 | 本项应修改或复核的内容 | 保持的边界 |
| --- | --- | --- |
| 语言规范 | 新 workspace grammar、类型 namespace、可见性、名义同一性和导出规则 | v1 原 grammar 和原拒绝语义保持。 |
| HIA owners | 新或继任的 workspace JSON/type facts/type-policy/materialization；与完整 nominal owner 的连接 | 不能以 Python 字典 resolver 替代待自举语义。 |
| bootstrap/compiler | 用现有匹配源 compiler 构建新增 HIA 组件，并实际做 source→image 身份核验 | 不必为了这片先修改 selfhost 指令集；固定点相等不能证明新语义正确。 |
| source authority | generator、生成 HIA、package resources、owner source lists、support/coverage、CI 与实际 receipt 闭包 | 对应 native authority 的变化必须按实际路径重生，不能手改 claimed support 后称资格。 |
| formal | 明确提出 namespace 注入性、alias 同一性、类型检查在擦除前保持、lowering 保持与 public-export preservation 的命题 | 现有七模型/既有114 theorem 库存不自动包含这些命题；F4 formal 未在本审查重跑。 |
| machine validation | 新 accepted program 在原可适用 SafeCore 子域内可继续验证最终机器字节 | 任意 composite/linker/FFI/concurrency/hardware 不因此获得完整证明。 |

特别需要的证明或独立规格义务是：不同 module-local nominal declarations 经重命名后仍不同；同一公开声明的 alias 指向同一类型；被接受调用的原 nominal 类型相容性蕴含其 lowering 后 signature 相容性；输出导出集恰好等于入口模块经核准的集合。仅证明展平后的 primitive program 合法不足以证明前三项。

现有 `HiaSelectedCore.lean` 只定义 literal/add/sub 的 wrapping-u32 register machine 与相应组合性质；formal README 也明确没有证明 checker、assembler、decoder、ELF/ABI、allocator、FFI、并发 runtime 或 hardware 的实现对应。应将新 namespace/type-linking 模型作为显式新增证明范围，而不是把 source pin 或有限 differential 称作全语言证明。[实际 selected model](https://github.com/TrillionniumFoundation/Hepta/blob/017242f1b0464149237165772a1d83fb01fbe3ca/formal/HiaSelectedCore.lean#L3-L52)、[原剩余证明边界](https://github.com/TrillionniumFoundation/Hepta/blob/017242f1b0464149237165772a1d83fb01fbe3ca/formal/README.md#L160-L167)

## 6. 最小可复核验收集合

下面是必须同时满足的组，不能只选择一两个正例作为完成标准。

| 组 | 必须实际观察的结果 |
| --- | --- |
| 新语义正例 | 两模块 record 参数/返回；两个 alias 指向同一类型；多个同名类型互不捕获；空 record 与非空 record；稳定的独立 reference 与 native 输出/行为比较。 |
| 类型负控 | 同名同布局不同来源不可互换；private/unresolved type；重复 type alias；未使用非法声明；非法或不完整类型引用；超出首片的 generic/resource/enum/task 明确拒绝。 |
| 导出负控 | 非入口模块的标量函数不产生 public ELF symbol；类型导出和函数导出不能相互冒名；未公开类型出现在跨模块公开签名的规则须明确且实际验证。 |
| 原边界 | 旧 v1 nominal 拒绝、全部旧 module/borrow/returned-loan 控制、原数量/字节限额和无输出失败保持；不能缩小原测试选择器或改变内层10s/20s等时限。 |
| 原生 owner | 新语义先有独立 VM/reference 数据，再用匹配源 B3 编译；关闭 host semantic owners、resolver、emitter 后实际 native 路线仍成功；缺失/错配 owner 必须 fail closed。 |
| 源与加载 | 改变源、manifest、image、compiler/cold identity、同字节 inode 替换或晚回调变更均按原 custody 协议拒绝；新输出只有完整成功后发布。 |
| 安装与实际机器字节 | 原始 typed workspace 经真实构建/安装/重新启动后运行；全外部符号、private names、规范 Core 与返回值核对；只在验证器真实支持的子域声称 final-byte proof。 |
| 自举与原证据 | 最终精确 head 的 source regeneration、原 cold/fixed-point、完整原 formal 与受影响 native/workspace/nominal 门禁，保留每次失败和真实分母；不得从旧 F4 或旧 B3 字节相等继承新源资格。 |

已经读取的四个主要原测试模块包含 17/29/19/21 个静态 `test_` 方法定义，合计86；这是 **AST 静态库存，不是本轮执行分母或一次新 gate**。完整 ID 写在随附 JSON。它们分别是 `tests.test_hia_core_module_graph_native`、`tests.test_hia_core_workspace_pipeline`、`tests.test_hia_composite_types_native`、`tests.test_hia_program_selfhost`。实际实现还必须保留原 CI 的其他 nominal constructor/functions/helpers/outer 与 source-domain 原选择器；86不能被当成全部依赖闭包。

## 7. Ledger 建议

`general_core_checker` 和 `whole_language_selfhost` 均保持 `open_implementation_scope`。前者的 evidence_scope 建议改为：**原生 primitive Core admission、有限模块 policy 和原生 workspace→ELF pipeline 已存在；跨模块 nominal 类型绑定、一般模块 grammar/接口组合及更广后端范围仍未完成。54 是 opcode 名称并集。**

可以为“typed workspace 中 scalar record 的跨模块身份保持”单列子项，在真实最终源码和完整新旧门禁都通过后仅关闭这个子项。即便完成它，也不关闭整个通用 checker、全语言自举、普遍机器语义证明、跨平台或“绝对安全”目标。
