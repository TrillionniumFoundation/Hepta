# 复合 JSON 原生展开至首个完整函数

本实验从[第一遍检查](../advance/README.md)继续进入 records、advanced 和 terms。Linux x86-64 上，HIA 控制器调用 11 个固定原生模块，HIA 流解码器恢复 Core。单函数的 3 份原文已从 JSON 生成与独立基线逐字节相同的 HIA 汇编和 ELF 对象。另 2 份原文包含多个函数以及任务助手，本实验只返回首个完整函数，明确拒绝以它替代全程序。

## 重建与复核

在干净的 [12e3f4f](https://github.com/TrillionniumFoundation/Hepta/commit/12e3f4f69129d92593fc5a3c87b5bb4a3cd3e992) 根目录运行。S 指向本目录，D 是[原生组件](../composite/README.md)构建，Z 是[第一遍检查](../advance/README.md)的构建。L 和 R 是工作树外两个新目录。其余变量沿用上一步。独立复核使用 Python 3.12、仓库依赖和 Z3 4.15.4。

~~~bash
set -euo pipefail
ulimit -c 0
bash "$S/rebuild.sh" "$D" "$Z" "$L"
bash "$S/replay.sh" "$L" . "$R"
python3 -IB "$S/audit_lower.py" "$COLD" "$SHA" "$O" "$D" "$B" "$J" "$X" "$Y" "$Z" "$L" "$R"
python3 -IB "$S/verify_lower.py" "$D" "$L"
~~~

[构建](rebuild.sh)和[重放](replay.sh)都不调用 Python。宿主工具处理文件、拼接、摘要、超时和进程启动。两代 HIA 编译器独立重建，固定 [33 项输入](input.sha256)和每代 [28 项中间及最终产物](output.sha256)。[重放计划](plans.list)另行核对原始输入、处理记录、首个函数、完整 Core、汇编和对象。此处没有赋予执行或发布资格。

## 原生路径

[调用编辑](handoff.hia.inc)保留第一遍结束时的所有权状态。[绑定表](table.hia.inc)增加三个独立模块。[分派](routing.hia.inc)检查活动模块、动作、阶段、请求、序号和槽数量。[处理循环](lower.hia.inc)沿用类型工作区，支持参数与[部分初始化记录](partial.hia.inc)。[收尾](finish.hia.inc)取得完整函数令牌，查询元数据，将函数工作区借给外层模块，检查首个对象标识，并取得全程序或下一函数的消息。没有模拟原生语义。此路径只接受一个完整的函数流块、无任务助手元数据及一个外层流块。

flow 从标准输入读取原始 JSON。输出为 HIAPAS01 开头的内部记录。unpack 读取由一个模式字节和整份记录组成的输入。F 模式返回首个完整函数，P 模式要求外层已经完成。只对固定生产者的完整绑定记录运行此解码器。它依赖原始模块和记录的来源，不能单独证明提交者有权提供任意对象引用。

~~~bash
env -i PATH= "$L/flow" < examples/hia_program/partial_record.hepta > "$R/record.bin"
{ printf P; cat "$R/record.bin"; } | env -i PATH= "$L/unpack" |
    env -i PATH= "$L/render" | env -i PATH= "$L/borrowed" > "$R/record.o"
cmp "$R/record.o" "$R/partial_record.o"
~~~

[流入口](unpack.hia.inc)定位首个函数与外层消息。[容器解码](decode.hia.inc)跟踪剩余项和标点。[标量解码](scalar.hia.inc)分别使用函数请求和外层请求各自的源位置，处理字符串、布尔值、空值和非负整数，并依据唯一的首个函数标识绑定完整对象。复用[源数据遍历](helpers.hia.inc)，限可打印且无需转义的 ASCII 字符串、128 层栈和受限输出尺寸。完整 Core JSON 的字段顺序可与规范化结果不同。独立复核比较整个规范化 Core 和最终机器产物。

## 结果

下表仅列 5 份原文，从注册开始计数。按键排序的 5 个版本也通过独立比对。每一项的首个完整函数都与原始程序独立验证结果一致。

| 源文件 | 类型服务 | 内核调用 | 载荷 | 完整 ELF 对象字节 |
|---|---:|---:|---:|---:|
| cooperative_task | 57 | 290 | 409 | 等待下一函数 |
| generic_owned_enum | 24 | 138 | 191 | 3,000 |
| partial_record | 37 | 174 | 253 | 1,672 |
| stored_loan_record | 35 | 184 | 259 | 1,600 |
| composite_v2 | 43 | 234 | 325 | 等待下一函数 |
| 合计 | 196 | 1,020 | 1,437 | 6,272 |

[独立重放](audit_lower.py)先运行原始 schema，再捕获冷链各真实内核的输入、应答和工作区身份，逐条核对原生产物。保留此前 11 项注册错误和 5 项第一遍错误。此前仍可通过第一遍的变体错误已在本阶段拒绝。5 份既有语义拒绝对照、4 个链接声明错误和 4 个流错误均拒绝。详见[记录](evidence.json)。

## 验证边界

[独立模块检查](modules.py)逐一调用原有汇编器验证 11 份模块来源，对 70 个控制器函数使用实际模块接口执行仓库的函数体、调用、控制流和资源检查，核对模块顺序、全部机器体和 22 个调用点。最终实验 ELF 为 2,281,766 字节，各次汇编仍受原有 1 MiB 限制。

**控制器的合并源码仍未获全程序准入。** 展开后为 665 个函数、493,331 个节点，合并完全相同的函数后为 409 个函数、357,757 个节点，两者都超过 262,144 节点原门槛，仍返回 E_HIA_LIMIT。实验只取得单模块检查与独立重放证据。完整用户程序、发布和生产默认条件均未放宽。

[局部位向量复核](verify_lower.py)在已提供回复缓冲和对齐字读取语义下检查角色表、请求与阶段对应关系，以及函数和外层对象的消息头。[结果](proof.json)含 4 组无差异查询和 9 组可达性查询。未覆盖通用令牌语义、全部机器指令或操作系统行为。
