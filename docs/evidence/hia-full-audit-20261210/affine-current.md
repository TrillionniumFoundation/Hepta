# 最终审计源码的有限 affine ABI 实测

源码：远端 `0ca52f59a568e778648b719f9c53d925b3bc1b3b`，本地 `3ce46028148a3cfb5e5098a1ddc7b869073e58a4`，同树 `bc045f0ea0d843e986b89eec6e8edf0563a4e08b`。测量于 2026-12-10 完成。后续本目录文档提交没有改动被测产品源码。

## 方法与原始输入

沿用仓库 [2026-12-06 的完整运行器和 C/C++ 驱动](../hia-audit-20261206/affine-abi-benchmark/)，只修改 `run.py` 的 `SOURCE`、固定 `HEAD`，以及独立 proof collector 的 `SOURCE`。编译参数、driver、输入检查、随机顺序种子、31 轮及每轮 2,000,000 次计时调用均未更改。相同函数指针 ABI 驱动测量五个实际加载镜像，共 310,000,000 次计时调用，另有每次测量 200,000 次预热和全 256 个 u8 输入的正确性检查。主机为 Linux x86-64，CPU affinity 为 8，GCC 14.2.0，参数 `-O3 -flto -march=x86-64 -mtune=generic`。没有 Rust 编译器。

输入是 `affine(u8) -> u8`，语义为 `(3*x+1) mod 256`。两种 canonical 表达分别用连续加法和乘加；另外两种是原显式 v3/v4 寄存器计划，v4 仅属 direct API 范围，不冒充 MCP 默认支持。

## 结果

| 产物 | median ns/call | paired median / C++ | paired bootstrap 95% |
| --- | ---: | ---: | --- |
| HIA add canonical | 4.503075 | 2.192351 | [2.155069, 2.221216] |
| HIA mul canonical | 4.694122 | 2.312410 | [2.211619, 2.386057] |
| HIA mul explicit v3 | 5.380529 | 2.602439 | [2.576194, 2.684796] |
| HIA mul explicit v4 | 5.524893 | 2.683855 | [2.660147, 2.734582] |
| C++ GCC14.2 O3+LTO | 2.042761 | 1.000000 | [1, 1] |

逐轮相对比值取中位数，不等于两个边际中位数相除。全部 155 行计时保留在 [affine-current-measurements.csv](affine-current-measurements.csv)，版本、观测、限制、原运行器摘要和证明读回结果见 [affine-current.json](affine-current.json)。未挑选有利轮次，也未重跑以取得更好的数字。

C++ 导出是 LEA 加 RET；当前 HIA 导出仍包含参数规范化、栈布局和内部函数适配。显式计划在本例更慢。结论是这个有限当前样本没有超越强 C++ 基线；不能由此推出所有 HIA 程序的排名。绑核不等于独占硬件，频率和共租户未控制，置信区间仅描述此单机样本。构建、搜索、模型、证明、部署和未来使用摊销没有包含在 ns/call 中，所以这也不是 NDU 净收益资格。

## 对精确被测字节的独立检查

测量后直接消费所保留的四对 HIA object/final ELF，未重新生成机器码。独立 collector 禁止导入 `hia_program_native`、`hia_machine_x64` 和 `hia_machine_elf`，调用 `validate_safe_core_artifact`，选择原 v1 profile、每份 15 秒预算。

第一次默认 Python 调用因没有固定 Z3 而正确返回 `SafeCoreRejected`。原 collector 会捕获异常并以 0 退出，故它的进程退出码不被当作通过。该次失败的四份报告与原始输出被完整保存。随后明确使用已有固定 Z3 4.15.4 的独立环境；四份报告均 `ok=true`、`complete=true`、`status=smt_validated`，caller nonvacuity 为 SAT，内存、ABI、终结和 refinement 的违反查询均 UNSAT。

另用 `check_retained_results.py` 严格读回全部 Core/object/final pins、生产 receipt、原计时记录、检查器源文件摘要、固定 solver binding/library 摘要以及 20 份 SMT 文件的内容摘要；任何不一致会非零退出，本次 PASS。模型边界仍包括有限 x86/ELF/loader 语义、合法调用方、OS/硬件等假设；没有证明整个 ISA 或整个 HIA 语言。

完整运行器、实际 ELF/object、所有日志、首次拒绝、四份最终证明、SMT 文件、严格读回脚本及完整反汇编均保留在本次执行证据包。原始 `OBSERVED.json` 没有事后改写；计时后证明单独记录。
