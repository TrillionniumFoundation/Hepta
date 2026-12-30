# HIA 链接、事务和请求审计协议实测

本批从[上一批的 130 条剩余入口](../hia_driver_entries/remaining.jsonl)选取 54 条。两次独立重建和运行得到相同的[逐次观测记录](observed.jsonl)。主调用共 341 次，另有已在此前覆盖过的 9 条路径参与 18 次辅助调用，分别执行 26,575,539 和 4,977,259 个 Core VM 步。主调用内含 249 次非空输入和 92 次空输入，38 次检查拒绝或异常，160 次用同一入口的前次工作区和输出继续处理。多个统计维度可重叠。

| 分类 | 本批新增路径 | 证据范围 |
| --- | ---: | --- |
| 非空 readbuf | 37 | 8 个 JSON 前端、7 个链接器、7 个封装与 A64 入口、14 个存储与 SQLite 协议、1 个请求索引 |
| [独立工作区状态](state_only.jsonl) | 17 | 空 readbuf，传入有意义的状态与观测值，检查 MCP 请求审计动作和模块跳转 |
| [仍待构造有效工作负载](remaining.jsonl) | 76 | 存储 23、MCP 状态 15、复合 10，其余 28 |

在原来的 420 条三缓冲区入口中，累计有 303 条接受过非空 readbuf。其余 117 条包括 35 条单独验证过工作区状态、6 条契约规定空输入、76 条本类测试仍缺失。按源文件去重，不计重复辅助调用。[汇总](summary.json)列出每组数量、报告身份、链接结果及事务数据的摘要。上述结果限于固定片段和分支，不能说明完整应用均已运行。

## 测得的行为

- [链接](link_chain.py)分别构造一个返回 37 的提供方和一个调用外部函数的使用方。借用 v1 至 v3、编译器 v4 至 v5 和标量路径将真实前端回读交给对象发码器，再将真实对象交给对应静态链接器。两个扩展前端验证共有子集。核心借用 v1 从独立构造的帧开始。核对 JSON 转换、导入、导出、产物身份、入口偏移与适用的 ABI 尾记录。每个链接器都拒绝缺少提供方的请求。14 个链接器调用仅捕获输出前 65,536 字节和工作区前 128 字节，全部成功产物都落在捕获范围内。其他调用比对本次容量下的完整输出、完整工作区与 u32 状态。
- [封装](wrappers.py)把经链接的 v5 回读交给两套桥接器，按模板复算位移和全部字节。标量链接结果被封装为嵌入对象。A64 用 6 和 73 两个常量测试汇编、CLI 输出、reader → compiler → ELF writer，核对机器码、ELF 头、段布局或参考写入器的逐字节结果。另验证四个服务标签和一个角色标签的封装，覆盖不合法入口、未完成源码和非零填充。
- [事务](sql_cases.py)以合成请求和实际插入回读测试键冲突、行匹配、行号与序号。将插入行放进单行批次，分别由两个 producer 生产 13 帧。检查起始、写入和提交记录内容及其 SHA-256。两个 stager 各执行 30 步，预期的六次写入按 96、96、256、19、32、96 字节重拼，得到相同的 595 字节 WAL。协议在返回操作 50 时停止，没有磁盘提交。另测 SQLite 成本序号 128 和 247 的转换、5 个适配器对象的长度和内容摘要。命名空间初始化仅到提出创建请求和生成初始锚点，两条 writer 只检查锚点启动和描述符不可用分支。
- [索引树](tree.py)在内存中保留实际 4 KiB 页。71 步覆盖空树、新批次、11 条乱序插入、叶拆分和根提升、提交、重开、查找与未命中、暂存更新、回滚、事务外写入拒绝。逐页检查排序、零填充、根页、子页编号和旧页保留，回滚后重新查到旧记录。
- [请求审计](audit.py)包含 10 个情景和 82 次工作区传递，其中 21 次跨模块。history 经 open、root、files、retention、scan 验证既有目录、空扫描、中断、过期游标，再进入 response 收尾。records 将合成记录渲染为 JSON，write 接到上次真实回读，按动作模拟短写、中断、同步和目录变更。其他分支检查会话初始化、单张租约、归档恢复、绑定失败、元数据、布局和时限。部分情景从受控的中间状态开始，工作区按分支裁为 655,360 字节至 7 MiB + 32 KiB，超出区间的指针只作为动作参数核对。没有执行描述符中的操作、启动 MCP 或连接服务。

[协议入口](protocols.py)沿用固定的调用器。上一批的 VM 要求观察不到任何局部借用。本批对真实存储操作单独记录九次局部借用，要求每次调用的开始与结束计数配平，其他资源计数全部为零且输入不变。任何新生成的目标文件、启动器、索引、描述符和日志都只作字节数据观察。宿主仍负责构造输入、传递状态、模拟系统观测和比较，不构成完整运行时的形式化证明。

## 复跑

固定源码为 Hepta 574d910，编译器 hia-complete 的 SHA-256 为 801f1099dc08ff2b0aa14096f44d7746830742720cd109782bf20c1bd176376e。以下命令在 Linux x86-64、4 KiB 页、CPython 3.14.4 和 libseccomp.so.2 下运行。ROOT 是固定源码树，EXP 是合并前三批实验后的 experiments 路径，APP 指向上述可信编译器。

~~~bash
set -euo pipefail
umask 077
D="$EXP/hia_protocol_entries"
W=$(mktemp -d)
meta=(--entries "$EXP/hia_complete_entries" --ledger "$EXP/hia_complete_nominal/native-pairs.jsonl"
      --driver "$EXP/hia_driver_entries")
timeout 1500 python3 -IB "$D/protocols.py" "${meta[@]}" --previous "$EXP/hia_continuation_entries" \
    --root "$ROOT" --compiler "$APP" \
    --tests "$EXP/hia_meaningful_entries" --allocator "$EXP/hia_x64_allocator" \
    --scratch "$W" > "$W/observed.jsonl"
cmp "$D/observed.jsonl" "$W/observed.jsonl"
python3 -IB "$D/analyze.py" "${meta[@]}" --observed "$W/observed.jsonl" --output "$W" > "$W/summary.json"
python3 -IB "$D/test_reports.py" "${meta[@]}" --observed "$W/observed.jsonl"
for file in remaining.jsonl state_only.jsonl summary.json; do cmp "$D/$file" "$W/$file"; done
~~~

离线复核可跳过 protocols.py 和第一次 cmp，令两个脚本的 observed 参数直接指向本目录的 observed.jsonl，输出位置须为空。[分析脚本](analyze.py)复核绑定、恢复与交接、状态、容量和报告摘要。[21 项反例](test_reports.py)独立改变路径、绑定、调用、状态、字节数及其他观测。报告摘要只能检查内容一致性，完整复跑仍需可信的源码、编译器和宿主环境。

原生调用由[上一批固定适配器](../hia_continuation_entries/machine_chain.py)与[首批运行器](../hia_meaningful_entries/replay.py)构造，绑定源码、对象、原始 ELF、适配器及工具。运行进程 CPU 上限 2 秒、墙钟 4 秒、地址空间 48 MiB，编译进程分别 8 秒、10 秒、128 MiB。二者栈 8 MiB、描述符上限 16、文件写入和 core 上限为零。受限执行只允许 execve、read、write、mmap、munmap、exit 和 exit_group，构建另允许 prctl。每次 VM 限 300 万步。上述环境仅用于固定的经核对测试。
