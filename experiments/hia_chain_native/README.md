# 从链与任务的复合 JSON 直接生成 Core 和 x86-64 对象

在 Linux x86-64 上，[HIA v9 源码](lower.hepta)直接读取 composite v2 文档，生成规范的 program v7 Core。[原始 composite_v2.hepta](https://github.com/TrillionniumFoundation/Hepta/blob/13127fddfeb53bae9c595f2df8f5b1cc92237fd9/examples/hia_recursive_chain/composite_v2.hepta) 有 49,748 字节，含 5 个类型和 6 个函数。该程序需要 5 个不同的任务辅助函数。独立命令 `hia-chain` 在一进程内完成解析、降级和基础 Core 准入。下表中的两个输出均与[此前外部降级路径的清单](../hia_x64_additional/products.json)匹配。

| 请求前缀 | 成功输出 | 字节 | SHA-256 |
| --- | --- | ---: | --- |
| `HBC0` | 已准入的 v7 Core | 33,381 | `527aa8da83b88af0d02a79445cdee40dfc6c946ea9494da6fec387e472695e51` |
| `HBC1` | 版本适配、再次准入后发出的 ELF 可重定位对象 | 15,936 | `ebeffc69e72386bc2445991a1d8fe8df6fa990f4a799c4e2d7f4841bdd24f169` |

HBC1 生成的此对象有 `calloc`、`free` 两个外部符号。调用方负责链接分配支持。本实验不执行任何请求生成的对象。只有命令退出码为零时才使用输出。

## 算法与范围

- 内核按声明关系识别一个任务、状态和轮询枚举，可另有一个非泛型记录和一个泛型二分枚举。状态是泛型二元记录，第一项为 chain，第二项为整数。结果为整数。轮询与取消函数的签名、字段类型、任务动作和效果都由实际输入确定。没有路径、文件摘要分派或样本输出表。
- 先为每个函数预分配所有块参数的基本值名，再依源码指令顺序处理操作。记录构造和解构转移槽位，同一线性值禁止重复消耗。分支要在各自路径上传递全部活跃资源。构造枚举按声明次序赋判别值，未选中的链槽生成 `chain.empty`。二分枚举匹配生成显式比较、所有者清理和末端的错误陷阱。储存在记录中的借用仍需通过生成 Core 的原生检查。
- 每种任务动作首次出现时调用[HIA 任务生成器](../hia_task_protocol)构图，预留该图实际消耗的名字序号。后续同类调用复用入口名。用户函数全部完成后，按首次请求顺序从保存的起点重建各辅助函数，核对末尾序号并按规范键序写入输出。导出项仅取标量签名，按名称排序。
- 此独立内核仅覆盖上述 composite v2 子集。轮询枚举含 pending(state) 和 ready(result)，允许互换顺序。独立的匹配枚举实例化为两个 chain 参数，每个变体含一个对应字段。附加记录至多 6 个基础字段且须有所有者。暂不支持任意泛型嵌套、借用形参或返回、记录分步初始化、任意指令和任意匹配结构。仅限本目录的 HBC0 与 HBC1 路由，其他复合类型可用相邻实验。
- JSON 正文至多 128 KiB、8,192 个节点、深度 64。至多 24 个源码函数、每个 32 块、每块 16 个参数和 128 条指令、每函数 384 个 SSA 定义。匹配最多携带 16 个不同基本值。生成名上限 8,192。内核签名为 `(readbuf,mutbuf,mutbuf) -> u32`，输出 1 MiB，工作区至少 2,150,400 字节，当前入口分配 3 MiB 工作区。外层命令还受后端和准入器自身限制。

## 复现

ROOT 指向[固定源码树](https://github.com/TrillionniumFoundation/Hepta/tree/13127fddfeb53bae9c595f2df8f5b1cc92237fd9)，EXP 指向含本目录和其他实验的 experiments 目录。EMIT 是 SHA-256 `e154b06b5d39d833f5160de7f08c1b6c94e40cbcfffb6bf0d9115260ae8aae77` 的受信起始 HIA 发码器。使用 4 KiB 页、私有可执行工作目录、Bash、GNU 文件工具、patch、sed、diff 和 prlimit。

~~~sh
set -euo pipefail
umask 077
W=$(mktemp -d)
D="$EXP/hia_chain_native"
R="$EXP/hia_composite_native"
E="$EXP/hia_enum_native"
bash "$EXP/hia_x64_cold_suite/materialize.sh" "$ROOT" "$W/src"
bash "$D/build.sh" "$ROOT" "$W/src" "$EXP/hia_native_pipeline" "$R" "$EMIT" "$W/build"
A="$W/build/g3/hia-chain"
input="$ROOT/examples/hia_recursive_chain/composite_v2.hepta"
{ printf HBC0; cat "$input"; } | "$A" > "$W/chain.core.json"
{ printf HBC1; cat "$input"; } | "$A" > "$W/chain.o"
sha256sum "$W/chain.core.json" "$W/chain.o"
~~~

[构建脚本](build.sh)直接使用[清单](sources.sha256)绑定的 HIA 源码，打包、链接、发码均由 HIA 成品完成。Shell 事先准备文件并编排构建。两次干净重建中，每次连续三代的[各 26 件产物](products.sha256)逐字节相同。内核 137 个函数、1,776 个块，原始代码 628,377 字节。静态命令 3,268,608 字节，SHA-256 `d12d973f298b219f3c818b9d9c7ba8304fd26f2ddef114e11be86ecb9a71ab6f`。

## 独立复核

BASE 是[此前的 hia-nominal 成品](../hia_enum_native)。需 CPython 3.12、原仓库 Python 依赖及 libseccomp.so.2。第一条命令为可选的 HIA 源码再生成，Python 的作者程序和参考验证器均不参与成品处理请求。

~~~sh
python3 -IB "$D/author.py" "$ROOT" "$R" "$E" "$EXP/hia_task_protocol" | cmp - "$D/lower.hepta"
timeout 240 python3 -IB "$D/check.py" --root "$ROOT" --build "$W/build" \
  --allocator "$EXP/hia_x64_allocator" --records "$R" --enum "$E" --baseline "$BASE" \
  --shorten "$EXP/hia_v2_corpus/replay.py" --inventory "$EXP/hia_x64_additional/products.json" \
  > "$W/observed.json"
cmp "$D/report.json" "$W/observed.json"
~~~

[复核程序](check.py)检查完整链接结果、13 个调用、58 个分支及内核自身 v1 和 v2 两种写法的机器码。[测试集](chain_cases.py)改变函数与控制流块顺序、枚举布局、借用字段顺序、动作集和整数宽度。包括从头构造的 20 份三类型任务程序，分别需要 2 至 4 个辅助函数。[实测](report.json)共 37 个接受、34 份不同 Core。每个接受样本均逐字节比较 `verify_program(json.loads(raw)).canonical_bytes` 及旧发码器对规范 Core 的输出。两个请求入口均拒绝 50 份非法输入和 7 份有效但超范围的输入。另有 5 个错误请求格式测试。所有请求均限定本机资源和系统调用。结果只覆盖已列用例，不证明端到端语义等价或任意机器码安全。
