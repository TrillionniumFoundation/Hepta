# weighted 的四参数 JNI 适配器与 Android AAR

固定 [six-targets](../six-targets/README.md) 的同一份 `weighted.hepta`、Core 及
两个原始对象。复用 Hepta 的 `experiments/hia_android_affine/aar.py` 中的 ELF
写入器和归档函数。Java 公开的方法为
`org.hepta.weighted.NativeWeighted.weighted(long x, long gain, long bias, long charge)`，
返回 Java long。输入和输出保留 HIA u64 的全部位，运算为
`(x × gain + bias − charge) mod 2^64`。

## 本地复核

先按 [五目标包说明](../six-targets/README.md) 生成相邻的 `weighted-five.zip`。

从本目录运行。将 `MOBILE` 设为干净的
[Hepta 3f622aba](https://github.com/TrillionniumFoundation/Hepta/tree/3f622aba742181d329ff87e59e1868bad097c658)
检出目录，`HIA_LLD` 设为本地 LLD 20.1.8 通用驱动 `lld` 或 `rust-lld` 的绝对路径。
本次使用 Linux x86-64、Python 3.12、GNU ld 2.44、glibc 2.41 开发链接文件、
OpenJDK 21.0.13.1 编译模块、pyelftools 0.32 和 Unicorn 2.1.4。
全输入模型另需 z3-solver 4.15.4.0、cvc5 1.3.1。
脚本核对完整产物摘要，工具链版本变化可能导致拒绝。

```sh
out=$(mktemp -d)
python3 -I -B weighted_jni.py "$MOBILE" --output "$out/hia-weighted.aar" --run > "$out/observed.json"
cmp "$out/observed.json" observed.json
python3 -I -B test_weighted_jni.py "$out/hia-weighted.aar" -v
python3 -I -B prove_jni.py "$MOBILE" "$out/hia-weighted.aar" > "$out/proof.json"
cmp "$out/proof.json" proof.json
```

输出路径必须是新文件。`--run` 使本地 JVM 通过 JNI 实际调用固定的 Linux 版本。
省略此项仍会构建和模拟，JSON 的 `jvm` 字段为空。
AAR 的 SHA-256 为 `9d0e4dfdc05ee3205fbed3ae032d6c46e843d04721e70d8324f677374ca42da0`。

## 验收结果

- javac 生成的头文件确认 JNI 签名为 `(JJJJ)J`。AAR 含 Java 8 类、清单、
  混淆保留规则及一个 `jni/arm64-v8a/libhia_weighted_jni.so`。
  Linux 库与 HostCheck 只用于桌面对照。
- Android AAPCS64 入口的 X0、X1 是 JNIEnv 指针与 jclass。36 字节适配器
  保存 FP、LR，按顺序将 X2–X5 移到 X0–X3，调用原 HIA 函数，恢复现场并返回。
  12 字节对齐填充不执行。实际路径为 9 条桥接指令与原有 41 条 HIA 指令。
  链接后 164 字节 HIA 函数体保持不变。
- Android ELF 使用 16 KiB 对齐，无动态依赖。分别按 4 KiB 和 16 KiB 页模拟
  从 JNI 入口开始的调用。检查执行轨迹、96 字节栈范围、寄存器保持与返回。
  两次模拟与 Linux JVM 各检查 4,139 组有序输入，其中 4,128 组不同。
  三条路径的完整输入与返回摘要均与此前 Linux 原生控制一致。
- 输入 (7, 6, 9, 2) 正确返回 49。漏掉两个隐式参数并将末两寄存器清零时
  返回 18。交换 bias 与 charge 时返回 35。七项静态控制还检查改动过的
  寄存器、截断、调用位置、函数体、权限、导出、归档与主机库。
- 对全部四个 64 位输入，Z3 和 cvc5 对同一受限模型中的分歧或错误查询
  均返回 `unsat`，对漏掉两个隐式参数的反例返回 `sat`。模型使用固定指令、
  私有且 16 字节对齐的 592 字节可用栈、正确的返回地址和稳定的代码映射。
  它不解引用 JNI 句柄，也不覆盖 ART、系统加载器、链接器通用正确性或硬件。

这是一份仅含 arm64 原生库的 Android 开发 AAR。没有构建、签名或安装 APK，
没有验证 NDK、Bionic、Android 设备、局域网或性能。此前 affine 的 APK 检查器
固定了另外的文件名和摘要，不能用来验收本库。
