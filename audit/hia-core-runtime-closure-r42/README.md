# Core / Runtime 固定组合与修复记录 R42

本记录绑定 Core `69ba20ce81f3145cccdcd785db3cbc18cae9a64c` 与 Runtime `775fe613f04bc41fe3371b70491508762ef4993c`。该组合的实际结果与新代码候选分别记录。模块诊断和直接构建修复正在合成；新组合还需要自己的完整资格。

## 已取得的实际结果

| 路径 | 原始结果和范围 |
| --- | --- |
| Core source / native / compiler object service | run 53191469466 的对应作业全部 SUCCESS，分别包含 78 / 146 / 13 个步骤。 |
| Runtime 私有发布 | run 53212574259：verify-release、6 条 Core formal、qualify-and-package，共 8 个作业全部 SUCCESS。 |
| Runtime Rust CI | run 53205142323：exact-head 和 pending native 已 SUCCESS；所存快照中的 full-string 路径仍在构建 release。 |
| Mac ARM64 标量消费者 | 原 H1a2d3791dd8-5600-29b7 成功，11 个程序、868 个调用；13.086337167 秒，保持原外层 180 秒与原生 90 秒预算。 |
| Android ARM64 标量消费者 | 原 H1a2d399b325-5600-2c1b 成功，11 个程序、868 个调用、22 条原命令；10.218084102 秒 / 原 240 秒，保留原 45 秒清理预留与每条命令 3 秒清理。cleanup=CONFIRMED，closure=[]。 |
| Mac Rust all-features | 原 H1a2d36768c0-5600-2865 成功；nextest 3126.061852 / 原 3600 秒，整条路径 3878.542154 / 原 9000 秒。 |

Android 完整原报告已经通过同一远端版本的前后 file_info 和完整 chunk SHA256 核对。本目录保留原 UTF-8、唯一启动请求和读取记录。报告中的实际载入字节、RX 非可写映射与整数 ABI 观察，按其原范围保留。

## Core 实现与验证

已发布的模块拒绝来源提交是 `d7b59add8c2bed1054a95d62d74547c36740f4f4`，父提交为 Core69。其 source 与 compiler-object 原作业成功，native 在本次保存快照时仍执行。后续 shape 候选包含 7 个文件、28 个可逆跨度，保留原 41 个测试方法；17 项候选控制和 22 条原作者命令实际通过。

直接构建 R4 完成了摘要、目标校验及实际清理后的期限检查，原 41 项测试和 54 个真实工作后边界用例通过。根复核随后发现：选择 native 发布后，尾部首次撤回仍可能直接执行 hosted unlink。

R5 已锁存 publish / verify 时的 native 选择，在清理后的失败路径保留该选择和原异常，防止隐式 hosted 删除。原 41 方法全部保留，新增 2 方法 / 16 个选择与清理边界子例。R4 配合同一新增控制实际出现 12 个误删后的 FileNotFound 错误；R5 两方法控制通过，完整原模块也已实际通过：

- 原作业：`1a2d3ae3e02-5600-2d99`，AI395，authoritative SUCCESS / exit 0 / full / durable。
- 43 项发现，43 项执行，0 skip、0 failure、0 error。
- 测试 21.070431147 秒，完整 owner 路径 25.372167918 秒。
- 原预算 180 秒执行、3 秒清理、210 秒外层；source、donor、完整 Python prefix 首尾一致，closure=[]。
- 环境为明确重新准入的 Python 3.14.10。该结果不继承已丢失的旧本地环境身份。

R5 没有新增 selected-native 撤回执行器。native retained-inode 撤回尚未实现时，原异常及未撤回结果被保留。选择控制明确 stub native 调用边界，同时委托真实 SMT、发射、链接和普通文件检查；没有执行新的 sealed、namespace 或安全策略变更。

## 仍在处理的阻断项

| 问题 | 当前工作 |
| --- | --- |
| audited ARM 的原 60 分钟作业超时 | 91 项 MCP 检查原已通过，整条作业仍超时。正在将四条独立前置命令并行并全 join，保留各自结果、私有输出与全部原预算。新 helper / test 的 push 与 PR 路径，以及完整尾流核验已在后续候选修正。目录中 R1 草稿保留为来源，不冒充最终修复或产品资格。 |
| Mac Rust no-default | 原作业实际执行 2963 项，2962 通过、1 失败，原 24 项 skip；唯一失败位于退休启动器兼容性控制。正在分析原 3 秒 ready / 6 秒 late-start 边界，保持原失败，不用 all-features 成功覆盖。 |
| 新的唯一 Core / Runtime 组合 | 在同一普通 d7 基线上合成 shape 与最终 R5，由原作者生成重叠契约和支持矩阵，再运行新 head 的原 CI、Runtime 资格与消费者。 |
| 更广产品范围 | 普通 Android Agent 安装与恢复、一般跨函数 / 循环 / heap 到最终字节对应，以及同预算 Rust / C++ 性能和 NDU 净收益，仍需各自完整实际结果。 |

来源位置只来自同一原始输入及匹配的位置结构。原异常类型、代码、消息与接受域继续受控；整数溢出、所有权、资源释放、effects 仍由程序明确表达，诊断上下文不成为隐含语言语义。

## 原件保管与执行器中断

本目录候选、控制、完整源行表和读取包来自已封存的 Git 对象或原远端文件。原 GitHub 与 H durable 产品作业没有重新派发。已成功保存的完整档案继续使用各自原保存记录。

执行器恢复后，旧 `/tmp` 和 `/home/agent/HeptaRuntimeTasks` 目录已不存在。未外存的第一次组合作者失败原件与冷存档 session 11722 的完整终态不能恢复。已观察到的事实单独保留：组合作者前 6 条原命令为 0，第 7 条期间主子进程 SIGKILL，owner 当时已清理闭合，具体 kill 来源未确证。这些状态不替代缺失原日志；新的执行使用独立身份。

## 文件说明

`MANIFEST.json` 提供每个文件的字节数、SHA256、Git blob 与范围。R4 的 292 条小原件、shape 的 97 条小原件、Android 准入 27 条及普通源准备 26 条原件完整包含于相应 JSON；大物理档案仍单独保存。

`CORE_R5_SOURCE_HANDOFF.json` 与 `ROOT_R5_STATIC_REVIEW.json` 是执行前生成的原文件，其 parse-only / 等待实际门标签保持原样。后来的实际成功由独立原 REPORT、TEST_REPORT、stdout 和状态记录给出。

可在本目录运行 `python3 ROOT_R5_STATIC_REVIEW.py`，只复核准确源字节、4 个可逆生产跨度和原 41 测试 AST；该脚本不执行项目或设备操作。
