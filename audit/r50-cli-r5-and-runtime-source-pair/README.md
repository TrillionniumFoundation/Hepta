# R50：Core R5、Runtime 同源生成及完整原始证据

Core `43f93b15` 已实际发布，Runtime `bcb9aa7b` 已作为下一次生成 seed 发布。本归档快照中 Runtime 实际生成 child 尚未产出；整套产品资格仍未全部通过。结果逐一绑定原提交、原作业和原 attempt。

## 实际版本关系

| 角色 | 实际提交 | 实际 Git tree | 状态 |
| --- | --- | --- | --- |
| Core R5 生成 seed | `84ef0b9de72b6d1833132f5c50cd4e5b3b3fbc56` | `c3d6a82810a972dcf6d3094415e5160978ce0038` | 首次 Cloud143 成功；seed 原 CI 失败另保留 |
| Core R5 实际生成源码 | `43f93b153cf2342e11b0e041eac1078a9b9d2107` | `54ff8596c8e6d1920bb710c76d644c3f48133bd4` | 已发布，接受自己的普通 CI |
| Runtime 五个 workflow 路由父提交 | `f45f143ea017cc436d45888057a849bf53693c0d` | `9606016c8bb464dc64289a3a656adc4261de0f32` | 实际 seed 的唯一 parent |
| Runtime 新生成 seed | `bcb9aa7b5aacc21d4a14269ec0b72527fb33fa09` | `44bf58cebda544067057f2fdb5006edbc71f3eca` | 固定 Core `43f93b15`，首次生成正在运行 |
| 上一实际源码组合 | Core `bc2d5b98` + Runtime `aa7c519d` | 见 [实际发布记录](ACTUAL_PUBLICATION_STATE.json) | 多项独立成功，也有取消和未结束项目 |

