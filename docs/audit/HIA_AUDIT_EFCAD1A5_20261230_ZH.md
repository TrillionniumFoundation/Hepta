# HIA / Hepta 技术审计与闭环建设结论

审计基准日期：2026-12-30（美东）。本文区分源码能力、实际执行、形式证明与部署资格；持续变化的 main 不继承固定候选的结果。

**结论：独立语言、直接机器码、有限自举和真实 Agent 工具闭环均有实现与执行证据。全产品自足、绝对安全、性能全面领先和任意设备兼容尚未成立。** 本轮已修复具体工程缺口，后续工作必须继续以可复现的接受条件验收。

| 固定对象 | 精确提交 | 本文用途 |
| --- | --- | --- |
| Hepta | [`7d6c4e59b0b742f058cbf9c52e805aef702daaaa`][H] | 语言、后端、自举、平台及 MCP 配对 |
| hepta-runtime | [`dd4404776db88bfb78c5bd48401c7bab6d48096f`][R] | 真实 MCP/SSH 与声明模块修复 |
| Hepta 存储诊断候选 | [`13b19f6c5457f0e7e90c3f64ecfef6e5ac6f527a`][S] | 基于 7d 的独立故障分类修复 |
| Hepta bootstrap pin 修复 | [`d734bf187df3c92675caf7f5d27e23fdf0d54e3a`][PIN] | 基于 13b 的产物身份修复及源回归 |
| Hepta 当前上游整合 | [`b990389815ed9667a917985e166a3b79c0349ff8`][INTEGRATED] | 冻结8f与d734的双父整合，自身资格分别验收 |
| Runtime 退休诊断 | [`64148200def8ddf7c2caa8305e3b25c665155c87`][RETIRE] | 有限原因码和原未知状态保留 |
| Hepta MCP 响应身份修复 | [`756fee89f7b640a5f1df2ac35db394bcf192275b`][RPCID] | 接续阶段诊断，排除 Boolean 与 Number 响应ID混淆 |

## 一、HIA 已是独立语言，直接机器码后端真实存在

HIA 拥有独立的版本化语法、SSA/Core 表示、类型、效果和所有权规则，以及 admission、lowering 和机器码生成路径。准确定位是**可验证的类型化抽象汇编**：一个 Core 操作可能展开为多条指令、边界检查或运行时调用，语言独立性不要求每条语句对应一条 CPU 指令。[语法][ASM]、[直接后端][NATIVE]均可审阅。

现有 x86-64 native 路径自行编码指令、处理栈布局、分支修补和 relocation，并生成 ELF 对象；对象生成不经 C/C++/Rust 或外部汇编器。shared 交付仍涉及链接器。默认生成器由 Python 实现，不改变其输出是真实机器码的事实，也不等于后端实现已全部自举。[实现][NATIVE]

“智能化”主要体现于 Agent 根据上下文提出候选、特化和显式 machine plan。汇编器仍须确定性地检查、编码和链接；把优化决策交给 Agent，并不能免除这些语义责任。[计划契约][PLAN]

## 二、已具备实质自举，整产品闭环仍有边界

仓库已有 HIA 编写的编译器、模块化 native owners，以及 parser、validator、x86 generator、ELF writer 等自举职责。固定候选完成原 180 秒执行加 3 秒清理门限的 cold，多代编译器产物达到固定点；公开配对资格中的语言覆盖为 1,338/1,338，包含正例、拒绝例和 trap 控制。[现状][CURRENT]、[公开资格][PAIR]

必须区分 compiler 自举与整个产品自足。B0 种子、测试对照、链接与安装仍有宿主依赖；Runtime 由 Rust 实现，普通 Worker 的 JSON、journal 和控制面仍有 Python。重复生成相同字节支持该范围的自举与确定性，不能替代编译器对任意输入正确的证明。整套后端 Core 能否独立承接生产职责，应按明确语言域、目标及 producer 逐项验收，不能删除仍承担控制和恢复职责的组件。[现状][CURRENT]、[Runtime 契约][MCP]

