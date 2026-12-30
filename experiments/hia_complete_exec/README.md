# 复合程序与可重定位对象的受限实跑

本实验对[既有 502 路径发码记录](../hia_complete_nominal)中**产物为 ELF 可重定位对象的 82 个源码路径**执行链接和入口测试。82 条路径对应 78 个不同的对象摘要和 140 组路径与导出名组合。其余 420 条没有计入本实验的执行数。

[执行记录](report.json)共 763 次独立、受限的实物调用。每次均从原始输入重新发码所得的对象构建静态测试程序，逐字节复核 ELF 及其调用重定位后，再运行入口。累计复核 11,433 处重定位，包含同一对象在不同测试程序中的多次使用。所有基础对象都与固定历史摘要相同。

| 测试 | 进程数 | 判据 |
| --- | ---: | --- |
| 先前 61 份程序的全部导出 | 93 | 90 个标量、2 个借用导出、1 个空链头越界陷阱。完整测试程序和结果均与[旧记录](../hia_allocator_selfhost/report.json)一致 |
| v1/v2 成对语料中的另 21 份对象 | 47 | 28 个标量、10 个只读视图、9 个多视图调用，与原始程序 VM 比较 |
| 五个复合原件的附加参数 | 586 | 与原始程序 VM 和独立数值公式逐个核对 |
| 非法任务状态转换 | 4 | VM 为 user 陷阱，实物为 SIGILL |
| 分配失败 | 18 | 16 次返回规定值，2 次 VM 为 allocation 陷阱且实物为 SIGILL |
| 同一进程反复调用 | 7 | 每个入口在 48 MiB 进程里连续 64 次返回正确结果 |
| 错误预期值对照 | 8 | 6 次翻转返回值第 8 位、2 次翻转输出第 40 位，均报告不一致 |

## 五个复合原件

`HBC1` 直接接收原始文档，先对 `HBC0` 的规范 Core 进行单独检查。原件没有预先展开，也没有给运行时提供宿主对象。以下为额外扫描的参数数，部分点与历史样本重合。

| 导出 | 参数数 | 覆盖 |
| --- | ---: | --- |
| task_case | 256 | u8 模式 0 至 255，挂起取消返回 33，运行取消返回 13，其余完成返回 28 |
| choose | 18 | 两个分支，长度含 0、16 MiB 和 u64 最大值 |
| replace | 9 | 分步初始化、取出、替换、释放和可选分配失败 |
| stored | 2 | 两路控制流中的可变借用及其只读子借用，均返回 91 |
| chain_stored_loan | 9 | 空链至 1,024 节点，借用修改后调用另一函数清空链并累加 |
| chain_task | 292 | 长度 4 的全部 u8 模式，另外 9 个长度各测 0、1、2、255。覆盖空链首次轮询即完成和非空链取消 |

[测试向量](vectors.py)还逐项构造[仓库规定的四个错误状态转换](https://github.com/TrillionniumFoundation/Hepta/blob/13127fddfeb53bae9c595f2df8f5b1cc92237fd9/tests/test_hia_program_composite.py)。这四项都是变体，单列于原件之外。分别在运行中再次启动、挂起时加入、运行时关闭、完成后再次轮询。每项在运行前核对源码、参考 Core 和对象三个摘要。对象预检参考来自先前的 `hia-nominal` 对宿主验证产生的 Core 的 HBJ1 结果。重放同时检查 `hia-complete` 的 HBC0、HBC1 及 HBJ1。SIGILL 仅能证明进程收到该信号，不能单独定位具体陷阱。

[分配失败检查](refusal.py)限定在已知路径。分配器用精确的有效载荷长度加 16 字节元数据申请匿名映射。对指定长度的 mmap 返回 ENOMEM，让任务初始化、枚举初始化、存储借用、单字节负载或 24 字节链节点申请失败。解释器按失败序号模拟。逐例确认该路径在失败后不再发起非零分配。没有改写分配器。另有 7 组重复运行，按成功路径计，累计映射量最少 64 MiB，超过单次进程上限。此项未直接测量实物存活对象或峰值内存。

## 可复验步骤

使用 Linux x86-64、4 KiB 页、CPython 3.12、原项目依赖、GNU patch 及 libseccomp.so.2。ROOT 指向[固定源码树](https://github.com/TrillionniumFoundation/Hepta/tree/13127fddfeb53bae9c595f2df8f5b1cc92237fd9)，EXP 指向含这些实验的 experiments 目录，APP 指向[hia-complete](../hia_complete_nominal) 的固定成品，SHA-256 为 `801f1099dc08ff2b0aa14096f44d7746830742720cd109782bf20c1bd176376e`。使用受信任的本机可执行目录，避免其他写入者。

~~~sh
set -euo pipefail
umask 077
D="$EXP/hia_complete_exec"
W=$(mktemp -d)
python3 -IB "$D/author_buffers.py" "$ROOT" "$EXP/hia_x64_allocator" | cmp - "$D/buffers.hepta"
timeout 600 python3 -IB "$D/check.py" --root "$ROOT" --scratch "$W" --compiler "$APP" \
  --inventory "$EXP/hia_x64_additional/products.json" --allocator "$EXP/hia_x64_allocator" \
  --selfhost "$EXP/hia_allocator_selfhost" --ledger "$EXP/hia_complete_nominal/native-pairs.jsonl" \
  > "$W/observed.json"
cmp "$D/report.json" "$W/observed.json"
~~~

第一条 Python 命令仅复核测试调用者源文。[驱动](check.py)先用 APP 从 HIA 源码重建 8 个产物，含已核对的 HIA 静态链接器、两份分配支持对象以及三个测试调用者生成程序。所有测试程序都没有动态加载器或 libc 依赖。宿主处理输入选择、参考解释、资源限制和测试结果核对。每行 `nominal[].cases` 的四个位置分别是参数、预期全宽数值、实际测试 ELF 的 SHA-256、VM 的非零分配尝试数。

[多视图调用者](buffers.hepta)用互相独立的 8 字节缓冲区和四个 64 位哨兵检查传参、返回值及修改后的全体字节。[对应测试](paired.py)包含正常标记、换行统计、标量计算和短输入拒绝。尤其是矩阵、直方图、偏置、仿射与补丁等要求更大缓冲区的入口，此处只核对短输入处理。运行前按固定源码与对象摘要、符号及入口约定约束载荷。实物调用的 CPU 限制 2 秒、墙钟限制 4 秒、栈 8 MiB、地址空间 48 MiB，系统调用限于 execve、exit、exit_group、mmap、munmap。构建工具另允许读写和 prctl。没有向外发送数据。该配置针对明确的本地测试，不能当作任意机器码沙箱或端到端安全证明。
