# 用 Apple Silicon 本机 HIA 工具查语法、读 Core、生成候选对象

这个独立实验适用于同一用户在私有工作目录处理可信源码。它提供一次性 JSON 命令和可选的单客户端 stdio MCP。Agent 可在 Mac 上用原生 HIA 查语法、拼写建议、生成 Core、为指定目标发码，取得原始和候选对象。运行阶段不需要 Linux、网络、后台服务或求解器。

**能力边界**　这里只做解析、发码和结构检查。界面不会执行结果、自动应用候选、进行速度测量或给出返回值等价证明。即使计算结果错误，提案仍有可能通过结构检查。只应在独立的语义验证后采用候选。此入口没有 Linux 版的进程隔离能力，勿接收不受信的输入。

## 从已有双工具构建

以 macOS 原生 arm64 终端运行。H 是包含本目录的 Hepta 源码根。KIT 指已验证的 [Darwin 双工具目录](../hia_darwin_core/USAGE.md)，其中应有 hia、hia-cross、mac.self、stdio.c 和 targets/frontend.hepta。使用绝对路径。以下命令从已有包内的前端原文和仓内的 Win64 检查器原文构建，无须重新生成前端源码。

~~~bash
set -euo pipefail
umask 077
W=$(mktemp -d)
E="$H/experiments"
D="$E/hia_darwin_syntax"
R="$E/hia_mobile_register"
C="$E/hia_win64_checked_register/check.hepta"
bash "$E/hia_darwin_mobile_register/build.sh" "$E/hia_darwin_core" "$R" \
    "$KIT/hia" "$KIT/mac.self" "$W/object"
T="$W/tools"
bash "$D/build.sh" "$KIT" "$W/object" "$C" "$R/mobile_check.py" "$T"
~~~

[脚本](build.sh) 使用 [hia-object](../hia_darwin_mobile_register) 从两份 HIA 工具原文发出 Mach-O，复用经过检查的标准流适配器和系统链接器。保留平台默认 SDK、最低版本、签名等行为。初始引导仍需要既有工具链。构建和运行都核对固定版本的工具摘要。SDK 或链接器版本不同可能改变可执行文件，发生不匹配即拒绝，更新版本需重新验收。

## 给 Agent 的操作入口

执行一次命令只读一个 JSON 请求到 EOF。以下演示分别获取操作契约、修正建议和一对实际对象。

~~~bash
run_hia_local() {
    /usr/bin/python3 -IBS "$T/agent.py" "$T"
}
printf '%s\n' '{"name":"hia_lookup","arguments":{"query":"spec int.add.wrap"}}' | run_hia_local
printf '%s\n' '{"name":"hia_lookup","arguments":{"query":"near int.add.warp"}}' | run_hia_local
run_hia_local < "$D/example.json" > "$W/pair.json"
printf demo | "$T/hia-cross" | "$T/frontend" | cmp - "$T/demo.core"
~~~

[example.json](example.json) 用 demo 原文和显式 HIAREG01 计划表示 u32 环绕加一。两个 macOS 对象分别是 391、359 字节，正文分别是 48、16 字节。正文长度衡量代码大小。此步骤没有测试速度或自动改变选择。

接入支持 stdio 的客户端，把命令设为 `/usr/bin/python3`，按顺序传入 `-IBS`、`$T/agent.py`、`$T`、`--stdio`，路径须先展开为绝对路径。进程在标准输入关闭时退出。实测握手版本 2025-03-26。每行一个 JSON-RPC 消息，初始化后先发 notifications/initialized，再查 tools/list 和发 tools/call。工具结果的 content[0].text 是 JSON 字符串。先检查 isError，失败即丢弃结果。单次命令失败返回 2。

| 工具 | arguments 字段 | 返回及使用 |
| --- | --- | --- |
| hia_lookup | query | help、demo、targets、spec NAME、near NAME 或 find PREFIX。用 spec 查看类型和效果。near 保留并列拼写，需自行确认意图 |
| hia_core | source | 返回 Core 文档、原始字节和键排序紧凑 JSON 的两个摘要。解析成功也可能含拼错的操作。unknown_opcodes 指出前八个未知操作所在函数、块和从 0 起的操作序号，并尝试查询建议 |
| hia_emit | source、target、profile | 明确选 flow、buffer、mutable 或 rollback，输出一个目标对象。遵循各子集的语法、导出、效果和 ABI 限制 |
| hia_pair | source、target、plan | 单个导出、无效果的 flow 函数，1 至 6 个 u32 参数和 u32 返回。按原文生成基线，按调用者的 HIAREG01 计划生成第二个对象。计划的函数名、参数数目及行结束必须匹配 |

查询 `targets` 返回 hia-cross 的原生能力表，包含当前宿主。其 reg 路由支持两个 Linux 目标和 Windows。hia_pair 通过 mobile-reg 补齐 Android 和两种 Apple 目标，完整目标如下。

