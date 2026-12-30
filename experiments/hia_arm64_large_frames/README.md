# Linux AArch64 大栈帧与多参数 HIA 发码

对[新类型化后端](../hia_arm64_typed_text)的两项扩展。保持 Runtime 的[三份原件](inputs.json)和所有函数签名。只验证汇编与对象，不运行这三份应用，不对应用策略作出判断。

| 原件功能 | 原始形参 | 原条件限制 | 独立核对的指令 | ELF 对象字节 |
| --- | --- | --- | ---: | ---: |
| bounded selector | readbuf、mutbuf | 78 块、单块最多 33 个形参、全函数 2,242 个值 | 14,226 | 57,392 |
| 两个 gate | 128 个、108 个 u32 | 原公共入口只接收 8 个寄存器字 | 5,335 | 21,880 |
| scalar selector | 18 个 u32 | 同上 | 996 | 4,480 |

- [HIA 差分](slots.patch)放宽通用槽数上限为 4,032。每槽 16 字节，从 1,024 开始。63 个目标块形参先经过并行传值临时区，起点为 16。第一个字保留返回地址。最大帧 64 KiB，每个 4 KiB 单位均有访问。槽地址达到 32 KiB 时先用 x12 计算第二个基址。没有改变调用者提供栈空间的义务。
- 9 至 128 个 u32 组成的新公开入口仅支持无效果、单块、单 u32 返回值。前八个参数取 w0 至 w7，后续按 Linux AAPCS64 在调用者栈中每八个字节读低四个字节。首个参数槽至最后一个参数槽均位于第一段，x12 在读取期间可保持为进函数之前的 SP。宽入口只从外部调用。不接受向该入口传递栈参数的模块内调用。不适用于 Apple ARM64 的栈参数布局。
- [复验](replay.py)先用独立模型核对前端与发码器，再逐对象比较新指令流与 Clang 21 的独立编码及自行构造的 ELF。113 份旧对象逐字节不变。另有两份通过 Core 准入的合法输入，在超过本发码器的 128 个公开参数或 63 个块参数上限时被拒绝。
- [执行对照](examples.py)只执行独立构造并先核对过的纯数学函数。使用 Clang 21 生成 C 调用者，LLD 静态链接，QEMU AArch64 执行。9、18、31、108、127、128 个参数各有单位置探针与 257 个组合值。另一个 36 块轮换程序检查 63 个同步赋值、跨段寻址与大栈帧，共 2,220 次调用通过。[Lean](Offsets.lean)另证 6 个槽范围、缩放寻址和帧大小命题。该证明只覆盖给定前提下的偏移运算。

## 复验

H 指 Hepta，R 为 [Runtime 27536d0](https://github.com/TrillionniumFoundation/hepta-runtime/tree/27536d056f1e61517b6e3a02358461c034c149f6)。沿用[前一实验](../hia_arm64_typed_text)的 T、B、U、J 和工具依赖，另需 LLD。所有路径用绝对路径。

~~~bash
set -euo pipefail
umask 077
E="$H/experiments"
D="$E/hia_arm64_large_frames"
python3.12 -IB "$D/replay.py" "$H" "$R" "$E/hia_arm64_owned" "$E/hia_arm64_typed_text" \
  "$J" "$E/hia_arm64_deferred/matrix.jsonl" "$T" "$B" "$U/targets" | cmp - "$D/results.json"
lean "$D/Offsets.lean"
~~~
