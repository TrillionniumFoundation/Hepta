# 六个目标与 iOS 模拟器的链接验收

[Hepta 3a3ccca](https://github.com/TrillionniumFoundation/Hepta/tree/3a3ccca949ca6e4bf3a42240af62d63968a984bb) 的同一份 [HIA 源码](https://github.com/TrillionniumFoundation/Hepta/blob/3a3ccca949ca6e4bf3a42240af62d63968a984bb/examples/hia_program/portable_weighted.hepta) 已经生成六个目标对象。加上 iOS 模拟器后共七项。所有目标都完成了真实离线链接及链接后指令模型检查。**本轮 9 份最终映像均未运行。** 早期桌面运行收据单列，不能据此宣称手机可运行或全局域网兼容。

| 目标 | 对象字节 | 实际链接产物 | 关键前提 | 相同对象的历史原生运行记录 |
| --- | ---: | --- | --- | --- |
| Linux x86-64 | 1,056 | 2,704 字节 ELF | 宿主须解析 `abort` | 5 个配置槽 |
| Linux AArch64 | 1,144 | 2,840 字节 ELF | 宿主须解析 `abort` | 无 |
| macOS arm64 | 515 | 16,536 字节 dylib | 平台 1，最低 13.0 | 2 个配置槽 |
| Android arm64 | 856 | 2,176 / 2,560 字节 ELF | 局部绑定或正确的 GOT 解析 | 无 |
| iOS arm64 设备 | 515 | 32,920 字节 dylib | 平台 2，最低 16.0 | 无 |
| Windows x64 | 106 | 1,536 / 2,560 字节 DLL | 提供方和调用方，IAT 必须正确绑定 | 无 |
| iOS arm64 模拟器 | 515 | 16,536 字节 dylib | 仅七目标包，平台 7，最低 16.0 | 无 |

表中每个最终映像均在独立临时目录内重建两次且匹配。Android 有两种链接方式，Windows 分为两个协作的 DLL，因此七项对应九份文件。各子卷保留固定输入、构建命令、SHA-256、结构、反汇编及证明记录，重建后清理临时二进制。LLVM 只编译各平台的独立测试调用方。HIA 的四参数标量函数由提交中的构建器提供。

## 一条命令复核

将以下七个目录解压为同级目录，再进入 `six-linked-summary`。所有命令离线执行，不启动用户程序。

- `six-qual` 保存六、七目标 ZIP 与源码身份记录。
- `six-linux-proof` 保存直接解析 Linux 对象的前置证明。
- `six-linux-link`、`six-windows-link`、`six-apple-proof`、`six-android-link` 分别保存链接后证据。
- `six-linked-summary` 保存矩阵检查器和历史收据。

仅复核保留证据时，用标准 Python 3.12 即可。第一条命令核对原始 ZIP、对象身份、全部子卷结果与脚本指纹、查询计数和历史收据。第二条运行 8 个一致性测试。

```sh
python3 -I -S -B matrix.py | cmp - observed.json
python3 -I -S -B test_matrix.py -v
```

要从保存的实际对象重新链接、建模并求解，将 `HEPTA` 指向完整干净的 `3a3ccca949ca6e4bf3a42240af62d63968a984bb` 检出，`LLD` 指向可信的 `lld` 或 `rust-lld` 通用驱动。不要设置非空的 `HEPTA_*` 或 `HIA_*`。实测 Linux、Git、Python 3.12.16、pyelftools 0.32、z3-solver 4.15.4.0、cvc5 1.3.1、libLLVM.so.19.1（19.1.7）、LLD 20.1.8、GNU objdump 2.44。子卷目录需可写入自动清理的临时文件。其他工具版本的字节若不匹配会被拒绝。

```sh
python3 -I -B matrix.py --replay --checkout "$HEPTA" --lld "$LLD" | cmp - observed.json
```

该命令依次复跑五个静态验证器，逐字节比较它们的输出。它从哈希固定的 ZIP 取对象，利用仓内官方汇编接口复核规范 Core。它不会重新运行原归档的模拟、历史桌面程序或签发流程。若需要从源码重新构建两个原始 ZIP，另见 [six-qual](../six-qual/README.md)。

## 证明覆盖与限制

- 只覆盖 `weighted(x, gain, bias, charge)` 和匹配的测试调用方。对所有四元 u64 输入，模型中返回值为 `(x × gain + bias − charge) mod 2⁶⁴`。入口传参、栈、保留整数寄存器、返回点以及链接目标的检查范围以各子卷为准。
- 链接后的 Z3 与 cvc5 查询共 78 项，其中 11 项确认前提可满足，67 项找不到违例。116 项负控包含 29 项求解器反例和 87 项其他对照。计数不含对象阶段的重复检查。三份 Apple 映像只共享一套指令布局，模型查询只计一次。两套求解器共用建模过程，计数不能换算为安全概率。
- Linux 的导入符号虽位于不可达的错误路径，加载时仍需解析。Android 的 PLT 模式与 Windows 的导入调用依赖正确的动态绑定。Apple 的三个输入必须在链接前分别验证。实测 LLD 20.1.8 对 4 组设备和模拟器误配仍能生成与正确链接完全相同的文件。这些误配在输入校验时均被拒绝。
- 早期 `six-qual` 归档对四套不同指令映像各做过 43 组有限输入模拟，合计 172 次。七目标模式没有增加另一组输入，不能重复累计。此处链接后的检查均为静态检查。
- `historical/` 保存旧五目标包的匿名汇总和 3 份不同内容的代表收据。历史提交为 `3f622ab`。源码、Core 及对应 Linux x86-64 和 macOS arm64 的原始对象与本次一致，之前运行的最终映像不同。重算每个配置槽的 4,139 行参考值及摘要，共 4,128 组不同输入。5 个 Linux 加 2 个 macOS 配置槽来自原有汇总，非唯一物理机器数。收据没有硬件身份或远程执行认证。
- 本轮没有测试实际系统加载器、手机安装、签名、JNI/ART、Swift 运行时、网络分发、回滚、性能或其他 HIA 程序。保留的摘要用于身份校验，不能代替发布签名。模型结果不构成通用编译器或整机绝对安全证明。
