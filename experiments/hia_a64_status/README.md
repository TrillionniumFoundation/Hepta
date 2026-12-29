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
