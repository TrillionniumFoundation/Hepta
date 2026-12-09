# 当前有限 Core / 后端的自举闭环：实现、实测与剩余工作

## 结论

当前最有价值的工作是把**已有的有限 Core 编译、原生 nominal 检查和新 workspace 组合链接成同一版本的正式原生产品，再完成该版本的冷构建、安装与重建门禁**。继续增加任意语言特性不是这一目标的必要前提。

仓库已经有用 HIA 实现的有限编译器：词法与语法分析、类型与资源检查、控制流检查、x86-64 编码、重定位和 ELF 对象写入都在 `selfhost.hepta` 里。另有完整的原生 primitive Core admission、原生 nominal 程序和原生链接器。`general_core_checker: not_implemented` 这一支持表条目描述的是自举编译器之外的更一般输入域，不能据此说仓库还没有完整 primitive 检查器。[S1][S2][S3]

也不能把仓库里保留 Python `_Function`、`_Emitter` 和对象运行时，概括成“正式默认产品仍由 Python 编译”。当前 `CURRENT.md` 和实际 PEP 517 分支一致：普通 wheel 默认选择原生 command/Worker 发行；Python 导入 API 属于显式 reference profile。Python 构建前端、开发作者和独立预期模型仍存在，必须按具体调用路径说明。[S4][S5][S6]

本轮新 workspace.v6 已实际完成 362 方法组件和一条真实机器码 chain 用例。它的语义决策由 HIA owner 执行，宿主仍负责六个内进程 image 与完整 nominal 可执行程序之间的字节、进程和来源管理。它尚不是正式发行、完整新源码冷构建、单 ELF workspace 管线，或整个 Core 编译器的全输入正确性证明。[E1][E2]

## 1. 本次清单的来源与口径

公开基底是 `a5669cc24b26e524a57a8487032cb6b14850d03f`，树 `7f09534e3ceb4c540da839b7f44119b3173c9b40`。本次逐正文复核了该基底的 **41 份源码和规范**；每份完整 size、SHA-256、Git blob 与已固定的 9372 文件逻辑映射一致。另完整复核 v6 source-v2 中的 bridge、builder、规范三份正文；这三份属于实际 a566 HEAD 上的 14 文件 overlay，其逻辑树为 `542f38c0e18eb2deddb3bb774bad2fd3f5d92e89`。没有把 overlay 说成已经存在的 Git 提交。

`AUDIT-INPUTS.json` 保存全部 44 份正文的来源、完整 pins、函数位置，以及 12 份实际结果原件。本清单没有启动编译器、VM、产品测试或新的形式化查询。源码清单、AST 读取、JSON 解析和哈希重算只是数据复核。它不新增任何 cold、发行或证明资格。

三个层次必须始终分开：

1. **实现存在**：源码确实含该算法和受限接口。
2. **本轮实际执行**：固定输入真的经过那个实现，且结果、失败、来源和进程终态被保留。
3. **完整产品资格**：一个冻结来源通过全部适用的正式门禁；组件通过或同一个 B3 的复用不代替这层证据。

## 2. 当前需要闭合的有限目标

`HIA_CORE_ONLY_SCOPE` 明确产品目标是 Core，原高层语言的 parser、AST、source-to-Core 和迁移适配器已经退出该目标。`HIA_SELF_HOSTING_CORE` 进一步规定当前编译器的受限语言、平台、入口和拒绝行为。因此，完整有限 Core 自举不是“先实现一切可能的语言、任意链接器和无限容量”。[S1][S7]

