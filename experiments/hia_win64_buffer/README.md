# 只读 HIA 源码直接生成 Win64 COFF

`hia-win-buffer` 是 Linux x86-64 上的静态单进程 HIA 交叉汇编器。它直接接收 HIA v1/v2 原文，将一个只读切片函数发为 `x86_64-pc-windows-msvc` 的 AMD64 COFF 对象。扫描、折叠、边界判断和循环来自原文，工具不识别特定样例。前端在内存中产生基础 Core，后端完成准入检查、指令编码、分支修补与对象生成。运行时不使用宿主编译器，不执行生成物。

## 最小复验

在可信 Hepta 仓库根目录，使用已验证的 hia-all、hia-self 或 hia-dispatch 作为 `SEED`。允许的四个种子摘要在 [build.sh](build.sh) 中，四次重建生成相同文件。构建还需要 Bash、GNU coreutils、sed 和 patch。仅在下面的对象验收步骤使用 LLVM。

```bash
set -euo pipefail
d=experiments/hia_win64_buffer
b=experiments/hia_portable_buffer
w=$(mktemp -d)
bash "$d/build.sh" "$PWD" "$SEED" "$w/bin"
"$w/bin/hia-win-buffer" < "$b/sum.hepta" > "$w/fold.obj"
llvm-readobj-21 --relocations --unwind --symbols "$w/fold.obj"
lld-link-21 /dll /noentry /nodefaultlib /machine:x64 /timestamp:0 \
  /export:fold_bytes "/out:$w/fold.dll" "$w/fold.obj"
llvm-readobj-21 --coff-exports --unwind "$w/fold.dll"
```

成品 929,792 字节，SHA-256 为 `acf5e9352de9f2e535d4bfdd1aa05e5654d450c29690c4330e22b283539fa80c`。仅需单个命令文件。无参数，输入和输出使用标准流，任何非零退出均应丢弃输出。独立 [assemble.hepta](assemble.hepta) 是接收 Core JSON 的后端。构建通过相邻 [Win64 标量实验](../hia_win64_source/) 的固定打包补丁与 HIA 原生链接器组合前后端。[author.py](author.py) 从已有作者源码复原该后端，只在开发验收时使用。

## 接口与运行限制

沿用 [portable buffer](../hia_portable_buffer/) 支持的单函数基础 Core v8/v9。第一项为 readbuf，后接 0 至 4 个 u32。唯一返回 u32，效果为 read 与 trap，必须有静态读取操作。不要添加标量 exports 声明。只有这个专用入口将唯一私有函数按检查过的只读 ABI 公开。以 sum.hepta 为例，C 端声明为

```c
#include <stdint.h>
uint64_t fold_bytes(const uint8_t *data, uint64_t size,
                    uint32_t seed, uint32_t multiplier);
```

返回值低 32 位为结果，高 32 位为状态。成功为零。按顺序拒绝超长、非空空指针和地址加法进位，状态分别为 1、2、3，低 32 位均为零。空切片允许空指针。程序内部越界、非法移位或受检算术溢出进入语言陷阱，发出 UD2，不能将它当成这三个状态。调用者须提供有效、稳定的可读区间，长度最多 65535 字节，且遵守 Win64 ABI。数值检查无法验证指针来源和操作系统映射。

- RCX、RDX 为首地址和长度，转入易失寄存器 R10、R11。前两个标量来自 R8D、R9D。序言从 RSP 减去 1160 以恢复 16 字节对齐。剩余两个标量位于分配后 RSP+1200、RSP+1208。32 字节影子空间由调用者提供。
- 局部区 144 个八字节槽，前 16 个用于边参数暂存。最多 16 块、每块最多 12 个参数、共 40 个边实参、128 个 SSA 定义。最多 1 MiB 原文、65528 字节 Core JSON、8192 字节目标机器码，前端或准入工作区也可能先耗尽。
- 提供字节及非对齐小端 u64 读取、长度、整数与布尔运算、选择、跳转、分支和循环。受检加减与逻辑右移限 usize、u64。没有可写缓冲区、任意子视图、外部调用或终止证明。仅支持上述单一只读根。

## 完整验收

使用修复了[单字母导出名](../hia_flow_short_names/)的 portable_buffer 实验作为对照。验证器支持额外传入标量与缓冲区实验路径。将 `PY` 指向带 Z3 4.15.4 的 Python。验证环境使用 Linux x86-64、Clang/LLVM/LLD 21.1.8、GCC 15.2.0、GNU as 与 qemu-aarch64。测试调用程序采用固定摘要，工具链差异可能导致拒绝。

```bash
"$PY" -IB "$d/verify.py" "$PWD" "$SEED" "$w/bin/hia-win-buffer" > "$w/results.json"
cmp "$w/results.json" "$d/results.json"
```

- 复用 12 份固定 v2 程序，涵盖双计数扫描、反向遍历、字节与字读取、受检算术、选择与变量交换。v1 展开得到相同的原生 Core 和 Win64 对象。验证单进程和分阶段输出相同。另用修复后的 portable_buffer 在相同 Core 上生成 x86-64 Linux、ARM64 Linux、Android、macOS 和 iOS 对象。独立汇编并读回所有 72 份目标结果。
- LLD 链接 12 个 HIA 函数和 1 个 Clang Windows C 调用者。按 RVA 逐个核对正文、函数表、展开记录和 C 调用重定位。Win64 调用在 Linux ELF 中使用已验证的 COFF 指令原字节。Windows C 调用者只有一处 REL32 需要按 Linux 链接地址重新解析。
- 357 组 VM 快照与独立数学参考一致。Linux SysV、ARM64 Linux QEMU、GCC 与 Clang 的 ms_abi 共四个固定调用程序。每个覆盖 674 次正常调用、48 次拒绝和 24 个独立子进程语言陷阱。两个 Win64 调用程序各另做 722 次寄存器和栈检查、103 次经 Windows 目标 C 调用者的检查，合计 4634 次。测试含长度 0、65535、两端紧邻保护页、非空空指针、地址回绕、未对齐和边界读取。
- 读取实际 Win64 指令，检查序言、影子空间、栈槽、状态出口、读取与受检运算的固定指令序列、跳转边界和展开信息。Z3 对描述符有效性、单字节和八字节读取的极限及栈槽做局部证明，保留算术反例和静态变异对照。没有证明整个循环、任意程序或硬件。SIGILL 只确认语言陷阱的外部表现，具体类别取自独立参考和 VM。

未在 Windows 系统、手机或其他原生 ARM 设备上执行本轮产物。此入口不更改既有默认后端。
