# 用统一 HIA 发码器重建分配器、链接器和 61 份静态测试程序

固定输入是 Hepta [13127fd](https://github.com/TrillionniumFoundation/Hepta/tree/13127fddfeb53bae9c595f2df8f5b1cc92237fd9) 的 56 个 JSON 程序和 5 个 v2 汇编程序。只从 SHA-256 为 `e154b06b5d39d833f5160de7f08c1b6c94e40cbcfffb6bf0d9115260ae8aae77` 的 HIA 发码器启动。其余工具均从 HIA 源码产生。构建无需旧编译器、外部汇编器、外部链接器或已构建的 61 份对象。仍需信任起始可执行文件、构建环境和内核。

## 重建

在 Linux x86-64、4 KiB 页的可信私有目录中运行，确保没有并发写入者。ROOT 指向干净基准检出，EMIT 指向上述发码器，EXP 指向含本实验及相邻实验的源码目录。使用 Bash、GNU 文件工具、patch、sed、awk、prlimit。以下步骤不需要 Python，也不执行示例机器码。

```sh
set -eu
umask 077
D="$EXP/hia_allocator_selfhost"
ALLOC="$EXP/hia_x64_allocator"
W=$(mktemp -d)
bash "$EXP/hia_x64_cold_suite/materialize.sh" "$ROOT" "$W/src"
bash "$D/build.sh" "$ROOT" "$W/src" "$ALLOC" "$EMIT" "$W/build"
cmp "$W/build/products.sha256" "$D/products.sha256"
bash "$D/example.sh" "$ROOT" "$W/build" "$W/sample"
```

[build.sh](build.sh) 每代先用上一代发码器编译 `shared.hepta`，再用新产物生成其余工具。三个代次的九件产物逐字节相等。每代包含统一发码器、紧凑启动配置发码器、分配器发射程序、借用测试发射程序、链接器内核、打包器、可执行链接器和两份运行时支持对象。第三代额外构建 JSON 编译所需的验收、适配和渲染工具。[example.sh](example.sh) 从原始 `capability_lifecycle.hepta` 开始，检查基础 Core、生成 ELF 对象、生成调用者、解析分配符号并静态链接。输出 `lifecycle.elf` 为 4,096 字节，与[先前的分配器实验](../hia_x64_allocator)完全一致。

| 产物 | 与紧凑启动配置的比较 |
| --- | --- |
| `g3/size.o`、`g3/alloc.o` | 两份 Linux 分配支持对象均完全一致 |
| `g3/link.raw`、`g3/hia-link` | HIA 链接内核及完整链接器均完全一致 |
| `g3/hia-alloc`、`g3/packer` | 各自仅有两个启动字节变化。零基偏移 244 从 0x30 变为 0x50，387 从 0x10 变为 0x30。启动映射 3 MiB 扩到 5 MiB，暂存区 1 MiB 扩到 3 MiB。 |

紧凑配置来自新发码器编译的 `small.hepta`。复核以 [sources.sha256](sources.sha256) 和 [products.sha256](products.sha256) 为准。分配器的 SysV ABI、单次 16 MiB 上限、所有权和失效边界均沿用[原协议](../hia_x64_allocator)。紧凑配置与统一配置都用自己的打包器重建了同一份独立链接器。生成测试工具时只把 `native_filter_packer.hepta` 的首行模块名改成 `selfhost_exec`。

## 实际执行与复核

独立复验另需 CPython 3.12 和 libseccomp.so.2。使用前面的变量及构建目录。

```sh
python3 -IB "$D/author_probe.py" "$ROOT" "$ALLOC" | cmp - "$W/build/borrowed.hepta"
timeout 180 python3 -IB "$D/check.py" --root "$ROOT" --build "$W/build" \
  --allocator "$ALLOC" --nominal "$EXP/hia_composite_five" \
  --inventory "$EXP/hia_x64_additional/products.json" > "$W/replay.json"
cmp "$W/replay.json" "$D/report.json"
```

[检查器](check.py) 核对 [61 份独立对象记录](../hia_x64_additional/products.json) 的完整摘要，从仓库原始输入重新发码。5 份复合程序由当前发码器重建的 16 个[原生名义类型工具](../hia_composite_five)参与降级，每个镜像与先前绑定的 SHA-256 相同。构建清单绑定实际使用的新发码器。其余 JSON 直接进入基础 Core 路径。原版本与适配后版本都要通过 HIA 验收。宿主独立检查 Core 语义、程序集、ELF 符号和对象摘要。重建的 61 份对象与参照完全一致后，分别用原生链接器链接，逐个按 ELF 头、节布局、全部文本和调用重定位重建并核对最终机器码。整个批次共复算 1,617 处调用重定位，包含多次使用相同对象的不同入口。

[执行结果](report.json)覆盖 61 个对象的 93 个导出，其中 38 个对象需要分配和释放，另外 23 个无此依赖。测试可执行文件均无动态加载器或 libc 依赖。

- 90 个标量结果与原始 Core 解释器一致。空链头读取在解释器中因边界错误拒绝，实物按预期收到 SIGILL，信号本身无法独立确定陷阱原因。38 个需要分配的对象涉及的 69 个导出，其完整执行记录和静态 ELF 摘要均与旧记录相同。
- 2 个借用导出各用 8 字节活跃栈缓冲区和两侧哨兵检查。读取返回 254，写入测试将 247 加 23 按 u8 回绕成 14。额外三个对照覆盖关闭写入、索引等于长度、故意设错一个期望输出字节。第三种情况返回不匹配状态 1。合计 96 次独立受限运行。
- [借用调用者差异](borrowed.patch)只供测试单独构建的 `hia-borrowed` 使用。它和普通标量发射程序使用不同的参数解释，不得互换。它按同一 x86-64 SysV 规则传入地址和长度，并检查完整返回寄存器、八个负载字节和两个 64 位哨兵。对照借用语义使用仓库现有的测试专用 VM 入口，公开标量 VM 没有传入裸地址的能力。

执行检查沿用[受限子进程](../hia_x64_allocator/limits.py)。每次实物调用使用 48 MiB 地址空间、8 MiB 栈、2 秒 CPU 和 4 秒墙钟限制，禁止核心转储和网络系统调用。宿主仍负责测试编排、名义类型协议及对象桥接、解释器参照和独立验收。这个结果仅覆盖固定程序与给定输入，没有证明任意 HIA 输入的机器码正确性、内存安全或跨平台行为。