| 维度 | 当前约定 | 不能偷换成什么 |
| --- | --- | --- |
| 编译器输入 | `hia-asm.v1`，明确的 primitive program.v8 / v9；当前编译器自身是 v9 | 任意高级语言语法、任意模块语言 |
| 平台 | Linux x86-64 / SysV AMD64 | 任意 ISA、OS、loader |
| 编译容量 | 输入、输出、workspace 各 1 MiB；128 函数、1536 总块、每函数 256 块、8192 指令、2048 SSA 名、16 参数/实参、6 内部结果 | 降低原测试或扩大上限后仍称原合同通过 |
| 递归 | 有界直接/互递归；256 活跃帧、6 MiB 私有帧预算；尾自递归按既有规则复用帧 | 任意递归终止证明，或 native trap 与 VM 预算报告等同 |
| 公开入口 | 0–16 非 unit 标量参数，最多一个标量/unit 结果，最多 128 个明确 export | 内部 buffer / chain / loan 自动进入公开 ABI |
| 内部资源 | 已有 buffer、chain、借用、线性转移、原参数来源的返回借用；各输出 profile 的约束继续有效 | 所有资源组合或资源聚合返回均已支持 |
| 对象与链接 | 受限 ELF64 ET_REL / ET_DYN；资源产物使用固定 `calloc` / `free` 合同 | 任意 imports、relocations、外部回调、完整通用链接器 |
| 语义与证明 | 有限语义检查和各自明确的验证 profile | 所有语言、编译器、ISA、kernel、allocator 都已形式证明 |

对精确 `selfhost.hepta` 的纯词法清单是 **127 函数、1514 块、8144 非终结指令、474309 字节**。这只是已固定渲染源码的计数，不是重新运行验证器；它说明当前编译器接近原上限，但仍有明确边界。把所有 workspace/nominal 阶段合并进该单个源程序并扩大容量，不是合法的闭环捷径。

54 个操作码名称是多个 schema / 输出 profile 的并集，不能推出每个类型、签名、资源、效果、控制流和 ABI 组合都可接受。支持表本身明确 `compiler_correctness_formally_proved=false`、`whole_HIA_language_self_hosted=false`，语言覆盖表也明确名称清单不是执行证据或全输入证明。[S2]

## 3. 八个阶段：原生实现、宿主边界和实际证据

| 阶段 | 已有 HIA 实现及具体入口 | Python / 外部边界仍在哪里 | 本轮证明了什么，尚未证明什么 |
| --- | --- | --- | --- |
| 解析与表示 | `selfhost.hepta` 自身解析 assembly；`core_json_frontend` 把 primitive JSON 变成 assembly；新 v6 JSON facts owner 解析完整原始 JSON，保留精确类型/函数 occurrence | `compile_core` 只解析可信 manifest、分配和调用；reference/object API 仍可调用 Python strict decode；Python generator 是作者工具 | 362 组件实际编译并运行新 framer；E2E 实际 frontend→B3。没有重新 cold 构建整个 parser/seed 图 |
| 类型、所有权与来源 | primitive admission 检查完整声明、SSA、CFG、effects、owner/loan；完整 native nominal 程序检查名义类型和返回借用；v6 type owner 决定跨模块 identity / visibility | reference composite / VM 留作独立预期；可选 hosted migration owner 借用 Python 对象原语，不等同独立原生编译路径 | 新 43 方法实际覆盖 34 fixtures 与 9 controls，含精确拒绝；旧 319 仍用其旧 owner，不是新 v6 owner 的 319 项覆盖 |
| Core 验证 | `NativeCoreAdmission.admit` 与完整 HIA checker；选择成功时不回退旧 Python body checker；正式包可按自身 pin 提供默认 admission | Python API 的 unselected reference 分支仍存在；公共对象物化与来源包装仍可能由宿主承担 | native362 确实编译 primitive admission 并用其检查接受的 Core；不形成 checker 全输入 refinement 证明 |
| nominal / SSA lowering | 完整 nominal 可执行程序把 composite.v4 降至 primitive.v8；新 projector 在 nominal 之后只收窄 entry public exports；B3 自身实现 primitive SSA→机器指令选择 | `hia_program_native.py` 的 reference lowering、可选 HIA policy + hosted object runtime 是另一条路径；不能混同 B3 的原生编译 | chain / returned / resource 的本轮路径没有 Python payload resolver 或 Python emitter；完整 nominal 可执行程序是固定旧开发依赖，未获本轮 fresh-cold 资格 |
| 机器码编码 | B3 的 x86-64 encoder、控制流 fixups、relocation 和 object writer 均来自 HIA 编译器源 | reference `Code` 与 `_Emitter` 仍在仓库；生成器可能用 Python 构造固定 adapter 模板，但正式运行不因此调用 Python 编译目标程序 | 17 个 HIA owner 实际由固定 B3 编译；E2E 另有两 support 编译及目标程序编译。没有把作者代码的执行算作原生代码生成 |
| object / link / publication | B3 输出 ET_REL；原生 shared linker 产生受限 ET_DYN；既有 HIA Core source kits、静态 adapters 和 packer 构造 CLI / build_object / nominal 组件 | reference API 仍有显式 cc/ld 路径；本 E2E 没有调用它。文件、描述符、loader、调用封印仍属于边界 | 本次对象 4016 B、共享 ELF 13072 B；自己定义的动态符号仅 main，undefined 精确 calloc/free；真实 memfd 调用 42→42 |
| runtime / allocator | HIA 实现线性 owner / chain 节点操作及迭代析构；native semantic guard 在错误 owner/loan 操作前拒绝 | 普通 libc `calloc/free`、Linux loader、内核、可用内存、调用方存活与不并发改写的假设仍在 TCB | 两个本轮负例在目标编译前精确拒绝；一个真实分配/chain 程序执行通过。不是 freestanding allocator、任意指针安全或 sandbox 证明 |
| bootstrap / construction | 原生独立 seed→B0→B1→B2→B3、修改源 M1/M2/M3、native source manifest/contract/cold/report/admission、source bootstrap 和发行 coordinator 都有代码与约定 | Python PEP 517 兼容层和开发驱动仍负责接口/字节观察；独立参考工具与作者可以存在。它们是否被正式运行使用要看实际 exec/输入图 | 本轮复用 B3 645560 B / 0cd520…；新源码没有新的 matching cold。必须在最终冻结来源上重新取得适用完整门禁，旧 F5、a566 或另一个 overlay 不互相授资格 |

