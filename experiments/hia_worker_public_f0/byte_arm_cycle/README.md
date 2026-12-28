# 六段 HIA 编译器重建 AArch64 交叉编译器

[上一版](../byte_cycle/README.md)能重发自己的六个部件和工具。在这条链中，重发范围增加了 [AArch64 管线](../byte_arm64/direct/README.md) 的前端、归一化器、指令发射器和新打包器。Core 校验器由两条管线共用。工具运行在 Linux x86-64，四段交叉编译器读取受限的 `hia-asm.v2 hepta.hia.program.v9 byte_map` 源码，输出 Linux AArch64 ELF。

| 产物 | 字节 | [原生记录](trace.txt)中的步骤 |
| --- | ---: | --- |
| 本版六段编译器 program8 | 1,811,685 | 92、148、204、312 |
| 直接重发的 HIA 打包器 arm_pack | 47,206 | 138、194、250 |
| 三段 wire_map | 1,090,757 | 139、195、251 |
| 四段 arm_map | 1,164,397 | 140、196、252 |

第 92 步首次装配 program8。随后三轮分别由上轮的 program8 从源码直接重建 20 类产物，包括自己的六段、两版旧前端和末段、六件原有工具及四个新增部件。每一轮都实际使用新打包器重建两种管线，且用新管线编译 identity 和 classify。最后一轮扩展到完整的 28 份图样例，再用最后一对编译器编译 square_max。三轮的三种组合镜像各自逐字节相同。四段宿主镜像比 [先前版本](../byte_arm64/direct/FRONT.md) 少 62,009 字节，三段少 57,584 字节。这里没有测量运行速度。

## 哪些步骤交给 HIA

- [入口](entry.hepta.inc)和[补充逻辑](suffix.hepta.inc)保留普通 byte_map 的 4,096 字节上限，按大小分流后再校验受信工具的完整摘要。新前端为 377,087 字节，重算自身身份时将八个十进制槽归一化，另行核对每一槽的实际值。
- [HIA 批准逻辑](approve.hepta.inc)组合本版和前代前端源码，核验已知原始图前端与归一化器文本并切换模块声明，保持正文逐字节不变。它还认证六段组合帧。批准器仍由受信种子建立，不能将 program8 获准的输出直接升格为新的批准器。
- [末段](finish.hepta)为打包器保留 47,259 字节的普通镜像尺寸。完整 SHA-256 命中才可换用 489 字节的大缓冲区入口，原 542 字节入口之后的编译主体不变。同尺寸的未知产物拒绝。
- [新打包器](pack.hepta)读取以 16 字节零区分隔并带首个零区的三或四份 ELF。f7 检查范围和每个角色的唯一性。长度仅用于定位候选角色。f8 按固定角色顺序读取完整输入，包括每个入口和零区，再经 f1 校验整体 SHA-256。两种管线各保留一个完整摘要，覆盖 6 和 24 种物理排列。通过后才复制每段的主体，按调用顺序装配入口。三段输出带类型的 12 字节记录，第四段直接生成 AArch64 指令和文件头。
- [HIA 计划](jobs.hepta)固定 255 个槽和 633 条七字节指令。两步引导之后执行该计划。AArch64 专用的三个单段镜像、未换入口的打包器及所有目标 ELF 在原生记录里只能作数据。新打包器、三段和四段宿主工具均须命中[清单](evolve.inc)的执行角色和完整身份。

## 重放

从仓库根目录开始，SEED 取[已核验的独立种子](../standalone/README.md)的绝对路径。要求 Linux x86-64、memfd、系统 C 工具链和 /usr/bin/sha256sum。脚本仅编译固定的 C 传输层，正常重放不调用 Python，HIA 镜像的生成不调用系统汇编器或链接器。

```sh
set -eu
D=experiments/hia_worker_public_f0/byte_arm_cycle
OUT=$(mktemp -d)
env -i PATH=/usr/bin:/bin TMPDIR="$OUT" sh "$D/replay.sh" \
  --approve-compiler-selftest "$PWD" "$SEED" > "$OUT/trace.txt"
cmp "$D/trace.txt" "$OUT/trace.txt"
```

[replay.sh](replay.sh)先执行 12 项启动拒绝测试，随后正序和逆序各执行 635 步。每个方向要求 288 次拒绝均退出 2 且无标准输出或错误输出。全部 106 个多附件请求均改变了物理字节顺序，其他请求逐字节不变。每一步的状态、结果尺寸和摘要必须保持一致。[逆序差量](reverse.json)配合正序记录可恢复第二份完整记录。重放只输出记录，不安装编译器或运行生成的 AArch64 文件。

独立复核要求带仓内依赖和 Unicorn 的解释器，PYTHON 取其绝对路径。

```sh
env -i PATH=/usr/bin:/bin TMPDIR="$OUT" LC_ALL=C.UTF-8 TZ=UTC \
  "$PYTHON" -I -B "$D/audit_arm.py" --approve-compiler-selftest "$PWD" "$SEED" > "$OUT/audit.json"
cmp "$D/audit.json" "$OUT/audit.json"
"$PYTHON" -I -B "$D/check.py" "$PWD" | cmp "$D/qualification.json" -
"$PYTHON" -I -B "$D/test_arm_cycle.py" -v
```

[独立复验](audit_arm.py)重建全部 20 类直接产物并逐字节检查组合结果，穷举全部 30 种部件排列，核对 326 个拒绝。重复部件由打包器直测覆盖，因为传输层在构造多附件请求时就会拒绝相同摘要。原生整链另用错误角色、缺件、改位和截短覆盖拒绝路径。

[审计记录](audit.json)绑定[原始 76 份源码结果](../byte_arm64/direct/front.json)。每个程序均由新三段和四段工具直接编译，校验记录流和 ELF 与独立实现逐字节相同，并用 Unicorn 在完整写和短写下分别与 Core 比对，覆盖 19,456 个不同的程序与输入组合。[离线检查](check.py)核对 13 份本地源码和 78 份仓内上游输入，独立解码 HIA 计划并比对原生生成的计划摘要，检查每步的输入就绪、工具资格、产物身份、交接顺序和历代使用情况。结果见[验收报告](qualification.json)。

## 信任边界

这里证明的是固定样本和受限工具链的实测可复现性。引导仍依赖初始种子、早期独立后端、固定 HIA 批准逻辑、清单和宿主传输。首次编制源片段、身份与测试计划使用过宿主脚本。普通 byte_map 在既有受限范围内可变，工具源码仍须重新审查才能改变。独立审计使用 Python 和模拟器，本轮没有新的手机实测，也没有给予新程序执行、发布或替换信任根的权限。全语言自举、任意输入安全性和通用性能结论均不在此验收范围。
