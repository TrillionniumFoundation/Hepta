# v97 与 196 字事务同一检出的开发复验

本轮冻结 [Hepta 0785eef](https://github.com/TrillionniumFoundation/Hepta/tree/0785eef9cebb818efdf88cfb31617acaeb839466) 和 [Runtime 4e06bbf](https://github.com/TrillionniumFoundation/hepta-runtime/tree/4e06bbf87b0c0e60774dc7000ac718d7de921458)。后者纳入 [97364c0](https://github.com/TrillionniumFoundation/hepta-runtime/tree/97364c097d9169887d2c858842567942c050fe9a) 的 WSP 目录及开发分支的 12 工具实验。仓库中集成的可选 stdio 工具与普通 Rust 服务是不同的入口。以下计数只属于 v97 开发配置。

两台独立 Linux x86-64 主机在各自的新工作目录内重建 Runtime 和示例。A 使用 release，B 使用 dev。两者都核对工作树、源码配对、真实默认 Worker 观察和各自构建的实际二进制。B 在单独的 Cargo 目录按锁文件复核离线依赖。没有改变生产服务。原报告含主机信息，只发布摘要和必要观测。

| 路径 | 每台 Worker 探针 | 每台 MCP 调用 | 每台检查 | 每台拒绝 | A 秒 | B 秒 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| M0 | 15 | 106 | 19 | 0 | 265.287 | 239.671 |
| M0 Core | 17 | 109 | 23 | 0 | 560.602 | 451.692 |
| M3 | 16 | 106 | 21 | 9 | 340.819 | 305.613 |
| M3 Core | 18 | 109 | 26 | 11 | 463.317 | 386.705 |
| M3 JSON/Core | 19 | 155 | 30 | 13 | 620.414 | 519.829 |

A 与 B 的冷报告时长分别为 78.853 和 69.295 秒。各 11 项自举检查，未改动的三代相等，改动后的第二和第三代相等且不同于未改动的第三代。每台 M0 共 38 次原生调用，M3 经过 19 个阶段、175 次原生调用。三类 M3 安装都先检查中断时未发布清单，随后独立完成安装。

合计 526 次工作进程请求、1,170 次 MCP 调用、238 项 MCP 检查和 66 项代际 CLI 拒绝。十路两类对象均为相同的 7,496 和 629,272 字节及相同摘要。完整编译器是 126 函数、1,520 个基本块、8,057 条操作。没有要求执行生成的用户对象。五路驱动共同在途区间分别为 265.653 和 240.025 秒。每路单独实例，无法由此推断共享进程内的并发、冷恢复或生产可用性。

运行 `python3 -I -S -B check.py` 仅复核六份摘要。它会检查配对、冷启动、M0/M3 身份、干预、中断、对象、任务终态及五路观测区间。下面是从头复跑的独立环境示例，默认使用 release。dev 模式使用 target/debug 并将 --build 改为 dev。

在自有 Linux x86-64 开发环境准备独占空目录 ROOT，权限 0700。分别把两个固定提交检出为 Hepta 和 hepta-runtime。以下示例适用于具备已授权本机测试 SSH 环境的主机。两个安装命令分别只执行一次，运行前确认目录未被复用。

```sh
set -eu
python3.14 -I -B "$ROOT/hepta-runtime/scripts/check_hia_source_pair.py" --capacity-v97-m3 \
  --hepta-root "$ROOT/Hepta" --observe-default-worker > "$ROOT/source-pair.log"
(cd "$ROOT/hepta-runtime" && CARGO_TARGET_DIR="$ROOT/target-release" cargo build --locked --release --bins --examples)
python3.14 -I -B replay_installations.py "$ROOT" generation
python3.14 -I -B replay_installations.py "$ROOT" module

PIN=$(sha256sum "$ROOT/target-release/release/hepta-runtime" | cut -d' ' -f1)
python3.14 -I -B transport.py --cohort all --private-local-root "$ROOT" --build release \
  --binary-sha256 "$PIN" --allow-private-local-sshd
python3.14 -I -B extract_module.py "$ROOT" --build release --transport "$ROOT/transport-m0-0" "$ROOT/transport-m0-1"
python3.14 -I -B extract.py "$ROOT" --build release --transport "$ROOT/transport-m3-0" "$ROOT/transport-m3-1" "$ROOT/transport-m3-2"
```
