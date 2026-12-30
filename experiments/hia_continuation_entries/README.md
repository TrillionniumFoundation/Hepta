# HIA 续行、发码和构建接口重放

从[固定业务报文实验](../hia_meaningful_entries)留下的 278 条路径继续，新增 83 条原来仅测空包的非空调用。此次并集包含 113 条路径，两套续行实验会调用部分相同程序。三缓冲区清单的 420 条路径中，前两批共有 11 + 125 条用过非空输入，再加本批 83 条，共 219 条。尚有 201 条只有空输入，其中 6 条属于契约空输入，另 195 条逐项列于[剩余清单](remaining.jsonl)。

| 实验 | 入口种类 | 本轮新增 | 受限原生调用 | 独立条件 |
| --- | ---: | ---: | ---: | --- |
| [对象续行](states.jsonl) | 72 | 42 | 13,325 | 原始 Core VM、宿主参考实现、应用结果 |
| [加入机器指令和编码](machine.jsonl) | 69 | 4 | 25,262 | 原始 Core VM、完整 ELF 与前阶段及参考实现相同 |
| [业务接口](probe.jsonl) | 16 | 16 | 89 | 包含 8 个拒绝对照 |
| [源码和构建](build.jsonl) | 21 | 21 | 33 | 按协议计算的源码、封装和清单字节 |

一次完整重放有 38,709 次子进程调用，未计编译及观测适配器生成。数量包括单个操作及其续行、重复使用和拒绝。统计的 83 条是新增非空覆盖的文件路径数，既不等同于应用数，也不代表完成了这些程序的全部功能测试。这里只验证已知、固定输入下的行为，无编译速度或机器码性能结论。

## 三个真实发码结果

三个源程序由 [replay_states.py](replay_states.py) 提供。它们有独立的整数运算和选择、借用缓冲区复制和字序转换，以及分配、压入、弹出、销毁的链操作。机器码仅作为生成测试的结果，未链接、加载或执行它们。

| 调用入口 | text 字节数 | 可重定位 ELF 字节数 | ELF SHA-256 |
| --- | ---: | ---: | --- |
| add | 416 | 1192 | ab7c0e42f7fab7cb4a96fa867e7d5fb920db814c622c3a098e9945797c1d1cbc |
| copy | 899 | 1736 | e36168332942552ad51fe5c786e7a3ada1bf99aa4069abfe1c937049f91f9290 |
| push | 767 | 1800 | a0c235e14687b7070b711200078b4b589781dce0b35563d64b7d463c8706cfe9 |

第一阶段驱动 HIA 核心降级、发码决策、借用字节包装、ELF 写入和资源账本验证五组程序。67 个控制单元都处理过真实 128 字节请求。五个字面量池接收空输入。之前未测试的 42 个续行单元共接收 7,473 次调用。每次调用以完整的上一步工作区为初值，输出区先清零。固定账本例覆盖正常返回、保留资源的陷阱、步数中断，以及错误地在保留资源时声称正常返回的反例。

第二阶段由 [machine_chain.py](machine_chain.py) 将发码器使用的 Code 实现换成已有 HIA 机器指令、状态机和编码器的组合，分别有 4,224、8,665 和 488 次原生调用。[测试适配器](pair.hepta) 增加了对调用方输出初值的保留，工作区和输出区包含原始协议的哨兵字节。与第一阶段独立重建同样三个 ELF，对照 text、符号、导出、栈帧和完整 ELF。另有 39 次机器计划调用，其中 11 次含非空输入。对 x 分配 r12 的存活区间见证与宿主参考一致，一份显式 v2 布局获准，对齐 7 被拒。寄存器和对齐测试单独进行，三个 ELF 发码采用默认计划。

每一帧都在独立 Linux x86-64 受限进程中运行同一清单绑定的原始函数字节，回传完整工作区、完整输出及 u32。解释器使用相同初值，所有字节和状态都一致后才将数据交给下一次调用。对象身份、CPython 属性、迭代、调用、导入、运算、异常、数据缓冲区、SSA 准入、编排和交接仍由宿主提供。第二阶段还使用原项目的宿主 Code 适配类。结果佐证了这条控制路径及样本上的输出等价性，仍无脱离宿主对象协议的完整自举证据。

## 业务输入与构建边界

