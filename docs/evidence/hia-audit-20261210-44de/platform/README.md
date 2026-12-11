# 同一 HIA Core 的三个实际目标：有限证据集

同一 470-byte hepta.hia.program.v1 Core：transform(u8 x) -> u8，结果为 (x + 7) mod 256。三个实际目标分别穷举这个函数全部 256 个合法 u8 输入，返回值全部正确。输入字节没有针对平台修改；后端源码统一为公开提交 a4bc3058714120355fa18611cf9f041c92edc416。

- macOS arm64：HIA 直接输出 Mach-O object；现有 Apple Clang 只编译 C observer/caller 并链接。记录了实际 RX 段中的完整 HIA payload，运行前后相同，并检查链接后的非 relocation 指令字节。
- Linux x86_64：HIA 直接输出 ELF object；现有 GCC 只编译 C caller 并链接，实际原生调用成功。该宿主正常 PATH 没有 ld.lld，因此原报告仍保留 PASS_LINUX_NATIVE_ANDROID_TOOLCHAIN_MISSING。
- Android 16/API36/aarch64/XT2551-3：使用 Linux 宿主直接输出的 HIA AArch64 object；另一已有宿主以同源码独立重发并逐字节比较，再以现有 Clang20 编译有限 C ABI caller/runtime、现有 LLD 链接。经既有授权 USB ADB bridge 在真实手机执行，Core/ELF 在执行前后完整读回并与绑定宿主字节相等。没有安装 app、依赖或服务，没有 root，没有启动/重启 ADB 服务。

core.json、三个 object、三个最终可执行文件、caller/runtime 源文件以及 native.stdout/native.stderr 都是保留字节的精确副本。*.public.json 明确为原始报告的公开投影，保留原报告长度/SHA256，逐项列出移除或替换的元数据。原始报告没有修改。公开投影去掉 ADB serial、transport device row、工作站节点名和账号专属 artifact 路径；执行 status、return values、输入分母、对象/镜像/输出 hash、预算、时间数值与资格字段保持原值。

source/used-source-a4bc.tar.gz 包含源身份清单对应的完整文件内容：三个有限运行报告的声明源行之并集，加上五份 x86 ABI 资源和已审阅 AArch64 runtime。源字节/Git blob SHA1 逐一检查。只有 tar owner/group/time 元数据公开规范化；原始 Mac source archive 的 hash 与成员关系仍见 source/IDENTITY.json。不宣称捕获全部 OS、Python 标准库、C 工具链或硬件 TCB。

## 结论边界

这关闭“同一平台无关 Core 在这三个实际目标上是否存在可工作的直接机器码路径”这一有限问题；这个函数合法 u8 输入域已经穷举。

不构成 current-main/common installation release、全语言/全 ABI 正确性证明、完整自举、所有局域网设备支持、手机独立 LAN MCP 服务、文本 .hepta 前端跨平台重放、普遍性能优势或绝对安全。Linux/Android 不声称观测实际内存 loaded-image 字节或证明任意后代进程树；其文件绑定和实际返回值与 Mac 的 RX loaded-payload 证据分别标注。

Mac/Linux 保留 30 秒 native 工作预算、3 秒清理预算、10 秒 CPU 限额；Android 保留 25+3 秒及实际观测 CPU soft/hard10/10、core0/0。操作耗时包含启动、装载或 transport 开销，不可用于平台排名，也不是与 Rust/C++ 的性能基准。

## 文件核对

PUBLIC_MANIFEST.json 列出公开文件长度/SHA256、来源类别，以及报告投影对应的原文件 hash 和 JSON-pointer 操作。BINDINGS.json 串起 Core、后端/实现身份、object/text、C ABI caller/runtime 与链接、实际输出/读回。SUMMARY.json 为公开摘要。

原始 setup 失败、launch unknown、原 identity future-launch fencing 和完整 transport envelopes 留在本地审计材料，不属于此最小公开投影。没有将 unknown 改为失败或成功，也没有覆盖历史收据。
