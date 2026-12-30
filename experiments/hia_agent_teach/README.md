# HIA v2 教学、格式化与可选发码核对

这是面向 Agent 的宿主 Python CLI，复用已有的 HIA 语法、语义验证器、源码映射和操作码契约。它不改变 HIA 语法，不改写输入文件，不执行程序产物。默认从当前检出目录加载可信 Hepta 模块。也可在子命令前加 `--root PATH` 选择独立的可信检出。

已有 `canonicalize_assembly` 会输出规范 v1，`diagnose_assembly` 会提供源码定位，`hia_v2_corpus` 可对指定的 v1 语料做短写对照。本工具新增保留行注释的 v2 格式化、单行类型与作用域解释、经整份源码复核的改错候选和可选的发行版字节对照。它不需要语言模型来决定程序含义。

## 先读一个程序

在 Hepta 根目录下执行，使用 Python 3.12。标准输入可替代最后的源文件参数。默认输出单个 JSON 对象。

```sh
D=experiments/hia_agent_teach
python3.12 -IB "$D/teach.py" guide
python3.12 -IB "$D/teach.py" opcode buffer.load
python3.12 -IB "$D/teach.py" explain experiments/hia_portable_buffer/at.hepta
python3.12 -IB "$D/teach.py" explain --at 5 experiments/hia_portable_buffer/at.hepta
python3.12 -IB "$D/teach.py" explain --function flow_exchange experiments/hia_portable_flow/loop.hepta
```

- `guide` 给出可通过验证的完整小程序、四种 v2 写法和可查询的操作码名。具体操作是否可用取决于 Core 版本与上下文。
- `opcode` 返回仓库定义的操作数、结果、属性、效果、潜在陷阱、资源转换和语义规则等。契约中的 `=0` 表示与第一个操作数同型。
- `explain` 列出源码声明的导出、形参、结果、效果、入口、返回借用、调用关系和操作分布。`exports: null` 表示原文没有显式导出声明。原文中的函数定义不自动授予外部调用权限。
- `--function` 展示该函数的块参数和控制转移。`--at` 以原文中从 1 开始的行号选择函数和块，还会给出操作前已有的局部定义、每个操作数的实际类型和指令契约。第 5 行的 `buffer.load` 从只读借用和 `usize` 索引产生一个字节。索引必须在范围内。已有定义列表只表示词法可见性，借用或所有权状态仍须由验证器判定。

## 格式化与修错

```sh
python3.12 -IB "$D/teach.py" format "$INPUT"
python3.12 -IB "$D/teach.py" format --text "$INPUT" > candidate.hepta
python3.12 -IB "$D/teach.py" diagnose "$INPUT"
```

源文件应为有效 UTF-8 汇编。格式化先通过宿主 Core 验证，按现有构造文档渲染器生成显式拼写，然后仅缩写与形参完全一致的非空入口、可精确表达的常量和普通直接调用。保留 Core 版本、类型、溢出策略、效果和借用。保留完整行注释以及注释所附的语句，用现有引号和转义规则区分 JSON 字符串中的井号。统一 LF，规范缩进，删除空行和行尾空白。格式化结果必须再次通过宿主验证，规范 Core 字节须与原文相同，第二次格式化也须完全相同。

`diagnose` 的拒绝结果保留官方诊断、原文上下行和修改提示。部分常量拼写、作用域内名称、相近操作码或缺失效果会返回候选项。每个候选项都实际替换一次并对完整程序重新做 Core 验证。该验证不能判断作者意图。增补效果会改变接口，算术操作替换可能改变结果。工具从不自动采纳候选项。

应用某个候选前，先核对顶层 `source_sha256` 是当前原文摘要。候选的 `byte_start`、`byte_end` 是原文 UTF-8 半开字节区间。核实该段与 `expected` 相同后，单独用 `replacement` 替换。候选的 `source_sha256` 是修改后的摘要，`validated_core` 是修改后的 Core 摘要。行列均从 1 开始，列按 Unicode 码点计。多个候选不是一组可合并的编辑。

## 与原生发行版配合

设置 `SELF` 指向受信的 Linux x86-64 `hia-self`。可选发码核对依赖 `experiments/hia_x64_allocator/limits.py` 和 libseccomp。CLI 固定检查工具及该资源限制助手的摘要，并在限制下通过标准输入分别提交两种拼写。只接收已通过汇编语法与 Core 验证的原文。显式接口头由调用者指定，工具不猜测导出名、缓冲区上限或递归策略。

```sh
python3.12 -IB "$D/teach.py" format --hia-self "$SELF" "$INPUT"
python3.12 -IB "$D/teach.py" diagnose --hia-self "$SELF" \
    --route exports --export byte_at --cap 65535 experiments/hia_portable_buffer/at.hepta
```

| 路由 | 请求 | 用途 |
| --- | --- | --- |
| plain | 原文 | 默认路径 |
| exports | HBE1 | 重复 `--export` 指定有序名单，`--cap` 指定字节上限 |
| bounded | HBR1 | 已知的有界递归子集 |
| v6 | HBV1 | 已验证的历史 Core v6 子集 |

退出 0 表示所请求检查通过。退出 1 表示 CLI、身份、依赖或运行错误。退出 2 表示源码被拒绝。退出 3 表示输入在宿主已接受，但原生发码被拒或两次输出不同。调用者应同时检查退出码及 `ok`。默认 JSON 写至标准输出。`format --text` 仅在成功时输出文本，拒绝时 JSON 写至标准错误。原生对照比较完整输出字节，涵盖对象和裸机器码等结果。相等不构成安全证明。

## 回归范围

```sh
python3.12 -IB "$D/test_cli.py" --root . --hia-self "$SELF"
python3.12 -IB "$D/sweep.py" --root . --hia-self "$SELF" --jobs 3 --ledger ledger.jsonl
```

`test_cli.py` 覆盖 21 次 CLI 调用，包括中文注释、CRLF、含井号的转义字符串解析、同块定义、函数调用、读缓冲区导出、四类可定位修改以及拒绝时不输出候选源码。每个改错候选都按原始字节位置重放。

固定清单使用既有 `hia_complete_nominal/native-pairs.jsonl` 的 441 份、`hia_x64_additional/products.json` 的 5 份汇编，以及 `additional.json` 的额外 58 份。每条新增记录依次包含相对路径、原文 SHA-256、期望产物 SHA-256 和请求路由。测试覆盖当时 560 份 HIA 原文中的全部 504 份汇编，56 份原始 JSON 不属于汇编格式化范围。清单按路径冻结，后续新增文件不会被自动计入。

471 份 v1 和 33 份 v2 全部通过。两种拼写得到相同规范 Core 与相同原生输出，且符合已有产物摘要。共提交 1,008 次原生发码，其中 459 对普通、38 对 HBE1、3 对 HBR1、4 对 HBV1。总源码从 62,780,015 字节变为 52,934,651 字节，减少 15.68%。这不表示词元数、运行时间或 Agent 编程正确率提高了相同比例。详见 `results.json` 与 `checks.json`。
