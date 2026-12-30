# HIA 本地工具，macOS Apple Silicon

仅用于可信源码和本机构建。两份工具按标准输入处理一次请求，标准输出为结果。程序不安装软件、不启动服务、不加载用户生成物。宿主为 Apple Silicon macOS。移动设备目标的输出是对象文件，需要对应 SDK 链接及独立应用测试。

~~~bash
set -euo pipefail
umask 077
shasum -a 256 --check SHA256SUMS
printf 'targets\n' | ./hia-cross
printf 'help\n' | ./hia-cross
W=$(mktemp -d)
printf 'demo' | ./hia-cross > "$W/demo.hepta"
{ printf 'flow arm64-apple-macos13\n'; cat "$W/demo.hepta"; } |
    ./hia-cross > "$W/demo.o"
bash frame.sh HIAMAC01 src | cmp - mac.self
bash frame.sh HIAMAC02 targets | cmp - mac.cross
bash rebuild.sh "$W/rebuilt"
~~~

`./hia < mac.self > host.o` 重建含三个模块的 ARM64 Mach-O 对象。`./hia < mac.cross > targets.o` 重建含十六个模块的对象。两者由 HIA 直接生成。Apple Clang 与系统链接器将它们与固定的 C 入口一起链接到 macOS 可执行文件。`rebuild.sh` 完成两项构建和对象核对。

`linux.self` 与 `linux.cross` 两份输入让同一工具生成静态 Linux ARM64 ELF。该产物不属于 macOS 可执行格式。原始 `hia-asm.v1` 工具源码入口只支持私有三缓冲区子集，同样输出 Linux ARM64 ELF。编写应用应使用 `hia-cross`，先用 `targets` 确认目标与支持的子集。

`src` 与 `targets` 各自包含对应源码。编辑可写副本后用 `frame.sh` 按固定顺序打包。重建验收脚本锁定原始内容。修改后须独立验证新程序，不能直接沿用随包摘要。
