# 在 Mac 本地复核六目标算术候选

这是一个封闭的算术验证实验。既有 HIA 工具在 Apple Silicon 上从原文直接发码。我们分别用 Mac 上的表达式化简和 Linux 上的 Z3 检查真实目标指令。两种方法对 [24 份固定输入](programs.json) 的结论逐项相同。没有执行任何生成的应用对象。

| 覆盖 | 结果 |
| --- | --- |
| 24 份原程序及其单函数 flow | Mac 和 Linux 的标准 Core 摘要一致 |
| 六目标共 144 份基线 | 全部与原始公开入口的返回值相同 |
| 六目标共 156 份寄存器候选 | 144 份相同，12 份有可重放反例 |
| 24 份改错常量的 flow 对照 | Linux 找到差异输入并在 Core VM 重放 |
| 既有的 72 份长度选择 | 按已证返回值、正文长度、原顺序重新比较，选择相同 |

目标是 Linux x86-64、Linux ARM64、Android ARM64、macOS ARM64、iOS 设备 ARM64 和 Windows x64。各目标上的程序有重复。窄接口采用明确命名的 lift_ 入口，形参取低 8 位或低 1 位，窄返回零扩展。两个无参数样本只验 flow。长度是指正文的字节数。这个实验没有测速、运行手机应用或对输入任意程序提供放行结论。

## 在 Mac 独立复验

D 指本目录，T 指 [Mac 语法工具包](../hia_darwin_syntax) 的私有目录，含 agent.py、mobile_check.py、frontend、hia-cross、mobile-reg 和 wcheck。使用可信输入和相符的工具身份。此命令只读本目录源码、programs.json 和 T 中的工具。运行时不读 Linux 回执，不启动求解器或联网。

~~~bash
set -euo pipefail
umask 077
W=$(mktemp -d)
export TMPDIR="$W"
/usr/bin/python3 -IBS "$D/mac_only.py" "$T" > "$W/local.json"
cmp "$W/local.json" "$D/local.json"
~~~

[本机记录](local.json) 列出程序的标准 Core 摘要、完整对象包摘要、结果计数与独立反例。实际环境为 macOS 26.6.2、Apple Silicon、系统 Python 3.9.6。HIA 原生命令负责解析和发码。验证模型用 Python 标准库实现。本机已核查的隔离 Python 中没有 Z3。

- [采集](capture.py) 逐次请求可执行文件，从标准输出取得原始 Core、基线、每个候选、检查回执以及需要的参照对象。输入集合和工具均有固定身份。Apple 方案核对同一计划的 ARM ELF 和整个 Mach-O。Android 要求相同的 ELF。Win64 回执来自原生 wcheck，另保存同计划的 SysV 对象。比较用的正文取自真实对象中的代码段。
- [调用图模型](calls.py) 处理这批程序的有界无环调用、返回、分支、常量、环绕加减和常量乘法。公开整数入口及其被调用者具有统一的 8 或 32 位算术宽度。对于本批 u8 程序，低 8 位投影与加、减和乘法可交换，因此可在返回时统一投影。含 bool 的分支按输入最低位解释。
- [本机指令模型](normal.py) 依次读完整的实际正文，根据 ABI 放置形参，检查支持的栈帧、槽位、寄存器传递和返回序列。它分别计算单函数 Core、HIAREG01 计划和实际指令的返回表达式。限本次使用的指令形式，包括 Win64 第五和第六形参的固定入栈偏移及保存寄存器的封装。模型假设调用者遵守 ABI、栈区有效、常规内存与处理器按记录的指令语义运行。
- 每个整数表达式保存为模 2^32 的常数项及六个系数。只允许常量乘法。按位掩码、相等比较和条件选择保留为表达式节点。归一后的表示完全一致时，对相应的全部输入成立。对本批两个不相等的仿射表达式，代入零向量和单位向量即可给出差异输入。模型不支持的形式、不能确认的比较或绑定不符会中止。没有对模型实现本身作机器检查的元证明。

例如 scale 的错误提案将 3a+b 改成 3a-b，输入 (0,1) 时原式返回 1，候选返回 4294967295。pair 的正确式为 3(x+y)+10，错误偏置为 5，输入 (0,0) 时两者分别返回 10、5。这两个错误方案各产生六个反例。它们均可通过结构检查，说明仅凭结构回执不能选取候选。

## 独立的 Linux 求解器路径

