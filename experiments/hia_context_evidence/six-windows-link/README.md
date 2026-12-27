# 从 HIA 的 Windows COFF 到 DLL 与独立调用方

本轮将 [Hepta 3a3ccca](https://github.com/TrillionniumFoundation/Hepta/tree/3a3ccca949ca6e4bf3a42240af62d63968a984bb) 的 `portable_weighted.hepta` 实际产物链接为 `weighted.dll` 和导入库 `weighted.lib`，再用这个库链接另一个真实调用方 `consumer.dll`。在两个临时目录独立构建得到相同的文件。没有加载或执行任一 Windows 文件，没有连接设备。

| 项目 | HIA 提供方 | Win64 调用方 |
| --- | --- | --- |
| 入口 | `weighted.dll!weighted` | `consumer.dll!invoke` |
| PE32+ 文件大小 | 1,536 字节 | 2,560 字节 |
| 导出 RVA | 0x1000 | 0x1000 |
| 代码 | 23 字节，8 条指令 | 16 字节，5 条指令 |
| 导入 | 无 | 仅 `weighted.dll!weighted` |
| PE 首选基址 | 0x180000000 | 0x190000000 |

两个文件的 DLL 初始化入口均为 0，具名函数通过导出表定位。均无 CRT、TLS 回调和可写可执行节。HIA 的 106 字节 COFF 来自同级 `six-qual` 保存的六目标和七目标 ZIP，两个包中的相关载荷字节完全相同。LLVM 只编译 `consumer.py` 中固定的 Win64 调用者 IR。HIA 侧的 23 字节函数体从 COFF 到 DLL 逐字节不变。

## 重放

在此目录执行。将 `HEPTA` 指向完整、干净的 `3a3ccca949ca6e4bf3a42240af62d63968a984bb` 检出。将 `LLD` 指向已安装的可信 `lld` 或 `rust-lld` 通用驱动，脚本会传入 `-flavor link`。不要设置非空的 `HIA_*` 和 `HEPTA_*` 选择器。保留同级 `../six-qual/` 的 `qualify.py`、`observed.json` 和 `weighted-six.zip`、`weighted-seven.zip`。本轮复核在 Linux 上使用 Git、Python 3.12.16、pyelftools 0.32、z3-solver 4.15.4.0、cvc5 1.3.1、系统 libLLVM.so.19.1（19.1.7）、LLD 20.1.8 和 GNU objdump 2.44。其他工具版本输出的字节可能不同，固定指纹检查会拒绝。

```sh
python3 -I -B verify.py --checkout "$HEPTA" --lld "$LLD" | cmp - observed.json
```

可给 `verify.py` 追加 `--smt-dir queries`，输出 16 个可独立复算的 SMT-LIB 查询。目录需尚不存在。临时 COFF、导入库和 DLL 会被清理。结果保留输入身份、构建选项、文件摘要、反汇编、结构检查和逐项证明摘要。

## 检查内容

- 前后核对 Git 提交、树、干净状态及 4,608 个受跟踪文件的原始字节和执行位。重新以官方汇编接口核对规范 Core，重做 Hepta 的 COFF 两项 Z3 校验。
- 独立解析两个 PE 文件的节表、导出目录、导入描述符、导入名称表和地址表。核对调用方 COFF 的 `IMAGE_REL_AMD64_REL32` 指向 `__imp_weighted`，确认链接后 `CALL [RIP+0x1076]` 读取 RVA 0x2080 的 IAT 项。另检查 `.pdata` 的函数区间与展开信息的 `UWOP_ALLOC_SMALL` 对应 40 字节分配。GNU objdump 独立核查两份反汇编。
- 在假设系统按名称将该 IAT 项绑定到所核对的导出的前提下，从 `invoke` 经两层返回建立位向量模型。参数依次为 RCX、RDX、R8、R9，RAX 对所有 u64 输入都等于 `(x × gain + bias − charge) mod 2⁶⁴`。IMUL 只保留低 64 位，另用 Z3 化简带符号扩展的乘法交叉检查。没有指令读取运算标志。
- 入口 RSP 模 16 余 8。调用方减去 40 字节，包含 32 字节参数预留区与对齐空间。CALL 再压入 8 字节续点，最低栈地址为入口 RSP 减 48。模型核对栈范围、非易失通用寄存器、两次返回的目标及最后 RSP 增加 8。
- 链接后 9 项查询在 Z3 和 cvc5 上均得到 1 项前提可满足、8 项违例不可满足。22 项负控包括真实链接器拒绝的架构冲突、错误导出和缺失导入库，12 项静态 PE 变异拒绝，以及 7 项符号反例。交换后两参数时，输入 `(7,6,9,2)` 从 49 变成 35。其他反例覆盖减法改加法、破坏 RBX、栈未对齐、参数区不足、错误退栈和错误 IAT 目标。

## 边界

证明限定两份固定文件、既定首选基址和有效 Win64 调用环境。调用者必须提供有效返回地址、与两映像分离的可用栈和参数预留区。假定代码按所核对的权限映射，系统正确填充 IAT。验证依赖受信任的编译链接工具、解码器、Python 模型和求解器。两个求解器共享同一建模过程。未验证 Windows 自身的加载、DLL 搜索、ASLR、异常展开行为、完整 ABI、签名、安全策略、真实原生运行或性能。平台工具仍只覆盖这个窄域标量例子。
