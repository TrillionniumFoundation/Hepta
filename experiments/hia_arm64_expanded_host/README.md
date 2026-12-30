# 扩展 AArch64 Linux 原生宿主与六目标 hia-cross

[build.sh](build.sh) 用原有 HIA 种子直接汇编扩展宿主三代。[link.sh](link.sh) 用新宿主和 HIA 静态打包器生成单进程 `hia-cross`。最终程序直接读取标准输入，不启动其他程序，也不执行用户对象。查询、目标和可用子集沿用 [hia_cross_native 的协议](../hia_cross_native/USAGE.md)。

实测环境为 x86-64 Linux 与 QEMU 10.2.1 用户态模拟。运行的是静态 AArch64 Linux ELF。没有 ARM64 Linux 真机、手机或 Windows 系统运行证据。六个目标指 Linux x86-64、Linux ARM64、Android ARM64、macOS ARM64、iOS ARM64、Windows x64 的受限对象生成。对象格式、系统调用、设备授权与应用部署是不同层面的工作。

## 复建

在 Hepta 提交 `91abfa71d5a5046958fc09f796f351652b27d77e` 的可信源码树上运行，`D` 也可指向独立保存的本实验目录。需要 Linux、Bash、GNU coreutils 和 patch。x86-64 主机还需 `qemu-aarch64`。首次复建旧种子沿用 [已有冷启动](../hia_register_arm64/arm_host.sh)，需要 GNU awk、QEMU 和 Python 3.12。已有同摘要的旧 ARM64 `stage3` 时可省略这一行。当前构建与链接无需外部汇编器、Python 或 x86-64 的 hia。独立测试另外需要 Python 3.12、Clang 21 和 LLD。

~~~bash
set -euo pipefail
umask 077
H=$(pwd -P)
E=$H/experiments
D=$E/hia_arm64_expanded_host
W=$(mktemp -d)
export TMPDIR="$W"
bash "$E/hia_register_arm64/arm_host.sh" "$H" "$W/old"
bash "$D/build.sh" "$H" "$W/old/stage3" "$W/new"
bash "$E/hia_cross_native/prepare.sh" "$H" "$W/prepared"
bash "$D/link.sh" "$W/prepared/src" "$W/new/stage3" "$W/linked"
runner=()
if [[ $(uname -m) == x86_64 ]]; then runner=(qemu-aarch64); fi
cross="$W/linked/hia-cross"
printf 'targets\n' | "${runner[@]}" "$cross"
printf 'demo' | "${runner[@]}" "$cross" > "$W/sample.hepta"
{ printf 'flow arm64-apple-ios16.0\n'; cat "$W/sample.hepta"; } |
    "${runner[@]}" "$cross" > "$W/sample.o"
~~~

| 文件 | 字节 | SHA-256 |
| --- | ---: | --- |
| 旧 stage3 | 327680 | `eee46716f782ce94cf82179086a08351993fd23132c56c1a587801ed6d36ce2f` |
| cli.hepta | 240817 | `9e39eabb5f7740e95374d9520fd7e0885a8d3d747f8d13eba72b473cda6b2754` |
| 新 stage1、stage2、stage3 | 327680 | `5b8e1d174f3c24238b06e318f2d1cc8b27d71cffc4517753acd80445d25f89ed` |
| join | 65536 | `f3ca98efbdc8e385856f44539407d9dcdf958c9db657f65147b7cbd2b6b8724a` |
| hia-cross | 5832704 | `7a696b52fc78a7f51c7f86280ebc16e1e56f8d92d623a5b253f2fabeb682d6a3` |

## 宿主为何曾返回 75

[cli.patch](cli.patch) 修改 [旧宿主 HIA 原文](../hia_a64_cli/cli.hepta)。[generate.py](generate.py) 保留可审阅的规则来源。输入程序始终按原始字节交给 HIA 宿主。没有预处理源码编号的宿主脚本。

- 原有栈帧仅有 8 或 9 页，值编号达到 2240 就被拒绝。实际 Win64 HIAREG01 编码器使用 v2438，普通目标模块有 v2702、v3000，仓内另有 v3290。现在逐函数检查所有操作数、块形参和结果，按最大编号保留 8 至 14 个 4096 字节页，容纳 v0 至 v3519。每个值在 `16*(64+v)` 处占两字，底部 1024 字节保留作参数转移。超过首 32768 字节的地址由 x15 作为第二个基址。两段均使用 12 位、按 8 字节缩放的立即数。原有 127 层调用预算加入口共 128 帧，最坏仅帧空间 `128*(14*4096+16)=7342080` 字节。这是帧布局计算，未覆盖系统栈、信号或任意平台 ABI。
- 声明次序与编号分离。首个函数为 f0，辅助函数可稀疏、乱序，范围 f1 到 f191。输入读完后，HIA 根据声明表将调用目的绑定到实际顺序。未声明目标、重复编号、调用入口均拒绝。数字块入口 b0，块编号小于 512。总标签区与重定位上限保持 6200 和 5000。模块名允许 ASCII 大小写。
- 单个命名函数可使用非数字标识符。要求原文不超过 65536 字节、无调用、入口在首块，值名全局唯一。标识符由 ASCII 字母开头，后接字母、数字或下划线，总长至多 63。函数名保留 f 加数字前缀。HIA 逐字节对照标识符，在临时区为至多 1024 个值和 256 个块分配编号，含前向分支。
- 宿主只适用于已检查的 `hia-asm.v1`、Core v8/v9、私有三缓冲区入口 `(readbuf,mutbuf,mutbuf) -> (u32)`、单返回函数、固定 `effects(read,write,trap)` 和支持的指令集。上限仍为 1 MiB 输入、16000 行记录、858112 字节中间包和 786432 字节函数体总量。原生读取器仅执行该子集所需的结构检查。它不提供通用类型、效果或借用验证，勿把任意输入交给它生成后直接运行。

