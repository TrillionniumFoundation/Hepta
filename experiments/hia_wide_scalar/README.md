# x86-64 SysV 宽标量直出实验

这里提供显式选择的 `hia-wide` 命令。它读取 HIA 原文并输出可重定位 ELF64。每个导出保留原名、参数个数、顺序和单个 `uint32_t` 返回值。调用方不用打包数组或改成借用缓冲区。原有 `hia-self` 和两个跨仓输入保持不变。此实验不会加载权重、启动服务或启用研究模型。

## 离线复建

HIA_ALL 也可指向[扩展版 hia-self](../hia_block36)，其 SHA-256 以 4cc7618f 开头。两条路径的前端、后端及控制样本逐字节相同。带 .inc 后缀的文件为需拼接的 HIA 源码片段，完整原文见构建产物 control/complete.hepta。

使用 Linux x86-64、4 KiB 页、Bash、GNU coreutils、diffutils 和 sed，在无并发写入者的私有可执行目录中操作。HEPTA 指向包含相邻实验的检出，HIA_ALL 指向 [hia-all](../hia_all_pipeline) 的固定静态 ELF，SHA-256 为 `21b29fee067e4f9b6d88c1f8a52c8a2396fcc11919a80e11f541aaa3832d1cdc`。[自举复建流程](../hia_single_seed) 可核查该种子。

~~~sh
set -euo pipefail
umask 077
D="$HEPTA/experiments/hia_wide_scalar"
W=$(mktemp -d)
bash "$D/build.sh" "$HEPTA" "$HIA_ALL" "$W/kit" --controls
A="$W/kit/bin/hia-wide"
"$A" < "$RUNTIME/experiments/weight/hia_live_admission_gate_20261221_0b80/source/admission_gate.hepta" > "$W/gate.o"
"$A" < "$RUNTIME/experiments/weight/hia_live_scalar_a_20261221_0b80/selector.hepta" > "$W/selector.o"
sha256sum "$W/gate.o" "$W/selector.o"
~~~

省略 `--controls` 即可仅生成 `bin/`。完整保留其中三个文件。仅在退出码为 0 时接收 stdout。Bash 只将原文送入两个固定 HIA 进程，`frontend` 输出 Core JSON，`backend` 校验并直接写出 ELF。编译和发码无需 Python、GNU as、C 编译器、链接器或 LLVM。两个进程的直接接口是 `frontend | backend`，调用方须检查两侧状态。未实现自动回退。

[build.sh](build.sh) 使用种子编译原始 HIA 文本前端。后端源码由 [wide.prefix.hepta.inc](wide.prefix.hepta.inc) 和已有 [core_admission.hepta](../../examples/hia_bootstrap/core_admission.hepta) 去掉首行、将入口 f0 重命名为 f76 后拼接。构建脚本只改 [wide.hepta](../hia_wide_direct/wide.hepta) 的三个布局常量，使用 [8 MiB 方案](../hia_core_admit_wide) 的工作区，同时保留正常写出逻辑。每一步都核对摘要。Python [author.py](author.py) 是可选的可读源码生成器，从不接收待编译的目标程序。复验可执行以下操作。

~~~sh
python3 -IB "$D/author.py" "$HEPTA" > "$W/generated.hepta"
cmp "$W/generated.hepta" "$W/kit/control/complete.hepta"
~~~

## 受限签名和发码规则

