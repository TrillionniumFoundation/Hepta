# 字符串读取和单次预检的对照协议

[前一轮](PRETTY_SINGLE.md)改善了晚期拒绝，普通输入相对更早的紧凑扫描却超过了 5% 的额外成本上限。本轮在固定语法、选择器和 HIA 展示产品下，试验使用 CPython 标准库已有的字符串词法扫描器。同时调整空白判断和容器分隔符路径。本试验检验合并效果，不将全部变化归于一个函数。

| 固定项 | 身份 |
| --- | --- |
| [候选](pretty_intake_strings.py) Git blob | `9f33797f4041d9c8599a0beb8cc98161a48b505e` |
| [资格](check_pretty_strings.py) Git blob | `2441c246efcb4719ea437ae2c988d5e1dfa4fe86` |
| [资格收据](pretty-strings-qualified.json) SHA-256 | `3a499b243dbae37edac13fb2910a765b4090560e8c5f98da3e2cae621fa02954` |
| [计时](time_pretty_strings.py) Git blob | `36ce1b0df9fe62e0c991b98aceb3a30735c8827a` |

## 正确性范围

只在隔离的 CPython 单线程进程、原始参考预检、明确的预算内 ASCII 路径上试验。未修改工具默认行为。语法栈依然对每个值先检查节点和深度预算，再读值。键不独立计节点，按解码后拼写检查重复。普通字符串交给 `json.decoder.scanstring` 的 C 实现，仅产生单个字符串，不提前构建 JSON 树。遇到字符串错误或解码后出现孤立代理码位时，回到当前字符串起点，按原规则给出诊断。标准库构造错误信息时可能查询前文位置，错误字符串也可能再读一次。不会从头重跑文档语法。域外仍走一次原参考预检。值树、规范化和 Core 检查仍按原版执行。

先复现前一轮 53240 个语法案例的诊断账目，再增加 98844 个差分对照，覆盖全部 65536 种转义码元、配对及孤立代理、同时出现多个错误、字符替换以及长前缀。受测的类型、消息、错误优先级和原扫描器调用次数必须相同。有限验证不推断所有输入上的等价性。

固定项目树 `23b69e6a46105c3ea88e4c7c2d635ca41656e84c`，先前四轮共 134 个规范摘要全部排除。继续按[既定抽样](pretty_vector.py)选第五批 30 份，各档十份且摘要互异。中档和大档直接计时。对每份另造六种输入，同时检查拒绝码和完整响应。小档不计时。

| 场景 | 文件数 | 操作 |
| --- | ---: | --- |
| medium | 10 | 16 至不足 64 KiB 的正常规范 Core |
| large | 10 | 64 至不足 160 KiB 的正常规范 Core |
| escaped | 20 | 将 schema 字段首字符转义，输出不变 |
| late | 20 | 最终右括号前插入逗号 |
| duplicate | 20 | 尾部重复 schema 字段，首字符转义 |
| unpaired | 20 | 尾部值含孤立高代理，其后另含非法转义 |
| open | 20 | 末尾值以双引号开始，后接 10 个普通字母，缺闭引号 |
| long_open | 20 | 同 open，普通字母增至 98304 个 |

## 度量

固定 Linux x86-64、Ryzen AI MAX+ 395、CPU 1、CLOCK_MONOTONIC_RAW，种子 722201、722202。各输入四路对照为原始预检、紧凑扫描及回退、上轮单次版和本轮字符串版。对每份输入取打乱行顺序和方法标签的四阶平衡拉丁方，每路在每个位置一次，任意两种不同方法的有向邻接各出现一次。每轮 140 份输入共 2240 个完整动作。

全部使用同一 HIA 渲染产品，拒绝前不进入展示。每次动作从读入到释放，含会话设置、真实请求观察、候选路径安装和恢复、完整准入及展示子进程。与原始入口相比，对每组的动作总差额另扣一次选择器、一次单次模块和一次字符串模块的导入。与紧凑版比只扣后两项。与单次版比只扣字符串模块导入。共同产品准备另记。未计解释器启动、最后的终端输出、模型、生产部署和离线资格。

## 冻结判据

“改善”要求完整动作候选除以对应对照的配对中位比严格低于指定上限，至少三分之二的配对严格更快，每组另扣首次导入后的净额为正。各项均要求两轮分别通过。

1. 两个普通组相对原始入口改善，上限 0.95。两个普通组相对单次版改善，上限 0.975。
2. 普通组相对紧凑版的中位比各不高于 1.05。
3. late 相对原始入口改善，上限 0.95。相对紧凑版改善，上限 0.90。

主判据要求三项同时通过。次级检验全部五组错误各自能否通过第 3 项，另检验五组相对单次版的全部中位比能否均不超过 1.05。escaped 单独报告。身份、选择、顺序、输出、诊断或计时区间异常即退出。观察到 CPU 变化时该轮判据失败。保留所有亏损。

```bash
taskset -c 1 "$P" -IB check_pretty_strings.py --source-root "$M" --repo "$T" > pretty-strings-qualified.json
taskset -c 1 "$P" -IB check_pretty_strings.py --source-root "$M" --repo "$T" --replay pretty-strings-qualified.json | cmp - pretty-strings-qualified.json
for seed in 722201 722202
do
  taskset -c 1 "$P" -IB time_pretty_strings.py --source-root "$M" --repo "$T" --compiler "$X" --rustc "$R" --seed "$seed" > "pretty-strings-$seed.json" || exit 1
  taskset -c 1 "$P" -IB time_pretty_strings.py --source-root "$M" --repo "$T" --rustc "$R" --replay "pretty-strings-$seed.json" > "pretty-strings-$seed.score.json" || exit 1
done
```
