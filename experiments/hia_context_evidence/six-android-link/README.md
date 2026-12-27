# Android arm64 ELF 的两种链接方式与静态调用验证

用 [Hepta 3a3ccca](https://github.com/TrillionniumFoundation/Hepta/tree/3a3ccca949ca6e4bf3a42240af62d63968a984bb) 六、七目标 ZIP 中完全相同的 `aarch64-linux-android.o` 做了两种共享库链接。两种模式都将独立调用方 `hia_probe` 与 HIA 函数 `weighted` 链接为可静态检查的 ELF64 测试库。每个模式独立重建两次，文件逐字节一致。**本轮未加载、运行或模拟运行目标程序。**

| 模式 | 文件大小 | 调用方入口 | HIA 入口 | 调用路径 | 动态重定位 |
| --- | ---: | ---: | ---: | --- | --- |
| 局部绑定 `-Bsymbolic-functions` | 2,176 字节 | 0x4280 | 0x42a0 | BL 直接到 HIA | 0 |
| 经 PLT，要求立即绑定 | 2,560 字节 | 0x4290 | 0x42b0 | BL 到 0x4380，读取 GOT 后 BR | 1 个 `R_AARCH64_JUMP_SLOT` |

入口地址均相对于加载基址。原始 HIA 对象 856 字节，其中 164 字节代码没有重定位，链接后全部保留。LLVM 只编译独立调用方。它的 `R_AARCH64_CALL26` 位于偏移 8，目标符号为 `weighted`，加数为 0。两个链接结果的 `.text` 唯一差异是 BL 的位移，分别为 24 和 232 字节。

## 重放

在本目录运行。将 `HEPTA` 指向完整干净的 `3a3ccca949ca6e4bf3a42240af62d63968a984bb` 检出，`LLD` 指向可信的 `lld` 或 `rust-lld` 通用驱动。清空非空的 `HEPTA_*`、`HIA_*` 选择器。保留同级 `../six-qual/` 的 `qualify.py`、`observed.json`、`weighted-six.zip` 和 `weighted-seven.zip`。实测环境为 Linux、Git、Python 3.12.16、pyelftools 0.32、z3-solver 4.15.4.0、cvc5 1.3.1、系统 libLLVM.so.19.1（19.1.7）和 LLD 20.1.8。版本改变可能导致固定文件摘要不匹配。

```sh
python3 -I -B verify.py --checkout "$HEPTA" --lld "$LLD" | cmp - observed.json
```

可给 `verify.py` 加上 `--smt-dir queries`，保留 33 份可独立复算的 SMT-LIB 查询。目录需尚不存在。脚本自动清理临时文件。原始源码、对象、调用方、链接产物和查询均以 SHA-256 绑定。

## 验证范围

- 核对 Git 树和 4,608 个受跟踪文件，重新调用官方接口组装规范 Core，并复验原始 Android 对象的 5 项 Z3 义务。确认目标、源代码和构建包身份。Linux AArch64 和此 Android 对象都用 AArch64 ELF，单凭 CPU 类型无法确认目标。
- 复算原始调用方的 CALL26 和链接后目标。通过 SysV 及 GNU 两种哈希表核对动态导出名称、类型、大小和地址。要求无外部依赖、无初始化回调、栈不可执行，加载段按 16 KiB 对齐，地址区间在 4 KiB 和 16 KiB 页大小下均不重叠。RELRO 覆盖完整可写段。此处检查 ELF 定义的区间，未观察系统实际映射。
- PLT 模式验证唯一的重定位指向 GOT 的 0x8488 槽和 `weighted` 符号，加数为 0。按 AArch64 固定的 4 KiB ADRP 寻址单位核对 ADRP、LDR、ADD、BR，独立反汇编复核操作数。**该路径要求加载器在调用前把目标槽绑定到所核对的同库定义。** 若槽仍是文件中的初始值，求解器会找到分支目标不符的反例。局部绑定模式没有这条动态前提。
- 两个导出分别建模。直接从 `weighted` 开始经过 41 条指令，私有栈 80 字节。经 `hia_probe` 进入，局部绑定路径 46 条，经 PLT 为 50 条，两者均分配 96 字节私有栈。验证 AAPCS64 参数、x18 保留、非易失整数寄存器、栈对齐及范围、读前初始化、内部返回点与最终返回地址。对任意四个 u64 参数，x0 均返回 `(x × gain + bias − charge) mod 2⁶⁴`。
- 链接后正向查询共 26 项。Z3 和 cvc5 一致得到 4 项前提可满足、22 项违例不可满足。另有 27 项负控，其中 16 项检查对象、ELF 或真实链接器拒绝，4 项静态拒绝错误程序路径，7 项得到可满足的反例。包括缺失定义、链接错位、页对齐、RELRO、GOT 地址、绑定、保留寄存器、算式和返回目标。

## 边界

按 4 KiB 对齐的符号加载基址建立地址模型，覆盖 16 KiB 对齐情形。假设代码映射有效、入口 SP 按 16 字节对齐、有效返回地址和可用私有栈与映像分离。求解器共用同一模型，依赖受信的 Python、工具链和指令语义。调用方使用 `aarch64-linux-android21` 目标名，未使用 NDK、Android sysroot 或 Bionic，不能据此推断最低支持 API。未验证系统加载器、符号抢占、JNI、ART、AAR 或 APK 打包、设备运行、安全策略和性能。此前 JNI 证据单独计算。
