# 从普通 HIA 字节函数直接生成独立 ELF

这个 Linux x86-64 试验沿用[已核验的独立编译器种子](../standalone/README.md)和[原生源码组合器](../native_source/README.md)。上一轮能改变一个固定模板的阈值。本轮允许改变整个纯函数的操作序列、常量、变量名、数据依赖和返回值。在编译器建好后，候选路径只需**一次原生调用**。它接收原样的 HIA 文本，返回包含固定调用入口和用户函数的静态 ELF64。试验驱动只对外提供检查摘要。

例如 [check-only.hepta](check-only.hepta) 计算 `min((x ^ 19) * x mod 256, x ^ 19)`。这个函数在允许执行的 18 份清单之外。

```text
hia-asm.v2 hepta.hia.program.v9 byte_map
fn transform(x:u8) -> (u8) effects() entry(start)
block start(*)
  k:u8 = const() {"value":19}
  mix:u8 = bit.xor(x,k)
  t:u8 = int.mul.wrap(mix,x)
  take:bool = compare.lt(t,mix)
  out:u8 = select(take,t,mix)
  ret(out)
end
```

## 支持范围

- 前三行须与示例一致。单个基本块，0 至 24 条赋值，随后返回一个 u8。只允许 LF 换行并保留最后一个换行，输入最多 4,096 字节。
- 每条赋值或返回指令前两个空格。标识符匹配 `[A-Za-z_][A-Za-z_0-9]{0,23}`。类型拼写、空格和逗号遵循示例。只可在赋值右侧使用常量或操作，参数为 1 至 3 个标识符。
- 常量为无前导零的 0 至 255 十进制整数或 `true`、`false`。其余操作为 `int.{add,sub,mul}.wrap`、`bit.{xor,and,or,not}`、`compare.{eq,ne,lt,le,gt,ge}`、`bool.{and,or,not}` 和 `select`。Core 继续检查类型、实参数量和单次赋值。
- 用户函数中不允许调用、内存访问、控制流或其他副作用。固定入口负责长度检查和缓冲区循环，只接受 256 字节并逐个调用函数。该限制适用于试验产物，未变更 HIA 通用语法。

## 实际构造路径

1. 628,650 字节的固定种子编译上一轮源码组合器和 [join.hepta](join.hepta)。组合器按原记录重建七份源码，本试验使用其中的外部适配器和可执行程序打包器。join 先在 HIA 中校验 310,187 字节原料的长度和完整摘要，再合成 310,133 字节的编译器前端源码。原始 `assembly_core_frontend` 的 f1 至 f37 保留，原 f0 改称 f38。
2. 新 [f0](entry.hepta.inc) 首先调用 [f39 至 f45](policy.hepta.inc) 扫描限定语法，然后让 f38 解析原始 HIA。f0 在结果缓冲区移动函数图，f46 至 f54 写入 2,554 字节的固定调用器前缀。独立测试重新解读这些写入，并从可读的 [loop.hepta.inc](loop.hepta.inc) 核对每个字节。该片段只供核验，候选输入不拼接它。
3. 同一个种子分别编译新前端、原有 Core 准入器、Core JSON 前端、直接机器码后端和两个打包工具。HIA 打包器生成 1,727,713 字节的编译器，SHA-256 为 `09d08d6b22ab3882c73b0ee651dfde23a075337a4b29c9f5894f805dd60608cf`。上述四个编译阶段在同一进程内传递缓冲区，程序自行发射 ET_EXEC。独立观察用的前端和准入器只用于重放对照。
4. Python 负责旧种子的身份核对、工具构建次序、拼接原料字节和 ABI 帧、隔离调用、独立验证及记录。制备实验源码时用过仓内 Builder 和一次性脚本生成部分 HIA 文本及固定常量，重放直接读取已提交的 HIA。候选编译不需要宿主生成用户函数、调用器、Core 或目标代码。核验路径会独立重建期望布局、包装后的参考文本和 Core，固定 18 份还会经旧种子编译参考文本做逐字节对照。两条发射路径共享后端，因而另做行为验证。

## 双轮核验

[完整记录](qualification.json)的两次全新重建逐字节一致。先核对 18 份原始源码、原始 Core、实际中间 JSON、包装后 Core 和真实 ELF 的整体清单，全部通过才可在密封内存文件中运行清单内样本。得到 18 个不同 ELF、16 种文件大小、18 种不同输出。每份样本对原始 Core 做 256 个输入的解释执行，与单独写出的数学或字节处理实现对照。原生程序分别读取正序和逆序的完整字节域，共检查 4,608 个不同函数与输入的组合、9,216 个原生输出值。没有穷尽全部 256 字节缓冲区或所有可能的函数。

| 拒绝位置 | 个数 | 观测 |
| --- | ---: | --- |
| HIA 组合器 | 5 | 首、中、尾翻转，截短或追加 |
| 受限前端 | 25 | 前端和整条编译路径均拒绝 |
| Core 准入 | 12 | 前端产生中间图，原生准入器和整条路径均拒绝，独立 Core 同样拒绝 |
| 原生样本入口 | 36 | 各样本分别拒绝 255 与 257 字节 |

上述拒绝均要求原生进程退出码 2，标准输出和错误流均为空。额外的 `--check-stdin` 模式不执行或交付输入对应的 ELF，仅报告编译摘要、ELF 大小和原始 Core 的全域解释摘要。清单外示例两次独立编译均生成 1,784 字节，[记录](check-only.json)完全一致。该模式校验中间图、准入及 ELF 布局，未做原生行为比对。该实验没有提供通用自举、全语言语义证明、跨平台保证或生产执行与发布授权。密封文件用于绑定执行字节，不能替代操作系统沙箱。

## 复跑

从 Hepta 根目录运行。PY 是带仓内依赖的 Python 绝对路径，SEED 是资格试验保留的 standalone.elf 的规范绝对路径。需要 Linux x86-64、memfd 和可用的 /proc/self/fd。所有命令只在临时目录生成报告。

```sh
set -eu
D=experiments/hia_worker_public_f0/byte_functions
OUT=$(mktemp -d)
run_byte_check() {
  env -i PATH=/usr/bin:/bin LC_ALL=C.UTF-8 TZ=UTC "$PY" -I -B "$D/qualify.py" \
    --root "$PWD" --seed "$SEED" --approve-compiler-selftest "$@"
}
for round in 1 2; do
  run_byte_check > "$OUT/full-$round.json"
  run_byte_check --check-stdin < "$D/check-only.hepta" > "$OUT/check-$round.json"
  cmp "$D/qualification.json" "$OUT/full-$round.json"
  cmp "$D/check-only.json" "$OUT/check-$round.json"
done
for op in int.div bool.and; do
  rc=0
  sed "s/int.mul.wrap/$op/" "$D/check-only.hepta" | \
    run_byte_check --check-stdin > "$OUT/$op.out" 2> "$OUT/$op.err" || rc=$?
  test "$rc" = 2
  test ! -s "$OUT/$op.out"
done
env -i PATH=/usr/bin:/bin LC_ALL=C.UTF-8 TZ=UTC "$PY" -I -B "$D/test_byte.py" \
  --root "$PWD" --report "$OUT/full-2.json" --check-only "$OUT/check-2.json"
```

若仅核对已有记录，运行最后一条命令并省略 `--report` 和 `--check-only`。离线测试无需种子，也不会启动原生程序。
