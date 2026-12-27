# Apple Silicon 实际调用与 iOS 静态核对

两台已配置的 arm64 macOS 主机各自运行同一份[已审阅的离线包](../v5-arm-run)。Apple clang 21.0.0，macOS 26.6.2。每台主机编译四个程序，两个时钟方案各有两种链接顺序。两台返回的四个文件摘要、C++ 对照、调用前后指令核对记录相同，原始计时记录不同。每台计时 2,112 个块，每项比较按相邻、顺序平衡的 HIA 和 C++ 两个块配对，先求墙钟时间比再取中位数。小于 1 表示 HIA 在本次样本中用时短。这里包含共同的间接调用与结果写入开销。每个工作负载的分布与次序敏感性保存在回执中。

| Rule | Workload | Pairs per host | A | B |
|---|---|---:|---:|---:|
| merge_bits | model | 96 | 0.998734 | 1.001859 |
| weighted | model | 96 | 0.998703 | 0.998771 |
| wsp_clock_select | edge | 48 | 0.999665 | 1.001461 |
| wsp_clock_select | ordinary | 48 | 0.997482 | 1.003380 |
| wsp_clock_select | original | 48 | 0.997308 | 0.997362 |
| wsp_clock_select_ccmp | edge | 48 | 0.998374 | 0.996377 |
| wsp_clock_select_ccmp | ordinary | 48 | 0.998993 | 0.995460 |
| wsp_clock_select_ccmp | original | 48 | 1.000596 | 0.999393 |
| wsp_local_fosd_select | edge | 96 | 1.232803 | 1.230517 |
| wsp_local_fosd_select | ordinary | 96 | 1.226592 | 1.228620 |
| wsp_local_fosd_select | original | 96 | 1.198867 | 1.196625 |
| wsp_quality_gate | edge | 96 | 1.177229 | 1.182563 |
| wsp_quality_gate | ordinary | 96 | 1.178790 | 1.177878 |
| wsp_quality_gate | original | 96 | 1.171282 | 1.171201 |

加权、掩码和时钟的中位数接近，不能凭几个千分点宣布胜出。初版质量门和本地 FOSD 稳定落后。两台主机的软件环境一致，观测不能外推到所有硬件或其他编译器。在主机上不收集设备标识。两个独立调度端点不构成不同微架构的证明。

两个主机另外各使用 Apple SDK 离线链接 iOS 设备和模拟器目标，每个目标两个时钟方案，共四个镜像。每个镜像核对五条直接调用边。两份回执相同，没有安装到设备或启动 iOS 进程。此项不计入原生执行。

在本目录用 Python 3.12 运行以下命令。compare.py 再次解压每份原始计时块、核对次序和输出校验值、重算配对结果，与先前两份回放摘要逐字节比较。完整原生成果需要原生 Apple Silicon、Xcode 及相应 SDK，见上级测试包说明。

~~~sh
python3 -I -S -B compare.py
~~~