具体路径证据见 [S3]、[S5]、[S6]、[S8]–[S15]，新链具体实现见随包 `overlay-v6/hepta/hia_chain_workspace_json_native.py` 和 `overlay-v6/tools/build_hia_chain_workspace.py`。这里的“原生实现”不等于“全部编排均已脱离宿主”，也不把 reference 实现存在本身当成正式默认仍依赖它的证据。

## 4. 本轮真正已经执行的闭环

### 4.1 原生 362 方法组件

实际源码是 a566 HEAD 加固定 v6 source-v2 overlay，全 9386 文件、607641566 字节，逻辑树 542f38…。组件实际运行 **58.46093740686774 / 900 秒**，362 唯一方法、零 skip：77 + 82 + 50 + 50 + 60 + 43。原 17 次编译各保留 20 秒限额，nominal 各 30 秒，九个进程 owner 都完整收束。

新增 v6 的 34 fixtures 分层结果是：30 次 type owner、25 次 function-policy / nominal、7 个完整接受、18 个精确 nominal 拒绝、5 个 type 拒绝、4 个 framing 拒绝。60 份 type/function wire 是逐字节 framing 对照，不是 60 个语义 owner 都执行。九个 control 各有明确范围。17 个 compile receipts 的全部来源与产物 pin 已随审计输入保留。[E1]

完整 collector 已实际成功：

- 原作业：`1a25ae5d4ef-e37d-23080`。
- 数据收集作业：`1a25b1320fa-e37d-2336a`，21.374195128 / 180 秒。
- 2307 archive members，其中 2305 originals。
- `originals.tar.xz`：4795256 B，SHA-256 `4decc9f4b6c798104a3edd028f423b1eb5e884af681e44e92bd9e3607b78be37`。
- 包含 132 份选定完整源码、17 次完整编译输入/1 MiB 输出、149 个构建产物、完整结果与方法流、实际 case captures、来源/环境/产物映射与进程终态；没有声称复制了整份 607 MB source 或整个环境正文。

