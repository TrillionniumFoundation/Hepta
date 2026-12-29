# 单请求 Core 节点表复用，A/B 冻结协议

## 问题与选择

本次每次进程均接收一份原始请求，K 始终为 1。每次必须完成原有前端准入。Agent 显式选择原编译器 A 或另行生成的候选 B。B 仅在已准入且内部节点表与容量符合 [HIA 判定](tape.hia.inc) 时免去渲染器的第二次解析。`a0`、`choose_core_size`、`r0` 的其余部分和后端保留。构建自原始模板，不引入上一组的重复发射入口或缓存。生成产物只作字节对照，永不运行任务样本。

预先冻结[两组输入、状态与参考产物](tape-once-inputs.json)。[离线资格](qualify_once.py)要求每份任务的原编译器和候选逐字一致。一个独立严格版本在候选的复用位置保存整张有效表，再让原来的第二次解析重读并逐字比较。严格版在复用条件不足时明确拒绝。这使已准入请求不会通过悄悄回退而冒充实际复用。公开入口另有[五份原始样本的直接核验](tape-bounded-qualified.json)，其组合命令必须真正回退。

| 独立组 | 角色 | 种子 | 配对 |
| --- | --- | ---: | ---: |
| once | full | 732701 | 两份程序 × 三种拼写 × 12 轮，共 72 对 |
| control | shape | 732702 | 12 种请求 × 6 轮，共 72 对 |

- once 使用先前未参与节点表开发的 `examples/hia_bootstrap/agent_binary64_format.hepta` 与 `source_build_bootstrap.hepta`。前者检查普通模块，后者检查 selfhost_exec。v1 原始输入、v2 缩写与排序 Core 的发射结果须在各自程序内完全相同。两个汇编版本先由固定的 HIA 读取器核对同一份 Core。每种拼写独立计时。
- control 使用 shape 的五份有界请求。各程序的 `composite` 路径因节点上限 262144 回退至原解析器，`elaborate` 在准入后直接发布 Core，另加语法和深度失败各一条。三类分别为 fallback、publish、reject。不把回退、直达或拒绝的变化归因于消除重复解析。
- 每一对相邻轮次中，每份输入的 A/B 和 B/A 顺序各一次。用上述种子为每个样本独立选择先后，每轮再打乱输入次序。保留所有无异常的观察，不按时间排除异常值。Xeon 与复核主机各自独立评分，不合并样本。

## 计费和门槛

1. 同一对使用相同请求、输出、退出状态与进程调用协议。每个动作从读取并校验原始请求开始，计入引擎选择、映像读取和身份核对、进程启动及关闭、编译执行、输入输出和最终摘要、长度与状态检查。处理器编号在每次动作前后检查。自然缓存，不清空。
2. 原编译器已存在。每组另从原始 HIA 构建候选一次，含源码核验、静态参数追踪、变换、构建用 full 身份核验、编译、产物核验、写入、回读与设置权限。另列该组全部共享费用，包括身份和计时程序材料核查、输入准备及清理，普通组还含构建辅助读取器。给出热净额 A 减 B，扣构建后净额，再扣全部共享费用后净额。每组保留完整墙钟与累计 CPU 费用。计时框架剩余墙钟单列。初始工具链获取、模型、开发、离线资格、真实部署、父进程初始化和末尾离线评分未知，不纳入净额。
3. once 每个程序与拼写都须满足 B/A 配对比中位数小于 0.97、至少 8/12 对 B 严格更快、累计 A 减 B 为正。六项全部达到才称为已有候选时的稳定收益。另列两种扣费后净额是否严格为正。记录各自 A 先与 B 先的比值中位数。
4. control 各类的配对中位比与时间总和比均不超过 1.05 才通过开销判据。该判据检验额外开销，没有声称实现同等或更快的统计证明。保留每份输入的净额与较慢超过 5% 的次数。两组均不允许观察到 CPU 变化。
5. Linux x86-64，Python 3.12，CLOCK_MONOTONIC_RAW，Xeon CPU 6，Ryzen 复核 CPU 1。计划 Xeon 两组，第二主机至少 once。每组预算为累计 450 秒 CPU、1500 秒墙钟，每个子进程最长 600 秒，按动作对检查总预算。身份、预期输出、调度、时钟一致性、资格记录或预算不符立即停止本组，保留错误说明，不能记作通过。

## 材料及命令

两机用同一版本脚本和资格文件，放在同一目录。下方摘要连同[构建清单](tape-built.json)和脚本内的固定值约束输入。

| 文件 | SHA-256 |
| --- | --- |
| inspect_tape.py | `42d54f956c77588389b48b0d4ab0480e9023f02f8a8ed780033002105eab2872` |
| tape-trace.json | `2b4363126129dd748ea311d08afae72c94fc772bae3a8e1f56f8f73a03ce8071` |
| tape.hia.inc | `e6452384941c0aef561e9baa3fa735bef2c4d05c8484755e9ea530dcf1eb2a59` |
| tape_check.hia.inc | `dd770c80ec55fdb40276882c22fd3d89967fed5cb65902c23d7ee6765e44f6e7` |
| material_tape.py | `53679ff153582fac1cfcdb2dcb683459f285a746e2c6b6827e68f6902dd209a5` |
| emit_tape.py | `2edbbd4e29c63af88cd6ea778fe188c4875aff853621f5889ca2e91ac844f325` |
| tape-built.json | `7293120d49bd2721d05fa2323f1935559e0bcd5fe5974b7686156a0b6aea9c20` |
| qualify_tape.py | `e5cd55293a2f135ab9dcd956eb4fbc202efa2e4dfbfcfd4bdd628398753d5fb8` |
| tape-bounded-qualified.json | `39eb685dbfbf352821aa515d7c583b387a4c64317efbe383cc78fd4da62c97d6` |
| qualify_once.py | `78d1da8f1875b60d27825a8913c6d182ec22515391458b85443d74a2aaa8bd89` |
| tape-once-inputs.json | `ce7e143cbd36210035b67d763f93949804f40db5ec7fd62e8364e361b2ef084c` |
| time_once.py | `2c18866e4a4b23fb04a82ed89da49a4c454de1a58fd565273da30558d31fea80` |

还依赖[前一份冻结材料](REPEAT_PROTOCOL.md)原样的 `material.py`、`qualify_repeat.py` 和 `time_repeat.py`。此前的测量数据不作为选择或计时输入。`S` 和 `F` 分别是 standalone 与 profile 的构建目录，`R` 是示例所在项目树，`D` 是新的私有空目录。once 只需 `F/full`、`F/full.hepta`、`S/compiler.hepta` 和两份普通组原始 v1 示例。control 需 `F/full`、`S/compiler.hepta`、`S/second/compiler` 和五份公开样本，样本路径见资格文件。无需预先安装候选或在计时目录持久化编译产物。

```bash
set -euo pipefail
umask 077
ulimit -c 0

measure_group() {
  local cpu="$1" suite="$2" output="$D/tape-$2"
  taskset -c "$cpu" python3 -IB time_once.py --suite "$suite" --cpu "$cpu" --standalone "$S" --profile "$F" --root "$R" --work "$D" > "$output.json"
  python3 -IB time_once.py --suite "$suite" --replay "$output.json" > "$output.score.json"
}

# Xeon
measure_group 6 once
measure_group 6 control
```

Ryzen 使用相同的函数和该机独立的 D，执行 `measure_group 1 once`。若五件样本及 shape 入口均备齐，可加 `measure_group 1 control`。回放只执行上方的第二个 Python 命令，不需要任何宿主编译器和输入树。
