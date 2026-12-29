# 由 HIA 写出 Apple arm64 对象与静态库

[apple.hepta](apple.hepta) 为[单导出 ARM64 实验](../hia_a64_leaf/README.md)新增独立输出。它读入 16 字节小端前缀与完整的 AArch64 ELF64 ET_REL，按既有 HIA 指令和对象规则重建全部输入字节，匹配后输出指定目标的 Mach-O 对象或索引静态库。普通版保留栈帧，显式折叠版保留寄存器实现。输入符号固定为 `combine`，函数为 2 至 6 个 `u8` 参数按顺序回绕加减，返回一个 `u8`。工具不会自行选择优化方案。

前八字节给出 `LC_BUILD_VERSION` 平台编号，后八字节的 0 表示 `MH_OBJECT`，1 表示仅一个成员的 Darwin 静态归档。所有其他目标和模式均拒绝。归档使用 BSD 扩展名及 `__.SYMDEF` 索引，对外符号为 `_combine`。平台标记由调用方显式指定，输入中不携带 Apple SDK 身份。

| 编号 | 目标 | 最低版本 | 例库 |
| --- | --- | --- | --- |
| 1 | macOS arm64 | 13.0 | macos-arm64 |
| 2 | iOS 真机 arm64 | 16.0 | ios-arm64 |
| 7 | iOS 模拟器 arm64 | 16.0 | ios-arm64-simulator |

[构造脚本](apple_source.py)复用原有 HIA 构造器和对象容器函数。[复验脚本](qualify_apple.py)在 Linux x86-64 和 QEMU 用户态 ARM64 上重建并运行同一份 HIA 输出程序。HIA 在输出对象和归档时不调用 Clang 或 LLD。独立 C 客户端和对照链接使用 LLVM 19.1.7。XCFramework 的目录清单和 ZIP 使用 Python 标准库写出。仓库现有 CLI 和目标默认值不变。

## 验证结果

[全量记录](observation.json)保存了 62 份限定 Core、两种机器码布局和三个平台的证据。完整复跑两次，报告逐字节一致。

- 372 组对象与静态库分别通过两种主机上的 HIA 写出，普通版 186 个对象也与原有三个 Apple 宿主后端的完整输出相同。每个目标和参数数量下，通过头文件及 Clang 模块导入的两个 C 客户端对象相同。每组分别链接对象和归档，两个无签名的测试映像逐字节相同。
- [独立读取器](apple_check.py)在链接前核对索引、对象、符号、平台与最低系统版本。对最终 C 探针读取受限的链接器布局，检查版本和段权限、导出树、完整符号表、调用者参数零扩展、直接 BL、返回路径及实际函数体。机器码不使用 Apple 保留的 X18。
- 三个平台得到 124 段互不相同的调用者与函数组合。对每段所含函数复跑 4 个原有 Z3 条件，再检查完整调用的返回值和调用者栈帧与被调用者栈帧的分隔。496 个函数条件和 248 个调用条件均得到 unsat。前提是已核对的指令模型、有效返回地址、与代码分离的可写栈、16 字节对齐及足够的无回绕空间，最大深度为 128 字节。
- 三目标共用的每段 `__text` 原样放入 Linux 静态 ELF 测试架，用 QEMU 用户态 ARM64 调用，共比对 2,746,288 次返回结果。两参数穷举 65,536 组低字节，其他参数取 0、1、127、128、255 的笛卡尔积。每组分别置参数高位为全零和全一。三平台相同字节只执行一次。
- 146 个格式或指令破坏测试通过。另有两次把合法加法换成合法减法，在输入 0 和 90 上得到 166，原 Core 要求 90。语义检查找到了两处差异。
- 6 次跨目标错配均被链接前的独立检查拒绝。记录中的 ld64.lld 拒绝了 4 次涉及 macOS 的错配，却接受 iOS 真机与模拟器互换。后两次的最终映像和正确映像完全相同，因此不能只检查链接成功或最终文件摘要。

## 可携开发样例

[构建脚本](build_example.py)验证[现有 v2 输入](../hia_assembler_android/sum.hepta)与 `a+b` 的 Core 一致，采用显式折叠计划，重新生成并检查三份库。交付的 [XCFramework 用法](USAGE.md)只覆盖该二参数加法。由压缩包读回的库和头文件再次用于 C 头文件、Clang 模块及 Objective-C 的 `@import` 三条路径。Objective-C 的链接后正文与 C 一致，额外的运行时元数据没有纳入语义证明。[示例记录](example.json)含三套链接摘要及六项错配测试。

这次仅做本地离线交叉构建。链接器使用明确的最低版本和同值的 SDK 版本字段，没有加载 Apple SDK，且显式关闭临时签名和 UUID。当前没有 Swift 编译器、Xcode 导入或 Apple 环境执行证据。未安装或签名应用。以上结果没有证明系统加载、全部汇编器、通用程序或设备安全性。

## 本地复现

从仓库根目录使用 Linux x86-64、Python 3.12、原仓依赖、Z3 4.15.4 和脚本内摘要对应的工具。S 是 [ARM64 状态修正版](../hia_a64_status/README.md) stage3。X 与 A 为 [borrowed 编译器](../hia_a64_owner/README.md)的 Linux x86-64 与 ARM64 宿主版。CLANG、LLD、LD64 和 QEMU 分别指向 clang-19、ld.lld-19、ld64.lld-19 和 qemu-aarch64，保留各自的调用名。OUT 使用新的工作树外目录。

```sh
set -eu
D=experiments/hia_a64_apple_kit
OUT=$(mktemp -d)
python3 -IB "$D/apple_source.py" | cmp "$D/apple.hepta" -
python3 -IB "$D/qualify_apple.py" "$S" "$X" "$A" "$CLANG" "$LLD" "$QEMU" "$LD64" "$OUT/full.json"
cmp "$D/observation.json" "$OUT/full.json"
ZIP="$OUT/HIACombine.xcframework.zip"
python3 -IB "$D/build_example.py" "$S" "$QEMU" "$CLANG" "$LD64" "$ZIP" "$OUT/example.json"
cmp "$D/example.json" "$OUT/example.json"
python3 -IB "$D/verify_example.py" "$ZIP"
python3 -IB "$D/archive_kit.py" "$ZIP" "$OUT/HIA-Apple-Combine.zip"
```

| 文件 | 字节 | SHA-256 |
| --- | ---: | --- |
| HIACombine.xcframework.zip | 5,906 | `ed4ae8a81931978af87054140dd4407690b0bd3ee566d7942257b2c8c7da47aa` |
| HIA-Apple-Combine.zip | 24,636 | `b980436a6bf15e73008efe5fbad0d9ee0f9d1eb2fc3e19583ffc09059d229722` |
