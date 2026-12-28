# Worker 内复核版本的安装链复验

[受测提交](https://github.com/TrillionniumFoundation/Hepta/tree/f68c664c60a8bcae03153f36d8aabfc41290cd5d) 固定本次 Linux x86-64 检出。[独立冷构建](../../hia_pair_select8/generation_replay/cold-review.json) 用时 132.633 秒，11 项外层检查和 5157 项内层检查全部通过。

* [完整记录](replay.json) 覆盖 M0 至 M3、三次安装中断及恢复、原生 Core 和私有 JSON。两组分别通过 3 和 5 个原生用例，均有 2 个包正例和 12 个拒绝用例。原始 Worker 的 73 个进程、71 次工具调用和 19 项检查全部完成。原件没有执行。
* 独立重建的公开标量入口执行 5,424 次，与 Core VM 相同。安装链只运行一次。用同一批原件重建并验证两次，完整报告的 SHA-256 均为 81a2279d717f8a39e979a76191568a56ff4c25704fea3c2f985bcc7af3ec9a9d。
* [原生前端](b3-front.json)、[静态构建](b3-static.json)与 [M3 消费](pairs.json) 覆盖 36 份文本、192 次 Linux x86-64 进程执行与 192 次 AArch64 模拟退出请求。两组实际输出均与[此前 Android 试验](../../hia_pair_select8/generation_replay/android/README.md)的完整文件逐字节相同。本轮没有重复执行设备测试。

复跑按[上一轮说明](../worker_db96470/README.md)使用本目录的 [prepare.py](prepare.py) 和本次完整受测提交。它会生成驱动并运行 16 个离线变异对照。完整自举须另行取得当次冷报告和安装记录。验证只涵盖此版本原有受测构建路径。没有对新功能的自动启用、生产发布或通用自举作出推断。