每次替换宿主组件都应重新检查其输入与失败语义、原始产物身份、冷启动、发行包安装、升级及回滚。构建成功与服务恢复是不同验收项目；遗漏其中一项，就可能出现编译器可运行而工具服务无法恢复原请求的情况。


并行上游的进展另行记录：Hepta `e599d2ec` 的公开审计记录针对 `bc2d9bee` 源码，最新 Runtime `2c23c7f0` 配对工作流中，M3 JSON controls 通过，实际 Worker 阶段报告 19 项检查、73 个 Worker 进程通过，并生成 629,272 字节的完整编译器对象。该阶段的生成对象调用计数为 0。随后第五组合的实际 Rust MCP/SSH 阶段于 08:30:20 UTC 被取消；原日志没有明确取消原因或完整成功回执。三个其他 lane 的成功与这个取消分别保留，M3 的本机开发链成功尚未完成这条公共 MCP 路径的验收。[上游公开观察][UPSTREAM]、[原四路 CI][M3CI]

## 三、Agent 应从可发现工具契约接入

新语言不必等模型预训练收录后才能使用。MCP、CLI 或结构化 API 都能传递 grammar、opcode、target/ABI、示例、诊断和能力边界。已有 hepta-runtime 使 MCP 成为可直接复用的入口；Agent 应先发现当前安装的能力，再走 context、candidate、verify、emit、evaluate、adopt/rollback。直接机器码后端是候选落地层，工具接口同时还需覆盖上下文、证明与发布管理。[实际 harness][HARNESS]

本轮修复了一个真实接入缺口：Rust provider 先前只把 `core-workspace-json.v1` 识别为 Typed import，遗漏已支持的 `module-workspace-json.v1`。请求准入与成功结果分类现共用封闭判定；未知 `module-workspace-json.v2` 及未选择 Typed producer 的请求仍拒绝。新增声明模块场景绑定原 wrapper、Core、接口和 ELF 回执，保留旧场景的 owner/replay 门禁。[整合提交][R]

| 独立资格 | 实际结果 | 覆盖边界 |
| --- | --- | --- |
| [公开固定配对 CI][PAIR] | 22 步成功；120/120 检查；2,546 对原 JSON-RPC；24 次实际工具目录读取 | 多 producer、原 owner/restart、证明与执行 profiles 分别验收 |
| 另一次隔离 MCP/SSH 运行 | 27/27 检查；原报告已独立复核 | 补测 assembly v2、keyed discovery、native slot；不属于上行 CI |
| 两种 Typed workspace | 真实 MCP/SSH 编译通过，未选 producer 拒绝 | compile-only；目标执行与独立机器码证明均未授予 |

两次资格的受测目录均返回 12 个 HIA 工具。本轮当前会话的连接器声明仍为 11 个工具和两种 import 格式，而受测服务目录为 12 个工具和五种格式。差异的具体位置仍须沿实际入口核实；隔离二进制通过不等于生产入口已经一致。脚本成功也不能证明一个首次接触 HIA 的模型已学会正确使用，更不能证明优化净收益。[工具契约与场景][MCP]

上下文优化还须把输入域、目标能力、可观察副作用和失败行为固化为契约。缩小输入域的特化需要真实守卫与回退；修改源码、计划或最终字节后应重新绑定相应证明。采用候选应由预先声明的成本指标决定，不能由 Agent 自评“更快”决定。

## 四、存储故障修复已取得自己的资格

原服务曾把带有 `database or disk is full` 消息的失败返回为通用 admission 拒绝并建议修正输入，可能误导 Agent 改代码；原响应没有保留异常类型，具体耗尽位置尚不能据此确定。13b 仅对有类型证据的 SQLite `SQLITE_FULL`（含扩展码）和 `ENOSPC`/`EDQUOT` 返回 `E_HIA_STORAGE_EXHAUSTED`、`storage`、`observe_original`；不凭错误文本猜测原因。原请求、回放、成本持久化与槽位事务保持约束，失败不授权换 key 重放。[修复][S]

