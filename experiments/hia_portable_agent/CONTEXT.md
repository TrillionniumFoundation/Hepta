# 从实际 Core 推导可选整循环

[上下文规划器](../../hepta/hia_context_planner.py)接受完整 HIA 源和调用方知道的上下文。Agent 无须预先填写算式、策略号、寄存器或指令。模块从经过验证的 SSA 中推导加减顺序、宽度及分组，匹配已有的 HIA 发射请求和历史产物。它只返回建议。现有汇编器、MCP 工具和默认执行路径均保持原样。

## 运行

从仓库根目录使用 Python 3.12 和项目依赖。第一份示例取库存三项净变动的总和，第二份求两段图像字节的逐像素绝对差之和。示例中的 CPU 标签和特性用于展示请求格式。实际调用方须按当前进程可用的指令集及真实数组条件填写。

```bash
set -euo pipefail
D=experiments/hia_portable_agent
python3 -IB hepta/hia_context_planner.py "$D/context-records.json"
python3 -IB hepta/hia_context_planner.py "$D/context-images.json"
python3 -IB tests/test_hia_context_planner.py -v
```

也可以直接在已配置仓库导入路径的 Python 客户端中调用。给定请求没有证据时，建议保留原实现。

```python
from pathlib import Path
from hepta.hia_context_planner import plan_context, read_request

path = Path("experiments/hia_portable_agent/context-records.json")
request = read_request(path.read_bytes())
result = plan_context(request)
assert result["plan"] == "a-b+c-d+e-f"
assert result["cost"]["suggestion"] == "original"
assert result["execution_authorized"] is False
```

## 调用方须声明什么

| 字段 | [库存及其他整表归约](context-records.json) | [图像 SAD](context-images.json) |
|---|---|---|
| schema | hepta.hia.context-request.v1 | 同左 |
| target | x86_64-unknown-linux-gnu、sysv-gnu、usable_features | 同左 |
| contract.layout | six_u64le_slots，每行六个小端 u64 槽 | two_byte_spans，两段字节 |
| contract.reduction | stream_sum，各行独立，按返回位宽回绕求和 | sum_u64，绝对差求和 |
| contract.count | 32,768 行 | 0 至 16,777,216 字节 |
| contract.bytes_readable | 一个值，至少 1,572,864 字节 | 两个值，各自不少于 count |
| contract.immutable、final_only | 都为 true | 都为 true |
| terms | 1 至 3 项，各含 source、offset 和 sign | 一项，只含 source |
| workload | CPU 标签、预计调用次数、一个起始地址模 64 的值，须为 8 的倍数 | CPU 标签、预计调用次数、两个起始地址模 64 的值 |

整表输入的每个 Core 必须是单独导出的无副作用 combine，具有 2 至 6 个同宽 u32 或 u64 参数，严格从左往右加减并各使用一次。分组 offset 按槽计，从零开始连续排列，总宽不超过六列。第一项外部符号为正，其余可正可负。例如减去 `c-d` 会推导出 `-c+d`。可用方案有 serial、split、packed，另为 4 至 6 列提供 AVX2 及 AVX-512F 方案。图像输入严格匹配 [SAD](SAD.md) 中已验证的逐像素 Core，两种展开方案都需要 AVX2、AVX-512F 和 AVX-512BW。

规划器无法从源代码得知实参是否可读、是否有其他线程写入、调用方是否还要小计或操作系统是否启用相关指令。调用方必须保证声明成立、指针及表尾可表示、内存合法。没有足够信息时保留原实现。

## 输出和证据

- `status=candidates` 表示存在与上下文匹配的方案。每个 reference 包含发射请求 packet、构建工具标识及参考对象、链接映像、函数体的 SHA-256。参考表首次加载时会验证四份固定报告的摘要。缺失或不匹配时不返回候选。
- `semantic_key` 绑定上下文语义、实际 Core 及目标 ABI。等价的 v1 和 v2 拼写可以共享它，原始文件摘要另列。每个 `proof_key` 还绑定所需特性、具体策略、产物和证据版本。该键只用于定位参考验证结果。实际对象及调用方契约仍需独立核验。
- `timing_key` 进一步绑定可用特性、CPU、预计批次及地址对齐。更改这些条件后不得复用旧计时。没有成本证据时不自动选择首项或最宽的向量方案。
- 不支持的上下文会返回 `status=retain`、拒绝原因、空候选和原实现回退。命令行返回码为 2。输入 JSON 严格拒绝重复键、非有限数值及超过 128 KiB 的文件。

## 可选成本评估

将本机同条件测量交给 `plan_context(request, evidence=measurements)` 或命令行 `--evidence measurements.json`。一次评估一个候选。证据包含该候选的 `timing_key`、16 至 256 对 `pairs_ns`、一次性 `setup_ns` 和每次 `lookup_ns`。每对依次为原实现和候选内核的纳秒数。若候选已包含查询时间，应将额外查询费用填零。

规划器把查询耗时加回候选。中位耗时比须小于 0.90，按从小到大排列的每次节省值取第 ⌈样本数/4⌉ 个，须为正，且乘预计调用次数后须严格超过两倍准备费用。即使满足这些条件，返回值也仅建议复核该候选。摘要可将建议与提交的数字绑定，但不证明测量真实。结果始终没有执行或替换授权。

[测试](../../tests/test_hia_context_planner.py)覆盖 124 项直接加减 Core 的 596 个参考产物、112 项分组组合和两个图像产物，并检查缺失前提、操作数改变、重复键、证据篡改、返回值隔离以及过期的计时键。成本门槛测试使用合成数值。实际部署费用的独立实验见 [RANGES](RANGES.md)。
