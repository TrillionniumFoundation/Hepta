# 固定 Core / Runtime 组合的实际资格记录

当前发布候选是 Core `a84635314c9b3514eb50dab9bb1456e569083fcc` 与 Runtime `0aaebb4b87cecaf46144410fe820bedca4f56867`。Runtime 的唯一父提交是 `7f2606377aacf4e88a793d65d3cbf99c75b39b79`，完整树是 `1f8d88c9e4ef98a9bd4af23a4d53d64ee227a20f`。

## 已完成的原始资格

| 项目 | 实际结果 | 原始证据 |
| --- | --- | --- |
| Core 六条 formal jobs | 同一 Core 在 ROG 原命令全部通过；GitHub 同 head 六个 jobs 也全部成功 | [formal 53018607908](https://github.com/TrillionniumFoundation/Hepta/actions/runs/53018607908)，完整 jobs 与四份 kernel report |
| Core module MCP | 实际 Python 3.14.10；原 cold 180 秒/+3、8 项 Typed/installed Worker、1 项 CompletePipeline restart 全通过 | [module MCP 53018607891](https://github.com/TrillionniumFoundation/Hepta/actions/runs/53018607891)，完整原 job log |
| Runtime 当前源码配对 | 16 个原生成器、119 项契约控制、195 项配对控制通过；原 3×180/+3/570 预算保持 | Runtime root review `d768305486fce04059b1cf929841708828871f73`；最终提交仅 19 个实际路径变更 |
| Linux / Mac 公共标量子集 | 同 Core、22 份相同 fixture、11 个程序，各 868 次实际调用通过 | 完整 Linux/Mac summary；Mac 实际加载字节、整数 ABI 与映射权限观测通过 |
| 严格 operator 入口 | 24 处跨度精确逆回原 V4；Core 14 个工具与 Runtime 6 个接口/router pin 全匹配 | CURRENT_RUNTIME_OPERATOR_INPUT.json；实际安装资格另行执行 |

本地六条 formal 的控制执行次数为 419 + 10 + 250 + 21 + 26 + 30 = **756**，并非互不重叠的独立测试数。selected heap 包含 201 个原定理和 3 个语义变更负例。nested / linear / branch 的完整报告分别保留 24 / 27 / 34 个边界拒绝控制，每组包含 3 个案例和 12 次原 VM 观测。counted 完整报告同时保留计数循环、完整事件和同一运行的 heap 关系。

全部 formal 回放继续使用原 **60 秒单次内核预算**，均在原工作流总预算内结束。原磁盘空间与用户配额失败及其 stdout/stderr 继续保留；修复使用任务自己的独立存储域。原模型范围、有限 VM 观测与所选最终字节关系保持各自原有证明声明。

## 版本与语义边界

Core 的 cross-host preflight 成功记录 [53018607875](https://github.com/TrillionniumFoundation/Hepta/actions/runs/53018607875) 固定 Runtime `39a230c0a6db3e6beb67bfb8ac4a153d3ba7a1d5`，因此不能计入新 C/R 配对。新组合的显式角色控制单独执行。

当前 Core 的 v8/v9 优化验证包含专门的 scalar CFG 与 resource-relations 路径，含严格首 trap、有限宽整数、闭集资源/call barrier、返回借用和 word64 内存义务。Core-only 原现代资源/标量 native 优化步骤已执行成功。实际 profile 继续声明模型和后端范围；该结果不等于整个编译器的通用实现精化证明。

整数溢出、所有权变化、资源释放和外部 effects 继续由源码与接口显式表达；Agent 上下文不成为隐含语义来源。

## 继续执行的发布门

1. 完整 Core-only source/native jobs 最终终态和原 artifacts。
2. 固定 C/R 的严格 Python 3.14.10 安装，以及真实 Rust MCP / SSH Worker 生命周期、取消与恢复。
3. Mac 真实安装、发布、调用、回滚、重启恢复和 Runtime adapter。
4. Android 原两 APK 构建与物理 ARM64 设备安装、运行、恢复。工具运输不能代替设备资格。
5. 同一新 C/R 的 capture/join 角色控制及完整 source-pair 下游资格。
6. 通用实现精化和多工作负载性能/NDU 净成本等原 P1/P2 目标。

本目录保留完整原始 JSON、日志与 Git blob 关系。各原报告的范围字段保持原文；汇总不把源码生成、工具运输或单平台调用升级为整套产品已通过。
