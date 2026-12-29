# HIA 双架构自举开发包

这个包提供四个独立的 Linux ELF 汇编器及产生它们的完整 HIA 源码。每个可执行文件可以读取自己的源码，生成与自身完全相同的文件。校验脚本连续做三代，再用最后一代编译并运行一个字节变换程序。无需下载依赖、写入系统目录或安装服务。

| 程序 | HIA 输入 | 已测主机和范围 |
|---|---|---|
| hia-as-x86_64 | fused.hepta | Linux x86-64，v2 前端和直接后端合并为单一 Core |
| hia-wide-x86_64 | wide.hepta | Linux x86-64，较大工作区的独立候选 |
| hia-as-arm64 | assembler.hepta | Android API 36 USB 开发环境和 Linux QEMU，受限编号语法 |
| hia-mixed-arm64 | mixed.hepta | 同一设备与 QEMU，增加合法大写模块名 |

## 本地复验

在可信目录解包。先核对归档的外部摘要，确认程序来源。使用允许执行的临时目录。脚本需要常见 shell、sha256sum、mktemp、cmp、chmod、wc 和 rm。Linux x86-64 主机运行下列命令。

```sh
cd HIA-Selfhost-x86_64-arm64
sha256sum -c SHA256SUMS
sh replay.sh x86_64
```

Linux ARM64 或已获授权的 Android ARM64 开发 shell 中可运行下列命令。需要该目录允许执行，且 TMPDIR 指向自己的可写、可执行临时目录。

```sh
sh replay.sh arm64
```

Linux x86-64 主机也可以提供已审核的 qemu-aarch64 绝对路径。

```sh
sh replay.sh arm64 /usr/bin/qemu-aarch64
```

如要手动重建其中一个程序，在新的外部空目录设定 OUT。先确认退出码并比较，再决定如何使用结果。

```sh
set -eu
./hia-as-x86_64 < fused.hepta > "$OUT/successor"
cmp hia-as-x86_64 "$OUT/successor"
```

## 验证内容

- 每代从标准输入读取相同的 HIA 文本并把产物写入标准输出。脚本逐字节检查后才执行下一代。x86-64 的宽版还回编合并版。
- toggle.hepta 对每个输入字节执行异或 32。脚本核对原始结果和二次变换，包含 NUL 字节。
- x86-64 另行编译 emit.hepta，检查双参数加法计划 `a+b` 输出 14 字节的函数体。该片段不包含 ELF 容器，脚本不会执行它。
- ARM64 两份工具来自同一台手机的私有开发测试。包内复验脚本在 Linux x86-64 和 QEMU 下执行。手机上的三代构建、候选选择和回退使用仓库中单独的 USB 复验驱动。

## 适用边界

这是未签名的开发包。只对受信、预先审查的源码使用这些工具。ARM64 私有读入器要求已通过 Core 检查的特定编号语法。可执行文件本身没有实现完整的入场验证。未经审查的输入和输出不得作为已验证应用部署。相同字节显示构建可以复现，不能单独证明编译器正确、运行安全或速度优势。

同一份 toggle.hepta 在两个架构上分别生成各自的 ELF。包不含 iOS 应用、Android 安装包或通用 LAN 调度服务。实际开发仍需要针对目标 ABI 的构建、链接、独立验证和运行授权。MCP 服务和完整验证器在源码仓库中单独提供。

- [固定版本与审计](https://github.com/TrillionniumFoundation/Hepta/tree/e4cc0db63aee31bdf29057203bc2de1b7fcdc74e/experiments/hia_agent_audit)
- [x86-64 自引导与宽版](https://github.com/TrillionniumFoundation/Hepta/tree/e4cc0db63aee31bdf29057203bc2de1b7fcdc74e/examples/hia_selfhost_capacity)
- [ARM64 原始证据与复验](https://github.com/TrillionniumFoundation/Hepta/tree/e4cc0db63aee31bdf29057203bc2de1b7fcdc74e/experiments/hia_a64_assembler)
- [可选 stdio MCP 接口](https://github.com/TrillionniumFoundation/Hepta/tree/e4cc0db63aee31bdf29057203bc2de1b7fcdc74e/examples/hia_assembler/agent_bridge)
