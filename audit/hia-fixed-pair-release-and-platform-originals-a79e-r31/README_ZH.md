# R31：固定 b931/db57 发布结果、平台原始记录与已发布修复

本次记录固定 Core `b9319740f37d115735655490a5f3a89a5132cd19` 与 Runtime `db57d18fba2ea3b3cee3cc5a97ab5467a6d32d2f`。两条固定产品分支保持原提交；新的诊断代码与安装驱动分别有独立提交和资格结果。

## 同一版本组合的实际结果

| 项目 | 本次已核验结果 | 原始依据 |
| --- | --- | --- |
| Linux 正式发布 | 8 个 job 全部成功；六组 formal、release build、实际 CLI/MCP/原生消费者和最终打包完成 | [release run 53147431744](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/53147431744) |
| 完整发布包 | 13,994 个 regular file 成员逐字节 SHA-256、模式、manifest 对应通过；7,452 个完整 Core 文件重建 tree `a12e52ce85da0ad483b8fc8b68351335323bb7b7` | [包字节审查](release-combined-package-root-review.json) |
| 发布对象关系 | 原始 source/build/formal/cold/language/MCP 与包内二进制对应通过；Runtime 为 `4b2846058b9989d4b4076750d2af2655c4999bc7ce5a2da8e3341fabc25a4d5c` | [原始对应关系审查](release-original-bindings-root-review.json) |
| 冷启动 | 原 180 秒＋3 秒清理预算，158.292992951 秒完成；原始和修改后的各三代均保留 | 同上，完整报告位于原始发布 ZIP |
| MCP 与实际调用 | 37 项检查全部通过、9 个 transport session、127 个 tools；实际 identity 的 256 个输入及两种执行 profile 的 baseline/candidate 各 256 个输入逐项核对；保留 full RAX、RX 字节与原 owner 关系 | 同上 |
| 固定 Runtime Rust CI | ordinary、pending-v1、pending-v2 和四条 storage 资格均成功 | [CI 原始状态快照](github-status-snapshot-r31.json) |
| 产品矩阵 | common、explicit 两组、audited 三组、四条 module/generation 均成功 | [product run 53142682852](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/53142682852) |
| Mac Rust all-features | 原始 2,975/2,975 测试通过，34 项原始 skip；27 个命令退出 0，fmt/check/strict Clippy/release bins/examples 通过，五个源码/工具域前后相同 | [根审查](mac-rust-all-root-review.json)、[完整封包](mac-rust-all-original-seal.json) |
| Mac 真实标量消费者 | 11 个对象、868 次实际 ARM64 调用；独立核对 Core 数学结果、对象文本、x0、栈与保存寄存器 | [独立原值审查](mac-current-pair-independent-root-review.json)、[逐例结果](mac-current-pair-independent-case-readback.json) |
| Android 当前 Core | 六个新进程完成 A/A/B/B/A/A，保留升级、拒绝、状态重开、精确 A 恢复与卸载；13 份完整报告＋100 个 effect 原件逐字节核验 | [Android 根审查](android-current-originals-root-review.json)、[原始索引](android-current-public-original-index.json) |

### 发布包保管

以下为原始 GitHub artifact 的完整 ZIP；原字节已永久保管，未重打包成成功结果。

| 原始归档 | artifact ID | 字节数 | SHA-256 |
| --- | --- | ---: | --- |
| HIA_b931_db57_Linux_Combined_Release_53147431744.zip | 18407944603 | 237471020 | 1717002dbce516f44d9a8f3b2cdc3c03887a294eab3eae0ed64f369e25f709a9 |
| HIA_b931_db57_Linux_Release_Qualification_53147431744.zip | 18407758513 | 93520943 | 45a18fa522728eddf4bf2eaa53c37a9677dbb442730e870ad55def6614bc2ec4 |
| HIA_db57_ARM_Audited_Attempt2_Success_53142682852.zip | 18408907276 | 208077117 | c460540ace5872c85b082b8547284a879a4b78a692d95c92920dac74192434dc |

完整包包含全部 Core 源码和选定 Runtime 运行组件。Runtime 的 12,526 文件源码清单已核对 Git tree；这不表示全部 Runtime 文件都随运行包交付。包内 imports/help 检查、实际 MCP 资格与长驻服务安装是分开的结果。

## 已发布的源代码改进

