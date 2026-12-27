# 直接核对三条 WSP 决策规则、Core 和链接后的机器码

输入使用 [Runtime 92c904a](https://github.com/TrillionniumFoundation/hepta-runtime/tree/92c904ad19a899a29a84b2d2b1113ebe1b9437bf/tools/wsp-quality) 的质量工具，先核对清单本身及其 39 个成员。汇编端固定在 [Hepta 1f4cca1](https://github.com/TrillionniumFoundation/Hepta/tree/1f4cca1f35bd5ee2b93d5c3d8b9e92b676192636)。客户端选择栈方案和显式寄存器方案，发射前重检计划，均用 GNU ld 2.44 链接成 x86-64 Linux 映像。默认方案仅作为体积参照。

|决策函数|默认 / 栈 / 指定寄存器 .text 字节|可达指令 栈 → 指定|栈低水位深度 字节|每方案案例|
|---|---:|---:|---:|---:|
|quality|1622 / 1421 / 1239|245 → 255|616 → 456|320|
|clock|432 / 395 / 365|71 → 81|248 → 200|255|
|local_fosd|1033 / 941 / 847|163 → 173|440 → 360|309|

quality 使用五个 binary64 位模式和作用域，返回诊断位掩码，保留非有限数与有符号零的处理。clock 只在两个时钟相等且小于 7 时选择候选。local_fosd 要求父编号属于 1 至 3、候选属于 0、4、5、差额有限非负、均值有限为正且作用域为 1。证明只覆盖给定判断，不保证上游输入、统计估计或决策政策正确。

`compare.py` 从独立规则和 Core 分别构造位向量表达式。`semantics.py` 从导出的包装函数出发，按最终字节解码并检查指令边界、调用与返回、保存寄存器和 4096 字节范围内的栈操作，用 objdump 交叉核对。每份正文有 7 字节位于内部返回之后，不在可达路径上。每个函数检查六项不等式无解及零值、非零值均有解。Z3 4.15.4 与 cvc5 1.3.1 各自得到 18 个 unsat、6 个 sat。这里的全输入结论以指定 ABI、栈和 CPU 假设以及手写模型为前提。未证明加载器、任意 ELF、整套 Runtime 或并发行为。

在此目录设置 HEPTA 和 RUNTIME 指向以上固定检出，Z3DIR 和 CVC5DIR 指向各自 Python 包的父目录。前两步不会加载产物。

```sh
set -eo pipefail
python3 -I -B compare.py "$HEPTA" "$RUNTIME" "$Z3DIR" "$CVC5DIR" | cmp - proof.json
sha256sum proof.json
```

可选的原生复验仅针对上述六份已固定摘要的本地映像，在可信 Linux x86-64 机器执行。每份在独立子进程中运行，总计 1768 次返回符合原始案例。映像、链接器或证明回执变更后必须重新审阅，不能直接沿用旧结果。

```sh
python3 -I -S -B native.py "$HEPTA" "$RUNTIME" | cmp - native.json
```

三份正文合计从 3087 降到 2451 字节。注意保存和恢复寄存器引入了额外指令。表中没有计时。
