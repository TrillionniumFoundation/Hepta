# 当前 HIA 审计与持续实现

**整体仍为 OPEN。** HIA 已有独立语言语义、直接机器码路径、限定自举和真实 Agent 工具接口。完整 Core 自托管、宿主全部退役、全语言实现证明、普遍优于 Rust／C++及全部设备交付仍需各自验收。详见[完整审计](audit/HIA_ARCHITECTURE_DECISIONS_V38_ZH.md)与[证据索引](audit/evidence/v38/index.json)。

## 当前交付

| 对象 | 本次已完成 | 当前验收边界 |
|---|---|---|
| [Hepta 1f8f4cc](https://github.com/TrillionniumFoundation/Hepta/commit/1f8f4cc5d6eff42dd951c3b09eee404b0c23f13b) | 三项生产修复、旧时钟控制及实际官方 SUPPORT 已推送；3,411文件／92,569,797 B。 | 自身 [Source／Native](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49465719422)与 [Formal](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49465719394)已触发，当前观察为 QUEUED；尚未读终态原日志。 |
| [Runtime 8827066 生成载体](https://github.com/TrillionniumFoundation/hepta-runtime/commit/88270669c1eb00f7a3d8ab82505ed9eab5ffa45b) | 原官方两轮五命令实际全部返回0；64必需原件完整，只有SUPPORT六个源码SHA变化，catalog原字节不变。 | 方法记录15.542086532秒；此生成方法没有Source、Lean、Native、cold或MCP资格。 |
| [Runtime 1073f32](https://github.com/TrillionniumFoundation/hepta-runtime/commit/1073f32b68eb36eb934cd1b437fb0072c898f574) | Source44、两轮正式投影及自身原Rust CI已实际通过；2,879／2,834次Rust PASS，合计5,713观察／2,881唯一(binary,id)。 | skip摘要46／34保留，原日志没有逐项ID；共同HIA MCP仍待配对，generic release MCP不转授compiler-owned。 |
| [Hepta 97750a0](https://github.com/TrillionniumFoundation/Hepta/commit/97750a09f9de5728e8859a57597ae56b42575571) | 自身 Source969／Formal152、有限三代固定点及部分 cold 阶段原件已核。 | 原 cold 总体 6/11、180 秒超时保持。其结果不转授1f8。 |

## 三项修复和一个合流测试修复

**NDU 派发预算。** 在候选、计划摘要、请求与 guard 构造后，派发前再次读取剩余预算；已耗尽则拒绝派发，否则收紧 native 相对时限。真实对照中，新两方法在旧生产代码上得到六项断言失败；修复后两新加四旧方法共六项通过。保留失败成本与原拒绝策略。这是相对时限接口下的修复，尚不构成调度、启动和全部清理的硬端到端期限保证。[Root](audit/evidence/v38/ndu-dispatch-budget-root-review.json)、[独立审阅](audit/evidence/v38/ndu-dispatch-budget-peer.json)

**实际 Core 的证书连接。** 新 exporter 从实际规范化 Core 与实际 mapping 分别生成 SSA 和寄存器证书，保留错误槽位交由 checker 拒绝。原 selected qualifier 增加接受证书、导出相等、SSA 语义和固定规格四个桥。Source9 已实际通过，其中四项既有控制、五项新控制；新四桥等待1f8自身的实际生产Lean调用。不能据此宣布 Python exporter、机器编码或全 Core 已证明。[Root](audit/evidence/v38/selected-certificate-connection-root-review.json)、[独立审阅](audit/evidence/v38/selected-certificate-connection-peer.json)、[实际原件胶囊](audit/evidence/v38/selected-certificate-source9-capsule.json)

**紧凑参考 JSON。** 生产修改仅两个参考结果写入点，保留排序、数值、Unicode 默认行为和单个结尾换行。新旧两项实际 Source 控制通过，覆盖真实写入、消费者、关键字物化和身份摘要；原 VM、worker、完整 wire 与所有检查保持。尚无新 cold 时间测量，不能把原约 52.5 秒前置间隔全部归因于 JSON。[Root](audit/evidence/v38/compact-reference-root-review.json)、[修复索引](audit/evidence/v38/compact-reference-index.json)

**旧时钟 fixture。** 合流独审发现原 helper-identity 方法只提供四个模拟时钟值。实际旧方法进入正文后在最终账本读数处 StopIteration；仅补第五个值 400 后，同一方法通过。22 个源文件和 21 个已加载模块分别接合实际 17b／bf66；生产与原断言不变。首次缺失导入的准备失败独立保留，不混作 StopIteration 证据。[Root](audit/evidence/v38/clock-fixture-root-review.json)、[before](audit/evidence/v38/clock-fixture-before.stderr.txt)、[after](audit/evidence/v38/clock-fixture-after.stderr.txt)

## 本轮实际验收

[CI102 Root](audit/evidence/v38/ci102-runtime1073-root-review.json)与[独立审阅](audit/evidence/v38/ci102-runtime1073-peer.json)核完整原Rust日志：30个实际步骤全部成功，两feature交集2,832、all-only47、no-default-only2。Python34组952观察＝951通过＋1跳过；点状输出不足以声明完整唯一ID。固定Rust1.95.0／nextest0.9.137、fmt／check／clippy、release、JavaScript MCP取消恢复和stderr背压门各自通过。REA仍229 OPEN／0 qualified、raw NOT_REVERIFIED。

[CI103 Root](audit/evidence/v38/ci103-bf66-generation-root-review.json)核64必需名称、31唯一正文／3,603,946 B、四控制pin、十原命令与20份完整流。before完整图精确对应bf66，round1＝round2＝after-generation＝final；20份派生输出正文全部相接。唯一SUPPORT变化严格为六个源码SHA字面，1,202项source identity均接合最终图；其他四派生输出原字节保持。原组清理与leader回收成立，未声称ECHILD或排除全部逃逸后代。

[实际生成发布](audit/evidence/v38/hepta-1f8-generated-publication.json)的唯一父为bf66，真tree为ca3c2d55245b6c03c7db95f53e18710d1a3c9fc3；完整Git树、唯一父和非强制lease推送已回读。它自身的三个正式作业尚待实际结果。

## 后续验收保持原边界

[生成载体](audit/evidence/v38/common-generation-bf66-publication.json)沿用原两轮五命令、600／30／60+3 秒、完整源码重读和全 catalog 字节相等门。五路径以外 9,595 个 Git 叶不变；旧 CI85 的成功不转授本次。[独立审阅](audit/evidence/v38/common-generation-bf66-rebind-peer.json)

实际生成输出已全量核对并形成Hepta1f8，原Source／Formal／Native已触发；当前观察仍为排队。新 selected 证明仍由原 positive 与两个实际 Core 变异、共三次 Lean 调用验收；每次读取旧两项加新四项依赖。其分母与旧 generic40、四个 mapping 负控和 Formal152 分开。[解析口径](audit/evidence/v38/selected-certificate-terminal-review-protocol.md)

现有共同 MCP 流程能够覆盖脚本候选的发现、候选、检查、生成、评估、采用与回滚；Typed／Resource 仍 compile-only，compiler-owned／full-f0 未被该 harness 覆盖。两仓自身门通过后，可复用原流程重绑真实后继；workflow 修改产生的新 Runtime SHA 必须如实记录。[现有方法与最小重绑](audit/evidence/v38/common-mcp-reuse-plan.json)

## 仍开放的目标

| 目标 | 关闭条件 |
|---|---|
| 同源交付与 cold | 1f8自身完整Source／Formal／Native及安装通过；保留原180秒与两worker。 |
| Agent 完整闭环 | 使用真实两仓版本与同一 catalog；逐 profile 分别验收编译、执行、采用、回滚和 owner 生命周期。 |
| 全 Core 自托管 | 每项语言与后端职责有实际能力、拒绝控制及宿主替代记录；有限固定点不能替代全覆盖。 |
| 更强安全保证 | 连接实际输入、数学模型、最终机器字节、ABI、链接和装载，并明确 OS／FFI／硬件假设。 |
| NDU 与性能 | 纳入推理、证明、编译、测试和失败成本，用同预算保留工作负载测净收益。 |
| 全部设备 | 分别验收 Linux、macOS、Windows、Android、GPU和NPU的目标、系统接口及实际设备行为。 |

历史 b9ad 的 generic SSA40 已实际通过；它证明受限 checker 接受后的 SSA／register 语义，不替代新生产接线的运行。历史 Runtimec55＋Hepta2f 的两个固定输入保持原两秒门结果，也不外推到任意输入。原日志台账为103作业／104次请求；CI71两次 Transport closed 已耗尽，旧 Source12／CI68 未知终态不重启。没有全部 blocker 闭合、绝对安全或40小时连续执行已经完成的结论。
