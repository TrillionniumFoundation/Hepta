# HIA 入口扩容对照

本次仅补测[上批保留的 29 条路径](../hia_coverage_entries/boundaries.jsonl)，先前验收条件和报告不变。同一组固定源码在两套预算下分别统计，扩大预算只发生在离线实验。没有把无法配对的超限调用按成功计入。每条路径至少有一次进入预期分支的调用，另列状态型调用和拒绝样本。

| 三缓冲入口分类 | 原有限制 | 纳入本次离线补测 |
| --- | ---: | ---: |
| 至少一次非空 readbuf，含借入已有缓冲区 | 342 | 368 |
| 空 readbuf，以有意义的工作区状态继续 | 43 | 46 |
| 约定空输入 | 6 | 6 |
| 尚缺本类配对 | 29 | 0 |

本批 23 条有普通非空报文，另 3 条仅以非空 readbuf 借入既有状态，分别是 composite_function_advanced、composite_function_render 和 composite_function_terms。按上一批 342 条非空加本批新报文的口径累计 365 条，再纳入本次 3 条纯借用路径才得到表中的 368 条。另 3 条入口的 readbuf 一直为空，包括两个复合流渲染器和一个 MCP 子帧构造器。它们有各自对应的状态和输出检查。没有发现因接口契约而根本不能测试的入口。这里的分母仅为原 502 份源码中的 420 份三缓冲程序。只说明给定样例可以配对，不代表任意输入安全、全部分支可达、全应用已经上线，或生产资源需求已经消失。

## 可独立复核的样本

- [workspace_build](workspace_check.py)用四份真实组件对象构造 1,728,502 字节输入，独立拼出 1,728,518 字节 HIAWCP02 帧。原 300 万步已在[上一轮](../hia_coverage_entries/budgets.json)达到上限。本轮只为此例设定 3,000,000 + 32 × 输入长度，即 58,312,064 步，实际 22,471,365 步。执行原有原生适配器，核验完整输出、零填充、未变的 1 MiB 工作区和状态字。此项原生内存、时间和系统调用限制均未扩大。
- [基础报文](scenarios.py)把相同的 896 字节双模块 JSON 分别交给 workspace_facts 和 workspace_materialize。前者对照独立的 encode_workspace，后者对照 Core 调用关系及渲染文本。MCP 规范化验证重复键取末值、小数和数组，并检查 SDK 校验模式及截断拒绝。
- [服务协议](services.py)使用虚构的隔离主机配置，逐步检验配置投影、资源请求准入、大小拒绝、按目录绑定的参数诊断、回复封装。固定的 SDK 请求内核先提取 ping 描述符，随后分别送入会话与 HTTP 会话入口。日志依次检查准备、未命中、占位三步真实状态交接。未建立网络连接，没有在任何主机上应用配置。
- 同一批服务协议的 slot_ledger 辅助入口产生无槽位记录的原始回执。当前、历史两个 slot_status_result 各验对应目录成功和切换目录拒绝。目录值分别取自原目录文件和历史保留记录。用于消息测试的清单标识中含合成值，未构造真实数据库所有权、安装身份或部署凭证。
- [作业协议](jobs.py)在 224 MiB 工作区验证观察、取消、启动参数、提交阶段与绑定序列化。取消请求中的两个组件只按字节处理。另一个 MCP 兼容入口在 32 MiB 位置写入只读状态和分页读取请求。所有请求均以数字或字节检查，未打开请求中的文件，未派发任何子进程、服务或远端作业。
- [复合链](nominal.py)使用仓内原样的 partial_record.hepta，覆盖类型、构造、函数、外层四组共十个 HIA 内核。既有 Python 宿主协议负责调度及状态交接，替换其中的固定内核回调，逐次核对 VM 和受限原生结果后才返还状态。两个渲染入口的空输入仍比对完整工作区。拒绝任何任务辅助调用。本例不涉及 task。最终校验默认宿主路径与这条实测链的 1,312 字节规范 Core 完全一致，SHA-256 为 cc5fbd9a04e09cfcce62685daa424520e6606d707ccd8c9d35e522e5dad14281。

## 预算和完整回读

[主驱动](scaled.py)固定原始源码、机器码和原始 ELF 身份。编译使用既有 HIA 工具链。单进程宿主使用 2 GiB 地址空间和 1,200 秒 CPU 上限。每次原生测试保留 2 秒 CPU、4 秒墙钟、8 MiB 栈、描述符上限 16、禁文件写入和 core，保留 execve、read、write、mmap、munmap、exit、exit_group 白名单。构建仍分别限 8 秒、10 秒和 128 MiB，额外允许 prctl。

