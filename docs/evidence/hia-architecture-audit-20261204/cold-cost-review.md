# Runtime 9e / Hepta F31d common cold：成本与并发只读复核

## 结论与证据边界

原 common cold **仍然失败于原生 owner 的 180 秒期限**。本复核没有运行作者、构建、执行原生程序、重放 cold、改变限额或修改产品源码，也没有发起远程请求。现有原件不足以证明 CPU 热点或某项优化能够关闭超时 blocker。

本次静态定位到一个可独立评审的小候选：**仅消除 archive 私有 `get(w, at)` 单次字读取包装函数的调用开销**。同一 F31d 的 driver 已采用精确函数形状检查后的相同内联规则；archive 仍保留 281 个静态调用点。该候选使用已有 `buffer.load.u64.le`，可以保留全部逐块解码、物理回读、哈希、独立进程观察、2+1 调度和 180+3 秒预算。281 是源码调用点数量，不是运行次数；最终 source-only 提案只处理274个非decoder调用点，保留RLE decoder的7个调用。随后读回的旧实验已覆盖同一F31d baseline的全部281点内联：收益不稳定，因此本提案降为待复核材料，不建议重复native试验；本次274点候选没有新测量，也没有证明它位于关键路径。[D] [A] [H]

最应避免的误判是：把安装器 SHA 绑定修复移植成 cold 根因、把节点完整等同归档封存成功、把不同执行环境的 143 秒 / 86 秒 / 超时归因于一个变量，或直接增加 worker 数。下面区分原件事实、源码成本和待验证方向。

## 1. 固定对象与原失败

| 对象 | 固定身份 |
|---|---|
| Hepta F31d | `31d0243bb21602af401ed578d94c701997ed245c` |
| F31d Git tree | `e80c27bec20fd393387405ca3b206a6d8002feb4` |
| Runtime 9e | `9e13ee817116668ecc5b6118bee7813ee188e78b` |
| 原 run / job | `47412421372` / `145319190595` |
| 原 artifact | `15884005759`，281,195,624 B |
| artifact SHA-256 | `86d51583ebb527becbd892149e7d78886924dc11147423ae98d4edce5aef3260` |

原 owner 的 888 B `HIACOR01` 收据记录 `result=2`、`timed_out=1`。deadline−start 为精确的 `180000000000 ns`；开始清理时已过 `180005474667 ns`，清理耗时 `43858372 ns`。记录的四个进程身份均已回收，最终 `ECHILD=1`、remaining=0。外部 observer 的 201.015 秒不等于原生预算，它自身的 360 秒超时没有触发。[E1] [E2]

最后一个 original-chain 节点 2694 的 failure=74，其内层 `HIASBR01` 表示 deadline、返回 −15 / SIGTERM。完整 `HIASUB01` 请求中的绝对 deadline 与外层 owner 相同，均为 `782565563769 ns`。因此现有证据指向同一次期限到达，不能据此新增一个已证编译器语义错误。[E2]

## 2. 实际调度结构

`cold_master.counts()` 明确拒绝以下任何越界：running>2、pending>2、unsealed>4、active archive>1。running 包括状态 1 和 2；状态 2 是驱动已结束、尚未进入归档队列的阶段，仍占用这个计数。pending 包括状态 3 和 5；状态 5 是 archive 子进程结束、父进程尚在完成验收的阶段。因此“两个 phase worker”并不保证任何时刻都有两个活跃 driver 进程。[M]

调度顺序是：检查绝对期限 → `wait4(-1, WNOHANG)` → 回收一个已完成进程 → 更新状态/队列 → 优先启动待归档阶段 → 有槽位时启动第一个满足依赖的阶段 → 否则睡眠 1 ms 后继续。base 要等独立 reference 阶段全部封存；后续编译器族阶段要等 base 封存及其显式依赖。不存在 driver 内并发执行多个计划节点的路径：每个 driver 按计划索引逐节点执行、记录结果后再推进。[M] [D]

master 已在 archive 子进程结束后，尽可能先启动下一个 archive，再对前一个 archive 做父进程哈希与提取验收；相关流程是 `collect_archive` 的 p705 与 `spawn_archive` 的 p607。因此“把归档与父进程验收做重叠”已经存在，不能作为尚未实现的新优化。[M]

