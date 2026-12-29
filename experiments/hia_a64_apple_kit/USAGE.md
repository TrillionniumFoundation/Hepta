# HIACombine · Apple arm64 开发样例

这份静态库只导出 C 函数 `unsigned char combine(unsigned char a, unsigned char b)`。它实现 `sum.hepta` 的无符号八位回绕加法。例如 `combine(250, 10)` 返回 `4`。请确保应用没有其他同名全局符号。

| 构建目标 | 最低系统 | 库目录 |
| --- | --- | --- |
| Apple Silicon Mac | macOS 13 | macos-arm64 |
| iPhone 或 iPad 真机 | iOS 16 | ios-arm64 |
| Apple Silicon 上的模拟器 | iOS 16 | ios-arm64-simulator |

## 核对文件

开发包内附独立的 Python 3 校验器。核对外部发布的摘要后，可在解压的开发包目录中运行以下命令。

```sh
python3 -IB verify_example.py HIACombine.xcframework.zip
```

`HIACombine.xcframework.zip` 应为 5,906 字节，SHA-256 为 `ed4ae8a81931978af87054140dd4407690b0bd3ee566d7942257b2c8c7da47aa`。校验器同时核对目录清单、头文件、静态库索引、Mach-O 平台版本、符号及全部 12 字节函数体。文件摘要只用于绑定这一份开发样例。

## 接入示例

解压 `HIACombine.xcframework.zip`，把完整的 `HIACombine.xcframework` 加到匹配的应用目标，静态库使用 **Do Not Embed**。编译器需要能找到所选目录内的 `Headers`。避免跨目标手选 `.a` 文件，部分链接器会静默接受真机与模拟器库互换。

C 调用可参考 [client.c](client.c)，Objective-C 模块导入可参考 [client.m](client.m)。两个文件演示同一个调用入口，每次只需选一个。

```c
#include <HIACombine.h>
unsigned char result(void) {
    return combine(250, 10);
}
```

[client.swift](client.swift) 给出预期的 Swift 调用方式，尚未在 Swift 编译器或 Xcode 中验证。

```swift
import HIACombine
let result: UInt8 = combine(250, 10)
```

## 验证边界

确认过的范围是三套 arm64 静态库、C 和 Objective-C 客户端的 Clang 交叉编译与无签名链接。包中没有动态依赖、运行服务或安装器。代码检查和 Linux QEMU 的 ARM64 调用结果只适用于已核对的函数和调用片段。未使用 Apple SDK，没有进行 Xcode 导入、Swift 编译、签名、安装、Apple 内核加载、模拟器或真机执行。Intel、arm64e 和 Mac Catalyst 不在本次范围内。
