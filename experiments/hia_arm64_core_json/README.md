# Linux AArch64 上的 Core JSON 前端与纯标量发码

[固定清单](../hia_arm64_deferred/matrix.jsonl)中的 56 份 Core JSON 原件全部经 AArch64 HIA 工具生成规范汇编文本。13 份程序的所有函数均声明无效果。对这 13 份再做显式数值接口转换，得到 78 对六目标可重定位对象。**没有加载或执行这些对象。** 其余 43 份只验证到规范文本与回读 Core。实测环境是 Linux x86-64 上的 QEMU AArch64 用户态，未在手机上测试。

| 阶段 | 单轮结果 |
| --- | --- |
| [工具重建](images.json) | HIA 发码器及六份未修改的 HIA 模块均通过完整 ELF 编码模型比对 |
| [原始 JSON 转文本](text.json) | 基础 51 路，复合 5 路。总计 191653 字节，逐例匹配 Python Core 的规范文本和回读结果 |
| [数值转换与对象](numeric.json) | 5 份单函数和 8 份多函数。原始 Core VM、转换后 Core VM 和数学规则核对 2499 组输入 |
| 直接把渲染文本提交给 flow | 13 份原样文本在 ARM64 工具上共 78 次拒绝，均无输出 |
| 显式转换后 | AArch64 和 x86-64 宿主生成的 78 对对象逐字节相同。核对对象格式、代码段指令、栈槽和返回值，78 次常量变异均被发现 |
| 附加样例 | 另写一份带乘法与重复调用的纯 HIA 文本，266 组向量，6 对对象，未计入原件 |
| 拒绝控制 | 15 项 JSON 和阶段协议控制，18 项内联器控制，另有 3 个改变返回值的提案均被调用图验证拒绝 |

上表按一轮计。[原文批次](check_json.py)和[数值批次](numeric.py)分别用两套重建路径复跑，结果各自逐字节相同。

## JSON 接口

[六个过滤器](filters.sha256)读取标准输入。仅取退出 0 的结果。构建脚本和[示例流程](json.sh)使用 Bash、GNU 工具和私有临时目录编排独立的静态 ELF，解析、复合降级、准入、版本适配及渲染由 HIA 完成。发送方显式指定模式，不尝试其他模式。脚本保留各阶段文件供验收，失败时弃用全部中间文件。普通使用不需 Python、C 或 LLVM。

| 模式 | 原始 JSON | 第一份基础 Core | 渲染器 |
| --- | --- | --- | --- |
| private | 22 份无 exports 的基础程序 | 原文 | render-flat |
| exports | 29 份有 exports 的基础程序 | 原文 | render |
| enum | 3 份记录或枚举 | enum 输出 | render |
| task | 2 份协作任务或链 | lower 输出 | render |

复合模式先将完整原文降级，输出须与参考 verify_program 对原件得到的规范字节完全一致。每个模式均先运行 admit，成功且输出长度为零才继续。version 将基础 v1 至 v7 提升为 v8，v8 和 v9 保持不变。逐份检查只有版本数字允许变更，22 份有变化。再用独立新进程运行 admit，最后渲染。v8 与 v9 规范文本合计 56 份。version 无法处理带反斜杠或含混版本的文档。入口接受的语言有界，未证明任意 JSON 的正确性。

[启动补丁](entry.patch)只改发码器为各过滤器生成的进程布局和初始填充值。入口输入仍限 1 MiB，复合模块另限 128 KiB。两个可写区分别扩大为 4 MiB，初始清零，整段私有读写映射为 0xb40000 字节。两个可写区的填充与边界检查同时调整。过滤器的函数代码和尾部填充保持原始区域版的历史字节。[独立模型](layout4.py)从区域大小重新计算布局，复用既有 Core、指令模型及入口模板。没有修改原有通用工具及其资源配置。

## 内联与接口

[HIA 内联器](inline.hepta.inc)读取规范 v1 汇编。语法限 Core v8/v9、单个明确导出、至多八个全部可达的单块函数、全图同一 u8 或 u32 类型、零效果。导出可有零个或一个参数，内部调用只有一个参数。允许十进制常量、加减乘环绕和调用。前端记录函数位置，再按实际参数调用，给每次展开产生的新值单独编号。它拒绝递归、遗漏定义、越界常量及不支持的表达式。输入上限 8192 字节，函数内含形参最多 40 个名字，动态展开至多 80 个操作或返回步骤，输出临时编号有独立上限。接入时仍须经过基础 Core 验证。实际 8 个图共展开 20 次调用。[作者脚本](inline_calls.py)不读取样本、路径表或预置结果。