原件保留的阶段集合恰好覆盖成功汇总所列顺序的前 30 个阶段：21 个 reference、base、两套 signed、两套 scalar-casts、两套 names，以及两个部分 chain。names 两个日志节点域完整，但 original-names 无 archive、modified-names 的 archive 为 0 B；chain 分别只保留 2695/21424、1427/21424 个完整记录。这个末态**与归档排队或验收占位相容**，但缺少阶段计时，不能证明归档在 180 秒内占用了最大份额。其余 30 阶段只能表述为未开始或未保留。[E1] [E3]

## 3. 逐计划静态工作量

本复核从 exact F31d Git 对象读取全部 60 个 `.hiacases`，逐个核对原 reader 记录的 Git blob、SHA-256、头部节点数及最终字节边界，仅解析数据，没有导入或执行仓库作者。结果见配套 `cold-cost-static-derived.json`。

| 计数 | 全部计划 | 原件保留的完整节点前缀 |
|---|---:|---:|
| 节点 | 479,882 | 280,216 |
| op5：实际启动子程序 | 25,091 | 14,440 |
| op2：构造 literal | 125,823 | 65,921 |
| op3：构造 slice | 19,688 | 13,169 |
| op4：构造 concat | 29,726 | 15,105 |
| op14：提取结果段 | 55,586 | 35,145 |
| op6：比较 | 33,758 | 21,460 |
| op13：SHA-256 | 3,130 | 1,920 |
| op11：关闭/释放句柄组 | 78,564 | 44,183 |

全计划物理大小为 50,927,587 B。节点既包括实际执行，也包括封存数据、结果观察、比较和回收；不能用 479,882 直接估计 fork/exec 次数。driver 的 op5 路径为每次任务构造独立请求和输出文件描述符，fork 并 exec 独立 owner/helper，然后验收完整收据并保存结果；它不是执行结果缓存。[D] [P]

原 trace 的退出记录计数为 0:28162、1:2、2:294、74:1、124:2。它跟踪 `execve/execveat` 及相关退出，不记录每个 HIA 节点耗时；进程退出记录也不与 op5 一一对应。不能将其总数当作通过的功能用例数，或用差值估算某个 helper 的平均开销。[E1] [T]

## 4. 日志编码与归档成本

30 个原日志完整流式解码后的总量为：

| 项目 | 数量 |
|---|---:|
| 压缩日志物理字节 | 366,871,757 B |
| 解码逻辑字节 | 6,859,603,882 B |
| 物理编码块 | 1,135,543 |
| QAZ03 back-reference 块 | 136,071 |
| 完整节点域日志 | 28 个，276,094 节点，failure=0 |
| 非零 archive 文件 | 26 个；文件存在不等于成功封存 |

这些总量来自原日志 reader，不是 native archive 的 CPU、系统调用耗时或内存流量测量。[E3]

driver 对每个节点分别编码记录头、参数/源 payload 和结果内容；结果还按 receipt、stdout、stderr、shared 与 request 边界拆分，普通片段最大 16 KiB。每个块走无损编码、独立解码和完整 raw-byte 比较，再写入物理日志并更新 whole-journal SHA。QAZ03 命中依然回读真实先前物理字节、验证原有边界/摘要并独立解码。F31d 已启用 `digest_memo`：它只在完整物理字节比较成立时复用私有 chunk digest，未复用任务结果。故“加一个摘要缓存”也不是缺失功能。[D] [C]

archive 先验证计划与 driver 收据，再校验完整原日志 SHA、复制成私有 sealed snapshot、再次校验 snapshot SHA；随后逐块执行 QAZ01/02/03 验证及解码。`journal_bytes` 对记录 body 只需跨过长度，但当前实现仍完整解码各块，且需要验证 token、大小、距离、back-reference 物理边界、节点序号及 failure=0。这个数据量值得测量，但直接跳过 body 解码会改变独立验证路径，不能当成无条件安全的小修。[A]

归档随后枚举文件、核对 owner/type/link/inode/长度、为每个文件计算完整摘要，复制到 archive 时再次计算文件摘要与 archive 流摘要，最后对落盘 archive 做完整 SHA 回读并 fsync/seal。master 还在提取前和提取后分别校验整个 archive，并对实际导出的 sealed memfd 再做身份验证。这些重复扫描处于不同可变性和保管边界，不能仅因“已经算过 SHA”而删除。[A] [M]

