# 在 Mac 上核对两个 HIA 工具的全部组件

沿用[原文与 Core 往返入口](../hia_darwin_core_roundtrip/README.md)。原入口能从原文自举，但生成的 Core 有容量限制。两个工具的 11 + 17 个模块中，2 + 8 个在转成 Core 后超过 1 MiB。新实验保留原文和普通对象请求限制，提供两种通用模式，另附可选的独立 FP64 研究工具包。

| 命令 | HIA 模块编译流程 | 用途 |
| --- | --- | --- |
| hia-room | 直接编译各段原文 | 常规构建，另可显式请求较大的 Core |
| hia-cycle | 每一段先转 Core，再转回规范原文，逐字节核对，用渲染出的缓冲区发码 | 自举回归审计 |

两者都支持 to-core、to-text 和 core-v1 TARGET。标准输入包含前缀和单个换行。to-core 仍接收不超过 1 MiB 的请求，允许返回至多 2 MiB 的 JSON。to-text 与 core-v1 的输入上限含前缀为 2 MiB。规范文本和单目标输出仍至多 1 MiB。[分流器的 HIA 变更](driver.patch)只改该字段的长度界限。既有的整体自举输入上限为 4 MiB 和 8 MiB。

## 实测

[28 个组件明细](checks.json)按宿主模块 0–10、六目标模块 11–27 排列。共 10 个曾超过容量，最大的 JSON 为 1,299,755 字节。每个原文均精确恢复。每个模块的五个 ARM64 目标都做了三次字节对照，分别是前一代从原文发码、本版从原文发码、本版从规范 Core 发码。140 组三路结果全部相同。两个完整工具都从恢复的模块重新生成。这里的五个目标是 ARM64 Linux、Android、macOS、iOS 设备和 Windows。被构建的六目标命令另有自己的受限目标与子集清单。

在 Apple Silicon 上，两套工具均从四个纯文本文件冷启动并自举四代。[核对模式入口](cycle-entry.patch)在同一个进程内调用宿主自己的前端、第十段中的渲染器和第八段中的原文发码器。先核对返回长度，再逐个字节比较，不同就拒绝。下游收到的是新生成的文本地址。这个模式刻意要求多模块自举输入使用规范 v1 文本，单独的 to-core 仍可接受已有 v2 语法。原文不规范时没有切换路径。

[变体对照](loop.json)记录四个被拒绝的非规范输入。三份首模块变体在单独解析时得到相同的 Core，但放入整套自举流后均被拒绝。另有六目标输入中的非规范变体。将第一个模块的一处立即数从 2 改为 3 后，未签名主程序只有一个字节不同，与独立种子生成的改写模块插入对应位置后的预期逐字节相同。变体没有签名或运行。

[时间记录](timing.json)使用同一 17 模块输入，在共享的 Mac 上交错执行四轮，每次都要求完整输出的摘要一致。包含进程启动和标准 I/O，直接模式中位数约 1.39 秒，核对模式约 23.69 秒，为 17.07 倍。另有并行语料核验任务，未隔离 CPU、缓存或温度。四个样本只说明该次完整构建的开销，不能用来推算生成程序的运行速度。每个模块清零两段缓冲，共写 99 MiB。两个工具的虚拟工作区均预留 206 MiB，未测峰值常驻内存。

## 复验

在 Hepta 根目录用独立的私有目录准备源码。Mac 需要系统 Python 3.9 以上版本和 codesign。准备过程只读相邻实验的文本。初始阶段使用 Python 标准库种子与固定 HIA 布局器，后续自举由已核对的本机工具直接生成 Mach-O。系统临时签名和严格核验仍是独立步骤。没有改动系统配置或安装组件。

~~~bash
set -euo pipefail
umask 077
H=$(pwd -P)
E="$H/experiments"
D="$E/hia_darwin_wide_core"
P="$E/hia_darwin_core_roundtrip"
B="$E/hia_arm64_cold_start"
W=$(mktemp -d)
python3 -ISB "$E/hia_darwin_cross_source/sources.py" "$H" "$W/source"
python3 -ISB "$P/prepare.py" "$B" "$W/source" \
  "$H/examples/hia_bootstrap/assembly_renderer.hepta" "$W/base"
python3 -ISB "$D/prepare.py" "$W/base" "$B" "$W/wide"
python3 -ISB "$D/cycle.py" "$W/wide" "$B" "$W/cycle"
(cd "$W/wide" && shasum -a 256 -c "$D/offline.sha256")
(cd "$W/cycle" && shasum -a 256 -c "$D/cycle.sha256")
~~~

每个离线目录可独立在 Mac 冷启动。下列全量复验额外用到上一步生成的对照包、已登记源码和当前实验脚本。

