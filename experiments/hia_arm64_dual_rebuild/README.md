# Linux AArch64 的 HIA 单进程自举

已有可信的 ARM64 版 `hia` 和两份 HIA 源码包时，以下两个请求分别重建自身和六目标 `hia-cross`。每次由一个静态 ELF 读取标准输入并写出完整 ELF。日常重建无需 Python、C、外部汇编器、链接器、临时对象文件或 x86-64 版 hia。

~~~bash
./hia < self.bundle | cmp - hia
./hia < cross.bundle | cmp - hia-cross
~~~

实测环境为 x86-64 Linux 上的 QEMU 10.2.1 用户态模拟。在该环境用 `qemu-aarch64 ./hia` 运行 ARM64 ELF。[离线包使用方法](USAGE.md) 同时给出模拟器和原生调用方式。本次没有 ARM64 Linux 真机、Android、iOS 或 Windows 系统运行数据。

## 可重建内容

| 请求 | HIA 源段 | 输入字节 | 输出 | 输出字节 |
| --- | ---: | ---: | --- | ---: |
| HIAARM01 | 3 | 298945 | hia | 393216 |
| HIACRA01 | 16 | 4804495 | hia-cross | 5832704 |
| 受限 hia-asm.v1 原文 | 1 | 至多 1048576 | Linux AArch64 单独 ELF | 依程序而定 |

[plan.hepta.inc](plan.hepta.inc) 是完整的 HIA 分段程序。每份包由八字节类型和固定数量的原文段组成，每段有小端 u64 字节长度。整包上限 8 MiB，单段上限 1 MiB，顺序见 [frame.sh](frame.sh)。`hia` 为受信工具源码提供原始构建入口。只读原始字节，按类型选择一次，拒绝时返回 2 且没有标准输出。启动器还会区分系统 I/O 错误码 4 和多余参数错误码 64。

编译器来自 [扩展宿主](../hia_arm64_expanded_host)，固定为该实验的 419 份树内通过基线。每个源段单独进入相同的原生 HIA 编译器，得到 AArch64 ELF。[join.hepta.inc](join.hepta.inc) 提取受支持的函数体，根据运行时收到的长度表生成新 ELF 头、入口及所有直接调用的位移。自举输出包括编译器、链接程序和分段程序。跨目标输出包括查询、解析、准入和各目标编码器。两组指令都在生成时静态结合，程序未装载刚生成的应用对象。

[dual_entry.py](dual_entry.py) 和 [generate_dual.py](generate_dual.py) 记录入口指令以及 HIA 源码的创作规则。启动代码的 AArch64 指令由 HIA 中的字值及动态重定位表达式给出，编写这些规则时使用了 Python。它们不是从任意高级语义自动推导的启动器。固定点重建不执行创作脚本。

## 从可信源码复验

使用 Hepta `91abfa71d5a5046958fc09f796f351652b27d77e` 和相邻的两份实验。可将 `A` 和 `D` 单独指向这两个实验的目录。首次构建需 Linux、Bash、GNU awk、GNU coreutils、patch、QEMU 和 Python 3.12。若已具备下述可信旧种子可直接跳过旧种子重建。独立对照还需 Clang 21 和 LLD。可选打包使用 GNU tar、xz。

~~~bash
set -euo pipefail
umask 077
H=$(pwd -P)
E=$H/experiments
A=$E/hia_arm64_expanded_host
D=$E/hia_arm64_dual_rebuild
W=$(mktemp -d)
export TMPDIR="$W"
bash "$E/hia_register_arm64/arm_host.sh" "$H" "$W/old"
bash "$E/hia_cross_native/prepare.sh" "$H" "$W/inputs"
bash "$D/prepare.sh" "$H" "$A" "$W/inputs/src" "$W/source"
bash "$D/build.sh" "$A" "$W/source" "$W/old/stage3" "$W/cold"
python3.12 -IBS "$D/check_dual.py" "$H" "$A" "$W/source" "$W/cold" | cmp - "$D/verified.json"
python3.12 -IBS "$D/compare_ordinary.py" "$H" "$A" "$W/cold/hia"
python3.12 -IBS "$A/replay.py" "$H" "$W/cold/hia-cross"
bash "$D/kit.sh" "$A" "$W/source" "$W/cold" "$W/release"
~~~

首次引入新启动器时，[build.sh](build.sh) 使用已知 ARM64 种子先单独编译三个模块，以 HIA 链接程序生成首份前缀，由 shell 拼接和对齐。此后，每个请求从收到整份源码包到输出最终镜像都在一个 ARM64 进程内完成。用第二个种子重复如下。

