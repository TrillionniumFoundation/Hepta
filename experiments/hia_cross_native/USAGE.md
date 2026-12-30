# hia-cross · Linux x86-64

一个 6,086,656 字节的静态 ELF 命令。SHA-256 为 0509d9849004970579408c8db52c07ac2cabf01924055b1827ee94ee96213d60。在可信 Linux x86-64、4 KiB 页、私有可执行目录使用。每次从标准输入读一个请求直到 EOF，标准输出为查询结果、整个可重定位对象或结构回执。请先检查进程状态，失败时丢弃全部输出。不要把任意编译产物直接加载进 Agent、编辑器或生产进程。

## 第一次发码

~~~bash
set -euo pipefail
umask 077
sha256sum --check --strict --quiet SHA256SUMS
W=$(mktemp -d)
printf targets | ./hia-cross
printf help | ./hia-cross
printf 'near int.add.warp' | ./hia-cross
printf 'spec int.add.wrap' | ./hia-cross
printf demo | ./hia-cross >"$W/step.hepta"
for t in x86_64-unknown-linux-gnu aarch64-unknown-linux-gnu aarch64-linux-android \
         arm64-apple-macos13 arm64-apple-ios16.0 x86_64-pc-windows-msvc; do
    { printf 'flow %s\n' "$t"; cat "$W/step.hepta"; } | ./hia-cross >"$W/$t.o"
    file "$W/$t.o"
done
~~~

输入帧为 ASCII 模式名、单个空格、完整目标名、LF、原始负载。目标名来自 targets。首行和原文合计最多 1,048,560 字节。各后端另有更小限制。查询命令包括 help、demo、find 前缀、spec 精确操作码、near 近似操作码。help 中的 Core 操作表覆盖范围大于具体目标。未知请求、目标或语法以失败结束。不会改选目标或自动修复源码。

| 模式 | 原文及接口 | 目标 |
| --- | --- | --- |
| flow | v1/v2 单一导出的无效果 u32 函数，最多 6 个 u32 参数 | 上述六个 |
| buffer | 单一私有函数，readbuf 和至多 4 个 u32 参数 | 上述六个 |
| mutable | 单一私有函数，独立 readbuf、mutbuf 和至多 2 个 u32 参数 | 上述六个 |
| rollback | 同 mutable，写入暂存区，成功返回前复制结果 | 上述六个 |
| reg | HIAREG01 显式寄存器计划 | Linux x86-64、Linux AArch64、Windows x64 |
| check | 可信的预期接口行和完整的寄存器 ELF 对象 | Linux x86-64、Linux AArch64 |

flow 的返回值为 u32。三个缓冲区模式的 C ABI 用 u64 返回，高 32 位是状态，低 32 位是结果。每个非空缓冲区由有效地址和长度组成，必须有稳定映射、足够容量、匹配的读写权限和独立底层存储。每个根长度最多 65,535 字节。普通写入在陷阱前可能可见。rollback 在前五个目标使用最多 66,704 字节的栈帧，Windows x64 的栈帧为 66,712 字节，成功提交为逐字节复制。它不能处理 I/O 回滚、并发原子发布或提交中崩溃。选择它会改变部分写入可观察时的语义。两者都不保证循环终止或恢复硬件陷阱。

~~~bash
t=x86_64-unknown-linux-gnu
{ printf 'buffer %s\n' "$t"; cat examples/sum.hepta; } | ./hia-cross >"$W/sum.o"
{ printf 'rollback %s\n' "$t"; cat examples/prefix.hepta; } | ./hia-cross >"$W/prefix.o"
{ printf 'reg %s\n' "$t"; cat examples/saturate.reg; } | ./hia-cross >"$W/plan.o"
{ printf 'check %s\nHIAREG01 2 flow_saturate\n' "$t"; cat "$W/plan.o"; } |
    ./hia-cross >"$W/receipt"
tail -c +65 "$W/receipt" | cmp - "$W/plan.o"
~~~

check 的前 64 字节为回执，其后为原对象。还须核对回执、目标和调用者事先批准的接口。结构检查未证明对象实现了某个函数。寄存器计划与 flow 相互独立。Agent 的优化选择必须另行验证结果、全部可观察写入、陷阱和资源限制。

## 离线重建

src 中的 19 个 HIA 模块以及 source.sha256 可用于重建。HIA 指向另行取得的 hia，SHA-256 为 157b4221e22b411d0df81b7f4ab3eddfadf8fad10c9379257bdabfd001b5493e。重建还需要 GNU/Linux 的 Bash、GNU coreutils、prlimit。常规使用无需 Python、C 编译器、链接器、网络或 MCP。

~~~bash
bash link.sh src "$HIA" "$W/rebuilt"
cmp hia-cross "$W/rebuilt/hia-cross"
~~~

Linux 两种架构和 Android 输出 ELF，macOS 和 iOS 输出 Mach-O，Windows 输出 COFF。应用构建仍要匹配系统 ABI、链接器、SDK、签名和安装条件。汇编器宿主只有 Linux x86-64。工具没有设备发现、部署、通信或代码运行功能。对象相同不能证明任意调用安全或跨系统运行成功。
