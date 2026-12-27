# weighted 的 Android arm64 ELF 离线链接与入口模拟

从 [six-targets](../six-targets/README.md) 取出原始的
`aarch64-linux-android.o`。两次独立链接得到相同的 2,000 字节共享库，
唯一导出为 `weighted`，入口相对地址 0x4250。其 164 字节函数体与 HIA
生成的 856 字节目标文件内的代码逐字节相同。没有外部依赖、初始化函数
或动态重定位。

## 复核

先按 [五目标包说明](../six-targets/README.md) 在相邻目录生成 `weighted-five.zip`。

在本目录使用 Python 3.12、pyelftools 0.32、Unicorn 2.1.4。
将 `HIA_LLD` 设为本地 LLD 20.1.8 通用驱动 `lld` 或 `rust-lld` 的绝对路径。
不指定时尝试 PATH 中的 `lld`。静态检查和指令模拟不执行宿主机上的目标代码。

```sh
out=$(mktemp -d)
python3 -I -B check_weighted.py --emit "$out/libhia_weighted.so" > "$out/mapped.json"
cmp "$out/mapped.json" mapped.json
python3 -I -B test_weighted.py -v
```

仅打印结果时可去掉可选的 `--emit` 及其参数。保存共享库要求使用尚不存在的
`libhia_weighted.so` 路径。六项控制覆盖来源、错误机器类型、执行段权限、
页对齐、代码、导出、SONAME 及意外动态依赖或初始化，修改过的 ELF 不进入模拟器。

## 实测范围

- 交叉核对五目标 ZIP、六目标记录、源码、规范 Core、对象与最终 ELF 的摘要。
  在静态文件中通过 GNU 和 SysV 两种哈希表查找导出。检查 ELF 的
  PT_LOAD、PT_GNU_RELRO、PT_GNU_STACK 与动态目录。
- 分别设置并读回 Unicorn 的 4 KiB 和 16 KiB 页大小。模拟 PT_LOAD 映射，
  落实 RELRO 后检查三个区域的权限为只读、读执行、只读。从模拟内存中的
  PT_DYNAMIC 读取符号表和字符串表，解析同一入口并复核代码。
- 每个配置重放 43 组原始输入和 4,096 组边界组合，共 4,139 次调用，
  其中 4,128 组输入不同。两次共 8,278 次返回与独立整数计算一致。
  对每次调用检查 41 条指令的轨迹、18 次栈访问、返回 PC、SP、LR、
  X18 至 X29 和 D8 至 D15。按输入顺序将四个参数和返回值打包成五个
  小端 u64，其摘要与 Linux x86-64 原生调用和 Windows x64 模拟记录一致。

## 全输入模型

另用 z3-solver 4.15.4.0、cvc5 1.3.1 和干净的
[Hepta 3f622aba](https://github.com/TrillionniumFoundation/Hepta/tree/3f622aba742181d329ff87e59e1868bad097c658)
检出。将 `MOBILE` 设为检出路径，沿用上面的临时目录和工具设置。

```sh
python3 -I -B prove_weighted.py "$MOBILE" > "$out/proof.json"
cmp "$out/proof.json" proof.json
```

对任意四个 u64，两个求解器在同一份受限机器模型内检查最终入口的结果、
访存、寄存器保持与返回行为。与 Core 或
`(x × gain + bias − charge) mod 2^64` 的分歧以及模型中的错误均为
`unsat`。把整数公式末两项对换时，两个求解器确认输入 (7, 6, 9, 2)
分别得到 49 和 35。调用假设为 16 字节对齐的 SP、下方 576 字节可用的私有栈、
有效且对齐的返回地址与稳定映射。实际栈帧使用 80 字节。结论依赖源检出、
ELF 解析、A64 指令模型和求解器。

## Android 边界

本次使用通用 LLD 链接指定 Android 对象，无 NDK、Android sysroot 或 Bionic
符号依赖。ELF 格式和页布局检查不能确认某个 Android API 级别的加载行为。
这是普通 AAPCS64 函数，X0 至 X3 接收四个参数，X0 返回结果。JNI 静态方法
还需要环境和类对象两个参数，须另建适配器。此前 affine 的 JNI AAR 证据
只适用于该函数。本次未构建 weighted 的 AAR 或 APK，未检查 Android 系统
加载器、签名、ART、真机运行、性能或局域网。
