# 502 份固定样本全部从原文发码

`hia-complete` 是面向 Linux x86-64、4 KiB 页的静态 HIA 程序，3,743,744 字节，SHA-256 为 `801f1099dc08ff2b0aa14096f44d7746830742720cd109782bf20c1bd176376e`。同一个命令支持既有 HIA v1/v2 文本、缓冲区导出、受限 v6、基础 JSON 和这次的复合类型 JSON。运行时仅需这个 ELF。输入读自标准输入，输出写到标准输出。非零退出一律舍弃输出。

[批量记录](batch.json)重新读取[固定检出](https://github.com/TrillionniumFoundation/Hepta/tree/13127fddfeb53bae9c595f2df8f5b1cc92237fd9)的 502 个源码文件。441 对 v1 和 v2 文本、5 份已有 v2、51 份基础 JSON 和 5 份原始复合 JSON 共发码 943 次，产物和历史摘要逐个相同。5 次额外 HBC0 请求核对规范 Core。批次不读取任何预展开的 Core 文件，也不通过宿主展开复合程序。它使用 Python 组织请求、生成短拼写和读历史摘要。

## 两个可检查的入口

- `HBC0` 加复合原文，返回已通过基础 Core 准入的规范 JSON。
- `HBC1` 加同样原文，先做同一检查，升级版本后再准入，随后直接生成 x86-64 ELF 可重定位对象。调用方和相应分配能力仍须链接。
- 其余协议继承[原单文件工具](../hia_all_pipeline)。两种复合请求都限 128 KiB 正文。输入内容包含声明，协议不接受主机路径和中间对象引用。

HIA [打包器](pack.hepta)给记录与枚举内核及[任务内核](lower.hepta)各保留一个静态调用点。只有第一内核明确返回 INVALID 时才进入第二内核。两个内核的声明域不同，重新初始化解码和状态表。两个内核都不能跳过独立 Core 检查。任务内核复用[任务签名与辅助函数](../hia_task_protocol)和[链实现](../hia_chain_native)，依据原文解析状态、变体、字段和调用。它为每个函数先分配所有块参数，再按首次调用次序分配内部名称。相同协议和动作只生成一次辅助函数，末尾按首次调用顺序重建，并核对结束编号。

| 原始文件 | 规范 Core 字节 | ELF 对象字节 |
| --- | ---: | ---: |
| partial_record.hepta | 1,312 | 1,672 |
| stored_loan_record.hepta | 1,781 | 1,600 |
| generic_owned_enum.hepta | 4,267 | 3,000 |
| cooperative_task.hepta | 24,919 | 11,312 |
| composite_v2.hepta | 33,381 | 15,936 |

[差分记录](report.json)含 138 个接受输入、129 个不同 Core、127 个参考实现也判非法的输入、3 个合法但超范围的输入及 5 个错误封装对照。每个接受输入都在原文发码后以独立宿主验证器核对 Core，旧工具对该 Core 发码后核对对象。所有非法和超范围输入均检查两个入口的状态与空输出。[链接检查](readback.py)复核 14 处重定位和请求分派的 59 个跳转。程序名中的 complete 仅指固定清单。未声称覆盖全部语言特性、整个仓库后续新增输入或任意机器上的正确性。

## 复现

ROOT 为上面的固定检出，EXP 为含本目录的 experiments。EMIT 是受信任的 HIA 发码器，SHA-256 为 `e154b06b5d39d833f5160de7f08c1b6c94e40cbcfffb6bf0d9115260ae8aae77`。使用私有可执行工作目录、GNU Bash、coreutils、diffutils、patch、sed、util-linux。下面的构建和重建不使用 Python、外部汇编器或外部链接器。

~~~sh
set -euo pipefail
umask 077
W=$(mktemp -d)
D="$EXP/hia_complete_nominal"
R="$EXP/hia_composite_native"
E="$EXP/hia_enum_native"
C="$EXP/hia_chain_native"
bash "$EXP/hia_x64_cold_suite/materialize.sh" "$ROOT" "$W/src"
bash "$D/build.sh" "$ROOT" "$W/src" "$EXP/hia_native_pipeline" "$E" "$EMIT" "$W/build"
A="$W/build/g3/hia-complete"
bash "$D/rebuild.sh" "$A" "$W/build" "$W/rebuilt"
cmp "$A" "$W/rebuilt/g3/hia-complete"
input="$ROOT/examples/hia_program/cooperative_task.hepta"
{ printf HBC0; cat "$input"; } | "$A" > "$W/task.json"
{ printf HBC1; cat "$input"; } | "$A" > "$W/task.o"
sha256sum "$W/task.json" "$W/task.o"
~~~

单种子重建只复制清单中的 15 份 HIA 源码和一个起始 hia-complete。每代重新生成打包器、链接器和其余模块。连续三代各 28 件产物一致，且单文件工具逐字节复制了种子。宿主仍承担文件传输、建目录、资源限制、调用次序和比较。初始工具、源码、ABI 与硬件仍是信任假设。

复核需 Python 3.12、Hepta 依赖和 libseccomp.so.2。BASE 是上一代 hia-nominal，LEDGER 指向本目录中[逐项历史摘要](native-pairs.jsonl)。前两行可选再生成作者源码。

~~~sh
python3 -IB "$D/author.py" "$ROOT" "$R" "$E" "$EXP/hia_task_protocol" "$C" | cmp - "$D/lower.hepta"
python3 -IB "$D/pack_author.py" "$ROOT" "$EXP/hia_all_pipeline" "$R" | cmp - "$D/pack.hepta"
common=(--root "$ROOT" --allocator "$EXP/hia_x64_allocator"
        --shorten "$EXP/hia_v2_corpus/replay.py" --inventory "$EXP/hia_x64_additional/products.json")
python3 -IB "$D/check.py" "${common[@]}" --records "$R" --enum "$E" --chains "$C" \
  --build "$W/rebuilt" --baseline "$BASE" > "$W/report.json"
cmp "$D/report.json" "$W/report.json"
python3 -IB "$D/batch.py" "${common[@]}" --tool "$A" --ledger "$D/native-pairs.jsonl" --jobs 3 > "$W/batch.json"
cmp "$D/batch.json" "$W/batch.json"
~~~

## 支持边界

任务状态必须是两字段泛型记录，第一项在 v1 为 buffer，在 v2 为 chain，第二项及任务结果为整数。pending 和 ready 各含一个字段。至多 24 个源函数、每函数 32 个源码块、每块 128 条操作、每函数 384 个 SSA 定义。支持规定集合中的原语、checked 和 wrap 整数转换、协作式任务、借用记录和受限的链结果匹配。保留单记录和泛型枚举内核原有范围。任意类型组合、更大的清单、特定 ABI、后端容量和下游宿主运行要求仍各有约束。三代相等、样本相等及分支读回不构成通用编译正确性或安全证明。
