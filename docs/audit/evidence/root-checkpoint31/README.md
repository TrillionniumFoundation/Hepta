# Root checkpoint 31：普通消费实际成功与离线未知状态

本 checkpoint 保存新进展的紧凑派生状态。上一份完整审计：[修订30](https://github.com/TrillionniumFoundation/Hepta/blob/93453bf3e9689e79e117d1f42f21b2dae9232313/docs/audit/HEPTA_ARCHITECTURE_AUDIT_38B4_ZH.md)。已发表实现：[abf5d11c](https://github.com/TrillionniumFoundation/Hepta/commit/abf5d11c4ae4dd1a59810e41845aad88c060c99b)。

## 已完成

- 当前Core模块资格53次和普通构建10次实际调用，通过完整Root原件复核。
- 普通消费001新增4次实际调用返回成功，产物671／1328／4352字节；完整1 MiB汇编输出相等。Root已读完整冻结源码和总结果，剩余完整actual readback因环境离线开放。
- SHA消息装载候选的8项源模型控制通过，0次新机器码执行。
- 归档环境兼容的3个真实memfd与11个EPERM拒绝通过；候选正式原生运行的终态尚未取得。
- Runtime首个新配置的完整官方job日志owner返回成功；ZIP完整成员、逐项测试和四格整体尚未验收。

## 仍开放

消费002前移既有64项／8 MiB输入限额，源码已写入，但新数据控制和等价检查尚未完成，尚未发表。归档unit003只有唯一已启动运行，环境离线后保持UNKNOWN。原完整cold仍是25/60阶段在原180秒截止失败。

机器可读状态见[PROGRESS_SUMMARY.json](PROGRESS_SUMMARY.json)，首格远端日志复核范围见[RUNTIME_FIRST_TERMINAL.json](RUNTIME_FIRST_TERMINAL.json)。这些派生摘要没有代替尚未完成的完整原件读取。未公开原始ZIP、日志、物理文件图或签名下载链接。

## 恢复原则

先读取原请求及产物，不用新执行覆盖未知结果。完成已有原件复核和新源码控制后再发布源码；完整ordinary、cold、安装、自重建、Worker/MCP和平台矩阵按各自原合同验收。没有合并到main，没有退役旧工具链，没有创建定时续研任务，没有宣称连续40小时已经完成。
