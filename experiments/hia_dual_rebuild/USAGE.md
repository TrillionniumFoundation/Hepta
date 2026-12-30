# HIA 自举与跨目标汇编

适用于 Linux x86-64、4 KiB 页，在可信的私有可执行目录使用。hia 和 hia-cross 都是独立静态 ELF。原生工具从 stdin 读取一个请求至 EOF，将结果写到 stdout。普通发码与重建阶段不执行输出，不启动其他进程。重建流中的内容是 HIA 文本，不含待发布程序的机器码。

## 一次可复验的重建

核对可信渠道提供的归档摘要，解压后在本目录运行。sha256sum 和 cmp 仅作独立检查。两条以 ./hia 开头的命令直接完成源码到最终静态程序的构建。不要把输出重定向到正在用的工具。

~~~bash
set -euo pipefail
umask 077
sha256sum --check --quiet --strict SHA256SUMS
W=$(mktemp -d)
./hia <self.bundle >"$W/hia"
./hia <cross.bundle >"$W/hia-cross"
cmp "$W/hia" hia
cmp "$W/hia-cross" hia-cross
bash frame.sh HIABLD03 src | cmp - self.bundle
bash frame.sh HIACRS04 targets | cmp - cross.bundle
~~~

| 入口 | 可信 SHA-256 | 可执行的工作 |
| --- | --- | --- |
| hia | 3c42ef1cbe7065941bef0e3d1c395686ee6dec2ed2c640f4b111f509203e8c4f | 普通 Linux x86-64、显式宽标量、浮点研究入口及四种源码重建流 |
| hia-cross | 0509d9849004970579408c8db52c07ac2cabf01924055b1827ee94ee96213d60 | 语法查询、六目标单函数汇编、显式寄存器计划、两种 Linux 寄存器对象结构检查 |

## 第一次组装 HIA

~~~bash
printf demo | ./hia-cross >"$W/step.hepta"
printf 'spec int.add.wrap' | ./hia-cross
printf 'near int.add.warp' | ./hia-cross
./hia <"$W/step.hepta" >"$W/step.o"
printf targets | ./hia-cross
for t in x86_64-unknown-linux-gnu aarch64-unknown-linux-gnu aarch64-linux-android \
         arm64-apple-macos13 arm64-apple-ios16.0 x86_64-pc-windows-msvc; do
    { printf 'flow %s\n' "$t"; cat "$W/step.hepta"; } | ./hia-cross >"$W/$t.o"
    file "$W/$t.o"
done
~~~

两个工具对应不同的指令选择和 ABI。即使 HIA 原文相同，普通入口和 flow 也可以产生不同的等价对象。见 [跨目标说明](CROSS.md)，其中示例对象放在 examples 目录。本包直接使用 HIACRS04 重建跨目标入口。

普通 hia 接受既有请求协议。未加前缀为普通 HIA，HBW1 加未改动的宽标量原文，HBF1 加专门的浮点研究原文。前缀后不加 LF。应用请求含前缀最多 1 MiB。重建请求至多 8 MiB，每个 HIA 文本段长度为 1 到 1,048,576 字节。程序不接受命令行参数。非零状态应丢弃全部输出。

完整信任边界还包括初始二进制、被审阅的 HIA 源、机器与系统行为。重复相同的自举结果可证明复现性，无法单独证明整个语言实现无误。指定源流的初始生成和变更可使用 frame.sh。程序不接受文件名，也不需要缓存、联网或模型。
