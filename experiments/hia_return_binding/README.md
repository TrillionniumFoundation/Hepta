# 用 HIA 让返回值名称满足结构验证器的要求

一次真实的 `hepta.hia.agent-native.v1` 会话中，两个回绕 u32 参数的候选由七条标量操作降为五条。当前结构验证器去掉纯标量计算后，仍比较整个终结指令。因此把返回值从 v9 改名为 v7 会让它在开始等价求证前返回 unknown。这个结论没有证明程序不等价。

[可选的 HIA 工具](align.hepta.inc)读取一个小端 u64 的原件长度，随后是原件和提案的 v1 文本，各至多 65,536 字节。它只处理指定末尾格式的一函数、一块、一个 u32 返回值。只替换提案最后一条定义和 ret 中的数字名称，拒绝名称已被占用、前导零、超过八位、多个块、截断等情形。成功时返回新的**提案**。输入仍要独立解析并通过 Core 准入，输出也必须重新解析和证明。这个扫描器本身既不验证程序语义，也不判断是否值得替换原件。

| 输入 | 服务行为等价 | 离线验证器 | 含义 |
| --- | --- | --- | --- |
| [提案原文](short.hia.inc) | unknown | unknown | 返回值名称不同 |
| [保留返回名](aligned.hia.inc) | proved | verified | 实际调用 Z3 4.15.4 |
| 把常量 10 改成 11 | refuted | rejected | 两个输入均为零时，10 与 11 不同 |

独立的 [Lean 命题](Pair.lean)用 32 位字证明 \((ax+b)+(ay+b)=a(x+y)+2b\) 的相应右乘形式、当前常量特例、错误常量的反例和成功替换的长度界限。它没有证明解析器、机器码或求解器的实现正确。

## 已安装服务与本地复验

[去标识的实测摘要](service.json)来自 2026 年 12 月 30 日会话，只保留公开的算术输入、输出、配置、摘要及决定，不包含服务私有引用。先提交[原件](original.hia.inc)并冻结其 Core 为比较基线。实际评估必须在同一上下文内重新验证和发出基线与候选。最初传入另一上下文的基线时，服务拒绝了请求。更正后两份共享 ELF 均通过编码重算和独立 Safe Core 机器语义核验。后者受配置的调用者、装载器、可用栈、Z3 和指令模型前提限制。外部汇编器和 LLVM 发码均未使用，共享库调用了链接器。

12 组输入，每组实测十次，另有预热。原件与提案各有 120 次实测，冻结的返回值全部匹配。优化目标是整个共享库的字节数，两个文件均为 13,712 字节。因此评估结果为 unchanged，没有采用或部署。没有把指令数下降当成实际加速。外部成本未完整测量。

[离线重放](replay.py)按同一份 Core 核对 49 种名称组合及重复应用，另有 10 项拒绝控制。使用独立模型核对 HIA 工具生成的完整 ELF。离线步骤只复算服务样例值和验证状态，不重放受信服务或把摘要当成授权。

使用 Linux x86-64、QEMU AArch64 用户态、Python 3.14 与 z3-solver 4.15.4。H 是本仓库，C 是按[区域重建](../hia_arm64_regions)准备的目录，含 new.hepta 和 g3，LEAN 指向 Lean 4.19.0。

~~~bash
set -euo pipefail
umask 077
E="$H/experiments"
D="$E/hia_return_binding"
W=$(mktemp -d)
mkdir "$W/region"
cp "$C"/{new.hepta,g3} "$E"/hia_arm64_regions/{oracle.py,extend.py,anchor.S,result.jsonl} "$W/region/"
"$LEAN" "$D/Pair.lean"
TMPDIR="$W" python3 -IB "$D/replay.py" "$H" "$W/region" "$E/hia_arm64_core_json" | cmp - "$D/results.json"
~~~