[Core 实际源码](https://github.com/TrillionniumFoundation/Hepta/commit/43f93b153cf2342e11b0e041eac1078a9b9d2107) · [Runtime 实际 seed](https://github.com/TrillionniumFoundation/hepta-runtime/commit/bcb9aa7b5aacc21d4a14269ec0b72527fb33fa09)

## 源码与生成

Core R5 延续安装 CLI 的显式 selection 绑定修复，并修正两个测试 fixture 的初始化遗漏。已安装入口在原 effect 边界检查记录的 build selection；四个 hosted-only owner 继续按原规则拒绝。溢出、所有权、借用、资源释放、effects、backend 和执行策略没有新增隐含语义。

[首次 Cloud143 run 53260553766](https://github.com/TrillionniumFoundation/Hepta/actions/runs/53260553766) 的 143 条原命令全部返回 0，144 个相关 source 测试和 28 个 CLI source 测试通过。69 项 CLI 自然发现中另有 41 项 native 测试，此生成阶段仅发现，实际执行由子提交普通 CI 负责。

独立重建全部 7,505 文件的 Git tree。seed 到实际 child 只改变 registry JSON/Markdown、selfhost support JSON 和 current release inventory 四个派生文件。95 份完整原件共 63,997,872 字节；原 ZIP 有 99 成员、89,599,962 展开字节。两个原 owner 的 180 秒与 1,800 秒预算、各 3 秒清理、整体 2,040 秒均保留；实际整体 277.85772738 秒。原请求、结果、退出、ECHILD 与完整源文件边界全部对齐。

Runtime 路由父提交只改五份 workflow 的分支路由和生成条件，共 14 个精确替换位置、9 个 job 条件。runner、安全策略、步骤、矩阵和预算保留原内容。seed 随后只改两个生成配方文件的 10 处版本绑定：BASE/SEED_PARENT 为实际路由父提交，Core 为实际 `43f93b15`，OLD_CORE 为 `bc2d5b98`。三个 180 秒 owner、各 3 秒清理、整体 570 秒保持原值。完整源码树、正反向替换检查与实际发布 ref 回读位于 `core_r5/`、`runtime_next/`。

## 原 CI 状态

`ci_snapshot/final/` 保存归档时完整 API 响应，较早快照也保留。

- Core `43f93b15`：compiler/object service 成功 13/13；六组 formal 全部成功，终态见 `ci_snapshot/CORE43_FORMAL_TERMINAL_JOBS.json`；六组原证明包的完整核验继续进行。source 和 native 仍运行。
- Core `bc2d5b98`：source、compiler/object service、六组 formal 成功，native 原作业仍运行。
- Runtime `aa7c519d`：common、两个 explicit profile、三个 audited profile及汇总、四个 current-module 组合、ARM producer、upstream router 成功。Mac Rust 两作业与 Mac 868 调用作业在领取 runner 前取消，Mac Rust 汇总失败。
- aa7 的三个 Linux Rust validation 为 cancelled。三个原页面均明确同一分支存在更高优先级的等待请求，原 `ci.yml` 的 `cancel-in-progress: true` 生效；它们没有完整通过。
- Runtime `bcb9aa7b`：首次生成仍在 Runtime checkout 阶段，三个 Rust 作业仍运行；seed 按条件跳过的产品作业只记 skipped。
- 历史 Core `f835354b` 的原 Core run 完整成功，含 native 146/146。1,779,427,005 字节 native artifact 的首次下载仍 UNKNOWN，未宣称原包已保存，未重发下载。

Mac 容量诊断保留真实正控：同一 Core workflow 在 `bc2d` 完成 Mac 9/9；aa7 三个 Mac 取消均为 runner 0、0 步，原注释明确分配/ARM64 容量问题。这没有构成 aa7 的真机执行资格，也没有改变 runner 或预算。

## 完整原件核验

### bc2d 六组 formal

六个原 ZIP 共 106,722,719 字节、6,072 成员、567,509,015 展开字节。公共 capsule 保存 21 份完整 proof report、10 份 CI 原文、全部索引、读者及实际读者修正记录，共 73 个完整文件；根审查独立核完压缩流、ZIP 和每个成员 CRC/SHA/Git hash。

counted loop、linear/branch/nested callee、loan、memory event、heap 等模型的成功和预期失败负例均保留。原模型/有限关系没有扩推为整个后端、任意最终字节或任意输入的通用证明。

### aa7 common

原 ZIP 168,647,999 字节、10,095 成员、675,299,700 展开字节，已经一次 Library 保存和完整身份校验。2,923 个导出 source 文件逐个匹配实际 7,503 文件 Core tree。11 个 cold 检查、5,157 个内层检查、1,330 个语言检查及 10 个原断言、15 个 native/MCP 检查均与原报告对应。

117 次逻辑调用和 6 个会话逐序匹配原 stdio/loopback SSH、owner 请求和终态、同 owner replay、错误 pin 拒绝、租约回滚；27 个 typed readback 原件对齐。另核两个 language 内层 ZIP 的 13,210 成员，以及 340 个正例、572 个事务拒绝、412 个明确 trap 的实际输出。

公共 capsule 含五份完整原报告、owner/request/双流、调用 journal、typed 原件、source rows、完整索引和读者，101 文件、61,248,403 原字节。根审查独立核验这 101 个成员的 CRC/SHA/Git/mode 及完整压缩链。

原边界保持：typed workspace 仅编译；Worker JSON/journal 仍有 Python 宿主职责；`whole_worker_native=false`；cold 的历史后代完整性字段为 false；process_list 本身不是权威终态，终态来自原 process_status。跨设备安装/恢复和净优化收益仍需各自资格。

### aa7 ARM 与 audited 五包

两 ARM 与三 audited 原 ZIP 均完成一次 Library 保存及全部 CRC/SHA/Git/mode 核验。七段公开 capsule 保存 19 份完整索引、读者和报告，根审查独立解码核对。

两个 ARM 原包对齐 354 份 capture/lane/owner 原件、2×172 终态、22 个对象、2×868 算例、实际 Core tree 和原 180+3 秒 owner/ECHILD。此处是原件关系核验；Mac 868 实际消费者仍取消。三 audited 原包的正文关系核验在此快照中继续进行，成功 CI 与包字节校验分别记录。

## 后续闭合项

1. 核验 Runtime `bcb9` 首次生成的实际 child 与全部生成原件，再发布该 child。
2. 新实际 Core/Runtime 组合自己的 source、cold、自举、formal、CLI/API、MCP、安装/恢复及消费者资格全部完成。
3. Mac ARM64 实际消费者、Android 与物理设备安装/恢复完成各自真实闭环。
4. sealed Worker 既有资格缺口、H4021 未知原操作、Mac 物理探针缺失原始尾部仍未闭合。
5. v8/v9 模型及循环/跨函数/heap 与目标后端/最终字节的通用关系、强基线和 NDU 完整净收益继续按各自范围推进。

本目录是 R49 之后的增量归档，旧记录逐字保留。私有 Library 身份和传输授权不入公开 Git。读者修正不改写产品成功/失败；运行中结果不补终态；没有“全部闭合”或连续运行时长声明。
