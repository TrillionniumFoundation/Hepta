# HIA 实现与原始验收增量 V33

证据冻结：2026-12-14 01:17:46 UTC。分支与官方作业最近读取：2026-12-14 01:08:26 UTC。本页补充[完整架构审计V32](HIA_ARCHITECTURE_DECISIONS_V32_ZH.md)，不改V32原冻结内容。全部原目标仍未完成。

## 当前结论

**有限借用CFG v3已提交，本地cold11／Native5和正式Source842／Formal152通过；正式Native仍在运行。较早b384的正式Native已经失败，必须修复，不能用本地成功替代。**

| 对象 | 固定提交 | 当前范围 |
|---|---|---|
| Hepta main | [e63949f](https://github.com/TrillionniumFoundation/Hepta/commit/e63949fb5030ad5f916a6626dc0ed84a0c02c94c) | 正式Source／Formal／Native；此前Mac、Android各11程序／868实际用例 |
| hepta-runtime main | [71cd458](https://github.com/TrillionniumFoundation/hepta-runtime/commit/71cd458a91e8e963c616c0cbe1512ca48743e53d) | 正式MCP40及原artifact核验；Typed工作区仍compile-only |
| 工作提交 | [dafd797](https://github.com/TrillionniumFoundation/Hepta/commit/dafd797f12c3175241d5977166a243db51b2cea7) | tree37ab1fd…，3335文件／89,187,840 B；完整身份见索引 |
| 较早提交 | [b384d12](https://github.com/TrillionniumFoundation/Hepta/commit/b384d12ab74f4304d6a44ae7e1c4b704de4707f1) | 正式Source834／Formal152通过；正式Native失败 |

主审重新读取两个main、工作和文档分支。没有把dafd提升为main，没有改变分支保护。[V32索引](evidence/v32/root-verification.json)保留此前配对、设备和MCP的原资格。

## dafd的实际增量

26个变更路径包括21个作者文件和5个实际生成文件，16新增／10修改，补齐独立v3身份、HIA frontend／object／linker、四个CLI、资源打包和工作流接线。主审核对严格补丁、完整映射、真实Git tree、父子提交及更新前后ref。

v3保留原编译器f35／f38／f39的三个完整函数体，共5块／68操作，覆盖选择分支、并行传参、u64高位、mutbuf地址与长度双字、实际逐字节写入。旧v1／v2身份与行为保持。其边界仍是每函数1至3个前向DAG块、单一可写形参来源、无调用环；不等于f121的一般循环和双资源能力。描述符不授予物理地址所有权。

生成阶段19条受限命令、两轮5个输出一致；13项来源／安装检查通过，1.254秒。正式Source随后完成全量生成和无差异检查。见[完整source map](evidence/v33/borrowed-cfg-v3-complete-source-map.json)、[生成回执](evidence/v33/borrowed-cfg-v3-generated-source13.json)、[生成主审](evidence/v33/borrowed-cfg-v3-generation-root-review.json)。

| 本地验收 | 实际结果 |
|---|---|
| fresh cold | 11／11，142.4745729845秒 |
| 新Native选择 | 5／5，13.439秒 |
| 方法总时间 | 166.8876611106秒 |
| 目标进程 | 52：24正常、22预期边界trap、6预期入口拒绝 |
| 父观察／编译后不执行的调用环控制 | 46／2 |
| 完整fixture清单 | 793项／11,413,877 B |

预期trap和拒绝是测试要求，与后述意外CI失败不同。预算未提高。主审核对1135来源绑定和三份完整tree，46份父观察重构原字节的大小、SHA256、Git blob一致；13个原始样本另外完整读取。原f35的部分写入、非零分支保持、guard和高位u64结果18446744073709551614均独立检查，整数未经浮点截断。

逐字节写入在后续边界trap前可留下前缀，不能描述成原子事务。主审未声称读完33,544,665 B嵌套原报告、全部793载荷或52子owner原件。[Native主审](evidence/v33/borrowed-cfg-v3-native-root-review.json)、[公开结果](evidence/v33/borrowed-cfg-v3-native-public-result.json)、[方法](evidence/v33/borrowed-cfg-v3-native-method.json)、[清单](evidence/v33/borrowed-cfg-v3-native-fixture-inventory.json)区分读取深度。

## 正式CI及保留的原失败

每个已终结作业的原日志只请求一次，绑定checkout、job、run attempt。正式环境为Python3.14.10。

| dafd作业 | 结果 |
|---|---|
| [Source151308041326](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49185491018/job/151308041326) | success；14组／842不同ID；原834全保留，新增7个CFG Source和1个工作流合同 |
| [Formal151308040696](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49185491027/job/151308040696) | success；4组／152不同ID，原152全保留 |
| [Native151308040932](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49185491018/job/151308040932) | 最近为in_progress，第37步；未请求原日志，未记为通过 |

Formal另记录114项抽象定理、Lean4.19.0和3个实际已加载safe-Core用例。这没有证明整个CFG模块或编译器到机器码的精化，更不支持绝对安全。见[Source原文](evidence/v33/hepta-dafd-source-original.log)、[Source主审](evidence/v33/hepta-dafd-source-root-review.json)、[Formal原文](evidence/v33/hepta-dafd-formal-original.log)、[Formal主审](evidence/v33/hepta-dafd-formal-root-review.json)。

[b384 Native151276066890](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49175535894/job/151276066890)第81步失败。57组／1448次观察涵盖1325不同ID；1447次通过、1次失败。失败为QualificationCampaignTests.test_two_campaigns_share_store_but_not_slot_and_reconnect_does_not_reexecute，所在组107项／445.163秒。qualification观察evaluation.planned_workload_complete=false，抛出“full u8 workload did not complete”；后6组被跳过。

原artifact16706519496，940,974,108 B，上传SHA256为3fc2d56ac0aeb5b0bd3ee675b45c3061227f2796e5a9710311c7cf659dcfcb2c。本页冻结时主审未读正文；根因待原evaluation／ledger。没有先归为偶发计时，没有增加10秒native／600秒总预算、删断言、缩减u8域或重跑覆盖。诊断已优先执行。[原失败日志](evidence/v33/hepta-b384-native-original.log)与[失败主审](evidence/v33/hepta-b384-native-failure-root-review.json)保留已观察与跳过范围。dafd必须独立取得终态。

## f121与完整f0的距离

原f121闭包为10函数／47块／360操作／4条CFG回边，要求有序readbuf／mutbuf和原effects14。新resource-module正在接合这一范围，采用独立HIARSC01／HRK1身份与完整类型向量。

已封存的kernel作者复用原CFG、loan origin join、并行边传参与操作语义；生成物92函数／1231块／6403操作，在原容量界内。13字节入口wrapper以RDI接16字节参数槽、RSI接u64结果，RAX为完成状态；独占和只读物理存储仍由独立owner建立。

当前是作者／生成检查点，尚非完整产品资格。参考VM编译原17,320 B f121 packet到旧2M ticks界后停止；没有改写为语义INVALID或抬界。接下来先在原受限进程中完成compile-only，再验cold、双区执行与循环。见[共享kernel计划](evidence/v33/f121-shared-kernel-plan.json)、[接口](evidence/v33/resource-module-kernel-interface.json)。

主审对原编译器87bcf08…另外做完整f0文本清单和图遍历：

| 前沿 | 原始事实 |
|---|---|
| 可达函数 | 125，全部函数均可达 |
| 块／操作／调用点 | 1470／8136／1849 |
| 原容量界剩余 | 3函数／66块／56操作 |
| 最大函数／块参数 | 9／14 |
| f0签名 | readbuf、mutbuf、mutbuf → u32 |
| 其余返回 | 124个函数为u64 |
| buffer.len／buffer.fill_range | 12处／5处 |
| 自调用 | 原f45直接尾自调用 |

原f45自调用前检查长度非零，再递减长度，调用结果立即返回。原selfhost已有严格尾调用的全参数暂存、资源双字搬移、声明入口跳转和独立深度控制；新resource profile目前拒绝自调用。后续应精确接入原规则，不能放开一般递归省掉验收。

这只是源码／图清单，不是新profile完整f0的执行证明。f121通过后，双mutbuf、u32、fill_range、尾调用、接近容量界的对象和整套自举仍需完成。[完整前沿](evidence/v33/original-full-f0-frontier.json)保存逐函数摘要及调用关系。

## NDU入口：实际条件仍未满足

只读执行确认本地CLI0.172.0-alpha.2有226个feature；原49必需名称均存在，但2个为removed。原public pilot的prepare返回1，未建计划或执行目录，没有更改旧合同让它通过。

主审完整读取官方固定提交3abf31016e5dce07567454292571151829135df0的19个文件，共1,245,146 B。源码及实际覆盖输出表明：

- 用户层unified_exec=false在没有managed pin时被归一化为true。所审shell注册函数有ShellTool=false返回门，但不能推出整个模型工具目录为空。
- skip_host_skill_discovery=true仅在没有contributor要求宿主技能时跳过快照。实际exec的app-server扩展安装HostSkillProvider；官方对应测试也保留此行为。
- 删除两个removed名称不等于满足公共输入隔离。managed、Guardian、sandbox、宿主扩展和登录配置均未改。
- 二进制摘要和官方源码身份已固定，但没有证明本地二进制由该源码可复现构建。

独立openai_chat.py不走CLI技能链，但其README所引用crossfile协调器和测试路径在当前树中缺失。环境仅检查到OPENAI_API_KEY未配置，未读取值；仓库也没有已核实的模型配置。ChatGPT CLI登录不能代替API授权。

正在另立一个明确版本的公共completion合同，先补离线边界，消除缺失协调器依赖；不能继承原pilot资格或把模拟响应当真实模型。当前实际模型调用0，未知token／费用不填成0，没有NDU净收益结论。见[本地主审](evidence/v33/ndu-cli-0172-root-review.json)、[精确CLI源码审阅](evidence/v33/ndu-cli-0172-source-peer.json)、[纯API路径审阅](evidence/v33/ndu-pure-completion-source-peer.json)。

## 继续工作的验收顺序

| 工作 | 完成条件 |
|---|---|
| 原CI失败 | 找原evaluation／ledger并修复原因；保留域、预算和旧失败；新提交独立通过 |
| dafd正式Native | 取得实际终态及一次原日志；未完成或失败不提升资格 |
| 双资源f121 | 完整作者、生成、CLI／资源接线；原十函数不改体；受限编译、cold、双区执行与循环通过 |
| 完整f0／整套Core | R/W/W、u32、fill_range、严格尾调用、容量、自举身份；继续关闭Python作者工具与服务依赖 |
| Agent／MCP | 明确profile发现、版本绑定、实际安装、执行、采用／回滚；compile-only不等于执行资格 |
| NDU模型实验 | 独立合同与离线边界通过，凭据及授权revision明确；配对记录正确率、成本与端到端收益 |
| 证明、平台、性能 | 实现精化与可信基础；同语义基准；实际设备ABI／系统接口，不从有限标量样本推断全应用 |

独立语言、直接机器码和有限自举已有实证，整套HIA原生闭环仍开放。形式化保证必须列明假设，汇编器不能承诺所有程序同时超过Rust／C++。完整论证保留在V32。本页未把全部blocker、最终分支收敛、部署或连续40小时完成记成已实现。
