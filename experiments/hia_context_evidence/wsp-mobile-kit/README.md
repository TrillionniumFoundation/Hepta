# HIA 五函数移动端交付与复验

[HIA-Mobile-Kit.zip](HIA-Mobile-Kit.zip) 是可直接交给应用开发者的包，含中文说明、原始 HIA 源码和寄存器计划、Java 绑定及样例、Swift 与 C 调用方、完整测试数据和文件清单。接入方法见 [GUIDE.md](GUIDE.md)。

| 内容 | 文件名 | SHA-256 |
|---|---|---|
| Android arm64-v8a 原生库及 Java 8 绑定 | hia-wsp.aar | a877995f9eee44c678a42a8d05174634b98b97fdc25764a6d95c595d4289df33 |
| iOS 16 arm64 设备与模拟器静态库 | HIAWSP.xcframework.zip | 4522fdbceae5f52b0bc616d267a560b5a0316a111389889b2b0b4c80f34ac46e |
| 汇总开发包 | HIA-Mobile-Kit.zip | 9e65875700ce8e817f44ce6dcff8557cc93825e1f561711bbdb5fc609dd40e32 |

## 输入与证据范围

核对 Hepta 证据提交 2ecf54cf6239991a8481847d7e9b1d4be4244bd0 中三个 Git blob。重建时以相对目录取 [arm-leaf-reg.zip](../v5-arm-ccmp/arm-leaf-reg.zip)、[新计划收据](../v5-arm-ccmp/observed.json)、[原计划收据](../v5-arm-leaf/observed.json)。common.py 锁定每项摘要，只读 ZIP 数据，不执行其中的脚本。五份计划依次为 33、4、18、3、3 条指令。时钟入口明确采用 wsp_clock_select_ccmp。保留源、Core、计划、对象、正文和已完成的 Z3 与 cvc5 查询身份。这里按精确字节复用原验证，未把之前的证明计为新求解。

- 原始 884 行 WSP 样例按质量门 320、时钟 255、FOSD 309 取出。逐行用独立的 u64 与浮点位模式规则回算，再加 weighted 和 merge_bits 各 4 个单独列出的边界例。总数 **892 行**。Android 样例每行 64 字节，按大端依次为两个 32 位整数（函数序号与参数个数）、一个 64 位期望值、六个 64 位输入（补零）。与 C 常量表逐行比较相同。这里没有在手机或模拟器执行断言。
- Android 从同一批已验证正文用 Hepta 原 ELF 写入器生成五份 ET_REL。每个对象 SHA-256 都与之前相应的 Android 对象相同。JNI 保留帧和返回地址，将 x2 起的 3 至 6 个 jlong 依次放入 x0 起的寄存器。五处 BL 均经真实链接后静态解码并核对目标正文。使用 OpenJDK 生成 JNI 头、编译完整 Java 样例，通过 javap 核对检查器中的五处调用，另用 class_contract.py 验证原生方法签名及库加载名。native_contract.py 独立读取 PT_DYNAMIC，复查两套符号散列表、区段权限、整页布局、无动态依赖和无待处理动态重定位。库在 AAR 中未压缩，数据偏移 16,384。check_apk.py 供最终单库测试 APK 单独核验。未使用 NDK、D8、ART 或 Android 设备，未构造 APK 或 DEX。
- 两个 Apple 切片的五个归档成员各自与上游对象逐字节相同。使用 BSD 符号索引、GNU ar 独立提取及 Darwin LLD 强制按符号解析。逐一核对 Mach-O 平台、最低版本、导出及链接后正文。另有两份相同的 Apple SDK 回执，SHA-256 均为 848698918b701cc3362e994826c89c07b709031c8ce8c49585fa48b9fb0be14f，目录只保留一份 [apple-sdk.json](apple-sdk.json)。iPhoneOS 和 iPhoneSimulator SDK 27.3 上，Apple Clang 21 与 Swift 6.4.4 分别编译、链接调用方并核对每个最终函数体。交换头文件会被拒绝。xcodebuild 重新封装后元数据、头和静态库与现有 XCFramework 一致。未签名、安装、启动模拟器或执行目标映像。
- [observed.json](observed.json) 含 42 项静态拒绝对照，覆盖每个 JNI 桥的参数、栈帧、跳转与实际正文，以及层级错误、类、归档索引、平台、样本和 ZIP 对齐等。APK 负控只测试原生 ZIP 条目。未提供系统装载、性能、网络分发或真机可用性证明。

## 离线复验

在本目录执行。仅检查发布字节及负控需要 Python 3.12 和相邻的三个上游输入。制作压缩包还依赖本地 zlib，其版本可能影响压缩字节。先核对清单。

~~~sh
set -eo pipefail
sha256sum -c SHA256SUMS
python3 -I -S -B build.py --inspect
python3 -I -S -B build.py --bundle | cmp - HIA-Mobile-Kit.zip
python3 -I -B apple-accept.zip --inspect
~~~

完整重建使用 Linux x86-64、CPython 3.12、GNU ar 和 readelf 2.44、OpenJDK 21.0.13.1 的 jdk.compiler 与 jdk.jdeps 模块，以及 LLD 20.1.8。H 为受信的 Hepta 源目录，版本 0785eef9cebb818efdf88cfb31617acaeb839466。只加载经哈希固定的 hepta/hia_machine_aarch64_elf.py。L 为 rust-lld 通用驱动的绝对路径，完整文件 SHA-256 为 5b224e53ad32986a5bf2e349addbe00c5ef37814a6a5584a9f2e3d03bb524306。工具不会安装依赖或访问网络。实测在不同的临时目录中重建，报告和三个产物全部逐字节一致。

~~~sh
python3 -I -S -B build.py "$H" "$L" | cmp - observed.json
python3 -I -S -B build.py "$H" "$L" --aar | cmp - hia-wsp.aar
python3 -I -S -B build.py "$H" "$L" --xcframework | cmp - HIAWSP.xcframework.zip
python3 -I -S -B build.py "$H" "$L" --sdk | cmp - apple-accept.zip
~~~

可选 Apple SDK 验收只需要把 apple-accept.zip 放入受信 Apple Silicon 开发环境中的临时目录。先核对 ZIP 摘要 3f492e2340025e0d47473c15f7e718505786c8825aede4be46e33caf4ea3c766。脚本在私有临时目录使用随 Xcode 提供的开发工具，仅输出一份 JSON，工具版本不同时不宜逐字节比较回执。

~~~sh
/usr/bin/python3 -I -B apple-accept.zip --sdk
~~~
