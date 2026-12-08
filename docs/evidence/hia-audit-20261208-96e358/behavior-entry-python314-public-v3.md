# 当前行为入口与历史协议的 Python 3.14 有限域复验（公开 v3）

## 结论与范围

本轮封存的 **611 个完整源码快照成员**全部保持执行前后字节与模式一致。两个原始 CLI 协议、6 个裸入口方法、51 个来源控制和22 个保留行为控制全部通过，零跳过。运行时最终状态为 `succeeded`，退出码0，无超时，输出完整并已持久化，日志无截断。

这是当前入口的来源守护和**显式历史 reference/VM 协议**资格。准备阶段只做完整文件的逆向与正向数据校验，不执行前身产品代码；历史方法在明确的私有数据视图中按原协议执行。它不等于当前完整 Service 语义、原生整栈、安装发行物或最终完整仓库资格。

## 文件计数口径（v3 澄清）

文件数量有两个层次：构建器的显式 `INPUTS` 清单，以及运行器封存并逐项核对的完整源码快照。这些数量都不是测试方法数，也不是完整仓库的文件总数。

| 对象 | 构建器字面 `INPUTS` | 补充源码文件 | 完整快照成员 | 本轮资格 |
| --- | ---: | ---: | ---: | --- |
| 实际执行的旧快照 | 598 个唯一文件 | 13 | 611 | 本报告记录的有限域已通过 |
| 当前已复读的构建器与另行声明的快照范围 | 600 个唯一文件 | 同一组 13 | 613 | 不继承 611 的通过结果 |

原运行中的构建器为 32,565 字节，SHA-256 `ce65e82aef49cbaacd7cc1cc9b2330c2a740b3338805c493ed0c79f60b61b6b2`。其 598 个显式输入全部出现在原 `transfer.json` 的 611 项来源映射中，没有漏项。当前复读的构建器为 32,666 字节，SHA-256 `f3f3b775053fb98bc20746bca14068c793b15083e21b893c08b025b19732e6d5`；它保留原 598 项顺序，只追加以下两项：

- `tools/hia_merge_source_history.py`
- `tests/fixtures/hia_merge_source_predecessors_v1.json`

原快照额外封存的 13 项是测试辅助、控制文件和相关工具，完整名单如下：

- `tests/fixtures/hia_bootstrap_observer_metadata_successor_v1.json`
- `tests/hia_bootstrap_caller_predecessors.py`
- `tests/hia_bootstrap_observer_recovery_history.py`
- `tests/hia_native_transport_worker_successor.py`
- `tests/hia_store_delivery_successor.py`
- `tests/hia_store_source_history.py`
- `tests/test_hia_bootstrap_generator_frame_lifetime.py`
- `tests/test_hia_bootstrap_observer_exception_retention.py`
- `tests/test_hia_bootstrap_observer_recovery_history.py`
- `tests/test_hia_bootstrap_observer_source_custody.py`
- `tests/test_hia_program_runtime_opcode_membership.py`
- `tools/generate_hia_execution_budget.py`
- `tools/qualify_hia_fixed_word_access.py`

因此，实际运行的计数关系是 **598 + 13 = 611**；另行声明的较新范围是 **600 + 13 = 613**。613 只说明这个范围的成员数，不能代替较新源码的逐文件身份，也不能代表最终完整仓库。原归档共有 612 个普通文件成员，其中 611 个位于 `source/`，另一个是传输元数据 `transfer.json`，后者不计入源码分母。

本次复读的原 `transfer.json` 为 87,375 字节，SHA-256 `a2f2ddadfe2a3b79e05a3520abb188c01138020f77b5d83b44b17d4a010ed976`；它内部来源映射的原规范化字节数与 SHA-256 仍见下文。v2 报告中的“builder 声明 613 输入”表述不精确，现由本节澄清。**v2 原件保留；611 原执行记录、全部结果、分母、失败与 unknown 状态均未改变。** 本次只读既有文件并整理说明，没有修改源码、运行二进制或新增资格/性能实验。

## 实际执行结果

| 执行组 | 实际方法数 | 结果 | 外层耗时 |
| --- | ---: | --- | ---: |
| 原 imports CLI | 3 | PASS，零跳过 | 1.239 秒 |
| 原 verification-source CLI | 3 | PASS，零跳过 | 334.300 秒 |
| 原裸入口重放 | 6 | PASS，零跳过 | 337.804 秒 |
| 来源与元数据控制 | 51 | PASS，零跳过 | 55.105 秒 |
| 保留行为入口控制 | 22 | PASS，零跳过 | 32.218 秒 |

