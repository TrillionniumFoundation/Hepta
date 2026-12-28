# 从 HIA 字节图源码直接发射 Linux AArch64 ELF

受信种子构建两个 Linux x86-64 工具。两者的标准输入都是原始 HIA 源码，每次只启动一个工具进程。三段版输出记录，四段版在进程内部把同样的记录直接交给 [HIA AArch64 后端](emit.hepta)。Python 负责引导调度和独立复核。两种工具运行时都不调用 Python、C 编译器、汇编器或系统链接器。

| 工具 | 返回内容 | 工具字节 | SHA-256 |
| --- | --- | ---: | --- |
| wire | 无头 12 字节记录 | 1,148,341 | b2a1e081373c3cd69ee6ec4aef830c14737f9a69ddc43799a4655cc992cb25f2 |
| a64 | Linux AArch64 ET_EXEC | 1,226,406 | cc419e00762ff7561cc431f14a31b460f8fd17584144be6d8d47821f606f0c2a |

## 准入和表示

1. 复用 [byte_graphs](../../byte_graphs/README.md) 的原生源语言检查和解析。入口为 transform(x:u8) 返回 u8。沿用 4,096 字节源码、最多四函数、每函数六个基本块、24 个操作和三个调用点的限制。调用和跳转的目标都必须在后文声明。
2. 原生 Core 准入检查整个图及固定调用器。类型、定义、作用域、可达性和边参数都在提取记录前检查。单独取用后续阶段不能替代前两段。
3. [lower.hepta](lower.hepta) 解码同一份已核准的 Core JSON，跳过固定调用器，将原函数依次写出。块参数和定义从 1 开始计数，进入新块时重置。每块先写头，之后每条操作和终结指令各写一行。跨块和跨函数引用按完整名字查找，目标使用从 0 开始的记录行号。每行写入前清空 12 字节。输出最多 144 行，最短 identity 只有两行。观察器的 56 字节密封输入下限不影响内部交接。
4. 四段版检查目标长度 284 至 8,320 字节、四字节对齐、176 字节 ELF 与程序头、80 字节固定入口以及实际文件和内存大小。

[pack.hepta](pack.hepta) 只接受两套部件组合的完整 SHA-256。四段版核对原始发射器的完整镜像后，跳过其 542 字节独立入口。观察器另以库模式重编译同一主体并逐字节核对。[envelope.py](envelope.py) 重建所有调用偏移和长度。[author_records.py](author_records.py) 用仓内 Builder 和已有 HIA 摘要程序离线重生两份 HIA 源码。

## 验收

[front.json](front.json) 来自两轮相同的完整重建。使用 [rebuild.py](rebuild.py) 的 62 例，逐例比对 [rebuild.json](rebuild.json) 的源码、Core、记录、目标镜像、输出、调用数、步数和尺寸。另测 12 个改变常数及算术操作的分支图、一个布尔选择图和一个平方比较图。76 个程序的原生记录和完整 ELF 分别与独立参考逐字节一致，覆盖全部 24 个操作码。最大样例同时使用 144 行、局部值 27 和 1,240 个解释器计数。

全部 19,456 对程序和输入均比较手写算式、Core 解释结果、Unicorn 2.1.4 模拟的 AArch64 输出。模拟器分别返回正常写入 256 字节和短写 255 字节，检查写入和退出 ABI。两件工具各拒绝 77 个错误源码，打包器拒绝 13 种部件变更、换序、截断或多余数据。拒绝要求退出码 2，stdout 和 stderr 均为空。

## 从 Hepta 根目录复跑

PYTHON 使用具备仓内依赖及 Unicorn 2.1.4 的解释器绝对路径。SEED 指向已验证的 628,650 字节 standalone.elf 的规范绝对路径，SHA-256 为 `763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60`。宿主需支持 Linux x86-64 的 memfd、文件密封和 /proc/self/fd。

```sh
set -eu
D=experiments/hia_worker_public_f0/byte_arm64/direct
OUT=$(mktemp -d)
"$PYTHON" -I -B "$D/author_records.py" "$PWD"
"$PYTHON" -I -B "$D/test_front.py" -v
env -i PATH=/usr/bin:/bin TMPDIR="$OUT" LC_ALL=C.UTF-8 TZ=UTC \
  "$PYTHON" -I -B "$D/front.py" --approve-compiler-selftest "$PWD" "$SEED" > "$OUT/front.json"
cmp "$D/front.json" "$OUT/front.json"
```

可用检查入口传入其它受限源码。下例输出两件工具对该源码的结果摘要、Core 全域表的摘要和步数。它不返回目标镜像，也不模拟运行新代码。

```sh
env -i PATH=/usr/bin:/bin TMPDIR="$OUT" LC_ALL=C.UTF-8 TZ=UTC \
  "$PYTHON" -I -B "$D/front.py" --approve-compiler-selftest --check-stdin "$PWD" "$SEED" \
  < experiments/hia_worker_public_f0/byte_graphs/check-only.hepta
```

引导仍依赖已批准的种子、宿主驱动和固定的打包身份。此处只覆盖无副作用的前向字节图。模拟结果不能证明所有程序的语义等价、原生设备兼容性、iOS 可运行性或发布资格。