## 5. 已有优化与已拒绝的方向

F31d 的 `stage_orchestration()` 构造 `cold_sha()`，其中含 `cold_sha256_stream` fallback、`cold_sha256_nonalias_rolling` fast policy 及 alias dispatcher。driver、archive、master 已绑定该 cold SHA 组合。安装器普通 SHA 与 cold SHA 的绑定差异，不是本次 common cold 的已证解释。[B]

archive 已使用 `accelerate(..., bulk=True, word=True)` 与私有 codec specialization；driver 还使用 exact getter 内联与 guarded syscall frame；master 通过 `guarded_controller_stores` 使用现有字存储与完整 syscall frame guard。master 的大文件复制采用内核 sendfile，而非逐字节复制。这里没有一个“所有角色仍用慢速 byte loop”的共同事实。[A] [D] [G] [M]

此前 archive read-window A/B 的原负结果必须保留：base 中位耗时比为 1.076795，original-signed 为 1.058495，original-scalar-casts 为 0.948765；三项中两项变慢。虽然 18 次 positive / 16 项 negative controls 通过，该候选没有落地，也没有完整 cold 通过。不能再把同类“扩大读取窗口”无测量地写作必然提速方案。[E4]

### 5.1 同一 F31d baseline 已做过 getter 内联组件实验

后续补查 `audit-native/archive-getter-probe/report.json`（5447 B，SHA-256 `129a5dee0cc71f1f99b878d839875260205c74718e42cf4410dedddcd01aba1c`）及 `construction.json`。对应旧 baseline HIA 与 exact F31d archive HIA **逐字节相同**，均为200384 B、`d9216ceb70ef0e44495e9cb3c3d418ef5c1bfd1d28904153c55691e5c61c667f`。旧 getter runtime作者与 baseline 的42函数AST，归一化 get→word_load 后完全相同；它替换全部281点，包含RLE decoder的7点。本次274点提案仅因严格保持decoder原样而缩小范围，没有新的独立高收益依据。

旧试验固定 original-signed 输入，三次 baseline 为4.616176053 / 4.391952396 / 4.345998437 s；getter 为4.351960502 / 4.300234924 / 5.134349486 s。中位数约改善0.91%，均值反而约回退3.24%。所有实际archive均为47798863 B、SHA `f1f9eb0f2a14f54e8ff5b88fcd5ba2722d7c46c26e684e65a14caa6a03e194fa`，逐字节等于原archive；但明确 `trace_enabled=false`、`qualification=false`、`traced_gate_passed=false`。这支持特定输入的格式一致性，**不支持稳定加速或whole cold通过**。应保留旧结果，优先分析新common原件，不重复花native证明同一小方向。[E9]

## 6. 环境与成功记录能证明什么

Runtime9e 的 exact workflow 使用 `ubuntu-24.04`，job 预算 90 分钟；prebuild 独立于 cold 步骤。cold 调用现有外部 observer，而 native cold 仍是 180+3 秒。workflow 未指定 CPU 个数、affinity、cgroup quota 或内存配额，也未主动记录 CPU 型号/核数/内存。Runtime trace observer 的非 release 外层超时为 360 秒；实际 trace 选项为 `strace -D -f --seccomp-bpf -e trace=execve,execveat`。[W] [T]

原 joblog 179,414 B，SHA-256 `3225a4ede832b4b1bc850ab08e137780ff3f064d32632603a5e7eef55c5739cb`。Setup job 只证实 Azure / southcentralus、Ubuntu 24.04.5、runner 2.338.2、image `20261129.29.1`；没有实际 CPU 型号、可用 CPU 数、cgroup quota、内存用量或 throttling 记录。不能用 hosted-runner 通常配置代替此次实际观测。

| 原记录 | native cold 结果 | 比较限制 |
|---|---|---|
| F31d 独立远端原执行 | 143.317251645 s，60/479882 通过 | 原报告记录 affinity `[2,3,4,5]`，`github_actions_present=false`；不是此次 GitHub common 环境 |
| D67 own cold 原执行 | 86.476263842 s，60/479882 通过 | 是另一 job/调用路径；未建立与 common 的同机、同负载、同 observer 配对 |
| Runtime9e common 原执行 | 180.005474667 s 后进入清理 | 原期限失败；outer observer 未超时 |

