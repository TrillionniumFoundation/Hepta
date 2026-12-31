# 内存记录回读与时间格式化

本实验使用[四条颜色记录、九组时间值](records.json)，只调用[七份固定 HIA 原文](https://github.com/TrillionniumFoundation/hepta-runtime/tree/398ab992e334d2971b754953bdcc699c91c85d6b/hia/native)的字节计算。所有名称和状态都是测试字段。原协议中的目标、目录、可执行文件等字段只放空字符串。无主机探测、设备访问、任务执行或服务调用。

## 四次完整字段回读

1. 清单 468 将 PJRCQ001 内的 JSON 转为 PJRCR001。对照 17 个字段的位置和长度、存在位图和字符串位图、缺省值与布尔值，含转义、代理对、空值和额外嵌套字段。核对输出恰好、短头部、工作区不足、重复键、缺字段及截断输入。
2. 从 468 实际返回的描述符取出时间、模式、ID、标签和状态，输入 462 得到单行 JSON。原始数据经不同表示保留至下一步。
3. 把实际正文送给 380。该模块先后请求 JSON 诊断、归一化和缩进。只按顺序响应这三种请求。每次核对 HPRGA001、序号、类型、位置、范围和重试计数，分别把收到的字节交给 542、544、382，把实际回包放回指定的内存位置。比较 380 的最终 HRCFGM01 正文与预期缩进 JSON。
4. 对单独的截断 JSON，要求 542 诊断到达 380 后直接输出列号，不继续格式化。此路径只作控制。所有中间请求及其依赖都不计业务覆盖。

## 独立时间格式化

374 负责把秒和纳秒转换为毫秒，生成指定格式的 JSON 文本。用两套宿主浮点计算和 JSON 库交叉核对时间、转义、字段顺序及完整文本。包括 0、1 纳秒、接近进位和小数尾数。明确核对 1 纳秒按这组运算取整得到的 1.0000000000000002e-6。只将五个正常状态计入正例，另四种状态视作控制。二进制状态和输出中的健康描述仅表示固定测试数据，不证明任何系统状况。

## V8 预检

[解释记录](portable.json)连续两轮一致。单轮 60 次，含 13 次正例、13 次交接、17 次依赖、11 次控制、6 次拒绝。预计 VM 每轮 4,204,602 步，单次最高 368,183 步。预计双向传输各 7,774,367 字节。V8 证据不能计为原生执行。

可选使用 Node.js 20 以上版本核对。H 指向包含本目录的 Hepta，R 指向 Runtime 398ab992e334d2971b754953bdcc699c91c85d6b。补丁只对新的解释器副本生效，使用前先核对摘要。新增的专用借用检查仅允许固定的只读字段读取和 UTF-8 读取函数，另保留原有范围复制。

~~~bash
set -euo pipefail
umask 077
D="$H/experiments/hia_runtime_record_view"
T=$(mktemp -d)
patch --batch --fuzz=0 -o "$T/core8.mjs" "$R/experiments/hia_arm64_portable_inputs/core8.mjs" < "$D/core8.patch"
node "$D/check.mjs" "$R" "$T/core8.mjs"
~~~

## Linux 原生复核

B、P、C 依次指向[冷启动重放](../hia_runtime_linux_replay)、[分页](../hia_runtime_text_pages)、[行编码](../hia_runtime_row_codec)已完成的私有工作目录。T 需在允许执行的私有文件系统内。第一条 Python 命令只复验布局和依赖，第二条才重跑固定机器码。

~~~bash
D="$H/experiments/hia_runtime_record_view"
python3.12 -IB "$D/replay.py"
timeout --kill-after=10s 30m bash "$D/run.sh" "$R" "$B" "$P" "$C" "$T/view"
~~~

[独立判据](record.py)只读固定夹具。[重放脚本](replay.py)的布局预检从解释记录中恢复 13 个短期工作区，检查其完整摘要、下一步请求、应答和最终返回。在原生路径中，接续时只采用上一轮 VM 实际工作区，并逐字节对照 x86-64 输出。不会把固化的工作区注入原生调用。两轮分别对原文重装配两次，核对 Core、机器码、输入、输出、返回、工作区和边界标记。[调用器](../hia_runtime_large_arrays/large.py)每例限制 VM 300 万步，原生子进程 CPU 5 秒、墙钟 25 秒、地址空间 384 MiB。

[合账](merge.py)要求前面三批的实测记录与基线逐一匹配，两轮新记录完全一致，六类变更对照均遭拒绝。通过后才可新增 374、380、468 三项，预期剩余 326 项。382、462、542、544 仅作依赖。未涵盖任意 JSON、超出小型回包的工作区增长、外部观测或端到端服务行为。

~~~bash
V="$T/view"
python3.12 -IB "$D/merge.py" "$R" "$B" "$P" "$C" "$V/events-1.jsonl" "$V/events-2.jsonl" "$T/reviewed"
diff -r "$V/result" "$T/reviewed"
~~~
