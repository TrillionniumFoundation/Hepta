# Typed workspace v6 的原生协调入口（新开发 profile）

此处不新增 workspace v7，不改已验证 v6 的语义源。输入仍是精确
`hepta.hia.core-workspace.v6`，原六个 HIA image 与完整 nominal ELF 决定
所有 JSON、类型身份、来源可见性、所有权、返回借用、chain、导出与 Core
拒绝。本 slice 把此前 Python 的字节排序调度移入固定 Linux 原生入口。

## 真实执行路径

stdin 原字节 → facts → types → function graph → materializer → 完整 nominal
profile 4 → entry projector → primitive admission → stdout 完整 Core 字节。
六个 image 是与既有接口相同的三 buffer ABI；每次使用新零状态。materializer
的 type/function replies 只进入原 126/127 MiB 私有尾部。nominal 接收完整
canonical composite；必须返回 HIAVCF01、profile=4、相同完整 original bytes，
才将其 lowered Core 交给 projector。最后 admission 成功之前，stdout 不写入
任何结果。没有 Python payload decoder、resolver、nominal fallback 或 emitter。

这是新的固定容器 `HIATCP06` 与 profile
`hepta.hia.typed-native-coordinator.workspace-v6.linux-x86_64.v1`。六个 image
仍各不超过 1 MiB，nominal 原程序仍不超过 8 MiB。新包只是这些固定角色之和，
容器/成品上限为 14 MiB + 64 KiB；旧四 image HIAWCP02 不修改、不接受本格式。
HIA packer 校验长度、保留字段及精确七角色布局，复制已绑定的 syscall adapter
和各 image，并写 call displacements。其 source adapter 的 authoring 可以使用
现有 host assembler 做独立布局读核；实际 component 构造只运行 HIA packer，
不使用 host assembler、linker 或 runtime Python。

## 进程和来源合同

完整 nominal ELF 原字节从固定容器搬入 memfd，fchmod(0500)，F_ADD_SEALS=15，
F_GET_SEALS 完整验证后才 execveat。原 composite 输入同样 sealed；输出只进入
私有 memfd，收束 child 后再封印、定长读取。子进程 argv0 只允许原
`hia-admit-agent-json`，语义拒绝时用同一程序的 `hia-verify-core-json` 取得
原诊断，二者共享同一个绝对 30 秒 deadline。绝不按拒绝重新计时。

采用现有 subprocess 源中已使用的 Linux 接口与顺序：PDEATHSIG、parent
identity、独立 session、空 signal mask、close_range(CLOEXEC)、sealed-fd
execveat、pidfd、monotonic timerfd、group/leader kill 与 wait4。此入口只执行
固定已审 nominal 程序，不是任意 executable sandbox。每个 fork 后的错误路径
必须 kill/reap 此 child；默认 owner 对整个新入口仍作严格子孙终态检查。

构建准入另核六份完整 source/image/schema/同 compiler SHA、完整 nominal
25 source / 整件 ELF / 同 compiler。若原 manifest 另带11份 semantic image
pin，则核对其完整原库存；实际 v6 开发旧 manifest 没有此可选字段，不补造或
声称本轮重建了11份内部 image。所有新 adapter/packer/builder
正文也前后复读。打包器只用于这些已准入 build inputs，不把可装载任意机器码
的 packer 当公开 payload 验证接口。成品 whole SHA/封印 fd 绑定的是实际运行
代码；source manifest 不是脱离当前原件的首次任意字符串标记。

原语言容量不变：128 functions、1536 blocks、8192 operations、原 16/6
signature occurrence 与 expanded-slot 边界、scalar entry ABI、1 MiB 单 image
编译输入/输出、每 compile 20 秒。8 MiB JSON、原 128 MiB JSON scratch、原
64 MiB Core state + 32 MiB Core arena 不扩张。容器总长度不是单 image 上限。

## 最小有限验收

1. 固定 v6 原 34 fixture：7 个接受结果必须与已有完整 Core 黄金字节相同；
   18 个 nominal 拒绝必须取得同一原生诊断正文；5 个 type 与4个 framing拒绝
   保持失败阶段/原 native status，所有拒绝 stdout 为空。
2. 原未来/旧版本拒绝、空/截断/超长 stdin、错误包 magic/保留位/七 role 长度、
   compiler/source/image/nominal 身份替换与晚变化拒绝。不得执行未通过构建准入
   的 mutated executable。
3. 实际环境清除 Python/owner selectors 后由封印成品调用；所有 input/output
   与私有 memfd 边界按真实字节读核，不用 reference 模型替代新执行。
4. 一个原 chain main(u64)->u64 输入42：新入口的 exact Core → 原 native
   frontend/compiler → 原 native shared linker → 同 ELF 自身 main-only、仅
   calloc/free imports → 实际42。仍是已有 scalar ABI 功能例，不是性能或新ABI研究。
5. 每次实际调用的全部 child、stdout/stderr、32-byte拒绝帧/原诊断、timer与
   结果状态单列；timeout/强制回收不能转为通过。旧362/旧E2E不自动授予此入口。

当前有限协议拟执行51个方法：34份原文档逐份进入新原生入口；5个额外进程
控制分别检查空输入、原输入上限、额外参数、fork后的pidfd失败，以及停止真实
nominal child后由原绝对30秒定时器收束；4个控制直接运行新HIA packer并核完整
输出缓冲拒绝不变；8个来源/布局控制在执行前或独立私有副本的末读中拒绝变化。
这不是51种独立程序，也不把8个宿主来源控制写成新的语言语义证明。名义拒绝
比较原实际18份诊断的完整长度/SHA与精确结构，7正例比较原完整Core字节。

停止child控制只通过已核父子身份及pidfd作用于本轮实际nominal进程，任何未
观察到目标、外层超时或外层owner杀死剩余child都会使控制失败。它不改产品
镜像、不重新计时。adapter在poll、stderr读、nominal结果读及完整original比较
后检查同一个绝对deadline；错误后的wait4仍由外层严格owner兜底，不声称对
敌对程序任意后代提供独立内核隔离。

当前文件处于作者阶段。无新的 native PASS、cold、安装、正式发行或整仓资格。
正式 matching-source cold/source authority/Worker 选择整合应在后继候选独立完成。

本开发后继的来源基底是已公开 v6 commit
`5be2d4a900361ede2589b77ce13b9c21c0f354d2`、tree
`542f38c0e18eb2deddb3bb774bad2fd3f5d92e89`；原362及旧 main42 E2E仍只归
原执行身份。固定 Linux `.S` 适配层、host build/selection custody、内核调用
及原编译器均是显式可信边界，本 slice 不声称调度层已由HIA形式化证明。
