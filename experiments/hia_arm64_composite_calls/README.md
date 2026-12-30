# ARM64 的 partial_record 复合类型流水线

[实测回执](results.json)记录原始 partial_record 样例在 10 份固定 HIA 模块间的 188 次状态交接。每个模块由 hia-target 从原文重新汇编为 5 个目标对象，逐项比对长度和摘要。只为 Linux AArch64 的私有 f0 显式绑定测试符号。检查完整映射后用 QEMU 用户态运行测试调用者。累计 462 个原件入口、413 个不同 Linux 对象。

| 编号 | 模块 | 调用数 | 只读输入为空 |
|---|---|---:|---:|
| h230 | constructor_owner | 7 | 0 |
| h231 | constructor_render | 4 | 4 |
| h232 | function_admit | 31 | 0 |
| h233 | function_advanced | 6 | 0 |
| h234 | function_records | 54 | 0 |
| h235 | function_render | 38 | 0 |
| h236 | function_terms | 1 | 0 |
| h237 | outer_owner | 5 | 0 |
| h238 | outer_render | 2 | 2 |
| h239 | types | 40 | 0 |

[固定协议](session.py)复用项目已有的 [宿主调度](../hia_scaled_entries/nominal.py)。h231 与 h238 通过可写区承接前一阶段状态，六次只读区为空。其余 182 次含原始文本、控制消息或借用的中间状态。每次先核对上轮存证的输入与初态，再要求独立 Core VM、历史状态摘要和本轮 ARM64 实际返回帧吻合，才传递已核对的状态。最终按规范模型检查 1,312 字节的 Core，SHA-256 为 `cc5fbd9a04e09cfcce62685daa424520e6606d707ccd8c9d35e522e5dad14281`。本次保留 Python 对象桥，测量限于这一条成功协议，未验证通用复合前端、未运行返回的代码，也没有把 188 次内部调用当作 188 个独立输入。

[分块比对](stream.py)将测试调用者的静态帧单独扩至 336 MiB。与此前 32 MiB 布局对照，映射区仅改变帧大小立即数和包段 p_memsz。最大单帧 335,609,952 字节，按 64 KiB 读写，逐次核对头、输入、全部输出与工作区、保护字和 EOF。总计每个方向 49,989,071,432 字节。客体上限仍为 CPU 20 秒，墙钟 12 秒，地址空间 2 GiB，栈 8 MiB。

Core VM 成功轨迹合计 161,486,908 步。h232 的两次扫描实际触发 300 万步限制，按既有离线公式重放，上限分别为 171,181,760 和 141,506,240 步，实用 73,993,129 和 73,582,058 步。其他 186 次沿用 300 万步。深度 128，堆 4 MiB 减 16 字节。每次确认无动态分配、无悬挂所有者或借用。宿主验证程序另限 CPU 1,200 秒、地址空间 2 GiB。未改变生产预算。

## 重放

H 为含前序实验和固定样例的 Hepta 根，KIT 为已核验的 hia-target 与 hia-bind 目录，W 为可执行的私有临时目录。Linux x86-64，Python 3.14 及 Hepta 依赖，qemu-aarch64、clang-21、ld.lld-21、llvm-objcopy-21。可加 `--progress` 将进度写到标准错误。

```sh
set -eo pipefail
D="$H/experiments/hia_arm64_composite_calls"
TMPDIR="$W" python3.14 -IB "$D/verify_composite.py" "$H" "$KIT" | cmp - "$D/results.json"
```
