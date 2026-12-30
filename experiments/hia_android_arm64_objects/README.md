# Android ARM64 的 570 份 HIA 对象

[复验结果](result.json)覆盖清单中的 570 份 tree 原件。Apple Silicon 上的两套原生 HIA 发码器直接生成 ARM64 ELF 可重定位对象。每件使用现有 Android NDK r28b、Clang 19、API 24 单独链接为 arm64-v8a 共享库，核对链接后字节、符号与加载段。两轮复验的逐件记录一致。没有加载或执行这些语料对象及共享库。

| 原件 | 数量 | HIA 入口 | 函数 | 公开导出 |
| --- | ---: | --- | ---: | ---: |
| 私有三缓冲区 v1 | 457 | hia-three 直接处理原文 | 13907 | 0 |
| 其他汇编 v1/v2 | 57 | frontend 生成 Core，再调用 hia-typed | | |
| 基础 JSON | 51 | hia-typed 处理 Core | | |
| 复合 JSON | 5 | enum 或 lower 展开，再调用 hia-typed | | |
| 后三项合计 | 113 | 带类型路径 | 302 | 79 |

目标在构建时固定为 Android ARM64。两套入口均从标准输入读一份受信输入，向标准输出写一份对象。按清单确定入口，不在拒绝后切换。Python 组织测试和比对，既有 C 适配器负责 Mac 上的标准流与储存区。应用指令和对象封装由 HIA 完成。NDK 参与目标链接、反汇编和独立数值测试程序的构建。

## ABI 与读回

- [私有入口](three.hepta.inc)在同一进程调用带 BRK 守卫的 HIA 发码器和 ELF 符号写入器。构建复用[已有组件绑定](../hia_darwin_core)和[单命令私有符号生成器](../hia_arm64_source_single/object_writer.py)。内部工作区传递代码。首函数传递三组指针与长度，占 x0 至 x5。按原函数名、声明顺序及发码器特有序言建立局部符号。仅适合已核对的三缓冲区 v1 工具。上限 1 MiB 输入和 192 个函数，输出区按每个请求独占新进程初始化。内部调用约定依赖 x16 预算和直接调用，不能直接当成公开 C 函数。
- [带类型路径补丁](typed.patch)从 [typed_text](../hia_arm64_typed_text/emit.hepta.inc) 生成 Android 的 HIA 原文。保留 ELF 格式，加入 x29 和 x30 栈帧记录。核对 3 个非首块入口、标量形参归一化和 65 个分配包装入口。C 公开接口最多使用 8 个整数参数寄存器并返回一个标量。135 个含借用形参的函数全部是模块内部函数。
- [指令核查](pipeline.py)从两个既有实验的逐件记录绑定源摘要与正文摘要。全部 570 份代码段与 [457 份](../hia_darwin_three_objects)和 [113 份](../hia_darwin_typed_objects)的 Apple ARM64 正文相同，容器和目标元数据各自生成。按原有 ELF 模型独立重建完整对象并比较。NDK llvm-objdump 解码两条路径共 18623285 条指令，核对 x29 栈帧、16 字节栈对齐、内部分支和调用，检查未用 Android 保留寄存器 x18 及 x19 至 x28。
- 逐件比较三缓冲区的历史 Linux ELF 和新正文。315626 处 Linux 退出守卫由条件跳转后的三条 BRK #86 代替，其他正文逐字节保持。带类型路径保留 BRK 1 至 5。应用正文没有系统调用。BRK 仍可异常终止进程，未提供信号恢复和写回回滚。未执行异常输入。
- [链接回读](android_elf.py)检查 NDK 动态库中对应的完整正文、局部和全局符号、动态符号可见性、API 24 与 NDK 标记、bionic 依赖、非执行栈、RELRO 和立即绑定。每个共享库有 3 个 PT_LOAD，全部 p_align 为 16384，偏移与虚拟地址同余。使用 NDK 的 --no-gc-sections 明确保留整个私有 .text 进行核查。对象总计 75144824 字节，动态库总计 77626080 字节。按件临时链接、读回后删除。可链接性不会把 457 份私有工具变成可直接调用的应用 API。
- 16 KiB 证据只覆盖 ELF 加载布局。未验证 APK ZIP 对齐、16 KiB 设备内核、设备栈容量、深递归、框架或移动端装载行为。私有函数一次性调整栈指针 32 至 56 KiB，另保存 16 字节帧记录。共享基础算法和对照模型的错误可能同时存在。

