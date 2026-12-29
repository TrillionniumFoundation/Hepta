# HIA 从加减计划直接生成 ELF 对象

[object.hepta](object.hepta) 是可单独自举工具链编译的 HIA v2 程序。输入由按签名顺序使用全部参数的加减计划、一个冒号和公开符号名组成。例如 `a+b-c:combine`，末尾不加换行。它检查 2 到 6 个位置参数、每个运算符及符号名。符号限定为 ASCII 的 C 标识符，长度 1 到 192 字节。输出包含代码、符号表、字符串表、节表和非执行栈声明。无需向 Agent 开放原始机器码输入。

指令生成沿用[原有 HIA 发射器](../emit.hepta)。对象写入部分改编自[原生标量发射器](../../../examples/hia_bootstrap/scalar_leaf_immediates_native.hepta)的清零、整数写入、节头、名称与符号表函数。单个输入只产生一个无导入、无重定位的 Linux x86-64 ET_REL。先校验整个计划和名称再写输出，输出缓冲区至少 872 字节。作为命令运行时，格式错误返回 2，标准输出为空。

## 本地重建

从仓库根目录运行。CLASSIC 和 FUSED 分别是[经典单文件汇编器](../../../examples/hia_assembler/README.md)与[合并 Core 汇编器](../../../examples/hia_selfhost_capacity/README.md)。OUT 是工作树外新建的私有可执行目录。只在核对相应汇编器身份后执行。

```sh
set -eu
D=experiments/hia_multi_leaf/native
"$FUSED" < "$D/object.hepta" > "$OUT/producer"
"$CLASSIC" < "$D/object.hepta" > "$OUT/second"
cmp "$OUT/producer" "$OUT/second"
printf '%s  %s\n' 76bbbeb3ae20010b78065335b7536351d0486ffe30540d500ed5556f6a74f79d "$OUT/producer" | sha256sum -c -
chmod 500 "$OUT/producer"
printf %s 'a+b-c:combine' | "$OUT/producer" > "$OUT/combine.o"
readelf -s "$OUT/combine.o"
```

## 独立核验

使用 Python 3.12、仓库依赖、Z3 4.15.4 和 GNU ld。在同一工具版本下复验以下记录。

```sh
python -IB "$D/check.py" "$CLASSIC" "$FUSED" > "$OUT/result.json"
cmp "$OUT/result.json" "$D/observation.json"
```

[记录](observation.json)覆盖 62 种符号组合的全集，每种用四个名字，共 248 个 ELF 对象。每一个都和原始 HIA 指令体加独立宿主对象写入器的输出逐字节相同。每种组合另选名为 combine 的对象，链接后独立检查最终 ELF 的五项条件，合计 310 个求解查询。原先计时的五个对象、最终映像和查询都逐一相同。20 个非法输入均拒绝。本次复验不调用生成的用户函数。

[Agent 接口](../../../examples/hia_assembler/agent_bridge/README.md)的可选 hia_asm_fold 现在直接使用这份 HIA 对象发射器。Agent 负责计划选择，验证器要求候选实现同一份受检 Core 语义，按字节上限给建议。仍依赖宿主检查、GNU ld 及 Z3，不能据此推出信任链消失、整仓优化或任意程序的安全性。
