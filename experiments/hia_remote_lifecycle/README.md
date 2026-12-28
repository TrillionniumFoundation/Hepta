# Rust MCP 经 OpenSSH 到 HIA Worker 的实机验收

固定 [Hepta 8476a26](https://github.com/TrillionniumFoundation/Hepta/tree/8476a26e6890ff57d5525af0154adc89d94c57b6) 和 [Runtime e8a14ab](https://github.com/TrillionniumFoundation/hepta-runtime/tree/e8a14ab4177824005ae380c371920adf2b4c7f27)。测试在一台独立的 Linux x86-64 主机上进行。真实 Rust stdio MCP 进程通过 OpenSSH 回环连接到相同用户的 Worker。实际使用临时 SSH 服务和独立客户端配置，端口只在本机可用。每次都检查原文件身份、原有用户资源管理服务、进程状态、私有服务终止和临时认证文件回收。没有修改现有 SSH 配置。该测试没有测量跨设备网络、手机执行或资源限制在极端负载下的有效性。

| 独立运行 | 通过项 | HIA 工具响应 | stdio 会话 | 用时 | 结果 |
| --- | ---: | ---: | ---: | ---: | --- |
| [Core JSON 与 v2](assembly-v2.json) | 14 | 81 | 4 | 128.014 秒 | Core JSON 39 次，v2 42 次，后者覆盖 12 种工具 |
| [自举产物与原生槽位](selfhost-slot.json) | 42 | 350 | 11 | 468.758 秒 | 实际安装冷 B3，验证目标文件、共享库、标量叶函数、执行、采用、回滚和状态 |
| [ARM64 目标对象与证明](arm64-objects.json) | 88 | 609 | 20 | 856.579 秒 | Android 与 macOS 目标，原始对象、安装版证明、原生 Core 和 JSON 组合，目标端执行次数为零 |

每行包含自己的基础场景，检查项有重合。响应总数按请求日志中的 response 事件统计，包含预期的拒绝结果，不含独立的进程管理调用。每个完整的计算场景都在 256 个输入上对比原实现、候选的 VM 与原生执行，逐项核对 `(x+7) mod 256`。256 个点完整覆盖该函数的 u8 域。

## 采用与证明分别验证

- 基础场景故意加入 128 次冗余加法。去除冗余后，真实共享库从 17,816 字节减至 13,720 字节。目标是文件大小。评估本身不写入槽位，随后显式采用。旧代号再提交得到 `E_HIA_GENERATION_STALE`。回滚后代号恢复为 0，epoch 从 1 推进至 2。
- 回滚前取得的租约仍指向原产物，新租约看到基线，已释放的租约返回 `E_HIA_LEASE`。重启后保留原操作与响应。故意选择错误的组件摘要时，三次观测保持相同的 UNKNOWN 操作，原任务经核实退出码为 2。
- 纯对象场景由安装的 B3 产生 776 字节对象，和公开 CLI 逐字节相同。独立消费者在 256 个 u8 输入上实测恒等函数。共享库和标量叶函数在仅交付配置下拒绝评估及采用。显式选择执行配置才继续。两种配置均为 13,168 字节对 13,168 字节，测量结果为 unchanged。允许等值采用的测试策略单独演练状态变化，没有获得加速证据。
- [核对器](check.py)在原主机重新读取报告、日志、运行配置、发布字节与清理结果。它核对模式对应的检查集合、原始请求及 Worker 响应、身份、返回值、代号、租约和重启。汇总只保留允许公开的字段和文件摘要。它不能从公开的汇总反推原始报告，也不具有生产发布权限。完整 Worker 仍使用宿主 Python 处理 JSON 与日志。

- ARM64 场景分别覆盖 411 和 752 字节的目标对象，共 8 对，包含相同对象在不同交付路径中的重复。核验原主机的 1,710 行日志及 20 个 stdio 会话。带证明模式和仅 Core 准入模式分开，后者必须拒绝机器精化主张。测试的生产端是 Linux x86-64，不能将同架构上其他程序的真机结果算到这 16 件对象上。
- 一次早期测试因临时存储空间不足，SSH 客户配置复核失败，未计为通过。回收本次构建产生的临时缓存后，在独立目录从头重跑。该次失败和后续成功使用不同的原始记录。

## 重现条件

在个人可控的 Linux x86-64 测试环境使用普通用户，已有可用的 user systemd、OpenSSH 客户端和 sshd。原运行使用 Rust 1.95.0、Python 3.14.4、Z3 4.15.4、jsonschema 4.26.0。Runtime 在其固定检出中用 `CARGO_PROFILE_DEV_DEBUG=0 CARGO_INCREMENTAL=0 cargo build --locked --all-features --bin hepta-runtime` 构建。设置下列绝对路径变量。

- `H` 和 `R` 是两个干净检出，`BIN` 为实际 Runtime，`PY` 为有依赖的 Python。
- `COLD` 是在 H 上重新执行 [冷资格](../hia_pair_select8/COLD_NATIVE.md) 得到的原始 JSON，保留相邻目录。原始记录与源码树绑定。
- `AUDIT` 是本目录绝对路径，位于受测检出外。原始证据和日志留在用户私有目录。

第一次试运行把认证文件放在共享临时目录下，OpenSSH 拒绝父目录权限。第二次通过同机和资源检查，随后浅克隆缺少历史审核器。固定源码需要原始历史对象。两次未通过都没有计入表内。下列命令先核对所需对象，保持系统目录权限和原有校验不变。

```bash
set -eu
umask 077
hs=8476a26e6890ff57d5525af0154adc89d94c57b6
rs=e8a14ab4177824005ae380c371920adf2b4c7f27
review=02c390876d4681ddfb90bb9dd6269bbf4e6f6419
test "$(git -C "$R" rev-parse "$review:deploy/mcp_tool_contract.py")" = 148f2f4eb5407d215c474ad9dbc1c851ecd5700f
private=$(mktemp -d "$HOME/.hia-run.XXXXXXXX")
run_profile() {
    label=$1
    shift
    "$PY" -I -B "$R/tests/hia_native_helper_mcp_integration.py" \
        --runtime "$BIN" --runtime-source "$R" --hepta "$H" \
        --expected-runtime-source "$rs" --expected-hepta-source "$hs" \
        --environment-profile private-local-ssh-v1 --allow-private-local-sshd \
        --private-local-root "$private" --cold-report "$COLD" \
        --output "$private/$label" "$@"
    "$PY" -I -B "$AUDIT/check.py" "$private/$label"
}
run_profile assembly-v2 --assembly-v2
run_profile selfhost-slot --native-slot-status --selfhost-object-producer \
    --selfhost-scalar-shared-producer --selfhost-scalar-shared-execution \
    --selfhost-scalar-leaf-execution
run_profile arm64-objects --hosted-arm64-objects --hosted-arm64-object-proofs \
    --hosted-arm64-native-owners --hosted-arm64-native-core-owners \
    --hosted-arm64-native-json-core-owners
```

复跑会产生新的进程、文件身份、计时和摘要。每轮必须重新检查完整原始输入。仅仅重读这三份 JSON 汇总不算复跑。

## 后续独立消费

- [真实交付的 ARM64 对象](target_identity/README.md)按平台各有一个不同对象。独立消费者校验原件、链接、复核并在 Android ARM64 和 Apple Silicon 分别完成两轮调用。原始生产记录的零次目标调用保持不变。
- [源码生产和静态链接](complete_pipeline/README.md)用 93bea8c 重新执行两个独立场景。六个作业的输出、原始调用和重启身份逐一核对。循环与函数调用的三个结果均与 Core VM 相同。
- [Pair8 客户端构建](pair8/README.md)用 93bea8c 与 Runtime 307a80f 核验真实的 Core 交付。私有 SSH 结束后才在客户端构建和复核对象及共享库。普通 Worker 没有自动获得专用发射权限。
