# Apple M5 上的 HIA 多函数、显式改写与 Rust、C++ 对照

在同一台 Apple Silicon Mac 上，固定算术样例的 HIA 多函数版每次更新约 9 至 15 ns。显式融合后的专用版本约 1.45 至 1.48 ns。**相对原 HIA 的收益清楚，与优化 Rust 和 C++ 的热循环仍然接近。** 这里的收益依赖一条手工编写的 Agent 改写和受限 HIA 发码器，常规 HIA 汇编入口不会自动获得。

## 实测

[原始计时](timings.jsonl)包含 120 组配对输入。两个独立种子各 60 组，第二组留出，不据第一组更换对象。下表取留出组每次更新的中位纳秒。[汇总](results.json)保留两个种子、极值和配对区间。

| 实现 | 正文总字节 | 直接调用 | 间接调用 | 热循环 |
| --- | ---: | ---: | ---: | ---: |
| 多函数 HIA | 632 | 9.119 | 9.135 | 15.062 |
| 源级内联 HIA | 636 | 6.186 | 6.202 | 10.432 |
| HIA 寄存器计划加循环 | 112 | 2.190 | 2.195 | 2.190 |
| 专用融合 HIA | 80 | 1.449 | 1.454 | 1.482 |
| Rust 1.100，LLVM 23 | 84 | 1.475 | 1.478 | 1.466 |
| Apple Clang++ 21 | 84 | 1.478 | 1.469 | 1.459 |

留出组融合版与原多函数版本的配对耗时比分别为 0.16094、0.16050 和 0.09875，对应约 6.21、6.23 和 10.13 倍的更新速率。融合版相对原寄存器计划约节省三分之一的时间。跨语言的配对结果如下。比值小于 1 表示分子耗时更少。配对比值中位数与两列独立中位数的商可能不同。

| 留出组 | 融合 HIA / Rust，95% 区间 | 融合 HIA / C++，95% 区间 |
| --- | --- | --- |
| 直接调用 | 0.9870 [0.9843, 0.9899] | 0.9868 [0.9851, 0.9871] |
| 间接调用 | 0.9865 [0.9847, 0.9874] | 0.9862 [0.9854, 0.9887] |
| 热循环 | 0.9934 [0.9892, 1.0125] | 0.9994 [0.9919, 1.0187] |

第一组直接调用中，融合 HIA / Rust 为 1.0039 [0.9869, 1.0141]。在留出组热循环中，融合版与 C++ 的 60 次配对只有 30 次更快。Rust 和 C++ 的 step 指令字节彼此相同，hot 也彼此相同，两个函数的排列和入口位置有差别。约 1% 的差异对机器负载和位置很敏感。

看到上述布局区别后，追加了 [48 组位置对照](aligned.jsonl)。在独立对象里加入不被调用的 NOP，原算术对象和调用者对象均不变。链接后使 direct、indirect、step 的地址模 64 分别为 24、16、0。热循环单独用另一个 Rust 链接布局，使 hot 的地址模 64 均为 28。[位置记录](layout.json)与[统计](alignment.json)保留两种 Rust 布局的所有时间。在这个补充实验中，融合 HIA / C++ 的直接和热循环区间均跨 1，融合 HIA / Rust 的间接调用区间跨 1。它是布局敏感性检查，不能替代独立留出组。

## 计算与改写

每一步在 u32 上计算 `t = (x + i) ^ (x - i)`、`step(x, i) = (3*t + x) ^ i`。加减乘均为回绕算术，`^` 是按位异或。hot 从输入 seed 开始，对 i 从 0 到 n-1 连续更新 x。下一步依赖上一步，无法把本结果当成多路吞吐量或向量性能。

