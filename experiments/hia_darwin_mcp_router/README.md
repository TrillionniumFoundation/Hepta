# 由 HIA 解析 MCP 请求并直接进入发码器

在 Apple Silicon 上，[上一个单镜像](../hia_darwin_agent_image/README.md)的 21 个模块加上 [HIA 路由器](router.hepta.inc)生成一个本地命令。MCP 新路径由原生 HIA 解码一帧，检查方法和工具参数，生成初始化、发现、通知、ping 及错误响应，或组装调用所需的确切字节。同一进程直接执行查询、解析或发码的第一步。无需将源码写入临时文件，客户端没有命令、文件名、主机或执行选项。原有单次命令及一次一帧的标准流调试方式均保留。

## 输入输出约定

- 直接命令一次处理标准输入直到 EOF。MCP 专用前缀为八字节 `@rpc-v1` 加 LF，后接一个原始阶段字节和一行 UTF-8 JSON，含末尾 LF 至多 262144 字节。阶段 0、1、2 对应初始、等待 initialized 通知和可发现工具。阶段字节由本地适配器传递，不能从请求中选择。这个阶段仅用于协议顺序，不能代替身份验证。
- 单帧必须有且仅有最后一个 LF。接受 JSON 字符串和严格 UTF-8、JSON 转义与合法的 Unicode 代理对，拒绝对象中解码后重复的键。最多 256 个值节点（包含根），16 层数组或对象，ID 的原始 JSON 表示最多 512 字节，限字符串或整数。保留原始 ID 的 JSON 写法，等义转义不一定与旧包装逐字节一致。原 Python 包装没有这三个新增配额。未知协议版本沿用默认 2025-06-18。
- hia_lookup 只接受 help、demo、targets 或 find/near/spec 加一个空格和 1 至 32 位小写 ASCII 字母、数字、下划线或点。hia_core 接受 1 至 65536 字节的 HIA 原文。hia_emit 再要求显式目标和 flow、buffer、mutable、rollback 之一。hia_pair 要求原文、目标、1 至 4096 字节的 ASCII 寄存器计划。这些值均禁止零字节。六个目标与 [旧版](../hia_darwin_syntax/README.md) 完全相同，平台各自的 ABI 和可用子集继续适用。参数不能附加执行开关。只对本地可信代码使用。
- 输出头为 11 个小端 u64，顺序为新阶段、种类、字段总字节数、ID、query、source、target、profile、plan 各自字节数、命令起点及长度。种类 0 后接完整回复，种类 1 无后续字节。两者只有前三项可能非零。种类 2 至 5 依次为查询、Core、发码、双方案。头后依次是六个字段原文（ID 仍带 JSON 引号，其余都是解码后的字节），随后为实际命令和原生结果。原生层拒绝则该结果为空。首个计算是查询或发码器（种类 2、4），或前端（种类 3、5）。[入口](entry.S)再次检查种类、命令区和返回长度。
- 自举使用 `HIAJSL08`、22 个小端 u64 长度加相应 HIA 原文，帧整体大于 4 MiB 且至多 8 MiB。标准流路由无法提交自举请求。

## 证据和边界

- [四代冷启动](boot.json)在 Apple Silicon 实机从四个文本文件完成。每代未签名的 Mach-O 都与独立种子结果逐字节相同。启动段 240 个手写 ARM64 指令，全部 22 个模块正文共 6553804 字节，其中路由器 202212 字节。仍需标准库种子、系统 libSystem 的 read/write、系统临时签名和核验。没有安装服务或更改系统信任配置。
- [标准流回放](session.json)在实际 MCP 客户端和本地进程之间复验了 412 次调用。59 次查询、38 次 Core、210 次发码、90 对候选以及 15 次拒绝与旧实现一致。七个旧式单次命令仍可用。raw 另计独立的原生调用对照，不是 MCP 进程启动次数。
- [原生边界](boundary.json)对这 412 帧逐条检查派发、ID、解码字段、命令和原生返回字节。有 9 次直接在 HIA 路由器拒绝，403 次进入计算模块并与前版原生命令逐字节对照，其中两次被该模块拒绝，四次在后续检查中被拒绝。另验 73 个协议和配额用例、4 个直接 ABI 拒绝。原始输入校验在 HIA 中完成。无候选签名或执行。
- [独立布局](verification.json)对照 Mach-O、Clang 组装的入口和 16 个 ABI 槽。[差分](comparison.json)逐模块改一个常量，22 份输出均仅变化 1 字节且与独立模型一致。仅比较输出，未运行任何变体。另对六目标 demo 做直接对象比对。
- [Z3](machine.json)按实际入口指令验证两个路径区间。第一个从读完请求到第一次原生调用或拒绝，对 0 至 8 MiB 的任意长度及任意首字建模。第二个从路由器返回开始，独立量化 32 位返回长度和 64 位的种类、起点和字节数，检查转入控制回复、直接拒绝或启动下一模块的条件、目标、传入地址及内存区间。依赖 AAPCS64 被调用者保存寄存器的约定。8 个独立的指令变更均被检出。[Lean](WireImage.lean)检查 31 条 BL 与布局、工作区、头部及复制索引。[常量绑定](proof.py)与本机镜像复算记录对应。均未证明完整 JSON 语法实现、系统 I/O、模块内部执行或生成物语义。
- 持续标准流的逐行读取、子进程及状态字节保管仍在 [Python 适配器](adapter.py) 中。成功数据的最终序列化、摘要、Core 警告、对象检查以及 pair 的前端后续检查与方案组合沿用已有逻辑。单次兼容接口保留 Python 请求校验。一次本地请求可能启动多个短进程，目前没测持续会话延迟，也没有把这个实验接入常驻服务。只验证本地工具正确性，不提供任意程序等价性或端侧运行证明。

