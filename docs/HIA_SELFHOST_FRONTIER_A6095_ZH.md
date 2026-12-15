# 全 Core 自托管：能力边界与接线进展

## R58 当前已核结果

结构化 Core 的 scalar record 入口已发布为 [72c59f1d](https://github.com/TrillionniumFoundation/Hepta/commit/72c59f1dce4aa204965647834ec19a74ee8fa04a)。原始 structured 输入经同源的 HIA constructor／types／functions／outer 镜像后，进入独立 primitive admission 和既有对象生成链；当前范围是无递归、无泛型、无资源字段的 bool／整数 record、单 block 及 make／get／unpack。完整十路径补丁、来源图及两份专项独审已接合，原公开默认行为与同一 20 秒总期限保持。正式两轮生成与 Source7 载体已发布为 [Runtime ddec02f9](https://github.com/TrillionniumFoundation/hepta-runtime/commit/ddec02f947e922565ac411f7eb230845de2f636c)，等待其自身结果；Native1 尚未执行。Source 正例中的两处进程模拟不能充当真实原生阶段结果。[源码静态复核](audit/evidence/v38/r58-scalar-source-root-review.json)、[发布](audit/evidence/v38/r58-scalar-source-publication.json)、[夹具独审](audit/evidence/v38/r58-scalar-fixture-peer.json)、[capture 接缝独审](audit/evidence/v38/r58-scalar-capture-peer.json)、[生成载体](audit/evidence/v38/r58-scalar-carrier-publication.json)

[扫描优化后继 c96c3e03](https://github.com/TrillionniumFoundation/Hepta/commit/c96c3e03dfc8362ef6fb3d09307ddc05f81b1840) 已保留正式生成的 SUPPORT。CI164 的十条官方生成命令及八项 Source 控制全部成功；两轮五份产物相同，完整 3,469 叶的生成后、测试后及最终映射一致。只有 SUPPORT 内四项预定源码指纹改变。完整原始日志和 100 成员归档已复核，Source8 为 0.767 秒、生成与控制合计 22.198765491 秒；这不是编译性能成绩。保持原 38 阶段、两 worker、180 秒的同源冷启动和 Native 资格仍待取得。原 CI156 超时和 CI162 的夹具 NameError／HOLD 均保留。[CI164 原件复核](audit/evidence/v38/r58-ci164-generation-root-review.json)、[生成后源码发布](audit/evidence/v38/r58-native-scan-generated-publication.json)

完整跨模块结果见 [CURRENT](CURRENT.md)。下文保留固定来源的职责分析和历史记录；各历史时点的“待”不覆盖本节的新状态。

## 结论与固定范围

**R54历史时点：** 下表保留b602职责基线。公开pipeline的Source14实测14/14通过，CI119正式生成发布86b；86b自身Formal154通过，其组合Source随后因正常namespace导入与封闭来源要求冲突而失败。37fa保留全部selector并将两类Source单独运行，附入CI122两轮一致的实际生成产物；该轮Agent Source8仍在120秒超时，5方法ok、后续未完成。Runtime948397接线已发布，Rust/真实MCP仍须各自验收。LAN三个对象由hosted路径生成，不能计为完整Core、composite/nominal或宿主服务退役。[最新完整状态](CURRENT.md)、[Source失败](audit/evidence/v38/ci121-86b-source-root-review.json)、[Source8](audit/evidence/v38/ci122-source8-root-review.json)


下表深读基线固定 Hepta `b6020051d146601d8ba2a270f9d0f76c0331ec47`，树 `2ae3add5a324e44976ffabbcd09109ee20fa765f`。它已完成官方派生同步；本稿不替其后续 Source、Formal、Native 或 MCP 运行下结论。SUPPORT 的 `whole_HIA_language_self_hosted=false` 仍准确：有限编译器固定点、若干原生组件与完整语言／产品入口贯通，是不同验收对象。[S1]

**编译器自托管与所有运行支撑改写为 HIA，也应分开验收。** Rust 承担 MCP 和进程保管，并不独自否定某个编译器的自托管；同样，编译器能编译自身，也不能据此宣称 Python worker、SQLite 或 Rust Runtime 已经退役。SUPPORT 中 `native_retirement_state` 说的是进程内 foreign 资源的释放／重试状态，不是宿主语言退役开关。[S1][R1]

## 尚未闭合的具体职责

| 边界 | b602 的实际实现与入口 | HIA 已承担的部分；尚缺的贯通 |
|---|---|---|
| 公共输入与完整准入 | 公开 API `hia_program.verify_program` 委托内部 `_verify_program_impl` 完成准入；`_decode` 仍负责有界快照、解码／canonical transport。显式选中原生 admission 后可走 HIA 的完整 primitive 检查，但默认仍有 Python 检查路径。 | `core_admission.hepta` 已覆盖完整 primitive v1–v8 的声明、类型、CFG、effects 和资源关系；这不替代当前默认输入桥，也不使其编译器覆盖域自动变成完整 Core。[S1][S2] |
| composite／nominal lowering | 公共 verifier 遇 composite 调用 Python `hia_program_composite.elaborate_program`，随后独立重验生成的 primitive Core；structured 与 canonical 两种原文必须相符。 | workspace pipeline 只接受明确 primitive v8，不能把 composite、旧版本或 nominal 擦除后冒充支持。要完成全 Core，需要在 HIA 中实现对应 lowering／诊断并保留后续独立准入，或者明确把它排除在阶段合同外。[S2][S3] |
| 公共构建与代码生成 | `build_core(backend="native")` 调 Python direct emitter；显式 `backend="selfhost"` 调 `build_program_selfhost`，仍先执行 Python `verify_program`、`as_dict`、导出检查与 JSON 编码。 | selfhost 子进程已经负责表示 lowering、语义检查、机器码及 ELF 输出；父 Python 仍负责公共准入、源码／镜像身份、期限、进程和发布。仅绕过 LLVM 或外部汇编器，不会消除指令选择、值位置／寄存器映射、ABI 与编码正确性义务。[S3][S4] |
| 语言覆盖与 current compiler | 当前 `selfhost.hepta` 是 469,038 B、SHA256 `510783fa…56f8c8b`；compiler-owned 固定 f0 则读取 466,227 B 的历史 AFE fixture。 | 历史 125 函数／8,136 operations 的闭包不是 current compiler。当前 compiler profile 仍有 128 functions、8,192 instructions、内部结果数等界；一般 Core checker／对象链接仍有声明未实现域。这些是该编译 profile 的限制，不是整个 HIA 语言上限。有限 B1=B2=B3 不证明所有输入、所有 Core 形式或所有后端。[S1][S5] |
| workspace 到最终产物 | `compile_workspace(..., pipeline_manifest=...)` 已能让 HIA 连续承担 workspace JSON、图与物化、完整 primitive admission、frontend 和 bounded compiler。输出为 x86-64 ELF ET_REL。 | 这条路线仍是显式工具入口，`production_activated=false`；普通 API／worker 未因此统一使用它。其 `compile_pipeline` 仍用 Python 读取 manifest／镜像、启动进程及写文件，最终链接、装载和执行是另外的义务。现有 HIA static linker 也明确不是通用链接器。[S1][S6][S7] |
| Agent 领域服务与持久化 | Python worker 调用 service／store；Rust provider 负责固定 host、catalog、权限、请求／重放与原 owner 的终态关联。 | HIA 已有 worker-request、stdio dispatcher 和 journal 决策组件；但 service 操作、上下文／证明授权、SQLite 事务与耐久性、外部对象、时钟和安装仍有宿主责任。SUPPORT 明示 ordinary worker/service/SQLite 未替换、默认 native selection 未切换。[S1][S8][R1] |
| 引导、安装与平台 | 当前 pipeline builder 仍是 Python，要求同源 fresh cold；公共五个 build profiles 中，除限定 Linux x86-64 selfhost 分支外，其他相应 producer 仍标 hosted。 | HIA source-build、release-install、release-selection 能承担各自明确的原生环节，但不等于公共项目构建、live worker migration 或全部平台交付。五个 profiles 是选择描述，不能把某一平台对象输出当设备运行／全平台自托管资格。[S1][S3][S7] |

上表中的 `false` 是合同边界，不应另计为若干次运行失败。反过来，组件存在也不能代替其当前源码上的接线与实际验收。

## b602基线提出的入口及后续验收

**交付“一条显式、可安装的 primitive-v8 workspace → x86-64 ELF 对象构建入口”，复用现有四段 native pipeline，先关闭这一条入口的宿主 payload 处理依赖。**

以现有 `compile_workspace(..., pipeline_manifest=...)` 为实现基础，原始输入限定为有界、不可变、闭合 inline workspace bytes；原 HIA workspace policy、完整 primitive admission、frontend 和 bounded semantic compiler 必须全部执行。保持现有默认入口、composite 支持和 MCP 权限合同。Python 可继续承担操作系统边界与构建证据，不能暗中回退为 payload 解析器、materializer 或语义 checker。[S6][S7]

b602 时的 `compile_pipeline` 使用 `Path.read_bytes()`、`subprocess.run(capture_output=True, timeout=20)` 和本地写入，部分界在完整取得字节后检查。后继R2已改为有界同FD读取、密封镜像、完整有界流、贯穿准备/执行/发布/最终关闭的同一20秒期限、原leader清理及独占发布回读；最终关闭失败会撤回本次产物。专项Source9验证这些拒绝、截止和保管控制，真实Native仍需自己的结果。[R2源码](https://github.com/TrillionniumFoundation/Hepta/blob/5be8e3072c78153abc8f4177ad27455a3e435e57/tools/compile_hia_core_workspace.py)、[Source9原件](audit/evidence/v38/pipeline-r2-source9-capsule.json)

这项修复仍有明确假设：宿主源码遍历、同UID并发、环境切换窗口及两文件发布的崩溃原子性不能从这些测试推出无条件保证。将该pipeline升为公开入口，还需独立manifest身份、从公开函数入口开始的期限、原来源绑定和发布前的对象接口检查；这些已在后继公开API/Agent实现。R56已有Source14、CI141 Agent Source8及7e741的CI142公开Native1实际结果；当前4e49／22394的CI148 MCP已取消，部分场景结果保留；安装迁移另验，专项或历史成功不覆盖取消。[CI148](audit/evidence/v38/r56-ci148-mcp-cancelled-root-review.json)

完整pipeline与旧公共selfhost使用不同manifest/镜像profile，必须分别保留各自上限与确切来源合同。R2只补其外围执行边界；公开接线不得改名套入旧选择器或放宽旧profile。新producer候选独立于五个build selector，source-export、安装和MCP范围也分别验收。

### 客观退出条件

1. **入口和域明确。** 一条固定 CLI／API 能接收该 raw workspace profile；非法版本、nominal/composite、非闭合导入、越界和不支持的 ABI 明确拒绝。普通 public verifier、旧入口和默认选择不变，不接受 caller receipt 或预验证字典替代实际 admission。
2. **完整当前来源闭合。** 使用当前 active compiler，而非历史 AFE 固定 f0；fresh cold、各 HIA component、packer、最终可执行镜像和实际生成对象来自同一完整 source authority。保存全部原文与 receipt，验证前后身份；SUPPORT 只能由原生成器更新。
3. **证明本入口实际不依赖宿主 payload 实现。** 正例必须真实经过 workspace policy → 完整 Core admission → frontend → native compiler；有针对性的控制让 Python payload decoder／materializer／renderer／semantic checker 一旦被调用就失败。它们不能被替身模拟成成功；组件拒绝、timeout、unknown、来源变化均不得 fallback 或发布成功。
4. **语义与 bytes 两端都验收。** 有代表性的合法输入与原路径比较完整输出／ABI／语义；真实无效类型、effects、资源边、结构和不支持输入仍被对应阶段拒绝。最终 ET_REL 的完整字节、符号和允许导入必须与请求及 receipt 绑定，篡改必须拒绝。有限用例成功仍不宣称全输入证明。
5. **保管和预算不退让。** 源码、镜像、manifest、输出均完整有界读取并前后核验；只执行核准的 sealed code，输出经原发布／回读流程。沿现有阶段和总期限，保留 cold 的 180 秒与两 worker 上限；不预热移出计时、不以重试或加预算换成功。对同一固定最终源码完成原受影响门后，才把该入口标成已交付。

该阶段完成后，能声称的是“此受限入口的 payload 编译链已由 HIA 承担，宿主仅保留声明的保管职责”。下一项才是 composite／nominal lowering 与更广 compiler 覆盖；Agent 持久化和多平台迁移另立验收。compact JSON 的性能收益仍需实际同源流程观察，不能据此次派生同步或静态省字节推算。

## 不可变来源

[S1]: https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/docs/HIA_SELFHOST_CORE_SUPPORT.json
[S2]: https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/hepta/hia_program.py
[S3]: https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/hepta/hia_core_api.py
[S4]: https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/hepta/hia_program_selfhost.py
[S5]: https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/tools/hia_compiler_resource_workspace_v2.py
[S6]: https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/tools/compile_hia_core_workspace.py
[S7]: https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/tools/build_hia_core_workspace_pipeline.py
[S8]: https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/hepta/hia_agent_worker.py
[R1]: https://github.com/TrillionniumFoundation/hepta-runtime/blob/adfc83befbde4598ca7b1fef492f8ac7b7470304/src/mcp/hia_provider.rs

上述b602职责表来自固定源码的只读审阅，三个既有adapter／pipeline正文逐size/SHA/Git接合全图；它不包含新执行。R53段落另引用本轮真实生成、Source与后继修复，不把这些结果转授基线全语言或运行授权。

## R55 剩余自托管边界（历史时点）

完整pipeline已是显式公开API并接入Agent，已经超过入口提案阶段。Source14、CI129 Source8与e8b Native1分别给出有限运行依据；当前CI138 Source8超时仍需修复成本。composite/nominal lowering、全current compiler覆盖、默认宿主退役、worker/SQLite与平台迁移仍未由这些结果证明。先关闭准确来源的公开链及MCP，再扩大语言域。[CI138](audit/evidence/v38/ci138-generation-source8-root-review.json)、[Native](audit/evidence/v38/ci131-e8b-native-root-review.json)

## R56：公开链已推进到哪里，仍怎样关闭全Core缺口

当前4e49已包含实际官方派生；CI141原八项Agent Source控制全部通过，重复来源检查修复没有缓存或放宽域。7e741的CI142 Native1已经真实从同源cold和原builder得到完整pipeline镜像，再经公开API生成对象、保存capture并核符号与收据。该结果验证了一条实际compiler/image→object路径，不只是存在一个函数或mock成功；但输出对象未执行，whole-Core、machine semantics及安装迁移都没有由它获资格。[CI141](audit/evidence/v38/r56-ci141-generation-source8-root-review.json)、[CI142](audit/evidence/v38/r56-ci142-7e741-native-peer-review.json)

当前MCP门进一步核同源的发现、上下文、候选、Core准入、对象构建、完整回读及重启重放。R56后续已取得CI148取消原件；已完成两份MCP摘要包含对象与重放检查，第三compiler-owned场景未完成，原cold180秒与两worker不变。[CI148](audit/evidence/v38/r56-ci148-mcp-cancelled-root-review.json)完整普通Source随后已在CI143实际通过17组1,059个唯一ID，包含原聚合808、公开Source9及Agent8；其完整选择器与前后来源均接合，专项Source8没有替代这次普通门。[CI143](audit/evidence/v38/r56-ci143-4e49-full-source-root-review.json)、[原门准入](audit/evidence/v38/r56-current-pair-admission.json)

| 剩余目标 | 最小实质交付 | 不应混淆的成功 |
|---|---|---|
| 当前公开产品调用贯通 | 取得4e49／85be真实MCP后继的完整终态，将服务器签发的引用、当前source/cold/manifest、实际对象和原receipt逐一接合 | 旧local service、旧Typed/Resource、固定f0或Source进程替身不是新profile结果 |
| 扩大语言覆盖 | 在HIA中实现并验证尚缺的composite/nominal lowering和当前compiler不支持域，保留lowering后的独立primitive准入 | 完整primitive admission不等于所有Core形式；current compiler与历史AFE fixture不互换 |
| 默认公共链与安装 | 对明确选择的入口保全source、镜像、期限、输出和调用资格，再单独证明安装worker实际加载它 | 显式source-export能力不自动切换原五profile，不使Python服务／SQLite／Runtime退役 |
| 编译正确性 | 将真实输入、映射、证书、对象和最终链接字节连接到适用的语义模型，显式列明可信基础 | 有限B1=B2=B3是字节固定点；C ABI八输入、固定x86 SMT或ARM对象存在都不是通用编译器证明 |

HIA作为独立语言，可以先完成明确输入域的编译器自托管，再逐步扩大域；宿主保管职责应公开保留，不能为了“全HIA”标签隐藏OS、文件、时钟和服务依赖。R56取得专项Source2／Source8及4e49完整Source的各自成功；完整Core、当前真实MCP及当前Native／Formal仍按各自来源和验收门推进。旧CI138超时、CI139 HOLD及其未知失败属性继续作为历史证据保留，不回填为后继成功。[当前状态与下一步](CURRENT.md)

## R57 已接通的有限闭环与当前全 Core 缺口

CI157 的 cold 原件中 B1=B2=B3，修改源码后 M1≠M2=M3；冷启动 11 项在 136.899542935 秒内通过，原 180 秒上限不变。语言 1,242 项为实际覆盖检查，不是任意语言程序的数学证明。两个 selfhost leaf／shared 方案的实际 VM、native、期望值与完整 RAX 在全部 256 个 u8 输入上一致。[完整原件复核](audit/evidence/v38/r57-ci157-real-mcp-root-review.json)

同一原件明确 whole_worker_native=false，生产未激活，compiler-source 完整 f0 执行未取得资格。complete-pipeline source 的对象编译通过，没有自动取得目标执行资格。CI158 的 70bc 树为 208 个 .hepta 文件、1,391 个 Python 文件，其中 257 个在 hepta package；此数量不表示完成百分比，但与“整套宿主已删去”的说法不相容。

最新定点源码审查发现，仓内已有 HIA composite constructor／types／functions／outer 内核；不能把缺口概括为“record lowering 尚不存在”。现有完整 pipeline 的 _frame_core 仍拒绝 structured 输入。具体工程目标是将这些多镜像 owner 的身份、调用和原 structured 输入明确绑定，再接回独立 primitive admission、原生 lowering、编码和对象生成。先实现非递归、无泛型、无资源字段的 scalar record 子域，保留 make／unpack／get 的字段顺序与类型负例；尚在作者阶段，不能记为新能力已经验收。

随后继续处理完整当前编译器输入、task／资源／借用、JSON 与协议、错误处理、对象／链接和 Worker；每一项替换均须由同源实际链路证明承担了原职责。固定点证明特定自举链可重复，不消除种子、规范、验证器和宿主可信基础。