### 4.2 chain 机器码 E2E

唯一通过的 v2 作业 `1a25b080a6b-e37d-232b7` 实际 **8.00695178937167 / 300 秒**。路径是：原始 typed JSON→HIA facts/type/function/materializer→完整 nominal→HIA entry projector→HIA primitive admission→原生 frontend→固定 B3→原生 shared linker→实际 `main(u64)->u64` 调用 42→42。三次编译各 20 秒、nominal 30 秒、实际调用 20 秒，未增加 ABI 或性能试验。[E2]

目标编译前保留的两个精确拒绝是：

- `chain_owner_used_after_push`：`E_HIA_RESOURCE: use of consumed nominal value`。
- `drop_chain_with_live_read_head`：`E_HIA_LOAN: owner moved/dropped/returned while borrowed`。

v1 整轮失败继续保留。其错误是把 `ctypes.CDLL` 的依赖库符号查找范围当成当前 ELF 自身 export 范围，因可查到 `write` 而拒绝；不能把执行经过 main(42) 的语句说成 v1 整轮通过。v2 仅将私有名断言改为同一已检查 raw ELF 的自身 dynamic defined 集合，保留 main-only、exact calloc/free、全部私有名未定义、封印、来源和原预算。没有捕获 `write` 指针的实际提供者，因此不为该指针补造归属。[E2]

完整 E2E collector 已实际成功：`1a25b1bd890-e37d-233e7`，20.427463735 / 180 秒；505 成员、503 原件。包为 4595760 B，SHA-256 `00969cb52ac49bcef19bddf57c1b2c19238d21e3cd8265f095ef3ed19b3572ab`，包含两轮 protocol、v1 失败和 v2 成功、两次 prep、166 份选定完整 source、151 旧产物、17 support、26 pipeline、三完整编译 buffers、两拒绝原始输入/诊断、正例、未准入与准入 ELF、真实调用及完整 scope maps。v1 不存在的 post-failure support/pipeline maps 没有被重造。

两份 archive 的 collector 成功是数据封存结果；最终发布报告应另记父级独立完整复读状态，不能由本清单代替尚未完成的独立审阅。

## 5. 真实剩余项：按关闭目标的价值排序

### A. 让新 workspace 能力进入正式原生入口与来源闭包

新 v6 bridge 明确声明 `host_byte_orchestration=true`、`single_native_executable_pipeline=false`，并使用六个内进程 HIA owner 和一个完整 nominal executable。现成 `hia-workspace-compile` 是另一个四阶段 primitive workspace 管线：workspace→complete admission→frontend→compiler，它没有因此获得 typed.v6 / composite.v4 的新入口。[S8][S9]

可落地的下一片应是**固定 profile 的原生组合入口**，复用已经执行成功的语义 owner；将 JSON framing、类型/函数 identity、materialization、完整 nominal、entry projection、primitive admission 的顺序和确切 bytes 绑定带入当前 native companion/Worker 来源合同。不要再写一个 Python resolver，也不要绕过 nominal。

这不要求新语言版本。它需要显式 source path、role/image pin、完整 nominal 同 bundle 绑定、严格版本拒绝，以及原生成功和拒绝时的最后来源核对。当前 Agent 接入如果只声明 workspace.v3，不能自动接受 v4/v5/v6。

四阶段旧 packer 的 bundle cap 是 `4 * 1 MiB + 4096`，完整 nominal executable 约 6 MB；它不是把所有阶段塞入原包就能完成的同版本扩展。工程上可以优先复用现有 source-bound 多 companion 原生 coordinator。各 compiler/image 原帽不变；是否还要求最终单 ELF，需要作为独立产品要求，不能把它与“没有 Python payload 语义”或“有限 Core 自举”混为一谈。

### B. 在同一冻结来源上闭合 cold、发行和安装后重建

