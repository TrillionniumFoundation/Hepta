# 在 ARM64 上生成 x86-64 汇编器的源码

[HIA 实现](pair.hepta)新增受限的双返回值。显式执行模式的入口仍是三个缓冲区和一个 u32 结果。内部函数能够返回一个 u64 数值与一个 usize 位置。程序将它们放入 x0、x1，调用方写到相邻的两个 16 字节槽位，清空每槽高半。原单结果尾调用路径不能跳过双结果检查。新增检查包括目标、具体类型、相邻槽位、扩展帧边界和返回数量。独立命令仍假定来源可信且已通过 Core 校验。

[实测](observation.json)从布尔版编译器产生新候选并自编三代。v1 与 v2 示例产生相同机器码。两种宿主各执行 42 组，覆盖 0、最大 u64 加一环绕和 1 MiB 输入。短输入按约定退出 86。12 种错误声明与调用被拒绝。

## 不同架构完成的工作

1. ARM64 模拟器内运行 HIA 编写的汇编器，原文编译[首个源码生成器](../../examples/hia_selfhost_capacity/author.hepta)。它使用双返回解析十进制数。新编译器运行于 Linux QEMU ARM64。
2. [六版复验](replay_generators.sh)分别在 ARM64 下编译和运行生成器，产生布局、前端、宽后端、共享借用、额外参数及导出和旧版准入相关的 HIA 源码。shell 按固定顺序拼接编译器输入。源码摘要独立核对。
3. Linux x86-64 继续使用前一个 HIA 原生工具，编译拼合的每一份源码。每个结果独立重编自己的源码，并重编固定的 B3。六份工具及自编译结果分别匹配[摘要](generators.sha256)。首个种子使用已验证的 fused 可执行文件。

ARM64 仍不能仅依靠这里的汇编器直接编译完整 x86-64 后端。x86-64 工作区所有权、完整输入容量和发行资格仍需分别验证。无真机运行声明。

## 机器码检查与限制

[局部检查](prove_slices.py)读取真实 author 映像，按 Core 声明顺序独立推导两个帧中的槽位。它检查双返回函数最后五个机器字以及调用点开始的七个机器字，包括调用目标、两次读取和四次写入。对所有 u64 数据与位置，求解器验证低字数据、高字清空以及其他槽位不变。模型将调用前后的两个合法帧分开，假设被调用函数已经在相应槽位产生正确结果并正常返回。未证明整个函数体、栈帧建立或操作系统。

[记录](slices.json)保留将第二次写误改为第一个值的模型对照。输入 0 与 1 时可区分该模型。另对 object、link 的 TST 与 CSET 机器字检查规范布尔域，完整翻译正确性仍未证明。

## 同一提交的全量汇编回放

[cfbcea6](https://github.com/TrillionniumFoundation/Hepta/tree/cfbcea61d2344a321d2c922e2b616e7eacb065ac) 有 6,887 条路径，其中 533 份 .hepta。[回放](corpus.json)从固定 Git 树取路径并核对所有文件。477 份汇编输入分别在 x86-64 tuples、上一 ARM64 export 和新 ARM64 pair 上执行三次独立汇编。56 份 JSON 未计入默认命令结果。这次只统计发射结果，未运行语料产物。

| 默认命令 | 产生文件 | 拒绝 |
|---|---:|---:|
| Linux x86-64 tuples | 459 | 18 |
| ARM64 export | 454 | 23 |
| ARM64 pair | 457 | 20 |

pair 有 452 份可执行格式和 5 份显式导出对象。与上一 ARM64 版本相比，474 份结果逐字节相同，3 份从拒绝变成已核对的机器码。两个新宿主均有输出的为 454 份。106 份带 selfhost_exec 的输入中有 105 份两端均有输出。normalize/author.hepta 使用的双 usize 结果尚在范围外。没有明确执行标记的产物只用于编码测试。

## 本地重放

P 为带有仓库依赖和 Z3 的 Python 3.12，Q 为与记录相符的 qemu-aarch64，B 为 [fused 构建目录](../../examples/hia_selfhost_capacity/README.md)。另外准备 bool 和 export 的第三代种子以及 tuples 命令。所有输出写入新目录。语料复验需要本地存在上述提交，当前工作树中对应文件须保持原字节。

```sh
set -eu
D=experiments/hia_a64_pair
OUT=$(mktemp -d)
"$P" -IB "$D/qualify_pair.py" "$BOOL_STAGE3" "$Q" "$B" "$OUT/build"
"$P" -IB "$D/prove_slices.py" "$OUT/build"
bash "$D/replay_generators.sh" "$Q" "$OUT/build/stage3" "$B/hia-as" "$OUT/gen" > "$OUT/gen.sha256"
cmp "$D/generators.sha256" "$OUT/gen.sha256"
"$P" -IB "$D/replay_both.py" "$TUPLES" "$EXPORT_STAGE3" "$OUT/build/stage3" "$Q"
```
