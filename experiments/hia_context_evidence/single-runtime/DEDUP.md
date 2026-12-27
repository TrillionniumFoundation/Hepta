# 同一页的并发请求及原作业复用

该试验以 Hepta `9628db1b819d5b7c1d2ea5fdb2836c347795802a` 和 hepta-runtime `4334fd2a23041b5e565cfdca1a8bd82b140b857b` 为准。沿用既有 Direct M3、私有回环 SSH、同一进程内四槽及固定源配对。准备阶段仍用正式发现流程取得完整 manifest。测量阶段唯一的 HIA 工具是 `hia_read`，所有请求均传同一个 manifest 引用、同一个 catalog SHA-256、同一个 `max_bytes=573`，无游标、无新键。外围仅有必要的清单和终态查询，不执行生成的目标代码。

## 正式契约

依据 4334fd2 中的 `docs/HIA_AGENT_NATIVE_MCP.md` 第 928–957 行、`src/mcp/hia_provider.rs` 的 `prepare_request`、`execute_legacy`、`observe_prepared_with_contract` 以及 `src/mcp/runtime/jobs.rs` 的 `observe_request` 和启动锁内查重。该配置直接指定已安装的 Worker，没有启用 release manifest 分支。

| 阶段 | Runtime 契约 | 本试验的观测 |
|---|---|---|
| 客户端读到任何 accepted 之前 | 未显式给键的只读请求由完整工具名、参数、profile 和 catalog 算出稳定请求摘要。先查原作业。并发首调都未查到时，启动路径仍须在锁内重新核对绑定，禁止替换已登记或结果未明的原作业 | 先连续写入 16 个不同 JSON-RPC ID 的完全相同调用，再读首条响应。允许响应乱序，允许部分调用已经返回 completed |
| 已收到 accepted | 同工具及原参观察同一作业。重复返回 accepted 时，协议版本、host、job_id、request_sha256 均须保持一致。已完成时可直接返回终态。未知结果应保留原操作，不能当作未执行 | 在第一条 accepted 后立即加一条同参观察。17 条响应全部读完后，仅终止测试用 MCP 子进程，要求退出码 −9。在同机重启后观察原请求直至完成 |
| 已正常完成 | 完成依赖原作业持久终态、完整输出和受约束的 Worker 报告。相同请求仍复核原作业，不能发起新作业。域内终态 ID 未承诺等于传输请求 ID | 首次在重启后确认 completed，随后再单独读一次，要求也直接完成。所有终态须与原报告完整一致，内容、制品和下一游标分别核对。进程正常退出码为 0 |

工具可能首次就完成。若最初 16 个全部直接完成，则无法设置 accepted 后探针，本驱动将该样本留在 HOLD。已受理不保证此刻仍在执行。有初期 completed 时，`observed_terminal_before_restart=true`。即使其为 false，也没有证明终止时任务仍在运行。

## 计数与判定

`duplicate_count.py` 独立读取停止后的试验目录，不运行驱动。它先核对通用读取库 `count.py` 的固定摘要，再复用其 JSON、任务身份、报告和持久终态检查。它按事件次序、阶段内协议 ID、完整工具参数、manifest 摘要、页内容与游标重建同一请求的所有观测，核对准备阶段的全部作业以及唯一新增的读取作业。

- `width=16` 是首批请求数。第一条 accepted 后增加一次探针，因此同一时刻最多仍有 16 个未读回包。每个批内请求都已有独立回复。
- `total_identical_calls = 16 + 1 + resume_calls + 1`。至少 19 次请求。最后一项是已确认终态后的探针。旧 `extract.py` 的 sent 统计最初 16 个写入意图，statuses 包含后续观测与探针。
- `accepted_events + completed_events = total_identical_calls`。允许多个重复受理、重复终态，`distinct_accepted_handles`、`distinct_terminal_responses`、`matching_owner_inputs` 和 `verified_work_chains` 则均须为 1。重启观察窗口新增任务数须为 0。已启动时的完整任务集合、重启前后清单、控制器和任务端目录要按身份匹配。
- 非成功终态、未知、不同句柄、不同终态、不同参数、附加作业、证据不足等均不能判为试验成功。核对失败为 `INSUFFICIENT` 并退出 2。控制器记录与任务清单能支持本样本中发现一个持久作业的结论，无法排除历史中已删除的记录或其他主机上的外部效果。

批宽描述管道写入方式。服务器可能在第 16 帧写入之前已经完成首项准入。本样本没有记录锁竞争、每个远端子进程的生命周期全轨迹或 CPU 并发。不能据此推断所有首次调用发生在同一个未绑定时间窗口，也不能推广为跨控制器、变更 profile、有副作用工具或崩溃任意时刻的恰好一次执行保证。

## 离线重放

`BASE` 指向已冻结的 single-runtime 目录，其中需有原 `count.py` 和 `controls.py`。后者只用于本地合成控制。两个正控分别覆盖全部初始受理与初始混合终态，另含 3 项驱动拒绝和 15 项计数器拒绝。未连接私有主机。

```sh
sha256sum -c SHA256SUMS
python3 -I -S -B controls_duplicate.py "$BASE" | cmp controls_duplicate.json -
python3 -I -S -B duplicate_count.py "$TRIAL" --readback "$BASE/count.py"
```

`TRIAL` 对应已停止的私有 `single-13` 或其他独立同配置试验目录。原始协议、日志和路径仅在原机保留。也可由已校验的两个文件提供单次 stdin 数据。

```sh
cat duplicate_count.py "$BASE/count.py" | python3 -I -S -B -c \
  "import sys; exec(compile(sys.stdin.buffer.read(9821),'<counter>','exec'))" \
  "$TRIAL" --readback -
```

## 已授权的原机试验

仅已配置原始 Direct M3 且满足同一私有回环夹具条件的运维环境可运行以下命令。选择未使用的全新编号，已有目录会被拒绝。镜像、目录、摘要和编译类型仍由原运维流程提供，使用安装了原合规试验依赖的 Python。驱动参数与原 abrupt 试验相同。

```sh
python3 -I -B duplicate.py --allow-private-local-sshd \
  --runtime-root "$RUNTIME_ROOT" --private-local-root "$PRIVATE_ROOT" \
  --trial 13 --build "$BUILD" --binary-sha256 "$BINARY_SHA256" \
  --original-report-sha256 "$ORIGINAL_REPORT_SHA256"
```

## 两份第 13 次试验收据

对 `dedup-a.json` 和 `dedup-b.json` 的脱敏收据进行了离线交叉检查。两边均为 PASS，原机计数器均返回 CONSISTENT。每边 20 次同参读取包括首批 16 次、受理后 1 次、重启后观察 2 次、确认完成后再读 1 次。共记录 18 条 accepted、2 条 completed，所有 accepted 指向同一句柄，两个终态完全相同。每边核对了 2 个准备作业和 1 个读取作业，恢复窗口新增 0 个作业。两边分别在各自的私有环境内复用作业，没有共用跨机状态。

两份 summary 的 SHA-256 可从公开的排序缩进 JSON 加末尾换行重建。计数器给出的 journal 摘要与提取值一致。完整任务记录和协议的独立核对由原机操作者运行，公开摘要只能进行关联比对。
