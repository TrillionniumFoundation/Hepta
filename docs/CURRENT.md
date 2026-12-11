# HIA 当前实现与验收状态（44DE）

本次状态更新记录时间：2026-12-11T07:15:27Z。终态更新须绑定新的真实观察。

完整结论、推理和来源见 [本轮架构审计](HIA_ARCHITECTURE_AUDIT_20261210_44DE.md) 与 [证据索引](evidence/hia-audit-20261210-44de/README.md)。[上一轮审计](HIA_ARCHITECTURE_AUDIT_20261210.md)保持历史语义；旧失败没有删除或改成当前成功。

**HIA 有独立的类型化 Core、直接机器码后端和真实有界自举。v96 已有递归、多结果、借用、workspace 和原生服务组件，并完成实际原生构建及六十阶段 native cold。完整默认发行、安装后全原生 Worker、统一跨平台产品尚未验收；绝对安全、全面超过 Rust/C++、全部 LAN 设备通用也未建立。**

## 精确来源

| 范围 | 来源 | 当前范围 |
| --- | --- | --- |
| Hepta #1245 主线路线修复 | fb52a84da2fab2687c1d08077c4a95dc72610e77 | v92p、926 sources + 合同自身、matching-source cold 与原 caller |
| v96 producer 合同 | fb103650cfcb1a131266e952bd45a3c9b9e51729 | 实际 admitted producer，1877 sources + 合同自身 |
| Hepta #1246 原生交付输入 | 087faccc398b22099931d97a962811ef41e7bc04 | 十三项输入和真实 60-phase native cold |
| Hepta #1247 当前来源集成 | 6727d9d655e8465c165568669fd1ea4976cdf773 | 当前/历史 reader、workflow 和来源闭包；公开源码 29+6 通过 |
| Hepta #1249 stage20 consumer | a8c77836931c0c40820513c074677f539fbeff44 | 完整 proof 后继来源关系；候选 8+3 source controls 通过 |
| Runtime #443 | 5d8057df9d1afd66d30c8d3cee835c138d2f511f | 固定 Hepta fb52 的真实 hosted 集成 |
| 三设备有限后端 | a4bc3058714120355fa18611cf9f041c92edc416 | 相同 470-byte Core 的 Linux/macOS/Android 执行 |

