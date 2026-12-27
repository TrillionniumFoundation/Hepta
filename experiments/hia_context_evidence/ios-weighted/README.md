# weighted 的 iPhoneOS arm64 静态库与离线检查

原始输入是相邻 [six-targets](../six-targets/README.md) 中的 `weighted-five.zip`。
检查器直接取出 515 字节的 `arm64-apple-ios16.o`，保留全部 HIA 指令、符号和
加载命令，生成 700 字节的 BSD 静态库 `libHIAWeighted.a`。它同时核对 macOS
对象。两者共用 164 字节函数体，平台标记不同。

| 输入 | LC_BUILD_VERSION 平台 | 最低版本 | 静态库 SHA-256 |
| --- | ---: | --- | --- |
| iPhoneOS | 2 | 16.0 | `d7811e1ec6c8d52972afa4b0e23fa9715fb316d90ef6c2b77ebc131df7aa5d3c` |
| 单独提供的 iOS 模拟器对象 | 7 | 16.0 | `93cf27922915995e04f1d2c6c182af800cd9efeae4a87e7e2210c23bc6ba864e` |

## 重放

从本目录运行。实测环境为 Linux x86-64、CPython 3.12、GNU ar 2.44、
`libclang-19.so.19`、`libLLVM.so.19.1` 19.1.7、LLD 20.1.8 与 Unicorn 2.1.4。
设 `HIA_LLD` 为本地 `lld` 或 `rust-lld` 通用驱动的绝对路径。如已在 PATH 中
提供同版 `lld`，可省略此变量。输出路径需为新文件。使用其他工具版本可能
改变输出，检查器会拒绝任何不符合固定摘要的对象。

```sh
out=$(mktemp -d)
python3 -I -B ios_weighted.py --output "$out/libHIAWeighted.a" > "$out/result.json"
cmp "$out/result.json" observed.json
python3 -I -B test_ios_weighted.py -v
```

可选的模拟器输入是单独构建的 `arm64-apple-ios16-simulator.o`，SHA-256 为
`7e35e20fa9de3df7b119222e140fd1defddbdd69a2611075fe4f7c5747442de4`。
原始五目标 ZIP 不含它。把 `SIM_OBJ` 设为该文件路径后，在上一步的临时目录
中创建单独的模拟器库，勿覆盖设备库。

```sh
python3 -I -B ios_weighted.py --simulator-object "$SIM_OBJ" \
  --simulator-output "$out/libHIAWeightedSimulator.a" > "$out/both.json"
cmp "$out/both.json" with-simulator.json
```

## 实际验证范围

- 检查设备对象的 Mach-O 头、单个 `__TEXT,__text`、无重定位、导出
  `_weighted` 和明确的平台。BSD `__.SYMDEF` 把该符号映射到文件偏移
  112 的成员头。GNU ar 解包所得字节等于原始对象。Darwin LLD 的
  `-why_load` 确认该符号触发了按索引提取。
- `HIAWeighted.h` 和 `module.modulemap` 是本目录的设备专用接口。
  libclang 对 `Probe.c` 做了目标语法和原型检查。iOS 16 arm64 通过，
  macOS、模拟器、iOS 15 及把一个参数缩成 32 位的负控被拒绝。
  `Probe.swift` 供 Apple 工具链单独验证。本机未用 Swift 编译器。
- 为在无 SDK 的主机上测试真实链接，用 LLVM 从单独写出的 `probe.ll`
  生成与 C 调用方同签名的 20 字节调用代码。LLVM 仅用于这个测试调用方，
  未编译 HIA 正文。静态库中只含原始 HIA 对象。Darwin LLD 以 SDK 字段 0、
  禁用签名和系统库搜索的选项生成临时无签名 dylib。检查链接后的调用跳转、
  符号、RX/只读段、无外部依赖和原始正文。
- Unicorn 只模拟该链接产物中的固定调用方和 HIA 正文。按 16 KiB 页映射，
  验证全部 4,139 行，其中 4,128 组不同。两项参数顺序对照返回 49 和 35。
  每次实际经过 46 条指令，栈指针最深下降 96 字节，最深数据访问相对
  入口栈指针为 −88。核查 X18、保存寄存器、返回地址及栈指针。

## 为什么需要核对输入平台

固定版本 LLD 拒绝把 iOS 设备库链接为 macOS，但在本次负控中，开启
`-fatal_warnings` 后依然接受把同一设备库链接成平台 7 的模拟器产物。
保持参数和输出名相同，用真正的平台 7 静态库重试，两份链接结果逐字节
相同，摘要为 `312576e1ed008204a16a82e3b7f1c70ac8122c0e8ae5044251e515d77ba8259f`。
因此需要同时核对归档成员和链接产物的平台。脚本在独立临时目录内复现此
现象，拒绝该混合输入，不调用也不保留负控映像。这一观察只针对所测 LLD。

离线验证没有调用 Apple SDK、签名、安装、启动 iOS 模拟器或访问手机。
它不验证 dyld、Swift 运行时、应用发布、设备性能或局域网通信。
