# 普通 ARM MCP 下一所有权切片：只读架构结论

基线是实际发布的 `af936a9bdc8000d23e060f89df86020266150925` / tree `874ee8516435b253c809d836eb5f34bcddf62f88`。本轮只用不可变 Git 与缓存，0 h、0 测试、0 native/solver、0 源码或 ref 修改。P1 三 owner 仅采用已读草稿 `92c870f73413f4748e148f5203fea1a173b51042` 的接口，不计作已资格。

**推荐下一片：在 P1 实际冻结并独立验收后，用新的显式闭合 profile 接入现有 HIA JSON decoder + canonicalizer，完成普通 ARM MCP 的原始 Core JSON 输入到规范化字节这段调用链。** 这将是固定五 image 的组合提案，并非已存在的 profile 或资格。先复用已有原生算法，暂不迁移整个请求封套、持久存储或专用 packet renderer。

## 已有原生能力与实际 caller 的区别

| 环节 | 当前普通 ARM 路径 | 已有可复用 owner | 确切缺口 |
|---|---|---|---|
| Worker/请求封套 | `decode_data` 与 `decode_data(wire(arguments))` | Agent-data JSON、JSON wire、独立 worker bundle | 原生组件已有，但 ARM closed scope 未组合；Agent-data 包含浮点，不等同 Core integer JSON。 |
| Core artifact 读取/候选 import | 两处 `verify_program(decode_json(data))` | HIA JSON decoder | 原 wire 先变 Python 对象；不能只开 canonicalizer 就算接线完成。 |
| canonical Core / `as_dict` | dict 输入执行 bounded copy、结构门与 `json.dumps`；原 bytes 路径另有 hook | HIA raw-wire canonicalizer + decoder | 原生组件已有，须让实际两个 caller 保持 raw-byte 路径；对象桥接仍是 Python。 |
| Core semantic admission | 已有 native hook，当前 ARM v1 不选 | HIA Core admission | P1 正在接实际 entry/checkpoint，尚不能借草稿宣称通过。 |
| 原名到 `HIALOW01` | Python 序列化原 opcode/width/constant/name | HIA whole-function lowerer 消费该 packet | 在实际链和注册入口中未找到原生 Core JSON→这一 packet 的 renderer；这是需另写的接口实现。 |
| SSA/slot/frame/A64 text/container | 选择 native owner 时由 HIA 执行 | whole-function lowerer + Mach-O/ELF container | 已存在，不应因宿主封送仍在就贬低为“全 Python 发码”。 |
| `agent_snapshot` 两组件 | 不是此 Core snapshot 路径 | buffer descriptor 的 admission/materialization | 只处理 `bytes_hex/byte_length/fill_byte`，不能替任意 Core/request graph 的快照。 |
| publication / artifact bytes | ARM 默认 host publish，store 默认 host 文件层 | HIA publish/verify/withdraw/store-* sealed executable | 有组件但不同 executable/custody/lifecycle；不是固定 six-argument image 的直接增项。 |
| SQLite namespace/intent/replay | `AgentStore` 与 service 的 DB transaction | 文件字节 owner 不负责这些 | 不能把 native store-put/hash 的 receipt 说成持久 authority 已迁移。 |

## 两个最重要的真实调用点