新 owner 已由旧固定 B3 真正编译，这证明该编译器能生成这些 HIA 程序。它不能证明包含新 owner 的新整仓来源已经经历完整独立 bootstrap 和冷资格。正式闭环必须固定合流后的实际 commit、完整 source authority、生成物、bootstrap/frontend、所有 role 和 installed manifest，再执行各自原完整门禁。[S1][S4][S6]

不可省略的证据链包括：完整实际源与模式→独立 seed / B0→B1=B2=B3→原 M1/M2/M3 修改源因果检查→完整原 cold families、终态与清理→同源 ordinary release→完整 collection/安装→installed source rebuild→Worker/MCP/adoption 的对应资格。现有源码实现这些步骤与它们在最终新来源上全部成功，是两个不同事实。

当前 task 内不同来源的失败、组件成功、默认发行成功应各自保留。不能因为编译器 binary SHA 相同或 14 文件只追加，就把旧 F5 qualification 移到 typed 开发分支。

### C. 把“实现/执行闭环”与“全输入语义证明”分开结案

Safe Core 独立机器码验证已经不是仅比较 producer hashes：它检查 exact Core、object、最终 ELF，执行独立指令/ELF模型和五个有范围的 solver obligations。但当前 profile 仍是单函数、无环、至多一个借用存储参数等有限域；不同版本扩展整数操作，没有因此覆盖整个 compiler、多函数递归、owner allocation、chain 或本轮跨模块程序。[S16]

因此当前能够关闭的是有限功能与来源/执行闭环；`whole-selfhost refinement` 仍应 OPEN。若下一目标明确是更强证明，应以实际程序缺少的模型关系逐项定义新的 proof profile，例如调用/返回状态关系或 allocation 关系，保留旧 profile 拒绝域、独立反例和 unknown/deadline 拒绝。不能把多跑有限用例、代码固定点、17 次编译或 362 PASS 改写成全输入正确性。

这也是为什么不应把所有未来 enum、generic、task 或无限资源组合都自动加到当前验收列表。只有最终明确声明的语言/产品域需要该能力，才把它列为本目标 blocker。

## 6. 仍含宿主代码时，怎样准确表述

| 实际调用路径 | 合理表述 | 不合理表述 |
| --- | --- | --- |
| 默认 PEP 517 native wheel | Python 兼容入口调用已绑定的 native coordinator，并独立读回结果；默认包不安装旧 import API | “仓库还有 Python，所以默认发行未原生化” |
| 原生 CLI / Core source application | 由匹配 seed/B3、HIA source kits 和固定 adapters/packer 构造的 native companions | “一个 Python builder 文件存在，故运行时目标代码是 Python 生成” |
| `compile_core` / 本 E2E | payload JSON→assembly、语义编译和机器码均走 HIA；Python 管 manifest、buffer、process、文件和 receipt | “已是无宿主、单 ELF、独立自举的新产品” |
| reference/object API | 可能执行 Python decode、`_Function`、`_Emitter`；可选 HIA policies 仍通过 hosted 对象原语 | “所有 HIA 编译路线都仍经过这个 emitter” |
| native complete nominal | HIA 负责完整语义，宿主负责严格 selection、输入/输出和 deadline custody | “只要 nominal tag 非空，就保证整个当前环境和任意 owner 都新鲜” |
| libc 与 loader | 当前 closed allocator/linkage 合同的显式 TCB | “既然不是 Python，就已 freestanding 或绝对内存安全” |

## 7. 文档与元数据中必须保留的分层差异

本次没有修改任何冻结规范或硬 pin。发现的陈述差异应在未来对应源码版本中明确修订，不可在门禁中静默归一化：

