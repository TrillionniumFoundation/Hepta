# HIA 跨架构发射与评分开发包

两个独立宿主、同一份对象写入器、同一份链接器和同一份评分器。支持 Linux x86-64 和 Linux ABI ARM64。该包未签名，仅用于可信开发环境和已核对的输入。先从独立来源核对归档摘要，再解压复验。全过程无需系统编译器、外部链接器或网络。

## 快速复验

在允许执行程序的目录解包。需要 sh、sha256sum、mktemp、cmp、chmod、rm、dirname 和 uname，并确保 TMPDIR 可写且可执行。从解包目录选择匹配的命令。

```sh
sh replay.sh x86_64
sh replay.sh arm64
sh replay.sh arm64 /absolute/path/to/qemu-aarch64
```

第三条用于装有 QEMU 用户态模拟器的 Linux x86-64。脚本只产生私有临时文件，退出时删除。下列三项结果在两个宿主相同。

| 项目 | 说明 |
|---|---|
| sum.o | x86-64 ELF 可重定位对象，单一导出 combine，按低 8 位返回两数之和 |
| sum.so | 由 HIA 链接器写出的 Linux x86-64 共享映像 |
| table | 由 mixed.bin 生成的 32 项评分表，按位掩码升序排列，共 1,024 字节 |

宿主与目标分别选择。两个宿主产生同一种 x86-64 目标文件，脚本不在 ARM64 上运行这份 x86-64 输出。评分只采用固定的一组时间和成本假设，不能证明实际业务的收益。

## 保留发射结果

在 Linux x86-64 主机的本开发包目录执行。仅在确认输入和 SHA256SUMS 来自可信版本后运行。结果写入新目录。

```sh
set -eu
sha256sum -c SHA256SUMS
out=$(mktemp -d ./products.XXXXXXXX)
for name in object link score; do
  ./hia-linux-x86_64 <"$name.hepta" >"$out/$name"
  chmod 500 "$out/$name"
done
printf 'a+b:combine' | "$out/object" >"$out/sum.o"
"$out/link" <"$out/sum.o" >"$out/sum.so"
"$out/score" <mixed.bin >"$out/table"
sha256sum "$out/sum.o" "$out/sum.so" "$out/table"
```

三份输出的期望 SHA-256 分别为

```
ab791a6a6752af518f3735fd8e1ab32c2862102ca6fb067c891490cfb01975a5
a3c7f291a8da96765d44521d6c197781e91a18577faf9e7eeb42a2cbcc5badff
3dfac64989876eb3625a0b4789fa59b89df5bf42368767932ca7ddc166e3381d
```

## 实测范围和边界

- hia-linux-x86_64 由 tuples.hepta 产生。它能自编三代，能编译 bool.hepta 得到运行在 x86-64 的 ARM64 汇编器。后者重建手机种子和新的 ARM64 汇编器。
- hia-arm64 是从 Android 36 USB 开发环境取回的命名版 G3。它能重建 named.hepta 和 bool.hepta。新布尔版的三代与跨架构发射回放来自 QEMU。手机上的 Android 应用签名、安装、网络和业务部署均未测试。
- 链接器只处理一种受限的 ELF64 单符号导出格式，无重定位，无外部导入。未覆盖一般目标文件。ARM64 版本不能直接编译完整 tuples.hepta。两个种子有不同的能力边界。
- 不在未知输入上使用独立开发命令。可信种子、宿主 Core 检查、证明环境及系统服务均在脚本之外。此包不包含通用安全证明或安装程序。
- 参照 [Hepta 代码快照](https://github.com/TrillionniumFoundation/Hepta/tree/cfbcea61d2344a321d2c922e2b616e7eacb065ac)。[HIA 工具跨架构重放](https://github.com/TrillionniumFoundation/Hepta/tree/cfbcea61d2344a321d2c922e2b616e7eacb065ac/experiments/hia_a64_bool)记录了全部 62 个计划。[成本模型](https://github.com/TrillionniumFoundation/Hepta/tree/cfbcea61d2344a321d2c922e2b616e7eacb065ac/experiments/hia_agent_costs)定义 mixed 请求及表的格式。模型采用切换前的预估费用，线上改动需另行验证。
