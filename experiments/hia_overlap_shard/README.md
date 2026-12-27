# 用 HIA 从原文提取连续函数分片

[shard.hepta](shard.hepta) 接收固定的 `full_handoff` 规范字节和 HIA 产生的 310 项长度表，自行决定每片包含的完整函数，跨物理页复制记录并去掉函数之间的逗号。导出 `extract_shard`，采用 `hia-asm.v2`、原语 Core v9 和 Linux x86-64 的直接借用字节 ABI。

## 接口

[shard.py](shard.py) 提供以下调用。先在独立的单线程 Python 进程中设置可信 Hepta 导入路径，例如调用已有的 `overlap.policy(root)`。使用 `python3 -I -S -B`，清除 `HIA_` 与 `HEPTA_` 环境选择器。

```python
shards, report = shard.extract(raw, lengths, pin)
```

`raw` 和 `lengths` 须为不可变 bytes，且摘要与固定样例相同。后者恰为 2,480 字节，按原定义顺序包含 310 个小端 u64。传入 `pin=None` 只做正式 VM 回放和直接发射。指定下方固定摘要后还会执行原生差分。返回的列表中每个元素是 `(起始下标, 记录数, 有效载荷字节)`，可直接传给 [见证器](../hia_overlap_witness/) 的 `extract` 和 [材料化器](../hia_overlap_materialize/) 的 `execute`。

宿主只把输入按物理地址每 1 MiB 切一次，前三页各 1,048,576 字节，最后一页恰好 260,008 字节。四页、长度表均为独立 readbuf，另传分片号 0 至 3 的 u64 和独立 1 MiB mutbuf。宿主不解析原始 JSON，不解码输入长度表，也不向 HIA 传递记录起点、分组或预选片段。HIA 在输出前部以三个小端 u64 写入起始下标、记录数和有效字节数，后接连续的原始函数记录。返回的 u32 是有效字节数。拒绝时返回 4,294,967,295 并保留整个输出。

## HIA 内的计算

每次调用先验证四页、表、输出尺寸及文档前后缀。扫描从偏移 14 开始，每项读取长度并检查上限、括号和分隔字节。最后一项要求记录结束于偏移 3,405,678，随后恰好是规范尾部。所有 310 项检查结束前没有输出写入，包括仅请求第 0 片时。

当前片累计长度加下一条记录后若严格大于 1,047,552 字节，先切到新片再计入该条记录。选中片的起点、原文位置、数量、字节数全部保存在 HIA 的块参数中。每片连同 24 字节描述头都不超过 1 MiB。完成检查后，HIA 按选中记录的真实长度复制并跳过分隔符。单条合法记录短于物理页，最多跨一个边界。实际跨页的记录下标为 90、195 和 292。

|编号|起始下标|记录数|有效载荷字节|VM 步数|
|---:|---:|---:|---:|---:|
|0|0|90|1,041,370|32,613|
|1|90|104|1,046,387|33,089|
|2|194|98|1,044,966|32,885|
|3|292|18|272,632|30,029|

这些固定参考值与载荷摘要只用于核对已经返回的结果。集成接口每次做 4 个正常调用。独立 CLI 再做 17 个拒绝对照，覆盖输入页、长度表和输出截短，分片号、包头、包尾、逗号、首尾大括号异常，长度为零、超限、溢出和偏移变化。第 0 片请求也要求正确拒绝最后一页或最后一条记录的损坏。

## 离线复验

以 `9787ad4997310d290a0a3ab182a6a4f977de2172` 为基线。在可信仓库根目录执行。若已有固定的原文和 HIA 长度表，直接使用对应的 `--raw` 与 `--lengths`，省略第一条 Python 命令。新建的输出文件与目录须事先不存在。

```bash
P=experiments/hia_overlap_shard
python3 -I -S -B "$P/fixture.py" --output sample
python3 -I -S -B "$P/shard.py" --raw sample/whole.raw --lengths sample/facts.lengths \
  --save-shards parts --save-object shard.o >vm.json
cmp vm.json "$P/vm-reference.json"
sha256sum shard.o parts/*.bin
readelf -Ws shard.o
```

如将本目录独立提取，两脚本均可传 `--hepta` 和 `--overlap`，夹具工具还可指定 `--evidence` 指向 `hia_context_evidence`。

[fixture.py](fixture.py) 是可选的上游测试数据准备工具。从旧的两份压缩档案按固定字节区间恢复完整原文并核对身份，不解析记录。随后单独复用 [native-module-facts](../hia_context_evidence/native-module-facts/) 的历史 VM 读取器。31 次调用共 27,669,612 步，得到 119,568 字节元数据。仅原样取出各固定宽度元数据行的 8 字节长度字段。该旧读取器使用整份输入的 VM 适配，不属于新的 1 MiB 原生借用接口。分片器接收独立传入的长度表，不要求这个历史读取器参与实际运行。

[vm-reference.json](vm-reference.json) 是正式 VM 的回放记录。另一次 VM 联测将 4 片实际输出直接传给冻结的见证器和材料化器，得到 962 字节见证和 1,722,811、2,182,483 字节的两页，均与原批准的审计页一致，并通过原 `verify_program` 的字节和字典复核。原始 368,250 节点整体上限没有改变。

## 可选原生复核

在隔离的 Linux x86-64 LP64 主机核对本地对象、可信发射器和 GNU ld 环境后才指定以下参数。唯一导出为 `extract_shard`，对象为 16,840 字节，正文为 15,429 字节，外部符号为 `memcpy` 与 `abort`。

```bash
python3 -I -S -B "$P/shard.py" --raw sample/whole.raw --lengths sample/facts.lengths \
  --shard-object ed3cde9ab36ebc1921ce3e12ead9f9c534005af3a72e1af9d3cca2bbbe94616f
```

使用仓库的 `invoke_byte_program`，在密封子进程启动前再次核对本地构建回执。每次比对只读范围、标量、ABI 状态、Core 返回值和完整输出。选择原生时向调用者返回原生字节。VM 记录未包含原生执行结果。

## 边界

HIA 核对的是固定规范样例的包络和记录边界。宿主负责输入的完整身份、上游长度表来源、物理分页、独立缓冲区的存活与不可变性及控制器的验证、链接和交付。形状检查不能识别所有等长内容替换。没有通用 JSON 解析、任意程序的机器码精化证明、完整程序批准或输入目标执行。
