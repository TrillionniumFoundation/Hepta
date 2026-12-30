# HIAREG01 的 Win64 COFF 原生检查器

[check.hepta](check.hepta) 根据调用者指定的接口检查 [Win64 寄存器计划发码器](../hia_win64_coff/) 的实际对象字节。它不读计划正文，也不运行发码器、Python、外部反汇编器或待检查的对象。宿主是 Linux，输出对象的 ABI 是 Windows x64。入口与 [Linux x86-64](../hia_checked_register/) 和 [AArch64](../hia_checked_register_arm64/) 版相同，三种目标分别选择对应的检查器。不要按输入对象自行切换目标。

## 最小使用

在可信 Hepta 源码树根目录执行。SEED 指向构建脚本核准的 Linux x86-64 HIA 工具。下面两个构建脚本共同支持 hia-dispatch 和两份已固定版本的 hia-self。只构建检查器还可以用 hia-all。

```bash
set -euo pipefail
umask 077
w=$(mktemp -d)
d=experiments/hia_win64_checked_register
a=experiments/hia_win64_coff
bash "$d/build.sh" "$SEED" "$w/check"
bash "$a/build.sh" "$SEED" "$w/emit"
check="$w/check/hia-win64-check"
{ printf 'HIAREG01 6 weighted_fold\n'; cat "$w/emit/weighted.obj"; } |
    "$check" > "$w/receipt"
tail -c +65 "$w/receipt" | cmp - "$w/emit/weighted.obj"
sha256sum "$w/receipt"
```

示例回执为 360 字节，SHA-256 为 `903ee56641e82120c605c70163b93716821f06837c3801942120bc692bae57b2`。检查器自身 53687 字节，SHA-256 为 `2ae65ab66cea1f21f3256be362231fba8ee70684745fd9edc4e39e35b77948ae`。

## 接口与条件

标准输入是 ASCII 的 `HIAREG01 N name`、一个 LF 和一个原始 COFF。N 为 1 至 6 的单个数字，name 为 1 至 63 字节，首字符必须是英文字母，后续允许英文字母、数字和下划线。对象长 90 至 1094 字节，整个请求 103 至 1169 字节。名称、参数个数和检查目标来自调用方自己的接口约定。超出这些长度的对象和其它 COFF 方言不在此入口范围内。

成功时退出 0，输出 64 字节回执头及已检查对象的逐字节副本。头格式为 `<8s7Q`。只在进程成功、格式完整且逐字节核对后使用该副本。格式或指令不合规时 Linux x86-64 命令返回 2，输出容量不足返回 3。任何非零状态均丢弃全部结果。

| 字节偏移 | 内容 |
| ---: | --- |
| 0 | ASCII HIAOKR01 |
| 8、16 | 预期参数个数、已核对的符号名长度 |
| 24、32 | 原对象字节数、.text 字节数 |
| 40 | 实际指令数，含栈和参数适配、尾声及最终 ret |
| 48 | 寄存器操作结束时的已定义位图，以 x86 物理编号为位号 |
| 56 | 可用条件类别。0 为不可用，1 为加法进位类，2 为六种无符号比较 |
| 64 起 | 经过检查的完整原对象 |

最后两项状态描述寄存器操作结束时的逻辑状态。它们不承诺返回后 RDI、RSI 或硬件标志保持计算中的值。示例头给出 N=6、名称长 13、对象长 296、代码长 44、指令 17、位图 4039、条件 1。

- f0 至 f5 先约束真实长度和接口，再按 .text 的有界长度重算节位置，按字节检查 COFF 头、节属性、对齐填充、符号和字符串。无栈帧时仅允许 .text。使用 RDI 或 RSI 的形式还要求精确的 .xdata、.pdata、三个 ADDR32NB 重定位和局部展开符号。
- f6 和 f7 依据 ECX、EDX、R8D、R9D 的顺序建立初始输入。第 5 和第 6 实参必须精确加载到 R10D、R11D，入口偏移为 40 和 48。带栈帧时先保存 RDI、RSI 再减 8，偏移变为 64 和 72。尾声必须对称。仅当实际使用 EDI 或 ESI 时允许此包装。
- f8 和 f9 解码真实的 REX、操作码、ModR/M 和立即数，限定为 1 至 128 个寄存器操作。只允许常量与复制定义新值，条件移动同时要求原目标和来源已定义。比较和减法提供全部六种条件，加法只提供进位或无进位。复制、常量、取反、条件移动保持类别，乘法与二元位运算清空类别。要求 EAX 在唯一末尾返回前已定义。栈适配之外的寄存器区不允许访存、调用、跳转或提前返回。

