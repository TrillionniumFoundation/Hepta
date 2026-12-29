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

## 用 HIA 完成链接

[link.hepta](link.hepta) 是一份 64 位 Linux x86-64 单导出链接器。输入是前述发射器的完整对象，或者 HIA 汇编器带有内部函数和公开包装入口的对象。两类对象的节顺序不同。链接器检查文件大小、节表、入口范围和符号长度，重建对象的全部预期字节并逐字节核对。它随后写出动态及静态符号、两种符号查找表、程序头、动态表、非执行栈、RELRO 与分离的只读和代码段。函数体直接复制到代码段，无可选优化。只接受指定的单导出对象布局，正文上限 4,096 字节，不能解析依赖或者重定位。

此程序不执行对象，也无法独立判定输入机器指令是否安全。只能对可信工具链的受检对象使用。独立的最终映像验证和执行授权仍然必要。只需使用上文的 FUSED、OUT 和 D 即可手动生成一个共享对象。

```sh
set -eu
"$FUSED" < "$D/link.hepta" > "$OUT/hia-link"
printf '%s  %s\n' 9f5cd35da1c19efbf50177905a029cc5da446aed94c8f049a20e553ec113fb78 "$OUT/hia-link" | sha256sum -c -
chmod 500 "$OUT/hia-link"
"$OUT/hia-link" < "$OUT/combine.o" > "$OUT/combine.so"
```

[实际对照](links.json)由[独立驱动](check_link.py)运行。复验命令会调用 GNU ld 作对照，并在通过独立证明及文件绑定后执行测试函数。它仅适合可信开发机。五个原始计时案例也在这 62 种加减计划内。

```sh
python -IB "$D/check_link.py" "$CLASSIC" "$FUSED" > "$OUT/links.json"
cmp "$OUT/links.json" "$D/links.json"
```

- 两个不同的自举汇编器生成相同的 28,524 字节链接程序。
- 62 个原始对象和 62 个优化对象均与 GNU ld 参考映像逐字节相同。每项保留 5 个求解结果的输入摘要。限定范围内共 620 项，前述 310 项在其中。另有 42 次格式错误输入拒绝。比较固定导出名 combine，不声称任意符号名与全部链接器版本具有同一字节布局。
- 在加载前检查完整对象和共享映像。在调用前后核实同一密封文件和实际 RX 映射。2,746,288 次返回值对照全部一致。两参数穷举所有字节组合，三至六参数对每个输入使用 0、1、127、128、255 的笛卡尔积。两组均使用全零和全一的高 56 位。更一般的高位由符号模型覆盖。
- 这批结果能说明这 124 个确切产物的性质。链接器自身的一般正确性、操作系统与处理器均未证明。默认 MCP 配置保留 GNU ld，对这个受限配置可以显式选择 HIA。
