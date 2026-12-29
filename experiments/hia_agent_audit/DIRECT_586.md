# 用一个 HIA 工具重放 611 份源码

[固定树 586d7e1](SNAPSHOT_586.md)的 611 份 .hepta 输入和 [FRAMES](../../examples/hia_selfhost_capacity/frames/README.md) 的一个独立映像即可完成此处的前端及对象重放。运行所需工具为 Linux x86-64、Bash、GNU 常用命令和 awk，运行中不需要 Python、外部汇编器或链接器。[独立映像的初始种子](SEED_X64.md)还可以从三个文本文件重建。

| 主机 | 输入 | 不加前缀 | 保留的原始拒绝 | 匹配的产物 | 不同摘要 | 产物总字节 |
|---|---:|---:|---:|---:|---:|---:|
| AMD Ryzen AI Max+ 395 | 611 | 562 | 49 | 620 | 613 | 83,880,707 |
| Intel Xeon Platinum 8573C | 611 | 562 | 49 | 620 | 613 | 83,880,707 |

两台主机各使用同一 SHA-256 的普通 FRAMES 命令，结果[摘要](direct-586.log)相同。Ryzen 使用与固定 Git 树相符的工作区，Xeon 使用核对过的 611 份输入副本。枚举文件名前后各一次，检查全部源码身份，实测并保留[49 项初始拒绝](direct-586.refused)。依据已记录的请求形式，分别选择 18 个导出、12 个借用、3 个 HBR1、9 个历史升级、5 个复合、2 个附加入口文件。一个文件可能对应多个产品。逐一核对退出码、标准错误为空和完整字节的 SHA-256，记录[每个产物的大小和摘要](direct-586.receipts)。每台共 669 次 FRAMES 命令。

[计划](products.plan)由旧记录编成固定数据，不推测作者意图。列为路径、源摘要、语法、裸输入状态、路由、从零开始的产品序号、前缀、后缀和预期摘要。前后缀使用 Base64，空串标作短横线。计划不包含生成物字节。编译程序单独校验，未执行输出产品。这一重放没有额外运行[原 Python 重放](single.py)中的 74 个历史拒绝控制。

## 重放

取一个只含此固定语料的树 ROOT，可以直接使用原始 586d7e1 检出。C 为普通版 second/compiler，D 为本文所在目录。运行会在全新目录内保留摘要和最后一个产物。

```bash
set -euo pipefail
T=$(mktemp -d)
bash "$D/replay_586.sh" "$ROOT" "$C" "$T/check" >"$T/log"
cmp "$D/direct-586.log" "$T/log"
cmp "$D/direct-586.receipts" "$T/check/receipts"
cmp "$D/direct-586.refused" "$T/check/refused"
```

可选的独立步骤从已发布的矩阵和增量记录重建计划，只在这一步使用 Python。

```bash
python3 -IB "$D/emit_plan.py" > "$T/plan"
cmp "$D/products.plan" "$T/plan"
```

两台主机复用同一个编译器实现。固定输入的复现不涵盖所有合法程序、运行时语义、硬件差异或跨操作系统部署。该实验没有变更主线默认入口。
