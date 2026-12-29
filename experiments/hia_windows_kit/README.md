# 用 HIA 生成 Windows x64 和 ARM64 的 COFF 对象与静态库

[windows.hepta](windows.hepta) 复用[原有受限计划语法](../hia_a64_leaf/README.md)。它在 Windows 目标上实现单个 `combine` 函数，参数为 2 到 6 个 `u8`，按参数顺序回绕加减，返回 `u8`。此路径要求明确选择计划，并由外部验证器核对原始 Core。HIA 工具自身读取计划、生成指令、写入 COFF 对象和带两个符号索引的静态库。当前 CLI 和其他发布目标保持原样。

输入先放两个小端 64 位整数，分别指定机器类型和输出格式，然后放 `a+b-c:combine` 这样的完整 ASCII 计划，末尾无换行。输出格式 0 为单节 `.obj`，1 为包含 `combine.obj` 的 `.lib`。两种宿主的输出必须相同。格式、参数顺序或目标不符合约束时，程序返回 2 并保持标准输出为空。

| 机器编号 | 目标 | HIA 函数读取的参数 | 结果 |
| --- | --- | --- | --- |
| 0x8664 | Microsoft x64 | ECX、EDX、R8D、R9D 及入口 RSP+40 和 RSP+48 | MOVZX EAX, AL |
| 0xaa64 | Windows ARM64 | X0 到 X5 | AND X0, X0, #255 |

x64 对寄存器参数执行 32 位运算，第五、第六个参数仅读取栈槽的低八位，避免读取调用者未写入的填充。ARM64 复用 HIA 寄存器折叠发射器。两个版本均不嵌套调用、不写栈、不触及非易失寄存器，结果先零扩展再返回。ARM64 也不使用保留的 X18。它们是无栈帧的叶函数。Clang 测试调用者自身的展开信息在最终链接后核对。

## 复验覆盖面

[完整报告](observation.json)包括 62 份指定 Core 和每份的两个架构产物。全套运行两次，报告逐字节相同。

1. [源码构造器](windows_source.py)重建 HIA 程序。在 Linux x86-64 和 Linux QEMU ARM64 上分别自举并运行。每组要求同一计划在两种宿主得到相同的对象和归档。ARM64 代码和已有 Linux 同源寄存器版本一致。x64 对象与[原有宿主 COFF 容器](../hia_scalar_windows/scalar_coff.py)逐字节比较，另行核对指令。
2. 用 `lld-link /lib` 从对象独立创建静态库，要求 124 个归档字节完全一致。分别把对象和归档链接到相应目标的 Clang C 调用者，产生 124 对完全相同的 PE32+ 链接探针。探针没有启动入口、运行库依赖、签名或安装流程。
3. [独立检查器](windows_check.py)检查两个链接成员及索引端序、唯一函数符号、只读可执行节、链接后导出表、调用指令偏移、返回路径、栈参数传递、展开记录和最终函数体字节。函数的反例查询覆盖完整返回值、调用者的低字节结果和调用栈位置。372 个 Z3 查询均为 unsat。验证假定有效代码及返回地址、可访问且独立的对齐栈、参数槽空间以及相应的指令语义。未证明异常展开机制、链接器一般正确性或任意程序安全。
4. 将每段已核对的 PE 调用者与叶函数完整地原样放入 Linux ELF 测试架，核实相对调用和正文保持不变。x64 在 Linux 原生执行，[调用入口](caller_x64.S)使用 Microsoft x64 的四个寄存器、32 字节保留区和两个栈槽。ARM64 通过 QEMU 用户态执行。每个架构对照 1,373,144 次返回值，合计 2,746,288 次。二参数穷举 65,536 个字节组合，其余取 0、1、127、128、255 的笛卡尔积。每种参数分别覆盖高位全零和全一。
5. 28 个非法输入在两种宿主均拒绝。44 个对象、静态库和 PE 格式破坏样例被检查器拒绝。两个跨架构错配同时被检查器和 LLD 拒绝。另将加法替换为合法减法，对原加法 Core，两个架构都得到输入 0 和 90，实际 166、预期 90 的反例。

[示例开发包](USAGE.md)只分发 [v2 的二参数加法](../hia_assembler_android/sum.hepta)，绑定同一 Core 和显式计划。它含头文件、两套 COFF 对象和静态库、C 与 C++ 示例及独立的 Python 校验脚本。[构建器](build_example.py)从压缩包再次取回产物并交叉编译两个客户端，验证相应的两条链接路径和 PE 探针。[示例记录](example.json)含文件身份和复核结果。没有使用 Windows SDK，也没有 Windows 加载、安装或系统执行证据。

## 重建

使用 Linux x86-64、Python 3.12、原仓依赖、Z3 4.15.4 与脚本中锁定的 Clang、LLD 19.1.7 和 QEMU。S 为 [ARM64 状态修正版](../hia_a64_status/README.md) stage3，X 和 A 是 [borrowed 后端](../hia_a64_owner/README.md)的 Linux x86-64 与 ARM64 宿主版本。CLANG、LLD、LINK 和 QEMU 分别指向 clang-19、ld.lld-19、lld-link-19 和 qemu-aarch64。保留工具各自的调用名。从仓库根目录运行。

```sh
set -eu
D=experiments/hia_windows_kit
OUT=$(mktemp -d)
python3 -IB "$D/windows_source.py" | cmp "$D/windows.hepta" -
python3 -IB "$D/qualify_windows.py" "$S" "$X" "$A" "$CLANG" "$LLD" "$QEMU" "$LINK" "$OUT/full.json"
cmp "$D/observation.json" "$OUT/full.json"
ZIP="$OUT/HIA-Windows-Combine.zip"
python3 -IB "$D/build_example.py" "$X" "$CLANG" "$LINK" "$ZIP" "$OUT/example.json"
cmp "$D/example.json" "$OUT/example.json"
sha256sum "$ZIP"
```

`HIA-Windows-Combine.zip` 大小 17,861 字节，SHA-256 为 `7ec80132e828527c8e78b0f81fcc180d2cabfb69e15e733f1cbcfe70c2edd4c0`。
