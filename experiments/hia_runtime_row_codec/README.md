# 合成行记录的 JSON 编码、回读与归一化

本批仅运行 [Runtime 固定原文](https://github.com/TrillionniumFoundation/hepta-runtime/tree/398ab992e334d2971b754953bdcc699c91c85d6b/hia/native)的内存计算。表里 11 行都是[合成颜色数据](records.json)，协议里的模式、名称、时间和状态均是字段。没有系统记录查询、网络、文件回调或业务动作。

## 哪些调用计为正例

* 清单 462，public_process_list_rows_v1.hepta。将行表编码成 PJLSQ001，检查按 UTF-8 字节相同的标签选择、数字顺序、相同时间保持输入顺序、两种模式、转义、64 位时间值和结果数量。四组有八个非空结果。
* 清单 475，public_read_transport_result.hepta。用 462 实际写入的 JSON 正文或另外四个合成输入构建内存帧，取回 HRTRR001 中的 HJSVS002 原始请求。只把这一步记作交接。
* 清单 545，serde_json_span.hepta。对上述请求做 JSON 解析和规范输出，直接把返回的 HJSVR002 字节送回 475。检查 475 最后一次返回的正文。十二个成功结果中八个正文应保持不变，四个会发生重排、空白或转义规范化。545 仅作依赖，不计入新增覆盖，也不给同源的 753 加分。
* 再用截断 JSON 串起一次请求、解析诊断和最终拒绝。另查头部过短、输出与工作区刚够或不足、没有匹配、非法模式、无回包、数字前导零和超过 u64 可表示范围。仅字节完全符合预期的结果通过。诊断、控制和交接均不计入非空路径。

[Python 判据](codec.py)使用整型排序和标准 JSON 库。[V8 判据](cases.mjs)使用安全整数、稳定排序和递归键排序。四份需要归一化的 JSON 使用互异的普通 ASCII 键、字符串、小整数、数组、布尔或空值，不推断重复键、浮点或任意 Unicode 键的规则。每一步都检查整个输出缓冲区，再取实际结果连接下一步。这里只验证固定内存协议，无法证明数据来源或服务行为。

## 已复核的解释记录

[V8 预检](portable.json)连续两轮一致。单轮 61 次，含 20 次正例、13 次交接、12 次依赖、5 次控制、11 次拒绝。计入函数进入后，预计 VM 每轮 6,215,698 步，单个调用不超过 592,598 步。预计两向传输各 1,199,897 字节。解释记录不计为原生执行证据。

可选使用 Node.js 20 以上版本重放。H 和 R 分别指向含本目录的受信 Hepta、上述固定 Runtime。补丁只写入新目录，并在加载前核对摘要。借用期内只允许复制或在这份 JSON 解析器内调用 f77 只读扫描，检查其参数、结果和指令集合。

~~~bash
set -euo pipefail
umask 077
D="$H/experiments/hia_runtime_row_codec"
T=$(mktemp -d)
patch --batch --fuzz=0 -o "$T/core8.mjs" "$R/experiments/hia_arm64_portable_inputs/core8.mjs" < "$D/core8.patch"
node "$D/check.mjs" "$R" "$T/core8.mjs"
~~~

## 增量验收

先完成[两仓冷启动重放](../hia_runtime_linux_replay)和[分页重放](../hia_runtime_text_pages)。B 和 P 分别指向这两个实验保留的可信工作目录，包含各自两轮回执与 result。T 是私有可执行临时目录。下列第一项只复算判据和布局，第二项才执行原生对照。

~~~bash
D="$H/experiments/hia_runtime_row_codec"
python3.12 -IB "$D/measure.py"
timeout --kill-after=10s 30m bash "$D/run.sh" "$R" "$B" "$P" "$T/codec"
~~~

[验收程序](measure.py)复用 [Linux 受限调用器](../hia_runtime_large_arrays/large.py)，每轮先两次装配三份固定原件并核对 Core 与机器码，再对照 VM 和 x86-64 的返回、输入、输出、工作区与保护标记。单例 VM 限 300 万步，原生子进程 CPU 5 秒、墙钟 25 秒、地址空间 384 MiB。无外部输入程序、候选载荷或输出字节执行。

[累计核算](merge.py)要求两轮回执相同、前两批逐项通过复验、五组错误回执对照均拒绝。通过后预期从 331 减到 329 条，只增加 462 和 475。以下命令仅重查保留的回执。

~~~bash
C="$T/codec"
python3.12 -IB "$D/merge.py" "$R" "$B" "$P" "$C/events-1.jsonl" "$C/events-2.jsonl" "$T/reviewed"
diff -r "$C/result" "$T/reviewed"
~~~