F31d 和 D67 的 master / archive / driver 作者、对应三个 `.hepta` 以及 toolchain-build 作者的 Git blob 均逐项相同。这排除了“这些选中源码文件发生变化”这一简单解释，但不能排除构造路径、环境、负载、跟踪成本或未比较对象的差异。不同执行的总 wall time 没有因果分解能力。[E5] [E6]

## 7. 最小候选：仅 archive 私有 getter 内联

F31d 的 archive `.hepta` 为 200,384 B、42 个函数、776 个 block、3,177 个 SSA 赋值定义。其 `f39` 只有：参数 `mutbuf,u64` → 原有 wrap cast 至 usize → `buffer.load.u64.le` → 返回。281 个静态 call 点仍调用它。master 的同类 f43 有 303 个 call 点，但本提案不改 master。driver 的同类 mutbuf getter f68 仍保留定义，call 点为 0；这是现存作者执行精确形状内联后产生的可见差别。[H] [D]

已准备的源码提案范围：仅在 archive 作者中应用 driver 已存在的 `get` 形状检查与 `ast.NodeTransformer`；跳过三个codec和三个back-reference helper，实际只将274个非decoder、形状明确且恰有两个位置参数、无keyword的 `get(...)` 调用改为 `word_load(...)`。保留 helper 定义与函数序列，保留 decoder 源、codec specialization、所有 bounds 检查和所有文件/进程操作。它针对已经可见的包装调用，不改变编码格式、计划、缓存容量、运行顺序或资源合同。

这只是可审查的变更范围。最终生成 HIA、原生机器码大小、类型/trap 一致性和性能均须经过后续正常作者与组件验证；本只读复核未执行这些步骤。尤其不能凭 call 点减少推断 whole cold 必过。完整提案已另行保留 before/after、diff和静态审查，未修改产品checkout；第5.1节的旧结果明确降低其后续优先级。

## 8. 下一次有界诊断应回答的具体问题

两份旧成功执行的 `master.receipt` 已按 exact source 布局完整解码，原件各11648 B。F31d SHA为 `c2848ca3ef395634897bac66d1afcb4a580cab62819a50d7300bdff3b853f559`，D67 SHA为 `52cf79ff8a3b73129c798f86677b3aaae9613eb9294b9f1658cfe2eb6105aeae`。60/60行的plan SHA、节点和plan bytes与F31d源匹配，journal/archive identities又与各自成功原report匹配。字段来自 master `complete()` 的 phase +48/+56/+64；+48采用fork前保存的调度时钟，+56/+64是wait4收集驱动/archive时的调度时钟，不是逐节点CPU计时。[M] [CLI] [E7] [E8]

| 源码定义的时间量 | F31d旧成功 | D67旧成功 |
|---|---:|---:|
| master结束−owner起点 | 143.306064 s | 86.469997 s |
| 第一个phase调度点 | 2.283952 s | 2.097888 s |
| base调度点 | 31.146490 s | 19.615384 s |
| 首compiler族调度点 | 43.229341 s | 26.997336 s |
| 首chain调度点 | 77.302305 s | 53.551741 s |
| 所有driver记录区间之和 | 229.354671 s | 154.941069 s |
| driver完成→archive子进程完成区间之和 | 185.075854 s | 69.312572 s |
| 最后driver完成后到master结束 | 4.978134 s | 1.184554 s |

区间之和包含并发重叠，不能相加作为总wall或CPU。第二类区间含排队，收据也没有archive开始时间；因此不能称为“archive CPU”。数据证实旧成功执行也存在明显阶段/排队差异，仍不能定位Runtime9e失败的热点。[E7] [E8]

鉴于同一baseline已有getter内联的波动结果，当前不建议为274点缩小版立即再发native或整套qualification。先解读新common原件，随后只有新的角色CPU/等待成本证据支持wrapper开销时，才重新评估是否值得极小范围组件A/B。保留全部baseline/candidate原件，不同时改变master、压缩、缓冲、SHA、并发或阶段顺序。

