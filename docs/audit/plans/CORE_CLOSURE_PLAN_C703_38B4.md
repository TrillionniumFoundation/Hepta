# HIA 整套 core 闭环计划

检查点 V17。当前实测状态优先；历史原门与原始失败保留。下面明确下一步依赖和结束条件，当前没有整套产品闭环声明。

## 当前实际结果

检查点 V17。用户时区为 America/New_York；原始执行记录保留自身 UTC 时间。已核主线为 Hepta 9821f0f6、Runtime 7616e33b。下面各项绑定不同的固定来源，不能合并为同一产品的完整资格。**整个 HIA 原生产品仍未闭环。**

| 工作 | 已取得的实际结果 | 当前阻塞与下一步 |
| --- | --- | --- |
| 当前1,913来源的普通入口 | 原27项、修正二进制源码清单绑定后的原28项，均实际通过且零跳过；完整来源和物理记录前后保持 | 五个当前供应输入仍为0/5合格，13个标准资产仍需新的完整cold/post产出，普通整入口继续开放 |
| 较大来源aa912的完整冷自举 | 原构造/导出通过；完整cold在内部原180秒限制失败，B0—B3、M1—M3存在 | 分析原始60个计划和记录，在原180+3秒、2 workers与全部覆盖条件下减少实际工作 |
| 第一版记录合并优化 | 47次原生构造和10次消费者/拒绝对照通过，完整原件已保留 | 8,192节点样本中driver 499.04→868.62 ms、归档器386.84→539.99 ms，发生性能回退；不升为默认合格方案 |
| 收窄后的记录合并 | 仅合并无payload、参数体1—32字节的记录。完整逆变换、72个未改函数、5,676个有限模型案例及原60计划统计已核；479,890节点中236,782符合条件 | 唯一原生v3 CI 49509401850已成功；完整原件和同一runner旧/新成本正在核对，尚不宣布完整cold或稳定性能收益 |
| 当前普通作者与新候选 | 正常driver/packer作者及authority作者实际返回0，形成866adb29、11,246文件的新候选；authority的1,913路径值和顺序不变，仅正常作者调整JSON顶层字段顺序 | 外层观察器原本误要求authority字节不变，原FAIL和事后完整核对均保留。原/tmp重置导致169,529字节stdout及两份物理快照丢失，未补造；新32项源门49510551679原CI已成功，完整原件回读进行中 |
| 新原生准备 | 七个原始启动工具和原根清单均已找回；fresh preseed→11步正常准备的完整观察器已审阅 | 绑定实际32项结果和所选原生优化后执行，随后冻结真实生成来源。当前还未执行新preseed/prepare，不沿用旧native contract |
| 安装后独立重建 | Ubuntu22.04原隔离前提通过；真实install、verify、128字节原生源码校验均通过，完整1,889源码、6controls和373包成员已核 | **已安装hia-release-build实际退出65，stdout/stderr均空**。初步候选是对父PID≥2的要求与namespace PID1监督者不兼容；原记录未采到子进程内PPID，须独立观测后定位修复 |
| Runtime配对PR473 | 58062c/53eb配对的原audited门成功：cold105.653秒、11外层/38阶段/5,149内层，语言1,242，实际MCP/SSH117；完整原件读取完成 | 原两组Rust仍执行；all-features已成功，no-default继续原单线程/零retry门。通过完整原配对后才合并 |
| ARM / 手机 | 原Linux hosted AArch64有限原生门34场景/354正向调用通过；历史Android868调用及22条实际RX映射观察保留 | 有限函数、宿主系统观测或LAN工具可用，不等于同源完整平台产品。Mac当前只读系统事实已取得，不转作新HIA执行资格 |

第一版记录优化的上述时延是有限单次配对，支持“该样本发生回退”，不是统计稳定的通用性能结论。其逻辑字节保持相同，块数20,480→12,288，但物理字节1,165,633→1,196,873、回引用4,590→1,270；这说明只优化块数这一指标可能反而增加总体成本。该优化是本次工程分析提出，没有NDU自动选择的记录。

