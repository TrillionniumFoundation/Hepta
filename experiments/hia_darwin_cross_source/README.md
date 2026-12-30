# 在 Mac 冷启动六目标 HIA 汇编器与本地 Agent 工具

实测 Apple Silicon、macOS 26.6.2。十一份离线文本文件包括 HIA 原文流、初始 Python 生成器和本地接口。首代采用标准库种子与 HIA 布局过程，之后在同一进程里由 HIA 从原文直接产生完整的 Mach-O 主程序。编译和自举过程中无需旧二进制、C 代码、外部汇编器或系统链接器。系统 codesign 独立完成本地临时签名，未调整平台设置。

| 命令 | 来源 | 未签名字节 | 运行映像字节 |
| --- | --- | ---: | ---: |
| hia-maker | 11 个 HIA 模块 | 3,424,544 | 3,449,504 |
| hia-cross | HIA 调度程序和 16 个 HIA 组件 | 6,832,416 | 6,864,032 |
| frontend | 原文前端 | 835,872 | 855,776 |
| mobile-reg | 显式移动端寄存器计划发码 | 835,872 | 855,776 |
| wcheck | Windows x86-64 COFF 结构核对 | 835,872 | 855,776 |

[实机回执](build.json)记录所有工具身份。四代 hia-maker 分别从相同的源码重建自身和 hia-cross，两个程序的未签名字节各自一致。每代 hia-maker 在核验本地签名后才执行，四个签名文件也逐字节相同。运行 hia-cross 时只用这一个进程处理一次请求。MCP 包装使用 Python 标准库与这组本机命令。

## 从可信源码生成离线包

以下从 Hepta 根目录运行，须在无其他写入者的私有目录内操作。准备阶段用 Python 3.9 以上标准库。Mac 需要可用的系统 Python、codesign 和 shasum。签名和系统工具版本改变时应重新复核身份。只对已审查的固定工具执行签名和运行。

~~~bash
set -euo pipefail
umask 077
H=$(pwd -P)
E="$H/experiments"
D="$E/hia_darwin_cross_source"
W=$(mktemp -d)
python3 -ISB "$D/sources.py" "$H" "$W/source"
S="$W/source/offline"
(cd "$S" && shasum -a 256 -c "$D/offline.sha256")
K="$W/kit"
/usr/bin/python3 -ISB "$S/build.py" "$S" "$K" | cmp - "$D/build.json"
~~~

也可在另一台受信本地机器执行准备步骤，再单独把已核对的 S 目录用于 Mac 冷启动。此目录的 11 个文件均能按 UTF-8 文本读回。[原文准备](sources.py)重用先前的[命令与绑定器](../hia_darwin_command_bind)和[冷启动](../hia_darwin_targets_cold)。它将新[写出器的 HIA 差分](writer.patch)用于第九段，恢复原有六目标组件和 Darwin 路由，添加 [HIA 控制器](../hia_darwin_core/cross.hepta.inc)。[自举脚本](build.py)读取两份连续原文流，给跨目标各段加上长度，生成并核验首代，再调用各代工具和系统签名程序。包里没有首代或任何预编译字节。

## 直接调用

~~~bash
printf 'targets' | "$K/hia-cross"
printf 'demo' | "$K/hia-cross" >"$W/tiny.hia"
"$K/frontend" <"$W/tiny.hia" >"$W/tiny.json"
{ printf 'flow arm64-apple-macos13\n'; cat "$W/tiny.hia"; } |
  "$K/hia-cross" >"$W/tiny.o"
"$K/hia-maker" <"$S/maker.stream" >"$W/maker.unsigned"
"$K/hia-maker" <"$W/source/cross.bundle" >"$W/cross.unsigned"
(cd "$W" && shasum -a 256 -c <<'DIGESTS'
a62b38fa56f4e3515c58b39cabae8d0dd14fdb1733117549135dfba25aa1fd73  maker.unsigned
0b38dc1964a26861a437e8f0cc9992bf8285ce41d9722ef0c356217abb05c177  cross.unsigned
DIGESTS
)
~~~

hia-maker 接受先前[五种 ARM64 目标](../hia_darwin_command_bind/README.md)的常规请求及两种受信构建流。大于 1 MiB、至多 4 MiB 的原文流重建 hia-maker。大于 4 MiB、至多 8 MiB 的跨目标帧以 `HIACRS05` 开头，后接 17 份原文，每份前有八字节小端无符号长度。两种流各段均不超过 1 MiB。准备步骤已写出 cross.bundle。两份生成物均为未签名程序。

hia-cross 使用原先[六目标接口](../hia_cross_native)，请求小于 1 MiB，显式选择模式和目标。它支持 x86-64 Linux、ARM64 Linux、Android ARM64、macOS ARM64、iOS ARM64 设备目标和 x86-64 Windows。受限的 flow、buffer、mutable、rollback、寄存器计划和结构检查各有独立输入约定。不同目标的 ABI、可用操作及检查范围沿用原定义。Windows 的这个入口生成 x86-64 代码。hia-maker 的五目标模式另有 Windows ARM64。不能只凭名称相近混用两组。

## 给 Agent 的接口

