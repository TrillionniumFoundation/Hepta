# Core / Runtime closure R43

## 实际提交和本次范围

Core 的九处组合修改已发布为 [bd9bf30047abc05bb349a21d9fe914924d36a95f](https://github.com/TrillionniumFoundation/Hepta/commit/bd9bf30047abc05bb349a21d9fe914924d36a95f)。完整树为 `ceb73f92ab08f97523ef63a63a79d983428d43f3`，唯一父提交是 `d7b59add8c2bed1054a95d62d74547c36740f4f4`。完整索引包含 7453 个文件、301597753 字节。

Runtime 已发布 [78546b2ac72f04dcaffa4c917de96c36015faea0](https://github.com/TrillionniumFoundation/hepta-runtime/commit/78546b2ac72f04dcaffa4c917de96c36015faea0)。这是实际源生成入口，完整树为 `219db2b7e04593c199f161fe108134f6e7f8ed46`，唯一父提交是 `775fe613f04bc41fe3371b70491508762ef4993c`。它有 12532 个文件、496522136 字节，尚不构成最终发布组合。原生成器需要实际观察新 Core 的 Worker 和能力信息，生成发布配置、registry、catalog、模块和 ancestry，再形成独立审阅的子提交。

本目录保留原始 UTF-8 字节；含 native9 时间戳的记录不经 JavaScript JSON 数值重新序列化。MANIFEST.json 给出每个文件的字节数、SHA-256 和 Git blob。私有 Library 标识和下载凭据不放入本目录。

## Core 已执行的变更和检查

- function、block、value 的结构和标识符错误使用原输入的确定性 source map；规范 Core 和显式 effects / ownership / overflow 语义保持原定义。
- direct-build 的总截止时间覆盖准备、后端生成、验证、发布及清理。选择原生发布之后，撤回路径保留原选择边界；此处的有限控制不构成被选原生执行器的资格。
- 六个源文件与已审查的 shape / R5 版本逐字节一致；三个生成文档来自实际 22 条 scoped author/check 命令。完整 121 阶段刷新没有在这个有限 author 运行中执行。
- 19 项组合控制实际通过。此前独立 R5 的 43 项和 shape 的 17 项保留各自原件，不替代新提交的完整 CI。
- 独立复核重建了前后完整树、40 个可逆字节跨度，确认 77 个原有测试方法 AST 保持不变。
- AI395 普通源码构造的实际 41 条命令全部成功，实际 HEAD / tree / 唯一父关系闭合；原 donor、完整 Python prefix 和源码边界闭合。该构造不转移任何旧版本测试资格。

新提交的原始自然 push CI：
[Core source/native/service](https://github.com/TrillionniumFoundation/Hepta/actions/runs/53222407276)、
[formal](https://github.com/TrillionniumFoundation/Hepta/actions/runs/53222407284)、
[crosshost](https://github.com/TrillionniumFoundation/Hepta/actions/runs/53222407283)、
[platform](https://github.com/TrillionniumFoundation/Hepta/actions/runs/53222407318)、
[MCP installed](https://github.com/TrillionniumFoundation/Hepta/actions/runs/53222407339)。
这些运行的最终结果应逐一读取，不能由有限控制推定。

## Runtime ARM 调度修改

原 audited ARM job 在 60 分钟总时限结束；其内部 91 项 MCP 检查实际通过，但整个 job 的尾部资格没有完成。四组独立前置检查原先串行执行。本次保留四组原 shell body、env、原命令、各自报告和退出状态，在同一个现有总时限内并行调度。

辅助进程保留各组私有进程组，使用 waitid WNOWAIT 保留退出 leader 的身份，在 reap 前关闭原进程组；所有原组均须返回有效原结果。后续工作流步骤读取对应原退出状态。最终报告写入、flush 和完整原始流复核仍属于成功边界。工作流的 60 分钟限制未提高。

AI395 原检查 H1a2d3bc1974-5600-2eb3 实际完成 55 + 29 项，168 条逐方法 start/stop 记录、零 failure/error/skip，整体 17.842889294 秒，原 180 秒 owner + 3 秒 cleanup，ECHILD 和进程组闭合。CANDIDATE 中嵌入的本地控制原件与 ACTUAL_AI_EVENTS 中的 AI395 原件分别保存。

Runtime 生成入口中的四处 ARM 源文件与上述 R5 完全相同。另外两处文件只改变七个 generator 常量和三个 workflow 固定版本字面量。27 个 generator 函数、其他完整 AST、21 项环境控制原文件保持不变。三组 180 秒 owner、3 秒 cleanup、570 秒整体边界保持不变。36 个允许生成的输出路径与 ARM 四处修复没有交集。

## 旧固定组合的成果和仍然未闭合之处

旧组合 `Core 69ba20ce / Runtime 775fe613` 的实际 Rust CI、Linux source/native/service、私有发布八个 job 和包校验成果继续保留。私有包完整重建 Core 树，完整 Runtime 索引另存；包本体含 175 个实际 Runtime 文件，并非完整 Runtime 源树归档。包中 MCP 二进制与原验证的二进制逐字节相同，23 个要求的检查为真。

该旧组合的实际 Mac 全特性 Rust 2997 项及 release 成功；无默认特性 Rust 2963 项运行中 2962 成功、1 失败，24 项为原有 skip。失败定位涉及 legacy v2 shim-ready 和 late-start 的原时限；根因尚未确定。后续有限定位 H1a2d3c82258-5600-2f4e 保留原 3 秒 / 6 秒断言，仅两方法实际通过，没有复现旧失败，不能用于关闭完整资格，也不能据此归因 OOM、CPU 或 fsync。

旧组合实际 Mac 和 Android 分别完成 11 对象 / 868 次 native 调用；这不等于两平台的整套 Runtime 发布、安装、跨重启恢复或全 ABI 证明。原 sealed Worker 执行权限阻塞仍不能通过调度检查或 stub 原生发布控制声明关闭。

第一轮 combined author SIGKILL 的部分原始 bookends / report 在 executor reset 后缺失。既有 R42 custody-gap 记录保留该事实，不重建“原始记录”，不作 OOM 因果归因。

## 下一条执行链

1. 读取 Runtime seed 的原始唯一自然生成 run；核全三 owners、36 输出域和完整 source closure。
2. 审查实际生成的完整差异和树，发布唯一 Runtime 子提交，绑定 Core bd9。
3. 对该真实组合完成 original CI / formal / native / CLI / MCP / 真实消费者。Mac 无默认特性和全特性两条重型 Rust 路径在同一 Mac 上顺序运行，每个新 head 只执行一次，其他主机保持并行。
4. 在独立开发树继续 ARM 机器计划等 P1 实现，不改动冻结待验组合。

本检查点没有宣称最终发布组合已通过、所有 blocker 已关闭、整套已 HIA 原生、已安装/跨重启恢复，或已持续运行 40 小时。
