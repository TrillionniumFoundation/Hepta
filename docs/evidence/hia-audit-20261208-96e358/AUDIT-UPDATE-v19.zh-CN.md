# 第19次审计更新：保留实际失败，推进相同来源的完整闭环

本快照记录到同机旧102项诊断实际失败终态，以及后继Rust42首轮在Python路径身份准入失败为止。修复协议及后续运行另保留各自来源；本报告不把准备和部分步骤通过当成整链闭合。三个有限交付blocker仍开放，更强形式化保证、全Runtime原生替代和各平台发行另有明确范围。没有创建或恢复每小时续研任务，没有宣称已连续完成40小时或所有blocker闭合。

## 一、Hepta新完整来源已准备，但原生作者整轮仍失败

新来源9445文件、610833613字节，逻辑树e5da338f4c5338b5adf3a507424ff8db9cdff825。它在实际目录生成来源上加入最新安装布局修复、1926来源选择和回归控制。准备作业1a25c484735-e37d-244a1实际38.016314/900秒通过；宿主作业1a25c4d008a-e37d-244d1实际11项不同方法、零跳过、16.964959/300秒通过。原Git对象、固定输入及七个生成根均按各自边界完整检查。

原生作者1a25c52c6c6-e37d-24502运行两条实际命令：61次预生成调用6.752534秒，以及14项完整原生生成117.258708秒。54项source-builder方法完成，1926项来源合同与1925项Support输入已在生成器内部核到。然而外层在133.132118/1200秒拒绝未声明的来源变化，原状态为FAILED、退出1；两命令和两个末态owner均零kill并收束，并不覆盖缺失的完整来源末核。[完整原结果](integrated-source/coordinator-native-source-author-v1/AUTHOR.RESULT.json)；[作者步骤完整复核](integrated-source/coordinator-native-source-author-v1/AUTHOR-COMPLETE-REVIEW.json)

单独只读诊断1a25c59f10d-e37d-2454a在10.440905/180秒完成两次全来源读取，9445文件610849069字节，树cc1229bb49752c737343ed1910e0299656cbaaca，前后映射完整相等。没有项目import、子进程、来源写入或新增/删除来源。26处内容变化中，两处不在旧允许集合：当前Worker清单JSON与cold_report_admit.hepta。另有112处内容相同而物理身份改变，需要按原生成器写集逐项审计。此诊断只描述失败后的来源，不能补写成原作业在原门限内成功。[诊断结果](integrated-source/coordinator-native-source-author-v1/failure-observation-v1/RESULT.json)；[全部内容变化](integrated-source/coordinator-native-source-author-v1/failure-observation-v1/CHANGED.json)

下一步是精确的输出合同修复：绑定原生成器代码和实际检查回执，明确哪些路径可变化内容、哪些只能重写相同内容，其他所有来源保持完整约束。新观察器在新的独立来源运行，保留原失败。之后仍需最终来源冻结、原15阶段、匹配cold、原native18、完整发行及安装重建和Worker。

## 二、Runtime105确实超时，不能借旧102结果闭合

原105项作业1a25c37b829-e37d-24423使用原300秒功能门限。第一组实际282.408973秒，64项不同方法完成；第65项test_complete_successor_physical_projection_preserves_every_original_domain开始后被剩余预算终止。余下5项prepare、15项registry、20项history及完整bind_sources未完成，故105项中41项没有完成。stderr中已完成方法没有断言FAIL/ERROR，不代表未完成项可以视为通过。

整轮实际317.482034秒；完整选定来源末态映射虽相等，但已经晚于功能预算，固定协议与Python输入末核被跳过。组owner清理了1个仍活跃leader，三个owner最终均观察到ECHILD。原完整结果、12,067字节stderr、严格owner记录及79成员归档均保留。主审完整读取归档并核对全部78个manifest成员字节。[失败原件](runtime-controls105-functional-v1/RESULT.original.json)；[完整归档](runtime-controls105-functional-v1/RUNTIME105-FAILED-v1-ORIGINALS.tar.xz)；[归档复核](ROOT-CHECKPOINT-COMPLETE-REVIEW-v19.json)

静态调用路径发现至少52次新v6历史入口和至少104次新准备验证，此外旧v3深层读取仍保留。有限文件读取模型显示重复工作增加，但没有将它写成磁盘实测或单一因果结论。旧102通过是在另一Python构建/主机环境，必须做同机对照才能决定下一修复。[逐路径诊断](runtime-controls105-diagnosis-v2/DIAGNOSIS.zh-CN.md)

