# Core / Runtime 集成进展 R47

本检查点保存已提交代码、实际运行和当前阻塞。工作继续推进。

## 已完成的源码提交

| 提交 | 实际改动与验证 |
| --- | --- |
| [Core f835354b](https://github.com/TrillionniumFoundation/Hepta/commit/f835354b4dbf52c1441da9ee6d78d45fc4210e25) | 两个 CI 环境显式安装 PyYAML 6.0.3，官方支持清单仅更新对应两个摘要。七项原作者/检查全部成功；完整 7,493 文件树独立重建并核对远端 Git。 |
| [Runtime 333180a9](https://github.com/TrillionniumFoundation/hepta-runtime/commit/333180a933d27aff3261af1c8c10adb3c6786385) | 合入 main 的 Colab argv 修复与原退休记录；inventory 分页测试等待实际页工作线程。实际 ancestry writer、formatter 和 29 条原命令成功，89 个物理输入域闭合；完整 12,532 文件树独立核对。 |
| [Android 组件 f9374fd8](https://github.com/TrillionniumFoundation/Hepta/commit/f9374fd821757933c60a406158db542a6087c41c) | 按明确 transport 选择唯一目标，保留 serial、boot、build 核验。原 24 项测试和新增 8 项全部成功，零跳过；七项官方检查成功，支持清单只更新两源摘要。此组件作为下一合流的源码 parent，未执行手机程序。 |

Core f835 自身的六个形式化 job 已全部成功。[原运行](https://github.com/TrillionniumFoundation/Hepta/actions/runs/53243443593) Linux ARM 原生 ELF/ABI、Linux x64 同源参考、Linux ARM 同源参考三个 job 也已成功；Mac job 在记录时排队、零步骤。[平台运行](https://github.com/TrillionniumFoundation/Hepta/actions/runs/53243443490)

Core source/native 全流程及 Runtime 完整 Rust CI 在本检查点继续执行。[Core 原运行](https://github.com/TrillionniumFoundation/Hepta/actions/runs/53243443531) · [Runtime 原运行](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/53243528062)

## 保留的失败与修复依据

Android 冻结组合的 metadata admission 因主机有两个 online 设备失败。独立只读观察确认，其中恰好一个匹配固定目标，transport 为 3。新组件精确匹配该 transport；缺失、离线、未授权、重复和歧义均拒绝，其他在线设备不会改变选择。原分步目标身份核验保持。

Runtime 本机有限 inventory 运行中，工作代理报告两种 feature 的 31 项实际测试均通过，但外层最终因 Python 加载映射集合变化失败。整组保持 FAILED；正在读取完整原报告并核对 XML 解析模块的加载时机。该提交自身的完整 CI 独立继续。

Mac 冻结 Runtime 的 all-features 原运行已完成，27 条命令均为零退出；先前 none-features 失败保留。新的 retained868 输入 R2 前两段传输成功，后五段因原 Python 入口缺失以 127 退出。随后两次只读检查记录了原 framework 从存在到缺失的变化，原因尚未建立。当前正在为可执行的同版 Homebrew Python 3.14.3 准备新工具配置与完整准入；没有重放旧失败请求。

## 下一固定源码组合

Core main 的固定合流输入为 `d5d9b688768c22c5e19cb7756da96386085afb51`。三方合流保留本线语言、模块、诊断与 ARM 修改，加入 main 的七份源文本及原退休记录。唯一文本冲突位于作者声明前的注释，完整新声明和当前注释均保留。

独立静态复核确认 20 个生产函数 AST 不变；五处新增域可以精确移除并恢复原 AST。完整链有 143 条命令，移除新增 22 条后逐字恢复原 121 条顺序。27 个新增输出拥有完整重写检查。143 条正式作者和相关原测试正在准备实际执行，派生文件由实际运行生成。

原 Core bd9 / Runtime 4d19 Linux release 的八个成功 job 及原始归档在前一检查点保留。增强源码仍需形成新的固定 Core/Runtime 组合并通过 source、cold、自举、formal、CLI/API、MCP、真实消费者和恢复资格。

普通入口的 16 份完整源码审计在 `ordinary_entry/OWNER_SOURCE_REVIEW.json`：开发 wheel、显式 native CLI、SDK、Python Worker 与当前安装 native Worker 的实际责任分别明确，下一接入点是核验过的 native CLI 安装交接。Linux sealed Worker 资格仍开放；本检查点没有修改安全策略、procfd 执行策略或用其他主机替代该项资格。

原报告以 UTF-8 原字节保留，带纳秒身份的 JSON 未重新序列化。公开审件只引用原退休记录 Git 对象，不复制其私有 Library 定位符。
