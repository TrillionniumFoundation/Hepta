# R23：Core / Runtime 同版本闭环与原始失败记录

本目录保存实际进展的不可变快照。STATUS.json 区分旧 C7/R4 已通过的发布链与新主线配对的执行结果；后续提交都需要自己的资格检查。

## 已有的实际结果

- C7/R4 的 [release run 53122020415](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/53122020415) 在同一次 attempt 中八项作业全部成功。十个原始 ZIP 共 503,411,271 字节已完整下载、校验并存入 Library。内层发行包的 13,845 个普通文件已逐个核对大小、SHA-256 和权限。
- Core 20a93b1e 完成 121 个作者与 126 项源码控制；formal 和 module MCP 作业成功。后续真实 CI 暴露 compiler-object 测试夹具遗漏初始化字段。原 34 项测试复现两个错误，修复后同 34 项全部通过。
- 新 Core 957f88a0 合并该夹具修复和两份 owner 诊断文件。原成功条件与超时/清理预算保留；原 74 项 source-view 测试保留并增加七项真实惰性 owner 控制。此提交正在进入自己的官方派生生成和完整检查。
- Mac 上 C7/R4 的 11 个对象完成 868 次实际 ARM 调用，在原 90 秒原生预算、180 秒总预算内通过。完整 508 成员原件包已存入 Library。结果对应保留的 C7/R4 对象与已观察的整数 ABI 范围。
- 独立 Runtime ARM 诊断分支的 117 + 55 + 16 = 188 项元数据控制全部通过。实际 Rust CI 在编译前因过期 registry 派生产物失败；六份输出已由原作者重新生成并通过原 20 项完整控制，仍需发布和全 crate/CLI 检查。

## 保留的失败与正在修复的环节

Runtime 4f641fc4 的 [source generation run 53131358201](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/53131358201) 真实失败。119 项公开源码控制与 20 项注册控制通过，18 项旧来源逆向检查中一项失败：显式 Core 选择改变了 manifest 中一行，而旧逆向检查仍直接要求 C7 原 manifest。新候选先验证完整 profile，再精确逆转这一处选择，最终要求整份 manifest 恢复为原始字节；15 项有限对照通过，完整生成检查仍待执行。此次失败没有产生已发布的生成子提交。

V4 foundation 的原 07 dynamic21 在 180 秒资格预算耗尽；子进程清理完成，原错误与失败记录保留。八个作者均完成，source-view 目录没有产生。此快照不把超时、工具准入或诊断改进记为 foundation 通过。

Android 没有新的安装或实际轮次。历史五个暂存动作保留；旧 ADB PID 在新的只读观察中已不存在，需要重新绑定实际设备、启动身份和暂存状态。

## 封存方式与边界

ORIGINALS_MANIFEST.json 列出包内每份文件的完整大小、SHA-256 与内容导出的 Git blob SHA-1。parts 目录中的 Base64 段按清单顺序连接解码即可重建原 ZIP；每段和完整 ZIP 都有校验值。容器使用固定时间戳支持确定性封装，原始记录的时间字段保持逐字不变。

本包收录完整小型原件、源码前后像、实际失败流、独立检查结果和大型原件索引。大型发布 ZIP、Mac 完整原件与 Runtime 失败生成 ZIP另有完整持久副本。远端保留但尚未下载到 root 的 40 MB V4 大包没有记为已全量取回。临时签名下载地址与私有 Library 账户标识未收录。

新配对、普通自举路径、通用证明链、跨平台安装恢复和性能/NDU 总成本仍按实际执行结果推进。此快照不声称所有 blocker 已闭合，也不声称完成连续 40 小时。
