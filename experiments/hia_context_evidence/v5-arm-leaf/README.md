# HIA AArch64 叶函数计划与五目标静态验证

本地实验复用 Hepta 提交 0785eef9cebb818efdf88cfb31617acaeb839466 的 HIA 解析、Core 验证、A64Code 和对象写入器。五份原始 HIA 程序对应六份显式计划。三条完整 WSP 规则均已生成并复核 AArch64 机器指令。时钟规则有两种可选计划，第二种用条件比较将正文从 20 字节缩到 16 字节。尚无原生计时。

| 计划 | 指令 | 正文字节 | 直接 Core 归属 | 模型输入 |
| --- | ---: | ---: | ---: | ---: |
| wsp_clock_select | 5 | 20 | 4 | 原始 255 组 |
| wsp_clock_select_ccmp | 4 | 16 | 3 | 复用上述 255 组 |
| wsp_local_fosd_select | 21 | 84 | 8 | 原始 309 组 |
| wsp_quality_gate | 38 | 152 | 21 | 原始 320 组 |
| weighted | 3 | 12 | 3 | 固定种子及边界 4,102 组 |
| merge_bits | 3 | 12 | 3 | 固定种子及边界 4,102 组 |

原始 WSP 工作负载合计 884 组，另两个样本合计 8,204 组。第二种时钟计划复用原始时钟数据后共做了 9,343 次纯 Python 寄存器模型求值。没有运行任何目标代码。全部 52 项拒绝对照通过。两次独立重放输出逐字节一致。

## 对象与平台边界

六个计划均输出下列五份对象，30 项目标记录对应 24 份不同的文件字节。每份对象都是无重定位的单一 C 入口，符号覆盖整个正文。每个计划的五段正文逐字节一致，各自通过对象检查、独立字段解码和 LLVM 19.1.7 反汇编核对。

| 显式目标 | 对象证据 | 正文文件偏移 |
| --- | --- | ---: |
| aarch64-unknown-linux-gnu | ELF64 ET_REL、EM_AARCH64、无可执行栈请求 | 64 |
| aarch64-linux-android | 相同 ELF64 布局，使用仓库 Android 检查入口 | 64 |
| arm64-apple-macos13 | Mach-O MH_OBJECT、LC_BUILD_VERSION 平台 1、最低 13.0 | 320 |
| arm64-apple-ios16 | Mach-O MH_OBJECT、平台 2、最低 16.0 | 320 |
| arm64-apple-ios16-simulator | Mach-O MH_OBJECT、平台 7、最低 16.0 | 320 |

Linux 与 Android 的这组 ELF **文件完全相同**。对象没有可用于区分二者的系统标签，只能确认共享的 AArch64 ELF 和标量调用约定。调用仓库的 _elf 私有读取函数核对 Linux 布局。原 bind_supplied_arm64_scalar_object 尚未将 Linux 注册为独立目标。Android、macOS 与两个 iOS 目标直接走该函数，iOS 受限于独立对象模式。Apple 对象会拒绝互换设备、模拟器或最低系统版本。目标名及摘要记录只提供可复核身份，没有签名或部署授权。

未链接、加载、签名、安装或执行。没有使用 Android NDK、JNI、Apple SDK 或真机。最终应用仍需各平台链接器、入口调用方、映射权限与各自部署链验收。已证明的纯标量正文不覆盖这些环节。

## 重放

在本目录使用 Linux x86-64、CPython 3.12、Git 和可发现的 libLLVM.so.19.1 版本 19.1.7。H、Z、CV 分别为受信的干净 Hepta 根、包含 z3 的父目录、包含 cvc5 和 cvc5.libs 的父目录。包的实测版本为 Z3 4.15.4 和 cvc5 1.3.1。dependencies.json 锁定源树、样本、求解器文件和前序档案的身份。启动前清除 HIA_ 和 HEPTA_ 选择器。无需外网或设备。

~~~sh
set -o pipefail
sha256sum -c SHA256SUMS
python3 -I -S -B verify.py "$H" "$Z" "$CV" | cmp - observed.json
python3 -I -S -B verify.py "$H" "$Z" "$CV" --archive | cmp - objects.json.gz
~~~

