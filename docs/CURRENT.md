# HIA：当前源码、实际结果与下一接受条件

**HIA 已有独立的类型化抽象汇编、有限直接机器码后端和真实有限自举。整套 Core、后端、作者工具、服务与全部设备尚未闭环；现有证据不支持无条件绝对安全或普遍快于 Rust／C++。**

[V28 架构结论与九项回答](audit/HIA_ARCHITECTURE_DECISIONS_V28_ZH.md) · [历史完整审计](audit/HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.md) · [当前状态与原件索引](audit/HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.json)

快照冻结于 **2026-12-13T18:08:54Z**；最新原观察 18:08:54，各项保留自己的时间。旧章节和旧失败不改写，当前 JSON 指针为 latest_followup_v28。

## 实际发布与仅作者提交

| 来源 | 已核实 | 仍需接受 |
| --- | --- | --- |
| Hepta [dbeb755](https://github.com/TrillionniumFoundation/Hepta/commit/dbeb7559c148af938892b84fa227f24ac223ccf2) | 唯一父 1c4f；cf0eb／3303 文件／87537945 B；增加 35 B fixture 初始化，13 份实际官方输出不变 | 已通过自己的 Formal152；Source／Native 和安装仍待结果 |
| Runtime [fee4c1b](https://github.com/TrillionniumFoundation/hepta-runtime/commit/fee4c1b6407e6c6f7a865ed27e4b23ac8f728823) | 唯一父 347b；a38a／5365 文件／163313373 B；按原 fmt 输出修正四个 Rust 文件 | Clippy 原诊断与修复、剩余检查、测试和真实安装／MCP 配对 |
| Hepta [6e09099](https://github.com/TrillionniumFoundation/Hepta/commit/6e0909949a1340a1f9a8861ac09895d13614bba5) | 唯一父 dbeb 的未引用作者提交；固定八字节 get／put 展开 hunk 已静态审阅 | 尚无产品 ref／新生成树／实际 tick；不能当作当前已生成产品 |

[产品派生原件](audit/evidence/v28/hepta-published-source.json) · [fixture 发布](audit/evidence/v28/execution-request-fixture-fix.json) · [展开候选与条件性数字](audit/evidence/v28/json-preflight-word-unroll-authoring.json)

## 已接受的原结果及未关闭的失败

**dbeb 自身 Formal 已成功：**原 run49140793029／job151165015469，152 唯一测试全 ok，114 抽象模型和三个 loaded 示例报告分列。Source 已通过 fixture、再生成、Core-only 和 git diff，主套件仍运行。该新结果不证明整个 Core／backend／ABI／TCB 或 A64 执行。[新原观察](audit/evidence/v28/originals/hepta-dbeb-formal-observation.json)。

- **父提交 1c4f Formal 成功：**114 retained abstract models；152 唯一测试＝7＋112＋21＋12，全 ok；三个 loaded 示例报告通过。其中 112 与 loaded 组含有限 Linux x64 native／映像检查；ARM64 两组不执行 A64。5.2 MB artifact 正文未读，不证明整个 Core／后端／ABI，也不自动转签 dbeb。
- **1c4f Source 原失败保留：**前置 fixture 5 方法中 1 成功、4 errored，共 5 error 记录；后面的 Core／Source95 SKIPPED。dbeb 已通过该前置检查，主 Source 套件仍运行。
- **Runtime Source58 只绑定 347b：**58／58、1.078s、原 streams 和终态已核，不转给 fee4c。
- **旧 2M VM 错误仍开放：**后继 4M 诊断只运行两方法，三个实例实际 tick 为 2118626／2405303／1921693。6e 的 1219508／1391493／1073453 只是条件性推算；30 输出、27×2 官方生成计划保持原预算，尚未实际运行。

[Formal 精确验收](audit/evidence/v28/formal-exact1c4f-acceptance.json) · [Source58](audit/evidence/v28/runtime-source58-acceptance.json) · [VM 原诊断](audit/evidence/v28/reference-vm-actual-diagnostic.json)

## 当前原作业观察

| 原运行 | 最近交接状态 |
| --- | --- |
| dbeb Core 49140793024／Formal 49140793029 | 18:08:54，Formal success；Source in_progress（23／26），Native in_progress（13／89） |
| 父 1c4f Native 49137792711／151155469581 | 18:08:54，in_progress，49／89 步 completed；原日志请求 0 |
| fee4c 编译 49139513458／151160918815 | completed／failure；首败即停序列已跨过 fmt 与两组 check，clippy-all 返回 101，最后一项 NOT_RUN；原诊断成员待取 |
| Host ff02 49138842838／151158800305 | 17:59:06 success，13 步成功；38867833 B artifact 未读，新对象独立接受 0，物理产出数未知；新 Mac／Android 执行 0 |

[逐项时间、身份与读取范围](audit/evidence/v28/decisions-observation-index.json)

新生成计划覆盖 **30 输出、27×2 官方命令**。运输草稿固定 30 正文加 1 份完整原 summary，全部先预检；summary 不入产品树，原时间和容量界不变，尚无新 metadata run。

metadata 的 156 定义是 99 Source＋50 Native＋7 SMT，Journal 的 4 Source＋18 Native 另列；定义和入口不是执行通过。保留现有 CI、同次 fresh cold、原限额与原失败，不用父树、诊断或静态估算替代后继资格。下一接受条件是新官方生成和原门结果、Runtime 实际编译／安装配对，以及真实平台对象和设备执行。

REA 仍为 229 OPEN／0 qualified／NOT_REVERIFIED；全目标未闭合。完整架构、MachinePlan 已有能力、NDU 真实模型收益与性能／平台边界见 V28，不由本索引扩大。
