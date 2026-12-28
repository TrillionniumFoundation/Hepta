# 用 HIA 直接生成 AArch64 可执行文件

从 [byte_map 源码](../../byte_graphs/check-only.hepta) 到 Linux AArch64 ELF 的四段管线已经能在 Linux x86-64 上单次调用。它读取 `hia-asm.v2 hepta.hia.program.v9 byte_map`，做语法和 Core 检查，变换到带类型的 12 字节记录，最后由 [emit.hepta](emit.hepta) 发射指令、分支位移和完整文件头。该路径不需要改写成 v8，也没有调用宿主汇编器或链接器。构建编译器仍依赖 [standalone 引导种子](../../standalone/README.md)、宿主调度和受信的检查程序。

| 问题 | 实测 | 复核 |
| --- | --- | --- |
| 能否从源程序直接拿到 ELF | 76 份源码，19,456 个程序与输入组合，全部匹配手写答案、VM 与指令模拟。普通写和短写均按约定退出。 | [前端与四段组合](FRONT.md) |
| 单独发射器是否与组合结果一致 | 同一批 62 份独立镜像逐字节一致，拒绝 231 个不同的非法记录流。 | [重建](rebuild.py) 和 [结果](rebuild.json) |
| 有没有核对真正的指令 | 62 个 ELF 的 2,996 个函数体机器字，1,037 项实例义务，28 个共享栈引理。 | [验证范围](PROOF.md) 和 [报告](a64proof.json) |
| 这些镜像能否在手机运行 | 同一台 API 36 ARM64 手机正序、逆序各运行一次。124 次正常退出，31,744 字节全部与参考输出一致。 | [设备记录](device.json) |
| 两个平台结果是否一致 | 同一批 62 份源程序另经 HIA x86-64 编译器生成 62 个 ELF。两个输入顺序共 124 次原生运行，另拒绝 124 次长度不符输入。 | [同源复核](paired.json) |

四段组合的额外 14 个用例只计入第一行。多次复跑和顺序变化不增加独立输入数。手机复核在临时目录执行测试程序，未装 APK，未对外提供服务。上述结果不授予通用执行、发布或部署权限。

## 编码约定

- [源语言和记录](FRONT.md)限于纯 u8 和布尔值的有界前向函数图。最多 4 函数，每函数最多 6 块、24 个操作、3 个调用点。局部槽从 1 编号，目标记录从 0 编号。每行固定 12 字节，未用位置为零。记录最多 144 行。记录流本身不携带 Core 身份，不能据此跳过准入。
- [参考实现](reference.py)单独从已验证的 Core 构造记录，计算指令布局并编码。原生发射器核对记录、类型、引用、预算和边参数。参数先加载再写回。每次函数活动使用 128 字节栈，最深四层。固定入口依次计算 0 至 255，写出 256 个字节。Linux 写入短于预期时退出 1。
- 原有 28 个图的 [v8 对照路径](../README.md) 共 21,052 字节，新 v9 直接发射路径共 11,700 字节，约少 44.4%。入口与布局计入大小，未测这两种文件的执行速度。全部 62 个新镜像共 27,856 字节。

## 两种入口与同一语义

AArch64 入口固定枚举全部输入。两轮改变的是文件顺序。x86-64 入口从标准输入取 256 字节，在两轮中改变输入字节的次序。将第二轮输出反序后逐例核对两个平台的结果。此处比较的是 transform 的返回值，二者没有统一进程 ABI。

[paired.py](paired.py) 在原生调用前独立解码 x86-64 函数体并用 Unicorn 复核。首轮的单页模拟栈在最大图上不足。新检查由后向前遍历机器码中的前向调用图，按本函数帧大小加上保存的 RBP、返回地址和最深子调用的上限计算。模拟器按页映射，访存仍检查精确字节界限。最大图调用 40 次、深度 4、实测峰值和计算上限均为 4,992 字节。原 28 个样例保留一页默认值，旧 [x86-64 证明记录](../../byte_machine/proof.json) 可原样复现。

## 复跑

在 Hepta 根目录使用 Linux x86-64、Python 3.12、Unicorn 2.1.4 和 z3-solver 4.15.4.0。将 SEED 设为已验收的 standalone.elf 绝对路径。命令会在本机运行引导工具和固定的测试程序。设备复跑单独选择。

```sh
set -eu
d=experiments/hia_worker_public_f0/byte_arm64/direct
work=$(mktemp -d)
for name in reference front a64proof paired; do
  python3 -I -B "$d/test_$name.py"
done
python3 -I -B "$d/rebuild.py" --seed "$SEED" --output "$work/images" > "$work/rebuild.json"
python3 -I -B "$d/prove_a64.py" --images "$work/images" > "$work/a64proof.json"
python3 -I -B "$d/front.py" --approve-compiler-selftest "$PWD" "$SEED" > "$work/front.json"
python3 -I -B "$d/paired.py" --approve-native-test --seed "$SEED" > "$work/paired.json"
for name in rebuild a64proof front paired; do
  cmp "$d/$name.json" "$work/$name.json"
done
python3 -I -B "$d/check_device.py"
```

[check_device.py](check_device.py) 默认离线检查文件身份和两轮摘要的一致性。摘要无法独立证明测量设备的身份。显式选择下列命令时，只接受固定清单和一台已授权的 API 36 ARM64 开发设备。检查所有远端镜像三次，退出时仅清理本次临时文件。无需 root。

```sh
python3 -I -B "$d/check_device.py" --execute-on-device "$work/images" > "$work/device.json"
cmp "$d/device.json" "$work/device.json"
```