- x86_64-unknown-linux-gnu、aarch64-unknown-linux-gnu。hia-cross 原生回读 ELF 和接口。
- x86_64-pc-windows-msvc。[wcheck](../hia_win64_checked_register) 在本机检查 Win64 COFF，按请求核对 HIAOKR01 回执与完整对象。
- aarch64-linux-android、arm64-apple-macos13、arm64-apple-ios16.0。工具先为同一计划生成并回读 Linux AArch64 参照对象，独立检查叶函数指令和整个目标容器。回执指向 checked_target 所示的参照 ELF。

返回对象包含完整 base64、长度、SHA-256、正文偏移、大小和摘要。应独立核对再存储。hia_pair 明示 proof 和 selection 均为 none，execution 为 false。调用者传入文本，无法指定工具或对象路径。无静默切换目标。源码最多 65,536 UTF-8 字节，计划最多 4,096 字节，单个请求包括换行最多 262,144 字节。工具子进程限制 10 秒，成功输出上限 262,144 字节。边界检查无法替代安全隔离。

## 实测与独立复验

[result.json](result.json) 在 macOS 26.6.2、Apple Silicon、SDK 27.3、系统 Python 3.9.6 复验，两次从新目录完成，报告相同。独立读取 Mach-O 中的 _hia_entry，比较工具对象、最终链接映像及原始 HIA 宿主生成的 ELF 正文。未执行测试对象。

| HIA 工具 | 正文字节 | Mach-O 对象字节 | 本地可执行文件字节 |
| --- | ---: | ---: | ---: |
| frontend | 283688 | 284036 | 314456 |
| wcheck | 51928 | 52276 | 83288 |

- 仓内原有 MCPStdio 客户端经实际管道调用 412 次。59 份查询含全部 54 个操作契约。38 份 Core 含演示、拼错的操作、24 个已有程序及 6 套 v1/v2 同义样例。
- 210 个普通目标对象包括 24 次 flow、54 次 buffer、66 次 mutable 和 66 次 rollback。额外 90 对对象包含每目标 12 个 v1/v2 样例与 3 个固定提案。所有对象均解码并核对完整字节、正文与摘要。错误提案只用于展示结构检查的局限。15 个错误请求如期拒绝。另有 7 次单命令复验。
- 独立原生字节流比较重新运行全部正常请求，再为已固定 book.json 中的 33 份计划生成 Win64 对象并核对结构回执。对每个工具按顺序将请求与响应长度以两个小端 u64 写入摘要，再纳入请求和响应原始字节。两端各 779 次，包含 hia-cross 558 次、frontend 128 次、mobile-reg 45 次和 wcheck 48 次。唯一预期差别是 targets 的 host 值。比较前分别检查 Linux 和 Mac 的实际值，再单独替换这一字段。四组字节流摘要全部一致。负例单独核对拒绝，不要求不同平台的错误退出码相同。

重建参照时，H0 是 Hepta 91abfa71d5a5046958fc09f796f351652b27d77e。LIVE 指 hepta-runtime 的 experiments/hia_six_live。LINUX 指其中 kit.sh 生成的 hia-six-live-linux-x86_64 目录。Linux x86-64 端使用 Python 3.12、libseccomp.so.2 和原有限制脚本，固定源码与工具身份。先在空目录生成两份仅供测试的数据。

~~~bash
python3.12 -IBS "$D/reference.py" "$H0" "$LINUX" "$LIVE" "$W/trace.xz"
~~~

将 trace.xz 和 trace.wire.xz 放入 Mac 测试目录 W。这两份测试资料不参与实际构建或运行。Mac 复验使用同一固定版本的 tools/hia_agent_native_transport.py 和已有对象检查器。

~~~bash
export TMPDIR="$W"
/usr/bin/python3 -IBS "$D/replay.py" "$T" "$H0/tools" "$E/hia_portable_sdk_corpus" \
    "$KIT" "$C" "$W/trace.xz" > "$W/result.json"
cmp "$W/result.json" "$D/result.json"
~~~

## 与既有 Linux MCP 的差距

最小运行集是四个已核对的本机命令 frontend、hia-cross、mobile-reg、wcheck，加 [agent.py](agent.py)、mobile_check.py 和标准库 Python。它们均放在 T 中，验收用的 .o 与 demo.core 无须随运行集携带。原生工具负责操作契约、文本解析、发码和对应检查器的回执。Python 处理 JSON、MCP、接口筛选、对象读取与 Apple 容器复算。

完整的 Linux 现场验证服务还依赖 Linux 的 libseccomp、特定系统调用列表、子进程资源边界、固定 ELF 身份、与组装器身份绑定的证明目录，以及带 Z3 的受限验证进程。已检查的 Mac 系统隔离解释器没有 Z3。移植完整服务还需评审 Darwin 上有效的同等进程隔离与资源上限，验证求解器和工作进程，重新建立证明、工具及客户端身份绑定，并复验错误、超时和分页协议。不能直接复用 Linux 的身份或跳过既有限制。本实验未修改原服务、安装依赖或调整系统策略。手机、Windows 及其他目标只产生对象，没有远程执行或设备发现。
