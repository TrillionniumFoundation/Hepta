# HIA 写成的紧凑语法工具与直接发射器

对照提交 [2673822](https://github.com/TrillionniumFoundation/Hepta/commit/26738226021740aa4d18b6da398e90468c5ecdbd)。该快照有 7,058 个路径，547 份 HIA。[完整输入记录](source.json)含每份文件的身份。56 份 JSON 做宿主 Core 准入或复合检查。以下源文本结果只覆盖 491 份汇编。

| 计量 | 结果 |
|---|---:|
| 仓库原始文本 | 64,954,903 字节 |
| 规范 v1 | 65,642,762 字节 |
| 紧凑 v2 | 55,499,044 字节 |
| 可省略的入口参数列表 | 14,292 |
| 简写常量 | 508,976 |
| 简写调用 | 246,392 |

[新格式器](compact.hepta)直接用 HIA v2 写成。x86-64 和 ARM64 两个版本都接收已通过核验的规范 v1。输出可以作为建议稿，重新验证并确认与原始 Core 字节相同后使用。它依赖规范 v1 的行结构，未实现一套完整语法检查。格式化会丢弃注释。通过明确的拼写规则省去规范文本的 15.45%，未计算任何特定模型的 token，也不改变程序的计算量。

[两端实测](format.json)全部等于独立的宿主实现。两种拼写再构建格式器自身也产生相同的完整 ELF。每个工具另拒绝六个头部或截断用例。所有 ARM64 本地运行通过 QEMU 用户态模拟验证。手机上的资格单列。

## 处理三类实际差异

[三份 HIA 源码](validate.json)在原始工具上构建。复用[借用版本的 HIA 编辑器](../../examples/hia_selfhost_capacity/borrowed/author.hepta)与三组更新数据。构建所需修改由 HIA 完成，独立的 [ARM64 源码生成检查](compat_source.py)按原构建接口核对新源码。基础模板和输入身份由外部校验锁定。该编辑器不接收任意未经检查的指令。

1. 四个有符号 v6 程序在旧 ARM64 入口只有 v1 通过。新前端允许原有有符号配置按 v2 输入，版本字段仍为 v6。五种其他版本标记均拒绝。
2. 三个受限递归程序的旧选择器只接收 v1。新选择器在显式 F 或 O 请求中按语法区分 HBR1 和 HBR2。HBR2 只接收 v2 开头，展开后交还同一受限后端。普通递归、标签与语法错配和显式递归可执行文件保持拒绝。两种标签路径的输出相同。两种普通小写模式没有这项授权。
3. [共享代码处理器](../../examples/hia_selfhost_capacity/continuation/share.hepta)使用三参数 buffer.copy。旧普通 ARM64 路径只支持带偏移的 buffer.copy_range。新入口检查活动借用状态、结果宽度、参数个数以及 mutbuf、readbuf、usize 三种参数，使用既有的字节复制循环。错误方向、参数类型和数量对照均被拒绝。ARM64 与专用所有者工作区工具仍是不同的构建模式。

[发射对照](emit.json)逐字节比较全部原文与两种等价视图的完整输出，共 1,980 项。包括普通、显式私有、借用、额外导出和有界递归入口。491 份全部无差异。旧版原文在 share 以外的 490 份全部保留原值。多个入口可能对应同一源码。ARM64 共 468 个可执行文件、23 个对象。x86-64 共 120 个可执行文件、347 个裸代码、32 个对象。此计数反映格式与模式，不能据此推断任意入口都符合调用约定。

[追加的两份程序](share.json)在两个宿主上从四个原始模块生成同一份 687,023 字节源码，消除重复函数后得到同一份 650,816 字节源码。两个对照均拒绝。合并此前的 118 份显式入口，这一快照的 120 份各有成功样本，包括两个要求专用 3 MiB 工作区的程序。这个合计使用不同版本的历史验证记录。

[复制窗口证明](share.py)从固定 ELF 的 0x20d0 处读取 22 个 ARM64 指令字。假设五个栈槽在这段指令开始时已正确赋值，源与目标缓冲区地址不重叠，长度均不超过 1 MiB，独占内存且退出系统调用能终止进程。十项条件查询验证长度保护、零长度路径、循环步进、每个字节的值和外部内存保持。把目的长度判断由小于等于换成严格小于的软件模型对照有反例。尚未证明到达该段的全部执行或整个程序语义。

## 本地 MCP

在可信 Linux x86-64 开发环境用 Python 3.12、MCP SDK 1.29 和 Z3 4.15.4。F 是[单源码版本](../../examples/hia_selfhost_capacity/README.md)的 fused 程序。运行独立 stdio 服务。

```sh
P=/absolute/path/to/venv/bin/python
B=examples/hia_assembler/agent_bridge
"$P" -IB "$B/authoring_service.py" --assembler "$F"
```

先用 hia_source_guide 获取从零开始的样例。对 hia_source_review 提交 source 即可，自带摘要的客户端另传 source_sha256。后续应复核原文身份并另存建议，原文不会被覆盖。若具备明确的单函数导出且符合纯 u8 子集，返回可直接转交 hia_asm_build 的参数。若只缺导出，建议关联紧凑视图的摘要和插入行。接受会改变公共接口，须另行提交。hia_asm_compare 核对改写和代码段预算。

[SDK 客户端](../../examples/hia_assembler/agent_bridge/trial_authoring.py)在两个独立进程中共发起 38 次请求，每轮有 7 次拒绝。[响应记录](authoring.json)包括第 8 行第 3 列的 SSA 诊断、重新绑定、对象回读、改写节省 26 字节及预算不足。仅限 16 KiB 源码。解析、复核和协议由宿主负责。服务不会执行返回的用户对象、部署或写入工作区。ARM64 的调用边界见[独立入口](../hia_a64_leaf_agent/README.md)。

## 重建

[可携重建包](kit/README.md)只用 shell、基础工具与 HIA 可执行文件。HIA-Compact-Toolchain.tar.gz 共 715,764 字节，SHA-256 为 `269affa4163ffc466faf003f83ece317f98533b695297d8cb6ade26008c541b9`。在全新解包目录中复核了 x86_64 和 both。包内提供两个初始种子，未签名。

完整审计从包含固定快照的工作树根目录执行。X 指向 borrowed 编译器，R 是其原始 borrowed.hepta。A 是 status 第三代，Q 是原始 qemu-aarch64，S 是原始宽版 selector，C 是 continuation 的完整构建目录。O 为新建的私有目录。脚本要求指定版本及校验值。

```sh
set -eu
ulimit -c 0
D=experiments/hia_compact
B=examples/hia_assembler/agent_bridge
"$P" -IB "$D/canonical.py" "$O/pairs" 3 >"$O/source.json"
cmp "$D/source.json" "$O/source.json"
"$P" -IB "$D/confirm_format.py" "$X" "$A" "$Q" "$O/pairs" >"$O/format.json"
cmp "$D/format.json" "$O/format.json"
T="$O/tools"
"$P" -IB "$D/validate.py" "$X" "$A" "$Q" "$S" "$R" "$O/pairs" "$T" >"$O/validate.json"
cmp "$D/validate.json" "$O/validate.json"
"$P" -IB "$D/compare_views.py" "$X" "$A" "$Q" "$S" "$O/pairs" "$T/bounded.bin" "$T/arm.bin" "$T/selector.bin" >"$O/emit.json"
cmp "$D/emit.json" "$O/emit.json"
"$P" -IB "$D/share.py" "$T/bounded.bin" "$T/arm.bin" "$Q" "$C" >"$O/share.json"
cmp "$D/share.json" "$O/share.json"
"$P" -IB "$B/trial_authoring.py" "$F" >"$O/authoring.json"
cmp "$D/authoring.json" "$O/authoring.json"
```

## 新快照及真机补测

[03e9818 的追加检查](additions.json)逐份核实原 547 个输入的 Git 对象与文件字节，新增 7 份 HIA 源有 28 项机器码比较和 138 组配对运行。生成的函数注册器、参数和函数编辑器、链接器、对象工具、工作区生成器和格式器均有有效结果。包含此前的固定输入共 498 份汇编、2,008 项比较、127 份显式程序。以上面的 T 和 Q 为输入复现。

```sh
"$P" -IB "$D/additions.py" "$T/bounded.bin" "$T/arm.bin" "$Q" >"$O/additions.json"
cmp "$D/additions.json" "$O/additions.json"
```

打包后，[Android API 36 的 USB 复验](../hia_a64_linear_usb/README.md)补充了 ARM64 手机实测。短语法包的 19 次调用和线性资源包的 7 次调用均与模拟记录的摘要及长度一致。原始包及其中的说明日期顺序保持不变。

## 九份新增源和跨平台工具

[7d96c9e 的增量检查](platforms.json)检查该提交的全部 7,318 个受控文件中的 563 份 HIA 输入。通过先前的两份清单核对 554 个来源摘要，对 9 份新增汇编分别比较原文、规范 v1、紧凑 v2。x86-64 使用 bounded.bin。ARM64 使用[已修正等宽转换的工具](../hia_a64_word/README.md)。累计 507 份文本汇编，2,044 项比较，136 份显式程序。这是多次实测的合计，原 498 份未在此增量步骤重跑。另 56 份为 JSON。

[增量测试](platforms.py)还对两个目标各运行 788 次，逐次核对输出。包含四个自举工具、ELF 生成、Apple 与 Windows 归档、Android JNI、计划路径和费用复核。对应平台工具在 Linux 下执行，实际系统装载和 ABI 测试另计。Q 固定为 QEMU 10.2.1，DIRECT 是 composite 构建目录。仓库须保留 7d96c9e 提交。先按等宽修正说明生成 XA 和 word.hepta。

```sh
"$XA" < "$OUT/word.hepta" > "$OUT/word"
chmod 500 "$OUT/word"
"$P" -IB "$D/platforms.py" "$T/bounded.bin" "$OUT/word" "$Q" "$DIRECT" > "$OUT/platforms.json"
cmp "$D/platforms.json" "$OUT/platforms.json"
```
