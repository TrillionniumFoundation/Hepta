# v97 源配对、冷启动和五路并发复验

[Hepta 0785eef](https://github.com/TrillionniumFoundation/Hepta/tree/0785eef9cebb818efdf88cfb31617acaeb839466) 配 [hepta-runtime d4c9c74](https://github.com/TrillionniumFoundation/hepta-runtime/tree/d4c9c74533e8840648ea3178148823e082662ea6)。两台 Linux x86-64 开发主机分别在独立目录构建，核对真实默认 Worker 和源配对。每台同时运行五个独立本地传输实例，覆盖 M0 直接对象和 Core，M3 直接对象、Core 和 JSON/Core。没有启动或替换生产服务。主机名、作业号、私有目录和原始传输日志不公开。

| 路径 | 每台 Worker 探针 | 每台 MCP 调用 | 每台 MCP 检查 | 代际拒绝 | A release 秒 | B dev 秒 |
|---|---:|---:|---:|---:|---:|---:|
| M0 | 15 | 106 | 19 | 0 | 233.785 | 241.460 |
| M0 Core | 17 | 109 | 23 | 0 | 465.553 | 452.576 |
| M3 | 16 | 106 | 21 | 9 | 300.090 | 306.009 |
| M3 Core | 18 | 109 | 26 | 11 | 393.275 | 399.234 |
| M3 JSON/Core | 19 | 155 | 30 | 13 | 533.436 | 524.739 |

A 和 B 五个驱动的共同在途区间各为 234.111 和 241.797 秒。这只能证明这些进程的观测区间重叠。共 526 条工作进程请求、1,170 次 MCP 调用、238 项 MCP 检查和 66 项代际 CLI 拒绝。共十份不同的清单和报告，均未要求执行生成的用户对象。

冷自举记录内计时各为 105.156 与 71.711 秒，各有 11 项检查。前三代相等。改动源码后第二、三代相等，且与未改动的第三代不同。M0 有 38 次原生调用，每轮 M3 在 19 个阶段完成 175 次原生调用。每个 M3 入口都经历一次受控中断，确认未发布清单，再用不同目录完成正常安装。完整编译器 Core 有 126 个函数、1,520 个块、8,057 条操作。两组 x86-64 对象大小为 7,496 和 629,272 字节，十路摘要一致。

[Cargo 回归](cargo) 使用同一提交。B 首次离线构建全部示例时本地缓存缺少 linux-raw-sys 0.12.1。实际 MCP 使用独立的 --bins 构建。随后按 Cargo.lock 校验缺件并在另一个目标目录完成 --bins --examples，所得文件摘要不同，没有替代测试中的运行文件。此处没有将前一版的 52 条 Hepta 源码回归或后续十二工具的独立验收计入本轮。

## 复核

本目录运行 python3 -I -S -B check.py，核对六份记录、源码与对象摘要、安装及中断结果、传输选择和重叠。该命令只复核已发布记录。复跑范例使用 release。dev 构建改用 target/debug 路径及 --build dev，并省略 --release。各次构建的运行文件摘要应从各自独立构建取得。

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
