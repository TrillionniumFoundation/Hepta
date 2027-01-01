# R39：原始消费者结果与 Runtime 生成超时

本目录保存两个不同版本组合的实际结果。Core `616daa53ec42f0e155ece0bd0d0af9f102ffdbbc` / Runtime `a787e29f70a38a722ed809cbedf1e46af55a7b19` 的 Mac 原生消费者和 Mac Rust no-default 已完成；当前 Core `69ba20ce81f3145cccdcd785db3cbc18cae9a64c` / Runtime `ea3fdce136161c85d073e58e7168d3a2d6845f00` 的生成工作流仍失败，尚不能作为通过资格检查的发布组合。

## 1. Mac 原始 868 项消费者

原始执行为 H job `1a2d2f80f46-5600-2043`。11 个程序实际执行 868 次，native 阶段 2.631791542 秒，完整外层 6.240311875 秒；原定 native 90 秒、外层 180 秒、清理 3 秒和 H 210 秒均保留。终态为 SUCCESS、exit 0、full/durable，closure 为空。这是连接的实际 Mac 消费者；历史 GitHub Mac 作业的零步骤取消记录仍保留。

根复核任务 `1a2d30db9c1-5600-2227` 只读取原件，耗时 0.0846185 秒，没有产品执行或 subprocess。复核包含：

- 原始请求、实际 caller/input、H 启动和终态、stdout footer 与最终报告的对应关系。
- 完整 ZIP 9,307,922 字节，SHA-256 `daa013cdc1fd810feab2cf0d5bd53909e6592153b9cdbe3a99b63d2b05d7790a`；全部 300 个成员、47,210,485 解压字节的 CRC、长度、SHA 和权限。
- 244 个保留文件的完整 native9 记录，以及 admission / product 的 source、Git、Python 前后快照；整数记录使用 Python 精确读取。
- 11 个 canonical Core 与构建记录、ARM64 Mach-O 对象、最终 Mach-O 函数符号和两次实际 RX 字节观测的对应关系。
- 独立整数解释器计算的 868 个 u8/u32/u64 显式 wrap 结果，与 C 输入/预期表和实际完整 x0 返回值一致；868 个 SP/x18 检查和 9,548 个 x19–x29 检查通过。

`MAC868_ROOT_COMPLETE_REVIEW.py` 是实际只读复核程序，结果和全部调用原件分别在 `MAC868_ROOT_COMPLETE_REVIEW.json`、`MAC868_ROOT_COMPLETE_CUSTODY.json`。`mac868-originals/` 保留完整归档的 13 个传输分组、索引、清单、原始结果及 native summary，可按索引的完整性条件重建原 ZIP。新工作区也已独立解压复核同一原 ZIP 并首次成功保存到 Library；私人保存凭据不进入 Git。

这些结果覆盖本组标量程序及明确观测的 ABI/字节关系。全语言、完整硬件语义、FP/SIMD、物理页独占性、Linux private mapping 等价、安装和跨重启恢复不由本次消费者结果给出。当前 Core69 仍需自己的平台资格检查。

## 2. Mac Rust no-default 原始结果

原始 H job `1a2d2c8a4b3-5600-1d44` SUCCESS、exit 0、full/durable。完整外层 2783.460346083 / 9000 秒，nextest 命令 2569.049199250 / 3600 秒；清理预算 3 秒，closure 为空。

26 个实际命令全部 exit 0，覆盖 fmt、catalog、native launch、check、严格 Clippy、nextest。原始 nextest 输出有 2,963 个不同 PASS 记录，完成计数覆盖 1–2963；原始总结为 **2963 passed (2 slow), 24 skipped**。release 阶段依原始选择跳过。没有将该结果写成零 skip 或完整 release 成功。

`MAC_RUST_NONE_ORIGINALS.json`、`MAC_RUST_NONE_ORIGINAL_START.json` 保存请求、实际启动/终态、报告和完整 nextest stderr；`MAC_RUST_NONE_ROOT_REVIEW.json` 保存根复核的范围。完整物理源码快照仍由原始 Mac 任务保管；本目录的根复核核对其完整文件 pin，不声称在本目录重新读取了所有快照正文。all-features 原始 job `1a2d2f731bc-5600-2034` 在此快照时仍执行中。