此路径将固定的开发测试数据在两台已授权主机间离线传递。脚本本身没有网络、设备或部署命令。H 指 Hepta 91abfa71d5a5046958fc09f796f351652b27d77e，R 指带有 experiments/hia_agent_edits 的 hepta-runtime 源码。G 和 S 分别指 hepta-runtime 的 experiments/hia_global_returns、experiments/hia_six_live 目录。K 是后者 kit.sh 生成的 Linux x86-64 六目标工具包。A 是 Hepta 的 experiments/hia_darwin_syntax。Z 是装有 Z3 4.15.4 的 Python 3.14.4。

先在 Linux 用已有语法实验的 trace.xz 重建原文清单。也可直接使用本目录的 programs.json 在 Mac 生成同一份 requests.xz，见下方。原文清单不含 Linux 发出的任何对象或证明结果。

~~~bash
"$Z" -IB "$D/vectors.py" "$H" "$R" "$G" "$S" "$TRACE" "$W/requests.xz"
~~~

将原文清单放到 Mac 的 W 目录，或者先用下列第一条命令由 programs.json 生成。两者择一。Mac 正文通过采集命令从本机对象原样读取。

~~~bash
/usr/bin/python3 -IBS -c 'import json,lzma,sys
v=json.load(open(sys.argv[1]))
sys.stdout.buffer.write(lzma.compress(json.dumps(v,sort_keys=True,separators=(",",":")).encode()))' \
    "$D/programs.json" > "$W/requests.xz"
/usr/bin/python3 -IBS "$D/capture.py" "$T" "$W/requests.xz" "$W/mac.xz"
~~~

将 mac.xz 和原文清单放入 Linux 私有测试目录。Linux 先在相同输入上用原始 libseccomp 受限工具完全重建，通过后实际提交给求解器的字节从 Mac 数据包读取。包解压后 511,983 字节，SHA-256 为 8aaca4ac967c8413cf588ae4290c72d2395780dbad1b5499ca5073043e20a9a0。项目、工具和版本变更均需重新审阅证据。

~~~bash
"$Z" -IB "$D/prove.py" "$H" "$G" "$S" "$A" "$K" \
    "$W/requests.xz" "$W/mac.xz" "$W/report"
for name in summary.json flows.jsonl returns.jsonl; do
    cmp "$W/report/$name" "$D/$name"
done
"$Z" -IB "$D/compare.py" "$H"
~~~

- [验证程序](prove.py) 用 Hepta 原有前端检查原始程序，独立将 Mac 原生前端返回的 Core 交给 verify_program，比对标准表示。沿用 graph.equivalent 检查原始程序和单函数提案。graph.verify_text 使用既有 x86_model 与 arm_model，要求实际基线返回路径覆盖所有输入且与原始调用图相符。
- [逐个请求](binding.py) 的 request_id 绑定原始程序、提案、目标、工具身份、完整输入包、原始 Core、真实指令、对象与回执。调用未修改的六目标工具包 worker.py，每份候选一次独立受限进程，保留原有 CPU、地址空间等资源限制和求解超时。寄存器表达式、候选指令、Core 及普通对象均按既有模型比较。原始调用图与基线的验证在父进程中，保留现有模型预算。无求解结果、超时或任何不匹配均中止。无自动失败回退。
- [基线记录](flows.jsonl) 各列依次是样本名、目标、对象摘要、正文字节数、模型返回路径数、标准 flow Core 摘要。[候选记录](returns.jsonl) 各列依次是样本名、目标、计划下标、request_id、状态、候选正文摘要和可选的反例。worker 的 observed 是原 Core，expected 是被检查的计划。[汇总](summary.json) 中的负对照则按原程序和错误 flow 的顺序记录。Linux 还用 Core VM 与独立寄存器解释器核对反例。两次独立重放记录逐字节相同。

最后在 Mac 使用已核对的本目录报告，再次从原文发码并逐条比对请求身份、实际指令与模型结论。

~~~bash
/usr/bin/python3 -IBS "$D/recheck.py" "$T" "$W/requests.xz" > "$W/readback.json"
cmp "$W/readback.json" "$D/readback.json"
~~~

[回读记录](readback.json) 与本机独立结果的完整表达式摘要相同。[交叉核对](compare.py) 比较两侧原始 Core、所有目标的单函数 Core、实际对象及逐项结论，允许两侧选取不同的有效反例。这里只对封闭样本和明确建模的返回值作判断，不能推出任意语言程序、异常、资源耗尽、并发、所有 ABI 行为或整个工具链的安全性。没有改变既有 MCP、平台限制或系统配置。
