# 工作树来源控制与作者门禁：独立证据复读

## 结论与身份

五组来源控制日志实际包含 **149 个互不重复的完整 unittest 测试 ID**，全部为 `ok`，无 skip、expected failure 或 unexpected success。作者门禁的原 16 个 unittest 方法也全部通过；修复协议与指定 GCC、Clang 的 178 输入冻结语料兼容性命令均记录退出码 0。

这些结果归属于**工作树／索引树 `245c8d19029b2c7631643b84d19455e15cf80803`**。两个结果文件均记录该树，且记录执行前后来源一致、来源校验错误为 null。门禁当时显示的 Git HEAD 是 `d5e29598a4834e65e283099c20b3cfb6cb69c0e2`，实际验证范围由工作树身份界定。

本摘要只整理既有门禁证据。没有修改源码、执行二进制、重新运行门禁或恢复已经停止的性能／ABI 子任务。**没有授予 remote S/F、最终 exact-HEAD、fresh cold、安装发行物或原生整栈资格。** 历史数据关系控制的通过，也不等于当前完整产品行为已通过执行验证。

## 五组来源控制：实际分母

逐一读取完整 stderr，提取每条 `test_method (完整测试 ID) ... outcome`，核对唯一的 `Ran N tests`、末尾 `OK`、原结果中的预期数量与退出码；随后在五组合并后的 ID 集合上再次查重。没有用汇总标签代替实际测试 ID。

| 执行组 | 实际方法数 | 组内唯一 ID | unittest 内层耗时 | 结果 |
| --- | ---: | ---: | ---: | --- |
| custody：当前来源与合并来源关系 | 28 | 28 | 37.447 秒 | PASS；0 skip / xfail / unexpected success |
| bootstrap：Bootstrap 历史与当前调用控制 | 51 | 51 | 37.134 秒 | PASS；0 skip / xfail / unexpected success |
| reference：行为入口与显式历史协议 | 27 | 27 | 43.916 秒 | PASS；0 skip / xfail / unexpected success |
| tuples：保留 solver 与矩阵关系 | 32 | 32 | 6.981 秒 | PASS；0 skip / xfail / unexpected success |
| source9：Delivery Source9 数据控制 | 11 | 11 | 60.743 秒 | PASS；0 skip / xfail / unexpected success |
| 合计 | **149** | **跨组唯一 149** | — | **重复 0；全部通过** |

来源门禁总外层耗时为 188.890 秒。完整 149 个 ID、逐组 selectors、各项计数和日志身份均保存在同名 JSON。

其中 tuples 的 32 个方法实际来自三个模块：

- `tests.test_hia_retained_additive_gate_data`：7 个。
- `tests.test_hia_retained_solver_contract_data`：12 个。
- `tests.test_hia_service_bootstrap_historical_matrix`：13 个。

最终选择器虽不再重复直接选择 additive 模块，它的 7 个原方法仍在实际日志中，没有从分母中消失。

## 作者门禁：不同数量分别记账

| 执行部分 | 实际记录 | 结果与范围 |
| --- | --- | --- |
| original16 | 16 个唯一 unittest ID | 全部 `ok`，0 skip / xfail / unexpected success；退出码 0 |
| repair：full | current、location 两臂各 12 个案例 | 两臂均 correct 12、exact 12 |
| repair：paged | 两臂各 8 个案例 | 两臂均 correct 8、exact 8 |
| repair：confirm | 两臂各 8 个案例 | 两臂均 correct 8、exact 8 |
| compatibility178 | 冻结语料 178 个输入；命令选择 `gcc`、`clang` | 退出码 0；记录 `current_source_inventory_qualified=false` |

149 与 16 合计是 165 个不同的 unittest ID。**178 是语料输入文件数，不加入 unittest 方法总数。** full、paged、confirm 的案例集分别呈现，没有假定它们相互不重叠。本摘要复读兼容性汇总和命令退出状态，没有重新构造逐输入、逐编译器的子进程数量。

178 输入的固定来源为：

- commit：`f33d8da316de8fdf27b504371f1a5310997ff548`。
- tree：`378bc0dc613befc7006f1514bd2229357ae0d07c`。
- corpus SHA-256：`8056734979a4bdc4ea5a589367331b2fabe62b5826dc2681c7b4a9532a9727ca`。
- mode：`candidate`。

作者任务 `1a2555f7951-e37d-1bf4c` 的权威终态已另行只读复核：`succeeded`、退出码 0、未取消、未超时；输出完整、持久化、终态发布确认。stdout 为 2,525 字节，stderr 为 0，两个流均未截断、无日志错误。完整 stdout 的三个子项与 RESULT 对应行一致；最后一行绑定同一 RESULT 的 SHA-256 与上述工作树。

## 保留的原失败

`ci-source-controls-v1/RESULT.json` 仍记录 `all_pass=false`，其工作树为 `12dc352753f4f1f31c5669b9ec0e642a8435c2ae`。该次 tuples 原本预期 32 个方法，却在执行测试前因重叠选择器被严格 runner 拒绝，退出码 1。stderr 原文为：

> empty or overlapping test plan

该日志没有测试 ID，也没有 `Ran N` 汇总，因此记为“执行前拒绝、实际观察到 0 个方法”，不伪装为 32 个已执行失败或通过的方法。该失败结果与日志原件保留，没有被后来的 PASS 覆盖；两轮各自的树身份分别记录。

## 保留的未知启动与 fence 历史

