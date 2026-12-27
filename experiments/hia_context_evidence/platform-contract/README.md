# Apple arm64 链接前双输入核验

本工具针对一个 HIA 标量函数和一个直接调用方。构建任务明确选择目标后，工具逐个比对 **HIA 对象、调用方对象** 的平台和最低版本，检查调用符号与重定位，最后交出已验字节。它不会调用链接器、执行目标代码或改写输入。这里保留的是独立实验，未接入 Hepta 生产命令。

## 为什么要在链接前检查两份输入

[Hepta 3a3ccca](https://github.com/TrillionniumFoundation/Hepta/tree/3a3ccca949ca6e4bf3a42240af62d63968a984bb) 中的 `tools/build_hia_portable_scalar.py` 已在 `_apple_phone` 核对 HIA 对象，要求相对于已验 macOS 对象只有整个 `LC_BUILD_VERSION` 命令允许不同。`hepta/hia_arm64_object_format.py` 的 `bind_supplied_arm64_scalar_object` 可按显式目标独立检查这三个平台的 HIA 标量对象。`hepta/object_symbols.py` 可核对定义与导入。外部调用方在这个生成流程之后才加入，符号一致无法区分设备和模拟器。

历史静态链接试验把两个角色分别换成另一平台的有效对象。所测 Darwin LLD 20.1.8 拒绝了涉及 macOS 的 8 组，接受了 iOS 设备与模拟器间双向替换的 4 组。那 4 组输出均与正确输入的结果逐字节一致，仅检查成品无法识别误配。`fixtures/prior-apple.json` 是原试验记录，结论限于所测版本、参数与样本。本次复验直接读取当时记录，未重新链接。

## 使用

在本目录运行，令 `HEPTA` 指向可信的上述提交检出。使用 POSIX 系统和 Python 3.12 标准库，实测 Python 3.12.16。无需联网、安装包、LLVM、SDK 或签名。脚本固定并核对实际导入的四份 Python 源码，回归另核对生成器和构建工具。没有重新核验全仓 Git 树。应使用只读且受信的源码树、脚本和独立合同。

从已有七目标包选择 iOS 设备对象，并检查给定调用方。

```sh
python3 -I -S -B prelink.py --checkout "$HEPTA" \
  --target arm64-apple-ios16 --contract fixtures/weighted.json \
  --bundle fixtures/weighted-seven.zip --caller fixtures/ios.o
```

也可输入两个独立目标文件。这里选 iOS 模拟器。

```sh
python3 -I -S -B prelink.py --checkout "$HEPTA" \
  --target arm64-apple-ios16-simulator --contract fixtures/weighted.json \
  --provider fixtures/ios-simulator-provider.o --caller fixtures/ios-simulator.o
```

| 显式目标 | 平台号 | 必须匹配的 minOS | 调用方样本 |
| --- | ---: | ---: | --- |
| arm64-apple-macos13 | 1 | 13.0.0 | macos.o |
| arm64-apple-ios16 | 2 | 16.0.0 | ios.o |
| arm64-apple-ios16-simulator | 7 | 16.0.0 | ios-simulator.o |

成功返回 0，标准输出为 JSON。追加 `--pair-zip` 时标准输出改为包含 `provider.o`、`caller.o` 和 `receipt.json` 的确定性 ZIP。建议由构建进程用 `subprocess.run(..., stdout=subprocess.PIPE, check=True)` 接收成功结果，仅向链接步骤提供这两份快照，并保持同一目标和 minOS。复读原路径、跨进程保存后未重新校验、另行选择链接参数均超出这里的保障。快照没有签名。内存接口 `check_pair` 和 `check_bundle` 也返回不可变字节。

把第一条命令的调用方改为 `fixtures/ios-simulator.o` 可复现误配。输入核验失败时退出码为 2，标准输出为空，标准错误返回 JSON，其中 `role=caller`、`code=PLATFORM`、`expected=2`、`actual=7`。六目标包没有模拟器对象，向它请求模拟器会返回 `BUNDLE_TARGET`，不会改取设备对象。

## 验收范围

- 合同 `fixtures/weighted.json` 为两个角色分别记录目标及已审阅对象 SHA-256，另有逻辑导出名和精确最低版本。应从受信的审阅流程取得合同。对新程序须独立审阅并替换合同，不能直接根据待验包自动认可其内容。
- 仅读取有界普通文件，拒绝末端符号链接。合同、单个对象上限各 64 KiB，原始 ZIP 上限 4 MiB。ZIP 路径只读，检查构建器的规范未压缩布局、清单、各文件的大小和摘要、源码与 Core 摘要、所选平台的后端及正文摘要。未选对象只检查文件记录。没有重新汇编或证明包内源码与 Core 等价，也没有认证清单的作者。
- 两侧必须为薄 arm64、CPU 子类型 ALL 的 `MH_OBJECT`，各有唯一 `LC_BUILD_VERSION`。最低系统版本高、低或补丁位不同均拒绝，这是本工程的精确合同约束。HIA 侧用仓内独立绑定器，要求 SDK 字段为 0。调用方允许 SDK 为 0 或不低于最低系统版本。
- 调用方限单个 `__TEXT,__text` 代码节、一个公开入口和一个外部导入。核对符号表、文件范围、唯一 `ARM64_RELOC_BRANCH26` 及其实际零加数 BL 占位指令。没有覆盖通用多节 C、Swift、库归档、Fat Mach-O、arm64e 或间接调用。函数签名、传参与返回值语义、内存安全、链接后重定位、加载、设备运行和发布权限均需另验。目标选择由受信调用方提供，不从硬件或文件名推断。合同和目标同时被误选仍会放行匹配该错误目标的一对合法对象。

## 重放回归

```sh
python3 -I -S -B verify.py --checkout "$HEPTA" | cmp - observed.json
```

本目录包含全部样本。`weighted-six.zip` 与 `weighted-seven.zip` 复用同一提交的真实产物。三个 `*-provider.o` 从七目标包逐字节取出，三个调用方由 LLVM 19.1.7 生成并与上次静态链接记录逐一比对。回归另用仓内 `write_macho_object` 将相同的调用正文封装成另一种合法布局，逐个目标确认需要匹配的新摘要。没有为新布局主张语义证明。

三个目标正确组合均通过，六目标包中的 macOS 与设备对象也均匹配。**124 项预期拒绝全部命中指定角色和错误码**，包括 12 组实际平台互换、为互换对象改写匹配摘要后的 12 组再验、两侧共 18 项最低版本偏差，以及架构、符号、调用重定位、声明、文件摘要与 ZIP 结构负控。部分负控在接口和命令行重复验证，数量不代表独立缺陷数。输出中的 `previous_linker` 引用既有试验，本轮 `linker_invoked`、`execution` 和 `semantic_proof` 均为假。
