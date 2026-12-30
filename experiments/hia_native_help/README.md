# 用 HIA 查询 HIA 语法

[help.hepta](help.hepta) 是 HIA v9 自身编写的离线查询程序。它提供能直接发码的 v2 例子、54 份操作码契约、前缀查询和拼写建议。完成构建后仅需一份 169,610 字节的静态 Linux x86-64 ELF。不需要 Python、网络、模型服务和额外数据库。

## 构建与第一次发码

使用可信的 4 KiB 页 Linux x86-64 环境，HIA 指向 [16 模块离线工具](../hia_dispatch_release)中的 hia，或[源码冷启动](../hia_source_bootstrap)产生的 hia-dispatch。在本目录执行以下命令。

~~~bash
set -euo pipefail
umask 077
W=$(mktemp -d)
echo '157b4221e22b411d0df81b7f4ab3eddfadf8fad10c9379257bdabfd001b5493e' "$HIA" | sha256sum -c -
"$HIA" <help.hepta >"$W/hia-help"
cd "$W"
echo 'f86203fff12703107e7d5e6f24ccb5f6d01af06bac42dcd670ed5fcc42d787b6  hia-help' | sha256sum -c -
chmod 500 hia-help
printf help | ./hia-help
printf 'find buffer.load' | ./hia-help
printf 'near int.add.warp' | ./hia-help
printf 'spec int.add.wrap' | ./hia-help
printf demo | ./hia-help | "$HIA" > demo.o
sha256sum demo.o
~~~

例子是导出 step 的 u32 环绕加一，demo.o 的 SHA-256 为 185c23a98ce94e24bb73fedf49fb1a1ec752bb1a203cd4e75b4b3c22b99ac1fa。发码操作不执行例子。

| 请求 | 输出 |
| --- | --- |
| help | JSON，含 Core 版本、书写规则、查询方法、所有操作码名和示例 |
| demo | 可直接汇编的 v2 源文 |
| spec NAME | 指定操作码的精确契约，含操作数、返回类型、属性、效果、陷阱和资源变化 |
| find PREFIX | 以指定字节开头的操作码名 JSON 数组 |
| near NAME | Levenshtein 距离最小且距离不超过 2 的所有名称，按字节序排列。无结果返回空数组 |

每次从 stdin 读一个请求到 EOF，可在末尾加一个 LF。操作码与前缀长 1 到 32，限小写 ASCII 字母、数字、下划线和点。请求格式错误或 spec 无精确匹配返回 2，不发出结果。非零状态均应丢弃输出。near 使用 33 个字节保存一行距离，不改动输入或替用户选择。拼写相近不能说明意图一致。Core 中存在的操作也可能超出目标后端支持范围。

## 来源与复核

正常构建直接读取 HIA 源码。可选的 [generate.py](generate.py) 从既有 [Agent 教学入口](../hia_agent_teach) 和 hepta.hia_opcodes 重新生成同一份 HIA，包括查询逻辑与内嵌数据。内嵌表以 32,000 字节为上限。程序要求至少 32 KiB 工作区和 4 KiB 输出区。

使用 Python 3.12 标准库在本目录运行，其中 H 为 Hepta 检出根。验证程序要求原始身份，从头再生文本，核对编译产物，逐项用 Python 完整距离矩阵与 HIA 单行距离计算对照。无需执行示例产物。

~~~bash
python3.12 -IBS verify.py "$H" "$HIA" | cmp - result.json
~~~

[实测](result.json)两台 Linux x86-64 主机的 2,246 次响应摘要一致。包含 54 个契约、318 组前缀、1,850 组近似查询、21 个拒绝、两种 help 换行及一次 demo。近似查询中有 21 组并列。该程序不做全程序类型诊断、所有权检查或优化提案，完整诊断仍由相应前端提供。
