# 带真实调用和分支的 HIA 字节函数

这个试验扩展了[单函数前端](../byte_functions/README.md)。同一个独立编译器现在能直接读取含多个函数、条件分支、基本块参数和汇合点的普通 HIA 源码。输入保持原样，编译器在单次原生调用中完成限定语法检查、解析、包装、Core 准入、Core JSON 转换和 x86-64 ELF 发射。保留原有入口和旧样本的全部输出。

[示例](check-only.hepta)返回 x 和 x 的平方模 256 中较大的值。调用、比较、分支和两个返回块均由输入源码指定。

```text
hia-asm.v2 hepta.hia.program.v9 byte_map
fn transform(x:u8) -> (u8) effects() entry(start)
block start(*)
  square:u8 = call(x) {"function":"square"}
  choose:bool = compare.gt(square,x)
  branch choose take(square) other(x)
block take(a:u8)
  ret(a)
block other(b:u8)
  ret(b)
end
fn square(v:u8) -> (u8) effects() entry(start)
block start(*)
  p:u8 = int.mul.wrap(v,v)
  ret(p)
end
```

## 语法与边界

保留上一轮的单字节入口、运算集合、常量、标识符、空格、LF 和 4,096 字节上限。当前子集要求函数和基本块按依赖顺序书写。

| 项目 | 限制 |
| --- | --- |
| 用户函数 | 1 至 4 个，首个为 transform，辅助函数名可变，f0 留给调用器 |
| 签名 | 辅助函数有 1 至 3 个 u8 或 bool 参数，返回一个 u8 或 bool，无副作用，入口为 start |
| 函数体 | 每函数 1 至 6 个基本块，至多 24 条赋值，其中至多 3 个调用点 |
| 调用 | 只可调用文中稍后定义的函数，1 至 3 个实参 |
| 控制流 | ret、jump 或 branch，后两者的目标必须在本函数稍后定义，传递 1 至 3 个值 |
| 运行 | 仅 Linux x86-64。固定调用器逐一处理恰好 256 个输入字节 |

[graph.hepta.inc](graph.hepta.inc) 中 f39 和 f55 至 f65 完成新的语法检查。f64 在当前引用之后逐行寻找声明，块查找遇到函数结束即停。f65 逐字匹配完整标识符并检查左括号，防止前缀名被当成目标。合法图仍须通过原有 Core 的类型、单次赋值、可达性和边参数检查。禁止用户提供任意内存操作、递归和回边。

[join.hepta](join.hepta) 在 HIA 中校验四份原料的总长度和摘要。它把前一版入口、原始汇编前端、前一版策略和本次增量合成独立源码，保留 f40 至 f54 的所有原始字节。旧解析器入口改作 f38。340,109 字节原料产生 334,200 字节源文件，共 66 个函数。制备增量时用过仓内 Builder 和一次性脚本。重放直接读取这些 HIA，旧种子编译组合器、前端和工具，HIA 打包器构造 1,755,776 字节的 ELF 编译器，摘要为 `90e7fe81bbb89bd05eacf0acad6d0e182be8ce6d5b0a8a0f8d7eb979240e1e60`。

## 限定范围内的资源上界

用户函数以文本顺序形成无环图。每次调用最多再发出 3 次调用，最多 4 层。含入口的调用总数不超过 1 + 3 + 9 + 27 = 40。一次函数激活最多产生 1 个调用入口、24 个操作和 6 个终结指令的解释器计数，总上界为 1,240 步。

[独立检查器](graph_model.py)按反向依赖顺序逐函数、逐块收紧上界。顺序调用相加，互斥分支取较大值。每个函数的结果须与仓内 `analyze_static_budget` 一致，再另用 v9 的 `qualify_entry_live_heap_budget` 检查 transform 在一次调用内的 HIA 有效堆载荷上界为 0。解释器用各程序实际推导出的步数和调用深度上限、零堆预算运行全部 256 个输入。

