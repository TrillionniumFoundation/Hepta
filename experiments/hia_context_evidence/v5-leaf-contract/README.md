# 一份返回契约核对两套指令计划

审阅入口是 [request.json](request.json)，内含 HIA 源、一份声明和两个由作者明确给出的计划。输入语法保留 hia-asm.v2 和 v1，回放固定为 v1。独立的 hia-leaf-contract.v1 只提供待证明的约束，不能选择指令、改写源或授权执行。实现限定为 weighted 和 wsp_clock_select 两个纯单块 u64 函数。目标集合为 Linux x86-64 和 [AArch64 五目标](../v5-arm-leaf)，共六个目标，不包括 Windows。

## 结果

| 共享声明与计划 | x86-64 字节 / 条数 | AArch64 字节 / 条数 | 有效输入 |
|---|---:|---:|---|
| 加权回绕运算 | 14 / 5 | 12 / 3 | 全部四元组 |
| 时钟选择 | 19 / 6 | 20 / 5 | 全部四元组 |
| 时钟选择并指定 CCMP | 19 / 6 | 16 / 4 | 全部四元组 |
| 限定合法时钟并指定 CCMP | 19 / 6 | 16 / 4 | 两个时钟值均不大于 6 |

6 个正例包含两次书写格式往返，对应 27 个拒绝对照。两种时钟计划的 Core 一致。更换 ARM 计划后 x86 对象保持不变。仅缩小适用域不改变对象。省略显式 exports 会改变本例 Core，故旧契约被拒绝。完整回执见 [observed.json](observed.json)。

## 语法

九行 ASCII，LF 换行，单空格分词，末尾保留换行。每行含义依次为版本、规范 Core 摘要、无显式效果、零局部栈、两行资源上限（正文最大字节、最多指令）、前置条件、返回值等式右端和一个按入口参数次序给出的前置条件见证。实例如下。

~~~text
hia-leaf-contract.v1
core 877484ea227fac83fbdb02feae3700936ae758ae39d88f65ee8a560452aae144
effects none
stack-local 0
x86_64 20 6
aarch64 16 4
requires all ule $actual_tick 6 ule $target_tick 6
ensures-return ite eq $actual_tick $target_tick $candidate_word $parent_word
witness 0 1 6 6
~~~

表达式采用固定元数前缀语法。输入名用美元符号标明，十进制常量范围为 0 至 2^64−1。add、sub、mul、and、or、xor 是二元字运算，算术按 64 位回绕。eq、ult、ule 对字比较。all、any、not 对布尔值操作。ite 接受谓词和两个字。无类型强制转换、自由变量、对返回值自身的引用或原始求解器输入。表达式上限 96 个词、16 层。要求见证满足前置条件，拒绝空域证明。删掉上例的前置约束并保留简化返回式会被拒绝。例如两个时钟均为 7，且父值与候选值不同，正确行为是保留父值。

## 核对顺序和边界

1. 在固定的 Hepta 检出上分别回验源和规范 v1，绑定 Core。两种架构的作者计划分别交给 [x86 检查器](../v5-leaf-plan)和 [ARM 检查器](../v5-arm-leaf)。复发射、解析对象代码段、核对真实字节和指令条数。
2. 先按两端现有字节解码器独立核对计划中的命名值和返回语义。再让 Z3 与 cvc5 核对 7 项联合义务。两个返回值必须对**全部**输入等于同一 Core，也必须彼此相等，Core 符合另写的规则。只对额外的三个后置条件使用前置假设。联合反例公式需双重不可满足，超时或未知均不能获批。两个求解器共享语义建模，不能据此排除建模错误。
3. 无效果覆盖限定的寄存器指令，零局部栈不包括 x86 RET 的调用者返回槽和 ARM 链接寄存器约定。调用约定、可用指令集、合法返回位置、模型与对象解析器可信。这里没有核对最终装载后的字节、任意内存、并发、异常平台行为、常数时间或性能。代码尺寸不代表延迟。未启动或安装任何目标代码。

## 离线复验

使用 CPython 3.12、固定 Hepta 检出 0785eef9cebb818efdf88cfb31617acaeb839466 以及 [已固定的求解器包](../v5-arm-leaf/dependencies.json)。H、Z、CV 分别指向干净检出和包含 z3、cvc5 的父目录。先审阅代码和模块清单，在可信的只读副本中运行。检查器不会自动安装依赖。移除 HIA_、HEPTA_ 环境选择器。运行期间文件不得更改。

~~~sh
set -eo pipefail
sha256sum -c SHA256SUMS
(cd .. && sha256sum -c v5-leaf-contract/modules.sha256)
python3 -I -S -B review.py "$H" "$Z" "$CV" | cmp - observed.json
python3 -I -S -B review.py "$H" "$Z" "$CV" --example | cmp - request.json
python3 -I -S -B review.py "$H" "$Z" "$CV" --check < request.json | cmp - reply.json
~~~

--check 从标准输入读取一个上限 256 KiB 的 UTF-8 JSON 对象。四个必填文本字段是 source、contract、x86_64 和 aarch64。请求不能指定路径或程序。成功退出 0，仅返回摘要与计数。结构、资源或证明失败时退出 2，给出诊断。缺失依赖、身份漂移、检查器内部异常均视为环境或工具错误，不能接受。该 CLI 尚未接入生产 MCP。
