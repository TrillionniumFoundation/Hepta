# HIA 系统决策、结构化报文和发码入口

本批接续[上一批 195 条路径](../hia_continuation_entries/remaining.jsonl)，以单个 HIA 源文件路径为单位。两次从固定源码和编译器开始的完整重放得到相同的 [422 次观测记录](observed.jsonl)。每次调用均由独立 Core VM 与受限 Linux x86-64 原生进程比对。共 10,572,670 个 VM 步，327 次非空 readbuf，71 次由驱动恢复前一帧的输出区与工作区，98 次专门构造的拒绝、错误或异常分支。不同维度可以重叠。

| 分层 | 路径数 | 用途 |
| --- | ---: | --- |
| 新增非空 readbuf | 47 | 有实际参数、结构化报文、续行协议、源码或打包数据 |
| [状态输入](state_only.jsonl) | 18 | controller_probe 及 17 条 MCP 路径在空 readbuf 上读取已布置的工作区，检查状态迁移与描述符 |
| [尚未获得本类输入](remaining.jsonl) | 130 | 存储 37，MCP 状态 33，模块 17，复合 10，其余 33 |

此前 420 条三缓冲区记录中有 219 条用过非空 readbuf。本批增至 266 条，仍有 154 条只有空 readbuf，其中 18 条已验证独立状态迁移，6 条此前标为契约空输入。两张剩余路径表保留了上一阶段的源摘要及初始状态。以上按入口去重，不能解释为独立应用数，也不能证明所有分支均已执行。

## 证据边界

- [系统决策](controls.py)用短传输、EAGAIN、中断、EOF、暂停与恢复、错误身份、观察失败、发布比对、版本选择和工作请求等固定值，断言返回字节或结构化动作。worker_prepare 的 10 次调用只捕获输出前 4096 字节和状态码，其他 412 次比对完整的本次输出及工作区和 u32 状态码。controller_probe 从已知中间状态开始。
- [MCP 状态机](bridges.py)传递实际回读的 fence → files、result → status、response → stream 工作区。另测目录层级、审计、锁定、分页、传输、调度、拒绝分支。工作区限 128 KiB，只覆盖所选分支访问的前部。返回指向大区间的偏移和长度只作为数值检查，未在本实验中分配或使用对应后部数据。没有启动 MCP、执行返回的系统调用、读写实际目录或启动服务。
- [结构化报文](packets.py)包含输出截断与描述符重复、11 组终态回执、5 种编码、工作配置结构与摘要。JSON Wire 使用原宿主观察器读取固定内存图，125 次续行覆盖 UTF-8、ASCII 排序、键冲突、循环引用和字节预算。正常编码对照 Python 标准库。工作区、对象图和回调仍由宿主提供。
- [多阶段协议](transitions.py)用真实上次回读的安装账本构造下一次事件。18 次调用检查排序、幂等、并发序号冲突、未知租约持续占用、证明不完整、回收和确认。另测 app.run 调用 lib.identity 的依赖顺序和不可见、循环等错误，及两单元调度交接。账本中的身份、证明位和句柄是可复算的合成值。调度器只接收受控观察，没有执行它请求的过程。
- [发码](emitters.py)对三份已校验的标量程序逐次传递 HIA 产物，分别为 u8 加 97、u32 减 65537、u64 乘最大无符号 64 位整数。Core → 1488 字节协议帧 → AArch64 text → Android ELF 与 macOS Mach-O，三个阶段分别与独立宿主实现逐字节相等。text 依次 116、120、96 字节。[摘要](summary.json)列出六份对象哈希。x86-64 的两个 u8 加法在显式寄存器计划下 text 都为 30 字节，明确选择可嵌入立即数形式后分别为 21、24 字节，完整对象也与宿主实现相同。仅测编码和长度，无速度结论。
- [模块](modules.py)在 13 个版本化生成器上提供标量或带借用参数的恒等函数及导出表。检查 ELF 节、符号、函数范围和拒绝保留字段后输出不变。此处覆盖公共语法子集，未证明跨模块执行或每个版本新增操作。
- [打包](filters.py)用固定原始 framer 的扁平机器码作为被封装数据，检查 9 种容量参数下的模板、偏移和完整包装字节。角色数组用合成定长/变长记录检查。关键词打包用已绑定的 bytesum 和 mcp_resource_uri 作为小型二进制片段，检查三种包装布局，不涉及真实关键词表和语义引擎。所有本批生成的目标对象、包装结果和命令描述符均为观测数据，未加载、转发或执行。

## 复跑

固定源码为 Hepta 574d910，编译器 hia-complete 的 SHA-256 为 801f1099dc08ff2b0aa14096f44d7746830742720cd109782bf20c1bd176376e。以下命令在 Linux x86-64、4 KiB 页、CPython 3.14.4 和 libseccomp.so.2 下运行。ROOT 是固定源码树，EXP 是合并前两批实验后的 experiments 路径，APP 指向上述可信编译器。

~~~bash
set -euo pipefail
umask 077
D="$EXP/hia_driver_entries"
W=$(mktemp -d)
meta=(--entries "$EXP/hia_complete_entries" --ledger "$EXP/hia_complete_nominal/native-pairs.jsonl"
      --previous "$EXP/hia_continuation_entries")
timeout 1500 python3 -IB "$D/drive.py" "${meta[@]}" --root "$ROOT" --compiler "$APP" \
    --tests "$EXP/hia_meaningful_entries" --allocator "$EXP/hia_x64_allocator" \
    --scratch "$W" > "$W/observed.jsonl"
cmp "$D/observed.jsonl" "$W/observed.jsonl"
python3 -IB "$D/analyze.py" "${meta[@]}" --observed "$W/observed.jsonl" --output "$W" > "$W/summary.json"
python3 -IB "$D/test_reports.py" "${meta[@]}" --observed "$W/observed.jsonl"
for file in remaining.jsonl state_only.jsonl summary.json; do cmp "$D/$file" "$W/$file"; done
~~~

离线复核可跳过 drive.py 和第一次 cmp，令两个脚本的 observed 参数直接指向本目录的 observed.jsonl，输出位置须为空。[分析脚本](analyze.py)复核绑定、恢复与交接、状态、容量和报告摘要。[16 项反例](test_reports.py)独立改变路径、绑定、调用、状态、字节数及其他观测。报告摘要只能检查内容一致性，完整复跑仍需可信的源码、编译器和宿主环境。

原生调用由[上一批固定适配器](../hia_continuation_entries/machine_chain.py)与[首批运行器](../hia_meaningful_entries/replay.py)构造，绑定源码、对象、原始 ELF、适配器及工具。运行进程 CPU 上限 2 秒、墙钟 4 秒、地址空间 48 MiB，编译进程分别 8 秒、10 秒、128 MiB。二者栈 8 MiB、描述符上限 16、文件写入和 core 上限为零。受限执行只允许 execve、read、write、mmap、munmap、exit 和 exit_group，构建另允许 prctl。每次 VM 限 300 万步。上述环境仅用于固定的经核对测试。
