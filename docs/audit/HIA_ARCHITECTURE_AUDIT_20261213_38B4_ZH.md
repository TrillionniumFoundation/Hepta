# Hepta / HIA 全仓架构审计与实际修复记录

日期：2026-12-13（America/New_York）。本报告区分已合入版本、冻结候选、真实执行证据与仍未完成的目标；旧结果不转移给不同源码。

**结论：HIA 已具备独立的、带类型与资源约束的低层语言及直接机器码路径，也有真实的有限自举。整套 core 与工具链全 HIA 闭环、无条件绝对安全、全场景超过 Rust/C++、所有局域网设备直接兼容，尚未成立。**

本轮已整合原生 leaf、关键词模块、六组件 ARM 对象生产和跨宿主证明修复，在精确共同版本 7e9761f6 上完成新 cold、两台真机和 Runtime 40ae8358 联合。完整源码检查随后暴露两处旧接口摘要断言；后继 e2cd3324 只改两份测试与正常生成的契约，已完成原完整源码入口验收：20 条原命令全部通过，607 项主套 OK。各阶段保留自己的来源。

## 当前共同版本与新增结果

### 新进度（2026-12-13 14:35 EST / 19:35 UTC）

当前仍未完成全系统闭环。新结果各自绑定来源，不能拼成一条已通过的整套验收。

| 工作 | 本轮实际结果 | 未完成范围 |
| --- | --- | --- |
| 1888 原生链 9edc26e5 | post、release、安装、校验、安装源码重建五阶段成功，1967.525秒；首次与重建包335935663字节及205字节回执完全同，10992全源未变 | 默认双配置与完整Worker/MCP仍未通过该新来源验收 |
| 枚举消费者 7e59285f | 原外层成功终态已确认；root全解194成员/4434279字节，独立ELF/加载字节/5120完整RAX公式及13拒绝例复核通过 | 有限v7与x86范围；根未重新执行native |
| 构造逻辑 A7 785af4c7 | 30源码控制、368实际native、2154 captures和15检查全通过，152.955秒；1830+3/120秒预算及物理读取检查保持 | B4组合待原900秒源码门及1830秒普通入口；B3旧超时保留 |
| Runtime 45ce | release成功；独立保管及依赖核对通过；实际协议预检中native正常，参考程序exit2拒绝controller参数，完整1146启动0 | 正在d022完整controller链上做最小c703新来源，须单独构建/预检/协议验收 |
| Runtime69d原件 | root全读237成员/156993655字节及141309143字节报告；112断言、十x86进程/1030观测/4120完整RAX/50有界证明记录相符；八ARM原终态和40查询相符 | ARM该组目标执行false；所选包无x86原查询文本；45ce官方CI49151425348另行观察 |

