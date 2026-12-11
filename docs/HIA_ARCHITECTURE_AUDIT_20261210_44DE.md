# HIA 架构、原生闭环与跨平台能力审计：44DE 更新

审计日期按用户时区记为 2026-12-10（America/New_York）；原始执行和后续状态查询保留其 UTC 时间，部分为 2026-12-11。

本次状态更新记录时间：2026-12-11T07:15:27Z。后续运行应追加独立收据，不回写本文列出的原始失败。

本报告更新 [2026-12-10 历史审计](HIA_ARCHITECTURE_AUDIT_20261210.md)，保留旧报告和旧失败的原始含义。审计对象包括 Hepta 的主线路线、独立 v96 原生候选及 hepta-runtime；不同分支、不同执行源码、不同安装实例的结果分别记录。“通过”只适用于所列源码、输入集合、目标和预算，文档能力声明不替代运行结果。

**当前判断：HIA 是具有独立语义、真实直接机器码后端和真实有界自举能力的类型化抽象汇编语言。v96 已实现比旧主线丰富得多的 Core、借用、多结果、递归、workspace 和原生服务组件，并完成实际原生构建、十三项交付输入和六十阶段冷启动。完整默认发行、安装后 Worker 和全部目标的统一产品闭环仍未通过。现有证明和性能数据不足以支持“绝对安全”“普遍超过 Rust/C++”或“所有局域网设备通用”。**

本轮确实关闭了来源合同、历史/当前 reader 配对、工作流依赖发现等具体阻碍。完整发行失败也已经进入具体来源关系定位，不能继续沿用“完全没有原生后端”或“只是缺一个接口”的旧描述。证据入口见 [本轮证据索引](evidence/hia-audit-20261210-44de/README.md)。

## 1. 对原始问题的直接回答

| 问题 | 结论 | 关键边界 |
| --- | --- | --- |
| HIA 是不是独立语言？ | 是。它有自己的文本入口、类型化 Core、SSA/CFG、资源与 effect 规则以及机器码生成。 | “智能化”来自 Agent/上下文/搜索系统的配合，不是所有语义都由 AI 动态决定。 |
| 是否直接翻译成机器码？ | Linux x86-64 直接后端真实存在；独立 AArch64/Darwin 路线也有实际产物。 | 对象生成、链接和运行环境分别审计；仓内仍有 LLVM/Clang 优化路线。 |
| 能否用 HIA 写自己的后端和 core？ | 已有真实自编译与修改源码固定点；v96 的覆盖和原生组件明显扩大。 | 有界编译器闭环、完整语言闭环、完整发行产品闭环分别验收。 |
| 新 Agent 应如何接入？ | 现有十一工具 MCP/structured tools 提供发现、示例、诊断、候选与验证入口。 | 当前通过的 Runtime 配对仍是 hosted 路线，不能转移成 v96 全原生 Worker 资格。 |
| 能否由上下文 AI 决定优化？ | 可以显式选择算法、计划和目标，由产物验证与测量决定采纳。 | lowering、编码、ABI、链接和确定性合法性检查仍需要实现。 |
| NDU 能否从宏观提高效率？ | 有动作选择、预算分配和停止策略的研究位置。 | 尚未证明相对强 Ordinary 的净收益，已有负结果必须保留。 |
| 能否绝对安全并全面胜过 Rust？ | 可以为指定程序、模型和性质增加可复验保证。 | 没有全语言、checker、ISA、OS、并发和硬件的绝对安全证明，也没有总体安全排名。 |
| 机器码能否超过 Rust/C++？ | 某些已测 kernel 有优势，另一些明确落后。 | 没有一般全局最优或普遍支配证据，还需计算优化和证明成本。 |
| 一份代码能否运行于所有 LAN 设备？ | 同一有限 Core 已在 Linux、macOS、Android 三台真实设备成功。 | 不等于同一二进制、完整语言、共同安装包、独立手机 LAN 服务或全部设备支持。 |

## 2. 来源身份与全仓审计范围

### 2.1 当前主要来源

| 范围 | 精确公开提交 | 用途 |
| --- | --- | --- |
| 主线路线修复，Hepta #1245 | fb52a84da2fab2687c1d08077c4a95dc72610e77 | schema 依赖、v92p matching-source cold、普通调用者和 CI |
| 上一主线路线修复 | cc6e6ebab43d2d0e35168796b510810991b51bde | 分页传输/合同后的前一冷启动与历史 Runtime 配对 |
| v96 实际 producer 基线 | 589b7f63c4d0942660a85b42ebb1c3e651b4519b | 原生 producer 四阶段实际运行 |
| producer 合同冻结 | fb103650cfcb1a131266e952bd45a3c9b9e51729 | 实际合同与完整九阶段派生 |
| 十三项交付输入，Hepta #1246 | 087faccc398b22099931d97a962811ef41e7bc04 | 六十阶段 native cold 运行源码 |
| 来源集成前一公开版本 | 32475b7568ed9fb270b6217c0452709f30091aaf | 77/39/162 等保留控制及完整默认发行失败 |
| 来源集成当前版本，Hepta #1247 | 6727d9d655e8465c165568669fd1ea4976cdf773 | 工作流/历史 exporter 修复，公开源码 29+6 控制 |
| stage20 proof consumer，Hepta #1249 | a8c77836931c0c40820513c074677f539fbeff44 | 完整来源后继关系；候选字节绑定的 8+3 控制通过，仍为 source-only |
| Runtime #443 当前配对 | 5d8057df9d1afd66d30c8d3cee835c138d2f511f | 固定 Hepta fb52 的 push/PR 真实集成 |
| 三平台有限组件后端 | a4bc3058714120355fa18611cf9f041c92edc416 | 同一 470-byte Core 三设备直接后端实验 |

