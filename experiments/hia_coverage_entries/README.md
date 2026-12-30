# HIA 入口实测与未配对边界

从[上批剩余 76 条](../hia_protocol_entries/remaining.jsonl)中，新增 47 条在同一输入和初始状态下走通至少一个有意义的分支。每次比较原生实现与单独运行的 Core VM 的 u32 状态、全部输出缓冲和全部工作区。两次全量运行的[逐次记录](observed.jsonl)逐字节一致，SHA-256 为 2248aee9e4f24e4a7c28fe8c5234be0a15d61f9c031e8622f2d16b3e7b79df55。

| 420 条三缓冲入口，按源码路径去重 | 本批新增 | 累计 |
| --- | ---: | ---: |
| 非空 readbuf 和有效业务分支 | 39 | 342 |
| 空 readbuf，单独验证工作区状态迁移 | 8 | 43 |
| 契约规定空请求 | 0 | 6 |
| 仍缺同输入的两端对照 | — | 29 |

[统计](summary.json)包含主调用 288 次、共 41,841,116 个 VM 步。其中 256 次输入非空，32 次只给工作状态。另按测试属性统计，47 次核对拒绝或异常，155 次从前次输出和状态继续，43 次注入已知状态或模拟观测值，几类可重叠。4 个以前测过的辅助入口共 8 次调用、163,579 步，不重复计入。这里的分母仅含 502 份固定源码中的三缓冲入口。测试针对下列有限路径，不能外推至完整应用、真实服务、任意输入、性能或安全证明。

## 具体行为

- [清单和封装](bundle.py)覆盖 12 条。复用有来源的组件身份，比较 worker-request、agent-store-transport、core-loan、控制器和存储模块清单。以 bytesum 源码检查选择、切换入口和分帧。以同一份核过身份的 bytesum ELF 复用八次检查角色包布局，不安装角色。通过 SQLite 组件适配器取回四份对象并检查交接。串行验证八次所有权状态变动，并分别拒绝逆向变动。
- [构建和目录策略](release.py)覆盖 4 条。比较不同配置的 agent 和发布帧，测试模拟目录项排序、选择、元数据保持及变化分支。worker_report 的清单路径回放至终态，请求路径回放至要求输入长度。所有回调只传入预设值。
- [工作区](workspace.py)覆盖 3 条。两次写入生成一份双模块 JSON，将完整读回交给 core_workspace_json，核对 f0 调用 f1、f1 返回常数 37 的函数体和导出，并拒绝丢失的依赖。事务构建只验包含 namespace_init 组件的初始化帧。
- [AArch64 链接器](arm.py)覆盖 1 条。另由 Core VM 解释历史清单之后加入的 start.hepta 和 runtime.hepta，要求两个支持对象匹配原始摘要。经配对的对象写入器生成两份不同的 f0 标量对象，分别链接，使用[独立参照](../hia_a64_static/reference.py)核对全部 65,536 字节、48 处重定位和正文偏移 3,312，截断请求必须失败。全程不执行链接产物。
- [存储](storage.py)覆盖 17 条。把 insert 的记录经 current_insert_sequence 11 步还原，再交给 unique 核对。current_update 验证空索引终止。update_format 和 update_math 接续，命中时从 running 转成 completed 并写入 done，未命中保留原行。JSON 入口读回四个 binary64 往返值。十二个描述符协议入口包括前端、控制器检查 23 个未分配描述符、命名空间打开器以及查询和对象管理等片段，均只模拟 I/O 请求和回复。
- [字过滤器](wordframe.py)覆盖 1 条。固定历史编译器在原有限制下产生 rowid 原始数据 45,109 字节，核对构建计划中的对象摘要和完整 45,415 字节报文摘要后输入 word_filter。配对核对 62 次调用，四个阶段分别为 45、12、4、1 次。终态输出 49,429 字节，摘要与原计划一致。另验一次坏包。原始数据和过滤结果只作为字节处理。
- [终端与状态](terminals.py)覆盖 9 条。slot_status 有、无快照都须保留响应原文，包括缩进，三个不同字段失配须拒绝。[其余八条](state_only.jsonl)只从受控的中间状态进入，检查短传输、进程结果、提供方选择、服务收尾、超时和错误返回等行为。只给 512 KiB 工作区，返回的较大地址仅作数值比较，不向其写入，不派发命令。

