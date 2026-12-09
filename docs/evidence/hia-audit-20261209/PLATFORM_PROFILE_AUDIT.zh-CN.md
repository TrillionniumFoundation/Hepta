# HIA 平台声明、目标选择与实际交付 profile：只读复核

## 结论

当前源码不能支撑“一套现有 HIA 源码已经通过同一安装与验证链，兼容局域网内所有电脑和手机”的产品声明。已经存在的能力更窄：公开 main 的 HIA CLI/MCP 以 Linux x86-64 为目标；公开修复分支增加了显式的 Linux AArch64 交叉编译入口和独立 A64 reference emitter，但这些入口的编译宿主、输入域、ABI、输出格式和资格范围并不相同。

本轮未发现所检查的公共 target/profile 入口将未知目标静默转换为 x86 执行的可证实路径。相反，源码中有严格的 target、profile、manifest 与 host 拒绝条件。问题主要是缺少贯通多目标的发现、选择、构造、最终字节验证和安装交付矩阵，不能把这些拒绝条件删掉来扩大“支持”范围。

此任务只读取固定 Git 对象、JSON 和既有日志，并用 AST 提取声明和 guard。未导入或执行被审计仓库模块，未生成或执行新机器码，未接入新设备，未恢复已停止的机器计划实验。原优化实验仍未完成；本报告不授予新的冷启动、性能、安装或跨平台资格。

## 1. 固定公开源码，区分 main 与 continuation

| 角色 | 固定 commit | tree |
| --- | --- | --- |
| Hepta 当前 main | `cab4183f64d60ae2517fcd57e267d195678bca8a` | `9cecbd868b4c1e8de646a0e3ab8ac5c63551c481` |
| Hepta 公开修复头 | `46d9db1595287208c15515e67ac7bb103acf47b8` | `ca1e7dbc184c29e435a33a3614defe8e0f7d4ec0` |
| runtime 当前 main | `4cecfc3a5d3e1ab227b663751a3057ee30cdd10a` | `73e56ba03ae07beddd8191ade74631d2c731c52f` |
| runtime 本轮起始公开修复头 | `53ce7d73e4e849aea6eeb96d7d0591f6213d626f` | `70dee76a39d52469c3248f64c9eddeaefdc8a4d0` |

随后观察到 runtime 公开后继 `413d0984dd5e3cf40909c264a728d69780668d04`，直接父为 `53ce7d73`。已用 GitHub 比较完整读取这次 13 个路径变更，并另外读取其新 compiler descriptor 和完整 `runtime_mcp_sources.json`。其变化新增一个独立的 rebuilt-7d compiler campaign，不修改本报告所引用的 Rust MCP server/provider、target catalog 或 Linux x86-64 public member compiler。不得把本地 `b00c8126` 的 264 项断言结果转授给 `413d0984`。

新 main 不是 continuation 的自动同义词：GitHub compare 确认 Hepta main 与 `7dffa867` 分叉，共同基点是 `56a6b17d`；runtime main 与 `6723b086` 分叉，共同基点是 `69b34953`。直接 Git commit payload 又确认 `46d9 → 7479 → 5f3 → 475 → 7d` 以及 `53ce → 39e → ed462 → a7 → a8 → 29a → 6723`。本地仓库是 shallow，报告没有用其 `merge-base` 返回 1 推断历史关系。compare 返回的 300 个文件不是完整变更列表，不用它做全树完整性声明。

main 的新增变化也已区分：Hepta 是 proof-admission source inventory 合并；runtime 是 JSON contract admission 合并。Mac GUI activation helper 在旧 runtime main 已存在，新合并仅更新其中依赖 pin 和相关文档，不是新加入 Mac HIA 代码后端。

## 2. 同一“平台”一词实际覆盖不同层