- `HIA_CORE_ONLY_SCOPE.md` 的旧“remaining blockers”段仍说 installed Agent entry hosted；当前 `CURRENT.md` 与 PEP 517 / native distribution 实现已经选择 native command/Worker。保留其 Core-only 产品边界，但不能把旧状态段直接当当前执行事实。
- `HIA_CORE_ADMISSION_NATIVE.md` 和支持合同的部分旧嵌套说明仍说 v1–v8 / 50 opcodes；当前程序、generator 和固定宽度 v9 支持声明已经更新。验证时应以具体版本源与实际 owner 范围核定，不能仅替换文字后授予新资格。
- 旧 workspace pipeline MD / 部分 metadata 写 primitive v6–v8，而实际 `build_hia_core_workspace_pipeline.py` 的成功合同明确 primitive v6–v9，并保持 full admission 和 matching cold 前置。
- 新 v6 冻结规范正文中的“planned / pending”是执行前 source snapshot。实际 362 和 E2E PASS 应记在独立结果和提交说明，不回写已执行源码来制造不同 source pin。

这些差异说明“规范条目、当前代码、实际运行报告”必须交叉核对；不能挑最乐观或最悲观的一份来替代其余层。

## 8. 最小下一验收集合

若下一片选择原生组合/正式入口接入，最小可复核集合应围绕已有能力接线，而不是新增随机语法：

1. 固定新 native coordinator 的完整 source/role/image/nominal 绑定，并证明调用顺序没有跳过 nominal 或 primitive admission；保留原 1 MiB 编译帽、原 profile、旧版本严格拒绝。
2. 同一组现有 raw JSON 必须产出与当前 7-stage 路线逐字一致的 facts、nominal input、Core、拒绝 code/message；包含 unused declarations、origin-private leakage、内层名义类型漂移、returned-loan 来源和 active-loan owner 消费负例。
3. 重放旧 319 对各自旧 owner 的回归及新 43 对 v6 的分层测试；不要把二者合计误称为 v6 owner 的完整 362 输入证明。
4. 通过原 native frontend/B3/linker 执行同一 main(42)=42；保留目标编译前的两精确拒绝、main-only / calloc-free、raw unadmitted ELF、独立自身符号检查和完整 owner 清理。
5. 在与正式交付修复合流后，对实际冻结来源运行原适用 cold、Source/CLI、native release、default distribution、installed rebuild、Worker/MCP 门禁；失败保留，后继资格不从前版移用。
6. 如声明机器码 refinement，必须另有明确适用 profile 的独立模型证明与原始查询；当前 chain E2E 不满足这项，不把它伪装成已满足。

这组工作把当前已经实现的能力变成可重复的正式闭环，同时保持不属于现有限定产品的高阶扩展和更强数学证明为明确的独立目标。

## 源码与证据索引

以下均为本次完整读取且与固定源映射匹配的 immutable 文件；完整 SHA-256、Git blob、函数位置见 `AUDIT-INPUTS.json`。

