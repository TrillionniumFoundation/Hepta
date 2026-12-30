# 让 9,500,000 字节的工作区可以分段核对

[原第 640 项](../hia_runtime_record_streams/vm_chain.py) 在小工作区内返回 9,442,160 字节的需求。本实验使用原 HIA 源码、原平坦机器码和同样的三组内存数据，在 Linux x86-64 完成 VM 及原生调用。未使用名称标识的任何外部资源，未在运行服务中安装或变更配置。

## 如何复核

原测试容器允许 8 MiB 请求、8 MiB 输出和 16 MiB 工作区。上一版适配器要在同一次请求携带完整旧状态，再将整个新状态合入输出。本次保持容器原有资源上限。

- [主机对照](observe.py)把旧状态按 4 KiB 分页，记录含非零字节的连续区间。独立恢复后重比完整状态。若请求加有效区间仍超出 8 MiB 则停止。
- [HIA 生成器](windows.hepta.inc)读取长度、窗口编号和区间，检查顺序、范围和总长，直接写出参数适配代码。与独立的字节模型逐条相符后才接入原有 HIA 打包器。原程序来自固定清单，原文和正文摘要均须匹配。观察代码只用于本地固定测试输入，不作为可处理任意请求的服务。
- 每步从相同输入和状态重放两次，分别返回前 5,242,880 字节及后 4,257,120 字节，每次还返回整个 74,016 字节输出和返回字。两份都要与同一步 VM 对照一致。后继状态取自该步对照结果。这个方法依赖确定性和无外部副作用，不能把分次观察解释成单个执行过程中的原子快照。

[回执](summary.json)每轮有 72 个逻辑步骤、99 次原生运行、368,094,812 字节比较。容量控制一次，非空完成三次，24 次移交和 44 次依赖均不重复计入。两轮独立重建回执完全相同。[生成器测试](controls.json)包含 12 个合法描述和 15 个拒绝。离线核对只重新推导报文和布局，工作区变化需要完整重放确认。

[累计表](inventory.json)按[上一批](../hia_runtime_envelopes)的 415 个剩余条目计，新增第 640 项，固定的 788 条常规完整路径中 374 条有非空成功样例，[剩余 414 条](remaining.jsonl)。重复内容按实际独立重放记录路径，另按原文和机器码分别去重。这个清单没有计算部署能力。

## 重放

使用[原批次](../hia_runtime_record_streams)的 H、R、LEDGER、SEED 和 W。H 为包含本目录的 Hepta 源码树，R 为固定 791 份 Runtime 语料的根目录。要求 Linux x86-64、Python 3.12 和原有限制器依赖。目录路径使用绝对路径。

~~~bash
set -euo pipefail
umask 077
E="$H/experiments"
D="$E/hia_runtime_window_replay"
M="$E/hia_runtime_record_streams"
T=$(mktemp -d)
python3.12 -IBS "$D/review.py" "$M" "$LEDGER" "$D/events.jsonl" | cmp - "$D/summary.json"
bash "$D/ledger.sh" "$H" "$LEDGER" | cmp - "$D/remaining.jsonl"
bash "$D/ledger.sh" "$H" "$LEDGER" --summary | cmp - "$D/inventory.json"
mkdir "$T/checks"
python3.12 -IBS "$D/controls.py" "$H" "$SEED" "$T/checks" | cmp - "$D/controls.json"
for n in 1 2; do
  mkdir "$T/run$n"
  python3.12 -IB "$D/replay.py" --root "$H" --runtime "$R" --ledger "$LEDGER" \
    --compiler "$SEED" --dispatch "$W/hia-linux-x86_64/hia" --scratch "$T/run$n" \
    --first "$E/hia_runtime_entries" --second "$E/hia_runtime_entry_batch" \
    --base "$E/hia_runtime_business_examples" --model "$M" | cmp - "$D/events.jsonl"
done
~~~
