# 从真实 SSH Worker 到 Android 和 macOS 的相同目标对象

[原始生产验收](../arm64-objects.json)的目标端调用计数保持零。此处另行取回 16 份对象，按目标检查文件长度和 SHA-256。8 份 Android 交付完全相同，8 份 macOS 交付也完全相同。每个平台只需链接 1 个不同对象。共用的 60 字节指令体位于 ELF 偏移 64、Mach-O 偏移 320。源码是工具发现样例的 v8 单入口 u8 恒等函数。这个程序和 [12 个 u32 选择器](../../hia_pair_select8/arm64/android/README.md) 分开计数。

| 目标 | 产物 | 独立执行 |
| --- | --- | --- |
| Android ARM64 API 36，USB | 752 字节对象，由 NDK r28c 链接成 6,392 字节 PIE | 两次原生调用测试，退出 0，运行前后文件摘要相同，已回收临时文件和目录 |
| macOS ARM64 26.6.2 | 411 字节对象，由系统 Clang 链接成 33,560 字节程序 | 两次原生调用测试，退出 0，另一次重建得到相同程序摘要 |

每轮调用 1,024 次。低字节覆盖 0 至 255，高 56 位使用四种填充值。每个 64 位返回寄存器值均等于零扩展的输入低字节，校验和为 `1e5698f9d66e6f25`。调用程序使用 64 位载体传递寄存器值，主张限于此入口和 ABI。没有把连接终端、进程身份或原工作目录加入公开结果。

[独立核对](verify.py)把 [构建和执行记录](receipt.json) 与 16 项生产摘要相连，另用原始两份对象与两个完整链接镜像核验唯一指令体、位置和文件摘要。基于仓库的 ARM64 解释模型，以任意 GPR、16 字节对齐且下方可用 576 字节的初始栈为输入。[Z3](proof.json) 未找到返回值、ABI、栈访问或返回路径的反例。对照命题“完整 64 位输入恒等”有反例。此检查不覆盖整个文件的系统链接、C 调用程序、装载器或平台权限。

```sh
# 受信任的原始脱敏检查，使用 Z3 4.15.4
python3 -I -B verify.py
# 原始文件目录包含 android.o、macos.o、id-android、id-macos
python3 -I -B verify.py --originals "$ORIGINALS"
# 两条命令分别在装有 NDK 的 Linux x86-64 和 macOS ARM64 上执行
python3 -I -B build.py "$ORIGINALS/android.o" "$OUT/id-android" --ndk "$NDK"
python3 -I -B build.py "$ORIGINALS/macos.o" "$OUT/id-macos"
```

构建器没有运行权限。以上重建需要实际对象。独立消费者只运行已核验的固定测试产物。没有对生产 Worker、网络权限或默认发布策略进行改动。