| 入口或组件 | 编译/控制宿主 | 可选择输出及 ABI | 实际交付边界 |
| --- | --- | --- | --- |
| Hepta main `hia build` | hosted Python；selfhost compiler 要求 Linux x86-64 | CLI `--target` 只有 `x86_64-unknown-linux-gnu` | 不能把修复分支 A64 选项当成 main 已交付选项 |
| Hepta 修复头 `hia build --backend selfhost` | Linux x86-64、LP64、sealed native executable；精确 manifest+SHA | x86-64 或 AArch64 Linux，canonical scalar ELF object | A64 必须 selfhost 且 kind=object；没有自动 A64 shared/install fallback |
| 修复头 direct A64 reference API | hosted reference emitter | Linux AArch64 LP64，ELF64 relocatable object，AAPCS64 | 明确拒绝 machine plan；拒绝 structured nominal input；不是 A64 实机或完整产品资格 |
| HIA MCP Agent service | 管理员固定的一个可执行、可写 Linux worker host | 当前发布的 target profile 是 Linux x86-64 SysV LP64 | 调用参数不选择任意 executable、host 或 target triple；profile 引用要与安装记录完全相同 |
| Mac GUI activation helper | 已存在的 macOS GUI controller | 固定 Linux worker 的配置更新与 GUI 服务重启协议 | 文档明确为离线测试过的候选；不调用 HIA，不构建或替换 Mac runtime binary，不授予 activation 资格 |
| Darwin retained admission component | 历史固定 Mac 实机上下文 | 六阶段 construction receipt 的有界准入组件 | 原回执只令 `native_admission_qualified=true`；完整 Darwin cold/install/whole delivery 均 false |
| Windows / iOS / 32-bit 设备 | 未在上述 HIA 产品入口登记对应组合 | 公共 target 选项、ABI、wheel 和 supplied-machine verifier 没有匹配 profile | 不是原则上永远不能实现；当前读取的交付链不支持据此宣称“全部设备兼容” |

依据：Hepta main `hepta/cli.py:13–34,74–76`；修复头 `hepta/cli.py:13–45,88–121,213–225`；`hepta/hia_program_selfhost.py:196–282,445–451`；`hepta/hia_program_aarch64_direct.py:1–7,17–18,35–52,639–720`；runtime main `src/mcp/hia_provider.rs:23–45,59–82,307–345`。全部文件身份见伴随 JSON。

## 3. MCP 的协议能力不等于每台设备的执行能力

`ServerHandler::get_info()` 发布 tools/resources/subscribe 等 MCP 协议能力，并不发布 CPU、ABI 或 HIA target 支持矩阵。`list_tools()` 在没有配置 HIA worker 时隐藏 HIA tools；修复 continuation 的 Linux 路径还能读取已安装的 native tool catalog，缺失或不完整时返回错误。没有证据可将 `get_info` 的 `enable_tools()` 解读为“这些工具已经能在任意本机 ISA 上原生执行”。

`HiaWorkerProfile` 选择一个管理员配置的 `host`、解释器、工作目录和完整源码/catalog pins。`validate_profile()` 要求 `Platform::Linux`、`allow_execute` 和 `allow_write`。通用 runtime 的平台枚举虽有 Linux/Macos，但这不会自动扩大 HIA worker 的准入范围。当前 host inventory 是已配置 host 的信息，不是局域网自动发现、安装或 ABI 协商协议。

Hepta main 的 `HIAAgentService._profiles()` 与修复头 `_profile_documents()` 都构造一个 Linux x86-64 target profile：SysV AMD64 LP64、baseline-x86-64。`hia_context` 使用 `target_profile` 的服务器引用；`HIAAgentStore.check_profile()` 检查它与期望安装 profile 相等，还必须解析到保留的数据库记录。context 的 `target_observation` 标为 `observation_only`，同时 `resource_reservation_held=false`、`context_is_execution_authority=false`。这些边界是正确的，不能用采样硬件事实代替执行授权或目标资格。

catalog 配对也有实际版本边界：

