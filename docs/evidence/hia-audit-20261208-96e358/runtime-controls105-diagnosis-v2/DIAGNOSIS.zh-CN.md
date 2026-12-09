# Runtime v6 105 项控制：原 300 秒失败的静态诊断

## 实际终态

唯一功能作业 `1a25c37b829-e37d-24423` 已终态 FAILED。第一个 prepare70 组有 64 个唯一方法完整输出 `ok`；第 65 个方法已开始、未完成，后 5 个方法未开始。registry15、history20 和独立 `bind_sources` 尚未执行。完整方法流没有方法断言失败或 ERROR traceback，实际拒绝点是聚合时限。

原总预算保持 300 秒。功能组开始时剩余 285.148239645 秒，原 owner 预留 3 秒清理后，子进程在 282.145097451 秒超时；该组连同收束记录为 282.408973065 秒。一个仍存活的 leader 被 SIGKILL 并回收为 -9；原组三个相关 owner 记录均已完成并到 ECHILD，无剩余子进程。主 RESULT 的 317.482034078 秒包括时限后的证据读取，不能写成 300 秒内通过。

选中来源的终末读取开始于时限检查通过之后，完成时已经越过 300 秒；其 3,782 件完整 map 与初始 map 相等。后续协议输入和 Python 末核因原时限检查失败，未闭合。这两点必须同时记录。

第 65 个方法具体停在 setUp、normalize、verify 或子 reader 的哪个位置，现有流没有足够信息。方法名出现在末尾不证明该方法是耗时根因。

## 原 102 与新 105 的可比较部分

| 原实际组 | 方法数 | 实际秒数 |
|---|---:|---:|
| prepare | 70 | 127.182530021 |
| registry | 15 | 20.711319416 |
| history | 17 | 12.081003827 |
| 全部含来源检查 | 102 | 162.594360664 |

旧作业使用 `/opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python3`，版本 3.12.16、Clang 23.1.3；新作业位于 Desktop，使用私有 3.12.14、GCC 13.3.0。源的物理位置、文件系统及观察器的输入准入也不同。旧归档没有原 h host 请求，不能把它补称为同一 Desktop。127 秒与当前未完成组的 282 秒不是排除这些变量后的性能对照。

对两份完整 `test_hia_native_prepare.py` 的 AST 复核显示：70 个方法名完全相同，68 个方法体相同。变化只在两个 PublicHiaService 方法；setUp 另有 ClosureProduct 和 PublicHiaService 两处版本接入。前 64 个已 OK 方法全部保留旧方法体。

## 已证明的重复路径

前 64 个已通过方法中，48 个 setUp 无条件经过：

`HistoricalInputControls.setUp → historical_products(ROOT) → main_convergence_reader(ROOT) → historical_runtime_main_convergence(ROOT)`。

ClosureReference 的 4 个 setUp 又各自直接调用一次当前 ROOT 的 main convergence。因此，依据已完成方法 ID 与固定源控制流，可以推出至少 52 次当前 v6 主收敛入口。这个数字是静态必经路径下界，不是从运行时 profiler 取得的计数。

每个 v6 history `component` 依次调用新 helper 的 `prior_sources` 和 `verify_current_validator`，两者各自完整执行 `_prepared`。之后私有 v3 视图中的原 reader 也执行同样两次旧 `_prepared`。所以上述 52 个入口至少包含 104 次新增 v6 `_prepared`，并保留 104 次原 v3 `_prepared`。新成本已经出现在前 64 个方法的准备过程中，不仅是第 65 个方法。

## 有限文件 I/O 模型

模型逐条列出 `capture`、`recheck`、私有视图初读和末读的完整文件读取次数与字节数。它排除 dispatcher、最深未改 reader、目录元数据、EOF 探针及 CPU 字符串运算，不能解释为实际磁盘读取量或耗时。

| 成功路径中的 history/helper 层 | 原 v3 文件读取 | 新 v6 加旧 v3 文件读取 | 新增完整正文读取字节 |
|---|---:|---:|---:|
| 一个 main convergence | 144 | 361 | 25,539,599 |
| 一个 catalog | 102 | 274 | 24,032,834 |

新 v6 外层 main 私有视图只有 24 件、2,255,183 字节；catalog 外层只有 15 件、1,953,830 字节。原 v3 内层 main 为 13 件、764,623 字节，catalog 为 5 件、512,943 字节。新增层没有复制 2,113 件绑定域，更没有每次复制整个 165 MB 选中源。

52 个必经入口对应新增层逻辑读取下界 11,284 次、1,328,059,148 字节，新增私有视图写入 1,248 件、117,269,516 字节。内存页缓存与实际存储 I/O 的关系没有测量，不能由这些数字推断 155 秒差值的占比。

对于第 65 个方法的完整成功路径，normalize 中直接/间接 main convergence 共 8 次，verify 再 4 次，catalog 合计 3 次；setUp 还会有一次 ROOT main convergence。这是完整成功路径模型，不是对本次未完成方法的实际执行深度声明。

大源域的历史投影仍由既有 public-source helper 直接还原 1,554 件前身，再到原 1,539/296 reader。完整 normalize 自身也保留其实际 fixture 的完整复制、输入输出快照和终末域重读；这些工作应与新增小 history 视图区分。

## 可行的源码候选与诊断边界

可审的最小实现候选是在新 v6 helper 内合并“前身正文与当前 validator 验证”的一次性接口，复用同一次 `_prepared` 的不可变派生结果；完整来源捕获、当前 validator/composition 比较和所有终末正文/FD/路径检查仍须保留。旧 v3 byte-pinned reader 与全部拒绝协议保持不动。不能引入全局 metadata/hash 准入缓存，不能让一次结果跨未知调用或源变更复用。

重复工作已经可证；仅此修改是否足以满足原 300 秒尚未证明。Root 是后继源码唯一 writer，本次分析没有修改产品、运行任何方法或批准新时限。

同主机 v3 诊断的逻辑来源可以精确重建：当前 3,782 件中去掉 14 件 v6 新增，替换 14 件已完整恢复且逐 SHA256/Git blob 匹配的旧正文，得到原 3,768 件、163,845,202 字节。其余 3,754 件完整逻辑 rows 原样相等。所有 14 件旧正文 locator 与 pin 已在 `OLD-V3-RECOVERY-14.json` 固定。现在未创建该物理副本、未启动诊断作业；将来若执行必须使用新私有路径和明确诊断协议，不能覆盖旧 102 成功、当前 105 失败或转授资格。

## 证据可得性

主 RESULT、原 launch/authority、外层双流、prepare70 双流/owner/结果、实际 baseline/request 均已本地全文读取。当前前后 map 的远端 file_info 均确认 1,549,577 字节、SHA256 `39c60999597e913dcc75040f1d26bedbf78baa83f4ac5fa31bafff0d2a74eb60`；本批证据先包含这些原始读取收据和完整逻辑 selected map，不声称两个物理 map 正文都已传至本地。它们仍在原远端结果目录，不需要重跑产生。

分析 v1 的旧内层私有视图字节量误用了 v3 当前长度；v2 改为旧 relation 的完整 prior 长度。v1 原脚本和报告保留，读取次数及新增 v6 外层字节量不受影响。这是数据审阅模型修正，与任何产品实际结果无关。
