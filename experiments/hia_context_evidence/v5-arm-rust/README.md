# 同一组 AArch64 叶函数与 Rust、C++ 的原生比较

[第三版 HIA 对象](../v5-arm-ccmp)与基准数据固定。两台 Apple Silicon 主机使用相同的 macOS 26.6.2、Apple clang 21.0.0 和 Rust 1.95.0。每种语言的五个标量参考函数分别以优化等级 3、独立编译单元、无 LTO、16 字节入口对齐构建。Rust 代码使用 no_std 和显式回绕。C 调用程序相同，只有对照符号的前缀由 cpp_ 改成 rust_。每次 HIA 和一个对照在同一个程序中调用，均核对原始对象、最终链接入口、运行前后实际指令、预检向量、逐块结果及顺序。完整结果和布局范围见 [summary.json](summary.json)。

最初 Rust 编译未指定统一对齐，质量门入口在两台主机都落在 16 字节边界之后 12 字节。细分诊断确认正文相同，入口不满足实验要求。前两次尝试均在计时前拒绝。增加 -Cllvm-args=--align-all-functions=4 后两台通过。两个成功预跑保留在 pilot 文件中，未计入下表。

A 按 Rust、C++、C++、Rust 的次序运行，B 的次序相反。两个对照都直接与 HIA 配对。八次运行共 16,896 个计时块。每列先按相邻计时块求 HIA / 对照耗时比，再取各次中位数，最后汇总每台主机的两次结果。小于 1 表示本组 HIA 用时短。

| 规则与输入 | A / C++ | A / Rust | B / C++ | B / Rust |
|---|---:|---:|---:|---:|
| merge_bits/model | 0.99837 | 1.00018 | 1.00023 | 0.99997 |
| weighted/model | 0.99908 | 0.99960 | 0.99649 | 1.00093 |
| wsp_clock_select/edge | 0.99798 | 0.99997 | 1.00032 | 1.00018 |
| wsp_clock_select/ordinary | 1.00113 | 0.99991 | 1.00295 | 0.99985 |
| wsp_clock_select/original | 0.99865 | 0.99882 | 0.99892 | 1.00079 |
| wsp_clock_select_ccmp/edge | 1.00020 | 0.99886 | 1.00328 | 1.00039 |
| wsp_clock_select_ccmp/ordinary | 1.00048 | 1.00034 | 0.99971 | 1.00287 |
| wsp_clock_select_ccmp/original | 1.00064 | 0.99889 | 1.00097 | 1.00267 |
| wsp_local_fosd_select/edge | 1.01199 | 1.00860 | 1.00773 | 1.00473 |
| wsp_local_fosd_select/ordinary | 1.00734 | 1.00501 | 1.00646 | 1.00348 |
| wsp_local_fosd_select/original | 0.99315 | 0.99384 | 0.99404 | 0.99280 |
| wsp_quality_gate/edge | 0.97858 | 0.97876 | 0.97993 | 0.98082 |
| wsp_quality_gate/ordinary | 0.98346 | 0.98085 | 0.98191 | 0.97819 |
| wsp_quality_gate/original | 0.98126 | 0.98320 | 0.98029 | 0.98075 |

质量门在这些负载上略快，FOSD 原样本略快，常规和边界样本略慢。两个编译器在加权、掩码、时钟与 FOSD 上生成相同的对照正文。只有质量门的 Rust 与 C++ 正文不同。两个时钟方案共用同一个参考函数。这些是观察过工作负载后得到的探索性结果，包含共同的间接调用与保存输出开销，没有控制主机频率或保证不同微架构。不可外推为全局最优或全面超越。

## 本地离线核对

在本目录运行。复查十次原始回执仅需 Python 3.12 及相邻第三版目录，未运行目标代码。用精确的输入档案重建打包还受 Python 和压缩库版本影响。

~~~sh
set -eo pipefail
python3 -I -B -S package.py | cmp - arm-leaf-rust.zip
python3 -I -B -S compare.py | cmp - summary.json
~~~

在匹配的 Apple Silicon 开发主机上复跑需已安装对应的 Apple SDK，并将 RUSTC 设为已审核的 rustc 实际可执行文件绝对路径，跳板路径不匹配。程序固定版本和文件 SHA-256，不执行安装。每轮时长会变化。原文件名中的 a、b 为主机，下一位为序号，v3 为 C++ 对照，v4 为 Rust 对照。

~~~sh
/usr/bin/python3 -I -B arm-leaf-rust.zip --run >trial.json
/usr/bin/python3 -I -B arm-leaf-rust.zip --verify <trial.json
~~~
