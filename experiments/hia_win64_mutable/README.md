# Win64 双缓冲区 HIA 对象与事务写入

这两个实验命令从同一份 HIA 源产生 Windows x64 的 AMD64 COFF 可重定位对象。它们在 Linux x86-64 上运行。普通版直接写调用方缓冲区，事务版把修改暂存在栈上，函数成功返回才整段复制回去。两者都保留越界时的原生 `ud2`。采用哪个模式由调用者显式选择，不做失败回退。

## 用法

在可信的 Hepta 工作树根目录，`SEED` 指向构建脚本认可的 HIA 种子，`PY` 是带 Z3 4.15.4 的 Python。以下命令在私有新目录中重建和验收。使用已经修正单字母符号的 [portable mutable](../hia_portable_mutable/) 及配套 [rollback](../hia_portable_rollback/)。

```bash
set -euo pipefail
w=$(mktemp -d)
s=experiments/hia_win64_mutable
m=experiments/hia_portable_mutable
bash "$s/build.sh" "$PWD" "$SEED" "$w/build"
"$w/build/hia-win-mutable" < "$m/slice.hepta" > "$w/direct.obj"
"$w/build/hia-win-rollback" < "$m/slice.hepta" > "$w/transaction.obj"
llvm-readobj-21 --unwind --relocations "$w/transaction.obj"
mkdir -p "$w/ref/experiments"
for part in mutable rollback; do
    cp -r "experiments/hia_portable_$part" "$w/ref/experiments/"
    patch -d "$w/ref" --batch --silent --fuzz=0 -p1 <"experiments/hia_flow_short_names/$part.patch"
done
"$PY" -IB "$s/verify.py" "$PWD" "$SEED" "$w/build" experiments/hia_win64_source \
    "$w/ref/experiments/hia_portable_mutable" "$w/ref/experiments/hia_portable_rollback" > "$w/results.json"
cmp "$w/results.json" "$s/results.json"
```

构建阶段只对已固定的 HIA 源码做拼接、替换和补丁应用，使用 HIA 机器码生成器、[打包器补丁](../hia_win64_source/pack.patch) 和 HIA 静态链接器。两个命令各是一份自包含 Linux ELF，标准输入为原文，标准输出为 COFF，不接收参数。每次处理在一个原生进程里完成 HIA 文本前端、Core 接纳检查、指令编码、分支回填和 COFF 写出。不会调用外部汇编器、编译器或 Python。作者工具和独立对照只用于复验，复验脚本只运行已固定样本，要求结果摘要匹配后才进入调用阶段。

| 命令 | Linux ELF 字节 | SHA-256 |
| --- | ---: | --- |
| hia-win-mutable | 950272 | `039e97e72dbb5e5034a57642c3312cdd2b31935a592affa827beb722b1beba44` |
| hia-win-rollback | 954368 | `e3c335172323e3f619ef5b05e29fcdd18a23a5946a3049c65835d89e4c0a9dab` |

## 程序与 ABI

```c
#include <stdint.h>
uint64_t copy_slice(const uint8_t *in, uint64_t n, uint8_t *out, uint64_t m,
                    uint32_t start, uint32_t count);
```

在 Windows x64 下用上面的普通 C 声明。两版同名对象每次选一个链接。参数依次是 `RCX`、`RDX`、`R8`、`R9`，可选两个标量从函数入口栈指针偏移 40 和 48 处读取低 32 位。必须由调用者预留 32 字节 home space。返回 `RAX` 的高 32 位是状态，低 32 位是结果。先验输入，再验输出，再验两个半开区间是否相交。

| 高位状态 | 意义 | 对外写入 |
| ---: | --- | --- |
| 0 | HIA 返回一个无符号 32 位值 | 普通版按程序写，事务版提交整个输出区 |
| 1 | 长度超过 65535 字节 | 无 |
| 2 | 正长度对应空指针 | 无 |
| 3 | 地址加长度有进位 | 无 |
| 4 | 两个非空区间相交 | 无 |

允许相邻区间、空区间和零长度空指针。错误返回低位为零。陷阱没有返回值，普通版此前已完成的写入仍可见，事务版未开始提交。事务是对这里的语言陷阱与描述符错误而言，提交是逐字节复制，不能提供并发隔离、硬件故障或断电原子性。缓冲区须有合法稳定映射，输入可读，输出独占可读写，都须与栈、代码及彼此的实际存储分离。描述符检查不能验证指针来源、映射、别名映射或并发访问。

