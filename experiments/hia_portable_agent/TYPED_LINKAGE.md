# 宽位 HIA 的离线接口复验

本实验直接消费 [typed_portable.py](typed_portable.py) 产生的 C 头和 Java 源码。输入是 [native_typed.py](native_typed.py) 的私有输出目录 PROD，含 1,736 份产物和有序 index.json。所有产物按索引的完整 SHA-256 和字节数核对。重放环境为可信 Linux 开发机，Python 3.12、仓库依赖、Z3、Clang/LLD 21、JDK 21 和 Linux JNI 开发头。

```sh
set -eu
D=experiments/hia_portable_agent
python3 -IB "$D/typed_abi.py" --products "$PROD" --clang /usr/bin/clang-21
python3 -IB "$D/typed_elf_clients.py" --products "$PROD" --clang /usr/bin/clang-21
```

路径不同可显式指定 --javac、--javap、--ld64、--lldlink 或 --lld。请保留 LLD 工具各自的驱动名，以正确选择目标格式。过程使用独立临时目录，未调用应用安装或签名工具。Java 源只做编译和静态检查。

## [Apple、Windows 和 Java](typed_abi.py)

- 针对 u32、u64 各 2 至 6 参共 10 种签名，编译外部 C 调用端。静态断言检查宽度和完整函数指针类型。目标分别为 macOS 13、iOS 16 设备、iOS 16 模拟器、Windows ARM64 及 Windows x64。只做无 SDK 的受限整数 ABI 交叉链接。
- 每个目标分别使用原始对象和相应静态归档链接，要求完整映像相同。读取 Mach-O/PE 的目标、符号位置、调用指令和最终被调函数体。对 AArch64 限制帧保存、直接 BL 和帧恢复，对 Windows x64 还读取保留的 home 空间、第五第六个参数的读写位置、CALL、可选的单字节 NOP 和栈恢复。
- 按实际调用布局进行 Z3 栈地址检查。前提包含有效 ABI 对齐、足够且可访问的栈空间和合法返回地址。复用同一布局时要求后续调用端和代码摘要一致。
- javac -h 产生 JNI 声明，javap -s 读取实际描述符。针对 JDK 的 Linux 头做独立 C 类型检查。int 和 long 传递相同宽度的位模式，Java 对有符号整数的显示不会改变传递的位。

## [AArch64 ELF 和 JNI 动态链接](typed_elf_clients.py)

- Linux 和 Android API 26 两种三元组用同一 C 原文调用 HIA 函数，检查直接 BL 是否落到未改动的符号。Android 采用无系统头的交叉编译选项，未使用 NDK。
- 动态路径对 JNI 函数签名做整数与指针寄存器类别的 C 投影。检查实际引用库与导出库的 SONAME、导入函数、PLT 指令、GOT 地址和 JUMP_SLOT 重定位，以及供应库实际入口和叶函数。刻意改错 PLT 跳转寄存器应被拒绝。
- 源码准入和函数语义核对另见 [typed_proof.py](typed_proof.py)。这里的结果只适用于被测链接产物。没有调用操作系统装载器解析 JNI、运行 ART、运行 Apple 或 Windows 应用，也没有验证动态插桩、外部依赖替换或签名分发链路。

## 复验结果

[Apple、Windows 和 Java](typed-abi.json)完成 620 对原始对象与归档链接、50 份 C 签名及栈查询、10 个 Java 签名和 124 份 JNI 库核对。Windows x64 的调用后允许一条明确的 NOP。

[ELF](typed-elf-clients.json)完成 248 次直接链接和 124 次 JNI 动态链接。124 项跳转寄存器变更均被拒绝。没有真机执行或应用安装结论。
