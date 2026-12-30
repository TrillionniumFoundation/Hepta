# 在单进程 HIA 汇编器中展开持有所有者的泛型枚举

`hia-nominal` 继承[记录版本](../hia_composite_native)的请求协议和两类记录语义。新增的[降级内核](lower.hepta)从原始 JSON 声明解析泛型参数、变体、字段、构造指令和分支。已有的 HIA 打包器、链接器和两次基础 Core 准入步骤保持不变。运行时没有宿主对象桥、路径分派、摘要查表、预展开的样本或子进程。

[固定检出](https://github.com/TrillionniumFoundation/Hepta/tree/13127fddfeb53bae9c595f2df8f5b1cc92237fd9)的 `generic_owned_enum.hepta` 原先被记录版本拒绝。新版本从它的原始字节生成以下结果。

| 请求 | 输出 | SHA-256 |
| --- | ---: | --- |
| `HBC0` 后接原始文档 | 4,267 字节已准入的规范 Core v6 | `efed208507c65dcc8457b4453d952169da3f9b500f014de482342516d7216be5` |
| `HBC1` 后接原始文档 | 3,000 字节 x86-64 ELF 可重定位对象 | `216803a4ee393ac1c41e83c6f31527b0204ecb2d133dde73eb9f80eaa77143ae` |

[整批结果](batch.json)覆盖 502 个源码路径和 943 次发码，全部匹配既有回执。**500 份直接使用原始输入**。其余 `cooperative_task.hepta` 和 `composite_v2.hepta` 仍单独核对外部展开的 Core，再提交 HBJ1。它们直接提交 HBC0 或 HBC1 均拒绝。

## 算法和适用范围

1. 新内核按声明顺序创建 u32 判别值及每个变体的字段槽位。类型参数在首次使用时绑定到基础类型。同一份程序对该枚举只接受一种实例化，实参个数和每个位置的类型都要一致。
2. `enum.make` 消耗选中分支的线性资源，其他分支的整数、布尔和 unit 槽分别由 0、false 和 null 初始化。未选中的 buffer 槽通过 `buffer.try_new` 获得真实零长度所有者。`enum.tag` 复用判别值的 SSA 身份。
3. `match` 要求每个变体恰好一个分支，按变体声明顺序生成比较和控制流。决策块传递所有活跃基本值并按身份去重。分支消耗未选中变体的占位所有者，按序传递选中负载和显式参数。最后一个分支也检查判别值，未知值进入 user 陷阱。生成的完整 Core 须通过原生准入。
4. 本次新增范围为 composite v1 中单个泛型枚举、单个标量签名函数。允许 1 至 5 个类型参数、1 至 5 个变体，合计最多 5 个负载字段，含至少一个 buffer。允许空变体、基础标量和 buffer。匹配时只允许一个活跃枚举和至多 16 个不同的基本值。未支持嵌套泛型、枚举中的借用、任务或链。继承前版的 8 个源码块、每块 128 条操作、384 个 SSA 定义和 128 KiB 正文上限。输出 ABI 和下游后端另有各自限制。

## 构建

ROOT 指向固定源码树，EXP 指向含本实验及相邻实验的目录。EMIT 是 SHA-256 `e154b06b5d39d833f5160de7f08c1b6c94e40cbcfffb6bf0d9115260ae8aae77` 的受信 HIA 发码器。使用 Linux x86-64、4 KiB 页、私有且没有并发写入者的可执行目录，以及 Bash、GNU 文件工具、patch、sed、diff、prlimit。

```sh
set -euo pipefail
umask 077
W=$(mktemp -d)
D="$EXP/hia_enum_native"
R="$EXP/hia_composite_native"
bash "$EXP/hia_x64_cold_suite/materialize.sh" "$ROOT" "$W/src"
bash "$D/build.sh" "$ROOT" "$W/src" "$EXP/hia_native_pipeline" "$R" "$EMIT" "$W/build"
A="$W/build/g3/hia-nominal"
input="$ROOT/examples/hia_program/generic_owned_enum.hepta"
{ printf HBC0; cat "$input"; } | "$A" > "$W/reply.core.json"
{ printf HBC1; cat "$input"; } | "$A" > "$W/reply.o"
sha256sum "$W/reply.core.json" "$W/reply.o"
```

[构建脚本](build.sh)直接使用[清单](sources.sha256)绑定的 HIA 源码，不调用 Python。新降级内核有 91 个函数、1,373 个块。第一代由起始 EMIT 引导，其后两代由上一代的单进程汇编器编译。三代[各 26 份产物](products.sha256)逐字节相同。程序为 3,108,864 字节静态 ELF，SHA-256 `57f161dee32fe0cf11e2ae53434e8ed444b82eeec9ba3b276edded28afc4038a`。它不运行样本。仅使用退出码为 0 时的输出。发出的对象仍需要外部调用方及分配支持。

## 独立复核

BASE 指向[前一版 hia-records](../hia_composite_native)的成品。LEDGER 为[先前的 native-pairs.jsonl](../hia_unified_x64)，NOMINAL 指向[外部复合降级](../hia_composite_five)的五份基础 JSON 所在目录。复核还需要 CPython 3.12、原仓库 Python 依赖及 libseccomp.so.2。首行通过[可选作者程序](author.py)重新生成 HIA 源码。

```sh
python3 -IB "$D/author.py" "$ROOT" "$R" | cmp - "$D/lower.hepta"
common=(--root "$ROOT" --allocator "$EXP/hia_x64_allocator"
        --shorten "$EXP/hia_v2_corpus/replay.py"
        --inventory "$EXP/hia_x64_additional/products.json")
timeout 220 python3 -IB "$D/check.py" "${common[@]}" --build "$W/build" \
  --records "$R" --baseline "$BASE" > "$W/report.json"
cmp "$W/report.json" "$D/report.json"
timeout 1800 python3 -IB "$D/batch.py" "${common[@]}" --tool "$A" \
  --ledger "$LEDGER" --nominal "$NOMINAL" --jobs 3 > "$W/batch.json"
cmp "$W/batch.json" "$D/batch.json"
```

[对照报告](report.json)覆盖 35 份枚举和 33 份记录输入，共 64 份不同的规范 Core。每次都先把原始 JSON 交给单进程工具，再与 `verify_program(json.loads(raw)).canonical_bytes` 和原发码路径的对象字节比较。[枚举用例](enum_cases.py)改变了泛型参数、声明顺序、选择的变体、负载宽度、携带的其他所有者和是否跨块匹配。两种请求都拒绝 53 个非法输入及 6 个有效但超范围的输入，另有 5 个错误请求格式对照。[独立复核](check.py)还检查完整链接结果、13 个调用和 58 个分支。

[批次驱动](batch.py)只运行核对过的工具，限制每次调用的系统调用、地址空间、栈和执行时间，未加载生成的用户对象。实测覆盖这些输入和 ABI，未证明整个泛型类型系统的正确性、机器码端到端等价性或跨平台安全性。
