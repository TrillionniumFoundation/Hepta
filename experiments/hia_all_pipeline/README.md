# 单进程汇编 HIA 文本、受限 v6 和基础 Core JSON

`hia-all` 是 2,641,920 字节的 Linux x86-64 静态 ELF。一次进程接收一份请求，通过静态调用在内存中完成发码。运行无需 Bash、Python、libc、动态加载器、子进程或临时文件。只向标准输出写入产物，不运行用户程序。

对 [Hepta 13127fd](https://github.com/TrillionniumFoundation/Hepta/tree/13127fddfeb53bae9c595f2df8f5b1cc92237fd9) 的[整批重放](batch.json)覆盖 502 个路径、943 次发码。**497 份直接使用原始源码，另外 5 份先由外部流程展开复合类型**。每次按既有独立回执核对输入和产物摘要、长度。441 对文本也在同一次重放中彼此逐字节对比。单侧产物总计 73,320,523 字节。

| 路径 | 数量 | 本次验证 |
| --- | ---: | --- |
| 原始 v1 文本 | 441 | 加上等义 v2 简写，共 882 次，含 4 对显式 v6 路径 |
| 原有 v2 文本 | 5 | 3 份源码自带导出，2 份外部声明 |
| 基础 Core JSON | 51 | 29 份自带导出，22 份外部声明 |
| 复合类型 JSON | 5 | 核对先前降级的基础 Core 与原程序的规范字节一致，原复合文档直接提交均被拒绝 |

## 构建

使用 Linux x86-64、4 KiB 页、可信且无并发写入者的私有可执行目录。ROOT 为上述固定检出，EXP 指向含本实验及相邻实验的源码目录，EMIT 是已核实的起始 HIA 发码器，SHA-256 为 `e154b06b5d39d833f5160de7f08c1b6c94e40cbcfffb6bf0d9115260ae8aae77`。准备和构建编排使用 Bash、GNU 文件工具、patch、sed、diff 和 prlimit。使用全新目录且只取完整成功的产物。

```sh
set -euo pipefail
umask 077
W=$(mktemp -d)
D="$EXP/hia_all_pipeline"
bash "$EXP/hia_x64_cold_suite/materialize.sh" "$ROOT" "$W/src"
bash "$D/build.sh" "$ROOT" "$W/src" "$EXP/hia_native_pipeline" "$EMIT" "$W/build"
A="$W/build/g3/hia-all"
```

[build.sh](build.sh) 将八份组件源码首行的 `selfhost_exec` 模块名换为 `pipeline_native`，编成可调用的平坦内核。两个准入配置共用同一份内核，调用时指定不同的工作区。第九份为[前一版帧头处理函数](../hia_native_pipeline/prefix.hepta)。[pack.hepta](pack.hepta) 生成启动、分支、系统调用和九个内核的 ELF 对象，打包协议为 `HIAXKL02`、小端 u64 模式和可选内核字节。模式 0 构建入口，1 至 9 对应构建脚本中的内核顺序。打包器只用于已核实的构建输入。原仓库的 HIA 静态链接器解析 12 个调用重定位。构建无需外部汇编器、外部链接器或 Python。

第一代由 EMIT 引导，第二、第三代分别由上一代的 `hia-all` 汇编[组件](sources.sha256)，再由当代工具打包、链接。三代[各 24 份产物](products.sha256)完全相同。第三代重新编译 `shared.hepta` 得到完整的原始 EMIT。最终 `hia-all` 的 SHA-256 为 `21b29fee067e4f9b6d88c1f8a52c8a2396fcc11919a80e11f541aaa3832d1cdc`。这个结果依赖可信种子和系统环境。

## 请求格式

程序不接受命令行参数。发送方把下面表格的字节串写入标准输入并关闭写端。标签是四个 ASCII 字节，紧接正文。HBE1 帧由 `HBE1`、小端 u32 借用上限和以 LF 结束的 `exports(name[,name...])` 组成。上限为 1 至 1,048,576。导出名为 1 至 128 个 ASCII 标识符，每个最长 128 字节。帧头只定义接口，实际借用对象的存活和所有权仍由调用方负责。

| 请求字节 | 原生处理步骤 |
| --- | --- |
| v1 或 v2 文本，前面可有 HBE1 帧或 `HBR1` | 拆分帧头，规范化正文，恢复帧头，直接发码。HBR1 显式选择有界递归模式 |
| `HBV1` + 受限 v6 汇编文本 | 原生前端转 Core，[v6 gate](../hia_v6_native_bridge) 先验收并限制为单个特定标量函数，转换为 v8，再次准入、渲染、发码 |
| `HBJ1` + 有导出的基础 Core JSON | 原始文档经 admit4，version 适配，适配后再次经 admit4，再由 render、normalize、emit 处理 |
| `HBJ1` + HBE1 帧 + 基础 Core JSON | 同样两次准入，使用 render-flat，规范化后把 HBE1 传给后端 |

两次 admit4 在独立的状态区和暂存区执行，每次各 4 MiB。只有返回零才可继续。version 将可接受的 v1–v7 适配为 v8，v8 和 v9 保持原样，拒绝反斜杠和含混版本标记。v6 文本专用路径保留原 gate 的 65,536 字节 Core 限制及适配后 1 MiB 准入配置。两个新入口都检查输出为 x86-64 ELF 可重定位对象的前 20 字节。没有自动猜测 JSON、切换到其他后端或失败后重试的路径。普通文本仍由原文本后端决定平坦机器码、ELF 对象或可执行文件类型。

```sh
"$A" < "$ROOT/experiments/hia_portable_assembly/example.hepta" > "$W/shift.o"
{ printf 'HBJ1HBE1\010\000\000\000exports(increment)\n'
  cat "$ROOT/examples/hia_program/counter.hepta"
} | "$A" > "$W/increment.o"
{ printf HBV1
  cat "$ROOT/benchmarks/hia_upstream_factorial/floor_reference.hepta"
} | "$A" > "$W/floor.o"
{ printf HBJ1
  cat "$ROOT/tests/fixtures/hia_payload_bound/legacy_core.core.hepta"
} | "$A" > "$W/chunk.o"
wc -c "$W/"{shift,increment,floor,chunk}.o
```

以上四个对象依次为 808、808、1,264、78,568 字节。程序映射 35 MiB 私有读写虚拟地址空间，各阶段使用独立缓冲区，互斥路径可共享同一片空间。栈和静态映像另计。完整请求、规范化后带帧的文本和发码结果各限 1 MiB，子步骤另有自己的预算。原 shell 的命令行模式、描述接口和指定文本产物类型的复查未移入此程序。旧流程能在加帧前去掉多余空白，输入容量边界与[上一版本](../hia_native_pipeline)相同。仅退出 0 才可取用结果。2 为输入拒绝，3 为容量限制，4 为检测到的系统或 I/O 错误，64 为调用参数错误。中途写失败可能留下部分输出。

## 差分、静态复核与批量重放

独立复核需要 CPython 3.12、原仓库 Python 依赖和 libseccomp.so.2。REF 指向[分立版九个工具](reference.sha256)，可用下方命令构建。NOMINAL 指向[复合类型实验](../hia_composite_five)生成的五份 `*.core.json` 所在目录。LEDGER 为[先前统一发码结果](../hia_unified_x64)的 `native-pairs.jsonl`，SHA-256 必须为 `271a1cdb2d21929b7ec883e59285c04a31fcaa6445ad9e3e4e2ac4227a848681`。这些对照材料只供验收使用。

```sh
bash "$EXP/hia_x64_cold_suite/rebuild.sh" "$W/src" "$EMIT" "$W/separate"
REF="$W/separate/g3"
python3 -IB "$D/author.py" "$ROOT" | cmp - "$D/pack.hepta"
common=(--root "$ROOT" --allocator "$EXP/hia_x64_allocator"
        --shorten "$EXP/hia_v2_corpus/replay.py"
        --inventory "$EXP/hia_x64_additional/products.json" --nominal "$NOMINAL")
timeout 220 python3 -IB "$D/check.py" "${common[@]}" --build "$W/build" \
  --reference "$REF" --v6 "$EXP/hia_v6_native_bridge/result.json" > "$W/report.json"
cmp "$W/report.json" "$D/report.json"
timeout 1800 python3 -IB "$D/batch.py" "${common[@]}" --tool "$A" \
  --ledger "$LEDGER" --jobs 3 > "$W/batch.json"
cmp "$W/batch.json" "$D/batch.json"
```

- [check.py](check.py) 比对九个分立工具从零基偏移 542 起的完整函数体，并用原 Core 解释器复算入口对象。398 次分立工具调用对应的 75 个成功请求与单进程输出完全相同。[报告](report.json)另记 34 个无输出拒绝，以及恰好 1 MiB 成功的样本。
- [readback.py](readback.py) 独立核对完整链接结果、选择路径、缓冲区参数、12 个调用和 49 个分支。逐一翻转 12 处调用位移的一个位，分别倒置 3 个准入零值测试，检查器全部拒绝。变异程序没有执行。
- [batch.py](batch.py) 使用上述 441 对回执和[其余 61 份清单](../hia_x64_additional/products.json)，按记录选择明确的帧格式。只运行核对过的工具，每次受限于 128 MiB 地址空间、8 MiB 栈、8 秒 CPU、10 秒墙钟和系统调用白名单。不开网络，也不加载样本产物。

读回只检查固定的入口和已绑定的内核字节。它没有证明内核针对任意输入正确，也没有证明所有产物可安全执行。该工具仅面向 Linux x86-64，未更换默认安装、MCP 服务或其他目标平台。
