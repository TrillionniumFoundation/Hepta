# 原完整冷构建的只读热点复核

本次复核读取已公开的原 `da664843` 运行数据与对应源码，不启动新的产品，不修改当前冻结输入。原完整冷构建仍然失败：内层 owner 在原 180 秒期限处返回 124；外层 `full-cold` 入口约 196.766 秒、返回 1，后续五个阶段未执行。[1]

## 可以确定的工作量分布

26 个已经观察到的阶段累计有 294,389,560 字节压缩日志、5,088,656,314 字节解码逻辑内容以及 111,778,804 个展开后的 LZ token。`base` 与原始/变异的 `signed`、`scalar-casts` 五个阶段占逻辑内容约 **89.86%**、展开后的 LZ token 约 **75.53%**、物理日志约 **64.13%**。这些比例适合定位后续检查对象，不能直接用作总耗时比例。[2]

原 exec 记录有 23,902 次执行：11,923 个目标程序、11,925 个子进程 owner，以及 51 个 master/driver/archive 角色、2 个 CLI 和 1 个外层入口。该 trace 没有 syscall 时间戳或时长，因此不能把调用次数解释成已测量的 fork/exec 时间。24 个 archiver 的原 SIGCHLD CPU 注释合计 4,529 ticks；有注释的 25 个 driver 合计 6,628 ticks。这些层级记录不是互斥 wall time，不能相加冒充总耗时。`original-scalar-casts` 的 driver 缺少对应 CPU 注释，零值不能解释成零成本。[3]

## 失败位置和当前变换的实际范围

两个后期 `scalar-casts` 日志均在相同绝对期限 `331282414824 ns` 处到达原有的 fork 前拒绝分支；目标 PID 都为 0。这证明它们当时没有执行相应叶调用，不能把该终止解释为叶编译器结果不匹配。[1]

对照旧源码作者 `b68a8f9f` 与当前 `f1ec3c73`，当前 archive 只新增 LZ-branch helper 的导入，以及在原生成表达式外调用这一层。旧作者已包含 opaque-payload 验证与 uniform-RLE 省写。因此，上述逻辑字节量和计数器统计的 409,199,473 个 uniform words 不能说成当前 archive 都在逐字写出。下一轮不能以重复提出已存在的省写变换作为新增收益。[2] [4] [5]

## 后继工作

先完成当前唯一的正常包、source53、预种、准备、构建与冷链。若这一来源仍超出原预算，优先检查上述五个大阶段的真实 driver/归档路径；每个候选必须保留全部原 case、独立 oracle、进程隔离、原期限、完整归档和拒绝语义，再用同一 admitted workload 观察结果。局部 LZ 组件约 4–5% 的收益尚不能证明整条冷链可以在 180 秒内完成。[6]

完整数字、输入摘要、原失败以及不能据此推出的结论见相邻 `HOTSPOT_REVIEW.json`。本次没有重新执行原 pipeline，没有授予新来源任何原生或完整交付资格。

[1]: https://github.com/TrillionniumFoundation/Hepta/blob/6a42be13233f424a6b71d6d6fbf4b0c0afa2c8b1/docs/audit/evidence/native-da664-full-cold-post-actions-38b4/journal-progress-v1/TERMINAL_SUBPROCESS_READBACK.json
[2]: https://github.com/TrillionniumFoundation/Hepta/blob/6a42be13233f424a6b71d6d6fbf4b0c0afa2c8b1/docs/audit/evidence/native-da664-full-cold-post-actions-38b4/cost-readback-v1/CODEC_COUNTS.json
[3]: https://github.com/TrillionniumFoundation/Hepta/blob/6a42be13233f424a6b71d6d6fbf4b0c0afa2c8b1/docs/audit/evidence/native-da664-full-cold-post-actions-38b4/cost-readback-v1/COST_READBACK.json
[4]: https://github.com/TrillionniumFoundation/Hepta/blob/6a42be13233f424a6b71d6d6fbf4b0c0afa2c8b1/docs/audit/evidence/native-da664-full-cold-post-actions-38b4/journal-progress-v1/sources/archive.py
[5]: https://github.com/TrillionniumFoundation/Hepta/blob/c5ba1b963bc6c0b993c4b0ed79591526fa154d94/tools/generate_hia_cold_master_archive.py
[6]: https://github.com/TrillionniumFoundation/Hepta/blob/6a42be13233f424a6b71d6d6fbf4b0c0afa2c8b1/docs/audit/evidence/native-archive-lz-branches-38b4/native-pair-v1/originals/readback/selected/originals/COMPONENT-RESULT.json
