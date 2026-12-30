# 七个 Runtime 三缓冲区入口的原生对照

[预检记录](https://github.com/TrillionniumFoundation/hepta-runtime/blob/54f82e39baf0510a5d3a8ae2981a92643e21a2ab/experiments/hia_arm64_portable_inputs/receipts.jsonl)有 63 条合成调用。这里按相同标签重建请求，在 Hepta 宿主 VM 和 Linux x86-64 直接发出的 flat 代码上逐项重放。每轮完整比较 30,797,716 字节，含输入、输出、工作区、头和四处边界标记。另对齐 V8 预检的输入、初始内存、预算、返回字、最终工作区和输出摘要。步数单独记录，两套解释器的步数未参与语义判定。

[回执](events.jsonl)所用原件全部来自 [hepta-runtime 27536d0](https://github.com/TrillionniumFoundation/hepta-runtime/tree/27536d056f1e61517b6e3a02358461c034c149f6)。每个原件重新装配两次，两轮独立全量重放的回执逐字节一致。新增 7 条非空路径，含 1 条历史测试。有效样例共 24 条，按原文与输入摘要排重。另有两条重复请求改变状态的对照，以及 37 条明确拒绝。累计从 343 条剩余记录降至 336 条。包含最早的 126 条记录后，总计 331 个业务路径、266 份原文、265 份机器码。分组与去重见[台账](inventory.json)。

## 实际串联与边界

- 540 的整型与字符串键分别由内存字典建模。验证八次替换、删除等状态变化，逐次核对 192 字节回包和全部工作区。未启动任务。
- 285 和历史路径 774 都接收 540 的八份原始回包。逐区间核对模块表、位置、对齐与正文。同一输入的两份成品长度相差 160 字节。
- 671 的 856,378 字节输出直接传给 664，作为后者第四段输入。验证两组不同的数据，成品均为 1,648,234 字节。
- 270 和 605 覆盖十四段及十七段数据的目录、位置、内容与容量边界。

[参考判据](samples.py)独立构造头、载荷与变化字段，并对固定内嵌区核验先前解释结果的摘要。输出仅当作内存字节。**未加载或运行打包结果。** 该实验不证明其中指令的行为，也不检验部署、服务、网络或真实数据。测试只针对受审阅的固定原件和固定输入。

[专用调用器](caller.S)沿用[大数组实验](../hia_runtime_large_arrays)的帧布局。四个容量立即数字节变化，输入、输出分别上限 2 MiB，工作区上限 4 KiB。CPU 限 5 秒，实际时限 25 秒，地址空间 64 MiB，禁用落盘写入，沿用只允许启动、标准流读写及退出所需系统调用的受限环境。宿主汇编工具只构建 214 字节测试调用器。HIA 正文来自固定源码的直接汇编。虚拟机单次限 300 万步，664 和 671 提高至 4000 万步。没有改动已发布的观察器。

## 复验

使用 Python 3.12。D 是本目录，H 是用于复验的原始 Hepta 91abfa71 检出，R 是上述 Runtime 原件目录。与[早期入口复验](../hia_runtime_entry_batch)相同，设置 W、SEED、LEDGER。LEDGER 必须是冻结的 791 条清单。PORT 指上文 hepta-runtime 54f82e3 的 receipts.jsonl。T 为私有空目录。以下命令从包含本实验的 Hepta 根目录运行。

```sh
D=experiments/hia_runtime_memory_packing
PRIOR=experiments/hia_runtime_large_catalog/remaining.jsonl
python3.12 -IB "$D/review.py" --records "$D/events.jsonl" --portable "$PORT" \
  --ledger "$LEDGER" --prior "$PRIOR" > "$T/summary.json"
cmp "$T/summary.json" "$D/summary.json"
python3.12 -IB "$D/test_memory.py" --portable "$PORT" --ledger "$LEDGER" --prior "$PRIOR"
python3.12 -IB "$D/continue_ledger.py" --ledger "$LEDGER"
```

如需复核计步，令 R2 指向 [hepta-runtime b94b42b](https://github.com/TrillionniumFoundation/hepta-runtime/tree/b94b42bdf06de48b69aa760dfd5f7446872fd28b) 检出。V8 预检共 84,500,859 步，另加 34,476 次函数进入，63 条逐项换算均等于 VM 计步。这里的步数不衡量 CPU 耗时。

```sh
node "$R2/experiments/hia_portable_message_chain/check.mjs" --native-receipts "$D/events.jsonl"
```

上述复核只比对回执、语义判据与汇总。验证实际执行及中间状态需在可信 Linux x86-64 环境使用 libseccomp 与 GNU binutils，另建私有空目录 S，允许执行临时调用器。

```sh
python3.12 -IB "$D/compare.py" --root "$H" --runtime "$R" --ledger "$LEDGER" \
  --compiler "$SEED" --dispatch "$W/hia-linux-x86_64/hia" --scratch "$S" \
  --first experiments/hia_runtime_entries --second experiments/hia_runtime_entry_batch \
  --base experiments/hia_runtime_business_examples --portable "$PORT" --prior "$PRIOR" > "$T/events.jsonl"
cmp "$T/events.jsonl" "$D/events.jsonl"
```
