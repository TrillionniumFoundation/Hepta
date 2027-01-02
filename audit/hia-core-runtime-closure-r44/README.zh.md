# Core / Runtime 持续闭合记录 R44

冻结组合为 Core `bd9bf30047abc05bb349a21d9fe914924d36a95f` 与 Runtime `4d19b5f48cf70aa8626cc667460483282a00094b`。本记录不移动该组合，也不把不同提交或不同机器的成功拼接成发布资格。

## 已取得的原始结果

Runtime 原 run `53225549663` 的 common、两个 explicit 组、三个 audited 组及 audited 汇总均成功。current-module 的 generation、module_core、generation_core 成功；generation_core_json 在本次读取时仍执行原 MCP/SSH 场景。云端两个 Mac Rust 任务和 Mac 868 consumer 在零步骤后取消，原 annotations 将其归因于 hosted runner 未接取及 ARM64 容量不足；实机验证另外记录。

已独立读取 common 与 audited complete 两个原始 ZIP。全部 ZIP 成员已有 CRC/SHA 校验；进一步将报告绑定到相同 commit/tree、实际 cold 结果、语言报告、六个完整且已确认终态的 Worker owner，以及三个实际执行消费者。每个 cold 内层有 5157 项检查、语言报告有 1330 项检查；cold 原 180 秒与 3 秒清理预算保持不变。两次实际 cold 时间分别为 128.923194788 和 94.658051272 秒。消费者返回 37、47、65，完整最终字节仍在原 ZIP 中。

原私有发布 run `53225754627` 的 Rust 与六个原 formal jobs 均成功；本次读取时最后资格任务正在打包，尚未声明发布完成。Mac 实机 no-default-features 仍运行，all-features 请求保持未激活。

## 最新 main 整合

Core main `2d5a0a030f1b286fdd69e0d7a71bd88a257b7d34` 与 bd9 的三方整合保留双方单边改动。7490 个文件的实际源码由普通 Git 检出准备。第一次准备因继承 umask 0077 而在 `.gitattributes` 的 0600/0644 检查失败，作者命令执行数为零；保留原失败。第二次仅在准备阶段恢复 umask 022，两个 owner、71 个源文件载荷和所有作者命令保持不变。

第二次完整执行 121 条原作者命令，全部返回零且最终 CURRENT；维护耗时 148.49364730899833 秒、全流程 159.04331095700036 秒。仅三份派生内容变化：schema-check、selfhost support 和 source inventory。维护操作使用显式 1800 秒维护预算；原 cold、formal、native 产品预算均未修改。完整命令报告、生成载荷和全部源码哈希在本目录中。该操作是源码生成，不授予新源码 native、formal 或 release 资格。

`integration/REQUEST_R2.json` 的 stdin 经 base64 与 XZ 解码为原 TRANSPORT_INPUT；其中 SOURCE_INPUT.json 含 71 个完整源文件载荷和逆向前像，可确定性重建整合源码。R1 原失败、R2 原终态和本地冗余检出清理记录分别保留。

## 新修复候选

current-module 修复把哈希、临时目录清理和目录关闭计入原交付 deadline，并在晚失败时只撤回仍属于该调用的输出。原实现 26 个测试产生 10 个失败子例；修复后 26 个测试全通过，原 20 个方法 AST 未变。131 份原件已独立逐字核对，初次作者入口错误与只补剩余四项检查的续接分开保留。

AArch64 机器计划 v2 在 R2 的有限 QEMU 路径上通过 62 个自然测试、39 项独立编码对照、12 个 ABI 场景和 3715 个观察，其中 232 次新增原 Core 调用。R3 将明确目标、五个寄存器和有限支持范围接入 registry、SDK/CLI、MCP 描述与 CI；本记录保存其待验证源码，不将它写成真机或全后端证明。

完整产品、实际部署、跨重启恢复、整套 HIA Worker 和全程序机器语义证明仍需各自原始结果。所有通过与失败保留各自版本、预算和作用范围。
