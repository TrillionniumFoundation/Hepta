# v5 直接汇编的单缓冲借用验证

在 Hepta `1f4cca1f35bd5ee2b93d5c3d8b9e92b676192636` 的干净检出上，用五份 HIA 源、每份两种 v5 计划，得到十对 ET_REL 和 GNU ld 链接的 ET_DYN。十对都通过了正式 Safe Core 的 supplied-ELF 验证。第二套模型直接解释链接正文，并单独检查借用入口到返回值、终止分支、访问地址和调用者字节之间的关系。

整个实验只在 Core VM 跑输入样例。未装载或调用任何生成对象，无执行或发布授权。

## 可复算结果

从当前目录运行以下命令。第一行只需 Python 3.12 标准库，核对冻结报告及程序摘要，重新解析 ELF、重放重定位、核对全部指令字节与分支、重建 VM 预期摘要。后三行在单个字节上查看指令边界、所属函数以及对象和链接文件中的偏移。参数 pc 以 .text 开头为零，接受非指令首字节。

```bash
set -euo pipefail
python3 -I -B -S review.py | cmp - review.json
python3 -I -B -S review.py --name lookup --variant explicit --pc 251
python3 -I -B -S review.py --name update_byte --variant explicit --pc 418
python3 -I -B -S review.py --name word_access --variant explicit --pc 138
```

重新解码和求解使用 GNU binutils 2.44、Python 3.12.16 和 z3-solver 4.15.4。将 `SOLVER` 指向含 z3 包的目录。只重放独立证明无需 Hepta 检出。

```bash
set -euo pipefail
python3 -I -B -S prove.py --solver-dir "$SOLVER" | cmp - proof.json
```

正式汇编及 VM 重放还需将 `CHECKOUT` 指向上述完整干净检出，清空 HIA_ 和 HEPTA_ 环境选择器，确保实验目录可写以便存放临时对象。要求 Git、/usr/bin/ld、/usr/bin/objdump。脚本在开始和结束时检查提交、树和 4611 个文件的清单。工具版本、绑定库或源码不同可能改变冻结输出。

```bash
set -euo pipefail
python3 -I -B -S capture.py --checkout "$CHECKOUT" --solver-dir "$SOLVER" | cmp - artifacts.json
python3 -I -B -S examples.py --checkout "$CHECKOUT" | cmp - vm.json
```

## 试件和代码量

base 为正式 v5 的借用入口模板。explicit 为本实验在模板上显式交换 scratch 顺序，选择可精确编码时用 32 位移动、8 位算术立即数和标量条件移动。length 的 n、三个字节函数的 index 分别指定 r8，word_access 保留栈位置。update_byte 的显式入口对齐到 16 字节，恰好无需填充。其余计划对齐为 1。汇编、验证均使用这些固定选择。

| 函数 | 来源 | 最大长度 B | Safe Core | .text B 基准→显式 | 其中入口 B | 正式模型观察栈深 B | 显式数据访问 pc |
|---|---|---:|---|---:|---:|---:|---|
| length | tests.test_hia_plan_text.BORROW 原文 | 1024 | v3 | 308→289 | 183→175 | 168→152 | 无 |
| read_byte | tests.test_hia_safe_core.read_byte() | 64 | v2 | 366→347 | 193→185 | 192→176 | 读 95 |
| lookup | 本实验新增 hia-asm.v2 | 64 | v3 | 568→538 | 193→185 | 232→216 | 读 251 |
| update_byte | examples/hia_safe_core/guarded_update.core.hepta | 4096 | v2 | 762→729 | 228→217 | 304→304 | 读 331，写 418 |
| word_access | tests.test_hia_safe_core_word_memory.word_document("load") | 32 | v3 | 510→469 | 203→195 | 240→240 | 读 138 |

三个既有 Core 夹具均由正式 render_assembly 转为源码，capture.py 逐份校对。两组 .text 合计分别为 2514 和 2372 字节，差 142 字节。未计时，无法推断运行速度。十组共 4886 字节，含 1957 字节入口封装，分成 936 条指令。独立模型展开 84 条结构路径，含不可行的路径。lookup 的结构栈深上界为 240 和 224 字节，包含不可行的 abort 调用，故比正式模型观察值各多 8 字节。

## 对外约定与性质

Linux x86-64 SysV 封装以 RDI、RSI 接收指针和字节数。需要时 RDX 为无符号偏移。update_byte 的 RCX 取低 8 位为增量，R8 取低位为开关。word_access 的 RCX 为完整 u64 比较值。模型检查写入私有函数的每个参数槽。RAX 正常返回低 32 位结果，高 32 位为 0。入口依序检查下列条件，命中即返回相应高 32 位状态，低 32 位为 0，不调用私有函数且不访问借用区。

