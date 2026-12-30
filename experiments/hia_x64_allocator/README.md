# HIA 生成的 Linux x86-64 分配与释放支持

实测输入为 Hepta 版本 `13127fddfeb53bae9c595f2df8f5b1cc92237fd9` 的 38 份涉分配程序和它们的 HIA 原生 ELF 对象。这些对象一共引用 91 处 `calloc` 与 129 处 `free`。两份新的 HIA 源码加上现有 HIA 静态链接器即可在本机解析全部 220 个调用点。最终测试程序没有动态加载器和 libc 依赖。构建仍需可信的 HIA 编译器种子、Linux、Bash 和文件工具。

## 从种子构建

在受信任、没有并发写入者的 Linux x86-64 目录运行。ROOT 指向上述固定源码，SEED 指向 SHA-256 为 `763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60` 的自举编译器。工作目录所在文件系统需允许本地执行。构建只使用 Bash、GNU 文件工具、sed、prlimit 和 HIA 工具。下列步骤不执行示例程序。

```sh
set -eu
D=$(pwd)/experiments/hia_x64_allocator
W=$(mktemp -d)
bash "$D/build.sh" "$ROOT" "$SEED" "$W/build"
```

也可在有 OBJECTS 时传入第四个参数，连同导出 `lifecycle` 的既有对象进行一次真正的静态链接。脚本会检查全部输入和最终可执行文件摘要。

```sh
fixture=9e009dd7d591793d87856e48d836c2e0903ef4150f5d2e99cef8d18cc3bf1909.o
bash "$D/build.sh" "$ROOT" "$SEED" "$W/sample" "$OBJECTS/$fixture"
```

- [size.hepta](size.hepta) 直接生成 `size.o`，含两个运行时标量函数。它们分别检查乘积、长度、头部互补值。
- [emit.hepta](emit.hepta) 由种子编为 `hia-alloc`，按符号、分支、重定位和节表逐项生成 `alloc.o`。其中两段 x86-64 代码衔接 SysV ABI 和 Linux 的内存映射系统调用。HIA Core 本身没有通用裸指针和系统调用原语，故按现有原生发码工具的办法，由 HIA 发射器写出这些指令。对象没有嵌入整段预编译文件。支持对象必须成对链接。
- 既有 `elf_static_linker.hepta` 原样生成链接器内核。构建时仅将 `native_filter_packer.hepta` 首行的模块名换成 `selfhost_exec` 以生成可执行打包器。它封装内核成为 `hia-link`，继续使用 [HIALNK01](../../docs/HIA_NATIVE_ELF_LINKER.md) 及零参数标量入口。
- `hia-alloc` 的固定请求为 8 字节 ASCII `HIAALC01` 后接小端 u64 的 1。测试模式 2 生成一个零参数入口，比较指定导出函数的完整 64 位返回值。模式 3 生成检查零填充、对齐、写满、释放和重复分配的调用者。两者都在 [replay.py](replay.py) 中按固定测试向量驱动。[author_allocator.py](author_allocator.py) 是可选的源码生成对照，借用库中既有的 HIA Builder。

## ABI 和所有权

| 函数 | 约定 | 边界 |
| --- | --- | --- |
| `calloc(count, width)` | RDI、RSI 各为无符号 64 位数，RAX 返回地址或零 | 单次有效载荷 1 至 16 MiB，零大小、超限、映射失败均返回零 |
| `free(pointer)` | RDI 为原始返回地址或零，无返回值 | 零为无操作，非零必须是这里分配、尚未释放的原始地址 |
| `hia_alloc_size` | 两个 u64 输入，结果为映射长度或零 | 两个因数均先限制到 2 的 24 次方，乘积可精确表示，再检查上限并加 16 |
| `hia_alloc_check` | 头部两个 u64，结果为映射长度或零 | 总长为 17 至 16,777,232，第二个字须为第一个字按位取反 |

每次成功分配都创建一段独立的匿名私有可读写映射。内核提供零页。前 16 字节保存映射长度和互补值，负载首地址按 16 字节对齐。释放检查页对齐和元数据，并按原始基址与包含头部的长度调用 `munmap`。检测到异常头部、错位地址或释放失败则执行 `ud2`。测试采用 4 KiB 页的 Linux x86-64，映射按页向上取整。

