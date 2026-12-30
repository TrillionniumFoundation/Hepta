# 原生 v1 行尾规范化

旧 v1 前端原样传递字节，后级却只识别 LF。这里在 13 份自举源码中替换一个模块 [normalize.flat.hepta](normalize.flat.hepta)，保留了对原文件的[补丁](normalize.patch)。改动只在 HIA 的 f18。开发脚本 [author.py](author.py) 复用原生成器，先重现原文件，再在内存中调整生成逻辑，核对 21 个函数只有 f18 改变，并做宿主 Core 往返。实际汇编无需 Python。

- 直接保留 LF。遇到 CR 时，先检查下一字节仍在输入范围内且为 LF，再输出一个 LF。可以混用两种行尾。其余字节原样保留。
- 单独的 CR 或 CR CR LF 返回原有错误码。调用方必须丢弃工作区中的部分结果。命令行返回 2，标准输出为空。超过 1 MiB 的普通请求返回 3，容量按处理前的字节数计，包含协议头。
- v1 属性中的字面量反斜杠转义保持原样，字符串中的实际换行即使折成 LF 也不能通过完整汇编。带 HBE1 的请求仅处理文本正文。JSON、v6 和自举帧各走既有协议。v2 的短写和 TAB 处理不变。

在 f18 的 v1 循环中，每次回到块 b3 时，已读前缀中的每个 CR 都有配对的 LF，输出长度不超过已读长度。普通字节从 b4 到 b12 消耗一个字节。遇到 CR 走 b6，到达输入末端就跳过下一次读取，只有未到末端才在 b8 取下一字节。若为 LF，b11 和 b12 消耗这对字节并写一次 LF，否则 b10 标记错误并返回。写入仍由原来的 f19 检查容量。这段说明用于源码审阅，未对机器码做形式证明。

## 核对结果

[回放记录](corpus.json)包含以下三组对照。

- 441 份 v1 的 CRLF 正文经过旧规范化器后仍含 CR。旧汇编器拒绝 437 份，退出 2 且无产物。单独使用新规范化器再交给旧汇编器，这 437 份恢复原 LF 产物。其余 4 份显式 v6 原先已能汇编。
- 新自举 ELF 直接接收 502 份带 CRLF 的请求。441 份原 v1、5 份原 v2、51 份基础 JSON、5 份复合 JSON 的产物分别与历史长度和 SHA-256 相符，共 73,320,523 字节。另核查 5 份 HBC0 的规范 Core。
- 对 446 份文本分别送入原始 LF、全 CRLF、交替行尾，共 1,338 次独立核对。v1 逐字节恢复原文，v2 三种展开结果一致。完整输出与旧种子回执摘要分别对照上次记录。

[定向回归](controls.json)含编辑器曾拒绝的 [u8](u8.hepta) 和 [u32](u32.hepta) CRLF 输入，分别生成与 LF 相同的 912 和 832 字节对象。另穷举一个八行程序的 256 种行尾组合，核对宿主 Core、原生规范化文本和完整对象。还覆盖 7 种孤立 CR、10 种后级拒绝、v2 行为、1 MiB 与多一字节、JSON 空白和字符串内部换行、显式导出头。含缓冲区的程序用 2573 和 10 两种上限产生不同对象。2573 的小端前两字节恰为 CR LF。

此版本仍拒绝以孤立 CR 结束、无末尾换行、或以 TAB 分隔特定标记的 v1 文本。后续 [hia_whitespace](../hia_whitespace) 处理其中一部分。测试没有运行用户程序或改写已安装的 MCP 服务。

## 构建与复核

使用 Linux x86-64、4 KiB 页、可信且无并发写入者的私有可执行目录。复核使用 CPython 3.12、Hepta 测试依赖、libseccomp.so.2、Bash、GNU 文件工具、patch、sed 和 prlimit。ROOT 指向 [Hepta 13127fd](https://github.com/TrillionniumFoundation/Hepta/tree/13127fddfeb53bae9c595f2df8f5b1cc92237fd9) 或通过相同逐文件哈希校验的检出，EXP 指向包含本实验及相邻实验的 experiments。COLD 是按[上一版](../hia_inprocess_build/README.md)的 build.sh 建出的完整目录，需保留 src、objects、initial、hia-self、pack、link、filter.hepta 和 rebuild.bundle。运行前清空环境中 HEPTA_HIA_ 开头的选项。

~~~sh
set -euo pipefail
umask 077
W=$(mktemp -d)
D="$EXP/hia_line_endings"
I="$EXP/hia_inprocess_build"
N="$EXP/hia_complete_nominal"
A="$EXP/hia_x64_allocator"
patch --batch --fuzz=0 -o "$W/review.hepta" "$COLD/src/normalize.flat.hepta" "$D/normalize.patch"
cmp "$W/review.hepta" "$D/normalize.flat.hepta"
python3 -IB "$D/author.py" "$ROOT" | cmp - "$W/review.hepta"
python3 -IB "$D/build.py" --root "$ROOT" --cold "$COLD" --inprocess "$I" \
  --allocator "$A" --work "$W/out" | cmp - "$D/build.json"
common=(--root "$ROOT" --build "$W/out" --allocator "$A" --cold "$COLD")
python3 -IB "$D/check.py" "${common[@]}" | cmp - "$D/controls.json"
python3 -IB "$D/corpus.py" "${common[@]}" --complete "$N" \
  --products "$EXP/hia_x64_additional/products.json" --jobs 2 | cmp - "$D/corpus.json"
~~~

[构建脚本](build.py)先核对源文件和原种子。它比较从 shared.flat.hepta 恢复的固定发码器、hia-complete 和 hia-self 的原始代码与独立 ELF，检查封装字节，另用宿主 Core VM 检查五个返回值和容量条件。然后只替换 normalize 对象，用分步打包、静态链接、独立 ELF 读取与重建、进程内自举核对 14 个对象和 18 处重定位。仅在输出与固定摘要和独立重建结果吻合后才启动新程序。子进程沿用已有的系统调用白名单及 CPU、地址空间和文件大小限制。这些入口共用发码器实现，不能由相同输出推断独立编译器互证、全语言正确性或任意输入安全。

[构建记录](build.json)中 hia-self-crlf 长 3,985,408 字节，SHA-256 为 51577e76b97e2cf9291bdf94e32859549bf9f30dcc6dfd4d76d6be802dece29f。新入口用新帧重建自身逐字节一致，换回旧帧可逐字节重建旧种子。完成上面的检查后，可以只用原生工具再次核对。

~~~sh
"$W/out/hia-self-crlf" < "$W/out/rebuild.bundle" | cmp - "$W/out/hia-self-crlf"
"$W/out/hia-self-crlf" < "$COLD/rebuild.bundle" | cmp - "$COLD/hia-self"
sed 's/$/\r/' "$D/u8.hepta" | "$W/out/normalize" | cmp - "$D/u8.hepta"
~~~
