# Runtime 原文在 Linux AArch64 的对象比较

固定[基础清单](../hia_runtime_corpus/sources.jsonl)的 791 路和[补充清单](extra.json)的 5 路。上一代汇编器直接处理其中 751 路。更新九个模块中的三个后，新命令接收完全相同的原文，共输出 **786 份 AArch64 ET_REL**。先前成功的 751 份与旧版逐字节相同。共产生 133,378,232 字节，涉及 27,764 个函数。按内容去重为 631 份成功输入，623 份不同对象。未运行任何 Runtime 对象。

| 对照方式 | 数量 | 原因 |
| --- | ---: | --- |
| 已有三缓冲区程序 | 729 | 对照检查过的 Core、独立指令模型和对象构造器 |
| 已有其他程序 | 22 | 带类型模型生成 A64 助记符，用 Clang 核对指令和对象 |
| 大编号 | 24 | 原编号超出直接槽范围。对同一函数内的值与块按首次出现建立稠密编号 |
| 形参 | 8 | 形参编号不从 0 连续排列 |
| 非首入口 | 2 | 声明的入口块移到函数首位，保持块内顺序与跳转绑定 |
| 非 f0 首函数 | 1 | 取消首个数字函数必须名为 f0 的限制，保留数字函数表和重复检查 |

[路由器](route.hepta.inc)在独立工作区内对三缓冲区 v1 源码进行局部重编号。数字标识符上限 16,777,215，同一函数最多 3520 个值和 512 个块。字符串内容不作替换。按函数分开的映射表采用线性探测。只在检测到上述局部编号或入口差异时使用变换后的字节，否则交回原解析器。外部命令、参数和函数名不变。使用启动器实际提供的缓冲区地址，保留原始输入。[独立对照](model.py)先从未变换原文解析出 Core，再按定义重新绑定局部名和控制流，检查往返后与目标 Core 完全相等。逐个成功样本比较全部指令及对象结构，不用编译器输出替代预期。

## 复验

H 指向可信 Hepta 检出。R 为 [Runtime 基线](https://github.com/TrillionniumFoundation/hepta-runtime/tree/27536d056f1e61517b6e3a02358461c034c149f6)，X 为包含新增 5 份原文的后续检出。只读取清单内的文件，逐个锁定 SHA-256。如有同一路径且内容一致，可共用检出。C 指向[区域工具](../hia_arm64_regions)的构建目录。OLD 指向[九模块自举](../hia_arm64_inprocess_boot)的构建目录，含 g3 和 stream。使用 Linux、Bash、GNU 工具、QEMU AArch64 用户态、Python 3.14 和 Clang 21。运行时使用独占且允许执行的私有临时目录。

~~~bash
set -euo pipefail
umask 077
E="$H/experiments"
D="$E/hia_arm64_runtime_objects"
W=$(mktemp -d)
B="$W/bin"
bash "$D/build.sh" "$OLD" "$B"
qemu-aarch64 "$B/g3" <"$X/experiments/hia_effect_block/0.hepta" >"$W/block.o"
readelf -h "$W/block.o"
mkdir "$W/region"
cp "$C"/{new.hepta,g3} "$E"/hia_arm64_regions/{oracle.py,extend.py,anchor.S,result.jsonl} "$W/region/"
TMPDIR="$W" python3 -IB "$D/verify.py" "$H" "$R" "$X" "$E/hia_runtime_corpus/sources.jsonl" \
  "$W/region" "$E/hia_arm64_core_json" "$E/hia_arm64_inprocess_boot" \
  "$E/hia_arm64_source_single" "$E/hia_arm64_typed_text" "$OLD" "$W/objects.jsonl" \
  | cmp - "$D/results.json"
sha256sum "$W/objects.jsonl"
~~~

脚本用既有命令从源码流产生一个仅供过渡的 g0，后者的入口指令仍来自上一代，只接收固定自举源码。g1、g2、g3 的完整映像相同，SHA-256 为 `a205463c1726175bf79a9d542f647391330e995c80959ce4d881bbbfdb5734ed`。重建前核对原始输入和旧版，执行每个后继前核对全部文件。[复验](verify.py)独立计算过渡和最终映像，重新运行新旧两版编译器，最后一个逐路径账本参数可省略。每个样本限 12 秒墙钟、20 秒 CPU、2 GiB 地址空间、8 MiB 栈，不生成 core dump，最多三个并行验收进程。

## 未覆盖

[回执](results.json)保留十个原始拒绝。两个 `resource-wrapper.hepta` 是不含全部被调函数的前缀，分别逐字节匹配完整源文件的开头。其余八个完整输入涉及两个宽标量导出、一个较大的局部栈和块参数、一个研究版浮点协议及四个需要分配的三缓冲区程序。后续工具若覆盖它们，单独记录结果。这份清单只度量静态编译和字节对照，不证明任意程序语义、执行安全、真实设备支持或性能。
