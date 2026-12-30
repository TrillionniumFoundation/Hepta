# 旧版 multi_read_body 单行兼容补丁

给 [原始 HIA 656](https://github.com/TrillionniumFoundation/hepta-runtime/blob/27536d056f1e61517b6e3a02358461c034c149f6/hia/qualification/multi_read_body/v1/codec_reserved_native_build/reference/previous_body.hepta#L2757) 的独立副本应用 [reserved-zero.patch](reserved-zero.patch) 后，四组非空正文都能通过现有编码器，最终 JSON、交接帧及全工作区与 649 一致。测试包括 1、5、256 字节和含多字节字符、控制字符的双项输入。补丁作用于发包方 f15 的一个赋值。保留字写零，正文长度取自包长度，内容和长度计算均保持原样。

## 源头与适用边界

固定 Runtime 版本 27536d056f1e61517b6e3a02358461c034c149f6。仓内已经在 [作者伪码](https://github.com/TrillionniumFoundation/hepta-runtime/blob/27536d056f1e61517b6e3a02358461c034c149f6/hia/qualification/multi_read_body/v1/codec_reserved_native_build/authoring/multi_read_body.pseudo) 和[展开后的伪码](https://github.com/TrillionniumFoundation/hepta-runtime/blob/27536d056f1e61517b6e3a02358461c034c149f6/hia/qualification/multi_read_body/v1/codec_reserved_native_build/native/multi_read_body.pseudo) 将该字段写零。[生成器](https://github.com/TrillionniumFoundation/hepta-runtime/blob/27536d056f1e61517b6e3a02358461c034c149f6/hia/qualification/multi_read_body/v1/codec_reserved_native_build/authoring/author_multi_read_body.py#L130-L159) 要求修正前后只改 result_flow，且将修前版本的摘要写入回执。[来源清单](https://github.com/TrillionniumFoundation/hepta-runtime/blob/27536d056f1e61517b6e3a02358461c034c149f6/hia/qualification/multi_read_body/v1/codec_reserved_native_build/PROVENANCE.json) 明确记载旧 author 及差异原因。直接覆盖 reference/previous_body.hepta 会使生成器的历史对照失效。原仓直接使用 [649](https://github.com/TrillionniumFoundation/hepta-runtime/blob/27536d056f1e61517b6e3a02358461c034c149f6/hia/qualification/multi_read_body/v1/codec_reserved_native_build/native/multi_read_body.hepta) 即可。本补丁供仍使用旧原文的独立副本使用。

[prepare.py](prepare.py) 针对固定摘要生成副本，核实唯一变化在第 2757 行。带 --author-root 时直接读取并校验上述五个作者文件，包含 [NATIVE_ABI.md](https://github.com/TrillionniumFoundation/hepta-runtime/blob/27536d056f1e61517b6e3a02358461c034c149f6/hia/qualification/multi_read_body/v1/codec_reserved_native_build/NATIVE_ABI.md)，没有执行生成器。保留原件和原始台账。不增加覆盖路径，也不把历史样本的修复算入当前部署。

## 实际重放

- 两轮独立重放的 [results.json](results.json) 逐字节相同。每轮 20 次构建、768 次 HIA VM 与 Linux x86-64 原生调用，逐字节比对 582568704 字节。测试全部采用 [前批固定内存夹具](../hia_runtime_multi_read/samples.py)，无真实资源访问。
- 每组分别运行 656、649、由补丁产生并单独装配的 HIA。补丁路径调用 649 的零保留字参考规则，在结果中使用同一逻辑索引。主函数实际执行的是由 [source.json](source.json) 固定的新副本。没有借用 649 的输出补包。比较 trace_sha256 时对同源依赖使用统一索引。散列内容含逐步输入、完整回读、状态和角色。
- 修复前的四个非空样本均在首个编码帧暴露差异。此前每个输入与回读一致。该步输出与工作区仅保留字发生变化。长度 256 改变的是该字的小端第二字节。已复验两个原编码器对旧包的拒绝。空正文、双空正文、超长和非法 UTF-8 的旧行为均保持。
- 对补丁与 649 的 Core 比较先检查 52 个函数完全相同，再对 f15 就地展开纯常量并统一局部变量编号。保留指令与效果次序、参数类型、分支目的与返回值。两份结果相同。原生映像同为 209807 字节，两者有 659 个字节不同，落在零基偏移 131960 到 138333。没有据此推断机器码在所有输入上等价。

## 复验

使用 Python 3.12。D 代表本目录，A 指向 hia_runtime_multi_read，R 是上述 Runtime 源树。若仅有 791 份 .hepta，可将 R 指向保留原路径的输入集，并省去 --author-root 和 source.json 比较。T 必须为独立私有空目录，--output 以排他方式新建文件。

```text
python3.12 -IB "$D/prepare.py" --runtime "$R" \
  --author-root "$R/hia/qualification/multi_read_body/v1/codec_reserved_native_build" \
  --output "$T/compatibility.hepta" > "$T.source.json"
cmp "$T.source.json" "$D/source.json"
python3.12 -IB "$D/test_compat.py" --runtime "$R" --fixtures "$A"
```

完整重放沿用 [前批环境](../hia_runtime_multi_read/README.md) 所列 H、F、B、C、LEDGER、SEED、W，并给 T2 指定另一个支持执行的私有空目录。原件和候选的来源摘要、Core、HIA 直接装配输出及可用操作必须先通过核对。

```text
python3.12 -IB "$D/replay.py" --root "$H" --runtime "$R" --ledger "$LEDGER" \
  --compiler "$SEED" --dispatch "$W/hia-linux-x86_64/hia" --scratch "$T2" \
  --first "$F" --second "$B" --base "$C" --fixtures "$A" > "$T2.results.json"
cmp "$T2.results.json" "$D/results.json"
```
