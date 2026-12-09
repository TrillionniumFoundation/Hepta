# F5 Store10 单次 syscall 诊断：失败边界与可修复范围

本次完整 trace 已读回并核验。它能解释若干本次诊断的失败边界，尚不足以给前两次未跟踪的 native18 失败指定一个共同根因，也没有证明可以安全删除某项同步或来源验证。

## 身份与证据

本次诊断绑定公开 F5 `18fe607db5f0c0b0b1ff950c7115e5d15e282095`、tree `d7a247203c0a9237d73e170483f6de5a1235ad39`。原 Store10 仍为 10 个方法，测试入口的 3／15／90 秒以及生产初始化的 10 秒限制均未改动。新组件观察器上限为 300 秒，实际 176.910885 秒；方法结果为 5 OK、4 ERROR、1 FAIL。三份观察器 owner 均完整收束、ECHILD、无清理活动后代。它们与测试内部实际发出的 timeout kill 属于不同层次。

归档 `complete-originals-v1.tar.xz` 为 1,718,508 字节，SHA256 `fab1cffdb492ab8875baf18df50b4ee120ec2ff47af7627a5117dbe6050d909c`。15 份原件共 24,574,256 字节，另有一份 manifest；所有原件均核过完整字节、SHA256、Git blob。源、101 个安装产物及额外输入的前后图相等。

完整 `store10.strace` 为 18,979,864 字节，SHA256 `be6263924b59d0e45d47294db19b56a890bd1fb1c223c2aab1da36065be635fa`。全 141,825 行解析成 139,468 个 syscall 记录，无遗漏行或没有终态记录的 pending call。其中 101 条 exit/exit_group 按定义没有返回值，另外 4 条 syscall 在进程被杀时以 `?` 结束，不能把全部记录称为正常完成的 syscall。第一版解析器的 `complete_syscalls` 字段名称在新矩阵中已明确纠正。

## 五个未成功方法的实际边界

| 原方法 | 子进程及目录 | 原限制 | 本次实际观察 |
|---|---|---|---|
| `test_direct_native_cli` | PID 1952479；`tmp168jawqi` | 3 秒 | 此 PID 没有执行 fsync。最后一个选中 syscall 是成功向 stdout 写 480 字节；随后约 1.724383 秒至 SIGKILL，没有新的选中 syscall。该空档不能凭当前过滤集归因为 CPU、调度、某个未跟踪调用或 tracer 等待。 |
| `test_public_tools_with_no_sqlite_connection` | guard PID 1954114 的 initializer 1955495；`hia-agent-test-7u64ju8e/state` | 外层 90 秒、内部初始化 3 秒 | namespace 同步返回耗时 1.237084 秒，之后 anchor 的 fsync 尚未返回，内部 3000 ms poll 超时并杀 initializer。随后 guard 输出 traceback 并 exit 1；不是外层 90 秒超时。原 unittest 将 stderr tuple 截断，未伪造缺失文本。 |
| `test_public_worker_reopens_native_state_with_exact_replay` | initializer 1955815；`tmpvx7d7tos` | 3 秒 | 唯一已返回 fsync 为 2.166550 秒；随后有当前过滤集未解释的间隔，才进入打开 anchor 的调用。父 poll 对原 3000 ms 请求实际记录 4.645196 秒并触发 SIGKILL。不能把该间隔全部计为 fsync。 |
| `test_fresh_initialization_is_serialized_and_never_replaces_prior_data` | TID 1957400 启动 initializer 1957405；`tmp3xkruqgb/new` | 生产初始化 10 秒 | namespace、anchor 两次 fsync 分别返回 2.288211、4.833415 秒；进入下一次 fsync 时，父 poll 已到原 10 秒限制并杀子进程。另三个线程在同一 state directory claim 上等待约 12.99 秒。 |
| `test_public_worker_accepts_store_via_existing_helper_profile` | worker 1959732、Store child 1959801；`tmpo7jf6vb1/state` | 15 秒 | 父 poll 记录 15.074609 秒后杀 worker。worker 当时仍在等 Store 回复；Store child 此前有 1.234655、1.219931、2.263454 秒的 fsync，父被杀后完成已交付工作、读到 stdin EOF、exit 0，最终由观察器收尸。 |

**没有一个已返回、超过 3 秒的 fsync 属于上述失败的 3 秒受限子进程。** 全 trace 中超过 3 秒的两次已返回 fsync，分别属于 production 10 秒初始化 PID 1957405（4.833415 秒），以及已通过的 typed-records 方法中的 PID 1952939（3.500600 秒）。被杀时没有返回值的 fsync 单列为 entry→kill／death 区间，未冒充其返回耗时。

## 12.99 秒锁等待的性质

TID 1957401、1957403、1957404 由主 Python 进程以 `CLONE_THREAD` 建立，各自打开同一个 `tmp3xkruqgb/new` 目录，得到 FD 17、19、22，再调用 blocking `flock(..., LOCK_EX)`。这对应固定 `AgentStore._claim_state_directory`，原四线程测试正是要求初始化串行化。

先取得 claim 的 TID 1957400 在持锁期间等待 initializer 1957405 及其超时后的收尸。其他三个等待彼此重叠，不能相加成约 39 秒墙时，也不是 native Store 的 `LOCK_EX | LOCK_NB` 九秒等待循环。本次 initializer 自己的非阻塞锁只耗 6 微秒并成功。Runtime 代理已用完整原 trace 和同一源码独立确认这组映射。

## 当前不能直接改动的地方

1. **同步屏障。** 慢的两次 initializer fsync 对应不同的 namespace／anchor 对象；此 trace 没有证明哪一次重复或可以删除。任何合并或重排都需要保持当前 crash/recovery 与发布耐久性合同。
2. **初始化持锁区间。** 将 claim 提前释放会改变原四构造器串行化约束。现有等待是一个 initializer 及其收束的下游表现，未证实独立死锁。
3. **来源重复读取。** profile worker 的路径 open 统计为 1,665 次、783 个不同源码路径，部分路径多次读取。该计数只能证明出现过这些读取，不能证明跨独立调用缓存它们仍保持动态绑定、当前物理身份与末端验证语义。
4. **未覆盖的区间。** 过滤器没有记录所有 descriptor-only metadata、内存或调度调用；例如 adapter 存在 fchmod，而当前 trace 未捕获其独立耗时。因此直接调用最后空档、初始化 fsync 后的空档均保留为未分类。

目前没有充分证据支持立即实施一项能同时解释并修复五个边界的源码补丁。保持所有原 caps、guards、durability 和完整来源验证。若后续选择修复运行条件，应先核实际文件系统、存储路径和原环境契约；不能把移除 fsync、放宽超时、删除验证或连续重试当作修复。

详细绝对时间、原 trace 行号、PID/FD/openat/kill 记录和源码完整 pins 在同目录 `FAILURE-MATRIX.json`；原始行片段在 `SELECTED-ORIGINAL-LINES.txt`。两个早期 native18 的 FAILED 结果继续保留，本次分析没有新产品执行。
