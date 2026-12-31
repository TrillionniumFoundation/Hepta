# 跨层帧拼合与时间换算

本实验在 [上一批分段投影](../hia_runtime_segment_projection/) 后验证四条固定内存调用链。输入取自 [Runtime 398ab992](https://github.com/TrillionniumFoundation/hepta-runtime/tree/398ab992e334d2971b754953bdcc699c91c85d6b) 的 [791 项原文索引](../hia_runtime_corpus/sources.jsonl)。11 份原件均以各自的 f0 调用。下表中的列表示预先写明的固定测试顺序。不会把返回字节当成操作指令，也不调用服务、设备或系统资源接口。

| 外层 | 正文 | 拼合 | 格式化依赖 | 模式 | 预期毫秒 |
|---:|---:|---:|---:|---:|---:|
| 191 | 182 | 189 | 184 | 1 | 10123 |
| 463 | 182 | 189 | 184 | 2 | 18446744073709551615 |
| 212 | 207 | 210 | 208 | 4 | 0 |
| 470 | 207 | 210 | 208 | 1 | 1 |

- 每条链有四对真实字节往返。外层到正文一次，正文到拼合一次，拼合到格式化两次。每次先检查整个请求切片，再把实际切片交给固定的下一份 HIA 原文。后者的实际返回字节回填上一层缓冲区。214 单独解析两个 ASCII 标签，实际返回的 256 字节头和标签参与同批四个中段的拼合。
- 预置的合成数据包含 17 对偏移与长度、反序放置的两个标签、UTF-8 正文、时钟值与状态字。时钟、名称、配置、外部结果、标记及最后一次同内容回送都由测试直接提供。没有真实业务进程、审计写入、服务调用、设备、网络或用户数据。记录中的布尔值只是合成字段。外部步骤没有得到本实验验证。
- [JavaScript 预期值](cases.mjs) 以整数计算秒乘 1000 加纳秒除以 1000000 的商。[Python 预期值](chain_math.py) 先合并成任意精度纳秒，再整除。另对两个拼合入口各检查大于最大毫秒一单位和纳秒分量等于 10⁹ 的拒绝结果。两种结果分别为 0xfffffff9 和 0xffffffff。
- 每轮 62 次中间移交、12 次依赖、12 次终态、12 次拒绝。仅外层、正文、拼合三组的 12 个成功终态计入候选。191 与 463、212 与 470 各自同源但分开回放，合计八条路径、六种原文。184、208、214 均只算依赖。

## 复验

H 为 Hepta 根，R 为固定 Runtime 根。可选解释回放需要 Node.js 20 以上与 GNU patch。补丁仅替换测试解释器中的固定模块名列表，直接接在 public_read 的变体之后。

~~~bash
set -eu
D="$H/experiments/hia_runtime_frame_chain"
P=$(mktemp -d)
cp "$R/experiments/hia_arm64_portable_inputs/core8.mjs" "$P/core8.mjs"
patch --batch --fuzz=0 -d "$P" -p1 < "$H/experiments/hia_runtime_public_read/core8.patch"
patch --batch --fuzz=0 -d "$P" -p1 < "$D/chain.patch"
node "$D/check.mjs" "$R" "$P/core8.mjs"
~~~

[冻结记录](portable.json) 的两轮 V8 回放逐字节相同，SHA-256 为 `b232a6a5e3833d51b741f0a0631fddde037b1ae37ba386c26153e857715d358e`。每轮 826449 步加 8112 次函数入口。每个缓冲区按非零区段保存，恢复时补齐间隔及余量。Linux 验收应比较完整传输和四段边界标记共 1781161 字节，Core VM 应为 834561 步。

首条命令用 Python 3.12 对冻结数组做独立静态核对。第二条重验前批后，执行两轮 Linux x86-64 原生与 Core VM 对照。B、T、X、Y、S、A、Z、N 沿用上批参数。F 为 segment_projection 的完整输出，W 为新的私有工作路径。沿用 4 KiB 页、libseccomp、GNU binutils 和 [固定调用器](../hia_runtime_large_arrays/large.py)，单例上限为 300 万步、5 秒 CPU、25 秒墙钟和 384 MiB 地址空间。每轮从固定源码组装两次，要求产物一致。

~~~bash
bash "$D/run.sh" "$R"
bash "$D/run.sh" "$R" "$B" "$T" "$X" "$Y" "$S" "$A" "$Z" "$N" "$F" "$W"
~~~

解释回放不改变累计数字。只有完整双轮和 11 项单字段改动负控均通过，并核对清单摘要后，剩余路径才可从 268 降为 260，其中读取入口从 171 降为 163。
