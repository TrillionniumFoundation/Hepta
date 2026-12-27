# 从 Agent 计划到 HIA 写出的 ELF

这是独立的只读 stdio MCP 入口。在 [统一提交](https://github.com/TrillionniumFoundation/Hepta/tree/9628db1b819d5b7c1d2ea5fdb2836c347795802a) 外部运行，沿用[六个预览工具](../agent-stdio)、[两个语法和契约工具](../agent-v2-context)，新增两个工具。不要将研究工具的名称当成正式 Runtime 的操作。整个入口不加载或执行提交的程序、对象或请求附带的命令。

在本目录将 CHECKOUT 设为该版本的干净只读绝对目录。使用可信 Linux、Git 与 CPython 3.12。保持证据目录的相对结构不变。服务只使用标准库与指定源树。调用端无需指定路径、汇编器或执行模式。

```sh
python3 -I -S -B plan.py --checkout "$CHECKOUT"
```

完成 MCP 初始化后，用空参数调用 `hia_plan_profile`。将 `result.structuredContent.result.example` 原样作为下一次 tools/call 的 params，调用 `hia_plan_check`。工具返回源、Core、显式计划、控制程序、ELF 和正文摘要，另附每条机器指令在 .text、文件与原文中的半开区间。寄存器、步骤、交换、常量形式必须由调用方显式选择。整个结构是独立实验格式，原始机器码、宿主命令、路径、未知字段和执行请求均被拒绝。

调用端可比较两个方案。例如同一份 weighted 在早期使用 R10、R11 需要 20 字节。允许乘法和加法复用最后一次读取的 RDI 后减至 14 字节。两份方案保留相同 Core 与算术身份，满足 14 字节正文预算的只有第二份。这里的选择标准是代码长度。没有测量速度，也没有向生产部署提交候选。上下文收集和决策可以由外部模型承担，回放程序本身是确定性客户端。

## 验证链

1. 只读子进程对照 4,604 个受跟踪文件的内容和执行位。在核验前后检查固定提交。官方前端将 v2、规范文本和 Core 逐字节比对。
2. 序列化的输入只含声明式数据。官方 Core VM 解释固定的 [object_loop.hepta](../native-object-loop/object_loop.hepta) 一次。工作区必须清零，拒绝时输出必须保持不变。外部缓冲区的回调保留 VM 实际报告的字节，逐一对照其返回摘要。另见该控制程序的[真实原生重放](../native-object-loop)。
3. 独立解析 ELF 并用第二种编码实现逐字节核对正文。检查器按实际 REX、ModRM、立即数符号扩展和操作数顺序重建指令。只接受限定的直线整数指令、最后一条 RET 与调用者可破坏寄存器。逐段核对完整源码位置与指令边界。
4. 用模 2⁶⁴ 多项式归一化同时计算 Core 与解码所得返回值，要求所有系数相同。该充分条件有明确资源上限，最高次数 64、最多 256 项、两次计算合计最多 100,000 对单项式乘积。超界返回 E_IDENTITY_UNESTABLISHED。调用栈和返回环境为外部假设。没有证明整套 ISA 或整个工具实现。
5. [独立复核](../identity-review) 另用 GNU objdump 和 Z3 还原实际字节。96 条收据逐项匹配，覆盖 83 个不同 Core 和 85 份不同计划、对象，含重复案例共 1,345 条指令。

## 重放

```sh
python3 -I -B replay.py "$CHECKOUT" controls | cmp - controls.json
python3 -I -B replay.py "$CHECKOUT" plans | cmp - observed.json
```

第一组包括 17 个拒绝用例。第二组每次并发提交两个计划，使用原有的 49 条与 47 条冻结输入。两个进程均通过真实 stdio 协议取回完整结果。v2 语法糖只通过显式工具还原，不会改变普通汇编入口。这里没有闭合控制流、浮点、并发、寄存器溢出与跨模块调用证明。
