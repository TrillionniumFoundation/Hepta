# 用真实 Runtime MCP 复核 M3 程序修订

这是独立附加实验。它为同一个 u8 修订任务创建新的 MCP 会话、Worker 状态、请求标识、上下文和收据。此前 Python Worker 的原机记录仅用于确定输入与目标对象。该记录不能充当 MCP 通过证明。两端仓库、原资格测试、默认配置和既有记录无需修改。

## 前提和调用

使用原机上完整、干净的 Hepta `0ef53ce37e3faf910b85c13d7d74c731cc16f481`、Runtime `69204b81f1cbf0a3cb40ec60a556a1cf44401a2c`，以及由管理员确认来源和摘要的 Runtime 可执行文件与 M3 Direct 安装清单。需要安装了 jsonschema 的 Python、原有用户级 systemd 总线，具备原仓私有本机 SSH 测试环境的非 root 账户。只允许 `private-local-ssh-v1`。使用规范绝对路径，输出必须是私有工作根下新目录，位于源检出、安装包、旧归档之外。工作根不允许其他用户写入。请勿注入后端和传输选择器。

```sh
python3 -I -B m3_mcp.py \
  --hepta "$CHECKOUT" --runtime-source "$RUNTIME_SOURCE" \
  --runtime "$RUNTIME" --expected-runtime-sha256 "$BINARY_PIN" \
  --manifest "$MANIFEST" --expected-manifest-sha256 "$MANIFEST_PIN" \
  --policy "$M3_POLICY" --worker-summary "$WORKER_SUMMARY" \
  --expected-worker-summary-sha256 "$WORKER_SUMMARY_PIN" \
  --environment-profile private-local-ssh-v1 --allow-private-local-sshd \
  --private-local-root "$WORK_ROOT" --output "$FRESH"
```

`M3_POLICY` 是冻结的 `plan-admission/m3.py`，其 SHA-256 为 `cf80fde53a8b7fcee670951ba98957b81315da8684bafa720c7eebd545c1b0f9`。本次离线测试使用的原机 `plan-evidence/m3/summary.json` 摘要为 `839d068fac0ffe90e1352237bb600bdda321fd09cc2ea2df1bb501bcfea71bbe`。管理员输入的生产者与运行时摘要须来自可信的安装记录。程序检查二进制摘要，未独立证明这个二进制可从源代码复现。

仅 `$FRESH/summary.json` 适合作为审阅摘要。其同级 `$FRESH.private` 是私有原始记录，含本机配置、路径、请求和进程凭据相关元数据，勿上传或分享。原始资格工具负责生成一次性回环 SSH 测试配置和清理密钥。无需提供现有访问令牌、SSH 身份或部署凭据。若发生失败，检查本地 `observation/failure.log` 和 `observation/calls.jsonl`。脚本不会重新提交未知结果的任务，原传输仅按相同身份观察未决操作。

## 判定条件

1. 校验固定源码、工具目录、安装标识、M3 边界及原资格工具的 9 个配置拒绝对照。对照本身不计作 MCP 成功。复用原仓库的私有回环 SSH、同账户同主机校验、源文件清单、45 秒安装检查、120 秒 Worker 与 180 秒 MCP 调用上限。
2. 启动固定 Runtime 二进制，完成 MCP 初始化及工具分页，核对 12 个 HIA 工具的说明和输入输出规范。控制器初始作业必须为空。
3. 经 `tools/call` 读取当前 M3 的能力和示例。沿用相同的 v8 Core 扩写任务和 SHA-256 绑定补丁。原程序是 `(x+23+233) mod 256`，修订版是 `x`，错误候选是 `x+1`。等价检查需覆盖全部 256 个输入，错误版需在输入 0 产生反例。客户端阻止错误版发码。
4. 过期补丁、未签发配置、v5 计划验证、计划发码和共享库输出需要明确的拒绝结果。前四十三个规范调用包括这些拒绝。另向已成功的发码请求加入仅管理员可选的字段，使用新请求键。MCP 必须明确报错，且前后原始作业集合完全相同。
5. 原版、修订版各经 `canonical` 路径生成一个对象，再由同一生产者进行完整对象重发一致性检查。MCP 与 Worker 参考记录需逐一匹配，包括对象 SHA-256、尺寸、输入、代码段和拒绝结果。Worker 参考值为 832 与 776 字节，代码段分别 172 与 120 字节。
6. 每次规范调用均取回原始 Worker 报告，绑定原始请求、作业、完整标准输出、空标准错误和安装身份。检查作业清单无遗漏、退出码为零、终态已确认。要求控制器正常退出，私有测试凭据清理完成。任何未知、错误、身份变化或清理异常均不宣布通过。

复用了原测试配置的进程权限以运行受管 Worker 及已安装编译器。只开放 M3 Direct 对象交付，客户端工具名单排除调用、评测、发布、回退及槽访问。脚本不加载或执行生成的对象。重发一致性不能排除编译器的共同错误。本实验不证明机器语义精化、用户代码绝对安全、部署资格或运行提速。

## 无主机操作的本地验证

```sh
sha256sum -c SHA256SUMS
python3 -I -B test_m3_mcp.py --hepta "$CHECKOUT" --runtime-source "$RUNTIME_SOURCE" \
  --policy "$M3_POLICY" --worker-evidence "$WORKER_ARCHIVE"
```

`WORKER_ARCHIVE` 是上述冻结的 Direct 原机归档目录。9 项检查通过，见 `local-controls.log`。测试读取固定 Runtime 提交的原始文件，按 Worker 的真实归档逐条核对 43 个规范调用，并要求旧上下文在新鲜度检查处被拒绝。它不启动 MCP、SSH、Worker 或目标对象。原机随后完成的 [MCP 结果](../plan-evidence/mcp-summary.json) 单独存放。规范调用与终态确认均为 43 项，另有一项越权请求在 MCP 层被拒绝。
