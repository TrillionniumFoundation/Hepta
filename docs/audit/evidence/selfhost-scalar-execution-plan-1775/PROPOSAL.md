# B04：selfhost scalar shared 的 Agent 执行与采用闭环（只读方案）

## 结论与来源

可以在现有代码上补成一个有限、显式选择的闭环：**primitive Core v8、单个纯 u8 参数/结果、单基本块、现有 wrapping/bitwise 指令、Linux x86-64 SysV、零外部导入**。这项工作不需要重写编译器、不需要放宽证明范围，也不应直接删除两处 profile guard。

本次只读复核基于 Hepta 提交 1775befa43cdb540e5083e4201cb906ad9ad28e8；该树现已作为 main 提交 3a418e4cd05aab4fd255be9631b013bb2244eb31 合入，树均为 bbbeb7a46971a24c865aeb847f33d11d6dce9456。runtime 复核基于 b927111f0c2086d5c7a2ac2ff8b10b9d35732b1f，树 74b69169476bc46bcfff00640363e1a89c72c734。未修改这两个源码树，未新增执行测试。

B09 的独立实际执行已经说明这一窄 profile 的某个已证明产物可以被严格绑定后执行；它没有验证 Agent evaluation receipt、预算归属、slot CAS 或 journal。这里要补的是这些接口之间的完整绑定。

## 当前实现实际缺少什么

| 位置 | 已存在的行为 | B04 的具体差距 |
|---|---|---|
| Hepta hepta/hia_agent_service.py:1509–1511、1722–1724 | shared v1 在 evaluate/adopt 入口明确拒绝 | 这是发布能力边界，不能先删 guard 再依靠后面的旧执行路线 |
| hepta/hia_agent_service.py:1215–1317 | _build_inputs/_check_selfhost_shared_build 绑定 Core、原始 object、最终 ELF、producer、原始5份查询和构建期限 | 是构建/证明回执检查，不观察本次子进程中的实际映像；回执明确声明 serialized_receipt_authorizes_execution=false |
| hepta/hia_agent_runner.py:53–91、204–234、277–346 | runner 请求只带最终 image、signatures、cases；sealed memfd + symbol/inode/RX 映射检查；普通 u8 用 ctypes.c_uint8 | 没有 selfhost object/Core/layout/proof subject；没有整段 live RX 字节与证明对象的对应检查；窄 ctypes 返回值会丢失高56位 |
| hepta/hia_safe_core_loaded.py:61–140 | 已有完整 sealed file、实际 entry offset、连续 RX ranges 和实际内存字节的检查 | 能直接复用，当前 Agent runner 未调用；该函数自己也不授予执行权限 |
| hepta/hia_agent_service.py:1173–1188、1200–1210 | native metadata 保存 object ref、Core/signatures/producer，另有独立 build receipt | baseline 和后续 lease 只有 artifact，不能仅凭 candidate 的一张 build receipt 推导两者的执行资格；需要可重取的完整、不可变 execution subject |
| hepta/hia_agent_service.py:1868–1901 | invoke_lease 最终仍调用通用 run_native_batch | 即使 evaluate/adopt 接通，未来实际调用仍会绕回缺少 selfhost whole-image 绑定的旧路线 |
| runtime src/mcp/hia_provider.rs:554–556 | runtime 也拒绝 shared v1 的 evaluate/adopt 成功结果 | 只改 Hepta 会在 worker 已执行甚至提交 slot 后，被外层拒绝结果，不能形成一致闭环 |

