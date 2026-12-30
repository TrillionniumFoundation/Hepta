# Linux x86-64 三缓冲区入口的固定输入实测

本实验处理 [441 条成对文本记录](../hia_complete_nominal/native-pairs.jsonl)中的 420 条三缓冲区路径。另 21 条和 61 条其他对象路径已在[静态链接实跑](../hia_complete_exec)中单列。两组路径不重叠，合计 502 条。这里实际运行 v1 原文生成的程序。成对记录中的 v2 等价性来自发码比对。

**420 条都执行了空请求，其中 11 条另测 20 项有限报文。** [逐项记录](entries.jsonl)包含退出状态、标准输出字节数和摘要、解释器结果及可返回时的原生 u32。每次正常返回均另起进程读取完整返回值。440 次普通调用加 431 次数值读取共 871 个受限进程。另组静态链接实跑含 763 个进程，涵盖对照组、原件和错误状态变体。这些数量均不计构建工具进程。

## 空请求与限制

| 发码形式 | 路径 | 退出 0 | 退出 2 | 退出 3 | SIGILL |
| --- | ---: | ---: | ---: | ---: | ---: |
| flat | 342 | 99 | 213 | 22 | 8 |
| bounded-flat | 3 | 1 | 2 | 0 | 0 |
| exec-wide | 75 | 1 | 73 | 0 | 1 |
| 合计 | 420 | 101 | 288 | 22 | 9 |

普通入口有 417 个不同 ELF 摘要。每份输入和原始产物的长度或摘要都按固定记录检查。宿主参考由原始 HIA 源文组装到 Core，在独立执行语义的 Python VM 中带入相同缓冲区。每条都比对退出状态、标准输出的实际字节以及空标准错误。411 个可返回的空请求还比对了 u32。另 9 个的 VM 越界与实物 SIGILL 同时出现。信号本身无法定位陷阱原因。

退出码来自测试调用者。多数入口需要预置工作区、特定容量或结构化请求。原生过滤器把范围内的 u32 当成输出长度，例如 bytesum 的 5381 是数值校验结果，json_preflight 的 4 表示重复键，两者均可导致过滤器退出 0。超长返回通常退出 2 或 3。不能将这些数直接计为业务调用成功、可用服务或缺陷。**409 条路径仅覆盖空输入。** 未比较工作区最终内容或返回长度以外的字节。

9 个空请求陷阱中，mcp_service_dispatch、mcp_request_audit_archive_query、mcp_job_bridge_provider、mcp_job_bridge_status、mcp_job_bridge_process、mcp_request_audit_batch、mcp_service_response 七个只检查了空请求。其余 swap、word 用有数据的缓冲区复验了非对齐读写与字节序。

## 另 20 个固定报文

| 程序 | 个数 | 额外判据 |
| --- | ---: | --- |
| mcp_sdk_request | 5 | 在内存中投影 ping、tools/list、notifications/initialized、resources/list 四条消息的 160 字节 HIASDK01，逐项重建消息种类、方法序号、原文跨度和数字或字符串 ID。布尔 ID 返回 1。没有启动服务、发现工具或发送 RPC |
| json_preflight、json_decode、json_canonical | 6 | 合法对象和重复键各一次。复核 0 或 4、含 6 节点的 402 字节二进制表示、按键排序的 22 字节 JSON、两个重复键错误码 |
| core_json_frontend | 2 | 同一对象，未设工作区预算时返回 0xfffffffd，配置后输出规定的 128 字节汇编 |
| assembly_v2_frontend | 2 | v1 原样返回 115 字节，v2 的 block start(*) 展开为显式参数并去缩进，返回 113 字节 |
| selfhost | 1 | 编译固定短程序，223 字节结果与 hia-complete 直接编译及留存摘要相同。没有执行该结果 |
| sha256、bytesum | 2 | abc 用标准库核验，单字节 a 的数值校验结果为 177604。另核验这两条和 runtime_digest 的空输入 |
| swap、word | 2 | 分别写回 8 字节、9 字节，检查非对齐 u64 的偏移和端序 |

含 5 个特意提供的错误或配置不足的输入。SDK 投影只涉及固定消息与字段。全部功能观察限于给定输入、容量和初始状态。

## 调用约定和信任边界

