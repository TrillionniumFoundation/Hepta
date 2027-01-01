# Core69 与 Runtime7756 的固定组合及原始验证

本目录保留当前候选组合的源码发布记录、原运行结果和独立复核。组合为 Core `69ba20ce81f3145cccdcd785db3cbc18cae9a64c`（树 `33398686d46206fbc5cc370a81c83d6d8c8acfc0`）与 Runtime `775fe613f04bc41fe3371b70491508762ef4993c`（树 `e679f68dceeaafaeb521198e8e3fa5a966297d2f`）。Runtime 子提交的唯一父提交为 `58230646810409baaad107788fabd91f45f61633`。

## 已完成的源码生成修复

此前 ea3fdce1 的第三组 owner 在原 180 秒预算下超时。R39 已保存原日志、104 项控制面原件及原 artifact 的独立重放。此次将四个独立、只读源码控制进程并行执行，保留共同的绝对 deadline、原 180 秒 owner、3 秒清理和 570 秒总预算；所有 future 均等待并逐一检查，任何失败仍使 owner 失败。

修改先经完整前像、正逆字节差量、旧函数及旧测试 AST、真实子进程 deadline/回收与共享路径审查。R2 的原 13 项和候选 21 项控制在严格 CPython 3.14.10 下通过，原件及 typed request 保留。该局部执行使用真实的部分 Git fixture，其结论未被当作完整产品资格。

真正的普通源码生成运行是 Runtime58230646 的 run **53203362373**、job **164755366709**、attempt **1**。原生成任务 15 个实际步骤成功。三组 owner 用时 **27.622645857、30.879275720、137.149214321 秒**；总用时 **209.778361534 / 570 秒**。均返回 0、leader 已回收、观察到 ECHILD、清理完整且无残留。完整历史后代枚举并未被证明，报告保持原 false 字段。

四组原源码控制报告 **20、18、105、117** 项成功，18 项组内的 **16** 项历史拒绝控制也完成。全部 27 个 COMMAND 的实际 argv、返回值、超时标志及完整 stdout/stderr 已逐一复核。

原 artifact **18425774661** 共 **122** 文件，ZIP **8,707,066 字节**，SHA-256 `48c9ab3189ca2eec205de324c415252eab73289b1828e6619091c72aeb9cd8e8`。独立复核读取全部 CRC、SHA、大小和模式，展开 **38,043,050 字节**。全部 7,453 个 Core 文件重建同一 Core 树，全部 12,530 个 Runtime 文件重建精确父树与新树；native9 始终由 Python 按精确整数读取。

## 生成产物已成为普通 Runtime 子提交

原生成器输出 21 个文件。20 个 Git 叶内容变化；hia/native/README.md 被重新写入，但原字节和 Git blob 相同。其他 12,510 个 Git 叶保持相同。全部生成字节与 PUBLICATION、生成后源码记录及实际 Git blobs 一致。

通过原分支 compare-and-swap，将父提交58230646推进到 **775fe613**；ref 和完整 commit 对象均已回读。此操作未修改 main。原生成阶段的 final_tuple=null 保留，因为当时新 Runtime commit 尚未创建；确定后的组合记在 FIXED_SOURCE_PAIR_PUBLICATION.json。

该子提交的自然 push 已进入原产品工作流 run **53205142370**，source-pair-identity 与 upstream-router 成功。common、explicit、audited、current-module 和 ARM producer 进入实际构建；两个 Mac Rust 任务尚排队。Rust CI **53205142323**、native-storage **53205142349** 进入原检查；hygiene **53205142356** 成功。完整观察快照见 CURRENT_RUNTIME_JOB_ORIGINALS.json；进行中步骤不计作通过。

## Core69 原始工作流与 Mac 真机

Core69 原 run **53191469466**：source **78/78** 步成功，compiler_object_service **13/13** 步成功。此次快照 native **104/145** 步成功，第105步仍执行。已完成的形式化、MCP、Linux 平台及其他原日志分别保留；native 结束前不声称整条 Core CI 完成。

