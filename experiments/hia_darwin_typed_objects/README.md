# HIA 从同一份 Core 直接生成 macOS 和 iOS 的 ARM64 对象

[实测记录](result.json)覆盖[固定清单](../hia_arm64_deferred/matrix.jsonl)中的 113 份原件。两套发码器在 Apple Silicon 上由 HIA 构建并运行。每套读取已通过对应入口处理的 Core JSON，输出单节可重定位 Mach-O。两套均生成 113 份对象，各 315168 字节。全部对象分别经 Apple 工具核对、独立链接为临时动态库、回读代码和符号。**原件的对象与动态库均未加载执行。** 另用独立构造的纯数学示例在 Mac 上完成 67710 次 C ABI 调用。iOS 只做 SDK 交叉链接和读回。

## 路径与边界

- 57 份文本先由原生 HIA 前端处理。51 份基础 JSON 直接输入，3 份复合枚举和记录、2 份任务先由各自的 HIA 展开器处理。保留 [Linux ELF 对照](../hia_darwin_complete_objects)的 62 份中间结果及 113 份对象逐字节核查。固定案例按格式选择入口，无失败重试。
- [生成脚本](generate_mach.py)沿用已有 HIA 生成器与指令选择。新增逻辑生成两个平台的 HIA 原文，改写栈帧、重算标签与直接跳转、写入完整 Mach-O 节和符号表。用 [macos.patch](macos.patch) 从固定 Linux 版生成 macOS 原文，再用 [ios.patch](ios.patch) 从 macOS 版生成 iOS 原文。两份差分先后使用，原文和工具身份见 [identity.json](identity.json)。程序运行时发码由 HIA 完成，无 LLVM 发码调用。
- 目标为 `arm64-apple-macos13` 和 `arm64-apple-ios16.0`。LC_BUILD_VERSION 的平台分别为 1 和 2，最低版本分别为 13.0 和 16.0。对象 SDK 字段置零，库由实际 SDK 链接。iOS 目标限设备 ABI，未测模拟器和真机运行。
- [指令对照](model.py)使用[原有独立助记符模型](../hia_arm64_typed_text/a64.py)并加入 Apple 帧记录，交给 Apple Clang 单独汇编。两套目标的代码段均与 67292 条独立汇编的指令逐字节相同。Python 重建完整容器并比较所有字节。这个模型与生产端共享槽位和 ABI 约定，无法排除共同的规格错误。
- [链接核查](sdk.py)用 llvm-nm 核对原对象与动态库的所有符号，用 otool 逐地址解码，再核对库的架构、平台版本和完整正文。每件单独链接，未把不同模块重名符号合并。采用 SDK 标准链接与默认系统签名策略，没有安装、发布或部署。宿主工具沿用已有 C 标准流接入与 Apple 链接器。Python 负责生成源码、组织测试及对照。

## 每个目标上的 ABI 核查

| 项目 | 观察和约束 |
| --- | --- |
| 302 函数 | 53 个对象共有 79 个显式导出。另 60 个对象只有局部符号。模块级可链接性不能推断每个内部函数可从 C 调用。 |
| 367 个帧 | 每次 SP 减少 4096 字节时写入 x29、x30，最后设置 x29 为当前 SP，16 字节对齐。返回前恢复 x29、x30 并释放整页空间。SSA 从 SP+1024 开始，边参数临时槽从 SP+16 开始。另有 65 个分配包装入口。 |
| 调用 | 407 处 BL 均解析到本对象内部函数，无外调或系统调用。不使用 Apple 保留的 x18 以及 x19 到 x28。3 个非首块入口按实参存入后的跳转位置单独核对。 |
| 标量参数 | C 导出限制为最多 8 个整数寄存器和 1 个标量返回值。形参入栈前核对 87 个 u8、12 个 bool、99 个 u32 的低位提取和 8 个 i32 的符号扩展。调用者仍须按正确 C 类型传参，bool 使用 _Bool。未覆盖浮点、栈传参、变参、外部回调和异常展开。 |
| 资源 | 135 个函数包含借用形参，均在模块内部。私有约定使用指针和长度两字，内部最多 10 个传值寄存器，x10 和 x11 用作分配游标与上界。公开导出资源描述符会被 Core 类型检查拒绝。未对缓冲区执行读写实调。 |
| 失败语义 | BRK 1 至 5 分别表示显式陷阱、范围或空链、分配、算术、除零。每端静态出现次数为 65、684、58、595、19。未运行异常输入，无信号恢复、写回回滚或完整安全性保证。 |

[额外样例](proofs.py)复用 [18 个固定算术函数](../hia_arm64_typed_text/arithmetic.py)，按数学参考核对 1660 次正常结果，跳过 421 个异常输入。另写 3 个导出覆盖所有 65536 对 u8 回绕加法、模块内调用和非首入口、两种布尔取反、512 次含第八个参数的混合类型选择。执行前核对完整对象。借用样例在无导出时只编译和链接，增加资源导出则由宿主返回 E_HIA_TYPE，Linux 和两套 Darwin 发码器均返回 2 且无输出。

## 复验

使用可信 Hepta 检出根 H，按[上一步说明](../hia_darwin_complete_objects/README.md)准备 Linux 上的 T 与 B，以及 Mac 私有目录 W 中的 reference 和 rebuilt、已核验的稀疏形参工具包 K。严格比对的工具版本为 macOS 26.6.2、Apple Clang 21.0.0、macOS 与 iPhoneOS SDK 27.3。不同系统版本、工具链或链接元数据可能触发身份检查失败。

Linux 上用 Python 3.12 和 QEMU 用户态，从生成器重新导出 HIA 原文，比较两级差分、Core、两种工具镜像及实际构建结果。

~~~bash
set -euo pipefail
umask 077
E=$H/experiments
D=$E/hia_darwin_typed_objects
python3.12 -IB "$D/reference.py" "$H" "$E/hia_arm64_expanded_host" "$T" \
  "$E/hia_arm64_core_json" "$E/hia_arm64_owned" "$E/hia_arm64_typed_text" "$B"
~~~

Mac 上只需要固定 HIA 原文及差分和上一步的已核验材料。使用一个全新的 W/mach 子目录。

~~~bash
set -euo pipefail
umask 077
E=$H/experiments
D=$E/hia_darwin_typed_objects
/usr/bin/python3 -IBS "$D/check.py" "$K" "$E/hia_darwin_arm64_host" \
  "$E/hia_darwin_two_buffers" "$E/hia_darwin_complete_objects" "$E/hia_arm64_typed_text" \
  "$W/rebuilt" "$W/reference" "$W/mach" | cmp - "$D/result.json"
shasum -a 256 "$W/mach/comparison.jsonl"
~~~

各目标的 HIA 原文、发码工具、样本对象、逐件 comparison.jsonl 保存在 W/mach。每条记录含原文与 Core 摘要、处理入口、导出、Linux 与两套 Mach-O 的摘要和正文摘要。汇总的 objects 字段按清单顺序拼接各对象 SHA256 小写十六进制字符串再做一次 SHA256。仓库仅保留复验源码、差分和小记录。
