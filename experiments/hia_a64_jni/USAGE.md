# HIA-Android-Combine.aar

本地 Android 开发样例。仅包含 `arm64-v8a`，最低 API 26。复制到项目的 `app/libs/`，在 `app/build.gradle.kts` 中添加依赖。

```kotlin
dependencies {
    implementation(files("libs/HIA-Android-Combine.aar"))
}
```

在 Java 或 Kotlin 中调用同一静态方法。每个参数取低 8 位，结果也取低 8 位，返回范围 0 到 255。

```java
int result = org.hepta.hia.HiaCombine.combine(250, 10); // 4
```

归档为受限示例，未经应用签名、安装、真机加载或性能验收。请使用可信开发环境。完整文件的 SHA-256 为 `0c92d2a5d50f0748893a8b5808d7774f680059bec2b9fd4508876e4881e5d1c8`。

如果使用附带源码的复核包，可在解包目录执行 `python3 -IB audit_aar.py`，仅核对归档、Java 类、JNI 库和函数指令。无需加载库或连接设备。项目依赖只添加 AAR。无需重复编译其中已包含的 `HiaCombine.java`。
