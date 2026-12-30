# 在 Apple Silicon 上用 HIA 调度自举和跨目标发码

[本地工具包使用方法](USAGE.md)。本实验将原来由 [driver.c](../hia_darwin_arm64_host/driver.c) 和 [cross.c](../hia_darwin_arm64_host/cross.c) 负责的组件选择、长度检查、内存区域分配、分段循环和结果拼接迁移至两个实际参与链接和自举的 HIA 入口。原有三个宿主组件和十六个跨目标组件均直接复用。

[stdio.c](stdio.c) 为两条命令共用的 C 适配器。它检查参数个数，提供三个互不重叠的静态缓冲区，读取一次标准输入，调用一次 `hia_entry`，检查输出长度并写出。额外参数返回 64，拒绝请求返回 2，标准流错误返回 4。此版本仍使用 Darwin 标准库、Apple Clang 和系统链接器。保留系统默认的最低版本、SDK、UUID 和本地签名流程，未使用分发凭据。此实验没有移除系统工具链依赖。

## 入口和契约

| 组件 | 实际工作 |
| --- | --- |
| [host.hepta.inc](host.hepta.inc) | 区分单份原文、原有源码包和新入口请求，调用编译器、提取正文、检查剩余空间、组合 Darwin 对象与 Linux ELF |
| [cross.hepta.inc](cross.hepta.inc) | 校验请求路由的结果，根据模式选择前端、插入目标标签或直连指定发码器，检查结果长度 |
| [seed.hepta.inc](seed.hepta.inc) | 首次在 Linux 上运行的 HIA 绑定工具，生成两个入口对象，使用与新宿主相同的绑定逻辑 |
| [author_entries.py](author_entries.py) | 从可读的创作规则重生成上述三份完整的 HIA v1 源码。只用于源码维护与复查 |

两种入口各接受三个缓冲区。标准适配器提供 8 MiB 加一字节的输入容量、14 MiB 结果区和 6 MiB 工作区。HIA 的宿主入口最多接收 8 MiB，跨目标入口只接受小于 1 MiB 的请求。跨目标工具与原实现的有效输入上限相同，共用适配器在检查超长输入前可能读取更多字节。每个进程处理一份请求。

- 宿主按原 ABI 为每个组件提供 1 MiB 的写出窗口。工作区的前四个 MiB 依次用于临时区、源段描述与长度表、独立 ELF、Mach-O 元数据。最多 16 个正文，各不超过 786432 字节。正文写到最终结果的实际位置。Darwin 头为 320 字节，Linux 入口和头部区为 8192 字节。
- 跨目标入口使用前三个 MiB 作为临时区，路由结果从 3 MiB 开始，带标签的 Core 从 4 MiB 开始，预留八字节目标标签。只有需要前端的模式经过这一步。新入口保留既有 `hia-cross` 协议和目标子集。
- 新请求为八字节 `HIARUN01` 加宿主入口原文，或 `HIARUN02` 加跨目标入口原文。每个请求在进程内编译该原文并生成一个单独入口的 Mach-O 对象。原来的 `HIAMAC01` 和 `HIAMAC02` 仍生成两个组件对象。四个请求配合系统链接即可重建两条可执行命令。[rebuild.sh](rebuild.sh) 只使用这些公开输入、固定摘要及本地 SDK。还有两个已有命令可用于重建 Linux 工具，见 [区域操作扩展与双工具](../hia_arm64_regions_rebuild)。

## 绑定和验证边界

现有 ARM64 工具编译器以私有参数表进行内部调用。各入口源码的末尾有 5 个或 16 个预留的固定签名函数。它们是绑定槽，直接运行未绑定的 ELF 不能实现组件调用。绑定程序逐一比对每个 136 字节槽的全部指令，包括各自的顺序标记。匹配后在新生成的对象里把这些槽替换成明确的 ARM64 调用适配指令，并写入标准 `ARM64_RELOC_BRANCH26` 记录。系统链接器解析组件符号。没有运行时修改已链接代码或动态载入新生成对象。

适配指令从参数表读取多个缓冲区的地址和长度，分别验证起点与剩余长度，然后构造组件所需的三对参数。它们保存私有递归预算 X16 和返回地址，不用 Apple 保留的 X18。指令编码规则由人工编写，HIA 负责写入目标对象。这属于特定编译器 ABI 的固定绑定约定，不是任意外部函数接口。

