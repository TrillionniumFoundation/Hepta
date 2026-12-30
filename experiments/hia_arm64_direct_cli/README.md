# 直接用 HIA 生成 Linux ARM64 命令

新增一个面向受信自举模块的 `cli\n` 选择器。单个静态汇编器既能从十一模块原文重建自己，也能把独立模块直接组装为带启动段的完整 ELF。[入口绑定器](../hia_arm64_entry_binding)的正文、启动和包装都由这个汇编器产生。首个编译工具仍用标准库种子，宿主脚本组织文件、执行与摘要比对。

## 从仓库得到两个工具

Linux x86-64 测试使用 Python 3.12 或 3.14 标准库和 qemu-aarch64。用私有的可执行临时目录。首条 Python 命令在没有旧版 HIA 二进制的条件下完成全部生成。

~~~bash
set -euo pipefail
umask 077
H=$PWD
D="$H/experiments/hia_arm64_direct_cli"
W=$(mktemp -d)
python3 -ISB "$D/forge.py" "$H" "$W/bin" | cmp - "$D/build.json"
(cd "$W/bin" && sha256sum --strict -c SHA256SUMS)
printf 'targets\n' | qemu-aarch64 "$W/bin/hia-target"
python3 -ISB "$D/forge.py" "$H" --source >"$W/stream"
qemu-aarch64 "$W/bin/hia-target" <"$W/stream" | cmp - "$W/bin/hia-target"
{ printf 'cli\n'; cat "$H/experiments/hia_arm64_entry_binding/bind.hepta.inc"; } |
    qemu-aarch64 "$W/bin/hia-target" | cmp - "$W/bin/hia-bind"
~~~

[构建程序](forge.py)在[上版十一模块](../hia_arm64_platform_boot)的第九个模块上应用 HIA 差分，复用其余十个模块。连续三代自举得到相同的 3,145,728 字节 ELF。绑定器 131,072 字节，与先前宿主布局解释器的结果完全相同。两套 Python 版本从独立空目录生成相同的[清单](build.json)。`extend.py H 空目录` 可用配置好的项目环境重新推导差分。

- 五种对象请求和大于 1 MiB 的十一模块流均与前版一致。新选择器后放置一份具有规定 f0 和三缓冲调用约定的原始 v1 模块。含四个前缀字节在内至多 1 MiB。此模式直接进入内部模块汇编器，仅供启动协议内的命令使用。调用者要先审核协议、源码与资源约定，再核对产物身份。MCP 的目标名称不包含此内部构建路径。
- [双路径复验](review.py)先从前版种子生成旧程序，再将新原文交给旧程序。第一轮由旧版布局代码打包新版模块，第二轮进入新版布局。所得自举映像与直接冷启动结果逐字节相同。旧版的 856 字节共同连接段和全部模块正文在过渡映像中相对新映像提前 48 字节。最终已用 3,140,420 字节。
- [指令对照](choice.S)独立生成前 56 字节。选择器将原始模块尾调用转到第八个模块首地址。Lean 检查长度限制、小端标记、输入子区间、与大输入路径互斥以及固定尾分支。指令读回、识别逻辑与抽象模型的对应仍需信任检查程序。这里没有形式化完整处理器、系统调用和语言语义。

## 复验

额外需要 Lean 4.19、Clang 21 和 llvm-objcopy-21。R 和 X 见[Runtime 两组输入](../hia_arm64_runtime_objects)。

~~~bash
lean "$D/Choice.lean"
python3 -ISB "$D/review.py" "$H" "$W/bin" | cmp - "$D/review.json"
python3 -ISB "$D/corpus.py" "$H" "$R" "$X" "$W/bin" | cmp - "$D/corpus.json"
~~~

[单模块对照](review.json)覆盖十一份模块和绑定器的直接可执行文件，逐份核对整个输出，还检查八个错误请求、一个显式绑定以及绑定器的拒绝规则。[全量对照](corpus.json)在四路工作进程中发出 6,820 个对象，核对历史清单。对 451 个 Hepta 入口和 767 个 Runtime 入口分别使用测试别名，核对两份清单中每条原件、类别和派生对象组合的有序摘要。两个前缀作为单独程序在全部五个目标上拒绝。没有执行应用、自动公开入口或连接实际服务。
