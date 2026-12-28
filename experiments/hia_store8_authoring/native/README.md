# 在 HIA 内展开有序字节写入

[expand.hepta](expand.hepta) 是独立编译器直接读取的 v9 汇编。编写时用仓内 Builder 生成 SSA 和基本块。f0 处理文件，f1 检查 UTF-8，f2 至 f7 处理区间、名称、十进制和进位，f8 展开指令，f9 至 f15 处理固定拼写。最多 256 项，地址可以到无符号 64 位最大值。每个写入保留独立常量和 store，前序写入在后续陷阱发生前仍然可见。

使用可信 Linux x86-64 检出。SEED 是[独立编译器](../../hia_worker_public_f0/standalone/README.md)的 standalone.elf 或相同字节的已验证 E3。从本目录运行。

```sh
python -I -B check_draft.py --seed "$SEED" < ../example.txt
python -I -B check_draft.py --seed "$SEED" --emit v2 < ../example.txt
python -I -B check_draft.py --seed "$SEED" --emit v1 < ../example.txt
python -I -B qualify_native.py --seed "$SEED" > "$OUT"
cmp qualification.json "$OUT"
python -I -B ../test_store8.py -v
```

[入口](check_draft.py)只在 HIA 展开器、原生 HIA 汇编前端、Core 准入和独立参考实现都成功时输出结果。默认报告保留原始字节位置和规范节点路径。精细诊断仍来自 Python。此入口不执行输入程序，普通 v2 语法保持不变。

[两轮相同记录](qualification.json)包含 37 份逐字节一致的展开和 49 份拒绝。恰好 1 MiB 的展开成功。输入超限一字节时外层读取器返回 3，最初按内部语法拒绝码 2 核对导致失败。复验分别要求外层 3 和内部 2，均不得有输出。

三个编码器共 52 次写入，恢复的完整 Core 与原版相同。三个结构合法但语义错误的样例在原生准入处被拒绝。另有四次作者入口拒绝和十一项既有测试，覆盖写入后陷阱、字节定位和禁止提前输出。未证明全部可能源文件均等价。
