# HIAREG01 的 AArch64 原生对象复核

[check.hepta](check.hepta) 用 HIA 检查 [AArch64 直接对象](../hia_register_arm64/)。只读取预期接口与实际 ELF，无需计划正文或外部反汇编工具。和 [x86-64 版本](../hia_checked_register/) 一样，只有在成功核对全部字节后才返回记录和对象副本。调用者应按预期目标选择并固定检查器，不从待检对象自动选择，不在失败后切换目标。

## 接口

向标准输入写入一行 `HIAREG01 2 flow_saturate` 这样的预期接口，以 LF 结尾，紧接原始 ELF。参数个数和导出名应从独立的可信声明取得。允许 1 至 6 个 u32 参数，导出名 1 至 63 个 ASCII 字节，以字母开头，其余可为字母、数字、下划线。实际参数个数决定哪些参数寄存器起初可用。函数不必读取全部参数。对象最长 1696 字节，完整输入最多 1771 字节。

成功必须同时满足退出码 0、无诊断、记录完整、对象副本逐字节一致。拒绝时不得使用输出。格式拒绝在实验的 x86-64 宿主返回 2，AArch64 宿主返回 75。所有字段均占 8 字节，首项为 ASCII，余项为小端无符号整数。

| 偏移 | 内容 |
| ---: | --- |
| 0 | HIAOKR01 |
| 8 | 预期参数个数 |
| 16 | 已核实的导出名长度 |
| 24 | 对象总字节数 |
| 32 | 正文长度 |
| 40 | 实际机器指令数，含返回复制与 RET |
| 48 | 已定义寄存器位图，位号对应 W 寄存器编号 |
| 56 | 0 为无可用条件，1 为加法进位类，2 为无符号比较类 |
| 64 起 | 完整原对象 |

记录无签名，不能单独表示授权或算法正确性。两个架构的记录格式相同，寄存器位图与具体正文的含义由目标架构决定。应用层还应比对预期检查器与对象的摘要。

## 检查内容

- f0 核对接口、输入长度和输出容量。f1 至 f3 以真实文件长度定位最后六个节头，按正文长度推算并核对布局，包括 AArch64 机器号、单一导出、局部映射符号 `$x`、字符串、空栈标记和填充。没有从文件给出的任意地址读取。
- f4 按参数个数只定义 W0 至 W5 的相应前缀。f5 限制操作数为 W0 至 W5 及 W9 至 W11。仅字面量和复制可写入尚未初始化的目的寄存器。CSEL 验证两个输入及原目的值。ADDS 后只允许 CS 和 CC。SUBS 或 CMP 后允许 EQ、NE、HS、LO、HI、LS。MOV、常量、MVN 和 CSEL 保持可用条件。乘法和按位二元运算清空可用条件。
- f6 每次先确认剩余至少八字节。普通操作推进四字节，同目标的低半 MOVZ 和高半 MOVK 对推进八字节并计一次操作。最多 128 个操作。唯一合法结尾是 W9 已定义，接 `MOV W0,W9` 和 `RET X30` 两条指令。依赖调用方正确提供 X30。没有栈帧、显式数据内存访问、跳转或内部调用。

## 本地复现

D 指本目录，R 指 hia_register_x64，C 指 hia_checked_register，T 指 hia_register_arm64。E 为 Hepta 完整源码，工具和 Core 模型实测取自 574d910。A 和 B 分别为已核对的 hia-self 与 hia-complete。测试在私有可执行的 Linux x86-64 目录中进行，使用 Python 3.12 与 Hepta 测试依赖、libseccomp.so.2、GNU awk 和 qemu-aarch64 10.2.1。ZPY 指带 z3-solver 4.15.4.0 的 Python 解释器。清空 HEPTA_HIA_ 开头的选择项。

~~~bash
set -euo pipefail
umask 077
W=$(mktemp -d "$PWD/armcheck.XXXXXXXX")
python3.12 -IB "$C/build.py" --root "$E" --register "$R" --seed "$A" --complete "$B" \
  --work "$W/x64" | cmp - "$C/build.json"
bash "$T/arm_host.sh" "$E" "$W/arm"
python3.12 -IB "$D/build.py" --root "$E" --register "$T" --x64 "$R" --seed "$A" \
  --complete "$B" --arm-stage "$W/arm/stage3" --x64-proof "$C" --work "$W/tools" | cmp - "$D/build.json"
"$ZPY" -IB "$D/differential.py" --root "$E" --register "$T" --x64 "$R" --build "$W/tools" \
  --x64-tools "$W/x64" --arm-host | cmp - "$D/verified.json"
"$ZPY" -IB "$D/induction.py" --root "$E" | cmp - "$D/induction.json"
{ printf 'HIAREG01 2 flow_saturate\n'; cat "$W/tools/saturate.o"; } |
  "$W/tools/hia-reg-arm64-check" > "$W/receipt"
tail -c +65 "$W/receipt" | cmp - "$W/tools/saturate.o"
cmp "$W/receipt" "$W/tools/saturate.checked"
~~~

单独构建 x86-64 宿主检查器只需用已核验的 A 处理 check.hepta。使用前核对 [build.json](build.json) 中的 checker_image。完整测试使用两份种子重建，核验裸代码、启动封装与 Core VM 的六个窗口。AArch64 宿主的两份检查器由同一个三代固定点 CLI 生成，并在首次运行前通过独立的映像对照。测试只运行可信工具。

| 宿主 | 检查 x86-64 对象 | 检查 AArch64 对象 |
| --- | --- | --- |
| Linux x86-64 | x64/hia-reg-check | tools/hia-reg-arm64-check |
| Linux AArch64（QEMU） | tools/arm-host-check-x64 | tools/arm-host-check |

## 证据强度

[双架构回放](verified.json) 包含原先的 340 个计划和 132 个边界计划。每份计划产生两个目标的实物，各自由两个宿主版本读取。同一目标的两份记录及对象副本必须完全一致。另用计划预测物理寄存器位图和条件类别，用独立解码器读取记录绑定的 ELF。覆盖 1134 个二元寄存器组合、全部 1 至 128 个操作数目及 1 至 63 字节导出名。57 个 AArch64 格式或接口不一致对照在两个宿主均拒绝且无输出，另有向 x86-64 检查器提供 AArch64 样本的反向拒绝。

Z3 对 472 组机器码返回值模型均得到差异不可满足。饱和加法的 carry、forward、reverse 计划符合规格。误用条件的 external0 通过编码检查，仍有算法反例。结构复核只检查允许的条件类别，不会推断用户打算选择哪个条件。

[单步归纳](induction.py) 对已验证的 check.hepta Core 的 f4、f5 和 f6 共 40 个基本块符号求值。前提是 f0 提供合法的参数个数、正文区间和输入缓冲区。在这些前提下，f4 初始化寄存器位图，f6 的每次继续都会推进位置、保持寄存器及条件约束、将操作计数增加一且不超过 128。唯一非零返回须命中末尾的固定指令对并有已定义的 W9。Z3 对入口、加载与移位范围、不变量、末尾返回和独立指令契约的五个否定命题均得到 unsat，六个可达性对照得到 sat，见 [induction.json](induction.json)。

形式化部分不覆盖 f0 至 f3 的 ELF 布局或记录写出、HIA 编译到机器码的正确性、调用方、处理器、操作系统或求解器本身。AArch64 通过 QEMU 模拟，未在物理手机上复验。
