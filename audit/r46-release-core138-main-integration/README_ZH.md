# Core / Runtime 连续闭合记录 R46

本记录接续 R45。已发布的 Core 开发提交为 `8d39dc1646eadaa91e532f71578371e08a6d7a40`，唯一父提交为 `04a1fbdc8963d954f8dea072e7299e62e93e5177`。冻结 Linux 发行组合仍为 Core `bd9bf30047abc05bb349a21d9fe914924d36a95f` / Runtime `4d19b5f48cf70aa8626cc667460483282a00094b`，两份组合的资格分别记录。

## 已完成的代码与验证

新 Core 合入显式 Linux AArch64 v2 标量寄存器计划及统一 registry / Core API 描述，保留 v1 行为。两条发布入口把完整 receipt、临时目录清理及描述符关闭纳入原有交付时限；撤回发布前比较记录下来的完整文件身份。实际替换控制没有观察到 inode 号复用，因此这些结果只支持记录内的文件身份与时限控制。

完整合并源码经过原 121 项维护命令，全部退出 0，实际总用时 166.136 秒。生成器更新 registry JSON、registry 文档、自举支持清单及当前发布 inventory 共 4 项输出。随后相同源码完成 138/138 集成测试，零跳过、零失败、零错误；完整测试 ID 和事件序列一致，source、donor、Python prefix 在执行前后保持一致。Git 远端逐叶核对 7,493 个文件及模式、大小、对象 ID，合计 303,001,379 字节。新提交的 6 条 CI 在本快照时均为各自首次运行的 queued 状态。

## 冻结发行原件

原发布运行 `53225754627` 的 8 个 job 全部成功。10 份原 ZIP 共 507,467,508 字节，已检查全部 ZIP 成员、最终 tar 成员、实际二进制、源清单、形式化 owner 与 CLI/MCP/native/restart 绑定，并完成 24 次有回执的首次 Library 保存。本公开记录不包含私人 Library 定位信息。实际包内 Core 源码完整；Runtime 为指定产品 payload。operator-client 检查包含 import 及 install/upgrade help，实际服务激活与跨启动恢复需要独立结果。

## Runtime 后续整合

已准备 Runtime main `837d0b1…` 与冻结 `4d19b5f…` 的合流：保留主干云端 runner argv 修复、既有 retirement 源码及删除项，并加入 inventory 分页测试的确定性同步。原 Mac none 失败被保留。候选以既有逐步 gate 控制每页进度，保留原 30 秒产品时限及同步边界；生产 Rust 逻辑未改。这两份测试文件尚待实际 Rust 编译、Clippy 与完整 profile 执行。

新的 AI 普通 Runtime 源码已通过独立 metadata 准入：12,532 个文件、496,527,713 字节、24 条命令成功、59 个完整域在报告中闭合。原 Rust 工具前缀已被另一个清理流程移走，后续构建、LLD ABI 与 Android 原消费者正在恢复并重新绑定明确工具版本。

## 使用边界与后续

`STATE.json` 列出每条原运行和开放工作。原 ARM v2 的 39 项编码、12 个 ABI 场景、3,715 个观察与 232 次 Core 调用来自该条固定源码的 QEMU 执行。新 `8d39` 的 ABI、formal、平台和产品结果各自跟踪。Mac/Android 真机消费、各目标安装恢复及既有策略下的 sealed Worker 资格继续推进。本记录没有创建小时续研任务，也没有把未完成项计为闭合。
