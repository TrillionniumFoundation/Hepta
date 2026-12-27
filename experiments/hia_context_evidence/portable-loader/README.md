# weighted 函数在 Linux x86-64 系统加载器中的实测

本实验取出 [six-targets](../six-targets/README.md) 的原始 Linux x86-64 目标文件，
用 GNU ld 离线链接，由 glibc 的动态加载器装载，然后通过 SysV ABI 原生调用
`weighted(x, gain, bias, charge)`。函数的四个参数和返回值均为 u64。

## 复核命令

先按 [五目标包说明](../six-targets/README.md) 在相邻目录生成 `weighted-five.zip`。

在本目录使用可信的 Linux x86-64 主机、Python 标准库、GNU ld 2.44、
glibc 2.41 与开发链接文件。需支持 4 KiB 页、可封存的 memfd、从封存文件
装载已检查代码和 procfs。Python 3.12、3.13、3.14 在同一主机上得到一致结果。
不接受外部二进制输入。默认只链接和核对静态字节，五项控制测试也不加载产物。

```sh
python3 -I -S -B native_linux.py
python3 -I -S -B test_native_linux.py -v
```

以下命令明确要求在本机调用已固定并核验的 HIA 函数。建议在独立测试环境运行。

```sh
out=$(mktemp -d)
env -i PATH=/usr/bin:/bin LANG=C.UTF-8 "$(command -v python3)" -I -S -B native_linux.py --run > "$out/linux.json"
cmp "$out/linux.json" linux.json
```

## 证据范围

1. 核对原始 ZIP、收据、HIA 源码、Core 与 1,056 字节的 ELF 目标文件。
   链接两次并核对完整 13,656 字节的共享库摘要。独立计算目标文件中两处
   PLT32 调用位移，分别指向 `abort@plt` 与 HIA 私有函数。链接后的
   277 字节代码仅允许这两处重定位变化。工具链差异导致摘要不同时停止。
2. 通过 Linux 封存文件禁止写入和伸缩。装载模式为 RTLD_NOW 与 RTLD_LOCAL。
   调用前后逐项核对设备号、inode、相对地址、文件偏移、页权限及整个
   309 字节可执行段，并检查 libc 的 abort 槽已经解析。卸载后确认映射消失。
   运行记录只提供相对地址。
3. 前 43 组输入同时与六目标记录和独立整数计算核对，再对八个边界值的
   四元笛卡尔积进行 4,096 次实测。共 4,139 次正确返回，含 4,128 组不同输入。
   逐行将四个参数及实测返回值打包为五个小端 u64。完整 SHA-256 与
   `windows-linked/mapped.json` 中两个模拟基址的记录一致。
   另两次对照调用不计入上述总数。正常传参返回 49，交换后两项返回 35。

这条证据限定在同一份标量源码和当前 Linux 主机。Windows 的对照结果来自
指令模拟。本实验没有验证 Windows 系统加载器、手机、局域网、真实性认证、
全输入等价性或性能。可信边界包括本地工具链、系统加载器、Python 和内核。