~~~bash
bash "$A/build.sh" "$H" "$W/old/stage3" "$W/expanded"
bash "$D/build.sh" "$A" "$W/source" "$W/expanded/stage3" "$W/warm"
cmp "$W/cold/hia" "$W/warm/hia"
cmp "$W/cold/hia-cross" "$W/warm/hia-cross"
python3.12 -IBS "$D/check_dual.py" "$H" "$A" "$W/source" "$W/warm" | cmp - "$D/verified.json"
~~~

若要重放额外的 34 份原始模块和实时 x86-64 对照，先按 [双工具实验](../hia_dual_rebuild/README.md) 生成该实验的 `source` 和 `separate/bin`，用 `DUAL` 指向其工作目录。最后一条需 Linux x86-64。

~~~bash
python3.12 -IBS "$D/compare_ordinary.py" "$H" "$A" "$W/cold/hia" "$DUAL/source" | cmp - "$D/ordinary.json"
python3.12 -IBS "$A/replay.py" "$H" "$W/cold/hia-cross" "$DUAL/separate/bin/hia-cross" | cmp - "$A/cross.json"
~~~

## 结果与限制

- [verified.json](verified.json) 保存 19 个模块的源、独立 ELF 和原始函数体摘要。参考路径独立读取和检查 Core，以 Clang 和 LLD 编码 512 字节自举入口和 680 字节跨目标入口，比较全部指令、静态链接与填充。连续三代重建的两个 ELF 分别相同。两种种子给出同一复验记录。23 个拒绝均无输出。
- 两次修改常量，两次在首个模块插入一个额外定义。后两项各增加 20 字节函数体，主机和跨目标工具的前缀分别有 5 和 17 个字节变化。四个完整输出均与独立重算结果一致。没有运行变体。
- [普通模式账本](ordinary.json) 保留原 570 份树内源码的 419 个成功、151 个拒绝。额外 18 个自举模块和 16 个目标模块全通过。这些是固定输入，不得将分组数量直接相加作为唯一源码总数。普通模式成功时与原扩展宿主的 ELF 摘要和长度一致，拒绝码从独立工具的 75 映射到此命令的 2。
- `hia-cross` 经 [原测试集](../hia_arm64_expanded_host/cross.json) 重放 738 个请求，715 个成功、23 个如期拒绝。651 个 ELF、Mach-O 和 COFF 对象均与 x86-64 对照逐字节相同。只有两条目标查询报告不同宿主。
- [bounds.py](bounds.py) 独立解码实际两个 ELF 入口的 4 和 16 处 BL，核对每处目的地址与对应模块。另用 Z3 4.15.4 检查分段、表项、工作区、对齐和 BL 范围的局部整数不变量。8 个反例查询均为 unsat，放宽两个上限后有 sat 对照。可选复验命令为 `python -IB "$D/bounds.py" "$W/cold" | cmp - "$D/bounds.json"`。证明假定实际实现遵循建模的长度、循环步进与地址公式，未从全部机器指令推导这些前提。
- 26 MiB 可写区依次容纳输入及探测字节、描述表、临时 ELF、编译器暂存区和最终镜像。它与只读可执行段分离。双工具命令未完成通用语义验证。它依赖已审查的私有调用约定、受支持的源程序和工具链来源，不鉴别任意源包的身份。这里的自举覆盖两个固定工具，不包含 Runtime、系统 SDK 和全语言优化器。

## 固定摘要

| 文件 | SHA-256 |
| --- | --- |
| 旧 ARM64 种子 | `eee46716f782ce94cf82179086a08351993fd23132c56c1a587801ed6d36ce2f` |
| 扩展 ARM64 种子 | `5b8e1d174f3c24238b06e318f2d1cc8b27d71cffc4517753acd80445d25f89ed` |
| hia | `26e94bd3c456c1d64376abdbdde97ffe87d853f3d4e11261893463bfa683ec0e` |
| hia-cross | `7a696b52fc78a7f51c7f86280ebc16e1e56f8d92d623a5b253f2fabeb682d6a3` |
| SHA256SUMS | `b98abad06fd6f60c0e3d970c7ce169f14c49576aecd7cc6bc7e46c067b18d849` |
| HIA-26e94bd3-linux-aarch64.tar.xz，624008 字节 | `d9be022457f6e7fff48cb269606dd4d2a918872d43dc9046da9cba6aa4248a0e` |

在 GNU tar 1.35 和 xz 5.8.3 下两种种子的归档一致。更换压缩器时以归档内清单和实际文件摘要另行比对。
