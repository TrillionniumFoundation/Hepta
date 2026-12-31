# 合成文本记录的分页与回读

本实验覆盖 [Runtime 的三份固定 HIA 原文](https://github.com/TrillionniumFoundation/hepta-runtime/tree/398ab992e334d2971b754953bdcc699c91c85d6b/hia/native)。输入全部来自[十二条合成记录](records.json)。颜色、ID、模式和时间均为测试字段，64 位十六进制文本是固定占位符。只检查字节布局、JSON 投影和翻页。无系统进程查询，无真实主机目录或任务，无服务、文件或网络回调。

## 记录如何流动

1. 清单 349，fence_json.hepta，模式 2。分别读取对象和数组，使用返回的 UTF-8 字节范围取出 ID、标签，填入后续记录表。
2. 清单 419，process_list_page_render_v1.hepta。三组各按 2、1、3 条分页。核对两种游标协议、三种时间记录、常规与自定义元数据、行顺序、转义、正文和转义后的长度。另用 349 对实际返回 JSON 内的完整行逐份提取字段。
3. 清单 418，process_list_page_cursor_v1.hepta。从 419 的实际返回 JSON 提取 next_cursor，检查 418 返回的字段位置，用取回的原始字节指定 419 下一页起点。检查每个输入恰好出现一次。共八页、五次续页。
4. 单独核对十进制前导零、u64 上界、溢出、重复键、无效顺序、游标无匹配、工作区不足、输出恰好或短一个字节。能序列化诊断的记录不计为有效业务结果。

[Python 判据](pages.py)独立构造排序 JSON、字段偏移和时间差。[V8 判据](cases.mjs)使用对象构造顺序给出目标文本。两套方法都比对整个输出缓冲区，并在下一步使用上一步实际检查过的返回字节。只证明固定用例符合预期，不验证真实列表、快照来源、身份或调度。

## 已复核的 V8 记录

[portable.json](portable.json)是解释记录。已用 V8 重放固定三份源码并复核 51 次调用，其中 39 次正例、4 次容量或诊断控制、8 次拒绝。结合函数进入数，预计 VM 每轮 4,822,932 步。传输帧每轮双向各 1,066,455 字节。这些数字不代表 CPU 性能或已完成 Linux 实测。

可选使用 Node.js 20 以上版本复验。R 指向上文固定检出，D 位于本目录，T 为新的私有目录。补丁只输出到 T 中，在运行前核对摘要。扩展 Runtime 的固定解释器，允许文本专用条件选择及整型除余数。短只读借用在单块内只允许一次复制或对 f20 的一次只读字加载，立即结束借用。原版解释器保持不变。

~~~bash
set -euo pipefail
umask 077
D="$PWD/experiments/hia_runtime_text_pages"
T=$(mktemp -d)
patch --batch --fuzz=0 -o "$T/core8.mjs" "$R/experiments/hia_arm64_portable_inputs/core8.mjs" < "$D/core8.patch"
node "$D/check.mjs" "$R" "$T/core8.mjs"
~~~

## Linux 原生增量验收

先完成[两仓冷启动与原生重放](../hia_runtime_linux_replay)，B 指向其包含 build、originals、ledger.jsonl、两轮回执及 result 的可信工作目录。T 仍为私有可执行目录。H 为包含这两个实验的 Hepta 根目录。

~~~bash
D="$H/experiments/hia_runtime_text_pages"
python3.12 -IB "$D/observe.py"
timeout --kill-after=10s 30m bash "$D/run.sh" "$R" "$B" "$T/pages"
~~~

第一条 Python 命令只复核布局和解释记录。[完整运行](run.sh)分两轮，每轮用[既有受限调用器](../hia_runtime_large_arrays/large.py)对固定原文各装配两次，逐一检查 Core 与机器码，再对照 VM 和 x86-64 的返回、输入、输出、工作区与保护标记。单例 VM 限 300 万步，原生子进程 CPU 5 秒、墙钟 25 秒、地址空间 384 MiB。没有运行用户提供的程序、候选代码或输出字节。

[累计核对](merge.py)要求两轮回执一致、前批 334 条清单及其测量一致、五个变更对照均拒绝。成功后新增 349、418、419 三条非空路径，预期剩余 331 条。只有运行成功并保留实际 events.jsonl 后才能计入原生覆盖。可在新目录复核已产生的报告。

~~~bash
P="$T/pages"
python3.12 -IB "$D/merge.py" "$R" "$B" "$P/events-1.jsonl" "$P/events-2.jsonl" "$T/reviewed"
diff -r "$P/result" "$T/reviewed"
~~~
