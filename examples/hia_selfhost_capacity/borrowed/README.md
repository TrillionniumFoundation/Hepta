# 显式选择借用参数入口

这个实验性 Linux x86-64 编译器在原始汇编前接受一行入口选择，生成一个只导出 `f0` 的 ELF64 可重定位对象。原生 HIA 解析请求、核对函数签名、生成参数准备及返回值代码，并将直接调用指向指定函数。使用者无需在模块内另写中转函数。常规调用和发布默认值保持原状。

## 示例

在基准仓库根目录执行。B 指向下文的外部构建目录。使用新的目标文件。

```bash
set -euo pipefail
{ printf 'bufread(count_lf)\n'; cat benchmarks/hia_source_scan/scan.hepta; } |
    env -i PATH= "$B/borrowed" > count_lf.o
objdump -d count_lf.o
```

支持 HIA 汇编 v1、v2 两种写法，程序版本为 v8、v9。`bufseed` 限 v9。第一行必须指定一个函数名，随后换行。选择请求与已有导出声明、其他选择行、HBR1 标记及 selfhost_exec 互斥。类型、参数顺序、返回值数量和效果掩码都必须精确匹配。

## 调用约定

`f0` 接受三对指针与 64 位长度，按 System V AMD64 顺序传入 a、b、c，返回 u32。a 只读，b 和 c 可写。调用者负责传入三个有效、互不重叠、在调用期间存活的缓冲区及其真实长度。没有对任意外部指针的有效性保证。下表中的整数按小端序读写。

| 请求前缀 | 目标签名 | 效果 | 映射 |
|---|---|---|---|
| bufread | (readbuf) → u32 | read,trap | 传 a |
| bufpair | (readbuf,mutbuf) → u32 | read,write,trap | 传 a、b |
| bufseed | (readbuf,mutbuf,u32) → u32 | read,write,trap | 传 a、b 和 c 前 8 字节的低 32 位 |
| bufat64 | (readbuf,usize) → u32 | read,trap | 传 a 和 c 前 8 字节的索引 |
| bufedit | (mutbuf,usize,u8,bool) → u32 | read,write,trap | 传 b、a 的前 8 字节索引、第 9 字节增量、第 10 字节标志 |
| bufword | (mutbuf) → u64 | read,write,trap | 传 b，逐字节将结果写入 c，成功返回 8 |

前五项正常返回目标函数的结果。`bufedit` 标志必须为 0 或 1，其他值返回 0xffffffff 并跳过调用。三种读取额外标量的模式在参数不足时先陷阱。`bufword` 保留旧中转函数的可观察顺序，先调用目标，再逐字节检查并写入结果。c 不足 8 字节时已有的结果前缀和对 b 的修改不会回滚。

[HIA 作者](author.hepta)在[上级源码](../normalize/README.md)上执行[八处编辑](edits.hia.inc)，附加[选择与签名](admission.hia.inc)及[机器码生成](emit.hia.inc)。模式字段位于工作区 [1200, 1208)，紧接此前的五个返回值序号。每轮解析都重置模式。借用选择只允许一项，复用原有名称查找与保留名称检查。发现阶段记录目标序号，布局和输出阶段直接编码该目标的 rel32 调用。原有 64 字节栈帧容纳全部参数和单个返回值。

## 结果与范围

[固定计划](plans.json)覆盖 12 份模块的 17 个入口，其中 10 份为原始汇编，2 份为按仓库原配置渲染的 JSON。未选择入口时这 12 份仍拒绝，上一代编译器也拒绝新请求。[逐项重放](execution.json)检查两种写法产物相同、目标序号与 rel32、旧中转对象和新对象的全部原函数体机器码相同。17 个新对象实际调用 1,070 次，其中 6 次预期越界陷阱。所有对象总长度从 104,912 字节降至 99,568 字节。没有测量运行时间。

[专项测试](boundaries.json)接受 22 个正确选择，覆盖同前缀不同名称、首项及非首项目标，共 1,166 次调用，含 120 次预期陷阱。用有效共享缓冲区观测写入前缀，覆盖所有布尔参数字节。另有 59 个错误请求在两代编译器上均返回退出码 2 且无输出，包括六种模式两两互换、错误版本、签名偏差和入口混用。

[局部校验](verify_bridge.py)重建编辑，核对仅六个原函数发生改变。它在抽象的字段读取、状态变更与 f45 小端写入接口上解释真实 HIA 局部代码。[结果](proof.json)中 8 个差异查询无解，6 个签名在最后一个函数槽可满足。另核对所有模式的新增指令字节。证据范围不含完整解析器、内存模型、处理器执行、端到端翻译正确性或任意代码的安全性。

[全量复核](coverage.json)用冻结的 510 份仓库输入和[两份增量](../delta.json)进行逐文件分组。每份文件按本次计划计入且仅计入一条主路径，部分文件可以生成多个对象。以下数字表示已检查产物的文件数。全量脚本不执行这些产物。

| 格式 | 原路径 | 显式标量选择 | 显式借用选择 | 专用 HBR1 | 宿主升级或展开 | 合计 |
|---|---:|---:|---:|---:|---:|---:|
| 汇编 | 438 | 5 | 10 | 3 | 0 | 456 |
| JSON | 27 | 13 | 2 | 0 | 14 | 56 |

原路径在汇编中仍拒绝 18 份。在 JSON 中，原渲染器对 14 份报告 E_HIA_ASSEMBLY_PROFILE，渲染成功后仍有 15 份需要选择入口。全部 JSON 此处仍经宿主处理，包括 9 份显式升级与 5 份复合类型展开。3 份 HBR1 走既有专用选择器。原调用记录摘要、53 套历史计划、124 个 MCP 产物和 74 个历史拒绝对照均保持不变。该表只适用于本次固定语料和指定模式。

## 复现

在干净的 [12e3f4f](https://github.com/TrillionniumFoundation/Hepta/commit/12e3f4f69129d92593fc5a3c87b5bb4a3cd3e992) 根目录运行。S 指向这个目录，T 为[上级构建](../normalize/README.md)，B 是工作树外的新目录。DELTA、PRODUCTS 和 W 同上级回归。构建用原生 HIA 工具、shell 与基础文件工具。独立验证另需 Python 3.12、仓库依赖、Z3 4.15.4 和 GNU binutils。只对已核对的本地语料及脚本自带样例执行机器码。

```bash
set -eu
ulimit -c 0
bash "$S/rebuild.sh" "$T" "$B"
python3 -IB "$S/verify_bridge.py" "$B"
python3 -IB "$S/boundaries.py" "$B"
python3 -IB "$S/check.py" "$B" "$PRODUCTS"
python3 -IB "$S/corpus.py" "$B" "$DELTA" "$PRODUCTS" "$W/selector"
```

生成的 borrowed.hepta 为 603,932 字节，含 174 个函数、2,062 个块、10,019 条操作。borrowed 可执行文件为 807,765 字节，三代 SHA-256 均为 `a4d8a66057e9660690d5251ab71c8753740bb35700898c1cac3d127a7376d3cb`，并已回编核对作者、上级编译器与 B3。