- main Hepta 与 runtime 根 `src/mcp/hia_tool_catalog.json` 全字节一致，226,963 字节，SHA-256 `6ec74dddbffeef5270c5eebb0638c87a8f7a540f8f38b8703ef8e471af582393`。
- 修复头 Hepta 与 runtime continuation 的 `hia/src/mcp/hia_tool_catalog.json` 全字节一致，233,995 字节，SHA-256 `faa057a2318d88a0b4cd296f3eaf315c3a1dbbfd98909dc63c8bfa78a8398e74`。
- runtime `validate_profile()` 拒绝与所编译 contract 不同的 catalog pin。把新 Hepta 源直接配给旧 main runtime，不能绕过这一检查；应交付成匹配的源码、catalog、安装和执行组合。

这指出一个可实现的产品缺口：需要一个精确的 per-target capability registry，分别声明控制器平台、编译宿主、输出 triple/object format、外部 ABI、支持的 Core/nominal 域、最终字节 verifier profile，以及当前安装/执行资格；不能只增加一张“支持平台”名称表。

## 4. 未知 target 的拒绝路径存在，暂无静默回退证据

本轮 AST 与源码检查确认：

- main CLI 的 argparse choices 只含 x86-64；修复头只增加明确的 Linux AArch64。
- 修复 CLI 显式拒绝 A64 与非-selfhost backend、selfhost 与 shared kind、以及不成对的 manifest/SHA。
- `emit_program_machine()` 在进入 encoding/lowering scope 之前拒绝不等于 x86-64 TARGET 的值。
- `emit_program_aarch64_direct()` 在发码之前拒绝不等于 A64 TARGET 的值；其 publication 还要求 object kind 与 image target 一致。
- selfhost `_Selection` 独立复查目标集合、实际宿主、manifest schema/profile/target、cross compiler 的 compiler-host target 和完整源/可执行身份。
- A64 manifest 的目标 cold digest必须为 null，bootstrap compiler/cold provenance 另列，不能把 x64 bootstrap cold pass 标成 A64 cold pass。
- MCP 的 backend/target profile 引用与服务器安装记录不符时拒绝，不是自由填写 triple。

这些是固定源码条件的静态核验，不是本轮运行了所有目标负控，更不是全程序形式证明。已有 `main-direct-controls.log` 保留了 foreign-target 与 CLI target rejection 的通过记录，但其原执行身份不能转授给后来 main 或修复头。

### 一处具体的测试覆盖缺口

`tests/test_hia_program_selfhost.py:64–73` 的 `test_profiles_and_nonfinite_budgets_refuse_without_execution` 仍将 `target="aarch64-unknown-linux-gnu"` 放在 `assertRaises` 列表中，同时把 output 和 manifest 指向 `/missing/...`。

当前 `build_program_selfhost()` 的首个 guard 已明确允许该 A64 target。该方法在选择 compiler manifest 之前检查 output 父目录，后续还可能因缺失 manifest 失败。因此这一样本继续通过，不能证明 A64 是被 target guard 拒绝，也不能证明合法 A64 selection 成功到达所需边界。这是一个可修的控制归因问题；没有发现它让未知 target 进入执行。

最小修复应保留原测试，增加存在且合法的输出父目录，并分别验证：未知 target 在任何输入/选择/发码之前被拒绝；合法 A64 与 x64 的 target 被正确传入 manifest selection；缺失 manifest、不匹配 target/profile、坏 operator pin 各自由对应契约拒绝。正控和拒绝测试都可用 source-level mocks 在发码之前停止，不需要执行新机器码。

## 5. 完整交付链与证明边界仍集中于 Linux x86-64

修复头的 native wheel 名称及 wheel tag 固定为 `linux_x86_64`，bootstrap/frontend 路径固定为 `native/.../linux-x86_64`；实际 builder 要求 Linux x86-64。observer 接纳 `flat-x86-64` 或另外的 linked-selfhost 入口，其他显式格式拒绝。仅有 A64 object generation 不能替代这些环节。