~~~bash
printf '%s\n' '{"name":"hia_lookup","arguments":{"query":"spec int.add.wrap"}}' |
  /usr/bin/python3 -ISB "$K/agent.py" "$K"
/usr/bin/python3 -ISB "$K/agent.py" "$K" <"$E/hia_darwin_syntax/example.json"
~~~

也支持通过标准输入输出调用 `/usr/bin/python3 -ISB "$K/agent.py" "$K" --stdio`。操作者提供本地工具目录，客户端无权指定主机路径。仅在受信的本地环境使用。工具沿用[原有 Agent 语法服务](../hia_darwin_syntax)，提供 hia_lookup、hia_core、hia_emit、hia_pair。[打包脚本](session.py)只在副本中更换四个已核验的本机命令摘要。没有修改原服务，没有语义证明、执行候选、自动采用、网络配对或部署功能。

## 复验

实机额外检查需要已安装的 Apple 开发工具。按[原语法实验](../hia_darwin_syntax/README.md)准备 TRACE 和同目录下的 trace.wire.xz。TRANSPORT 指向该实验固定的 hia_agent_native_transport.py 所在目录。按[五目标回放](../hia_arm64_darwin_targets/README.md)准备 DATA、BULK 和 REGIONS。

~~~bash
C="$E/hia_darwin_targets_cold"
A="$E/hia_darwin_command_bind"
TMPDIR="$W" /usr/bin/python3 -ISB "$D/differential.py" "$S" "$K" "$C" "$E/hia_darwin_core" |
  cmp - "$D/differential.json"
/usr/bin/python3 -ISB "$D/readback.py" "$K" | cmp - "$D/readback.json"
/usr/bin/python3 -ISB "$D/session.py" "$K" "$E/hia_darwin_syntax" "$TRANSPORT" "$TRACE" |
  cmp - "$D/session.json"
/usr/bin/python3 -ISB "$D/regression.py" "$K" "$C" "$A" "$E/hia_arm64_entry_binding" \
  "$DATA" "$BULK" "$REGIONS" | cmp - "$D/regression.json"
~~~

- [差分](differential.json)轮流在 11 个宿主模块与 17 个跨目标模块中引入生效的常量运算。28 个不同变体的完整映像均与独立源码编码和布局结果一致。Clang 仅在独立核验中对照 16 个参数适配槽。另测九项拒绝情况。所有变体只在内存中比较，不签名、不执行。
- [本机 MCP 回放](session.json)经实际本地管道处理 412 条请求，包含 59 次查询、38 次解析、210 次普通发码、90 对候选和 15 次预期拒绝。按[旧版规则](../hia_darwin_syntax/README.md)独立核验 779 个工具请求及响应的原始字节摘要。先检查平台声明再只归一化 host 字段。JSON 结果及原始字节摘要与参考一致。
- [五目标回归](regression.json)重新验证 1,364 条完整输入的 6,820 个对象和 1,218 个已登记的三缓冲区入口各自的 macOS、iOS 显式别名，共 2,436 份派生 Mach-O。两个不完整前缀均在五目标拒绝。普通原文与直接 Core JSON 两条路径的差异见[前一批记录](../hia_darwin_command_bind/paths.json)。没有执行仓库应用或用户产物。

用 Linux Clang 21、Python 3.12 和 Lean 4.19 可选核验源头。以下步骤与 Mac 上的日常构建独立。

~~~bash
H=$(pwd -P)
E="$H/experiments"
D="$E/hia_darwin_cross_source"
C="$E/hia_darwin_targets_cold"
A="$E/hia_darwin_command_bind"
W=$(mktemp -d)
python3.12 -ISB "$D/sources.py" "$H" "$W/source"
for role in entry cross; do
  python3.12 -ISB "$D/entries.py" "$C" "$A" "$role" | cmp - "$D/$role.json"
done
python3.12 -ISB "$D/author.py" "$H" "$C" "$E/hia_darwin_core" "$W/source/stream" |
  cmp - "$D/writer.patch"
(cd "$E/hia_arm64_platform_boot" && lean -o "$W/Calls.olean" Calls.lean)
LEAN_PATH="$W" lean "$D/Cross.lean"
~~~

## 证明与适用边界

[Lean](Cross.lean)核对 44 个直接调用的位置、位移和返回位置，涵盖 25 个宿主入口调用、3 个六目标入口调用及 16 个组件调用。证明也检查控制器变长的位移关系、17 个段描述符、16 个适配槽及声明的工作区范围。[实物读回](readback.py)绑定两个签名映像与指令表，核对加载区、平台保留寄存器、直接分支目标和动态导入。提取器、完整程序行为、内存操作、系统服务和任意输入安全性不在证明范围。

仍使用手写[宿主入口](entry.S)和[六目标入口](cross.S)以及已审阅的[参数适配编码](../hia_darwin_core/author_entries.py)。HIA 写出程序识别两个输出协议，定位并检查预留函数，写入跨组件指令和调用位移。没有通用外部链接器或动态代码加载。预留零填充区域分别为 106 MiB 和 22 MiB。首代依赖受限 Python 编码器和对 HIA 布局过程的解释。运行依赖 Darwin 加载器、libSystem 的 read 和 write、系统签名策略。实机范围限本机 macOS，移动目标只生成对象。
