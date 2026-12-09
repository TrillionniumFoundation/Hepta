# Runtime typed-v3 Rust 合同组件 v4

本轮是固定 Runtime 767 私有 HEAD 上四份已审正文的独立 Rust 组件。两 feature 模式均运行原19个完整方法，预期38次实际执行；筛选器与完整binary/list/result双向核保持。它不授完整source-binding、原600/release/native、Worker或外部MCP资格。

## 既有尝试与实际输入

v1和v2的4GiB内存终止原件保留。v3只收到launch_unknown；随后原job目录和OUT缺失。对receipt精确unit的只读systemctl显示not-found/inactive/dead、MainPID0、无cgroup/InvocationID，从原launch起的该unit和匹配kernel日志为空。此观察只界定当前已知unit，不证明从未执行，v3标记UNKNOWN_EVIDENCE_LOST，不赋成功或产品失败。

v4前的独立输入作业1a25adf9706-e37d-22fff真实succeeded0。49952字节原报告SHA256 a71e2f6454f92663cdca01eeefc87cac513fae0cb2a76ed8537b0ce56546a11a，完整30976路径/1222403170字节与原新物理map逐文件核齐，前后全source/目录/Git及有限tool/config相同；13非产品命令与16次严格owner均闭合。没有编译或执行Rust方法。

新owner外部pin固定该实际报告，要求其原job范围、原600数据上限、完整source和有限inputs/tools全部闭合。启动时再核v3精确unit不活且旧OUT未出现；当前完整输入还会按原组件再次读取。任何不满足都拒绝产品阶段。此预检查不取代本轮末端源核验。

## 固定执行条件

- 独立新OUT、两独立fresh target与私有短TMP；不复用v1/v2部分target。
- CARGO_BUILD_JOBS=1，Cargo原jobserver条件保持；CPU200、MemoryMax4294967296不变。
- 原成功预算1800秒包括末核；首次失败后唯一300秒只做回收和取证；监督2130秒。
- 两feature全19方法、无retry、原完整collection与testbinary/source/实际ID核验保持。
- 全非main定义逐字等v3；从实际product for-loop至文件结尾（含v2修复后的finally）逐字等v3。
- 七末端domain顺序独立尝试；某domain内部首个输入错误仍会停止该domain剩余成员，不能声称失败后每个成员都必然读完。
- 历史SIGINT/SIGTERM只允许失败取证继续，仍永久记录失败；SIGKILL可能中断最佳努力的证据收束。

本轮只更输出/key、历史未知记录，以及严格绑定已完成的独立输入检查。没有扩大内存、产品时限、方法分母或放松任何成功条件。未来真实Worker/传输与完整来源继任仍按各自新身份执行，不能继承本组件资格。
