# HIA：当前源码、实际结果与下一验收条件

**HIA 已有独立的类型化抽象汇编、有限直接机器码后端和真实有限自举。整套 Core、后端、作者工具、服务、证明链与所有设备仍未全部闭环；当前证据不支持无条件绝对安全或普遍快于 Rust/C++。**

[V30 架构判断、实际修复与下一验收](audit/HIA_ARCHITECTURE_DECISIONS_V30_ZH.md) · [V28 完整架构论证](audit/HIA_ARCHITECTURE_DECISIONS_V28_ZH.md) · [V29 历史快照](audit/HIA_ARCHITECTURE_DECISIONS_V29_ZH.md)

本入口快照：**2026-12-13T21:49:43Z**。原失败、未知状态与旧版本均保留；新的通过只绑定其实际源码和环境，不转签到新提交。

## 已推到远端的当前产品

| 仓库 | 当前审阅版本 | 实际 main 关系 |
| --- | --- | --- |
| Hepta | [e63949f](https://github.com/TrillionniumFoundation/Hepta/commit/e63949fb5030ad5f916a6626dc0ed84a0c02c94c)，tree e11a01f，3303 文件／87596262 B | 相对 f501602：ahead 7／behind 0 |
| hepta-runtime | [16c5425](https://github.com/TrillionniumFoundation/hepta-runtime/commit/16c5425a6af35bd9ea9462f8cf1cc6ca1bfa7f3b)，tree 16e8041，5365 文件／163524086 B | 相对 388d668：ahead 9／behind 0 |

Hepta 已发布完整派生源码，并修复官方 jsonschema 4.26.0 与本地 4.19.2 的两个报告差异。Runtime 已同步 11-tool 目录、接入真实 Typed graph/object/linker 选择和全部 7 项参数，并把两个集成工作流固定到 e639。原 hosted/SSH、冷启动与 worker 守卫保留。

## 新增实际通过结果

| 项目 | 实测结果 | 必须保留的范围 |
| --- | --- | --- |
| Runtime 4bc0 官方 Rust 选择集 | **71 PASS：53 provider + 16 contract + 2 router**，原 run 49158655642 | 三条原 cargo 调用；不是完整 Rust suite 或 MCP |
| Runtime 4bc0 官方离线目录与 Source | **69 PASS：11 catalog + 58 Source**，freezer 完整字节相等，原 run 49162663671 | actual_native_catalog_verified=false；无 native/MCP/安装资格 |
| Hepta 本地生成视图 | 原 Source12 和另 3 个方法全部通过；54 条生成命令两轮一致 | Python 3.14.4/jsonschema 4.19.2；原两个 2M VM 预算未改 |
| Hepta 本地 fresh cold | **11/11 PASS**，B1=B2=B3、M1≠M2=M3，154.343 秒 | 原 180+3；不是整套实现自持有证明 |
| Hepta 同字节视图 Native4 | **4/4 PASS** | 实际 HEAD 8db、内容等同后来 2e3；不是 e639 |
| Hepta clean 2e3 Source | **643/643 PASS**，643 个唯一实际 ID，0 skip/failure/error | 本地完整选择集；不是官方整工作流或 e639 |
| Hepta clean 2e3 Native6 | **3+3 PASS**，实际安装包与 Agent 三角色原生链 | 最终目标 ELF 未执行；Runtime stdio/SSH MCP 未覆盖 |

[主审逐项复核](audit/evidence/v30/root-verification.json)记录原件实际阅读深度。Rust71 的原 summary/三结果/三命令、Source69 的原 summary/三命令/两 stderr/冻结契约、Source643 的完整 stderr/ID/结果，以及 Native6 的 24 份小原件与完整监督结果均已读取核对。未逐件阅读的原件和脱敏投影单独标明。

## 当前原任务与剩余工作

当前 Hepta e639 的 Source/Native run 49165299188、Formal run 49165299110 仍 queued。Runtime16c run 49165432238 已完成编译、原 cold、语言、两组 Native3 和 Typed manifest 绑定，正在真实 stdio MCP／SSH worker 生命周期阶段；尚未取得完整成功终态。

历史 Host048 的 232 份 retained 材料与 22 个对象已完整核验；主审独立解码 22 对象共 16463 B，确认 11 ELF AArch64 与 11 Mach-O ARM64 对象头。其生产主机是 Linux、target_native_calls=0，不构成 Mac 或 Android 目标执行资格。

当前 e639 的完整源码 ZIP 已准备好，33340557 B，全部 3303 文件逐件对应源图；Mac 私有接收目录已创建，运输与后续原 scalar 验收继续推进。先前三次源码运输失败各为 0 native case，保留原结果。

编译器 f36 可变 borrowed helper 的新版本正在实现与独审：新增明确 profile，保持旧 v1 拒绝，补齐写入、cast、checked shift 与真实部分写后 trap 验收。当前草案尚未生成或取得新 native 资格，不代表 f121／一般 CFG／整编译器闭合。

后续依次完成当前同源官方门禁、可变 helper 原生差分、更多真实编译器依赖、实际目标设备执行、Agent/NDU 净收益以及最终字节证明链。需要的替代验收完成后才合并 main 和移除旧实现。完整范围、验收条件和安全/性能判断见 V30。未创建小时续研任务，未声称所有 blocker 或 40 小时执行要求已完成。
