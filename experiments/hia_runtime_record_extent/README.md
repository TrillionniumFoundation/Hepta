# 467 号固定大缓冲区夹具

本批接在 [catalog_projection](../hia_runtime_catalog_projection/) 之后，单独测试 [Runtime 398ab992 的 467 号原文](https://github.com/TrillionniumFoundation/hepta-runtime/blob/398ab992e334d2971b754953bdcc699c91c85d6b/hia/native/public_process_record_io_v1.hepta)。只验证内存中的长度、位置、状态和分段拼合。名称是 64 个重复字母。元数据、响应、时间、标记和所有内容均来自固定合成数组。全程没有读取名称指代的资源，也不会执行返回的描述符。

## 单独限定容量的原因

原文要求 4194304 字节内容区加 64 字节头。原有调用器输出上限正好少 64 字节，在那种布局下只会得到容量提示。原调用器和小数组批次均保持不变。本目录 [专用补丁](fixture.patch) 只作用于经核对的私有临时副本，三个容量都改为相等判断。仅容许下面这一种形状，任何一项偏大或偏小都不进入 f0。

| 区域 | 本批固定字节数 |
| --- | ---: |
| 输入 | 128 |
| 输出 | 4194368 |
| 工作区 | 4198400 |
| 传输头和四个边界标记 | 96 |
| 单次传输 | 8392992 |

保留原有源码和镜像检查、两次组装、VM 与原生全量比较、步数与 CPU 限制、调用器隔离及四个标记。源模板和临时副本分别固定摘要。宿主 as 只组装固定的 Linux x86-64 测试入口。其 214 字节预期 SHA-256 为 `aead33e512427ad56d411f0297cc5847bff3cb4272260ac647e7f95ce7f1cb09`。预期值依据同一指令布局独立编码，并用原 214 字节模板的已知摘要校验该编码计算。实际入口字节仍须在 Linux 验收时重建比对。

## 数据与对照

- 第一组将 14 个字节分成 7 加 7。第二组是带 2100 个重复字母的 JSON。其工作区中的内容起点为 2184，第一段长度 1912，第二段恰好从 4096 开始。
- 每组九次中间移交之后核对完整终态。每个阶段都按约定比较两份 64 字节记录。接下来写入的响应、位置和顺序全部预设。末项对照使用相同形状、不同声明长度，应返回 0xffffffff。
- [独立数学预期](extent_math.py) 按显式字段宽度生成 160 字节记录，分别计算两次分段的偏移、剩余额度和应返正文。合格条件包含整个输出与工作区的所有零字节。冻结数据压缩存储，原生比较不省略空白区段。

## 复验

H、R 分别为 Hepta、Runtime 可信源码根。解释回放需要 Node.js 20 以上和 GNU patch，使用测试解释器副本。

~~~bash
set -eu
D="$H/experiments/hia_runtime_record_extent"
P=$(mktemp -d)
cp "$R/experiments/hia_arm64_portable_inputs/core8.mjs" "$P/core8.mjs"
patch --batch --fuzz=0 -d "$P" -p1 < "$H/experiments/hia_runtime_public_read/core8.patch"
patch --batch --fuzz=0 -d "$P" -p1 < "$D/extent.patch"
node "$D/check.mjs" "$R" "$P/core8.mjs"
~~~

[冻结记录](portable.json) 经两轮 V8 与独立快照恢复一致，SHA-256 为 `230c1ed3f5d54dc7b86adab3f3cffa7f4835c8b2d291ca26a577a355fd2ea1d1`。每轮 21 次调用含 2 次正例、18 次移交和 1 次拒绝。解释器 275241 步加 2030 次入口。Linux 预期 Core VM 277271 步，逐字节比较 176252832 字节。

首条命令做 Python 3.12 静态验证。第二条运行两轮 Linux 原生与 Core VM 核对、13 个单字段负控、清单核对。B 至 L 沿用上一批参数，K 为 catalog_projection 的完整输出，W 为新私有工作目录。需要 GNU patch、GNU binutils、Linux x86-64、4 KiB 页、libseccomp。保持单例 300 万步、5 秒 CPU、25 秒墙钟和 384 MiB 地址空间。

~~~bash
bash "$D/run.sh" "$R"
bash "$D/run.sh" "$R" "$B" "$T" "$X" "$Y" "$S" "$A" "$Z" "$N" "$F" "$G" "$Q" "$L" "$K" "$W"
~~~

双轮完整验收通过后，剩余总数预期从 235 降至 234，读取入口从 138 降至 137。此夹具不适合需要 256 MiB 工作区或其他输入形状的原文。
