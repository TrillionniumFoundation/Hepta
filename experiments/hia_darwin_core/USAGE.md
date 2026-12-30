# Apple Silicon 离线 HIA 双工具

用于已核验源码的本机构建。先独立核对归档的来源和摘要。使用原生 macOS arm64 终端，当前目录为解包后的目录。将结果保存在新的私有目录。

~~~bash
set -euo pipefail
umask 077
shasum -a 256 --check --strict SHA256SUMS
printf 'targets\n' | ./hia-cross
printf 'help\n' | ./hia-cross
W=$(mktemp -d)
printf 'demo' | ./hia-cross > "$W/demo.hepta"
{ printf 'flow arm64-apple-macos13\n'; cat "$W/demo.hepta"; } | ./hia-cross > "$W/demo.o"
bash frame.sh HIAMAC01 src | cmp - mac.self
bash frame.sh HIAMAC02 targets | cmp - mac.cross
bash rebuild.sh "$PWD/hia" "$PWD/mac.self" "$PWD/mac.cross" "$W/rebuilt"
~~~

`hia` 和 `hia-cross` 每次处理一份标准输入，不运行新生成的应用。只有完成全部核对后才应保留结果。应用原文请用 `hia-cross`，用 `targets` 选择受支持的具体目标和子集。移动应用对象需要相应 SDK。

`hia` 读取 `mac.self` 和 `mac.cross` 时分别生成三个和十六个工具组件的 Mach-O 对象。读取八字节 `HIARUN01` 加 `host.hepta.inc` 或 `HIARUN02` 加 `cross.hepta.inc` 时，生成相应的 HIA 入口对象。每个可执行程序都由两个 HIA 对象和公共的 `stdio.c` 组成。重建命令依赖 Apple Clang 和系统链接器。源文件和摘要供独立核验与复查。修改后必须另行验证，不应继续沿用原来的摘要。

两份 `linux.*` 源包在 Mac 生成 Linux ARM64 ELF，不可用作 Mac 可执行程序。直接提交受支持的私有三缓冲区 `hia-asm.v1` 工具源码同样输出 Linux ELF。该入口未验证任意工具源码的完整类型和效果，限于可信输入。
