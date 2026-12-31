# 用三对程序学习 HIA v2

先猜 `inc(255)` 会返回什么。然后在 Hepta 仓库根目录运行下列命令。使用 Python 3.11 或更新版本和本仓库的 Python 模块，本次实测版本为 3.14.4。测试时使用干净环境，不设置 `HEPTA_HIA_*`。固定示例保留 UTF-8 和 LF 原始字节。

```sh
python3 -IB experiments/hia_v2_examples/check.py --brief --x 255
python3 -IB experiments/hia_v2_examples/check.py --brief --x 0
```

`--x` 可以选择 0 到 255 的任一整数。每次都用两个版本跑完全部 256 个输入，`--brief` 只显示你选择的这一项。默认通过 VM 运行，在内存中生成并对比 Linux x86-64 ELF 对象，原生执行需要另外指定 `--native`。

| 程序 | 数学预期 | 输入 0 | 输入 127 | 输入 255 |
|---|---|---:|---:|---:|
| [inc.v2.hepta](inc.v2.hepta) | (x + 1) mod 256 | 1 | 128 | 0 |
| [dec_sat.v2.hepta](dec_sat.v2.hepta) | max(x − 1, 0) | 0 | 126 | 254 |
| [double_plus_one.v2.hepta](double_plus_one.v2.hepta) | (2x + 1) mod 256 | 1 | 255 | 255 |

## 1. 从一个字节开始

```text
hia-asm.v2 hepta.hia.program.v8 increment
fn inc(x:u8) -> (u8) effects() entry(start)
block start(*)
  one:u8 = const 1
  result:u8 = int.add.wrap(x,one) # 255 加 1 得 0
  ret(result)
end
```

第一行分别指定书写语法、Core 能力版本和程序名。第二行声明一个接收和返回 `u8` 的函数，`effects()` 表示没有声明副作用，`entry(start)` 选定入口块。`start(*)` 将形参复制到该块。每个结果有名字和类型。这里的 `wrap` 指明按 8 位回绕，因此 255 加 1 得到 0。

打开 [inc.v1.hepta](inc.v1.hepta) 对照。v1 仍可直接使用。把 v2 转成 v1 时要展开简写、处理注释并保持 Core 版本，仅替换第一行会在第 3 行失败。

| 含义 | 书写用 v2 | 规范化 v1 |
|---|---|---|
| 入口形参 | `block start(*)` | `block start(x:u8)` |
| 类型化常量 | `one:u8 = const 1` | `one:u8 = const() {"value":1}` |
| 直接调用 | `doubled:u8 = call twice(x)` | `doubled:u8 = call(x) {"function":"twice"}` |

## 2. 用分支表示饱和减法

在 [dec_sat.v2.hepta](dec_sat.v2.hepta) 中，`branch empty keep(x) lower(x)` 在条件为真时把 `x` 传给 `keep`，否则传给 `lower`。如果输入为零就直接返回，避免了零减一回绕成 255。

两个分支各声明一个块参数，分别叫 `unchanged` 与 `positive`。这两个定义要遵守函数内单赋值规则。只有入口块能用 `(*)`。试着查看使用相同参数名、忘记向分支传参的真实诊断。也可以比较 [dec_sat.v1.hepta](dec_sat.v1.hepta)。

```sh
python3 -IB experiments/hia_v2_examples/check.py --mistake duplicate
python3 -IB experiments/hia_v2_examples/check.py --mistake bad_target
```

## 3. 只导出组合函数

[double_plus_one.v2.hepta](double_plus_one.v2.hepta) 在同一个 Core v9 程序中声明 `twice` 和 `double_plus_one`。后者调用前者并加一，`exports(double_plus_one)` 只导出组合函数。检查脚本会核对导出列表。比较 [double_plus_one.v1.hepta](double_plus_one.v1.hepta) 可以看到直接调用对应的属性。前两例使用 Core v8，这一例明确选择 v9。书写语法的版本和 Core 版本分开选择。

## 4. 让 Agent 读诊断、修改副本、再检查

`--mistake` 在内存中生成一处已知改动，返回出错的原文、真实 `diagnosis`、恢复后的原文和摘要。这些错误输入只做前端检查。恢复使用已知编辑的逆操作。下表列出全部 12 个选项。