Mac 运行 **1a2d326d925-5600-23a7** 使用本次 Core69 普通源码和原平台 driver，重新生成 **11** 个 HOSTED ARM64 对象，实际调用 **868** 次。没有继承旧616/a787对象或结果。原 driver600秒、qualifier180秒、内部命令10/30/20秒、清理3秒、H外层630秒均保持；外层实际 **8.091795291秒**。终态成功、durable完整输出、ECHILD 与清理均核对。

独立后验复核读取完整45文件 ZIP（3,485,050字节，SHA-256 `5ba23206989804ad160bd6cfab506fe0aa28dcb56ccc3833fe7fce474f1c5799`），以及同次 Linux run53191469400 原 fixture artifact18423086268（11,733字节、22文件）。所有 CRC、SHA、模式、native9、源码/Git/Python/产物书挡一致。Mac 的7,453个源码文件与独立重建 Core69 Git 树逐个对应。

逐个绑定 canonical Core、此次新对象、最终 Mach-O 函数字节和运行时 before/after RX 字节，检查868个精确无符号整数结果、SP/x18及9,548个 x19–x29 观察。原 observer 为 **912行**：868 case、22 mapping、22 text；此前“913”包含末尾空项，已更正。

准确范围为 macos-arm64-scalar-object-hosted。它不授予自举后端、Runtime7756 MCP消费者、完整ABI、FP/SIMD、硬件精化、安装或跨重启恢复资格。完整ZIP与fixture ZIP另已存入私人Library；公开目录保留原件内容、完整索引和复核，私人Library回执不公开。

## 旧固定组合 Mac Rust all-features

旧组合 **Core616 / Runtimea787** 的原任务 **1a2d2f731bc-5600-2034** 完成：27个实际命令全部返回0，nextest原日志有 **2,997个唯一PASS**，完成序号严格1..2997，原摘要保留 **34 skipped**；release构建实际成功。nextest含构建命令用时2,192.197秒，测试摘要1,123.405秒，release477.355秒，总计 **2,873.201756416 / 9,000秒**。原单测试线程、0 retries、nextest3,600秒和清理3秒不变。

根复核覆盖9份完整原件、精确调用源、原Git commit、直接查询H终态及自然测试结果。127文件完整归档控制面传输仍进行，完整书挡字节复核尚未计入这份根结果。旧组合通过不授予Core69/Runtime7756同等资格。

## 继续执行的阻断项

1. 当前 Core69 native 原工作流结束，以及 Runtime7756 全部原消费者、Rust/native-storage 和发布检查完成。
2. 新 ARM producer 产物接到本次组合的 Mac/Android 真消费者，保留原调用及实际安装/恢复证据。
3. 当前组合实际服务安装、激活、Worker生命周期及跨重启恢复；旧组合或有限HOSTED测试不替代。
4. 模块接口拒绝在SDK、CLI、两个Agent桥中的同码源位置闭环。隔离候选已修复实际发现的同栈异源诊断归属问题并完成独立静态复核；有限自然回归的完整原件、官方派生和并发来源隔离仍独立处理，未改变冻结Core69。派生域包括原MCP_CURRENT_AUTHOR_SOURCES_V1.json，不能仅更新registry和SUPPORT。
5. 通用跨函数、循环、heap及硬件/并发证明覆盖，以及同预算Rust/C++性能和NDU完整净收益，仍按各自证明义务和真实测量推进。

## 保真与公开范围

原UTF-8、完整日志和二进制载体均按清单SHA/Git blob核对。对native9/u64原件，不进行JavaScript数值解析后重写。两个R2公开carrier仅删除私人Library回执字段，其余原始字节不变；源对象、删除范围字节长度/哈希及公开对象关系见 PUBLIC_ORIGINAL_PROJECTIONS.json。根reader的格式适配修正另列明，均未改变产品代码、请求、原日志、预算或判据。

此目录是该观察时点的可复核记录。后续原任务仍持续执行；未完成的原门槛保持未完成。
