# HIA 整套 core 闭环计划

检查点 V18。当前实测状态优先；历史原门与原始失败保留。下面明确下一步依赖和结束条件，当前没有整套产品闭环声明。

## 当前实际结果

检查点 V18。用户时区为 America/New_York；原始执行记录保留自身 UTC 时间。已核主线为 Hepta 9821f0f6、Runtime 7a32775a。下面各项绑定不同的固定来源，不能合并为同一产品的完整资格。**整个 HIA 原生产品仍未闭环。**

| 工作 | 已取得的实际结果 | 当前阻塞与下一步 |
| --- | --- | --- |
| 当前1,913来源的普通入口 | 原27项、修正二进制源码清单绑定后的原28项，均实际通过且零跳过；完整来源和物理记录前后保持 | 五个当前供应输入仍为0/5合格，13个标准资产仍需新的完整cold/post产出，普通整入口继续开放 |
| 较大来源aa912的完整冷自举 | 原构造/导出通过；完整cold在内部原180秒限制失败，B0—B3、M1—M3存在 | 分析原始60个计划和记录，在原180+3秒、2 workers与全部覆盖条件下减少实际工作 |
| 第一版记录合并优化 | 47次原生构造和10次消费者/拒绝对照通过，完整原件已保留 | 8,192节点样本中driver 499.04→868.62 ms、归档器386.84→539.99 ms，发生性能回退；不升为默认合格方案 |
| 收窄后的记录合并 | 原生v3的47次构造、10次消费者/拒绝控制通过，完整原件已公开；同一runner的8,192节点样本中driver 248.560→233.973 ms、归档器200.459→182.505 ms，逻辑字节完全一致 | 物理字节1,165,633→1,027,392，块20,480→16,384，回引用4,590保持；这是单次组件配对，完整cold和稳定性能优势仍需实际验证 |
| 当前普通作者与新候选 | 866来源的32项/零skip源门原件已完整核对；正常作者生成的authority确实只改变顶层字段顺序，1,913路径值和顺序保持 | 下游current-NDU selector只认旧完整字节，静态审查发现新合法输出必被拒绝；最窄修复37a199ad仅增加第二个已知完整pin，保留原writer、parser和物理检查；新45项原门49518151292排队，尚无测试结果 |
| 新原生准备 | 七个原始启动工具和原根清单已由root完整解包、CRC/SHA/Git核对，未用衍生工具替换；preseed→原11步prepare的实际输入关系继续复核 | 固定authority和安装入口修复的组合来源后，用原根实际执行61次preseed及11步prepare；当前未执行新门，旧native contract仍不匹配新来源 |
| 安装后独立重建 | 原install、verify和128字节源码校验通过，已安装重建实际退出65。9e430b候选仅把父PID下界2改为1；正常作者完整再生3产物匹配，新7项源码控制通过，packer/binder和全部其他政策字节保持 | 唯一隔离PID事实门49515441001排队，尚未实际观测PPID；新候选没有原生/安装资格。保持PDEATHSIG、父PID竞态、自身PID≥2、隔离及原1800秒门，取得事实后验证真实入口和安装重建 |
| Runtime配对PR473 | 原audited和两组Rust/全部10 checks成功后已合并main 7a32775a；合并树与实测树d034相同。每组Rust 2,841+2,796项通过，原46/34 skips保留；release取消/恢复和背压门均通过 | 58062c配对资格仍不授予较大1,913产品。root另完整核对5个原release ZIP的70成员；继续实际安装Worker的选择、重启、lease恢复和退役；postmerge新作业须等待自身结果 |
| ARM / 手机 | 原Linux hosted AArch64有限原生门34场景/354正向调用通过；历史Android868调用及22条实际RX映射观察保留 | 有限函数、宿主系统观测或LAN工具可用，不等于同源完整平台产品。Mac当前只读系统事实已取得，不转作新HIA执行资格 |

第一版记录优化的上述时延是有限单次配对，支持“该样本发生回退”，不是统计稳定的通用性能结论。其逻辑字节保持相同，块数20,480→12,288，但物理字节1,165,633→1,196,873、回引用4,590→1,270；这说明只优化块数这一指标可能反而增加总体成本。该优化是本次工程分析提出，没有NDU自动选择的记录。

