# 逐文件原生构建记录

审计对象为 [47b4604](https://github.com/TrillionniumFoundation/Hepta/commit/47b4604ace857f726c42e679b1e7b8ff871d4439)。[清单](inventory-47b4604.json)核对全部 7,518 条路径的 Git blob、文件类型及权限，累计 230,813,137 字节。220 个作者输入和 2,197 个支持输入的摘要均相同。该快照包含 476 份 v1、44 份 v2 和 56 份 Core JSON。另在同一干净工作树执行 make check 及 [MCP 两会话试验](../hia_portable_agent/LOOP_MCP.md)，MCP 输出与仓内记录逐字节相同。

以下数字仅计入受 Git 跟踪的 .hepta 文件。测试、样例、基准和历史输入全部保留。片段、生成中间文件与其他语言实现均不进入分母。这里用更新的汇编器核验指定快照。它们不都在这个输入快照中。

| 请求方式 | 文件 | 发射次数 | 约束 |
|---|---:|---:|---|
| 原样标准输入 | 529 | 529 | 汇编器直接处理文本或 Core JSON |
| 显式导出 | 18 | 18 | 增加 exports(...) 选择行 |
| 借用参数入口 | 12 | 17 | 调用方指明约定和名称，部分文件测试两个入口 |
| 受限递归 | 3 | 6 | 各用 F 和 O 两种标签，普通入口拒绝 |
| 早期版本转换 | 9 | 9 | 明确要求 upgrade-v6，并按需声明导出 |
| 复合类型命令 | 5 | 5 | 原文交给独立 composite，原始类型规则仍需外部检查 |
| 合计 | 576 | 584 | 每个输入至少一次成功发射 |

[逐项记录](matrix-47b4604.json)含路径、原文摘要、语法、无前缀时 versions 命令的返回码、最终路由、请求前缀和每份输出摘要。原输入直接返回 0 的有 529 份，返回 2 的有 47 份。后者按特定约定重新提交或转到复合命令。专用路径还与先前记录的期望字节摘要逐项比对。原样路径记录了本次真实输出，供独立环境比较。不能据此声称所有输出都已运行、语义正确或可部署。

## 复现

准备 [versions](../../examples/hia_selfhost_capacity/versions/README.md) 的 second/compiler 和 [composite_cli](../../examples/hia_selfhost_capacity/composite_cli/README.md) 的 composite。V 与 C 指向这两个可执行文件的绝对路径。脚本钉住两者的摘要。A 是含此页的完整目录，SOURCE 为上述输入快照的干净 Linux 检出，按 Git 的普通和可执行模式保留文件权限。输出目录在工作树外。

```bash
set -eu
T=$(mktemp -d)
cd "$SOURCE"
python3 -IB "$A/inventory.py" "$SOURCE" > "$T/inventory"
cmp "$T/inventory" "$A/inventory-47b4604.json"
python3 -IB "$A/matrix.py" "$V" "$C" > "$T/products"
cmp "$T/products" "$A/matrix-47b4604.json"
```

本记录创建后新增的 HIA 文件需另行核验。不要把当前分支文件数直接用作此回归的分母。

## 扩展到 583 份源码

[第二份清单](inventory-a3b05d1.json)绑定 [a3b05d1](https://github.com/TrillionniumFoundation/Hepta/commit/a3b05d17d91020620cb13b0b07c62a414d56752e) 的 7,589 条路径与 231,555,758 字节。原有 576 份 HIA 输入逐件复核。其余 [七份新输入](additional-a3b05d1.json)分别用 X、unified 和 elaborate 实际发射，三者在每项上的结果相同。新清单含 478 份 v1、49 份 v2 和 56 份 JSON。

使用同一份完整清单分别检验[返回借用版](origins-a3b05d1.json)和[部分声明版](declarations-a3b05d1.json)。两个原生命令各自复现 591 份产物和原有拒绝对照。536 份可直接发射。其余 47 份仍须选择约定的显式入口。这个阶段未执行清单中所有输出。

A 为本目录的绝对路径，SOURCE 为上述 a3b05d1 的干净检出。R 和 D 分别指向 origins 和 declarations 的独立构建目录。

```bash
set -eu
T=$(mktemp -d)
cd "$SOURCE"
python3 -IB "$A/inventory.py" "$SOURCE" > "$T/inventory"
cmp "$T/inventory" "$A/inventory-a3b05d1.json"
python3 -IB "$A/single.py" "$R/second/compiler" > "$T/first"
python3 -IB "$A/single.py" "$D/second/compiler" > "$T/second"
cmp "$T/first" "$A/origins-a3b05d1.json"
cmp "$T/second" "$A/declarations-a3b05d1.json"
```
