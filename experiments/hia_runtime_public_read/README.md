# HIA 工具请求及读取结果的内存联测

5 个公开入口调用另外 5 个原始 HIA 组件。仅验证帧编码、字段投影、状态接续和返回内容。不给任何外部资源发请求，不启动工作进程或服务，不调用描述符指向的工具。所有名称、摘要占位值、配置和内容都是合成数据。原生复验只在已有受限调用器内运行可信原件。

## 检查边界

- 433、446 走 HHIQ0001 和 HHIQ0003。分别核对初始化、已初始化通知、hia_describe、hia_read 与可选取消通知的字节、顺序和分段位置。433 再走 HHIQ0012 的 hia_slot_status。446 应拒绝第十二种标记，433 应拒绝第十三种。两条模拟响应都经真实 447 原文解码，最终 HRCATR02 结果必须精确包含 JSON 后缀及 UTF-8 长度。覆盖 [Runtime 协议文档](https://github.com/TrillionniumFoundation/hepta-runtime/blob/398ab992e334d2971b754953bdcc699c91c85d6b/docs/HIA_AGENT_NATIVE_MCP.md) 的网关层。没有真正读取目录、工件或槽，没有校验真实服务的工具参数和返回模式。
- 455、474、485 的共同 HRDRQ002 入口只用读分支。279 处理参数，274 连续参与两次计划，475 处理两阶段结果，545 校验并投影 JSON。测试对两个固定名称、不同偏移和长度 5 核对全部字段。预期内容来自常量 123green;amber! 在偏移 3 或 9 处的切片。合成配置与捕获应答只写入工作缓冲。最终 HRCFGM01 分别包含 green 或 amber 的文本对象。另测长度不符。没有设备读写、外部传输或名称解析。
- 每次组件之间传递实际回读。V8 [原始用例](cases.mjs) 逐字段重建期望值，比较请求、应答及最终输出。Python 另行复核终态，记录里 46 个辅助组件回复均须被消费。解释和原生回读比较全部缓冲，包括 447 逻辑输出以外仍在使用的临时空间。只有 11 次成功终态计入 5 个新增路径。80 次中间交接、46 次依赖和 5 次拒绝不计正例。

## 离线复验

按[上一个批次](../hia_runtime_text_calls)准备可信 Hepta 检出 H、[固定 Runtime](https://github.com/TrillionniumFoundation/hepta-runtime/tree/398ab992e334d2971b754953bdcc699c91c85d6b) 检出 R、冷启动目录 B 和五批增量目录 T。X 是上个批次的工作目录，W 是新的私有目录。已有 X 时只需最后一行。单参数仅做静态核对。

~~~bash
D="$H/experiments/hia_runtime_public_read"
bash "$D/run.sh" "$R"
bash "$H/experiments/hia_runtime_text_calls/run.sh" "$R" "$B" "$T" "$X"
bash "$D/run.sh" "$R" "$B" "$T" "$X" "$W"
~~~

Linux x86-64、4 KiB 页、Python 3.12、libseccomp 和 GNU binutils。使用 [large.py](../hia_runtime_large_arrays/large.py) 的原有调用界限，每例至多 300 万解释步、5 秒 CPU、25 秒墙钟和 384 MiB 地址空间。两轮各对 10 份入口重复组装、比对回读，要求每轮各 142 例、3,080,856 步，9,684,046 字节含帧头和标记。前序记录和六个回执变更负例一起复核。

预期 W/result 的累计清单由 313 降为 308，含可读字节组 211 条、其他 ABI 97 条。仅 V8 预检不能增加原生计数。可选的 Node.js 20 以上复验使用空临时目录 P 和固定 Runtime 的测试解释器。临时补丁只给固定原件扩展文本上限、只读辅助调用和稠密变量槽。

~~~bash
cp "$R/experiments/hia_arm64_portable_inputs/core8.mjs" "$P/core8.mjs"
(cd "$P" && patch -p1 --fuzz=0 < "$D/core8.patch")
node "$D/check.mjs" "$R" "$P/core8.mjs"
~~~