同机诊断保持旧102的完整70/15/17方法和源正文。纯数据准备1a25c5b4802-e37d-2455b实际31.849771/180秒通过：新投影3768文件163845202字节，3754路径保持当前相同正文、14路径恢复准确旧正文、14个v6新增路径省略；原目录和新目录完整前后映射相等，13份固定输入相等，两个owner零kill。实际仅冻结五个baseline字段及请求中的一个SHA，原300/h330、4 GiB、CPU200保持。功能诊断1a25c5db976-e37d-24573随后也在原300秒门限失败：65项完整OK，第66项test_source_relation_and_complete_new_members_cannot_be_substituted已开始但未完成。第65项即当前105停止方法，在这份旧来源本次完成。首组290.663182秒、开组剩余293.294994秒、实际等待290.291035秒；总302.415619秒。3768来源末核相等但晚于门限，协议/Python末核未完成；三个owner最终ECHILD，组内清理1个leader。没有开始registry15/history17，完整stderr无断言FAIL/ERROR/skipped。它不能替换原旧102通过或当前105失败，也不能支持用另一环境127秒旧组来单独归因v6。[准备原件](runtime-old102-same-host-diagnostic-v1/preparation/RESULT.original.json)；[实际冻结复核](runtime-old102-same-host-diagnostic-v1/actual/ROOT-ACTUAL-FREEZE-REVIEW.json)；[原始失败结果](runtime-old102-same-host-diagnostic-v1/functional/RESULT.original.json)；[全文与逐方法独立复核](runtime-old102-same-host-diagnostic-v1/functional/ROOT-ACTUAL-FAILED-REVIEW.json)

## 三、当前完整缓存通过，Rust42首轮在准入失败

当前Runtime完整来源为31012文件1226423159字节、tree ecab2a5a4237d5a309cf34b83d80635bdaf8b44a。固定public904加28项来源覆盖，尚未新建产品提交。独立数据profile3600秒加失败取证300秒，实际作业1a25c44df9a-e37d-24488通过791.155208秒。完整原缓存2871文件3202097663字节保留，两份独立副本完成；七次完整缓存遍历、两次完整来源读取和5742次逐文件fsync均保留，固定输入及最终来源封存相等，两个严格owner零kill。

这是warm输入准备通过。先前900+60秒准备失败、4 GiB产品OOM和历史UNKNOWN围栏均未改写。新Rust owner按21项×两种feature、locked/offline、all-targets、jobs=1、8 GiB、原1800+失败取证300秒固定，runner85378字节，实际baseline和请求已冻结并完整远端读回。旧102诊断终态后立即释放同一Desktop窗口，Rust42已按同一请求唯一启动为1a25c6316c6-e37d-245bd，request digest 4e04943a798581edc406c115f76380722d174cbdf666648f7c1a47380faae8ad。完整1400字节原启动回执保留。该作业已实际失败：首失败81.056433秒、总140.772152/1800秒，原因PATH executable differs: python3。启动器用了install/bin而既有preflight固定venv/bin，身份检查拒绝该解析结果；尚未准入缓存，具体编译/列举/测试均未开始，实际0/42。不能把这个结果描述成42项Rust测试失败，也不能删除身份检查来放行。[缓存原结果](runtime-v6-current-cache-v1/RESULT.original.json)；[实际Rust请求](runtime-v6-rust42-inputs-v1/REQUEST.json)；[唯一启动原件](runtime-v6-rust42-inputs-v1/LAUNCH.original.json)；[基线复核](runtime-v6-rust42-inputs-v1/ROOT-BASELINE-REVIEW.json)

41成员缓存/Rust准备检查点共82568字节，主审完整解包并核对40份原件的全文、SHA-256及Git blob。该归档不包含3.2GB缓存正文、两份3.2GB副本或12MB来源映射；对此只引用生产观察器的完整校验证据，不虚报主审下载范围。[检查点复核](runtime-v6-current-cache-v1/ROOT-CACHE-PASS-RUST42-READY-CHECKPOINT-REVIEW.json)


完整92752字节原结果与权威FAILED/exit1回执已独立读取，外层未超时。13条非产品命令返回0，16个严格owner均ECHILD、零kill；完整31,012来源、Git与目录前后相等，实际内存限额8GiB。取证另发现晚准入围栏6份输入导致before=39、after=33：共同33份及全部6工具相等，仍不能从原finite_input_and_tool_seals_unchanged=true推断39份完整末核。原结果不修改；新作者需验证既有venv别名、恢复准确PATH，并在全部输入准入之后对精确同一键域完成末核，继续保留原1800+300秒及8GiB/jobs1。[Rust原始结果](runtime-v6-rust42-functional-v1/RESULT.original.json)；[独立范围复核](runtime-v6-rust42-functional-v1/ROOT-ACTUAL-FAILED-REVIEW.json)

## 四、原问题的结论和剩余目标

HIA独立语言、直接机器码和有限Core自举的肯定结论保留。Agent可以主导有上下文的优化搜索，确定性的降低/布局/编码和独立验证仍然必要。MCP/tools应提供发现、上下文、候选、验证、发码、评价、采用与回滚全链。NDU宏观策略的真实任务净收益尚未证实，现有人工候选选择证据不能扩大解释。七份Lean模型114个定理及有限最终字节验证，不构成全实现、全输入、全环境的绝对安全保证；也没有全局超越Rust/C++或覆盖局域网所有设备本地执行的证据。[完整逐问判断](CURRENT-ANSWER.zh-CN.md)

本次没有用增加任意泛型或枚举来移动有限Core目标。三个当前有限交付blocker有明确门禁；全Runtime的100个未原生注册工具、各平台完整发行、实现精化和实际任务优化收益是保留的更大目标。当前总目标账本仍有这些范围，不能把“三个当前交付blocker”误写成所有原目标只剩三项。[完整目标](CURRENT-GOALS.json)；[历史与当前账本](BLOCKERS.json)
