# Apple Silicon 单进程 HIA 会话的构建与模型验证

这是[原生路由器](../hia_darwin_mcp_router/README.md)的后续实验。原先的 22 个 HIA 模块及原生命令模式保留，新增 [scanner.hepta.inc](scanner.hepta.inc) 作为第 23 个模块，另把启动段调整到 316 个 AArch64 指令。任务限定本地、可信、预先审核过的工具和输入。设备部署、网络传输、服务注册、任意程序执行都不属于这里的工作。

## 分块协议

新选项 `--pipes` 直接从文件描述符 0 读入连续请求，每次系统调用最多 65536 字节。HIA 分帧器使用一个借用的 1 MiB 组帧区、32 字节状态和只读输入块。状态是四个小端 u64，分别记录当前块的已消费偏移、半帧长度、协议阶段和终止标志。帧内第一个字节是 HIA 路由器需要的内部阶段。客户端只传 JSON 行，不传这个字节。

- 分帧器遇到 LF 即交出一帧。若块内还有其他帧，返回同一个块继续读取。半帧跨块保留。阶段存放于本进程私有区，初值 0，之后由第 22 个模块的决策更新。
- 每行至多 262144 字节，含 LF。多出的第一字节触发一次拒绝并终止当前流。EOF 遇到半帧也向路由器交付一次，以返回解析错误。空流直接结束。
- 原生进程每收到一帧，就先写八字节小端响应长度，再写上一版的完整二进制回包。通知会产生种类 1、长度 88 的内部确认，适配器不转发。正式 MCP 客户端仍通过 `agent.py 绝对工具目录 --stdio` 对接，不能把该二进制流当作 JSON-RPC 行流使用。
- 连续会话模式在每次调用查询、前端或发码器之前清零它们的 20 MiB 共用输出和工作区。这个成本须计入测试。分帧状态、组帧区、路由器输出区和独立临时区位于不同位置。每个客户端启动独立工具。
- 原有单次标准输入入口保留。自举标识改为 `HIAPIP09`，每份 HIA 原文带小端 u64 长度，完整帧为 5494997 字节。普通进程只有无选项和 `--pipes` 两种入口。

Python 适配器把标准输入文件描述符交给原生进程，随后只读取有界回包。最终 JSON 编码、摘要、Core 警告、对象检查、双方案接口与结构复核继续用既有实现，某些操作仍会另启短进程。单次兼容调用保留 Python 请求校验。仅原生流的读写、帧状态和首阶段计算常驻。底层读写依赖 libSystem。客户端应自行设置每次 RPC 的超时，持续会话在输入不足时等待。旧版逐请求启动时的 15 秒子进程超时不再覆盖整个原生会话。

## 已验证的范围

已在 Linux 与 Apple Silicon 分别核对 23 个 HIA 输入、启动段、独立布局和未签名主程序，固定的未签名 SHA-256 为 `729d4f65950c500223928ec120bc8a99284d9229d020a9eb5108af1a98673769`。本机系统临时签名及严格验证后的摘要为 `0f3c41a91f39da67f55e7652842a6f409635fe2c45e4f57ba3588bf058f17f28`。生成的 HIA 模块共 6570236 字节。[构建结果](assembly.json)与[独立 HIA 模型结果](model.json)均保留。后续原生连续运行和实际 MCP 整体回放属于待复核项，不能引用上一版的运行记录代替这一版。

## 与原生操作系统无关的复核

[独立解释器](model.mjs)只支持这两个 HIA 模块所用的操作，并将源文件和解压后的输入绑定到固定 SHA-256。以原语法工具的 412 个请求加 6 个会话控制为一组，共 315128 个输入字节。五种分块布局中，包括 EOF 的读取次数分别为 6、6761、20、78 和 40。每次收到 418 个完整描述符，所有布局得到相同的描述符摘要。9 个工具请求在路由器直接拒绝。该阶段只验证 HIA 源码层的分帧、方法选择、新阶段、参数和命令字节。没有调用机器码发射器，也没有推演后续返回值。

独立解释器按[分帧测试](vectors.py)同一规则覆盖 1395 个边界组合和 3 个借用长度检查。组合覆盖初始阶段与不合法阶段、读到块尾、非法偏移、空输入、半帧标志、接近配额及超过配额。验证每个状态字、完整输出缓冲区和返回值。本轮以 V8 注入固定二进制输入运行同一 JavaScript 计算逻辑。下方提供 Node 和既有 Python 种子的复跑方式。固定模型和测试不能替代全语言语义或硬件证明。

