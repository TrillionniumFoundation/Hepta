# 完整的 HIA 头部判定

[probe_header.hepta](probe_header.hepta) 用 HIA v9 实现了官方 `probe_assembly_header` 在 bytes 输入上的标记和版本判定。首行长度不限于 64 字节，遇到前置注释或 Unicode 空白也由 HIA 处理。程序不使用前一轮的 ASCII 快速分类器、不回调 Python，也不生成或执行输入里的代码。这个判定只用于分流，后续语法检查和 Core 验证仍然必要。

## 调用方式

内层函数 `probe(readbuf, start, end) -> u64` 读取半开区间。外层 `emit` 接受串联的 1 到 4,096 条记录，每条是 8 字节无符号小端长度和相应的源码字节。输出按同一顺序每条一个字节。长度为零的记录表示空源码。空批次、超量、截断、长度超过余量或输出没有空间时返回 `0xffffffff`，调用者应丢弃本批输出。长度与计数检查发生在逐条处理中，早期记录可能已经写入缓冲区。

| 输出字节 | assembly_marked | accepted_header |
| ---: | --- | --- |
| 1 | true | hia-asm.v1 |
| 2 | true | hia-asm.v2 |
| 3 | false | null |
| 4 | true | null |

程序只处理字节串。Python 对 str 的编码、非文本类型和编码异常由调用者负责。本次没有更换现有 CLI 或服务。每个测试包至多 768 KiB，真实可接收长度还受自举驱动的输入和输出缓冲区限制。

## 语义要点

- 忽略起始的空格、制表符、CR 和 LF。在第一个有效行之前遇到 `#`，就跳至下一个 LF 并记录曾有前置注释。带前置注释的 v1 保留标记但不接受版本，v2 仍可接受。
- 按字节识别 `hia-asm.`、`v1` 和 `v2`。空尾部通过，非空尾部的首个 Unicode 标量必须满足 Python 的 `isspace()`。按 Python 使用的 Unicode 15.0.0 数据共有 29 个空白码点，包括 U+001C 到 U+001F。
- `utf8_width` 和 `decode` 检查首字节、剩余长度、连续字节、最短编码、代理区和 U+10FFFF 上界。在原本能接受的版本后，即使第一个字符满足空白，也必须确认同一行的剩余字节均为合法 UTF-8。LF 后的内容不参与首行判断。
- 官方按行去掉尾部空格、制表符和 CR。HIA 保留这些字节进行判定。它们均是合法单字节空白，不能修补截断的多字节字符。尾部仅由它们组成时，两种处理均可接受。版本初检已经失败时可直接给出 4，无需再解码尾部。

## 实测范围

固定 X 将原始源文件和经主前端重排的规范源文件编译成相同的 12,065 字节产物。源码 SHA-256 为 `79d4b2afd56eddd278f64eeb02a5af9110699e3a9ec4ccc769bb944ce69a72be`，产物为 `39cfd7a30af636b3ba2fca13db7ca93b0618e3b435df8973f4b1e6f43ca2f57f`。

[差分记录](probe-complete.json) 覆盖 693 个有效输入包的 **2,397,011 项**，每个输出均与原始 Python 函数一致。另有 8 种畸形封包被拒绝。

| 测试 | 记录数 | 观察 |
| --- | ---: | --- |
| 既有前端样例 | 36,160 | 含此前必须回退的情况 |
| 前置内容与注释 | 624 | 包括非法字节、未知标记和 CRLF |
| 全部 Unicode 标量紧随版本 | 1,112,064 | 恰有 29 个得到 v2 |
| 全部 Unicode 标量位于空白之后 | 1,112,064 | 全部得到 v1 |
| 每种两字节后缀 | 65,536 | LF 会结束当前行 |
| UTF-8 边界 | 69,888 | 含越界、过长、代理区、截断 |
| 长度边界 | 64 | 覆盖长注释和后段非法字节 |
| 固定仓库的 .hepta 文件 | 611 | v1 为 483，v2 为 72，无标记 56 |

这是有限差分验证。覆盖每个 Unicode 标量在两个位置上的行为，未穷尽任意长度字节串，亦未给出机器码形式证明。前一轮 [快速路径耗时](SOURCE_HEADER.md) 不适用于本实现。

```bash
taskset -c 1 "$P" -IB check_probe_header.py --source-root "$M" --tree-root "$T" --compiler "$X" > probe-complete.json
"$P" -IB check_probe_header.py --source-root "$M" --tree-root "$T" --replay probe-complete.json | cmp - probe-complete.json
```

首次命令核对发射产物并执行固定的 HIA 程序。回放重新生成测试流、Python 答案及摘要，核对原始记录，不重新执行产物。真实仓库采用 [头部实验](SOURCE_HEADER_PROTOCOL.md) 的固定树。
