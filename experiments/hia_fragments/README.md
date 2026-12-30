# 独立源文件清单外的 HIA 片段与入口

本页固定两棵工作分支树。后续新增文件不在本次分母中。

| 固定版本 | 全部文件 | .hepta 路径和不同内容 | 另列 |
| --- | ---: | ---: | --- |
| [Hepta 76eadf4](https://github.com/TrillionniumFoundation/Hepta/tree/76eadf43cadc6a70ae2fd785958e0eb4374f323d) | 7,476 | 570 / 567 | 22 份 .hepta.inc，2 份 .reg |
| [hepta-runtime 107d40e](https://github.com/TrillionniumFoundation/hepta-runtime/tree/107d40e34acf546bd0f6a9e6d5d83f2cd5d384b8) | 12,407 | 796 / 641 | 5 份 .hia |

[明细](results.json)逐项保留原始输入、Core、两套宿主输出、格式和长度。分类依据是实际输入和所选命令。ELF 数组的第二、三个数依次为 e_type 和 e_machine，flat 表示未识别为 ELF 或本批 COFF 的输出。成功发码不表示对象的运行行为已经验证。

- 22 份 .hepta.inc 中，11 份可按普通程序组装，其中 8 份在 x86-64 是裸输出，3 份是 ELF，ARM64 返回 11 份 ELF。另 4 份 v2 由两套 hia-cross 生成相同的 Linux AArch64 可重定位对象。
- 其余 7 份前缀单独提交时均缺少被调用函数。按原仓库拼接流程补全后，所有程序均能产生 Core 和 x86-64 ELF，原 ARM64 工具只有 6 份成功。[按声明绑定形参](../hia_arm64_formals)后，7 份均可生成 ARM64 ELF。原先成功的 6 份保持相同输出，独立的前缀仍被拒绝。
- Runtime 的 .hepta 路径相对 [791 份原件快照](../hia_runtime_entry_batch) 增加 5 份。均可单独生成 Core、x86-64 和 AArch64 ELF，均为性能实验程序。此处未计入原业务入口的非空正例。
- [其他后缀](other.json) 中两份寄存器计划各由两套 hia-cross 生成 Linux x86-64、Linux AArch64 和 Windows x64 对象。六对输出逐字节一致，不推断提案等价。Windows 对象检查 COFF 机器字段、节数量和首个 .text 长度与偏移。stage.hia 由 x86-64 普通入口生成 ET_REL，ARM64 普通入口与两边 flow 路由都拒绝。同为双缓冲的 scalar_interval.hia 与 joint_safe_filter.hia 能生成 Core，普通入口和交叉 mutable、rollback 均拒绝。另外两份没有模块头的 .hia 前缀不具备独立入口。

## 重新核对

H 和 R 是含相同输入的 Hepta 和 hepta-runtime 源码根目录。X 为 [x86-64 双工具包](../hia_dual_rebuild)，A 为 [ARM64 前版](../hia_arm64_regions_rebuild)，N 为 [按声明绑定的新版](../hia_arm64_formals) 目录。需要 Linux x86-64、QEMU AArch64 用户态、Python 3.12、GNU awk 和 patch。使用受信的固定版本。这里只运行汇编器，不运行被汇编的应用。

~~~bash
set -euo pipefail
D="$H/experiments/hia_fragments"
python3.12 -IB "$D/fragments.py" "$H" "$R" "$X" "$A" "$N" | cmp - "$D/results.json"
python3.12 -IB "$D/other.py" "$H" "$R" "$X" "$N" | cmp - "$D/other.json"
~~~
