# 单个服务的并发、撤回和进程恢复

两台 Linux 开发主机使用同一份 [Hepta 9628db1](https://github.com/TrillionniumFoundation/Hepta/tree/9628db1b819d5b7c1d2ea5fdb2836c347795802a) 和[各自冻结的 M3 安装](../unified)。A 为 release，B 为 dev。每一轮独立建立临时的本机回环传输和私有任务状态。运行 Rust MCP 子进程、官方 Worker 和只读 hia_read 请求。每项设置不同的 max_bytes，核对同一个 17,690 字节清单的不同前缀。重启只更换 stdio 服务进程，保留所属任务、安装、磁盘和操作系统。未执行产生的目标对象。

| 每台主机的轮次 | Runtime | 同轮动作 | 两台合计证据 |
| --- | --- | --- | --- |
| 1 | [dab7c2f](https://github.com/TrillionniumFoundation/hepta-runtime/commit/dab7c2f4d615133fbb17995a52e2c8f86f85060f) | 先发 1、4、8，重启后发 4、8、16 | 两次都在最后一组出现未知状态。此前各核验 25 次 |
| 2、3、4 | [8e7c3fc](https://github.com/TrillionniumFoundation/hepta-runtime/commit/8e7c3fc43bfe36c10a6e00a2216d83a548a6f4f4) | 同一并发序列，按进程限制四个 HIA 派发 | 六轮共 246 次完成，未观察到丢弃或新增未知状态 |
| 5，仅 B | 8e7c3fc | 首次尝试在 accepted 后立即重启 | HOLD。测试误要求业务终态也使用传输层请求号 |
| 6、7 | 8e7c3fc | 收到 16 个 accepted 后正常关闭，重启再取终态 | 64 个原任务，零新增任务，逐项绑定原始报告 |
| 8 | 8e7c3fc | 发 16 次，立即撤回最后 4 次 | 两轮 HOLD。8 个撤回参数在任务输入中全部出现 |
| 9、10 | [4334fd2](https://github.com/TrillionniumFoundation/hepta-runtime/commit/4334fd2a23041b5e565cfdca1a8bd82b140b857b) | 同样撤回，入场时处理取消令牌 | 16 个撤回参数均无相应持久任务。其余 48 项恢复。另核验 8 项初始化作业 |
| 11、12 | 4334fd2 | 收到 16 或 32 个 accepted 后强制结束本次 MCP 子进程 | 两台共 96 项重启后完成，零新增任务。首进程退出码 −9，第二进程 0 |

## 如何解读

第 1 轮两个独立回环 sshd 各记录三次 MaxStartups 丢弃。A、B 各有 1、3 个本地发起状态未知且无相应远端目录，其他 42、40 个任务退出码均为零。未用新键重放，未从成功重跑推论旧请求已知。没有把每条 sshd 丢弃日志匹配到唯一的 MCP 请求。

8e7c3fc 把派发信号量放在持久任务准入之前，工具和资源入口共用。4334fd2 增加排队取消，同时保留取得许可后原有的作业生命周期。信号量不跨进程，也不限制运行中任务总数。32 路实验中，按任务监督记录计算的重叠区间峰值为 A 26、B 24。没有直接测量 SSH 握手峰值。

第 9、10 轮没有记录明确取消回复。通知、日志和最终作业集合分别核对。独立复验器对默认明确拒绝模式保持严格要求，另用 --owner-evidence 检查原请求、参数、键、持久任务、退出证明、完整报告和分页内容。结论仅为本次撤回参数未建立对应持久任务。第 8 轮相反，两次都留下 18 个任务，包含 2 个初始化操作和 16 个页面请求。未观测已进入 Worker 后的抢占取消。生产请求、非幂等写、整机断电、跨机故障和真实设备网络仍需另测。

## 复验

```sh
python3 -I -B check.py
python3 -I -S -B controls.py | cmp - controls.json
```

第一条读取 23 次采样，18 次 PASS 和 5 次 HOLD。摘要只包含预定统计、版本、时间和摘要字段。原日志与任务目录留在私有环境。第二条仅检验独立计数器的合成对照。其结果不计入主机测量。

freeze.py 只还原测试程序的原始字节，按 SHA-256 检查完整性。参数依次为 original、limited、attempt、resume、cancel-old、cancel、abrupt、wide。attempt 仅保留错误断言用于审计。将选定驱动还原到源码树之外的独立文件。使用 --help 可查看各驱动的参数。

```sh
python3 -I -B freeze.py wide > "$FRESH/wide.py"
python3 -I -B "$FRESH/wide.py" --help
```

真机复验需操作者提供已有的私有 unified 安装、完整 Git 树、固定版本的开发二进制、原始 M3 报告和本机回环测试环境。每次新建 trial，禁止复用旧目录。extract.py 仅汇总已停止的轮次。另用 count.py 对相应私有 single-N 目录分别选择 resume、cancel-old、cancel --owner-evidence、abrupt-16 或 abrupt-32。原始操作键与主机配置均不在仓库。

[同参并发与去重](DEDUP.md) 另列第 13 轮。两台主机最初分别发送 16 个相同参数的请求，检查已受理后、中断恢复后和完成后的行为。这两轮与上表的不同参数实验分别计数。