- [`AgentService._program`, 680–682](https://github.com/TrillionniumFoundation/Hepta/blob/af936a9bdc8000d23e060f89df86020266150925/hepta/hia_agent_service.py#L680-L682) 与 [`_hia_candidate`, 925–951](https://github.com/TrillionniumFoundation/Hepta/blob/af936a9bdc8000d23e060f89df86020266150925/hepta/hia_agent_service.py#L925-L951) 都把 artifact bytes 先交 `decode_json`，然后才 `verify_program`。
- [`hia_program._decode`, 336–377](https://github.com/TrillionniumFoundation/Hepta/blob/af936a9bdc8000d23e060f89df86020266150925/hepta/hia_program.py#L336-L377) 只对原始 bytes/str 设置 `submitted_text` 并调用 native canonical hook。dict/list 路径有其独立 bounded snapshot 和 host encoder；[`as_dict`, 428–429](https://github.com/TrillionniumFoundation/Hepta/blob/af936a9bdc8000d23e060f89df86020266150925/hepta/hia_program.py#L428-L435) 又消费 immutable canonical bytes。
- [`test_existing_Core_input_and_immutable_snapshot_use_HIA_payload_JSON_both_directions`, 114–135](https://github.com/TrillionniumFoundation/Hepta/blob/af936a9bdc8000d23e060f89df86020266150925/tests/test_hia_json_canonical_native.py#L114-L135) 已有精确可复用的测试入口：选原 decoder/canonicalizer，禁止 stdlib JSON parser/encoder，调用 raw Core verify/as_dict/reverify。本轮只读了测试，未运行、未借旧结果给新 caller。

## 最小实现边界

1. **闭合选择，不放宽环境选择。** 新 profile 精确增加两个 JSON image 的管理员 manifest/SHA，保留 P1 三 owner，五角色 factory、源码、manifest、image 和同 compiler 身份全部核对。当前 [`_require_hosted_selection`, 69–75](https://github.com/TrillionniumFoundation/Hepta/blob/af936a9bdc8000d23e060f89df86020266150925/hepta/hia_arm64_scalar.py#L69-L92) 与 [`native_helpers_scope`, 329–387](https://github.com/TrillionniumFoundation/Hepta/blob/af936a9bdc8000d23e060f89df86020266150925/hepta/hia_native_helpers.py#L329-L387) 都明确拒绝混入 ambient helpers。应按 P1 的 current-composition dispatch 接入，不靠设置/清空环境变量或嵌套旧 bundle 绕过。
2. **只在新 opt-in 改两个 raw-Core caller。** 抽一个选择明确的 artifact intake helper，同时覆盖 candidate import 与 `_program`。保留原 `decode_json` 外层 edit admission/error，再把 immutable raw bytes 交给 Core verify 是一个保守起点；即使初版有重复 native decode，也比暗改错误次序正确。本提案不声称减少扫描或提高性能。
3. **保留两级原预算/语义。** 外层 edit 是 8 MiB、262144 nodes、128 depth；Core 是 8 MiB、262144 nodes、64 depth。duplicate key、UTF-8、整数范围和公共错误类别不能因换入口漂移。Core 的 `_structure`、foreign arena 校验与 Python 对象构造仍明确保留。
4. **实际 entry 与 identity 分开。** Core-only 必须观察新 JSON entry 和当前 semantic admission，lowerer/container 不调用。emit 必须沿既有 HIA lowerer/container。失败不得复用旧成功；durable replay 保留原历史 receipt，不能编造新的历史 owner invocation。允许的 fresh JSON/Core revalidation 要如实单列，不等于重编译或重跑 machine proof。
5. **普通 caller/安装面一并闭合。** Hepta 预计涉及 native_helpers、json_decode、json_canonical_native、service、producer、worker，以及官方 contract/generator/安装 source inventory。配套 Runtime 还需固定管理员配置/argv、profile/request/backend identity 与实际 installed worker 场景；这不是只把一个 Python API 测通就算 MCP 完成。新组合不改变原两 target、Core-only/proof opt-in 和 unsupported 边界。

现有 [`build_hia_json_preflight.build`, 62–141](https://github.com/TrillionniumFoundation/Hepta/blob/af936a9bdc8000d23e060f89df86020266150925/tools/build_hia_json_preflight.py#L62-L141) 已支持 `candidate='decode'` / `'canonical'`，会绑定当前 matching cold/B3、HIA source/image/compiler 与原 build receipt；无需再写规范性 JSON 算法生成器。

## 为什么不直接复用另外三个名字相似的入口

- [`core_json_frontend.render`](https://github.com/TrillionniumFoundation/Hepta/blob/af936a9bdc8000d23e060f89df86020266150925/hepta/hia_core_json_frontend_native.py#L1-L53) 返回现有 compiler assembly；[`core_json_cli` builder](https://github.com/TrillionniumFoundation/Hepta/blob/af936a9bdc8000d23e060f89df86020266150925/tools/build_hia_core_json_cli.py#L1-L100) 交付 flat/elf/exec 的 syscall-only compiler filter。它们是真实已有原生 JSON/编译能力，但不是 `HIALOW01` packet，也不隐含 ARM backend 或当前普通 MCP 资格。
- [`agent_snapshot_native`](https://github.com/TrillionniumFoundation/Hepta/blob/af936a9bdc8000d23e060f89df86020266150925/hepta/hia_agent_snapshot_native.py#L1-L88) 和 [`agent_snapshot_json_native`](https://github.com/TrillionniumFoundation/Hepta/blob/af936a9bdc8000d23e060f89df86020266150925/hepta/hia_agent_snapshot_json_native.py#L1-L42) 是有界 buffer descriptor 的 materializer。名字相似不能变成任意嵌套 Python graph 的原子快照。
- [`artifact_publication_native._execute_native`, 124–165](https://github.com/TrillionniumFoundation/Hepta/blob/af936a9bdc8000d23e060f89df86020266150925/hepta/artifact_publication_native.py#L124-L165) 运行原 sealed executable，原 bridge 是同步 subprocess、没有 timeout 参数。接入当前 MCP context 需要独立明确的同 deadline/终态/effect 规则；不能把现成代码存在视作这些要求已满足。其 [`store-*` 接口](https://github.com/TrillionniumFoundation/Hepta/blob/af936a9bdc8000d23e060f89df86020266150925/hepta/artifact_publication_native.py#L187-L206) 也明确不接管 DB issued refs/journal。

## 建议验收范围

- 当前树 matching-source 构建两 JSON image，与 P1 原三 image 做完整 source/compiler/manifest/image 配对；无 default/fallback 混用。
- 原 native decoder/canonicalizer 控制，加精确组合 identity/checkpoint/失败控制；不是只验证 source mock。
- ordinary MCP 与 source 外 installed worker：两目标 raw Core candidate→Core-only→emit→显式 proof/原 replay；观察真实 entry，不借旧分支结果。机器 proof 仍受原 15 秒/五义务/unknown 与清理界限，不把新 JSON image setup 藏入延长的既有 budget。
- strict import closure、installed resource exact-set、官方 catalog/component/journal/contract 幂等；特别保留 af936 刚补齐的 Core admission source inventory 控制。
- 不因封送变化额外重跑平台 benchmark；若发码/对象字节未变，先以 canonical/Core/object 精确比对限定风险，目标执行和新 proof 分别按明确必要性安排。

**本轮交付不是 whole-worker/selfhost/完整安全/全输入形式化或性能结论。** 目前仍 host 的 `_structure`、Python object bridge、packet marshalling、SQLite、环境/发布应继续明确，不以组件数量掩盖边界。

## 完整可复核记录

- 详细架构 JSON：Git blob `84e363e810776660009cf25214cbcf49159d54aa`，31871 B，SHA256 `39710bf429cc1c4e043e1dea93debdf4ee97985afb372e0c125727d40e9adf3b`。
- 24 个实际源文件的完整 path/blob/mode/size/SHA basis：Git blob `c8a96d6a5b6d8a71a27db58017987e29f9ab66ee`，8348 B，SHA256 `b048d05df865a1d63015b5b60d2f3b89d3640f82d21034428ecbf4872979bfc9`。
- Git refs/分支均未改变；这些是独立未引用审阅对象。
