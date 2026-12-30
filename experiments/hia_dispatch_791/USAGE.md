# HIA 离线汇编器实验

`hia-dispatch` 是单文件 Linux x86-64 静态命令。在可信、私有且允许执行的 4 KiB 页环境中使用。日常工作只需该文件，不需要网络、解释器、动态加载器或外部编译器。命令无参数，通过 stdin 接收一份请求，向 stdout 写出结果。它不会执行目标程序。首先核对来自可信渠道的摘要。

~~~sh
set -euo pipefail
sha256sum --strict --quiet -c SHA256SUMS
./hia-dispatch < example.hepta | cmp - example.o
{ printf HBW1; cat example.hepta; } | ./hia-dispatch | cmp - example-wide.o
./frame.sh src | cmp - rebuild.bundle
./hia-dispatch < rebuild.bundle | cmp - hia-dispatch
~~~

## 显式选择

| 请求 | 正文 | 输出 |
| --- | --- | --- |
| 未加新前缀 | 原版扩展 hia-self 的完整请求 | 依照原协议 |
| `HBW1` | 带显式 exports 的 Core v8 汇编文本，v1 或 v2 | Linux x86-64 ELF64 可重定位对象 |
| `HBF1` | fp64_words_research.v1 的 HIA v1 汇编文本 | Linux x86-64 ELF64 可重定位对象 |
| `HIABLD02` | 16 个依序给出的 HIA 源模块 | 静态 Linux x86-64 可执行文件 |
| `HIABLD01` | 原协议 13 个依序给出的 HIA 源模块 | 兼容旧版自举文件 |

新配置只按前四字节选择。紧接正文，中间无换行、空格或长度。拒绝后不尝试其他配置。日常请求含请求头最多 1 MiB。两种自举包均最多 4 MiB，每个模块使用 8 字节小端长度和 1 到 1,048,576 字节源码。只接受退出码 0 的结果。2 表示输入或语义拒绝，3 表示检测到资源边界，4 表示系统错误，64 表示多余参数。

~~~sh
./hia-dispatch < ordinary.hepta > ordinary.o
{ printf HBW1; cat wide.hepta; } | ./hia-dispatch > wide.o
{ printf HBF1; cat fp64.hepta; } | ./hia-dispatch > fp64.o
~~~

宽标量配置支持一个或两个声明并依序显式导出的单块纯函数，1 到 128 个 u32 参数，一个 u32 返回值，每函数含参数最多 768 个槽。仅支持无符号 u32、u64 的部分环绕运算、比较、位运算、布尔组合和选择。浮点研究配置仅支持指定读写缓冲区 ABI 和 binary64 位型子集。两个扩展都不改变普通入口的语义。相同程序在支持范围重叠时，可以因显式配置不同而生成不同机器码。

完整重建可将 `cmp` 换为重定向到新文件。请勿把输出重定向到正在使用的文件。只信任经过验证的工具和源码。源码格式检查无法保证来源真实性、程序安全或应用正确性。
