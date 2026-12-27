# Apple Silicon 本地调用与计时包

交付的 arm-leaf-mac.zip 为可直接运行的 Python ZIP。只需这一份文件，体积 39,396 字节。SHA-256 为 aab3a7daa82a93f711dcd489eee82a62cf452b1c85b2f8103073e44ae4d27b1a。建议先核对摘要，再从受保护的临时目录运行。

~~~sh
shasum -a 256 arm-leaf-mac.zip
/usr/bin/python3 -I -B arm-leaf-mac.zip --check
/usr/bin/python3 -I -B arm-leaf-mac.zip --run > native.json
/usr/bin/python3 -I -B arm-leaf-mac.zip --verify < native.json
/usr/bin/python3 -I -B arm-leaf-mac.zip --ios-link > ios.json
~~~

每条命令各输出一条 JSON。正常退出需返回码 0 且 ok 为 true。先检查退出码及 ok，再解释结果。可将 ZIP 通过绝对路径传给解释器，所有构建、链接和执行文件均位于自动清理的私有临时目录中。结果仅写到标准输出。路径、用户、机器名及设备标识不进入结果。脚本使用 Python 3.9 兼容语法及标准库，不需要联网。

- --check 在非 Apple 主机也可运行，核验 18 份固定对象、程序身份、原始向量和两个输入流。该操作不调用编译器或执行内核。
- --run 需要原生 macOS arm64 和可用的 Xcode clang，固定目标 macOS 13。它只编译包内调用方和 C++ 对照，直接使用归档中的 HIA 对象。系统链接器可能自动为临时可执行文件附加本地 ad hoc 签名。没有证书申请、安装或系统服务操作。
- --verify 接收本 ZIP 的一份 native.json 并复核顺序、完整性、每个计时块的调用数与输出和、两个布局与复算摘要。该操作只读，不再运行原生程序。哈希能核查内部一致性，不能替代远端硬件或签名证明。
- --ios-link 使用 Xcode 的 iphoneos 和 iphonesimulator SDK 交叉链接 4 份临时动态库，指定 arm64、iOS 16 及相应平台。核对每份五个符号、链接后正文与 C 调用探针的直接 BL 分支目标。此项不安装、不启动模拟器、不生成开发者签名、不执行任何 iOS 文件。它只证明最终动态库中的链接边和字节关系。

## 固定输入和完整性

对象来自相邻的 v5-arm-leaf，绑定 Hepta 0785eef9cebb818efdf88cfb31617acaeb839466。归档包含原文、计划、调用方、对照、向量、三个 Apple 目标的对象，以及 manifest.json 中的 Core、机器正文、两次求解查询和各项文件哈希。ZIP 的入口锁定该清单的 SHA-256。没有用户指定对象、函数、命令或代码路径的输入选项。原先的符号证明在 v5-arm-leaf 中重放，此包核对其产物身份。

两种时钟方案在 Mach-O 中共用 _wsp_clock_select。每个镜像只链接其中一个方案，分别与另外四个函数组成一组。每组又链接两次，第一种布局为 HIA 在前、C++ 在后，第二种将十个叶入口顺序完全反转。链接后检查预计顺序、入口对齐、RX 正文、无 W+X 映射、每一原始机器字节以及 4 种 ABI 驱动的实际间接调用指令。调用前后各读取十个函数的活跃代码并与对象字节比较。

原始 WSP 质量、时钟和本地 FOSD 规则分别使用 320、255、309 组真实向量，每个规则另有 8,192 组普通输入和 8,192 组边界输入。两个固定种子下的 WSP 二进制输入流均与先前不同架构的比较实验使用相同摘要。weighted 和 merge_bits 各含 4,102 组固定种子与边界输入。合计每种方法每进程 58,240 行。Python 在运行前重算每个期望值，调用方先检查双方每一个预验结果并将全部预验输出返回给 Python 做第二次逐字节复核。

## 计量口径

- reference.cpp 以 Apple clang++、C++17、-O3、-fno-lto 单独编译五个函数。所有测试内核采用相同的 C 标量接口和 16 字节入口对齐。调用者通过相同的 3、4、5、6 参数间接调用点访问双方。数据从标准输入传入。时间段包含调用和结果存储，不含输入生成、预验、摘要和逐行比较。
- 两套时钟计划、两个链接布局和两组种子组成八个独立进程，预定交错顺序。每进程 11 项负载、12 轮，先各预热一个完整块。每轮轮换任务顺序和方法先后，一块约 52 万次调用。每个计时块之后逐次比较所有返回值，有任意不一致即失败。完整一次 --run 包含 2,112 个计时块、1,105,946,880 次计时调用，不丢弃较慢数据。
- execution.results 为 14 行配对结果。时钟按计划和输入分布独立统计，每格 48 对。其余函数按输入分布合并两个时钟镜像，每格 96 对。hia_ns、cpp_ns 为每次调用的墙钟纳秒中位数，ratio 是对应块 HIA 时间除以 C++ 时间后取中位数。小于 1 表示该条件下 HIA 较快。layout_ratios 与 first_method_ratios 分别按两种布局和两种先后顺序分组。cpu_ratio 使用线程 CPU 时长。
- execution.raw_b64_zlib 保留所有原始块。按 Base64 和 zlib 顺序解码后，每 32 字节用 Python struct 格式 <4BI3Q 读取，依序为轮次、任务、名次、方法、调用数、墙钟纳秒、线程 CPU 纳秒、输出和。方法 0 为 HIA，1 为 C++。每进程 264 个块，进程顺序见 execution.order。总长 67,584 字节，execution.raw_sha256 覆盖整个解压结果。
- 未强制锁核、固定频率、温度或系统竞争负载。时钟方案跨进程，不可用单个最小值判胜。相同机器字节也可能因布局不同而出现时间差。这里只比较给定纯标量外部调用，未测 LTO、应用内联、网络或设备部署。

## 本地非目标演练

本目录的 dry.json、static.json 只记录 Linux 本地检查。test_driver.py 用 GCC/G++ 编译两个独立版本的同一 C++ 参考实现，运行完整调用、交错调度、逐次对照和原始量解析，并做错行、丢块、错调用数等拒绝检查。该演练没有加载 HIA 对象，其时间不作为性能结果。

test_static.py 使用既有 Hepta A64Code 生成调用探针，通过 LLD 20.1.8 对 3 个 Apple 目标、2 个时钟计划、2 个布局离线链接，共 12 份动态库、60 条实际调用重定位边。没有使用 SDK 或执行任何 Apple 目标。生产 Xcode 工具链的核验以对应主机另行返回的 --run 和 --ios-link 结果为准。

本地重放需要相邻的 v5-arm-leaf、原始 Hepta 代码 H 及 ld64.lld 可执行文件 L。传输到 Mac 时只需 ZIP。

~~~sh
set -o pipefail
sha256sum -c SHA256SUMS
python3 -I -S -B package.py | cmp - arm-leaf-mac.zip
python3 -I -S -B test_driver.py | cmp - dry.json
python3 -I -S -B test_static.py "$H" "$L" | cmp - static.json
~~~
