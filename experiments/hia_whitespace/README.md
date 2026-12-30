# v1 文件末尾、TAB 与空白行

新版把文本规范化保留在 HIA 内。在前一个 CRLF 实验的 13 份自举源码中，仅替换 normalize.flat.hepta 内的两个函数。开发时可从 [原始作者程序](https://github.com/TrillionniumFoundation/Hepta/blob/13127fddfeb53bae9c595f2df8f5b1cc92237fd9/tools/generate_hia_assembly_v2_frontend.py)复现，或从[前一份 HIA 文件](../hia_line_endings/normalize.flat.hepta)应用 [normalize.patch](normalize.patch)。实际执行无需 Python，也不需要改变编辑器原始文件。

- f0 在识别 v1 后按字节扫描记录。LF 与 CRLF 都终止一行，可以混用。单独的 CR 拒绝。只含空格或 TAB 的完整行不传入后级。每个非空行输出一次 LF，包括未以换行结束的最后一行。没有补全缺失的指令、属性或 end。
- f18 复用原有 v2 复制逻辑。仅在双引号外把 TAB 换成一个空格。双引号内跟踪反斜线转义，原始字节连同非法的 TAB 都交给后级判断。原始换行会结束该行的引号状态，跨行的非法字符串由后级拒绝。v1 不进入 v2 注释或短写展开逻辑。字符串中的 # 不具有注释语义。
- 请求按原始字节计量。普通请求上限 1 MiB，包含帧。行数上限 16,384，单行至多 16,384 字节，CR 计入行宽。保留一个原生 ABI 例外，末尾没有换行且全为空格或 TAB 的填充区可以超过行宽，以兼容原先的 1 MiB 填充测试。此处宿主拒绝超过行宽的填充。其他行宽及行数现在按宿主限制，旧版可能接受的超长行会被拒绝。补末尾 LF 也需要输出容量。64 行可见文本占 1,048,575 字节时可恰好补齐，1,048,576 字节时原生拒绝且不输出前缀。
- 已知区别仍包括宿主接受文件末尾孤立 CR 及 JSON 属性键的某些 Unicode 转义，原生汇编器继续拒绝。未扩展 Unicode 分隔符、v6 专用前端、协议头或 v2 语法。独立规范化器只处理字节形态，完整汇编由下游负责。按返回码判断成功，失败不能消费临时输出。

## 复核

Linux x86-64、4 KiB 页、可信且无其他写入者的私有可执行目录。复核依赖 CPython 3.12、Hepta 依赖、libseccomp.so.2、GNU 文件工具、Bash 和 patch。ROOT 为 [Hepta 13127fd](https://github.com/TrillionniumFoundation/Hepta/tree/13127fddfeb53bae9c595f2df8f5b1cc92237fd9) 或逐文件哈希相同的检出，EXP 为含相邻实验的 experiments。COLD 是 [hia_inprocess_build](../hia_inprocess_build) 的完整冷启动目录。PREVIOUS 是 [hia_line_endings](../hia_line_endings) 中 build.py 的完整输出目录。清空环境中 HEPTA_HIA_ 开头的选项。

~~~sh
set -euo pipefail
umask 077
W=$(mktemp -d)
D="$EXP/hia_whitespace"
L="$EXP/hia_line_endings"
I="$EXP/hia_inprocess_build"
A="$EXP/hia_x64_allocator"
patch --batch --fuzz=0 -o "$W/review.hepta" "$L/normalize.flat.hepta" "$D/normalize.patch"
cmp "$W/review.hepta" "$D/normalize.flat.hepta"
python3 -IB "$D/render.py" "$ROOT" | cmp - "$W/review.hepta"
common=(--root "$ROOT" --previous "$PREVIOUS" --lines "$L" --allocator "$A")
python3 -IB "$D/rebuild.py" "${common[@]}" --cold "$COLD" --inprocess "$I" \
  --work "$W/out" | cmp - "$D/build.json"
python3 -IB "$D/controls.py" "${common[@]}" --build "$W/out" | cmp - "$D/controls.json"
python3 -IB "$D/replay.py" "${common[@]}" --build "$W/out" \
  --complete "$EXP/hia_complete_nominal" --products "$EXP/hia_x64_additional/products.json" \
  --jobs 2 | cmp - "$D/replay.json"
~~~

重建脚本先核对旧产物、源码、工作区与边界行为。独立 HIA 发码器和两个旧版自举入口的字节输出必须完全相同，再检查 HIA 过滤器封装。新静态 ELF 通过 14 个对象的分步打包、链接、18 处重定位核对、两个旧种子的直接自举以及固定哈希检查后才启动。运行受既有系统调用白名单和资源上限限制。这些过程共享发码器，不能视作独立编译器的互证或全语言形式化证明。

[构建记录](build.json)给出新版重建自身及恢复两代旧种子的结果。[定向回归](controls.json)核对实际对象、宿主规范 Core 和文本字节，包含 256 种行尾与 256 种去掉末尾换行的 TAB 组合、双引号与转义、非法输入、v2 注释、JSON 和真实读缓冲区二进制上限。[全量回放](replay.json)保留 502 个历史 CRLF 输入与结果，要求整批回执与前一阶段相同。另给 441 份 v1 文本注入空白行及引号前的 TAB、混用 LF 与 CRLF 并去掉末尾换行，规范化后须逐字节恢复原文。除走专用 v6 入口的 4 份外，其余 437 份核对前版拒绝、新版产物长度及 SHA-256。两次重放共核对 939 份产物，另核对 5 份复合 Core。437 份变体共 73,051,155 字节。未执行样本程序，也未改写已安装的 MCP。

新版 hia-self-whitespace 长 3,989,504 字节，SHA-256 为 e4ff3f3972a052a4e970d83ae7d7e51a434264fa495b41531f80c828bcc5b1c9。完成以上检查后，可用原生程序再次核对。

~~~sh
new="$W/out/hia-self-whitespace"
"$new" < "$W/out/rebuild.bundle" | cmp - "$new"
"$new" < "$PREVIOUS/rebuild.bundle" | cmp - "$PREVIOUS/hia-self-crlf"
"$new" < "$COLD/rebuild.bundle" | cmp - "$COLD/hia-self"
~~~
