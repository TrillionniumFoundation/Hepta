# R54：native9 修复首次生成入口与 Runtime 三 Rust 收口

## 源码推进

实际源码修复 3bb407c9c2f12f5ba7fb60af5e763fde2d7c491c 已接到首次生成入口 **52abf18337fa6650d2d9303e1ed0f7a3b9aab21d**，tree **24ef9b042f918571ae814a56b1b8a9fe68b13e7c**。唯一父提交为3bb；7,511文件/303,897,985 B。六份 recipe 叶、36个双向精确跨度、9份入口与完整实际 Git 树均经过 root 和独立同行核对。

原143作者和14条维护命令保留，仅增加完整 optimization 模块自然发现：44方法＝13 source＋31 native（14＋8＋9）。新增命令不执行这些方法；正式完整模块仍由实际 generated child 的原 native CI执行。COMMON、两个owner、180秒prepare、1800秒maintenance、2040秒whole、3秒cleanup和600秒publisher全部不变。

首次 metadata 正反控制为7/7 PASS，0失败/跳过，whole4.512905秒；180/+3/210、ECHILD、源文件和工具完整书挡均闭合。其17原件、8辅助源码及3同源正文保留为 metadata-originals.json。首轮 root 读取器把14条循环产生的命令误当14个静态调用点，已保留错误原输出，随后同时核实原6调用点/新7调用点和publisher的14/15条实际预期命令；没有重跑项目或改动候选。

新分支 codex/hia-optimized-direct-native9-cloud143-generation-a79e-r1 已首次创建并回读，原Cloud143 run **53283274736** / job **165010687417** / attempt1。本检查点所保首次观测是queued，尚无actual generated child。其余五个自然push workflow是seed自己的记录。后继完整Core CI将只绑定真实child，使用 codex/hia-optimized-direct-native9-a79e-r1；Runtime后继仍未填写Core child，未移用旧资格。

## Runtime b5ef / Core43 原组合

原Rust run **53271436369** 的三条实际validation完整SUCCESS：exact-head32/32，pending-v1 22/22，pending-v2 23/23；四条prospective-merge依原条件跳过。三条原all-features/no-default自然PASS数分别为3608/3561、3615/3568、3615/3568，原跳过与feature条件保留。两套严格Clippy、release与对应smoke原结果均已保留。这里不把源crate列表称为支持普通registry发布。

v1/v2两份实际cargo package list完全相同：2,745行、170,191 B，SHA256 fa707f335af84b5b8bf3ca0716b0691cb18bacd495d3a04f37631a2f02fd614e。实际包含 pending_transition_v1 的README.txt、ORACLE.json、PREPARED.json、oracle-input.bin和oracle-output.bin；旧README.md不在列表。完整原日志、自然顺序、两列表及35＋11份原件保留。

common原包的冷启动导出现在补齐独立源码绑定：2,925文件、145,290,708 B，与实际Core **43f93b153cf2342e11b0e041eac1078a9b9d2107** / tree **54ff8596c8e6d1920bb710c76d644c3f48133bd4** 的Git blob、字节数及执行位逐项一致；archive与source_manifest路径集合完全相同。它是实际导出子集，整棵Core树有7,505文件。原11 checks、95.871420691秒/180+3和ECHILD只按其原范围记载。

common-source-binding-carrier.json带完整2,925行及5原报告的精确pin；全部原报告仍在既有Library原ZIP中。含5完整原文的38,784,503 B读者报告另外以gzip保存在Library，原ZIP没有再次保存。本次是读取已存v0原件，没有重跑cold、native、proof或Worker。

## 仍在持续推进

Mac三条原作业零步骤取消，完整跨平台资格仍缺；live server12/client11与格式5/2未对齐；物理Mac缺失原尾、sealed Worker与历史UNKNOWN继续按原边界保留。原194 native只保自身资格。新的Core生成、该child完整Core CI、Runtime同一pair源资格及原发布/安装恢复链尚待后续实际结果。

本目录只记录增量源码发布和完整原件，不是所有blocker闭合声明。审核副本的 [skip ci] 不改变产品分支任何CI或预算。
