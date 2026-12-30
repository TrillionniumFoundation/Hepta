# HIAREG02 的寄存器移位与组合位运算

[扩展汇编器](shift.hepta.inc)仍由 HIA 直接构建，保留[原版](../hia_arm64_leaf)的全部语法、控制条件与对象格式。新操作使用三个 W 寄存器，写第一个，读后两个，不改条件标志。指令由 Agent 或作者显式选择，汇编器不会自动替换已有的判断。

| 指令 | 32 位运算 |
|---|---|
| bic d x y | x 与 y 的逐位反码做位与 |
| orn d x y | x 与 y 的逐位反码做位或 |
| eon d x y | x 与 y 的逐位反码做异或 |
| lslv d x y | 逻辑左移 |
| lsrv d x y | 逻辑右移 |
| asrv d x y | 算术右移 |
| rorv d x y | 循环右移 |

四种移位量取 y 的低五位。下例在 w1 为奇数时返回 w0 + 1，为偶数时返回其两倍，结果均按 32 位环绕。支持的目标、入口、错误码和使用约束见原版。

```text
arm64-apple-macos13
HIAREG02 2 first
add.i w8 w0 1
lit w9 1
bic w9 w9 w1
lslv w0 w8 w9
ret
```

[编码复验](results.json)每个平台检查并链接 139 份对象、13904 条指令，覆盖五个 ARM64 目标。每个平台另有 43 条无效计划和 417 次对象改动核验。LLVM 仅用于交叉检查和测试链接。[兼容性记录](compatibility.json)中 380 份旧对象逐平台重算后仍符合原始输入与产物摘要。Linux ARM64 还用 QEMU 执行 [42395 次调用](calls.json)，结果与寄存器模型相同。其余系统的实际执行需单独验证。

[Lean](Shifts.lean)验证了有效移位量、低位判别、移位加倍、条件变换和移位减法关系。[位向量对照](compare.py)从每种新增运算的两参数对象读取指令，把结果与独立的布尔恒等式或拼接和位提取规格对照。Z3 4.15.4 对 3 个逻辑运算及 4 × 32 个有效移位值返回 unsat，操作数保持符号化。这些局部性质不覆盖整个汇编器或所有环境。

## 构建与复验

环境与原版一致，另用 Z 指向安装 z3-solver 的 Python。W 是新的私有可执行目录。首次只需执行 extend.py、check.py 的安装模式及所需复验。生成读回器和测试文件时会验证上版依赖的摘要。

```bash
set -euo pipefail
umask 077
Q="$H/experiments/hia_arm64_leaf"
D="$H/experiments/hia_arm64_leaf_shift"
T="$W/tests"
python3 -ISB "$D/extend.py" "$Q" "$T"
python3 -ISB "$T/check.py" "$KIT/hia-target" "$W/hia-shift"
python3 -ISB "$T/check.py" "$KIT/hia-target" | cmp - "$D/results.json"
python3 -ISB "$T/calls.py" "$KIT/hia-target" | cmp - "$D/calls.json"
"$Z" -IB "$D/compare.py" "$Q" "$T" "$KIT/hia-target" | cmp - "$D/compatibility.json"
lean "$D/Shifts.lean"
python3.12 -IB "$D/author.py" "$H" | cmp - "$D/shift.hepta.inc"
```