两个 CLI 与裸入口组重复执行相同的原六个方法，因此不把这些重复运行计作新增唯一测试。来源51组为原13+8+14、discovery11以及当前行为入口5；保留行为22组为原7+7+8。

VM 与未选择后端分别执行185案例；每条路径先执行两次原始基线。六份实际 `observations.jsonl` 经独立文件哈希校验，均为647,974字节，SHA-256一致：

`4150e4da2d74e4caab07696c227fd43c1fa9d2bc922a6b74e33645144baab66b`

两份候选报告均为185案例、零差异。VM报告记载32,572次 VM 入口，保留 body 调用为0；这里明确是 VM 路径，不能据此宣称新增原生机器码资格。

## 来源身份

运行环境为 CPython3.14.4、Linux x86-64；固定依赖为 z3-solver4.15.4.0 与 jsonschema4.26.0。

- 611 项快照来源映射：87,078字节，SHA-256 `9c94f019010c3b6f0c4ffe5b5da9b25f9bf3b022ed561f931054e1af4320d89b`。
- 完整传输归档：3,131,999字节，SHA-256 `ab753f9ab1169eb9411e1596417f30ab0cb61fa0d5d4d4ab80d426ee1f28b3d0`。
- v2 reader：`6d88a1b56f15658a751f9ba68fcdb03ca69cd8b2f9252c4bc317073d0da48235`。
- v2三成员关系：`fc0d2e7ef7b4615354ccc8504f47222960ce487675841f9dce133d16edadaa63`。
- 原v1关系保持：`fb389368d540e1ee59fdbd260cbcc8b16c08abca04f68b0c3737b8519c09bb1c`。
- 最终 campaign：7,810字节，SHA-256 `eaa99bc076b62d0190cf692a507fe5cd48a434afb9604235e320894d5f335761`。

v2关系完整绑定 Service、Bootstrap adapter 与裸测试 preparer。新负控会同时修改真实文件以及捕获值、initial、rows元数据，并验证已知端点不能被重新标记为合法来源。原固定 reader、旧 fixture、旧 pin、原方法断言和原预算保持。

## 保留的失败与未知状态

不完整609文件副本曾实际执行29个方法并在两处类初始化发生错误，原因是漏列两项真实导入依赖；该失败及已中止的传输保留，未记为完整51项通过。

先前 CPython3.12.16 的 verification-source 为1通过、2错误，裸六方法为4通过、2失败。其 VM185 有106案例不等、406字段差异，均为结束阶段 `*.delete` 事件名称或顺序。原始两次基线各185案例、零差异。断言与观察范围没有为通过而删改。由于主机与解释器同时不同，本轮结果不能证明解释器版本是唯一原因，也不声称所有 Python 版本兼容。

首次远端启动 `1a25536b5cc-e37d-1bbf3` 的历史执行结果仍为 unknown。正式 `process_retire_unobserved` 接口确认建立不可变的原身份启动 fence 后，才在独立v2输出中启动本轮任务 `1a25538f876-e37d-1bc25`。该操作没有证明历史副作用不存在，也没有把旧记录改成“从未执行”。

## 重连后的证据可用性

执行器重连后，旧本地 `/` 与 `/tmp` 内的任务临时路径已不存在。先前 Python 3.12 与不完整609副本的失败，保留的是已观察结果和 SHA-256 记录；不宣称那些旧本地 raw 日志当前仍可下载。**本轮 Python 3.14 的完整 raw、六份子报告、观察文件与611源码归档已经独立保存在远端**，不依赖这些本地临时目录。

## 后续必须保持的资格边界

当前构建器有 600 个唯一的字面 INPUTS；加上原 13 个补充文件才构成另行声明的 613 文件范围。该范围与最终完整仓库都没有获得本轮 611 快照的资格。最终 source、cold 构造、安装产品与原完整门禁仍需按精确身份重新验证。本报告不赋予 fresh cold、当前完整 Service、原生整栈、新增机器码语义证明或全平台资格。

详细分组哈希和保留失败口径见同名 JSON。原始完整报告、命令参数与 raw 日志保存在本轮独立验证输出中。

## 版本与原件身份

本说明仅修正文件清单与快照两个层次的计数用语。保留的公开 v2 JSON 为 13,362 字节，SHA-256 `18a3b30c58de414350c24691be4c71754fe0b9aae3894d1049936a4dc9908525`；v2 Markdown 为 4,855 字节，SHA-256 `36b7839b5ac7b848764d3855196137fd824462bc2ecc0db5f50cfa70ccfb1a51`。
