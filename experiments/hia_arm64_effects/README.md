# 从原始 Core JSON 发出 Linux AArch64 可重定位对象

[独立 HIA 后端](emit.hepta.inc)接收一份基础 Core JSON，直接生成含 AArch64 指令、符号表和节表的 ET_REL 文件。复合程序须先由[已有 HIA 过滤器](../hia_arm64_core_json)展开到基础 Core。构建和发码都在 Linux x86-64 上的 QEMU AArch64 用户态进行。验收没有调用任何样本的本机代码。

## 结果

[固定清单](../hia_arm64_deferred/matrix.jsonl)中，上一轮只对 13 份无效果程序提供跨六目标的 u32 接口。这轮保留原类型、函数名和导出范围，针对 Linux AArch64 单目标另做核对。[逐项记录](results.json)包含所有 56 个路径的真实接口、效果、原文摘要、发码状态和每个成功对象的对照结果。

| 程序范围 | 输入 | 基础 JSON 原文直通 | 先经 HIA 复合降级 | 仍拒绝 |
| --- | ---: | ---: | ---: | ---: |
| 无效果标量 | 13 | 13 | 0 | 0 |
| 仅声明 trap 的标量 | 3 | 3 | 0 | 0 |
| 调用方提供的字节区 | 2 | 2 | 0 | 0 |
| 声明 alloc 的程序 | 38 | 30 | 4 | 4 |
| 总计 | 56 | 48 | 4 | 4 |

从待处理的 43 份有声明效果程序计算，35 份基础原文直通，4 份经 HIA 降级，总计 39 份。测试同时把这 43 份的规范汇编文本送入原 g3 和 hia-cross 的 flow、buffer、mutable、rollback 各通道。每个通道都拒绝 43 份。这些通道有各自的参数和语法要求。

## 构建与使用

Linux x86-64 上使用 Bash、GNU 工具和 qemu-aarch64。H 指向可信 Hepta 树，F 指向[区域版构建](../hia_arm64_regions)的 new.hepta 和 g3，S 为[双工具源码](../hia_dual_rebuild)的 src 目录。使用没有并发写入者且可执行的私有目录。已有通过核对的 builder 时可复用。命令退出非零时丢弃全部输出。下例只生成对象。

~~~bash
set -euo pipefail
umask 077
E="$H/experiments"
D="$E/hia_arm64_effects"
J="$E/hia_arm64_core_json"
W=$(mktemp -d)
B="$W/bin"
bash "$J/rebuild.sh" "$F" "$F/g3" "$S" "$B"
printf '%s  %s\n' b9e6c0f2571938dd5487e7bdd7b500fed6174978cc95b514b80dafeb38b522b5 "$B/builder" |
  sha256sum -c -
qemu-aarch64 "$B/builder" <"$D/emit.hepta.inc" >"$W/emit"
printf '%s  %s\n' db64c2b85d5954a4b39b113c6212f2161fb494c928766dceac2c152279b7c77f "$W/emit" |
  sha256sum -c -
chmod 500 "$W/emit"
qemu-aarch64 "$W/emit" <"$H/examples/hia_program/counter.hepta" >"$W/counter.o"
qemu-aarch64 "$B/lower" <"$H/examples/hia_program/cooperative_task.hepta" >"$W/primitive"
qemu-aarch64 "$W/emit" <"$W/primitive" >"$W/task.o"
readelf -h -s "$W/counter.o" "$W/task.o"
~~~

### 复验

另需 Python 3.12 或以上、Clang 21 和 AArch64 的 hia-cross 路径 A。复用上面的变量。脚本用 Python 生成 HIA 源码与已提交文本比对，用 HIA 的 builder 生成后端，再用独立 A64 布局和指令编码模型检查整个后端 ELF。验收过程保留前一版 JSON 管线的双准入和文本核对。新后端自身内含 HIA Core 准入器。基础文档直接进入该准入器，不先经 Python 转换。对旧版 Core 还要求原文和版本提升后的文档产生相同对象。五份复合原件直接交给后端都拒绝，显式展开后有四份规范基础 Core 通过。所有复合展开由 HIA 完成。