当前可复核来源：[27/28项及供应输入](https://github.com/TrillionniumFoundation/Hepta/tree/4208fd1eb11363f771abbb631c14f4d90ee14de2/docs/audit/evidence/current1913-source-27-28-and-supplier-map-38b4)、[原生记录优化原件](https://github.com/TrillionniumFoundation/Hepta/tree/b95c60c518c5d21294d9888577554aee29e420ff/docs/audit/evidence/native-cold-small-record-coalescing-38b4)、[安装后真实失败原件](https://github.com/TrillionniumFoundation/Hepta/tree/d035a6622cca5a3747721b37d93e9ebfe5a66256/docs/audit/evidence/core03-installed-native-inputs-actions-38b4-v3/original)、[Runtime audited原件](https://github.com/TrillionniumFoundation/Hepta/tree/fc50dfd28943e43f0dba961e0169b2f3224e01b9/docs/audit/evidence/runtime-pair-58062c-pr473-38b4/audited)。

原始运行：[安装重建失败](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49507872047)、[窄优化原生门](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49509401850)、[32项源门](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49510551679)、[Runtime audited成功](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49495039081)、[两组Rust](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49495038761)、[PR473](https://github.com/TrillionniumFoundation/hepta-runtime/pull/473)。

收窄版的两条单次成本之和，在上述8,192节点样本中减少约7.25%；161节点边界样本同样通过。payload与word记录的物理成本和回引用完全保持，改动集中在短参数记录。该结果来自实际原生消费者和完整原件核对，不是全程序基准，也没有NDU自动选择该优化的因果记录。

新增固定来源：[窄优化v3原件](https://github.com/TrillionniumFoundation/Hepta/tree/94967acbec8e928eed4c39b09c8f0a4ae4b8dc06/docs/audit/evidence/native-cold-small-record-coalescing-38b4/component-v3)、[32项原件](https://github.com/TrillionniumFoundation/Hepta/tree/e46ed431a65257c815eb0406a4021a3883221557/docs/audit/evidence/current1913-short-arguments-source32-originals-38b4/v1)、[authority修复](https://github.com/TrillionniumFoundation/Hepta/commit/37a199ad68948ed996592e737a69dcf61f225937)、[父PID修复及正常作者原件](https://github.com/TrillionniumFoundation/Hepta/tree/e1b1495d9ba451bd5ad06f682494af96b189b3e5/docs/audit/evidence/release-entry-visible-parent-38b4/source-v1)、[Runtime原CI与合并原件](https://github.com/TrillionniumFoundation/Hepta/tree/173ad974a17a8036650253abe6e8da1d62160aac/docs/audit/evidence/runtime-pair-58062c-pr473-38b4/rust-and-merge)。

当前机器记录在[PROGRESS.json](../evidence/root-composition-review-38b4-v18/PROGRESS.json)。V17及之前的失败、完整字节和较窄资格保留在历史提交；新的PASS只关闭其实际对应条件。

## 接下来执行的闭环路径

当前1,913来源需要自己的完整输入和产物。历史退出条件中的1,884等数量属于当时冻结来源，当前不能用较小清单代替；仍保留原有预算、覆盖与生命周期约束。

## CORE-01 · 完成 ordinary native prepare 的真实整入口

**下一步：** 取得authority新45项和实际PID事实，固定必要控制通过的组合来源；用原7根执行61次preseed及原11步prepare，冻结真实生成来源，再取得5个当前供应输入、13资产和普通入口资格。

**退出条件：**

- 原1830秒总预算内完整入口正常终态，当前实际来源/物理capture与所有中间及终态产物逐项绑定。
- 若正常作者需要生成文件，先生成并冻结新的精确来源，再取得其自己的后续资格；旧timeout保留。
- 不以增加预算、将当前物理bytes替换成历史buffer、序列化一个成功selection record来关闭。

## CORE-02 · 取得最终同源 native-only cold 与 post-bootstrap 整链

**下一步：** 窄优化47次构造、10项消费者控制及完整原件已核；保留两版实际成本，取得当前来源construct/export、原180+3秒及2 workers全cold与post，不借用580的较小来源资格。

**退出条件：**

- 全1884 cold input实际bytes与契约匹配；同来源B1==B2==B3，M1!=M2、M2==M3、M3!=B3。
- 原180秒+3秒cleanup；19 families两编译器、B0前独立reference、无继承target镜像、无ancestor身份、lossless archive及owner清理全部原门满足。
- post-bootstrap收据绑定本次cold、当前来源与qualification/base/B3.flat，不借ce6、7e或其他head资格。

## CORE-03 · ordinary install → 已安装自身重建 → 完整包回读

**下一步：** 原install、verify和源码导出已成功，实际重建退出65。父PID候选正常作者及7项源码控制通过；观测原隔离PPID事实后，保留PDEATHSIG、竞态、自身PID约束、隔离和原时限，完成新来源实际原生入口及安装后重建。

**退出条件：**

- omitted及explicit-false两public调用均实际构建native，不调用reference builder；每次原7 CLI case与成员完整性检查通过。
- 安装RECORD、source attestation、完整collection各volume/member及实际ELF全部绑定；无额外或缺失成员、cwd/其他checkout/宿主payload回退。
- 安装后重建通过原1800秒门并对完整产物/收据回读，生产者、cold和当前来源均明确；保留development/portable分支原行为。

## CORE-04 · 安装后的普通 CLI、Worker 与实际 Runtime/MCP 接口整合

**下一步：** PR473原audited及两组Rust完整原门已通过，已将实测树合入main 7a32775a；当前1,913产品的默认CLI、Worker与MCP仍需独立验收。

**退出条件：**

- 完整catalog/input schema、installation/worker/backend、来源和实际执行image身份逐项一致；宣称default的调用不能依赖隐含selector。
- 原38 full-cost callers零skip/xfail/遗漏；完整Worker/Runtime原接口边界和真实Store/restart/lease/rollback链通过。
- mutation owner、原deadline/cost/UNKNOWN fencing及administrator whole-bundle precedence不变；每个结果保留实际调用者原件。

## CORE-05 · 把已有release选择器接成可恢复的实际Worker迁移链

**下一步：** 先连接现成native helper的只读observe以取得原BOUND lease/sequence事实，缺失JobRecord继续UNKNOWN/HOLD；再完成真实已安装Worker的持久选择、重启、激活及回滚。

**退出条件：**

- 隔离安装中正常activate/rollback及每个真实中断/丢收据后status/restart均指向同一原请求与准确sequence，拒绝旧前提。
- 旧lease只完成其已绑定generation，新请求选择新版本；未知效果保持fenced且不能以新request key重放。
- 恢复链实际执行并保留原件后才能声明该链完成；源码检查或写字段不能代表生产已激活。

## CORE-06 · 完成持久retirement及已安装release回收，而非仅进程内计数

**下一步：** 按真实资源身份完成已安装Worker的持久退役与回收及中断/重启控制，不能用先前有限Rust组件门代替。

**退出条件：**

- 最终lease关闭之前旧release不能回收；成功发布不被旧cleanup失败逆转；所有pending/未知均持续占原容量。
- 真实close/重用/缺失/替换/重启/cleanup失败控制保留，只有已认证持有身份允许删除；完整owned release/identity完成和目录实际absent分别观察。
- 在outer临时目录清理之前取终态；普通默认与目标平台门通过后才考虑退休原_reference_arm/_reference_decision，独立oracle仍保留。

## CORE-07 · 明确并闭合作者工具及构建治理自身的HIA作者边界

**下一步：** 有限Q2的18次调用已通过；继续实际普通注册与HIA作者/构建治理的自身语义修改，正常Python作者仍如实标作宿主职责。

**退出条件：**

- 用一次明确的真实语义修改驱动自身compiler/packer/recipe/authority再生，产物必须由HIA作者实际执行生成，而不是重放冻结字节或把Python producer重命名。
- 新作者源码自行编译并完成自己的修改固定点和同源构建/安装链；生成资源和原件逐字节绑定。
- 保留stage0/OS/ABI等TCB和域限制；只有实际移交的职责可改hosted声明，不要求无关开发工具全部改写才承认语言独立。

## CORE-08 · 核实并补齐通用 Core、模块入口与后端交付缺口

**下一步：** 保持真实普通作者、两种固定authority序列化及原物理capture边界，用组合来源真实产物覆盖所声明Core、模块和后端，保留原拒绝、ABI与资源控制。

**退出条件：**

- 每片有公开封闭profile、正向实际产物、所有原拒绝/ABI/借用/生命周期控制和最终bytes验证，旧profile行为不变。
- 覆盖目标声明的完整语言/Core表面后才能收窄whole-language false；单纯放大128/1536/8192常量或只复制hosted实现不闭合。
- whole compiler correctness/sandbox/all-input safety仍按各自明确证明域处理，不能由有限回放或自举固定点自动推出。

## CORE-09 · 为确定的目标矩阵提供真实可交付宿主与消费者

**下一步：** 保留有限hosted ARM和Android868/RX记录；逐个OS/ISA/ABI完成同源安装、业务、升级和回滚，当前LAN系统事实不授予新的HIA平台资格。

**退出条件：**

- 每个声称支持的目标都有本次源→目标对象/可执行包→真实载入bytes→原ABI/语义/持久化/清理的独立回执。
- 手机OS的签名、可执行内存、后台生命周期与网络权限按实际支持边界验收；若纳入iOS等额外目标，所需环境须另行提供，不能用Android代替。
- 同一源程序经不同ISA后端生成对应产物；不宣称一份机器码兼容所有设备，未列入矩阵的设备不算已闭合。

## 资格范围

source-only、有限原生组件、完整cold、post、普通发布、安装重建、Worker生命周期和真实平台交付分别验收。一个组件的PASS不能替代后续实际执行；模型健全性和NDU净收益也各自保留明确边界。
