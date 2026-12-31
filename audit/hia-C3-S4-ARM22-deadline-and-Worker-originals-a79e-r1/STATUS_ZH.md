# Core / Runtime 当前闭合状态

## 已固定的源码身份

Core 为 `d311f0179b122c96494b069c2f390804e805a217`，Runtime 生成入口为 `8b599f30f4438e64eca3b6c861c149d06e60a07d`。两者均已发布并核对完整 Git 身份。S4 仍是生成入口，实际生成后的 Runtime 子提交尚不存在，不能视为整套产品通过。

本目录保存本轮实际原件、两组修复候选及独立审查。证据分支的提交不修改上述产品 ref。

## 本轮完成的具体工作

### 优化证明报告的 deadline 修复候选

当前 C3 已实现 v8/v9 标量 CFG 和资源关系验证，SDK/CLI 也已接入。进一步审查发现：最终成功路径在报告序列化和完整 SMT 证据哈希之前检查 deadline，哈希完成后没有再检查，可能在原预算耗尽后仍返回 verified。

两叶窄补丁在完整证据封存后检查同一个 deadline。迟到结果删除旧摘要、恢复初始无资格 claims、撤销完成态资源关系字段，再封存为 timeout；版本、模型、求解器和原预算不变。原22个自然测试保留，增加2个方法，覆盖五类实际源码夹具、序列化/哈希的准点与越界边界、SDK/require_verified/两个原生构建入口的拒绝。该补丁已完整核对 C3 前像及正逆差异，尚未解析或执行，必须完成原测试与官方派生文件重生后才能进入发布组合。

### ARM SDK / CLI / Worker 中央路由候选

当前候选共22个手写文件，15个既有文件修改、7个新增，完整后像1291300字节。它显式选择 Linux AArch64 x19/x20 寄存器对象后端，保留独立机器计划、完整 Core 复验、边参数暂存、callee-save 与返回恢复、真实 ELF 对象及完整留存回执。Core 验证不授予 ARM ISA 证明或执行资格，Runtime provider 仍未配置。

审查修复了两个实际接点：新增测试的两处输入格式改为现有 hia-asm.v1；两个新 catalog 输出登记到官方刷新器的 DERIVED_DOCUMENTS，防止完整回放将它们判为范围外写入。派生刷新原50个测试保留，新增3个自然控制。所有权控制也从未知类型拒绝改为真实 buffer/owner.drop 正例及遗漏消费、二次消费、借用未结束释放的负例，21个路由方法名不变。

初始18叶安装中实际有16个Python文件通过AST解析，官方catalog作者在Python3.12.16下运行6.273920810000163秒、返回0；实际已见Mac旧catalog前后完整SHA相同。作者原始输出和最终全部生成后像尚未取回。当前21路由控制、70控制和新增3项派生域控制均未执行；上述观察不构成最终22叶候选的测试通过。

### sealed Worker 的原始 EACCES 记录

已读完原74成员外包和117成员内层artifact；root独立复核31份保留原件、1145181字节的完整SHA与CRC。原kernel日志在对应boot/窗口记录数值PID2804的AppArmor exec拒绝：unprivileged_userns、disconnected path、error=-13、/proc/self/fd/20。原子进程同时记录0500、四项seal、X_OK=true和memfd_noexec=0。

这比泛称“procfd权限错误”更具体，但原事件缺少kernel日志PID出生身份绑定，事后读取的加载策略和内核映像也不能冒充失败瞬间测量。原permission_cause_determined=false等字段原样保留。

现有connected-v2在明确选定的新release路径上使用与密封参考完整相等的普通连接inode，并检查EXEC-stop、实际映像、ETXTBSY和原安全上下文。实际执行inode本身没有F_SEAL_*，因此其成功不能改写旧sealed24失败。未选择release时仍是legacy，旧owner/key保留原协议。当前完整安装配置、真实业务、恢复与最终源码组合验证仍待执行。

### 已核清的历史修复

pending-v2未使用import和fixture README发布清单问题已在当前源码中保留修复，不再重复修改。四问题审件的38个源pin中，37个与S4相同；唯一旧factory已全文核验，明确仅作为R0aa基础约束。C3 registry完整字节也已与当前Runtime投影一致，但最终来源组合仍须由实际S4作者生成。

## 实际执行阻塞

云执行器在创建进程前返回HTTP502；本轮没有因此启动新项目测试，也没有取得可证明旧137退出原因的cgroup数据。局域网H原job状态读取返回tunnel_client_not_seen，原H5eee等作业未改key、未重启。GitHub的C3 source/native及S4 generate仍queued、runner为空、0steps。另一个R0aa+C1的Ubuntu22原组合已有7个runner在执行，其结果单独保留，不能拼成C3/S4通过。

完整原1944测试、优化窄补丁验证、S4的16个作者及119/195控制、最终同组合的cold/自举/formal/CLI/API/MCP、Mac和Android实际安装恢复均仍是未闭合项。本轮没有创建定时续研任务。

完整机器状态见 CURRENT_CLOSURE.json；各候选按索引中的完整前后像和顺序复原。所有未执行状态明确保留。
