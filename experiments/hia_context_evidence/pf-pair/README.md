# 修订清单后的两台主机和五条传输路径

[Hepta 0785eef](https://github.com/TrillionniumFoundation/Hepta/tree/0785eef9cebb818efdf88cfb31617acaeb839466) 和 [Runtime db1cf3d](https://github.com/TrillionniumFoundation/hepta-runtime/tree/db1cf3d4cb3275e2e717a84744e1317fec32dfd9) 使用新的干净检出、重新构建和独立安装。Linux x86-64 主机 A 为 release，B 为 dev。修订前的清单问题见 [pair-gate](../pair-gate)。本次在主机 B 另回放同一套 52 条源码命令，全部退出 0，记录 1905 次测试执行，包含重复测试。

| 开发配置 | 每台 Worker 检查 | 每台 MCP 调用 | 每台 MCP 检查 | 每台代际 CLI 拒绝 | A 秒 | B 秒 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| M0 | 15 | 106 | 19 | 0 | 238.83 | 204.80 |
| M0 Core | 17 | 109 | 23 | 0 | 484.02 | 420.60 |
| M3 | 16 | 106 | 21 | 9 | 296.70 | 258.91 |
| M3 Core | 18 | 109 | 26 | 11 | 395.38 | 355.11 |
| M3 JSON/Core | 19 | 155 | 30 | 13 | 538.18 | 481.89 |

五路同时运行的重叠时段分别为 238.825 和 204.800 秒。每路独立实例，单进程并发恢复须另测。共 526 次工作进程请求、1170 次 MCP 调用、238 项 MCP 检查和 66 项代际 CLI 拒绝。两类对象在十条路径中都保持精确摘要。生成的用户对象没有被请求执行。每台主机的三项受控中断均按预期停止，随后正常安装另获清单。

首轮提取器在报告文件出现时读取，看到尚处于 STARTED 的结果，拒绝汇总。第二轮只等待原进程结束，没有重新发起任务或替换样本。复核脚本绑定原报告摘要与起止时刻，要求所有检查通过、任务完成、清理无错误。结果是开发环境对象工作流的证据，未改变生产服务。

## 复核

在本目录执行 `python3 -I -B check.py`。公开记录只含摘要。原始安装、私有回环传输路径和实际工作目录不随包分发。source.py 使用相邻 source-regression 的已核命令清单，只替换 Hepta 版本。

在自有 Linux x86-64 开发环境准备独占空目录 ROOT，权限 0700。分别把两个固定提交检出为 Hepta 和 hepta-runtime。以下示例适用于具备已授权本机测试 SSH 环境的主机。两个安装命令分别只执行一次，运行前确认目录未被复用。CLANG 为本地可用的 Clang 路径。

```sh
set -eu
python3.14 -I -B "$ROOT/hepta-runtime/scripts/check_hia_source_pair.py" --capacity-v97-m3 \
  --hepta-root "$ROOT/Hepta" --observe-default-worker > "$ROOT/source-pair.log"
(cd "$ROOT/hepta-runtime" && CARGO_TARGET_DIR="$ROOT/target-release" cargo build --locked --release --bins --examples)
python3.14 -I -B replay_installations.py "$ROOT" generation
python3.14 -I -B replay_installations.py "$ROOT" module
python3.14 -I -B source.py --checkout "$ROOT/Hepta" --clang "$CLANG" --output "$ROOT/source-suite"
PIN=$(sha256sum "$ROOT/target-release/release/hepta-runtime" | cut -d' ' -f1)
python3.14 -I -B transport.py --cohort all --private-local-root "$ROOT" --build release \
  --binary-sha256 "$PIN" --allow-private-local-sshd
python3.14 -I -B extract_module.py "$ROOT" --build release --transport "$ROOT/transport-m0-0" "$ROOT/transport-m0-1"
python3.14 -I -B extract.py "$ROOT" --build release --transport "$ROOT/transport-m3-0" "$ROOT/transport-m3-1" "$ROOT/transport-m3-2"
```
