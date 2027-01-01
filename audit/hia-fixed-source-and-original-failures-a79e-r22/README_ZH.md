# R22 — 固定源码、原始失败与资格进展

当前普通组合为 Core `0605017aae16820ec4dbb1a948b3d87914a5bd5f` + Runtime `121c17d79028c9194c6bb5a70f96c3ce2d3f5ccd`。本记录按提交、运行和 attempt 保留结果。

## 已完成与正在执行

[R4 Rust CI](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/53108020363) 的 exact-head、pending-v1、pending-v2 三项均成功。[完整私有发布](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/53122020415) 在固定 R4、attempt 1 执行；六个 formal profile 全部成功，完整隔离 Rust release tests 已完成，当前进入 Runtime/root-helper 构建。后续安装、MCP、恢复、包资格仍待该运行完成。

Core 冻结合流源码检查点是 `81fdf62dd4f2c4f578d71bb8f6f3629816a69195`，共 7,452 个文件。AI 独立普通检出与完整工具准入已通过原有限准备门；后续原 121 条作者命令和 126 项控制继续接线。真实 shallow 边界保留在报告中。

Runtime 冻结合流源码检查点是 `3cdc5306c45c771fd53fb279e9d328442282f035`，共 12,523 个文件。已加入完整源码 inventory 的元数据调用减少，以及两种精确 formal trigger 形状的读取支持。前者保留所有原始文件读取与 Git 查询；本地时间波动尚不能证明原 runner 的超时已闭合。后者原 35 与新 39 项控制实际通过，六个完整计划、命令、字节准入与预算保留；正式合同须从最终 Core 重新生成。

新的 native storage CI 五叶源码及完整前后文本已封存，覆盖 archive、audit、history 三个独立 lane 与三者加 pending-v2 的组合 lane。首次控制实际通过 34+6 方法，原 1,599 字节报告完整保留。执行环境替换前未导出的 1,387 项细节原件不可假定仍可读取，状态中明确记缺口；新独立试次将按同一门补齐完整 custody。尚未授予四 lane 产品资格。

## 原始失败

[原 C7 native 门](https://github.com/TrillionniumFoundation/Hepta/actions/runs/53102705323) 在 ordinary Agent journal caller 步失败。原日志中的 -0.017884349822998052 是 `deadline - now - 0.100`，当时实际尚余约 82.116 毫秒。候选只让两个夹具在仍有正等待量时 sleep；原 3,000 毫秒 context、1,000 毫秒 native、真实剩余预算检查和绝对截止保持。28 项 helper 边界控制已执行，原生执行仍待复核。完整作业日志已保留；1.57 GB 原 artifact 仅记录标识，没有声称已完整读取。

[ARM 原时间观测运行](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/53117046094) 保留原 180 秒 producer 超时：Mac 的 11 个对象发出、10 个 fixture 完成读回，最后读回在截止处失败；原 owner 清理确认，目标原生调用为 0。完整 ZIP 的 27 个文件、CRC、逐文件哈希和 1,599 个事件保存在 custody 包。并发和嵌套 scope 的时间不能直接相加；RPC 成本尚未归因到未经测量的具体内部组件。

原本地 author exit 137 缺少完整 owner receipt，未推断为超时或 OOM。原远端 Python 扩展缺失失败及新工具重建均保留；新私有 Python 和 Core Git 物理准备已经通过。Runtime 的完整 1,242,193,091 字节历史 pack 被旧 512 MiB 准备上限拒绝，后续有限 Git-pack 准备方案保留完整历史、对象与原预算。

## 持续工作范围

本地执行环境已被替换，原临时路径实际返回 FileNotFound。外部 Git 原件及远端 H 作业继续按原身份推进，未重发已启动操作。

各记录只授予实际完成的有限结果。整套 Core/Runtime 资格、ARM 消费者、Android 完整安装恢复、广义证明链和全部原目标仍有未闭合项目。没有新增 sealed24 安全策略探针，没有定时续研任务，没有连续 40 小时的完成声明。
