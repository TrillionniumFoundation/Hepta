# HIA 从寄存器计划直接生成 ELF 对象

`object_loop.hepta` 是可由正式汇编器直接接收的完整 HIA v2 源。每份计划只调用一次 `object_loop`，从绑定后的 Core 和显式计划开始，返回包含一个全局函数的 Linux x86-64 SysV ELF64 可重定位对象。控制程序保留了上一版 27 个 Core 函数，逐项核对了函数体。它在生成正文之后直接写出 ELF，其间没有回调宿主，也不接受宿主预制的正文、模板、偏移或地址。

Hepta 在 `examples/hia_bootstrap/machine_object_*.hepta` 等处已有对象生成能力。本实验增加的是针对显式寄存器计划、从检查到完整对象提交的单一有界入口。前端解析、摘要绑定、名称编号和数据帧序列化仍在宿主。构建控制程序本身也仍依赖 Hepta 的宿主构建路径和 GNU ld。本目录没有改动生产代码，没有链接、加载或执行输出的目标对象。

## 支持范围与接口

- 单块无副作用函数，1 至 6 个 u64 参数，单个 u64 结果，至多 64 个定义，常量及回绕加减乘。每个物理寄存器分配、交换及立即数选择均来自显式计划。拒绝活性干涉、非法别名及不精确的指令形式。
- 一个只读输入和两个独立可写缓冲区，长度依次为 4,296、4,800、1,432 字节。输入前 4,160 字节沿用同级 `native-plan-loop` 的 HPLAN001 格式。随后是小端 u64 符号长度和 128 字节右侧补零的名字。HIA 校验 ASCII 标识符、填充、14 个保留符号和 `__hia_` 前缀。宿主仍须检查帧中符号与源函数的身份绑定。
- 正文先在工作区偏移 4,096 处产生。计划完成后复用工作区前 1,424 字节存放对象。对象从 64 字节 ELF 头起，依次存放只读可执行的 `.text`、空 `.rela.text`、三个符号记录、两个字符串表、空 `.note.GNU-stack` 以及七个节头。没有外部引用或重定位。
- 公开输出以小端 u64 对象长度开头，后跟对象，尾部不改。只有全部检查通过才复制对象，长度最后写入。ABI 状态和 Core 状态分别取返回字的高、低 32 位。Core 状态 0 成功，1 至 12 沿用原计划检查，13 表示名字长度、字符或填充错误，14 表示保留符号。非零状态保持原有公开缓冲区内容。长度正确的每次正常返回都清零工作区，长度错误则不写任何缓冲区。调用方必须先检查返回状态，不应把旧缓冲内容当作成功输出。该约定不覆盖异常中止或并发读取。

## 验收

固定 Hepta 提交 `9628db1b819d5b7c1d2ea5fdb2836c347795802a`，入场及退出均检查干净的 Git 树和 4,604 个文件的清单。控制程序包含 41 个函数、114 个块及 956 条 Core 操作。构建的最终 ELF 有 51,560 字节正文。构建回执的对象正文摘要与链接后的正文摘要分别校验。

| 测试 | 数量 | 判据 |
|---|---:|---|
| 原始及化简计划 | 49 + 47 | 从原源码与 JSON 计划重建输入。与冻结对象的完整原字节逐项相同 |
| 原有边界 | 2 | 双源同值和最大正文。核对旧正文与对象摘要 |
| 新符号边界 | 12 | 覆盖名字的八种长度余数、保留名近邻和 128 字节上限。最大对象恰为 1,424 字节 |
| 原有拒绝 | 45 | 错误计划 27 个、帧字段 15 个、长度 3 个，保持原拒绝码 |
| 新增拒绝 | 25 | 名字或填充错误 9 个、保留符号 16 个，包含生成 644 字节正文后才拒绝的情况 |

固定测试共 180 项。110 个通过项产生 99 种不同的对象。每个对象都由 `elf_check.py` 独立解析，检查字段、填充、权限、符号及正文。HIA 已经生成完整结果后才用 Hepta 的 Python 参考写入器比对。原始及化简计划还额外直接比对旧对象。70 项拒绝均保持非零输出哨兵。

每项先用正式 Core VM 和 Unicorn 仿真最终 ELF，再由 `hepta.hia_native_byte_runner.invoke_byte_program` 在一次性受限子进程中执行固定控制程序。三条路径的状态、输入、工作区和输出一致。该官方接口每次自行重建程序，调用时限为 5 秒，内存限制为 256 MiB。VM 峰值 68,644 步，限额 500,000 步，堆限额为零。仿真不提供外部函数，检查返回点、非易失寄存器和缓冲区访问范围。

`obligations.py` 直接读取正式 Core，以 Z3 检查入口控制流、名字规则、保留名、ELF 布局和写入事件、偏移范围以及清零、两段复制和最后提交的循环初值与单步归纳条件。14 个前提均可满足，相应违规条件全部不可满足。容量减少一字节和省略对齐的两个负控均有反例。证明使用独立有效缓冲区及局部调用契约，假定已有计划生成过程正常结束且遵守其接口。它没有证明整个转换系统、最终机器指令或操作系统的安全性。

## 复验

本目录需与 `native-plan-loop`、`scalar-general` 和 `scalar-fallback` 同级。默认离线复核只读本地资料，使用 Python 标准库重构 180 份子进程标准输出摘要，解析对象并拒绝 13 份只在内存中修改的错误对象。该复核检查内部一致性，无法认证运行者身份。

```sh
python3 -I -B reconcile.py > reviewed.json
cmp reviewed.json reconciled.json
```

完整重放在 Linux x86-64 上使用 CPython 3.12、GNU ld 2.44、Git、Unicorn 2.1.4 和 pyelftools 0.32。局部证明另需 z3-solver 4.15.4.0。将 CHECKOUT 指向上述完整干净的 Hepta 版本，并清除 HIA 和 HEPTA 环境选择器。独立依赖目录可通过 `--emulator-dir` 和 `--solver-dir` 指定。默认只运行解释器与仿真。

```sh
python3 -I -B run.py --checkout "$CHECKOUT" campaign > simulated.json
python3 -I -B reconcile.py --simulation-projection | cmp - simulated.json
python3 -I -B obligations.py --checkout "$CHECKOUT" > fresh-proof.json
cmp fresh-proof.json obligations.json
```

下列显式选项仅对固定测试集合开放。报告保留原生子进程的退出、终止和摘要信息，每份成功对象的原字节按 zlib 压缩后存为 Base64。整个重放需几分钟。

```sh
python3 -I -B run.py --checkout "$CHECKOUT" campaign --controlled > replay.json
cmp replay.json controlled.json
```

单例 `inspect` 只做 VM 和仿真，成功输出 `inspection.object_hex`。同级 `explicit-native-plan/example` 中的 weighted 示例产生 672 字节对象，其 SHA-256 为 `641fc809232f913b28a1f595a98bf79f03e7ec813ecc1d291be8dd55649042a4`。错误计划的 Core 状态为 7，命令退出码为 2。

```sh
d=../explicit-native-plan/example
python3 -I -B run.py --checkout "$CHECKOUT" inspect "$d/weighted.hepta" "$d/weighted.plan.json"
python3 -I -B run.py --checkout "$CHECKOUT" inspect "$d/weighted.hepta" "$d/clobber.plan.json"
```
