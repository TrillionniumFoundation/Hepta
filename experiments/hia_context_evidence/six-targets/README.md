# 同一份 HIA 源码对应六个目标

weighted.hepta 计算 (x × gain + bias − charge) mod 2⁶⁴。选用四个 u64 参数、一个结果和三条无副作用运算，使程序落在六个目标的共同子集内。

| 检出版本 | 目标 | 文件格式 | 检查方式 |
| --- | --- | --- | --- |
| 3f622ab | Linux x86-64、Linux AArch64 | ELF | 各自模拟包装入口与函数 |
| 3f622ab | Android arm64 | ELF | 与两个 Apple 目标核对相同的指令段 |
| 3f622ab | macOS 13 arm64、iOS 16 arm64 | Mach-O | 三个目标共享的指令只模拟一次 |
| d3782be | Windows x64 | COFF | 两项 SMT 义务和独立 Microsoft x64 调用模拟 |

两份干净检出的汇编器产生完全相同的规范 Core。五目标工具用第一份检出生成 ZIP。第二份检出接受同一份 Core 并独立生成 COFF。两次构建来自不同分支，未统一到生产工具链。Windows 目标来自有意限制参数数目、类型和操作集合的实验接口。

四份不同指令各用相同 43 组输入，合计 172 次返回与 HIA 虚拟机和独立整数计算一致。对 Windows 额外检查执行轨迹、栈、常规非易失通用寄存器和返回地址。把第三、第四个参数调换位置时，(7, 6, 9, 2) 从 49 变为 35。该对照表明仅有同一 CPU 指令集不能保证入口参数位置正确。这里没有启动目标设备、装载应用、生成签名或通过局域网通信。

## 复验

准备两个独立的干净检出 [3f622ab](https://github.com/TrillionniumFoundation/Hepta/tree/3f622aba742181d329ff87e59e1868bad097c658) 和 [d3782be](https://github.com/TrillionniumFoundation/Hepta/tree/d3782be7dde0e1c78ed29db37a18d029c1b0dac0)。在本目录使用 Python 3.12、z3-solver 4.15.4.0、pyelftools 0.32、Unicorn 2.1.4 执行以下命令。脚本固定源码、对象与字节摘要，重新生成临时的五目标包。Windows 记录保留完整 COFF 十六进制字节。

```sh
python3 -I -B check.py "$MOBILE" "$WIN" > replay.json
cmp replay.json six.json
```

## 为链接和装载实验生成五目标包

在本目录执行以下命令。使用上面的第一份干净检出。输出文件必须尚不存在。只有生成的包与固定摘要一致，后续 Linux 或 Android 实验才会接受它。

```sh
python3 -I -B "$MOBILE/tools/build_hia_portable_scalar.py" weighted.hepta --output "$PWD/weighted-five.zip" --emulate
printf '%s  %s\n' a5423c36b8d09df8de6a25e51a07ee9a677fdb1f85f55b3e505a0358ceccf7d7 weighted-five.zip | sha256sum -c -
```
