# 普通 HIA 原文直接生成 Win64 COFF

`hia-win-flow` 在 Linux x86-64 主机上运行，接收一份普通 HIA v1/v2 文本，输出一个 `x86_64-pc-windows-msvc` 可重定位对象。该命令为 905,216 字节的单进程静态 ELF，SHA-256 为 `232780cbbde57f903a5c812f97020bb29719e31f0f9cb16e7bd9b15f7c40d4a6`。HIA 前端在内存中产生基础 Core，原生 HIA 再做准入检查、指令与对象编码。执行发码命令无需 Python、外部汇编器、临时文件或其他进程。

## 从根目录重建

选用已核实的 Linux x86-64 版 `hia-all`、`hia-self` 或 `hia-dispatch`，`build.sh` 内固定了允许的四个 SHA-256。构建需要 Bash、GNU coreutils、sed 和 patch，输出到可信私有新目录。四个种子均已生成上述相同命令。

```bash
set -euo pipefail
d=experiments/hia_win64_source
flow=experiments/hia_portable_flow
w=$(mktemp -d)
bash "$d/build.sh" "$PWD" "$SEED" "$w/bin"
"$w/bin/hia-win-flow" < "$flow/loop.hepta" > "$w/loop.obj"
llvm-readobj-21 --unwind --relocations --symbols "$w/loop.obj"
lld-link-21 /dll /noentry /nodefaultlib /timestamp:0 /machine:x64 \
  /export:flow_exchange "/out:$w/loop.dll" "$w/loop.obj"
llvm-readobj-21 --coff-exports --unwind "$w/loop.dll"
```

该样例导出 `uint32_t flow_exchange(uint32_t a, uint32_t b, uint32_t n)`。循环交换前两个参数共 `n & 31` 次，返回第一项。另可直接编辑同目录的 `mix.hepta`、`logic.hepta` 和 `late.hepta`。读取标准输出前须检查退出状态，任何非零状态均应舍弃输出。没有命令行参数，错误输入、超限、I/O 失败和多余参数分别对应 2、3、4、64。部分内部限制也会按输入错误拒绝。

## 具体范围

- 原文最多 1 MiB，前端产生的 Core JSON 最多 65536 字节。接受基础 Core v8/v9 的一个函数，具有同名唯一显式导出。入口要求 0–6 个 u32 参数、一个 u32 返回值、无效果。符号名最长 63 字节，排除下划线开头、`main` 和 `start`。裸 Core JSON、寄存器计划及其他分发头不能直接提交给此命令。
- 沿用 [portable flow](../hia_portable_flow/) 的常量、回绕加减乘、按位运算、布尔运算、六种无符号比较、选择、返回、跳转和条件分支。上限为 16 个基本块、每块 12 个参数、128 个 SSA 定义、所有边合计 40 个实参和 8192 字节机器码。支持循环，未证明程序终止。尚不支持指针、缓冲区、外部调用、浮点或通用 Core。
- 入口以 ECX、EDX、R8D、R9D 接收前四项。RSP 减 584 后，后两项位于 RSP+624 和 RSP+632，跨过返回地址与调用者预留的 32 字节影子空间。栈帧含 576 字节控制流临时槽和 SSA 区，以及 8 字节对齐补足。只用易失通用寄存器，恢复 RSP 后从 EAX 返回。八字节展开记录以 UWOP_ALLOC_LARGE 描述七字节序言，`.pdata` 配有三条 ADDR32NB 重定位。
- [assemble.hepta](assemble.hepta) 可单独构建成只接收 Core JSON 的后端。`build.sh` 用已有 [HIA 前端](../../examples/hia_bootstrap/assembly_core_frontend.hepta)、[HIA 静态链接器](../../examples/hia_bootstrap/elf_static_linker.hepta) 和按 [pack.patch](pack.patch) 收窄至两步的原生 HIA 打包器组成单进程命令。开发用 `author.py` 和 `pack_author.py` 从固定版本的既有生成器复原对应源码。二者不参与日常构建或发码。

## 复验

设置 `PY` 为带 Z3 4.15.4 的 Python。验收使用 Linux x86-64、LLVM/Clang/LLD 21.1.8、GCC 15.2.0、GNU as 2.46。依赖相邻 [寄存器计划实验](../hia_win64_coff/) 与[单字符导出修复](../hia_flow_short_names/)。若保留旧版 portable 目录，用下列命令在临时副本打补丁。若已更新源码，直接用仓库内的 flow 路径。

```bash
mkdir -p "$w/overlay/experiments"
cp -R "$flow" "$w/overlay/experiments/"
patch --batch --fuzz=0 -d "$w/overlay" -p1 < experiments/hia_flow_short_names/flow.patch
"$PY" -IB "$d/verify.py" "$PWD" "$SEED" "$w/bin/hia-win-flow" \
  experiments/hia_win64_coff "$w/overlay/$flow" > "$w/results.json"
cmp "$w/results.json" "$d/results.json"
```

验证器只编译并调用内置固定语料。每个对象的内容在运行前绑定到已固定的汇总摘要。34 份程序来自 15 份既有普通 flow 样例与 19 份由固定寄存器计划生成的等义 SSA 对照。原有饱和加法本身已有计划对照。两份长计划转成 SSA 时跳过连续覆盖的无用常量，原计划保持原样。

| 检验 | 每轮结果 |
| --- | --- |
| 原文与 Core | 34 份 v2 与展开的 v1，前端 Core 字节相同、宿主解析文档相同、普通 SysV ELF 字节相同、Win64 单进程和分阶段发码逐字节一致 |
| 六目标 | 34 份各自生成 Win64、x86-64 Linux、ARM64 Linux、Android、macOS 和 iOS 对象。Win64 使用本入口，其余五个由修复后的原 portable flow 从相同 Core 生成。共 204 个目标结果，逐一比对独立汇编指令和对象格式 |
| Windows 链接 | LLD 链接 34 个 HIA 函数和 Clang 交叉编译的 C 调用者。35 个导出和 35 个函数表项，无导入。按 RVA 验证每个 HIA 正文、展开信息及 C 调用目标 |
| 模型 | 20 份具有原计划的固定程序。Z3 对实际 Win64 与 SysV 寄存器指令和实际 Win64 与 SysV 栈式指令分别检查全部 u32 输入下的计划返回值差异，均为不可满足 |
| 本机调用 | 4,053 组向量。GCC 与 Clang 的普通 SysV、portable SysV、Win64 ms_abi、非易失寄存器和栈检查各 8,106 次，原 Win64 计划 4,880 次，重定位后 Windows C 调用者 240 次，合计 37,544 次，符合 Core VM |
| 拒绝 | 32 份不合法或不支持的请求均无输出。8 份静态变异均被识别，包括参数位置、栈帧大小、算术值和链接后代码，均未执行 |

模型只覆盖所列固定的无环计划对照，基于受限 x86 指令语义和有效调用栈假设。未对任意循环、完整编译器、普通基线后端或 Windows 系统建立证明。Linux 调用使用已检查的 COFF 指令原字节和独立 ELF 调用者，没有执行 Windows 加载器或 PE 内异常展开，也未运行其他设备。这个通用子集的栈式代码仍有明显成本，例如饱和加法为 173 字节，原寄存器计划仅 11 字节。指令长度无法代替性能实测。