13b 独立 cold 为 11/11、68.30 秒，原 180+3 门限不变；随后 9 项存储回归和 18 项 native journal 检查共 27/27 通过，包括真实有限 SQLite 满额、效果发生后失败及持久化失败保留原 intent。该提交发布工作流中的原 Core source step 又以完整 152 个 selectors 回放：910/910 个唯一测试全部通过，370.418 秒，零失败、错误、跳过或预期失败。除末尾新增存储模块外，脚本与 7d 原门禁逐字节一致。随后其完整 [GitHub source job][STORAGECI] 的 63 个步骤全部成功，原长门禁为 910 个唯一测试、992.409 秒。同一13b的native job后来明确在第125步固定compiler字节检查失败，127个步骤成功、1个失败、4个跳过，原126–128未执行；其source成功仍单列。该改动改善诊断，没有执行生产容量恢复或部署；7d/dd 的 120 项资格不转授给 13b。


### 原 native 第 125 步失败与 bootstrap pin 修复

7d 完整 native CI 在第 125 步因 standalone compiler 与原固定摘要不一致而失败。源码扩容后，五个 source builder 相关产物身份仍是旧值。原失败以及随后跳过的 126–128 步保留为历史事实，公开 MCP 配对通过不能覆盖这个缺口。[原失败运行][NATIVECI]

[d734 修复][PIN] 以独立重建的产物闭包更新五个固定摘要：standalone compiler、source bundle、bootstrap frame、source builder 和 source kit。FRAME/PACK 两个原摘要保持，全部产物相等检查与原执行上限保留。新增静态审阅 fixture 同时绑定七个源输入与七个输出摘要，保留旧审阅记录，并加入原 source 测试类与冷启动源清单。源码变化和五个旧摘要分别有真实拒绝控制。[回归与固定值][PINTEST]

候选完整源树有 6,313 个 tracked files；17 项源码/bootstrap/caller controls 通过。 发布后的原 152-selector source step 完成 911 个唯一测试、368.195 秒，原 910 项身份与执行顺序完整保留，只新增上述回归。发布后的原 cold 在 66.91 秒完成，11 个外层检查通过，180+3 秒门限不变。之后四个原 workflow 脚本逐字节不变地执行：

| 原阶段 | d734 私有执行结果 |
| --- | --- |
| 125，managed lease 双路由 | 原 worker 3 项通过；direct 与 selected-v3 各 21 项通过；48,226 字节的最终 image 与 manifest 一致；Python compiler child 为 0 |
| 126，source build 与 self-repacking | 23 项通过，27.066 秒，包括实际 strace、输出失败与 source-kit 控制 |
| 127，nominal JSON 与 constructor ingress | 18 项通过，12.469 秒 |
| 128，JSON wire、cache 与 installed resources | 50 项通过，15.097 秒 |

以上私有环境为 CPython 3.14.4，所用 setuptools/wheel/Z3/jsonschema 版本与原工作流一致。原公开 CI 使用 CPython 3.14.10；同一d734的公开source job后来全部63步成功，911唯一方法、1074.376秒、零skip。formal六个job也全部成功，主job核查126个所选抽象模型定理；完整[公开 native CI][PINCI]随后也 completed/success，132个记录步骤全成功；原912508-byte log SHA1de1e3f88daf5f6ad80be8a3d843e78e22c9b316c7ac2232ae9f9fb494ea005b已完整取得。公开125原Worker3及双route各21方法成功，126/127/128为23项33.921秒、18项16.888秒和50项21.838秒，全记录ok；相同48,226-byte image和manifest闭合。四步成功关闭了这次私有复现中的摘要失配，尚不能作为任意输入的编译器正确性证明，也没有激活生产服务。

## 五、形式验证可提高保证强度，不能宣称绝对安全

