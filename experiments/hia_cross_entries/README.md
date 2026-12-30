# 六个后续入口的原生回读与 Core VM 对照

[第一版 568 份清单](https://github.com/TrillionniumFoundation/Hepta/tree/fd0479778980b0c1345581f58b5d9705e049c3a4)在原有 502 加 60 个路径上，增加了 6 个可调用程序。这里实测的是这 6 个新程序。第二版仍有 568 份原文，其中打包器和路由器变更。另测从源码片段构成的两个 Windows 写入模块，单独计数。后一版的 4 个未改入口连同固定调用记录与前版逐字节相同。

| 固定范围 | 调用 | 成功 | 预期拒绝 | 输出区有非零字节 | 工作区有非零字节 | 完整回读字节 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 第一版 6 路 | 40 | 29 | 11 | 35 | 13 | 83,886,240 |
| 第二版 6 路 | 42 | 33 | 9 | 39 | 13 | 88,080,552 |
| 第二版另 2 个生成模块 | 6 | 4 | 2 | 6 | 6 | 12,582,936 |

每轮以零初始化 1 MiB 输出和 1 MiB 工作区，实际比较这两块的全部字节及 4 字节返回值。表中非零计数为调用次数，包含错误路径。**拒绝后必须丢弃整个输出。** 两版的 6 个原文入口各有 6 次拒绝仍在输出区留下非零数据。例如未知操作码查询保留 1 个非零字节，标量编码器拒绝 `fold_bytes` 时保留 694 个。第二版额外的两个生成模块也各有一次。对应的完整命令拒绝返回状态 2，标准输出为空。这里只测调用结束时的字节，不能据此推断中途写入次数或未测试路径的行为。

[第一版逐项记录](initial.jsonl)与[第二版逐项记录](write.jsonl)分别复验两次。同一版的两次记录完全相同。[汇总](summary.json)含各组的实际输出和工作区计数、解释器步数、输出字节以及完整命令比较数。`integrated` 表示另将同一语义请求交给已核对的静态 `hia-cross`，第一版 19 次，第二版 17 加 6 次。完整命令与独立部件有共享代码。另有一次固定请求为检查路由生成已知 ELF 数据，不另计入 `integrated`。

## 逐项边界

记录的下标继承[原有 60 份调用](../hia_extension_entries)的次序后追加，与全仓扫描排序无关。前 60 项在两套检出上重新运行，均与上批 139 次记录逐字节一致。合并每一版独立计算，新增 66 个仓内路径共 67 个入口，第一版 179 次、第二版 181 次调用。原有 502 项在本实验只核实原文摘要。

| 下标 | 原文及验证 |
| --- | --- |
| 60 | `hia_cross_native/pack.hepta` 生成启动对象与其他 5 个新入口的实际封装。核对调度对象的 14 或 16 个调用点、导出、重定位、完整嵌入函数体及预先取得的对象摘要。第二版再封装两个写入模块。拒绝未知模块编号 |
| 61 | `hia_cross_native/route.hepta` 回读目标目录、六个目标的标量路由以及查询、缓冲、寄存器、对象检查等协议的转发前缀与全文。第一版拒绝 Windows mutable、rollback，第二版分别选择 15、16。两版均拒绝 Windows check |
| 62 | `hia_native_help/help.hepta` 读取 54 个操作码、示例及其 Core 摘要，查找前缀、近似拼写与精确契约，另测未知操作码 |
| 63、65 | `hia_win64_buffer/assemble.hepta` 与 `hia_win64_source/assemble.hepta` 对同一批只读视图和标量原文分别选择接收或拒绝。固定 HIA 前端生成 Core，与宿主解析结果比较后送入被测程序。另测缺少基础结构的输入 |
| 64 | `hia_win64_coff/assemble.hepta` 比较六参数寄存器计划和叶函数的 COFF，拒绝未知指令 |
| 66、67 | 仅第二版的构建中间件 `wmut.hepta`、`wback.hepta`，分别生成写入与事务暂存版本的 `commit_word`、`paint_bytes`，拒绝标量循环。它们来自工具包的 src，不另计为仓内原文 |

全部入口 ABI 为 `(readbuf,mutbuf,mutbuf) -> u32`。两版各有 5 个独立可执行文件与 1 个平坦函数，第二版另测两个平坦模块。使用固定启动头校验和原有 HIA 观察器，逐例把 Core 解释器结果与真实 Linux x86-64 入口比较。目标 COFF 按函数名、节布局、对齐、重定位、展开信息和字符串表重建外层结构。代码字节来自待核对对象，同时比较 VM、原生及集成命令所发出的字节。未加载下游产物，没有在 Windows 执行写入函数，也没有证明异常展开、写入回滚或代码语义对所有输入成立。主机 Python 负责编排、读取和核对。HIA 原生工具直接发码。

## 资源限制与复验

常规每例 VM 3,000,000 步。固定的 `fold_bytes` 请求在两条 Windows 路径都触及该限制。重放先要求这两次确实因相同步数上限失败，再用每例 4,000,000 步的独立离线预算完成，仅对这两例适用。只读路径接收需 3,549,917 步，标量路径拒绝需 3,044,849 步。其他样例保留原预算。解释器堆 1 MiB、调用深度 128，调用者视图单独有界。主机 Python 批次 CPU 900 秒，地址空间 1,536 MiB。

原生入口每例 CPU 2 秒、墙钟 4 秒、地址空间 48 MiB、栈 8 MiB、文件描述符 16，普通文件写出大小与 core 文件上限均为零。沿用原有限制器，仅允许 execve、read、write、mmap、munmap、exit、exit_group。直接入口全部使用此配置。完整 hia-cross 启动在该配置下触发 SIGSYS，改用既有允许 prctl 的宽映像配置，其余限制不变。受信构建工具沿用其单独 CPU 8 秒、地址空间 128 MiB、墙钟 10 秒的受限配置。没有更改生产路径。使用固定可信检出，测试脚本不适合运行任意用户代码。

在 Linux x86-64、4 KiB 页、Python 3.12 以上、libseccomp 和仓库依赖就绪时，设 D 为本目录，P 为同级的 hia_extension_entries，H1 为上述第一版检出，H2 为包含 Windows 写入路由的第二版检出。SEED 为 [hia-complete](../hia_complete_nominal) 的 `801f1099dc08ff2b0aa14096f44d7746830742720cd109782bf20c1bd176376e`。X1、X2 分别指向两版[静态命令](../hia_cross_native)，S2 为第二版相应构建的 src 目录。路径指向受信的固定构建结果，脚本会核对摘要。

| 绑定项 | SHA-256 |
| --- | --- |
| X1 | `eef7cacf109ed28c0cb2f40854965f80f48e3950d2d1dba363c830c89bc8191a` |
| X2 | `0509d9849004970579408c8db52c07ac2cabf01924055b1827ee94ee96213d60` |
| 第一版 additional.json | `1f585cc2d999763fad8468afc984d4f53f880cd1872e6ebab7aa97202618fa73` |
| 第二版 additional.json | `953070dd4216840b2f87fd7bbd73f082c49f355127b3f9a49f5f82e95b14a566` |

默认读取该版本 experiments/hia_dispatch_release/additional.json。本次第二版在清单尚未归档时传入 `--manifest` 指定同摘要文件。脚本重新构造并核对旧 562 项清单，无需改动历史验证器或检出。测试目录需允许执行。

```bash
set -euo pipefail
umask 077
T=$(mktemp -d)
base=(--previous "$P" --compiler "$SEED" --scratch "$T")
first=(--root "$H1" --cross "$X1")
second=(--root "$H2" --cross "$X2" --modules "$S2")
timeout 1120s python3 -IB "$D/cross_entries.py" "${base[@]}" "${first[@]}" > "$T/initial.jsonl"
timeout 1120s python3 -IB "$D/cross_entries.py" "${base[@]}" "${second[@]}" > "$T/write.jsonl"
cmp "$T/initial.jsonl" "$D/initial.jsonl"
cmp "$T/write.jsonl" "$D/write.jsonl"
timeout 1120s python3 -IB "$D/cross_entries.py" "${base[@]}" "${first[@]}" --replay-60 > "$T/previous1.jsonl"
timeout 1120s python3 -IB "$D/cross_entries.py" "${base[@]}" "${second[@]}" --replay-60 > "$T/previous2.jsonl"
cmp "$T/previous1.jsonl" "$P/evidence.jsonl"
cmp "$T/previous2.jsonl" "$P/evidence.jsonl"
python3 -IB "$D/audit.py" --initial "$T/initial.jsonl" --write "$T/write.jsonl" | cmp - "$D/summary.json"
```

只做记录检查时，直接将本目录两份 jsonl 传入末行。该检查也用 8 组记录变体检验缺行、目标、长度、未成功输出、集成拒绝、资源上限及计数范围。它本身不启动目标程序。
