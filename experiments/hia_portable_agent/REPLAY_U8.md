# 受限 HIA 解释重放

从 Hepta 树根目录执行。Node.js 18 及以上版本只需标准库，无网络依赖。

```sh
set -eu
D=experiments/hia_portable_agent
node "$D/replay_u8.mjs" | diff -u "$D/replay_u8.json" -
```

程序锁定 [c4d4b94](https://github.com/TrillionniumFoundation/Hepta/commit/c4d4b946680cc6fee497da9b033a3dab127ada8b) 的 7 份 HIA v2 源码和 5 份观测报告。解释器只实现这些源码用到的语法，逐块传值，使用无符号定宽整数、独立缓冲区和有限执行步数。任一来源摘要变化都会拒绝。命令行只接受固定的输入，导出的解释函数只供复核这些快照与受控衍生实验使用。

[实测记录](replay_u8.json)由隔离 V8 执行同一 replay 函数得到，输入来自 GitHub 按版本回读的 UTF-8 内容和本地 SHA-256 实现。第二台 Linux 主机用 Node.js v22.23.3 的文件系统和 crypto 入口复跑，输出与本记录逐字相符。仅使用 62 种 u8 加减计划。每种重算 Linux 两种架构的 ELF 对象与链接映像、Android JNI 共享库、三种 Apple 对象及对应静态归档、两种 Windows COFF 对象及对应带索引的静态归档，共 930 次完整字节摘要比对。ordered_records_sha256 对按计划字典序排列的逐项记录做 SHA-256，记录中包含 Core 身份、产物类别、字节数和内容摘要。

每种计划另对三条路径传入错误运算符，将 AArch64 对象首条指令的最低位改动后送入三个读取器。372 次均返回 INVALID。这里检查的是 HIA 函数返回值，外层命令行退出状态不在范围内。

脚本不组装输入的业务 Core，不调用生产验证器、Z3、MCP、外部链接器或设备，也不执行生成代码。它只检查固定源程序解释结果与锁定观测是否一致。工具链自举、MCP 请求、装载、实际 ABI 调用、应用安装及跨设备执行均需另行验证。
