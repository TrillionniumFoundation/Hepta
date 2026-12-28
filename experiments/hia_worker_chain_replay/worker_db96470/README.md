# 公开 f0 入口版本的完整重建

[受测提交 db96470](https://github.com/TrillionniumFoundation/Hepta/tree/db96470bc69b6f1120a0f63c9037e58792eb025b) 和[同轮冷构建](../../hia_pair_select8/generation_replay/cold-cli.json) 固定 Linux x86-64 上的源码与观察记录。两次从同一批原件重新验证、重建、执行和比对产生完全相同的 [replay.json](replay.json)，摘要为 `1cfa7d0a204ba09deb5945093d1fe1c46f7a9f12c61880d66be53c2854a9c516`。两轮共用一次 M3 安装和 Worker 运行。

| 环节 | 同轮证据 |
| --- | --- |
| 冷启动和安装 | M0 原生调用 38 次，代际测试含对照 175 次，安装 16 次。三处受控中断均被回收并成功恢复 |
| 原生组合 | Core 3 例、JSON/Core 5 例。两条路径各通过 2 个包正例和 12 个拒绝用例 |
| Worker | 73 个进程，71 次工具调用，19 项检查。全链核验 534 个文件，原件没有被执行 |
| 公开重建 | 3 份重建件与 629,272 字节的 Worker 原件完全一致。对独立重建件的 8 个标量导出实际调用 5,424 次，和 VM 一致。独立 f0 导出和独立可执行编译器另行构建 |
| [原生前端](b3-front.json)、[静态输出](b3-static.json)和 [M3 消费](pairs.json) | 12 个选择器，九个 M3 编译的组件。192 次 x86-64 实际执行和 192 次 ARM64 模拟退出请求。[Android 追加试验](../../hia_pair_select8/generation_replay/android/README.md) 独立保存两个目标的实际退出码 |

## 复跑

```sh
D=$(mktemp -d)/drivers
python3 -I -S -B prepare.py "$D"
```

此命令检查历史驱动和生成的文件摘要，并运行离线一致性测试与 16 个变异负例。完整重跑按[原命令](../worker_8476/README.md)在独立的干净检出执行，D 指向刚生成的目录，ROOT 和 head 使用上述完整提交。自行冷构建并提供实际报告、相邻证据和新摘要，报告摘要随当次观察而变。归档内的变异测试针对本次报告。此处没有授予 Worker 执行、采用或部署权限。
