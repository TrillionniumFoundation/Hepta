# HIA 移动端五函数开发包

面向 Android arm64-v8a、iOS 16 及以上 arm64 设备和 Apple Silicon iOS 模拟器。五个原生函数都只接受和返回 64 位字。包内有原始 HIA 源码、显式寄存器计划、可调用库、样例及来源摘要。没有应用、证书、安装脚本或设备发现功能。

在解压目录内先核对 SHA256SUMS。Linux 可用 sha256sum -c SHA256SUMS，macOS 可用 shasum -a 256 -c SHA256SUMS。摘要用于一致性核对，不提供发布方身份认证。

| HIA / C | Java 的 HiaWsp 静态方法 | 参数顺序 | 指令数 |
|---|---|---|---:|
| wsp_quality_gate | qualityGate | mean、risk、calls、j、margin、scope | 33 |
| wsp_clock_select | clockSelect | parent、candidate、actualTick、targetTick | 4 |
| wsp_local_fosd_select | localFosdSelect | parent、candidate、cdfMargin、meanGain、scope | 18 |
| weighted | weighted | value、gain、bias、charge | 3 |
| merge_bits | mergeBits | first、second、mask | 3 |

质量门的前五个参数及 FOSD 的 cdfMargin、meanGain 是 binary64 原始位串。Swift 使用 value.bitPattern，Java 使用 Double.doubleToRawLongBits(value)。Java long 的符号只影响显示和有符号运算。勿将浮点数数值强转为整数。其余字段均为整数或字。质量门返回诊断掩码，时钟与 FOSD 返回选定的值。weighted 按 64 位回绕计算 value × gain + bias − charge，merge_bits 返回 (first & mask) | second。

## Android

将 android/hia-wsp.aar 放到应用模块的 libs 目录。下例使用 Kotlin DSL，要求应用支持 arm64-v8a，最低 API 23。合并到已有设置时保留项目自身依赖。若需对照本包的原生文件摘要，请保留此库的调试符号，避免应用构建过程再裁剪它。

~~~kotlin
android {
    defaultConfig {
        minSdk = 23
        ndk { abiFilters += "arm64-v8a" }
    }
    packaging {
        jniLibs {
            useLegacyPackaging = false
            keepDebugSymbols += "**/libhia_wsp.so"
        }
    }
}
dependencies {
    implementation(files("libs/hia-wsp.aar"))
}
~~~

Java 8 绑定位于 org.hepta.wsp。以下 Kotlin 片段在已有 Android Context 中调用，完整 Java 例子见 android/HiaWspExample.java。建议测试时在工作线程执行。

~~~kotlin
import org.hepta.wsp.HiaWsp
import org.hepta.wsp.HiaWspVectors

fun checkHia(context: android.content.Context) {
    check(HiaWsp.weighted(7L, 6L, 9L, 2L) == 49L)
    context.assets.open(HiaWspVectors.ASSET).use {
        check(HiaWspVectors.verify(it) == 892)
    }
}
~~~

AAR 的 ELF 加载段按 16 KiB 对齐，AAR 内未压缩库本身也在 16 KiB 边界。应用打包会重新布局。对单个、只含本原生库的 arm64 测试 APK，可用 Python 3.10 或更高版本执行 python3 -I -B android/check_apk.py app.apk。它核对未压缩库、偏移、库和样例的精确身份、ZIP 一致性及基本文件头。限 128 MiB 以内的普通非拆分 APK，拒绝额外原生库。它不验证签名、DEX 语义或系统加载。本次没有制作或安装 APK。

## iOS

解压 apple/HIAWSP.xcframework.zip，在 Xcode 中把 HIAWSP.xcframework 加入目标的链接库并选择 Do Not Embed。静态库只提供 arm64，最低 iOS 16。设备和模拟器切片不能混用。模块名 HIAWSP，公开 C 符号保留原名，避免再链接同名实现。

将 apple/HIAWSPClient.swift 加入应用或测试目标后可调用 checkHIAWSP()。完整样例检查器为 apple/HIAWSPTests.c，将其和 apple/WSPCases.inc 保持在同一目录，仅将 .c 文件加入编译。在 Swift 项目的桥接头声明 int hia_wsp_self_test(void); 即可从单元测试调用。

~~~swift
import HIAWSP
import XCTest

final class HIAWSPTests: XCTestCase {
    func testHIAWSP() {
        XCTAssertEqual(weighted(7, 6, 9, 2), 49)
        XCTAssertTrue(checkHIAWSP())
        XCTAssertEqual(hia_wsp_self_test(), 0)
    }
}
~~~

## 结果如何解释

两端检查器使用相同的 **892 行**。其中 884 行逐字保留三项原始 WSP 工作负载的参数、顺序和预期值（质量门 320、时钟 255、FOSD 309），另有 weighted 和 merge_bits 各 4 个边界例子。Java 检查器成功返回 892，否则抛错。C 检查器成功返回 0，否则返回从 1 开始的第一处失败行号。Swift 的五条烟雾检查独立于这 892 行。

本包核对了已有双求解器证明对应的原始正文。Android 使用直接 ELF 对象、五个 JNI 适配器及 LLD，完成字节码、链接和寄存器静态复核。两次 Apple 工具链验收均完成 iPhoneOS 与模拟器 SDK 的 C 和 Swift 编译、链接及正文比对，回执相同。**本次没有在手机或模拟器执行这些断言**。仍须在目标应用中完成最终打包、系统装载、设备或模拟器测试、签名与性能测量。
