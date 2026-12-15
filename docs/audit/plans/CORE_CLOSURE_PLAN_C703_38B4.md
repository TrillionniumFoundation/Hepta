# HIA 整套 core 闭环计划

检查点 V20。当前实测状态优先；历史原门与原始失败保留。下面明确下一步依赖和结束条件，当前没有整套产品闭环声明。

## 当前实际结果

检查点 V20。用户时区为 America/New_York；原始执行记录保留自身 UTC 时间。已核主线为 Hepta 9821f0f6、Runtime 7a32775a。下面各项绑定不同的固定来源，不能合并为同一产品的完整资格。**整个 HIA 原生产品仍未闭环。**

| 工作 | 已取得的实际结果 | 当前阻塞与下一步 |
| --- | --- | --- |
| 当前1,913来源的普通入口 | 原27项、修正二进制源码清单绑定后的原28项，均实际通过且零跳过；完整来源和物理记录前后保持 | 五个当前供应输入仍为0/5合格，13个标准资产仍需新的完整cold/post产出，普通整入口继续开放 |
| 较大来源aa912的完整冷自举 | 原构造/导出通过；完整cold在内部原180秒限制失败，B0—B3、M1—M3存在 | 分析原始60个计划和记录，在原180+3秒、2 workers与全部覆盖条件下减少实际工作 |
| 第一版记录合并优化 | 47次原生构造和10次消费者/拒绝对照通过，完整原件已保留 | 8,192节点样本中driver 499.04→868.62 ms、归档器386.84→539.99 ms，发生性能回退；不升为默认合格方案 |
| 收窄后的记录合并 | 原生v3的47次构造、10次消费者/拒绝控制通过，完整原件已公开；同一runner的8,192节点样本中driver 248.560→233.973 ms、归档器200.459→182.505 ms，逻辑字节完全一致 | 物理字节1,165,633→1,027,392，块20,480→16,384，回引用4,590保持；这是单次组件配对，完整cold和稳定性能优势仍需实际验证 |
| 当前普通作者与新候选 | 正常authority的两种完整序列化兼容修复37a：原45项实际通过、零skip；与父PID修复组合的5b：原52项实际通过、零skip，完整原件公开 | root逐字读回结果及全部方法日志，1,913路径值和顺序不变；源码控制通过尚不构成组合原生或安装资格 |
| 当前发布清单 | 当前构建计划与发布列表48个名称一致；旧binder的51计数已由显式1913/48 profile分开处理。4路径变化经root全文审查，旧1884/1889入口保持 | 候选bab28原14项控制实际通过、零跳过；root全读12原件并核全11,249来源物理与字节保持，不执行canonical产品main，完整发布仍待验收 |
| 新原生准备与构造/导出 | 原61次preseed、11步prepare通过，仅正常生成3文件，冻结da664。唯一构造/导出也实际通过：7阶段、4,751节点、48产物、1,913来源/350,591,078字节；原生owner59.714975014秒 | root全读两个原ZIP的346和2,036成员，核全11,247源码字节/mode/Git及构造的1,948物理capture。唯一完整cold/post运行49550659308按原180+3秒和2 workers启动，结果待原件确认；普通整入口仍开放 |
| 安装后独立重建 | 原install、verify、128字节源码校验通过，安装后重建退出65保留；独立原PID事实门已实际观测child PID2、parent PID1，24字节原流经root解码核对；修复保留父死亡信号、竞态和自身PID约束 | PID事实支持源码问题判断，但没有追溯证明原退出65的具体阶段。额外安装fixture被平台安全审查在执行前中止，未重试；整套安装重建仍开放，继续正常产品构建链 |
| Runtime配对PR473 | 已合并main7a；合并后CI和audited实际通过。cold内部109.822秒/外部110.617秒，5,149冷检查、1,242语言检查、117 MCP检查通过；root全读4个原ZIP的5,970成员 | 仅配对58062c；whole_worker_native=false，未激活生产；当前1,913产品和新owner补丁须独立验收 |
| Runtime原owner恢复 | 只读源码、6文件真实格式化及正常REA映射完成；原29项检查/0skip通过，仅ledger更新，其余9,763源码物理/字节保持，固定来源85d462 | 唯一四模式Rust49536057541均实际成功，165/165/155/155共640次选定检查通过；筛选跳过数保留，原45分钟/单线程/零重试不变。完整原件由执行方读验，root独立复核继续；真实安装Worker恢复仍开放 |
| 形式化对应链 | 原7模型114定理范围保持；命名SSA一般翻译18+8定理、两个实际导出各28项绑定、正式profile11项控制实际通过，37原件/32公开blob经root全读 | 模型桥第三轮89定理已通过并经root独立核验，首两轮失败保留。解析/导出/ISA/ABI/装载与完整并发精化继续开放 |
| ARM / 手机 | 原Linux hosted AArch6434场景/354调用通过，历史Android868调用和22条RX观察保留。37路径静态审查明确既有工具、安装profile与产物范围 | 尚无自动LAN到手机原生Worker整链。c703/5fa与默认ecba目录不能混配；ARM object、Typed executable和实际目标执行分别验收 |

