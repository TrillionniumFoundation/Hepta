# Runtime 当前 main 与 d835 的三方静态审阅

状态：READ_ONLY_STATIC_INTEGRATION_REQUIRED。观察截至工具返回的 2026-12-14 21:14:08 UTC；首末两次 main ref 相同。没有测试、AST、编译器、Native、原 Actions 日志请求、合并或 ref 写入。

## 1. 实际身份与差异范围

| 对象 | 实际 commit | 完整 tree | 叶数 | 声明 blob 总字节 |
|---|---|---|---:|---:|
| Hepta 当前 main | 167e21a84ee86a46d62b0c9ec600eb25cfb42e14 | 7d5482be3f88d3e6d92f9a803940d1022ff9b937 | 3339 | 89700395 |
| Runtime 原 main | 3266cf2b693086d57524f9ff74bc19bcbece9451 | 5ee6f80b3e2e8d8e8284a5af5910b1c6c43b65d5 | 9424 | 386671771 |
| Runtime 当前 main | afa46b43a4c305079911666f87dbf8f8729a525f | 2e0847051b89ea662940f0f2d631af7d5e7f952f | 9594 | 402403112 |
| Runtime 已发布 d835 | d83590fe004b587a3470aeadba7cf63040fea5d8 | 19a121be0a2e3113b1b3505f6f4b6b5e09bc2a1e | 9431 | 388334804 |

四个 recursive tree 均 truncated=false，完整叶路径唯一，mode/size/blob 校对，并按真实 NUL Git tree 编码重算相等。这是完整树元数据检查，不能称完整读取了约402MB源码或所有二进制。

Hepta main 没变，无新的 main 差异需要并入 f633。本轮没有重复读取 Hepta3339个正文。f633 的既有身份/资格保持原范围。

Runtime main 相对3266：182路径，170新增、12修改、0删除。d835相对3266：23路径，7新增、16修改、0删除。直接 compare(d835...afa) 的真实 merge base 为3266，状态 diverged，ahead16/behind7。

交集九路径，九个最终 blob 全部不同。173条仅 main 差异、14条仅 d835 差异必须分别保留。若未来无删除地保留所有新增，9601叶只是算术预期；本轮未建立合并树。

新增 main 范围包括 source_map_v1 的 stage1_indexed49件、three_stage25件、worker-json85件，另有10件 ARM 保留材料、一个ARM配置示例；修改还有 source-map README、readonly bridge及其测试、MCP相关源码。完整182路径与23路径清单在证据束中。新加入的保留材料没有在本轮转化为新的运行资格。

## 2. 九重叠文件的处理类别

| 路径 | 三方实际差异 | 最小处理 |
|---|---|---|
| .github/workflows/hia-audited-candidate-integration.yml | d835将45改50min、dafd改b5bf，并增加独立Resource步骤；main将45改60min，保留dafd并加5个ARM场景flag | 明确选新Hepta来源和外层预算；保留两组完整步骤/结果门/原件，不自动扩内层预算 |
| docs/HIA_AGENT_NATIVE_MCP.md | d835追加Resource/compiler-source；main追加ARM对象/证明/版本owner | 两组说明可保留，补交叉互斥和资格边界；纠正“原时间限制不变”旧句 |
| docs/rea-native/compatibility/REA_6_8_0_LEDGER.json | 两侧都改server_tests身份及manifest SHA；d835还改server/native_observation身份 | 必须从最终源码正式生成，不手合摘要 |
| src/mcp/hia_contract_tests.rs | d835四新增测试；main三新增测试 | 保留七项及各自closed-output约束 |
| src/mcp/hia_provider.rs | 同一validate_profile/prepare_request/validate_result_bindings被两侧扩展 | 必须按语义接合，不能只拼接struct字段 |
| src/mcp/hia_provider_tests.rs | 两组新增测试之外，main修改现有Typed null字段断言和emission_report | 保留两组；更新真正变化的已有期望，新增必要交叉控制 |
| src/mcp/server_tests.rs | d835两新增路由控制；main一新增ARM路由控制 | 三项都保留，并保留交集外d835 server.rs |
| tests/hia_native_helper_mcp_integration.py | 独立helpers大多可并存；共享main/CLI/finally不同 | 保留独立profile/transport；UNKNOWN原件收集必须同时遍历两组client |
| tests/test_hia_native_helper_mcp_integration.py | Resource与ARM/共享镜像保全控制分别追加 | 保留两组及必要交叉保全控制；无新增同名冲突 |

## 3. provider 的具体整合风险

1. **管理员选择互斥。** 当前两侧都不知道对方的新字段。直接追加两组validate_profile代码，会缺少ARM与Resource/compiler-source的互斥。应保留原Typed7、Resource9、compiler-source10、ARM15字段的完整tuple、版本、路径、SHA与可读root规则，明确拒绝跨family组合。此结论针对未实施的朴素并集，不是声称任一原分支存在该组合入口。

