# WSP 质量门与 FOSD 的双架构返回契约

[request.json](request.json) 包含完整的六参数质量门 v2 源码、一份返回契约、两份显式机器计划。[reply.json](reply.json) 给出经核对的 Core、目标对象、位置映射、正文计数和求解器查询摘要。相同接口也接受五参数 FOSD 规则。两个主契约均为 **requires true**，覆盖每个参数的全部 64 位模式。

| 规则 | 输入数 | x86-64 正文字节 / 指令 | 原 ARM 正文字节 / 指令 | 新 ARM 正文字节 / 指令 | 历史样例 |
|---|---:|---:|---:|---:|---:|
| [wsp_quality_gate](wsp_quality_gate.v2.hepta) | 6 | 211 / 52 | 152 / 38 | 132 / 33 | 320 |
| [wsp_local_fosd_select](wsp_local_fosd_select.v2.hepta) | 5 | 98 / 23 | 84 / 21 | 72 / 18 | 309 |

两份主契约按当前正文实测用量设上限，含末尾 ret。将任一上限减一都应拒绝。旧 ARM 计划超出新版预算，放回原预算后可以证明同一返回关系。切换 ARM 计划只改变五份 ARM 对象。这里不据指令数量推断性能或最优性。

## 证明了什么

- [质量门](wsp_quality_gate.contract) 的返回值是七位掩码。按从低到高的位序，分别指前五个输入有非有限数、mean/risk/calls 三项各自为负且非负零、j 最高位为 1 或无符号值不超过 margin、margin 最高位为 1、scope 不等于 2。负零与非有限数均按原始 binary64 编码判断。状态值为零当且仅当 [quality_clear.contract](quality_clear.contract) 的前提成立。
- **质量门恰有 96 个可达返回值**。若置位 32，则 margin 至少为 2 的 63 次方。此时 j 的最高位为 1，或 j 小于 margin，两种情况下都置位 16。双求解器对 Core、独立规则、两套字节模型、完整后置表达式验证七位上界、这一蕴含及清零充要条件，排除 32 种七位组合。重放另为其余 96 个掩码各构造一个输入，并逐项核对五个表达式。
- [FOSD](wsp_local_fosd_select.contract) 允许切换的条件为父动作属于 1、2、3，候选动作属于 0、4、5，CDF 余量为有限非负数（接受正负零），mean_gain 为有限严格正数，model_scope 等于 1。[通过条件](fosd_eligible.contract) 与 [回退条件](fosd_fallback.contract) 互补。证明返回值只可能为父动作或候选，且 **偏离父动作当且仅当通过条件成立**。返回值等于候选还有父动作和候选相同的情况。另列 29 个动作组合与边界见证，包括 9 个有效动作对、最小正数、正负零、无穷和 NaN。
- [observed.json](observed.json) 中 range 和 selection 的 witnesses 每行为期望值及按函数声明顺序排列的输入，输入用十进制字符串保存。两份主规则还重放固定 cases.json.gz 的 629 个期望值。逐例对照上述五个表达式和 ARM 具体寄存器模型。回归共有 11 个接受请求和 47 个拒绝请求，覆盖 v1/v2、旧预算、作用域、CCMP 条件失败时的 NZCV、错误位移和选择、保留寄存器、未知指令、伪改 Core、输入格式与资源边界。

## 核验链

