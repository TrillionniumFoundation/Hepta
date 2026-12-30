# HIA binary64 位型研究入口

本实验让 [residual85.hepta](https://github.com/TrillionniumFoundation/hepta-runtime/blob/27536d056f1e61517b6e3a02358461c034c149f6/experiments/weight/hia_newlp_f64_native_20261221_0b80/source/residual85.hepta) 的原始 18,938 字节直接进入 HIA 写成的汇编器，在 Linux x86-64 上生成 18,608 字节的 ELF64 可重定位对象。正文 17,921 字节，公开符号只有 `hia_residual85_f64_alpha1_v1`。原始候选的决定保持 **REJECT_FRESH64_REGRESSION**。只使用合成输入，不读取候选权重，不重新评估或选择模型。

## 来源和范围

核对了 [Runtime 27536d0 的研究记录](https://github.com/TrillionniumFoundation/hepta-runtime/tree/27536d056f1e61517b6e3a02358461c034c149f6/experiments/weight/hia_newlp_f64_native_20261221_0b80)，包括 README、原文、编译器输入标识、公开协议与结果、微例生成器和全部九份 qualification 记录。[来源核对结果](history.json) 显示，历史 52 个编译输入与 Hepta 574d910 的同名文件逐字比较有 35 个一致、17 个不同。历史产物是 34,216 字节的 ET_DYN，历史实现摘要以 1bce6bd8 开头。本次独立实现的 ET_REL 有自己的摘要与验证结果。没有重现历史二进制或 177 个世界，也未更新已有资格记录。

汇编器显式接受 `hia-asm.v1 hepta.hia.program.fp64_words_research.v1`。它单独构建，不改变一般 v8、v9 或 JSON 入口。限定一个具有读缓冲区和可变缓冲区形参、返回 u32 的函数，按声明名导出。沿用 [HIA 的 SysV 借用字节缓冲区包装](../hia_native_byte_exports/README.md)。调用方须提供存活、合法、互不重叠的映射，每个范围最大 1 MiB。普通结果为 u64 的低 32 位，外层范围失败使用高 32 位。不提供 ABI 之外的隔离或任意对象执行功能。

[研究补丁](research.patch) 从已有 `selfhost.hepta` 生成独立的 v9 汇编器源文。[开发工具](generate.py) 可独立重生成同一份源文。输入指令限定为此案例的 21 个常规操作和两个 binary64 操作。保留整数、控制流、借用检查与 ELF 发码。研究入口不依赖原模型的文件名、函数名或内容选择数值运算。

`f64.bits.mul.rne` 与 `f64.bits.add.rne` 接收两个 u64 位型并返回一个 u64 位型。每个静态位置保存完整 MXCSR，加载 0x1f80，使用两条 MOVQ 将操作数送入 XMM 寄存器，执行单条 SSE2 MULSD 或 ADDSD，取回结果并恢复原 MXCSR。每次操作独立舍入至最接近且平局取偶数，关闭 FTZ 和 DAZ。原程序自行检查输入和中间值有限性。未定义其他研究程序对 NaN 载荷的可移植语义。

## 直接构建

在可信、私有且允许执行的 Linux x86-64 工作目录中运行。D 指本目录。ROOT 是 Hepta 574d910 源码根目录。R 指上面链接的 Runtime 实验目录。B 指摘要以 5bc24e4 开头的 [hia-self](../hia_inprocess_build/README.md)。构建只需要已核验 HIA 种子、Bash、GNU patch 与基础文件工具。只接受状态 0 且经过核对的结果。

~~~bash
set -euo pipefail
umask 077
W=$(mktemp -d "$PWD/f64.XXXXXXXX")
bash "$D/build.sh" "$ROOT" "$B" "$R/source/residual85.hepta" "$W/build"
"$W/build/hia-fp64-words" < "$R/source/residual85.hepta" | cmp - "$W/build/residual85.o"
~~~

## 复验

额外测试使用 Python 3.12 与 Hepta 测试依赖、GNU binutils、GCC 15.2 和支持 DAZ 的 SSE2 主机。A 为摘要以 801f109 开头的 hia-complete。历史对照只读取固定文件，不执行历史驱动。若只有原文可省略 history.py 一步。

~~~bash
python3.12 -IB "$D/history.py" "$ROOT" "$R" | cmp - "$D/history.json"
python3.12 -IB "$D/verify.py" --root "$ROOT" --build "$W/build" --complete "$A" \
  --source "$R/source/residual85.hepta" | cmp - "$D/verified.json"
~~~

[验证脚本](verify.py) 核对两条共享发码器的构建路径、HIA 源码、对象、符号和链接后正文。GNU as 仅用于独立汇编两段参考指令。检查实物得到 2 个 MULSD、3 个 ADDSD、5 个 STMXCSR 和 10 个 LDMXCSR，没有融合乘加。每个静态位置都必须完整匹配参考序列。原文和另一份小程序各改动一次乘法为加法，两个对象均只变化一个操作码字节。14 份错误模式或语法对照全部拒绝且无输出。

[合成用例](cases.py) 按公开 prepare_inputs.py 重建四个正常微例和六个拒绝微例，并增加十个边界例，包括次正规数平局、不可融合的乘加和 512 状态的最大分块。使用精确有理数逐步求和或相乘后回舍到 binary64，另处理带符号零。对照每个成功行的六个 Q 字、动作、激活位和全部 171 个中间结果。失败例包含初始化之后的溢出，要求状态和整个部分输出一致。

[C 测试调用器](harness.c) 仅链接已核验的这个对象。输入映射设为只读，逐次检查输出两侧哨兵、每个结果字节、退出状态、MXCSR 和完整 fenv。四种舍入方向分别在渐进下溢环境及同时启用 FTZ、DAZ 和预设粘滞标志的环境中运行。[实测](verified.json) 共 160 次调用，每种环境覆盖 521 个成功状态和 13 个错误输入。测试没有给出通用浮点实现证明、其他硬件上的行为保证、性能优势或任何模型质量结论。
