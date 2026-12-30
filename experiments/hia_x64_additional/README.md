# 补齐固定版本的 502 个 .hepta 源文件

[基准版本](https://github.com/TrillionniumFoundation/Hepta/tree/13127fddfeb53bae9c595f2df8f5b1cc92237fd9)有 6,426 个受跟踪文件，其中 502 个以 .hepta 结尾。这里固定检查这 502 个路径。它们使用同一份 HIA 编写的 x86-64 发码程序，SHA-256 为 `e154b06b5d39d833f5160de7f08c1b6c94e40cbcfffb6bf0d9115260ae8aae77`。其 131 函数、1,628 块汇编源码在三个连续代次都生成相同的 674,002 字节可执行文件。结果适用于 Linux x86-64 的实验工具链。

| 输入形式 | 路径数 | 证据及调用条件 |
|---|---:|---|
| v1 汇编 | 441 | 同时重跑机械生成的 v2 简写。882 次发码和先前[统一后端](../hia_unified_x64)的整份清单完全相同。 |
| 原有 v2 汇编 | 5 | 三份使用源码导出，另两份使用外部导出清单。 |
| 基础 Core JSON | 51 | 原始版本验收、版本适配、复验、HIA 渲染和发码。 |
| 复合类型 JSON | 5 | 经[十六个 HIA 镜像](../hia_composite_five)降为基础 Core。独立检查规范字节后再走上述步骤。仍使用 Python 传递数据和调用各阶段。 |

[新增的 61 份对象](products.json)共 253,344 字节、93 个导出。按源码字节去重后是 60 份输入。38 个对象需要调用方链接 calloc 和 free。全量检查以路径为单位，不把两个语法版本、多次运行或多个导出当作不同的源文件。原有 441 份中含裸码、可重定位 ELF 和可执行文件。所有样本都能发码，不能据此推断全语言正确性、生产就绪或所有样本都已执行。

基准以后本系列又增加 ARM64 启动生成器、运行时生成器、本目录的版本适配程序以及两份[分配器源码](../hia_x64_allocator)。[独立重放](new.json)核对这五份 v1 与 v2 以及同一发码器的结果。合计 507 条路径。这些增量不计入原始 502。

## 变更范围

- 支持将 mutbuf 实参传给只读形参。现在先读取被调者签名，再按形参检查共享。若同根参数之一可写，仍拒绝。其他指令、控制流边和所有者的重复检查保留。 [用例](controls.json)也覆盖先使用后定义的函数。
- 函数与入口块仍限 16 个参数。非入口块可传最多 25 个参数。第 17 至 25 个位置只接受整数与布尔值。块描述符每个槽占 8 字节，最末槽结束于 232，后继区从 288 开始。资源关系仍限于前 16 个位置。
- 内部返回值从 3 个扩到 5 个。函数记录在偏移 192–231 保存类型，272–311 保存来源。操作输出列表和返回值消耗列表迁入独立的暂存空间。五结果调用的返回区使用栈帧底部起算的 480–559 字节，十六个参数最多占 256 字节。外部包装器仍受原 ABI 限制。
- [验证器](../hia_core_admit_wide)给状态和解析区各 4 MiB。输入依然限制在 1 MiB。[适配程序](version.hepta)要求恰好一个未转义的基础 Core 版本字样，拒绝反斜杠和含混标记。v1–v7 仅改为 v8 对应的版本字节，v8 和 v9 原样保留。旧版和转换版均须通过完整的原生 Core 检查。范围限于本次可表达的版本和程序，不提供任意语法之间的等价定理。
- 安装使用经过校验的 HIA 源码差异和可信初始工具。[生成器](author.py)用于独立复核差异。两个命令入口通过 Bash 编排固定的 HIA 程序。日常处理汇编和基础 Core 无需 Python。复合类型阶段、试验驱动、独立检查和参考执行仍依赖宿主。

## 使用与复验

从可信的私有构建目录操作，禁止并发写入。延用[原构建](../hia_unified_x64/README.md)的 ROOT、SEED、W、LEDGER。其中 ROOT 为干净的基准检出，原构建位于 W/build。LEDGER 为原始 441 对回执，摘要以 519b1e87 开头。以下 D 指向本目录的绝对路径。需要 Python 3.12 和 z3-solver 4.15.4.0 进行独立检查。包内程序不执行输入产生的对象。

~~~sh
set -eu
umask 077
bash "$D/../hia_core_admit_wide/build.sh" "$ROOT" "$W/build/bin/hia-x64" "$W/wider" --controls
python3 -IB "$D/../hia_core_admit_wide/check.py" "$ROOT" "$W/wider" > "$W/wider.json"
cmp "$W/wider.json" "$D/../hia_core_admit_wide/result.json"
bash "$D/install.sh" "$W/build" "$W/wider/bin/admit4" "$W/current"
BIN="$W/current/bin"
"$BIN/hia-json-core" exports 8 increment < "$ROOT/examples/hia_program/counter.hepta" > "$W/increment.o"
"$BIN/hia-json-core" elf < "$ROOT/tests/fixtures/hia_payload_bound/legacy_core.core.hepta" > "$W/chunk.o"
"$BIN/hia-x64" exec-wide < "$W/current/shared.hepta" | cmp - "$BIN/emit"
python3 -IB "$D/../hia_composite_five/replay.py" --root "$ROOT" --seed "$SEED" --out "$W/composite"
PYTHON=$(command -v python3) bash "$D/conformance.sh" "$ROOT" "$W/build" "$W/current" "$W/composite" "$LEDGER"
python3 -IB "$D/new.py" "$ROOT" "$BIN" | cmp - "$D/new.json"
~~~

脚本校验 18 项成功用例和 42 项拒绝，重放 441 对、其余 61 个文件及 ELF 符号表。随后执行固定的[借用接口对照](abi.json)及[整数对照](numeric.json)。保留脚本首行打印的私有结果目录，可供后续独立调用核验。勿执行其他来源或未经核验的产物。本实验不更改默认发布、线上服务或设备策略。

## 实际链接和调用

[调用对照](../hia_additional_calls)使用上面脚本产生的 products.json 作为其 LEDGER，使用同目录的 objects 作为 OBJECTS。它核验 61 个输入路径，涵盖 58 份按内容去重的对象、93 个导出实例和 66 个不同名字。共 855 次调用中，798 次正常返回与参考实现一致，57 次参考陷阱均在隔离调用时观察到 SIGILL。92 个导出有正常返回，另一个是固定触发空链陷阱的 chain_empty_head。单个信号无法判定准确的陷阱原因。