[实验观察器](wire_scaled.py)由宿主拼接受信任的固定 Linux x86-64 模板、调用适配代码和已经核对的入口函数体。此段测试胶水含直接编码的 x86-64 指令。输入数据只经标准输入管道传入，观测中生成的代码、链接结果、报文均未作为程序执行。输入、输出、工作区三段按每 64 KiB 去除前后零字节后散布到新申请的零映射上，整个种子帧上限 8 MiB。输入最多 192 MiB，输出最多 96 MiB，工作区最多 224 MiB，后两者合计最多 256 MiB。地址空间限额为原 48 MiB 加回读长度向上取整到 4 KiB，全局上限 505 MiB，实际最大限额 386,514,944 字节，最大的种子帧为 570,263 字节。

原生结果按 64 KiB 分段比对，包含 4 段各 64 字节边界标记、完整输出、完整工作区、完整只读输入、u32 返回值和种子帧回显。总比较长度等于三个缓冲区长度之和，加种子长度再加 260 字节。未使用摘要代替逐字节比较或跳过未改写区域。可检出边界标记或尾部改变，不能证明没有越界读取或相同的错误。

普通扩容用例仍限每次 300 万个 Core VM 步，堆 1 MiB、调用深度 128。复合入口附加 4,096 × min(消息字节数, 8,192) 步。function_admit 首次和 NEXT 还分别附加 256 × 2 × (8,192 + 262,144) 步，因为原实现清零两张 16 字节槽表，每次写 8 字节，共 540,672 次。这两次调用分别实测 73,993,129 和 73,582,058 步，其余 217 次扩容调用均在 300 万步以内。该上限属于本例的检验预算，不是经证明的复杂度上界。整条复合链最多 512 次调用，进入下一次调用前累计须低于 6 亿步。输入、输出和工作区由宿主准备，不计入 VM 的 1 MiB 动态堆额度。

## 结果与复现

两次完整运行的[逐次记录](observed.jsonl)完全一致。[工作区独立记录](workspace.json)和[汇总](summary.json)单独列出。共 220 次主调用、191,099,689 个 VM 步，包括 188 次复合内核交接。扩容的 219 次调用中有 210 次 readbuf 非空，其中 96 次借用其他内核的状态。5 次专门核对拒绝，197 次用到非零初值，统计可相互重叠。主调用共比较 52,981,315,648 字节，这是重复回读和比对流量，不能作为内存峰值或性能指标。其余两个已经测过的辅助入口各执行一次，共 23,605 步，在多个调用中复用证据并去重。

[结构检查](analyze.py)核验原始身份、容量、限额、调用顺序、持有状态、借入工作区和最终 Core。[记录反例](test_reports.py)在比较整份摘要之前拒绝 37 类不一致。[内存反例](test_observer.py)使用内存流独立检查观察器，19 例覆盖错误尾部、块边界、篡改状态、超界片段和长度。摘要可用于复核身份，执行证据仍须由可信源码和宿主完整重放。

复跑用 Linux x86-64、4 KiB 页、CPython 3.14.4、libseccomp.so.2。ROOT 指向包含已核对源码和此前实验的 Hepta 树，EXP 指向合并各批次后的 experiments 目录，APP 指向可信 hia-complete，SHA-256 为 801f1099dc08ff2b0aa14096f44d7746830742720cd109782bf20c1bd176376e。仅需上一批三个 JSON 或 JSONL 数据文件，未调用上一批的运行器。

~~~bash
set -euo pipefail
umask 077
D="$EXP/hia_scaled_entries"
W=$(mktemp -d)
meta=(--root "$ROOT" --entries "$EXP/hia_complete_entries" --ledger "$EXP/hia_complete_nominal/native-pairs.jsonl"
      --coverage "$EXP/hia_coverage_entries")
observer=(--driver "$EXP/hia_driver_entries" --allocator "$EXP/hia_x64_allocator")
run=(--compiler "$APP" --previous "$EXP/hia_continuation_entries"
     --tests "$EXP/hia_meaningful_entries" --scratch "$W")
timeout 1450 python3 -IB "$D/workspace_check.py" "${meta[@]}" "${observer[@]}" "${run[@]}" > "$W/workspace.json"
timeout 1450 python3 -IB "$D/scaled.py" "${meta[@]}" "${observer[@]}" "${run[@]}" > "$W/observed.jsonl"
obs=(--observed "$W/observed.jsonl" --workspace "$W/workspace.json")
python3 -IB "$D/analyze.py" "${meta[@]}" "${obs[@]}" > "$W/summary.json"
python3 -IB "$D/test_reports.py" "${meta[@]}" "${obs[@]}"
python3 -IB "$D/test_observer.py" "${observer[@]}"
for file in observed.jsonl workspace.json summary.json; do cmp "$D/$file" "$W/$file"; done
~~~

离线检查可跳过两个 timeout 命令，将 obs 里的 W 改为 D，最后仅比较 summary.json。测试只在固定闭集上运行，不读取用户实际数据，不连接服务。
