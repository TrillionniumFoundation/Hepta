# 从 HIA 查询直接产生 Linux AArch64 静态程序

[standalone_arm_loop.hepta](standalone_arm_loop.hepta) 在[冻结的 ARM 发射器](frozen_arm_loop.hepta)上增加 Linux 调用入口和 ELF64 封装。HIA 自行写入程序头、入口指令、调用目标和完整函数体。输出为 65,544 字节 ET_EXEC，不依赖 libc、动态加载器或宿主链接器。当前用 Linux x86-64 上的 HIA 工具生成程序。

## 两个不同的输入

1. 构建时输入[冻结策略的 18 字节请求](LOOP_POLICY.md)。请求只能描述已验证的加减折叠和已约定的 stream 或 chain 归约。可用 [standalone_arm_loop.py](standalone_arm_loop.py) 的 `build(program,frozen_object_program,core,width,plan,mode,work)` 从受检业务 Core 产生请求并核对目标。返回证明记录、伴随对象和完整可执行文件。程序不会运行最终映像。
2. AArch64 运行时从标准输入读取恰好 1,572,864 字节，随后必须到达 EOF。每行是六个小端 u64 槽，共 32,768 行。读取可以分段，保持流打开会等待 EOF。元数、有效位宽和归约规则与[对象版](ARM_LOOP.md)相同。

成功退出时，标准输出是一个小端 u64 结果，u32 先零扩展。短输入、额外字节或读错误走状态 2。若写系统调用正常返回的字节数不等于 8，走状态 3。只有成功且收到完整 8 字节时才可消费结果。程序没有文件路径参数、安装或网络接口。

## 物理映像核对

入口在文件偏移 256，BL 直接调用偏移 512 的函数。输入区及结果槽为单独的读写段，入口与计算函数在只读可执行段，栈不可执行。检查器用独立模板重建预期完整布局并逐字节比对，包括零填充。被测的 ELF 始终来自 HIA。其函数正文必须和经业务 Core 绑定的同一策略 ET_REL 完全相同。V8 的固定映像清单还约束所有 248 个程序和预期结果。检查器不接受其他 ELF。

## 离线复核

使用与[对象版](ARM_LOOP.md)相同的可信工具、Python 3.12、Z3 和编译器 X。在本目录执行下列命令。

```sh
set -eu
umask 077
D="$(mktemp -d)"
node replay_standalone_arm.cjs > "$D/reference.json"
cmp "$D/reference.json" standalone-arm-v8.json
python3 -IB prove_standalone_arm.py > "$D/entry-proof.json"
python3 -IB trial_standalone_arm.py "$X" --qemu /usr/bin/qemu-aarch64 --full-io > "$D/native.json"
```

- V8 在固定入口指令模型下解释分段读取、提前 EOF、额外字节、读错误和短写。它另外模拟分配失败和输出空间不足。不会加载机器码。
- 入口符号检查从固定指令字节提取参数，验证读区间与正数短读后的进度、EOF 探测、调用参数、结果槽、写长度和退出码。它依赖 Linux 系统调用正常返回不超过请求长度的计数或负错误，及内层函数按 AAPCS64 保留 x19。不对阻塞、信号或系统实现作保证。
- 原生试验逐一重建 248 个程序，核验原始与规范源码、独立对象、布局、字节身份、受限循环的步进证明和错误对照。所有检查完成后才交给摘要锁定的 QEMU。添加 `--full-io` 后，每个程序都测正确长度，以及 0、1、1,572,856、1,572,863、1,572,865 和 1,572,912 字节六种异常长度。省略该选项时，每个程序都测正常和空输入，其余错误各抽取 20 种上下文。省略 QEMU 参数和该选项时仅做构建与静态验证。
- 仅适用于指定的 Linux AArch64 用户态环境。未验证 Android 应用、iOS、物理机性能、任意系统调用失败方式或任意业务源码。冻结策略来自 x86 主机测量。

[完整输入输出记录](standalone-arm-native.json) · [入口条件复核](standalone-arm-proof.json)