作者最初任务 `1a2555bd1f2-e37d-1befd` 被报告为 `launch_unknown`，原请求 digest 为 `486fae5e62243a8f580190a43c0f899f4985bcfac4e05849a030874828b9c5de`。

首次正式退休结果记录：`retired_unobserved`、原身份未来启动已被 fence、退休发布确认；fence 为 820 字节，SHA-256 `133cd3f0b207cc22e3b051c01f75669664bf7038d5ff2ef16abab56abbcd6716`。它仍明确保留 `historical_execution_outcome=unknown`、`current_process_quiescence_verified=false`、`business_effects_reverted=false`，并要求不得重放原请求。

本次只读状态复查的权限范围为 `current_fence_only`，仍返回相同 fence 身份、历史输出不可用和历史执行 unknown。它同时返回 `reused_retirement=true`、`retirement_publication_confirmed=false`；这次观察和首次发布确认回执分别保留，不相互替换。没有把历史状态改成“从未执行”或“已证明没有副作用”。

还保留了一项管理回执副本修正：`PREVIOUS_UNKNOWN_FENCE.json` 原件末尾误带两个字面字符 `\\n`。独立的 `PREVIOUS_UNKNOWN_FENCE.valid.json` 仅将这两个字符替换为一个真正换行，内部字节完全相同。原件没有改写；两份文件分别保留自身哈希，不能把管理副本的修正解释成重新建立 fence。

## 主要证据身份

本节路径均为公开的、相对于证据目录的路径。未包含私有主机地址、账户目录或绝对工作目录。

| 文件 | 字节数 | SHA-256 |
| --- | ---: | --- |
| `ci-source-controls-v2/RESULT.json` | 5,776 | `841c98b576945d24d7a8bddf596a06db1c9d6d8f873601c99478f932f4542bed` |
| `ci-source-controls-v2/INPUTS.json` | 2,578,621 | `3999f06e93e4a91474baebbaea47ab76dd509d695e04954bef1357f82fcb3310` |
| `ci-source-controls-v2/custody.stderr` | 6,074 | `9303afc5cea53ed0229d631cc157d7821d77ba1445046abde1908f230a9a6b55` |
| `ci-source-controls-v2/bootstrap.stderr` | 11,236 | `4351c15ac5369ce0ccc05a0300a06a7dc97775fdd11a45ca4dd615efdbd90ebb` |
| `ci-source-controls-v2/reference.stderr` | 6,228 | `ee72822b4e6b00fb37843d69bde2fbe555e428ece96ce6ad562d037806e546a4` |
| `ci-source-controls-v2/tuples.stderr` | 7,433 | `cffe2478ff0e40b680406f67138619072111c3471c252b8fb55acdbb19f83a34` |
| `ci-source-controls-v2/source9.stderr` | 2,703 | `448acb65084e90e2d9a5f8bfced576e63e4f31cb976c83553b503790b290e614` |
| `author-tools-gates-v2/RESULT.json` | 3,588 | `bf5eda92ceae5b93be1c112cb3b5b1f063e22506dd5d7e9dbf374a9708c33887` |
| `author-tools-gates-v2/INPUTS.json` | 2,580,256 | `efb5e08aaa965dafcb78ea3f955e254f3e3d88eba2165e65c174702d0aa49f7a` |
| `author-tools-gates-v2/original16.stderr` | 2,577 | `6a4c0c6b12fb62b55dd2300048f6222db55ad147dafa3c0b8f7ed2db14e501d7` |
| `author-tools-gates-v2/repair.stdout` | 1,973 | `762f78a804c7d9aef92bee7c3139a026092e549e4d9031b1ba892b4eae0bb0fe` |
| `author-tools-gates-v2/compatibility178.stdout` | 346 | `1213a6b89de8ae48a9c1779be11353564fba51e7ea11bccfc3a16b5f90b137fc` |
| `ci-source-controls-v1/RESULT.json` | 5,832 | `90e3082967fbad271d53a74d534a7c3e78b49bdcf264a95716f9034f1b08ccb0` |
| `ci-source-controls-v1/tuples.stderr` | 31 | `d688f9a26034334bbb320e5b18cc7c3447a485aa7411b7cc2c24972974aa9fe2` |
| `author-tools-gates-v2/PREVIOUS_UNKNOWN_FENCE.json` | 1,034 | `374f3acf3a9ee23ccaf9c0825ae15e8057d9ee02ca38ca3280e9be46de060b7a` |
| `author-tools-gates-v2/PREVIOUS_UNKNOWN_FENCE.valid.json` | 1,033 | `9a01f704237ecfdb14858d1f83ddf38587beb4b2848eb7b5e602f7d6776d2f5f` |
| `source-checkpoint-v1.json` | 3,088 | `d16d2d59732a1eb9087b05438b48e967acf8895d6d270b79db6d2a8ffdb38511` |

两个大 INPUTS 回执的完整文件 SHA-256 已通过独立文件元数据读取核对；执行前后来源一致性是原门禁回执中的记录，本次没有重新捕获或执行整仓源码。

`source-checkpoint-v1.json` 随后记录了同树的私有本地双父 commit `8562368e9324da9d11b3694db715662a67b7b8a5`，并明确声明资格绑定先前的工作树，而非这个新 commit。该记录也保留了当时尚未远端发布及 native delivery 仍待远端精确身份的状态。本摘要沿用这一边界，最终 F 的正式证明任务另行按确切身份执行。
