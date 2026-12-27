# 终端动作选择的 Windows COFF 交叉实验

本目录接收 [同一份 HIA v2 与四份固定计划](../hia_context_evidence/terminal-plan)。只处理函数 wsp_terminal_majority 的两个无符号 64 位输入和一个同宽返回值。第二个参数传入 binary64 的原始位型，不能用 double 形参代替。任何输出均为开发审阅材料。

| 计划 | Windows 目标 | 参考指令数含返回 | 参考正文字节 |
|---|---|---:|---:|
| x86 | AMD64 | 19 | 96 |
| small | AMD64 | 18 | 90 |
| arm | ARM64 | 18 | 72 |
| csinc | ARM64 | 16 | 64 |

**此次已核实的范围**是用 V8 单独计算四段参考正文，在 V8 中调用 [spotcheck.cjs](spotcheck.cjs) 的 review 函数，核对来自 Runtime 的 210 行公开输入与预期输出。四份参考字节各匹配 210 行，合计 840 次整数模型判断。分别破坏末字节的四个返回控制均被该模型拒绝。参考正文保存在 [reference.json](reference.json)。这次没有启动 Node 命令行，也没有运行 Python 交叉生成、完整双流、链接或任何 Windows 程序。故表中是**参考值**，不能把预期复验次数记为实测成绩。

## Linux 离线重放

准备 CPython 3.12 和可信的 [Hepta 0785eef](https://github.com/TrillionniumFoundation/Hepta/tree/0785eef9cebb818efdf88cfb31617acaeb839466) 源目录 H。保留本目录与 hia_context_evidence/terminal-plan 的相对位置。只需标准库和上述 Hepta 源码，不需要 SDK、网络或 Python 第三方包。在本目录执行。输出目录须尚不存在。

~~~bash
set -euo pipefail
python3 -I -B -S build.py "$H" --out win-objects > result.json
~~~

完整公开输入来自 [Runtime 97364c0 的 WORKLOAD.json](https://github.com/TrillionniumFoundation/hepta-runtime/blob/97364c097d9169887d2c858842567942c050fe9a/tools/wsp-quality/terminal_majority_v1/WORKLOAD.json)，保存原文件至 W。下列第二条可选，使用现有 Node.js 复核独立参考值。第三条可选，L 指向可信的 lld-link、lld-link-版本号或 rust-lld。Python 生成 COFF 不需要链接器。

~~~bash
python3 -I -B -S build.py "$H" --workload "$W" > full.json
node spotcheck.cjs "$W"
python3 -I -B -S build.py "$H" --workload "$W" --lld-link "$L" --out win-linked > linked.json
~~~

- build.py 锁定源与计划 SHA-256、六个 Hepta 入口模块的 Git blob 身份，用官方 API 汇编和规范化往返核对 Core。其它模块依赖可信检出。实际后端使用 Hepta 的 Code 与 A64Code。AMD64 对原 SysV 计划逐条改绑，RDI、RSI 对应 RCX、RDX，原临时 RCX、RDX 改用 R9、R8，返回仍在 RAX。三个 32 位常数写增加了三个前缀字节。调用原有内部 COFF 封装器，未改变其生产标量接口的准入范围。
- ARM64 仍以 X0、X1 传参，X0 返回。沿用原实验的 MOVZ、CMP 立即数、CSEL 和 CSINC 编码形式，限定只含单一可执行只读节的无重定位 ARM64 COFF。解码白名单排除 X18、SP 及非易失寄存器写入。两种架构均为无帧叶函数，唯一控制转移为 RET。假设调用方遵循 Windows ABI，正确提供返回地址、对齐及 AMD64 的栈预留区。
- review.py 从生成的 COFF 单独检查节、符号、权限和完整正文，逐指令反解并比较改绑后的计划。每份对象还应拒绝 6 处单字节变异。解释器仅实现这个闭集内的寄存器与无符号比较，返回指令为模型终点。每一条结果与两种独立写法的决策规则核对。逐表摘要是连续小端三元组 action、bits、result 的 SHA-256。
- 默认每份计划复算两张流，各含 valid、nonterminal、terminal、mixed 四组，每组 8192 行。加入 W 后每张流再计入同样的 210 行公开输入，每份计划应为 65956 行，四份共 263824 次，重复行照计。官方 Core VM 另核对 200 组边界与可选的 210 组公开输入。没有计时放大、全域证明或硬件执行。
- link.py 可选调用 LLD 两次比对 DLL，拒绝另一种目标架构，静态核对 PE32+ 的无入口、单导出、无导入、节权限和正文一致性。检查针对简单的 512 字节文件对齐和 4096 字节节对齐布局。未验证系统加载、栈回退、Windows ARM64EC、混合 ABI、代码签名或应用集成。

本实验和上游 recovered.json 各有独立证据边界。没有将原 SysV 的求解结果计作 Windows 证明，也没有把参考字节模型当作运行 Windows 加载器。
