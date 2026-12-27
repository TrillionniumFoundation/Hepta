# v97 原任务终态离线复核

`review.py` 是单文件只读工具。适用范围为 Linux、同一用户、systemd、operator 模式下 v97 Direct 与 Native Core 两项开发配置的原始 HOLD 记录。仅处理 `hia_read` 和资格脚本中请求未签发 backend 的 `hia_describe`。检验对象是已留存证据，不能恢复 SSH 通道、重获执行权限、发布新任务或确认整个 MCP 流程通过。

复核工具 SHA-256 为 `c74a384b72db7291f7d21757710cce298872233d97177f661a4aac6ac2fec13e`。无需安装 Hepta、Runtime 或第三方库。本地测试用 Python 3.14.10。原任务材料始终留在受信任的本地私有目录，以下测试只创建临时合成样本。

## 使用

以原文件属主身份，在保有原始输出目录及其同级 `名称.private` 的本地副本上运行。路径使用绝对路径，避免符号链接及 `..` 组件。阅读的是报告内从 1 起算的 `calls` 数组序号。先按原配置分别指定 Direct 和 Core 的资格输出目录。

```sh
python3 -I -B review.py --output-dir "$DIRECT_OUTPUT" --call 52
python3 -I -B review.py --output-dir "$CORE_OUTPUT" --call 25
```

工具只向 stdout 输出一行 JSON。预期的超时证据会返回退出码 3，使用 `set -e` 的控制脚本应显式记录退出码。已另有可信 stdout 摘要时，可加 `--expected-stdout-sha256`。不要把 exit 见证摘要当作 stdout 摘要。

| 输入 | 默认相对位置 |
|---|---|
| 应用调用、观察错误及操作身份 | `名称/report.json` |
| 固定操作员配置及安装身份 | `名称/runtime-config.json` |
| 原始 Rust JobRecord | `名称.private/controller-state/jobs/<job_id>.json` |
| 原始任务、标准输入、启动与日志见证 | `名称.private/owner-state/jobs/<job_id>/` |
| 用于重算原始读页的完整 artifact | `名称.private/worker-state/artifacts/<artifact_sha256>` |

也可全部单独指定。本地搬移时保留记录文件名、任务目录名和私有目录结构。不会打开记录中声明的远端路径。身份和 artifact 文件名用有限格式校验后仅在调用者指定的本地目录内拼接。

```sh
python3 -I -B review.py --config "$CONFIG" --report "$REPORT" --call 52 \
  --controller "$RECORD" --job-dir "$JOB" --artifact-file "$ARTIFACT"
```

`--artifact-dir` 可取代 `--artifact-file`。已确认超时的进程不需要读取 artifact。输入文件须为当前用户持有的单链接普通文件。owner-state、jobs 和对应任务目录必须是 0700，JobRecord、owner 记录与 artifact 不得开放组或其他用户权限。报告与配置不得允许组或其他用户写入。工具不会尝试修正权限。

## 判读

所有结果均为 `mcp_qualification=HOLD`、`retry_authorized=false`、`live_observation=false`。保持原操作和原凭据，不得根据工具返回值重新提交。

| 退出码 | status | 含义 |
|---|---|---|
| 0 | success | 符合限定格式的原 `hia_read` 响应，已校验配对身份并从完整 artifact 重算目标页和此前连续分页 |
| 2 | unknown | 缺材料、协议范围外、无法读取、未确认 launch、输出不完整或原效果不确定 |
| 3 | timed_out | 原任务终态超时标记为真，退出码 124，见证与日志记录一致 |
| 4 | conflict | 证据矛盾、结构损坏、存在未支持的字段组合或快照发生变化 |
| 5 | failed | 其他已记录进程失败或领域响应明确拒绝 |
| 6 | cancelled | 已留存的进程取消终态 |

若缺少可验证的完整快照，保守地把进程与领域状态留为 unknown。冲突只说明这组材料无法共同支持结论，不能单凭此结果断定篡改。工具不打印路径、参数、任务编号、命令行或原始日志正文。输出有摘要及计数，仍按私有诊断资料保管。

## 核对方式及边界

- 从配置、原调用、安装身份重算 profile、Worker request、只读 idempotency key、完整 Rust RequestBinding SHA-256 及其 64 位前缀。交叉核对 JobRecord、`request.json`、`stdin.bin`、固定 argv、env、目录和 unit。Core 额外要求精确的内部 helper 摘要。
- 检查 `launch.json`、`started.json`、`owner-intent.json` 的身份和系统启动记录，验证 `exit.json` 原始字节与 `exit.witness.json` 以及 nonce 和 job ID。只接受协议 1 的完整落盘记录。检查两个日志流的 seen、stored、截断、错误、同步标记与实际字节数。超时优先依据 timed_out，单独的退出码 124 只按一般进程失败处理。
- 见证仅覆盖 exit 文件，不含 stdout 或 stderr 内容摘要。工具另算两者的 SHA-256。领域成功要求 Worker 报告与源码安装身份匹配，并按原 artifact 的完整 SHA-256、UTF-8 或 Base64、双层 JSON 转义预算和输入输出游标复算整个连续分页。等长替换日志正文的反例仍会触发冲突。
- 对实际读取的证据二次核对 inode、路径链、权限、大小、时间戳和摘要。二次读取用于发现变化，不调用工具或查询运行中的进程。此检查不提供跨文件原子快照。应在已停用的控制器和稳定的留存副本上使用。
- 这套局部检查不能证明所有材料来自可信主机，不能识别整套协调伪造，不能证明目录中没有其他同 key 记录或确认原数据库授权。它不验证 live PID、SSH、内核静止性、原子发布历史、租约、整个 JSON Schema、机器码安全性或其它调用。不会消费终态、取消工作、更新数据库、修改原报告或自动转 PASS。
- 测试版本针对 Runtime `37b0be91a5c20335a60bcbe6df870b1fb3825037` 的 `src/mcp/runtime/jobs.rs`、`src/mcp/hia_provider.rs`，Hepta `13e44015971731d0e0e2efe6ef74fc8e868eb507` 的 `hepta/hia_agent_service.py`、`hepta/hia_agent_worker.py`、`tools/hia_agent_native_qualification.py` 和 `experiments/hia_compiler_modules_v9_worker/run_mcp_qualification.py`。未推广到 M3、发布版、隔离式 JobCtl 或移动设备。

## 可重复的合成对照

```sh
python3 -I -B test_review.py
python3 -I -B test_sources.py "$HEPTA_CHECKOUT" "$RUNTIME_CHECKOUT"
```

测试需要当前脚本目录可写，用于放置自动清理的合成临时目录。实际复核只需 `review.py`。12 组正负对照覆盖身份错配、分页、未知与超时、长度不变的日志替换、双读变化、链接、重复字段及拒绝路径。见 `tests.log`。

`test_sources.py` 先核对两个来源文件的固定 SHA-256，再单独提取 Runtime 内嵌的 Python 终态判定函数及 Hepta 的 journal 和分页函数。只接入内存读取、合成 artifact、内存 cursor 表和标准 JSON 编码器。实际结果见 `source-checks.json`，共核对 21 页，包括二进制、空内容、长内容、多字节边界和转义开销。此步骤不启动 Runtime、SSH 或 Worker。