[达到调用上限的样本](examples/fanout_limit.hepta)包含 9 个静态调用点，逐层三次调用，共 40 次函数激活，调用深度为 4。推导和观测都为 173 步。分别将深度降至 3 或将步数降至 172 时，静态分析和解释执行都拒绝。上述分析只覆盖原始用户 Core。固定调用器、真实机器栈、编译器进程内存、运行时间以及机器码精化不在该上界中。

## 验收

[完整记录](qualification.json)经两次独立重建逐字节复现。检查器单独构造参考图，核对原函数内容和全部中间 JSON 字节，包括分支各端的实参顺序。固定样本还与经旧种子编译的独立包装文本逐字节比对。两条编译路径共用后端，故另用手写数学定义和原始 Core 解释器验算真实的原生输出。

- 10 个新样本与 18 个旧样本产生 28 个不同的独立 ELF。两份完整源码、Core、JSON、ELF 矩阵全部命中固定摘要后才会运行这些产物。旧 18 份保留逐字节身份及输出。
- 新样本覆盖 2,560 个不同函数与输入的组合，合计 7,168 个。按正序和逆序各运行一遍，核对 14,336 个输出值。未穷尽任意 256 字节序列和任意源程序。
- 28 个新结构负例由 HIA 前端拒绝，另有 12 个通过前端但被原生和独立 Core 一致拒绝。旧 37 个负例仍全部拒绝。其中重复定义 transform 现在到达 Core 再被拒绝。组合器拒绝 6 个原料变形，28 个产物各拒绝 255 和 257 字节。原生拒绝一律要求退出码 2 且 stdout 和 stderr 为空。
- 3 个递归图和 2 个控制流环虽满足一般 Core 语义检查，仍同时被 HIA 的前向约束和独立预算分析拒绝。另一个向前文块跳转的无环图能通过独立预算分析，计算上界为 15 步，但前向子集拒绝。它体现了语法约束比无环判定严格。
- [仅检查模式](check-only.json)两轮接收清单外示例，均得到相同的 1,927 字节 ELF 摘要、静态上界和全域解释摘要。此入口只返回检查记录，不运行或交付新产物，也不做清单外的原生行为等价声明。

Python 承担构建顺序、固定原料及 ABI 帧传递、宿主侧验证和记录。使用已核验的单个种子，未消除种子、操作系统和宿主监督的信任假设。密封文件只绑定执行字节。该实验不批准生产执行或发布，未涉及全语言语义证明、通用循环或其他平台。

## 复跑

从 Hepta 根目录运行。PY 为带仓内依赖的 Python 绝对路径，SEED 为上一轮沿用的 628,650 字节 standalone.elf 的规范绝对路径。需要 Linux x86-64、memfd 和 /proc/self/fd。

```sh
set -eu
D=experiments/hia_worker_public_f0/byte_graphs
OUT=$(mktemp -d)
run_graph_check() {
  env -i PATH=/usr/bin:/bin LC_ALL=C.UTF-8 TZ=UTC "$PY" -I -B "$D/graphs.py" \
    --root "$PWD" --seed "$SEED" --approve-compiler-selftest "$@"
}
for round in 1 2; do
  run_graph_check > "$OUT/full-$round.json"
  run_graph_check --check-stdin < "$D/check-only.hepta" > "$OUT/check-$round.json"
  cmp "$D/qualification.json" "$OUT/full-$round.json"
  cmp "$D/check-only.json" "$OUT/check-$round.json"
done
for change in 's/call(x)/call(x,x)/' 's/"square"/"transform"/'; do
  rc=0
  sed "$change" "$D/check-only.hepta" | \
    run_graph_check --check-stdin > "$OUT/reject.out" 2> "$OUT/reject.err" || rc=$?
  test "$rc" = 2
  test ! -s "$OUT/reject.out"
done
env -i PATH=/usr/bin:/bin LC_ALL=C.UTF-8 TZ=UTC "$PY" -I -B "$D/test_graphs.py" \
  --root "$PWD" --report "$OUT/full-2.json" --check-only "$OUT/check-2.json"
```

仅离线核对已提交的结果时，运行最后一条命令并省略 `--report` 和 `--check-only`。离线测试不需要种子，也不启动原生程序。