默认重建全部对象和映射，并与归档解压后的每个字节比较。最后一条还核对 gzip 流，压缩器版本不同可能影响流字节。对象由固定的 samples/ 文件和显式计划直接生成，不把输入文件当作可执行对象或原生程序。静态检查只使用已生成对象和受控的错误对照。

observed.json 中各项 rules 包含源、Core、计划、每一目标对象、机器正文、位置映射、求解器查询的 SHA-256 及摘要。objects.json.gz 解压得到 JSON，objects 按计划名和目标名存储完整对象的 Base64，maps 提供正文偏移、计划行、反汇编、直接 Core 路径、最近的消费者和原文及规范 v1 的位置表。以下例子在内存中核对 iOS 模拟器对象，打印计划和源位置，不写出或执行对象。

~~~sh
python3 -I -S -B - <<'PY'
import base64, gzip, hashlib, json
archive = json.load(gzip.open("objects.json.gz"))
summary = json.load(open("observed.json"))
name, target = "wsp_clock_select_ccmp", "arm64-apple-ios16-simulator"
record = summary["rules"][name]["object_bindings"][target]
data = base64.b64decode(archive["objects"][name][target], validate=True)
assert hashlib.sha256(data).hexdigest() == record["object_sha256"]
mapping = archive["maps"][name]
for ins in mapping["instructions"]:
    direct = mapping["origins"].get(ins["direct"])
    print(record["text_offset"] + ins["pc"], ins["asm"], ins["line"],
          direct["source"]["line"] if direct else ins["consumers"])
PY
~~~

## 机器计划和证明

- 原始 HIA 与官方规范 v1 必须得到相同 Core 和相同发射结果。hia-a64-leaf.v1 是实验计划文本。按行指定机器操作、物理寄存器、引用的 Core 常量和结果断言。每个指令行恰好对应一个 4 字节 A64 字，不做隐藏调度或自动选快。
- encoder.py 直接复用 A64Code 的 cmp、setcc、and_、sub 和 ret，计 31 个指令字。另 43 个字由显式扩展产生，包括指定半字的 movz、立即数 cmp 和 sub、csel、ccmp、bic、移位 orr、madd。扩展通过原编码器的受限寄存器、条件码和写字方法实现。ELF 与 Mach-O 均使用原仓库的 Python 写入器。LLVM 仅用于独立反汇编。
- AAPCS64 标量参数从 x0 依序传入，最多六个。只允许 x0 至 x7、x9 至 x13 和选择指令的只读零寄存器。结果在 x0。拒绝 x8、x18、栈、被调用者保存寄存器、未初始化读取、未定义条件、访存、调用及除最后 ret 外的控制流。假定调用者提供有效 x30 返回地址。
- decode.py 与 machine.py 从实际正文位域恢复每条指令，检查计划的操作数、移位量、条件和寄存器。对无符号比较和选择只消费 C、Z 标志。条件比较失败时按指定 NZCV 立即数设置这两位。时钟替代计划先判相等，相等时再比较上界 6，不等时设置 NZCV 为 2，令 ls 失败。错误替换为 0 会被拒绝。
- 每个计划按相同正文合并证明一次，直接值、比较标志、返回关系和独立规则合计 48 个断言。Z3 与 cvc5 均须返回 unsat。cvc5 在需要时对位向量加乘交换顺序，同时验证相应的通用交换律。WSP 参考规则直接检查 binary64 编码的符号、指数和绝对值，在全部位模式上验证负零和非有限数的处理。这里没有使用宿主浮点近似。没有直接对应值的 32 个辅助指令字只标示依赖路径。
- 两套求解器共享该受限指令模型，信任边界包括模型、Core、解码器及工具链。proof 所覆盖的是这些固定函数对所有 u64 输入的返回关系和已声明中间值。无法据此保证任意软件绝对安全，也无法从字节数推断执行速度。

cases.json.gz 只保留早期 v5-wsp-timing 工作负载的输入和期望输出。core.py 复用该实验的独立规则和 v5-leaf-plan 的 Core 解释及双求解器接入。decode.py 的 LLVM 调用改自 register-arm 实验。无需修改或引入上述旧目录。
