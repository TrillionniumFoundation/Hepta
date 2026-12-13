# 837f4285：随后取得的匹配 fresh cold

本补充绑定源码提交 `837f428583b8c2c781385220b2e18531b9cfc2ed`、tree `a776963e320ae41b522c78125d241a101bed17a2`。此前 `585b1a1fdc84ffeeec31ded1f7eb2734e1350ccd` 的报告保持原样；当时尚未运行 cold 的历史状态没有改写。

唯一新业务作业 `1a26ea89dc0-10ced-12bcf` 已 succeeded/0。原命令为 `python -B tools/replay_hia_selfhost_cold.py --output <new report>`，工具内部仍为 180 秒资格加 3 秒清理。外层 11/11、内部 5049/5049 均通过，wall 为 80.59463864099234 秒。原 33/8/12 双宿主 CLI 与 adapter 资格没有重跑。

全部 3231 tracked files 前后相同且 Git clean。source map SHA256 仍为 `d2be0b3bc27498e190f2c9faebb822e429842440ed1e93e92fa1ba56dc1ecad6`，完整 map 已在上一级 `SOURCE_SHA256.json`。本次独立源导出包含 1034 项，即原 source authority 的 1033 项加当前 contract 本身。

B1/B2/B3 映像 SHA256 均为 `9f5b9d548974b60156912bc56a9660a62a87b8021f8be3db305ad99d0c0e9c3e`。完成后独立读取实际 B3 文件，673413 bytes，完整哈希与原报告一致。修改源的 M1/M2/M3 原观察也保留在报告中。

## 证据与口径

- `PUBLIC_COLD_SUMMARY.json`：本次结果与资格边界。
- `cold.public.json`：完整外层报告，固定私有路径前缀脱敏；原 122328 bytes 报告 SHA256 为 `595f9cf44960d6241b299c0ef3d203fc3ca7a87cb57c767b08a221381af2ea2a`。
- `NESTED_CHECKS.json`：完整提取的 5049 个命名检查，无删减。
- `NESTED_SOURCE_GENERATIONS.public.json`：明确选择的 seed、source/checkout 与 generation 字段；它不是完整内部观察报告。
- `RESULT.public.json`、`ORIGINAL_JOB.json`、原 stdout/stderr 与 `process-owner.json`：原命令结果、原 owner 及终态。
- `SOURCE_CUSTODY.json` 与 `INDEPENDENT_FILE_READBACK.json`：全仓 map、当前 contract、B3 和内部报告完整哈希。
- `PUBLIC_COLD_INDEX.json` 记录原件与公开副本的哈希和变换；`SUPPLEMENT_INDEX.json` 记录本补充全部文件。

完整内部报告 33646159 bytes，SHA256 `a6ed354677aec8c599725eff6282f3f2ec53adbfce3b8a1e67b049274aa25c55`，原件保留在任务证据中。本目录完整公开全部命名检查和所列原记录/投影，未声称公开全部内部观察数组。

## 资格边界

这是当前 Linux x86_64 宿主的 classic selfhost 冷启动依据。它不替代所有 ARM 生产链的官方门，不代表 ARM 目标指令执行、Windows 资格或绝对安全性。CPython/标准库、GNU ld、libc、内核和硬件继续属于共享信任基础；这是进程、源和缓存隔离，不是独立虚拟机或安全沙箱。

原 owner 的 deadline 前退出、leader reaped、cleanup complete 和最终 waitid ECHILD 均保留；其 `historical_descendant_inventory_complete=false` 也原样保留，没有扩大成完整历史进程清单声明。官方完整 native/formal 门独立等待，不能用这份本机 cold 冒充。
