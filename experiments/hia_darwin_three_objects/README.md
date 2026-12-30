# HIA 私有三缓冲区工具的 macOS 和 iOS 对象

[实测](result.json)在 Apple Silicon 上把 457 份原文分别汇编为 macOS 13 和 iOS 16 的 ARM64 Mach-O，合计 914 份。所有对象逐件通过完整字节比较、Apple SDK 链接及链接后回读。没有加载或执行语料程序。iOS 证据为设备 SDK 交叉链接，未测试真机或模拟器。

加上[带类型的 113 份](../hia_darwin_typed_objects)，两个目标各覆盖[原始清单](../hia_arm64_regions/result.jsonl)的 570 份 tree 原件。两组入口和 ABI 仍有区别。这里核对数目、文件身份、对象、指令和链接，不由此推断每个函数能被 C 调用或任意新程序均能运行。

| 每目标 | 原件 | 函数 | 显式公开导出 | Mach-O 总字节 |
| --- | ---: | ---: | ---: | ---: |
| 私有三缓冲区 v1 | 457 | 13907 | 0 | 74661896 |
| 带类型文本和 JSON | 113 | 302 | 79 | 315168 |
| 合计 | 570 | 14209 | 79 | 74977064 |

## 实现和检查

- [HIA 入口源码](writer.hepta.inc)在 Apple Silicon 本机由[第三代工具](../hia_darwin_complete_objects)编译。命令 hia-three 读取八字节目标头和一份原文。同一进程内直接调用 HIA ARM64 发码器，以编译器内部镜像缓冲区传递机器码。HIA 从中读取正文，查找该发码器的函数序言，按原文声明顺序建立带下划线前缀的局部符号，写出 Mach-O。macos13 与 ios16.0 分别写 LC_BUILD_VERSION 平台 1 和 2、最低版本 13.0 和 16.0。没有识别失败后的重试。
- [生成器](generate.py)复用既有 HIA 组件绑定及[Linux 对象写入器](../hia_arm64_source_single/object_writer.py)的定位思路。工具只面向已核验的固定 v1 输入，信任 14 MiB 输出与 6 MiB 工作区在每次进程启动时清零。原文上限 1 MiB，函数最多 192 个，名称最多 64 字节。每次进程只接收一份请求。它不提供通用 Core 校验或资源认证。所有三缓冲区函数均为局部符号。
- [Linux 对照](reference.py)复算发码入口原文、Core 和机器码，并核对 [Linux 单命令](../hia_arm64_source_single/results.json)的三组结果。Mac 侧分别对照历史 Linux ELF 镜像摘要、第三代 Darwin 发码器实际正文和两种 Mach-O 对象。按源函数名与实际偏移独立重建 Linux 可重定位对象。按相对路径排序，依次拼接路径 UTF-8、零字节、32 字节原文摘要、32 字节对象摘要计算 SHA256。457、113、570 份的 Linux 对照均吻合。113 份取前一实验已核验的逐件清单，复验时检查清单摘要。
- [指令核查](inspect_three.py)严格限定 315626 处守卫变化。每处由条件分支跳过的 Linux 退出序列变为三条 BRK #86，指令宽度和分支位置不变。对完整的 74223972 字节正文按此规则逐字节比较。检查首函数三对指针和长度从 x0 至 x5 入栈，x16 调用预算初始化、x29 和 x30 帧记录、16 字节对齐、63881 处返回、247303 个内部直接调用和 634925 个函数内分支。两平台正文相同，使用 otool 解码其中一份，共 18555993 条指令。检查 x18、x19 至 x28 未使用，无间接跳转和系统调用。
- [Mac 复验](replay.py)逐件使用 llvm-nm 核对所有符号及偏移。分目标用 Apple Clang 和系统 SDK 链接临时动态库，核对平台版本、正文、全部局部符号。库在读回后删除。保持系统默认 UUID、签名及链接行为。C 只提供既有标准流和工作区接入，Python 组织测试和对照。另核对空请求、缺少原文、无效文本、未知目标四次拒绝，无对象输出。
- 每个函数保存 16 字节帧记录，另一次性调整 SP 32 至 56 KiB。这里统计 4096 字节的指令单位。未测试系统实际栈容量、栈探测、递归深度、异常恢复或设备运行。旧私有调用约定依赖 x16 和固定内部直连，禁止据此推断可任意插入外调或跨对象调用。完整字节对照仍依赖原发码算法和已核验工具，不能排除共同语义错误。

## 重建与复验

H 指向可信 Hepta 源码，E 指向其中的 experiments。Linux 侧按[带类型实验](../hia_darwin_typed_objects/README.md)准备区域参考目录 T，内含 new.hepta、g3、oracle.py、extend.py、anchor.S、result.jsonl。使用 Python 3.12、已有 Clang 21 和 QEMU AArch64 用户态。

~~~bash
set -euo pipefail
umask 077
E=$H/experiments
D=$E/hia_darwin_three_objects
python3.12 -IB "$D/reference.py" "$H" "$E/hia_arm64_expanded_host" "$T" \
  "$E/hia_arm64_core_json" "$E/hia_darwin_core" "$E/hia_arm64_source_single" |
  cmp - "$D/baseline.json"
~~~

Mac 侧沿用[三代重建](../hia_darwin_complete_objects/README.md)的 W/rebuilt、[上次复验](../hia_darwin_typed_objects/README.md)的 W/mach 和稀疏形参工具包 K。BULK 指向[原始 Darwin 宿主复验](../hia_darwin_core/README.md)生成的固定 bulk.xz。所有路径为绝对路径，W/three 是新目录。此次使用 macOS 26.6.2、Apple Clang 21.0.0、macOS SDK 27.3、iPhoneOS SDK 27.3。不同工具版本的链接身份可能不同。

~~~bash
set -euo pipefail
umask 077
E=$H/experiments
D=$E/hia_darwin_three_objects
/usr/bin/python3 -IBS "$D/replay.py" "$K" "$E/hia_darwin_core" "$E/hia_darwin_arm64_host" \
  "$E/hia_darwin_two_buffers" "$W/rebuilt" "$E/hia_arm64_typed_text" \
  "$E/hia_darwin_typed_objects" "$W/mach" "$E/hia_arm64_regions/result.jsonl" \
  "$BULK" "$W/three" | cmp - "$D/result.json"
shasum -a 256 "$W/three/comparison.jsonl" "$W/three/hia-three"
~~~

仅对可信清单中的三缓冲区原文使用，例如将 SRC 指向一份已核对摘要的原文。目标标签后面是一个 LF。仅在返回码为零时使用输出。

~~~bash
for tag in macos13 ios16.0; do
  { printf '%s\n' "$tag"; cat "$SRC"; } | "$W/three/hia-three" > "$W/three/$tag.o"
  xcrun llvm-nm -p "$W/three/$tag.o"
done
~~~
