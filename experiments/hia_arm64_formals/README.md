# ARM64 入口按声明绑定实参

一个原文占 601,417 字节的四目标汇编器命令揭示了形参布局的兼容性问题。按 [原流程](../hia_arm64_scalar_command) 拼成的源码在 f115 使用 v0、v124，在 f130 使用 v0、v1、v44。语言允许这种编号。原 Linux AArch64 三缓冲入口要求第 i 个形参名为 vi。这里保留相同源码和 ABI，允许形参按任意顺序占用已支持的槽号。

[源码补丁](formals.patch) 作用于 [上一版自举包](../hia_arm64_regions_rebuild) 的 src/compiler.hepta。保存声明的编号、类型文本位置和长度，检查重复编号及首块参数次序、类型和数量。入口分配从第一块参数列表读取目标槽。调用者继续按实参顺序放置两个字，尾调用继续使用原有块转移。临时声明表有 64 项，每项 24 字节，工作区最低长度从 24,584 提到 26,128 字节，既有命令的工作区足够。完整 Core 的类型、SSA、权限和生命周期验证仍需在调用此受限发码器前完成。

## 校验结果

- 用前版 HIA 生成新版，再继续重建两次，三代 393,216 字节完全相同。新版重建上一版 hia 及未改动的 hia-cross 均逐字节一致。三个模块、512 字节启动段和完整镜像与独立编码模型一致。HIA 发码和自举不依赖外部汇编器。初次种子、[创作脚本](author.py) 与独立测试仍有宿主依赖。
- [同一份固定清单](corpus.json) 的 457 个仓内 ELF、34 个自举模块和 97 个内存探针的 ELF 全部保持不变。其余 113 份仍由该入口拒绝。此检查只比较发码结果。
- [执行对照](comparison.json) 仅运行经过模型核对的固定样例。七个标量样例覆盖倒序、稀疏值号、64 个形参、1983/1984 寻址切换和最高编号 3519，均与 VM 一致。另一个跨函数复制样例把两个字组成的缓冲区描述符传到新位置，VM 对照 97 字节，QEMU 核对 14 种长度至 4096 字节。十个异常声明或超过容量的输入均拒绝且无输出。
- 原四目标命令生成 786,432 字节的 AArch64 ELF，代码体为 732,560 字节。QEMU 运行该命令后，Linux、Android、macOS、iOS 的首个标量对象均与既有 x86-64 命令的已存结果一致。未运行这四份对象。
- [Lean 4.19.0](Formals.lean) 证明不重复的形参映射按序搬运后，每一项都得到对应的两字实参，未选槽及传出区保持原值。另证声明表、栈帧容量、寻址两种形式的偏移和部分 LDR/STR 的编码字段。七个主要结论的公理依赖限于 propext、Classical.choice 和 Quot.sound。证明将源实参数组视为固定，假设槽号已验证、最高槽决定帧容量、普通内存与对齐条件成立。未证明解析器实现、实际指令执行语义或整个程序的正确性。

## 从离线包重建

以下是 Linux x86-64 使用 QEMU AArch64 用户态、GNU 工具与 patch 的复验。OLD 为前版可信的 hia-linux-aarch64 目录。H 为含本目录的可信源码根目录，X 为 [x86-64 双工具包](../hia_dual_rebuild) 的目录，需有 src 和 targets。测试另需 Python 3.12、Clang 21、LLD 与 Lean。使用绝对路径。

~~~bash
set -euo pipefail
W=$(mktemp -d)
E="$H/experiments"
D="$E/hia_arm64_formals"
B="$E/hia_arm64_regions"
N="$W/hia-linux-aarch64"
bash "$D/build.sh" "$OLD" "$N"
python3.12 -IB "$D/author.py" "$H" "$B" | cmp - "$N/src/compiler.hepta"
python3.12 -IB "$D/regression.py" "$H" "$X" "$B" "$N/hia" | cmp - "$D/corpus.json"
python3.12 -IB "$D/compare.py" "$H" "$B" "$E/hia_arm64_dual_rebuild" \
  "$OLD" "$N" "$E/hia_fragments" | cmp - "$D/comparison.json"
lean "$D/Formals.lean"
~~~

构建脚本的输出目录必须尚不存在。前版 SHA256SUMS 为 cf6d48fc0207e372b68a19491e513e3612ee862aadf5d6f118ceaea806c924ca，新版为 279903903b11b7fa619cdfa66d6e2709e1bd2632a7b9aa2005a1379a8bdeee23。检查程序针对指定的受信版本，未把来历不明的对象作为可执行输入。