Runtime 诊断分支为 [3befa882ddebc073920c183618e24e3dcc415e97](https://github.com/TrillionniumFoundation/hepta-runtime/commit/3befa882ddebc073920c183618e24e3dcc415e97)，其源码提交 [97ada68c64f6812cb6a50353b6624c0867e28673](https://github.com/TrillionniumFoundation/hepta-runtime/commit/97ada68c64f6812cb6a50353b6624c0867e28673) 含 17 个代码/测试文件、72 个精确修改片段和官方生成的两份 ledger。阶段观察默认关闭，有界开启后用于区分 Runtime、provider、native owner、SSH 及 ARM exporter 的实际耗时；完整源身份读取、原来的 RPC、最终 inventory 和原时限继续执行。229 条 ledger 的资格状态保持原值。

原 20＋117＋55＋16 控制全部通过。最初 source author 的外层检查曾因两份官方 writer 生成的 0600 文件而失败；完整失败已保留。只读诊断确认文件内容正确，最终按 Git regular non-executable 的 100644 记录，无 chmod、无 author/test 重跑。三十份完整输出和两份原始生成文件可从 [source author capsule](source-author-originals-capsule.json) 恢复。

新头 3befa 的原始 117＋55＋16，即 188 项控制亦实际通过：[完整 CI 日志](phase-188-original-job.log)。该新头的 Rust CI 在本次快照时仍运行；固定 db57 的资格不转移给新头。

当前安装驱动已发布至 [296cf0cea9cb791e48d14d8e7e2f7fac1e2d712c](https://github.com/TrillionniumFoundation/Hepta/commit/296cf0cea9cb791e48d14d8e7e2f7fac1e2d712c)。七个明确输入文件、24 项 metadata 控制、原 180＋3/240 秒时限和 50 个保留 wrapper 函数的对应关系均已检查。实际 commit 的 938 字节原文、564 个完整 tree 对象及 7,249 条载体文件条目可从 [原始 Git 对象 capsule](ai-current-carrier-object-capsule.json) 恢复。此提交为当前操作输入载体，正常 source/import/tool admission 与实际安装恢复继续执行。

代码发布与原资格分开记录在 [source-publications-r31.json](source-publications-r31.json)。

## 尚未闭合的具体路径

| 路径 | 当前状态与下一步 |
| --- | --- |
| ARM retained subject producer | attempt 2 原 180 秒预算下超时。11 fixtures 与三条 lane 完成，最终 inventory 在约 176.914 秒开始，截止前仍有三条 process_status 未返回。该 producer 未发布 subjects，随后 Mac consumer 被跳过。 |
| ARM 延迟修复 | 首个纯字符串映射编码候选的完整 Worker ABBA 均值差仅约 0.65%，不足建立稳定收益，暂未发布为产品。继续实际成本定位；不减少最终 inventory、不提高原时限。 |
| Mac Rust no-default | 已在同一 db57 源码上串行启动独立原任务，原 9000/3600/+3 预算。当前 all-features 结果不替代它。 |
| 安装与恢复 | 正常安装输入和真实 owner/SSH/恢复链继续执行。Linux 包资格、Mac Rust 测试、Android private APK 恢复分别有自己的作用范围。 |
| 全语言与完整硬件证明 | 本轮六组 formal 和有限 Safe Core 原生关系已通过；完整硬件 ISA、checker soundness、全 HIA 语义、并发/信号等原始未证明义务仍逐项保留。 |
| 全 HIA Worker 与全平台产品 | worker JSON/journal 仍为 hosted Python；Android 本次实际执行消费 Core，Runtime 仅作固定源码元数据，尚无 Android Runtime/Worker/MCP 整套资格。 |
| 性能和 NDU 总收益 | 原始外部成本 unknown 不提升为收益；多工作负载同预算强基线和完整净收益资格继续开放。 |

ARM audited 的第二次成功与 retained producer 的第二次失败属于不同工作流路径。其成功归档完整保留 10,825 个成员、91 项 native 检查；435 条记录中的 hia_read 时长合计约 920.366 秒，只表示记录时长之和，不当作互斥的总墙钟分解。见 [ARM 原始审查](arm-audited-attempt2-root-review.json)。

Android 的 5,616 次比较来自已审阅、绑定 build 输入的 JNI 内部比较和四个 Java 生命周期检查点；原始 stdout 留下六条成功 round 记录，并没有逐次打印 5,616 个返回值。根审查明确保留这一观察粒度。

## 本目录的复核方式

三个根审查脚本只读取原件：`review_release_original_bindings.py`、`review_android_current_originals.py`、`review_mac_rust_all_originals.py`。包字节核验脚本与 Mac 原值审查也完整保留。压缩 capsule 按 offset 连续拼接 base64 字节，先验 chunk/完整压缩 SHA-256，再解压并验原始 SHA-256；原始高精度整数继续以完整 UTF-8 保管。

该审计追加使用独立 audit 分支和 skip-ci 提交，不改变固定产品分支、主干或原始失败记录。