另用同一解释器驱动[入口表](entry.json)里本次用到的指令。模型把系统读写当作有界的分段传输，把已核对的工作区清零和前缀复制循环按整段效果处理。第 22、23 模块按真实 HIA 原文执行。后续的前端或发码器调用用固定的模拟返回替代，包含空结果、过长返回及 262144 字节的上界数据。三种正常读写调度得到相同的 10 帧、6 次后续调用和 265174 字节回包。另测空输入、EOF 半帧和超额终止。模型只覆盖使用到的指令路径，不替代 macOS 本机运行。

### 启动独立源码层检查

设置 H 为 Hepta 仓库根目录，TRACE 为[原有封闭语法输入](../hia_darwin_syntax/README.md)的 trace.xz。使用已有的 Python 3 和支持 BigInt 的 Node。模型执行固定文件的 HIA 操作子集，指令定义仅用于本次复核。不要把未知源码交给此实验。

~~~bash
D="$H/experiments/hia_darwin_mcp_session"
W=$(mktemp -d)
python3 -ISB - "$TRACE" >"$W/trace.json" <<'PY'
import lzma,pathlib,sys
d = lzma.LZMADecompressor(memlimit=64<<20)
b = d.decompress(pathlib.Path(sys.argv[1]).read_bytes(),max_length=2<<20)
if not d.eof or d.unused_data:
    raise ValueError("trace")
sys.stdout.buffer.write(b)
PY
node "$D/model.mjs" "$W/trace.json" | cmp - "$D/model.json"
~~~

## 复验

使用固定、已审核的 Hepta 树和新的私有目录。准备需要 Python 3.9 以上版本。本机使用系统 Python 与 codesign。系统或工具版本改变时请重新核对映像与签名摘要。常规种子构建不使用 Clang，独立布局核对另用 Clang。

~~~bash
set -euo pipefail
umask 077
H=$(pwd -P)
E="$H/experiments"
D="$E/hia_darwin_mcp_session"
OLD="$E/hia_darwin_mcp_router"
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
python3 -ISB "$D/vectors.py" "$K" | cmp - "$D/vectors.json"
~~~

K 目录可独立在 Mac 上构建。包含上版路由器和新增的分块读取模块。使用含完整源码和 Hepta 开发依赖的 Linux 环境，可另行执行 `python3.12 -IB "$D/author_scan.py" "$H"`，用受信 Builder 再生 HIA 分帧器并逐字节对照。下面的本机接入还依赖相邻实验的已固定 Python 源码。TRANSPORT 和 TRACE 按[语法工具](../hia_darwin_syntax/README.md)的回放说明准备。

~~~bash
X="$W/hia-session"
/usr/bin/python3 -ISB "$K/build.py" "$X" > "$W/boot.json"
printf 'demo' | "$X" >"$W/tiny.hia"
{ printf '@front1\n'; cat "$W/tiny.hia"; } | "$X" >"$W/core.json"
{ printf 'flow arm64-apple-ios16.0\n'; cat "$W/tiny.hia"; } | "$X" >"$W/tiny.o"
/usr/bin/python3 -ISB "$D/adapter.py" "$X" "$SYN" "$S/mobile_check.py" "$W/local" |
  tee "$W/adapter.json"
printf '%s\n' '{"name":"hia_lookup","arguments":{"query":"spec int.add.wrap"}}' |
  /usr/bin/python3 -ISB "$W/local/agent.py" "$W/local"
/usr/bin/python3 -ISB "$D/replay_test.py" "$W/local" "$SYN" "$TRANSPORT" "$TRACE" |
  tee "$W/session.json"
~~~

后续会话比较使用上一版的本地命令。构建与回放命令只针对已审核的工具。

~~~bash
/usr/bin/python3 -ISB "$OLD/prepare.py" "$S" "$SIX" "$W/old"
/usr/bin/python3 -ISB "$W/old/build.py" "$W/hia-wire" | cmp - "$OLD/boot.json"
/usr/bin/python3 -ISB "$D/trace_again.py" "$X" "$W/hia-wire" "$TRACE" > "$W/pipes.json"
TMPDIR="$W" /usr/bin/python3 -ISB "$D/check.py" "$K" "$C" "$A" "$P" "$SIX" > "$W/verification.json"
~~~
