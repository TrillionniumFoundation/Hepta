# 从 Java 字节码检查 weighted 的 arm64 JNI 调用

输入是 [weighted-jni](../weighted-jni/README.md) 构建的原始
`hia-weighted.aar`，SHA-256 为
`9d0e4dfdc05ee3205fbed3ae032d6c46e843d04721e70d8324f677374ca42da0`。
本检查只支持这份归档和固定的 Java 8 类。没有接受任意类或原生代码的入口。

## 复核

先按相邻目录说明生成 AAR，保留变量 `out`，在本目录运行下列命令。
前两条只依赖 Python 标准库。第三条需 Unicorn 2.1.4，实测使用 CPython 3.12。

```sh
aar="$out/hia-weighted.aar"
python3 -I -S -B review.py "$aar"
python3 -I -S -B test_review.py "$aar" -v
python3 -I -B review.py "$aar" --emulate | cmp - observed.json
```

以下命令使用 OpenJDK 21 的 javap 和 GNU readelf 独立列出原始方法及动态符号。
不会运行 Java 类或调用共享库。

```sh
(
  set -eu
  d=$(mktemp -d)
  trap 'rm -rf "$d"' EXIT
  unzip -p "$aar" classes.jar > "$d/check.jar"
  unzip -p "$aar" jni/arm64-v8a/libhia_weighted_jni.so > "$d/check.so"
  java --module jdk.jdeps/com.sun.tools.javap.Main -p -c -s -cp "$d/check.jar" org.hepta.weighted.NativeWeighted
  readelf --wide --dyn-syms --dynamic --program-headers "$d/check.so"
)
```

## 实测结果

- 解码 690 字节的 class 文件、常量池、方法表、Code 和栈映射。类初始化器确实调用
  `java.lang.System.loadLibrary("hia_weighted_jni")`。唯一原生方法为
  `public static native weighted(JJJJ)J`，没有 Java 方法体。AAR 声明 minSdk 23，
  包含对应的类保留规则及单个 arm64-v8a 库。
- 从类名和方法名得到 `Java_org_hepta_weighted_NativeWeighted_weighted`。
  从 ELF 程序头和 PT_DYNAMIC 读取 SONAME、字符串和符号。SysV 与 GNU
  两种查找都得到动态符号 1，入口虚拟偏移 0x4280，文件偏移 640。
  入口的 X0、X1 留给 JNIEnv 和 jclass，四个 jlong 从 X2 至 X5 移入
  X0 至 X3。36 字节适配器调用 164 字节的原始 HIA 正文。
- 从 `smokeTest` 提取四组实际常量，按已解析的 JNI 入口分别在 Unicorn
  运行 50 条指令，按 Java long 解释返回位。结果依次为 49、−1、
  3,298,534,883,335、0。对四个结果分别翻转最低位，按字节码解出的
  分支模型均进入 AssertionError 路径。四个自检保持原有口径，
  不追加到此前的 4,139 行跨平台向量统计。
- 8 组测试使用内存副本进行控制，覆盖保留签名字符串却移除 static、
  改动加载目标、方法引用、常量、跳转、SONAME、动态符号可见性、
  哈希表、页对齐、寄存器宽度、调用偏移、正文和未审核输入。

## 边界

静态检查核对 4 KiB 和 16 KiB 的加载段布局。模拟只映射固定代码和栈，
不实现系统加载器。Java 分支来自已解析的特定字节码，未执行 Android VM。
当前环境缺少 Android SDK、D8/R8、ART 和设备。
没有产生 DEX 或 APK，也没有验证 R8 最终保留效果、Bionic 解析、设备签名、
安装、手机性能或局域网互通。下一项设备验收需要在 Android 工具链下构建
消费该 AAR 的应用，再核对最终 DEX、APK 中库的身份及 16 KiB 对齐，
并从真实 ART 调用 `NativeWeighted.smokeTest()`。
