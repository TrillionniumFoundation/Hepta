# 显式转换旧 Core 与私有多返回值

该目录提供一个独立的 Linux x86-64 HIA 编译器 tuples，以及将原始 JSON 交给它的两个显式宿主入口。它们覆盖[历史直接渲染拒绝](../json.json)的 14 份输入。仓库原渲染器仍对这 14 份输入返回 E_HIA_ASSEMBLY_PROFILE。没有更改发布默认值。

## 使用

在基准仓库根目录，S 指向本目录，T 指向下文构建出的外部目录。命令只生成 ELF64 可重定位对象。

```bash
set -euo pipefail
python3 -IB "$S/normalize.py" upgrade-v6 examples/hia_program/counter.hepta increment |
    "$T/tuples" > increment.o
python3 -IB "$S/normalize.py" elaborated-core examples/hia_program/cooperative_task.hepta |
    "$T/tuples" > cooperative.o
```

[宿主入口](normalize.py)必须给出明确模式，重新检查原始字节。它不接受外来验证回执。

* `upgrade-v6` 调用仓库原有的 upgrade_core_to_v6。只处理 v1、v3、v4、v5 primitive Core，要求除 schema 外整个文档相同，先后验证两份程序。这里不处理有历史歧义的 v2。
* `elaborated-core` 要求原 nominal 输入已经通过结构和资源检查，并重新检查它生成的完整 primitive v6 或 v7 Core。保留输入、规范化摘要和显式导出集合。生成的内部协议辅助函数不能通过这条命令另行导出。
* 未声明导出的 primitive 程序需要显式列出标量入口。已有导出声明的输入拒绝覆盖。命令重验汇编和 Core 精确往返，输出[选择请求](../exports/README.md)和完整汇编。JSON 解析、复合类型展开与旧版本升级仍依赖宿主。目标代码由 HIA 直接生成。

## 14 份输入实测

[计划](plans.json)固定每份原始文件、模式、导出选择和预期对象。[执行记录](execution.json)包含 9 份 primitive 显式升级、5 份复合程序展开，全部通过。21 个标量入口共 227 次有界调用，含 1 次预期溢出陷阱。原始程序与选定 Core 的解释结果、步数、资源计数相同，机器调用返回值与解释结果相同。另有 28 个模式错配或入口误选保持拒绝。这里的资源计数取自解释器。

在相同显式转换后，[上级编译器](../legacy/README.md)已经能生成 11 个相同对象。另三项此前退出码均为 2。它们需要新的私有返回值布局，其中第三项还需要更宽的内部块。

| 原始输入 | 最多返回值 | 最大块参数 | 对象字节 |
|---|---:|---:|---:|
| cooperative_task.hepta | 5 | 6 | 11,312 |
| composite_v2.hepta | 5 | 6 | 15,936 |
| legacy_core.core.hepta | 4 | 25 | 78,568 |

## 原生接入边界

[作者](author.hepta)在固定上级源码上应用[二十处有序编辑](edits.hia.inc)，随后附加[三个 HIA 函数](tuples.hia.inc)。仅 v6、v7 显式标量导出 ELF 模式可在私有调用中使用四或五个返回值。公开标量导出仍限制为最多一个返回值。v8、v9 三结果限制不变。v6、v7 不允许返回借用。v8 起的返回借用来源字段移至函数记录偏移 272，写入、消耗和共享签名读取使用同一位置。

* 每函数记录仍为 320 字节。五个返回类型位于 [192, 232)，来源位于 [272, 312)，名称与入口序号区间 [240, 272) 不变。第四、五个调用输出的暂存区为 [1120, 1152)，返回 SSA 序号暂存区为 [1160, 1200)。
* 私有调用的栈结果区最多占 80 字节，四或五个结果从偏移 496 开始，其他调用仍从 512 开始。上边界均为 576 以内。临时参数最多占 400 字节，参数、结果和 SSA 槽互不覆盖。
* 仅未标记且显式标量导出的 v6 ELF 可使用第 17 至 25 个非入口块参数及相应入边。这些额外参数只接受 usize、u32、u8、bool、i32，不能承载资源或借用。共享借用图仍限于前 16 项。v9 原有两个附加纯标量位置的准入条件不变。附加表在私有工作区 [65536, 507904)，每块 144 字节，覆盖 3,072 块。普通函数参数和调用参数上限仍是 16。

[布局校验](verify_layout.py)按函数和赋值重建编辑位置，核对只有 11 个原函数变化。使用真实 HIA 局部分支和抽象的工作区字段读取，检查版本限制、块参数准入、地址、栈暂存区和迁移前后共享签名谓词。[局部结果](layout.json)有 10 个差异查询无解，2 个扩展场景可达，附加表 55,296 个字地址互异。未证明整个工作区状态、语法实现、机器翻译或任意程序的安全性。

[专项对照](boundaries.json)包括 37 份程序，16 项通过并执行 98 次，21 项拒绝。另用 12 份返回借用和 41 份多结果历史程序重放 160 次，原始输出与旧命令相同。需要动态调用的平坦入口另以原有 selfhost_elf 方式生成对象。该组专门覆盖返回来源字段迁移和共享借用读取。

[完整回归](coverage.json)保留 438 份汇编的输出和 18 份拒绝。56 份 JSON 中，27 份按原配置渲染后输出不变、15 份渲染后仍拒绝、14 份原渲染配置不支持。上一阶段 18 份显式请求、53 套历史计划、124 个 MCP 产物及 74 个拒绝对照都保持原结果。14 份显式宿主转换不计入原配置通过数。

## 复现

使用干净的 [12e3f4f](https://github.com/TrillionniumFoundation/Hepta/commit/12e3f4f69129d92593fc5a3c87b5bb4a3cd3e992) 根目录，L 为[上级构建](../legacy/README.md)，T 为工作树外的新目录。DELTA、PRODUCTS 和 W 同上级语料检查。构建只需这些 HIA 工具、shell 和基础文件工具。独立检查另需 Python 3.12、仓库依赖、Z3 与 GNU ld。

```bash
set -eu
ulimit -c 0
bash "$S/rebuild.sh" "$L" "$T"
python3 -IB "$S/verify_layout.py" "$T"
python3 -IB "$S/boundaries.py" "$T"
python3 -IB "$S/check.py" "$T"
python3 -IB "$S/corpus.py" "$T" "$DELTA" "$PRODUCTS" "$W/selector"
```

tuples.hepta 共 588,930 字节，含 167 个函数、2,033 个块、9,760 条操作。tuples 共 796,821 字节，三代 SHA-256 均为 `f5f2049d94439e6f6a6d60358bd9b1fce4195705a3b58df893fa839b450e2ece`。重建还核对作者、上级编译器与 B3。