当前可复核来源：[27/28项及供应输入](https://github.com/TrillionniumFoundation/Hepta/tree/4208fd1eb11363f771abbb631c14f4d90ee14de2/docs/audit/evidence/current1913-source-27-28-and-supplier-map-38b4)、[原生记录优化原件](https://github.com/TrillionniumFoundation/Hepta/tree/b95c60c518c5d21294d9888577554aee29e420ff/docs/audit/evidence/native-cold-small-record-coalescing-38b4)、[安装后真实失败原件](https://github.com/TrillionniumFoundation/Hepta/tree/d035a6622cca5a3747721b37d93e9ebfe5a66256/docs/audit/evidence/core03-installed-native-inputs-actions-38b4-v3/original)、[Runtime audited原件](https://github.com/TrillionniumFoundation/Hepta/tree/fc50dfd28943e43f0dba961e0169b2f3224e01b9/docs/audit/evidence/runtime-pair-58062c-pr473-38b4/audited)。

原始运行：[安装重建失败](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49507872047)、[窄优化原生门](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49509401850)、[32项源门](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49510551679)、[Runtime audited成功](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49495039081)、[两组Rust](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49495038761)、[PR473](https://github.com/TrillionniumFoundation/hepta-runtime/pull/473)。

当前机器记录在[PROGRESS.json](../evidence/root-composition-review-38b4-v17/PROGRESS.json)。V16及之前的失败、完整字节和较窄资格保留在历史提交；新的PASS只关闭其实际对应条件。

## 接下来执行的闭环路径

当前1,913来源需要自己的完整输入和产物。历史退出条件中的1,884等数量属于当时冻结来源，当前不能用较小清单代替；仍保留原有预算、覆盖与生命周期约束。

## CORE-01 · 完成 ordinary native prepare 的真实整入口

**下一步：** 用当前32项与原生v3的实际结果选定来源，以原7根完成新preseed及原11步准备；冻结生成来源，取得自己的5个供应输入和13资产，再执行原1,830+3秒普通入口。

**退出条件：**

- 原1830秒总预算内完整入口正常终态，当前实际来源/物理capture与所有中间及终态产物逐项绑定。
- 若正常作者需要生成文件，先生成并冻结新的精确来源，再取得其自己的后续资格；旧timeout保留。
- 不以增加预算、将当前物理bytes替换成历史buffer、序列化一个成功selection record来关闭。

## CORE-02 · 取得最终同源 native-only cold 与 post-bootstrap 整链

**下一步：** 保留宽优化的回退结果，完成窄优化同机原对照；再取得当前来源construct/export、原180+3秒及2 workers全cold与post，不借用580的较小来源资格。

**退出条件：**

- 全1884 cold input实际bytes与契约匹配；同来源B1==B2==B3，M1!=M2、M2==M3、M3!=B3。
- 原180秒+3秒cleanup；19 families两编译器、B0前独立reference、无继承target镜像、无ancestor身份、lossless archive及owner清理全部原门满足。
- post-bootstrap收据绑定本次cold、当前来源与qualification/base/B3.flat，不借ce6、7e或其他head资格。

## CORE-03 · ordinary install → 已安装自身重建 → 完整包回读

**下一步：** 原install、verify和源码导出已成功，实际重建退出65。观测同隔离条件中的PPID；仅修复已经证实的原因，保留PDEATHSIG、竞态检查、隔离和原时限，完成新来源实际安装后重建。

**退出条件：**

- omitted及explicit-false两public调用均实际构建native，不调用reference builder；每次原7 CLI case与成员完整性检查通过。
- 安装RECORD、source attestation、完整collection各volume/member及实际ELF全部绑定；无额外或缺失成员、cwd/其他checkout/宿主payload回退。
- 安装后重建通过原1800秒门并对完整产物/收据回读，生产者、cold和当前来源均明确；保留development/portable分支原行为。

## CORE-04 · 安装后的普通 CLI、Worker 与实际 Runtime/MCP 接口整合

**下一步：** PR473原audited已通过，等待原两组Rust完整终态后合并精确配对；当前1,913产品的默认CLI、Worker与MCP仍需独立验收。

**退出条件：**

- 完整catalog/input schema、installation/worker/backend、来源和实际执行image身份逐项一致；宣称default的调用不能依赖隐含selector。
- 原38 full-cost callers零skip/xfail/遗漏；完整Worker/Runtime原接口边界和真实Store/restart/lease/rollback链通过。
- mutation owner、原deadline/cost/UNKNOWN fencing及administrator whole-bundle precedence不变；每个结果保留实际调用者原件。

## CORE-05 · 把已有release选择器接成可恢复的实际Worker迁移链

**下一步：** 把持久选择、lease、owner、deadline和UNKNOWN处理接到真实已安装Worker，在匹配安装前提后完成重启、激活及回滚。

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

**下一步：** 保持866实际生成和authority边界，用当前来源真实产物覆盖所声明的Core、模块和后端，保留原拒绝、ABI与资源控制。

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
