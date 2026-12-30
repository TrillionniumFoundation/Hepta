# 直接汇编带 36 个块参数的控制流

新版只扩大函数内部跳转和分支所带的非资源参数。函数签名、入口块和可携带资源的前 16 个位置保持原来的约束。先前上限为 25。Runtime 的两个原始程序分别需要 31 和 33 个位置。现在同一份 13 模块源码更换共享发码模块后，可以从两份未改动原文直接生成 Linux x86-64 ELF 对象。

## 设计

- 每个 320 字节块描述符内，从偏移 32 开始存放小端字。低 16 位为值编号，高 16 位为类型码。36 个字结束在偏移 176，后继位置从 288 开始。更新写入点和 13 个读取点，沿用既有资源来源和父级记录。
- 原发码器逐边暂存实参后才覆盖目标 SSA 槽位。每个参数预留 16 字节，36 个参数刚好使用 576 字节。完成一次调用后结果转入各自槽位。边传递期间不需要保留调用返回临时区。不为这个扩展增加被编译程序的帧长。
- [9 条 Lean 定理](Edge36.lean)检查在声明范围内的算术打包上界、取回、无混淆、表和栈的地址间隔。证明采用自然数模型，未证明汇编器实现了这些假设、真实指针有效、任意程序执行正确或整套代码没有缺陷。
- [边界对照](boundary.json)用 1 到 37 个逆序传参的合成控制流测试发码。旧版在 26 个位置开始拒绝，新版在 37 个位置开始拒绝。旧版接受的 25 份对象逐字节不变。此项未执行合成程序。

## 从发行目录重建

KIT 为可信且按 [发行构建](../hia_self_release) 复核过的 hia-linux-x86_64 目录。H 指 Hepta 根目录，R 指 [Runtime 27536d0](https://github.com/TrillionniumFoundation/hepta-runtime/tree/27536d056f1e61517b6e3a02358461c034c149f6) 的完整检出。在 Linux x86-64、4 KiB 页上使用新的私有可执行工作目录。重建只需旧版汇编器、随包原文、Bash、GNU patch 和常见文件工具。

~~~bash
set -euo pipefail
umask 077
W=$(mktemp -d)
D="$H/experiments/hia_block36"
bash "$D/build.sh" "$KIT" "$W/extended"
A="$W/extended/hia-self"
"$A" < "$W/extended/rebuild.bundle" | cmp - "$A"
"$A" < "$KIT/rebuild.bundle" | cmp - "$KIT/hia-self"
~~~

第一次将原有 HIA 源码补丁装入工具后，生成的汇编器可以独立重建自己，也可以重建原版。程序 SHA-256 为 4cc7618f19d810c6c7693d06bf2044a23f905d463a0c622206fc073f0f5883d2。旧版默认入口不变。[作者工具](author.py)可独立再生成同一源码，仅在开发复验时使用。

## 行为与回归

需要 CPython 3.12、Hepta 依赖、libseccomp.so.2、GNU ld 及 Lean 4.19.0。LEDGER 是[791 份输入重放](../hia_runtime_corpus)命令生成的完整 rows.jsonl。测试确认两个对象和三个 Runtime 参考源文件的固定摘要后，只在独立测试进程内链接并调用这两个指定程序。只用于可信检出和工具。

~~~bash
python3.12 -IB "$D/author.py" "$H" "$KIT/src/shared.flat.hepta" | cmp - "$W/extended/src/shared.flat.hepta"
python3.12 -IB "$D/boundary.py" "$KIT/hia-self" "$A" | cmp - "$D/boundary.json"
python3.12 -IB "$D/behavior.py" "$A" "$R" "$R" | cmp - "$D/behavior.json"
python3.12 -IB "$D/replay.py" "$H" "$R" "$A" "$LEDGER" | cmp - "$D/replay.json"
lean -DwarningAsError=true "$D/Edge36.lean"
~~~

[行为核对](behavior.json)为两个显式导出指定 1 MiB 借用上限。候选选择 102 例，读出预检 265 例，均包含成功与错误返回、完整输入和输出及非对齐地址两侧的保护字节。最大输入为 573,504 字节，最大输出为 131,152 字节。未进行模型训练或采用。

[回归结果](replay.json)显示，旧版 784 份原文所有输出均不变。新加的两个程序均可直接生成，包含短写共 1,569 次发码通过。两个独立的宽函数签名、研究版浮点及两个不完整片段仍由这个入口拒绝。另对 Hepta a9f3bd3 的 561 份原文做交叉重放，502 份固定样本共 943 次发码。额外 59 份在三版工具上共 270 次发码，均复现原结果。
