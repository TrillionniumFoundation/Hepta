# Runtime 完整门禁与真实 GitHub 集成

## 独立主机的原二十门禁

产品 `27af7d5656953aa672089c760b996a2bc52555fc`，tree `3881fdeb30a8e03bc120fe88bac10d5445399744`。
二十条原工作流脚本全部 exit 0，总墙钟7,432.778秒，源码前后tracked clean。
原owner为succeeded，output_complete/output_durable/terminal_publication_confirmed均true，无超时。

| 序号 | 原门禁 | 退出码 | 阶段秒数 |
| --- | --- | ---: | ---: |
| 1 | Verify checked-out source identity | 0 | 0.005 |
| 2 | Local qualification guard regressions | 0 | 7.666 |
| 3 | Format | 0 | 5.161 |
| 4 | Check all targets | 0 | 147.67 |
| 5 | Check all targets without remote filesystem | 0 | 97.547 |
| 6 | Clippy | 0 | 99.646 |
| 7 | Clippy without remote filesystem | 0 | 100.668 |
| 8 | Test in isolated processes | 0 | 3028.65 |
| 9 | Descriptor-relative file safety | 0 | 1.25 |
| 10 | Frozen REA local mapping checks | 0 | 1.194 |
| 11 | REA qualification evidence regressions | 0 | 19.114 |
| 12 | Control-plane regression | 0 | 133.255 |
| 13 | X230 qualification evidence regressions | 0 | 10.642 |
| 14 | Unbounded ingress and collector regressions | 0 | 31.346 |
| 15 | Test without remote filesystem in isolated processes | 0 | 2941.734 |
| 16 | Release build | 0 | 804.39 |
| 17 | Release JavaScript MCP cancellation and recovery | 0 | 1.803 |
| 18 | Release binary REA parser and Linux syscall-denial smoke | 0 | 0.093 |
| 19 | Independent Python ZIP writer to shipped Rust worker static checks | 0 | 0.165 |
| 20 | Release MCP replies under stderr backpressure | 0 | 0.719 |

all-feature nextest为2,730通过、原有46 skipped，执行2,083.111秒；no-default为2,685通过、原有34 skipped，执行2,193.846秒。
表中阶段耗时包含构建。两个集合不相加作为独立覆盖数量，skipped不算通过。
Rust1.95.0、nextest0.9.137、原六小时总预算；主机CARGO_BUILD_JOBS=4与默认incremental不同于原workflow的1与0，因此不是GitHub-hosted结果。

[完整结果投影](runtime-full20.json)保留原脚本SHA和阶段结果。原67成员归档196,047字节，SHA
`d4be7e14c6c60d790f8d290b4e2c1723693e0feb64b6df1ef38001a15c95e5d2`。

## 另行取得的真实 GitHub 终态

原日志核对实际checkout为Runtime `63b5d421591eb7eb065d4ad00d8c736246737649`与Hepta `0ca52f59a568e778648b719f9c53d925b3bc1b3b`。
Runtime63b相对27af只改变共同集成workflow的Hepta pin。

| 工作流 | 实际观察 |
| --- | --- |
| [共同候选原生集成48532675814](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/48532675814) | SUCCESS；cold11/11、language1,242/1,242、十项真实stdio MCP/SSH/helper/lease/replay控制通过 |
| [helper合同48532675863](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/48532675863) | SUCCESS；两feature配置各43项HIA/provider合同测试通过 |
| [主CI48532675866](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/48532675866) | 后继发布后的再次读取已cancelled；未执行阶段skipped，不能算完整通过 |

[原GitHub元数据投影](runtime-ci-observation.json)保留jobs/steps和artifact身份。
common job原日志121,817字节，SHA `72c0bd44caa787d70bfb3f829cd135f903cf787dc93ad391f85fe0d8ae53d563`；helper原日志90,495字节，SHA `2c7538ed0a7e91a0b397828cb84824ad5d01233beb349c511a30e242979de8aa`。
common仍明确whole_worker_native=false、production_activated=false。

## 新原生路由另行验收

实际组件构建固定local `0ffdb8ea889b5701faa66430e23a8d661869781d` 等价tree `209d7d9982708eb950a3edea5233bd288a039cfb`；构建时Git HEAD仍为27af、staged tree为209d，未把候选名字冒充实际checkout。11条原组件门禁全部exit0，owner succeeded且output_complete=true。

两feature配置的check、Clippy和HIA/owner子集各56项通过；catalog11项、external CLI、fmt及unknown/ACK控制通过。release实际728.091秒，二进制24,619,584字节，SHA `09c34fd30ae3c51f3e76a28f50702ebde88d6bd8799dfe3a092c695738724041`。新子集不冒充再次执行全仓全部测试。原始32文件manifest逐一核验，归档14,214字节，SHA `813eb488b00837d97178f719f4e76c480d42c711889574e5dc425e87b70c3af2`。

外部验收器修复已发布 `7466bb7f53f3d04c25178bb13f94cc6cf7dbe5a7`，等价local9b/tree `04fabb5e0e59046329dd0a4a12cb03e7ea433d3f`，只修改独立外部qualifier。真实MCP initialize和native tools/list通过，不代表Worker请求通过。原额外nlink前置约束HOLD、operator配置HOLD均保留。完整正常native安装MCP请求链另行验收，仍未激活在线provider；原27af全二十门禁、63b GitHub helper成功或新11组件门禁均不能替代它。

[完整组件投影](runtime-native-components.json)记录实际构建源、每项命令/时长、终态与原始归档SHA。

## 后继 GitHub 状态（2026-12-10 14:10 UTC 观察）

`c944` 的 [共同原生 helper 集成](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/48553294087) 与 [helper 合同](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/48553293224) 已终态 SUCCESS；主 CI 48553293533 在后继发布后 CANCELLED。Repository Hygiene 48553293105 在 Retained REA evidence consumers 阶段 FAIL，原错误为 stored ledger differs from current repository mapping/source projection，后续未执行步骤 skipped。该清单差异另行审查，不删除失败或放宽门禁。新 `7466` 四个工作流在本次观察仍 queued，不能算通过。详见[该次原元数据](runtime-ci-latest.json)。

## Latest terminal observations

The normal native MCP campaign is **HOLD**. It uses the actual `0ff` build, `9b` client and `65` installation. Describe, six reads and three artifact captures completed; Context then returned `unknown/HIA_WORKER_TERMINATED`, and its original process exited 4. All 12 original jobs have confirmed durable terminal observations. The temporary listener is closed. Candidate, proof, emission and evaluation were not reached. See [the terminal evidence](runtime-native-e2e.json).

Published `3e73307d` has the same tree as local `07289136`: `d6ad63828d66636123c1937b02a7fef6971da18f`. Only five source size/hash pairs and the derived ledger digest changed. The original mapping check and 362 tests passed on desktop. Historical raw authenticity was not recertified; prior failures remain recorded. See [the ledger repair](runtime-ledger-repair.json).

The same-source program passes on five Linux computers, one Mac and one Android phone. The phone uses USB and an independent AArch64 caller. The separate same-run scalar benchmark measures HIA at 13.644381 ns/call, Rust at 1.893376 and C++ at 1.901879. The paired HIA/comparator ratios are 7.209858 and 7.188136. This is one program on one host, with no universal ranking or NDU claim. See [the method and measurements](affine-three-language.md).