Safe Core 的 supplied-artifact profiles v1–v6 都明确含 `x86_64`。Agent 的独立最终机器 refinement 还受其发布的单函数、标量、输出 kind 和 ABI profile 限制。不能把 x64 的匹配 helper/107 项通过回执转成 A64、Mach-O、PE/COFF 或 iOS 的最终字节证明。A64 自身可以有组件证明和保留语义证据；本结论没有把它们抹掉，也没有把组件证明扩成全后端证明。

“同一源码”也须定义层次。两个 direct backends 对一部分相同 primitive Core v1–v9 具有接近的声明域，但这是需要各自验证和 ABI 适配的目标集合。它们将 `usize/isize` 固定为 64 位，x64 kernel profiles 还有 x86 专属操作。OS 原语、foreign entry、指针和外部调用契约不因 LAN 连通而变成跨系统统一接口。当前公开路径没有“一份任意 `.hepta` 系统程序在所有设备原样部署”的资格证据。

## 6. 保留已实现内容，避免把历史或登记当现行支持

本轮重新读取了 Darwin 原 `QUALIFICATION.json`：它的 `scope` 是 prior-digest-bound 六阶段 construction receipt admission，source 固定 `12fed63d...`；`native_admission_qualified=true`，而 `full_darwin_cold_qualified`、`installation_qualified`、`whole_native_delivery_qualified` 和 `receipt_data_proves_os_execution` 均 false。本轮只读核该回执及既有 retained-evidence 核验日志，没有再次执行 Mac 程序。

Mac GUI activation 文档也保持明确限制：source candidate、离线 protocol tests、production activation 未资格化；只可改变指定 worker 源目录/解释器及其 pins，host/catalog/state/policy 保持。它的实际 native adapter 仍返回 `loaded_configuration_sha256: null`，需要独立可信的完整 loaded-config identity producer或已有匹配启动回执。不能将“可管理 Mac controller 的配置”扩成“Mac 已有完整 HIA native backend/安装资格”。

runtime 新公开后继 `413d0984` 的 source binding 是 2,623 项。其 source registration 仍明确为 136 个声明工具、38 个登记工具、98 个未登记工具；所有 route 的 `public_qualified=false`，`current_product_qualified`、`whole_runtime_replaced`、`old_stack_removal_qualified`、`production_activated` 仍 false。新增 rebuilt compiler descriptor保留 `7dffa867` 的明确编译源身份，不应外推成新平台或全 runtime 资格。

本报告不重复 Android 历史硬件数量。这些已有记录不能被忽视，但也不替代当前源码、当前安装和每个设备 ABI 的匹配回执。

## 7. 后续最小可审工作

1. 先修前述 A64 source-level 负控覆盖：合法路径、精确错误原因和合法目标转发正控；无发码、无新设备。
2. 把 CLI/MCP 的 target 能力从散落 free-text 整合为可校验的 target/profile 元数据。保留现有严格拒绝；新增目标只能伴随新的 source/ABI/format/verifier/installation 资格，不能借旧 PASS。
3. 将“controller 可达”“编译宿主支持”“可生成目标对象”“目标可链接执行”“当前已安装产品”分别公开，给 Agent 明确的不可用原因。
4. 对用户的一套源码目标，先固定共同 Core 子集及外部 ABI，再按每个目标补完整构造、最终字节验证、安装与实际消费者证据。它是剩余交付工程，不是增加 LAN transport 或一个 target 字符串即可完成。

机器证据：`PLATFORM_PROFILE_AUDIT_20261209.json`（33 个完整源码 pins）；GitHub 原始关系摘要：`PLATFORM_PROFILE_GITHUB_PROVENANCE_20261209.json`；可重复的只读提取器：`review_platform_profiles_readonly.py`。所有新检查只解释既有源码和回执，没有改变生产源码或执行资格。
