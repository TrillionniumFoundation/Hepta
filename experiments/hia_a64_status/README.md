# 统一 Linux 程序长度与错误码

[全量显式程序回放](../hia_a64_driver/execution.json)中的 bounded 与 wide 需要 3 MiB 工作区。默认入口仅提供 1 MiB，两个程序都返回 0xfffffffe。旧 ARM64 启动段把它报告为 2，x86-64 为 3。这里选择与 x86-64 一致的约定。没有增大这两个程序的工作区。

| f0 的 u32 返回值 | 动作 |
|---|---|
| 0 | 正常退出 |
| 1 至 1,048,576 | 向标准输出写入指定长度 |
| 1,048,577 至 4,294,967,294 | 容量超限，退出 3 |
| 4,294,967,295 | 无效请求，退出 2 |

[新汇编器](status.hepta)首次由原版产生，G0 仍带旧启动代码。G1、G2 和 G3 的完整映像一致。启动代码延长了 20 字节。[检查器](prove.py)直接解释 ELF 的 AArch64 指令，从 f0 返回开始，到写出循环或进程退出为止。它按 u32 零扩展假设穷尽四条分支，要求每条分支可达、违反约定不可满足，并检查没有遗漏和重叠。对照旧版本保留了一个超长结果的可满足见证。该结论不覆盖调用前的逻辑、系统调用实现、全部类型或源程序自身的正确性。

[复验](confirm.json)重编先前 109 份 ARM64 程序。每份文件仅允许启动段的字节变化，再重放所有 463 对输入。8 次容量错误都恢复为 3，其余结果逐项不变。另有 10 对无输出的陷阱在 x86-64 为 SIGILL、在 ARM64 为 86。保留两端的原始状态，不能把任意 SIGILL 当作合法的 HIA 陷阱。

## 复验命令

沿用[前一版本](../hia_a64_driver/README.md)的变量和目录。

```sh
set -eu
ulimit -c 0
D=experiments/hia_a64_status
"$P" -IB "$D/status_source.py" > "$O/source.hepta"
cmp "$O/source.hepta" "$D/status.hepta"
mkdir "$O/status"
sha=c12249539353ba935455b728b2e0155fff3e0acd2177cab8c71ad832e3faed95
for i in 0 1 2 3
do
    test "$(sha256sum < "$A" | cut -d' ' -f1)" = "$sha"
    T="$O/status/stage$i"
    timeout 90 env -i PATH= "$Q" "$A" < "$D/status.hepta" > "$T"
    chmod 500 "$T"
    A="$T"
    sha=e59417af2455d5f5164eef1b4202a401eff5dae67e0289fd31504bf51505d466
    if test "$i" = 0; then sha=f2f4cdaa04dc65e5bbba80d597d61ce58c4143c72cd3016feceead9bfd38699c; fi
done
cmp "$O/status/stage1" "$A"
"$P" -IB "$D/prove.py" "$O/status" > "$O/proof.json"
cmp "$D/proof.json" "$O/proof.json"
"$P" -IB "$D/confirm.py" "$Q" "$A" "$O/images" "$O/eight" > "$O/confirm.json"
cmp "$D/confirm.json" "$O/confirm.json"
```

## 按新快照检查发射与自编译

[固定提交 63cf769](../hia_agent_audit/inventory-63cf769.json)包含 545 份 HIA。56 份 JSON 独立统计。[另外 489 份](refresh.json)全部检查了两端的输出。471 份两端都直接接收。ARM64 需 14 次显式私有模式，x86-64 需 10 次借用入口、5 次导出选择与 3 次 HBR1 入口选择。同一份源码可有多个输出。x86-64 合计 118 个可执行文件、347 个裸映像及 32 个对象。ARM64 有 466 个可执行文件和 23 个对象。仅将 ARM64 的已知启动段还原到上一版，原 480 份的两端产物记录完整摘要与上轮一致。

[新增程序运行结果](added.json)覆盖 9 份源码的 14 对请求。五个后端各自编译 toggle 和自己，两个宿主产生的完整结果都和参考一致。四份历史版本按当时的启动段比较，status 原样自编译。另四份分别检查两个移除头行的变换、版本分支构造和十个预算请求的批量选择。测试环境是 Linux x86-64 和 QEMU AArch64。账本锁定的固定输入之外，裸工具依赖外部语义检查。

在上述命令之后执行。X、S 分别为[借用版和宽版选择器](../hia_a64_driver/README.md)，R 是构建时的 borrowed.render.hepta。要求本地 Git 对象库中存在上述固定提交及 eb126aa。仅在可信源码和已比对的工具上执行。

```sh
D=experiments/hia_a64_status
"$P" -IB "$D/refresh.py" "$Q" "$O/status/stage3" "$O/driver/stage3" "$X" "$S" "$O/new" > "$O/refresh.json"
cmp "$D/refresh.json" "$O/refresh.json"
"$P" -IB "$D/added.py" "$Q" "$O/new" "$O/driver/stage3" "$R" > "$O/added.json"
cmp "$D/added.json" "$O/added.json"
```
