# HIA 在 ARM64 上直出单导出对象并链接静态调用程序

本实验采用 [x86-64 试验](../hia_multi_leaf/native/README.md)的全部 62 个纯函数 Core。函数名固定为 `combine`，有 2 到 6 个 `u8` 参数，按参数顺序用回绕加减法左折叠，返回一个 `u8`。每份 Core 独立测试两个版本。

- 普通版本由[现有 ARM64 直接后端](../hia_a64_export/README.md)将完整 Core 源码生成 AAPCS64 对象。保留输出的栈帧和全部指令。
- 显式折叠版本由 [object.hepta](object.hepta) 读取形如 `a+b-c:combine` 的完整计划，结尾无换行。每步用 X0 存放累积值，最后按位与 255 并返回。结果只取低八位，移到末尾统一截断不会改变该类回绕加减法的值。原始函数体长度为 116 至 340 字节，折叠后为 12 至 28 字节。这些是静态指令长度，没有计时结论。

[link.hepta](link.hepta) 只读完整 AArch64 ELF64 ET_REL。它从规定位置读取代码长度和加减符号，重建对应布局的完整对象，比较每个字节，包括机器指令、唯一公开函数、节表、空重定位、非执行栈标记与填充。它把通过检查的正文原样复制到地址 0x400210，解析固定调用入口对数据段的两处地址引用和对 `combine` 的一处 BL 引用，写出 66,160 字节的无动态依赖 Linux ET_EXEC。其入口为 0x4000f0，代码段为只读可执行，数据段为可读写不可执行，栈不可执行。此处输出是带测试入口的静态映像，未实现共享库、任意名称、外部依赖或通用链接脚本。

[leaf_source.py](leaf_source.py) 利用原仓的 HIA 构造器和 [ELF 容器函数](../../tools/generate_hia_arm64_object_container.py)重建这两份程序。HIA 链接过程自身不调用 LLVM。两个程序都在 ARM64 主机和 x86-64 主机分别生成、运行并对照。ARM64 运行均采用 Linux QEMU 用户态模拟。原有默认 CLI 与 Agent 入口保持不变。

## 独立校验与实际调用

[复验驱动](qualify_leaf.py) 针对每个普通和折叠对象执行以下检查。

1. 按原有 x86-64 清单核对 Core 摘要及调用数。检查完整 ARM64 对象与独立宿主写入器逐字节相同。
2. 用 Clang 从 [caller.S](caller.S) 重建调用入口并核对三个重定位。用 LLD 配合 [layout.ld](layout.ld) 独立链接，要求整个结果和 HIA 生成的文件逐字节相同。
3. [独立读取器](read_leaf.py)从最终 ELF 提取目标函数。复用[普通函数解码器](../hia_a64_export/read_export.py)，另行解码寄存器版本。验证 ELF 其余字节、对象与最终函数的绑定、BL 目标和返回地址，检查函数不含额外转移或对非易失寄存器的未恢复修改。
4. 每个函数求解四个条件的反例。完整 X0 必须等于 Core 结果，任意独立参数高位不影响输出，X0 高 56 位清零，栈访问位于对齐且无回绕的局部栈帧内。调用者在六个寄存器中构造输入的片段另作一次求解。每项均要求结果为 unsat。
5. 对通过检查的完整文件使用 Linux memfd 加写入、增长、缩小和再密封限制。在 QEMU 执行前后核对同一文件。调用指令实际传递 X0 到 X5，返回后检查 SP 恢复和 X0 不超过 255。输入每八字节一组，前六字节存放参数低位，第七字节为统一高位选择值 0 或 1，末字节为零。输出每组一字节。两参数穷举 65,536 组合，其余取每个参数的 0、1、127、128、255 笛卡尔积。每组分别把参数高 56 位设为全零与全一。

[观测记录](observation.json)包含 124 个映像、2,746,288 次返回值对照、496 项函数和 1 项调用片段的求解，以及 78 个拒绝用例。另有 2 个合法减法程序与加法 Core 配对时得到真实反例。这些合法对象可以通过链接器，绑定到错误 Core 后会被语义检查识别。

前提包括可写且与代码分离的有效对齐栈、有效链接寄存器、所列指令模型和工具版本。调用者的输入输出循环、系统调用、完整链接器及内核没有得到一般性证明。封存仅约束输入文件，未读取 QEMU 内部翻译缓存或真机内存。没有新增设备测试、安装或部署权限。

## 复现

使用 Linux x86-64、Python 3.12、原仓依赖、Z3 4.15.4 和脚本所列摘要的 Clang、LLD 19.1.7 与 QEMU。S 为[状态修正](../hia_a64_status/README.md)后的 ARM64 stage3。X 和 A 分别为[同一 borrowed 后端](../hia_a64_owner/README.md)的 Linux x86-64 与 ARM64 宿主版本。报告使用工作树外的新文件。

```sh
set -eu
D=experiments/hia_a64_leaf
python3 -IB "$D/leaf_source.py" object | cmp "$D/object.hepta" -
python3 -IB "$D/leaf_source.py" link | cmp "$D/link.hepta" -
python3 -IB "$D/qualify_leaf.py" "$S" "$X" "$A" "$CLANG" "$LLD" "$QEMU" "$REPORT"
cmp "$D/observation.json" "$REPORT"
```
