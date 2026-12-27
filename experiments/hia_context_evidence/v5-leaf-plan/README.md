# 可编辑的 HIA 叶函数机器计划

这份离线原型把 HIA 源、物理指令和验收条件分开交给代理编辑。原始文本仍用 hia-asm.v2 或 v1，规范化输出固定为 v1。计划采用本目录独立的 hia-leaf-plan.v1。未修改正式 HIA 语法、v5 计划协议、Runtime 或 MCP 服务。

## 结果

以 Hepta 提交 1f4cca1f35bd5ee2b93d5c3d8b9e92b676192636 的官方解析器、Core 验证器、Code 编码器和 write_elf_object 复验。53 份显式计划覆盖 51 个不同 Core，其中 scalar-general 有 47 个不同 Core 和 49 份计划，另有原 WSP 的三条规则以及 merge_bits。原文 50 份为 v2，3 份为 v1。33 份使用 Core v8，20 份使用 v9。

- 全部原文与各自规范 v1 组装出相同的 Core 字节和相同的 ELF，53 个对象摘要均与历史产物一致。GNU objdump 独立核对了 902 条指令边界、字节及助记符，覆盖全部 3,336 个正文字节。
- 每个计划同时检查原始值与返回关系。858 条可直接关联到 Core，其中 681 条为值、116 条为复制、8 条为比较标志、53 条为返回指令。另有 38 条辅助指令和 6 条布尔清零指令，只给出可追溯的消费者。
- 47 个拒绝对照通过，包括结果正确但标注错误、错目标、错 ABI、错误效应、伪寄存器、未定义标志、过期补丁和定位凭据。其中未计入候选筛选时的额外拒绝。完整摘要及各计划对象、收据哈希在 observed.json。
- 本次未执行目标程序，没有性能测量或全局最优结论。验证器不选择计划、不插入寄存器分配、不重排机器指令。另一个合法 weighted.alt.plan 调整乘法寄存器、复制位置和加法输入，Core 不变，两个 14 字节正文不同。显式添加的恒等复制也按原样保留。

## 重放

在本目录使用 Linux x86-64、Python 3.12、GNU objdump、Git，以及本地 Z3 4.15.4、cvc5 1.3.1。H 为上述提交的干净源码根，Z 和 CV 分别为包含 z3 和 cvc5 Python 包的父目录。三个目录均由操作者预先审核，不接受请求中的路径。两个求解器装在同一目录时，后两项可相同。启动时禁用所有 HIA_ 与 HEPTA_ 环境选择器。脚本无下载或安装步骤。

~~~sh
sha256sum -c SHA256SUMS
python3 -I -S -B replay.py "$H" "$Z" "$CV" | cmp - observed.json
python3 -I -S -B client.py "$H" "$Z" "$CV" < samples/weighted.check.json
python3 -I -S -B client.py "$H" "$Z" "$CV" < samples/weighted.choices.json
python3 -I -S -B client.py "$H" "$Z" "$CV" < samples/wsp_clock_select.choices.json
~~~

单次 client 读一个 UTF-8 JSON 对象，标准输出一个 JSON 响应，拒绝时返回码 2。启动时检查 Git 身份与工作树，禁用 Git 网络协议和可选锁。复验器仅将自生成的对象放入匿名内存文件交给 objdump 静态读取。API 预热后的请求阶段另用 Python 审计钩子观察 open、网络、子进程等事件，本次均为零。钩子只能观察部分 Python 事件，不能充当系统沙箱。

cases/scalars.json.gz 已包含迁移后的 49 份计划、原文、Core 和原对象摘要。可额外对照相邻的旧档案，convert.py 只接收 SHA-256 为 03e60ac1a8361910850557dbbcacb89f98438e2769e1b5fb7e9d2dac91b901be 的原始 campaign.json。迁移时将旧方案中的复制显式列出，保留原顺序、目的寄存器、操作数交换和常数宽度。

~~~sh
python3 -I -S -B convert.py ../scalar-general/campaign.json | cmp - cases/scalars.json.gz
~~~

cases/leaf.json 包含另外 4 份计划。其对象摘要来自 v5-wsp-fast/objects，原 proof.json 的 SHA-256 为 1f7d5d37a5096a05b66c385d6125964dd86e4056e5f30ef3e8b9b2414db2d883。常规重放只用本目录和已审核的依赖。

## 如何写计划

限定 ELF64 ET_REL、Linux SysV AMD64、一个纯函数、一个基本块、一个 u64 返回值和一到六个 u64 参数。允许隐式单入口或同名单导出。源和计划分别至多 32 KiB 和 16 KiB，至多 128 个 Core 操作、160 行计划指令和 2,048 个正文字节。支持无符号比较、布尔合并、选择、u64 常量、按位运算和回绕加减乘。catalog 返回实际准入清单。

例如 samples/weighted.plan 对应 samples/weighted.hepta 中的 (x × gain + bias − charge) mod 2^64。头由 describe 返回，固定目标、Core、入口、参数名与 ABI 顺序。代理自行填写对齐和所有机器指令。

~~~text
hia-leaf-plan.v1
target x86_64-unknown-linux-gnu sysv-amd64
core e080725cd1576eb145cf579792ee882f61c906b85884b05f908c20f61cdc476d
entry weighted
bind x rdi
bind gain rsi
bind bias rdx
bind charge rcx
align 16
imul rdi rsi => product
add rdi rdx => total
mov rax rdi => total
sub rax rcx => result
ret
~~~

