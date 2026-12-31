# 静态 HIA 工具目录的请求与回读

[固定 Runtime](https://github.com/TrillionniumFoundation/hepta-runtime/tree/398ab992e334d2971b754953bdcc699c91c85d6b/hia/native)有多层目录和分发实现。本批只测 483 public_tool_dispatch.hepta 的静态应答。输入来自 536 或 537 的 JSON-RPC 消息解码器和 531 的 SDK 连接状态机。全程只传递内存字节，无连接、服务、宿主资源或工具执行。

两组[固定协议版本与请求 ID](records.json)分别从空工作区开始，依次处理 initialize、notifications/initialized、tools/list，最后以 ping 或 resources/list 做控制。两次工具列表返回的名称、顺序和声明相同，ID 分别是负整数和带非 ASCII、换行、引号的字符串。每个阶段都核对实际返回的字节，下一步使用这些字节并延续 531 的工作区。

## 实测边界

* 483 返回 effective_config、execution_shadow_admit 和 host_list 三份静态声明。两套判据逐字段及逐字节比较名称、标题、说明、输入 schema 和 annotations，引用[单独保留的 113 项普通目录资产](https://github.com/TrillionniumFoundation/hepta-runtime/blob/398ab992e334d2971b754953bdcc699c91c85d6b/hia/authoring/public_extract/catalog_assets/actual/ordinary.typed.json)。初始化响应从[独立服务器信息](https://github.com/TrillionniumFoundation/hepta-runtime/blob/398ab992e334d2971b754953bdcc699c91c85d6b/hia/native/runtime_server_info.json)复算。两份文件均先核对固定 SHA-256。
* 只把两次非空工具列表计为 483 的正例。另查空 ping、空资源列表、输出差一个字节、工作区差一个字节和输入截断。所有上游步骤只记为依赖。
* 结果描述这四份 HIA 原件在所测分支的行为。它不能说明在线产品实际开放哪些工具，不能证明列表里的方法可运行，也不涵盖完整目录组合、生产握手、现代扩展或 tools/call。此路径没有向 Agent 广告 HIA 汇编能力。

## 已复验的解释记录

[portable.json](portable.json)由 V8 实际解释生成，两轮 23 次调用一致，含 2 次正例、16 次依赖、2 次控制和 3 次拒绝。预计 VM 每轮 2,339,537 步。483 的 256 MiB 工作区由 V8 的稀疏页模型表示，记录每个非零页的索引和内容摘要所组成的序列摘要。没有把它记为原生测量。

可选使用 Node.js 20 以上版本复验。H 为受信 Hepta 检出，R 为上述固定 Runtime。只在新目录内生成解释器，用摘要限定加载的补丁产物。两套数据判据分别由 [JS](cases.mjs) 和 [Python](static_catalog.py) 编写。

~~~bash
set -euo pipefail
umask 077
D="$H/experiments/hia_runtime_catalog_readback"
T=$(mktemp -d)
patch --batch --fuzz=0 -o "$T/core8.mjs" "$R/experiments/hia_arm64_portable_inputs/core8.mjs" < "$D/core8.patch"
node "$D/check.mjs" "$R" "$T/core8.mjs"
~~~

## Linux 后续验收

B、P、C、V 依次为[冷启动](../hia_runtime_linux_replay)、[分页](../hia_runtime_text_pages)、[行编码](../hia_runtime_row_codec)和[记录回读](../hia_runtime_record_view)的保留工作目录。T 为允许执行的私有目录。前一条命令只验布局和状态摘要的接续关系，后一条才执行 VM 与原生对照。

~~~bash
D="$H/experiments/hia_runtime_catalog_readback"
python3.12 -IB "$D/catalog_replay.py" "$R"
timeout --kill-after=10s 30m bash "$D/run.sh" "$R" "$B" "$P" "$C" "$V" "$T/catalog"
~~~

原生阶段连续两轮，每轮四份原件各装配两次。核对 Core、机器码身份和 ABI。[受限调用器](../hia_runtime_large_arrays/large.py)完整传输并比较返回值、输入、输出、工作区和边界标记，再从实际工作区算非零页摘要与解释记录对照。每轮预计双向各传 1,880,150,733 字节，不保留大缓冲区文件。单例 VM 上限 300 万步，原生子进程 CPU 5 秒、墙钟 25 秒、地址空间 384 MiB。调用方另需容纳 VM 和输入输出数组。

[合账程序](merge.py)复验四批先前测量与两轮新测量，要求六个错误回执对照均拒绝。通过后新增 483 一项，预期剩余 325 项。可以从留存回执重新计算。

~~~bash
A="$T/catalog"
python3.12 -IB "$D/merge.py" "$R" "$B" "$P" "$C" "$V" "$A/events-1.jsonl" "$A/events-2.jsonl" "$T/reviewed"
diff -r "$A/result" "$T/reviewed"
~~~