**同样的回执头可以对应两个不同计算。** 测试里的同名函数分别返回 1 和 2，它们都结构合法。另一个只读 ECX 的对象可以满足一个或四个参数的声明，因为额外参数不一定被使用。调用者不能靠回执反推出原始签名，也不能把它视为原计划等价证明、签名、授权或设备执行证据。

## 独立复验

沿用以上变量，PY 指向安装项目依赖和 z3-solver 4.15.4 的 Python。实测 Clang 21.1.8。工作目录和临时目录须可执行。检查器日常使用无需这些复验工具。

```bash
"$PY" -IB "$d/generate.py" "$PWD" | cmp - "$d/check.hepta"
"$PY" -IB "$d/induction.py" "$PWD" | cmp - "$d/induction.json"
"$PY" -IB "$d/verify.py" "$PWD" "$SEED" "$check" | cmp - "$d/verified.json"
```

[verified.json](verified.json) 对照 400 份闭合样本，包含 20 份已发布的 Win64 计划、247 份既有 Linux 样本、128 份按指令条数递增的计划及 5 个边界补例。覆盖 14 种二元操作的 1134 个有序寄存器组合、1 到 63 字节名称、12 组参数个数与帧形式、全部三类条件。每例检查三个目标的对象与完整回执，共 1200 份。Win64 版另与独立助记符经 Clang 汇编所得的代码及展开数据比对。Z3 对这 400 例分别检查计划、SysV 和 Win64 返回值等价，并比较 SysV 和 AArch64 返回值。对首批 20 例另用既有模型核对 Win64 栈和展开步骤。还核对六个 Core VM 输出窗口与 57 个 Win64 固定拒绝例。没有执行应用对象。

[induction.json](induction.json) 关注检查器源码本身。复用固定的 x86 Core 符号解释器和独立指令契约，按与原模块的对应关系仅重命名 f6、f8、f9 及其调用。对实际 Core 检验初始掩码、单步状态转移、指令区间、移位、已定义集合和计数不变量。对 f7 在 12 种参数与帧组合下展开最多两次的栈实参循环，以任意 f9 返回值核对调用条件、参数区间和结果封装。前提是 f0 至 f5 提供已接纳的布局界限，含代码后至少 22 字节。该证明没有覆盖 f0 至 f5 的所有路径、编译器、机器执行、Windows 加载器、操作系统展开或任意 HIA 程序的正确性。

## Linux AArch64 宿主复验

另需 GNU awk、Python 3.12 和 qemu-aarch64。使用仓库现有离线引导程序重建三个相同的 ARM64 代次。这里模拟执行的是编译器、寄存器发码器与检查器，应用对象始终只作为数据。

```bash
bash experiments/hia_register_arm64/arm_host.sh "$PWD" "$w/arm"
"$PY" -IB "$d/arm_host.py" "$PWD" "$SEED" "$check" "$w/arm/stage3" | cmp - "$d/arm_host.json"
```

[arm_host.py](arm_host.py) 对检查器直接使用原始 HIA 源。旧版 ARM64 宿主 CLI 要求 SSA 编号小于 2240，原 Win64 发码器的 f0 用到 v2438，原文预期返回 75。此复验单独指定了发码器的等价拼写，在每个函数里按编号顺序对变量重编号，核对逆变换逐字节还原源文。仅作用于固定摘要的这个发码器。两份宿主工具均先由独立模型核对完整 ELF 与摘要，再比较 400 份对象和回执与 x86-64 宿主的字节。另核验 57 份拒绝例，ARM64 宿主 CLI 的格式拒绝码为 75。没有 Windows、Android 或手机真机验证。