源码参考：
- [服务与回执](https://github.com/TrillionniumFoundation/Hepta/blob/1775befa43cdb540e5083e4201cb906ad9ad28e8/hepta/hia_agent_service.py)
- [现有 runner](https://github.com/TrillionniumFoundation/Hepta/blob/1775befa43cdb540e5083e4201cb906ad9ad28e8/hepta/hia_agent_runner.py)
- [实际 loaded-byte binder](https://github.com/TrillionniumFoundation/Hepta/blob/1775befa43cdb540e5083e4201cb906ad9ad28e8/hepta/hia_safe_core_loaded.py)
- [runtime provider](https://github.com/TrillionniumFoundation/hepta-runtime/blob/b927111f0c2086d5c7a2ac2ff8b10b9d35732b1f/src/mcp/hia_provider.rs)

## 最小、兼容的能力选择

建议增加一个**独立的 operator execution selector**，例如 selfhost-scalar-shared-execution-v1。这是待实现的名称，不是当前已有能力。

保留现有 selfhost_delivery_profile=selfhost-scalar-shared-v1 的构建/证明含义；execution selector 缺省仍拒绝 evaluate/adopt。只有 compiler manifest+SHA、现有 shared delivery 和新 execution selector 同时有效，才发布 evaluate_supported/adopt_supported=true。MCP 调用者不能通过 tool arguments 提供执行路径、任意 layout 或这个 selector。

Hepta SelfhostProducer 增加可选 execution_profile，description/backend_identity 绑定它；worker 增加固定 --selfhost-execution-profile 参数。runtime HiaWorkerProfile 增加 Option<String>，沿已有 skip_serializing_if=None 约定，值只接受该单一已资格 profile；进入完整 profile hash、request hash、固定 argv 和精确 backend pin。**mutation durable owner 仍按 tool+request_key 构造**，不能把新 profile 放进 owner key，给同一个请求制造第二个执行机会。现有 delivery v1 和默认 object 路线保持原拒绝、原选择和原权限。

这比复用一个宽泛的“allow execution”布尔值更可审查，也避免扩大纯 u8 以外的 ABI 承诺。

## 完整执行链及改动面

### 1. server 捕获不可变执行对象

在 service 内增加一个统一的 execution-input admission helper，供 evaluate 和 invoke_lease 调用。它从 server 已保留的 artifact/metadata 中捕获：
- canonical Core bytes 与 identity；
- exact object、final ELF bytes 与 hash；
- export、严格的 pure-u8 ABI、SELFHOST_SCALAR_LAYOUT；
- 当前 producer 与 execution profile；
- 原构建/证明查询引用及其来源身份。

baseline 与 candidate 都走这条入口。不能只验证 candidate，也不能把 baseline 的 Core 或 signatures 当作最终字节证明。

为避免循环引用，native artifact metadata 可以在发布前保留已有 linked_receipt、linked_validation_queries 和 execution-profile 绑定；这些值在 _compile_selfhost_shared 返回时已存在。随后产生的 build receipt 仍引用 native artifact。不要把后来才产生的 build receipt 反写到不可变 artifact，也不要扫描 store 猜测 baseline 对应哪份回执。若改用新增 baseline_build_receipt 入参，则需新的明确 wire contract；它不是本方案的最小兼容路径。

### 2. 受限 child 中验证、加载、调用

保留 run_native_batch 原有 direct/reference 路径，新增一个明确的 selfhost execution 请求变体，最好由新的 hepta/hia_selfhost_scalar_execution.py 封装逻辑。这个私有请求由 service 构造，不能从 MCP 用户字段直接选函数、路径或 checker。

在同一个受预算约束的 child 内依次：
1. 验证捕获数据、来源身份和纯 u8 profile；
2. 对 exact Core/object/final 执行现有独立 supplied-byte checker，要求5个义务的既定结果、期限内完成；原始查询/结果作为本次执行证据保留；
3. seal 最终 bytes，保留 fd 和 dlopen 引用；
4. 用 bind_loaded_safe_core_artifact(..., artifact_layout=SELFHOST_SCALAR_LAYOUT) 验证完整 actual RX bytes，并与本次验证的 image_binding 一致；
5. 用 uint64 的参数/返回观察完整 RAX；语义仍只接受冻结的 u8 workload，任何非零高位不能靠 ctypes.c_uint8 截断后算正确；
6. 执行冻结 workload，结束前再次核对完整映像，按原 owner 规则确认终止并关闭资源。

现有 tools/qualify_hia_selfhost_scalar_shared.py:192–228 已有上述实际映像与全 RAX 观察的参考顺序；它是资格工具，不应被 RPC 直接当作生产 runner 调用。抽取/复用小的受控实现，保留独立资格参考，避免测试调用同一实现就自证成功。

首版选择 child 内新验证最容易把证明与实际执行绑在同一个 owner 内；费用计入本次预算。以后如果引入缓存，必须是明确受控的、绑定 exact immutable subject 与 checker 的能力缓存，不能把持久 JSON 回执直接变成执行授权。

### 3. 预算、报告和 adoption

_hia_evaluate 现有 total context deadline、VM oracle、原 max_native_wall_ms、累计 used_native_ns、错误尝试成本保留。新 child 的证明、准备、加载和清理都消费同一次剩余 wall budget；不能在证明之后重新起一个完整 native 预算。timeout/unknown/incomplete 都不能变成 eligible evaluation。

evaluation/measurement 的保留记录需明确 execution profile、两侧 exact subject、loader observation、查询引用、实际 completed cases 和终止结果。_hia_adopt 在原事务之前验证这些记录以及 required_claims，保留 frozen objective 对 improved/unchanged 的接受条件。原 require_net_benefit 在成本不完整时继续拒绝；不能因为机器码执行成功就宣称宏观优化净收益已证明。

invoke_lease 必须回到同一个 execution admission + child 路线，不能复用旧通用 loader，也不能把评估子进程中的地址持久化。原 generation/epoch CAS、baseline 当前映像比对、旧 lease 保留、rollback 和 release 语义继续沿现有 store。未来 consumer 调用目前采用每次 max_native_wall_ms 上限；需在新 profile 明确包括验证/加载成本，不能含糊地把它说成搜索期累计预算已经覆盖了所有未来调用。

### 4. 保留现有 budget/slot/journal owner

这些模块已有足够的通用 owner 接口，首版不应为新 profile 重写它们：
- hepta/hia_execution_budget.py:28–65，及 hepta/hia_execution_budget_native.py:362–398：claim、剩余预算、terminal observation、失败 fencing；
- hepta/hia_slot_ledger_native.py:322–443：接受 evaluation、CAS、generation/epoch、lease 的事务；
- hepta/hia_agent_service.py:449–458 与 hepta/hia_agent_journal_native.py:386–433：slot effect 和 terminal response 在同一事务提交。

新执行结果维持 owner 接口所需的 wall_ns、termination_confirmed、状态，走原接口；对 selected native budget/journal/slot 的组合必须重新取得实际资格。不能为了接通 shared profile 清空已选 native backend 环境、换用 hosted owner 或绕过原拒绝。

## 建议的文件边界

| 必改/新增 | 目的 |
|---|---|
| hepta/hia_compiler_producer.py、hepta/hia_agent_worker.py | 独立 execution selector、成对选择、固定 argv 与 backend identity |
| hepta/hia_agent_service.py | discovery/context/不可变 execution subject、两侧 evaluate、adopt 接受条件、invoke_lease 同路由 |
| hepta/hia_agent_runner.py | 新私有请求变体、原 disposable process/deadline owner 中的调用 |
| 新 hepta/hia_selfhost_scalar_execution.py | 窄 profile 的 fresh validation、sealed/live bytes 和 full-RAX 观察 |
| tests/test_hia_agent_selfhost_shared.py、新的 execution 专项测试 | 保留旧 v1 refusal；覆盖新 profile 的实际闭环与拒绝控制 |
| docs/HIA_AGENT_SELFHOST_SHARED_V1.md、docs/HIA_SELFHOST_CORE_SUPPORT.json | 能力边界与正常 source-contract 生成 |
| runtime src/mcp/hia_provider.rs、src/mcp/hia_provider_tests.rs | Option selector、profile/request/argv/pin 绑定、仅新 profile 允许成功结果 |
| [hepta-runtime 的 tests 目录](https://github.com/TrillionniumFoundation/hepta-runtime/tree/b927111f0c2086d5c7a2ac2ff8b10b9d35732b1f/tests) 中的 `hia_native_helper_mcp_integration.py` | 真实 MCP 新 profile 全链以及原 object/shared-v1 对照 |

可直接复用且先不改：hia_safe_core.py、hia_safe_core_selfhost_elf.py、hia_safe_core_loaded.py 的现有窄证明/绑定；预算和 slot/journal 状态机。若新增文件或协议回执被纳入 authority，正常重生 source contract、安装包资源与 pins。若公开 catalog/schema/工具说明确需变化，由 tools/generate_hia_agent_native_contract.py 正常生成，runtime 的 src/mcp/hia_tool_catalog.json、deploy/contracts/hepta-hia-agent-native-v1.json 同步；涉及 server.rs 描述则按既有 REA ledger 生成流程处理。不要手改已发布资格或把旧 pin 平移到新源码。

## 闭合 B04 的最少实证

1. 在精确新 Hepta/runtime 配对源码上，真实 MCP discovery→context→candidate→emit→fresh verify→evaluate→adopt；同时默认 object 与旧 shared-v1 仍按原语义拒绝执行。
2. 新 runner 实际执行全部256个 u8 语义输入；资格控制另观察脏高位 RDI 和完整 RAX，实际 RX bytes 前后与证明同一对象。baseline 与 candidate 都有独立 subject。
3. 实际 consumer acquire_slot→invoke_lease→release_slot；adopt 后新调用用新 generation，旧 in-flight lease 仍用旧映像；rollback 不倒退 epoch。
4. 现有 owner 模型下覆盖残余预算、超时/取消、未知终止、重复 request key、changed-profile retry、CAS stale、事务中断和恢复。原失败成本/owner fencing 不丢失。
5. wrong Core/object/final/export/layout/checker/source/query/cold/profile 绑定在加载前拒绝；失败回执不能授权 adopt；旧 execution profile 缺省不能获得新能力。
6. 完整、精确树 CI 与需要的 fresh cold/source authority，且实际 runtime result gate 接受同一新 execution profile。有限资格不能扩写成语言绝对安全、任意平台或全产品自举。

## 风险结论

这不是已有 native codegen 或纯 u8 证明模型的已证错误；它是一个尚未实现、且当前两层明确拒绝的执行集成边界。主要语义风险是：**证明对象与实际加载/调用对象不同、预算和回执被跨 profile 重用、adoption 与后续 lease 走不同执行路径**。上述方案将三者放到同一条明确可审计的路线，同时保留原 CAS/journal/预算治理。应从已合入 main 的树另开候选，不把它塞入仍在修 names/期限的关键词模块资格。
