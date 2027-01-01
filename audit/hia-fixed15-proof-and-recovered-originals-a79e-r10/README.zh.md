# 持续并发实施：证明边界、真实失败原件和源码运输

本目录是进行中的工程检查点，不是已通过资格的 Core/Runtime 发布组合。

## 已写入验证分支的修复

Core `3d3ae3280cc2efbbbaef6b1ac778597fa0f889ce` 的唯一父提交为 `0ff8fcae3f58fa8b43083142a8df8e40b0e66d04`。完整 7309 个文件、7872 个树项已逐项核对。新增修复在 SafeCore、标量 totality 和 Agent 的完整结果/产物发布后重新检查原截止时间；原证明模型、比较边界和预算保持不变。载体保留原 111 个生成器、100 项控制及 300/180/+3/570 秒预算。另有完整三模块 51 项证明回归待实际执行。

Runtime 最终形式化回执修复使用原 profile 截止时间，在最终回执落盘后检查实际时间，晚于截止时写回 FAILED 并沿原拒绝路径退出。完整 35 项控制的执行在继续；语法通过不等于这些控制通过。

## 实际执行原件

- pocket4 的 Python 3.14.10 对 11 份 Python 和 2 份 JSON 完成检查，0 项项目测试、0 个正式生成器。原 carrier finally return 的 SyntaxWarning 保留在 stderr。
- Runtime bridge 的 28 项完整自然控制实际通过，0 skip；完整 REPORT、FINAL、逐测试事件和 74 份夹具文件的原字节均复核。执行包含小子进程失败/超时/EPERM、部分导入和尾查失败控制，尚未运行 Core、Cargo、Worker、SSH 或 MCP 产品。
- 恢复出的原 C2 pocket4 全量源测试实际为 1944 项，3 failures、4 errors，exit 1。三项失败为选定 prefix 缺少裸 `python`；四项是原 staging 写入 `OSError 122 Disk quota exceeded`。完整 51405 字节 REPORT 和 378826 字节 stderr 原样保留。不得用后来充足的磁盘空间重写这次失败。

## 源码传输

两份 Git 对象包保留真实 `R0aa → S3 → S4 → 3b61` 提交链，提供全部新增 raw commit、binary tree 和 blob。每个对象独立列出类型、长度、SHA256、Git 对象 ID 和完整原字节。它们仅用于独立 clone 补齐实际源码，保持原 shallow 边界和 donor 不变，禁用 lazy fetch；不能当作 CI 或产品执行结果。

## 继续执行的门槛

先完成当前 Core 的实际生成与完整回归、Runtime 的精确工具链和双 feature Rust 检查，再绑定正式 Core/Runtime 组合及原 V4 安装调用链。桥接模板仍为 ready=false，最终 Core/Runtime/driver/business pin 仍需真实产物填写。跨主机消费、Mac/Android 真机和恢复资格都必须按同一最终提交取得。旧 C2、C1 或单一控制作业的成功不会继承给新版本。