HIA 已有独立读取实际 object/final ELF 字节、建立 Core 与机器状态关系并检查内存、ABI、终止和结果效果的验证路径；另有 Lean 抽象模型与所选桥接证明。7d 的 [formal workflow][FORMAL] 已通过。源码同时明确区分同生成器重派生、独立语义验证与执行授权。[Safe Core][SAFE]、[证明契约][PROOF]

这些保证受语言子集、循环与调用限制、caller contract、ISA/ABI 模型和 checker 可信基础约束。Typed 编译回执、ARM 对象证明、实际加载字节检查、整产品安全各有不同义务。公开配对中的 ARM profiles 没有目标硬件调用；其 object/证明结果不能替代手机实机执行。

例如，早期 Safe Core 接受有限无环控制流和借用范围，后续 profiles 扩展部分 word memory 与调用关系，均未覆盖任意堆、递归、并发与完整指令集。模型不知道的情况必须拒绝或返回未知；证明超时也不能改写为安全通过。[接受域][SAFE]

功能正确性或资源性质可以超出 Rust 类型系统本身承诺的范围，但无法据此断言 HIA 在所有维度更安全。并发、FFI、操作系统、加载器及硬件仍需契约。证明可以在生成或发布阶段完成以降低执行开销；无法证明的条件仍需检查或拒绝。直接编码缩小部分依赖，并未消除编码器和模型出错的风险。

## 六、当前性能支持局部竞争力，未证明全面领先

在固定 Ryzen AI MAX+ 395、Clang 20.1.8 与 Rust 1.99.1 的本轮测试中，8-arm 标量计划实验保留 3,584 次计时及每 arm 98,945 个额外正确性缓冲区。显式计划较 HIA 默认标量降低约 35% 耗时，但仍慢于编译器自动向量化对照；因此还需同 ISA 比较。[原基准入口][BENCH]

随后直接使用 7d 正式 `scan_simd` 后端，对 SSE2、AVX2、AVX512 各比较 HIA/C++/Rust，保留 3,888 次计时、ABI 与保护页控制。12 组匹配 ISA 的中位数中，HIA 名义上 10 组较快、2 组较慢，相对最快同 ISA 对照介于快 2.23% 与慢 0.71%。差值多数很小，尚无独立重复统计支持稳定优势；测量也未包含 Agent、证明、构建和部署成本。[后端][SIMD]、[对照方法][SIMDBENCH]

现有 machine plan 主要提供显式布局、寄存器与栈槽策略，未实现任意程序的自动全局最优搜索。应让 Agent 提案、验证器检查、受控基准判断收益，并把优化周期总成本计入采用条件。[计划][PLAN]

## 七、跨平台已经起步，同源不等于任意设备通用

默认主路径为 Linux x86-64；另有 Linux AArch64 直接 ELF，以及 macOS/Android ARM64 的有限标量路径。7d 同一组 11 个程序在真实 Mac 与 Android 上分别通过 868 个用例，观察实际加载字节、映射权限和有限整数 ABI。其共同域为 Core v8、单函数单块、u8/u32/u64、有限算术及参数；没有据此资格化 JNI/App 生命周期、完整 Typed、浮点/SIMD 或全 ABI。两端共用冻结的 fixture generator，入口见 [Mac qualifier][MAC] 与 [Android qualifier][ANDROID]。

“一套源代码”可由不同 target/ABI 生成各平台产物；局域网只提供传输可达性，不能消除 ISA、操作系统、权限与安装差异。iOS、Windows、GPU/NPU 及所有手机设备的通用交付仍无充分证据。

## 八、语法与下一步验收

v2 已有注释、entry 参数复制、typed const/call 等便利，并通过重新 admission 要求 canonical v1 的 Core 一致；类型、效果、溢出、所有权和 returned-loan 来源保持显式。建议先完善机器发现、结构化诊断、source map 和确定性 roundtrip，再按真实 Agent 失败统计增加语法糖；格式升级不隐式扩大后端或证明域。[语法][ASM]