- [多函数原文](multi.hepta.inc)的 step 调用 fold 和 scale，hot 再调用 step。[内联原文](inline.hepta.inc)消去这些调用。两份都是完整的 HIA v2 文本，使用[已有的 HIA 前端与 ARM64 typed 后端](../hia_darwin_typed_objects/README.md)。内联增加了 4 个正文总字节，但消去了嵌套栈帧和调用。常规路径仍将中间值写回栈槽。
- [寄存器计划](step.reg)交给原生 [mobile-reg](../hia_darwin_mobile_register/README.md)。[专用 HIA 入口](agent.hepta.inc)只接受这个叶函数形状，输入为 8 字节小端模式、44 字节指令和 4 个零字节。模式 0 完整保留叶函数，在本地循环中展开一次同一组运算。模式 1 合并复制与双操作数指令、消去返回复制，并将乘以 `1 + 2^k` 变成移位加法。允许的因子为 3、5、9、17，本次测量与证明只覆盖 3。两种模式均使用 HIA 写出双函数 Mach-O。该优化没有学习输入或使用结果查表。它依赖上下文指定的精确表达式、寄存器布局和无副作用的循环接口。这里没有自动搜索或常驻自适应机制。
- [Rust](arithmetic.rs)与 [C++](arith.cpp)使用同样的多函数算术和循环，允许编译器内联。前者用 Linux 上已有 rustc 1.100.0、Rust 配套源码和 aarch64-apple-darwin 目标交叉发出原生 Apple M5 对象。只为编译 core 与 compiler_builtins 两个标准库组件按名称设定 RUSTC_BOOTSTRAP，本体使用稳定 rustc、优化级别 3、单个代码生成单元。C++ 使用 Apple Clang++ 21，-O3 和 -mcpu=apple-m5。都在 Mac 走相同外部 ABI，关闭跨对象 LTO 以保留调用点。
- [构建与回读](collect.py)逐件核对工具、源码、对象身份和链接后正文，检查直接 BL、间接 BLR 和到 hot 的调用。六份目标各自链接同一个 [C 调用者](bench.c)对象。直接和间接测试在 C 循环内调用一步，间接调用的函数指针在循环前加载一次。热循环计时只从 C 跨一次 ABI，循环由每个实现自己完成。
- [计时](measure.py)在每条链上先预热 65536 次，再用 CLOCK_UPTIME_RAW 测量 1048576 次更新。每个进程另验边界值、4096 对伪随机输入和 10 种短循环。每段耗时之外还核对完整结果和跨进程一致性。计时不含前端、生成候选、证明、构建或进程启动时间。每块使用 Williams 平衡排列，六个程序各占每个位置一次，三种调用顺序也使用全部排列。[统计](analyze.py)按每个独立种子的 10 个完整块有放回重采样 5000 次，使用配对对数比中位数并反变换，报告 2.5% 与 97.5% 分位数。未过滤慢样本。共享主机未绑核、未固定频率或控制其他进程。区间只描述这一轮采样的变动，不校正多重比较，也不涵盖架构、编译器版本或工作负载之间的差异。

## 等价边界

[核验程序](prove.py)读取已绑定的 [6 个实际机器码正文与符号表](inventory.json)。对多函数和内联版本，用固定 ARM64 子集解释寄存器、栈槽与嵌套调用，核对初始化、循环切点、分支和退出。对另外四个版本，检查入口和回边字节、计数寄存器、零次返回和更新表达式。Rust 和 C++ 同时维护 i 与 -i。Z3 对任意 u32 输入核对单步及循环保持条件，并核对 i 小于 n 时无回绕前进、剩余次数严格减少。由这些条件得到有限循环的返回值相同。错误因子 5 的反例为 x=0、i=1。[求解记录](proof.json)只覆盖固定指令解释、常规 ABI、合法栈与返回假设。未证明操作系统、硬件、全语言或所有生成器正确。

## 复验

H 为可信 Hepta 检出。Linux 上按[三缓冲区说明](../hia_darwin_three_objects/README.md)准备 T，安装环境已含 Python 3.12、QEMU AArch64、Clang 21、rustc 1.100 及配套 rust-src。ZPY 指向已有 Z3 4.15.4 的 Python。使用私有临时目录。

~~~bash
set -euo pipefail
umask 077
E=$H/experiments
D=$E/hia_apple_arm64_perf
R=$(mktemp -d)
python3.12 -IB "$D/reference.py" "$H" "$E/hia_arm64_expanded_host" "$T" "$E/hia_arm64_core_json"
python3.12 -IBS "$D/build_rust.py" "$R/rust" | cmp - "$D/rust.json"
"$ZPY" -IB "$D/prove.py" "$D/inventory.json" | cmp - "$D/proof.json"
python3.12 -IBS "$D/analyze.py" "$D/timings.jsonl" | cmp - "$D/results.json"
python3.12 -IBS "$D/placement_stats.py" "$D/aligned.jsonl" | cmp - "$D/alignment.json"
~~~

Mac 上沿用[带类型复验](../hia_darwin_typed_objects/README.md)的 K、W/rebuilt 和 W/mach。REG 指向[寄存器复验](../hia_darwin_mobile_register/README.md)构建的含 mobile-reg 的目录。RUST 指向 Linux 步骤生成的 rust.o 的离线副本。重设 H、E、D 至 Mac 绝对路径，确保输出目录为新路径。本次 macOS 26.6.2、Apple M5、Apple Clang 21。其他版本的工具、UUID、系统链接签名等可能改变身份，须另行复核。再次运行计时所得数值会变化。

~~~bash
set -euo pipefail
umask 077
E=$H/experiments
D=$E/hia_apple_arm64_perf
B=$W/perf
/usr/bin/python3 -IBS "$D/collect.py" "$K" "$W/rebuilt/3" "$REG" "$E/hia_mobile_register" \
  "$E/hia_darwin_two_buffers" "$E/hia_darwin_arm64_host" "$E/hia_arm64_typed_text" \
  "$E/hia_darwin_typed_objects" "$W/mach" "$RUST" "$B" | cmp - "$D/inventory.json"
/usr/bin/python3 -IBS "$D/measure.py" "$B" "$W/new.jsonl"
/usr/bin/python3 -IBS "$D/analyze.py" "$W/new.jsonl"
/usr/bin/python3 -IBS "$D/placement.py" "$B" "$W/placement"
/usr/bin/python3 -IBS "$D/placement_stats.py" "$W/placement/aligned.jsonl"
~~~
