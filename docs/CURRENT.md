# HIA：当前源码、实测结果和剩余闭合工作

**HIA 已有独立的类型化抽象汇编、有限直接机器码后端和真实有限自举。整套 Core、后端、作者工具、Agent 服务、证明链与所有设备尚未全部闭环。当前证据不支持无条件绝对安全或普遍快于 Rust/C++。**

[V31 当前架构审计与修复](audit/HIA_ARCHITECTURE_DECISIONS_V31_ZH.md) · [V30 历史快照](audit/HIA_ARCHITECTURE_DECISIONS_V30_ZH.md) · [V28 完整架构论证](audit/HIA_ARCHITECTURE_DECISIONS_V28_ZH.md)

本入口快照：**2026-12-13T22:50:51Z**。各结果绑定实际源码和环境，旧失败与未知状态保留。

## 当前已推产品

| 仓库 | 当前审阅提交 | 当前实际结果 |
| --- | --- | --- |
| Hepta | [e63949f](https://github.com/TrillionniumFoundation/Hepta/commit/e63949fb5030ad5f916a6626dc0ed84a0c02c94c)，tree e11a01f，3303 文件／87596262 B | 官方 Source 与 Formal 成功；Mac ARM64 有限原生验收成功；官方 Native 仍在运行 |
| hepta-runtime | [71cd458](https://github.com/TrillionniumFoundation/hepta-runtime/commit/71cd458a91e8e963c616c0cbe1512ca48743e53d)，tree 7d21164，5365 文件／163535073 B | 修复 Typed MCP 拒绝检查被回读拖到预算过期的问题；本地 Source60 成功，新正式集成运行中 |

Runtime 原 16c run49165432238 真实 HOLD。原机器码发射已经成功，执行请求被 E_HIA_BUDGET 拒绝且无 result，不能据此称执行路由被打开。71cd 保留原四精确拒绝、60000ms、起点、生产守卫、13 次完整回读和重启重放，只移序并改进诊断。新 run49173505100／job151269568351 必须有自己的完整 40 检查与真实成功终态。

## 当前新增实测

| 项目 | 已实际通过 | 具体范围 |
| --- | --- | --- |
| e639 官方 Source | 14 组、826 个不同实际测试 ID，全 ok；最后一组 643／643 | Python3.14.10，原重新生成／差异门也通过；不是新的源码版本资格 |
| e639 官方 Formal | 152 唯一测试全通过，另有 loaded safe-Core 3 用例；114 抽象模型定理经内核检查 | 不能代替实际整套实现到机器码的精化证明 |
| e639 Mac ARM64 | 11 程序／868 用例，完整 3303 文件源图前后一致 | 有限 u8/u32/u64、6 参数／64 操作 profile；不是完整应用或整个 ABI |
| Mac 主审原件复核 | 22 fixture、11 完整 Mach-O 对象、269626 B 原 observer；868 独立 Core／算术结果相等 | 22 份前后加载文本与 22 RX 映射对应；原 product 大报告由辅助审阅者全文核，主审读公开投影 |
| Runtime71cd 本地回归 | 原58＋新增2，共60／60，2.135s | Python3.12.3两文件冻结投影；不转签为新正式 MCP |
| writable borrowed v2 | 20 路径作者实现已严格复核，四处新schema缩短修复；第二隔离任务报告双轮五输出与 Source13 成功 | 主审读取生成原件与新 cold／Native4继续；旧v1及原预算不变 |

[证据索引与主审范围](audit/evidence/v31/root-verification.json) 区分原件、摘要、API 状态和脱敏投影。

## 正在继续关闭

新 writable v2 保留原编译器 f36/f37 正文，增加显式独占可写存储的原生对象链；真实部分写入后 trap、unsigned界限、cast和shift顺序须由新 Native4 证明观察。第一轮30字节schema超过原packed24上限的失败完整保留；只将新v2名称改为24字节，未扩大容量。f121、一般CFG和整套编译器仍开放。

Android 已读到唯一授权目标 Motorola XT2551-3／SM8750／Android16 API36／arm64-v8a。当前链接器准备遭实际 EDQUOT，尚未运行手机11／868。正在处理本任务工具存储，未改变设备设置、UI或账号数据。

后续顺序是当前官方门禁、新v2同源冷启动与原生验收、真实编译器剩余资源／CFG依赖、安装与服务闭环、Android目标执行、Agent/NDU完整净收益、更多目标和最终字节证明链。满足替代验收后再合并主线、移除旧必要实现和整理分支。没有以按小时任务替代持续工作，也未声称全部blocker或40小时执行要求已完成。
