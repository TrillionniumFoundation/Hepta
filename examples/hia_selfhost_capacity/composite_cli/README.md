# 单命令从复合类型 JSON 生成 x86-64 ELF 对象

[入口](entry.hia.inc)把原有[复合处理程序](../fold/README.md)、[多函数解包器](../multi/README.md)和[原生编译器](../inputs/README.md)中的 Core 检查器、汇编渲染器和小程序发射器接入同一个 Linux x86-64 映像。该实验只接受已独立核验的受限复合输入。单次转换使用一个 HIA 程序。其输入为原始复合 JSON，标准输出为可重定位对象。

```bash
set -euo pipefail
env -i PATH= "$D/composite" < examples/hia_program/cooperative_task.hepta > task.o
```

## 数据和复核范围

HIA 控制器在内存中产生原有中间流。入口前置一个 P 字节，交给解包器，取得完整 primitive Core。下一步先检查 primitive Core，再渲染、直接发射。中间流加前缀、解包后的 JSON、小程序后端接收的汇编及最终输出各自不得超过 1 MiB。发射器使用 3 MiB 专用工作区。大的 Core 检查器另外申请 256 MiB 和 64 MiB 加 4 KiB 的工作区，部署前应独立评估内存需求。

[HIA 准备程序](prepare.hepta)给控制器和解包器的定义及调用统一加名前缀，从编译器提取 268 个函数，并为[共享工具](../fold/fold.hepta)绑定本次输入长度和替换计数。[显式计划](aliases.list)合并 37 组重复助手并重写 486 处调用，留下 231 个导入函数。加上控制器 497 个、解包器 13 个和入口 2 个，完整程序有 743 个函数。

| 产物 | 字节 | SHA-256 |
| --- | ---: | --- |
| composite.hepta | 2,488,304 | `dd741bc63b05b43b70cd243e101ac1791a27a392868d51cc6fe046e7ba2ad711` |
| composite.json | 6,107,751 | `a0076060f00f29b4a16b7fc9e69e3917b669fda080f05d7762b830bc73c112fb` |
| composite | 3,167,493 | `0580cbe2f872fe3bde0ad660356b4e96ae4bbfe4b523cfc9871dbfc7035307e7` |

[固定的五份原始复合程序](../multi/plans.list)输出与分阶段处理逐字节相同，products.sha256 的摘要为 `19a50026a36fb9996a49d6fe6ec33a6022a4506ce611800bc6220de829b06bc5`。对任意复合输入，完整原始类型和 schema 规则仍需独立检查。[核验脚本](check.py)在原文和展开后的 Core 上分别执行原始规则，检查重排、改名、错误符号与类型案例，并核对完整合并程序的函数体、导入闭包和替换证明。原公开容量和发布规则保持不变。这些检查不能推导任意机器代码的完整语义精化。

## 复现

在干净的 [12e3f4f](https://github.com/TrillionniumFoundation/Hepta/commit/12e3f4f69129d92593fc5a3c87b5bb4a3cd3e992) 源码根目录执行。S 为本目录。I、F、M 分别是 inputs、fold、multi 的构建目录，M 下应有 borrowed.out/unpack.hepta。P 为 [63dedc1](https://github.com/TrillionniumFoundation/Hepta/commit/63dedc1fc604fa67689e3f9a2f886557629d824b) 的 examples/hia_selfhost_capacity。D 是工作区外尚不存在的新目录。

```bash
set -euo pipefail
bash "$S/rebuild.sh" "$I" "$F" "$M" . "$D"
python3 -IB "$S/check.py" "$D" "$P" "$S/../fold/check.py"
```

[五份复合程序的对象对照及独立检查记录](evidence.json)