## 额外数值测试

[构建脚本](numeric.py)仅采用[已审阅的两个纯算术模块](../hia_darwin_typed_objects/proofs.py)，用 Apple Clang 独立汇编助记符核对 HIA 对象，再将 NDK 的 C 调用者、静态 bionic 和两份对象链接为单独的测试程序。读回全部函数，去除调试信息后再次读回。静态程序的 API 为 24，4 个 PT_LOAD 均为 16 KiB 对齐。

[独立执行结果](qemu.json)来自 Linux x86-64 的 QEMU AArch64 用户态。只允许运行 SHA256 和长度完全相符的固定程序。21 个纯数学函数共核对 67710 个正常结果，覆盖全部 u8 加法组合、布尔值、非首入口、内部调用、第八个整数寄存器及带符号数学边界，跳过 421 个预期异常输入。bionic 由 NDK 静态链接，系统调用经 QEMU 转换到 Linux 宿主内核。未在 Android 系统、手机或 Android 模拟器中运行。

## 复验

先完成[三缓冲区对象](../hia_darwin_three_objects/README.md)及其前置复验。H 为可信 Hepta 检出。Linux 的 T 已含 new.hepta、g3、oracle.py、extend.py、anchor.S 和 result.jsonl。使用已有 Python 3.12、Clang 21 与 QEMU AArch64 用户态。

~~~bash
set -euo pipefail
umask 077
E=$H/experiments
D=$E/hia_android_arm64_objects
python3.12 -IB "$D/reference.py" "$H" "$E/hia_arm64_expanded_host" "$T" \
  "$E/hia_arm64_core_json" "$E/hia_darwin_core" "$E/hia_arm64_source_single" \
  "$E/hia_arm64_owned" "$E/hia_arm64_typed_text"
~~~

Mac 使用已核验的 W/reference、W/rebuilt、W/mach、W/three、K 和 BULK。所有路径为绝对路径，W/android 为新目录。NDK 指向已安装 NDK 的根目录，以 source.properties 中的 r28b 和 28.1.13356709 为准。本次环境为 macOS 26.6.2、Apple Clang 21.0.0、Android Clang 19.0.0。工具版本不同可能导致参考摘要不同。

~~~bash
set -euo pipefail
umask 077
E=$H/experiments
D=$E/hia_android_arm64_objects
/usr/bin/python3 -IBS "$D/verify_android.py" "$NDK" "$K" "$E/hia_darwin_core" \
  "$E/hia_darwin_arm64_host" "$E/hia_darwin_two_buffers" "$E/hia_darwin_complete_objects" \
  "$W/rebuilt" "$E/hia_arm64_typed_text" "$E/hia_darwin_typed_objects" "$W/mach" \
  "$E/hia_darwin_three_objects" "$W/three" "$E/hia_arm64_regions/result.jsonl" "$BULK" \
  "$W/reference" "$W/android" | cmp - "$D/result.json"
shasum -a 256 "$W/android/comparison.jsonl" "$W/android/witness/math"
~~~

逐件 comparison.jsonl 保存相对路径、原文、正文、对象和库的摘要及大小。汇总的 totals 按 457 份原清单顺序接 113 份原清单顺序，拼接相应 SHA256 小写十六进制文本再取 SHA256。要复验额外数值结果，在 Linux 侧将 MATH 指向上述固定 math 文件的离线副本。Linux 运行记录包含 QEMU 版本。

~~~bash
D=$H/experiments/hia_android_arm64_objects
TMPDIR="$W" python3.12 -IBS "$D/run.py" "$MATH" | cmp - "$D/qemu.json"
~~~
