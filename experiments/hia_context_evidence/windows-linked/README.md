# 从同一份 weighted.hepta 离线链接 Windows x64 DLL

这里继续核验相邻 [six-targets](../six-targets/README.md) 的 Windows 结果。
固定 `weighted.hepta`、`six.json`、规范 Core 与 106 字节 COFF 的身份。
从收据取出这一个已核验的 COFF，在两个独立的临时目录中分别链接。
两次均得到 1,536 字节的 PE32+ DLL，SHA-256 为
`4e9acd8f0a51b4f004b4936263b953201d672d344f6cb1e07d55fc555b88dba0`。

## 离线复核

在 Linux 的本目录中运行。静态检查与负控仅使用 Python 3.12 标准库、
已有的 GNU objdump 2.44 和支持 COFF 的 LLD 20.1.8。将 `HIA_LLD` 设为
已安装的 `lld` 或 `rust-lld` 通用驱动路径，脚本自行传入 `-flavor link`。
使用这两个驱动之一的绝对路径可以避免工作目录变化的影响。
默认从 PATH 查找 `lld`。可选模拟复用六目标实验的 Unicorn 2.1.4。

```sh
out=$(mktemp -d)
python3 -I -S -B check.py --emit-dll "$out/weighted.dll" > "$out/linked.json"
cmp "$out/linked.json" linked.json
python3 -I -S -B test_linked.py -v
python3 -I -B mapped.py > "$out/mapped.json"
cmp "$out/mapped.json" mapped.json
```

默认只打印收据。可选的 `--emit-dll` 要求一个尚不存在且名为
`weighted.dll` 的输出路径。脚本没有接收外部目标文件或 DLL 的入口。
只需要复算静态记录时可省去输出参数和最后两条命令。

## 已核对的性质

- LLD 使用 `/dll /noentry /nodefaultlib /export:weighted`，完整参数在
  `linked.json`。无 CRT、导入、TLS 回调、入口初始化或导入库。
  DLL 入口字段为 0。唯一具名导出 `weighted` 的序号为 1，RVA 为 0x1000。
- 独立解析 DOS 与 PE32+ 头、目录、节表和导出表。逐字节核对
  COFF 与 DLL 的 23 字节函数体。代码节只读可执行，导出数据节只读，
  两者位于不同的 4 KiB 页。检查节填充、磁盘大小与映像边界。
- GNU objdump 独立反汇编得到 8 条指令。检查寄存器传递和运算次序，
  从 RCX、RDX、R8、R9 重建 `(x × gain + bias − charge) mod 2^64`，
  返回值放在 RAX。两操作数 IMUL 的低 64 位符合环绕乘法。
- 模拟器按 PE 的节位置建立 12,288 字节映像，从解析得到的导出 RVA
  开始。在首选地址和另一个实验地址各复测已有 43 组输入，并额外检查
  8 个边界值的四元笛卡尔积 4,096 组。两次共 8,278 次正确返回，
  不含对照调用。每次核验指令地址、非易失通用寄存器、
  XMM6 至 XMM15、栈指针、返回地址与访问记录。栈上为调用方保留了
  32 字节参数区。唯一数据读取为 RET 读取 8 字节返回地址，没有数据写入。
- 对输入 `(7,6,9,2)` 交换 R8 和 R9 会使结果从 49 变为 35。另有
  8 项静态控制测试，覆盖来源变化、入口、导入、权限、节重叠、
  指令、填充、错误导出、转发和调用约定等。修改过的映像不会进入模拟器。

## 边界

本次复用六目标收据中固定的 Windows 实验对象。重新生成 COFF 和原有
两条 SMT 义务需单独执行六目标检查。此处核对链接后字节和映射行为。
两个模拟地址只用于复测这段无绝对地址引用的叶函数。本实验没有运行
Windows 加载器，未验证系统重定位、签名、异常展开、原生性能或部署。
