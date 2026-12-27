# 可撤销的 HIA 局部语法试验

这项试验只提供一个独立入口。Hepta 原有语法、Core、汇编器和 Worker 均未改动。原版汇编器继续拒绝下面的试验写法。使用外部命令 `expand` 即可恢复完整的标准 `hia-asm.v2` 文件，之后可以移除试验工具。

## 写法

```text
hia-asm.v2 hepta.hia.program.v8 weighted
fn weighted(x:u64,gain:u64,bias:u64,charge:u64) -> (u64) effects() entry(entry)
block entry(*)
  wrap u64 {
    product = x * gain
    total = product + bias
    result = total - charge
  }
  ret(result)
end
```

`wrap u64` 显式指定整组的结果类型和模 2⁶⁴ 算术。组内每一行仍然定义一个具名的 SSA 值，顺序不变。示例中的三行逐一展开成标准 HIA。

```text
  product:u64 = int.mul.wrap(x,gain)
  total:u64 = int.add.wrap(product,bias)
  result:u64 = int.sub.wrap(total,charge)
```

`k = 64` 展开为 `k:u64 = const 64`。常量必须是 0 至 18446744073709551615 的无符号十进制整数，不允许前导零。二元式的左右两项都必须是名字，只有 `+`、`-`、`*` 三个运算符。若要乘以 64，应先显式定义 k，再写 `product = x * k`。没有优先级规则、自动临时变量、类型推断、隐式转换、重排或机器码优化。未定义值和重复定义仍交由官方 Core 验证。

试验限定规范排版、同名模块和函数、原始 Core v8/v9、无副作用、1 至 6 个 u64 参数、单一 u64 结果、单个 entry 块及一组 1 至 64 个定义。函数头、换行、缩进及空格以示例为准。组边界行不接受附加内容。允许 UTF-8 注释和 CRLF，标准输入的注释与行尾在反展开后原样保留。无定义的直接返回函数保持原文。其他标准 HIA 文件仍可走原始入口，不强制迁移。

## 样例结果

逐一核对了原有 47 个算术程序和化简后选用的同一批 47 个程序。两组有 19 份重叠，共 75 份不同原文。全部 94 次往返均得到与对应输入逐字节相同的 v2 文本、官方规范 Core 以及默认 Linux x86-64 直接后端的 ET_REL 对象。

| 指标 | 原 47 例 | 化简后 47 例 |
|---|---:|---:|
| 试用局部写法的程序 | 46 | 45 |
| UTF-8 字节 | 28,692 → 20,174 | 22,174 → 16,375 |
| 字节减少 | 29.7% | 26.2% |
| 词法单元 | 8,689 → 5,530 | 6,725 → 4,544 |
| 词法单元减少 | 36.4% | 32.4% |
| 总行数 | 964 → 1,056 | 754 → 844 |
| 字节更少、相同、更多的程序数 | 44、1、2 | 42、2、3 |
| 官方源码节点 | 3,320 | 2,514 |
| 定义到目标文件的指令区间映射 | 729 | 519 |

这里的词法单元按 `evaluate.py` 中公开的正则表达式切分。点分操作码、十进制数、标识符、箭头各计一个，其他标点逐个计数，忽略空白和注释。实验环境没有模型分词器或词表，因此无法报告模型实际 token 数、费用或推理时间。

两行组边界带来固定开销。原始 limit64 从 2,219 字节降到 1,340 字节，单条乘法 square 则从 149 字节增到 152 字节，单条常量 constant 从 158 增到 167。建议把该写法保留为可选的编辑辅助。正式引入前，还应比较真实 Agent 的首次通过率、修复轮数和模型 token 消耗。等价仅覆盖本批样例，无法由字符减少推断执行性能或安全性。

## 复验

从本目录运行，令 `CHECKOUT` 指向干净完整的 Hepta 提交 `3f622aba742181d329ff87e59e1868bad097c658`。使用 Git 和 Python 标准库。Python 3.12.16 与 3.14.10 重放所得的完整报告逐字节相同。启动前后校验固定 Git 提交、树、4,564 个文件的原始字节清单以及本工具的实现文件。不要设置 `HIA_*` 或 `HEPTA_*` 选择器。批量重放时，相邻目录需保留 `scalar-general/campaign.json` 和 `scalar-simplify/summary.json`。二者均按固定 SHA-256 核对。

```sh
python3 -I -B syntax.py --checkout "$CHECKOUT" pack weighted.hepta > example.wrap
cmp example.wrap weighted.wrap
python3 -I -B syntax.py --checkout "$CHECKOUT" expand example.wrap > original.hepta
cmp original.hepta weighted.hepta
python3 -I -B syntax.py --checkout "$CHECKOUT" map example.wrap > positions.json
cmp positions.json weighted.map.json
python3 -I -B syntax.py --checkout "$CHECKOUT" campaign > reproduced.json
cmp reproduced.json syntax.json
```

下列两条负控命令应各自返回退出码 2。第一条直接使用官方汇编器且未启用试验，第二条显式启用试验并检查重复定义。

```sh
python3 -I -B syntax.py --checkout "$CHECKOUT" official weighted.wrap
python3 -I -B syntax.py --checkout "$CHECKOUT" diagnose duplicate.wrap
```

`duplicate.wrap` 含中文注释和 CRLF。请按原字节读取，避免文本编辑器自动变更换行。`duplicate.diagnostic.json` 同时保存对原始简写文件的主定位、前次定义的关联位置和官方对展开文本的诊断。行、Unicode 字符列从 1 开始，UTF-8 字节从 0 开始，结束位置均不包含在区间内。指令节点对应整条定义，值定义、引用、字面量、操作符和组头的类型及模式另有位置。没有确切对应的节点会被拒绝。

`syntax.json` 记录所有简写、输入和输出摘要、统计数据、8 项兼容与位置正控、42 项拒绝控制。另扫描了固定提交全部 404 个受跟踪的 `.hepta` 文件，没有发现试验行标记冲突，扫描本身不证明这些文件都能通过编译。

每个案例的 `maps_zlib_base64` 先按 Base64 解码、再按 zlib 解压，可取出源码位置和官方对象映射。映射以 Core 路径为键，核对 .text 节偏移和文件偏移处的实际字节。函数序言、终结指令、ABI 包装和填充等不归属于这些算术定义。该检查仅涉及默认直接后端的可重定位对象，未将其位置套用到其他寄存器计划、链接后镜像或运行时地址。无本机代码执行，无运行或发布资格。
