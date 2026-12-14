# 原始运行与根审计检查点 v5

观察时间：2026-12-14 08:36 EST / 13:36 UTC。各结果固定自身来源与实际终态。详见 [PROGRESS.json](PROGRESS.json)。本次只发布审计文档与原件，不改变生产选择器、安装或权限。

## 实际进展

- bc19 的原 144 作者流程执行了 86 项，前 85 项通过，在第 86 项 cli_format 缺少 BUILD_TARGET_HELP 时失败，57.061287 秒、无超时。第 49 项实际生成两套各三个关键字组件；三个初态不存在的新文件完整封存，独立后验与现场字节相同。整个流程仍失败，当前 contract/cold 未执行。
- [82a5840f](https://github.com/TrillionniumFoundation/Hepta/commit/82a5840fc75b2344b88390d7665f4c4f8783930c) 是帮助文本和两域默认值断言的最小源码修复候选。本检查点尚无其 focused 测试结果。
- 对 #86–144 共 59 个作者、106 份源码、375 处直接引用的审查，另确定 #131 旧字面量 AST 投影与当前 CLI 的不兼容。它尚未实际执行；修复保留未知表达式拒绝和精确输入身份。
- 25ed 扩展源码的原物化作业成功，11,216 文件、702,723,244 字节完整匹配。共享已知缺口阻止重复运行，干净源保持原状。
- A15 原冻结会话仍 UNKNOWN。新独立物化原 job193fc 在实际 clone/fetch/checkout 与第一遍完整源码核对后，94.902 秒因审计脚本的标准产物前缀断言失败。该结果来自分支代理权威终态观察；根尚未取回其完整 RESULT，故本目录未将它写成已独立验收。113 源控制与 ordinary 未开始。旧失败、原预算和精确 13 产物范围保留。
- Runtime fe623 自身 fmt、29 项 REA 与 104 项集成控制通过，69.625 秒，9,004 文件前后相同；229 项能力映射仍 OPEN，0 项获资格。全部原件位于 [2e9e5b62](https://github.com/TrillionniumFoundation/hepta-runtime/commit/2e9e5b627689c7921be5593bb9949c7708a301c5)。
- Runtime199 新增109文件完整取回核验，8,930旧文件未变。三项 source-map HIA 组件的有限 native/VM/Rust 对照及四个原成功终态已复核；未解包重跑全部 case 档案，不转移为整套 Runtime 资格。
- Hepta167 的15文件差量已审查。当前组合 u64 词号323应派生偏移322，不能抄主线319或覆盖双关键字配置；历史 witness 来源元数据仍需修正。

v4 作者驱动只接纳精确登记、原第49项正常产生的三个新文件，其8项归属控制通过。put/emit 的源码、有限VM与持久回归原件见 [f7405b71](https://github.com/TrillionniumFoundation/Hepta/commit/f7405b71940422e1d9381b6f9d5e880d7fc6ed42)，11项有明确假设的模型证明见 [cd0b724c](https://github.com/TrillionniumFoundation/Hepta/commit/cd0b724c81ddc695b17249919284431f6870b963)。这些均不代表整个编译器或机器码转换已被证明。

## 本次原件

PUBLISHED_FILES.json 包含四份顶层审计/计划文件及本目录每份文件的大小、SHA256、Git blob；清单不列自身，最终提交树另外核对清单对象。

| 文件 | 字节 | Git blob |
| --- | ---: | --- |
| [PROGRESS.json](PROGRESS.json) | 67343 | `10ca56293ffcc383fe1f64937b8124962b1a2e49` |
| [native-bc19-normal144-RESULT.json](native-bc19-normal144-RESULT.json) | 91583 | `755be43fa2df0f799aa35351764f628cd7b4f2c8` |
| [native-bc19-normal144-author86.stderr](native-bc19-normal144-author86.stderr) | 1258 | `d12e257ae81d75bc5fb1b0360b356f16ec3764ef` |
| [native-bc19-author49-postread-RESULT.json](native-bc19-author49-postread-RESULT.json) | 9821 | `af961f38903c1138864acd78569828140e206654` |
| [cli86-source-fix.diff](cli86-source-fix.diff) | 4523 | `971f2383e637baca0da3c19eb30d3ff9a756951e` |
| [authors86-through144-static-review.json](authors86-through144-static-review.json) | 10335 | `5bbf4e06cfa41a2b8513bc1cd40692b2b544cc49` |
| [main167-source-integration-review.json](main167-source-integration-review.json) | 15218 | `4c3ab8ebd07872ae71185077ab6a8e4c9f8a91ac` |
| [a15-independent-materializer.py](a15-independent-materializer.py) | 14816 | `26e20746a2920732c9847edb99150bef15c2fb49` |
| [a15-independent-materialization-scope.json](a15-independent-materialization-scope.json) | 4756 | `9e571506781986d0685278e03b0da11189f3f3ba` |
| [a15-source113-enumeration.json](a15-source113-enumeration.json) | 29613 | `77d39cb4b9ca82a957b8c04dacdc13fd2b74ce34` |
| [a15-source-domain-review.json](a15-source-domain-review.json) | 4111 | `83d208a8ce931e1a0560768b69504b469db38129` |
| [a15-original-UNKNOWN-continuation.json](a15-original-UNKNOWN-continuation.json) | 2706 | `303de2eb0bce2d1e66c2fb7eae1e50bd9cb90f24` |
| [extended25ed-materialization-RESULT.json](extended25ed-materialization-RESULT.json) | 31294 | `9da6e53028ad9c68d7171da0940304ab6b81b5b0` |
| [extended25ed-materialization-terminal.json](extended25ed-materialization-terminal.json) | 954 | `142e70d1ac60e75f136666e5588f72fadeb60912` |
| [eeb959-persistent-regression-RESULT.json](eeb959-persistent-regression-RESULT.json) | 33811 | `bff0eccae19def1e75bafb240351f34b9dd716cc` |
| [eeb959-persistent-regression.stderr](eeb959-persistent-regression.stderr) | 1590 | `9c277f776e54f0d330b308f55f37573168b3dc8c` |
| [put098-source-VM-RESULT.json](put098-source-VM-RESULT.json) | 11021 | `1e2cdffba77f9d016438d4dc6f11dd7a30694e8a` |
| [a14-b008-source111-RESULT.json](a14-b008-source111-RESULT.json) | 11055 | `b1c83da2e6bf7e5a102b8cb27a79798bd55e3e6a` |
| [a14-b008-source111-OWNER.json](a14-b008-source111-OWNER.json) | 1914 | `bc72ee47b62404a24c14476f2228a1d6543e7f76` |
| [a14-b008-source111.stderr](a14-b008-source111.stderr) | 19305 | `20b2879b6f8f8a7dc548c743bbf512ddc05f02f7` |
| [fixed-profile-authoring-v4.py](fixed-profile-authoring-v4.py) | 21690 | `ba421009eb999d3aed01ed27bcc1da49ec5c3536` |
| [test_fixed_profile_authoring_v4.py](test_fixed_profile_authoring_v4.py) | 7006 | `b349ed1827bedb48cf5272eacb7d1d1a70f21012` |
| [fixed-profile-authoring-v4-review.json](fixed-profile-authoring-v4-review.json) | 17205 | `9eacb85f290a740e3aab3722b430a951c4087368` |
| [runtime199-source-map-review.json](runtime199-source-map-review.json) | 36944 | `96e44c0abdba81d444e8b2ed234d43e438fc2863` |
| [runtime-fe623-RESULT.json](runtime-fe623-RESULT.json) | 39481 | `bef69017f5e62f0c5784b54d3c1f36c5d55cba05` |
| [runtime-fe623-rea-source-tests.stderr](runtime-fe623-rea-source-tests.stderr) | 4786 | `6d19bcda945f5b801ec97a7ced289ed0175b208a` |
| [runtime-fe623-integration-source-tests.stderr](runtime-fe623-integration-source-tests.stderr) | 19537 | `cbdb551430399d648e0e5f51c5bbf248898f7aa4` |
| [runtime-fe623-rea-check-mapping.stdout](runtime-fe623-rea-check-mapping.stdout) | 1329 | `c657ccdf6efab6698d3af2b4830b87309551de25` |
| [root-normal144-status.json](root-normal144-status.json) | 737 | `cc2b855bea4ad4503f6b8620827f6eef35fb57f6` |
| [root-extended-status.json](root-extended-status.json) | 732 | `46a2112901f4b8ca11eb4681dbc90c843e57ffcb` |

## 范围

完整对象清单、源码设计审查、测试、有限原生运行、CI、安装和生产生命周期分别记录。最终同源两域生成、冷自举、普通交付、自身重建、真实Worker升级/恢复/退役、HIA作者替代与平台矩阵仍需闭合。没有创建按小时续研任务，没有声称工作已持续40小时，也没有承诺会话结束后的后台运行。
