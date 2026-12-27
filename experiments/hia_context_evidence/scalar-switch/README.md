# 以两个固定实现为对照的单函数切换

**HOLD。** 主指标六项中有五项达到 2% 改善。CPU 3 单链相对另一固定方案的耗时比是 0.98025，高于预先公布的 0.98。所有 93 个同字节对照的分组中位数均在要求的 0.95 至 1.05 之间。

| 上下文 / 对应固定实现 | CPU 3 | CPU 4 | CPU 6 |
| --- | ---: | ---: | ---: |
| 八链 dag23 对原固定版 | 0.96666 | 0.97313 | 0.96435 |
| 单链 dag23 对另一固定版 | 0.98025 | 0.97398 | 0.95750 |

[上次试验](../scalar-context)发现直接回退到旧版会拖慢部分负载。本次将强固定策略作为起点，仅在两个校准 CPU 都支持另一版本时切换。原 47 个程序中仅 dag23 满足条件，单链用旧体，八链用改写体。两个固定基线对这个函数分别始终使用旧体、始终使用改写体，其余函数完全相同。两个链宽分别和各自不同的基线比较。

在采集前公布了[判定规则](https://github.com/TrillionniumFoundation/Hepta/blob/7ff9761331aac8d30bbcac0af4b4ced0301fded4/experiments/hia_context_evidence/scalar-switch/protocol.json)。首次启动因旧工具只允许两个 CPU 而在计时之前中止。随后[修正驱动](https://github.com/TrillionniumFoundation/Hepta/commit/4b8d22f68c09eea26dc8b99d5cdb52984f95ca4f)，重新核对三份远端源码后开始运行。选择规则、输入、顺序和阈值未更改。每种上下文、每 CPU 有 3 个布局和 12 轮配对，按墙钟耗时取 36 个比的中位数。运行在同一台共享主机，未控制后台负载。不同输入和逻辑 CPU 不构成跨架构复现。选择发生在计时之前，未计在线切换成本，不授权自动推广。

在本目录运行 `python3 -I -B evaluate.py | cmp - evaluation.json` 即可从原始量复算。重新采集需满足原始处理器亲和性、固定工具链和[计时要求](../scalar-feedback)。分别运行 `python3 -I -B trial.py 1` 和 `python3 -I -B trial.py 8`，新时间预计不同。
