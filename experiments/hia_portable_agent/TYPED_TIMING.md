# 124 个定宽函数的 x86-64 对照

Linux x86-64 上分别用 GCC 15.2、Clang 21.1.8 和 rustc 1.100.0 的 -O3 或等价选项编译相同的无符号回绕运算。三者都使用通用 x86-64 目标，函数遵循 System V。HIA 使用 [原生实验](TYPED_EXPERIMENT.md)的链接映像。静态复核包括符号、加载前后的机器字节及算术。四种实现共检查 496 个公开函数。HIA 与 Rust、Clang 分别只有 2 个完全相同的函数体，与 GCC 无完全相同的函数体。

## 两个进程的结果

表中为 HIA 耗时除以同行参考耗时，小于 1 表示 HIA 用时较少。对每个程序每轮配对，先在进程内取比值中位数，再跨进程、跨 124 个程序依次取中位数。右侧对照让编译器看到整个循环。两边工作量相同，优化边界不同。

| 工作负载 | GCC 间接 | Clang 间接 | Rust 间接 | GCC 内联 | Clang 内联 | Rust 内联 |
|---|---:|---:|---:|---:|---:|---:|
| 独立输入 | 1.000164 | 1.000247 | 0.999997 | 2.752747 | 1.731189 | 1.731213 |
| 前次返回参与下一次计算 | 1.000476 | 1.000602 | 1.000480 | 2.503692 | 1.589448 | 1.578989 |

每份样本处理 32,768 条记录，共 48,608 份样本。每个实现都覆盖所有执行位置，前后顺序配平。保留调度和 CPU 迁移记录。机器码相同的函数也可出现计时偏差，接近 1 的差异不足以宣告性能领先。未计入生成、验证、模型推理或跨机费用。结果仅适用于这批加减函数和本次运行环境。建议让 Agent 提交包含循环的候选，再核验内存访问和等价性，最后重做同条件对照。

## 复现

在可信 Linux x86-64 上准备好 [原生产品](TYPED_EXPERIMENT.md)。PROD 为含 index.json 的输出目录，P 为 Python 3.12，RUSTC 使用真实编译器路径。PATH 中需要 GNU ld、objdump、g++ 和 clang++。

```bash
set -eu
D=experiments/hia_portable_agent
O=$(mktemp -d)
"$P" -IB "$D/compare_typed.py" --products "$PROD" --rustc "$RUSTC" --static-only > "$O/static.json"
for i in 1 2
do
    "$P" -IB "$D/compare_typed.py" --products "$PROD" --rustc "$RUSTC" > "$O/run$i.json"
done
"$P" -IB "$D/summarize_typed.py" "$O/run1.json" "$O/run2.json" > "$O/paired.json"
"$P" -IB "$D/summarize_typed.py" "$D/typed-run1.json" "$D/typed-run2.json" | cmp - "$D/typed-paired.json"
```

[第一次运行](typed-run1.json)和[第二次运行](typed-run2.json)保存逐次计时与对照程序摘要。[重算结果](typed-paired.json)按位宽、参数数量和全体分别列出。新实测的计时会改变，已保存的两次输入可以确定性重算。
