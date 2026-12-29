# HIACombine · Windows x64 与 ARM64 静态库样例

唯一的 C 导出函数 `unsigned char combine(unsigned char a, unsigned char b)` 实现两个字节的回绕加法。输入 `250` 和 `10` 返回 `4`。原始 HIA 文件在 `examples/sum.hepta`。

1. 校对发布的压缩包 SHA-256 后解压。可用 Python 3 运行 `python -IB verify_example.py`，复查两个静态库各自的机器编号、两个符号索引、对象及函数体，并检查示例和头文件。
2. 将 `include` 目录添加到头文件搜索路径。根据应用目标架构选用 `lib/x64/HIACombine.lib` 或 `lib/arm64/HIACombine.lib`。已使用静态库时无需再链接配套的 `combine.obj`。请确保应用中没有其他名为 `combine` 的全局符号。
3. 可参考 `examples/client.c` 或 `examples/client.cpp`，两者实现同一个示范入口。构建时只选一个。编译应用时应沿用应用本身的编译和运行库设置。

```c
#include <HIACombine.h>
unsigned char result(void) {
    return combine(250, 10);
}
```

本样例只针对 Microsoft x64 和 Windows ARM64 的普通 C 调用约定。x86、ARM32、ARM64EC、内核驱动和跨架构混合执行均不在范围内。

已使用 Linux 上的 Clang 和 LLD 19.1.7 对两个目标交叉编译、静态链接 C 和 C++ 客户端，确认最终 PE 中的调用代码一致。保留的 `example.json` 包含各对象和链接探针的摘要。x64 调用片段在 Linux 原生执行，ARM64 调用片段在 Linux QEMU 用户态执行。没有使用 Windows SDK、系统加载器、设备、安装器或签名。样例缺少原生 Windows 应用运行证据。
