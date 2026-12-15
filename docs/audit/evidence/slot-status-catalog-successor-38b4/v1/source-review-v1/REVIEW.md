# `hia_slot_status`：持久原观察、独立十二工具目录候选

## 当前结论

已经形成两个真实 Git 源码候选并完整回读父提交、整树和全部新增 blob。它们是 **UNQUALIFIED 源码候选**，没有设置分支、触发 CI、安装或部署。

| 仓库 | 源码提交 | 父提交 | 完整树 | 文件 / 字节 | 改动 |
|---|---|---|---|---:|---:|
| Hepta | `a0bc057e1af3625e94988879a1fa98299c7e3b83` | `1c4823c96d1223ced35020124fc4467e92bdf9c5` | `813e6ad111ad4fb44afe9cd30f4194498b93def3` | 11344 / 722088880 | 12 路径 |
| hepta-runtime | `3e4122895bb35f4453707aabde9576728232521a` | `f9dfe4f4b7ddebe0f715c051b0a1dac31316fbf9` | `5b8598fed7ada505ff61d764a7dcdb8adf2040a1` | 9753 / 407153214 | 14 路径 |

两个正常 JSON catalog 作者与其数据契约控制已实际运行；Runtime 原 15 个 catalog 控制全部通过、零 skip。七个新增 Rust 控制尚未执行，六个修改的 Rust 文件尚未运行标准 rustfmt 或编译。没有执行 HIA schema/journal 作者、原生 Worker 或安装 fixture。完整路径和每项 Git/SHA256/字节数在 `PUBLIC_SOURCE_BLOBS.json`，具体差分及逆变换在 `SOURCE_CODE.diff`、`SOURCE.diff` 与 `STATIC.json`。

## 实际调用关系

`server.rs` 将新工具交给既有 `dispatch_hia`，沿用 owner authority、输入验证及 provider。新输入只有 `catalog_sha256`、`observation_id`、`target_slot`；调用者不能指定 host、helper 路径、context 或 CAS 期望值。

Runtime 从工具名与 `observation_id` 生成既有 `hia-agent-` 格式的持久 owner key。完整 payload、profile 和代码身份仍在原请求摘要中；它们不进入这层 key，目的是令同 ID 的改变重试与原请求发生冲突，不能偷偷分配另一 owner。`execute` 在读取新的选择清单之前寻找原 owner，原 `observe_frozen`、原参数装配与原 UNKNOWN 恢复正文不变。

Hepta reference journal 和真正 native journal 都对这个工具使用 `observation_id`；原十一工具仍使用原 request-key 规则。新工具编号 12，旧 resource alias 在新 journal 配对中编号 13。原 adopt/rollback 编号 10/11 和 atomic 判定完全保持。旧的 journal/schema 映像不能当作新目录的生成产物，后续必须正常生成并验证这一编号接点。

服务处理器拒绝缺少已选择 native slot ledger 的情况。它在既有 store transaction 中调用原 `inspect_slot`，继而使用原 native ledger snapshot/opcode 2。这里观察的是 Agent artifact slot，不是控制器安装 Worker 的 release selector。它不进行 artifact adopt、rollback、执行或退役；外围 Worker job 的安装版本 lease 生命周期仍照原流程运行。

## 新观察与重取如何区分

成功 Worker 报告包含原 `observation_id`、slot、generation、epoch、active artifact、context、lease 数量，并固定 `snapshot_is_adoption_authority=false`。原始 delivery 是 `worker_observation`，`observation_operation=null`。

Worker journal 若返回已经保存的成功快照，只在本次解码副本上标记 `snapshot_replayed=true`，不会覆盖持久原报告。身份检查要求原 observation ID、slot、权威标志和原 Worker delivery 全部吻合。