下一步应依次完成：生产存储恢复与原操作核对、工具 schema/安装能力同步；补齐固定源的完整 CI 与默认 producer 闭环；按 profile 扩大 Typed 执行、证明和跨平台生命周期；列清剩余宿主职责并逐项自举；以陌生 Agent 验证可发现性和失败恢复，以多机器重复测量验证总成本收益。每项都需精确版本、接受域、反例、终态和回滚证据。

接入项的关闭标准应包含真实注册目录与已安装能力一致，以及新语言示例可从发现一路执行到允许的终态。跨平台项应包含断网、进程重启、权限拒绝和设备退出后的恢复。性能项应保留不利输入和失败候选，并记录验证、安装与热身成本；一次更快的内核不足以关闭整个优化闭环。

**独立 CI 状态：**[Hepta 7d 原完整 native CI][NATIVECI] 第 125 步失败，原终态保持；[Runtime dd 完整 Rust CI][RUSTCI] 的 30 个有效步骤全部通过，all-features 为 3,013 项、no-default-features 为 2,968 项，并完成 release 与实际 MCP 包装场景。d734 对摘要缺口的修复已通过上述新 cold 与四个原 native 阶段，完整公开source63步和native132步均已有同提交原成功终态；formal六jobs另通过。公开 120 项配对、Runtime 完整 Rust、Hepta 完整 native 三类资格分别保存。

## 九、当前整合、诊断修复和剩余入口

### 固定b990的自身验证

b990的tree为0a48b7ac5fdb3379c54685bf7b2fe1cfca20acb6，父提交按序8f765f10和d734bf18，6,347个tracked文件、213,929,057源码字节。相对共同基底7f，上游41个变化路径逐blob核对；本轮86个无交集差量逐字节保留。AArch64原测试函数完整并集50个，JSON generation合并53个，平台helper仅解决注释；SUPPORT重生后2,217项source closure，四个源hash预期改变，v97/storage/七pin/原workflow保留。[整合源][INTEGRATED]

自己的cold按原180+3秒预算完成，69.472506601秒，11个外层和5,219个nested检查均true，2,218个export文件与完整6,347源清单绑定。三代B一致、修改源后的后两代M一致。原125–128四脚本也通过：125的Worker3及两route各21方法；126/127/128分别23/18/50方法。两route实际48,226-byte image SHA c12688ad8f2401640d91d9847b4478722cf7db60e4be77e2e600379c50778671和manifest逐字节相同。私有3.14.4环境与公开3.14.10环境分列。

首个原152-selector source运行failed/exit120、234.787秒、缺最终summary；原110,592-byte log SHA cec0a204cd7fda01e22db13822703cf45d1822a946bd1785508281c91066dfec保留。564个带结果唯一ID中560 ok/4 ERROR，另一个方法有2个ERROR子案例，共5个受影响方法；原log缺异常栈，不能唯一归因同期EDQUOT。清理本任务可重建缓存后五个原方法独立诊断全通过0.596秒；未复现不改判旧失败。环境恢复后的独立v2按原10198-byte脚本、152selectors、断言和预算完成：911唯一tests全部通过，370.095秒，零skip；完整178846-byte日志SHA0661c01aa17c66994abd737970cf9da84dceb0fcf3bf28486169cb8a91099a7e。测试身份与顺序同d734原公开Core source步骤，6347文件前后清单未变。原failed120及其原因未知保持。随后同一b990的[公开formal工作流][INTEGRATEDFORMAL]六jobs全部成功，主job完整原日志确认126个所选抽象模型定理；[公开source/native][INTEGRATEDCI]继续按自身终态判断。

### 退休诊断与MCP阶段观察

Runtime641的tree为2a703346ad8bf5883f20855a60cde69fb81aacab、parentdd440477，六文件改动和11705文件完整清单已与正式Git对象绑定。新诊断只保留可信调用阶段、closed ACK结构和固定helper拒绝原因；helper_refused要求exit1、22码枚举、原四项身份和当前helper tuple同时匹配。原正向ACK条件、allowlist、30秒预算、锁/inode/custody与审计处理均保留。结果仍unknown时，不产生future fence或重放权限。[实现][RETIRE]

