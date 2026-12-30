# HIAREG02 · 显式 ARM64 叶函数

[汇编器](leaf.hepta.inc)本身是 HIA 文本。用已引导的 [hia-target](../hia_arm64_direct_cli) 的 `cli` 入口构建 131,072 字节的 Linux AArch64 工具。后者一次从标准输入读取目标与计划，成功时只在标准输出给出一个可重定位对象。无需 Python 布局、LLVM 或宿主链接器参与这次汇编。目标必须显式指定。没有隐含的指令选择或调优步骤，只有 `lit` 会展开成一或两条指令。保留 [HIAREG01](../hia_register_arm64)、hia-asm.v1/v2 的原入口与语义。

```text
aarch64-unknown-linux-gnu
HIAREG02 2 pair
add w0 w0 w1
add.lsl w0 w0 w0 1
add.i w0 w0 10
ret
```

这里是模 2³² 的 `3*(x+y)+10`。三个算术指令加一条返回共 16 字节，栈用量 0。参数从 w0 顺排，返回值在 w0。单独一行 ret 返回首个输入。第一行还可以选 aarch64-linux-android、arm64-apple-macos13、arm64-apple-ios16.0 或 aarch64-pc-windows-msvc。Linux/Android 共用 ELF 布局，Apple 用 Mach-O，Windows 用 COFF。只导出头部指定的函数，Apple 符号加前导下划线。各对象需按目标系统另行链接和测试。

## 契约

ASCII，单空格，逐行 LF，含末尾 LF。目标行之后最多 4096 字节。头部为 `HIAREG02 N name`，N 为 1 至 6，name 匹配 `[A-Za-z][A-Za-z0-9_]{0,62}`。最多 128 条操作后跟唯一的 `ret`。d、x、y、z 均为 w0 至 w9，读操作数须先定义。所有值为无符号 32 位。允许覆盖源寄存器。立即数为无前导零的非负十进制，零写作 0。

| 写法 | 含义 |
|---|---|
| lit d k | 装入 0 到 4294967295。按高半字全一、全零、低半字全零、全一的顺序优先单条 MOVN 或 MOVZ，否则 MOVZ 接 MOVK |
| mov / not / neg d x | 拷贝、按位取反、求相反数 |
| add / sub / mul / and / orr / eor d x y | 加、减、乘、位与、位或、位异或 |
| madd d x y z | x*y+z |
| add.i / sub.i d x k | 加减 0 到 4095 |
| add.lsl / sub.lsl d x y k | x 加减左移 k 位的 y，k 为 0 到 31。零位移编码与普通加减相同 |
| lsl d x k | 左移 0 到 31 位 |
| tst.1 x | 测低位，定义 eq 和 ne |
| cmp x y | 无符号比较，定义 eq、ne、hs、lo、hi、ls |
| sel.cc d x y | 最近一次测试或比较满足 cc 则取 x，否则取 y。其余指令保持标志 |

只读写易失 W 寄存器和标志，末尾 RET X30。无栈、访存、调用、循环或裸字节入口。前提包括正常静态链接、寄存器传参、可用返回地址和正确的系统调用约定。此方言不承载一般 Core、缓冲区和任意副作用。

## 复验

使用 Linux、Python 3.12 或 3.14、qemu-aarch64、LLVM/LLD/Clang 21 及 Lean 4.19。H 指本仓根目录，KIT 是按 hia_arm64_direct_cli 构建的工具目录，W 是新的私有可执行临时目录。

```bash
set -euo pipefail
umask 077
D="$H/experiments/hia_arm64_leaf"
python3 -ISB "$D/check.py" "$KIT/hia-target" "$W/hia-leaf"
printf 'aarch64-unknown-linux-gnu\nHIAREG02 2 pair\nadd w0 w0 w1\nadd.lsl w0 w0 w0 1\nadd.i w0 w0 10\nret\n' | qemu-aarch64 "$W/hia-leaf" >"$W/pair.o"
llvm-objdump-21 -d "$W/pair.o"
python3 -ISB "$D/check.py" "$KIT/hia-target" | cmp - "$D/results.json"
python3 -ISB "$D/calls.py" "$KIT/hia-target" | cmp - "$D/calls.json"
lean "$D/Register.lean"
# 可选。用仓库的 Python 作者工具与依赖重生成编译器源码。
python3.12 -IB "$D/generate.py" "$H" | cmp - "$D/leaf.hepta.inc"
```

[独立读回器](leaf.py)重建对象完整外壳，逐字段解码目标指令，检查来源、寄存器定义、条件和末尾返回。[结果](results.json)覆盖每个平台 76 份对象，逐个平台核对 6771 条指令与 LLVM 参考编码，链接并核对导出，拒绝 36 个无效包和 228 处字节变更。[固定调用测试](calls.py)只在整段代码与记录的 LLVM 摘要相同后执行，Linux ARM64 用户态模拟 76 × 305 次返回值，均与[模型](values.py)一致，见[回执](calls.json)。这项测试不计速度。

[Lean](Register.lean)给出无符号比较标志、两倍移位、低位选择、仿射合并、pair、UBFM 位域和输出上界的局部证明。未把整个解析器、读回器、对象格式或 CPU 语义形式化。语法合法也不代表与用户意图相符。由外部 Agent 提议改写时，还需按原 Core 和实际机器码验证等价关系。
