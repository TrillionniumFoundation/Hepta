# 在 ARM64 主机上构建六份 x86-64 后端

此实验使用现有的六份 HIA 后端源码。先用上一版 [unit](../hia_a64_unit/README.md) 的 ARM64 程序编译 [owner.hepta](owner.hepta)，再让产物在 ARM64 上连编自身三代。六份后端经该工具汇编后，得到的是在 ARM64 上运行、输出 x86-64 代码的程序。每一份随后直接编译自己的原始 HIA，结果与已有 x86-64 构建逐字节相同。这里的 ARM64 运行均使用 Linux 上的 QEMU 用户态模拟。原发行入口、运行服务与设备均未变动。

[受检入口](checked_owner.py)要求选择下表之一，核对完整原文、现有 Core 检查器、独立编码及最终映像字节。源码构建不需要宿主 C 编译器或链接器。Python 用于重建 HIA 生成器源码、检查语义、独立编码、核查文件及驱动回放。工具本身读取标准输入，写出目标字节。

| 输入 | ARM64 ELF 字节 | 由该程序重建的 x86-64 ELF 字节 | x86 后端文档 |
|---|---:|---:|---|
| large.hepta | 655360 | 629834 | [单独的 v1 后端](../../examples/hia_selfhost_capacity/README.md) |
| fused.hepta | 720896 | 767010 | [v2 前端与后端](../../examples/hia_selfhost_capacity/README.md) |
| wide.hepta | 786432 | 781099 | [宽后端](../../examples/hia_selfhost_capacity/wide/README.md) |
| legacy.hepta | 786432 | 794941 | [显式版本](../../examples/hia_selfhost_capacity/legacy/README.md) |
| tuples.hepta | 786432 | 796821 | [多返回值](../../examples/hia_selfhost_capacity/normalize/README.md) |
| borrowed.hepta | 786432 | 807765 | [借用入口](../../examples/hia_selfhost_capacity/borrowed/README.md) |

## 分配约束与已知差异

原有 ELF 的可执行段仍从 0x400000 开始，只读可执行。非执行的读写段从 0x500000 开始。含分配站点的程序将其内存上界从 0xa40000 扩展到 0xf00000，仍没有文件初值。0xa50000 和 0xa60000 分别记录成功分配。第一个站点只用于 capacity 的工作区，地址范围为 [0xb00000,0xe00000)。第二个只用于 frontend 的精确长度文本，范围为 [0xe00000,0xf00000)。这两个不相交的区域由 ELF 加载器零初始化。超过容量返回空的所有者和 false，重复使用已成功分配的站点会陷阱。结束借用和释放所有者会清空对应的指针与长度槽。两块区域在进程退出时一并回收。六份输入只使用一次相应站点。此实现没有通用堆、重用或任意分配生命周期的保证。

原生读取器只覆盖部分类型与形状约束。在两个单独的负例中，删除 loan.end(workspace) 或 owner.drop(owner) 后它仍会发射未核准的 ELF。完整 Core 检查与受检入口均拒绝这些输入。回放只记录错误输出摘要，绝不执行。不要对不可信源码直接使用裸程序。受检范围只含上表指纹锁定的原文，完整验证器、任意程序等价性、资源上界及真机执行仍需要单独验证。

## 复现

从仓库根目录使用已配项目依赖的 Python 3.12、Linux x86-64 和 QEMU AArch64。先按上表文档构建工作树外的 B（large、fused）、W（wide）、N（normalize，同时含 legacy）和 R（borrowed）。U 指向 unit 的 stage3，Q 指向 qemu-aarch64，OUT 和 MCP 是工作树外不存在的新目录。若所在平台需要降低并行度，可将 jobs 调至 1。

```bash
set -eu
D=experiments/hia_a64_owner
python3 -IB "$D/qualify_owner.py" "$U" "$Q" "$B" "$W" "$N" "$R" "$OUT" --jobs 3
python3 -IB "$D/checked_owner.py" borrowed "$OUT/stage3" --qemu "$Q" \
    < "$R/borrowed.hepta" > "$OUT/checked.elf"
cmp "$OUT/borrowed.arm" "$OUT/checked.elf"
python3 -IB "$D/qualify_mcp.py" "$OUT/stage3" "$OUT/borrowed.arm" "$Q" "$MCP" --jobs 3
```

[双向记录](observation.json)还核对 ARM64 与 x86-64 两端分别生成同一份 x86-64 主机到 ARM64 目标的交叉汇编器。large 仅接受展开的 v1，原 v2 拒绝保留在记录中。该交叉汇编器在原生 x86-64 Linux 上重建 owner 和六份 ARM64 主机汇编器。另有 B3.flat、v2 toggle、sum 和 11 个所有权反例。没有执行 toggle、sum 和 B3.flat。

[MCP 记录](mcp.json)采用[原清单](../hia_wide_direct/native.list)。在 ARM64 下先编译并独立核对 HIA selector，再通过它与 borrowed 程序生成 62 份 x86-64 平坦代码及 62 份 ELF 对象。三个递归输入必须显式带 HBR1，未标记的原文按预期拒绝。记录覆盖产物生成和摘要核对，没有启动 MCP 服务或执行这些产物。
