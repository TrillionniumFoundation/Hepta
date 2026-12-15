# 当前 HIA 审计与持续实现

**整体仍为 OPEN。** HIA 已有独立语言语义、直接机器码路径、限定自举和真实 Agent 工具接口。最新完成同源三门验收的产品是 Hepta `1f8f4cc`；Runtime `adfc83b` 已发布并触发自己的 Rust 与共同 MCP 验收。完整 Core 自托管、全语言实现证明、普遍优于 Rust／C++和全部设备交付仍须分别完成。详见[完整审计](audit/HIA_ARCHITECTURE_DECISIONS_V38_ZH.md)与[证据索引](audit/evidence/v38/index.json)。

## 实际提交与结果

| 对象 | 已取得的实际结果 | 边界 |
|---|---|---|
| [Hepta 1f8f4cc](https://github.com/TrillionniumFoundation/Hepta/commit/1f8f4cc5d6eff42dd951c3b09eee404b0c23f13b) | Source 977 个唯一测试、Formal 152 个唯一测试；Native 67 组／1,638 次通过观察／1,515 个不同打印 ID，均无跳过。 | 三个作业原日志已完整复核；Native 两份 ZIP 正文尚未读，不声明全部产物独立复核。 |
| 同一 Hepta 的 cold／language／keyword | cold 11/11，B1=B2=B3，修改源 M1≠M2=M3。language 1,242/1,242；keyword 5,163 nested checks 与五个外层检查通过。 | 分母各自独立，不加到 unittest 数量，不代表全语言自托管。 |
| [Runtime adfc83b](https://github.com/TrillionniumFoundation/hepta-runtime/commit/adfc83befbde4598ca7b1fef492f8ac7b7470304) | 三路径 R2 已推送；新增五个本地 Source 控制通过；固定 Hepta1f8。 | [自身 Rust](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49478581509)与[共同 MCP](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49478581576)已触发，本快照未取得终态。 |
| [Runtime 1073f32](https://github.com/TrillionniumFoundation/hepta-runtime/commit/1073f32b68eb36eb934cd1b437fb0072c898f574) | Source44、两轮正式投影及自身 Rust 已通过；5,713 次 Rust PASS 观察／2,881 个唯一 (binary,id)。 | 46／34 skip 是各模式摘要；旧结果不转授 adfc83b。REA仍229 OPEN／0 qualified。 |

Hepta1f8 的实际树为 `ca3c2d55245b6c03c7db95f53e18710d1a3c9fc3`，3,411 文件／92,569,797 B。Runtimeadfc83b 的实际树为 `9895cfc49d0b51fce0074393d2d9f558279bb24e`，9,758 文件／408,549,032 B；唯一父1073，完整Git叶、父和分支已回读。[Hepta发布](audit/evidence/v38/hepta-1f8-generated-publication.json)、[Runtime发布](audit/evidence/v38/runtime-adfc83-compiler-mcp-publication.json)

## 生产证明接线已经实际运行

CI104 核同次实际 Core、mapping、Lean 与资格报告。positive返回0、两个实际Core变异各返回1；新四桥连接证书接受、导出相等、SSA语义和固定规格。正例六项依赖报告无sorryAx；负例只在原规格与新规格结论出现预期失败，其他连接仍成立。结论覆盖受限u32模型的任意两个输入，未证明Python exporter、机器编码、链接／装载或完整Core。[Root](audit/evidence/v38/ci104-1f8-root-review.json)、[实际qualification](audit/evidence/v38/ci104-selected-originals/qualification.json)、[实际mapping](audit/evidence/v38/ci104-selected-originals/instruction-map.json)

Formal ZIP的大小、SHA256和全部成员CRC已校验；1,315成员中十份实际正文已保存并检查。支持清单780项参与身份检查，不将清单等同于全部运行器二进制正文独立读取。Native大ZIP下载接口本次返回Action failed／UNKNOWN，未取得文件，原因未判定；不重复请求冒充成功。[下载尝试](audit/evidence/v38/ci106-native-artifact-download-attempt.json)

## Agent 入口继续扩展

adfc83b保留原default、Typed、Resource步骤，从同一cold B3准备四个原始v2 owner，新增compiler-owned源码candidate／verify／emit。三份原请求与结果在transport重启后检查复用；完整125函数输入、原预算、artifact与失败清理保留。该profile的执行、采用与回滚仍拒绝，compile-only不等于完整Agent自进化。[R2 Root](audit/evidence/v38/runtime-compiler-source-r2-root-review.json)、[Source5独审](audit/evidence/v38/runtime-compiler-source5-peer.json)

首次Source5因新负控误写Typed字段而5进入／4通过／1失败，记录保留；仅修正字段后同五方法5/5通过。它们使用mock，未执行Native／MCP。三处修改不在373个正式REA投影输入内，family与ledger字节不变；新提交直接运行完整family比较及官方check-mapping。[正式检查覆盖](audit/evidence/v38/runtime-zero-projection-coverage.json)

## 正在合流的下一份源码

最新已读main为`a860309`。CLI／build discovery／最终预算检查与1f8的派发前预算、证书、参考JSON修复已形成合流候选。selected-machine包增加最终ELF字节与证书寄存器模型的第六个SMT查询，保留原五查询和同一期限；真实正例、字节负例与正式工作流已写好，尚未在最终合流提交执行。SUPPORT须由官方生成更新。[主线合流](audit/evidence/v38/main-a860-merge-review.md)、[机器码接线独审](audit/evidence/v38/selected-machine-formal-peer.json)

Source6修正后六项通过仅验证包装器与拒绝控制，不能替代新增真实SMT。新的字节负例在第五查询得到反例后拒绝，第六查询不执行，不能写成“第六查询负例通过”。[Source6 Root](audit/evidence/v38/selected-machine-source6-root-review.json)

## 仍开放的工作

| 目标 | 下一关闭条件 |
|---|---|
| 当前Agent配对 | adfc83b自身Rust与固定1f8共同MCP实际通过，逐profile区分编译、执行和权限。 |
| 最新主线＋机器码证明 | 完整合流、官方生成、自己的Source／Formal／Native；连接同次Lean和六查询原件。 |
| 全Core自托管 | 逐项替代parser、语义检查、lowering、分配、编码、对象／链接和接口；有限固定点不能替代全覆盖。 |
| 更强安全 | 源、模型、最终字节、ABI和装载身份一致，公开Python／求解器／OS／硬件假设。 |
| NDU与性能 | 纳入推理、证明、编译、测试和失败成本，以保留工作负载测宏观净收益。 |
| 全部设备 | 对Linux、macOS、Windows、Android、GPU和NPU逐ISA／ABI／系统接口及实机验收。 |

原97750 cold的6/11与180秒超时仍为失败；新提交通过不改写旧结果。原日志台账106作业／107次请求，CI71两次Transport closed已耗尽；Source12／CI68未知终态不重启，旧Source15未启动。没有全部blocker闭合、绝对安全或40小时持续执行已完成的声明。
