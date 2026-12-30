# 从 HIA 文本到 x86-64 机器码的单进程汇编器

`hia-assemble` 是 827,392 字节的 Linux x86-64 静态 ELF。由 HIA 发码器、HIA 对象打包程序和 HIA 静态链接器产生。执行时只需一个程序，从标准输入读取一次请求，标准输出返回二进制结果。进程中直接调用三个 HIA 函数，运行无需 Bash、Python、动态加载器、libc、子进程或中间文件。汇编结果不会自动执行。

## 重建与使用

在受信任且没有其他写入者的 Linux x86-64 私有目录中操作。ROOT 指向 [Hepta 13127fd](https://github.com/TrillionniumFoundation/Hepta/tree/13127fddfeb53bae9c595f2df8f5b1cc92237fd9) 的原始源码树，EXP 指向含本实验和相邻实验的目录。EMIT 是已核实的 [HIA 统一发码器](../hia_x64_additional)，SHA-256 为 `e154b06b5d39d833f5160de7f08c1b6c94e40cbcfffb6bf0d9115260ae8aae77`。准备与构建用 Bash、GNU 文件工具、patch、sed、diff、prlimit。只使用成功完成的全新构建目录。

```sh
set -euo pipefail
umask 077
W=$(mktemp -d)
D="$EXP/hia_native_pipeline"
bash "$EXP/hia_x64_cold_suite/materialize.sh" "$ROOT" "$W/src"
bash "$D/build.sh" "$ROOT" "$W/src/shared.hepta" "$EMIT" "$W/build"
A="$W/build/g3/hia-assemble"
"$A" < "$ROOT/experiments/hia_portable_assembly/example.hepta" > "$W/shift.o"
{ printf 'HBE1\000\000\020\000exports(hia_portable_u8_added)\n'
  cat "$ROOT/experiments/hia_arm64_scalar_assembly/portable-v2.hepta"
} | "$A" > "$W/scalar.o"
{ printf HBR1
  cat "$ROOT/examples/hia_bootstrap/mcp_service_setup.hepta"
} | "$A" > "$W/setup.raw"
wc -c "$W/shift.o" "$W/scalar.o" "$W/setup.raw"
```

三项输出依次为 808 字节 ELF 对象、880 字节 ELF 对象和 318,452 字节平坦机器码。示例中的 shell 只演示如何把字节传入程序。其他调用者可直接写入进程的标准输入并关闭写端。程序不接收命令行参数。

| 请求 | 语义 |
| --- | --- |
| 原始 `hia-asm.v1` 或 `hia-asm.v2` 文本 | 原发码器按源码模块和声明选择平坦机器码、ELF 对象或宽暂存区可执行文件 |
| `HBE1` + u32 小端上限 + `exports(name[,name...])` + LF + 文本 | 传递外部导出声明。上限为 1 至 1,048,576，1 至 128 个名字，每个匹配 `[A-Za-z_][A-Za-z0-9_]{0,127}`。声明和程序的匹配继续由后端检查 |
| `HBR1` + 文本 | 发码器的有界递归模式，适用于受支持的平坦内核 |

退出码 0 表示成功，2 表示输入或帧不合法，3 表示超出容量，4 表示检测到系统调用或读写错误，64 表示调用参数不合要求。只有成功时才应使用输出。I/O 中断可能留下部分已写入数据。整帧输入、带帧的规范化文本和最终输出各限 1 MiB。映射的 7 MiB 私有读写区分给这三项、前端暂存 1 MiB 和后端暂存 3 MiB。栈与程序映像另计。

**实测边界差异**。带 HBE1 的 v2 样本补空白到完整请求恰好 1 MiB 后，两条路径均得到同一 880 字节对象。再加一个空格，新命令在读取时以 3 拒绝，旧流程先规范化文本去掉空白再加帧，仍然成功。[报告](report.json) 单列此例，未计入一致样本。新命令也不实现原 shell 的 `--describe`、分模式命令行选项、指定输出类型的魔数复查、v6 专用桥、JSON Core 或复合类型降级。

## 构建链

1. [build.sh](build.sh) 核对[源码清单](sources.sha256)。将 `assembly_v2_frontend.hepta` 和 `shared.hepta` 的首行模块名换为 `pipeline_native`，取得可调用的平坦函数。每次构建都验证两份机器码和相应独立工具从零基偏移 542 开始的完整函数体逐字节一致。独立规范化工具也由起始发码器现编，使用 `selfhost_exec` 模块名。
2. [prefix.hepta](prefix.hepta) 拆分并复制可选帧头。[pack.hepta](pack.hepta) 构建四份 ELF 可重定位对象。其输入为 `HIAXKL01`、u64 小端模式和可选平坦函数。模式 0 生成启动、读写、缓冲区和调用逻辑，按本地标签解析分支。模式 1、2、3 依次封装受信任的帧头、前端、后端函数。模式区分与函数开头检查无法验证任意外部机器码，构建只采用清单绑定的工具和输入。
3. 原仓库的 `elf_static_linker.hepta` 和 `native_filter_packer.hepta` 产生可执行链接器。后者只切换首行模块名。链接器将自生成的 525 字节入口 `hia_probe` 的三处 `R_X86_64_PLT32` 调用分别绑定为 `hia_prefix`、`hia_normalize`、`hia_emit`。调用点的位移字段在入口中的偏移为 224、284、373。两个缓冲区加暂存区均按 SysV 以指针、长度传递。运行时只对源码正文做规范化，帧头在中间缓冲区保留，随后直接调用发码器。
4. 第一代以 EMIT 引导，第二、第三代分别由上一代的单进程 `hia-assemble` 汇编全部组件。每代以当代的打包器和链接器组装。三代[各 12 个产物](products.sha256)逐字节相同，最终汇编器 SHA-256 为 `8930a1e604d9833e3b89a96c3ef670921cfa15920b49d406ae609351e6a5eaf1`。它再次编译 `shared.hepta` 得到完整的原始 EMIT。

## 独立复核

使用上面的变量及构建树。复核需要 CPython 3.12、原仓库 Python 依赖和 libseccomp.so.2。可选的 [author.py](author.py) 用仓库的 HIA 构造器将可读的函数、标签和单条 x86 指令编码展开为两份可审查的 HIA 源码。构建直接使用这两份 HIA 源码，不调用该程序。

```sh
for name in prefix pack; do
  python3 -IB "$D/author.py" "$ROOT" "$name" | cmp - "$D/$name.hepta"
done
timeout 170 python3 -IB "$D/check.py" --root "$ROOT" --build "$W/build" \
  --allocator "$EXP/hia_x64_allocator" --shorten "$EXP/hia_v2_corpus/replay.py" > "$W/report.json"
cmp "$W/report.json" "$D/report.json"
```

[检查器](check.py) 从四份对象独立重建最终 ELF，逐字节比较。对三处调用位移分别改动一位，复核均拒绝，不运行变异文件。另用原仓库 Core 解释器运行对象打包程序，对启动和帧头两份对象逐字节复核。验收调用使用[受限子进程](../hia_x64_allocator/limits.py)，限制 8 秒 CPU、10 秒墙钟、128 MiB 地址空间和 8 MiB 栈，禁用核心转储与网络调用。

[差分记录](report.json) 中，31 例与分别运行规范化和发码工具的结果一致，包含 22 个成功、6 个非法输入和 3 个容量拒绝。8 对 v1/v2 输入覆盖本实验的两份程序、发码器自身、bytesum、双导出的 scan 以及 3 份使用 HBR1 的 MCP 源码。另有 13 个帧头拒绝、3 个对象打包错误和 1 个多余参数检查。未执行样本产物，也未连接服务。本实验只覆盖固定输入、既有 x86-64 后端和指定 Linux ABI。仍需信任初始发码器和运行环境。字节复现不能证明任意输入的编译正确性或安全性。
