# u8 affine 微基准与机器码验证：独立复核

**结论：计时协议、计数、统计、实际字节绑定及有限结论通过复核。** 本次只读原始材料；没有重跑计时、SMT 或测试，也没有修改源仓和原证据。源提交为 `b01c3587d94d6d5383b11e138d0761c114bfb9bc`，工作区 clean。

## 核对结果

- 同一 C `uint8_t (*)(uint8_t)` ABI、相同间接调用位置和串行依赖循环用于全部五种产物。C++ 的无符号运算与最终缩窄、HIA 的 wrapping 运算都表示 `(3*x+1) mod256`。实际 driver 反汇编保留预检、预热和计时调用，未把它们内联或消除。
- CSV 有 155 个唯一 round×variant 测量，没有缺失或重复：310,000,000 次计时调用、31,000,000 次预热、1,280 次全域预检。记录的返回值用独立仿射组合快速幂核算一致。
- 五组 median/min/max、逐轮 paired median 比值，以及 seed 729412 的 10,000 次 percentile bootstrap 区间均从 CSV 精确重算一致。paired median 不等于两个边际中位数相除。
- 31 轮来自同一进程、同一主机的一次运行。bootstrap 是这一配对样本的重采样描述；不能将它当作独立多次实验、跨主机置信区间或 v3/v4 可靠优劣证明。
- 四份后续报告均为 `ok=true/status=smt_validated/complete=true`。各自 Core、object 和 final ELF 与原 OBSERVED/build receipt/producer snapshot 一致；20 个 SMT 查询的完整 SHA、结果记录及五个有序义务均吻合。9 个 checker 源文件摘要与当前所审源码一致，十个 base64 二进制也完整解码核对。

| 候选 | median ns/call | 逐轮 paired median / C++ |
| --- | ---: | ---: |
| HIA add canonical | 4.7722865 | 2.0360083374 |
| HIA mul canonical | 4.8347095 | 2.0597788097 |
| HIA mul v3 | 4.5484945 | 1.9755693206 |
| HIA mul v4 | 4.6557940 | 1.9495407942 |
| GCC C++ | 2.4704510 | 1.0000000000 |

这些是同一外部 ABI 下的实测延迟，包含共同间接调用和循环开销。它们构成当前候选“自动且普遍快于优化 C++”宣称的有限反例，不是全语言排名，也没有排除未来 HIA 发码或 ABI 改进。没有 Rust、NDU 或完整净成本结论。

## 保留的阶段与证明边界

原 `OBSERVED.json` 中的 `independent_machine_refinement_performed=false` 是计时阶段事实，应保持原字节。后来的四份机器码验证属于独立阶段。原 object/final 没有重新生成，也没有重选有利测量轮次。

验证结果依赖报告列明的独立 Python Core/x86/ELF 模型、Z3、实际 loader 和 caller/stack 假设；没有证明 checker soundness、完整硬件 ISA refinement、整门语言安全或侧信道安全，也没有授予执行权限。SMT 结论不是性能证明。

已执行的 `verify_measured_bytes.py` 是 **observation collector**。它只在入口显式核对 final SHA，会收集异常而正常结束，因此不能以 exit code 0 作为四份证明通过的门禁。此次复核已另行对全部四组 object/Core/original receipt pins 与每份完整结果检查，均相符。保留原脚本字节；若未来做自动准入，应另设完整原输入 pin 检查与全部 records 严格成功才返回 0 的 gate。

## 发布整理

root 已确认负责补写独立事后 proof 小节，并在文件关闭后递归更新最终 manifest，将四份报告、20 个 SMT 查询和 20 个结果、collector/stdout/stderr 及 review 一并封存。审查时的计时 manifest 为 44 项，现有 48 项后续材料尚未列入；这不改变已核对的原始计时结果。早期 producer snapshot 的 `run.stdout` 摘要差异已由生成器末尾追加输出解释，应保留其历史身份。

`REVIEW.json` 给出详细判断和范围；`READBACK.json` 保留本次实际只读重算、原始字节摘要及跨报告一致性结果。
