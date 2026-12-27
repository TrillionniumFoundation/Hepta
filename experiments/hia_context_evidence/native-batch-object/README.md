# HIA 单次调用生成多函数 ELF 对象

`batch_loop.hepta` 是完整的 `hia-asm.v2` 源。它为 1 至 4 个独立的 SysV x86-64 标量函数校验显式寄存器计划、生成正文、排列符号和字符串，并提交一个 Linux ELF64 可重定位对象。至少一个函数须为全局符号，允许局部隐藏函数。旧的单函数生产器保留 26 个相同的 Core 函数体。另有 9 个函数带入每条记录的起始位置，`batch.py` 在正式 Core 上检查去掉这一偏移传递后的结构相同，覆盖 26 处读取。

`example/` 内含两个原始 HIA 程序、两个不同的绑定计划和独立重放记录。它们生成一个 712 字节的对象，SHA-256 为 `988d9ed6c28497bcea121dcdc7dc96dd56a2c87c2fb0bbb9346eef4878457c3f`。GNU readelf 报告两个 `GLOBAL DEFAULT FUNC` 入口，均在第 1 节，且无重定位。

| 符号 | 语义 | 正文偏移 | 字节数 |
|---|---|---:|---:|
| weighted | u64 回绕计算 x × gain + bias − charge | 0 | 14 |
| identity | 返回第一个 u64 参数 | 14 | 4 |

独立入口的依据是符号类型、范围和与原正文的字节一致性。本次只在项目隔离子进程内运行固定的 HIA 控制程序，未链接、加载或执行新输出的目标函数。

## 接口和边界

调用 `batch_loop(source:readbuf,work:mutbuf,out:mutbuf)`，三个缓冲区须分别独立。工作区 7,696 字节，输出 3,824 字节。输入由 ASCII 标记 HBATCH01 和一个小端 u64 函数数目开始，紧接对应数量的 4,320 字节记录。每条记录先放三个小端 u64 字段，依次为正文偏移声明、大小声明和绑定类别，随后是原 `native-object-loop` 的 4,296 字节完整帧。前两字段可以取 UINT64_MAX 表示自动计算，正常示例采用此形式。类别 0 为局部，1 为全局。输入不含机器码或预排的 ELF 表格。

- 正文按计划包中的函数顺序连续存放。显式范围必须与 HIA 独立计算的偏移和长度完全相符。任意间隙、重叠、越界和不正确的长度都会被拒绝。
- 每个函数单独清理寄存器和 SSA 工作区。前 4,800 字节用于生成正文，之后复用作对象暂存区。4,800 至 5,119 为元数据区，5,120 起暂存最多 2,576 字节正文。只有全部函数通过、符号不重名、名称表和符号表位置确定后才复制整个对象，最后写入小端 u64 对象长度。拒绝时公开输出保持原样。入口尺寸初检失败不触碰工作区，其他正常返回均清零工作区。这个保证限同步正常返回。
- HIA 按 ASCII 名字排序字符串表，符号表先放局部符号，再放全局符号，两组各按名字排序。所有绑定类别共用一个唯一名称空间。全局函数使用 STB_GLOBAL 和 STV_DEFAULT，局部函数使用 STB_LOCAL 和 STV_HIDDEN。
- Core 状态 0 成功，1 至 14 沿用单函数检查。15 表示批量头或总长度错误，16 重名，17 范围不符，18 非法绑定或没有全局入口，19 内部对象容量不足。调用方须同时核对 ABI 和 Core 状态。
- 单函数仍限 1 至 6 个 u64 参数、单块、单 u64 返回和至多 64 个常量或回绕加减乘定义。没有跨函数调用、外部符号、重定位和链接器支持。宿主仍负责解析和绑定每份 Core、序列化、构建控制程序本身和测试。没有修改默认后端或运行权限。

## 证据

固定完整干净 Hepta 提交 `9628db1b819d5b7c1d2ea5fdb2836c347795802a`。控制程序有 54 个函数、155 个块、1,191 条 Core 操作。编写期间双函数 VM 测试发现保留名称检查对第一个字重复叠加了记录偏移。修正后才启动正式隔离原生运行，回归覆盖末条记录的全部保留名称和 长度 128 且前 127 字节相同的名字。

| 验收 | 观察 |
|---|---|
| 25 个真实组合 | 49 份原始计划及 47 份化简计划均由正式 Core 重新绑定，每个函数正文与上轮一致 |
| 5 个补充组合 | 保留单函数对象、双全局入口、混合绑定与显式范围、前缀排序、最大 3,816 字节对象 |
| 42 个拒绝 | 重名 4 项、范围 7 项、绑定 2 项、头和长度 9 项、保留名 16 项、末条记录错误 4 项，全部保持公开输出不变 |
| 独立对照 | 30 个对象完整字节与官方 Python 参考相同，另有 4 项重名和 2 项重叠也被参考写入器拒绝 |
| 静态复查 | GNU readelf 独立核对 30 个对象的 85 个全局和 26 个局部隐藏函数记录。包含重复测试，合计 111 条函数记录。自有 ELF 解析器拒绝 10 种修改后的记录 |

72 次官方 Core VM、实际链接后控制程序的 Unicorn 仿真、项目 `invoke_byte_program` 隔离原生调用逐项一致。VM 最高 277,571 步，限额 500,000 步，堆限额为零。原生测试每次重新构建控制程序，调用时限 5 秒，内存上限 256 MiB。另做了一次独立 VM 与仿真重放，逐字节等于去掉原生回执后的报告。

`proof.py` 从正式 Core 读取范围检查、帧和元数据地址、符号排名单步更新及最终布局。5 组 Z3 前提均可满足，对应违规条件均不可满足。2 个错误边界负控均有反例。另外枚举 1 至 4 个不同名字的全部严格顺序和非空导出子集，共 409 种，检查排名规则。该部分假定名字比较和元数据读取得到正确值，不构成全循环、任意机器码或整个后端的证明。

## 复验

保留同级 `native-object-loop`、`native-plan-loop`、`scalar-general` 和 `scalar-fallback`。标准库离线复核会重建全部 72 份子进程标准输出摘要、检查所有成功对象和拒绝记录，不能认证运行者身份。另可单独使用 GNU readelf 2.44 读取对象。

```sh
python3 -I -B reconcile.py | cmp - reconciled.json
python3 -I -B readelf_audit.py | cmp - readelf.json
```

完整重放使用 Linux x86-64、CPython 3.12、GNU ld 2.44、Git、Unicorn 2.1.4、pyelftools 0.32 和 z3-solver 4.15.4.0。清除 HIA 和 HEPTA 环境选择器，令 CHECKOUT 指向上述提交的完整干净检出。独立安装的依赖可以通过 `--emulator-dir` 或 `--solver-dir` 指定。

```sh
python3 -I -B proof.py --checkout "$CHECKOUT" | cmp - proof.json
python3 -I -B run.py --checkout "$CHECKOUT" inspect \
  --function global example/weighted.hepta example/weighted.plan.json \
  --function global example/identity.hepta example/identity.plan.json \
  | cmp - example/public_pair.json
python3 -I -B run.py --checkout "$CHECKOUT" campaign > simulated.json
python3 -I -B reconcile.py --simulation-projection | cmp - simulated.json
```

`inspect` 仅运行解释器和仿真。每个 `--function` 接受 global 或 local、源码和计划文件。成功报告中 `inspection.object_hex` 是完整对象。下面的显式原生测试仅支持固定样例，重放约需数分钟。

```sh
python3 -I -B run.py --checkout "$CHECKOUT" campaign --controlled > replay.json
cmp replay.json controlled.json
```
