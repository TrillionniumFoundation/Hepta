# 复合 JSON 的多函数和任务助手原生展开

Linux x86-64 实验。原来的[首函数入口](../lower/README.md)在两份程序中返回首个完整函数后就停止，仍会拒绝把它当作完整程序。本目录继续运行相同会话，完成其余函数、任务助手及外层对象。原始的 5 份复合 JSON 都已从源码生成完整 Core、汇编和 ELF 对象。与原有的两组选择合计，冻结快照中的 56 份 JSON 都能通过明确选择的原生路径生成与基线同字节的机器产物。

## 复现

在干净的 [12e3f4f](https://github.com/TrillionniumFoundation/Hepta/commit/12e3f4f69129d92593fc5a3c87b5bb4a3cd3e992) 根目录执行。S 指本目录。N、U、D 和 L 分别为已完成的 [primitive](../primitive/README.md)、[历史版本](../historical/README.md)、[复合组件](../composite/README.md)和[首个函数](../lower/README.md)构建目录。M 和 R 均为工作树外的新目录。冷启动报告、报告摘要、组件清单及中间目录沿用首个函数的复核参数。

~~~bash
set -euo pipefail
ulimit -c 0
bash "$S/rebuild.sh" "$D" "$L" "$M"
bash "$S/all.sh" "$N" "$U" "$M" . "$R"
python3 -IB "$S/../primitive/check.py" "$N" "$R/primitive"
python3 -IB "$S/../historical/audit.py" "$U" "$R/historical"
python3 -IB "$S/audit_multi.py" "$COLD" "$SHA" "$O" "$D" "$B" "$J" "$X" "$Y" "$Z" "$L" "$M" "$R/multi"
python3 -IB "$S/verify_multi.py" "$D" "$M"
~~~

[重建](rebuild.sh)用两代 HIA 编译器独立完成，核对 [36 项输入](input.sha256)和每代 [32 项中间及最终产物](output.sha256)。[全量重放](all.sh)固定三组脚本和输入选择，逐件核对 42 份 primitive、9 份历史版本及 5 份复合程序，检查路径互斥及产物清单。只重放 5 份复合程序时，可用下列命令替代全量重放，复核时将复合重放目录改为 R。

~~~bash
bash "$S/replay.sh" "$M" . "$R"
~~~

重建与重放均无需 Python。shell 与系统工具处理文件、拼接、超时、进程和摘要。重放只生成最终产物，不运行这些产物。后四条独立复核命令使用 Python 3.12、仓库依赖、GNU ld 和 Z3 4.15.4。历史版和复合程序的独立复核会在检查机器产物摘要与导出后运行受测入口。

## 多函数原生路径

[绑定表](table.hia.inc)加入 task_helpers 的真实机器体，与其余 11 个模块一起固定偏移和长度。[控制器](driver.hia.inc)保留构造器确认的任务协议、任务及步骤类型编号，执行[外层循环](outer.hia.inc)，逐个函数执行准入、记录、扩展指令及终结操作，核对函数元数据、助手增量和新对象编号。[扩展服务](control.hia.inc)处理参数、字面类型、任务协议复核和生成助手的请求。

[布局读取](schema.hia.inc)按活动类型会话实际已发出的描述符读取展平类型、枚举分支与字段、轮询及取消函数名。[助手请求](wire.hia.inc)拼接当前序号、操作、布局和源程序中的两个效果表。[助手交接](lease.hia.inc)调用原生任务助手模块，把工作区借给外层模块，核验输出长度、生成名称、最新序号、对象标识及回执后继续当前函数。

[流入口](unpack.hia.inc)在接收完整外层回复前不交付结果。用户函数和生成的助手分开编号、缓存，再按原生外层模块声明的次序取回。每个编号必须是下一条实际登记的记录，错误顺序、缺失或重复均拒绝。F 模式返回首个函数，P 模式返回完整的 primitive Core。只对已核对来源和摘要的内部记录使用该解码器。以下演示在全量重放后运行。

~~~bash
env -i PATH= "$M/flow" < examples/hia_program/cooperative_task.hepta > "$R/task.bin"
cmp "$R/task.bin" "$R/multi/cooperative_task.bin"
{ printf P; cat "$R/task.bin"; } | env -i PATH= "$M/unpack" |
    env -i PATH= "$M/render" | env -i PATH= "$M/borrowed" > "$R/task.o"
cmp "$R/task.o" "$R/multi/cooperative_task.o"
~~~

## 实测与边界

[独立复核](audit_multi.py)先按输入自身的 schema 验证。调用次数从函数注册开始统计，包含类型服务。表中只统计 5 份原文。

| 输入 | 用户函数 | 助手 | 类型服务 | 调用 | 载荷 | 对象字节 |
|---|---:|---:|---:|---:|---:|---:|
| cooperative_task | 3 | 5 | 174 | 908 | 1,287 | 11,312 |
| generic_owned_enum | 1 | 0 | 24 | 138 | 191 | 3,000 |
| partial_record | 1 | 0 | 37 | 174 | 253 | 1,672 |
| stored_loan_record | 1 | 0 | 35 | 184 | 259 | 1,600 |
| composite_v2 | 6 | 5 | 237 | 1,270 | 1,784 | 15,936 |
| 合计 | 12 | 10 | 507 | 2,674 | 3,774 | 33,520 |

原文及 5 个按键排序的变体均核对上一阶段的完整前缀、逐条原生调用的载荷、工作区交接、独立解码结果、整个规范化 Core、汇编回读和机器产物。对任务程序另测更换轮询和取消函数的名字并交换定义顺序。5 份原文的 ELF 对象经符号检查并重新链接，29 个机器调用结果与基线一致。保留既有负例，新增不完整记录、错误助手引用、缺少模块或长度不符，以及第三个函数中 task.create 和 task.join 使用未定义值的拒绝对照。详见[记录](evidence.json)。

[组件核验](bound_modules.py)逐一验证 12 份原始模块，依据真实接口检查 97 个控制器函数并校验 24 处调用。最终实验 ELF 为 2,505,016 字节。[位向量复核](verify_multi.py)检查内核选择和请求编号、两种对象信封、五个操作名与编码、十二个固定绑定。对已有的回复缓冲和明确的读取语义，[结果](proof.json)含 5 组无差异查询和 18 组可达性查询。没有对全部生成指令、缓冲区生命周期或操作系统作形式化保证。

**聚合程序仍未通过公开的全程序检查。** 完整展开为 745 个函数、542,082 个节点，合并完全相同的函数后为 485 个函数、403,592 个节点。两者均超过 262,144 个节点的上限，保留 E_HIA_LIMIT。该实验未调整发布规则、通用 selfhost_exec 上限或生产默认值。

这条受限路径每份文档至多保存一份任务协议，每个布局至多 64 个展平元素。用户函数与生成助手各至多 64 个，用户函数和外层对象均须由一个完整流块表示。保存的对象合计最多 64 KiB。沿用原有 JSON、记录总长、可打印 ASCII、令牌及嵌套深度限制。任意新程序仍需独立的原始 schema、类型与资源校验。此处没有为未覆盖的输入授予执行或发布资格。

## 独立冷启动复核

原工作区掉线后，在另一台 Linux x86-64 主机从干净的 12e3f4f 重新运行 tools/replay_hia_selfhost_cold.py。用这次冷启动的实际报告和 B3 编译器重新构建六组组件清单，随后执行前述三组审核。[记录](evidence.json)来自这次独立运行。两次运行的冷启动报告含不同时间与临时目录，cold_sha256 依主机而变。旧报告未恢复。完整复核结束后，冻结的源码检出仍无变更。

[输入清单](paths.txt)和[机器产物清单](products.sha256)分别是 all.sh 输出的 paths 与 products.sha256，按路径和分组选取产物。复核时应与 R 下这两份清单分别执行 cmp。旧版的全程序上限保持生效。