- ASCII、单空格、LF、末尾换行。对齐取 16、32 或 64。目的寄存器在前，允许 rdi、rsi、rdx、rcx、r8、r9、rax、r10、r11，返回寄存器为 rax。未初始化读取、栈操作、被调用者保存寄存器、数据访存、分支、调用、重定位及任意裸字节均拒绝。唯一 ret 要求 ABI 已提供有效的返回槽。
- mov、imul 和无后缀的 add/sub/and/or/xor/cmp 接收两个寄存器。后六项可明确选择 .i8 或 .i32，按有符号数扩展。立即数可引用 @常量名或给出十进制有符号 32 位整数。mov32 使用零扩展，mov64 发射 64 位常数。shl、shr 的移位量限 1..63。
- cmov.cc 和 set.cc 支持 e、ne、a、ae、b、be。set.cc 是唯一的双指令伪操作，按固定规则发射 mov32 清零和 8 位 setcc，均保留在映射中。cmp 定义六种无符号条件，其余普通算术与逻辑指令仅建模零与非零。乘法和移位后不可直接读标志。
- 每行的 => 名称断言结果等于该 Core 值。cmp 断言该 Core 比较谓词对应的标志位。布尔寄存器必须为规范的 0 或 1。=> - 表明此步没有直接等价值，必须沿寄存器或标志依赖连到已证明断言。机器指令经再次解码核对形式、寄存器、宽度和常量。计划声明的值相等只说明语义相等，无法证明优化历史中的唯一来源。

## 嵌入只读工具

初始化可信依赖后，适配层调用 hia_leaf_plan.handle(request) 接收 JSON 兼容字典，或调用 handle_json(raw) 接收 UTF-8 字节。建议在 MCP 主机使用独立受限工作进程，串行请求，禁止动态切换编码后端。公开接口没有路径、外部对象、执行、部署或联网参数。仅启动器调用 Git，单次请求返回数据，不写文件。以下示例中 q 是已经读入的 samples/weighted.check.json。

~~~python
from hia_leaf_plan import handle

checked = handle(q)
assert checked["ok"]
spot = handle({**q, "action": "locate", "receipt": checked["receipt"], "object_offset": 74})
assert spot["direct_origin"]["source"]["line"] == 6

bad = {**q, "plan": q["plan"].replace("sub rax", "add rax")}
choices = handle({**bad, "action": "choices", "line": 13})
assert choices["ok"] and len(choices["accepted"]) == 1
fixed = handle({**bad, "action": "apply", "patch": choices["accepted"][0]["patch"]})
assert fixed["ok"] and fixed["plan"] == q["plan"]
~~~

| action | 附加字段 | 输出或拒绝条件 |
| --- | --- | --- |
| catalog | 无 | 目标、寄存器、形式、Core 操作和上限 |
| describe | source | 规范 v1、Core 身份、值和原位置、计划头 |
| check | source, plan | 完整收据、逐指令映射、原文和规范文位置表、无直接指令的路径 |
| locate | source, plan, receipt, object_offset | 重新验证整个收据并定位对象文件内的一个字节，拒绝元数据和过期凭据 |
| choices | source, plan, line，可选 alternatives | 枚举有限的同行替换或使用给定的至多 8 个候选，完整验收每份计划，返回通过与拒绝两组，不选优 |
| apply | source, plan, patch | 检查源、Core、原计划和旧行的绑定，重新证明编辑后的完整计划，返回新文本和收据 |

失败响应包含 ok=false、executed=false 和 diagnostic。可定位的错误给出 plan_span、origin 或 source_span。所有行列从 1 开始，字节区间为从 0 开始的左闭右开范围。请求最大 128 KiB，未知字段、重复 JSON 键、浮点数和多行替换拒绝。apply 的补丁只是编辑描述，任何改动都需重验，哈希不提供签名或用户授权。choices 的 ok 表示搜索完成，合法候选可以为零。错误的目标、Core 和 ABI 头必须通过 describe 重新核对。

weighted 的 ELF 文件偏移 74 对应正文偏移 10、计划第 13 行、源第 6 行的减法。换成带中文注释和 CRLF 的等义源后，对象相同，原凭据被拒绝，更新凭据后定位为第 7 行。WSP 时钟规则的 ELF 偏移 70 对应临时 cmov.e，direct_origin 为空，consumer_origins 指向第 11 行的最终选择。常量来源和仍未覆盖写入的参数另行记录。WSP 的第 13 行可把 cmp.i8 改成 cmp.i32，正文从 19 字节变为 22 字节，Core 和语义不变。

## 证明边界

官方 API 对原文和规范 v1 的 Core 逐字节回验。独立窄解码器检查 ELF 结构、单一入口、无重定位和整段寄存器指令，建模 64 位位向量、条件选择和数据依赖。Z3 对原始断言检查是否存在任何输入使任一断言失败。早期直接提交同一原式时，cvc5 在 7 份加乘 DAG 上未能在限时内给出结论。现在仅在 cvc5 查询中对加乘交换两侧做一致排序；凡有交换，同一反例查询中也包含任意两个 64 位数的加法与乘法交换律反例。此操作不改变发射字节。两次查询均须 unsat，限时各 2 秒，未知或不一致均拒绝。收据记录两份公式哈希、交换节点数和断言总数。

两套求解器共享同一符号模型，cvc5 还依赖上述公式遍历。解码器、官方解析与 Core 验证器、宿主工具链及求解器属于信任边界。这里验证受限指令集与给定 ABI 下的返回关系和局部值断言。尚未覆盖任意控制流、浮点、系统调用、侧信道、硬件行为、链接和加载环境。超时限制也不能替代主机级内存与 CPU 配额。