- [Linux 引导记录](bootstrap.json) 对每个控制程序先用受检 Core 路径重算完整 ELF，再与原生 HIA 生成物比较。[独立对象检查](check_entries.py) 另用 Clang 对可读适配汇编编码，并独立重算 Mach-O 头、符号和全部重定位以进行整对象比较。八次错误格式或错误标记的引导请求均拒绝。独立 Linux 引导命令拒绝时返回 75。
- [Mac 记录](apple.json) 来自 macOS 26.6.2 arm64、Apple Clang 21.0.0、SDK 27.3。每代检查完整的两个入口正文和全部 19 个组件正文，回读 `main` 到 HIA 入口的直接调用以及 21 处组件调用的实际地址。连续三代重建四个对象，最终可执行文件在本次环境各自逐字节相同。另有 21 个入口负对照。
- 全部 604 份固定原文都在 Apple Silicon 上复验。419 份原有程序和 38 份新增程序通过，113 份如期拒绝。另有 18 份自举模块和 16 份目标模块保持输出。按来源分组的记录可能有重复。此次只比较这些原文生成的 Linux ELF 及正文，未执行它们。
- 跨目标工具复验 738 次请求，其中 715 次成功、23 次拒绝，含 651 个目标对象。三份固定算术对象共在 Mac 实机调用 12288 次。[兼容记录](memory.json) 还重建了先前 419 版本的两种宿主产物，核对了 97 个内存样本生成的 Linux 镜像，并在本机实际执行其中 70 个正常样本。27 个越界样本仅在 Mac 核对发码。旧组件仍含针对 Linux 的异常路径，未验证任意异常在 macOS 上具有相同结果。
- [工作区模型](ranges.py) 用 Z3 4.15.4 检查无符号剩余长度与 65 位求和的关系、三缓冲区调用区间、长度表、输出游标、元数据和入口表尺寸。[查询记录](ranges.json) 中 18 个预期成立的命题未发现反例，去掉进位保护、缩小输出或工作区的三个对照分别找到反例。该模型假设入口使用给出的计算、三个根缓冲区互不重叠、受信组件遵守其 ABI。没有从任意二进制推导全部前提。

入口只用于受信工具原文。槽标记可以核对编译约定，不能认证原文来源。运行前仍应独立核验固定源码和输出摘要。没有证明整个编译器正确性或任意应用的安全性。

## Linux 首次准备

固定树为 Hepta `91abfa71d5a5046958fc09f796f351652b27d77e`。先按 [区域操作双工具实验](../hia_arm64_regions_rebuild/README.md) 在 Linux 生成 `W/built`、`W/seed`、`W/cases`、`W/requests.bin`。沿用其绝对路径变量 `H`、`E`、`A`、`B`、`D`、`R`、`T` 和 `X`。其中 `T` 指向 `hia_arm64_regions_rebuild`，`D` 指向 `hia_darwin_arm64_host`，`X` 是原有 34 个工具模块的 `source` 目录。没有旧 Mac 可执行文件依赖。首次准备由 Python 编排独立参考和 HIA 引导步骤，Linux ARM64 代码在 x86-64 上通过 QEMU 用户模式运行。

~~~bash
set -euo pipefail
umask 077
N=$E/hia_darwin_core
for role in host cross seed; do
    python3.12 -IBS "$N/author_entries.py" "$H" "$role" | cmp - "$N/$role.hepta.inc"
done
python3.12 -IBS "$N/bootstrap.py" start "$H" "$A" "$B" "$D" "$T" "$W/seed" "$W/built" "$W/core" | cmp - "$N/bootstrap.json"
python3.12 -IBS "$N/bootstrap.py" corpus "$H" "$X" "$R/result.jsonl" "$W/bulk.xz"
"$ZPY" -IB "$N/ranges.py" | cmp - "$N/ranges.json"
~~~

`ZPY` 是安装了 z3-solver 的 Python。第三条命令压缩 604 份固定原文，解压前后都使用独立的临时路径。测试脚本只将内容作为编译输入。

## Apple Silicon 复验

带到 Mac 的文件为 `core` 下的四个对象、`mac.self` 和 `linux.self`，原 `seed` 下的两份 `.cross` 与两份 `.self`，以及 `requests.bin`、`bulk.xz`、`cases/probes.bin`。保留相对路径。重新设置 `W`、`N`、`D`、`T`、`R` 的绝对路径，`R` 需要两个 JSONL 账本。下面的程序使用原有测试助手的请求比较与算术调用部分。构建不编译旧的两个 C 入口。

~~~bash
set -euo pipefail
umask 077
python3 -IBS "$N/apple_replay.py" "$D" "$W/core" "$W/seed" "$W/requests.bin" "$R/result.jsonl" "$W/bulk.xz" "$W/linked" > "$W/local.json"
python3 -IBS "$N/compatibility.py" "$D" "$T" "$W/seed" "$R" "$W/cases" "$W/linked/3/hia" "$W/memory" | cmp - "$N/memory.json"
bash "$N/rebuild.sh" "$W/linked/3/hia" "$W/core/mac.self" "$W/seed/mac.cross" "$W/again"
python3 -IBS "$N/local_kit.py" "$D" "$T" "$W/core" "$W/seed" "$W/linked" "$W/local.json" "$W/packed"
~~~

本次 [本地离线包](kit.json) 为 32 个文件，570120 字节。在另一个目录解包后，已通过源码分帧、示例发码、四个对象及两个可执行文件的重建核对。不同系统工具链的可执行元数据和归档摘要可能变化，四份由 HIA 直接生成的对象应按固定身份复验。