Runtime 完整验证原报告后，增加原操作身份。只有实际 native admission 返回严格布尔 `reused:false`，且 host、job、idempotency key、完整 request digest 都与刚保存的 owner 相符，同时 Worker 没有 replay，才给 `new_observation`。已有 owner 或 Worker replay 给 `original_observation`。缺少真实 reuse 字段继续 UNKNOWN；先前不存在、时间戳或进程成功本身都不是新观察证明。

新 observation ID 表示另一次明确观察；它不是恢复旧 UNKNOWN 的手段。原 UNKNOWN 保持同一 owner/key/操作，不自动重放。观察结果也不能替代 adopt/rollback 对 generation 与 epoch 的原 CAS。

## 旧目录域保留

原 ecba Extended 与 5fa native-C703 catalog 全字节作为两个独立 retained 文件保留。它们仅由已经存在的完整 owner 的精确 digest 选择，均严格 11 个工具，不接纳 `hia_slot_status`。既有 ef881 retained 域继续单独保留，未扩大其 Typed 能力。

新 Extended catalog 为 `4347678d9b2987a0f78556fa63d9a9f4a6a4440cbb3e73fb5305a29636bd93c9`，新 C703 为 `b3719dd074a659a0e1be76eaa244ef770437e7d83c6b14977e236b3267bf1c87`。从每个新 catalog 删除最后一个新工具后，完整 JSON 字节精确还原各自旧目录；不只是结构相等。原十一工具的输入、输出、描述和非工具元数据均保持。

retained owner 的观察不取得新 helper 或 terminal-consumer authority，因此这不是旧 release 退役链已经全部关闭的声明。新 current schema、journal、Worker 映像及普通 Runtime 配对必须分别有真实资格。

## 已执行数据控制及范围

`catalog-authors-v1` 保留初次两个直接 JSON 作者原件；`catalog-controls-v1` 保留正式 profile wrapper、两个 deploy 冻结器和原 15 个 catalog 测试。两 profile 分别完成 12 工具 / 24 schema；Extended 278 项、C703 138 项 schema checks 均通过。控制覆盖 observation ID 类型/长度、额外 host/path/request_key/CAS 字段拒绝、快照权威 false、布尔与整数区分，以及 Worker/new/original delivery 与 operation 的闭合关系。

随后文档澄清 Agent slot lease 与外围 Worker release lease 的不同。`catalog-document-refresh-v1` 保存两个正常作者再次生成的原件；catalog/profile 字节完全不变，schema report 只改变真实 `document_sha256`。没有把此数据作者记录称为原生执行。

这些调用在只含所需固定输入的独占目录完成，记录了该目录输入的前后字节；不声称它们实测了完整 11344 / 9753 源树的所有代码。完整 Git 树的验证是另一次纯数据 Merkle 与逐 entry 回读。

`STATIC.json` 还核了服务全部改动的完整逆变换，以及七个原 slot/CAS 方法逐字不变；native journal bridge、journal 作者、两个 catalog 作者完整逆回原源。Rust 原 `process_params`、`validate_report_with_contract`、`observe_frozen`、`mutation_owner_key` 正文逐字保持。

## 剩余真实门

1. 标准 Rust 1.95 rustfmt 产生可回读的六文件后继；随后原四模式 helper contract 门实际执行七个新控制及所有原选择的测试，原 45 分钟 / threads 1 / retries 0 不变。
2. 完整固定源的正常 schema 与 journal 作者生成；记录实际函数、blocks、ops、SSA 与原 native 容量准入，保留旧十一工具字节比较。不得手填 HIA 或 hash。
3. 保持新 journal role 12、旧 alias 新编号 13、原 adopt/rollback 10/11 的真实正常调用路径，检查原工具不会错接。
4. 在形成相同真实生成源、正常 source mapping 与 contract 后，才运行对应配对的原完整门。当前 audited workflow 固定旧 `58062c5...`，其十一工具资格不能转给本候选。

没有提升限额、修改原 CAS、执行新的安装 fixture、改变 live catalog61325 部署，或将历史成功迁移为本次产品资格。