完整新增原件：[1888发布重建](https://github.com/TrillionniumFoundation/Hepta/tree/b1ef2b41c69e1f284205a07ce51e1d9a721efabb/docs/audit/evidence/core08-enum-1888-9edc26e5-7e59285f/post-release-continuation)、[协议两次失败](https://github.com/TrillionniumFoundation/Hepta/tree/71a2f499ba0df363592fd5eb77d0d9055e5a5cb6/docs/audit/evidence/protocol-c703-source-reference-45ce-38b4)、[Runtime官方原件](https://github.com/TrillionniumFoundation/hepta-runtime/tree/a94c88c438e4dacea9fd80e36d0eb168f50e40e1/docs/audit/evidence/runtime69d-official-audited-20261213)。

根审计复核源代码、完整原输出、失败记录与机器可读进度见 [root-review-20261213-1935-38b4](evidence/root-review-20261213-1935-38b4/README.md)。根未重新读整个335MB包，完整包字节比较由原执行owner完成。两次协议失败均保留：第一次是根观察器混淆源码摘要与ELF摘要、未启动两端；第二次才是实际CLI不支持。新的source reference不能忽略controller参数或迁移旧绿色结果。

### 前一检查点（2026-12-13 13:36 EST / 18:36 UTC）

- **直接机器码默认分发已闭合。** [6e42e5e6](https://github.com/TrillionniumFoundation/Hepta/commit/6e42e5e6d5115216a312f74f8f747f6b95556630) 通过正常 projection 修复四项分发资产；实际生产来源仍是 c703，1,885 个 native-authority 输入与 cfa 逐字节相同。唯一原 public 进程以 omitted 与 explicit-false 两配置完成 5,125.068 秒的完整 PASS；每组 native/reference 为 1/0，均通过 release、安装、验证、安装后自重建、wheel、实际 pip 和七组 CLI 对照。四次 package 同一 335,935,291 字节身份，两份 wheel 同一 335,992,245 字节身份。根审计从[291b1bea 公开原件](https://github.com/TrillionniumFoundation/Hepta/tree/291b1beac3ec11856d297ea4d83b508ea41094f8/docs/audit/evidence/native-default-6e42e5e6) 完整复核 210 ZIP 成员及 10,976 文件源码前后清单；大型安装包/wheel 本体未由根审计重新整包读取。原 whole_native_delivery/worker_business=false 保留，不能扩大成整套 core 已闭合。

- **A5 原生构造组件通过；普通入口的 900 秒阻塞继续修复。** [0da10e04](https://github.com/TrillionniumFoundation/Hepta/commit/0da10e04a768caf7d4fdcd555db2078d1a2b9e64) 在每次调用内部复用至多两组完整不可变 wrapper 输入，捕获完整类命名空间、property、code object 与模块对象身份；保留每次 wrap/check_program、物理读取及末端核对，不缓存 VerifiedProgram。20 项源码控制通过；v1/v2 的测试清理错误保留，v3 只把删除类成员的测试放入独立进程。新的实际原门以 144.664 秒完成 368 次 native、三图各两次、2,154 captures 和 15 项检查；10,986 文件完整源码、物理身份和供应均未变，原 1,830+3 秒及单次 120 秒不变，清理达到 ECHILD。后继 B3 的 900 秒源码门仍超时，前两项通过，第三项 ordinary bridge 未完成；普通 CLI 整门尚未启动。60 秒诊断继续定位跨源码作用域重复作者生成，正在修复。根完整取得 B3 原 timeout/result/stderr、60 秒 profile 摘要及 owner 结果；A3/B2 和此前原失败各自保留。

- **原生 MCP 业务续接现已完成全公开原件与语义关联复核。** [6afc0b6a](https://github.com/TrillionniumFoundation/Hepta/commit/6afc0b6a11c8c66459da5e7036ae704c8776ce15) 的同 owner 观察修复通过 47 项源码控制；c703 业务续接 875.833 秒完成 39 次语义调用＝3 项原前缀＋36 项新业务，原 11 路由断言通过。根审计完整读取[5f1b73f9 公开包](https://github.com/TrillionniumFoundation/Hepta/tree/5f1b73f9f5139a49c9d31cdf05495b1de55595c6/docs/audit/evidence/core04-c703-native-business-continuation-20261213)：40 公开文件、30 分片、完整 XZ/TAR 和全部 273 原件；随后完整解析 8,671,818 字节业务报告，将 39 个 job 的 stdin、参数、profile/request digest、stdout、exit 与 witness 逐项关联。677 次 RPC＝36 次初次请求＋641 次观察，36 个原 deadline 均未重置；两次 observable unknown 均继续观察原 owner，一次 stale generation 属原负例。原三个 job/campaign 不变；原 campaign 仍 HOLD，原 main 未调用，无中断全链资格仍为 false。两组各 256 次 native 调用无差异，artifact_bytes 为 17,168→13,072；四项 proved 仍只是接纳、有限域行为和同实现重导出，solver=null、global_safety=false。完整搜索/外部模型成本及净收益未证明。

- **Store 迁移的有限真实资格与完整原件复核已完成。** [ffe9860a](https://github.com/TrillionniumFoundation/Hepta/commit/ffe9860ad88bd2b254be2a0d182667f20d084db4) 原整入口 24.853 秒、9 检查 PASS；十表 122 行、61 个 artifact 经实际 HIA Store 读取，完成精确重放、同键变正文拒绝、未决请求和预算 owner 保留，以及三次实际租约调用跨越 rollback/restart。根完整重算 [a9d22172 公开包](https://github.com/TrillionniumFoundation/Hepta/tree/a9d221722816a763d86213527511b31448223aec/docs/audit/evidence/core05-native-migration-consumer-20261213) 的 38 个文件、30 分片、完整 XZ 和全部 375 原件共 160,288,860 字节；独立以只读 SQLite 原字节副本核对十表所有行、序列高水位 1,000,000 和 HIASDUR1 回执。随后重算全部 28 条请求摘要，核对 86 个工件引用、57,344 字节实际分页载荷、完整 replay/conflict/rollback 响应及三次 generation 绑定。原 migration 15 秒、native 10,000 ms、context 600,000 ms 未变；v1 fixture 超长、v2 目录 0700 拒绝及 root 首次内存 SQLite 读取失败均保留。成功轮为独占供应、选中 release 0500；没有恢复原历史目录 inode/mode 的声明。根复核不重执行业务；未决请求为明确的未完成 fixture，不是真实崩溃恢复；hosted 策略、完整 native Worker 切换、持久 retirement、production 仍未闭合。本次 artifact_bytes 为 13,720→13,720，没有性能改进或 NDU 净收益结论。

- **跨模块 enum 已完成自己的 1888 来源冷链。** [17f79d24](https://github.com/TrillionniumFoundation/Hepta/commit/17f79d24b984b35ae0d1c6c53550cc0cef425a7d) 的三个 HIA owner 接通 workspace v7，原 5 程序共 5,120 次完整 RAX、4 类高位输入、loaded .text/RX 前后核对及 13 类负例通过；原 v2–v6、nominal/loans、linker 保留。[5bedcdc1](https://github.com/TrillionniumFoundation/Hepta/commit/5bedcdc1cce092da61a738170aa48bc810adf31b) 登记新来源域；[9edc26e5](https://github.com/TrillionniumFoundation/Hepta/commit/9edc26e5e1af676d639a956b95bd8268ebc9b9cd) 用实际 HIA 作者生成匹配 contract。新同 checkout preseed、native preparation、7 roots、严格 bootstrap export、source export 和 fresh cold 原链在 266.904 秒完成，10,992 源文件前后未变；authority/cold 为 1,888/1,887，60 相位、19 families 双编译器、479,890 nodes 和全部 14 检查通过，B1=B2=B3、M1≠M2=M3≠B3。原 cold 180+3 秒门保留，cold 外层调用 108.030 秒；root 已从 [237e59f7 公开原件](https://github.com/TrillionniumFoundation/Hepta/tree/237e59f7e5e5e7996ed570a97036d3e8a2ec2918/docs/audit/evidence/core08-enum-1888-9edc26e5-7e59285f) 完整读取并重算十文件，包含260,435字节cold报告；实际冷自举90.683秒。全部大型phase archive尚未由root重读。原跨 checkout preseed 拒绝结果保留。

  新 cold 已实际构建九个组件与公共 CoreJSON 编译器。正常 nominal 构造器曾将 Python/.S 作者错误纳入 native 冷域；[7e59285f](https://github.com/TrillionniumFoundation/Hepta/commit/7e59285f92f4bb95f53f7fc2e26d3ed98dd2faf3) 使用既有 custody 机制修复，HIA 输入继续由 cold 约束，host 作者另以干净 Git commit/tree/blob/mode 绑定并在末端重核。18 项源码控制通过，真实 nominal 约 4.863 秒、原 7 个消费者方法全过；root 已完整重算原 RESULT/qualification，内层owner已终态且清理达到ECHILD；AI 主机SSH故障使外层最终状态待对账。host 头 7e592 与 cold 头 9ed 分别记录，不转授旧全树资格；post、普通发布/安装后重建、完整语言和 Worker v7 仍待各自门。

- **Runtime 69d 原始官方门已全部完成。** [69d7412c](https://github.com/TrillionniumFoundation/hepta-runtime/commit/69d7412cb5fac032188ea0f1784979a8c0f8ffa5) 的原 audited run [49127404662](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49127404662) 已通过 cold 11/11、语言 1,242/1,242 和 MCP/SSH/consumer 112 项检查。原完整 Rust run [49127404673](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49127404673) 的 exact-head 与 prospective-merge 两 job 也均 SUCCESS；各自 all-features 2,781 PASS/46 原 skip，no-default 2,736 PASS/34 原 skip，末端 release/control 步骤通过。根完整读取两份原日志共 2,639,577 字节，精确 checkout 分别是 69d 和 c717aa60；没有重跑或取消。119f 原 audited budget/context FAIL/HOLD 保留；69d 的修复仍仅将证据导出移出原业务预算区，490 原断言及各场景预算不变。CI 的 ARM 对象/证明结果不代替真实手机或 Mac 执行。

- **跨分支 MCP 契约修复已落源码，完整协议门等待新二进制。** 原 d022/Cargo.lock/Rust 1.95 重建的 823dbf53 二进制不等于历史 beb253af；[e0aeb145](https://github.com/TrillionniumFoundation/Hepta/commit/e0aeb145033149e63bd3faa38e0fea59ba7be547) 的唯一 1,146 项原完整门仍保留 1,040 FAIL。原配置拒绝及 c703/69d 的 catalog 分支差异不能通过删除 guard 解决。[45cebfd3](https://github.com/TrillionniumFoundation/hepta-runtime/commit/45cebfd39d0827ebcff129b039dd5678694bb39c) 新增闭合的编译期 c703-native-v1 契约选择，原默认 catalog 字节不变；未知/空选择拒绝，工具参数不能改变编译期选择，leaf/ARM 专用资格不转授。根完整回读 12 个源码文件共 1,713,495 字节。14 项 Python 控制及 7 项实际 build selector 控制通过；新原进程完成 default all/no-default 各 101 项、c703 all/no-default 各 8 项定向检查，包含真实 11 工具 metadata；根完整回读并重算四日志。其他测试按 filter 未执行，不冒充完整 Rust 门。发布二进制尚在构建。

  [4c4e5192](https://github.com/TrillionniumFoundation/Hepta/commit/4c4e5192be1cc24cff862ed427074adf62d9dfd6) 增加必经的实际双端 initialize/ready/ping 预检：要求 rc0 与精确正向响应，匹配的空结果/错误也拒绝。11 项源码控制通过，独立审查发现的 v2 宽松比较已修复；原 1,146 语料、比较器、4 worker 和 15/90 秒门均不变。真实 c703/d022 不兼容负例以 1.339 秒按预期拒绝，完整门未启动。此前一个启动状态未知的只读预检 job 已封锁未来原启动，历史效果仍 unknown，不重放；独立 v3 保有自己的原结果。新 45ce 的 source-derived 初始化元数据与冻结 wire 预期一致，未用实测输出反向改 oracle；新固定二进制身份到位后再登记 profile 并执行原完整门。

- **来源域继续分别核算。** 五份 Python 观察客户端修改属于 hosted 来源登记，原 1,885 个 native-authority 输入中没有 Python；因此不能仅因客户端修改而要求重复 native cold。新增的三个 HIA owner 则确实改变 native 域，必须取得 1,888 后继自己的生产和执行资格。A5 capture、1888 native 域、host custody、Runtime profile 与公开分发不能互相转授资格。

未完成的门继续保留。原失败、源码身份和后继资格各自记录。[e2 / 119f 原始官方日志](evidence/e2-119f-original-official-ci-20261213/README.md)；[119f 完整 Rust CI 两份原日志与复核](evidence/runtime-119f-full-official-ci-49111542192/README.md)。

| 对象 | 精确提交 | 状态 |
| --- | --- | --- |
| Hepta 当前 main | [f501602a](https://github.com/TrillionniumFoundation/Hepta/commit/f501602a677fc4fc85ea8344299f1e94c1e555c4) | 本轮只读刷新：PR #1300 又合入两份状态/NDU文档；父 44db 的树与 ac8 相同，新增文档不授予 7e/e2 执行资格；本轮未操作这次合并 |
| Runtime 当前 main | [388d6685](https://github.com/TrillionniumFoundation/hepta-runtime/commit/388d6685cab454080ddbe18b1998600a28bb0060) | 另一并行工作已合入 079；实际合并树与 079 完全一致，本轮 40ae / 119f 尚未合入 |
| Hepta 源码修复后继 | [e2cd3324](https://github.com/TrillionniumFoundation/Hepta/commit/e2cd33240dcf50f92512ccdb38bd4916fcf92706) | PR #1301 正常推进；本机原完整源码门通过；官方 PR Core（source/native）、Formal、NDU 已全部成功，原日志和实际 checkout 另列 |
| Hepta 机器执行共同版本 | [7e9761f6](https://github.com/TrillionniumFoundation/Hepta/commit/7e9761f656f1ebb271f60927faa6514afbc70fcd) | 新 cold、原生生产、对象证明、两台真机和 Runtime 联合完成；原源码主套 2 FAIL 保留 |
| Runtime 共同候选 | [40ae8358](https://github.com/TrillionniumFoundation/hepta-runtime/commit/40ae83582389a2879a5c0d8299819a2046021a4e) | PR #462；93 项验收源码控制及实际 7e 联合 PASS；全仓 Rust 首配置原作业：2,767 PASS / 14 FAIL / 46 原 skip；no-default 未运行；两类原因已核实；119f 最小测试目录修复后继的原完整两配置已通过 |
| Runtime 测试目录修复后继 | [119f8f8e](https://github.com/TrillionniumFoundation/hepta-runtime/commit/119f8f8ee173f1142f689e028a717f79f25ab121) | PR #462 已正常推进；只改 Linux 测试临时目录 helper 与正常生成的来源 ledger；原 all-features 2,781 PASS / 0 FAIL / 46 原 skip；no-default 2,736 PASS / 0 FAIL / 34 原 skip；本机完整两配置通过；官方 common/helper/hygiene 与完整 Rust exact-head/prospective-merge 成功；原 audited MCP 门失败保留，69d 后继原 audited 已成功、完整 Rust CI 仍在运行 |
| 更大原生分支冻结来源 | [cfa0afb0](https://github.com/TrillionniumFoundation/Hepta/commit/cfa0afb0dea802671abaed5d10fb637b398dffae) | c703 后继，仅普通第一父差量的一份 formal workflow 改变；native 元数据与 c703 相同，whole-native / whole-delivery 仍为 false |

本轮机器执行来源为 7e / tree `79ab2458cdaed38d9da9e82bf6454c5ec4ad0eca`，全部 3,250 个跟踪文件完整 SHA256 清单为 `8a506f5d2108a843afa6788193c693533672c3ee07e9d951a66c76363ccd2b81`。

| 检验 | 精确 7e 的本轮结果 | 范围 |
| --- | --- | --- |
| 两台 Linux 主机 cold | 各 11/11 外层、5,049/5,049 内部；约 70.47 / 71.92 秒 | 原 180+3 秒，固定点与修改源因果控制 |
| 原生 leaf / 六组件 ARM | leaf 16 项；ARM 六组 15/15/18/6/9/7 项全通过 | 真实 HIA 组件执行，零 skip |
| 实际安装后发布 | 3 项通过 | 真实安装与发布，缺失/改变资源在效果前拒绝 |
| 关键词模块 | 5 外层、5,163 内部；4 交付控制和 3 个公开 builder 通过 | 原上限和预算不变 |
| Agent 与兼容回归 | 11/11 与 46/46 通过 | 原始入口；3,250 源文件前后相同 |
| 新六组件 ARM 生产 | 两目标各 11 对象、各 135 个 worker；210 文件严格保留包 | Linux x86-64 生产；生产阶段没有 ARM 目标调用 |
| Mac / Android 真机 | 各 11 程序、868 次调用，共 1,736 次 | 完整 X0、x18、x19–x29、SP；对象、链接函数、live bytes 逐字节核对 |
| 22 个原对象独立证明 | 22/22 通过，110 义务：22 SAT + 88 UNSAT | 原公开 CLI 和 15 秒限制，没有重新生成对象或执行目标字节 |
| Runtime 40ae × 7e | leaf 完整生命周期 + ARM 五类 16/16 场景 PASS | 真实 Rust stdio MCP 与已有 localhost SSH；官方门单列 |
| 原完整源码检查 | 前 19 条命令通过；第 20 条 607 测试：605 PASS、2 FAIL、0 ERROR、0 SKIP | 两处旧 caller-schema 哈希失败原件保留 |

Mac 执行前后实际观察到 RX 映射；Android 未观察实际映射权限，仅保留 ELF 声明和 live bytes 核对。22 对象证明与真机消费者共享原对象，但证明在消费之后独立执行，不能回写成当时执行前的授权。有限 Core 与对象指令证明，不等于整个 ABI、OS、编译器或硬件已证明。

[7e 原生资格与完整来源](https://github.com/TrillionniumFoundation/Hepta/tree/c8460fae179b7a07296f4adaafd76394b62f242a/docs/audit/evidence/common-7e9761f6-native)、[Android 原件及独立复核](https://github.com/TrillionniumFoundation/Hepta/tree/7be4bd6bd976c23dcbe489fdab5507696f7cf6d3/docs/audit/evidence/common-7e9761f6-android-retained)、[同源生产、cold、Mac 与全部原对象证明](evidence/arm64-six-owner-7e9761f6/README.md)。

### 本轮实际修复的集成缺口

首次共同树 b59 已真实生产对象，但严格 reader 拒绝 worker/catalog 与完整来源不一致：reader 漏了 `SCALAR_LEAF_BUILD_FILES`；安装发布路径还漏了 leaf 与 supplied-object validation 资源。7e 修复角色集合，加入真实安装的缺失/改变资源检查，再重新建立同源 cold、生产和消费者资格。旧 b59 FAIL 保留。[七文件修复](https://github.com/TrillionniumFoundation/Hepta/commit/7e9761f656f1ebb271f60927faa6514afbc70fcd)。

Runtime 安装准备的手写角色清单也有独立遗漏：预期 160 项、实际正确闭包 161 项，唯一漏项是 `scalar_leaf_native.hepta`。40ae 只改验收安装器与对应测试，保持完整字节相等、缺失/改变/额外资源拒绝和原安装预算；93 项控制后，真实 sdist→wheel→安装、MCP 对象、证明和二/三/六组件场景取得新联合 PASS。[两文件修复](https://github.com/TrillionniumFoundation/hepta-runtime/commit/40ae83582389a2879a5c0d8299819a2046021a4e)。

最后两处源码 FAIL 来自接口合流断言：当前完整 11 工具输入哈希为 `de48ac1d973d6b0aba726ed9e3adb497354748f41908e1743675eeb35c27653b`，ARM 测试仍固定旧 `b8b6dce501e9c2410fa89070853d2c76bf7eb336601850c9f9274e5feb928dd6`。独立比较两个完整历史目录，唯一差异是 `hia_emit.codegen.oneOf` 增加 `explicit_scalar_leaf`。e2 后继同时固定新全哈希、分支形状，并要求只移除这一分支后，完整旧 11 接口逐字节恢复旧哈希；原 owner/profile 拒绝断言全部保留。正常 generator 只更新两个测试来源摘要，3,247 个其余 blob/mode 不变。[三文件修复](https://github.com/TrillionniumFoundation/Hepta/commit/e2cd33240dcf50f92512ccdb38bd4916fcf92706)。

e2 来源清单为 `ae085da60acbe5c87bcfd030591b95284cd80575a2458f084f64e0f5d0801ca7`。其完整源码原 20 条命令已通过，607 项主套零失败/错误/跳过，总用时 479.094 秒，全部 3,250 文件前后不变、Git clean。原结果 SHA256 为 `9da6de40b5469256a627e15f33f547e18cc39d5cc76ccc75b280345bfa2b9b70`。实际 Python 3.14.4 与官方指定 3.14.10 的差别明确保留，本机通过不替代官方 CI；7e 原生证据不会改标为 e2 的资格。Runtime 仍精确固定已经联合的 7e，后继完整同源交付另行验收。[完整旧 FAIL、新 PASS、两组原生回归及独立源码审查](evidence/common-7e-e2cd-source-regression/README.md)。

## 早期冻结版本与原始记录

以下 ac8、837 和 079 记录保留各自原始来源与观察时状态，不是本轮新资格的替代品。

| 对象 | 精确版本 | 状态 |
| --- | --- | --- |
| Hepta 已合入基线 | `4eb5d1242f49745f5bceb2134e2db5f189952478` | B04 标量共享执行已合入 |
| Runtime 已合入基线 | `13867ae583a924c8b969216fb89fe423967b6cda` | #452 原六门成功，真实合并树已核对 |
| Hepta 共同候选 | `ac8d09cc80808d2e6bbbe22e47b9f6d0f0426db6` | [PR #1299](https://github.com/TrillionniumFoundation/Hepta/pull/1299)；ROG 实机资格已取得；原官方 source、native、Formal、NDU 均已成功 |
| Runtime leaf 原冻结候选 | `4fa469049b256c6e7be12107d37565fb1c340ab3` | 新 Cargo 两配置各 59 项通过；独立 v3 驱动取得真实本机 MCP 生命周期 PASS |
| Runtime 早期顺序修复候选 | `07924d0829d47ad5c2bc30ec4fda80b7415c4c81` | [PR #461](https://github.com/TrillionniumFoundation/hepta-runtime/pull/461)；仅改两个验收文件，51 项控制通过；原五条官方门均成功，已合入 388 |
| ARM 原生候选 | `e857745f58af1d253158047b5130b1995ccaef57` | 原 Linux 门已通过，跨宿主 CLI 缺陷另行修复 |
| ARM 原生生产与跨宿主修复 | `837f428583b8c2c781385220b2e18531b9cfc2ed` | [PR #1298](https://github.com/TrillionniumFoundation/Hepta/pull/1298) 已正常推进；原 proof/adapter 与新 classic cold 11/5,049 通过；新生产 22 个对象，两台真机共 1,736 次调用通过；新官方门待终态 |
| 另一路更大原生重写快照 | `ce6da18ea09206692bcc4c7b38050ef2cbe975e5` | 原生安装、Worker、MCP 等实现已存在；其完整交付资格与本次 ac8 联调分开 |

共同 Hepta tree：`c13edbbf427c654d3bb57204d96d7ae7f738225a`。完整 3,207 文件清单 SHA256：`53004e4b0b4b52f43da9251e5ddfd41c904ccea96148c67a6ffefc9675cbce5e`。

全仓逐路径核对包含 Git blob、文件模式、SHA256 和三父版本的字节来源。该版本共有 185 个 `.hepta` 文件、全仓 1,245 个 Python 文件，其中 `hepta/` 包有 212 个，`tools/` 下有 388 个，`tests/` 下有 521 个；另按职责识别 76 个 Python HIA generator 和 152 个 HIA bootstrap component sources。这些类别重叠，不能相加或换算“重写完成百分比”。宿主、证明、安装、兼容和 native bridge 的职责也不能一律算作废弃旧实现。

[完整清单与计数定义](https://github.com/TrillionniumFoundation/Hepta/blob/ee2466f8e22d1301b80c9b162a94a1dcab600daf/docs/audit/evidence/common-ac8d09cc-linux/SOURCE_INVENTORY_SUMMARY.json)。全路径清点不等于已逐行人工证明所有历史分支；本报告末节明确语义审查和执行覆盖的边界。

| 共同版本检验 | 本轮新结果 |
| --- | --- |
| 独立 cold replay | 11/11 外层、5,049 内部检查通过，77.4 秒；原 180+3 预算 |
| 源码、资源与显式选择 | 24 passed，0 skip |
| HIA 原生 leaf 生产器与帧 | 16 passed，0 skip |
| Agent leaf 生命周期 | 11 passed，0 skip |
| 既有 shared / B04 / program / resource 回归 | 46 passed，0 skip |
| Linux ARM 对象检查 | 修正外层目录准备后 21 passed，0 skip |
| Mac ARM 对象 CLI | 6 控制 + 2 实际 CLI 通过；每次 1 SAT + 4 UNSAT，原 15 秒 |
| 关键词模块整包 | 5/5 外层、5,163 内部检查通过，81.3 秒；原 180+3 |
| 关键词包装与真实执行控制 | 4 passed，0 skip |
| 原 source workflow 完整命令集 | 14 条原命令全部通过，含 555 项主套；总 609.8 秒 |

完整 source 命令在 ROG Linux 实机 Python 3.14.4 执行，官方 workflow 请求 3.14.10；jsonschema 4.26.0 已核对。该结果明确属于本机资格，不代替官方 CI。

所有已完成组均核对 3,207 个源文件前后不变且 Git clean。各组存在重叠，不相加为独立覆盖率。Mac 该组是对象证明，没有执行 supplied ARM bytes。官方 CI、Runtime 联调、生产启用各自单独验收。

Linux ARM 首次测试驱动漏建证据父目录，21 个 setUp 错误的原 FAIL 保留；只修正驱动准备，未改源码、用例或预算。原 c271 CI 失败、1a55 临时盘配额失败、b999 原 180 秒超时，也同时保留。

[Linux 同版本完整资格、压缩全字段报告及原失败](https://github.com/TrillionniumFoundation/Hepta/tree/ee2466f8e22d1301b80c9b162a94a1dcab600daf/docs/audit/evidence/common-ac8d09cc-linux)；[Mac 同版本可恢复证据](https://github.com/TrillionniumFoundation/Hepta/tree/a61030752bc677fa653bd4691d5c433ade15f4ca/docs/audit/evidence/common-ac8d09cc-mac-arm64-proof)；[1a55 原证据及恢复原文](https://github.com/TrillionniumFoundation/Hepta/tree/7d8703df0ef456f9005219e9064a4d89b982737d/docs/audit/evidence/native-leaf-local-1a55c262)。公开 Linux 两份资格报告保留所有解析字段，私人路径显式脱敏；独立原始 ZIP、所有生成用例和可执行二进制没有全部上传。

## 一、HIA 是否是独立的智能化汇编语言

**HIA 已经有独立语言的核心条件。** 它有自己的文本语法、类型、SSA 值、控制流、资源与效果约束，以及直接产生目标机器码的路径。更准确的技术定位是“带类型与资源约束的低层抽象汇编”。语句不必与一条物理指令一一对应，因此不能用传统汇编的一对一映射作为唯一判断标准。

“智能化”主要来自 Agent 的上下文推理、显式变换与反馈闭环。它不是处理器额外认识了一套 AI 指令，也不是给现成 C/Rust 代码换了扩展名。语言是否独立，与实现工具目前有多少 Python、Rust 文件，需要分别审查。

在已检查的 x86-64 路径中，HIA/Core 经语义和资源检查后，由自有编码器产生机器指令与 ELF 对象；不需要先转为 C/Rust 再交给 LLVM 生成代码。共享库交付仍可能使用 GNU ld 链接。链接器的存在不否定直接机器码后端，也不能把“无外部汇编器”扩写为“整套无外部依赖”。

本次新增的 native scalar leaf 路径更进一步：显式机器计划交给由 HIA 编写、由 HIA 自举编译器构建的生产器，完成寄存器活跃性及计划政策检查、指令编码和对象产生。其 HIA 源有 21 个函数、243 个块、1,029 个操作。选中的 worker 通过固定清单和摘要取得后端；测试禁止悄悄回落到宿主编码器。这只覆盖声明的有限 leaf profile。

该 profile 限定为纯 u8 单参数和单结果、单块、有限 wrapping/bitwise 操作，以及显式的 r8/r9/rdx 分配。它不是所有 HIA 程序的通用寄存器分配器。Core 标识符的 128 字符上限与原生帧的 192 字节导出名字段，也在分别验证，不能混用。

实现入口：[原生 HIA 源](https://github.com/TrillionniumFoundation/Hepta/blob/1a55c26233c0585b39e415d06e4ab65b79831916/examples/hia_bootstrap/scalar_leaf_native.hepta)、[帧与生产器接口](https://github.com/TrillionniumFoundation/Hepta/blob/1a55c26233c0585b39e415d06e4ab65b79831916/hepta/hia_scalar_leaf_native.py)、[Agent 集成说明](https://github.com/TrillionniumFoundation/Hepta/blob/1a55c26233c0585b39e415d06e4ab65b79831916/docs/HIA_AGENT_SELFHOST_SCALAR_LEAF_V1.md)。

## 二、自举编译器与整套 core 自我闭环

**有限范围内的真实自举已经存在；整套产品全 HIA 闭环尚未完成。**

共同版本 ac8d09cc 的新冷启动从该版本重新导出来源，在隔离环境中完成 11 项外层检查与 5,049 项内部检查，并构建后继编译器，实际用时约 77.4 秒。原始 180 秒执行、3 秒清理预算保留。B1/B2/B3 固定点，以及修改源码后 M1/M2/M3 的变化和再次收敛，分别为可重复构建与源码因果关系提供证据。

固定点不能证明编译器对所有输入都语义正确；两个相同的错误实现也可能收敛。修改源码的见证也不能替代完整编译器正确性证明。

后继编译器的自举链自身不调用 Python parser/codegen 或外部汇编器；外围资格过程仍使用宿主解析与参考实现、分配器见证 C 对象和显式链接检验。这些在 cold 报告中分别记为 true/false，不能把“后继生成由 HIA 完成”扩大成“整个测试和交付环境已脱离所有宿主工具”。

在共同候选 ac8 这条路径中，仍须迁移或明确保留的宿主职责包括部分解析和输入物化、进程及系统调用所有权、文件系统和 SQLite 持久化、装载与锁、安装及发布选择、部分源码生成和包构建工具、协议与状态协调。多个 HIA 决策组件已接入实际路径，组件数量不能换算为整套迁移完成率。后述更大原生重写分支已经实现其中多项职责，不能把 ac8 的状态推广为整个仓库的实现缺失。

源码维护链也有具体缺口。`tools/generate_hia_selfhost.py` 与 `tools/generate_hia_scalar_leaf_native.py` 当前使用 Python AST/Builder，把作者形式转换成仓库中的 HIA 汇编；CI 重新生成并要求零差异。实际运行的 scanner、validator、emitter 已经可以由 HIA 字节承担，但作者工具与再生成过程仍依赖 Python。因而“编译器运行时自举”成立的范围，不自动涵盖“日常维护、源码生成、测试、安装和发布全部由 HIA 自举”。若目标是只保留全 HIA 原生整套，这条作者工具链也必须列入迁移验收，不能删除 generator 后直接宣布完成。[自举作者工具](https://github.com/TrillionniumFoundation/Hepta/blob/ac8d09cc80808d2e6bbbe22e47b9f6d0f0426db6/tools/generate_hia_selfhost.py)、[leaf 作者工具](https://github.com/TrillionniumFoundation/Hepta/blob/ac8d09cc80808d2e6bbbe22e47b9f6d0f0426db6/tools/generate_hia_scalar_leaf_native.py)。

自举编译器的能力不能与最窄的 leaf 接口混淆。共同候选 ac8 的 Selfhost-Core 已支持多种有符号和无符号整数、布尔值、分支、循环、直接调用、部分尾递归、借用和拥有资源、缓冲区与链结构。其资源与调用范围仍受明确限制，普通循环和尾递归没有整体终止证明。该版本的一般模块文法、完整 Core 组合、任意外部符号和重定位等仍列为未实现。这些是功能覆盖缺口；不能仅凭所有实际编译器都有的容量上限，否定已实现范围的自举。

[ac8 自举能力契约](https://github.com/TrillionniumFoundation/Hepta/blob/ac8d09cc80808d2e6bbbe22e47b9f6d0f0426db6/docs/HIA_SELFHOST_CORE_SUPPORT.json) 明确保留 `whole_HIA_language_self_hosted: false`、`compiler_correctness_formally_proved: false`、`native_execution_is_security_sandboxed: false`。

| 层次 | 验收问题 | 当前判断 |
| --- | --- | --- |
| 编译器自举 | 当前 HIA 编译器能否从当前源重建后继并执行真实程序？ | 有限 profile 已有实际证据 |
| 后端归属 | 机器计划政策、指令与对象字节是否由 HIA 代码产生？ | x86-64 leaf 新路径已有本机及原官方 Core 证据；837 的六个 HIA 组件新生产 22 个 ARM 对象，并取得两台真机的绑定消费记录 |
| 全产品闭环 | 普通安装、调用、持久化、恢复、发布与退役是否全迁入 HIA？ | 未完成 |

经典自举器为 125 个函数、1,470 个块、8,136 个操作，原上限分别为 128、1,536、8,192，操作余量只有 56。b99917c0 的显式 keyword 模块候选拆出关键词初始化，并由 HIA packer 组合；语义编译器降为 7,737 个操作，余量 455，净减少 399 个操作，未提高原上限。

这改善了继续迁移的空间，但不是通用模块链接器，也没有证明机器码更快或更小：相应语义机器映像增加了 2,457 字节。其原 push 在 180 秒超时；同树的原 PR 随后完成 5,163 项内部检查。两次原始观察同时保留。

容量证据：[原 PR 完整资格](https://github.com/TrillionniumFoundation/Hepta/blob/bd5f5d316702332a3ad50c0ce68f949c0433ae0c/docs/audit/evidence/selfhost-keyword-modules-b99917c0/ORIGINAL_PR_CORE_48901576098.json)、[原 push 超时](https://github.com/TrillionniumFoundation/Hepta/blob/b2c08042af9a1143bb066e3326ef9f0114d16ec8/docs/audit/evidence/selfhost-keyword-modules-b99917c0/CI_FAILURE_48901569016.json)。

### 整仓另一原生重写分支的实际进展

本报告对 `integration/hia-native-self-rewrite-20261211-873998` 冻结审查的快照为 `ce6da18e`，tree 为 `f3716d8b4c4fe57250703683740ccf70908d9eb1`。完整 Git 树清单有 10,971 个跟踪文件，其中 1,776 个 `.hepta`、4,848 个 Python 文件，`hepta/` 下为 388 个 Python 文件。此处已取得未截断的路径、模式、Git blob 清单并核对实际 tree；没有把它写成已逐个下载并复核全部约 691.5 MB 文件内容。这与 ac8 的 3,207 文件完整 SHA256 实测清单是两种不同覆盖。随后观察到的后继提交单独记录，不把该清单及旧资格自动转移给后继。

这条分支已有更大范围的原生实现。实际 `hia_wheel_backend.py` 在省略设置或 `hia.reference-wheel=false` 时选择原生构建；只有显式 true 才选择 Python reference 包。原生 wheel、命令分派、Worker、完整 MCP 服务及原生 Job/audit 组件均有实现与明确构建路径。安装时使用 Python/pip 前端，不能直接推出安装后的运行时仍依赖 Python；反过来，普通构建入口已改成原生，也不能证明该次完整安装和运行已经通过。[真实构建选择代码](https://github.com/TrillionniumFoundation/Hepta/blob/ce6da18ea09206692bcc4c7b38050ef2cbe975e5/tools/hia_wheel_backend.py)、[原生 MCP 进程与调用契约](https://github.com/TrillionniumFoundation/Hepta/blob/ce6da18ea09206692bcc4c7b38050ef2cbe975e5/docs/HIA_NATIVE_MCP_OWNER.md)。

该快照的自举 profile 已为 v96，部分限制也与 ac8 不同，例如函数结果上限为 6；本报告的 ac8 数字不得移用到它。它自己的契约仍保留 `whole_HIA_language_self_hosted: false`、`whole_native_qualified: false`、`whole_native_delivery_qualified: false`。ce6 这次提交明确只发布 leaf 生产调用者和 release 声明六个源文件，后续 stage-38 注册、protocol-03 安装别名、聚合源码捕获、独立 leaf 证明及安装后 Agent 生命周期仍为单独门禁。审计结论应是“多项原生实现存在，完整同源交付尚未闭合”，不能退回“整仓都没有原生 Worker/MCP”。[该分支当前契约](https://github.com/TrillionniumFoundation/Hepta/blob/ce6da18ea09206692bcc4c7b38050ef2cbe975e5/docs/HIA_SELFHOST_CORE_SUPPORT.json)、[此次提交范围](https://github.com/TrillionniumFoundation/Hepta/commit/ce6da18ea09206692bcc4c7b38050ef2cbe975e5)。

### 整套 core 的功能范围，不能只数文件或指令

按 ce6 的实际入口、源码与契约，关键能力如下。表中的“已有”表示明确路径存在；它没有把开发控制、历史组件资格或文档计划升级为当前整套交付通过。

| 能力 | 已实现的范围 | 距离完整闭环的边界 |
| --- | --- | --- |
| 模块与跨模块类型 | 有原生名称、别名、可见性、调用和依赖解析；typed workspace v3–v6 有有限 nominal/资源组合；v6 实际串联六个原生 owner 和完整 nominal 程序。另一个纯标量产品可组合最多 64 个独立映像 | v6 当前开发入口仍由宿主协调字节，不是已合格的单 ELF 管线；泛型、任意跨模块资源 ABI、包解析和锁文件等不能由有限路径推出 |
| 对象与链接 | HIA 静态 ELF 链接器处理多对象、strong/common/weak、BSS、COMMON 及六类重定位；另有直接对象到共享库的 HIA 链接器 | 静态路径限 Linux x86-64；TLS、COMDAT、其他目标和完整多对象动态链接等尚未覆盖；链接成功不证明代码安全 |
| ABI/FFI | 内部结果上限 6；公共 SysV AMD64 导出最多 16 个标量参数、零或一个结果；还有专用三-buffer 和完整 u64 返回接口、明确的 libc 导入 | 不是任意外部库、调用约定、资源签名的通用 FFI；系统 loader/libc 仍须计入假设 |
| 调用、循环、递归 | v96 有直接调用、普通循环、非尾直接/相互递归及精确自尾调用；保留 128 函数、1,536 块、8,192 操作与 256 活帧限制 | 有限执行预算不是一般终止证明；另一个无环调用证明图不能覆盖所有递归程序 |
| 内存与复合资源 | 有 owner、嵌套借用、父借用暂停、CFG 能力连接、参数来源返回借用、边界和字节序内存操作；完整 nominal 输入已有 HIA 处理 | 任意资源组合、所有 abort 后资源清理、完整 checker soundness 未由这些能力保证；native execution 不是沙箱 |
| 原子、线程、内核效应 | 有独立实验 kernel schema、fence、特权编码、锁定 RMW 和后台退役线程 owner | 不属于普通 v96 v8/v9 输入的完整承诺；尚不能推出完整并发内存模型、MMIO、多 CPU 或通用线程证明 |
| 浮点与 SIMD | 有整数实现的有限 binary64 转换；三个指定字节循环有 SSE2/AVX2/AVX512 候选和独立检查器 | 不是通用 f32/f64/vector 类型、任意浮点运算或全程序自动向量化；组件组合资格另验 |
| 作者、构建与安装 | 原生 source-build、bootstrap、release、wheel、CLI、Worker/MCP 路径与默认 native 选择均存在 | Python AST/Builder 作者和参考职责尚保留；最后同源 cold、普通安装、安装后重建和完整接口验收仍未整体闭合 |

主要依据：[workspace 产品及其边界](https://github.com/TrillionniumFoundation/Hepta/blob/ce6da18ea09206692bcc4c7b38050ef2cbe975e5/docs/HIA_CORE_WORKSPACE_PIPELINE.md)、[v6 实际 owner 顺序及明确 false 状态](https://github.com/TrillionniumFoundation/Hepta/blob/ce6da18ea09206692bcc4c7b38050ef2cbe975e5/hepta/hia_chain_workspace_json_native.py)、[静态和共享 ELF 范围](https://github.com/TrillionniumFoundation/Hepta/blob/ce6da18ea09206692bcc4c7b38050ef2cbe975e5/docs/HIA_NATIVE_ELF_LINKER.md)、[语言覆盖和容量](https://github.com/TrillionniumFoundation/Hepta/blob/ce6da18ea09206692bcc4c7b38050ef2cbe975e5/docs/HIA_SELFHOST_LANGUAGE_COVERAGE.json)、[实验 kernel schema](https://github.com/TrillionniumFoundation/Hepta/blob/ce6da18ea09206692bcc4c7b38050ef2cbe975e5/hepta/hia_schema.py)、[SIMD 实际候选入口](https://github.com/TrillionniumFoundation/Hepta/blob/ce6da18ea09206692bcc4c7b38050ef2cbe975e5/hepta/hia_verified_simd.py)、[binary64 转换边界](https://github.com/TrillionniumFoundation/Hepta/blob/ce6da18ea09206692bcc4c7b38050ef2cbe975e5/docs/HIA_AGENT_BINARY64_NATIVE.md)。

这里有两种容易造成误判的命名：`native_call_graph_linker` 装配的是证明图和 callee summary，不是 ELF 对象链接器；真实 ELF 链接器是另一组组件。旧单组件写着 `nominal_type_linking_complete=false`，也不能据此否定同树后来加入的有限 typed workspace 与完整 nominal 入口。语言清单中的 54 个 primitive opcode 名称已被各输出 profile 的并集覆盖，但清单本身明确不等于所有类型、结果形状和组合覆盖，更不是执行证据。

### 后继 eb32 的新增进展与具体阻断

随后只读审查了 ce6 到 `eb32aa90ef7df194503c1eac79a9ec8800d0d124` 的两个提交、完整 11 文件差异。`34de5925` 修正 Candidate 入口对 42 个角色描述符的分类：固定第 39、40 项实际是 JSON 描述文件，其余可执行角色仍要求 ELF；后续 typed helper 和完整来源检查继续负责准入。`eb32aa90` 增加两个 HIA 编码器的独立源码配置，旧 pin、完整源码比较、函数与 globals 身份、发布绑定器仍被保留。本轮没有执行这两个提交的新测试，不把提交说明中的测试数当成本轮独立通过。[两个提交的完整差异](https://github.com/TrillionniumFoundation/Hepta/compare/ce6da18ea09206692bcc4c7b38050ef2cbe975e5...eb32aa90ef7df194503c1eac79a9ec8800d0d124)。

在 eb32 快照中观察到的明确阻断是同源发布契约尚未更新完成：实际 authority 为 1,885 项、cold 源清单为 1,884 项，保留发布契约 `source_identity.files` 仍为 1,883 项，且仍绑定旧 Candidate 源摘要。真实 `validate_release_contract()` 会按当前完整来源重建 expected 并逐项比较；新源码观察入口也明确返回 `HOLD_FOR_SAME_SOURCE_NATIVE_CONTRACT`。因此，源码控制测试可以因正确拒绝而通过，同时发布仍被阻断。下一步须通过正常原生契约生产、匹配源码 cold 与安装后实际 Candidate 业务验收取得新资格，不能直接改 false 或替换旧摘要来消除拒绝。[新源码配置](https://github.com/TrillionniumFoundation/Hepta/blob/eb32aa90ef7df194503c1eac79a9ec8800d0d124/tools/hia_native_encoder_profile.py)、[独立源码关系与 HOLD](https://github.com/TrillionniumFoundation/Hepta/blob/eb32aa90ef7df194503c1eac79a9ec8800d0d124/tools/hia_native_encoder_source_successor.py)、[实际契约门](https://github.com/TrillionniumFoundation/Hepta/blob/eb32aa90ef7df194503c1eac79a9ec8800d0d124/tools/hia_release_contract.py)。该后继仍未授予 whole-native/whole-delivery 资格，也没有改变 ac8 与 Runtime 079 的原联合门。

### c703 已修复上述源码契约差异

截至 2026-12-13 11:43:31 UTC 的再次只读核对，分支已到 `c70309069c56a222cd08d1cea93c6a50d159deb7`。authority 为 1,885 项，cold 与契约各为 1,884 项；契约与 cold 路径集合完全相等，authority 仅多包含契约本身。此前缺失的 `cold_sha256_alias_prefix.hepta` 已加入，17 个陈旧来源摘要已更新，Worker 实际 291,180 字节内容摘要与契约均为 `78baf80c4c7701bdd71514c6484b87f8845fc76d0f1e5450b14caa3ee513456a`。不能继续把 eb32 的缺项和旧 Worker pin 写作 c703 仍然存在的缺陷。

11:43 UTC 的这次审查只核对完整集合和所选实际字节，当时没有重新计算全部 1,884 个输入，也没有执行 c703 当前契约门、完整 native cold、安装后重建或发布门。后文原件复核补充了实际执行记录，不能把这一早期审查范围当作当前未知状态。三个 whole-language / native / delivery 字段仍为 false；三处作者工具和构建来源仍声明 hosted，已实现原生运行时的 no-Python 声明与此不矛盾。源码准备闭合不等于整个产品已经获得当前来源执行资格。[当前来源、完整差异与边界](https://github.com/TrillionniumFoundation/Hepta/blob/c8460fae179b7a07296f4adaafd76394b62f242a/docs/audit/evidence/larger-native-c7030906/SOURCE_SNAPSHOT.json)。

13:04 UTC 又观察到该分支推进到 `cfa0afb0`，tree `a231e79c10b95124ce9b7141d7a43da5366383b6`。其第一父为 c703，另一个合并父为 bf861；对第一父的文件差量只有 `.github/workflows/hia-formal.yml`。完整 native 元数据与 c703 使用同一 Git blob `3da3d9284451db1ecdc9962a75d983a7b3ae0001`，whole-language/native/delivery 声明没有改变。提交说明报告了将三个 hosted scalar selector 放在 native 选择之前，并保留其余八个 selector 和总预算；这些说明中的新 cold/控制通过数属于作者所报观察，本审计尚未取得该次原件，不转授为新的完整交付资格。[这次后继](https://github.com/TrillionniumFoundation/Hepta/commit/cfa0afb0dea802671abaed5d10fb637b398dffae)。

### c703 原始执行记录、默认入口阻塞与准备入口校正

后续复核取得了 c703 / tree `8bd22ba053564a0d85b8f9915cd90c53462cf924` 的原始构建链。完整 1,885 个 authority 输入重算后全部匹配，31 份原 stdout/stderr、exec trace、资源观察及 B0–M3 收据回读一致；独立复核者还完整核对了 60 个 phase archive，共 631,395,381 字节。此次读取既有证据，没有重复运行已完成的门。

| c703 原门 | 实际结果 | 范围 |
| --- | --- | --- |
| 源码生成准备 | 11 个调用、60 阶段来源准备通过；两次生成相同 | 与 14 图 ordinary prepare 是不同入口 |
| 七阶段原生构建 | 7 阶段、51 个安装成员通过，约 55.567 秒 | 不替代 cold |
| native cold / post-bootstrap | 19 families、60 阶段全退出 0；原 180+3 秒，cold 约 95.148 秒；post 约 28.259 秒 | B1=B2=B3；M1≠M2、M2=M3、M3≠B3 |
| 普通发布、安装、已安装工具重建 | 六命令全退出 0，进程完整回收；发布约 921.648 秒、已安装重建约 954.563 秒 | 原 native 1800 / observer 1830 秒；两次 collection 均 373 成员、335,935,291 字节、同一 SHA256 |
| 已建 native wheel 安装 | 380 安装成员、373 命令、7 个原 CLI 用例及两侧 14 调用通过，无 hosted runtime files | 指定 artifact 安装资格 |
| 默认 public PEP 517 | omitted 原调用失败，explicit-false 未到达；完成 case 为 0 | 不能用 artifact 安装代替默认双入口 |

原默认构建的 trace 记录 `hia-cold-build` 退出 65、上层 owner 返回 74；没有超时，清理完成。默认 bootstrap/frontend 清单仍绑定旧 `5fcd5de0`。旧 cold entry 与已通过的 c703 程序同为 387,791 字节，差异仅为两个嵌入输入摘要，共 64 字节；c703 当前 authority/recipe 已改变。cfa 的两个公开清单仍逐字节等于旧发布，因此这是当前真实入口阻塞。正在通过同源正常作者、构建及 portable 发布流程修复，保留原拒绝检查。

独占 cfa 冻结来源共 10,976 文件、691,939,475 字节。此前执行 `tools/hia_native_final_release_prepare.py` 在旧 943 节点绑定处退出 1，原记录保留。进一步核查实际 caller 发现，该文件是被上层固定的历史内层；当前正式入口为 `tools/hia_native_final_proof_consumer_prepare.py`，其 `prepare()` 与 `main()` 选择 37 路径、50 完整关系的 publication policy reader。两个正式 native/source-derivation caller 均已导入当前层。因此，前一报告 `be23610b` 将旧内层失败表述为当前 ordinary 入口阻塞，范围不准确，本版明确更正。该失败不能否定当前正式入口；已停止为旧内层新增适配，正在以原 1830+3 秒验收正式完整入口。组件控制或不同来源的历史成功也不能替代此完整门。[当前正式入口](https://github.com/TrillionniumFoundation/Hepta/blob/cfa0afb0dea802671abaed5d10fb637b398dffae/tools/hia_native_final_proof_consumer_prepare.py)。

随后实际执行当前脚本 CLI，又独立观察到 `__main__` 与规范模块身份不同，被 root factory 的严格身份检查拒绝；调用规范模块的正式 `prepare()` 后，则确实沿当前 37 路径 reader 链到达旧 `ProofReader`，并拒绝 v99 图。这是两份新的当前入口失败，分别约 5.120、5.174 秒，无超时，原 1830+3 秒和完整来源不变保留，不能拿此前旧内层记录代替。根审计已独立核对当前入口、两实际 caller 和 root factory 源码；执行者正在保留新原件并修复规范分派及完整来源关系，保留原身份检查和旧模块全文。

c703 的 cold、普通发布、安装与安装后重建已在声明范围内取得实际证据；默认双 public 构建、14 图普通准备、整套 Worker/MCP 业务、实际切换与持久退役仍独立验收。原链继续明确 `whole_native_delivery_qualified=false`、`whole_stack_rewritten_in_hia=false`、`production_activated=false`。 [原始构建链、默认失败、来源复核与完整范围](https://github.com/TrillionniumFoundation/Hepta/blob/65b60c5b554dca1600e7b8a238e7e0298f5b9b62/docs/audit/evidence/larger-native-c7030906-existing/README.md)。完整 134 原件 ZIP 现已公开：2,511,700 字节，SHA256 `cfac20a2000bf39a070d7900cfd85333ba8cfca810cc1c0a2e88a30b68b8760e`。根审计从公开提交重新取得完整 ZIP，核对总哈希、Git blob、134 个成员的完整 CRC/大小/SHA256，以及与原 CAPSULE 的精确成员集合，全部相符；未压缩成员共 21,460,872 字节。这不包含 631,395,381 字节的 60 个大 phase 容器，其完整大小/哈希索引另已公开。manifest 实际引用的三份 publication derivation 原件也已逐份发布并完整读取，与早期 direct construction 报告分别保留。

## 三、Agent 如何使用 HIA 与 hepta-runtime

MCP/tools 很适合解决新语言的发现、学习和调用问题，但 MCP 本身不是语言独立性的必要条件；完整 CLI 或结构化 API 也能接入。当前已有真实的 11 项工具协议，让 Agent 获取语法/profile，保存不可变工件，建立上下文，提出候选，验证、生成、测量、采用和回滚。

`hepta-runtime` 是当前已合入路径中的实际 MCP/进程桥接；它不必成为 HIA 的永久语言依赖。上述原生重写分支已经实现 HIA MCP 服务候选，可以逐步替代该范围的 Rust 服务职责，但必须用相同完整协议、实际业务、持久化和恢复门禁验收。不能仅凭握手和 tools/list 成功就声明替代完成。

| 工具 | 职责 |
| --- | --- |
| `hia_describe`、`hia_read` | 发现语言、目标与配置，读取已签发说明和工件 |
| `hia_artifact`、`hia_context` | 保存不可变输入和优化任务上下文 |
| `hia_inspect`、`hia_candidate` | 检查 Core，按精确基线建立候选 |
| `hia_verify`、`hia_emit` | 验证明确主张，用管理员选定生产器生成机器码 |
| `hia_evaluate`、`hia_adopt`、`hia_rollback` | 测量候选对，按代次条件采用或回滚 |

入口已经实际存在。[当前工具目录](https://github.com/TrillionniumFoundation/Hepta/blob/ac8d09cc80808d2e6bbbe22e47b9f6d0f0426db6/docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json)。

合理的接入口是受约束的完整工具链。Agent 需要知道目标 ISA、ABI、支持的语义、成本预算及错误如何修正。后端是机器码生产位置，不能同时替代语言说明、验证器、状态管理和发布控制。

### 当前会话的实际发现检查

本轮还检查了当前共享服务的真实发现入口。默认后端的 `manifest,max_bytes=8192` 请求返回旧作业 `1a1be0a6eb4-138b0-7f7` 的不可用观察；按原 ID 查回，原终态是 2026-11-09 的 failed/127，当时固定解释器不存在。随后只读核实，解释器和两处配置来源目前均存在，不能继续把旧错误写成当前文件缺失。

在相同已配置 profile 下，另一个有意发起的只读 `manifest,max_bytes=6144` 请求取得新作业 `1a26f826a39-10ced-13a8a` 的 succeeded/0、完整 1,525 字节 worker 响应和语言清单。根审计独立读回该完整 stdout 与终态；worker/backend/catalog 三个摘要与该现有安装匹配。旧请求没有被重放或改写，共享配置、权限和 selector 未改变。标记版本的 provider 源码与独立重算表明，只读 owner 绑定完整请求摘要，相同请求继续观察原操作；没有发现需要为本次诊断重置缓存或放宽权限的理由。这确认当前 profile 的发现功能可用；当前安装仍是旧 profile，不能将它说成本轮 7e/119f 新能力已经生产部署。[两组原请求与精确范围](evidence/current-hia-discovery-20261213/README.md)。

管理员选择的生产器、交付及执行 profile 由固定清单和摘要绑定，普通 MCP 参数不能任意替换。Core、计划、对象、最终映像、证明与执行主体应指向同一组来源。结果丢失时必须保留原操作和预算的未决状态，不能把未知当作成功或免费重试。

Runtime 标量执行闭环已由 #452 合入 main。精确源码 26cc5c6b、实际 PR 预合并 157ef45d、真实合并 13867ae5 的树均为 4737c989。原 6 条 workflow 均为 attempt 1 成功；完整测试的两个 job 各有 all-feature 2,740 passed / 46 skipped，no-default 2,695 passed / 34 skipped，跳过项保留。该 B04 资格不能转移给新增 leaf/ARM 的不同源码、目录和 worker 身份。

本次 leaf 本机 Agent 测试已实际覆盖生成、证明、执行、采用、旧租约、回滚，以及 budget/slot/journal 的 8 种组合。当时的 Runtime leaf 需要取得自己的共同版本联合，后续原结果见下文。早期候选 `4fa46904`（PR #461）已精确绑定 `ac8d09cc`，本轮新建生产器的 manifest、worker、backend 和 catalog 摘要已逐项交接；联合结果不能继承 B04 或 cb55 的资格。

新 Runtime 源的 all-features 与 no-default-features 针对性 Rust 测试均为 59 passed、0 ignored；它们使用 `hia_` 过滤器，不是全仓测试通过。5,364 个跟踪文件前后 SHA 清单一致，实际新构建二进制 SHA256 为 `33ae2be85762efb58a032969a69ac9bf4973fb172b0a81cab3fe153ce404517f`。[新源控制证据](https://github.com/TrillionniumFoundation/hepta-runtime/blob/179725fe5ce1a877a0af99d9932e5b992947703b/docs/audit/2026-12-13-hia-b11-runtime-controls-4fa/qualification.json)。

真实联调 v1 在 MCP 启动前被严格 import 清单拒绝：任务源码目录出现 `.pyc`。原 HOLD 留存，没有发生业务执行。根任务的 producer 交接外层曾直接 import 且未加 `-B`，这是合理来源判断，缺少逐文件写入追踪。随后只清理了原任务目录中映射到现有跟踪源的 40 个未跟踪缓存；3,207 个源文件保持不变。联调 v2 使用另外一个独占干净的相同 ac8 目录重新核对完整来源、原 cold/B3 及实际 backend/worker/catalog 三个身份，未放宽检查，也未重放 v1。第二轮真实生成和执行控制通过，但 `hia_adopt` 因原 120,000 ms context 预算到期返回 `E_HIA_BUDGET`，原结果仍为 HOLD。对原时间线的独立复核显示：该比较 context 后 73 次工具调用的计时合计约 131.10 秒，其中 59 次 `hia_read` 占约 107.45 秒。后继修复聚焦客户端证据导出顺序，worker 内部证明、评估、采用、租约与回滚仍保留原调用及预算；只有所有后验字节、SMT、RX 和完整 RAX 校验通过后，整次资格才可成功。[v1 HOLD 与 v2 独立来源准入](https://github.com/TrillionniumFoundation/hepta-runtime/tree/08bc2075b4b1bea7d61e38beebac75cec6109d00/docs/audit/2026-12-13-hia-b11-local-source-admission-4fa)。

该客户端顺序缺陷随后已修复并公开为 `07924d08`，现有 PR #461 已通过预期父提交核对推进到它，tree 为 `ec4119c4fe1e2890d67b642d302bcba87c85f170`。只修改原联合验收脚本及对应测试，47 项原控制和 4 项新只读时钟控制全部通过；没有修改 Rust、worker、目录、源码 pin 或预算。原服务端仍先检查证明、主体配对、成本政策、ABI 和代次条件，客户端将不可变证据导出移到业务生命周期之后，且全部后验检查完成才允许最终 PASS。[实际两文件修复](https://github.com/TrillionniumFoundation/hepta-runtime/commit/07924d0829d47ad5c2bc30ec4fda80b7415c4c81)。

独立 v3 驱动使用原 4fa Runtime 二进制与 ac8 worker，真实本机 MCP 生命周期已通过。采用派发距原 context 创建为 21.489 秒、返回为 23.249 秒；回滚派发 25.204 秒、返回 26.519 秒，预算仍是 120 秒。两侧各 256 个输入、3 次实际租约调用，合计 515 个结果和 2,060 次完整 RAX 观察，分属 5 个新执行进程；旧租约在回滚后仍固定原代次，新租约取得回滚后的代次，释放后调用被拒绝。原 v1/v2 HOLD 与 v3 PASS 的完整报告已无损压缩公开，根审计独立读取原作业终态、原报告身份、时间线与后继完整 diff。[三次原始观察、源码关系和恢复脚本](https://github.com/TrillionniumFoundation/hepta-runtime/tree/95b77601d287fdbe7cbf7caffef73b64863430cf/docs/audit/2026-12-13-hia-b11-local-lifecycle-4fa)。

这次 v3 的独立驱动与 079 仓库验收主入口具有不同文件身份；它没有调用后者的 `main()`，也不是官方 GitHub 托管运行器资格。079 自己的原 common、audited、helper、hygiene、full 五门随后全部成功，均为 attempt 1。原完整 Rust 的 exact-head 与 prospective-merge 两 job 各取得 all-features 2,746 PASS / 46 原 skip、no-default 2,701 PASS / 34 原 skip；原命令保持单测试线程、零重试。真实 079、预合并 ad068 与新 main 388 的 tree 均为 `ec4119c4fe1e2890d67b642d302bcba87c85f170`。根审计读取了原 workflow/job/step 终态，并复核独立保存的原命令、checkout 和完整日志摘要；这些官方成功只属于该来源。[原完整官方门](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49090454996)、[两份完整原日志及实际合并核对](evidence/merged-ac8-079-original-ci/README.md)。更新 PR 后，仓库自动取消了父 4fa 的原 full、hygiene、dynamic 运行；取消不计为通过，根任务没有调用取消或重跑工具。其余父版本门按各自原状态保留。079 已合入 main；设备生产启用仍单独验收。

### 最新共同版本的实际 Runtime 联合

精确 Runtime 40ae 与 Hepta 7e 的独立本机驱动原作业 `1a26f33c2c7-10ced-1356a` 已成功退出，输出完整、未超时。完整原报告 122,123,242 字节，SHA256 `3d25348725923a15599fdd03a21b424d9cf191d363ae66024402e2fc936e552c`；根审计独立读回终态、完整原摘要、最终 36,498 字节摘要（SHA256 `bf11cfa50396d9e104f7c184627149a89efc14d66e206bf907eadfb41dc1738e`）和 41,719 字节原 ARM 义务明细（`1375e3905c1198b1f885a7dcf0b7fea6e1c1e164191bb78df8b3ab6ac04b54e9`）。

原生 leaf 在 5 个不同执行进程中取得 515 行结果、2,060 次完整 RAX 检查和 25 个执行证明义务；采用派发/返回距 context 创建 17.034 / 18.602 秒，回滚派发/返回 20.200 / 21.400 秒，原预算仍为 120 秒。旧租约、持久化同 owner 重放、回滚后未来租约及释放后拒绝均核对。客户端证据导出在业务生命周期之后；worker 内部证明仍在实际执行之前。

ARM 五类 16 场景全部通过；8 组原 owner/worker 的 40 个义务逐项核对，每组均为 1 SAT + 4 UNSAT，原 SMT 字节和摘要一致，没有重新求解。包括真实 sdist→wheel→安装的 161 资源闭包、普通 MCP 对象、显式证明、二/三/六组件和原 owner 重放。此联合本身的 ARM 目标实机调用数为 0；Mac/Android 1,736 次调用来自另行绑定的真实消费者。

这次二进制来自已记录的 v3 构建快照，SHA256 `d14c63a77327834d404362e456124f1f129c47bbd6e79a01e8f8eac37c9af118`。至 40ae 的 Rust 构建输入不变，只有两个 workflow pin 和两个验收 Python 文件不同；没有声称该二进制在 40ae HEAD 重新构建。当前全仓 Rust 两配置门则在 40ae 独立 target 上重新构建，状态单列。独立驱动没有调用仓库联合脚本的 `main()`，没有伪造 GitHub Actions 环境，也不替代官方门。

实际测量指标为 `artifact_bytes`，两侧均为 13,168 字节，结果 `unchanged`。外部模型成本仍未知，完整搜索成本和净收益字段仍为 false。此 PASS 关闭接口与生命周期联合缺口，没有证明性能提高或 NDU 已取得净收益。原 v1 在 MCP 业务调用前因 shallow checkout 缺少审核基准 Git 对象而 HOLD；按原字节补齐对象后执行独立 v2，原 HOLD 保留。

本机联合的完整原件已公开：65 文件包含 45 个可校验归档分片，可恢复 122,123,242 字节原报告及工件、SMT、owner 和先前 HOLD。原报告 SHA256 为 `3d25348725923a15599fdd03a21b424d9cf191d363ae66024402e2fc936e552c`。根审计从公开 Git 再读完整说明、manifest 与最终摘要，重算最终摘要与原件一致。[不可变本机联合证据](https://github.com/TrillionniumFoundation/hepta-runtime/blob/fc12397baf6b0a33d326cc2f8cbcdb1e0cc7117c/docs/audits/hia-common-local-40ae-7e-20261213-38b4/README.md)。

40ae × 7e 原官方 common run `49104667596` 也成功。其 69,178,674 字节原 artifact、2,002 成员 CRC 已独立完整核对；根审计再核 24 个保留原件的 bytes/SHA/CRC 与来源。原 cold 在 180+3 秒内通过，约 161.756 秒；语言 1,242 检查及 10 个独立断言通过；MCP 11 检查、39 调用、4 会话通过，无清理错误。此官方 run 使用 `hia-artifact-v1` 和 identity helper，不包含本机联合的 leaf/16 ARM 场景，也不授予 119f 资格。[原官方 run](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49104667596)、[保留原件与复核](evidence/runtime-40ae-common-original-ci-49104667596/README.md)。

当前 40ae 全仓 Rust 原 all-features 作业已失败：2,781 项执行中 2,767 PASS、14 FAIL，另 46 原有 skip；no-default 未运行。完整日志 444,469 字节（SHA256 `763d5edc139999ea356186cfed9636d050e5f26c5b3134b28b47f28983eb0c41`），原 HOLD 报告 `da9c3f11e6db628b7f9955068a2c32d0bb7d002b204f4b91e2288f1a3b9cb73d` 和 authoritative failed/1 均已独立读取。来源 5,365 文件前后同一摘要 `c41d26be8b7879ed2d1270ee154b045582cecf2649fea7b3b9fc6a4bcfbbae2a`。原 panic 已区分两类前置条件失败：13 个顶层测试明确报告 Unix socket 路径超过 SUN_LEN，原 TMPDIR 本身 117 字节；另一项证据文件测试在硬编码 /tmp 写入超过 8 MiB 的原 fixture 时报告 errno 122 配额耗尽。短任务目录和尊重短 TMPDIR 的测试 helper 后继分别修复，不修改 19 个原 fixture 和其他 13 个测试；该 FAIL 不改写已完成的局部联合事实，也不能被它覆盖。

后继 119f 仅改变 Linux 测试 `temporary()`：在配置临时目录的编码长度不超过 64 字节时使用它，否则保留原 /tmp 路径；正常 ledger 只更新该文件的字节数、摘要和来源总摘要。独立审查确认 helper 外全部字节、23 个测试和 19 项 fixture 不变，原大输入仍为 8,392,715 字节。新任务自有短目录通过原大输入写读和 socket bind 预检；路径长度上界也按锁定 tempfile 的实际 6 字符随机名核对。此后继的 5,365 文件来源为 `c65c81cea09c40219892b5cd5f0e92585c1605779aa0360d8d5413d3dfbfbce5`，原完整两配置命令已在独立作业 `1a26f72cead-10ced-13986` 启动，保留 debug profile、单线程、零重试和 9,000 秒外层预算。构建缓存仅复用正常 Cargo 已建依赖，修改输入正常重编。第一配置 all-features 已通过：2,781 PASS、0 FAIL、46 原 skip；测试阶段 360.394 秒、整命令含构建 1,296.987 秒。原日志 419,393 字节、SHA256 `98c779b669e1fa829498dab57a15d905e07c9f48073067c4b8957f7cf32bcdce`，5,365 源文件前后同一摘要。原 no-default 随后完成：2,736 PASS、0 FAIL、34 原 skip，测试阶段 366.911 秒、整命令含构建 1,254.930 秒；原日志 414,271 字节，SHA256 `cf35fb1c96d123913c4b2cc0db63402da58dc5c941d9fc695b717302a5ebdee2`。唯一原作业终态 succeeded/0、输出完整、无重试/超时/取消，完整两配置共 2,554.488 秒，5,365 来源前后不变。根审计读回完整最终报告和原终态；报告 6,835 字节，SHA256 `ae0b45bf8410e7d4ca031269e7b40a8e5585de24eabd03328e64b4b80c7c931d`。这关闭本机原 Rust 两配置门，不替代 119f 的官方 exact-head、prospective-merge 和联合门。[两文件修复](https://github.com/TrillionniumFoundation/hepta-runtime/commit/119f8f8ee173f1142f689e028a717f79f25ab121)、[本机完整原件、两日志和来源清单](https://github.com/TrillionniumFoundation/hepta-runtime/tree/5ae12cc9822bccc1f36c856cfb28179548a6b7f3/docs/audits/runtime-full-rust-119f-20261213-38b4)。

已有一次独立新上下文实验：任务未给 HIA 文法或程序，Agent 依靠工具完成 ((x XOR 90)+17) mod 256。记录为 743 秒、53 次工具调用、1 个候选、零重置。独立消费者使用原已签发产物，检查全部 256 个 u8 输入、5 个证明义务、1,024 次完整 RAX 观察，没有重新编译或链接。它证明发现机制在一个任务上有效；没有证明模型此前完全不懂 HIA、所有 Agent 都能普遍掌握，或成本已经合算。模型 token 和费用数据不完整。

证据：[B04 原六门与真实合并](https://github.com/TrillionniumFoundation/hepta-runtime/blob/2faa24dd60fd99df9b274ee7214af51f02bb5122/docs/audit/2026-12-13-hia-b04-original-ci-terminal-26cc-748/qualification.json)、[历史新上下文实验](https://github.com/TrillionniumFoundation/Hepta/tree/4eb5d1242f49745f5bceb2134e2db5f189952478/docs/audit/evidence/fresh-agent-890-677)。发现与调用机制见 [MCP 官方 tools 规范](https://modelcontextprotocol.io/specification/2025-11-25/server/tools)。

### 119f 原完整官方门与 69d 取证顺序修复

119f 的原正式 Rust run `49111542192` 两 job 全成功。exact-head all-features/no-default 测试阶段分别为 284.810 / 282.364 秒，prospective-merge 分别为 275.793 / 269.878 秒；两条各为 2,781 / 2,736 PASS，保留 46 / 34 原 skip。实际合并 `21099b0d` 的完整 tree 与 119f 相同；原 release image SHA256 为 `37d2b693d3eb975ea2ab0692e8230267732b04329940254b80577d6a3b5967a3`。全部原日志文本压缩保留为 508,411 字节 ZIP，SHA256 `0393a81c22c85872b99c0f793fc94c0ba98c54e09e1c0956cefd13238d6fb4da`；根审计解读全部成员并核 CRC、字节数和 SHA。[完整原日志与复核](evidence/runtime-119f-full-official-ci-49111542192/README.md)。

audited integration 是另一条实际失败的原门，不被上述成功覆盖。它保留 91,910,561 字节原 artifact、2,514 个成员，原完整 JSON 报告为 120,794,347 字节；Runtime 审计者完成全部 CRC 与报告读取，根审计读取完整 job log 和完整失败/time-line 投影。69d 只修正验收器的证据导出顺序：先完成同一 60 秒 context 的原业务请求及原 key replay，再导出 client 证据；既有只读 context 时钟观察器未改变，原 490 条 require 调用的 AST 与出现次数完全一致，其他 59 个顶层定义未变。失败请求仍写入原 calls 日志，顶层 HOLD、清理和最终保存路径保留。两个新增控制从真实 main 的 AST 执行原请求片段，分别验证两目标的 core/proof 顺序以及错误 budget 拒绝不会换 context 继续。

这是一项具体的宏观工具调用顺序修复，还不是 NDU 自动学到该策略、机器码性能提升或新 MCP 门通过的证据。69d 自己的原正式门仍须独立完成。[两文件后继](https://github.com/TrillionniumFoundation/hepta-runtime/commit/69d7412cb5fac032188ea0f1784979a8c0f8ffa5)。

## 四、完全 contextual、AI native 优化是否成立

可以把“选择什么变换、为什么值得做”的决策交给 Agent，让后端执行显式、确定性的计划。Agent 可以根据工作负载提出算法替换、循环调整、融合、数据布局、向量化、寄存器分配或指令选择，再由验证与测量决定采用。

即使取消传统编译器的启发式盈利性优化，语义检查、布局、编码、ABI 适配和重定位仍需确定性程序完成。将这些职责也交给自由文本猜测，不会消除实现风险。关键是每次变换和后端选择可见、可复现、可检验。

当前实现也不是“所有优化决定已经只由上下文 Agent 完成”。例如 ce6 的 A64 compact profile 仍由实际 HIA 编译器选择较短的 MOVZ/MOVN 常量序列和适用的内存寻址形式；这些是公开、可检查的局部代码生成规则。Agent 编写或修改这些规则，与运行时每次指令选择都由 Agent 提交，是不同的所有权。可以把固定规则保留为明确后端契约，并让工作负载相关变换由 Agent 提交；若要求连局部选择也完全显式，则还须扩大 machine-plan 接口及其验证范围。[实际 compact 选择策略](https://github.com/TrillionniumFoundation/Hepta/blob/ce6da18ea09206692bcc4c7b38050ef2cbe975e5/docs/HIA_AARCH64_COMPACT_PROFILE.md)。

“Agent 完成全局优化”和“汇编器自动全局优化”是不同职责分配。不能同时把“汇编器不优化”和“汇编器已经自动全局最优”当作完成标准。清晰方案是 Agent 提交显式决策，后端检查计划并编码，独立检查器验证最终产物，测量决定收益。

还须区分三层关系：

1. 最终机器码是否实现提交的 Core。
2. 变换后的 Core 是否保留原程序要求的行为。
3. 原程序规格是否表达用户真正想要的结果。

只证明第一层不能推出另外两层。涉及 I/O、并发、浮点或设备状态时尤其如此。

## 五、NDU 能否通过宏观行为优化代码

原则上可以。宏观决策包括选择优化哪个热点、投入多少搜索预算、选择什么候选族、何时复用已绑定来源的证明或构建、如何分配设备和并行工作、何时停止无收益搜索，以及何时回滚。改善这些行为，有机会减少完整研发与部署成本。

必须分别测量两类收益：Agent 少走弯路、少重复取证所节省的总任务成本，以及最终机器码在实际负载上的运行收益。本轮把只读证据导出移到业务生命周期之后，改善了原上下文预算内的采用与回滚；这是审计发现并修正的调度问题，没有证据表明它由 NDU 自动产生，也不能据此声称机器码变快。

当前有限候选和策略桥接，不能等同于已经训练出有效宏观动力学。已审查的声明仍将 learned_macro_dynamics、recursive_utility_evaluated 等保留为 false，没有建立 NDU 总体净收益。手工改善 leaf 编码也不是 NDU 自动带来收益的证据。

具体到 ac8，宏观控制器接收调用方提供的最多 16 个有限计划，以“剩余预测成本 + 不确定度”作为保守成本，扣除已发生和控制器本次成本，并检查 token 与时间 allowance。`ordinary_plan_selection()` 已能对这组完全披露的单目标计划精确求最小值；该版 NDU native bridge 使用同一供应成本和同一候选池，缺少额外的决策信息。因此，不能要求重复这个标量排序实验直到必然证明 NDU 胜出。[普通与 NDU 的实际策略](https://github.com/TrillionniumFoundation/Hepta/blob/ac8d09cc80808d2e6bbbe22e47b9f6d0f0426db6/hepta/hia_agent_macro_policy.py)。

仓库保留的历史 64 对同池实验给出负面观察：64 对均选相同候选，当时的 native NDU 在每对都更慢，普通控制器总计约 4.46 ms，NDU 约 938.92 ms。这是此前固定源码、共享 Linux 宿主上的机制成本记录，本轮只复核报告文本，并未重新取得全部历史原始包或重新执行；不能写成 ac8 新测量，也不能外推成所有 NDU 问题都无价值。尤其不能把旧 Rust bridge 的耗时移植成 ce6 HIA evaluator 的新性能结果。[历史同池完整记录](https://github.com/TrillionniumFoundation/Hepta/blob/ac8d09cc80808d2e6bbbe22e47b9f6d0f0426db6/docs/HIA_NDU_SCALAR_CONTROL_RESULTS_20261108.md)。

更大的 ce6 分支已将 evaluator 实现身份明确改为 HIA：实际入口 `hepta.hia.ndu_evaluator.v1` 选择随包的原生 ELF 与固定构建记录，独立 Rust 实现保留为 reference 身份，不能再称这一路只是 Rust bridge。它有 Linux x86-64 one-shot 与持续 framed stdio 的历史组件资格；记录两次原生重建与合格映像一致，重建子进程中没有 Python/Rust 或外部汇编器/链接器。这里核对的是保留记录与当前源码身份声明，不是本轮重新运行该历史组件。[实际接纳代码](https://github.com/TrillionniumFoundation/Hepta/blob/ce6da18ea09206692bcc4c7b38050ef2cbe975e5/hepta/hia_ndu_evaluator_native.py)、[组件原资格](https://github.com/TrillionniumFoundation/Hepta/blob/ce6da18ea09206692bcc4c7b38050ef2cbe975e5/docs/HIA_NATIVE_NDU_EVALUATOR_QUALIFICATION.json)。

ce6 也已有完整 NDU rank 入口，以及 HIA 所有的 full-cost 算术、cost-ledger 控制和 evaluation 控制。实际 full-cost 调用会选择显式 manifest 或默认原生包映像，再调用 HIA 的 arm/decide；评估和账本则由 HIA 控制分支、循环和 foreign effects 的顺序，所选互操作入口仍保留相应宿主接口。ce6 的 rank 构建记录只授予当时严格构造组件的观察范围，没有转移历史 semantic、cold、release、安装或 Worker 资格。[实际 full-cost 选择](https://github.com/TrillionniumFoundation/Hepta/blob/ce6da18ea09206692bcc4c7b38050ef2cbe975e5/hepta/hia_full_cost_gate.py)、[原生 evaluation](https://github.com/TrillionniumFoundation/Hepta/blob/ce6da18ea09206692bcc4c7b38050ef2cbe975e5/hepta/hia_evaluation_native.py)、[rank 当前资格边界](https://github.com/TrillionniumFoundation/Hepta/blob/ce6da18ea09206692bcc4c7b38050ef2cbe975e5/docs/HIA_NATIVE_NDU_RANK_BUILD.json)。

下一轮宏观实验的首要工作是补齐每次原始 provider/tool 尝试的身份、耗时和可取得的 usage，保留失败与未知成本；随后固定任务、预算、成功标准和训练/保留集，与 ordinary/greedy 等基线比较。控制器开销、搜索、证明、构建和部署作为一次性成本，代码执行作为重复成本，按明确的使用次数或服务周期摊销。没有这些观测时，继续对同一组已完全披露的标量成本排序，不能制造新的宏观收益证据。

原生化与宏观有效性是两项验收。ce6 的宏观策略源与 ac8 相同，仍使用有限供应成本，并明确没有 learned macro dynamics 或 recursive utility。Full-cost 的算术结果也保持 `input_observations_authenticated=false`、`production_activation_allowed=false`、`future_workload_benefit_proved=false`；它会算账，不会凭数字自动认证真实任务或授权采用。这些边界不因实现语言换为 HIA 而消失。[ce6 宏观发现说明](https://github.com/TrillionniumFoundation/Hepta/blob/ce6da18ea09206692bcc4c7b38050ef2cbe975e5/hepta/hia_agent_macro_discovery.py)。

另一个保留的真实 provider 四组、八任务 campaign 中，Fixed/Greedy/Ordinary/NDU 的正确任务数分别为 2/7/6/7，均未完成各自全部八任务。相对失败 Fixed 的约 17 秒原始差额不能计为合格收益；完整比较保持 HOLD。有限策略参数学习与 holdout 代码也确实存在，但不等于学习出通用 agent 宏观动态或改变 LLM 权重。[历史强控制说明](https://github.com/TrillionniumFoundation/Hepta/blob/ac8d09cc80808d2e6bbbe22e47b9f6d0f0426db6/docs/HIA_NDU_STRONG_CONTROL_20261107.md)。本轮修正了其中引用仓库未附带输入却声称可直接复现的文档：现在明确须先取得并核验独立保留的原 comparison，未编造文件或成功结果。

ac8 的宏观建议通过 discovery 中的 CLI 指南提供，`mcp_tool_registered=false`；建议不直接执行，也不获得采用权限。调用方的宏观成本 ledger 只是其提交的 allowance 记录，实际工具另以服务端持久化 context 的创建时刻执行不可续期的原 deadline。两者不能混淆。回滚也只切换未来调用版本，不撤销过去已经发生的 I/O 或写入。[发现与责任划分](https://github.com/TrillionniumFoundation/Hepta/blob/ac8d09cc80808d2e6bbbe22e47b9f6d0f0426db6/hepta/hia_agent_macro_discovery.py)、[实际 deadline、采用与回滚](https://github.com/TrillionniumFoundation/Hepta/blob/ac8d09cc80808d2e6bbbe22e47b9f6d0f0426db6/hepta/hia_agent_service.py)。

验收应计算完整成本：实际收益期内的总执行节省，应超过搜索、模型、证明、构建、测量、采用，以及失败和回滚成本。用统一时间或费用单位表示：

$$
N\,(C_{\text{baseline}}-C_{\text{candidate}})>C_{\text{search}}+C_{\text{model}}+C_{\text{proof}}+C_{\text{build}}+C_{\text{measure}}+C_{\text{adopt}}+C_{\text{fail/rollback}}.
$$

各项必须使用同一口径，预先声明使用量或收益期。未知费用不能按零计。

当前执行闭环已测试在外部成本不完整时拒绝“已获净收益”的采用条件。不能为了报告成功而移除它。下一阶段应固定同一组真实任务、普通策略与 NDU 策略、相同预算和停止规则，保留全部候选及失败，再比较正确性、端到端时间、能耗或货币成本。单个更小的内核运行时间不足以关闭这个 blocker。

本轮调整客户端证据导出顺序，在不改机器码和原预算的情况下恢复了采用/回滚流程，正是“宏观行为会影响整体完成率”的具体例子。这一调整由本次审计明确设计，没有 NDU 自动学习或选择该策略的记录，不能把它记成 NDU 的实测收益，也不能称为目标程序本身的加速。

## 六、形式化 verifier、绝对安全与 Rust 比较

**可以提供明确模型和前提下的强保证；无法给出无条件的绝对安全承诺。**

有限机器检查的 5 个义务包括：调用者前提可满足；不存在所建模的越界访问；ABI 状态保持；限定程序终止；机器返回/中止行为符合 Core。通常为前提检查 SAT，加 4 个反例查询 UNSAT。前提 SAT 用于排除“假设不可能满足，所以任何结论都成立”的空证明。

一般 x86-64 有限 checker 与更窄的 leaf 执行范围不能混为一体。前者仍受无环控制流、函数/块/操作数量、参数和缓冲区等限制；leaf 又限定为纯 u8 单块。约 8,000 操作的自举编译器，不在 64 操作 checker 的完整覆盖范围内。

ARM 对象 checker 当前进一步限定为单函数、单块、最多 6 个 u8/u32/u64 参数、单结果、最多 64 个 const/add.wrap/sub.wrap/mul.wrap 操作。它要求调用者提供有效、私有、不回绕的 576 字节栈区间、对齐 SP 与有效 LR。实际源码明确 `final_image_checked=False`、`loaded_image_checked=False`，给定对象的结论不能被改写成最终映像和装载器已证明。下一步先把有限 ARM 证明接入执行前准入，再建立实际 decoder/Core 求值/机器转移与形式模型的对应关系，最后按明确假设组合调用、链接和装载关系。[对象绑定](https://github.com/TrillionniumFoundation/Hepta/blob/7e9761f656f1ebb271f60927faa6514afbc70fcd/hepta/hia_arm64_object_format.py)、[检查器前提与范围](https://github.com/TrillionniumFoundation/Hepta/blob/7e9761f656f1ebb271f60927faa6514afbc70fcd/hepta/hia_arm64_object_validation.py)。

信任基础仍包括 Core、指令和对象格式的语义模型，检查器实现，Z3，调用者关于内存有效性及生命周期的前提，以及装载器、OS 和硬件。最终字节验证可减少对生产编译器的信任，却会把相应信任转移到检查器及模型。当前没有完成检查器自身的机器检验证明，也没有证明整个 HIA、所有 OS 行为、并发故障、侧信道或硬件故障。ARM 候选的原 formal CI 另有 114 个 Lean kernel-checked 抽象模型定理，但它们没有自动建立 Python decoder、实际 emitter、装载器或整个编译器实现与模型的端到端精化关系。[原审查与完整 CI 日志](https://github.com/TrillionniumFoundation/Hepta/tree/2ff6e331929f9c2ed7350924402d05f1124b16bb/docs/audit/evidence/arm-native-e857745f)。

核对对象、链接产物和实际加载 RX 字节，并检查完整返回寄存器，可以关闭部分“证明 A 却执行 B”的缺口。进程所有权、回收和 sealed memfd 也有价值；它们不自动构成完整安全沙箱，仓库对此仍有明确 false 声明。

| 保证 | 普通 Rust 的常见保证 | HIA 当前可主张的范围 |
| --- | --- | --- |
| 所有权、借用与内存约束 | 类型与借用系统提供语言约束，unsafe/FFI 另有责任 | 有资源检查，尚无整个语言实现的健全性证明 |
| 业务功能正确性 | 普通类型检查通常不证明完整业务规格 | 对进入有限 checker 的程序，可证明指定 Core 与最终字节的性质 |
| 实际字节与已证明主体一致 | 不能只由源级类型检查推出 | 部分路径有最终字节及实际加载字节核对 |
| 全系统安全、所有设备 | 需要系统、依赖和部署层证据 | 同样需要，当前未完成 |

可以追求“某个固定组件在给定前提下，比普通 Rust 类型检查具有更多功能正确性证据”。不能据此宣布整个 HIA 已全面比 Rust 安全。Rust 也有 [Verus](https://verus-lang.github.io/verus/guide/) 与 [Kani](https://model-checking.github.io/kani/)；公平比较应允许同等级工具，并声明各自覆盖范围。

编译器错误是实际风险，更小的汇编器仍可能编码错误。透明确定性后端、独立最终产物验证、可复现/多样化构建和小型证明检查内核可共同降低风险。[CompCert](https://compcert.org/man/manual001.html) 展示了机器检验编译正确性的路线；[seL4 的证明假设](https://sel4.systems/Verification/assumptions.html) 说明强形式化结果仍需保留硬件和系统接口前提。

[LLVM](https://llvm.org/) 本身是开源工具链，公开 IR、优化器与代码生成文档，不能把它一概当作不可审计的黑盒。HIA 方案的可取之处是让具体优化决策和最终字节验证更明确，但仍须验证自己的实现。CompCert 的核心保证从前端之后的 C 抽象语法树到汇编抽象语法树，汇编与链接还处在该核心定理之外；这也说明比较工具链时必须标清证明的起点、终点与外围假设。

### 缩小可信边界的具体路线

可采用 proof-carrying code 的职责划分：Agent 和优化生产器提交机器码及性质证书，独立的小型检查器依据声明的机器语义、安全策略与运行前提验证证书。CMU 的原始 PCC 项目明确讨论了这种不信任代码生产者、消费方检查证明的设计。它允许已静态证明的性质避免重复动态检查；环境前提、动态输入与没有证明的性质仍必须处理。该路线适合 HIA，但本仓当前有限对象证明尚不等于完整生产加载器已经实现这一闭环。[PCC 原始项目](https://www.cs.cmu.edu/~fox/pcc.html)。

另应把“自举固定点”与“源码对应性”分开。当前 B1=B2=B3 与源变更因果控制支持声明的自举事实；仅靠同一编译器链不能排除同源继承的错误。Diverse Double-Compiling 可在明确的独立性、可信执行和语义假设下增强二进制与源码对应的证据，本轮没有实现或运行 DDC。它同样不证明源码满足所有安全目标。[DDC 原作者资料](https://dwheeler.com/trusting-trust/)。

## 七、机器码性能是否能超过 Rust 和 C++

某个算法、布局或热点可以超过某个 Rust/C++ 实现。语言或汇编器无法保证在所有程序、设备和输入上严格更快；对于已经相同的最优机器指令序列，不能仅凭语言名称再获得严格优势。

保留的固定调用协议微基准支持以下结论：

| 路径 | 中位时间/调用 | 对 C++/Rust 的观察 |
| --- | ---: | --- |
| canonical add | 约 3.015 ns | 耗时约为基线的 2.01 倍 |
| canonical mul | 约 2.838 ns | 耗时约为基线的 1.87 倍 |
| 显式 leaf v1 | 约 1.520 ns | 接近基线，未确认优势 |
| 显式 leaf v2 | 约 1.521 ns | 接近基线，未确认优势 |

比较固定于 c9f3ca80 源码，使用 GCC 15.2 -O3/LTO 与 rustc 1.100 优化/LTO，31 个配对轮次、每轮每变体 200 万调用。leaf 对 C++ 和 Rust 的比值 95% 区间均包含 1。它说明显式 leaf 消除了这个极小函数上明显的额外代价，没有证明普遍超过 Rust/C++。

还有 ABI 范围差别：HIA 额外检查完整 RAX 的零扩展，而 C/Rust 的窄 u8 ABI 不要求同样的高位保证。因此不能把本实验称为双方所有 ABI 保证完全相同的严格排名；下一次比较应把这一点也统一。

机器未独占保留、频率未受控；该外部函数调用基准不覆盖整程序算法、内存、分支、SIMD、并发、I/O，也不含模型搜索、证明和部署成本。结果属于当时的宿主 leaf API，不能改标为新 ac8 原生生产器的性能复测。

新路径的正确性与直接机器码生产已有实际验证。最终性能仍须在共同版本上冻结基线与调用者后测量。原始资料见[匹配 leaf 基准](https://github.com/TrillionniumFoundation/Hepta/tree/25c565627d74893583af8048899df6dd1330dd0a/docs/evidence/hia-audit-20261211/leaf-affine)。

## 八、一份 HIA 源码能否覆盖局域网电脑和手机

应把目标定义为：同一份可移植 Core，在每个设备选择匹配 ISA、ABI、对象格式和系统接口的后端，产生不同二进制。局域网提供发现、传输和任务协调，不能抹去这些差别。

历史冻结 89028d51 的三平台实验，共用 11 个 Core 程序与 22 个输入/用例文件。Linux x86-64、Mac ARM64、Android ARM64 各实际执行 868 次，共 2,604 次，结果与独立整数参考一致。这是有限整数程序的跨平台运行证据，不是整个 HIA 在所有设备上的兼容证明。

| 平台 | 已有实证 | 仍须补齐 |
| --- | --- | --- |
| Linux x86-64 | 直接机器码、自举、有限共享库执行、已合入的 MCP 生命周期；新 leaf 本机门已过 | 当前官方完整门与最终发布、安装资格、全产品 HIA 闭环 |
| macOS ARM64 | 有限标量对象和真实执行；对象 checker 新资格；ce6 保留 Darwin 编译器固定点、Mach-O 和构建接纳组件的历史记录 | 当前同源完整 cold、普通安装、全语言/ABI、Worker/MCP 与发布路径共同资格 |
| Android ARM64 | 有限整数函数实机执行；ce6 另保留有限编译器/packer 自举和较宽 Core 真机记录 | 当前同源完整手机运行时、普通安装、应用交付、权限及长驻服务路径 |
| Linux AArch64 | 另有较宽直接对象路径及 34 组编码、467 个 QEMU 用例 | 宽 profile 物理机器执行、完整发布资格 |
| Windows | 不能凭 x86-64 指令相同判断支持 | PE/COFF、Win64 ABI、装载、异常与系统接口 |
| iOS | 尚无本报告绑定的 iOS 交付资格 | macOS 对象实验不覆盖 iOS 应用部署与运行 |
| GPU / Hexagon NPU | CPU 机器码资格不能转移给加速器 | 独立指令/图表示、驱动或 SDK、设备执行与验证 |

Mac 历史实验观察了 X0、保留寄存器、SP、栈对齐和实际加载字节；Android 那次实验没有观察实际映射权限，也未因此取得完整 Bionic/JNI 应用或手机 MCP 资格。较宽的 Linux AArch64 QEMU 记录不能换算为宽 profile 的真实手机执行。原范围和工件摘要见[冻结三平台记录](https://github.com/TrillionniumFoundation/Hepta/blob/4eb5d1242f49745f5bceb2134e2db5f189952478/docs/audit/HIA_ARCHITECTURE_AUDIT_20261211_38B4.json)。

7b39b048 补上独立环节：Linux 与 Mac 两宿主各通过 6 项控制、macOS/Android 两种目标对象的实际 CLI 验证，每对象 5 个证明义务，原 15 秒 owner 预算及回收条件保留。该组没有执行所提供 ARM 机器码，应归为对象检查器资格。[双宿主摘要](https://github.com/TrillionniumFoundation/Hepta/blob/48a5c38039c032f5a42c908008bfb686dd15cba1/docs/audit/evidence/arm64-object-cli-hosts-7b39b048/SUMMARY.json)。

全仓还存在 ARM 原生候选 e857745f / PR #1298，含 HIA 编写的 A64 编码、对象容器、标量降级、数据打包，以及 Core/JSON/MCP 组合。它没有合入当前 main。精确 e857 的原两条 Core、两条 formal 和 NDU 共 7 个 job 已成功，六个新增原生测试门分别为 15/15/18/6/9/7 项。这支持实际 HIA byte-owner 实现及有限组合；其生成组件运行于 Linux x86-64，输出 ARM64 object，不能据此宣称 ARM 宿主的全编译器已自举或 Rust Runtime 已配对通过。其公开 proof CLI 与 Agent 适配器的非 Linux 显式环境拒绝缺陷，已由下述 837f 后继独立修复和重新验收。[ARM 独立审计](https://github.com/TrillionniumFoundation/Hepta/blob/2ff6e331929f9c2ed7350924402d05f1124b16bb/docs/audit/evidence/arm-native-e857745f/ARM_NATIVE_AUDIT.md)。审计不能把“主线尚未资格”写成“整仓没有这些源码”，也不能把存在源码写成已完整交付。

公开 proof CLI 和 Agent 适配器的跨宿主缺陷已在 `837f4285` 修复：继承环境调用保留了非 Linux capture 的原拒绝政策，并将实际 Darwin/Windows helper 纳入精确 owner 身份；未知角色、丢失或篡改 helper 均被拒绝。新 Linux 原 CLI 21 项和 adapter 12 项、Mac focused 6 项和两个目标的实际 CLI、Mac adapter 12 项均通过且零 skip；两宿主 3,231 源文件前后摘要一致。原 15 秒 + 3 秒回收预算保留。该组是给定对象的证明资格，没有执行所提供 ARM 机器码；它不授予 Windows 执行、最终链接/加载字节或 cold 资格，后续新 classic cold 另述。[新修复及完整保留证据](https://github.com/TrillionniumFoundation/Hepta/tree/585b1a1fdc84ffeeec31ded1f7eb2734e1350ccd/docs/audit/evidence/arm64-cli-adapter-837f4285)。

上述 proof/adapter 公开快照之后，又对精确 `837f4285` 单独执行了新的 Linux classic cold。原作业 `1a26ea89dc0-10ced-12bcf` 成功退出；11 项外层和 5,049 项内部检查全部通过，80.595 秒，原 180+3 预算不变。3,231 源文件前后保持相同；B1/B2/B3 均为 `9f5b9d548974b60156912bc56a9660a62a87b8021f8be3db305ad99d0c0e9c3e`，修改源的 M1 不同、M2=M3。根审计独立确认原作业终态和 122,328 字节 cold 报告身份，SHA256 为 `595f9cf44960d6241b299c0ef3d203fc3ca7a87cb57c767b08a221381af2ea2a`。这取得新源码自身的 classic cold 依据；没有重复已通过的 CLI/adapter 门，也没有宣称整个 ARM 目标链或官方 CI 已通过。[新 cold 原始结果与全部命名检查](https://github.com/TrillionniumFoundation/Hepta/tree/a4f4ed05948411fdc0b62e6fbbafcc25dbe41cb5/docs/audit/evidence/arm64-cli-adapter-837f4285/cold-v1)。33.6 MB 内部完整观察原件保留并给出哈希，未声称全部已公开。

e857 原 CI 约 875 MB 工件的历史边界仍保留：本轮只核对其元数据，没有取回并逐个复核原 22 个 retained 对象；837 的早期两个 Mac proof fixture 也不替代这些历史原件。随后本轮从精确 837 源码另外生产并消费了新的一组对象，结论只属于下述新来源。[旧归档的审计边界](https://github.com/TrillionniumFoundation/Hepta/blob/2ff6e331929f9c2ed7350924402d05f1124b16bb/docs/audit/evidence/arm-native-e857745f/ARM_NATIVE_AUDIT.md)。

### 837 新对象的两台真机资格

以同一 `837f4285` / tree `a776963e320ae41b522c78125d241a101bed17a2` 和上述新 cold 的 B3 为固定来源，Linux x86-64 上实际运行 JSON decode、canonicalize、Core admission、scalar packet、ARM lowering、object container 六个 HIA 组件，为 macOS/Android 各生产 11 个对象。两个目标的原 180+3 秒 owner 均成功退出并完整回收；实际用时约 60.320 秒和 59.974 秒，每目标 135 个 worker 进程。该生产阶段未执行 ARM 目标字节。严格保留包固定全部 22 行、210 个文件及六组件 source/image/compiler pins，manifest SHA256 为 `b3347bb50f6edc4117d60e4790f82dea9a6af413674f86ce10a7cb28c849e287`。[新生产摘要与完整二进制保留包](evidence/arm64-six-owner-837f4285/README.md)。

随后 Mac ARM64 和 Android ARM64 真实消费者分别在原 90 秒、240 秒整体预算内完成 11 个程序、868 次函数调用，共 1,736 次，所有完整 X0 结果与独立整数参考一致。原 summary SHA256 分别为 `9141f1dc42d132da1823823c68989253608f7ae23732c8d0fca8fc2bde1795ee`、`8ce41afdcf1ef4e3cf731725c2efe2607bdf6acbb130e6e90a659e97e9714a99`。两台均绑定对象、最终链接函数和加载前后字节，观察 x18、x19–x29、SP 恢复和对齐，并核对 3,231 文件来源前后不变。Mac 观察到执行前后 RX 映射；Android 未观察实际映射权限，仅核对 ELF 段声明，不能借用 Mac 的结论。[Mac 原摘要](evidence/arm64-six-owner-837f4285/PUBLIC_MAC_SUMMARY.json)、[Android 原摘要](evidence/arm64-six-owner-837f4285/PUBLIC_ANDROID_SUMMARY.json)、[根审计独立复核](evidence/arm64-six-owner-837f4285/ROOT_PLATFORM_REVIEW.json)。

Android v1 原作业在 compile-assembly 阶段因 `/tmp` 用户配额不足失败，目标程序调用数为零；原 FAIL、诊断和后继 v2 都已保留。只把 TMPDIR 移到独占任务目录后，探针成功，独立 v2 以原 240 秒预算（包含 45 秒清理预留）通过并确认设备目录清理；没有修改源码、消费者或延长预算。Mac 与 Android 整体观察分别约 3.290 秒、3.192 秒，这些值不是性能基准。

因此，**精确 837 新生产的有限 ARM 对象缺少真机绑定消费记录这一项已闭合**。旧 e857 原归档仍未恢复，当时尚未产生的 ac8 + 837 共同树需要自己的同源资格和 Runtime 配对；本报告顶部单列的后续 7e × 40ae 已取得本机联合 PASS；本组不授予 ARM 宿主编译器自举、全部 ABI/FP/SIMD、手机应用或整个发布资格，也不替代 supplied-object 形式化检查或官方 CI。

### 大分支中的 ARM 原生宿主能力

ce6 的范围进一步超过上述 e857 候选。它包含 Darwin ARM64 compact 编译器、B1/B2/B3 固定点和实际编码器修改后的 D1/D2/D3 传播控制、HIA Mach-O owner、原生可执行文件 packer、六阶段构建 owner 和回执接纳器。固定点 qualifier 要求真实 Darwin/arm64；其独立 observer 的构建仍使用 `xcrun clang`，与目标 HIA 编译器的代码生成职责分开。六阶段构建也不等于完整 60 阶段 cold 契约。[Darwin 固定点入口](https://github.com/TrillionniumFoundation/Hepta/blob/ce6da18ea09206692bcc4c7b38050ef2cbe975e5/authoring/aarch64_darwin_compact/qualify_darwin_fixedpoint.py)、[当前完整 Mach-O owner 来源](https://github.com/TrillionniumFoundation/Hepta/blob/ce6da18ea09206692bcc4c7b38050ef2cbe975e5/authoring/aarch64_darwin_compact/current_owner_profile.json)。

其中公开的历史 Darwin 回执消费者记录绑定 `12fed63d` 源码：6,198 次完整 buffer 调用，10 接纳、6,188 拒绝，另有 7 个独立原生 CLI 用例。它检查“与可信先前 trace 摘要绑定的六阶段构建回执”，不是由调用方自己提供一对 receipt/hash 就证明 OS 执行真实发生。该记录仍明确 `full_darwin_cold_qualified=false`、`installation_qualified=false`、`whole_native_delivery_qualified=false`。本轮读取完整公开摘要，未重新执行或下载重验其全部原始归档。[不可变历史资格摘要](https://github.com/TrillionniumFoundation/Hepta/blob/ce6da18ea09206692bcc4c7b38050ef2cbe975e5/docs/evidence/hia-native-closure-20261208/aarch64-darwin-cold-admission-403/QUALIFICATION.json)。

Android 也不止有早期标量用例。ce6 的 host4 文档保留指定 Android 真机上 C0/B1/B2/B3、packer P1、变更源链和新程序的历史结果，公开源码重放有 31 次原生调用。compact profile 又保留 974,184 字节编译器在原 1 MiB image/workspace 限额内的物理自编译，以及原 34 个 Core 场景的手机编译和执行记录。初始种子、测试调用者和开发观察者的职责均需保留。这些是不同历史来源的有限组件证据，不能改标为 ce6 新取得的整套资格。[目标自举记录](https://github.com/TrillionniumFoundation/Hepta/blob/ce6da18ea09206692bcc4c7b38050ef2cbe975e5/docs/HIA_AARCH64_TARGET_SELFBOOTSTRAP.md)、[compact profile 与剩余 owner](https://github.com/TrillionniumFoundation/Hepta/blob/ce6da18ea09206692bcc4c7b38050ef2cbe975e5/docs/HIA_AARCH64_COMPACT_PROFILE.md)。

因此下一步是把已实现的 ARM/Darwin 组件接入明确的目标完整 cold 与安装 owner，取得同源、完整产物集合的实际记录。ce6 普通 native wheel 和默认 distribution 仍选择 Linux x86-64；已有 ARM 宿主实验入口并不自动改变默认发行目标。

[Android NDK 官方 ABI 说明](https://developer.android.com/ndk/guides/abis)明确，ABI 包括指令、寄存器、栈、对齐和二进制格式。例如 Android 的 x18 有平台保留用途。相同 ARM64 算术指令不足以证明完整 Android、macOS 或 Linux 兼容。

## 九、下一步工作的验收顺序

优先把真实实现变成共同合格版本。不同分支、机器和时间的成功不能简单相加。

| 优先级 | 工作 | 关闭条件 |
| --- | --- | --- |
| P0 | 收敛共同版本及原完整门 | 7e cold、生产、真机、对象证明及 Runtime 40ae 联合已通过；e2 原完整源码与官方 Core/Formal/NDU 已通过；119f 本机原完整 Rust 两配置已通过，官方 audited 的六组件 ARM 负例预算失败仍须修复，119f 完整 Rust CI 及实际合并树已核；继续69d自己的原MCP门，不移用父版本资格 |
| P0 | 当前来源发布与安装闭环 | 六组件 ARM 共同源生产、双真机绑定和实际 Runtime 安装联合已闭合；完成最终选定源码的 ordinary release/install/rebuild/interface/retirement 与跨仓 pin 配对；旧 e857 未恢复归档的事实保留 |
| P1 | 普通安装与生产升级 | 安装包资源完整、目标设备身份一致；升级、旧租约、回滚、恢复和退役有实际结果 |
| P1 | 模块化 core 与作者工具的整套交付 | c703 已更新源码契约；有限模块、链接、typed workspace、原生 Worker/MCP 已存在。组成同源合格产品，补齐目标所需 ABI/包能力与 HIA 作者工具，逐项迁移宿主职责 |
| P1 | ARM64/Windows 与设备交付 | 真实目标分别验收 ABI、装载、异常、线程和系统接口；GPU/NPU 单列后端 |
| P2 | 扩大形式化覆盖 | 明确语义和假设，扩展必要控制流/内存/调用，加入组合证明或独立可核验证书，缩小并验证 checker 信任基础 |
| P2 | NDU 与整程序性能 | 固定任务、基线、预算和成本口径，计入失败及外部成本，证明正确后比较端到端收益 |

更大原生分支的具体入口、依赖和退出条件已列成[九项可执行 Core 闭环清单](plans/CORE_CLOSURE_PLAN_C703_38B4.md)。最短 Linux 交付链为 ordinary prepare → 匹配的 native cold/post-bootstrap → 普通 native 安装与安装后自重建 → 完整 CLI/Worker/Runtime 接口；随后闭合实际迁移恢复和持久退役。作者治理与通用 Core 功能另有明确责任。已经保留的匹配 nested cold 应直接复用，不能为清单额外重复同一门。

c703 原 cold/发布/安装/已安装自身重建已经由完整原件确认；6e42 的默认 PEP 517 后继也已通过完整 public 入口和原预算。当前继续闭合 A2→B 正式普通准备入口、原生业务的最终集成、固定协议对照样本及 v7 工作区 enum；此前旧内层失败和 native/hosted 来源域判断已明确更正。Windows、iOS、GPU 和 NPU 应各选定明确的目标 profile，再验收对象/ABI、系统接口、普通安装、真实设备执行和恢复。CPU 或 Android 的通过不能代替其他平台的具体门。

“绝对安全”“所有设备”“所有程序严格快于 Rust/C++”需要改写为有范围、假设和可检验指标的要求，不能把不可检验口号当成关闭 blocker 的依据。

旧生产安装仍须单独判断。源码推送、测试通过、PR 合并、设备实际激活是四种不同状态。现有发布不能只因新分支出现或源码数量增长就被删除；应在安装与恢复验收完成后按已验证的退役流程处理。

## 十、审计口径

本报告使用整仓受控文件清单、关键语言/后端/worker/验证/发布路径复核、固定源码真实执行、原始 CI 和工件来源检查。不声称人工逐行阅读了每个历史分支的每个文件，也不以测试数、HIA 文件数或目录名推算迁移完成率。

本轮结果均保留精确源码、原始作业、来源摘要与失败。局部通过不扩大为整个语言证明，本机通过不替代官方完整 CI，旧版本通过不转移给不同源码。后续状态变化应更新当前资格表并引用原始观察，不能覆盖它们。
