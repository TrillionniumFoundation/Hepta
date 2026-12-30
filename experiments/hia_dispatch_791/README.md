# 三种显式配置的单进程 HIA 汇编器

此实验在 Linux x86-64 生成一个 5,328,896 字节静态 ELF。它把扩展版 hia-self、[binary64 位型研究](../hia_fp64_words) 和[宽标量](../hia_wide_scalar) 的内核直接链接进同一个进程。输入走 stdin，输出走 stdout。调度器、文本前端、校验、机器码发射、对象封装和静态链接器都从 HIA 源码构建。没有依赖宿主汇编器、外部链接器、动态加载器或执行子程序进行分发。

[使用说明](USAGE.md) 列出了输入格式和离线自检命令。普通请求沿用扩展版协议。四字节 `HBW1` 后直接跟宽标量原文，`HBF1` 后直接跟研究方言原文。两条分支先按请求头选择，任何拒绝均终止，不把输入交给其他配置试编。普通配置内部沿用既有 Core 类型降级规则。没有自动按文件名或文件内容激活研究入口。

| 固定材料 | 字节 | SHA-256 |
| --- | ---: | --- |
| hia-dispatch | 5,328,896 | `157b4221e22b411d0df81b7f4ab3eddfadf8fad10c9379257bdabfd001b5493e` |
| rebuild.bundle | 3,944,049 | `7047904c6a9949b602e5376f0bc515f2175e8161ee7ac2d48017ec2499f2c3ca` |
| hia-dispatch-linux-x86_64.tar.xz | 617,648 | `99fadd9ff48a658a2157b26a590b72f075f8f3803f4130c59bf4000517b5a07c` |

## 自举与冷重建

有可信新工具和新源码包时，只需一次调用。

~~~sh
./hia-dispatch < rebuild.bundle > next
cmp hia-dispatch next
~~~

从旧发布包起步时，使用可信 Linux x86-64 主机、4 KiB 页和可执行的私有新目录。需要 Bash、GNU 文件工具、GNU patch、sed、util-linux。验证时需要 Python 3，打包需要 GNU tar 和 xz。文件工具只做准备、流拼接、监督和核验。

- HEPTA 指向 Hepta 源码根，D 指向本实验。
- ORIGINAL 是包含 hia-self、rebuild.bundle、frame.sh、src 和示例的 [hia_self_release](../hia_self_release) 已解压目录，工具摘要以 `e4ff3f39` 开头。
- EDGE 是等价的 36 槽扩展实验目录，提供针对该发布包的 build.sh 和 shared.patch。也可直接从已验证的 EXTENDED 开始。扩展工具和源码包摘要由 [build.sh](build.sh) 固定。
- FP64 和 WIDE 分别为上述相邻研究目录。WIDE 的 HIA 前缀允许使用 `wide.prefix.hepta.inc` 或原名，必须通过同一份摘要检查。
- RUNTIME 是带有三个固定样本的 hepta-runtime 源码根。仅 check.py 需要这些样本。

~~~sh
set -euo pipefail
umask 077
W=$(mktemp -d)
EXTENDED="$W/extended"
bash "$EDGE/build.sh" "$ORIGINAL" "$EXTENDED"
bash "$D/build.sh" "$HEPTA" "$EXTENDED" "$FP64" "$WIDE" "$W/build"
bash "$D/kit.sh" "$W/build" "$ORIGINAL" "$W/kit"
(cd "$W" && python3 -IB "$D/check.py" "$W/build" "$ORIGINAL" "$EXTENDED" "$RUNTIME") > "$W/results.json"
cmp "$D/results.json" "$W/results.json"
python3 -IB "$D/author.py" "$HEPTA" | cmp - "$D/pack.hepta"
~~~

[author.py](author.py) 是可选的可读开发工具，基于[原始进程内重建入口](../hia_inprocess_build) 的生成器再生 [pack.hepta](pack.hepta)。正常构建直接使用 HIA 源文件。扩展工具首先从各源文件生成 16 个内核，并生成 HIA 对象包装器和链接器命令。包装器构造入口和内核共 17 个 ET_REL 对象，最后由 HIA 静态链接器输出单个 ELF。接下来三代各从单份纯 HIA 源码流自举，与分步构建结果完全一致。

## 接口保持与内存布局

[frame.sh](frame.sh) 按固定顺序把 16 份源码封为 `HIABLD02`，条目见[源文件清单](sources.sha256)。新增 fp64、wide 和 legacy 是两个新后端和原有包装器。共享现有 frontend 内核。旧协议 `HIABLD01` 单独选择 legacy 包装器处理 13 份源文件，因此新版本仍可重建两份旧版工具。旧版本不会解析新格式。

日常请求总长上限仍为 1 MiB。工作区为匿名可读写的 48 MiB 映射。各路径互斥。浮点分支输出从 2 MiB 起，临时区从 4 MiB 起。宽标量分支先使用独立的 1 MiB JSON 输出和 1 MiB 前端临时区，随后使用互不重叠的 8 MiB 校验状态和 8 MiB 解码区。两条扩展路径共用已有的 ET_REL 头部检查和写出逻辑。自举请求上限 4 MiB，链接包位于 [16,24) MiB，ELF 输出位于 [24,32) MiB，链接器工作区位于 [32,48) MiB。编译时的临时映射不具备可执行权限。

## 具体验收

[check.py](check.py) 只运行固定工具，对输入样本只编译和读回。[结果](results.json) 记录了机器码区间和请求对照。

- 逐一核对 17 个代码区间与 22 个 PLT32 静态调用。独立计算各有符号偏移，比较每段原始内核、ELF 权限和填充。验证方法针对本布局。
- 在仅有工具文件的独立目录、空 PATH 中重建新版本和两份旧版本。另改变下一代包装器中一个请求头常量，新生成的 ELF 相应改变，并与分步发码、包装和链接完全一致。变体未执行。
- 普通示例与既有结果逐字节一致。使用显式宽标量入口给同一示例发码会产生另一个对象。两个宽标量原件及 v2 简写输出对应原后端的 30,584 和 6,512 字节对象。浮点原件输出 18,608 字节对象。三者在普通入口或错选入口均拒绝。21 个负例检查状态以及 stdout 为空。
- 同一环境重复制包得到相同压缩字节。解压后校验清单，通过包内工具再次重建。压缩器版本可能影响归档字节，工具和源码流另有固定摘要。

本实验验证组装、静态链接、自举和选路。只覆盖这里列明的固定样本。没有执行研究对象、启用候选、访问网络、改动发布版或验证其他目标体系。仍需信任初始工具、内核和受控输入。自举固定点无法独立证明编译器实现无缺陷。