只接纳已有 portable mutable 子集。HIA v1/v2、Core v8/v9、一个无显式 exports 和 return_loans 的函数，参数为 readbuf、mutbuf 和零到两个 u32，返回 u32，效果集合恰为 read、write、trap。须静态包含输入读取与输出写入。支持 CFG、标量、字节与小端 64 位读写、整段与区间复制和填充。不支持通用调用、分配和任意别名。上限为 16 块、每块 12 个参数、总计 40 条边参数、128 个定义，Core 最多 65528 字节，机器码最多 8192 字节。前端和接纳器的空间限制仍适用。事务版额外指令可能使临界程序超限。代码不保证停机。

普通版保存 RDI、RSI，栈指针总共下移 1176 字节。事务版使用固定上限，下移 66712 字节，包含两次压栈、1152 字节槽区、8 字节原输出指针和 65536 字节影子区。额外空间即使空输出也会预留。按 4 KiB 逐段分配并初始化每段首字节，每段都记录独立的栈展开操作。要求调用方栈空间足够。成功路径增加两次长度为 m 的复制，陷阱前至多一次准备复制。此设计与按长度分配的 SysV 事务版有不同栈成本。

## 可复核证据

1. 用四种种子分别独立构建，两命令各自逐字节一致。固定 11 份 HIA v2 原文，在 v1 展开形式、原生前端和宿主模型之间比较 Core。原生生成的 Win64 对象在两种写法下逐字节相同。每种模式还重建原五目标对象并对照已有的 55 对象与调用记录联合摘要。对照范围包括原始源码、效果、对象和函数体。每种模式拒绝 33 个负例。
2. [reference.py](reference.py) 从已接纳的 Core 给出独立助记符，Clang 21 用 Windows 目标汇编。[objects.py](objects.py) 重建完整 COFF，逐字节比较 .text、.xdata、.pdata、重定位与符号。LLD 每种模式各链接一个无入口、无导入的 DLL，重新定位后核验 11 个导出和对应的展开表。对状态码、写指令、栈槽和展开表等做静态反向测试，变更过的镜像不执行。
3. [verify.py](verify.py) 和 [native.py](native.py) 把已匹配的 COFF 代码字节原样链接到 Linux x86-64 测试器中。每个模式有 Clang 和 GCC 的 `ms_abi` 调用器、一个给栈参数填非零高位并验证非易失寄存器和 home space 的汇编调用器，另有原始 SysV Linux 对照。陷阱路径不会执行返回后寄存器检查。每次调用独立进程，逐字节核对 393216 字节测试映射，包含输入、输出和周边字节。陷阱分支同时要求子进程以 SIGILL 结束。
4. [model.py](model.py) 以 Z3 复核手写的固定帧和参数偏移、状态位、影子区范围与复制循环的局部数学命题，错误模型须有反例。已有 portable 的区间与布局命题另行重放。没有从整个二进制提取机器语义，也没有证明 Windows 异常展开、栈增长、整个工具链或任意程序安全。

| 每个调用器 | 次数 | 检查 |
| --- | ---: | --- |
| 常规返回 | 368 | VM、独立参考模型和全部输出字节 |
| 成功返回高位结果 | 2 | 写入后返回 `0x80000000`、`0xffffffff` 且状态为零 |
| 描述符错误 | 154 | 状态 1、2、3、4 各 44、33、22、55 次，原输出保持 |
| 超出 32 位的长度 | 22 | 11 个入口的两个缓冲区分别传入 `2^32+1`，均返回状态 1 |
| 陷阱且普通版输出未改变 | 86 | 两种模式都保留原值 |
| 陷阱且普通版输出改变 | 16 | 8 个 VM 用例各两种布局，普通版保留先前写入，事务版保留调用前内容 |

合计每个调用器 648 次，两种模式共 5184 次，其中 3888 次使用 Win64 ABI，1296 次为 SysV 对照。[results.json](results.json) 中的 `traps_after_writes` 用三元组记下改变的字节偏移、原值与新值。相同字节的重复写入不会出现在差异里。这是调用后可观察的字节差异，不能推导完整访存轨迹。

实测平台是 Linux x86-64。未在 Windows 上运行 DLL，未验证 Windows 加载器、真实栈增长或系统异常展开。没有在本实验中运行 ARM 或手机对象。工具版本和测试器摘要都固定在复验记录中，其他编译器版本可能因输出差异被拒绝。