[#1245](https://github.com/TrillionniumFoundation/Hepta/pull/1245) 已在全部 12 个 check-runs 成功后合并为 **b9c63fce45f2b85f7770c0c517dc485aee9fbab1**，合并 tree 与被测 fb52/预合并源码一致。原生候选 [#1246](https://github.com/TrillionniumFoundation/Hepta/pull/1246)、[#1247](https://github.com/TrillionniumFoundation/Hepta/pull/1247)、[#1249](https://github.com/TrillionniumFoundation/Hepta/pull/1249) 和 [Runtime #443](https://github.com/TrillionniumFoundation/hepta-runtime/pull/443) 分别按自身来源验收。

## 已实现与已运行

- direct x86-64/ELF 路线不经 C/Rust/LLVM 生成指令；shared 输出仍依赖明确的 linker。build_optimized_native 与 build_guarded_native 仍有 LLVM/Clang 路线。
- v96 inventory 覆盖 54 个 Core opcode 名称；有界递归、0–6 个受支持内部结果、returned loans/resources 与 workspace/native service 组件已实现。名字覆盖不等于所有类型/形态/组合均被证明。
- v96 编译器占用 127/128 functions、1516/1536 blocks、8169/8192 instructions，余量为 1/20/23；容量演进需要保留完整自举与资源控制。
- 原生 producer 四阶段 277.299 s 通过；原九阶段派生约 427.382 s 通过，实际发布 9+4=13 项输入。
- 087fac native cold 为 14/14 outer、60/60 phases、479890/479890 retained nodes，19 families 的 original/modified 都成功；B1=B2=B3、M1≠M2=M3≠B3。原内层 180+3 s 没变。
- 主线路线 fb52 cold 为 11 outer、5049 nested、38 phases；不同主机上的 151.550 s 与 79.535 s 不作为代码加速证据。
- 十一工具 MCP 已具备发现、读取、context、候选、验证、生成、评估、采纳/回滚入口；新 Agent 可按版本化示例和 schema 使用。

## 最新运行状态

| 项目 | 真实结果 |
| --- | --- |
| fb52 source CI | 554/554，通过；另有 7/9/46 分组，不能累加为独立总数 |
| fb52 PR native job 149754395859 | SUCCESS；执行预合并 8d6e7d6，tree 与 fb52 相同 |
| fb52 push native job 149754366664 | SUCCESS；完整日志保留，#1245 已实际合并 |
| Runtime 5d8057 + Hepta fb52 | push/PR 两次集成均 SUCCESS：23 source、11 cold、10 language assertions/1242 checks、10 integration checks |
| Runtime Rust jobs 149763837364 / 149763837868 | 两项均 SUCCESS；各自 2727 passed/46 skipped、2682 passed/34 skipped 及 release 后续步骤；#443 已合并为 cf704302 |
| 32475b source/package controls | current contract、38 source、77 package、39 bridge、162 source-predecessor 通过；该整轮原有失败保留 |
| 6727d9d 公开源码重新验证 | 原 29/29、现有 6/6 通过；终态 clean，原 240/900 s 不变 |
| stage20 proof successor | 已公开 a8c77836，候选 8+3 controls 通过；真实最终构造仍待 |
| 32475b 完整默认发行 | FAIL，884.230 s，非 timeout；外层 exit 1，native-owner 构造失败 |
| 三设备同一 Core | Linux/macOS/Android 各 256/256；有限函数，不是共同安装或全语言资格 |

完整默认发行当前定位到三组需要迁移的来源关系：stage20 background_rank 的旧 16,146,940-byte proof/compiler 输入与 stage18 实际 16,474,620-byte 产物；stage24 Generation Root 内 proof/constructor 两个运行时 catalog；stage27 NDU constructor、normalizer/proof/context 与完整 contract。独立只读检查覆盖 30 个注册 release DAG、NDU contract 的 89 个源码对象，不能替代真实构造。stage24 的旧 catalog 可以照旧构造成功，但仍嵌入旧加载身份。修复正在进行，须保留旧 pin 并通过原完整门禁。58 个退休路径导致旧 map 不闭合的问题已经由实际 producer 和合法合同冻结处理，不再重复列为尚未推进的当前问题。

stage20 的普通来源入口已接入新完整后继关系。其新图仍会被未更新的中央 native 合同拒绝，须等其余 successor 和主线修复移植合流后，由实际 producer 再生成合同。新源码控制不替代原完整 default/安装/Worker 验收。

## 证明、性能与平台边界

历史 421c2ca 的 114 项 Lean kernel checks、143 项 verifier 与 24 项 Agent gate 保留原来源，不转移为 v96 全语言证明。实际 final-byte refinement/loaded binding 有明确 profile；整个 checker、ISA、OS、FFI、并发与硬件的无条件安全没有建立。

独立复核九个发布文件（八项加 manifest）：4081 cells、85701 samples 的 ns/call 与 median/max 一致；16 个几何均值的高精度复算至多相差 1 ULP。V8 单独的 556 配对显示部分 kernel 优势和明确损失，不构成普遍超过 Rust/C++ 或 NDU 净收益。

三设备运行共享 SHA84cf5013dceb8e562e9fa6518cd57fb6bf02805f8631e74975019c94e0c1cba9 的 470-byte Core。它证明有限组件多目标执行；未授予人类可读前端全链重放、全语言、自举、共同安装、独立手机 LAN MCP 或所有 LAN 设备资格。

## 下一步关闭标准

1. 完成 stage20 proof、stage24 两个 catalog/Root、stage27 NDU 的当前来源与实际产物关系，原始失败留存，再通过同一公开源码的 default release、安装、独立 rebuild 和 interface gates。
2. 在该精确产物上验证完整原生 Worker 十一工具、持久化、租约、预算、unknown、重启、采纳/回滚与退休。
3. 在同一最终原生合流源码上取得完整 source/native/default/installed 的真实终态，再处理对应合并；Hepta #1245、Runtime #443 已完成。
4. 继续共同多目标 ABI/对象/安装验收、proof 扩面和同预算的强性能/NDU 对照。

本索引不授予生产激活，不把 hosted 路线成功转移为 v96 全原生产品资格，也不声称所有 blocker 已关闭。