- [S1 — HIA_SELF_HOSTING_CORE.md](https://github.com/TrillionniumFoundation/Hepta/blob/a5669cc24b26e524a57a8487032cb6b14850d03f/docs/HIA_SELF_HOSTING_CORE.md)
- [S2 — HIA_SELFHOST_CORE_SUPPORT.json](https://github.com/TrillionniumFoundation/Hepta/blob/a5669cc24b26e524a57a8487032cb6b14850d03f/docs/HIA_SELFHOST_CORE_SUPPORT.json)；[语言覆盖](https://github.com/TrillionniumFoundation/Hepta/blob/a5669cc24b26e524a57a8487032cb6b14850d03f/docs/HIA_SELFHOST_LANGUAGE_COVERAGE.json)
- [S3 — primitive admission bridge](https://github.com/TrillionniumFoundation/Hepta/blob/a5669cc24b26e524a57a8487032cb6b14850d03f/hepta/hia_core_admission_native.py)；[完整 admission 作者](https://github.com/TrillionniumFoundation/Hepta/blob/a5669cc24b26e524a57a8487032cb6b14850d03f/tools/generate_hia_core_admission.py)
- [S4 — CURRENT.md](https://github.com/TrillionniumFoundation/Hepta/blob/a5669cc24b26e524a57a8487032cb6b14850d03f/docs/CURRENT.md)
- [S5 — hia_wheel_backend.py](https://github.com/TrillionniumFoundation/Hepta/blob/a5669cc24b26e524a57a8487032cb6b14850d03f/tools/hia_wheel_backend.py)
- [S6 — build_hia_native_distribution.py](https://github.com/TrillionniumFoundation/Hepta/blob/a5669cc24b26e524a57a8487032cb6b14850d03f/tools/build_hia_native_distribution.py)
- [S7 — HIA_CORE_ONLY_SCOPE.md](https://github.com/TrillionniumFoundation/Hepta/blob/a5669cc24b26e524a57a8487032cb6b14850d03f/docs/HIA_CORE_ONLY_SCOPE.md)
- [S8 — compile_hia_core_workspace.py](https://github.com/TrillionniumFoundation/Hepta/blob/a5669cc24b26e524a57a8487032cb6b14850d03f/tools/compile_hia_core_workspace.py)
- [S9 — build_hia_core_workspace_pipeline.py](https://github.com/TrillionniumFoundation/Hepta/blob/a5669cc24b26e524a57a8487032cb6b14850d03f/tools/build_hia_core_workspace_pipeline.py)；[packer 作者](https://github.com/TrillionniumFoundation/Hepta/blob/a5669cc24b26e524a57a8487032cb6b14850d03f/tools/generate_hia_core_workspace_pipeline.py)
- [S10 — compile_hia_core_json.py](https://github.com/TrillionniumFoundation/Hepta/blob/a5669cc24b26e524a57a8487032cb6b14850d03f/tools/compile_hia_core_json.py)
- [S11 — 实际 selfhost.hepta](https://github.com/TrillionniumFoundation/Hepta/blob/a5669cc24b26e524a57a8487032cb6b14850d03f/examples/hia_bootstrap/selfhost.hepta)
- [S12 — hia_program_selfhost.py](https://github.com/TrillionniumFoundation/Hepta/blob/a5669cc24b26e524a57a8487032cb6b14850d03f/hepta/hia_program_selfhost.py)；[nominal program bridge](https://github.com/TrillionniumFoundation/Hepta/blob/a5669cc24b26e524a57a8487032cb6b14850d03f/hepta/hia_nominal_program_native.py)
- [S13 — reference direct backend](https://github.com/TrillionniumFoundation/Hepta/blob/a5669cc24b26e524a57a8487032cb6b14850d03f/hepta/hia_program_native.py)；[hosted lowering primitives](https://github.com/TrillionniumFoundation/Hepta/blob/a5669cc24b26e524a57a8487032cb6b14850d03f/hepta/hia_core_lowering_native.py)
- [S14 — native Core source builder](https://github.com/TrillionniumFoundation/Hepta/blob/a5669cc24b26e524a57a8487032cb6b14850d03f/tools/build_hia_core_static.py)；[Core application constructor](https://github.com/TrillionniumFoundation/Hepta/blob/a5669cc24b26e524a57a8487032cb6b14850d03f/tools/build_hia_core_edit.py)
- [S15 — default image custody](https://github.com/TrillionniumFoundation/Hepta/blob/a5669cc24b26e524a57a8487032cb6b14850d03f/hepta/hia_default_native.py)
- [S16 — Safe Core 独立机器码验证范围](https://github.com/TrillionniumFoundation/Hepta/blob/a5669cc24b26e524a57a8487032cb6b14850d03f/docs/HIA_SAFE_CORE_MACHINE_VALIDATION.md)
- E1 — 随包 `evidence/native362-RESULT.json`、`native362-BUILD-RESULT.json`、`native362-CHAIN-TESTS.json`、`native362-METHODS-REVIEW.json` 和完整 collector 结果。
- E2 — 随包 `evidence/chain-E2E-v1-FAILED-RESULT.json`、`chain-E2E-v2-RESULT.json`、`chain-E2E-v2-PIPELINE.json`、`chain-E2E-v2-EXECUTION.json`、`chain-E2E-v2-REFUSALS.json` 和完整 collector 结果。
