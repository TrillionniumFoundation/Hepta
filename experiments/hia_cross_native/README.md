# hia-cross 单进程跨目标汇编器

同一份 HIA 文本现在可以经一个本地命令生成六种目标对象。入口、查询、解析、类型准入、指令和对象编码都在静态程序内。直接使用见 [USAGE.md](USAGE.md)。这个可选命令不替换 [Linux 自举入口](../hia_dispatch_release)。它不会调用模型、推断目标、修改源码或执行产物。

## 复建并复验

在可信的 Hepta 检出根目录操作。HIA 为 [离线工具包](../hia_dispatch_release) 的 hia 或 [源码冷启动](../hia_source_bootstrap) 重建的同字节产物。需要 Bash、GNU/Linux 命令、patch、prlimit、GNU tar、xz。可选的独立复验使用 Python 3.12 标准库和当前源码树。

~~~bash
set -euo pipefail
umask 077
H=$(pwd -P)
D=$H/experiments/hia_cross_native
W=$(mktemp -d)
bash "$D/kit.sh" "$H" "$HIA" "$W/out"
python3.12 -IBS "$D/verify.py" "$H" "$HIA" "$W/out/work" | cmp - "$D/results.json"
cd "$W"
tar xf out/hia-cross-0509d984-linux-x86_64.tar.xz
cd hia-cross-0509d984-linux-x86_64
sha256sum --check --strict --quiet SHA256SUMS
bash link.sh src "$HIA" "$W/rebuild"
cmp hia-cross "$W/rebuild/hia-cross"
~~~

| 产物 | SHA-256 |
| --- | --- |
| hia-cross，6,086,656 字节 | 0509d9849004970579408c8db52c07ac2cabf01924055b1827ee94ee96213d60 |
| SHA256SUMS | b537e4e6ccad03c395b9bc07f9b81393c9a16beee92d2dbffe4eb8ffc6269800 |
| hia-cross-0509d984-linux-x86_64.tar.xz，438,324 字节 | 116e9b0d2adad7f10945e52f1a23b2ed6381eb1627c3f79feb4f263232e73b7a |
| results.json | fa2203bd3073b23a7974147b9d7d113790e14c00662b58a93939902ebf9227d0 |

## 实现边界

1. [prepare.sh](prepare.sh) 在新目录组合已审阅的 HIA 源模块，应用 [单字母符号修复](../hia_flow_short_names) 与 [写入暂存](../hia_portable_rollback)，核对 [19 份输入的摘要](source.sha256)。重建离线包内的源码集不需要再打补丁。
2. [link.sh](link.sh) 只信任指定的 hia。HIA 生成打包器、过滤器和链接器。16 个模块汇编成平坦机器码。[pack.hepta](pack.hepta) 给出入口程序和 ELF 可重定位对象。[HIA 静态链接器](../../examples/hia_bootstrap/elf_static_linker.hepta) 消解全部 16 个外部调用。Python 的两份作者脚本仅用于检查或修改 HIA 源码。
3. [route.hepta](route.hepta) 解析工具命令和目标行。普通 HIA 文本走共享的 Core 前端，然后进入目标编码器。Windows 使用 [标量](../hia_win64_source)、[只读缓冲区](../hia_win64_buffer) 或 [普通与延迟写入](../hia_win64_mutable) 编码器。寄存器计划使用独立的三个后端。[原生帮助](../hia_native_help) 返回契约和修改建议。没有通用优化器在背后改写计划。
4. [verify.py](verify.py) 从原始机器码、对象和调用记录独立重建整份 ELF，并逐字节检查所有代码、重定位及对齐填充。每个原文样本另走单独构建的前端和编码器。普通 HIA 的 v1 与 v2 写法均须得到同样 Core 和相同目标对象。还核对 ELF 节名、Mach-O 平台和最低版本、COFF 代码及展开节。该检查能验证组合过程，不能排除共享组件中同一处语义错误。

[两台 Linux x86-64 的复验结果](results.json)均为 715 次成功、23 次拒绝。其中 651 次为对象输出，包括 326 个 ELF、216 个 Mach-O 和 109 个 COFF。其余成功请求含教学查询和两个结构回执。未加载任何生成的用户对象。实际运行覆盖见各受限后端的独立调用记录。此命令未在 Windows、Android 或 iOS 主机运行，也未把手机纳入局域网管理。