第一版记录优化的上述时延是有限单次配对，支持“该样本发生回退”，不是统计稳定的通用性能结论。其逻辑字节保持相同，块数20,480→12,288，但物理字节1,165,633→1,196,873、回引用4,590→1,270；这说明只优化块数这一指标可能反而增加总体成本。该优化是本次工程分析提出，没有NDU自动选择的记录。

当前可复核来源：[27/28项及供应输入](https://github.com/TrillionniumFoundation/Hepta/tree/4208fd1eb11363f771abbb631c14f4d90ee14de2/docs/audit/evidence/current1913-source-27-28-and-supplier-map-38b4)、[原生记录优化原件](https://github.com/TrillionniumFoundation/Hepta/tree/b95c60c518c5d21294d9888577554aee29e420ff/docs/audit/evidence/native-cold-small-record-coalescing-38b4)、[安装后真实失败原件](https://github.com/TrillionniumFoundation/Hepta/tree/d035a6622cca5a3747721b37d93e9ebfe5a66256/docs/audit/evidence/core03-installed-native-inputs-actions-38b4-v3/original)、[Runtime audited原件](https://github.com/TrillionniumFoundation/Hepta/tree/fc50dfd28943e43f0dba961e0169b2f3224e01b9/docs/audit/evidence/runtime-pair-58062c-pr473-38b4/audited)。

原始运行：[安装重建失败](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49507872047)、[窄优化原生门](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49509401850)、[32项源门](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49510551679)、[Runtime audited成功](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49495039081)、[两组Rust](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49495038761)、[PR473](https://github.com/TrillionniumFoundation/hepta-runtime/pull/473)。

收窄版的两条单次成本之和，在上述8,192节点样本中减少约7.25%；161节点边界样本同样通过。payload与word记录的物理成本和回引用完全保持，改动集中在短参数记录。该结果来自实际原生消费者和完整原件核对，不是全程序基准，也没有NDU自动选择该优化的因果记录。

新增固定来源：[窄优化v3原件](https://github.com/TrillionniumFoundation/Hepta/tree/94967acbec8e928eed4c39b09c8f0a4ae4b8dc06/docs/audit/evidence/native-cold-small-record-coalescing-38b4/component-v3)、[32项原件](https://github.com/TrillionniumFoundation/Hepta/tree/e46ed431a65257c815eb0406a4021a3883221557/docs/audit/evidence/current1913-short-arguments-source32-originals-38b4/v1)、[authority修复](https://github.com/TrillionniumFoundation/Hepta/commit/37a199ad68948ed996592e737a69dcf61f225937)、[父PID修复及正常作者原件](https://github.com/TrillionniumFoundation/Hepta/tree/e1b1495d9ba451bd5ad06f682494af96b189b3e5/docs/audit/evidence/release-entry-visible-parent-38b4/source-v1)、[Runtime原CI与合并原件](https://github.com/TrillionniumFoundation/Hepta/tree/173ad974a17a8036650253abe6e8da1d62160aac/docs/audit/evidence/runtime-pair-58062c-pr473-38b4/rust-and-merge)。

当前机器记录在[PROGRESS.json](../evidence/root-composition-review-38b4-v20/PROGRESS.json)。V19及之前的失败、完整字节和较窄资格保留在历史提交；新的PASS只关闭其实际对应条件。

本检查点新增原件：[45项源码控制](https://github.com/TrillionniumFoundation/Hepta/tree/b372c731fe1fcd7160d132c64d9d9a380f8852a5/docs/audit/evidence/current1913-authority-serialization-source45-originals-38b4/v1/)、[52项组合源码控制](https://github.com/TrillionniumFoundation/Hepta/tree/4dda661203faecffb27911e9336d824ef5e682d3/docs/audit/evidence/current1913-authority-entry-source52-originals-38b4/v1/)、[原隔离PID事实](https://github.com/TrillionniumFoundation/Hepta/tree/e524d1ba1a7f74adcaaf4fe673c94f889490803b/docs/audit/evidence/release-entry-visible-parent-38b4/pid-facts-v1/)、[Runtime只读恢复源码](https://github.com/TrillionniumFoundation/hepta-runtime/commit/17957fc4063b2755449f5ae236a8949521d19cda)、[形式化对应链审查](https://github.com/TrillionniumFoundation/Hepta/tree/0a44b3d67249f6ebda1b335e9bb53ea163e5ab9f/docs/audit/evidence/formal-chain-readonly-38b4/v1/)。正常准备的[唯一运行](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49527365936)已取得完整原始PASS。


本次完整原件：[61/11普通准备](https://github.com/TrillionniumFoundation/Hepta/tree/922f6b9eb2b6a8d57a7897d06e06f7f081d0226e/docs/audit/evidence/current1913-fresh-preseed-normal-actions-38b4/v1/)、[实际生成来源da664](https://github.com/TrillionniumFoundation/Hepta/commit/da664843dc2673e731a3d3cc0086ca8d3741c4e8)、[构造/导出原运行](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49538392332)、[root原件核验](../evidence/root-composition-review-38b4-v20/ROOT_CONSTRUCT_ORIGINALS.json)、[1913/48候选](https://github.com/TrillionniumFoundation/Hepta/commit/bab28aedddc95de6a0154c9b77734ba2591d23e2)、[Runtime合并后原件](https://github.com/TrillionniumFoundation/hepta-runtime/tree/9648897db6cc13eea60068591b91e5683f70a9f9/docs/audit/evidence/runtime-postmerge-7a32775-originals-38b4/v1/)、[正常REA映射](https://github.com/TrillionniumFoundation/hepta-runtime/tree/8475f10bdf7a494599f0eb2112f078b59e2b5d8c/docs/audit/evidence/runtime-original-lease-observation-38b4/normalization-v1/)、[正式数学profile](https://github.com/TrillionniumFoundation/Hepta/tree/de93c206acbcd28dff9c80f6d3d367a9f97e5f0e/docs/audit/evidence/selected-core-named-ssa-38b4/formal-profile-v1/)。

临时环境更换后，已从固定Git恢复审计和源码，核对原运行身份后继续；没有重跑已完成的产品门。**九项完整core退出条件保持原文，当前仍全部OPEN；组件条件按各自精确来源记录。**

## 接下来执行的闭环路径

当前1,913来源需要自己的完整输入和产物。历史退出条件中的1,884等数量属于当时冻结来源，当前不能用较小清单代替；仍保留原有预算、覆盖与生命周期约束。

## CORE-01 · 完成 ordinary native prepare 的真实整入口

**下一步：** 原61次preseed和11步prepare已通过，正常生成da664；构造/导出通过并完成root全原件回读。继续1913/48发布profile、同源cold/post，以及5个当前供应输入、13资产和原1830秒整入口。

**退出条件：**

- 原1830秒总预算内完整入口正常终态，当前实际来源/物理capture与所有中间及终态产物逐项绑定。
- 若正常作者需要生成文件，先生成并冻结新的精确来源，再取得其自己的后续资格；旧timeout保留。
- 不以增加预算、将当前物理bytes替换成历史buffer、序列化一个成功selection record来关闭。

## CORE-02 · 取得最终同源 native-only cold 与 post-bootstrap 整链

**下一步：** 保留窄v3组件结果和宽v2性能回退。da664构造/导出已通过；执行原180+3秒、2 workers完整cold、实际修改源码固定点和同源post，全部覆盖条件保持。

**退出条件：**

- 全1884 cold input实际bytes与契约匹配；同来源B1==B2==B3，M1!=M2、M2==M3、M3!=B3。
- 原180秒+3秒cleanup；19 families两编译器、B0前独立reference、无继承target镜像、无ancestor身份、lossless archive及owner清理全部原门满足。
- post-bootstrap收据绑定本次cold、当前来源与qualification/base/B3.flat，不借ce6、7e或其他head资格。

## CORE-03 · ordinary install → 已安装自身重建 → 完整包回读

**下一步：** 原安装自身重建退出65保留；实际PID2/PPID1与父PID修复已核。被自动安全审查中止的额外fixture不重试；沿正常产品路径完成安装、校验、自身重建与完整包回读。

**退出条件：**

- omitted及explicit-false两public调用均实际构建native，不调用reference builder；每次原7 CLI case与成员完整性检查通过。
- 安装RECORD、source attestation、完整collection各volume/member及实际ELF全部绑定；无额外或缺失成员、cwd/其他checkout/宿主payload回退。
- 安装后重建通过原1800秒门并对完整产物/收据回读，生产者、cold和当前来源均明确；保留development/portable分支原行为。

## CORE-04 · 安装后的普通 CLI、Worker 与实际 Runtime/MCP 接口整合

**下一步：** Runtime PR473和main7a合并后CI/audited通过，1143来源、5149冷检查、1242语言检查和117 MCP检查只对应58062c。当前1913产品须取得自身CLI、Worker、MCP及精确目录配对。

**退出条件：**

- 完整catalog/input schema、installation/worker/backend、来源和实际执行image身份逐项一致；宣称default的调用不能依赖隐含selector。
- 原38 full-cost callers零skip/xfail/遗漏；完整Worker/Runtime原接口边界和真实Store/restart/lease/rollback链通过。
- mutation owner、原deadline/cost/UNKNOWN fencing及administrator whole-bundle precedence不变；每个结果保留实际调用者原件。

## CORE-05 · 把已有release选择器接成可恢复的实际Worker迁移链

**下一步：** 只读原owner观察、真实格式化和原REA映射29项已通过；唯一四模式Rust49536057541已实际验证85d462，选定640次检查全部通过。保留原owner、UNKNOWN和observe_original，再完成实际持久恢复。

**退出条件：**

- 隔离安装中正常activate/rollback及每个真实中断/丢收据后status/restart均指向同一原请求与准确sequence，拒绝旧前提。
- 旧lease只完成其已绑定generation，新请求选择新版本；未知效果保持fenced且不能以新request key重放。
- 恢复链实际执行并保留原件后才能声明该链完成；源码检查或写字段不能代表生产已激活。

## CORE-06 · 完成持久retirement及已安装release回收，而非仅进程内计数

**下一步：** 完成已安装Worker持久退役和资源回收，跨中断、重启与租约存续核验精确身份；原Rust组件结果不能替代这条产品路径。

**退出条件：**

- 最终lease关闭之前旧release不能回收；成功发布不被旧cleanup失败逆转；所有pending/未知均持续占原容量。
- 真实close/重用/缺失/替换/重启/cleanup失败控制保留，只有已认证持有身份允许删除；完整owned release/identity完成和目录实际absent分别观察。
- 在outer临时目录清理之前取终态；普通默认与目标平台门通过后才考虑退休原_reference_arm/_reference_decision，独立oracle仍保留。

## CORE-07 · 明确并闭合作者工具及构建治理自身的HIA作者边界

**下一步：** 保留Q2有限18次原生调用结果；完成普通注册及HIA作者驱动的真实语义修改、自身再生、再构建，明确尚未移交的Python作者和构建治理。

**退出条件：**

- 用一次明确的真实语义修改驱动自身compiler/packer/recipe/authority再生，产物必须由HIA作者实际执行生成，而不是重放冻结字节或把Python producer重命名。
- 新作者源码自行编译并完成自己的修改固定点和同源构建/安装链；生成资源和原件逐字节绑定。
- 保留stage0/OS/ABI等TCB和域限制；只有实际移交的职责可改hosted声明，不要求无关开发工具全部改写才承认语言独立。

## CORE-08 · 核实并补齐通用 Core、模块入口与后端交付缺口

**下一步：** 保留7模型114定理及固定x+y门；一般命名SSA、两个实际导出绑定和11项profile控制已通过。模型桥89定理第三轮通过且首两轮失败保留；继续完整Core/模块/后端及解析、导出、ISA、ABI、装载对应。

**退出条件：**

- 每片有公开封闭profile、正向实际产物、所有原拒绝/ABI/借用/生命周期控制和最终bytes验证，旧profile行为不变。
- 覆盖目标声明的完整语言/Core表面后才能收窄whole-language false；单纯放大128/1536/8192常量或只复制hosted实现不闭合。
- whole compiler correctness/sandbox/all-input safety仍按各自明确证明域处理，不能由有限回放或自举固定点自动推出。

## CORE-09 · 为确定的目标矩阵提供真实可交付宿主与消费者

**下一步：** 保留有限ARM及历史Android868/RX结果；逐声明OS/ISA/ABI完成同源安装、业务、升级、回滚。37路径静态审查没有提供自动LAN到手机原生Worker整链；既有能力字段的只读指南已准备。

**退出条件：**

- 每个声称支持的目标都有本次源→目标对象/可执行包→真实载入bytes→原ABI/语义/持久化/清理的独立回执。
- 手机OS的签名、可执行内存、后台生命周期与网络权限按实际支持边界验收；若纳入iOS等额外目标，所需环境须另行提供，不能用Android代替。
- 同一源程序经不同ISA后端生成对应产物；不宣称一份机器码兼容所有设备，未列入矩阵的设备不算已闭合。

## 资格范围

source-only、有限原生组件、完整cold、post、普通发布、安装重建、Worker生命周期和真实平台交付分别验收。一个组件的PASS不能替代后续实际执行；模型健全性和NDU净收益也各自保留明确边界。
