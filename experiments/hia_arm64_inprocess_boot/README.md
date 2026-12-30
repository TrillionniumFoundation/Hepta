# Linux AArch64 单进程汇编器从九份 HIA 原文自举

完整命令读取连续的九份 HIA 源码，一次调用生成下一代的静态 ELF。第零代到第三代都是 2,949,120 字节，SHA-256 均为 `546204ab1e9fbf7b5de595aa82f6ba0e28785c60a0dca564bafe13d729bb0e02`。程序本身从标准输入读源码，向标准输出写二进制。三代自重建时无需子进程、脚本解释器、外部链接器或外部对象。实测 Linux x86-64 上的 QEMU AArch64 用户态。

[构建脚本](build.sh)在可信种子基础上准备第零代、拼接源码、保存每次调用的真实输出并在下一次调用前校验全件。独立模型只在复验时运行。源码流共 2,315,858 字节，SHA-256 为 `b03c564669cf516ac99300cf87e411877cc7a94cd3de4f10475e550cf7181d74`。按下表顺序直接连接原文，保留每份末尾 LF，无额外字节。

| 序号 | 原文 | 用途 |
| ---: | --- | --- |
| 1 | [route.hepta.inc](route.hepta.inc) | 路由单程序和九模块自举输入，在输出区暂存各段的起点和长度 |
| 2 | enum.hepta | 记录和枚举降级 |
| 3 | lower.hepta | 任务和递归链降级 |
| 4 | admit.flat.hepta | 基础 JSON 准入 |
| 5 | version.flat.hepta | 基础 JSON 版本处理 |
| 6 | [emit.hepta.inc](../hia_arm64_typed_text/emit.hepta.inc) | 带类型的 Core 准入与对象发码 |
| 7 | frontend.hepta | 文本 v1/v2 到基础 Core |
| 8 | json4.hepta | 三缓冲区汇编器和 ARM64 进程启动码生成 |
| 9 | [writer.hepta.inc](writer.hepta.inc) | 为三缓冲区程序写对象，或在自举模式中生成进程映像并重算所有模块间的调用位移 |

## 重建

使用受信的 Hepta 树 H、[区域汇编器](../hia_arm64_regions)构建目录 C 下的 g3 和 new.hepta、[双宿主](../hia_dual_rebuild)生成的 src 目录 S 和 targets/frontend.hepta 文件 F。Linux、Bash、GNU 工具，可执行且无其他写入者的私有工作目录。在 ARM64 Linux 可直接运行生成的命令。以下例子在 x86-64 Linux 用 QEMU 调用。

~~~bash
set -euo pipefail
umask 077
E="$H/experiments"
D="$E/hia_arm64_inprocess_boot"
J="$E/hia_arm64_core_json"
T="$E/hia_arm64_typed_text"
W=$(mktemp -d)
B="$W/boot"
patch -s -F0 -o "$W/json4.hepta" "$C/new.hepta" <"$J/entry.patch"
bash "$D/build.sh" "$C/g3" "$W/json4.hepta" "$S" "$F" "$T/emit.hepta.inc" "$B"

# 一次额外自重建，仅输入原文
qemu-aarch64 "$B/g3" <"$B/stream" >"$W/g4"
cmp "$W/g4" "$B/g3"

# 同一命令也处理单份原文
qemu-aarch64 "$B/g3" <"$H/experiments/hia_v9_arm64/word.hepta" >"$W/word.o"
readelf -h -s "$W/word.o"
~~~

初建依赖外部受信的 g3。[wide.hepta.inc](wide.hepta.inc)仅用于初建时产生可读 4 MiB 的打包器。打包器与最后一个模块共用 HIA 源码。初建的九个模块也全部由 HIA 重新生成。此后每一代在内存中逐个汇编九份源码、清空可复用的临时区并累积目标模块。打包逻辑从第一个新编模块取得启动区，依据完整进程的内存布局调整指令和头部，按新模块的实际代码长度生成衔接代码及调用位移。

## 独立复验

使用 Python 3.14、Clang 21 和 QEMU。只将已验证的原版工具作为执行文件。每次复验建立全新构建目录。

~~~bash
R="$W/region"
mkdir "$R"
cp "$C"/{new.hepta,g3} "$E"/hia_arm64_regions/{oracle.py,extend.py,anchor.S,result.jsonl} "$R/"
for n in 1 2; do
    TMPDIR="$W" python3 -IB "$D/replay.py" "$H" "$E/hia_arm64_source_single" \
        "$J" "$R" "$S" "$F" "$T/emit.hepta.inc" >"$W/test$n.json"
    cmp "$W/test$n.json" "$D/results.json"
done
~~~

- [复验程序](replay.py)从符号布局重建启动区，利用区域版独立 ISA 模型和 Clang 逐个对照组件体、启动程序、[模块间连接代码](bridge.S)与完整 ELF。重建时不读取对照模型产生的指令。
- 九份差分样例逐一改变每个模块的实际计算，加入加法或减法，改变容量判断、版本范围或错误码。逐份计算新的指令、后续模块位置、调用偏移、段长度和完整文件。前八项使后续入口移动，最后一项仅影响最后一个模块和段长度。记录每个完整映像摘要及变化的 BL 偏移。全部变体只核对字节。
- 检查六项源码流错误和三项初建包错误，均要求退出 75、无输出。第三代重新处理[前一版](../hia_arm64_source_single)全部 570 份固定原文，逐份核对源文件摘要、完整对象摘要和字节数。保留前一版 ABI 和公开范围，不执行生成的对象。
- 单个源码流限 4 MiB，自举流须超过 1 MiB，含九个 LF 结尾、各不超过 1 MiB 的 v1 模块。模块临时文件总计限 4 MiB，各模块含头和代码的有效长度上限 794624 字节，最终映像限 3 MiB。普通单份输入仍限 1 MiB，基础 JSON 限 262144 字节，复合 JSON 限 131072 字节。QEMU 进程限 CPU 20 秒、地址空间 2 GiB、栈 8 MiB，关闭 core dump。初建和三次迭代共限墙钟 100 秒，余下独立调用分别限 12 秒。
- 链接器使用固定的九个槽位和调用约定，依赖构建脚本验证输入身份及顺序。它只检查模块边界和选定头字段。错误顺序即使能够产生文件也不可执行。任意来源的程序不在实验范围内。该固定点没有覆盖冷种子的全部可信性、真实 ARM 硬件、其他架构、服务、通用链接器或速度。
