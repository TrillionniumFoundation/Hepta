# 从真实记录构造阶段见证

[材料化器](../hia_overlap_materialize/) 原来由 Python 预先构造两份含 `trap user` 的接口见证，再交给 HIA 写入重叠页。本实验把这一步交给 [witness.hepta](witness.hepta) 的 `witness_pair`。它只接收 310 项长度表、两片完整的原始记录和独立的空输出缓冲。每个参数至多 1 MiB。

|参数|类型|字节|内容|
|---|---|---:|---|
|`lengths`|readbuf|2,480|全部 310 个规范函数记录的长度，原定义顺序，每项小端 u64|
|`first`|readbuf|1,041,370|下标 0 到 89 的完整函数记录，按原顺序紧接，无逗号分隔|
|`second`|readbuf|1,046,387|下标 90 到 193 的完整函数记录，同上|
|`out`|mutbuf|1,024|成功返回 962，前 514 字节是 approve_stage 见证，随后 448 字节是 prepare_stage 见证|

## 执行顺序与检查

1. 宿主核对固定压缩夹具和完整程序的身份。从原有两份压缩页仅取真实函数，恢复原始 310 项。将完整函数记录按材料化器的边界分为四片。两阶段分别位于第 1 和第 150 项，使用从零开始的下标。
2. HIA 的 `span` 读取全部长度，检查每项范围、四片总长和两条记录的确切长度。它用前缀和定位两条记录。后两片没有所需记录，只核对长度和，实际数据由后续材料化器使用。单项不超过 1,047,552，失败哨兵 2³² 大于任何一片。最多三个分段和相加，64 位无符号值足够。
3. `inspect` 先检查两个真实函数的规范入口、效果列表中的 trap、阶段名、参数界标和返回类型，再逐字节对照入口块与顶层声明的参数。两份预检均通过才允许写入。拒绝返回 4,294,967,295，保留原输出。第二份声明末端的参数差异也要在写入第一份见证前拒绝。
4. `append_stub` 复用真实入口至 ops 的开括号，关闭空操作列表，从声明复制参数，写入唯一的用户陷阱终结符，保留完整的原始声明后缀。输出大小分别为 32 + 1 + 172 + 37 + 272 和 32 + 1 + 139 + 37 + 239 字节。没有传入见证模板、字段偏移、阶段函数的单独副本或 Python 拼装的输出片段。
5. [run.py](run.py) 把返回的 962 字节直接交给固定的 `replay.execute` 生成两个页。封包、见证生成、写页期间禁止调用 `overlap.stub`、`overlap.project` 和 `replay.prepare`。只有两个页面都返回后才构造 Python 参考值，比对见证和页面全文，再调用原有的 `verify_program` 与 `overlap.bind`。

## 离线复验

基线为 Hepta `ef1cb894dd8954f8b1f4d7b0b387c2a113553671`。从可信仓库根目录运行，`H` 指向包含固定 Hepta 策略文件的干净根目录。本次 VM 使用 `0785eef9cebb818efdf88cfb31617acaeb839466`。如单独提取本目录，可传 `--overlap`、`--materialize`、`--fixtures` 指向对应目录。不要带入 `HIA_` 或 `HEPTA_` 环境开关。

```bash
P=experiments/hia_overlap_witness
C=experiments/hia_overlap_coverage
python3 -I -S -B "$P/run.py" --hepta "$H" --save-object witness.o >vm.json
cmp vm.json "$P/vm-reference.json"
sha256sum witness.o
readelf -Ws witness.o
python3 -I -S -B "$C/run.py" --hepta "$H" --masks masks.bin >coverage.json
python3 -I -S -B "$P/run.py" --hepta "$H" --masks masks.bin >joined.json
```

`--save-object` 及覆盖生成器的 `--masks` 需使用尚不存在的文件名。省略见证脚本的 `--masks` 时使用 Python 拓扑基准。提供文件时，先对照完整的 4,960 字节，再将该文件的原始字节交给材料化器。两条路径均通过完整性检查后，可加 `--pair` 或 `--page 1`、`--page 2` 输出对应原始字节。

[VM 记录](vm-reference.json) 包括见证器 1 个正例与 16 个拒绝、材料化器 8 个正常分片与 15 个拒绝。两个页面分别为 1,722,811 和 2,182,483 字节。逐定义和调用账本保持 310 个真实定义、3,377 处真实调用。正式检查器对整份 368,250 节点原程序的字节与字典均返回 `E_HIA_LIMIT`。该记录没有原生执行结果。

## 受控原生对照

以下命令用于已核对两个本地对象及其生成环境的隔离 Linux x86-64 LP64 主机。两个显式对象参数可以独立使用。只有提供绝对路径 `--manifest` 时才额外调用 [固定 M3 准入复核](../hia_overlap/native.py)。本实验不接受调用者提供的对象或动态库路径。

```bash
python3 -I -S -B "$P/run.py" --hepta "$H" --masks masks.bin \
  --witness-object 6d2e608435b84ea5f20541f2b3742e75824219f6a395a7920d5ff5923098c91e \
  --writer-object b58afd44444364e2e85c933736475704c813f4722b97e41ae7c2bd4fcb7bb4ec \
  --manifest "$MANIFEST" >native.json
```

见证器走正式 `invoke_byte_program`。沿用覆盖生成器的做法，在子进程启动前核对新构建对象、Core、导出和产物身份。材料化器走前一实验的固定对象与封存子进程。每次均比对只读输入、ABI 状态、返回码和整个输出缓冲，原生模式传递原生返回字节。双原生成功时应分别看到 17 和 23 次调用。已固定见证器 ELF 为 13,136 字节，正文为 11,768 字节，唯一导出 `witness_pair`，导入 `abort` 和 `memcpy`。

## 边界

仅支持此规范布局。字段偏移、阶段下标、记录长度和声明结构均针对本样例。HIA 检查两份参数拼写一致，仍依赖宿主核验源的确切身份，不能自行识别所有同步修改。宿主还负责压缩夹具恢复、记录序列化与分片、调用顺序、独立缓冲及其生命周期、发射和链接、最终复核与发布。这里只验证两份接口见证及页面的固定输入组合。见证不代替真实实现，页面和完整目标均不执行，不签发全程序通过或任意机器码安全的结论。
