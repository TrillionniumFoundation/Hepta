# HIA 进程内重建汇编器

`hia-self` 增加一条自举入口。用一个 ELF 和仅含 HIA 源码的输入流即可重建整个 ELF。启动一次，依次完成 13 个模块的规范化与发码、14 个对象的构造、一次静态链接。运行中没有临时文件、外部汇编器、外部链接器、Python 或 Bash 调度。启动和对照可以使用操作系统的常规命令。

~~~sh
./hia-self < rebuild.bundle > next
cmp hia-self next
~~~

| 固定产品 | 字节 | SHA-256 |
| --- | ---: | --- |
| hia-self | 3,981,312 | `5bc24e4c9d15015e0d18a2395b8eb04381cc5c096b205a9cee50da2e3166c8fe` |
| rebuild.bundle | 2,938,159 | `a1f9a63f5c1337327f9e0714f26edae8f623c3cb1cd378ea41a560dbf664fc15` |

在 Linux x86-64、4 KiB 页上测试。三代输出逐字节相等。另用[独立对照](variation.py)在首模块比较前增加一条幂等的按位或，将其结果用于原比较。改变源码后编出的第二种可执行文件与前一版工具分步发码、包装、HIA 静态链接及独立重建的结果完全一致。第二种文件可以重建自己，也能从原源码恢复第一种文件。[实测数据](variation.json)记录了两种产物。没有做异源编译器的互证，仍需信任初始工具。

## 源码协议

输入由 ASCII `HIABLD01` 和 13 个有序条目组成。每条是无符号 64 位小端正文长度和这段 HIA 源码。开头无总数字段，末尾不接受额外字节。[frame.sh](frame.sh)仅作拼接。自举调用本身直接消费这一份流。前 11 个条目构成日常汇编器，第 12 个生成调度器并包装对象，第 13 个静态链接。调度器的实际发码逻辑也在第 12 个条目内。所有条目都以源码提供。

顺序为 prefix、normalize.flat、shared.flat、frontend.flat、gate.flat、admit.flat、version.flat、render.flat、render-flat.flat、enum、lower、pack、linker，各自加 `.hepta`。整个请求上限 4 MiB，单条 1 MiB，链接包 8 MiB，ELF 4 MiB。普通汇编仍使用原有 1 MiB 总长上限。只使用退出码 0 且通过独立验证的输出。任意换序、换源可能生成行为不同的程序，不能把格式检查当作来源认证。

## 证据边界

- [完整样本重放](batch.json)包含 502 份原文和 441 份短写法。另对五份复合程序返回的 Core 单独比对。未执行样本对象。
- [新增源码核对](extra.json)在原 502 份路径和摘要上逐项核对新增 HIA 源码。程序可用 [extra.py](extra.py) 针对更新的完整检出再跑。额外输入采用宿主 Core、两个汇编器及可用的 v2 写法交叉比对。两版共用核心发码器。
- [受限重建](controls.json)允许启动、匿名映射、读写、进程控制和退出所需的八种 Linux 系统调用。12 个格式及边界用例均无部分输出。该测试限制系统调用种类，没有将进程控制、已有文件描述符及所有参数逐条形式化。
- 此入口不改变 HIA 支持的语言子集，也未把现有宿主验证器、测试、MCP 服务、设备部署或整个仓库迁移到 HIA。没有证明任意汇编器输出正确或原始程序没有逻辑缺陷。

## 从上一版复现

从[固定检出](https://github.com/TrillionniumFoundation/Hepta/tree/13127fddfeb53bae9c595f2df8f5b1cc92237fd9)取得 ROOT。BRANCH 指含本提交的完整检出。先按[上一版](../hia_complete_nominal)构建，或解压其经过独立校验的发布包。A 指向 hia-complete，INPUTS 为对应构建目录或发布包的 src 目录。只使用受信任的私有可执行目录。需要 Bash、GNU 文件工具、sed 和 util-linux。

~~~sh
set -euo pipefail
umask 077
W=$(mktemp -d)
EXP="$BRANCH/experiments"
D="$EXP/hia_inprocess_build"
N="$EXP/hia_complete_nominal"
bash "$D/build.sh" "$A" "$INPUTS" "$W/cold"
B="$W/cold/hia-self"
"$B" < "$W/cold/rebuild.bundle" > "$W/new"
cmp "$B" "$W/new"
~~~

第一条构建命令将上一版提升为首个 hia-self，之后再让生成的程序集成重建三次。该起始过程额外使用一个 HIA 过滤器包装器。过滤器不在 13 个自举源模块里，后续重建直接调用已链接的 HIA 发码和链接模块。构建说明中的 Python 仅用于核对与可选再生成。复核环境包括 CPython 3.12、Hepta 依赖和 libseccomp.so.2。

~~~sh
python3 -IB "$D/author.py" "$ROOT" "$EXP/hia_all_pipeline" "$EXP/hia_composite_native" "$N" | cmp - "$D/pack.hepta"
python3 -IB "$D/check.py" "$EXP/hia_x64_allocator" "$W/cold" | cmp - "$D/controls.json"
python3 -IB "$D/variation.py" --assembler "$B" --allocator "$EXP/hia_x64_allocator" \
  --base "$A" --frame "$W/cold/rebuild.bundle" --work "$W/variation" | cmp - "$D/variation.json"
python3 -IB "$D/extra.py" --branch "$BRANCH" --root "$ROOT" --assembler "$B" --base "$A" > "$W/extra.json"
sed 's/801f1099dc08ff2b0aa14096f44d7746830742720cd109782bf20c1bd176376e/5bc24e4c9d15015e0d18a2395b8eb04381cc5c096b205a9cee50da2e3166c8fe/' "$N/batch.py" > "$W/batch.py"
python3 -IB "$W/batch.py" --root "$ROOT" --allocator "$EXP/hia_x64_allocator" \
  --shorten "$EXP/hia_v2_corpus/replay.py" --inventory "$EXP/hia_x64_additional/products.json" \
  --tool "$B" --ledger "$N/native-pairs.jsonl" --jobs 2 | cmp - "$D/batch.json"
~~~

若检出后增添了新的 .hepta 文件，extra.json 的新增清单会随之扩大。原始批次和新增文件分别核对，不用新增数量代替既有样本复现。