2. **结果marker与target。** d835仍对ARM marker整体拒绝；main改成显式选择后校验。接合应保留main的ARM精确绑定，同时保留d835 Resource/compiler-source绑定。main的hia_verify无选择target条件只排除ARM owner和Typed，hia_emit条件只排除Typed；若不增加Resource/compiler-source的精确条件，合法x86_64/elf结果会被旧条件拒绝。不能以删除无选择target守卫解决。

3. **producer和能力。** codegen_backend需保留compiler-source、Resource、Typed、ARM owner、selfhost、direct六种原有分支；先由选择互斥决定合法组合。ARM仅对象的MACHO64/ELF64，与workspace未执行ELF的elf不可混淆。Resource/compiler-source的Core-only验证不得继承ARM supplied-object proof，ARM注册也不得进入workspace import分支。

4. **启动方式和原任务身份。** compiler-source仍只能使用固定source-root下的 -I -B launcher；其他选中路径仍走原模块worker。可选None字段不进入序列化；只读请求绑定选择，mutation仍保留原owner/key合同。d835的worker_terminated与“原任务失败不代表当前安装”的诊断要保留，连同交集外native_observation等源码。

5. **现有测试期望确实冲突。** typed_workspace_configuration_requires_exactly_seven_closed_admin_fields 在原/d835中要求15个ARM字段即便null也unknown；main注册这些字段后改为null不影响Typed序列化。新合并必须保留后者的真实语义，同时保留非null混选与未知字段拒绝。单纯保留全部旧断言会失败。

## 4. harness 与预算边界

两侧main都在Typed场景后插入新场景，helpers没有新同名冲突。可保留双方独立helper和配置，不把ARM owner选择注入Resource实例。

finally中的failed_jobs是具体证据冲突：d835加resource_workspace_client.records；main加所有hosted_clients.records。必须同时纳入，才能在HOLD时保留两组UNKNOWN原worker stdout/stderr。全局calls journal本身不因此被认定丢失；这里指出的是原失败worker输出选择集合。

原disposable GitHub-hosted / Python -I -B准入、原任务reconciliation、source前后和cleanup错误保持HOLD的行为均应保留。main新增六owner JSON/Core场景的context总预算为180000ms（当前正文6112行），其他ARM场景60000ms；该context运输预算独立于15000ms proof owner和原native界。不要写成所有场景仍同一60秒。

workflow50与60分钟是单值策略分歧，未在本轮选择。main文档的“The workflow retains its original time limit”与实际45→60矛盾，应在后继明确更正。现有两种预算均不能证明组合后一定按时完成。

## 5. catalog 与派生数据

额外完整读取实际catalog两份：
- base/main：3a3d4f3100a3a4d1091f7af806da1049e5ccb18a，330970B，SHA ecbaecaa9cf622ce7a0c3513a8da9861998176f55c9c45a6bb82b7ff9c22cf29。
- d835：4b1902705afcbc4ccb2cc0891d1c1ebe4cc046ff，522325B，SHA 597fcaee0ba4b2581a6c756fdb13f629cdc1e8b88a91ec759d8c6e9923e34b83。

两份11个工具名及全部11份inputSchema逐对象完全相等，additionalProperties均false；9份outputSchema相同，只有hia_emit/hia_verify不同。不能因main catalog仍旧就覆盖d835的新输出合同；也不能把catalog可见profile当执行选择。

最终来源固定后，按原deploy/hia_mcp_catalog.py重新冻结family合同；按scripts/rea_compatibility_ledger.py生成/检查REA ledger。两generator已完整读取并核pin，源码未修改。旧历史catalog和ledger mapping不改。

## 6. 最小后继与回归范围

- 在新候选保留main全部新增和d835交集外14路径；不改写d835历史commit。
- 先组合独立追加，再仅接合上述provider/main/finally/文档语义点。
- 固定actual Hepta pair、外层workflow预算与新父身份，保持原内层180/20/2等各自资格边界。
- 从最终源正式生成metadata。
- 新候选需自己的Rust格式/编译/lint及相关完整Rust/Python检查；重点补cross-family profile拒绝、null序列化、各target/checker/backend绑定和双client失败原件保全。
- 真实MCP后续资格仍在固定新pair上另做；旧ARM或d835的PASS均不转签。保存的full-f0一次性workflow也有固定旧source/parent/branch，留存文件不表示可在新父上自动启用。

本轮没有声称这些回归已执行。

## 7. 可复核证据

完整证据束 Runtime Git blob 4d030831cac626b889d823d59f03f879a51471ae，1020675B，SHA256 e72cd77851e8ffd8df83daa5d0a816ced90d26422f087df0845a2a17a5cbd727。含全部182/23路径、九路径三方27个完整正文pin、18份精确差分、正反重放结果、完整树API身份/摘要、schema比较及词法名字库存。27正文共4706215B；18差分共78hunks，全部正向和反向逐字重建。词法库存包含helper，不能作执行测试分母。完整正文均为原仓库可读blob，本束不重复所有未变大树正文。

四棵树全部重算相等、27正文全hash闭合，说明本轮来源与差异检查成立；不等价于新产品可运行、机器安全、全仓审阅或任意资格迁移。
