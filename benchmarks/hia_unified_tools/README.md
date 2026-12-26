# 单文件 HIA 工具重放

固定 [Hepta 5cde21a](https://github.com/TrillionniumFoundation/Hepta/commit/5cde21a844770f7c26c5aa08475c384e297c8c23)。本地和第二台 Linux x86-64 主机分别从原始 HIA 源码构建出 4,688,104 字节的静态可执行文件，SHA-256 都是 `efd343a3d86fa95a66a71a43fae0eedb317a5ac71bcef1a9de6e2c0e13393077`。角色和调用参数见[使用说明](https://github.com/TrillionniumFoundation/Hepta/blob/5cde21a844770f7c26c5aa08475c384e297c8c23/docs/HIA_AGENT_TOOLS.md)。

| 验收 | 独立观察 |
| --- | --- |
| 全量输入 | 每台机器按 Git 枚举 401 份受跟踪的 .hepta，均由一个程序在空 PATH 下生成。清单摘要均为 `ebc5a82b6ff13c849c77cb0c3f2afd759b8efeff101536f0936b8c9472fcc68e` |
| 回归 | 前代 399 份源摘要、输出字节数和摘要均保持一致。新增的两个源码文件按构建清单的映像校验 |
| 语法转换 | 6 份输入使用一次 asm-elf 调用，另以 syntax 接 scalar 两次调用复核。逐字节一致 |
| 失败路径 | 12 项无效参数或输入均被拒绝，无 stdout 产物 |
| 执行 | 6 个对象另外链接和执行，455 次返回、51 次预期陷阱与解释器吻合 |
| 自举门 | 第二台机器的全冷重放耗时 74.303 秒，11 项外层和 5173 项内层检查通过。冷清单 2142 项与远端检出一致。本地重新生成 B1、B2、B3 并逐一核对。两台机器分别通过 136 项和 114 项有重叠的测试 |

本版由宿主编排初始构建并核对链接结果。入口里没有宿主语义转换，调用者仍要选择输出角色。测试使用历史清单确定角色。平坦代码、可重定位对象和独立程序有不同调用约定。这里没有覆盖所有合法程序，没有给出普遍安全或性能结论。

## 复核

在本目录用 `python3 -IB check.py` 检查证据。独立重建使用 `bash rebuild.sh "$CLEAN_HEPTA" "$ABSOLUTE_PYTHON" "$NEW_PRIVATE_DIRECTORY"`。需要 Linux x86-64、项目依赖、GNU 工具和相邻的 hia_task_entries、hia_replay_v2 目录。新冷构建的时间与路径信息会改变清单摘要，可按源码和对象逐项比较。

## 早期 MCP 组件包

`python3 -IB check_modular.py` 单独复核 3c734c3 和 8ebc0db 两个历史版本。原始包和独立复验分别保留摘要。第二个版本的初次复验在作业超时后重新独立执行，包摘要保持 `a784d2442bed2bb3081dac9a8d73df519aadcb8fe8c2d5db5e6e7d4e561fc869`。两版都复验了 64 个角色的 62 份源文件，审计、桥接和服务三个产物的字节身份完全一致。第二个版本的本地服务列出 12 个 HIA 工具和 3 个本地查询工具，重启后目录相同，6 个本地查询、12 个缺参拒绝，未执行有效 HIA 远程任务，未接入生产。这里的服务发现与上面的单文件 CLI 重放是独立实验。
