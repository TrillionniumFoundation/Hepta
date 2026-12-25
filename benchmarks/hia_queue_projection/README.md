# 同一份队列程序的两轮 Agent 改写

[源代码与生成器版本](https://github.com/TrillionniumFoundation/Hepta/commit/8ebc0db8fc1f89b524b6f070c88f0a3582bbd04e)。
编译对象是仓内 legacy_core.core.hepta 的完整队列。入口 legacy_checksum_chunk 接受长度、打包数据、初值和多项式。测试覆盖环形队列、分配、比较和普通字节校验。两次改写都由外部提案显式触发，汇编器没有自动选优或更换默认路径。

## 实测

表内为每次调用的墙钟纳秒中位数，长度 1 到 8 等频混合。末列为每对同轮同工作负载批次分别相除后取中位数。每个比值来自 96 对批次。两轮测试各自测量了参照，不把两轮中位数相乘。

| 第一轮 | 原始 HIA | 参数精简 | C++ | 安全 Rust | 原始耗时 / 精简耗时 |
|---|---:|---:|---:|---:|---:|
| [Ryzen AI MAX+ 395](evidence/result.json) | 3040.00 | 1512.12 | 51.89 | 60.18 | 2.011 |
| [EPYC 9V74](epyc/result.json) | 6639.83 | 3808.40 | 129.52 | 140.84 | 1.739 |

| 第二轮 | 参数精简 | 展开 select | 展开 mask | C++ | 精简 / select | 精简 / mask | mask / C++ |
|---|---:|---:|---:|---:|---:|---:|---:|
| [Ryzen](ryzen-candidates/result.json) | 1647.54 | 1389.13 | 1333.16 | 54.74 | 1.232 | 1.229 | 24.337 |
| [EPYC](epyc-candidates/result.json) | 3979.13 | 3231.97 | 3251.83 | 128.73 | 1.206 | 1.214 | 25.432 |

第二轮 select / mask 的配对中位数为 0.997 与 1.001，不能稳定排名。第二轮四个位置用完，没有 Rust 组。第一轮精简版在两台机器耗时分别为 Rust 的 25.317 和 27.812 倍。两台主机都共享资源，不能据此归因于单一硬件差异。没有证据表明 HIA 普遍快于 C++ 或 Rust。

## 两次改动和验证范围

- 先逆向传播非入口块的参数需求。独立检查器确认去掉了 1,152 个形参及 1,195 个边实参，最长参数表从 25 变为 10。保留全部资源位置、操作和控制流。两个输入均直接交给同一份 HIA 自举 ELF 入口，运行时清空 PATH。原始目标 78,568 字节，精简后 44,840 字节。
- 再只替换 c_checksum_byte 的 8 步标量循环。两个候选保留可变多项式。对每个候选重复求解步数上界、所有合法输入上的返回值和首个陷阱。错误返回值与 7 步上界均得到反例。[两台机器](epyc-candidates/proof.json)的[证明摘要](ryzen-candidates/proof.json)逐字节相同。分配分析给出三次请求、累计和存活上界各 32 字节。没有证明整个资源程序、指令编码或加载器的正确性。
- [静态计数](evidence/static.json)覆盖完整 .text。原始和精简对象分别有 11,504 和 6,716 条指令。以 rbp 或 rsp 作地址基址的 mov 从 10,076 降为 5,366。mask 仍有 5,319 条。每个版本均含 43 处 call。静态计数不代表运行时访问次数。
- 使用同一 C 调用器及函数指针 ABI，HIA ELF 用系统链接器生成测量用共享库。C++ 和 Rust 使用仓内原版实现，启用 O3、LTO 和主机目标。系统链接器、加载、正确性校验、预热不计入耗时。没有人为注入分配失败，也没有测长队列。
- 每轮每机启动四次进程，轮换库加载顺序，每个进程固定在首个可用逻辑核。每组 24 轮，四种顺序逐位置平衡，批次为 4096 次调用。四组为长度 1、4、8 和混合。每个实现共 1,572,864 次计时调用，每次进程先对 20,480 个确定性输入逐项核对独立标量参考，含 0、越界和 SIZE_MAX。各进程重复同一数据。计时区间每批校验总和。全部样本保留，另有线程 CPU 时间。批次共享进程与数据，不能当成独立新任务。

## 从干净检出重放

以下变量分别指向上述固定源树、本目录的绝对路径、具备项目依赖及 z3-solver 4.15.4 的 Python 和一个新的树外私有目录。先按源树 docs/HIA_FIVE_RESULT.md 从冷启动构建入口。命令需要 Linux x86-64、GCC、G++、Rust 和 GNU binutils。工具版本见两台机器各自的 versions.txt。主体测试不需要联网。

```bash
set -euo pipefail
umask 077
cd "$src"
"$py" -IB tools/replay_hia_selfhost_cold.py --output "$work/cold.json"
"$py" -IB tools/build_hia_five_result.py \
  --compiler "$work/cold.cold/qualification.evidence/B3.image.bin" \
  --cold-report "$work/cold.json" --output "$work/five"
entry="$work/five/hia-five-import-elf"
bash "$bench/build.sh" "$src" "$py" "$entry" "$bench/queue.c" "$work/base"
bash "$bench/measure.sh" "$work/base" "$work/first"
"$py" -IB "$bench/agent.py" "$src" "$entry" "$work/proposals"
bash "$bench/candidates.sh" "$work/base" "$work/proposals" "$work/second"
"$py" -IB "$bench/static_counts.py" "$work/base" "$work/proposals" > "$work/static.json"
cmp "$work/static.json" "$bench/evidence/static.json"
for folder in first second; do
  "$py" -IB "$bench/analyze.py" "$work/$folder" "$work/$folder/result.json"
done
for folder in evidence epyc ryzen-candidates epyc-candidates; do
  "$py" -IB "$bench/analyze.py" "$bench/$folder" "$work/recalculated.json"
  cmp "$work/recalculated.json" "$bench/$folder/result.json"
done
```
