# 终端动作选择的显式机器计划

[Runtime 固定 Core](https://github.com/TrillionniumFoundation/hepta-runtime/tree/97364c097d9169887d2c858842567942c050fe9a/tools/wsp-quality/terminal_majority_v1) 绑定摘要 ccad7143de5da67d7049c47f6d753bcb2f390a891ff034823ca746b323824fc0。用 HIA v2 书写，先与规范 v1 重装配及官方 Core 核对。两种架构的四个计划都只包含纯标量寄存器指令，调用方给出动作和 binary64 原始位型，结果为动作或显式拒绝码。

| 计划 | 正文字节 | 指令含 ret | 主要选择 |
|---|---:|---:|---|
| x86.plan | 93 | 19 | 用独立的零常数处理负零 |
| small.plan | 87 | 18 | 对负零复用已在寄存器的整数 4 作为极小正数的位型，仅用于两个阈值判断 |
| arm.plan | 72 | 18 | 显式比较和条件选择 |
| csinc.plan | 64 | 16 | 两个条件递增代替两个立即数装载和相应的选择 |

动作超出 0 到 5 返回 7，优先于概率拒绝。其余情况下，概率非法返回 6。正负零均合法。合法时非终端动作保持不变，终端动作仅在概率严格超过 0.5 时返回 5，否则返回 4。复用整数 4 不保持概率位型本身，禁止推广到输出这个概率或对其做其他操作的函数。

[check.py](check.py) 重新组装、逐指令检查编码和声明、建立源码归属，分别验证锚点和返回值，再做跨计划全输入比较。Z3 与 cvc5 都必须拒绝反例。比较基于无符号位向量的决策关系，两个求解器共享指令模型。ARM 额外使用 LLVM 19.1.7 反汇编。增量编码器 [increment.py](increment.py) 只添加显式 CSINC，检查 CINC 别名及条件反转。14 项语义错误和 2 项非法寄存器对照必须被拒绝。Linux ARM 与 Android 的 ELF 可以相同，不能依此推断可安装性。

## 证据可用性

原执行环境中跨计划 9 项联合反例查询的两个结果均为 unsat。该执行环境断线，原 227,614 字节明细未取回。[recovered.json](recovered.json) 仅保存当时读到的查询摘要与重建后的静态 ARM 结果，不是完整的原始收据。这里的脚本从开发时的源码文本恢复。另一个干净检出核对了相同的 Core，重新发射了 ARM 对象、回读各段并对照反汇编。该主机 LLVM 二进制不同且没有配齐两个求解器，没有以此主张重做了完整的全域证明。脚本仍要求原依赖，不接受缺项。此次静态重建没有运行任何目标对象。

## 独立复算

H 为 [Hepta 0785eef](https://github.com/TrillionniumFoundation/Hepta/tree/0785eef9cebb818efdf88cfb31617acaeb839466) 的完整干净检出。依赖见相邻 [v5-arm-leaf](../v5-arm-leaf) 及 [v5-leaf-plan](../v5-leaf-plan)，需 CPython 3.12，Z 和 CV 各为 Z3 4.15.4 和 cvc5 1.3.1 的包根目录。保留这三个目录的相对布局。运行后核对联合查询摘要及两种 ARM 对象摘要。

~~~bash
set -euo pipefail
sha256sum -c --quiet inputs.sha256
python3 -I -S -B check.py "$H" "$Z" "$CV" > new.json
python3 -I -S -B - <<'PY'
import json
a = json.load(open("new.json"))
b = json.load(open("recovered.json"))
assert a["agreement"] == b["agreement"]
for key, prefix in [("arm", ""), ("csinc", "csinc/")]:
    for target, sha in b["static_arm_recheck"][key]["hashes"].items():
        assert a["objects"][prefix+target]["sha256"] == sha
assert len(a["refused"]) == 16
PY
~~~