这一路径适用于这些 HIA 对象。禁止混用其他分配器、传入内部指针、重复释放、在借用仍有效时释放或并发释放同一地址。元数据没有身份认证能力，错误地址也可能在读取头部时触发访存故障。地址复用不带代次标识。正常 HIA 所有权检查仍需成立。该实现没有 libc 的 errno 约定、通用堆池、malloc/realloc 接口或程序级总量配额。每次分配和释放都进入内核，细粒度分配的吞吐量未经优化或测量。

## 独立复验

INVENTORY 为含 61 份额外原生输入的 JSON 清单，SHA-256 必须是 `f0829d5cbc20382ce5e8597b04e1d25438cfc44092940a5ce4fd6210713f38f1`。OBJECTS 为其原生对象目录，每份文件名是源码相对路径 UTF-8 的 SHA-256 加 `.o`。测试驱动只读取有分配导入的 38 份。验证依赖 CPython 3.12、可信源码、libseccomp.so.2 和允许本地进程安装 seccomp 过滤器的 Linux 环境。下列步骤不需要外部汇编器、外部链接器或联网。

```sh
python3 -IB "$D/author_allocator.py" "$ROOT" | cmp - "$D/emit.hepta"
timeout 180 python3 -IB "$D/replay.py" --root "$ROOT" --seed "$SEED" \
  --inventory "$INVENTORY" --objects "$OBJECTS" --out "$W/replay"
cmp "$D/report.json" "$W/replay/report.json"
cmp "$W/build/alloc.o" "$W/replay/alloc.o"
cmp "$W/build/size.o" "$W/replay/size.o"
```

[报告](report.json)记录了两次重建一致的结果。38 个对象共 69 个导出，每个导出测试一组固定输入。68 个标量结果与未经版本提升的原始 Core 解释器一致，另一个空链头读取在解释器中报告 bounds，实物按预期收到 SIGILL。信号本身无法证明精确陷阱来源。驱动另将清单中的 primitive v8 适配结果逐一与原始文档的 Core 核对。没有将全部输入空间或全部运行时行为视为已验证。

- 另有 30 次控制执行，包含尺寸语义、空指针释放、用 `0xa5` 覆写整段后再次检查零填充、64 次 2 MiB 分配释放、16 MiB 临界值、超限值、乘积溢出输入，以及将地址空间降至 12 MiB 后的映射失败。错误预期值 257 与真实返回值 1 的低字节相同，测试调用者仍能发现不一致。
- 99 个独立静态链接结果均由 [check_link.py](check_link.py) 按 text-only ELF 范围重建全部字节，累计重算 1,684 处 PLT32 调用重定位，含重复对象和测试调用者。链接器另拒绝了 3 组缺失或重复定义，发射器拒绝了 6 个错误请求。
- [limits.py](limits.py) 对每次测试单独限制进程，默认地址空间 48 MiB、CPU 两秒、栈 8 MiB、墙钟四秒，禁用核心转储，系统调用白名单为 execve、exit、exit_group、mmap、munmap。构建子进程另允许读写与启动时的 prctl。过滤器并非任意外部机器码的安全沙箱。

## 可选尺寸策略证明

使用 z3-solver 4.15.4，对实际生成的 `size.o` 做只读检查。

```sh
python3 -IB "$D/prove_size.py" "$W/build/size.o" | cmp - "$D/proof.json"
```

[检查器](prove_size.py) 识别两个 SysV 包装器及其实际目标，解码涉及的栈槽、无符号比较、跳转、乘法、模加和返回指令。[记录](proof.json) 中分配长度的 5 条路径和头部检查的 4 条路径均可达，覆盖完整双 u64 输入域。未发现任一路径与数学规格不一致的输入。另验证了实际乘法不会截断。只在模型数据里修改上限、头长度及互补检查后，三者都有反例。该结论依赖有限指令解码模型、有效栈、ABI、求解器和硬件语义。系统调用、映射存活、调用方所有权以及程序整体安全性均未纳入这份证明。
