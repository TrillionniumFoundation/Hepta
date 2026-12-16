# 四个实际私有函数的条件定位桥

## 本次关闭的具体缺口

既有 `private-offset` 审计已将原始 HIA packet 的 64 个定义与实际 x86-64 object 对照，但仅靠 52 个 typed export 的符号元数据及紧邻后继关系，只能定位 60 个函数。`f32`、`f33`、`f34`、`f116` 是连续的私有定义，不能从缺失的导出符号猜测其起点。

本次读取原来已经产生并固定的完整 packet、object 和链接 ELF，划分三个已锚定的完整 caller：`f27`、`f30`、`f111`。总共 25,162 字节、3,855 条指令、32 个 `E8 rel32` 调用。完整源码中的 32 个调用按定义内的块和指令顺序逐一对应；所有已有目标均与此前元数据锚点一致。四个新增目标如下，坐标均相对于 object 的 `.text` 起点：

| 私有定义 | 起点 | 下一定义起点 | 区间字节数 | 一个实际调用位置 | 实际五字节调用 |
| --- | ---: | ---: | ---: | ---: | --- |
| f32 | 79075 | 79681 | 606 | f30:63283 | `e8 ab 3d 00 00` |
| f33 | 79681 | 106778 | 27097 | f30:73028 | `e8 f8 19 00 00` |
| f34 | 106778 | 111884 | 5106 | f111:197114 | `e8 1b 9f fe ff` |
| f116 | 220539 | 225709 | 5170 | f27:54349 | `e8 29 89 02 00` |

`f32` 还由另一个独立调用位置 `f30:66983`、五字节 `e8 37 2f 00 00` 得到同一目标。向后调用 `f34` 的 displacement 是 -90,341，故不能把四字节 immediate 当无符号地址直接相加。

在下述显式 producer 保真条件下，原来 60 个锚点保持不变，64 个定义现在都有定位。旧的“仅靠元数据仍缺四个”记录保留原样；本次没有把原记录改写成无条件完成。

## 真实来源与字节关系

原 packet 源版本是 `00497314c77a1858587cfc55431694d509295824`，实际 producer 源版本是 `e3b71fa442da4b67fffe3ef33875f86c86098b13`。原 packet 为 214,178 字节，Git blob `65e149f54f4838f7a940cfb8e1a513bc93e8f630`；object 为 269,168 字节，Git blob `9250910c168c65f4b56890b443f1d2ae137d2f5c`；链接 ELF 为 724,992 字节，Git blob `5f6cadc2e92a69654e2e44bad285881c1f266dd8`。

object 的完整 `.text` 为 263,382 字节，始于 object 文件偏移 64。该完整字节串在原链接 ELF 中恰出现一次，起于文件偏移 460,192。本次对全部 64 个条件区间分别验证 object 与链接 ELF 的完整字节相等，记录各自 SHA-256 与 Git blob。这个检查描述真实文件内容，不执行其机器码。

完整原始来源已由此前公开的 `5bd4118cde88a289b2bd5ccc43b1f337677c0b51` 私有定位证据绑定；底层已有原生来源证据来自 `095b5ecf45fa5b5d34f668a77fd58b4e29e82565`。本次不重新上传这些 archive，也不补写旧运行未观察到的终态数据。`SOURCE_RELATION.json`、`CALLS.json`、`EMITTER_RULE.json` 是小型派生关系；完整 473,313 字节指令展开保留本地，其内容摘要和原始输入 hash 在 `DERIVED_INPUT_PINS.json` 中公开。

## 真实 emitter 与 Lean 条件证明

固定 producer 的 HIA 源 `current_budgeted_core_object.hepta` 为 346,599 字节，Git blob `0c6bcb83bd05cb1aceb4ac8f896ca919627108c3`。本次完整保存并逐字对照实际 `f12/f14/f15/f65/f68/f69/f71/f72`，不是给一个新写的假想后端证明后套用到旧机器码。

`f12` 的内部调用路径先由 `f68` 写入 opcode 232，再通过 `f14` 记录种类为 1 的 relocation。`f14` 保存当前 cursor、种类和目标定义 ordinal，并写四字节占位。固定 `f15` 的对应分支调用 `f72` 写入：

```text
low32(sub64(sub64(start[target], immediate_start), 4))
```

`f65` 在序言之前记录每个定义的起点，所用次序包含所有私有定义。上述函数完整源码、选定无环路径的有限 SSA 表达式和每个调用位置保存在派生证据中。

