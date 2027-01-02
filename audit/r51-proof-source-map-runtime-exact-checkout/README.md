# R51：证明核验、source map 与 Runtime 精确源码生成

本记录绑定三个实际提交：Core `194cceec`、source map 测试提交 `37c99dd3`，以及固定配对 Core `43f93b15` 的 Runtime `b5ef09d2`。整套产品资格与主干收敛仍在推进。完整提交、源码树、原运行、字节数和内容摘要列在 MANIFEST.json。

## 实际发布与验证

| 项目 | 实际提交 | 本记录中的结果 |
| --- | --- | --- |
| Core 证明结果消费核验 | `194cceecd43263e59dbcc6ab018eaf705c5d2db9` | 原生成、相关源码/CLI/证明源码门成功；同 head 六项 formal 成功 |
| source map 候选 | `37c99dd3fcacce8b047c5881310be387fb480dae` | 11 叶与完整 7,505 文件树核对；纯元数据门 4/4；首次项目生成排队 |
| Runtime 生成子提交 | `b5ef09d2ce8d73d14fdb6d1fb3fc1bcd8424293b` | 原生成 16/16 步、27 命令成功；同提交配对身份门 6/6 成功 |

Runtime 子提交唯一父提交为 `ffcb70b875efc203fd1bbcb6e7b18950c98583c7`，实际 Core pin 为 `43f93b153cf2342e11b0e041eac1078a9b9d2107`。Core194 的结果独立保存。

## 证明结果与原形式化产物

Core 修复核验代理实际消费的完整证明义务：原函数与 CFG、调用次序、全部块和片段（含空的末尾片段）、实际参数及终结值顺序、修改前后资源计数。原求解器、语义模型、时间预算和拒绝路径保留。

[原生成 53268211423](https://github.com/TrillionniumFoundation/Hepta/actions/runs/53268211423) 完成原143作者、144项相关源码测试、28项CLI源码测试与24项证明消费者测试。whole409.706秒／2040秒，维护384.266秒／1800秒。完整103成员ZIP为14,366,608 B，原流、源码和工具前后记录、清理及CRC/SHA均已复核。

[Core194 formal 53270176455](https://github.com/TrillionniumFoundation/Hepta/actions/runs/53270176455) 的六个首次作业全部成功。六份原ZIP共106,789,514 B、6,072成员，分别保存一次；13份主报告绑定同一个194提交，487个唯一源码SHA逐项命中实际源码。对应原60秒case/kernel与900秒whole预算保留。每个报告的模型范围、有限观察和实现信任边界完整保留；201个选定heap定理与137个抽象模型定理存在重叠，不能直接相加。

Core194编译器对象服务13/13通过。记录时source72/78、native37/145仍在原运行中；未写成最终成功。

## source map 与模块错误顺序

五个源码文件修复早期composite声明与returned-loan拒绝的真实源位置，并保留相关返回／参数借用位置。位置绑定实际原始对象和字段。模块签名的首个错误按 `params → results → effects → return_loans` 固定顺序选择。

新入口保留原143作者、四个完整相关模块、28 CLI source、24 proof source与原69项CLI发现。在原维护预算内追加完整69项source-map源码门和两个模块的91项发现；22项native测试保留在实际native CI。

纯元数据门实际4/4通过，包含37个负子项；外层1.431秒，原180秒资格预算、3秒清理，确认ECHILD。34个输入文件和92个已加载工具文件的完整原记录前后相同。这一结果验证生成证据的核验入口；69项source和22项native的实际资格待新提交自己的运行。冻结seed的首次Cloud143为 [53272372392](https://github.com/TrillionniumFoundation/Hepta/actions/runs/53272372392)。

## Runtime 原失败与本次源码闭合

旧bcb9内层源码阶段完成，但外层15分钟作业被取消。原122成员ZIP、完整失败记录与公开分块原件保留。

本轮获取精确且完整的所需历史集合，保留浅边界检查、祖先验证、三个180秒owner、3秒清理和570秒总预算。[53269189291](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/53269189291) 原作业16/16步骤成功，whole216.458秒；三个owner分别28.717、28.520、145.866秒。27条命令均成功，完整记录包括520项外层源码测试、16项嵌套历史测试、21项环境控制与19项原非verbose祖先测试。后者没有逐项ID，保留这一事实。

生成树为12,533文件、496,997,881 B。21个物理输出中20个内容改变，README同字节重写；五个平台／Worker工作流仅更新已有Core pin。新子提交的配对身份检查通过，完整产品矩阵与三条Rust检查仍在首次运行中。[产品运行](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/53271436414) · [Rust运行](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/53271436369)

## 主干收敛与剩余实际门

Core main读取为 `cc5541adf0df073aec3aee7b365f927320466792`。它与194从真实共同祖先 `d5d9b688768c22c5e19cb7756da96386085afb51` 分叉：main方向35提交、25路径增量，194方向41提交。main的JSON源位置接口、MCP选择绑定与调用证明等独立成果正在做完整三方审查。Runtime main `837d0b1b78c1230b6953dcc6a35a738799961df7` 已是b5ef祖先，没有额外main侧增量。

仍需闭合：Core实际合并树的完整生成和资格；最终同一Core/Runtime产品组合；source-map69源码和22native；ARM producer与Mac消费者；物理Mac缺失的原1534字节尾部；停止owner的原operation身份；Android当前源真机执行；完整sealed Worker；通用语言与后端证明覆盖；多工作负载同预算的NDU净收益。

实际连接器还存在客户端schema差异：服务端12工具／5导入格式，客户端11工具／2格式，缺少 `hia_slot_status`。可用插件管理接口没有刷新此客户端schema的操作，状态保持open。

## 原件组织

MANIFEST.json逐一列出完整字节数、SHA256与Git blob。Core原证据树原样纳入 `core194/cloud143_git_originals`，含99份原件与314编码块；ZIP另外4份publisher原件在完整ZIP及公共handoff保留。Runtime125成员原ZIP可用公开分块按原offset还原。

元数据reader的原失败、修正后的完整代码与实际输出均保留。输出截断、JSON展示整数精度与原件状态字段差异按读取问题记录；原项目产物与原失败状态保持不变。本记录没有创建定时任务，没有宣称连续运行40小时或全部blocker闭合。