- 原文为现有前端可解析的 v1 或 v2，Core v8，显式导出全部 1 至 2 个函数且次序与声明一致。符号遵守 Core 名称限制，另排除以下划线开头的名字、`main` 和 `start`。建议调用方避免与自身符号重名。
- 每个函数 1 至 128 个 u32 形参和一个 u32 返回值。仅允许与签名参数相同的单入口块、直线 SSA、空效果和 ret。每函数形参加结果槽总数不超过 768。支持 u32 与 u64 无符号常量、环绕加减乘和环绕强转、按位与或异或非、布尔与或非、六种比较与 select。禁止调用、借用、分支、内存操作和检查式算术。
- 除上述约束外还须通过原有前端和 Core 校验的所有资源限制。前端输入和输出分别至多 1 MiB。后端使用 1 MiB 输入、8 MiB 状态和 8 MiB 解码区。校验状态不可触及状态区最后 1 MiB。机器码总长上限 131,072 字节。
- 第 1 至 6 项取自 EDI、ESI、EDX、ECX、R8D、R9D。第 7 项起从函数入口 RSP 加 8 开始，每隔 8 字节读低 32 位。每个 SSA 值独占一个 8 字节槽。函数分两步向下分配 4096 和 2048 字节，每步触及新栈页，返回前完整回收。只使用调用者保存的寄存器。要求调用者提供合法的返回地址、参数区和至少 6144 字节可写栈。未建模栈耗尽、异步信号或无效控制流。
- 这是保守的逐操作发码，含较多栈读写和固定栈成本。实验没有测量相对 C++ 或 Rust 的吞吐，也没有扩大默认编译器的 ABI 或跨平台支持。

## 原始限制与对照

[生成器的 parse_params](../../tools/generate_hia_selfhost.py) 及冻结 release 的 `shared.flat.hepta` 中 f2 记录了参数上限。[既有扩展](../hia_x64_additional) 保留函数与入口 16 项上限。相同单块返回首参数的原文在 16 项时由原版接受，到第 17 项即返回 2，独立的原版 Core 校验器仍接受 128 项探针。

工作区是另外一个独立变量。只更换启动包装器，两个控制校验器在 542 字节后完全相同。原版第二缓冲区 1 MiB 在大文件上返回 3，小文件返回 0。扩至 8 MiB 后两者都返回 0。这一对照单独测量了校验空间，不将其解释为普通导出拒绝的唯一原因。

## 复验和适用范围

RUNTIME 指向含有两个固定输入的 hepta-runtime 检出。SELF 指向 SHA-256 为 `e4ff3f3972a052a4e970d83ae7d7e51a434264fa495b41531f80c828bcc5b1c9` 的原版 hia-self。PY 指向装有 z3-solver 4.15.4 的 Python。需要 GNU as、objcopy 和系统 C 编译器。测试在当前目录下新建临时子目录，结束后清理。仅执行摘要固定的两个研究样本和测试内的合成程序，且先做独立字节核对。

~~~sh
(cd "$W" && "$PY" -IB "$D/qualify.py" "$HEPTA" "$RUNTIME" "$SELF" "$W/kit") > "$W/actual.json"
cmp "$W/actual.json" "$D/results.json"
~~~

| 原导出 | u32 参数 | 机器码字节 | 操作 | 测试向量 | 不同返回值 |
| --- | ---: | ---: | ---: | ---: | ---: |
| wsp_identity_gate_v1 | 128 | 13,550 | 384 | 220 | 46 |
| wsp_quality_gate_v1 | 108 | 16,346 | 524 | 200 | 54 |
| endpoint_scalar_selector_v1 | 18 | 5,856 | 200 | 110 | 3 |

[结果记录](results.json) 包含源文件、v2 等义简写、Core、ELF、函数区间、测试输入和返回值摘要。三个函数的 530 组向量逐一通过 HIA VM、真实 C ABI 调用和在每个整数参数高 32 位放置干扰值的独立汇编调用。另有 8 个位置相关的合成滚动和，共 1,037 组，覆盖第 6/7、16/17、108、128 项边界及第 768 个栈槽。12 个源码反例均返回 2 且未输出字节。5 次实码变异仅作静态验证，没有执行变异产物。

[validate.py](validate.py) 从独立 Core 构造 GNU as 指令文本，逐字节核对所有 35,752 字节并检查 ELF 导出、区间和重定位。随后按实际字节消费固定序言、32 位入参读取、栈寻址和尾声。每个 SSA 操作以任意已规范化的有类型操作数为前提，将声明位宽下的语义与解码得到的寄存器操作比较。Z3 检查不等式不可满足，按操作、类型、立即数和指令字节缓存。两份原文覆盖 1,108 步，合并为 133 种局部检查。独立引用检查确保载入已写槽并写入新槽。证明信任手写指令语义、Core 类型校验、调用者遵守 SysV ABI、合法不回绕的正常内存和工具实现。尚未机械化证明控制程序、完整 ISA、硬件或整门语言的可靠性。
