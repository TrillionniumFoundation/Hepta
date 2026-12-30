# HIA Linux AArch64 离线工具

已在 Linux x86-64 的 QEMU 10.2.1 用户态环境校验。使用前请核对包的来源与摘要。两个程序均为静态 AArch64 Linux ELF，以标准输入接收单次请求，标准输出给出完整结果。程序不调用其他命令，不执行生成物。不要将它们当作通用安全沙箱。

~~~bash
set -euo pipefail
sha256sum --check --strict SHA256SUMS
bash frame.sh HIAARM01 src | cmp - self.bundle
bash frame.sh HIACRA01 targets | cmp - cross.bundle
runner=()
if [[ $(uname -m) == x86_64 ]]; then runner=(qemu-aarch64); fi
"${runner[@]}" ./hia < self.bundle | cmp - hia
"${runner[@]}" ./hia < cross.bundle | cmp - hia-cross
printf 'targets\n' | "${runner[@]}" ./hia-cross
printf 'help\n' | "${runner[@]}" ./hia-cross
printf 'demo' | "${runner[@]}" ./hia-cross > demo.hepta
{ printf 'flow aarch64-linux-android\n'; cat demo.hepta; } |
    "${runner[@]}" ./hia-cross > demo.o
~~~

`hia` 负责重建工具。两个包仅含 HIA 原文、8 字节类型和各段的小端 u64 长度。同一份原文另存于 `src/` 和 `targets/`，可在可写副本编辑。`frame.sh` 仅按固定顺序重建输入包，已有包时可直接交给 `hia`。每段最多 1 MiB，整包最多 8 MiB。原生构建入口只供已检查的受信源码使用。它也能接收私有三缓冲区、Core v8/v9、受限 v1 文本，输出独立的 Linux AArch64 ELF。请求拒绝时返回 2，不输出部分结果。无额外命令行参数。

`hia-cross` 负责生成应用对象。用 `targets` 查看目标与子集。先选 `flow`、`buffer`、`mutable` 或 `rollback`，写空格、目标全名、LF，然后接相应 HIA v1 或 v2 文本。以上示例输出 ARM64 Android 可重定位对象，还需 Android 应用的 ABI 适配和链接。命令不操作设备，也不代为安装或运行应用。