## 缺口与追加实验

[剩余列表](remaining.jsonl)和[逐项边界及后续测试](boundaries.jsonl)保留 29 条。分类基于人工核对的固定源码，[脚本](limits_report.py)复查版本摘要及入口常量。常量检查本身不能证明 ABI 或可达性。

- 27 条要求的输出或工作区超过既有适配器 8 MiB 输出或 16 MiB 工作区的边界。其中 10 个复合阶段、5 个 job 阶段和 workspace_materialize 共 16 条仅已知输出与工作区之和就超过进程 48 MiB 限额。另外 11 条包括两份 slot_status_result、agent_journal、workspace_facts 和 7 个 MCP 接口。下一步需按原始容量匹配观察器并保留完整回读，按资源另设实验。
- mcp_job_bridge_compat 首个子帧写入工作区偏移 33,554,432，当前空间不足。该条按实际写入位置单列。
- [补充运行](budgets.json)中的 workspace_build 确有原生非空结果。四份固定组件形成 1,728,502 字节输入，返回 1,728,518 字节 HIAWCP02 帧，与独立构造、输出填充和未变工作区相符。Core VM 达到每次 300 万步限制并报 E_HIA_BUDGET_STEPS，仍归待配对。字过滤器的准备步骤 agent_store_compiler_v95 整次编译也达此步限，未把准备步骤计入配对。两次补充运行的结果一致。

本批保持原限制。每次原生对照的输入和读回方向各不超过 8 MiB，包括输出和工作区的初值或回读值。运行进程 CPU 2 秒、墙钟 4 秒、地址空间 48 MiB，构建进程分别 8 秒、10 秒和 128 MiB。两者栈 8 MiB、描述符上限 16、文件写入和 core 上限为零。原适配器系统调用限 execve、read、write、mmap、munmap、exit 和 exit_group，构建另允许 prctl。只运行固定清单内事先核对过的执行程序及其受限适配器，输入为测试数据，绝不加载或执行测试输出。

## 复跑

Linux x86-64、4 KiB 页、CPython 3.14.4、libseccomp.so.2。ROOT 指向 Hepta 574d910 的固定源码树，EXP 指向包含本次和前四次测试的合并 experiments 目录，APP 为受信任的 hia-complete，SHA-256 为 801f1099dc08ff2b0aa14096f44d7746830742720cd109782bf20c1bd176376e。

~~~bash
set -euo pipefail
umask 077
D="$EXP/hia_coverage_entries"
W=$(mktemp -d)
meta=(--root "$ROOT" --entries "$EXP/hia_complete_entries" --ledger "$EXP/hia_complete_nominal/native-pairs.jsonl"
      --protocol "$EXP/hia_protocol_entries" --driver "$EXP/hia_driver_entries")
run=(--compiler "$APP" --previous "$EXP/hia_continuation_entries" --tests "$EXP/hia_meaningful_entries"
     --allocator "$EXP/hia_x64_allocator" --scratch "$W")
timeout 1500 python3 -IB "$D/coverage.py" "${meta[@]}" "${run[@]}" > "$W/observed.jsonl"
timeout 1500 python3 -IB "$D/budgets.py" "${meta[@]}" "${run[@]}" > "$W/budgets.json"
obs=(--observed "$W/observed.jsonl" --budgets "$W/budgets.json")
python3 -IB "$D/analyze.py" "${meta[@]}" "${obs[@]}" --output "$W" > "$W/summary.json"
python3 -IB "$D/test_reports.py" "${meta[@]}" "${obs[@]}"
for file in observed.jsonl budgets.json summary.json state_only.jsonl remaining.jsonl boundaries.jsonl; do
    cmp "$D/$file" "$W/$file"
done
~~~

只做离线复核时，跳过两条 timeout 命令，将 observed 和 budgets 参数改为引用 D 中两份原始记录，最后只比较另四份生成结果。[分析脚本](analyze.py)在整份摘要之外检查状态恢复、输入输出、工作区、工具身份、跨入口交接和预算。[反例](test_reports.py)在整份摘要判断之前篡改 26 种记录，均须被结构检查拒绝。