~~~bash
/usr/bin/python3 -ISB "$W/base/cold.py" "$W/hia-round" | cmp - "$P/boot.json"
/usr/bin/python3 -ISB "$W/wide/cold.py" "$W/hia-room" | cmp - "$D/boot.json"
/usr/bin/python3 -ISB "$W/cycle/cold.py" "$W/hia-cycle" | cmp - "$D/cycle-boot.json"
/usr/bin/python3 -ISB "$D/check.py" "$W/hia-room" "$W/hia-round" \
  "$W/wide" "$W/source/offline/cross.stream" | cmp - "$D/checks.json"
/usr/bin/python3 -ISB "$D/loop.py" "$W/hia-cycle" "$W/cycle" "$W/hia-room" \
  "$W/source/cross.bundle" "$W/measured.json" | cmp - "$D/loop.json"
~~~

Linux 独立验证使用 Python 3.12、Clang 21 和 Lean 4.19.0。常规构建无需这些复验依赖。在 Linux 上同样从本节第一组命令准备目录。

~~~bash
python3.12 -ISB "$D/verify.py" "$H" "$W/source" "$W/base" "$W/wide" |
  cmp - "$D/verification.json"
python3.12 -ISB "$D/verify.py" "$H" "$W/source" "$W/base" "$W/cycle" |
  cmp - "$D/cycle-verification.json"
(cd "$E/hia_arm64_platform_boot" && lean -o "$W/Calls.olean" Calls.lean)
(cd "$P" && LEAN_PATH="$W" lean -o "$W/Round.olean" Round.lean)
LEAN_PATH="$W" lean "$D/Wide.lean"
LEAN_PATH="$W" lean "$D/Cycle.lean"
~~~

[独立参考](verify.py)重新生成 HIA 写出器，使用 Clang 核对手写入口，核对整个未签名映像并从中提取两组调用表。[Wide.lean](Wide.lean)核验工作区间、JSON 预算、不越界读取的算术条件和 29 个调用位置。[Cycle.lean](Cycle.lean)给出按模块比较的列表模型，证明成功时输出列表等于原输入，并核对清零区间与 32 个调用位置。模型没有证明解析器、运行时、所有指令、所有调用者或操作系统的完整正确性。本实验不运行用户应用或目标对象，也没有提供签名发布或移动端运行证据。

## 可选的 FP64 研究命令

[既有 ARM64 研究扩展](../hia_arm64_fp_words/README.md)有自己的版本名 hepta.hia.program.fp64_words_research.v1。直接入口可编译，但普通前端拒绝该标识。hia-word 单独启用这个扩展。[生成规则](generate.py)在原生 HIA 前端与渲染器各加入一项确定的字面量匹配。输出保留原有 schema、函数、操作名和参数。文本必须使用 v1 头，单个研究程序至多 65,536 字节。语法阶段的借用注解规则沿用既有 v9 语法约束，实际发码仍依赖既有研究后端、操作子集与其私有模式。这里没有改变普通发布入口或扩大普通 JSON verifier 的认可范围。

[Mac 回读](word-result.json)覆盖已登记的 18,938 字节文本，产生 45,476 字节的 Core，并逐字节恢复原文。五个目标的对象与上一代原文结果相同。八个超长或错误标识控制以及五个改成普通 v9 的目标请求均拒绝。未执行研究对象。[Word.lean](Word.lean)核对前端的两个 20 字节片段和渲染器的五个小端 64 位常量等价，并核对更新布局的 32 条调用。此证明没有形式化浮点运算或运行时行为。

在上面的工作区继续。DATA 按[五目标回放](../hia_arm64_darwin_targets/README.md)准备，包含对应的 runtime.xz。

~~~bash
python3 -ISB "$D/word.py" "$W/cycle" "$B" "$W/word"
(cd "$W/word" && shasum -a 256 -c "$D/word.sha256")
/usr/bin/python3 -ISB "$W/word/cold.py" "$W/hia-word" | cmp - "$D/word-boot.json"
/usr/bin/python3 -ISB "$D/word_check.py" "$W/hia-word" "$W/hia-cycle" \
  "$W/word" "$E/hia_darwin_targets_cold" "$DATA" | cmp - "$D/word-result.json"
"$W/hia-word" <"$W/source/cross.bundle" >"$W/research-cross.unsigned"
(cd "$W" && shasum -a 256 -c <<'DIGEST'
0b38dc1964a26861a437e8f0cc9992bf8285ce41d9722ef0c356217abb05c177  research-cross.unsigned
DIGEST
)
~~~

在 Linux 准备步骤中同样执行 word.py，然后可从两份 HIA 编写规则和词法常量独立核对新工具。

~~~bash
python3.12 -ISB "$D/verify.py" "$H" "$W/source" "$W/cycle" "$W/word" |
  cmp - "$D/word-verification.json"
LEAN_PATH="$W" lean "$D/Word.lean"
~~~
