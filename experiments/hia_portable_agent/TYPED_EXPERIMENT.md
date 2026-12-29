# u32 和 u64 单导出加减候选

[脚本](typed_experiment.mjs)在固定的 62 个位置计划上分别构造 u32 和 u64 版 HIA 发射器。计划有 2 至 6 个参数，同一签名内宽度相同，依次回绕加减。此实验与[原有 u8 重放](REPLAY_U8.md)分开。原有 MCP 入口仅支持 u8。后续 [宽位 MCP](TYPED_MCP.md) 为独立入口。

## 复核

在 Hepta 树根目录使用 Node.js 18 以上版本，使用标准库即可。

```sh
set -eu
D=experiments/hia_portable_agent
node "$D/typed_experiment.mjs" | diff -u "$D/typed_experiment.json" -
```

可单独查看生成的 HIA v2 程序。第二个参数在 32 和 64 中选，第三个参数在 x86、xlink、arm、jni、apple、win 中选。

```sh
node "$D/typed_experiment.mjs" --emit 32 arm
node "$D/typed_experiment.mjs" --emit 64 win
```

[实测记录](typed_experiment.json)由隔离 V8 跑同一个 runTyped 函数得出。输入是 GitHub 上的固定源码和报告。V8 使用内存读取和独立 SHA-256 实现，独立 Linux 主机使用 Node.js v22.23.3 和标准库实测文件系统与命令行入口，结果逐字匹配。

## 证据分层

- 参考模型覆盖 AArch64、System V x86-64、Windows x64 三种函数体，同一批 62 个计划和 8、32、64 三种宽度，共 558 项。原有 u8 的 372 条函数体摘要均匹配，包含不同平台上内容相同的 ARM64 字节。
- 受限指令检查器按寄存器和栈参数位置逐项重建模 2^w 的系数。每步算术精度至少为 w，并要求最终返回规范化到 w 位。在 85,376 个单比特翻转和 1,116 次错宽检查中，精确指令模式全部拒绝。放宽中间运算的位宽后，786 个变动仍通过该数学检查，因此仍需锁定实际编码。这些计数只针对模型字节。
- 用[原有解释器](replay_u8.mjs)从两组 HIA 变体实际计算 1,736 份产物。每个宽度、每个计划有 14 份，含 Linux x86-64 对象与链接映像、ARM64 对象、Android JNI 共享库、三个 Apple 目标及两个 Windows 目标各自的对象和归档。xlink 沿用原 HIA 程序。脚本逐项比对函数体、基本格式、目标、节区边界及归档成员。JNI 另查六次寄存器传递和分支。完整产物字节的有序摘要用于重复比对，该脚本本身不调用系统链接器。后续[交叉链接](TYPED_LINKAGE.md)另有记录。
- 992 次异常输入包含各宽度各计划的 4 次非法运算符、2 次改动指令和 2 次同长度异宽 ELF 替换，均收到 INVALID。基础类型检查还涵盖局部定义、操作数和返回类型、分支与函数调用形参，在三个刻意改坏的示例上拒绝错宽、错返回类型和跳转参数缺失。

## 接入限制

- 当前从锁定的 HIA 源码按固定锚点派生实验版本。驱动输入是位置计划。JS 解释器单独运行时不做官方准入，后面的 Linux 实验单独核验发射器并执行部分目标产物。本地类型检查未覆盖完整所有权、效果和资源规则。没有生成任何发布或部署授权。
- AArch64 用 W 或 X 算术，去除旧版字节掩码。两个参数的函数体只有 8 字节，ELF 对象 688 字节、Mach-O 354 字节、Darwin 归档 544 字节、JNI 库 1,480 字节。既有 Linux ARM64 静态启动器用单字节输入输出，未复用。读取器不能仅凭长度判断签名。
- Windows x64 第五、六个参数位于函数入口 RSP+40、RSP+48，分别按声明读取 4 或 8 字节。JNI 分别用 W2–W7 或 X2–X7 传入。导出符号未区分宽度，切勿换用旧 Java 类或 C 头文件。真正接入时 u32 要声明 jint 的位模式，u64 需使用 jlong 和相应 Java 描述符，且确保外层制品的签名、类和库一致。
- 后续 [MCP 入口](TYPED_MCP.md)独立核验用户 Core 和 [机器码证明](TYPED_PROOF.md)，再生成所选目标的包。

## 原生汇编与调用

在 Linux x86-64 上，使用原仓依赖、Python 3.12、可信的 QEMU 10.2.1 和 [compact](../hia_compact/README.md) 生成的 bounded.bin。输出目录应为新目录。

```sh
set -eu
D=experiments/hia_portable_agent
R=$(mktemp -d)
mkdir "$R/src"
for w in 32 64
do
    for k in x86 xlink arm jni apple win
    do
        node "$D/typed_experiment.mjs" --emit "$w" "$k" > "$R/src/$k$w.hepta"
    done
done
"$P" -IB "$D/native_typed.py" "$T/bounded.bin" "$R/src" "$R/products" > "$R/native_typed.json"
cmp "$D/native_typed.json" "$R/native_typed.json"
"$P" -IB "$D/typed_linux.py" --products "$R/products" --qemu /usr/bin/qemu-aarch64 > "$R/typed-linux.json"
cmp "$D/typed-linux.json" "$R/typed-linux.json"
```

[原生构建](native_typed.py)先用仓库前端核验发射器 Core，再分别从原始和规范化文本生成同字节工具。12 条路径中两个 xlink 共享源码。工具在 Linux x86-64 原生运行，重建产物索引，和 JS 解释结果逐项一致。详见[构建记录](native_typed.json)。该阶段只运行发射器，另一个进程才调用产物。

[调用测试](typed_linux.py)锁定索引、372 份输入、QEMU、独立 ARM 调用器和整组调用映像。每种宽度各 62 个计划，每个计划 512 组向量。x86-64 运行原始共享库，ARM64 从已核验对象取出函数体，与独立 AAPCS64 调用器组合成 ELF，在 QEMU 下运行。每边各 63,488 次，全部与整数参考相符。[详细记录](typed-linux.json)包含每种组合的结果摘要。没有在物理 ARM 设备、Android、Apple 或 Windows 系统上运行这批宽位产物。有限向量不能证明所有输入。