真实RED为旧8项通过、新5项失败；候选两feature各32项全通过，8.703/8.507秒、零选中skip。原助手91控制和新增3个临时目录控制分别记录。私有nextest0.9.151不冒充公开0.9.137；[新完整Rust CI][RETIRECI]按641自身验收。原九成员启动闭包pin不变，但嵌入修改后管理helper的部分远端观察脚本字节会改变，不能声称所有SSH payload不变。

取消的2c/bc2 Generation-JSON lane原ZIP已经完整取得，151,254,133 bytes、SHA10c009d3e0b2be498671c282017a6488c1cee14d9fa4cff9b632e8f96a1ed978，8039成员。原report仍STARTED、142调用/22个true检查，journal651行。最后seq147的hia_read仅有早于source-check/RPC的intent，无响应或wire dispatch确认；此前已结束owners/controllers不能关闭它。取消发起者、触发原因和最终活动owner仍未知；08:07:30开始、08:30:20取消并不证明60分钟deadline到期。[原CI][M3CI]

可选MCP阶段诊断已发布为[1e551fd6][MCPDIAG]，准确父b990、tree10d20146、四文件差量。它区分source-check、写入进度、响应到达和原owner观察；固定私有日志大小，保留原预算、无重发和异常语义。目录持久化、异常遮蔽和字段含义问题有独立反例；最终54方法全部通过、3.377秒、零skip，独立43项源码/原件审阅通过。此提交没有自己的完整cold/source或实际Rust MCP资格；后续最小RPC-ID修复另有真实stdio同体RED（三失败一通过）与GREEN（四通过），用于防止Python将布尔true误认数字请求ID1。该独立后继已发布为[756fee89][RPCID]，parent1e551fd6、tree0af90e79、三文件差量；完整58方法/3.730秒/零skip通过，原54方法身份和顺序保持，SUPPORT仅两源hash变化。首次fresh cold运行在约21秒后失败，冷启动资格报告为空；进程failed/exit1终态已确认，原件保留；同期另一小文件写入明确EDQUOT，尚不能据此唯一确定冷启动失败原因。完整source/native CI与实际Runtime MCP另验，原58通过不改判这次冷启动失败。

### v97与classic M3 JSON的独立迁移义务

当前classic JSON→generation/Core→module仍固定旧compiler源SHA30381e13…；v97源为4e6059cf…，已有独立v97 producer。不能只改旧pin或把旧profile接受域扩大后称新链通过。未合入研究分支存在v97 generation/Core/JSON实现，但其原source失败、后来的JSON修复缺失等需逐项处理；独立迁移Phase A已形成33文件候选，旧classic三producer和intake逐字节保持，新路由只接受两个固定profile的exact owner/intake类且绑定同一owner；同一测试文件在原b990因缺少新增模块出现14方法/18 ERROR，属于新路线缺失的基线，未执行14个旧验证器语义反例。新候选连同其他源码/边界控制共245项通过、22.404秒、零skip。它保留后续JSON选择检查与优化；这仍是source阶段，尚无新native/MCP资格。新M0→M3→Core→JSON、原owner与失败回收、实际Rust MCP/SSH及当前安装入口各有独立验收义务。

工具目录的11/12差异也仍需实际入口的raw tools/list与schema转发证据。目录刷新与schema转发需沿实际入口核实。新源码、成功测试和安装入口必须一一绑定，不能用某一层的成功关闭其它层。

