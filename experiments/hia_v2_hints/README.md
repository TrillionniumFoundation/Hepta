# HIA 源码诊断与单处修订预览

Agent 可以把出错的 HIA 原文交给 [hints.py](hints.py)。工具先保留原始诊断，再单独标出可核查的文本位置。若能构造一处候选改动，就用仓库现有前端检查完整候选。工具只读标准输入、写标准输出，不改文件、不生成目标代码、不执行 HIA。

## 先试两次

在 Hepta 仓库根目录使用 Python 3.11 或更新版本，保留干净的宿主前端配置，不设置 `HEPTA_HIA_*`。第一条命令给出数字拼写错误，第二条命令把写错函数名的 v2 程序与一份正确的 v1 程序配对。

```sh
d=experiments/hia_v2_hints
python3 -IB "$d/check.py" --sample literal | python3 -IB "$d/hints.py" --show-source
python3 -IB "$d/check.py" --sample call | python3 -IB "$d/hints.py" --pair --show-source
```

第一例的 `+007` 预览为 `7`，同行注释里的 `+007` 保持原状。第二例在对应调用节点把 `steq` 恢复成 `step`。改动后完整程序的规范 Core 字节必须与给定参考程序相同。替换函数名不会把 v2 源文件改写为 v1。

处理自己的源文件时直接将 UTF-8 原始字节送到标准输入。Agent 已经有文档快照摘要时，传入 `--expect` 加 64 位小写十六进制 SHA-256。对照方式用 `--pair` 接收仅含 `source` 和 `reference` 两个字符串字段的 JSON 对象。两者分别限 1 MiB。对照模式的摘要绑定解码后各自的 UTF-8 原文。保留换行，不要让文本读取器改写 CRLF。

```sh
python3 -IB experiments/hia_v2_hints/hints.py < input.hepta
```

默认只返回编辑区间、原词、替换文本和摘要。`--show-source` 额外返回完整候选文本。CLI 参数或请求形状错误退出 2。摘要过期也退出 2 并返回 `stale`。其他正常完成的诊断请求退出 0，调用者必须读 `status` 判断结果。

## Agent 如何读结果

* 顶层 `source_sha256` 绑定原文。`report` 是 [diagnose_assembly](../../hepta/hia_agent_assembly.py) 的原始响应，包含原拒绝位置和关联范围。即使返回修订预览，原文的 `report.accepted` 仍是 `false`。
* `hint.target` 指定建议核查或修改的原文范围，独立于正式诊断位置。`line` 和 `column` 从 1 开始，列按 Unicode 码点计数。`byte_column` 也从 1 开始，按 UTF-8 字节计数。`byte_start`、`byte_end` 是从 0 开始的绝对字节位置，右端不包含在内。起止位置相同表示插入。制表符占一个码点，CRLF 占两个字节。
* `preview.old`、`preview.new` 只涉及这一处。`preview.source_sha256` 绑定替换后的整份文本，`preview.core_sha256` 绑定候选规范 Core。没有提供参考程序时，`reference_core_bytes_equal` 为 `null`。这时仅确认候选获前端接纳，错误原文没有已验证的 Core 可供等价比较。
* 展示修订前，重新核对当前原文摘要与区间原词。字节发生变化就丢弃旧建议。由作者明确选择是否采用。采纳后重新诊断整份文本，不将提示当作运行授权。

| 状态 | 含义 |
|---|---|
| `accepted` | 原文已经通过，不做编辑或参考比对 |
| `preview` | 单处候选通过完整接纳，有参考时还通过规范 Core 逐字节比对 |
| `hint` | 提供核查位置与建议，保留原文 |
| `unknown` | 没有足够依据，保留原始诊断 |
| `stale` | 原文摘要变化，未调用前端 |
| `invalid_reference` | 参考程序未通过接纳 |
| `candidate_rejected`、`different_core` | 候选仍有错误或与参考程序不同，不返回候选 |

无需参考程序即可预览部分常量拼法、末尾分号、`return` 到 `ret`、函数末尾缺 `end`、v1 中单处混用 v2 简写。类型缺失、变量或被调函数拼错、块参数、跳转实参、返回值等改动只在有合格参考且符合局部规则时才会给出预览。超范围常量不自动截断。没有通用的类型推断、猜测改名、跨行重排或多错误修复。

## 复验

```sh
python3 -IB experiments/hia_v2_hints/check.py | cmp experiments/hia_v2_hints/report.json -
```

参考提交为 `bbe0079425dadb5cad491042700aba1f0f1d3bd1`。[check.py](check.py) 只检查源文和规范 Core。CLI 回归只在子进程中运行固定的 Python 诊断工具。完整 [report.json](report.json) 保存了规则、区间与历史用例编号。区间数组依次记录行号、码点列、字节列、起始字节、结束字节。

* 23 个新修订用例全部还原预期源文的每个字节并匹配参考 Core。其中 12 个无参考也能给出预览，另 11 个需要参考。另有 14 个不返回预览的用例及 5 项 CLI 检查。
* 覆盖 UTF-8 多字节空白、中文和表情注释、TAB、混合 LF 和 CRLF、无末尾换行、JSON 字符串中的 `#`、转义键和重复名称。第一个回归用例的数字从第 6 行第 19 个码点、第 21 个字节开始，对应绝对区间 `[177,181)`。
* 仓库原有 [36 条定位夹具](../../tests/fixtures/hia_source_locations/cases.json) 的正式诊断全部保持不变。无参考时 22 条给出核查提示，其余 14 条保留原诊断。有参考时 28 条给出通过复验的预览，其余 8 条不提供修订。参考来自夹具已知正确答案，这些数字不能作为无提示修复成功率。

## 合入正式前端时的边界

已有 [hia_source_locations](../../tools/hia_source_locations.py) 提供摘要绑定的定位投影，已有 [edit_query](../../hepta/hia_edit_query.py) 和 [edit_batch](../../hepta/hia_edit_batch.py) 面向已接纳 Core。这里补充拒绝原文上的局部修订预览，使用解析器原有位置节点和代码，不从错误消息字符串提取名字，不把失败的解析树当作已接纳 Core。

建议先作为可选的独立响应交付，保持正式诊断 v1 的字段、原始范围和默认开销不变。宿主实现可直接复用第一次失败时捕获的语法标记与结构路径，替代本实验为取位置进行的私有解析调用。候选始终走完整的公共接纳路径，禁止递归生成提示。保留来源摘要、单次候选上限、独立参考比对和无权限语义。原生前端若缺少同等位置证据，就返回原诊断。本文只覆盖固定版本宿主前端，不声称原生工具或生产接口已经支持预览。