1. 长度超过本函数声明的上限，状态 1。
2. 非空范围使用空指针，状态 2。
3. 数学整数意义下指针加长度至少为 2 的 64 次方，状态 3。

零长度允许空指针。单个借用区没有第二个区间触发状态 4。进入私有函数后的索引处理与入口状态分开验证。区间断言用 65 位无符号数计算，避免将机器的回绕条件直接复用为规格。

- length 只返回长度，不读调用者数据。
- read_byte 在 index 小于长度时恰读一个字节并零扩展，否则执行 bounds 陷阱。机器模型在调用 abort 时终止。
- lookup 越界时不读、不终止进程，返回 256。有效字节的结果范围为 0 至 255。
- update_byte 仅当开关低位为 1 且偏移有效时读一个字节，加低 8 位增量后按模 256 存回同一地址并返回新值。其余情况返回 0 且不读写。检查的是完整调用者数据数组，连未变的字节一起比较。
- word_access 仅在剩余长度至少为 8 时读取一个小端 u64，返回与期望相等时的 1 或不等时的 0。允许奇地址。剩余不足时不读，转入 abort。单字节和八字节访问均证明没有超出借用范围。

## 证据层次和负控

1. capture.py 调用正式 hia_plan_text、emit_program_machine 和 compile_program_machine。artifacts.json 保留计划文本、对象及链接文件的完整十六进制、逐条反汇编、绑定摘要和求解义务。正式 validate_safe_core_artifact 对提交的字节做独立检查，未在验证器中调用发码器。共 10 个 sat 证明调用域非空，40 个 unsat 排除模型内的越界、ABI 违规、缺失终态或 Core 与链接结果不一致。
2. elf_bytes.py 单独解析节、符号、调用目标及 abort PLT 槽，每对重算两处 R_X86_64_PLT32 位移，逐字节对照 .text。GNU objdump 与正式解码器核对全部指令边界。链接文件中的 .plt 为单独的 32 字节，按外部调用约定处理，不计入正文语义指令数。
3. model.py 与 prove.py 不导入 Hepta。按 GNU 指令和实际分支目标展开封装、私有调用和返回，以位向量和字节数组对照手写的五份规格。proof.json 包含独立的 108 个 unsat 及 96 个预期 sat。后者包括最大长度、零长度空指针、奇地址、回绕、越界无访问、错误结果加一和错误端序等见证。与正式证明共享 Z3，两个结果集分别计数。review.py 只验证冻结摘要及结构，重新求解须运行 prove.py。
4. examples.py 经正式 reference_observation 覆盖每个试件的全部允许长度，共 5285 个函数和长度组合，7447 组数据，其中 7211 组返回、236 组预期 bounds 陷阱、4352 组有数据变化。对每例核对完整缓冲区摘要。每个函数还测试上限加一的快照拒绝 E_HIA_BUFFER_EXTENT。该快照拒绝与机器入口状态 1 位于不同层。
5. 缺失借用入口、零上限、过大上限和错误 Core 标识的四份计划被拒。另保留原 BORROW 的 32 字节对齐对照，对象摘要为 `85f99059aa0f203dcf8db9227146ef86bd242b45d7b6e90b662caec984aa751d`。私有函数长 122 字节，入口在偏移 128，中间有 6 字节 NOP。正式 ELF 验证器拒绝该间隙，原因为 `E_HIA_SAFE_CORE_ELF: function ranges do not exactly partition text`。此项没有计入十对通过者，未删除填充或放宽校验。

## 信任边界

对上述固定函数、字节、ABI 和模型，独立证明量化全部 64 位长度、指针、偏移和参数位，以及任意初始数据。调用者须确保通过数值检查的非空区间确有相应读写权限、生命周期和独占条件，且与栈、返回槽、代码和运行时元数据隔离。未检查指针是否真实映射。无并发数据变动，采用 x86-64 通常允许非对齐普通整数读取的环境。

假设入口 RSP 模 16 为 8，返回槽有效，下方 16384 字节可作私有栈且地址不回绕。检查每次调用前 16 字节对齐、栈槽 8 字节对齐、返回地址、栈恢复和被调用者保存寄存器。调用者数据与栈分开建模。abort 假定由可信动态绑定解析且不返回，证明止于调用边界，不涵盖 libc 执行。解码、Python、Z3、ABI 和硬件语义仍属信任基础。

范围只含单借用、无环、无堆的五个函数及对应 v5 计划，未涵盖多区间别名、一般指针、动态装载过程、并发、任意程序、其他平台或性能比较。审查结果没有更改生产验证或默认部署权限。
