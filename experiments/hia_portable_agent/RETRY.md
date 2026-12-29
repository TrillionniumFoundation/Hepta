# 将读写重试上限合入 x86-64 HIA 发射器

[上一轮对照](OWNER_STATUS.md)在相同的 Linux 调用模型下找出了一个差异。原 X 发射的程序收到 `-EINTR` 会一直重试，ARM64 在各阶段分别用完 8 次重试后以状态 4 退出。保留原始程序、两个证明和反例作为历史基线。本实验在新的 x86-64 候选中采用 ARM64 的有界约定。未改发布工具、系统配置或原 X。

[四处编辑](retry.inc)只改变 CLI 发射函数 f107。读入前和写出前分别发射 `MOV EBP,8`。系统调用刚返回时显式比较是否为 -4。其它结果跳过递减和重试分支。仅当相等时执行 `DEC EBP` 并以 `JNS` 判断是否继续。第九次中断使计数器从 0 变为 0xffffffff，再进入既有错误出口。成功的短传输不会补充次数。读入结束后调用 f0，写出阶段重新初始化计数。外层命令没有用 EBP 存储跨这两段存活的数据。

| 产物 | 字节数 | SHA-256 前 16 位 |
|---|---:|---|
| [输入源码](../hia_compact/README.md) bounded.hepta | 604,968 | 17648943c3add617 |
| 两端 HIA 编辑器生成的新源码 | 605,330 | 见实测 source |
| X 编译新源码得到 G0 | 809,239 | 6c97de2d0624d7d3 |
| G1、G2、G3 | 809,257 | 4bda0f496b59f000 |
| 运行于 ARM64 的 x86-64 交叉汇编器 | 786,432 | c94f118d1a69792b |

从 [借用版本](../../examples/hia_selfhost_capacity/borrowed/author.hepta)的 HIA 编辑器出发，只调整两个长度。先核对整份原文、编辑器模板和变更材料的身份。两个原生编辑器各自生成新源码，两次删去编辑请求最后一字节都应拒绝。独立参考同时核对旧版 f107 等于自举源码中的原函数。新版本多 8 条操作，发射的启动段从 542 字节延长到 560 字节。第一代的正文从 542 起与第二代从 560 起逐字节相同。独立检查器核对全部 21 个相对控制流目标和 ELF 长度。真正运行的后继版本都直接由 HIA 发射。

## 离线复验

使用 [X](LOOP_POLICY.md) 和 [ARM 编译器原文](OWNER_STATUS.md)的已有环境，另将 BOUNDED 指向 [短语法工具包](../hia_compact/kit/README.md) 中由 splice 对 borrowed.hepta 与 bounded.inc 生成的 x.x.hepta，或同身份的 bounded.hepta。不能直接用较早的同名实验文件。以下从当前目录执行。

```sh
set -eu
umask 077
D="$(mktemp -d)"
node replay_retry.cjs > "$D/retry-v8.json"
cmp "$D/retry-v8.json" retry-v8.json
python3 -IB retry_source.py "$X" "$BOUNDED" > "$D/retry-source.json"
python3 -IB prove_retry.py "$X" > "$D/retry-proof.json"
python3 -IB trial_retry.py "$X" "$BOUNDED" /usr/bin/qemu-aarch64 > "$D/retry-native.json"
```

- [源码核查](retry_source.py)使用固定 X 和 ARM 交叉工具生成候选及其摘要，先不运行候选。
- [解释重放](replay_retry.cjs)对旧、新 f107 应用受限 HIA 解释器。下层发射、取字段和修补分支函数使用显式模型。两阶段分别枚举 9,474,057 个返回值与预算组合，覆盖 -4095 至 1,048,577 和剩余 0 至 8。另检查中断之间有成功传输的 256 种排列。
- [独立检查](prove_retry.py)单独运行时仅检查从旧版推导的预期字节。[原生复核](trial_retry.py)以实际 HIA 产物重新做证明，要求新探针全部字节等于预期。22 个违例查询无解，6 个对照可满足，覆盖旧差异和两个阶段分别改动初始预算或中断码。两端均执行 26 组探针，含超长输入、正常传输、容量边界和无效请求。加上基线共 78 次。另重建四个工具，核验 248 组业务请求和 496 个最终文件，逐组拒绝改动文件末字节。本次未执行业务文件。
- 证明假设 Linux 用户态 ABI、系统调用保留 EBP、有效缓冲区及相同的传输返回序列。返回值为不超过请求长度的计数或普通负错误码。它检查一次传输的所有允许状态和重试时的进展，不保证内核返回、两台主机收到相同信号、全部用户程序安全或性能。没有向运行进程注入系统调用。ARM64 为 Linux QEMU 用户态，不代表手机实测。

## 两种主机上的角色重建

[角色回放](trial_retry_roles.py)核对 62 份原文、64 个角色、2,112 个函数。以原 X 和新的重试候选分别生成扁平代码与 ELF 对象，比较 v1、v2 和两种主机产物。原有递归选择仍须显式指定。全量重放调用如下。

```sh
python3 -IB trial_retry_roles.py "$X" "$BOUNDED" /usr/bin/qemu-aarch64 --jobs 2 > "$D/roles.json"
cmp "$D/roles.json" retry-roles.json
```

[实测](retry-roles.json)包含 992 次原生发射，对应 124 份不同产物。48 份未加标记和 48 份版本不符的请求按预期被拒。该次测试没有链接或执行角色产物，也没有启动服务。