若组件收益成立，仍需新的完整 common qualification 才能判断 blocker。下一次完整执行应继续保留 60 阶段 / 479,882 节点 / 2 driver + 1 archive / 180+3 秒，并记录 runner 的实际 CPU affinity/quota、CPU 型号、内存上限和 throttling，以及阶段调度时间与按角色汇总的 CPU/等待成本。测量应作为观察数据，不参与放宽 admission 或改变原限制。现有 exec-only trace 不足以把 CPU 计算、fork/exec、归档排队、系统调用和调度等待分开；不应再次仅得到一个总耗时后猜根因。

## 附：复核产物与引用

`cold-cost-static-derived.json` 保存全部 60 个计划的 Git blob / SHA / opcode 数、原保留前缀计数、三个生成 HIA 的 wrapper 调用点、选中 F31d/D67 源码相等性及原件文件身份。它是只读派生结果，不是新的 cold pass 收据。

[M]: https://github.com/TrillionniumFoundation/Hepta/blob/31d0243bb21602af401ed578d94c701997ed245c/tools/generate_hia_cold_master.py
[D]: https://github.com/TrillionniumFoundation/Hepta/blob/31d0243bb21602af401ed578d94c701997ed245c/tools/generate_hia_cold_qualification_driver.py
[A]: https://github.com/TrillionniumFoundation/Hepta/blob/31d0243bb21602af401ed578d94c701997ed245c/tools/generate_hia_cold_master_archive.py
[P]: https://github.com/TrillionniumFoundation/Hepta/blob/31d0243bb21602af401ed578d94c701997ed245c/tools/generate_hia_cold_qualification_plan.py
[C]: https://github.com/TrillionniumFoundation/Hepta/blob/31d0243bb21602af401ed578d94c701997ed245c/tools/hia_cold_chunk_digest_memo.py
[B]: https://github.com/TrillionniumFoundation/Hepta/blob/31d0243bb21602af401ed578d94c701997ed245c/tools/generate_hia_cold_toolchain_build.py
[G]: https://github.com/TrillionniumFoundation/Hepta/blob/31d0243bb21602af401ed578d94c701997ed245c/tools/hia_cold_guarded_write.py
[H]: https://github.com/TrillionniumFoundation/Hepta/blob/31d0243bb21602af401ed578d94c701997ed245c/examples/hia_bootstrap/cold_master_archive.hepta
[CLI]: https://github.com/TrillionniumFoundation/Hepta/blob/31d0243bb21602af401ed578d94c701997ed245c/tools/generate_hia_cold_cli.py
[W]: https://github.com/TrillionniumFoundation/hepta-runtime/blob/9e13ee817116668ecc5b6118bee7813ee188e78b/.github/workflows/hia-common-native-integration.yml
[T]: https://github.com/TrillionniumFoundation/hepta-runtime/blob/9e13ee817116668ecc5b6118bee7813ee188e78b/tests/hia_native_execution_trace.py
[E1]: https://github.com/TrillionniumFoundation/Hepta/blob/b35cdb1fd867b503daeb3bc373ee5b2dfb1c9880/docs/evidence/hia-architecture-audit-20261204/runtime9e-common-cold-original.json
[E2]: https://github.com/TrillionniumFoundation/Hepta/blob/b35cdb1fd867b503daeb3bc373ee5b2dfb1c9880/docs/evidence/hia-architecture-audit-20261204/runtime9e-common-cold-failure-analysis.json
[E3]: https://github.com/TrillionniumFoundation/Hepta/blob/b35cdb1fd867b503daeb3bc373ee5b2dfb1c9880/docs/evidence/hia-architecture-audit-20261204/runtime9e-common-cold-journals-original.json
[E4]: https://github.com/TrillionniumFoundation/Hepta/blob/b35cdb1fd867b503daeb3bc373ee5b2dfb1c9880/docs/evidence/hia-architecture-audit-20261204/archive-window-negative-result.json
[E5]: https://github.com/TrillionniumFoundation/Hepta/blob/b35cdb1fd867b503daeb3bc373ee5b2dfb1c9880/docs/evidence/hia-architecture-audit-20261204/source-f31d-workflow-original.json
[E6]: https://github.com/TrillionniumFoundation/Hepta/blob/b35cdb1fd867b503daeb3bc373ee5b2dfb1c9880/docs/evidence/hia-architecture-audit-20261204/delivery-d67ad-cold-original.json

[E7]: f31d-original-master-timing-decoded.json
[E8]: d67-original-master-timing-decoded.json
[E9]: archive-getter-original-report.json