~~~bash
T="$W/region"
mkdir "$T"
cp "$F"/{new.hepta,g3} "$E"/hia_arm64_regions/{oracle.py,extend.py,anchor.S,result.jsonl} "$T/"
TMPDIR="$W" python3 -IB "$D/verify.py" "$H" "$J" "$E/hia_arm64_deferred/matrix.jsonl" \
  "$T" "$B" "$A" | cmp - "$D/results.json"
~~~

## ABI 与内存

- 原 exports 中的符号为全局函数，其他均为局部符号。无导出声明时保留局部符号。局部函数的测量从模型内指定偏移开始，不会增加对外导出。单返回标量使用 x0，u8、u32、bool 取相应低位，usize 与 u64 为 64 位。零参数保持零参数。内部调用使用 x0 至 x7，按声明次序传递和返回。缓冲区和借用在内部表示为地址、长度两个字，支持多个内部借用返回值。这是私有约定，没有声明所有内部签名均可与外部 C 互调。
- 每个函数调用保留一个 4096 字节的固定栈区，存放链接寄存器、SSA 值和块间并行传递暂存，再为每个分配点静态保留 4096 字节，最多三处。栈区每页都显式访问。禁止能跨过分配点的回边，单个活动帧内各分配点不复用。所有权转移和借用沿用准入器的合法性前提。owner.drop 和 loan.end 无机器指令，栈内存随栈帧释放。返回所有者的函数只允许转发调用方所有者或创建由零常量产生的空区。非空局部所有者不能随返回值离开栈帧。
- 单处申请至多 4096 字节，成功时清零。超限按显式分配策略处理，buffer.new 进入陷阱，buffer.try_new 返回空区和失败标记。该策略可以与更大的堆分配器产生不同结果。资源充足的前提包括实际可用栈、合法地址、缓冲独占和生命周期。借用只复制描述符，读写前检查无符号边界。整段复制先检查两端的长度和偏移，同一缓冲移动按相对位置选择方向。陷阱由 BRK #0 表示，未在机器码中保留详细诊断。旧写入不回滚。
- 输入上限 262144 字节和 17000 个 JSON 节点。每函数至多 96 个块、187 个 SSA 定义，块参数至多 32 个。最多 4096 处内部重定位。仅支持[作者源码](emit.py)列出的操作、宽度和形状。没有递归深度计数器或栈大小自动证明。

## 尚未支持

- returned_loans_cross_target_v8、composite_v2、core_v7 需要带存储的链节点、推入和弹出、链头借用或跨函数所有权。当前仅支持空链的建立和销毁。
- legacy_core 包含带符号整数、检查右移、九个参数字和远超当前单帧布局的函数。

## 验收边界

[独立编码对照](effect_reference.py)根据已验证 Core 的函数、操作和控制流产生 AArch64 助记符，由 Clang 21 编码，再独立构造 ELF 布局。完整对象必须逐字节相等，含局部调用和分支位移。Clang 不参与 HIA 发码。另用[有界解释模型](effect_model.py)读取核对过的指令字，模拟寄存器、栈、返回地址、无符号条件、外部字节区和陷阱。模型没有本机代码入口，未加载或链接任何样本对象。

[固定向量](effect_vectors.py)覆盖 52 份文件中全部导出函数以及无导出声明时的本地入口。模型和原件 Core VM 对照 972 次，921 次正常返回、51 次陷阱，共覆盖 55 个入口。调用方缓冲区实际模拟写回 9 次。只计新增的 39 份有声明效果程序，为 714 次返回和 51 次陷阱。调用方缓冲区还检查完整内容和读写权限。包括零长度、末尾、越界、无符号最大值、两种重叠方向、调用与借用、条件、溢出、递归、任务模式和资源控制。申请 4097 字节时用 Core VM 的确定性首次分配失败注入匹配本后端的分配上限，共 21 个分配控制单独计入 allocation_controls。没有假定平台分配器在该大小自然失败。

指令模型上限 40 万步和 128 KiB 栈。Core VM 限 10 万步、128 KiB 托管堆和 32 层调用。最大实测模型栈为 24576 字节。编译器和各过滤器使用上一批受限进程，单独命令限 12 秒墙钟、20 秒 CPU、2 GiB 地址空间、8 MiB 栈，禁用 core dump。另含 8 个非法或超限输入和一份更名、常量不同的新算术原文。有限验证仍依赖 Core 规则、入口和编码模板、Clang、指令模型、操作系统及资源假设。没有建立全程序安全证明、执行性能或设备兼容结论。