`HiaPrivateCallData.lean` 包含完整 32 个实际调用的五字节数据及关联位置，用普通 `decide` 的内核归约检查 little endian 字段、带符号目标和相对字段的一致性。没有使用 `native_decide`。`HiaPrivateCallLocations.lean` 证明：

1. 在实际 text 范围内，将对象头 64 字节、opcode 后一字节的 immediate 位置代入真实 `f15` 的两次 u64 环绕减法，再取 low32，与相对字段公式相等。
2. 在这些有界坐标内，相对字段关于目标位置是单射，因此同一字段不会指向两个不同的 text 内起点。
3. 在 `PreservedCallRelocations starts` 的显式条件下，全部观测调用对应的定义起点等于其观测目标；四个具体定位结论随之成立。

两个最终模块的 12 个命名定理均由 Lean 4.19.0 实际检查，全部打印 axiom 依赖，成功输出仅依赖 `propext` 和 `Quot.sound`。编译数学模块时固定 60 秒工作预算、3 秒收尾；不扩大预算，不采用 `sorry`、自加公理或可信外部求值。

## 保留下来的条件

`PreservedCallRelocations` 是待证明的编译器桥，不是已经证明的结论。它要求：接受的函数名正确映射到声明 ordinal；每个源调用按块和指令次序恰好产生一个内部 E8；其他操作不插入额外 E8；实际 native producer 保持已捕获 HIA emitter 的含义；原输出确实来自该 producer；有限 x86 字节划分器对所接受指令格式给出正确长度。

这里核对真实输出和完整源码，并将它们的连接条件明确暴露出来。没有对源码 parser、所有 emitter 路径、整个 x86 decoder、整个 native producer 做 refinement 证明。证明既不声称四个函数自身的所有指令安全，也不声称它们的返回值、栈/寄存器、并发、资源权限或性能已被证明。定位映射闭合不等于整编译器或整 ISA 的证明闭合。

三个完整 caller 的所有局部跳转目标都落在该 caller 的已划分指令边界上。有限划分器遇到未列举的格式会拒绝；它不通过搜索任意字节 `e8` 来猜函数关系，也没有调用外部 disassembler。

## 原检查、失败和独立读回

本次新增四次数学检查：`data001` 失败、`data002` 成功、`locations001` 失败、`locations002` 成功。前者缺少显式可判定实例；修复仅添加该实例。后者引用了基础库中不存在的未限定名字；修复仅将三个既有不等式的证明改为 `omega`。两个失败源码、stdout 和精确修复 diff 均保留；失败中的 `sorryAx` 由门禁拒绝，没有作为成功 artifact 使用。

两个早期纯数据失败也保留：有限划分器最初未列出真实出现的 `AND rAX, imm32` 格式，随后补入这一格式；另一次有限 SSA 表达式的 tuple 与 JSON array 比较采用了错误的宿主表示相等判断，改为保持全部操作数、边和值不变的 JSON 表示比较。两者均未执行 HIA/native target。

每次数学检查原始记录包含完整 809 项 checker 清单，共 1,112,172,193 个逻辑字节，12 个内部 symlink 的明确映射，实际复制的 source/import、过程 owner 及运行器的前后完整 hash 和物理身份。终态有 kernel `ECHILD`。原 owner 同时明确 `historical_descendant_inventory_complete=false`；本次不会把它升级为全过程每个后代均已观察。

独立 reader 只使用标准库读取数据，不 import 项目代码或 checker。它校验整个输入关系和四次原检查，然后逐一重新读取全部消费文件；首次独立读回为 901 个唯一普通文件、936,757,470 字节，全部不变。逻辑 checker 字节数与唯一实际读入字节数不同，原因包含 symlink 去重及本次证据范围；二者不能互换。完整物理清单留本地，公开的是移除物理字段的派生摘要。

## 一项依赖清单更正

同一证据提交还更正前一版 tick `DEPENDENCIES.json`：旧匹配器只识别无点号的模块名，漏报 `HiaInitializationPrefix.lean` 的 `import Lean.Elab.Tactic.Omega`。该 import 本来就存在于已检查源码和固定 Lean toolchain。本次补全这项标准库依赖，明确 external import；不改任何 tick Lean 源码或定理，也不重跑此前数学/原生检查。

本次不修改产品 HIA 后端，不推广到 main，不授予 normal/cold/native 性能资格。它关闭的是此前明确缺失的四个实际位置在显式 producer 条件下的源到字节映射；剩余更强的编译器保真与完整机器语义仍作为独立工作项保留。
