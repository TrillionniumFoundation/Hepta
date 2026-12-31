# 文本调用的网关和内层原件双向回放

这里验证 11 个原始路径上的状态转换、字节布局与结果传播。取自 [原文范围表](../hia_runtime_input_scope/paths.jsonl) 的 10 份不同源码。两个同源路径 217、597 各自组装和调用。只在内存交换固定测试帧，没有打开下面的测试名称，没有运行描述符指定的动作。

| 外层 → 内层 | 额外核对的请求和回复 |
|---|---|
| 264 → 261 | 批编辑的嵌套帧、源文本字段和批次响应 |
| 346 → 344 | 源、目的地分别求值，核对两份记录和原参数的拼接 |
| 592 → 591 | 编辑器创建请求中的目标、长度和完整 UTF-8 文本 |
| 598 → 217 及 598 → 597 | 文本发布的 absent 标记、文本字段、合成索引键及缓存应答 |
| 608 → 604 | 二版视图，符号化元数据、完整内容分片、两次布局、渲染和结果回读 |

每条路线测试 story.txt 和 page-02.md。预设结果负载为 green 或青柠与墨。外层生成的请求从真实工作区取出交给内层，内层终态的实际输出再交还外层。两者均须输出 32 字节 HRCFGM01 报头，长度正确，正文逐字节匹配，余量为零。另在每条路线各将两个初始帧缩短一字节，要求 0xffffffff 和全零输出。

**证据边界**　原始文本解析、路径映射、租约、缓存、读取、渲染和业务执行等外部步骤均由固定合成内存应答替代。测试不保证这些应答一定由实际服务产生，也不证明 JSON 业务模式、真实编辑、提取、发布、设备操作或任意程序的安全性。合成响应使两层调用逻辑抵达终态。其余 222 个中间交接、12 个初始化和 12 个拒绝均不计正例。

## 复验

使用可信 Hepta 检出 H、[固定 Runtime](https://github.com/TrillionniumFoundation/hepta-runtime/tree/398ab992e334d2971b754953bdcc699c91c85d6b) 检出 R 和三个互不包含的新私有工作目录 B、T、W。Linux x86-64，4 KiB 页，Python 3.12、libseccomp、GNU binutils。已完成前序运行时仅需最后一行。单参数入口只检查来源和固定输入表。

~~~bash
D="$H/experiments/hia_runtime_text_calls"
bash "$D/run.sh" "$R"
bash "$H/experiments/hia_runtime_linux_replay/run.sh" "$R" "$B"
bash "$H/experiments/hia_runtime_storage_codec/suite.sh" "$R" "$B" "$T"
bash "$D/run.sh" "$R" "$B" "$T" "$W"
~~~

使用[原流式观察器](../hia_runtime_large_arrays/large.py)，每轮独立组装两遍，运行 270 次。V8 固定摘要的解释步数加函数进入次数合计 3,145,549。每轮完整回读量 73,182,770 字节，包括帧头和标记。每次解释限 300 万步，调用器限 CPU 5 秒、墙钟 25 秒、地址空间 384 MiB。仅固定 f0 三缓冲 ABI。视图的工作区为 2 MiB，其余 32 KiB。每次使用真实前序回读与合成响应重建下一输入，比对全部输入、输出、工作区和返回值。禁止把其他源码或候选替换进此测试。

两轮回执须完全相同，六种内存副本改动必须被拒绝。通过后 W/result 下生成 events.jsonl、summary.json、inventory.json 和 remaining.jsonl。24 次合格终态对应 22 个不同的路径与输入摘要组合，累计表按路径仅增加 11 条，预期从 storage 的 324 变为 313。其中可读字节静态组从 227 变成 216，其他 ABI 的 97 条不变。解释预检不能单独改变累计计数。

可选 Node.js 20 以上复验 [cases.mjs](cases.mjs) 的独立字段断言与固定 [portable.json](portable.json)。P 是空临时目录。补丁仅作用于临时解释器，给固定入口分配稠密变量槽，支持单次纯读辅助调用及视图工作区。不作为编译器或生产组件。

~~~bash
cp "$R/experiments/hia_arm64_portable_inputs/core8.mjs" "$P/core8.mjs"
(cd "$P" && patch -p1 --fuzz=0 < "$D/core8.patch")
node "$D/check.mjs" "$R" "$P/core8.mjs"
~~~
