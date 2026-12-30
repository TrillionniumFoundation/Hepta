# 从 Apple Silicon 重建前端与 Linux AArch64 对象发码器

Mac 原生重建 HIA 宿主和单对象绑定入口，随后构建前端、4 MiB 启动器生成器、两个复合类型展开器及 [新版 HIA 后端](../hia_arm64_typed_text/emit.hepta.inc)。五个工具均由 Apple Silicon 本地执行。测试目标为 Linux AArch64 可重定位 ELF。**没有链接或执行样本对象**，没有用这些结果推断 macOS 应用兼容性。

[三代记录](result.json) 对 [此前未通过普通宿主的 113 份原件](../hia_arm64_deferred/matrix.jsonl) 每代完整重放。每代都逐字节核对 62 份中间 Core、113 份 ELF 对象和 10 份 Linux 工具镜像。113 个对象每代共 329448 字节。按原清单顺序拼接每个对象的 SHA256 小写十六进制文本，不加分隔符，再计算 SHA256，得到 `ca43585ca9f6c167d5c7eef61c0d9300c2cfd5d806bc15500d466461689df38a`。

| 原件类型 | 数量 | 原生 HIA 处理顺序 |
| --- | ---: | --- |
| 汇编文本 | 57 | frontend → emit |
| 基础 Core JSON | 51 | emit |
| 复合枚举和记录 JSON | 3 | enum → emit |
| 复合任务 JSON | 2 | lower → emit |

57 份文本包括此前已能通过其他跨目标子集的 29 份和剩余 28 份。每份输入的路线由固定格式决定，不进行拒绝后的自动重试。文本直接使用新版发码器内部的 Core 准入，可容纳 components.hepta。三代重放的是同一组 113 份样本。

## 证据边界

- [Linux 对照](reference.py) 复用 [原有工具布局和指令模型](../hia_arm64_core_json/layout4.py) 独立生成五种工具的 1 MiB 和 4 MiB 版 Linux 镜像。4 MiB 版还要与 HIA 的构建结果逐字节一致。仅执行通过完整内容核对的固定工具，使用 QEMU 用户态作为 AArch64 Linux 环境。参考程序重新生成每个中间结果和完整物件，逐项核对 [新版 Linux 结果](../hia_arm64_typed_text/results.json) 中的原文字节摘要、Core 摘要、对象摘要和长度。56 份 JSON 的对象同时核对 [既有所有权实验](../hia_arm64_owned/results.json)。
- [Mac 复验](rebuild.py) 从 [稀疏形参工具包](../hia_darwin_formals) 启动，沿用 [Darwin 守卫生成器](../hia_darwin_two_buffers)。上代宿主读取相同的 HIA 原文生成本代宿主、组件和单对象入口。每代宿主再生这三份对象，实际比较对象字节。每代的单对象入口重新编译五个工具，并通过系统链接器与标准流适配器链接。回读实际调用和 HIA 正文。三代可执行文件摘要、对象摘要和回执均相同。
- Mac 上的 builder 自身使用原有 1 MiB 工具 ABI，它生成具有 4 MiB 输出区和 4 MiB 工作区的 Linux 工具镜像。对应的四个 Mac 工具由 [标准流适配器](stdio4.c) 实际提供同样容量。每个进程只处理一份受信请求。前端、复合类型展开和发码由 HIA 完成。Python 组织实验与字节比较，系统链接和 SDK 仍参与 Mac 工具构建。
- 待测对象只在内存里与 Linux 参考逐字节比较。两边共享 HIA 源码，跨宿主一致性不能单独证明程序语义或安全性。此次不测试内存异常、陷阱或应用性能。首代临时引导限制同 [双缓冲实验](../hia_darwin_two_buffers/README.md)，受信旧种子只处理已绑定的工具原文。新的 Darwin HIA 工具正文使用 BRK 守卫。

## 复验

先按 [Core JSON 构建](../hia_arm64_core_json/README.md) 在 Linux 上准备区域版宿主、双工具源码和 B 目录，B 下含 builder 和 json4.hepta。按 [所有权实验](../hia_arm64_owned/README.md) 准备 T，包含 new.hepta、g3、oracle.py、extend.py、anchor.S、result.jsonl。H 为可信 Hepta 检出根目录，X 指向双工具源码目录，内有 src 和 targets。需 Python 3.12、Clang 21、QEMU AArch64 用户态。固定输入的身份见 [batch.py](batch.py) 和 [baseline.json](baseline.json)。

~~~bash
set -euo pipefail
umask 077
W=$(mktemp -d)
E=$H/experiments
D=$E/hia_darwin_complete_objects
S=$E/hia_arm64_typed_text/emit.hepta.inc
python3.12 -IB "$D/reference.py" "$H" "$E/hia_arm64_expanded_host" "$T" \
  "$E/hia_arm64_core_json" "$E/hia_arm64_deferred/matrix.jsonl" "$E/hia_arm64_owned" \
  "$B" "$X" "$S" "$W/reference" | cmp - "$D/baseline.json"
~~~

在 Mac 私有目录 W 中保留上述 reference 目录的四份数据文件。另备 B 下的 json4.hepta、X 下的 src/enum.hepta 和 src/lower.hepta。K 为已核验的稀疏形参工具包解包目录，其中 targets/frontend.hepta 与 Linux 一侧的前端原文一致。重新设置 H、W、K、B、X 的绝对路径。参考数据仅用于只读比较。Mac 不运行 Linux 工具镜像。

~~~bash
set -euo pipefail
umask 077
E=$H/experiments
D=$E/hia_darwin_complete_objects
S=$E/hia_arm64_typed_text/emit.hepta.inc
python3 -IBS "$D/rebuild.py" "$K" "$E/hia_darwin_core" "$E/hia_darwin_arm64_host" \
  "$E/hia_darwin_two_buffers" "$B" "$X" "$S" "$W/reference" "$W/rebuilt" |
  cmp - "$D/result.json"
~~~

本次使用 macOS 26.6.2、Apple Clang 21.0.0 和 macOS SDK 27.3。不同工具链的可执行文件元数据可能不同，需要另行确认。测试保持系统默认链接、UUID 和签名行为。复验产生的 comparison.jsonl 含逐件原文、处理路线、Core 和 ELF 摘要。仓库只保存可重建的程序和汇总结果。
