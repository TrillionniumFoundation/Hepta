# 原生 HIA 比较器的重放证据

[实现 294d617](https://github.com/TrillionniumFoundation/Hepta/commit/294d617f892d80edca76d06cedd404213cac4c22) · [接口与约束](https://github.com/TrillionniumFoundation/Hepta/blob/294d617f892d80edca76d06cedd404213cac4c22/docs/HIA_AGENT_TOOLS.md) · [Lean 模型](https://github.com/TrillionniumFoundation/Hepta/blob/294d617f892d80edca76d06cedd404213cac4c22/formal/HiaU8Table.lean) · [前代](../hia_tools_mcp)

## 验证范围

hia_compare_u8 接收 baseline 和 candidate 两份 HIA 源码。原生程序分别汇编，再按 Core 语义比较同名、无副作用、单个基本块的 u8 → u8 导出。每份最多 65,536 字节、64 条操作。能使用常量、三种回绕算术和按位运算。返回 machine_proof 为 false。比较器没有执行提交的对象。

[测试驱动](witness.py) 在一次 stdio 会话中按 k 从 0 到 255 发送两组请求。

- 每个 k 构造一个只在 x = k 时返回 128 的函数，与恒零函数比较。令 t = (x − k) mod 256，先在字节上把 t − 1 回绕，再按位与 t 的逐位取反值和 128。全部 256 次都在第 k + 1 个位置报告首个差异，两个返回值分别为 0 和 128。
- 第二组对输入先后异或两次 k，再按字节加 k、减 k，比较对象为恒等函数。256 对均逐一核对全部 256 个输入。

共比较 98,432 对输出。Lean 4.19.0 验证比较次序、首个差异、指定 k 的构造及仿射样例。模型对已正确给出的表求值，解析、源码到表的实现和对象到机器指令的对应关系仍各需单独验证。

## 实测和复核

| 范围 | 结果 |
| --- | --- |
| 工具 | Linux x86-64，5,456,022 字节，SHA-256 `bfb30c8bcf5606afdb2530b6d7749f74723828812a26153124e0f6da6607c010` |
| 自举 | 宿主提供初始种子。后继用 17 份 HIA 源码，共 3,993,878 字节，构建 19 个组件。T0 到 T3 全部字节一致。改动栈帧后 12 个入口按预测变化，M2 等于 M3，恢复后 R2 等于 T0。8 个拒绝样例没有产物 |
| 冷启动 | 第二台主机耗时 79.977 秒。11 项外层和 5,173 项内层检查全部通过。重新检出 Git 提交与 2,152 项源清单相符 |
| 整仓 | 404 份已跟踪的 .hepta 输入通过指定 CLI 角色生成产物。其中 399 份与前代比较，另 5 份核对独立构建清单。6 个选定对象与 VM 的 455 次返回和 51 次预期陷阱一致 |
| MCP | 另一条会话汇编 336 份 flat 和 3 份 elf，共 60,591,299 字节，逐项匹配 CLI。剩余 65 份使用其他 CLI 角色 |
| 复现 | 两台机器独立产生相同工具、组件、变更与回滚结果、输入清单、汇编响应和比较记录。清单关联同一份冷启动收据。第二台另跑 124 个定向测试。本机 146 个测试首次有一个大文件样例报错，保持参数和时间限制单独复跑该项的 6 个样例均通过。原错误未保留退出细节，原因未定 |

在本目录运行 `python3 -IB check.py` 核对归档。完整重建用 `bash rebuild.sh "$CLEAN_HEPTA" "$ABSOLUTE_PYTHON" "$NEW_PRIVATE_DIRECTORY"`。需要在上述提交的干净检出上使用仓库对应依赖和 GNU ld，保留相邻 hia_tools_mcp 与 hia_replay_v2 目录。校验器允许新冷报告和其派生摘要随路径和时间变化，其余记录必须相同。所有机器码执行对照限于固定的受测程序。没有启动设备部署、生产槽切换或 hepta-runtime 远程作业。
