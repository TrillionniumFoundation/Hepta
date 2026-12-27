# 与修订后 Hepta 配对的 Runtime 回归

本次运行只覆盖 [hepta-runtime db1cf3d](https://github.com/TrillionniumFoundation/hepta-runtime/tree/db1cf3d4cb3275e2e717a84744e1317fec32dfd9)，其 [Hepta 版本为 0785eef](../pf-pair)。不将成绩外推到后续 Python MCP 工具、其他开发分支或已部署服务。

Linux x86-64 的独立工作区，Rust 1.95.0，cargo-nextest 0.9.137。启动和结束检查 Git 提交和工作树。两种模式均先运行 check、Clippy，再顺序执行 nextest，无重试。全功能 3,016 通过、46 跳过。无默认功能 2,971 通过、34 跳过。两组覆盖有交集。不能相加为独立用例数。

[observed.json](observed.json) 保留每条命令的退出码、总耗时、原日志大小和 SHA-256。nextest 单独记录测试执行时间、结果汇总和逐条通过、失败计数。编译等时间包含在总耗时中。原始日志含主机路径，未发布。以下命令先核对回执与干净检出，后续才是实际复跑；本地需预先准备好 Rust、nextest、依赖缓存和临时空间。

~~~bash
set -euo pipefail
python3 -I -S -B check.py "$RUNTIME"
cd "$RUNTIME"
export RUSTUP_TOOLCHAIN=1.95.0 CARGO_NET_OFFLINE=true CARGO_BUILD_JOBS=2
export CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=0 CARGO_PROFILE_TEST_DEBUG=0
export LANG=C.UTF-8 LC_ALL=C.UTF-8 TZ=UTC CARGO_TERM_COLOR=never
export RUSTUP_HOME="${RUSTUP_HOME:-$HOME/.rustup}" CARGO_HOME="${CARGO_HOME:-$HOME/.cargo}"
export PATH="$CARGO_HOME/bin:$PATH"
tmp=$(mktemp -d)
mkdir "$tmp/test-home"
export HOME="$tmp/test-home" TMPDIR="$tmp" CARGO_TARGET_DIR="$tmp/target-qa"
cargo nextest --version
for mode in --all-features --no-default-features
do
  cargo check --locked --offline --all-targets "$mode"
  cargo clippy --locked --offline --all-targets "$mode" -- -D warnings
  cargo nextest run --offline --locked --all-targets "$mode" --test-threads 1 --retries 0 --no-fail-fast
done
~~~
