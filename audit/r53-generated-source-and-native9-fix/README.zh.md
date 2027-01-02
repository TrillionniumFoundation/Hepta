# Core + Runtime R53：实际生成链与 direct 回撤修复

## 本检查点已完成

Core 首次 ae8 生成作业 53277014169 / 164990734793 已成功，实际生成提交为 2b7ea66096e3e4d1405b768fcff187a2959d3696，tree 548f9bd949ae7271d53fa5ab41c0381e42513145。143 个原作者阶段和 14 条维护命令保留；144 related、28 CLI source、24 proof source、69 source-map source、11 JSON source 的自然开始顺序、原完整结果和 owner 清理均已核对。CLI 41、source-map 22、JSON 3 个 native 方法在此作业只做发现。

在上述实际源码发现的 direct builder 回撤缺陷已写入独立 source commit **3bb407c9c2f12f5ba7fb60af5e763fde2d7c491c**，唯一父提交为 2b7，tree **ca80597f6ff8272ab365c980b361a063270ff68e**。只改两个文件：生产回撤从 dev/ino 对比改用现有 Module/ARM 同样的九字段身份；新增真实 public-entry 回归。原 43 个方法 AST 不变，新模块共 44 方法。所有 7,511 个实际 Git 文件条目已逐项回读核对。

原最小生命周期对照为 8 方法 / 16 场景：旧路径出现 5 个误删错误，新路径全部通过。R1 把读取引起的 atime 变化纳入 whole-stat 断言而失败，该原记录完整保留；R2 只改控制与新增测试的身份断言，生产修复字节相同。两次 owner 保持 180 秒 / 3 秒清理，实际 source callbacks、文件、FD 关闭及 staging 清理均有原件。这些结果只支持文件生命周期修复；完整 44 方法及机器执行由新提交自己的原 native CI 承担。

## Runtime 原组合结果

原组合仍是 Runtime b5ef09d2ce8d73d14fdb6d1fb3fc1bcd8424293b / Core 43f93b153cf2342e11b0e041eac1078a9b9d2107。本检查点的原 Rust run 53271436369 显示 exact-head 32/32 SUCCESS；pending-v1/v2 已通过原无默认特性测试，仍在原 release 构建。common、explicit、四模块、audited 和 Linux/ARM producer 的成功记录各自保留。六份新归档及四模块 retained-byte 绑定已独立审读，未重跑项目、checker、Worker 或对象。

三条 Mac 原作业都在零步骤取消；保留各自 hosted-runner/capacity 与内部错误原记录。它们没有提供 Mac 原生执行结果，整个跨平台矩阵仍未完整通过。单独的真实设备、sealed Worker、完整安装恢复和最终发布资格继续保留各自边界。

## 唯一后继组合

以实际 3bb 修复后产生的第一个完整 generated child 作为本次 Core 发布候选。新 generation recipe 保留原作者及 14-command 前缀，并仅增加完整 optimization 模块的 discovery，不把 native 或 SMT 执行塞入 source-only 门。actual generated child 回读后，首次完整 Core CI 使用普通开发 ref codex/hia-optimized-direct-native9-a79e-r1。

Runtime successor R2 已取得真正 b5ef Git commit 原始字节，四项 metadata 绑定完成，11 个 actual b5ef 源文件前像逐字与实际树匹配。后继 Core/tree/merge/seed/branch 仍未填写，等待上述实际 child；不会使用猜测 SHA 或旧 Core 的资格。

## 原件和剩余边界

language-seven-directions.md 给出 registry、canonical Core、source map、模块接口、有限语法、机器计划、版本迁移和 v8/v9 证明模型的源码与原门映射。live server 的 12 个工具与客户端 11 个工具、import 5 格式与客户端 2 格式仍未对齐；catalog source_scope 是声明来源，不能替代实际安装身份。

本目录保留两轮 native9 对照、2b7 首次生成原件、完整 signed Git commit、Runtime 六归档与模块审读、Core194 七原包记录以及 root 独立读者。三份 reader 的准备失误只是原件读取格式问题，原项目和测试未被重试。下载或 Library 保存为 UNKNOWN 的旧项没有重试，H4021 未重放，物理 Mac 缺失原尾和 sealed 执行限制没有绕过。

这是持续推进中的检查点，不是发布通过或全部 blocker 闭合声明。所有资格按原 commit/run/attempt 分别记载。审核目录提交使用 [skip ci]，避免历史源码的审计副本触发额外资格；产品分支原 CI 不变。
