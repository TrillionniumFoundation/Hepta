# 从同一份 HIA 工具重建自身和六目标汇编器

[直接使用](USAGE.md)。Linux x86-64、4 KiB 页。新命令接收一份纯 HIA 源码流，在进程内完成文本规范化、发码、对象封装和静态链接。已有可信 hia 时，日常重建无需 Python、C、Rust、外部汇编器或链接器。程序不读取源码路径，不运行用户输出。跨目标工具的用法及限制见 [hia-cross](../hia_cross_native)。

~~~bash
./hia <self.bundle | cmp - hia
./hia <cross.bundle | cmp - hia-cross
~~~

| 输入 | HIA 源段 | 输出 | 长度 |
| --- | ---: | --- | ---: |
| HIABLD01 | 13 | 旧扩展入口 | 由旧版摘要核对 |
| HIABLD02 | 16 | [前一版汇编器](../hia_dispatch_release) | 5,328,896 |
| HIABLD03 | 18 | hia | 5,509,120 |
| HIACRS04 | 16 | hia-cross | 6,086,656 |

每种流有八字节标识，后续每段为小端 u64 长度和原始 HIA 文本。首个启动对象由相应的 HIA 打包器生成。顺序见 [frame.sh](frame.sh)。两种 16 段请求使用不同打包器。入口按完整标识选择，拒绝后不会重试其他入口。重建流上限 8 MiB，段长 1 至 1 MiB。普通应用请求仍限制为 1 MiB。[pack.hepta](pack.hepta) 生成新入口和封装程序。52 MiB 匿名可写区域中，重建用的游标和暂存位置已移出扩大的输入区。自举时不生成动态可执行的暂存区。

## 从可信检出复验

使用全新的私有可执行目录，Bash、GNU/Linux 命令、GNU patch、util-linux、tar、xz、Python 3.12、GCC 和带 UBSan 的 Clang。下面第一步通过[独立冷启动](../hia_source_bootstrap)从源码建立前一版。已有前一版的解压目录时也可直接把 B 设为它。检验时依赖 Python 读取已知中间对象。生成器只用于核对仓内原文。

~~~bash
set -euo pipefail
umask 077
H=$(pwd -P)
E=$H/experiments
D=$E/hia_dual_rebuild
W=$(mktemp -d)
python3.12 -IBS "$E/hia_source_bootstrap/replay.py" "$H" "$W/seed" | cmp - "$E/hia_source_bootstrap/verified.json"
bash "$E/hia_source_bootstrap/kit.sh" "$H" "$W/seed" "$W/base"
B=$W/base/hia-linux-x86_64
bash "$E/hia_cross_native/prepare.sh" "$H" "$W/separate"
bash "$E/hia_cross_native/link.sh" "$W/separate/src" "$B/hia" "$W/separate/bin"
bash "$D/prepare.sh" "$B/src" "$W/separate/src" "$W/source"
bash "$D/build.sh" "$W/source" "$B/hia" "$W/build"
python3.12 -IBS "$D/verify.py" "$H" "$B" "$W/source" "$W/build" "$W/separate/bin" | cmp - "$D/replay.json"
bash "$D/kit.sh" "$H" "$W/source" "$W/build" "$W/release"
~~~

[验证记录](replay.json)覆盖 19 个自身对象和 17 个跨目标对象，分别有 24 和 16 处静态调用。独立核对各段原始机器码、相对位移、填充与整份 ELF。依次用刚生成并核对过的程序继续重建，连续三代同时得到相同的自身和跨目标工具。另单独修改下一代打包器和跨目标命令解析器中的一个常量，分别对照独立发码与链接。两份变体各仅改变 ELF 中的一字节，偏移为 3,820,341 和 7,191。没有执行变体。24 个拒绝都没有标准输出。

| 文件 | SHA-256 |
| --- | --- |
| hia | 3c42ef1cbe7065941bef0e3d1c395686ee6dec2ed2c640f4b111f509203e8c4f |
| hia-cross | 0509d9849004970579408c8db52c07ac2cabf01924055b1827ee94ee96213d60 |
| SHA256SUMS | eac195b2467e0505125a2aaeceb99316423c8f0a60f85f4045ab1c6a4e9a1543 |
| HIA-3c42ef1c-linux-x86_64.tar.xz，1,053,212 字节 | 94ca01d87fc20d0ffc859b1e6d73f7b884aed007a5e68a67b8d1201216e9b136 |

两台 Linux 主机以 GNU tar 1.35 及 xz 5.8.1、5.8.3 得到相同归档。更换压缩器应同时核对工具与清单。

## 跨仓原件

[corpus.sh](corpus.sh) 为三个原有测试生成私有副本，仅替换候选汇编器身份。源文件、样本清单、接口选择和所有预期机器码摘要保持不变。C 和 L 为 [跨仓复验](../hia_dispatch_release#跨仓复验) 中的冷启动工作目录和 runtime.jsonl，R 为同一份 Runtime 源码。需 Python 3.12、仓库依赖和 libseccomp.so.2。

~~~bash
bash "$D/corpus.sh" "$H" "$R" "$C" "$W/build/hia-dual" "$L" "$W/corpus" | cmp - "$D/corpus.sha256"
~~~

此版本覆盖 Hepta 570 份原件和 481 份短写，另有 5 次组合 Core 检查。Runtime 791 份原件中 789 份完整程序与 785 份短写发码，2 份前缀片段单独拒绝，所在完整程序分别通过。不同请求涉及不同前缀和 ABI，不能把这些结果解释为单一通用接口的全部应用运行覆盖。

固定点、逐字节对照和多种子重建提高了可复验性。仍需信任启动路径、原文与机器环境。生产 Python 工具、通用优化与验证器、Runtime 服务和手机应用均未由这两条命令完整重建。
