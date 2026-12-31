# 97 条不能按非空 readbuf 验收的 Runtime 入口

[静态表](../hia_runtime_input_scope/paths.jsonl)与 [ABI 表](../hia_runtime_entries/paths.jsonl)给出另一个计数维度。在 [storage 批次](../hia_runtime_storage_codec) 的 324 条缺口中，227 个路径、215 份源码有从第一个参数读取或复制字节的静态路径。另外 97 个路径对应 60 份源码。本实验为这 97 条提供符合各自 ABI 的固定用例。

**保持非空业务清单原样。** 即使整套新测试通过，非空业务新增仍为 0，剩余仍为 324。227 条静态可读也未必都有非空业务输入。组件对输入帧给出描述符，只能说明该步的字段和状态符合预期。所有描述符均留在内存中，不会执行其中的操作。

## 验收口径

| ABI | 路径 | 每轮原生调用计划 | 实际核对 |
|---|---:|---:|---|
| 状态型三缓冲 f0 | 93 | 463 | 接受预置工作区或上次回读，按例核对阶段、序号、输出、回调字段和后继状态 |
| 只读长度的前缀写入器 | 2 | 12 | 328、623 要求空输入，分别返回 16,092 和 12,805 字节。比较全部前缀、余量和工作区，复核短输出、非空及同时错误 |
| 无参 work | 1 | 2 | 1 的两次分配、借用、释放由 VM 计数。独立静态链接后核对完整返回寄存器，错误期望值必须被调用器识别。两个原生调用共用一次 VM 观察 |
| HBW1 两个导出 | 1 | 6 | 11 的 128、108 个 u32 各用全零、全一、递增位置三组，跨寄存器与栈，另按直线整数运算独立求值 |

93 个状态入口每个必须至少有一个**未标为异常、初始工作区非全零且输出或工作区确有变化**的样例。判据还包括固定场景断言及全部缓冲区和状态码的逐字节比较。463 次中 84 次为指定异常路径，其他 379 次包括中间请求和跨模块交接。部分情景从协议中间阶段进入。范围外地址只核对数值，不解引用。HBW1 检查整数逻辑和 ABI，不据此承认真实业务记录。

- 78 个路径，41 份源码，复用[状态桥](../hia_driver_entries/bridges.py)、[审计链](../hia_protocol_entries/audit.py)、[状态回调](../hia_coverage_entries/terminals.py)和[兼容帧](../hia_scaled_entries/jobs.py)的 404 个历史对照。每个路径仍独立重发并调用。两个 authoring 树分别回放 fence → files、result → status、response → stream 以及 17 个审计组件间的真实状态传递。
- 另 15 个状态入口，六个原为部分状态样例，九个仅有控制。新增 [V8 对照](portable.json) 59 次。79、89、143、152 用相同阶段检验长度与捕获偏移的传递和错误回调。405、406 核对路径分段、阶段及模拟回复。114、436 复核结果转移。391 用 HJAUW001 和连续的 HJAUA001 检查序号、不同结果及重试，另测错误序号。其余六条检查序列化、模块交接和长度边界。15 条均使用各自的原文。
- [V8 脚本](cases.mjs)还独立重算第 11 项的 6 个整数结果。V8 预检本身不产生原生回执。没有对本地服务、文件、设备或远端应用发起报文，亦不载入输出的产物。

## 离线复验

使用 [Linux 冷启动](../hia_runtime_linux_replay) 的可信 Hepta 检出 H 及 [Runtime 398ab99](https://github.com/TrillionniumFoundation/hepta-runtime/tree/398ab992e334d2971b754953bdcc699c91c85d6b) 检出 R。B 是已完成冷启动的目录。T 是紧接着完成五个增量的目录。W 是新的私有可执行目录，与上述目录互不包含。Linux x86-64，4 KiB 页，Python 3.12、libseccomp 和 GNU binutils。已有 B 和 T 时只需执行最后一行。

~~~bash
D="$H/experiments/hia_runtime_abi_scope"
bash "$D/run.sh" "$R"
bash "$H/experiments/hia_runtime_linux_replay/run.sh" "$R" "$B"
bash "$H/experiments/hia_runtime_storage_codec/suite.sh" "$R" "$B" "$T"
bash "$D/run.sh" "$R" "$B" "$T" "$W"
~~~

单参数仅做输入和预期的核验。四参数模式先重新审核 storage 及前序入口，再在独立目录各跑一次完整的 483 个固定原生调用。每轮各路径重新组装一次。两轮必须逐字节相同。采用已固定的[流式观察器](../hia_runtime_large_arrays)执行三缓冲目标，按其原有线格式显式传入长度 0，未修改原观察器或旧 Driver。每轮 475 个三缓冲帧回读 601,861,713 字节，含返回值、全部缓冲、帧头和标记。此数不含标量调用。只保留紧凑摘要记录。

VM 每例 300 万步。三缓冲调用器每个进程限 CPU 5 秒、墙钟 25 秒、地址空间 384 MiB。最大测试工作区 48 MiB。标量和分配器沿用[原运行器](../hia_runtime_entries/run.py)的独立限制。仅允许摘要固定的已审核程序和合成输入。协议、运行器及参考端仍有共同依赖。这里不证明未测路径、整个服务或任意程序安全。

W/result 的 events.jsonl 记录逐项调用，paths.jsonl 列出历史分组和每条状态样例的有效依据。summary.json 汇总 ABI 与状态返回值。remaining.jsonl 与 storage 缺口逐字节一致。byte-readers.jsonl 单独投影 227 条可读字节的路径。审核脚本还会更改十条内存副本中的单个字段并要求拒绝。

可选的 V8 复验需 Node.js 20 以上和空临时目录 P。补丁扩展固定原件的只读扫描和 v9 小端 u64 操作。此解释器只用于已固定样例。

~~~bash
cp "$R/experiments/hia_arm64_portable_inputs/core8.mjs" "$P/core8.mjs"
(cd "$P" && patch -p1 --fuzz=0 < "$D/core8.patch")
node "$D/check.mjs" "$R" "$P/core8.mjs"
~~~