## 3. Runtime ea3：旧控制失败已修复，新生成门仍超时

Runtime `ea3fdce1` 仅修改两个叶子：factory 的 SEED_PARENT 固定到实际上一提交 e414；控制文件将两个历史兼容测试绑定到原始完整历史 factory，同时增加四个当前完整 preimage / AST / 逆变换 / 拒绝控制。原有七个控制逐字节不变，原有两个控制只增加明确历史绑定；生产 factory 的 26 个函数和三组预算没有改变。

独立 metadata 任务 `1a2d2fea00a-5600-20d9` 在 8.400860706 / 180 秒内完成：先保留旧 9 项的真实 7 pass + 1 error + 1 failure，再验证候选 13 项全部通过。该任务使用明确记录的部分 Git 元数据 fixture，其范围见 `RUNTIME_SEED_TEST_REPAIR_*.json`；完整 155 个原件归档保留在 `RUNTIME_SEED_REPAIR_ARCHIVE_COMPLETE.json`。

随后实际推送触发 [生成 run 53197936073](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/53197936073)，job `164738179621`。真实 checkout、13 项环境控制及 ancestry 阶段通过，但生成阶段的第三个 owner 达到原始 180 秒总预算：

| 原始步骤 | 时间（秒） | 结果 |
| --- | ---: | --- |
| historical source preparation | 0.164102 | 成功 |
| current registration：20 项 | 14.843212 | 全部通过 |
| reviewed source refusal：18 项，含原始历史 16 项回放 | 126.711883 | 全部通过 |
| ARM qualification：目标 105 项 | 38.133903 | 47 项已开始、46 项完成；总预算终止 |
| ARM exporter：目标 117 项 | — | 未启动 |

ARM qualification 实际启动时剩余 **38.127677190999975 秒**。这不能写成该测试模块独占 180 秒后失败。前三个 owner 分别运行 27.414818、27.217173 和 180.054687 秒；前两个成功，第三个 `FORMAL_STEP_TIMEOUT`、returncode -9。三组均完成原始清理、leader reap、ECHILD，进程组无残留。全流程 246.548531 / 570 秒。

根直接读取 GitHub 原 job 的完整 2,055,564 字节日志，并从 BEGIN/CHUNK/END 独立还原 104 个原件及终端清单，全部 1,336,226 原始字节与保存 packet 的 SHA 一致。三个 owner 的请求、脚本、实际命令、stdout/stderr pin 和自然测试 ID 已再次核对。详见 `RUNTIME_EA3_ORIGINAL_JOB.log`、`RUNTIME_EA3_ORIGINAL_GENERATION_FAILURE.json`、`RUNTIME_EA3_ORIGINAL_COSTS.json`、`RUNTIME_EA3_ROOT_FAILURE_REVIEW.json`。

该次工作流的八个后续消费者全部 skipped，final tuple 为空。原失败保持失败；调度修复需要新提交上的完整原始生成和消费者检查。此快照未重跑旧 job，也未扩大预算或修改成功标准。

## 4. 当前版本与后续资格

Core69 的原始 Core CI [53191469466](https://github.com/TrillionniumFoundation/Hepta/actions/runs/53191469466) 在此快照时仍继续 source/native；该 head 的六组 formal、MCP、cross-host 以及三个 Linux platform job 已成功。Core69 的 GitHub Mac job 为零步骤取消；连接的 Mac 普通 Git 源已另行准备，实际 hosted 平台资格需按该 head 的原工作流继续完成。

当前阻塞是第三 owner 的 source-controls 调度、Core69 剩余原始 CI/实际 Mac 平台资格、Mac Rust all-features，以及之后固定新 Core/Runtime 子提交的整套生成、发布和实际消费者。安装、服务激活、跨重启恢复、完整 native Worker、超出既有模型的通用语义与性能总成本仍需各自的实际资格结果。

此目录仅追加证据。此前 R38 原件和失败结果不改写；产品分支与 main 的状态均不由本证据提交修改。