- 三个原 u32 多函数图保留原符号及 u32 签名。三个 u8 一元多函数图改为 lift_ 前缀、u32 输入和 u32 返回值。原 u8 参数只取低八位，u8 算术每步按模 256 处理。大于 255 的参数是新接口额外定义的投影。
- 两个静态图从 fn0() → u8 和 entry() → u8 改为 lift_fn0() → u32 和 lift_entry() → u32。仍然没有参数，结果依次为 254 和 255。对象解码器要求参数数量严格等于实际声明，处理零参数时不读任何参数寄存器。两个静态图和附加样例各有一次活常量变异，调用图验证均给出反例。
- 五个单函数原文没有导出声明，复用[先前前端](../hia_portable_u8_arm64)产生 port_ 原名 _u32 的显式新符号。三个 root_action 把 u8 结果改为 u32，各自原有的一个或两个 u32 参数不变。两个 formal 程序仍为双 u32 参数、u32 返回。不同对象可能具有同名但签名不同的导出，不能同时链接到同一符号空间或沿用旧 u8 函数指针。

[调用图检查](../hia_global_returns/graph.py)用位向量比较所有输入的返回值。另按[先前代码段模型](../hia_portable_u8_frontend/decode.py)核对对象，在验收进程中将参数数目条件改为与声明严格一致且至多六个。有效栈、CPU 语义、目标 ABI、独立解析与验证、Z3 和系统环境仍然是前提。未验证链接装载、实机行为、全语言或性能。

## 从固定来源重放

使用可信 Hepta 树 H，私有、可执行且无并发写者的临时目录，Linux x86-64、Bash、GNU patch、coreutils 和 qemu-aarch64。F 指向[区域版构建目录](../hia_arm64_regions)的 new.hepta 和 g3，S 为[双工具源码](../hia_dual_rebuild)的 src 目录。A 是 AArch64 的 hia-cross，X 为 Linux x86-64 的 hia-cross。下例重建并从无参原始 JSON 生成 Android AArch64 对象。

~~~bash
set -euo pipefail
umask 077
D="$H/experiments/hia_arm64_core_json"
W=$(mktemp -d)
bash "$D/rebuild.sh" "$F" "$F/g3" "$S" "$W/bin"
bash "$D/json.sh" "$W/bin" exports "$W/stage" \
  <"$H/examples/hia_safe_core/source_static_calls_depth4_u8.core.hepta" >"$W/source"
qemu-aarch64 "$F/g3" <"$D/inline.hepta.inc" >"$W/inline"
printf '%s  %s\n' 5fedc7d700e1609872d7c8b8b79e7e8f176b1ac6157af70e544ba2b4be6dea5d "$W/inline" \
  7a696b52fc78a7f51c7f86280ebc16e1e56f8d92d623a5b253f2fabeb682d6a3 "$A" | sha256sum -c -
chmod 500 "$W/inline"
qemu-aarch64 "$W/inline" <"$W/source" >"$W/proposal"
{ printf 'flow aarch64-linux-android\n'; cat "$W/proposal"; } | qemu-aarch64 "$A" >"$W/entry.o"
printf '%s  %s\n' 4e5c0bc206b970cbb201f78d4aa822119dba757a3cf6fd105ae8730b0db20a05 "$W/entry.o" | sha256sum -c -
~~~

完整对照另需 Python 3.12 或以上、z3-solver 4.15.4 和用于独立模型的 Clang 21。复用上面的环境。验收时每次 JSON 流程墙钟上限 25 秒，单独运行的过滤器上限 12 秒，CPU 20 秒，地址空间 2 GiB，栈 8 MiB，禁用 core dump。内联器和单函数适配器还与 300 万步、1 MiB 托管堆、128 层调用上限的前端 Core VM 核对。末段双工具对象对照每次超时 30 秒。只对指定纯数值源使用 Core VM 计算，单次上限 256 步。

~~~bash
E="$H/experiments"
M="$E/hia_arm64_deferred/matrix.jsonl"
T="$W/region"
mkdir "$T"
cp "$F"/{new.hepta,g3} "$E"/hia_arm64_regions/{oracle.py,extend.py,anchor.S,result.jsonl} "$T/"
export TMPDIR="$W"
python3 -IB "$D/compile_filters.py" "$H" "$T" "$S" "$W/verified" | cmp - "$D/images.json"
for B in "$W/bin" "$W/verified"; do
  python3 -IB "$D/check_json.py" "$H" "$M" "$B" | cmp - "$D/text.json"
  python3 -IB "$D/numeric.py" "$H" "$M" "$B" "$T" "$E/hia_portable_u8" \
    "$E/hia_portable_u8_frontend" "$E/hia_portable_u8_arm64" "$E/hia_global_returns" \
    "$A" "$X" | cmp - "$D/numeric.json"
done
~~~
