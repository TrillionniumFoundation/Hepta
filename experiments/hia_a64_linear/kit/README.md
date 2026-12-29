# HIA 双向自举复验

Linux 上两个 HIA 种子分别读取两份原始 HIA 汇编器源码，生成四种宿主与目标组合。两个宿主各能仅靠本机种子重建另外三种映像。每条路径都核对完整 ELF，两个本机映像还与原始种子直接逐字节比较。

| 输出文件 | 宿主 | 目标 | 字节数 | SHA-256 前 16 位 |
|---|---|---|---:|---|
| xx | x86-64 | x86-64 | 807765 | a4d8a66057e96606 |
| xa | x86-64 | ARM64 | 620815 | a4d1e2ae4f7492bb |
| ax | ARM64 | x86-64 | 786432 | 1a4320c6ef930e8f |
| aa | ARM64 | ARM64 | 655360 | dc12796728564735 |

## 运行

解压后进入 HIA-Linear-Bootstrap 目录。需要 Linux、POSIX shell、GNU coreutils、cmp 和允许执行文件的临时目录。按宿主选择一条命令。第三项同时重放两端，qemu-aarch64 的路径需指向本机已有的可信程序。

```sh
sh rebuild.sh x86_64
sh rebuild.sh arm64
sh rebuild.sh both /usr/bin/qemu-aarch64
```

第一项仅执行 x86-64 程序并核对 ARM64 产物，第二项仅执行 ARM64 程序并核对 x86-64 产物。第三项还把交叉生成的两个本机汇编器用于同一份 toggle.hepta。程序对每个字节翻转 0x20 位，先核对中间字节，再验证反向转换。临时输出在脚本退出时删除。脚本不访问网络，不安装服务。此次实测覆盖第一项与第三项，ARM64 通过 Linux 用户态 QEMU 执行。

## 源码和边界

此版本在启动自举前加入 HIA 原生的线性资源检查。两个既有缺失释放的测试输入在这两个宿主版本中都被拒绝。受检的所有权模式仅覆盖六份后端使用的分配形状。

- arm64.hia.hepta 对应 Hepta 仓库 experiments/hia_a64_linear/linear.hepta，x86.hia.hepta 是 examples/hia_selfhost_capacity/borrowed 生成的完整编译器。toggle.hepta 来自 experiments/hia_a64_assembler。源码生成过程另有脚本和独立验证。此归档从完整 HIA 源文件开始，不需要 Python、Rust、C++ 或外部链接器。
- 此 ARM64 实验版只用于经过复核的固定输入，工作区是两个一次性的独立可写区，分别为 3 MiB 和 1 MiB。重复申请同一成功站点会陷阱。此处没有任意堆生命周期、任意源程序、整个 Core 检查器或操作系统的自举证明。
- 摘要用于复现。归档和种子均为未签名开发产物。请在可信的隔离开发环境运行，仅使用清单内的固定输入。机器文件一致不能消除两个种子共享同一错误的可能性。没有将这次模拟观测计为手机实测或发行资格。
