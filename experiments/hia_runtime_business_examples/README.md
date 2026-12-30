# Runtime 非空报文与状态回读

以[前批待补清单](../hia_runtime_entry_batch/remaining.jsonl)的 667 个路径为范围。[逐例记录](events.jsonl)新增 **126 个路径、91 份不同原文**。在 Linux x86-64 下进行了 288 次原生与 Core VM 对照，包含 68 次明确的拒绝或容量控制。两轮记录逐字节一致，共核对 826,240,928 字节。按单轮计算，不重复累计。所有入口先核对原件、协议、Core、原生对象和 ABI。只用合成数据。测试既没有连接真实服务，也没有把返回的请求交给宿主执行。

| 样例范围 | 路径 | 独立核验的内容 |
| --- | ---: | --- |
| 来源映射 | 15 | 普通和索引两条查询链、独立组件、JSON 报告和堆上限 |
| 打包和链接 | 46 | 34 个字节容器、7 个镜像模板、5 个链接入口的长度、偏移和负载 |
| 状态移交 | 28 | 读请求、审计、配置和 SDK 的描述符或阶段变化 |
| RPC | 10 | 模式诊断、规范 JSON、会话 ping、回复、配置投影和准入 |
| 文本和 JSON | 19 | 结构跨度、事件、缩进、结果构造和错误文本 |
| 数值和字节操作 | 4 | 四则运算、纳秒间隔和字节折叠 |
| 策略与模拟状态 | 4 | 类型前缀、上下文策略和两份仓内测试替身 |

[剩余清单](remaining.jsonl)仍有 541 项。452 项只有通用控制，80 项只有历史空报文，6 项由工作区驱动，另有 1 项移交、1 项无参、1 项宽整数 ABI。对普通入口累计有 247 个路径取得了所选的非空样例证据。此数字包含协议中的中间步骤、测试替身及仅验证产出字节的打包器。它无法证明完整业务成功、系统调用最终成功或所有输入的正确性。工作区驱动及无参入口需要按各自的状态契约评估。

## 来源映射的预算差异

对下标 238 和 242 重用前批同一份请求字节。先在原来的 1 MiB 受管堆上重现 `E_HIA_BUDGET_HEAP`，再单独提高这两份固定原件的离线解释器堆预算，保持每例 300 万步、调用深度 128、原生启动限制和生产配置。以下峰值为本批各例的最大存活字节数，仅反映 VM 计数。

| 下标 | 新的离线堆上限 | 峰值字节 | 已观察结果 |
| ---: | ---: | ---: | --- |
| 238 | 3 MiB | 2,770,356 | 普通映射 HSRP0001 |
| 242 | 2 MiB | 1,533,696 | 中间帧 HSIX0001 |
| 247 | 原 1 MiB | 9,432 | 索引报告 HSRJ0001 |

[样例](maps.py)另用一条 `AAAA` 映射查询第 1 行第 0 列。两份报告均返回 in.ts，对索引报告还检查 /sections/0/map。238 与 242 各有截断输入拒绝。独立组件的输出与已对照过的中间帧切片相符。索引报告的中间帧从 247 的 VM 调用观察取得，另外两个报告入口的完整结果与 247 的结果一致。验证的是映射声明，没有打开任何引用文件。

## 解释范围及资源

- [报文与打包](records.py)中的打包输入是可打印标记，模板没有入口指令。只比较输出字节，不运行镜像。五个链接器的输入是核过摘要的 size.hepta 对象，另核对声明的入口、调用偏移、代码段和对齐填充。其链接产物也不运行。
- 读请求仅提供两个说明性的路径字符串，再将 123 作为合成观察值恢复状态。审计移交只观察扩容请求与初始事件，未向记录文件写入。配置模块只生成内存请求和预期描述符。RPC 的主机、目录和身份信息均为测试值。事件编码与错误文本按各自的输出契约验收。
- [大型缓冲用例](larger.py)沿用[分块比较器](../hia_scaled_entries/wire_scaled.py)。30 次调用在独立测试适配器中使用最大 17 MiB 输出、32 MiB 工作区。不提升程序堆上限。原生地址空间上限为 48 MiB 加按 4096 字节取整的回读区。完整比较两份可写区、只读输入、四段 64 字节标记、返回值和初始化报文。普通适配器比较完整两份可写区和 u32 返回值。
- 目标进程保留 CPU 2 秒、墙钟 4 秒、栈 8 MiB、16 个文件描述符、零文件写入及零 core 限制。原有 seccomp 规则仍限制为 execve、read、write、mmap、munmap、exit 和 exit_group。汇编与 Python 主机进程沿用前批限制。所有测试限定为固定原件的已核验算术和内存代码，未提供任意代码运行能力。

## 复验

沿用[前批步骤](../hia_runtime_entry_batch/README.md)的 H、R、W、F、SEED、LEDGER。H 为可信 [Hepta 91abfa71](https://github.com/TrillionniumFoundation/Hepta/tree/91abfa71) 检出，R 为 [hepta-runtime 27536d0](https://github.com/TrillionniumFoundation/hepta-runtime/tree/27536d056f1e61517b6e3a02358461c034c149f6)。F 指向前两批中的 hia_runtime_entries，B 指向 hia_runtime_entry_batch，D 为本目录。使用可信 Linux x86-64 及私有可执行目录。SEED 摘要是 `801f1099dc08ff2b0aa14096f44d7746830742720cd109782bf20c1bd176376e`，分发程序摘要是 `157b4221e22b411d0df81b7f4ab3eddfadf8fad10c9379257bdabfd001b5493e`。

```bash
set -euo pipefail
umask 077
T=$(mktemp -d)
opts=(--root "$H" --runtime "$R" --first "$F" --second "$B" --ledger "$LEDGER"
      --scratch "$T" --compiler "$SEED" --dispatch "$W/hia-linux-x86_64/hia")
timeout 1120s python3 -IB "$D/business.py" "${opts[@]}" > "$T/events.jsonl"
cmp "$T/events.jsonl" "$D/events.jsonl"
checks=(--prior "$B/remaining.jsonl" --ledger "$LEDGER" --records "$T/events.jsonl")
python3 -IB "$D/review.py" "${checks[@]}" | cmp - "$D/summary.json"
python3 -IB "$D/review.py" "${checks[@]}" --remaining | cmp - "$D/remaining.jsonl"
python3 -IB "$D/test_business.py"
```

只检查已有记录时，将 checks 中 --records 的路径改为 "$D/events.jsonl"。复核工具验证归档摘要和各路径来源，重算范围及待补清单。六项数据测试不启动 HIA 程序。
