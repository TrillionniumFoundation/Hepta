# HIA 寄存器计划直接生成 Win64 COFF

在 Linux x86-64 上用 HIA 命令编译 `assemble.hepta` 得到 `hia-win64`。它从标准输入读取一份可编辑的 HIAREG01 寄存器计划，将单个 Win64 整数函数的 AMD64 COFF 对象写到标准输出。解析、寄存器映射、指令编码、展开表、重定位和文件头都在 HIA 中完成。发码过程不调用 Python、C 编译器或外部汇编器。

这个入口只接受与 [原 SysV 后端](../hia_register_x64/) 相同的显式寄存器计划。尚无把任意 `.hepta` 或 Core 程序降到此目标的通路，尚未在 Windows 系统执行。默认平台选择保持原状。

## 最小复验

在 Hepta 仓库根运行。将 `SEED` 指向已核对的 Linux x86-64 版 `hia-self` 或 `hia-dispatch`。脚本只接受其中列出的三个 SHA-256，构建目录必须全新。

```bash
set -euo pipefail
d=experiments/hia_win64_coff
work=$(mktemp -d)
bash "$d/build.sh" "$SEED" "$work/bin"
"$work/bin/hia-win64" < "$d/weighted.reg" > "$work/example.obj"
cmp "$work/example.obj" "$work/bin/weighted.obj"
llvm-readobj-21 --unwind --relocations --symbols "$work/example.obj"
llvm-objdump-21 -d --x86-asm-syntax=intel "$work/example.obj"
lld-link-21 /dll /noentry /nodefaultlib /machine:x64 /timestamp:0 \
  /export:weighted_fold "/out:$work/weighted.dll" "$work/example.obj"
llvm-readobj-21 --coff-exports --unwind "$work/weighted.dll"
```

`weighted.reg` 定义 `uint32_t weighted_fold(uint32_t a, uint32_t b, uint32_t c, uint32_t d, uint32_t e, uint32_t f)`，计算 `a*c - e + (b ^ d) + f` 的低 32 位。生成对象长 296 字节，机器码 44 字节，文件 SHA-256 是 `ea4ce097bba2b586530967519e6734a7cb4ae90e493908bc649a431223ee98cb`。

## 可编辑范围

- 第一行 `HIAREG01 N name`。参数数量 N 为一位 1 至 6，名称匹配 `[A-Za-z][A-Za-z0-9_]{0,62}`。ASCII、单空格、LF 行尾，总长至多 4096 字节。
- 初始仅 `r1` 到 `rN` 有定义。允许读写 `r0` 到 `r8`。最多 128 条操作，最后另有一行 `ret`，返回已定义的 `r0`。未定义值、非法标志、未知操作和尾随内容均拒绝。固定负例返回 2 且无对象输出。
- 用 `lit r0 ffffffff` 装入八位小写十六进制常量，`inv r0` 逐位求反。二元写法如 `add r1 r2`，左边是目的，右边是来源。支持 `mov add sub mul and ior xor cmp` 与无符号条件移动 `clt cge ceq cne cle cgt`。算术按模 2³²。比较或减法定义全部条件，加法只定义进位与无进位，移动、常量和求反保留条件，乘法与二元位运算清除可用条件。
- 不提供分支、循环、外部调用、浮点、指针、变参或通用内存指令。五六参的栈读和内部保存恢复由发码器生成。符号名可与其它库冲突，集成者负责管理外部名称。

| 计划位置 | 物理位置 |
| --- | --- |
| r0 | EAX 返回低 32 位 |
| r1–r4 | ECX、EDX、R8D、R9D |
| r5、r6 | R10D、R11D。第 5、6 参数取自入口 RSP+40、RSP+48 |
| r7、r8 | EDI、ESI。引用任一时保存并恢复完整 RDI 与 RSI |

调用者在 CALL 前保持栈 16 字节对齐并分配 32 字节影子空间。加上返回地址，入口 RSP+8 至 +39 为影子空间。仅使用易失寄存器时不调整 RSP，只有 `.text`。使用 r7 或 r8 时，序言依次压栈 RDI、RSI，再减 8，共 24 字节。此时第 5、6 参数位于 RSP+64、+72。尾声对称恢复。带栈帧的函数另有 `.xdata` 和 `.pdata`，三个 ADDR32NB 重定位分别指向起点、终点和展开信息。八字节以内的符号名直接保存，较长的名称进入字符串表。

## 完整复验与证据

继续使用上方变量，将 `PY` 指向安装 Z3 4.15.4 的 Python。验收环境为 Linux x86-64、GCC 15.2.0、Clang/LLVM/LLD 21.1.8。脚本会严格检查固定 Windows C 调用者的指令，包括寄存器和栈槽顺序。工具版本或代码生成改变可能导致拒绝，需要重新独立核对。

```bash
"$PY" -IB "$d/verify.py" "$PWD" "$work/bin/hia-win64" "$SEED" > "$work/results.json"
cmp "$work/results.json" "$d/results.json"
```

`verify.py` 只接收可信源码树、固定发码器和种子的路径。它重建 SysV 与 Win64 两个命令，检查 HIA v1 原文和仅换 v2 文件头后的产物一致。`author.py` 使用固定版本的原寄存器计划生成器复原 HIA 文件，仅供审计来源。构建与日常使用直接读取已提交的 HIA 源码。

| 复验层 | 每轮实测 |
| --- | --- |
| 对象 | 20 份固定计划，覆盖全部操作、1–6 参数、最长符号与 128 条操作。独立重建 COFF 容器，逐字节比对 Clang 独立汇编的指令及适用的展开数据、函数表内容。LLVM 另行解析符号、重定位和展开记录 |
| 静态模型 | 20 份均由 Z3 排除 Win64 指令与 SysV 实际对象、计划级规格的返回差异。另对栈参数、影子空间、保存寄存器、返回地址和序言边界展开检查 20 份，均无反例 |
| DLL | LLD 链接 20 个 HIA 函数和一个 Windows C 调用者。21 个导出，零导入，5 个 HIA 栈帧与 1 个调用者展开记录。按 RVA 核对每段 HIA 指令、展开信息和调用者 REL32 的实际目标 |
| Linux 调用 | 2241 组固定向量。GCC/Clang 的 ms_abi 直接调用 4482 次，汇编边界检查调用 4482 次，Windows 目标编译的 C 调用者重定位后调用 228 次，共 9192 次。结果均与具体解释器一致 |
| 拒绝 | 16 份非法输入均无输出。12 份静态变异均拒绝，包括栈偏移、恢复顺序、运算、展开位置、对象重定位和链接后代码。未执行变异数据 |

Linux 调用只从上述固定对象提取验证过的 `.text` 原字节放入 ELF。汇编调用者给参数高半部填入非零值，检查 RSP、非易失通用寄存器、XMM6–15、保护区及影子空间。影子空间保持原值是本发码器的额外性质，Win64 ABI 允许被调用者使用该区域。Windows 目标编译的 C 调用者仅重新解析一处 REL32 以便在 ELF 内调用。

证明依赖受限指令解码器、固定序言和尾声、按 8 字节对齐且有效的无回绕栈、调用者按约定提供的参数及通常的 x86-64 语义。模型核验已完成的序言动作和正常返回，未验证操作系统异常分派、异步中断、Windows 加载器或硬件本身。结论只覆盖记录中的具体计划和对象，没有证明任意计划或整个汇编器都正确。
