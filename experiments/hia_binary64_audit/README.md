# 用 HIA 自写浮点标量对象发射和双导出链接

审计基于 [main 的 632c7a9](https://github.com/TrillionniumFoundation/Hepta/tree/632c7a928a762b2de842fed56f4d658ad07ff675)。这个提交提供两个显式配置。第一个配置将一个固定的软件浮点程序替换为两段 SSE2 实现。第二个配置保留 Core 的矩阵循环和输入检查，在内部适配器调用同样的两段代码。两者都要求整个 Core 与相应参考一致。主线仍使用 Python 的指令编码器与对象生成器，构建共享库时要求显式 GNU ld。

## 新的标量路径

[标量对象写入器](scalar.hia.inc)只接收与[标量参考源码](https://github.com/TrillionniumFoundation/Hepta/blob/632c7a928a762b2de842fed56f4d658ad07ff675/hepta/hia_binary64_r50_reference.hepta)字节身份相符的输入。直接复用仓库的 HIA 摘要程序，核对完整 32 字节摘要及长度。即使是无害格式调整也会拒绝。资格依赖独立的原始 Core 复核和输入绑定。这个特化入口不会为任意浮点代码生成指令。

写入器从同一函数体生成两条标量路径，分别使用 ADDSD 或 MULSD。每次保存完整 MXCSR，暂设为最近偶数舍入、允许渐进下溢，再恢复原值。将 NaN 归一化为固定值。输出遵循 Linux x86-64 SysV 的两个 u64 输入和一个 u64 输出，调用者传入浮点数位模式。文本段共 219 字节，ELF 对象 912 字节。两个宿主发射的对象与主线输出完全相同。

[双导出链接器](shared.hia.inc)只接收上述固定 ET_REL。复用[单导出链接器](../hia_multi_leaf/native/link.hepta)的段表、动态标签及节表函数。检查身份后复制代码、新建两个符号和查找表、调整布局。x86-64 和 QEMU 下的 ARM64 均产出相同的 13,192 字节 x86-64 共享库，与独立 GNU ld 对照一致。每个宿主对两种工具各检查 37 个错误输入。ARM64 在这里是生成工具的宿主。

## 独立验证

[检查程序](check.py)同时重建主线的常规和显式 SSE2 配置。重做对象与链接检查，在加载前核对两个独立的输出，标量替换配置实际加载 HIA 写出的 .so。通过[整数参考](exact.py)分解有效数和指数，先进行精确整数运算，再处理舍入、符号零、非正规数、无穷大与 NaN。矩阵按给定 K 序列逐个乘再加，每一步独立舍入。

| 检查 | 结果 |
|---|---:|
| 四个库中两种标量操作 | 105,533 对输入，844,264 次调用一致 |
| [调用前后 MXCSR](environment.c) | 16 组环境，21,632 次调用一致 |
| 固定两行、K 为 128 的矩阵 | 1、2、3、17、128、511、512 列，两个库共 4,696 个结果一致 |
| 尺寸与数值不合规 | 154 次按预期拒绝，输出保持原值 |
| 主线显式选项错误 | 6 项拒绝 |
| 条件式 SMT 检查 | NaN 条件、行列与输出位置、非正规数移位共 5 项无反例。把大于换成大于等于的对照有反例 |

验证配置、文件身份和结果见[记录](observation.json)。矩阵路径限于能由有限 binary32 精确转换的输入，仍需宿主后端、适配器和 abort 符号。本次没有实现矩阵模板的完整自举或一般浮点指令集。检查没有证明全部舍入情况、目标机实现或链接器正确性。代码变短不代表实测提速。

## 复现

MAIN 指向干净主线指定提交。X 和 A 是[紧凑工具包](../hia_compact/kit/README.md)的 bounded.bin 与 arm.bin，Q 是固定 qemu-aarch64，OUT 为新目录。第一条命令只用 shell、基础文件工具及受检 HIA 程序构建标量对象和共享库。完整复验另需带仓库依赖和 Z3 的 Python 3.12、cc 与 GNU ld。所有产物仅供受信任开发环境。

```sh
set -eu
D=experiments/hia_binary64_audit
sh "$D/rebuild.sh" "$X" "$A" "$Q" "$MAIN/hepta/hia_binary64_r50_reference.hepta" "$OUT"
"$P" -IB "$D/check.py" "$MAIN" "$X" "$A" "$Q" > "$OUT/recheck.json"
cmp "$D/observation.json" "$OUT/recheck.json"
```
