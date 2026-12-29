# 统一子进程边界的 HIA、C++ 和 Rust 排版试验

冻结 [对照资格脚本](pretty_controls.py) 的 Git blob `2b54f5c57d43a6e93dfd9cf7806b8d10b5fde406`、[时序脚本](time_pretty_controls.py) 的 Git blob `0d2a0f58af65a052f951a55bd48f416d9a80340d` 和 `pretty-control-qualified.json` 的 SHA-256 `65bb4d28500ff13be7ae0eea7e8ebe925200265507dec0843d4929a54604de25`。沿用 [前一试验](PRETTY_CLI_PROTOCOL.md) 的语义、输入和 16 KiB 门槛，以新种子 721401、721402 重新测量。两轮是同机同数据的次序复核。

## 比较对象

[HIA](pretty_core.hepta)、[G++ 与 Clang++](pretty_core.cc)、[Rust](pretty_core.rs) 都把上一步已验证的紧凑 Core JSON 排版成精确的 UTF-8 标准输出。每次调用前都完整执行同一读取和准入。缓存仅复用上一份展示结果，命中条件是新验证的规范内容完全相等。没有修改 CLI、发布路径或服务。

四个静态 ELF 均从已校验映像创建密封文件描述符。每次实际排版都启动新进程，以相同管道输入、输出、退出码约定、空 PATH 和等待边界运行。C++ 与 Rust 共用 [C 标准输入输出适配器](pretty_main.c)，优化等级 3，针对宿主 CPU 编译，使用 GCC 静态链接。HIA 用固定 X 的内置适配器。可执行文件大小、运行库初始化、编译器与读写细节仍有不同。未将进程耗时解释成纯循环时间。

除原 Python 和免重排加上一份缓存的 Python，对每个原生引擎各测以下两路，共十路。

- always 每次均启动子进程。
- context 重复内容复用展示字节。更新后不足 16 KiB 使用 Python，其他合格内容交给对应子进程。四个引擎在每个会话必须有相同的实际启动、复用和 Python 分支次数。

## 观察设计

同一 CPU 1、Ryzen AI MAX+ 395、Linux x86-64 和 CLOCK_MONOTONIC_RAW。先核验固定工具和资格记录，再逐个构建、密封和绑定映像。第一轮按 G++、HIA、Rust、Clang++ 的顺序构建，第二轮逆序。各外部版本独立编译适配器。关闭按各轮构建逆序。工具清点、预检、夹具准备计入整轮时间，单个部署账本只包含相关产品费用。没有在线模型调用，外部模型生成、审查、资格认证与生产部署成本未知。

每轮先取 32 个四路平衡观测，用小对象 `{"table":[]}` 观察启动及管道等固定成本的量级。只展示中位数，不从实际调用扣除。正式比较用十路 Williams 顺序，每 10 行平衡位置与相邻关系。每轮 800 次完整读取和验证，全部展示字节必须与未改动的 CLI 相同。

normalize 和 import-assembly 各测三个会话。same 在 10 次准入中重复同一个输入。rotating 用 20 次准入轮换四个程序。changes 的 10 个程序有不同的合法模块名。计时到完整标准输出字节可用，包含缓存管理和分支开销，不含父 Python 启动、参数解析及终端打印。排版子区间独立记录。

## 四种费用口径

差额始终用相应外部实现耗时减去 HIA 耗时。每个独立会话的适用费用全额入账。另报六个会话共享一次启动的合并值。首次请求、强制每次启动及重复输入单列。

| 字段 | 费用 |
| --- | --- |
| warm | 双方已有密封映像，仍支付每次实际启动、管道、缓存及选择时间 |
| ready_images | 双方有映像字节，各自再支付校验映像、密封、绑定和关闭 |
| cold_both | 双方都从源码开始，各付完整构建及映像准备费 |
| cold_hia_only | 外部版本已就绪，只有 HIA 需要从源码重建 |

## 预先判据

对每一项，两个种子均须在 changes 与 rotating 的两种动作、三家强对照共 12 项中逐项严格为正。全部使用 context 对 context。其余数据不能替代主比较。

- `warm_display_pass` 检验已有映像的排版阶段。
- `warm_action_pass` 检验已有映像的完整动作本体。
- `source_cold_pass` 检验双方各自从源码构建的完整动作本体。
- `installed_pass` 检验只有 HIA 冷启动时的完整动作本体。

出现输出、身份、调度、缓存分支或计费不符即退出。观察到 CPU 变化使该轮判据失败。保留全部损失。回放重建夹具、顺序、分支和费用，不重新取得历史时钟。

```bash
taskset -c 1 "$P" -IB pretty_controls.py --source-root "$M" --compiler "$X" --rustc "$R" > pretty-control-qualified.json
taskset -c 1 "$P" -IB pretty_controls.py --source-root "$M" --rustc "$R" --replay pretty-control-qualified.json | cmp - pretty-control-qualified.json
for seed in 721401 721402
do
  taskset -c 1 "$P" -IB time_pretty_controls.py --source-root "$M" --compiler "$X" --rustc "$R" --seed "$seed" > "pretty-match-$seed.json" || exit 1
  taskset -c 1 "$P" -IB time_pretty_controls.py --source-root "$M" --rustc "$R" --replay "pretty-match-$seed.json" > "pretty-match-$seed.score.json" || exit 1
done
```