1. 延用 [v5-leaf-contract](../v5-leaf-contract) 的九行 ASCII 前缀契约和同一份 contract.py。单个表达式最多 96 个词、16 层，位向量为 u64，条件为布尔，必须提供满足前提的见证。验证器只接收 source、contract、x86_64、aarch64 四段文本。审阅范围限定于 anchors.json 中登记的四个 Core。检查器可接受经证明等价、在所给预算内的显式新计划。重放还要求两份冻结计划的对象摘要与先前实测逐项相同。
2. 两套读取器用固定的 Hepta 接口回读原文和规范 v1。新规则各自的 v1 与 v2 输入只改变原文摘要，Core、规范文、机器对象、计划映射和证明摘要一致。x86 复用 [v5-leaf-plan](../v5-leaf-plan) 的计划及解码器，ARM 使用 [v5-arm-ccmp](../v5-arm-ccmp) 的三个模块和两个显式计划。每次检查重新发射、提取对象正文、按真实指令核对寄存器、条件、命名值与返回关系。ARM 再核对 LLVM 19.1.7 反汇编，全量重放另用 GNU objdump 核对两段 x86 正文的边界、字节和助记符。
3. 两个新增入口采用固定分组。四个无条件义务为两个返回均等于 Core、Core 等于独立的符号与指数规则、两端彼此相等。三个有条件义务为满足前提时 Core 和两个返回分别等于声明的后置表达式。每组的反例公式都须由 Z3 和 cvc5 判定不可满足。旧 38 条 ARM 计划的一次性七项合取在本机对照试验中曾令 cvc5 超过 2 秒限制。现预先拆成上述两组，每组保持原来的每求解器 2 秒上限，超时或未知均不通过。求解器共用语义模型，不能排除共同建模错误。
4. Linux x86-64 SysV 一份 ELF，AArch64 标量调用约定下 Linux 和 Android 两份 ELF、macOS 13、iOS 16 设备和 iOS 16 模拟器三份 Mach-O。每个新入口 6 个目标记录、5 份不同的对象字节。Linux 与 Android ARM 对象逐字节相同，ELF 本身不区分两套系统。Apple 目标由 LC_BUILD_VERSION 区分。假设调用方遵守 ABI，提供合法的返回地址。零局部栈不计 x86 ret 使用的调用者返回槽或 ARM 的 x30。没有链接、装载、签名、安装或运行目标代码，未验证最终进程、设备、OS 接口、侧信道、任意内存或并发行为。

## 离线复验

在受信的 Linux x86-64 环境中保留本目录与 v5-leaf-plan、v5-arm-leaf、v5-arm-ccmp 的相邻结构。使用 CPython 3.12、Git、libLLVM.so.19.1 版本 19.1.7 和 GNU objdump（本次为 2.44）。H 指向 Hepta 干净检出 0785eef9cebb818efdf88cfb31617acaeb839466，Z 和 CV 分别指向包含 z3 与 cvc5 的目录。包为 [固定的 Z3 4.15.4 和 cvc5 1.3.1](../v5-arm-leaf/dependencies.json)。先移除 HIA_、HEPTA_ 环境选择器。模块和源树在核验期间须保持只读。工具不会安装依赖。

~~~sh
set -eo pipefail
sha256sum -c SHA256SUMS
(cd .. && sha256sum -c v5-arm-complete/modules.sha256)
python3 -I -S -B review.py "$H" "$Z" "$CV" | cmp - observed.json
python3 -I -S -B review.py "$H" "$Z" "$CV" --example quality --v2 | cmp - request.json
python3 -I -S -B review.py "$H" "$Z" "$CV" --check < request.json | cmp - reply.json
python3 -I -S -B review.py "$H" "$Z" "$CV" --example fosd --v2 |
  python3 -I -S -B review.py "$H" "$Z" "$CV" --check
~~~

省略 --v2 可取 v1 原文。单独使用 --example 仍返回早期受限时钟示例，以下两行可在保留旧证据时逐字节验证兼容性。

~~~sh
python3 -I -S -B review.py "$H" "$Z" "$CV" --example | cmp - ../v5-leaf-contract/request.json
python3 -I -S -B review.py "$H" "$Z" "$CV" --check < ../v5-leaf-contract/request.json | cmp - ../v5-leaf-contract/reply.json
~~~

--check 从标准输入读不超过 256 KiB 的 UTF-8 JSON。请用保留整数精度的解析器处理 witness。成功时退出 0 并返回 JSON 回执，拒绝时退出 2，附 field、phase、code 和可得的行号及 UTF-8 字节范围。范围左闭右开，行号从 1 开始。证明失败时定位到未能证实的声明行，根因可能在更早的指令。将 request.json 中的 aarch64 132 33 替换为 aarch64 132 32 即可得到第 6 行指令数超限的拒绝。环境校验或工具异常也不得当作通过。请求不能指定文件路径、外部机器对象或执行动作。此处提供实验 CLI，尚未改动 Runtime 服务。
