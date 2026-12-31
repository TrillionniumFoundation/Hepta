# 公开配置的双版本内存目录

本批接在 [layout_projection](../hia_runtime_layout_projection/) 之后。固定 [Runtime 398ab992](https://github.com/TrillionniumFoundation/hepta-runtime/tree/398ab992e334d2971b754953bdcc699c91c85d6b) 的 [六份 HIA 原文](../hia_runtime_corpus/sources.jsonl)。字段位置参考公开的 [配置定义](https://github.com/TrillionniumFoundation/hepta-runtime/blob/398ab992e334d2971b754953bdcc699c91c85d6b/hia/scripts/config_schema.py) 和 [双版本格式测试](https://github.com/TrillionniumFoundation/hepta-runtime/blob/398ab992e334d2971b754953bdcc699c91c85d6b/hia/tests/hia_native/config_native_jobs.py)。这些程序在测试中只处理封闭的内存数据。

## 测了什么

- 296、298 分别把同一份人工 HRCFGJ01 文本帧转成含 19 和 20 个主机字段的 HRCFGA01 目录。两者只计依赖。根节点含六个字段，单个记录占 64 字节，文本占用按 8 字节对齐。夹具故意让一个标签从 1 字节变成 9 字节，目录内后续偏移随之变化。
- 376 接收 19 字段目录，200、377、448 接收 20 字段目录。每个版本都验证 Linux 和 macOS 标签。200 比较名称、目标和目录的长度及拼接。其余三个比较平台编号、目标长度和实际字节。将另一个版本的完整目录交给这四个入口，各自应返回 0xffffffff。
- 第三个例子只做对照。关闭样例布尔字段后，200 仍投影基本字段，另外三个返回固定的不可用说明。四次均不计成功。所有标签均使用保留的 .invalid 后缀或单纯的内存字符串。不做名称解析、设备调用、外部权限修改或真实配置加载。平台名称只用于数据分支。
- 两次独立正例、一次对照和一次布局不符，共 16 次目录传递。传递前核对完整构造输出，接收方使用实测字节。[独立预期](catalog_math.py) 按公开字段和固定布局重新计算所有目录、输入与输出。两种语言的计算分别采用顺序分配和显式偏移。

## 复验

H、R 是固定 Hepta、Runtime 源码根。可选解释回放需要 Node.js 20 以上和 GNU patch。临时补丁逐模块匹配完整版本头。200、376、377 是 v9，448 与两个构造器为 v8。仅在四个读取入口允许指定编号、指定签名的 u8 返回辅助函数。沿用原有运算、类型、区间和步数检查。未修改原文或正式解释器。

~~~bash
set -eu
D="$H/experiments/hia_runtime_catalog_projection"
P=$(mktemp -d)
cp "$R/experiments/hia_arm64_portable_inputs/core8.mjs" "$P/core8.mjs"
patch --batch --fuzz=0 -d "$P" -p1 < "$H/experiments/hia_runtime_public_read/core8.patch"
patch --batch --fuzz=0 -d "$P" -p1 < "$D/catalog.patch"
node "$D/check.mjs" "$R" "$P/core8.mjs"
~~~

[冻结回执](portable.json) 的两轮 V8 输出及按标签恢复后的重放均一致。SHA-256 为 `901f849c7ccdf06eeefeda584ead5b5984dd95a7dd1c3103932dfbdf972e3285`。每轮 22 次调用，包括 6 次依赖、8 个正例、4 次对照和 4 次布局拒绝。V8 执行 7336261 步加 115561 次入口。Linux 每轮预期 Core VM 7451822 步，完整比较 980316 字节。

第一条命令在 Python 3.12 静态核对夹具。第二条复用 [上一批的固定比较器](../hia_runtime_layout_projection/static_batch.py) 和 [Linux 调用器](../hia_runtime_large_arrays/large.py) 实测。B 至 Q 依次沿用上一批参数，L 为 layout_projection 完整输出，W 为新的私有工作目录。要求 Linux x86-64、4 KiB 页、GNU binutils、libseccomp。每数组仍限 65536 字节，每例仍限 300 万步和 5 秒 CPU、25 秒墙钟、384 MiB 地址空间。

~~~bash
bash "$D/run.sh" "$R"
bash "$D/run.sh" "$R" "$B" "$T" "$X" "$Y" "$S" "$A" "$Z" "$N" "$F" "$G" "$Q" "$L" "$W"
~~~

只有两轮原生与 VM 回执一致、字段负控和清单检查通过后，才将总剩余项从 239 计到 235，读取入口从 142 计到 138。大容量输入另行评估。