fb52 的 tree 为 b9f5b525552d7f12d35ff976a89112ad4448e88f；Runtime 5d8057 的 tree 为 85ec11ed1d95f48db8b1efb5e2e12b348f0dd195；6727d9d 的 tree 为 28a27036ad34cc40577b51fa37a986d781c162cf。[Hepta #1245](https://github.com/TrillionniumFoundation/Hepta/pull/1245) 已合并为 **b9c63fce45f2b85f7770c0c517dc485aee9fbab1**，合并 tree 与 fb52、原 native-tested prospective 完全一致；合并前 12 个 check-runs 全部成功。[合并收据](evidence/hia-audit-20261210-44de/main-1245-merge-receipt.json) 保留门禁、父提交和 tree。独立原生候选 [#1246](https://github.com/TrillionniumFoundation/Hepta/pull/1246)、[#1247](https://github.com/TrillionniumFoundation/Hepta/pull/1247)、[#1249](https://github.com/TrillionniumFoundation/Hepta/pull/1249) 和 [Runtime #443](https://github.com/TrillionniumFoundation/hepta-runtime/pull/443) 的状态分别判断。

### 2.2 全树清点与审阅边界

fb52 清点为 **2,929 个跟踪文件**，其中 1,185 个 Python、653 个 JSON、397 个 Markdown、181 个 .hepta、48 个 Rust 和 8 个 Lean 文件。1,185 个 Python 文件的语法解析没有错误。审查沿语言、后端、自举、工具协议、状态所有权、发行、证明、NDU、基准与目标平台路径展开。[完整清点](evidence/hia-audit-20261210-44de/source-inventory.json)

原生候选 6727d9d 另有 **10,311 个跟踪条目、4,662 个 Python 文件**。本轮从固定 Git 对象逐个读取并核对全部 Python 文件的 blob 身份，共 **62,509,026 bytes**；在 Python 3.12.16 下全部通过 AST 解析，耗时约 9.465 s。完整路径、长度、SHA256 与 Git blob 清单已保存。这个候选的规模不能用旧主线清点替代，两棵树有重叠也不能简单相加；语法解析不代表逐行语义正确或原生发行通过。[原生候选清点摘要](evidence/hia-audit-20261210-44de/native-6727-source-inventory-summary.json)、[完整逐文件清单](evidence/hia-audit-20261210-44de/native-6727-source-inventory.json.gz)

大量 HIA 和声明文件来自 generator。生成行数、文件数或某组测试通过率不能换算成系统完成百分比；AST 解析不替代运行依赖检查。Runtime 完整 Rust 构建、默认/无远程文件系统两组测试和发布二进制控制，由其原有 CI 分别承担。

421c2ca、7b6a04b、804a7b3e 等历史来源上的结果继续保留，不改写成 fb52、087fac 或 6727d9d 的新执行。不同控制组有交集，本文不把其数量简单相加成独立覆盖总数。

## 3. 独立语言与直接机器码后端

### 3.1 独立性成立的依据

[汇编入口](../hepta/hia_agent_assembly.py)把文本映射到自己的类型化 Core。Core 的值、基本块、控制流、整数操作、owner/loan、借用终止和 effects 具有自身规则；用户程序不必先变成 C 或 Rust。实现器使用 Python，不会使被实现语言失去独立性。

HIA 更准确的定位是类型化抽象汇编：一条操作可能展开成多条硬件指令，资源操作还需要调用约定、检查、状态和运行环境约束。它与逐条书写某个 CPU 指令集的传统汇编有所区别。语言地位应由语义、准入和目标转换的独立性判断。

“智能化”需要另行限定。Agent、上下文、工具和 NDU 可以提出或选择程序；核心合法性与实际执行仍应由固定版本的确定性规则决定。程序是否合法、哪个字节被执行，不能依赖模型当次解释。

### 3.2 直接路线真实存在，仓内也保留其他路线

[原生程序后端](../hepta/hia_program_native.py)、[x86-64 编码器](../hepta/hia_machine_x64.py)与 [ELF writer](../hepta/hia_machine_elf.py)直接生成 opcode、REX/ModRM、fixup、符号、重定位和对象字节。这条路线不先生成 C/Rust，不需要 LLVM 或 GNU as 生成 HIA 的指令。

对象与最终可加载产物分别记录。直接 ELF object 已是机器码对象；shared 输出仍使用可识别的外部 GNU ld。调用方 ABI、loader、libc/系统调用适配与 CPU 仍在相应边界内。历史收据中的 direct_machine_code=true、external_assembler=false、LLVM=false、external_linker=true 可以同时成立；self_hosted=false 仅描述当次 hosted 路线。

仓内明确保留 LLVM 路线：[build_optimized_native](../hepta/hia_optimization.py)和 [build_guarded_native](../hepta/hia_guarded_optimization.py)调用 hia_program_llvm 的 build_program_native，并传入 Clang。因此“HIA 所有优化及构建完全不经过编译器”不符合现有源码。

[自举公开 API](HIA_PROGRAM_SELFHOST_BUILD.md)要求显式 backend 与 manifest/hash pin，拒绝不支持的目标/输出组合；原生失败不回退到 Python emitter。该入口已经接通，但普通入口并非全部默认变成自举路线。平台能力发现还应先于平台专用模块加载，避免将不支持的平台表现为宿主 import 错误。

### 3.3 Agent 接口应保留可审计转换链

机器码后端是 emit 阶段的重要边界。Agent 应提交带来源的 Core、约束和显式 machine plan，由确定性后端生成对象，再验证实际字节，保留语义、ABI 与产物身份检查的位置。

即使关闭隐式性能优化，寄存器/栈分配、调用约定、指令选择、布局、重定位和编码仍要完成，工程上具有编译器后端性质。降低黑盒风险需要公开决策、缩小可信实现、独立校验最终产物并绑定实际加载字节；转换器的名称本身不提供保证。

## 4. 自举、Core 覆盖与原生产品闭环

### 4.1 必须更新旧版本的能力结论

fb52 的支持 profile 仍是 v92p，合同有 926 个来源文件，加合同自身为 927 个成员。v96 候选已经扩大功能，不能把旧主线缺项列表原样套到新候选。[主线路线合同](HIA_SELFHOST_CORE_SUPPORT.json)、[v96 精确源码回读](evidence/hia-audit-20261210-44de/v96-source-readback.json)

| 能力 | v96 已有实现/明确声明 | 仍应限定的范围 |
| --- | --- | --- |
| 普通 primitive 操作 | 54 种操作的声明并集已覆盖；flat borrowed 路径为 44 种，其余 10 种 owned/chain 操作要求 ELF | 仍按类型、结果与输出 ABI 准入，操作实现不是全输入形式证明 |
| 调用与递归 | 非尾直接递归、互递归及相关控制路径；精确自尾调用不新增 frame | 256 个 live frames、6 MiB 私有调用 frame 预算等原限制仍在 |
| 多结果 | 内部 0–6 个受支持结果；标量、选定 owner/resource 和 returned loans | 不能推广为任意公开 ABI/任意外部类型组合 |
| 借用与内存 | borrowed-u64 flat entry、word memory、借用返回及资源规则 | 调用方契约、输出 profile、边界与受支持类型仍需满足 |
| workspace/模块 | 模块图、workspace facts/JSON/materialization/pipeline 与原生入口 | 不自动证明任意模块、外部库和全部安装环境 |
| 原生服务 | 五个原生服务 owner 的实现、生成与构建入口，多个 worker/journal/预算组件 | 组件已实现不等于整个安装产品通过统一验收 |

依据包括 [v96 support contract](https://github.com/TrillionniumFoundation/Hepta/blob/6727d9d655e8465c165568669fd1ea4976cdf773/docs/HIA_SELFHOST_CORE_SUPPORT.json)、[language inventory](https://github.com/TrillionniumFoundation/Hepta/blob/6727d9d655e8465c165568669fd1ea4976cdf773/docs/HIA_SELFHOST_LANGUAGE_COVERAGE.json)、[multi-results](https://github.com/TrillionniumFoundation/Hepta/blob/6727d9d655e8465c165568669fd1ea4976cdf773/tools/hia_selfhost_multi_results.py)、[returned loans](https://github.com/TrillionniumFoundation/Hepta/blob/6727d9d655e8465c165568669fd1ea4976cdf773/tools/hia_selfhost_returned_loans.py)和 [native controller generator](https://github.com/TrillionniumFoundation/Hepta/blob/6727d9d655e8465c165568669fd1ea4976cdf773/tools/generate_hia_native_controller_release.py)。合同自身明确 whole_HIA_language_self_hosted=false、compiler_correctness_formally_proved=false、support_declaration_is_execution_evidence=false。

| 编译器自身占用 | v92p 历史/主线路线 | v96 当前候选 | v96 剩余 |
| --- | ---: | ---: | ---: |
| functions | 125 / 128 | 127 / 128 | 1 |
| blocks | 1,470 / 1,536 | 1,516 / 1,536 | 20 |
| instructions | 8,136 / 8,192 | 8,169 / 8,192 | 23 |

容量已经很紧，这是工程扩展约束，不是“语言没有这些功能”的证据。后续容量/模块化演进应保留真实自编译、修改源码固定点、输入/输出预算和完整原控制；只改上限不能证明扩展正确。[v96 编译器](https://github.com/TrillionniumFoundation/Hepta/blob/6727d9d655e8465c165568669fd1ea4976cdf773/examples/hia_bootstrap/selfhost.hepta)、[版本化 limits](https://github.com/TrillionniumFoundation/Hepta/blob/6727d9d655e8465c165568669fd1ea4976cdf773/tools/hia_selfhost_limits.py)

必须进一步区分公共语言接受范围和选定自举后端的范围。[公共 Core 实现](https://github.com/TrillionniumFoundation/Hepta/blob/6727d9d655e8465c165568669fd1ea4976cdf773/hepta/hia_program.py) 的函数上限为 1,024、每函数块数上限为 4,096；当前自举后端为 128 个函数、每函数 256 块、总计 1,536 块、内部最多六返回值。公共 Core 合法不自动代表这个后端可生成；应显式公布 profile，或通过模块化/新布局扩展接受范围。

workspace 已有原生 JSON、import、名字/图分析、materialization 与 primitive admission；其 inline 路径仍要求匹配版本的 primitive v6–9，并以 ELF object 为输出。完整公共 owner 已有 primitive v1–9、composite v1–4 与 nominal elaboration，不能把基础 selfhost support 内的 general_core_checker/general_object_linking 标记解释成整个仓库都没有这些组件。跨模块 nominal、包文件系统、锁文件和统一安装生命周期是进一步的契约。

内部六返回值与公开 scalar 导出也不同：后者是 0–16 个非 unit 参数和 0–1 个结果。独立 borrowed component 的 1–8 缓冲参数、旧 packed-status/u32 入口与 v96 borrowed-u64 的完整 RAX 结果有各自 ABI。AArch64 分支的 borrowed-u32-v95 owner 不会因 x86-64 v96 成功而自动迁移。普通 primitive 类型目前为整数/地址宽度、bool/unit 和声明资源；binary64 算法组件不等于通用 primitive float/SIMD 表。

容量限制本身不否定声明编译器配置内的自举已经完成。479,890 是资格验证中的累计结构节点数，单个 Core 的结构节点预算仍为 262,144；二者不能互换。

### 4.2 本轮实际关闭的来源与构建阻碍

公开 589b7f63 上，原生 producer 四阶段实际成功，外部总计 **277.299 s**。随后只把实际 producer 生成的来源 map 冻结到 fb103；没有手工合成合同字段，也没有用旧 hash 冒充新输出。合同为 371,742 bytes，SHA256 为 996012f5734fab2d0ab9816aab7afe24eda6c6122ae618fd34b71ba1da8c0051。

新的 map 含 **1,877** 个实际来源，加合同为 **1,878** 个 current_sources 成员。旧 1,933 项 map 中的 58 个退休路径移除，2 个新来源加入，并记录真实 hash 变化；合同其他字段没有为通过测试而重写。“58 个旧文件仍然缺失导致合同必然不能闭合”已经不是本阶段的当前结论。

fb103 的原有九阶段派生全部通过，summary 计 **426.995958408 s**，外部观察约 **427.382 s**。实际得到 9 个 bootstrap 发布成员与 4 个 frontend 发布成员，共 **13 项**交付输入，发布为 087fac。[完整派生摘要](evidence/hia-audit-20261210-44de/native-fb103-derivation-summary.json)、[原始阶段输出](evidence/hia-audit-20261210-44de/native-fb103-stages.stdout.log)

总流程时间不是单个 native gate 的期限。原始构造 360 s、native work 180 s 与 cleanup 3 s 的相应界限没有放宽；来源读取、控制器和多个阶段的总时间另行记录。九阶段成功证明所列输入的来源派生，不直接授予 installed Worker 资格。

主线路线也有新的 matching-source cold：cc6 为约 151.550 s；fb52 在配置主机 ai395（Ryzen AI MAX+ 395）的 cold 报告约 79.318 s、外部观察 **79.534598818 s**。两者均为 11 outer、5,049 nested、38 phases，保留 180+3 s，B/M 身份一致。主机不同，这不是代码优化收益的比较。原 91 ordinary wire callers 本轮另有 231.457 s 的实际通过记录；各组不能相加成独立测试总数。[fb52 原始 cold](evidence/hia-audit-20261210-44de/main-fb52-cold.json)、[外部 process 记录](evidence/hia-audit-20261210-44de/main-fb52-cold-process.json)

### 4.3 087fac 的原生冷启动已经真实通过

公开 087fac 完成正常 native-only cold，状态为 NATIVE_COLD_SELFHOST_REPLAY_PASS，不能再写“冷启动尚未执行”。完整报告 259,213 bytes，SHA256 为 bf18d9caaeb887e1009b660d029348d65c6ee3e7a67719a67813ac39db48eca7；原始报告已恢复：[完整 cold JSON](evidence/hia-audit-20261210-44de/native-cold-087fac.json)、[六十阶段摘要](evidence/hia-audit-20261210-44de/native-087fac-cold-summary.json)，两者的范围和归档说明见 [证据索引](evidence/hia-audit-20261210-44de/README.md#原生构建与冷启动)。

| 项目 | 实际结果 |
| --- | --- |
| Profile | selfhost-core-linux-x86_64-v96-borrowed-u64-flat |
| 完整阶段 | 60 / 60，包含封存与清理 |
| 保留资格节点 | 479,890 / 479,890 |
| family | 19 个，每个 original 与 modified 均为 true |
| 外层 checks | 14 / 14 |
| native-only toolchain | true |
| 内层 qualification | 104.460719212 s |
| cleanup | 0.019658946 s |
| cold wall | 119.931224189 s |
| public adapter 与 bootstrap 合计外部耗时 | 184.539503364 s |
| 内层原预算 | 180 s + 3 s，未变 |

B1=B2=B3 的 SHA256 为 cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03。修改源码 M1 为 89625c9a2f2157c24a6b9ce22321242b35cb21ecad0717dd8e539dd467e3f736，M2=M3 为 d502d1e0f5f913f53c202e74ce936c2139349bd3310ff912a07a836a57bfcc55；满足 M1≠M2=M3≠B3。真实源码变化确实影响后继产物。

固定点证明该受支持编译链的稳定和对源码变化的响应，不能独立证明任意输入正确、消除可信种子，或证明整个发行/服务生命周期完成。

### 4.4 完整默认发行仍有真实失败

固定 32475b 的完整默认发行/安装/重建运行 **失败，外部耗时 884.230 s，并非 timeout**。目前定位到 stage 20 的 background_rank 来源关系仍描述旧 **16,146,940-byte** proof/compiler 输入，而 stage 18 实际构造的当前产物为 **16,474,620 bytes**。外层原始入口退出 1，stderr 明确记录 native-owner 构造失败。当前源码比较发现了必然拒绝新产物的 live edge，与该阶段失败链一致；原记录没有内部节点级动态 trace，因此不宣称已动态观测到精确的第一个失败节点。

对公开 6727d9d 全部 **30 个注册 release DAG** 的独立只读检查又确认两个后续迁移组：stage 24 的 Generation Root 包含 proof depot 与 constructor depot，两者分别嵌入旧 proof、旧 constructor 的运行时加载身份；旧 catalog 本身可能照旧构造成功，问题在于生成的 loader 仍绑定旧产物。stage 27 的 NDU evaluator 在 opcode 9 的 inline SHA assertion 和 publication 中固定旧 constructor。修复范围必须涵盖两个 catalog 到 object/capsule/Root 的真实构造链，以及 NDU normalizer、proof、context 和完整 contract 的真实构造关系。仅修改 stage 20 的两个 literal 或末级 Root SHA 都不能关闭这些依赖。独立检查同时回读 NDU rank contract 的 **89 个源码 Git 对象、22,413,942 bytes**，89/89 摘要一致；这是来源检查，不是新 native 资格。[独立审查](evidence/hia-audit-20261210-44de/proof-consumer-review/REVIEW.md)、[完整图检查结果](evidence/hia-audit-20261210-44de/proof-consumer-review/live-proof-consumers.json)

修复必须为实际 producer 输出建立显式完整的 successor 关系，保留历史 pin、原 producer、原命令和预算，再执行剩余及完整原 gate。不能把旧 expected 改成新长度后授予资格。新的完整执行可能暴露后续阻碍，本文不提前宣布全部关闭。

stage20 的来源修复现已公开为 **a8c77836 / PR #1249**。它保留完整 54,179-byte 历史图，只通过具名逆向/正向关系迁移两个 typed literal；954 个节点、两个 publication、原比较和原预算不变。候选字节绑定的本地运行通过 8 项新控制与 3 项原控制，包括原十四图 author replay；公开 tree 与已审查的本地 914ecad checkpoint 同为 477285195e706f423ab4426151f5cb6e18bd5069，commit 身份没有混称。普通入口已接入，新源码工作流仍需取得真实结果。中央 native 合同保持旧值并会拒绝新图，必须在全部修复合流后由实际 producer 重新生成。[源码、边界与原始失败证据](https://github.com/TrillionniumFoundation/Hepta/blob/a8c77836931c0c40820513c074677f539fbeff44/docs/HIA_PROOF_CONSUMER_SUCCESSOR.md)

原失败的完整 native-owner build 记录也已按原 3,948-byte / SHA cba648910ff6ea485232b982b68db2ea21d2c23d73d5cd7da3895afd49e2e491 回收：内层 native-owner exit 74、耗时 697.389504785 s、非 timeout，与外层 exit 1 分别记录。该原工作路径后来不可用，回收来自此前完整工具回读；未制造缺失的 receipt 原始字节，也没有据此宣称精确的内部首次失败节点。[原 native-owner 记录](evidence/hia-audit-20261210-44de/native-default-32475b-first-native-owner-build.json)

当前应分别记录：**编译器有界自举已成立；v96 原生构建与 native cold 已成立；同一当前源码的完整默认发行、安装后 Worker、恢复与回滚闭环尚未成立。**

## 5. Agent、MCP 与 Runtime 的实际状态

### 5.1 新语言不需要等 Agent 预训练后才能使用

当前已有十一工具：

| 阶段 | 工具 |
| --- | --- |
| 语言、目标与协议发现 | hia_describe |
| 输入、文档、示例和产物读取 | hia_read、hia_artifact |
| 固定任务、来源、目标、预算及成本上下文 | hia_context |
| 结构与诊断 | hia_inspect |
| 隔离候选 | hia_candidate |
| 程序/实际产物校验 | hia_verify |
| 直接后端生成 | hia_emit |
| 实际功能与成本评估 | hia_evaluate |
| 生命周期决策 | hia_adopt、hia_rollback |

首次使用应发现版本/target/profile，读取最小示例，建立 context，提交候选，按结构化诊断修正，生成并验证实际产物，测量后决定采纳。MCP 是协议层，tools 是调用表面；后端是其中一个执行组件。现有接口已经覆盖入口，无需另造只有“写机器码”的无上下文工具。[Runtime HIA 接口](https://github.com/TrillionniumFoundation/hepta-runtime/blob/5d8057df9d1afd66d30c8d3cee835c138d2f511f/docs/HIA_AGENT_NATIVE_MCP.md)

本轮分页传输修复保留 opaque cursor 语义：空字符串仍是合法 cursor 值，不能用真假判断当成没有下一页；absent 与 null 不能混用。capture 必须完整收齐页面，离线 checker 不能把带 nextCursor 的第一页当成全部目录。发现了预期十一项不等于证明后面没有其他页。

### 5.2 最新精确配对已两次真实成功

Runtime **5d8057df** 固定 Hepta **fb52a84**，两次 CI 均通过：

| 事件 | Run / Job | 结果 | 原始 artifact |
| --- | --- | --- | --- |
| push | [48719971492 / 149763710440](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/48719971492/job/149763710440) | SUCCESS | 16490294401，68,405,088 bytes |
| pull_request | [48719976593 / 149763725343](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/48719976593/job/149763725343) | SUCCESS | 16490938082，68,402,605 bytes |

每次实际 checkout 两个固定提交，通过 23 项 source-admission、11 项 cold outer checks、10 项 language assertions/1,242 个 language checks，以及全部 10 项集成检查。真实 MCP loop 调用了十一工具，native lease 跨 rollback 保留，过早 release 被拒绝；重启后观察并重放原 operation，没有新建 job。错误 pin/unknown 结果保留原操作身份。

两次 v92p cold 的 B1=B2=B3 均为 bfd603dd2b40974d2083b567b4295fb3975938da8435dd636514fc197c485de0，M2=M3 均为 04ea7e20c64109b3ff3e6f96b4a35283b44d6051cc442d5d11d98e2be1044ed2。这与 v96 固定点属于不同源码/profile，不能互换。

PR artifact 名含 GitHub prospective merge 71ec5e8，但集成 workflow 明确 checkout 5d8057 source head；来源由实际 checkout 与身份记录确定，不从 artifact 名推断。[配对 workflow](https://github.com/TrillionniumFoundation/hepta-runtime/blob/5d8057df9d1afd66d30c8d3cee835c138d2f511f/.github/workflows/hia-audited-candidate-integration.yml)、[原始 CI 日志](evidence/hia-audit-20261210-44de/runtime-5d8057-hepta-fb52-ci.log)

该已资格化配对的 hosted Python 控制平面、SQLite/持久化和现有 Runtime 仍是其实现的一部分。基础 MCP connection 辅助组件的初始化/framing/ping/discovery 声明，不是整个 v96 原生服务的功能清单。

完整 v96 controller 构建图已经实现 job bridge、request audit、system Jobctl、stdio MCP、HTTP MCP 及 source-contract filter；声明的 native service owner 不采用 Python/Rust continuation。它具有 HIA 十一工具和 history/archive/usage 等实际路由，并没有宣称迁移一般 Rust filesystem catalog。当前缺口是使用精确的新 executable/manifest，通过完整 1,146-case 协议、十九角色 custody、十一工具业务、持久审计、重放/lease/重启及 installed replay 等原始门禁。已实现的服务不能写成不存在，hosted 配对成功也不能代替该安装资格。[原生 MCP owner 与完整门禁](https://github.com/TrillionniumFoundation/Hepta/blob/6727d9d655e8465c165568669fd1ea4976cdf773/docs/HIA_NATIVE_MCP_OWNER.md)

### 5.3 CI 状态按真实终态更新

fb52 独立 source CI 已通过：554/554，另有 7/9/46 分组结果，组间重叠。此前 cc6 的 548 成功加 1 个 jsonschema ImportError 保留；fb52 补齐固定 jsonschema==4.26.0 后通过。[source 原始日志](evidence/hia-audit-20261210-44de/main-fb52-source-ci.log)

fb52 的 PR native job **149754395859** 与 push native job **149754366664** 均已 SUCCESS，原有全部步骤完成。PR 实际执行 GitHub 预合并 **8d6e7d656a31c52aa6ef5ab52dae878c156c7314**，tree 已独立核对与 fb52 同为 b9f5b525552d7f12d35ff976a89112ad4448e88f；artifact 16492704835 为 720,195,405 bytes。全部 12 个 check-runs 成功后，#1245 才执行合并，并再次核对合并 tree。push 完整日志为 481,333 bytes / SHA ec52e0b5b39464bab266ef07402600a0ef3eb3769f6d841f808af092f4295d07。[native PR job](https://github.com/TrillionniumFoundation/Hepta/actions/runs/48717155447/job/149754395859)、[push 完整日志](evidence/hia-audit-20261210-44de/main-fb52-push-native-ci.log)

Runtime run **48719976611** 的 exact-head job **149763837364** 与 prospective-merge job **149763837868** 均已 SUCCESS。两项分别完成默认配置 **2,727 passed / 46 skipped**、无远程文件系统配置 **2,682 passed / 34 skipped** 及各自后续 release/控制步骤；跳过项没有计为通过，两组有重叠也不能合计成独立测试覆盖。全部 11 个 check-runs 成功后，#443 才转为 ready 并实际合并为 **cf704302a7375f9c8f137ba0db39c3fbacf6a436**。合并 tree 与 5d8057、被测预合并 71ec5e8 同为 85ec11ed1d95f48db8b1efb5e2e12b348f0dd195。[Runtime 原门禁](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/48719976611)、[合并收据与原测试摘要](evidence/hia-audit-20261210-44de/runtime-443-merge-receipt.json)、[exact 完整日志](evidence/hia-audit-20261210-44de/runtime-5d8057-rust-exact.log.gz)、[prospective 完整日志](evidence/hia-audit-20261210-44de/runtime-5d8057-rust-prospective.log.gz)

## 6. 上下文 AI 与 NDU：架构位置和已有反证

### 6.1 AI 可以负责什么

Agent 能利用调用频率、数据分布、设备、延迟、能耗、部署约束和业务目标，选择算法、批处理、布局、专门化、向量方案与执行位置。这些上下文可能提供局部优化器看不到的信息。建议把选择表示成版本化 Core/plan，保留候选和原产物，由确定性检查与实际测量决定采用。

显式 machine plan 已能表达部分 block/function order、alignment、scratch register、short immediate、select/CMOV 和有限寄存器选择。这不等于完整别名分析、跨过程优化、自动向量化、循环变换、PGO/LTO 或微架构调度。上下文丰富不能代替等价性、ABI 和资源约束验证。

Agent 负责提出优化选择，确定性转换负责忠实落实，独立验证器检查具体产物，真实工作负载决定价值。这样的分工允许 AI-native 决策，也让每次改变有可审查的输入、输出与拒绝原因。模型生成建议不自动获得生产执行或采纳权限。

### 6.2 NDU 目前是有限动作建议

当前 [macro policy](HIA_AGENT_MACRO_POLICY.md)把 NDU 放在调用方 sidecar，从给定有限计划选择动作，保留调用方执行权限。native value 是明确的 Q32 immediate/discounted continuation 边界。learned macro dynamics 与 recursive utility 的当前能力声明没有建立一般学习闭环，不能推成已经存在通用世界模型或全局最优代码搜索器。[NDU native value](HIA_NDU_NATIVE_VALUE.md)

NDU 可以研究“是否继续搜索、调用哪个模型、在哪台设备测量、为哪些候选做更强证明、何时停止”等宏观行为。净收益取决于它是否减少无效工作并带来足够大的执行收益，应与同候选池、同预算的强 Ordinary 比较。

### 6.3 已有负结果必须保留

同一标量候选池的 64 组控制中，Ordinary 与 NDU **全部选中同一 candidate，NDU 全部更慢**：

| 指标 | Ordinary | NDU |
| --- | ---: | ---: |
| 选择调用中位数 | 0.0507015 ms | 11.865674 ms |
| 64 次总耗时 | 4.460608 ms | 938.923222 ms |

真实 provider 的八任务实验，Fixed/Greedy/Ordinary/NDU 分别完成 **2/7/6/7 个正确任务**，分母各为 8；没有一个 arm 全部正确完成，原结论仍是 HOLD。不能借失败最多的低耗时 arm 宣称收益。[64 组控制](HIA_NDU_SCALAR_CONTROL_RESULTS_20261108.md)、[八任务强对照](HIA_NDU_STRONG_CONTROL_20261107.md)

收益计算应覆盖“未来执行次数 × 单次节省”，扣除模型、搜索、构建、验证、分发和监控的增量成本。时间、能耗、金钱分别计量或公开换算权重。未知 token、价格和未来调用量保留 unknown，不能填零。现有证据支持继续研究宏观优化，不支持“接入 NDU 就已经提高总代码效率”。

## 7. 形式化证明能提供的安全保证

### 7.1 已有真实机制

Core verifier 检查类型、SSA/CFG、owner/loan、创建/移动/释放、分支合并和 effects。独立 SafeCore/x86/ELF 路线针对实际对象/最终字节做受支持的 refinement；loaded-byte binding 将所检查产物与当次实际入口、RX mapping 和加载字节关联。这些机制有价值，能补充仅做源码测试或类型检查的保证。

历史精确 421c2ca 上已有七个 Lean 模型的 **114 项 kernel checks**、143 项 verifier gate 和 24 项 Agent machine/binding/snapshot gate。它们属于该历史来源，当前没有把这些数字重新标成 v96 全体验证。各组有交集，不能累加冒充全系统证明覆盖。[历史证明与运行记录](HIA_ARCHITECTURE_AUDIT_20261210.md#7-形式化证明安全与-rust-的关系)

### 7.2 当前证明域有限

典型 SafeCore 域限制为一个无环函数、最多 16 blocks/64 operations、受支持的整数/bool 与有限内存规则、最多 6 个 ABI words、一个受限 borrowed range、16 KiB modeled stack 与 64 KiB text。Agent actual-ELF profile 又有更窄的 scalar 限制。不能把这些边界推广到完整递归语言、任意 FFI、并发、分配器、驱动、OS 或全部 ISA。

| 证据 | 可以支持的判断 | 仍依赖的前提 |
| --- | --- | --- |
| Core admission | 指定字节满足 checker 实现的规则 | checker 对目标语义的正确性 |
| Lean/SMT 模型证明 | 列明假设下的模型定理 | 模型与真实实现/机器的对应 |
| Translation validation | 本次输入和实际输出在指定域内满足 refinement | decoder、语义模型、proof kernel/solver 等 |
| Loaded-byte binding | 当次加载的被检查字节与指定产物对应 | 加载环境、系统、硬件和检查时序 |
| 功能测试 | 列明输入/workload 的实际输出正确 | 未枚举输入和不同环境仍需其他证据 |

固定点、功能测试、来源 hash 与形式化证明解决不同问题。hash 证明身份一致，不证明语义；解码检查不自动证明功能等价；有限 witness 不等于全输入证明；unknown/timeout 也不能计为 proved。114 个模型定理并非整个生产 Python checker 的 soundness proof。

### 7.3 与 Rust 的合理比较

Rust 默认安全类型系统并不自动证明每个算法的输出、终止或业务约束。官方参考将死锁、资源泄漏以及某些逻辑错误与 unsafe/undefined behavior 分开说明。对特定 HIA 程序增加经过核对的功能证明，可以在对应性质上提供额外保证；不能据此推导两个完整语言、库、unsafe/FFI 使用和环境之间的总体安全排名。[Rust 的未定义行为边界](https://doc.rust-lang.org/reference/behavior-considered-undefined.html)、[不被归为 unsafe 的行为](https://doc.rust-lang.org/reference/behavior-not-considered-unsafe.html)

验证最终机器码能减少对 emitter/optimizer 某些语义决策的信任，但可信边界仍包括模型、checker、solver/kernel、ABI、loader、OS 与硬件。HIA 当前合同也没有宣称 native_execution_is_security_sandboxed 或 compiler_correctness_formally_proved。

可实现的目标是：为确定版本、目标、输入域和性质提供可复验保证，再扩大这个域。无限定的“绝对安全”不能作为本轮有限工程验收的完成项。“超越 Rust”也应拆成可比较的具体性质，例如某个受限程序的功能正确性与终止保证，而非整体口号。

## 8. 性能：完整算术复核与可以成立的结论

### 8.1 本轮复核范围

本轮完整读取八个 manifest-listed 发布文件，并核对 manifest，共 **九个发布文件**。V7 为 **2,281 cells / 47,901 samples**，V8 为 **1,800 cells / 37,800 samples**，合计 **4,081 cells / 85,701 samples**，每个 cell 有 21 个 sample。

全部 **85,701 个 ns/call** 与 **4,081 个 median/max** 经精确分数计算一致。16 个几何均值另外使用 60 位 Decimal 复算，与发布的 binary64 值至多相差 1 ULP；这是舍入差异，不是失败，也不能写成几何均值逐位一致。

发布上下文为 ea0ef6d3b1d8bbea6ad4da8228837b0ef3def280，实际测量来源为 7eaedf009edb171847f859cd57a4a247e9fd2661。本轮是独立读取和算术复核，没有把历史数据当作本轮物理重跑，也没有运行发布数据附带的 producer/checker 来替代独立计算。[公开数据来源](https://github.com/TrillionniumFoundation/Hepta/tree/ea0ef6d3b1d8bbea6ad4da8228837b0ef3def280)、[独立 reader 与结果索引](evidence/hia-audit-20261210-44de/README.md#基准算术复核)

下面 **556 个固定配对只属于 V8：139 个场景 × 4 个参考实现**，不是 4,081 个 cell 全部都有同一比较。比值为 HIA median / reference median；小于 1 表示 HIA 更快。括号为 HIA 的胜/负/平。

| V8 kernel / 场景数 | C reference | Rust reference | GCC reference | Clang reference |
| --- | --- | --- | --- | --- |
| scalar / 1 | 1.0013（0/1/0） | 1.1922（0/1/0） | 1.0002（0/1/0） | 0.9998（1/0/0） |
| sum / 23 | 0.3240（22/1/0） | 0.5193（19/4/0） | 0.1656（23/0/0） | 0.5177（17/6/0） |
| zero / 23 | 0.9472（14/9/0） | 0.9081（12/11/0） | 0.6688（19/4/0） | 0.7040（18/5/0） |
| copy / 92 | 0.7859（84/7/1） | 0.8200（85/7/0） | 0.8038（81/11/0） | 0.8427（82/10/0） |
| 总计胜/负/平 / 139 | 120/18/1 | 116/23/0 | 123/16/0 | 118/21/0 |

表内比值是各 kernel 场景比值的几何均值，反映所列工作负载与实现，不能作为全部应用的加速比。

### 8.2 优势与损失都要保留

sum 和多数 copy 场景提供了真实可研究的优势。scalar 对 Rust 的比值约 1.1922，仍落后。zero128 中 HIA 2.73123 ns、C 1.5974 ns，比值约 1.7098。copy4095/gap131136/src-low 中 HIA 25.3486 ns、Rust 15.957 ns，比值约 1.5886；对 GCC/Clang 分别约 1.6071/1.5922。只摘选最快场景会改变结论。

2,919 个 batch group 的 calls/checksum、address mod 4096 与 gap 等字段一致，但不证明完整输入字节或绝对地址相同。1,800 行 ISA 数据在 x86-64-v4 ceiling 外项与 unresolved 项为空，也不等于本次独立重放了每个实际 dependency image 的 ISA 检查器或证明。测量主机为 pocket4 / Ryzen AI 9 HX 370 / Linux，exclusive_cpu=false。

### 8.3 汇编与成熟编译器的性能关系

直接后端能避免某些中间层开销，也可使用特定工作负载的手工/Agent 计划；成熟编译器同样能消除抽象成本、向量化并利用目标特性。最终表现由算法、布局、调用边界、CPU、内存和实际指令决定。

目前支持“这些有限 kernel 在某些场景更快”，尚无多类应用、多台硬件和完整成本下的普遍优势证据；近 1 的比值也没有建立统计显著性。下一阶段应分别测量算法/布局、栈搬运、批处理、显式 SIMD、ABI 和工作负载专门化，同时保持实际产物的语义检查。kernel 胜率不能推成 NDU 的因果收益。

## 9. 跨平台：三设备实测与产品边界

### 9.1 同一 Core 已在三台设备执行

本轮使用同一公开后端 a4bc305，以及 schema 为 hepta.hia.program.v1 的同一个 **470-byte Core JSON**，SHA256 为 **84cf5013dceb8e562e9fa6518cd57fb6bf02805f8631e74975019c94e0c1cba9**。程序是单个 u8 变换 (x+7)&255；每台测试全部 256 个 u8 输入，均为 **256/256 PASS**。[三平台完整摘要](evidence/hia-audit-20261210-44de/platform/SUMMARY.json)

| 设备/目标 | 实际产物 | 核对范围 |
| --- | --- | --- |
| Apple M5 / macOS 26.6.2 / arm64 | 647-byte Mach-O object；220-byte text；34,096-byte binary | 实际 RX loaded payload 的 220 字节前后相同，检查链接后非重定位字节及实际结果 |
| pocket4 / Linux / x86-64 | 976-byte ELF object；197-byte text；16,032-byte binary | 完整对象/文件字节身份及全部实际返回值 |
| XT2551-3 / Android 16 / API 36 / AArch64 | 1,032-byte ELF object；220-byte text；66,840-byte binary | 完整对象/文件字节身份及全部实际返回值 |

Android 的 HIA 对象由 pocket4 直接生成，ai395 用同一 a4bc source 独立重发后逐字节相同；已有 Clang 20 只用于 C caller/runtime，已有 LLD 负责链接。手机通过已有授权 USB bridge 执行，本轮没有安装/root/修改 ADB 服务。C caller 的编译不被算成 HIA 经 C/LLVM 编译。

Mac/Linux 原预算为 native 30 s + cleanup 3 s、CPU 10 s；Android 为 25 s + 3 s、CPU soft/hard 10/10、core 0/0，均 exit 0。operation elapsed 包含启动/传输：Mac 1597.51125 ms、Linux 3.511406 ms、Android 32.861645 ms，**不能据此比较 CPU 性能**。

三份主 RESULT 的原始 SHA256 分别为 cbb17e58e93c175ba6d33e6968720f70c7d235e91ec7a5cbdbd0ed3afe27f2cf、6ad29d09760ece742b5706f575ef6bed051d4a90a8be49bdc92237b2f0d6cb7d、0685200fb4cccdb727a16310694db6fa544c918a50406d361cfcb542e1af82f6。公开包保留原长度/hash，并记录设备 serial、私有地址和路径投影的处理；结果、预算、分母和产物 hash 没有改变。

### 9.2 有限组件与平台产品分别验收

同一 Core 成功证明有限组件的多目标存在性。本轮没有重放共同的人类可读 .hepta 前端全链。Mac 的 RX 绑定不能转移给 Linux/Android；后两者本次只有文件绑定与实际返回值，没有声称 live-image/完整后代进程证明。

| 目标/路线 | 已有证据范围 | 当前不能宣称 |
| --- | --- | --- |
| Linux x86-64 | 主线 direct、v92p cold、独立 v96 cold | 全原生产品/全部安装生命周期 |
| macOS arm64 | 本次同 Core 的直接 Mach-O 与实际 RX 调用 | Apple 自举编译器和完整共同 release |
| Android AArch64 | 本次同 Core 原生执行；另有历史 raw/compact/selfbootstrap | 所有路线自动合流、全语言、独立手机 LAN MCP |
| Linux ARM64 | 历史参考 CI | 本轮没有物理 Linux ARM64 重跑；不能挪用 Android 的 34/354/25/2 数据 |
| Android APK/LAN 历史实验 | 有各自来源的有限 APK/LAN、进程重启/receipt 实验 | 与本次 USB 函数实验拼成统一全产品资格 |
| iOS | 历史 unsigned AOT/loopback 原型 | 已在物理 iPhone 签名、安装、运行与 LAN 服务 |
| RISC-V | LLVM research target 和历史 QEMU 记录 | 当前 direct HIA emitter、自举、物理 release |
| Windows | 宿主信息/控制相关代码 | 已完成 PE/COFF、Windows ABI 和安装目标 |

历史来源可从 [原审计跨平台表](HIA_ARCHITECTURE_AUDIT_20261210.md#9-跨平台与-lan-设备)追溯。较新的 compact AArch64 profile 已推进旧的 1 MiB image-size 问题，不能继续写成没有进展；也不能仅因大小适配而宣布完整目标产品合格。

### 9.3 一套代码覆盖 LAN 设备的可行路径

本轮又通过只读工具观察配置主机 ai395、desktop 和 rog：三者实际均为 Linux/x86-64，ai395/rog 报告 Ryzen AI MAX+ 395，desktop 报告 Xeon E5-2673 v3。桌面机的内核 CPU flags 实际公布 AVX2，但本次列出的 AVX512F/DQ/CD/BW/VL 均为 false。这不是新增 HIA 执行资格，却给出了重要部署约束：在 pocket4 满足的 x86-64-v4 计划不能直接被当成所有 x86-64 设备都可执行。应使用共同基础 ISA 或按设备能力批准专用计划与 dispatch。[设备与 ISA 观察](evidence/hia-audit-20261210-44de/lan-platform-observation.json)

可行目标是共同语义 Core，加每个目标的 ISA、ABI、对象格式、链接/加载、系统调用和安装适配。不同设备通常需要不同二进制。LAN RPC 能把任务送到另一台机器执行，并不赋予调用方设备本地执行该 HIA 产物的能力。

每个设备需要发现并固定 target/backend/profile，按能力选择本地或远端执行，保留目标产物和运行收据。手机还需验证安装签名、执行权限、进程/OS 重启、断网恢复、更新与回滚；CPU 后端不自动提供 GPU/NPU kernel、内存传输和设备 runtime。应发布已验收设备矩阵，不能把 LAN 可达等同于全部语言能力兼容。

## 10. 已关闭项、当前阻碍与下一步

### 10.1 本轮已经取得的具体结果

主线路线的修复也应单独记录。平台接入在导入 Unix fcntl 和发生构建效果之前检查 Linux/x86-64、字节序、LP64 与 sealing 能力，保留原始拒绝与预算；MCP stdio 的分页修复保留空字符串 opaque cursor、拒绝 null，并保留循环/page/deadline 控制。优化证明 checker 身份由手工九文件扩展为排序的 33 文件闭包，覆盖 29 个 Core 文件和实际额外依赖。

schema const/enum/tag 比较仅对精确内置 ASCII str 且长度≤256 使用直接相等；其余比较继续完整 wire，请求、产物和响应的编码边界不变。该 256 项局部工作负载 wire 调用从 1,026 降为 0，中位约 22.015→9.291 ms，只代表 schema 校验成本。原五秒 timeout 断言与一毫秒 native workload limit 保持不变，原 91 caller qualifier 通过；分页/来源/schema 对应 18+4+6 项控制通过。[主代码修复与完整执行记录](https://github.com/TrillionniumFoundation/Hepta/pull/1245)

| 项目 | 实际结果 | 边界 |
| --- | --- | --- |
| 原生来源合同 | admitted producer 实际输出、1877+1 闭合，九阶段/十三项交付输入通过 | 未手工改 map 伪造生产 |
| v96 native cold | 087fac 的六十阶段、479890 节点与修改源码固定点通过 | 不是完整 installed Worker |
| package/catalog 来源域 | 当前入口、明确历史 fixture、旧 reader/pin/control 保留 | 历史结果不授予 current native 资格 |
| 公开 32475b 控制 | current contract、38 source、77 package、39 bridge-generation、162 source-predecessor PASS | 整轮含 package-author 缺对象及 29 中 1 fail，不能写 all_processes_passed=true |
| 原 29 的真实失败修复 | workflow 补 operator watch；仅 generation-predecessor 使用完整 d80a189 exporter | 原方法、期望、数量和 240/900 s 不变 |
| 最新公开来源重验 | 6727d9d fresh checkout 原 29/29、现有 6/6 PASS，终态 clean | 独立 source regression，不授予 native/cold/product |
| stage20 当前 proof consumer | a8c77836 公开完整来源关系，候选 8+3 控制 PASS | 全部 source pin、普通入口与历史图保留；仍需最终实际构造 |
| 主线修复合并 | #1245 合并为 b9c63fce，12 checks SUCCESS，tree 与被测源码相同 | 独立 v96 原生候选仍按自身来源验收 |
| Runtime 最新配对与合并 | 5d8057 + fb52 两次集成、两项完整 Rust 与全部 11 checks SUCCESS；#443 合并为 cf704302 | hosted 路线验证，不授予 v96 全原生发行资格 |
| 三设备相同 Core | 同一 470-byte Core，各 256/256 | 有限函数/所列 backend，不是全语言或所有设备 |

32475b 的一次 package author 失败来自 partial clone 缺少声明的旧 SELF blob，strict lazy-fetch 禁止临时取回。显式 materialize 完整公开对象后，原作者检查通过；已发布 workflow 也显式准备固定来源。不能取消“不隐式取回”的检查掩盖缺失对象。[32475b 原始结果](evidence/hia-audit-20261210-44de/integration-32475b-controls-result.json)

原 29 失败的修复没有删测试或降低分母。当前物理 exporter 保持 **6,507 bytes / SHA6060729e58aebe82272be44554fb1d2dccc14d89f1dbfb743afa8c08635b3f77**。历史域单独使用公开 d80a189 的完整 **6,351-byte exporter / SHA94107c5b2bbfd0e2057cbc047b7e2159541d5139ed0040eedca16f07616b0c0d**，检查完整逆向/正向关系。物理来源捕获与历史数据视图没有混成同一行。

6727d9d 新验证的原 29 完整观察耗时 **30.624212 s**；6 项控制进程 **6.115881 s**，unittest 报告 **5.838 s**。8 GiB MemoryMax 下峰值 1.7 GiB、swap 0。原 producer 和公开 author 对象按已发布 workflow 显式取回，再在禁 lazy-fetch 下复读；另独立核对 d80a189 Git blob 102eb293ea8a11ebd1f202f1b5333a1b13c4cd59。完整恢复归档 **421,476 bytes**，SHA256 **15a6e6d15b14345bf6c565436dd9c018a11378a9a4d7f13308bcc6d87ddf9eea**，包含清单所列 31 文件及清单自身。[公开源码完整结果](evidence/hia-audit-20261210-44de/retained-6727-public-source-controls-result.json)、[完整原始归档](evidence/hia-audit-20261210-44de/retained-6727-public-source-controls-complete.tar.xz)

### 10.2 按依赖关系继续关闭

| 优先级 | 工作包 | 可复验关闭标准 |
| --- | --- | --- |
| P0 | release DAG 的三个当前 successor | stage20 proof reader、stage24 两个 runtime catalog 与 Root、stage27 NDU constructor/products/contract 全部真实构造对应；旧 pin 和原失败保留 |
| P0 | 同一公开源码完整默认发行 | 原 default release、安装、独立 rebuild 和全部 interface gate 成功，失败/unknown 可定位 |
| P0 | 安装后的全原生 Worker | 同一源码/产物上十一工具、持久化/journal、租约、预算、重启、unknown、采纳/回滚与退休全部通过 |
| P0 | 新原生候选门禁 | 同一最终合流源码上的 source/native/default/installed 真实终态；不移用旧成功 |
| P1 | 自举容量/模块化 | 新增长策略能编译自身，保留修改源码固定点、完整语义和资源控制 |
| P1 | 共同多目标实现 | 相同 Core 语义下 x86-64/AArch64/Darwin 等 conformance、对象/ABI/链接/加载/安装收据 |
| P1 | 手机正式交付 | 签名/安装、离线和进程/OS 重启恢复、更新/回滚、目标发现；独立 LAN 服务单独验收 |
| P1 | Proof 扩面 | 固定目标/profile，扩展 checker/模型对应、调用/循环/内存与实际加载绑定，unknown/timeout 非 proved |
| P2 | Agent 优化收益 | 多种真实工作负载、多目标，与 Rust/C++ 同语义同 ABI，发布全部样本和损失 |
| P2 | NDU 增量价值 | 同 Agent/任务/预算/成功要求的强 Ordinary，对完整成本和正确完成后的净收益比较 |

这些是能够并行推进并在精确源码上合流的工程任务，不是按小时生成两条“继续研究”。来源冻结、真实 native cold、公开源码回归与设备运行均已有具体结果；完整产品门禁的缺口也明确保留，没有用文档状态替代执行。

## 11. 证据使用与更新规则

[CURRENT](CURRENT.md)是简短状态入口，本报告解释结论、推理和边界，[evidence README](evidence/hia-audit-20261210-44de/README.md)列出 raw、summary、投影及归档。发布清单/hash manifest 决定哪些原始材料确实包含在轻量目录中；未包含的大文件不能写成已全量公开。

本轮执行环境曾重置，部分 /tmp 中间文件丢失。已存在的公开 Git 提交、远端原始运行和 GitHub CI 不因此失效。可恢复材料按原 hash 取回；无法恢复的本地 29/6 原始文件没有伪造重建，而是在相同公开 tree 的 6727d9d 上重新运行原命令，产生新的独立收据。旧结果与新重跑分别标注。

文档冻结时，stage20 来源修复已经公开，stage24/27 后继构造及其消费者集成、原生分支主线修复移植和最终完整默认发行仍有后续工作。Hepta #1245 与 Runtime #443 均已在各自完整检查成功后实际合并。新增结果应追加精确源码、命令/预算、退出状态和原始证据，再更新相应结论。本报告没有声称已持续执行四十小时，也没有声称所有 blocker 已关闭。
