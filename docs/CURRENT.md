# 当前 HIA 审计与持续实现

本页对应 [V38 架构、机器码、自举与 Agent 接入审计](audit/HIA_ARCHITECTURE_DECISIONS_V38_ZH.md)。**整体仍为 OPEN。** 已有独立语言语义、直接机器码、限定自举和实际 Agent 接口证据；完整新 f0 执行、整套宿主退役、全语言证明与所有设备交付仍未全部完成。

## 最新已发布结果

| 提交 | 实际结果与范围 |
| --- | --- |
| [Hepta f6332781](https://github.com/TrillionniumFoundation/Hepta/commit/f633278170d7c82d09fd13548fdad017cc6827f7) | 复用同次workspace构造的不可变wire，增加严格ASCII有界计数；以c660为唯一父，7文件／19hunks，3394文件／92314097 B。Source12及13正式阶段通过，自己的正式Source955与Formal152已通过；Native仍在运行，cold及后续metadata不替代终态原件。 |
| [Hepta c6604cfd](https://github.com/TrillionniumFoundation/Hepta/commit/c6604cfdb3e7007b29b52c7f2998288e50034783) | 修复compiler/CFG存储命名空间不交；3文件/5hunks，3394文件、92306648 B。旧CFG字节及生命周期检查不变。真实共享数据映射Source1和7命令全部通过，自己的Source955、Formal152通过；自己的cold180.204207527秒超时。原2秒与当前完整执行资格仍开放。 |
| [Hepta 7db65ac5](https://github.com/TrillionniumFoundation/Hepta/commit/7db65ac526edbeb1a30720551b4212eb98ac0c8d) | 主线167与b5修复合流；3394文件、92299655 B。相对b5为32路径/102个hunk。完整源本地Source47、两个原检查和两轮10条正式生成全部通过；正式Source955、Formal152通过。自己的Native cold在180秒内未完成，实际被回收；失败继续定位。 |
| [Hepta b5bf60f7](https://github.com/TrillionniumFoundation/Hepta/commit/b5bf60f7b7e693f66871ab79d481cb07221db2b9) | 用正式生成器修复journal目录指纹；正式Source955、Formal152成功；自己的完整Native原日志现为1630次执行/1507唯一方法通过，cold11/11、language1242、keyword5163分别成立。 |
| [Runtime d83590fe](https://github.com/TrillionniumFoundation/hepta-runtime/commit/d83590fe004b587a3470aeadba7cf63040fea5d8) | 两父为3266+a8c；9431文件、388334804 B。合入已核主线，保留选择器修改，修复三份配对metadata并发布7个固定full-f0 Actions文件。自己的正式Rust CI已成功：all-features 2790通过／46 skip，no-default 2745通过／34 skip，合计5535次通过观测、2792唯一(binary,id)。full-f0真实失败：公开编译/链接已完成，第一个小输入的原owned adapter触发2秒超时，完整输入未获执行资格。 |
| [Hepta 1c2ab84b](https://github.com/TrillionniumFoundation/Hepta/commit/1c2ab84be0e53369f4f09b26d4eaab7f8da43315) | 既有producer基线正式Source935、Formal152、Native1630次执行/1507唯一方法成功；新Discovery6/Producer7的独立覆盖另有原件，旧成功不转授新源码。 |
| [Runtime a8c4a0c4](https://github.com/TrillionniumFoundation/hepta-runtime/commit/a8c4a0c419623ff396a00c73517246a913771935) | 原Rust CI的2790个唯一方法中2785通过、5失败，末尾46 skip；五个失败指向陈旧catalog/contract投影。d835自己的正式Rust CI随后成功，原失败仍按本提交保留。 |
| [Runtime 45993df3](https://github.com/TrillionniumFoundation/hepta-runtime/commit/45993df3aed711fdc41f6a0cf0954209ca7889b5) | 固定旧环境ZIP仅做字节处理；81原件、80 RUNPATH候选与1不变ET_REL已保全。退出2，依赖/运行资格仍开放，复制Python未执行。 |

发布修改的实际commit、ordered parents、完整tree、变更正文与ref均已回读。现有产品分支继续推进，没有用这些分支覆盖两个main。[证据索引](audit/evidence/v38/index.json)、[Source47发布](audit/evidence/v38/source47-publication.json)、[Runtime发布](audit/evidence/v38/runtime-fullf0-publication.json)

## 已核主线与源码身份

Hepta主线167的旧正式Source842、Formal152、Native1622次执行/1499唯一方法成功；其兼容修改现已进入7db。活跃编译器469038 B、125函数、1475块、8190操作；历史466227 B、125函数、1470块、8136操作保持独立fixture。bootstrap生成体严格小于8192的条件没有放宽；通用Core verifier也没有被错误描述为这个特定bootstrap容量限制。

Runtime前一已核主线为 [3266cf2b](https://github.com/TrillionniumFoundation/hepta-runtime/commit/3266cf2b693086d57524f9ff74bc19bcbece9451)。9424文件完整Git图已核；相对6d35有58条路径差异（57新增、1修改），与本次16项任务修改及385项metadata输入不重叠。仓库已有stage2组合，indexed decoder同预算重放398/398已闭合；组件作者计数不冒充本线程新执行。固定Hepta09开发编译器绑定、公开路由/生产激活/整套旧栈退役false继续保留。[3266范围复核](audit/evidence/v38/runtime-main3266-scope-review.json)

## 后续验证与当前主线

[Runtime f08b4459](https://github.com/TrillionniumFoundation/hepta-runtime/commit/f08b445998eb23c53b8ae6155ff2ab9d399dd772)固定f633和两个独立oracle，保持原2／20／180+3秒界。其正式Source12步骤metadata成功，compile／owned步骤exit1；已读原日志，重定向的子阶段原件待从归档读取，不直接沿用旧2秒失败归因。本地启用稿Source12在环境离线后终态UNKNOWN，未转签通过。[CI68](audit/evidence/v38/ci68-f633-historical-root-review.json)、[本地观察](audit/evidence/v38/historical-f633-local-unknown-index.json)

当前Runtime main为afa46b43，9594文件、402403112 B完整树已核。9601文件的afa+d835合流作者稿已完成22路径／113hunks静态核对，补齐profile互斥、target绑定及Resource／ARM失败worker记录。REA ledger仍stale，正式生成与实际回归未执行。[主线审阅](audit/evidence/v38/runtime-main-afa-static-review.md)、[候选](audit/evidence/v38/runtime-afa-d835-candidate-index.json)、[独立peer](audit/evidence/v38/runtime-afa-d835-independent-peer.json)

f633无profiler观察得到8项Source成功和2.714748295秒的带诊断前缀；三次Core内部decode累计1.218250126秒、workspace wire0.472298068秒。时间嵌套，不能相加或转成正式2秒结论。Root已核25公开正文和原child／40事件，私有包成员逐项复核仍待完成。[原child](audit/evidence/v38/prefix-f633-child-original.json)、[Root范围](audit/evidence/v38/prefix-f633-root-scope-review.json)

checked-data复用已形成6文件／11hunks候选及独立peer，仍保留三次完整Core准入、公共递归和selected decoder快照。Source15及正式双轮尚未启动，正在准备hosted验证，未进入最终产品分支。[作者稿](audit/evidence/v38/checked-data-author-index.json)、[未启动观察](audit/evidence/v38/checked-data-local-not-started.json)

## 已关闭的具体缺口

1. **journal派生身份不一致。** bba原Source/Native失败已保留；b5只用正式生成流程修复，随后Source955成功。
2. **主线兼容、请求内复用与最终派生文件未在同一源码上验证。** 7db的47项本地Source与16条命令均exit0，四组原始stderr、所有流和外层结果闭合；两轮最终图一致，1195项源码authority全部对应。原Source35三轮失败/部分结果没有被改写。
3. **Runtime配对metadata陈旧。** 三份文件实际重生，Source11通过；只改变五个REA来源字段，229份既有qualification/snapshot不变，新资格没有虚增。
4. **旧私有捕获字节缺失。** journal59的已捕获字节已精确恢复，并与Source61分别保存；Root完整校验120条内部记录。Runtime Source9的17份私人原件及Runtime失败ZIP另已保存并完整回读。原临时inode与公开投影的区别保留。

5. **compiler与CFG资源命名空间不相容。** c660独立构造器接受compiler名称，旧CFG保持原字节；Source1真实读写与拒绝边界通过，42原记录和完整源图已核。此修复不等于原2秒超时已消失。

6. **同次workspace已编码wire的重复计算。** f633增加原构造器的immutable-wire返回路径，旧两值API保留；三次独立Core admission、全部125函数源片段及完整wire比对保留。实际Source12及13阶段通过，59份原记录、32个唯一正文和完整最终源图已核。[发布](audit/evidence/v38/wire-ascii-publication.json)、[完整复核](audit/evidence/v38/wire-ascii-complete-root-review.json)

## 成本观察与边界

一次有序对照使用同一1161321 B原始workspace，两个新child各做唯一首次编码，输出均逐字相等。

| R2观察 | c660 | f633相同内容树 |
|---|---:|---:|
| 首次bounded_json_wire wall | 349.924866 ms | 340.134509 ms |
| 同次编码CPU | 349.381491 ms | 339.747723 ms |
| 完整child wall | 1.156632007 s | 1.182663235 s |

编码少约9.8 ms，完整child多约26.0 ms；这次观察没有证明净提速或原2秒执行资格。它只测编码，没有调用新immutable-wire API；源码身份校验预先读取文件，因此不称冷文件缓存实验。Root独立核37份原文件的9189392字节、marker／terminal／result／outer关系及前后身份，两个child rc0、空stderr、完整清理及ECHILD均成立。[完整成本复核](audit/evidence/v38/bounded-json-cost-r2-root-review.json)

R1排序假设在任何child启动前失败，0成本调用；R2只修正该方法假设。更早7db profiler诊断outer137原因未知，B最终结果与原A profile全字节缺失；旧ASCII Source9捕获缺件也保留原边界，后续结果不补写历史原件。[R1记录](audit/evidence/v38/wire-cost-R1-failure-capsule.json)、[旧137范围](audit/evidence/v38/diagnostic-7db-outer137-root-review.json)

## 正在关闭的阻塞

| 阻塞 | 证据与下一动作 |
| --- | --- |
| 当前cold与完整Source／Native资格 | 7db和c660的cold180原失败保留；c660阶段对比已定位33份完整报告及最后封口缺失。f633自己的cold步骤metadata已成功，仍需终态完整原日志及实际报告，才能更新本提交资格。 |
| Runtime full-f0小输入的adapter2秒超时 | 原owner超时、cleanup complete及ECHILD；空流和父entry计数0不证明机器目标未进入。分离启动、前置检查与执行成本，保持原资格边界。 |
| 新源码的active/historical oracle身份 | 旧7db后继Source12结果保留；新方法已重绑实际f633，38必需源pin和9431文件候选树已核，默认禁用稿自己的Source12与27原文件已核。五开关启用为f08b后，正式Source12步骤metadata成功，compile／owned步骤exit1，具体归档原因待读。须以fresh B3分别核活跃固定点和历史完整oracle，再取得自己的Native资格。 |
| 固定源码配对MCP与完整f0 | d835自己的正式Rust门已通过；MCP及完整f0仍需固定源码、fresh代际、两输入与原2／20／180+3秒条件自己的实际结果。 |
| 完整宿主退役、实现证明、NDU净收益与逐设备交付 | 每个职责与目标分别取得真实调用、故障对照、精化证明或同条件性能结果；保留公开边界。 |

已请求68个不同作业的原日志，同一原日志不重复请求。失败、后继修改和不同源码的成功分别保留。完整语言判断、Agent分工、NDU、安全、性能与平台矩阵见 [V38报告](audit/HIA_ARCHITECTURE_DECISIONS_V38_ZH.md)。
