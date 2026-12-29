# 根据实测装卸费用复核 HIA 计划

[定价、配对与判定规则](ADAPTIVE.md)适用于 EPYC 9V74 的六个固定工作负载。服务在启动时重建原始与折叠版本、允许负价格的求解器和配对判断器。每次复核时再次执行 HIA 计划器，由独立反向递推检查路径。在提供额外成本后，才按四轮实测判断是否可送审。没有对象返回、激活或更换在线服务的权限。

在 Linux x86-64 上安装原仓依赖、Python 3.12、Z3 4.15.4 和 MCP Python SDK 1.29.0。F 为已有 [fused](../../examples/hia_assembler/agent_bridge/planning.py) 工具，SHA-256 为 `9a30762e5d68da1394f36a8168df5eccfe21c99413d971ea38b131bc6d918e59`。P 为相应环境中的 Python，从仓库根目录运行。

```sh
B=examples/hia_assembler/agent_bridge
"$P" -IB "$B/trial_paths.py" "$F"
"$P" -IB "$B/review_paths.py" --assembler "$F"
```

1. 用空参数调用 hia_review_guide。检查 profile 的 CPU、候选镜像、计时输入和预定规则。每个 trace 给出顺序工作量、切换限制和 example。每个阶段先给五组独立调用，再给五组依赖链调用。每组按 2 至 6 参数排序，每批 1,048,576 次调用。
2. 只选与任务完全一致的记录。将 example 传给 hia_review_path，extra_ns 未知时保留 null。显式提供模型、网络、服务启动、验证、构建等未计入测量的额外成本，按整条轨迹计一次，单位为纳秒。
3. decision 为 retain 时按 review_path 保留原计划。proposed 仅用于说明求解器预测。即使得到 review 仍需要独立复核，不能据此修改当前服务。

两次独立 MCP 会话共 68 次调用，每次各含 1 次发现、22 次正常复核与 11 次预期拒绝。重启前后结果一致。一次启动约 1.966 秒，另一次约 1.802 秒。单次成功调用耗时中位数分别为 7.071 和 11.427 毫秒。冷启动明显超过 retirement 的 25.597226 毫秒阈值。如果只处理一份该负载，单独启动服务已不划算。不能假定所有额外费用为零。

| 绑定 | SHA-256 |
|---|---|
| 配置 | `02d9038817c538bba72545c86f9b14619ea8d774c12be879c47893dccb7a036c` |
| 客户端调用记录 | `62e4fb7cf7f0ae6eac885d9c0df6301bbb54f79739e9f92ac63b0141c429f4a4` |
| 服务端 | `9b8e6e8f293d61cc631e0bce8d44e1b9e1de977cd9c074144e903e6972007f09` |
| 客户端 | `454a1cff396a637bd7b314f3c11e72f521839d25181f8d14cf221fce6f10e41f` |

原始会话计时文件在工作区掉线时尚未提交。表中摘要来自已完成的运行。复验应比较确定性的 receipt 字段，计时依宿主而变。

[第二台 Linux 主机的复跑记录](review-session.json)包含两轮共 68 次请求，receipt 中的 profile 和 transcript 与上表逐字一致。冷启动分别约为 1.489 和 1.423 秒，两组成功调用的中位数分别为 4.105 和 4.198 毫秒。服务继续读取冻结的原机器测量。本次只复跑决策流程，不能将这些数据解释为另一台机器的收益。
