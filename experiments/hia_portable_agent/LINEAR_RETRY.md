# 合并 ARM64 的线性资源检查与启动约定

[线性资源配置](../hia_a64_linear/README.md)针对已登记的六份原生编译器所用的工作区和临时所有者进行检查。[另一组命令](OWNER_STATUS.md)支持双端循环工具和有界输入输出。这里将两者的行为合入一份新 HIA 源码，并复验先前两组输入。它保持线性检查的适用范围，未提供通用堆管理和任意程序的借用证明。

[HIA 编辑材料](linear_retry.inc)有九段，应用于 421,921 字节的原始源码。共 97 个函数，改动 6 个，包含启动、调用和工作区跟踪。两台逻辑主机各自运行 HIA 编辑器得到相同的 423,621 字节。ARM64 使用 QEMU 用户态。未接入物理设备或更改发布配置。

## 生成和复核

在 Linux x86-64 上使用 [RETRY](RETRY.md) 的 Python、QEMU 和已核实的 X。PRIOR 指向[统一构建](../../examples/hia_selfhost_capacity/unified)中的 prior 子目录，需要 compact、wide、normalize 和 borrowed 四个阶段的产物。先在当前目录运行静态产物检查。

```bash
set -euo pipefail
O=$(mktemp -d)
python3 -IB linear_retry_source.py "$X" > "$O/linear-source.json"
cmp linear-source.json "$O/linear-source.json"
python3 -IB trial_linear_retry.py "$X" /usr/bin/qemu-aarch64 "$PRIOR" > "$O/linear-native.json"
cmp linear-native.json "$O/linear-native.json"
```

[第一步](linear-source.json)从固定原文、编辑器和变更材料独立重建候选。对 ARM64 的旧启动版本核对独立编码，新的启动版本按完整候选和原始正文比对。该步不运行新候选。[第二步](linear-native.json)报告 153 次被记录的调用，另有第一步的构建和独立检查。

* 由原版交叉汇编器得到 G0，随后 G1、G2、G3 的 ARM64 文件完全相同，长度 655,360 字节，SHA-256 为 `3facd1850a105f0a249f1fe299e9d3b8385c1c052fbe34b89b421f897b58808c`。规范化文本也得到同一个文件。
* 两端回编最初的线性版源码、四个循环工具和六份编译器。每份新 ARM64 文件都核对之前的独立参考及现行启动段。循环工具还核对规范化文本。
* 原版的 30 个片段和两个完整源码拒绝样本都由 Core 和两端命令拒绝。八个微程序均比较完整映像。四个正常程序各运行五个单字节样本。这里没有运行其余四个微程序或所有六份编译器产物。

这些结果针对指定工具和样本。源码回编、独立字节对照和运行测试分别验证不同性质。没有从任意 Core 到机器语义的完整保真定理。
