# 在 ARM64 主机上重建循环工具并离线核对

同一套受检 HIA 原文可以生成运行于 Linux x86-64 和 AArch64 的四个程序。程序在 [双端实验](DUAL_LOOP.md)中各有独立身份。此处检验换一个**运行构建工具的主机**之后，业务程序的最终字节和执行结果能否保持一致。

| HIA 输入 | 功能 | 运行于 ARM64 的程序字节数 |
|---|---|---:|
| [recommend_loop.hepta](recommend_loop.hepta) | 选择冻结策略 | 65,536 |
| [standalone_x86_loop.hepta](standalone_x86_loop.hepta) | 产生 Linux x86-64 静态程序 | 65,536 |
| [standalone_arm_loop.hepta](standalone_arm_loop.hepta) | 产生 Linux AArch64 静态程序 | 65,536 |
| [inspect_loop_pair.hepta](inspect_loop_pair.hepta) | 复核两个完整文件和请求 | 65,536 |

## 为什么有两个 ARM 汇编器的记录

[常规启动版本](../hia_a64_status/README.md)能构建建议器及检查器。两份发射器各自申请一块 18 字节存储来传递决策，此版本拒绝两份原文。保留原始拒绝有助于在 Agent 首次选择工具时区分支持范围。

[专用所有者版本](../hia_a64_owner/README.md)已支持一次性的有界分配。对这两个固定程序，申请发生在 pipeline 的 reserve 块。普通调用路径仅经过一次该站点。它位于原有第一块专用区域，容量为 3 MiB。此处没有增加通用堆或复用释放后空间的能力。[独立编码器](arm_pair_reference.py)按原所有者编码和既有单元编码中的非重叠 copy_range 规则重建预期字节。它单独锁定两个发射器的原始源码和 Core。旧的六项编译器工作区检查保持原状。无分配的两个工具使用原有单元参考编码器。

## 离线构建和复验

使用 [X](LOOP_POLICY.md)、Python 3.12、项目依赖、Node.js 22 及 `typed_linux.py` 锁定的 QEMU。X 为 Linux x86-64 的已验证 HIA 编译器。以下从本目录执行。

```sh
set -eu
umask 077
P="$PWD/replay_arm_vectors.sh"
D="$(mktemp -d)"
node replay_arm_inspection.cjs > "$D/replay.json"
cmp "$D/replay.json" arm-inspection-v8.json
python3 -IB arm_pair_reference.py
python3 -IB trial_arm_inspection.py "$X" --qemu /usr/bin/qemu-aarch64 --kit "$D/kit" > "$D/arm.json"
(cd "$D/kit" && sh "$P" qemu /usr/bin/qemu-aarch64)
```

- [V8 重放](replay_arm_inspection.cjs)解释两套 ARM 汇编器的 HIA 源码。它计算所有者版本自编译的完整输出、四个工具的身份、常规启动版本的两次成功和两次拒绝。它另外按 124 个受检业务源码与 Core 的有序摘要复核用例来源，并独立重算向量文件清单。它不运行生成的机器码。
- [Linux 试验](trial_arm_inspection.py)先由 X 汇编 owner.hepta，得到运行于 x86-64 且生成 AArch64 的工具。此工具重建 ARM64 主机版汇编器，再逐份从原始和规范文本生成同字节的 ARM64 程序并核验独立编码。省略两个选项时到此为止。
- 使用 `--qemu` 后，ARM64 汇编器在模拟器中自行重建，随后处理相同的四份原文和规范形式。所有测试均先检查工具完整身份。每组测试用同一业务 Core 派生请求，在模拟器内运行建议器、两份发射器和检查器。248 组共生成 496 个完整文件。x86 目标以数据形式核验。在 ARM64 目标逐字节核对通过后执行伪随机表和边界表，合计 496 次、16,252,928 行。拒绝测试改变请求、预填策略、互换文件、改写末字节、截断或省略输入。
- `--kit` 只在全部重放通过后写入一个全新的本地目录。文件均为无执行位的只读开发材料。34 个文件的 SHA256SUMS 摘要为 `3b7f7b2bb3e578f45dce17c74094ce0b3ffd0de6bf4f2e2106f84b575dec8349`。摘要供复现核对，未签名。

## 三组可移植向量

[本地重放脚本](replay_arm_vectors.sh)在私有目录核对完整清单，使用临时副本完成自举、构建、字节核验、选择和真实进程调用，退出时删除本次子目录。它只要求 sh、sha256sum、cmp 等基础工具。没有远程连接、服务或安装步骤。

| 名称 | 位宽 | 计划 | 模式 | 策略 |
|---|---:|---|---|---|
| chain32 | 32 | `a+b` | chain | serial |
| stream64 | 64 | `a-b+c-d+e-f` | stream | split |
| chain64 | 64 | `a-b+c-d+e-f` | chain | split |

每组包含受检业务源码、宿主预先核对的请求、预期答复、两个静态文件和两个正确结果。脚本使用现有查询，业务 Core 的完整验证仍在上一步完成。脚本逐一拒绝预填策略、互换文件和空输入，只有精确匹配且获 HIA 核验器接受的 ARM 文件才会作为程序调用。

在已有可信且允许本地执行的 Linux AArch64 私有实验目录，可以用 `sh /absolute/path/replay_arm_vectors.sh arm64` 代替上面的 qemu 调用。这里的 ARM 观测使用 QEMU Linux 用户态，不能作为物理硬件或 Android 手机通过的证据。静态入口使用 Linux 系统调用，能否由 Android 开发 shell 普通执行仍取决于已有设备策略、系统调用和工具环境。脚本不切换任何安全设置。未作 APK、JNI、iOS、设备部署或跨设备性能结论。
