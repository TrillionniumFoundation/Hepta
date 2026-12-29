# 两份原始编译器的显式 3 MiB 工作区

[wide.hepta](../hia_wide_direct/wide.hepta) 和 [bounded.hepta](../hia_wide_direct/bounded.hepta) 的首个运行时检查要求至少 3145728 字节工作区。两端的普通入口只传 1048576 字节。用原仓 selfhost.hepta 作输入时，两个普通 x86-64 程序与[状态修正](../hia_a64_status/README.md)后的两个普通 ARM64 程序都退出 3，未产生任何字节。

此实验原样使用两份编译器源码。在普通 ARM64 主机上先由状态修正版汇编器编译单独的 [workspace.hepta](workspace.hepta)。新生成器向 wide 与 bounded 的 ARM64 启动段传递更大的 x5，并为零初始化读写段增加 2 MiB。输入和输出上限各保持 1 MiB，程序正文和常规命令不变。ARM64 运行全部使用 QEMU 用户态模拟。

## 核对方法

- 新 ARM64 ELF 与普通修正版逐字节比较，只允许程序头的 RW 内存长度和偏移 428 的 MOVK 指令不同。x4 仍指向 0x820000，工作区结束于 0xb20000，位于 0xc40000 的段上界内。
- 分别用两个 ARM64 编译器编译相应原文，生成[原仓独立基准](../hia_wide_direct/native.sh)记录的 wide3 和 bounded3。每个 x86-64 文件与对应通用文件只差偏移 244 和 387 两个字节，分别控制总映射量和工作区长度。两端再各自交叉重建对方版本，并由 x86-64 复编自身。B3.flat 也逐字节相同。
- [62 个原始输入](../hia_wide_direct/native.list)按原有 selector 协议请求平坦代码和 ELF 对象。bounded 接受全部 124 个请求。wide 接受 59 个普通输入的两种结果，对三个显式递归输入的两种请求都拒绝。两个版本对三份未标记的递归原文也都拒绝。每组核对 x86-64 原生与 ARM64 模拟进程的状态、诊断和完整输出，对成功输出再核对原仓摘要。[记录](observation.json)包含 242 组成功与 12 组预期拒绝。

没有执行这些 MCP 产物。此项不证明递归总能终止、通用工作区总是足够或两端任意程序均等价。显式工作区只在这两个核准的构建中使用。

## 复现

使用 Linux x86-64、Python 3.12 与原仓依赖。Q 是原版本 QEMU，S 是状态修正 stage3，IMAGES 是 [driver](../hia_a64_driver/README.md) 的 109 对图像目录，REPORT 为工作树外的新文件。脚本在独立私有目录中执行身份核对后的副本，退出后清理。

```bash
set -eu
D=experiments/hia_a64_wide
python3 -IB "$D/profile_source.py" | cmp "$D/workspace.hepta" -
python3 -IB "$D/qualify_workspace.py" "$Q" "$S" "$IMAGES" "$REPORT" --jobs 3
cmp "$D/observation.json" "$REPORT"
```
