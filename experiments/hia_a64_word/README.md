# AArch64 上的等宽无符号 checked 转换

在 64 位目标上，usize 和 u64 的值域均为 [0, 2^64 − 1]。对任意输入 x，checked 所要求的范围判断恒真，回绕结果 x mod 2^64 等于 x。两个方向都可以复用保留全部位的发射路径。对 u32 则只有 x < 2^32 时成立。这个推理仅适用于上述类型和目标位宽。

[生成器](word_source.py)固定前代源码摘要，修改 HIA 的 result_tag 两种精确类型对。保留入口检查和窄化分支。生成的 HIA 是汇编器源码，生成阶段依赖 Python。原有 [compact](../hia_compact/README.md) 默认入口未替换。

在仓库根目录，T 是此前重建的 compact 目录，P 是带原仓依赖的 Python 3.12，DIRECT 是 [composite](../../examples/hia_selfhost_capacity/composite) 重建目录，OUT 是空目录，Q 是可信 qemu-aarch64 的绝对路径。

```sh
set -eu
D=experiments/hia_a64_word
XA="$OUT/xa"
"$T/bounded.bin" < "$T/arm.hepta" > "$XA"
chmod 500 "$XA"
"$P" -IB "$D/word_source.py" > "$OUT/word.hepta"
"$P" -IB "$D/verify.py" "$T/bounded.bin" "$XA" "$T/arm.bin" "$Q" "$DIRECT" > "$OUT/report.json"
cmp "$D/report.json" "$OUT/report.json"
```

[复跑记录](report.json)绑定 Linux x86-64 工具和 QEMU 10.2.1。模拟器文件不同会改变 qemu 字段。旧 ARM 汇编器对原始 calls/body.hepta 和两个小程序均返回 2。新工具在交叉构建和自举中产生相同的 655,360 字节 ARM 映像。原始输入无需更改。两个真实 flat 输入分别在 x86-64 和模拟的 AArch64 上运行，输出摘要均与固定期望相符。双向等宽转换各运行八个边界值。旧版和新版对 usize 到 u32 生成相同机器码，八个边界值中的三个溢出均退出 86。这里没有证明整个翻译器，也未在 ARM 真机复验。