- [接口样本](probe.py)按原仓 ABI 校验 SSA 和程序声明、完整 Core 准入、指令效果、所有者和借用的改名、Agent 相关操作切片、二进制快照与 JSON 描述符。对原始 Core 做一次操作替换，重新准入后在 VM 中验证返回值由 1234 变为 42，过期摘要被拒。另用一套任务描述符比对 start、poll、cancel、join、close 五种 helper 的完整对象、名字与序号。
- [状态机样本](transitions.py)使用测试仓中定义的小型内存报文。候选次数、执行预算和退役协议分别连续走 6、16、24 步，前一帧工作区逐字节核对后才传入下一帧。核对七次租约变更、三个槽位回执和包含摘要的 hia_describe 请求。校验路径、时间、身份、行记录和文件描述符均是合成数据，未访问对应路径、数据库、用户数据或外部服务。没有持久化、竞争和崩溃恢复证据。
- [构建接口](build_chain.py)核对 8 个源码入口改名器、5 个构建清单角色、3 个复合清单、5 个续行头部、2 个成本角色编号和源码封装。候选、安装、叶函数角色使用符合语法的短程序，确认协议和源码复制，未据此认定通过发布程序资格审查。部分清单只检查元数据序列化和原始标识，不作安装、链接或发布。所有构建报文和结果逐字节与独立拼出的期望比较。
- 对 source_build_policy 走完五步 build，工作区和输出区同时保留。使用与 source_envelope 结果一致的完整 HIAREL01 源码包，按 HIA 选出的范围重新编译 machine_encoding.hepta。37,233 字节的机器码与原清单一致。源文件和产物被打包为 68,218 字节，完整内容摘要为 4ea053165398e44ea78e619018a3fd4fe517919af406350e513d52c0cd43a081。编译器调用由宿主根据阶段结果触发。打包后的成品未执行。

[汇总](summary.json)保留不同证据层级。机器与续行记录中的 trace 为逐模块按实际顺序拼接后取 SHA-256。首阶段依次追加工作区、输入、完整响应，第二阶段还在每帧前加三项小端 u64 长度和输出区初值。两者的完整响应都是输出区、工作区和小端 u32。重放可复算，未保留每个包的原始内容。其它接口只比较记录的捕获长度，有些仅检查状态。涉及任务、编译、控制协议的测试没有使用运行结果动态生成可执行请求。

## 重放

在可信的 Linux x86-64 4 KiB 页主机使用 CPython 3.14.4 及 libseccomp.so.2，依赖 Hepta 574d910 和前阶段实验目录。ROOT 为固定源码树，EXP 为实验根，APP 为 hia-complete，SHA-256 为 801f1099dc08ff2b0aa14096f44d7746830742720cd109782bf20c1bd176376e。使用已验证来源的代码和受保护的暂存目录。大批量原生子进程调用会花数分钟。以下每个命令独立开始，顺序执行。

~~~bash
set -euo pipefail
umask 077
D="$EXP/hia_continuation_entries"
W=$(mktemp -d)
meta=(--entries "$EXP/hia_complete_entries" --ledger "$EXP/hia_complete_nominal/native-pairs.jsonl"
      --tests "$EXP/hia_meaningful_entries")
args=("${meta[@]}" --root "$ROOT" --compiler "$APP" --allocator "$EXP/hia_x64_allocator" --scratch "$W")
python3 -IB "$D/author_pair.py" | cmp - "$D/pair.hepta"
timeout 1500 python3 -IB "$D/replay_states.py" "${args[@]}" > "$W/states.jsonl"
timeout 1500 python3 -IB "$D/machine_chain.py" "${args[@]}" > "$W/machine.jsonl"
timeout 1500 python3 -IB "$D/probe.py" "${args[@]}" > "$W/probe.jsonl"
timeout 1500 python3 -IB "$D/build_chain.py" "${args[@]}" > "$W/build.jsonl"
for stage in states machine probe build; do cmp "$D/$stage.jsonl" "$W/$stage.jsonl"; done
python3 -IB "$D/analyze.py" "${meta[@]}" --observed "$W" --remaining "$W/remaining.jsonl" > "$W/summary.json"
python3 -IB "$D/test_reports.py" "${meta[@]}" --observed "$W"
cmp "$D/summary.json" "$W/summary.json"
cmp "$D/remaining.jsonl" "$W/remaining.jsonl"
~~~

[离线复核](analyze.py)可将 observed 指向本目录，另给 remaining 一个不存在的输出路径，无需执行 ELF。[十个否定对照](test_reports.py)在内存中变动摘要、状态交接、计划、结果和次数，确认被拒。报告检查只能发现所覆盖的不一致，不能认证记录来源。完整重放还依赖解释器对象身份行为，跨 Python 版本需要另验。

编译子进程沿用 CPU 8 秒、墙钟 10 秒、地址空间 128 MiB，运行子进程 CPU 2 秒、墙钟 4 秒、地址空间 48 MiB，二者栈 8 MiB、描述符上限 16、普通文件写入和 core 为零。运行适配器限 execve、read、write、mmap、munmap、exit、exit_group，构建还允许 prctl。每次 VM 限 300 万步。上述限制用于固定测试进程，不能用于运行任意代码。
