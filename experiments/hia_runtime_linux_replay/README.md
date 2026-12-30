# 从两份源码检出重放 Runtime 三缓冲入口

在可信 Linux x86-64 私有构建目录中，先按 [Hepta 现有冷启动流程](../hia_dispatch_release)生成分发汇编器、旧版工具和 791 条逐路径账本。再用同一套工具分别重放已归档的 63 次打包调用，以及 146 次投影、字典操作和对照。每次调用都先用 Hepta 宿主 VM，再运行同一份固定原文直接汇编出的入口。无外部请求，无服务注册，所有报文和写入结果都只当作数据。

## 环境与一次性重放

H 为包含本目录的 Hepta 可信固定检出，构建依赖沿用 [bd83e57](https://github.com/TrillionniumFoundation/Hepta/tree/bd83e57e522d5717e22e8b2bd2aded9208f0caaa)。R 为 [hepta-runtime 398ab99](https://github.com/TrillionniumFoundation/hepta-runtime/tree/398ab992e334d2971b754953bdcc699c91c85d6b) 的完整固定检出。无需 Git 历史。原件清单仍按 [27536d0](https://github.com/TrillionniumFoundation/hepta-runtime/tree/27536d056f1e61517b6e3a02358461c034c149f6) 计算。[准备脚本](catalog.py)在 R 中逐一校验 791 份文件，仅投影这 121,163,662 字节到新的只读文件集合，避免后续实验影响原始顺序。另校验五份 V8 记录。

使用普通用户、4 KiB 页、/usr/bin/python3.12、GNU Bash、binutils、coreutils、diffutils、patch、sed、tar、xz、util-linux 和 libseccomp.so.2。可用 Ubuntu 24.04 x86-64 主机。临时目录要在两个检出之外，支持执行临时文件和 seccomp。入口不下载安装依赖，无需 Mac、预构建缓存、Node 或第三方 Python 包。只在干净可信的固定检出上运行。

~~~bash
set -euo pipefail
umask 077
H=$(pwd -P)
D="$H/experiments/hia_runtime_linux_replay"
W=$(mktemp -d)
timeout --kill-after=20s 120m bash "$D/run.sh" "$R" "$W/replay"
~~~

单独核对输入布局可执行 `python3.12 -IB "$D/preflight.py" "$R"`。它据 Python 参考逻辑复核 12 对有效投影、12 次字典转移、全部 146 条依据的分类与长度总计，不执行原生程序。

完整入口依次进行以下核验。

1. [冷启动](../hia_self_release)内部资格检查仍限 180 秒。核对 hia-complete、hia 和[重建清单](../hia_runtime_corpus)的固定 SHA-256。全量发码复核时不执行 791 项的输出。
2. [原打包回执](../hia_runtime_memory_packing)必须与新的 63 次结果逐字节一致。另运行旧的语义复核、十项回归与累计去重。生成的打包结果不写成程序，也不加载或调用。
3. 两轮[受限调用](compare.py)各重新汇编九份受信原件两次。新一轮的输入仅来自固定 JSON、合成字节及已经逐字节核对的同轮中间数据。两轮各输出一份 JSONL，必须完全相同。原生调用器与部署无关。
4. [回执检查](review.py)核对各自的源码、Core、机器码、ABI、预算、输入、输出和状态记录。十项变更对照要求能够拒绝错误角色、计步、容量或摘要。最后调用既有累计脚本，按路径合并并分别按原文及机器码去重。任一失败或超时均不能计为新原生正例。

## 原生验收条件

下表列的是预期验收规模。只有完整命令成功且已保留实际回执才构成新的原生执行记录。之前 63 次的实测摘要为 `90f7af39f3a6ce8ed81a7bf76fd53f0ebf6bea22b545ff0a66672af0bde915e8`。

| 每轮新增测试 | 次数 | 判据 |
| --- | ---: | --- |
| [JSON 投影](projection.py) | 58 | 529 直接路径与 536 或 537 → 539 → 535 路径。核对中间帧、UTF-8 字节范围、转义、嵌套、顺序、容量与诊断。返回值 192 指头长度，继续比对后附的 ID 和名称。 |
| [键表转移](key_table.py) | 45 | 两种解析器输出一致后，把交替选中的实际帧送给 540。区分整数和字符串键，核对覆盖、删除、重复及错误后表状态。 |
| [空对象](controls.py) | 31 | 615 的唯一成功报文为规范空对象。另核对未知字段、转义、错误格式及扩容。 |
| [固定前缀](controls.py) | 12 | 328、623 仅容许零长度输入。检查两种足量容量、短一字节及错误次序。只比对返回字节和尾区，不执行内容。 |

每轮 24 条正例、58 条依赖、35 条控制、29 条拒绝，预计 14,600,057 个 VM 步。V8 计步加函数进入次数应与 VM 对齐。正例只归入 529 和 535。若全部通过，剩余路径从 336 降至 334，目标清单 SHA-256 为 `368a88107f92e2b9220e6f6495bbf663b1a58fc458801d77298c2fd60b78c9fb`。不把控制、依赖或已计入的路径重复折算。这里核对数据转换，没有执行任何报文中的方法或资源操作。

## 资源边界和回执

- 535、539 的工作区各为 96 MiB。[已有流式调用器](../hia_runtime_large_arrays/large.py)比较原生与 VM 的完整读回，包括保护标记。对固定样例，V8 写入的每一页均保留非零字节。另提取非零 4 KiB 页，以页号排序后核对稀疏摘要。该判断不推广至任意程序的零写入。
- 普通受限调用限 CPU 5 秒、墙钟 25 秒、地址空间 384 MiB。两个空输入前缀复用[既有 prior_state 调用](../hia_runtime_entry_batch/batch.py)，限 CPU 2 秒、墙钟 4 秒、地址空间 48 MiB，读回输出、工作区及状态字。每次 VM 调用至多 300 万步。每个新批次预计发送 2,723,665,365 字节，逐字节核对 2,723,665,405 字节。文件只保存摘要。
- 完整运行成功后，`$W/replay/result/` 下包含 events.jsonl、summary.json、inventory.json、remaining.jsonl。保留 ledger.jsonl、packing.jsonl 和两轮 events 文件可复验回执。仅凭两份相同记录不能证明执行来源或通用安全性，完整命令仍须由受信运行器执行。保留的信任依赖包括冷启动工具、校验脚本、OS 和 CPU。

以下命令在已完成的目录上重复核验新记录，不执行 HIA。

~~~bash
B="$W/replay"
python3.12 -IB "$D/review.py" --ledger "$B/ledger.jsonl" --references "$R" \
  --records "$B/events-1.jsonl" --repeat "$B/events-2.jsonl" --destination "$B/checked"
for file in events.jsonl summary.json inventory.json remaining.jsonl; do
    cmp "$B/result/$file" "$B/checked/$file"
done
~~~
