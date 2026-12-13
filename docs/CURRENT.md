# HIA：当前实现、实际结果与下一接受条件

**HIA 已有独立的类型化抽象汇编、有限直接机器码后端和真实有限自举。完整 Core、后端、规范作者源、服务与全部设备支持仍未闭环；当前证据不支持无条件绝对安全或普遍快于 Rust/C++。**

[V27 架构结论与九项回答](audit/HIA_ARCHITECTURE_DECISIONS_V27_ZH.md) · [完整审计](audit/HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.md) · [当前阻断及原件索引](audit/HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.json)

文档冻结：**2026-12-13T16:17:29Z**。JSON 的 current_operational_state_pointer 指向 latest_followup_v27；每条原运行以其单独记录的观察时间为准，较早章节保留历史性质。

## 当前实际源码

| 源码 | 已核实的变更 | 待接受 |
| --- | --- | --- |
| Hepta [13ff096](https://github.com/TrillionniumFoundation/Hepta/commit/13ff09669a6cf825078d9aa36aa6372366b4e984) | 以 f501 为唯一父完成三方整合；3298 文件、86341780 字节；174 路径变化且无删除 | 13 份官方派生原件与真实最终树；同源 Source、Core、cold、Native、SMT |
| Runtime [643cfd3](https://github.com/TrillionniumFoundation/hepta-runtime/commit/643cfd372e2907dddd0879d30fd2d705b9a8e45c) | 以 388d 为唯一父的八路径 Typed 前移；保留 leaf、16 原字段与原生命周期 | 原执行暴露 flags 测试错误和 fmt 失败 |
| Runtime [347b839](https://github.com/TrillionniumFoundation/hepta-runtime/commit/347b839de327c9bef308d97f48dde26a3ebb21ca) | 643c 之上仅修复测试 flags 代理；其余 5364 路径不变；5365 文件、163312474 字节 | Source58 实际结果、Rust 格式修复与后续原检查、真实安装/MCP 配对 |

这些源码尚未合 main。Hepta13ff 缺少 5 个待生成 HIA 文件，旧派生内容也须正式再生；不能标记为已经完整构建。Typed 当前只做编译/Core 准入，目标 ELF 不执行。新增的六文件限制只属于 Typed 三对 manifest/image；原 Hepta、output、private、Python 目录和 /usr/bin roots 仍存在。

[三方组合](audit/evidence/v27/current-main-composition.json) · [Hepta 实际源码](audit/evidence/v27/hepta-current-main-source-publication.json) · [Runtime 单 hunk](audit/evidence/v27/runtime-source58-product-publication.json)

## 已实际观察的结果

| 原运行 | 实际结果 | 解释 |
| --- | --- | --- |
| [Source95 / 49121507063](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49121507063) | 95 执行、93 成功、2 error；两次均在第 2000001 个 tick 拒绝 | 固定旧 4ff0；外层 120＋3 未超时；Core/cold NOT_RUN |
| [Runtime Source55 / 49123754607](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49123754607) | 实际 58 执行、57 成功、1 error | expected55 漏计三个继承方法；原 sys.flags 替身缺属性 |
| [Source55 原件取回 / 49126939345](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49126939345) | success；49 ZIP 成员、2957105 原字节已完整校验 | 保留原失败；不转成修复后版本的通过 |
| [Runtime Rust / 49129194645](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49129194645) | 首项 fmt-check 返回 1；后四项未运行 | 原 191130 B summary／1624913 B ZIP 已保存，格式差异正文待取回 |
| [Host a229 / 49125178636](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49125178636) | 准备仍失败，producer skipped | 20671 B 原 summary 待读取；22 新对象与新设备执行仍为 0 |

[Source95 完整原件](audit/evidence/v27/early65-source95-original-failure.json) · [Source55 完整原件](audit/evidence/v27/runtime-source55-original-failure.json) · [Rust 原失败](audit/evidence/v27/runtime-compile-only-original-failure.json) · [Host 原失败](audit/evidence/v27/host-jsonschema-mode-original-observation.json)

## 已发布且最近观察为排队的独立作业

| 控制器与原运行 | 固定范围 |
| --- | --- |
| [eb89111 / 49131309452](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49131309452) | 当前 13ff 的官方生成与 metadata；13 输出；清单预期 27 selectors／156 definitions（99 Source＋50 Native＋7 Formal），尚不计作执行 |
| [9f0c102 / 49132703141](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49132703141) | 修复后 347b 的完整 58 ID；原 120＋3 与原命令保持 |
| [256a4ac / 49132951325](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49132951325) | 旧 4ff0 两个 VM 方法；最多 3 实例、各固定 4m 步，统一 120＋3；仅诊断 |
| [bbab70d / 49129903528](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49129903528) | 只取回 a229 原失败 ZIP，不重跑 producer |

[metadata 发布](audit/evidence/v27/integrated13-metadata-publication.json) · [Source58 发布](audit/evidence/v27/runtime-source58-controller-publication.json) · [VM 诊断发布](audit/evidence/v27/reference-vm-diagnostic-publication.json) · [Host 取回发布](audit/evidence/v27/host-a229-carrier-publication.json)

## 下一接受条件

先取得上述原结果并修复实际错误，再将官方派生输出与最终源码绑定，完成 Source、完整 Core、一次 fresh cold、Native、SMT、Runtime 原 Rust 检查及真实安装/MCP 场景。旧树、静态复核和 metadata 结果各保留自己的范围。

现有 MachinePlan block-layout v1 和 v2/v3/v4 已支持有限显式布局与寄存器计划；下一步应扩展这些路径的性质保证和真实搜索测量，不能把已有能力写成从零待建。NDU 的真实模型净收益、最终机器字节与批准语义的一致性、一般资源模块闭环、Windows/Android 应用与 GPU/NPU 路径均须独立验收。

REA 账本仍为 229 OPEN／0 qualified／NOT_REVERIFIED。它不是整门语言的完成比例。没有将所有 blocker 标为关闭，也没有把排队任务或源码修改登记为生产资格。