## 复验

使用固定、已审核的 Hepta 树和新的私有目录。准备需要 Python 3.9 以上版本。本机使用系统 Python 与 codesign。系统或工具版本改变时请重新核对映像与签名摘要。正常启动不使用 Clang，独立验证另用 Clang 和 Lean。

~~~bash
set -euo pipefail
umask 077
H=$(pwd -P)
E="$H/experiments"
D="$E/hia_darwin_mcp_router"
OLD="$E/hia_darwin_agent_image"
P="$E/hia_darwin_cross_source"
C="$E/hia_darwin_targets_cold"
A="$E/hia_darwin_core"
SIX="$E/hia_darwin_self_cross"
SYN="$E/hia_darwin_syntax"
W=$(mktemp -d)
S="$W/source/offline"
K="$W/kit"
python3 -ISB "$P/sources.py" "$H" "$W/source"
python3 -ISB "$D/prepare.py" "$S" "$SIX" "$K"
(cd "$K" && shasum -a 256 -c "$D/offline.sha256")
~~~

K 目录可独立在 Mac 上构建。已纳入路由器 HIA 原文。使用含完整源码和 Hepta 开发依赖的 Linux 环境，可另行执行 `python3.12 -IB "$D/author_router.py" "$H" "$SYN"`，从受信 Builder 和既有工具模式再生路由器，逐字节对照。下面的本机接入还依赖相邻实验的已固定 Python 源码。TRANSPORT 和 TRACE 按[语法工具](../hia_darwin_syntax/README.md)的回放说明准备。

~~~bash
X="$W/hia-wire"
/usr/bin/python3 -ISB "$K/build.py" "$X" | cmp - "$D/boot.json"
printf 'demo' | "$X" >"$W/tiny.hia"
{ printf '@front1\n'; cat "$W/tiny.hia"; } | "$X" >"$W/core.json"
{ printf 'flow arm64-apple-ios16.0\n'; cat "$W/tiny.hia"; } | "$X" >"$W/tiny.o"
/usr/bin/python3 -ISB "$D/adapter.py" "$X" "$SYN" "$S/mobile_check.py" "$W/local" |
  cmp - "$D/adapter.json"
printf '%s\n' '{"name":"hia_lookup","arguments":{"query":"spec int.add.wrap"}}' |
  /usr/bin/python3 -ISB "$W/local/agent.py" "$W/local"
/usr/bin/python3 -ISB "$D/replay_test.py" "$W/local" "$SYN" "$TRANSPORT" "$TRACE" |
  cmp - "$D/session.json"
~~~

也可以准备一个[七文件纯文本目录](bundle.sha256)，包含冷启动原文、生成器、安装脚本及 MCP 所需的两份 Python 文件。第一条准备命令可在 Linux 上执行，之后只需携带这七个文件。在独立的 Apple Silicon 私有工作区，先核对清单，再执行 install。上面的 local 目录仅用于最后一步独立对照。下列命令不创建系统服务。

~~~bash
python3 -ISB "$D/kit.py" pack "$K" "$SYN" "$S/mobile_check.py" "$W/pack" |
  cmp - "$D/bundle.sha256"
(cd "$W/pack" && shasum -a 256 -c "$D/bundle.sha256")
/usr/bin/python3 -ISB "$W/pack/kit.py" install "$W/fresh" | cmp - "$D/boot.json"
/usr/bin/python3 -ISB "$D/smoke.py" "$W/fresh" "$W/local" | cmp - "$D/standalone.json"
~~~

在本地将 MCP 客户端的启动命令设为 /usr/bin/python3，依次传入 -ISB、上述本地 agent.py 的绝对路径、本地目录绝对路径和 --stdio。只有三个运行文件，分别为 agent.py、mobile_check.py 和 hia-wire。

独立差分还需要之前的可信 Mac 工具包。该工具包只提供对照。

~~~bash
/usr/bin/python3 -ISB "$S/build.py" "$S" "$W/previous" | cmp - "$P/build.json"
TMPDIR="$W" /usr/bin/python3 -ISB "$D/check.py" "$K" "$C" "$A" "$P" "$SIX" |
  cmp - "$D/verification.json"
TMPDIR="$W" /usr/bin/python3 -ISB "$D/compare.py" "$X" "$K" "$C" "$A" "$P" "$SIX" \
  "$W/previous/hia-cross" | cmp - "$D/comparison.json"
/usr/bin/python3 -ISB "$OLD/prepare.py" "$S" "$SIX" "$W/old"
/usr/bin/python3 -ISB "$W/old/build.py" "$W/hia-agent-image" | cmp - "$OLD/boot.json"
/usr/bin/python3 -ISB "$D/boundary.py" "$X" "$W/hia-agent-image" "$SYN" "$TRACE" |
  cmp - "$D/boundary.json"
~~~

Linux 上同样先生成 K，用 Python 3.12、Clang 21、Lean 4.19.0 和 z3-solver 4.15.4。ZPY 指向已含该包的 Python。

~~~bash
TMPDIR="$W" python3.12 -ISB "$D/check.py" "$K" "$C" "$A" "$P" "$SIX" >"$W/fresh.json"
python3.12 -ISB "$D/proof.py" "$W/fresh.json" | cmp - "$D/proof.json"
(cd "$E/hia_arm64_platform_boot" && lean -o "$W/Calls.olean" Calls.lean)
(cd "$P" && LEAN_PATH="$W" lean -o "$W/Cross.olean" Cross.lean)
LEAN_PATH="$W" lean "$D/WireImage.lean"
"$ZPY" -IB "$D/machine.py" "$K" | cmp - "$D/machine.json"
~~~