## 六目标命令的构建及证据

[targets.sha256](targets.sha256) 固定 16 个 HIA 原始模块。[route.patch](route.patch) 只为最终组合命令改正查询里的宿主名。原始路由器也单独汇编并核对。[join.hepta.inc](join.hepta.inc) 是完整的 HIA 链接程序。先从逐个经核对的独立 ELF 中取出位置无关的函数体。再读取有序的 16 个小端 u64 长度，计算总布局、16 处直接 BL 调用、静态 ELF 头和 10 MiB 零初始化可写区。Shell 只负责编排、收集长度、串接输出和尾部文件对齐。布局和启动序列专用于这组固定内核，不能当成通用 ELF 链接器。

[entry.py](entry.py) 和 [author_link.py](author_link.py) 给出打包器的创作规则。[verify_link.py](verify_link.py) 用 Clang 和 LLD 独立编码相同启动指令并解出真实调用位移，检查 680 字节入口、全部函数体、ELF 和填充。另有 3 次非执行布局变化和 5 次无输出拒绝。这种核对共享入口的控制流设计，未形式化验证 Linux 系统调用。

[replay.py](replay.py) 按 [旧版测试顺序](../hia_cross_native/verify.py) 重放 738 个请求。[cross.json](cross.json) 来自同时运行 ARM64 版和既有 x86-64 版。715 个成功，23 个按预期拒绝，651 个目标对象包括 326 ELF、216 Mach-O、109 COFF，均逐字节一致。只有两条 `targets` 查询的 `host` 字段按实际架构不同。记录分别保留原始摘要和仅对该字段归一化的摘要，后者与旧版已提交账本相同。未运行这些应用对象。无 x86-64 参考程序时也能重放 HIA 命令并对照旧账本，输出 `live_x86_64=false`。

~~~bash
python3.12 -IBS "$D/generate.py" "$H" | cmp - "$W/new/cli.hepta"
python3.12 -IBS "$D/author_link.py" "$H" pack | cmp - "$D/join.hepta.inc"
python3.12 -IBS "$D/author_link.py" "$H" route | cmp - "$D/route.patch"
python3.12 -IBS "$D/verify_link.py" "$H" "$W/prepared/src" "$W/linked"
python3.12 -IBS "$D/replay.py" "$H" "$cross"
python3.12 -IBS "$D/boundaries.py" "$H" "$W/old/stage3" "$W/new"
python3.12 -IBS "$D/verify.py" "$H" "$W/old/stage3" "$W/new"
~~~

## 覆盖范围

[corpus.jsonl](corpus.jsonl) 固定 Hepta 提交 `91abfa71d5a5046958fc09f796f351652b27d77e` 的 570 份 `.hepta` 原件。[dual.jsonl](dual.jsonl) 另列 34 个构建模块，两组有重用，不能相加作为源码总数。每行记录相对路径、原始摘要和新旧退出状态。成功时另记录完整 ELF 及函数体摘要。所有旧版成功项逐字节不变。所有新宿主成功项均通过 [host_model.py](host_model.py) 的独立路径对照，先从源码检查 Core，再由参考编码器构造整份 ELF。参考路径按需转换已检查的名称，按定义偏移算栈页。这些转换不进入原生发码路径。两者共享机器指令约定，逐字节一致不代表没有共同错误。

| 原始输入 | 原宿主成功 | 新宿主成功 | 新宿主拒绝 |
| --- | ---: | ---: | ---: |
| 固定树 | 395 | 419 | 151 |
| dual 的 src | 14 | 18 | 0 |
| dual 的 targets | 7 | 16 | 0 |

151 项均返回 75 且没有标准输出。按首个可见的子集差异分组，有 56 份 Core JSON、33 份 v2、4 份 v6、7 份显式导出、13 份其他入口、6 份其他效果、28 份含 copy_range、2 份大端操作、1 份混用标识符和 1 份超限命名程序。该标签不表示精确的内部拒绝位置。v2 应用可由组合后的 `hia-cross` 走另一条前端路径。34 份 dual 成功指每个单独的 Linux ARM64 ELF，未声称已将那套 x86-64 自举命令全部移植到 ARM64。

[boundaries.py](boundaries.py) 枚举 3520 个栈槽的地址与页数，在核对整体 ELF 后运行 20 份固定小程序、140 次字节对照，并检查 10 个结构拒绝。不执行仓内 570 个输入的应用镜像。

复验额外的 34 个模块时，另按 [双工具重建说明](../hia_dual_rebuild/README.md) 在独立工作目录生成 `source` 和 `separate/bin`。下文用 `DUAL` 表示该工作目录。最后一条仅在 Linux x86-64 执行，以同时运行已固定摘要的 x86-64 对照命令。

~~~bash
python3.12 -IBS "$D/verify.py" "$H" "$W/old/stage3" "$W/new" "$DUAL/source"
bash "$D/link.sh" "$DUAL/source/targets" "$W/new/stage3" "$W/again"
cmp "$cross" "$W/again/hia-cross"
python3.12 -IBS "$D/replay.py" "$H" "$cross" "$DUAL/separate/bin/hia-cross" | cmp - "$D/cross.json"
~~~