[H]: https://github.com/TrillionniumFoundation/Hepta/commit/7d6c4e59b0b742f058cbf9c52e805aef702daaaa
[R]: https://github.com/TrillionniumFoundation/hepta-runtime/commit/dd4404776db88bfb78c5bd48401c7bab6d48096f
[S]: https://github.com/TrillionniumFoundation/Hepta/commit/13b19f6c5457f0e7e90c3f64ecfef6e5ac6f527a
[ASM]: https://github.com/TrillionniumFoundation/Hepta/blob/7d6c4e59b0b742f058cbf9c52e805aef702daaaa/hepta/hia_agent_assembly.py
[NATIVE]: https://github.com/TrillionniumFoundation/Hepta/blob/7d6c4e59b0b742f058cbf9c52e805aef702daaaa/hepta/hia_program_native.py
[CURRENT]: https://github.com/TrillionniumFoundation/Hepta/blob/7d6c4e59b0b742f058cbf9c52e805aef702daaaa/docs/CURRENT.md
[PLAN]: https://github.com/TrillionniumFoundation/Hepta/blob/7d6c4e59b0b742f058cbf9c52e805aef702daaaa/docs/HIA_AGENT_MACHINE_PLANS.md
[MCP]: https://github.com/TrillionniumFoundation/hepta-runtime/blob/dd4404776db88bfb78c5bd48401c7bab6d48096f/docs/HIA_AGENT_NATIVE_MCP.md
[HARNESS]: https://github.com/TrillionniumFoundation/hepta-runtime/blob/dd4404776db88bfb78c5bd48401c7bab6d48096f/tests/hia_native_helper_mcp_integration.py
[PAIR]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/52917766927
[SAFE]: https://github.com/TrillionniumFoundation/Hepta/blob/7d6c4e59b0b742f058cbf9c52e805aef702daaaa/hepta/hia_safe_core.py
[PROOF]: https://github.com/TrillionniumFoundation/Hepta/blob/7d6c4e59b0b742f058cbf9c52e805aef702daaaa/hepta/hia_proof_contract.py
[FORMAL]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/52913334926
[BENCH]: https://github.com/TrillionniumFoundation/Hepta/blob/7d6c4e59b0b742f058cbf9c52e805aef702daaaa/benchmarks/hia_source_scan_plan/run_plan.py
[SIMD]: https://github.com/TrillionniumFoundation/Hepta/blob/7d6c4e59b0b742f058cbf9c52e805aef702daaaa/hepta/hia_scan_simd.py
[SIMDBENCH]: https://github.com/TrillionniumFoundation/Hepta/blob/7d6c4e59b0b742f058cbf9c52e805aef702daaaa/benchmarks/hia_source_scan_x86_simd/run.py
[MAC]: https://github.com/TrillionniumFoundation/Hepta/blob/7d6c4e59b0b742f058cbf9c52e805aef702daaaa/tools/qualify_hia_macos_arm64_scalar.py
[ANDROID]: https://github.com/TrillionniumFoundation/Hepta/blob/7d6c4e59b0b742f058cbf9c52e805aef702daaaa/tools/qualify_hia_android_arm64_scalar.py
[NATIVECI]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/52913335001
[RUSTCI]: https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/52917289857

[PIN]: https://github.com/TrillionniumFoundation/Hepta/commit/d734bf187df3c92675caf7f5d27e23fdf0d54e3a
[PINTEST]: https://github.com/TrillionniumFoundation/Hepta/blob/d734bf187df3c92675caf7f5d27e23fdf0d54e3a/tests/test_hia_source_build.py
[PINCI]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/52933720141
[STORAGECI]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/52925580444

[UPSTREAM]: https://github.com/TrillionniumFoundation/Hepta/commit/e599d2ecb812c90bbdf83aed0f88a5bb33d46c9c
[M3CI]: https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/52920497267

[INTEGRATED]: https://github.com/TrillionniumFoundation/Hepta/commit/b990389815ed9667a917985e166a3b79c0349ff8
[INTEGRATEDCI]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/52940589647
[RETIRE]: https://github.com/TrillionniumFoundation/hepta-runtime/commit/64148200def8ddf7c2caa8305e3b25c665155c87
[RETIRECI]: https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/52942541831

[INTEGRATEDFORMAL]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/52940589693

[MCPDIAG]: https://github.com/TrillionniumFoundation/Hepta/commit/1e551fd65cd2c9bbe162ed10f5c677b4842b4873

[RPCID]: https://github.com/TrillionniumFoundation/Hepta/commit/756fee89f7b640a5f1df2ac35db394bcf192275b
