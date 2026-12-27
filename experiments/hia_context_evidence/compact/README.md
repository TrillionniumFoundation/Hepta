# HIA 选择器改写与复核

目标是减少原始选择器的操作、栈和指令开销。输入和决策语义保持不变。此实验没有在线采用任何代码。

## 为什么能省六条操作

记 M = 2⁶⁴，x、c、d、g 均在 [0, M) 内。程序只比较无符号整数。

- 令 s = (x + c) mod M。如果 x = 0，则 s = c。如果有进位，则 s = x + c − M < c。否则只要 x > 0 就有 s > c。因此用一次 s > c 代替对 x > 0、s ≥ x 的两次比较及其合取。两个候选共省四条操作。
- 令 r = (d − g) mod M。若 g = 0，则 r = d。若 g > d，则 r = M + d − g > d。其余情况下 r < d，所以比较 r < d 等价于 0 < g ≤ d。复用已有的 r，再省两条操作。

原有未知成本、无效基线及并列拒绝条件保持不变。equivalence.py 在独立开发提交的标量控制流模型内逐一验证 29→23，并要求四种非严格比较的错误改写都被拒绝。这个结论依赖 Core 和检查器的语义。它不覆盖任意 ABI、时间成本或服务故障。

## 固定来源

运行时把以下路径设为干净检出的绝对路径。另需从 v97 原版冷启动或独立原生诊断获得 B3 的原始文件。预期的 B3 SHA-256 为 `fef3bd6a2f5496375ef0db88975276d9a9b8ac384fe8959d69e6f8576190ee3c`。

| 环境变量 | 提交或文件 |
|---|---|
| MOBILE | [Hepta 主实验](https://github.com/TrillionniumFoundation/Hepta/tree/3f622aba742181d329ff87e59e1868bad097c658) |
| V97 | [Hepta 扩容](https://github.com/TrillionniumFoundation/Hepta/tree/13e44015971731d0e0e2efe6ef74fc8e868eb507) |
| OPT | [Hepta 独立检查器](https://github.com/TrillionniumFoundation/Hepta/tree/b190976c89de8ff552c8b501d6d7f032986f2e23) |
| B3 | 经核对的 628,108 字节 v97 B3 文件 |

在 compact 目录内使用已安装 z3-solver 4.15.4.0 和 cvc5 1.3.1 的 Python。独立检查另需 GNU binutils 2.44。前六项不装载新生成的 ELF。

```sh
python3 -I -B equivalence.py "$MOBILE" "$OPT"
python3 -I -B check_short.py "$MOBILE"
python3 -I -B independent_short.py object.json
python3 -I -B replay_short.py
python3 -I -B test_short.py model object.json
python3 -I -B test_short.py solver
python3 -I -S -B timing/benchmark.py --review timing/paired.json
```

使用已核验 B3 重建两个对象时，从本目录执行下面的命令。宿主对 v2 源码做规范序列化，核对只改变导出集合，交给 B3 从 v1 生成 ELF，再比较全部对象字节。build.json 的未执行标记只指构建过程。独立计时实验会受控调用两份固定对象的函数体。

```sh
python3 -I -S -B build_short.py --mobile-root "$MOBILE" --v97-root "$V97" --compiler "$B3"
```

机器模型基于 [Runtime 9db1a70 的固定解码器](https://github.com/TrillionniumFoundation/hepta-runtime/blob/9db1a70606c6710b77e4b4fcb53a6b59995e623d/scripts/prove_hia_selfhost_selector.py)，为新对象独立固定了入口、栈边界与源码和机器码摘要。check_short.py 以 66 位成本模型核对 HIA 和指令语义。另一套 GNU 反汇编路径直接比较指令和 65 位成本目标。详见 SHORT-INDEPENDENT.md 与 timing/README.md。

## 同轮对照

[六方交错计时](baselines/README.md)保留了 360 个批次。两个逻辑 CPU 上，精简版对同算法 Rust 掩码实现的逐轮耗时比中位数为 3.83、4.28，对 C++ 为 3.42、3.56。计时含 HIA 外部调用包装。这与前面的双实现实验是独立测量。
