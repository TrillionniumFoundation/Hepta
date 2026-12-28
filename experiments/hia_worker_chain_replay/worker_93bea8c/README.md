# 93bea8c 重新自举和执行

固定[词法器及种子入口更新](https://github.com/TrillionniumFoundation/Hepta/tree/93bea8ccc50e7114404e6299920811e754cd39bd)与[独立冷构建](../../hia_pair_select8/generation_replay/cold-lex.json)。在 Linux x86-64 重新生成 M0 到 M3、安装模块、组合原生 Core 和私有 JSON。

| 证据 | 实测范围 |
| --- | --- |
| [Worker 和后继编译器](replay.json) | M0 38 次原生调用，代际与控制共 175 次，安装 16 次，三个受控中断后均成功恢复。3 个 Core 及 5 个 JSON/Core 原生用例。两种包各通过 2 个正例和 12 个拒绝用例。Worker 的 73 个进程、71 次工具调用及 19 项检查通过。核对 534 份本地文件。 |
| [M3 消费](pairs.json) | M3 编译九个组件，实测 192 个 x86-64 程序，192 个 ARM64 模拟退出请求。 |
| [原生前端](b3-front.json)和[静态输出](b3-static.json) | 按键重核所有 12 个组合的 36 份源码。两轮完整的 Worker 后继编译器复验逐字节一致。 |

普通 Worker 发布的 629,272 字节对象只有 8 个标量导出。它本身保持未执行。三个独立重建件与其完全一致。[正式 CLI 的受限模式](../../../docs/HIA_PUBLIC_F0.md)使用这批原始 M3 安装选择器，显式发射另一种 628,688 字节的编译器对象，只公开 f0。

## 重现

[prepare.py](prepare.py) 先核对历史驱动摘要，替换版本与输入摘要。首次执行时，子进程内的 Git 检查无法新建并行 lstat 线程。将该检查限定为单线程后，完整重跑两次。工作树、树摘要、清单、进程和原始输入检查保持有效。

```bash
D=$(mktemp -d)/drivers
python3 -I -S -B prepare.py "$D"
```

完整重建沿用[上一轮命令](../worker_8476/README.md)，将 D 指向上面生成的目录，受测检出 ROOT 和 head 均改用 93bea8ccc50e7114404e6299920811e754cd39bd。使用自己的原始冷报告、摘要和工作目录。以 OUT 下的 replay.json 为准，终端只输出其摘要。归档中的 16 个变异负例绑定当次冷报告，不能用汇总代替新生成的原始文件。