| 选项 | 核查内容 | 观察到的诊断 |
|---|---|---|
| `wrong_header`、`untyped`、`plus`、`leading_zero`、`not_entry` | 版本、类型、常量拼法、非入口简写 | `E_HIA_ASSEMBLY`，定位到整行 |
| `no_end` | 函数缺少 `end` | `E_HIA_ASSEMBLY`，只有第 7 行信息 |
| `range`、`call_type` | `u8` 写成 256、被调函数返回类型不符 | `E_HIA_TYPE`，定位到指令 |
| `spelling`、`duplicate` | 使用未定义的值、重复定义 | `E_HIA_SSA` |
| `bad_target` | 跳转缺少一个块参数 | `E_HIA_CFG` |
| `call` | 调用了不存在的函数 | `E_HIA_CALL` |

`duplicate` 的第二次定义在第 9 行第 13 列，`related` 给出第 7 行第 12 列的原定义。有些其他错误的关联位置指向操作数，例如 `call` 关联到形参 `x`。不要把所有关联位置都当成修改目标。

建议 Agent 用下面的最小流程处理自己的文本副本。这里只诊断及规范化，不运行自定义程序。可从仓库根目录以 Python 运行，先试 `const 256`，再改成 `const 2`。

```python
from pathlib import Path
from hashlib import sha256
from hepta.hia_agent_assembly import canonicalize_assembly, diagnose_assembly

path = Path("experiments/hia_v2_examples/inc.v2.hepta")
raw = path.read_bytes().replace(b"const 1", b"const 256", 1)
report = diagnose_assembly(raw, source_name=path.name, include_source_map=True)
if sha256(raw).hexdigest() != report["source_sha256"]:
    raise ValueError("source changed")
if report["accepted"]:
    print(canonicalize_assembly(raw, include_provenance=True)["source"])
else:
    print(report["diagnostic"])
```

* 记录原始字节摘要。编辑前再次核对正在处理的副本，变化就重新诊断。保留原始换行。
* 依据 `phase` 和 `code` 区分语法与 Core 校验。行、列从 1 开始，列按 Unicode 码点计数。字节区间从 0 开始，右端不含。整行诊断保留整行粒度，没有列号就不猜测。
* 通过后检查 `normalization_provenance` 和 `core_sha256`。纯格式转换要求规范 Core 字节相同。改语义后需要另外写预期，不能沿用原来的等价结论。保留原始 v2 供后续定位。

## 复验与证据边界

参考提交为 `bbe0079425dadb5cad491042700aba1f0f1d3bd1`。[check.py](check.py) 校验六份示例、HIA 展开器和三个 ELF 对象的固定摘要。下面的完整复验适用于可信 Linux x86-64 环境，要求系统 `cc` 能链接共享库，临时目录允许装载它们。系统链接器只处理已生成的目标文件。

```sh
python3 -IB experiments/hia_v2_examples/check.py --native | cmp experiments/hia_v2_examples/report.json -
```

* 对每对程序检查 v1、v2 和 v2 的 CRLF、制表符缩进、末尾无换行、前置中文注释变体。[HIA 前端](../../examples/hia_bootstrap/assembly_v2_frontend.hepta) 的 `f0` 在有界 VM 里将 v2 展开为 v1。分别用[宿主前端](../../hepta/hia_agent_assembly.py)接纳原文与展开结果，比较规范 Core 字节。规范渲染还要逐字节等于配套 v1 文件。
* HIA 展开器在 12 个错例中直接拒绝 5 个，另 7 个交给宿主前端继续检查，全部最终拒绝。比如 `const 256` 能展开，Core 仍会拒绝。脚本还检查在重复定义前增加中文注释和 CRLF 后，行号与 UTF-8 偏移是否同步移动。
* 两个语法版本共执行 1,536 次标量 VM 调用。逐对核对直接生成的 ELF 对象完全相同后，`--native` 每对只链接一个对象，执行 768 次原生调用。每个结果都与独立数学表达式逐项比较。[report.json](report.json) 中的 `output_sha256` 对应输入 0 到 255 依次产生的 256 个输出字节。
* 这覆盖了三个固定 `u8` 函数的完整输入域。脚本用到了版本相关的私有 VM 接口、宿主前端和[直接发码后端](../../hepta/hia_program_native.py)。范围不含任意程序、其他 ABI、一般性编译正确性证明或部署授权。详见[语言说明](../../docs/HIA_AGENT_ASSEMBLY.md)。
