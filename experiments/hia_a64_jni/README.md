# HIA 原生链接 Android JNI 共享库

[两输入相加示例](USAGE.md)面向 Android arm64-v8a、最低 API 26。它提供静态方法 `org.hepta.hia.HiaCombine.combine(int, int)`，按低八位回绕相加。示例 AAR 大小为 2,726 字节，SHA-256 为 `0c92d2a5d50f0748893a8b5808d7774f680059bec2b9fd4508876e4881e5d1c8`。只在可信开发环境复验。

## 实现范围

[HIA 链接器](shared.hepta)复用[单导出后端](../hia_a64_leaf/README.md)的两种受限 ELF64 对象布局和严格输入检查。只支持已检查的 62 个纯 u8 函数，每个参数按顺序使用一次，按加减计划左折叠。普通对象保留栈帧。显式寄存器候选将截断移到最后。链接器保留完整函数体，写入固定的 ARM64 JNI 入口、一个全局动态符号、两种符号查找表、动态段、只读重定位保护和不可执行栈声明。输出是无导入、无重定位的 ET_DYN，包含相互分离的只读、只读可执行及读写段，文件偏移和虚拟地址满足 4 KiB 与 16 KiB 页对齐。库名固定为 `libhiacombine.so`。

[入口](entry.S)不访问 JNIEnv 或 jclass。按 JNI 静态方法约定，整数参数从 W2 至 W7 开始。包装代码把它们按顺序搬到 W0 至 W5，然后直接跳到真正的 HIA 函数。未使用的参数寄存器不影响结果。生成 2 至 6 个参数的五种 Java 8 签名时，类名和库名相同，每个应用只能选择一个变体。Java 与归档工具仍在宿主侧。生产入口和 Agent 默认目标未改变。

## 独立检查与实验范围

- [作者程序](jni_source.py)从受限模式生成链接器。两种宿主分别编译并执行 HIA 链接器。ARM64 工具运行于 Linux 用户态 QEMU。每个共享库与 Linux LLD 19.1.7 独立链接结果逐字节相同。全部 124 个 .so 以及对应 124 个 AAR 的摘要都与独立的 [Android NDK 28.2.13676358 和 JDK 17 构建](ndk.json)相同。Linux 侧使用 JDK 21 生成相同的 Java 8 类和 JNI 头。D8 另行生成五份 DEX。
- [独立验证器](read_jni.py)读取实际 ELF 字段、导出、指令及尾跳地址。按[既有定义](../hia_a64_leaf/read_leaf.py)重新检查 496 个函数性质。另有 124 个求解查询覆盖 JNI 入口的实际寄存器搬移、任意独立高位和完整结果。所有上述查询均返回 unsat。仅在原函数模型、有效可写对齐栈及有效返回地址等条件下成立。
- [观测](observation.json)保留 34 个拒绝或语义反例。将第一条传参从 W2 错移为 W3 后，Java 参数 0 和 255 在两个版本中均得到 254，原函数应返回 255。错误版本未执行。
- [测试调用器](caller.S)将完整共享库原样嵌入 Linux 静态测试程序，通过实际 BL 调用 JNI 动态符号对应的字节。两输入穷举，更多参数对五个边界值做笛卡尔积。高位统一取全零、全一两种，合计 2,746,288 次返回值对照。调用前后核对封存文件。此实验没有通过 Bionic 动态加载或 Android 虚拟机执行该新库。
- [客户程序核对](java-consumer.json)使用从所交付 AAR 中提取的 classes.jar 独立编译调用方。检查实际 invokestatic 指令、参数数量、返回值和 loadLibrary 名称。错误的一参数调用拒绝编译。

未测试这份库在 Android 实机应用中的运行。没有为此签名、安装或启动应用。本实验没有通用链接、性能或完整语言安全证明。

## 复现

使用 Linux x86-64、Python 3.12、原仓依赖和 Z3 4.15.4。S 指向 [ARM64 状态修正版](../hia_a64_status/README.md)的 stage3。Q 和 JAVA 为对应的 QEMU 及完整 JDK 的 java 路径。OUT 指向外部私有目录。所有输出文件必须尚未存在。

```sh
set -eu
D=experiments/hia_a64_jni
A="$OUT/HIA-Android-Combine.aar"
python3 -IB "$D/build_example.py" "$S" "$Q" "$JAVA" "$A"
python3 -IB "$D/audit_aar.py" "$A"
python3 -IB "$D/check_client.py" "$A" "$JAVA" | cmp "$D/java-consumer.json" -
python3 -IB "$D/kit.py" "$A" "$OUT/HIA-Android-Combine.zip"
```

完整复验还需同一份 [borrowed](../hia_a64_owner/README.md) 工具的 X、ARM 两个宿主版本，以及与原记录一致的 Clang 与 LLD。直接使用两种宿主运行同一 HIA 链接器。LLVM 仅用于独立参考和运行测试入口。

```sh
python3 -IB "$D/jni_source.py" | cmp "$D/shared.hepta" -
python3 -IB "$D/qualify_jni.py" "$S" "$X" "$ARM" "$CLANG" "$LLD" "$Q" "$JAVA" \
  "$OUT/check.json" --example "$OUT/second.aar" --ndk-objects "$OUT/objects.json"
cmp "$D/observation.json" "$OUT/check.json"
cmp "$A" "$OUT/second.aar"
```

在已配置 Android SDK 34、build-tools 34.0.0、NDK 28.2.13676358、JDK 17.0.7 的 macOS 构建机，可以独立重放原生库及 AAR 的交叉构建。使用上一步输出的 objects.json。脚本只调用本地构建工具。

```sh
python3 -IB "$D/android_reference.py" "$ANDROID_SDK_ROOT" "$OUT/objects.json" | cmp "$D/ndk.json" -
```

## Android SDK 消费侧

[独立消费试验](consumer.py)直接读取示例 AAR。它从归档中提取 classes.jar，使用 Android SDK 34 编译新的 [Application](consumer/Probe.java)，再用 D8 转换为 DEX。读取器按方法索引核实 `combine(II)I` 是公开静态 native 方法，类初始化代码加载 `hiacombine`，调用方的 onCreate 中有两个直接调用点。它们只经过编译。

AAPT2 链接最小无权限清单。打包脚本把 DEX 和原生库写入临时未签名 APK，在偏移 16,384 处校验未压缩的 .so 和交付字节完全一致。独立读取打包结果后，移除临时 APK 与工作目录。[观测](consumer.json)保留 DEX 和调用点摘要。过程未调用 Gradle 或 Android 包管理器，没有安装、签名或启动应用。

```sh
python3 -IB "$D/consumer.py" "$A" "$ANDROID_SDK_ROOT" | cmp "$D/consumer.json" -
```

无需编译器、设备或 SDK 的离线记录核对可使用 `python3 -IB "$D/check.py" "$A"`。省略 AAR 路径时只检查仓内记录。这个检查不重跑证明或机器指令。
