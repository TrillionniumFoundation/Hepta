# 直接将记录类型 JSON 降为原生 Core 和 x86-64 对象

`hia-records` 保留[单进程汇编器](../hia_all_pipeline)的所有入口，新增两种显式请求。发送方将四字节 ASCII 标签和原始复合 JSON 连续写入标准输入，不传参数。Linux x86-64 程序在一个进程内完成解析、字段与所有权追踪、展开和验收。运行无需 Python 对象桥、Bash、动态加载器、临时文件或其他命令。

- `HBC0` 返回经原生准入的规范基础 Core。复合 v1 产生基础 v6，复合 v3 产生基础 v7。没有末尾换行。
- `HBC1` 对同样的 Core 先准入，再做版本适配、再次准入、渲染、规范化和发码。只返回 x86-64 ELF 可重定位对象。它不执行输出。

| [固定源码树](https://github.com/TrillionniumFoundation/Hepta/tree/13127fddfeb53bae9c595f2df8f5b1cc92237fd9)中的程序 | 规范 Core 字节 | ELF 字节 |
| --- | ---: | ---: |
| `examples/hia_program/partial_record.hepta` | 1,312 | 1,672 |
| `examples/hia_program/stored_loan_record.hepta` | 1,781 | 1,600 |

两份结果分别与原始程序的 `verify_program(json.loads(raw)).canonical_bytes` 和[先前的对象清单](../hia_x64_additional/products.json)相同。两份对象仍需调用方链接分配与释放支持。

## 语义与边界

[lower.hepta](lower.hepta) 是 68 个函数、1,077 个块的 HIA 程序。它复用仓库的 HIA JSON 预检、节点表和规范序列化函数。在固定容量表内登记声明、SSA 名称、作用域、消耗状态和字段对应的原始值。每种部分记录状态用按声明顺序检查过的字段集合表示。完整记录的基本字段身份随构造、拆包和分支传递，禁止复用已消耗值。跨块时为每个展开的形参分配新的内部名称，按次序检查每个后继边的类型并要求活跃线性资源只传给该边一次。

- `record.begin` 创建零长度所有者令牌。插入字段后移交令牌。取出所有者时产生实际的 `owner.move`。完成和放弃分别要求全部和零个已初始化字段，并丢弃令牌。
- 支持 `record.make`、`record.unpack`、标量 `record.get`，以及上述 v3 部分记录操作。记录有借用字段时拒绝部分状态。原始借用和父子关系仍需完整 Core 检查。支持 `ret`、`jump`、`branch`。所支持的 15 个基础操作列于 [author.py](author.py) 的 PRIMITIVES。
- 当前只接收一个无泛型的记录定义和一个标量签名函数。每份记录有 1 至 6 个基础字段，至少一个是 buffer。最多 8 个块，每块最多 16 个名义形参和 128 条操作，总计最多 384 个 SSA 定义。块参数可使用完整记录。原始 JSON 正文上限 128 KiB，节点 8,192，深度 64。各阶段还有各自的 ABI 限制。
- 降级内核本身不授予执行许可。两个入口都拒绝超出 u8 范围的 256、非法所有权和不完整的初始化。未支持的泛型枚举、协作任务与递归链示例均无输出拒绝。程序不读取路径、摘要、样本模板或预生成的 Core。运行时保留前版的退出码与整帧限制，私有读写映射扩大至 39 MiB，程序和栈另计。

## 构建与使用

ROOT 是前述固定检出，EXP 为含相邻实验的目录，EMIT 为 SHA-256 `e154b06b5d39d833f5160de7f08c1b6c94e40cbcfffb6bf0d9115260ae8aae77` 的可信 HIA 发码器。使用 Linux x86-64、4 KiB 页、没有并发写入者的私有可执行目录。构建编排使用 Bash、GNU 文件工具、patch、sed、diff 和 prlimit。

```sh
set -euo pipefail
umask 077
W=$(mktemp -d)
D="$EXP/hia_composite_native"
bash "$EXP/hia_x64_cold_suite/materialize.sh" "$ROOT" "$W/src"
bash "$D/build.sh" "$ROOT" "$W/src" "$EXP/hia_native_pipeline" "$EMIT" "$W/build"
A="$W/build/g3/hia-records"
for name in partial_record stored_loan_record; do
  file="$ROOT/examples/hia_program/$name.hepta"
  { printf HBC0; cat "$file"; } | "$A" > "$W/$name.core.json"
  { printf HBC1; cat "$file"; } | "$A" > "$W/$name.o"
done
```

[构建程序](build.sh)直接使用校验过的 [HIA 源码](sources.sha256)和[对象打包器](pack.hepta)，无需 Python、外部汇编器或外部链接器。打包协议 HIAXKL03 新增模式 10，封装记录降级函数。仅打包已核实的工具。第一代由 EMIT 引导，随后两代由上一代的单进程汇编器编译，使用各自的 HIA 打包器和链接器。三代[各 26 个产物](products.sha256)逐字节一致。最终 ELF 为 3,006,464 字节，SHA-256 为 `e64c467afc2c6d5db314a717fcf384bbc95070a266891d7d1a9dab3875517710`。

## 复核

需要 CPython 3.12、原仓库 Python 依赖和 libseccomp.so.2。BASE 为[前版单进程程序](../hia_all_pipeline)的 hia-all。全量批次另需先前的 [native-pairs.jsonl](../hia_unified_x64) 路径 LEDGER 和[外部展开目录](../hia_composite_five) NOMINAL。只有三份仍未集成的复合示例读取该目录。两份 HIA 作者程序只用于可选源码复核。

```sh
python3 -IB "$D/author.py" "$ROOT" | cmp - "$D/lower.hepta"
python3 -IB "$D/pack_author.py" "$ROOT" "$EXP/hia_all_pipeline" | cmp - "$D/pack.hepta"
common=(--root "$ROOT" --allocator "$EXP/hia_x64_allocator"
        --shorten "$EXP/hia_v2_corpus/replay.py"
        --inventory "$EXP/hia_x64_additional/products.json")
timeout 200 python3 -IB "$D/check.py" "${common[@]}" --build "$W/build" \
  --baseline "$BASE" > "$W/report.json"
cmp "$W/report.json" "$D/report.json"
timeout 1800 python3 -IB "$D/batch.py" "${common[@]}" --tool "$A" \
  --ledger "$LEDGER" --nominal "$NOMINAL" --jobs 3 > "$W/batch.json"
cmp "$W/batch.json" "$D/batch.json"
```

[差分检查](check.py)对[33 份输入](cases.py)实测两种入口，得到 31 份不同的规范 Core。样本含字段重排、名称与字面量变化、控制流变化，以及 24 份独立生成的记录程序，覆盖 1 至 6 个字段和多轮取出再插入。另有 31 个非法输入与 5 个有效但超出本子集的输入，两个入口全部拒绝。5 个错误帧也被拒绝。[检查报告](report.json)中的错误类别来自独立宿主参照。程序返回退出码，不发送宿主错误文本。

[静态读回](readback.py)检查最终链接结果、13 个调用和 58 个分支，测试调用位移变化及准入条件倒置。没有运行变异文件。[整批重放](batch.json)核对 502 个源路径、943 次发码。其中 499 个路径直接使用原始源码，3 个仍使用外部展开。子进程限制为 128 MiB 地址空间、8 MiB 栈、8 秒 CPU、10 秒墙钟和系统调用白名单。未执行样本产物。结果依赖可信种子和系统，未证明任意程序安全、机器码等价或其他平台可用。