[驱动](replay_entries.py)只接受固定来源的 (readbuf, mutbuf, mutbuf) → u32，效果为 read、write、trap。原始 flat 载荷逐字节保留，由 HIA 生成的 native_filter_packer 包成入口，调用者提供 8 MiB 输出、16 MiB 工作区。bounded-flat 在 HBR1 入口设置递归预算，单独检查此前缀。逐字节复原过滤器头、调用位移和整个载荷。exec-wide 首次直接运行原始 ELF，检查固定 542 字节头及容量、入口和长度，提供 1 MiB 输出、3 MiB 工作区。

[HIA 观察器](observe.hepta)只在限定载荷上生成额外的调用前缀。宿主在运行前独立核对每个字节，含原封不动的载荷。setup 值 0 表示未调整，3 在工作区的 48、56 字节处配置 8192 个节点和深度 64，4 将容量限为 1 MiB 和 3 MiB，5 为 SDK 投影设 160 和 32768 字节。另行观察完整数值时，前缀模式 1 保存输出指针，调用后写回 EAX 的 4 字节，模式 2 还为 exec-wide 的原载荷恢复原容量。观察器重建后 SHA-256 为 7ff378da4a92152759e62549b6141b09b0d3feb67a06781bb3bf64fe1c634dd8。

[观察器专测](check_observer.py)另以固定的惰性字节核查空头、过短头、未知模式，以及载荷长度 77、78、800000、800001 字节。10 个接受、20 个拒绝，均在解释器、实物和手写字节约定间一致。测试不执行观察器输出。这 30 次工具调用未计入上述进程数。

实物调用 CPU 2 秒、墙钟 4 秒、地址空间 48 MiB、栈 8 MiB、文件描述符限制 16、文件写入长度和 core 限制 0。seccomp 只放行 execve、read、write、mmap、munmap、exit、exit_group，宽入口启动另需 prctl。构建工具放行同一宽入口集合，CPU 8 秒、墙钟 10 秒、地址空间 128 MiB。VM 步数上限按 setup 取 250000 或 1500000。此实验假定受信任的宿主代码、装配工具及目录，不提供任意代码隔离、完整应用鉴定或安全性证明。

## 复验

使用 Linux x86-64、4 KiB 页、CPython 3.12、项目依赖和 libseccomp.so.2。ROOT 对应[固定树](https://github.com/TrillionniumFoundation/Hepta/tree/13127fddfeb53bae9c595f2df8f5b1cc92237fd9)，EXP 指向包含这些实验的 experiments 目录，APP 指向 [hia-complete](../hia_complete_nominal) 产物，SHA-256 为 801f1099dc08ff2b0aa14096f44d7746830742720cd109782bf20c1bd176376e。使用没有其他写入者的本机可执行暂存目录。

~~~sh
set -euo pipefail
umask 077
D="$EXP/hia_complete_entries"
L="$EXP/hia_complete_nominal/native-pairs.jsonl"
W=$(mktemp -d)
python3 -IB "$D/check_observer.py" --root "$ROOT" --compiler "$APP" --allocator "$EXP/hia_x64_allocator" --scratch "$W"
timeout 1800 python3 -IB "$D/replay_entries.py" --root "$ROOT" --compiler "$APP" \
  --allocator "$EXP/hia_x64_allocator" --scratch "$W" --ledger "$L" --jobs 2 > "$W/entries.jsonl"
cmp "$D/entries.jsonl" "$W/entries.jsonl"
python3 -IB "$D/check_results.py" --ledger "$L" --static "$EXP/hia_complete_exec/report.json" \
  --entries "$W/entries.jsonl" > "$W/summary.json"
cmp "$D/summary.json" "$W/summary.json"
~~~

仅核查留存数据时，将末尾的 --entries 参数指向实验目录中的 entries.jsonl 即可跳过执行步骤。[离线核对](check_results.py)检查清单、两组路径互斥、数值与信号、固定报文的额外预期，并验证 8 次收据变更均被拒绝。[汇总](summary.json)包含输入摘要。离线核对无法代替按完整源码重跑。

## 同次检出的源码覆盖

[新增文件清单](additional.json)按该目录首次发布时的检出（包含本目录 observe.hepta）与原始 502 份清单比对。另有 26 份新增源码通过宿主 Core 及 hia-complete、hia-self 的交叉发码核对。两版共享发码器。按[进程内重建说明](../hia_inprocess_build/README.md)在该检出运行 extra.py 可重现，后续增加的文件会改变清单。这 26 份的发码验证单独计数，不计入 502 个固定路径的实跑。
