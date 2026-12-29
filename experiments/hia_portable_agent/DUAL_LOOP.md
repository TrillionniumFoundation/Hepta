# 同一业务 Core 生成两种 Linux 静态程序

受检业务入口固定为 `combine`，按形参顺序各取一次，计算 2 到 6 个 u32 或 u64 的回绕加减。124 份业务 Core 分别配上 stream 和 chain 两种归约方式，得到 248 组查询。两个 HIA 工具各自接收相同的 [18 字节请求](LOOP_POLICY.md)，在进程内选定策略、发射指令、写入入口和 ELF 程序头。每次成功构建产生一个完整的 65,544 字节 ELF64 ET_EXEC。生成和静态链接都由 HIA 完成，不使用宿主汇编器、链接器、libc 或动态加载器。

| 目标 | HIA 生成器源码 | Linux 运行时调用约定 | 函数核对依据 |
|---|---|---|---|
| x86-64 | [standalone_x86_loop.hepta](standalone_x86_loop.hepta) | System V AMD64，RDI、RSI、RDX，返回 RAX | [融合工具](FUSED_LOOP.md)的对应 ET_REL |
| AArch64 | [standalone_arm_loop.hepta](standalone_arm_loop.hepta) | AAPCS64，x0、x1、x2，返回 x0 | [冻结策略](ARM_LOOP.md)的对应 ET_REL |

两个目标共用标准输入输出协议。CPU 寄存器约定和机器码随目标变化。构建主机为 Linux x86-64，策略沿用同一台 x86 主机上的冻结测量。不能由此判断 ARM 上的最优策略或实机性能。

## 接入与数据

[dual_loop.py](dual_loop.py) 提供三种操作。传入的工具、帧和映像均为不可变 bytes，cwd 为本地私有临时目录。

1. `build_tools(compiler,cwd)` 固定编译器身份，复验两个 HIA 生成器的源码、规范表示、Core 和原生映像，并重建两个伴随工具。
2. `build(tools,core,width,plan,mode,cwd)` 用同一个已准入 Core 与显式归约方式派生请求，返回核对记录、x86-64 文件和 AArch64 文件。只运行锁定的构建工具。
3. `bind(core,width,plan,mode,frame,arm_object,x86_image,arm_image)` 对现成的两个文件及其伴随材料做只读复核。逐字节核验各自的完整文件，包括程序头、段权限、入口、函数和填充。两端的业务 Core、位宽、加减计划、归约模式、策略和派生数据包必须一致。单独持有请求或映像不会授予执行权限。

输出程序只接收固定表。标准输入为 32,768 行，每行六个小端 u64 槽，共 1,572,864 字节，随后需关闭输入。每行只用前 n 槽和对应位宽。stream 从 0 开始累计逐行结果，chain 从 0x12345678 开始，每行先把上一结果与第一项异或，再做余下运算。成功时退出状态为 0，标准输出为小端 u64，u32 结果零扩展。读入不足、读错误或多余字节返回 2。单次写操作正常返回的字节数不等于 8 时返回 3。只消费状态 0 且恰好 8 字节的响应。

文件偏移 256 处的入口在单独的读写段中接收表和存放结果。表地址为 0x500000，8 字节结果槽为 0x680000。读完后探测一次 EOF，随后以参数 0、表地址和 32768 调用文件偏移 512 处的函数。入口及函数位于只读可执行段，程序请求不可执行栈。具体 AArch64 条件见[入口说明](STANDALONE_ARM.md)。

## 离线复验

使用 [Linux 编译器 X](LOOP_POLICY.md)、Python 3.12、Z3、Node.js 22 和 `typed_linux.py` 指定的 QEMU AArch64。X 为已验证的编译器绝对路径。在当前目录执行下列命令。

```sh
set -eu
umask 077
D="$(mktemp -d)"
node replay_standalone_arm.cjs > "$D/a64.json"
cmp "$D/a64.json" standalone-arm-v8.json
node replay_standalone_x86.cjs > "$D/x86.json"
cmp "$D/x86.json" standalone-x86-v8.json
python3 -IB prove_dual_loop.py "$X" > "$D/proof.json"
python3 -IB trial_dual_loop.py "$X" --qemu /usr/bin/qemu-aarch64 --full-io > "$D/native.json"
node replay_dual_tables.cjs "$D/native.json" > "$D/answers.json"
cmp "$D/answers.json" dual-answers-v8.json
```

- 两个入口的 V8 重放解释受限 HIA 和受限指令。它们检查分段读取、无效长度、读错误、短写、分配失败、输出空间不足及预填策略。模拟不运行机器码。
- [统一符号检查](prove_dual_loop.py) 从两端最终映像中提取实际函数，按各自指令白名单解码。在每行输入和活跃状态相同的归纳假设下，248 组检查分别求解是否可能出现下一状态或尾部归约差异。分列累计须分别比较所有活跃列。另核对 17 项入口性质，包括正数短读后的进度、读写范围和状态。单侧翻转最后一次加减运算产生 496 个反例对照，另有 3 个 x86 入口错误对照。所有变体只做静态或符号检查。
- [实际调用](trial_dual_loop.py) 在两端全部静态核对和拒绝对照通过后，使用封存文件描述符执行固定 x86-64 程序及 QEMU 中的 AArch64 程序。每组测试一份伪随机表和一份整数边界表。完整模式另测 0、1、1,572,856、1,572,863、1,572,865 和 1,572,912 字节的异常长度。共 496 对有效调用和 1,488 对无效调用，两端合计 3,968 次。省略 `--full-io` 时其余五种异常各抽 20 个上下文。两个选项都省略时不运行输出映像。
- [独立结果复算](replay_dual_tables.cjs) 用 BigInt 逐操作截断，按位宽读取两张表，计算 496 个期望值及有序小端输出摘要。带参数时还核对完整调用记录。无参数时仅重算预期值。
- 符号模型依赖已验证的初始化、控制流、合法的 Linux 映射与进程栈、正常返回的系统调用计数或负错误，以及内层函数保持 R12 或 x19。结论限于这个受检子集和约定的表布局，不涵盖阻塞、信号、操作系统正确性、任意 ELF、任意业务语义、部署或移动设备运行。

## 本次记录

[联合执行](dual-native.json)、[跨目标约束](dual-proof.json)、[独立输出复算](dual-answers-v8.json) 和 [ARM 伴随对象复验](arm-loop-native.json) 都使用同一份策略。原先交替求解两套读取界时，两次试验在 5 秒内返回未知，均未记为通过。这里让两套调用共用 [Core 的同一个读取界函数](core_loop.py)，先按两种位宽和五种元数完成全部十组，再交替做不同架构的算术核对。求解时限、公式和对未知结果的拒绝不变。

```sh
cmp "$D/native.json" dual-native.json
cmp "$D/proof.json" dual-proof.json
```

[只读检查器](INSPECT_PAIR.md)还可用 HIA 独立核对这两份输出。该检查器和随附试验只接收固定源域，不能用于授权执行。
